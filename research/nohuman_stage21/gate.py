"""Prospective held-out authorization check, not a held-out experiment runner."""

from pathlib import Path
from research.benchmark.common import read
from research.routing.windows_native.integrity import sha


def authorize(bundle, record=None):
    """Require external, hash-bound approvals in addition to technical evidence.

    This function intentionally has no scoring callback. Passing the gate is not
    an implementation of, or authorization to tune, a held-out experiment.
    """
    if not bundle.get("technical_ready"):
        raise PermissionError("Stage2.1 technical conditions incomplete")
    root = Path(bundle["root"])
    for path, expected in bundle["evidence"].items():
        resolved = (root / path).resolve()
        if not resolved.is_relative_to(root.resolve()) or sha(resolved) != expected:
            raise PermissionError("Freeze, split, contract or test evidence drift")
    tests = read(root / bundle["tests_path"])
    if tests.get("failed") != 0 or tests.get("executed", 0) <= 0:
        raise PermissionError("Tests incomplete")
    validation = read(root / bundle["validation_path"])
    if validation.get("invalid_records") != 0 or validation.get("held_out_rankings") != 0:
        raise PermissionError("Input validation incomplete")
    record = record or {}
    if record.get("user_authorized") is not True or not record.get("user_authorization_reference"):
        raise PermissionError("Explicit subsequent user authorization missing")
    if record.get("supervisor_approved") is not True or not record.get("supervisor_approval_reference"):
        raise PermissionError("Separate supervisor/protocol approval pending")
    for key in ("experiment_sha256", "policy_sha256", "contract_sha256", "split_sha256"):
        if record.get(key) != bundle[key]:
            raise PermissionError("Approval not bound to exact " + key)
    if record.get("qc_policy") != "B_METADATA_AWARE":
        raise PermissionError("QC-policy substitution not approved")
    return True
