"""Serial authenticated ORS requests, strict journals and atomic batch evidence."""

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import hashlib
import http.client
import json
import os
from pathlib import Path
import socket
import ssl
import time

from research.routing.windows_native.integrity import digest, read_json, sha
from . import ENDPOINT
from .matrix import validate_request, parse
from .security import SafeFailure

MAX_RESPONSE_BYTES = 8 * 1024 ** 2


def utc():
    return datetime.now(timezone.utc).isoformat()


def retry_after(value, now=None):
    if not value:
        return None
    try:
        if str(value).isdigit():
            return max(0, int(value))
        date = parsedate_to_datetime(value)
        return max(0, date.timestamp() - (time.time() if now is None else now))
    except (ValueError, TypeError, OverflowError):
        return None


def transport(request, secret):
    """Only this verified fixed HTTPS authority can ever receive Authorization."""
    conn = http.client.HTTPSConnection("api.heigit.org", timeout=15, context=ssl.create_default_context())
    sent = False
    try:
        conn.request("POST", "/openrouteservice/v2/matrix/driving-car", body=json.dumps(request, allow_nan=False).encode(),
            headers={"Authorization": secret.header(), "Content-Type": "application/json", "Accept": "application/json", "User-Agent": "DhakaNest-Research-ORS/1.0"})
        sent = True
        if conn.sock:
            conn.sock.settimeout(60)
        response = conn.getresponse()
        body = response.read(MAX_RESPONSE_BYTES + 1)
        if len(body) > MAX_RESPONSE_BYTES:
            raise SafeFailure("RESPONSE_BYTE_LIMIT")
        allowed = {"date", "content-type", "x-ratelimit-limit", "x-ratelimit-remaining", "x-ratelimit-reset", "retry-after", "ratelimit-limit", "ratelimit-remaining", "ratelimit-reset"}
        headers = {k.lower(): v for k, v in response.getheaders() if k.lower() in allowed}
        return {"http_status": response.status, "headers": secret.clean(headers), "body": body, "request_sent": sent}
    except ssl.SSLError:
        raise SafeFailure("TLS_CONNECTION_FAILED") from None
    except (TimeoutError, socket.timeout):
        raise SafeFailure("CONNECTION_TIMEOUT", "Request receipt/quota consumption may be unknown") from None
    except (OSError, http.client.HTTPException):
        raise SafeFailure("NETWORK_CONNECTION_FAILED", "Request receipt/quota consumption may be unknown") from None
    finally:
        conn.close()


class Evidence:
    def __init__(self, root, secret):
        self.root, self.secret = Path(root), secret
        self.root.mkdir(parents=True, exist_ok=True)

    def publish(self, relative, value):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        value = self.secret.clean(value)
        data = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
        self.secret.assert_absent(data)
        if path.with_suffix(path.suffix + ".part").exists():
            raise SafeFailure("INCOMPLETE_WRITE_REVIEW_REQUIRED")
        if path.exists():
            if path.read_bytes() != data:
                raise SafeFailure("EVIDENCE_OVERWRITE_REJECTED")
            return
        part = path.with_suffix(path.suffix + ".part")
        with part.open("xb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(part, path)

    def completed(self, b):
        path = self.root / "batches" / (b["batch_id"] + ".json")
        if not path.exists():
            return None
        value = read_json(path)
        if value["request"] != b or value["payload_sha256"] != digest(value["payload"]):
            raise SafeFailure("CORRUPT_BATCH_CHECKPOINT")
        if value["payload"]["rows"] != parse(b, value["payload"]["response"]):
            raise SafeFailure("CHECKPOINT_RESPONSE_MAPPING_DIFFERS")
        return value["payload"]


class Client:
    def __init__(self, evidence, sender=transport, sleep=time.sleep, clock=time.time):
        self.evidence, self.sender, self.sleep, self.clock = evidence, sender, sleep, clock
        self.remaining = None
        self.interval = 2.1
        self.last = 0
        self.receipts = sorted((evidence.root / "journal").glob("*.started.json"))
        self.calls = len(self.receipts)
        self.last_reset = None
        self.engine = None

    def reserve(self, b, attempt):
        now = self.clock()
        all_paths = set(self.receipts) | set(self.evidence.root.parent.glob("ors_commute_acquisition_*/journal/*.started.json"))
        records = [read_json(p) for p in all_paths]
        recent = [r for r in records if now - r["unix_time"] < 86400]
        if len(recent) >= 90 or self.remaining is not None and self.remaining <= 0:
            raise SafeFailure("DAILY_QUOTA_GUARD", "Wait for normal provider reset; no key/account rotation")
        latest = max([r["unix_time"] for r in recent] + [self.last])
        delay = max(0, latest + self.interval - now)
        if delay:
            self.sleep(delay)
        self.last = self.clock()
        self.calls += 1
        name = f"journal/{self.calls:06}.started.json"
        self.evidence.publish(name, {"batch_id": b["batch_id"], "kind": b["kind"], "attempt": attempt, "unix_time": self.last,
            "at_utc": utc(), "endpoint": ENDPOINT, "requested_cells": len(b["origins"]) * len(b["targets"]),
            "credential_logging": "FORBIDDEN", "status": "REQUEST_ATTEMPT_RESERVED"})
        self.receipts.append(self.evidence.root / name)
        return self.calls

    def get(self, b):
        validate_request(b)
        prior = self.evidence.completed(b)
        if prior is not None:
            if self.engine is not None and prior["engine_fingerprint"] != self.engine:
                raise SafeFailure("CHECKPOINT_GRAPH_MISMATCH")
            self.engine = prior["engine_fingerprint"]
            return prior
        # Reuse a durable actual response if interrupted between receipt and commit.
        for path in sorted((self.evidence.root / "journal").glob("*.finished.json")):
            previous_response = read_json(path)
            if previous_response.get("batch_id") == b["batch_id"] and previous_response.get("http_status") == 200 and "response" in previous_response:
                return self.commit(b, previous_response["response"], previous_response)
        # Bound retries across process restarts as well as within this process.
        previous = sum(read_json(p)["batch_id"] == b["batch_id"] for p in self.receipts)
        for attempt in range(previous, 3):
            number = self.reserve(b, attempt)
            try:
                result = self.sender(b["request"], self.evidence.secret)
            except SafeFailure as error:
                self.evidence.publish(f"journal/{number:06}.finished.json", {"batch_id": b["batch_id"], "at_utc": utc(),
                    "status": "API_ERROR", "error_code": error.code, "http_response_received": False, "quota_consumption": "UNKNOWN_COUNTED_CONSERVATIVELY"})
                if error.code == "CONNECTION_TIMEOUT" and attempt < 2:
                    self.sleep(5 * 2 ** attempt)
                    continue
                raise
            code, headers = result["http_status"], result["headers"]
            remaining = headers.get("x-ratelimit-remaining", headers.get("ratelimit-remaining"))
            if remaining is not None and str(remaining).isdigit():
                self.remaining = int(remaining)
            self.last_reset = headers.get("x-ratelimit-reset", headers.get("ratelimit-reset", self.last_reset))
            try:
                response = json.loads(result["body"], parse_constant=lambda x: (_ for _ in ()).throw(ValueError("nonfinite")))
            except (ValueError, UnicodeError):
                response = {"non_json_response": True}
            safe = self.evidence.secret.clean(response)
            outcome = {"batch_id": b["batch_id"], "at_utc": utc(), "http_status": code, "response_headers": headers,
                "response_http_sha256": hashlib.sha256(result["body"]).hexdigest(), "response_bytes": len(result["body"]),
                "http_response_received": True, "error_details": safe if code != 200 else None}
            if code == 200:
                outcome["response"] = safe
            outcome["status"] = "SUCCESS" if code == 200 else "RATE_LIMITED" if code == 429 else "API_ERROR"
            self.evidence.publish(f"journal/{number:06}.finished.json", outcome)
            if code == 200:
                return self.commit(b, safe, outcome)
            if code in (401, 403):
                raise SafeFailure("AUTHENTICATION_OR_PERMISSION_DENIED" if code == 401 else "FORBIDDEN_OR_DAILY_QUOTA", "Check sanitized provider error and normal quota reset")
            if code in (400, 413):
                provider_code = safe.get("error", {}).get("code") if isinstance(safe, dict) and isinstance(safe.get("error"), dict) else None
                raise SafeFailure("LEGITIMATE_BATCH_SIZE_REDUCTION" if code == 413 or provider_code == 6004 else "API_REQUEST_REJECTED")
            if code == 429:
                seconds = retry_after(headers.get("retry-after"), self.clock())
                if seconds is None or seconds > 120 or attempt == 2:
                    raise SafeFailure("RATE_LIMITED", "Respect provider reset/Retry-After; no aggressive retry")
                self.sleep(max(seconds, 5 * 2 ** attempt))
                continue
            if code >= 500 and attempt < 2:
                self.sleep(5 * 2 ** attempt)
                continue
            raise SafeFailure("HTTP_REDIRECT_BLOCKED" if 300 <= code < 400 else "API_ERROR")
        raise SafeFailure("RETRY_BUDGET_EXHAUSTED")

    def commit(self, b, response, outcome):
        rows = parse(b, response)
        engine = response["metadata"]["engine"]
        signature = digest(engine)
        if self.engine is not None and signature != self.engine:
            raise SafeFailure("PROVIDER_GRAPH_CHANGED_DURING_RUN", "Preserve partial evidence; do not silently mix graph snapshots")
        self.engine = signature
        payload = {"response": response, "rows": rows, "at_utc": outcome["at_utc"], "response_http_sha256": outcome["response_http_sha256"],
                   "headers": outcome["response_headers"], "engine_fingerprint": signature, "engine": engine}
        self.evidence.publish("batches/" + b["batch_id"] + ".json", {"request": b, "payload": payload, "payload_sha256": digest(payload)})
        return payload
