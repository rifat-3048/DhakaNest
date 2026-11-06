"""Never print, persist or expose credentials through exception representations."""

import json
from pathlib import Path
import subprocess
from dotenv import dotenv_values

from research.routing.windows_native.integrity import ROOT


class SafeFailure(RuntimeError):
    def __init__(self, code, message=""):
        self.code, self.message = code, message
        super().__init__(code)  # Tracebacks, if any, cannot include credential values.


class Secret:
    def __init__(self, value):
        if not isinstance(value, str) or not value.strip() or any(not 33 <= ord(c) <= 126 for c in value.strip()):
            raise SafeFailure("INVALID_KEY_CONFIGURATION")
        self._value = value.strip()

    def __repr__(self):
        return "<ORS credential REDACTED>"

    def header(self):
        return self._value

    def clean(self, value):
        if isinstance(value, dict):
            return {k: ("[REDACTED]" if k.lower().replace("-", "_") in {"authorization", "api_key", "apikey", "access_token", "token", "cookie", "set_cookie"} else self.clean(v)) for k, v in value.items()}
        if isinstance(value, list):
            return [self.clean(v) for v in value]
        if isinstance(value, str):
            return value.replace(self._value, "[REDACTED]")
        return value

    def assert_absent(self, data):
        if self._value.encode() in data:
            raise SafeFailure("SECRET_LEAK_PREVENTED")


def load_secret():
    path = ROOT / "research/.env"
    if not path.is_file():
        raise SafeFailure("ENV_FILE_MISSING")
    command = ["git", "-c", "safe.directory=" + ROOT.as_posix()]
    ignored = subprocess.run(command + ["check-ignore", "research/.env"], cwd=ROOT, capture_output=True).returncode == 0
    tracked = subprocess.run(command + ["ls-files", "--error-unmatch", "research/.env"], cwd=ROOT, capture_output=True).returncode == 0
    if not ignored or tracked:
        raise SafeFailure("ENV_NOT_SAFELY_IGNORED")
    # Interpolation is disabled; no shell evaluation or environment fallback.
    values = dotenv_values(path, interpolate=False)
    return Secret(values.get("ORS_API_KEY"))
