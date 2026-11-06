# Windows-native routing: Stage B

Experimental alternative to OSRM. Stage B uses only disposable synthetic fixtures.
No map downloader or real/frozen-route acquisition command is enabled. Do not
claim that these results are OSRM measurements or Phase 3D completion.

## Environment

From the project root, using the existing Python 3.12.10 interpreter:

```powershell
.\backend\.venv\Scripts\python.exe -B -m research.routing.windows_native.setup --execute
```

Setup creates a separate `runtime/.venv`, downloads ONLY wheels, verifies every
distribution hash against PyPI, generates the complete hash lock/provenance, then
installs offline from that wheelhouse. No package enters backend/system Python.
If an attempt fails, inspect runtime/setup.log; explicit `--resume` is required.
Incomplete/nonisolated environments, conflicting wheel versions and changed
evidence fail closed. No source compilation fallback exists. Official metadata
and wheel downloads require network permission; routing does not use the network.

For an already reviewed wheelhouse, the lock can also reproduce packages using
the isolated interpreter's `pip install --no-index --find-links ... --require-hashes
--only-binary=:all: -r requirements-windows.lock.txt`. Keep the original wheel
provenance; do not regenerate a different lock silently.

## Executed tests and Stage B verification

```powershell
.\research\routing\windows_native\runtime\.venv\Scripts\python.exe -B -m unittest research.routing.windows_native.tests.test_engine
.\research\routing\windows_native\runtime\.venv\Scripts\python.exe -B -m research.routing.windows_native.verify_stage_b
```

The verifier creates a NEW result version, executes new synthetic tests, runs
legacy research/backend regressions in their existing backend environment, checks
frozen inputs/historical seals, and records peak memory. It never starts Stage C.
Re-running a sealed result version is refused; use a fresh `--result-id`.

Source modules: `osm.py` (streaming SQLite ingestion), `graph.py` (semantics and
segment snapping), `routing.py` (reverse sparse edge-state paths), `checkpoints.py`
(atomic resume), `safety.py` (Windows resources), and `integrity.py` (read-only keys).
The draft methodology JSON/MD is NOT approved. See METHODOLOGY_IMPACT_V1.md for
supported rules, exclusions, model speeds, uncertainty and the exact next gates.

All outputs identify synthetic source type and the experimental provider. Frozen
IDs use their original binary-float-derived key rule; no rounding/regeneration.
Future real results require a NEW alternative-provider overlay and validator;
the existing frozen OSRM validators are not reused with forged Table responses.

Runtime dependencies, fixtures, SQLite graphs and checkpoints are ignored by Git.
Public setup locks, wheel hashes, implementation, tests, draft and reports are
versionable. Synthetic checkpoint files in a process-interrupted `.part` state
are retained and rejected for review, never auto-deleted.
