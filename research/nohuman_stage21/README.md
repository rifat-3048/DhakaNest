# Stage 2.1: Research Input Contract

This package validates research records before the unchanged production kernels.
It does not repair production raw predicates, alter historical tests, or approve
scientific methodology. The original Stage 2 report remains PARTIAL.

## Commands

From the repository root, using the existing environment:

```powershell
.\backend\.venv\Scripts\python.exe -B -m unittest research.nohuman_stage21.tests
.\backend\.venv\Scripts\python.exe -B -m research.nohuman_stage21.run
```

The evidence command refuses to overwrite an existing versioned results folder.
Network access is blocked in the evidence process and regression harness.
No packages, servers, database, routing requests or model inference are needed.
The internal Windows socketpair used by asyncio is permitted only during the
standard-library socketpair call; arbitrary localhost connections remain blocked.

The initial `nohuman_stage21_contract_v1` attempt completed the full population
validation and all 60 exact development replay comparisons, but its network mock
blocked asyncio initialization in a regression suite. That attempt, logs and exact
source snapshot are sealed and retained. The corrected evidence run writes
`nohuman_stage21_contract_v2` and reuses those replay hashes after checking the
unchanged contract/adapter source and historical result seals. It does not repeat
the expensive development comparisons or erase the failed harness evidence.

## Boundaries

- `contract.py`: strict raw types, required structural fields, canonical values,
  dates, bounds, uniqueness, request/anchor references, split isolation and frozen
  assessment hashes. Valid dictionaries are returned unchanged.
- `adapter.py`: validates the entire supplied approved/available inventory and
  request, then invokes the existing development-only kernel. It also checks
  relevant route references, scalar validity and explicit quality classification.
- `checks.py`: preserves five production counterexamples and independently tests
  valid-input filter behavior. Software fixtures are NOT frozen scoring records.
- `gate.py`: separate prospective authorization check; contains no ranking runner.
  No default approvals exist. Actual execution needs subsequent explicit user
  authorization and separately recorded supervisor/protocol approval, bound to
  the exact candidate hashes and unchanged split. This is an audit gate, not a
  cryptographic identity or signature verification service.
- `run.py`: input integrity for all profiles, development-only replay, regressions,
  content-addressed candidate freezes and append-only evidence.

## Interpretation

The frozen benchmark is synthetic; validation does not establish market truth,
independent geocode precision, human relevance or real-traffic accuracy. ORS
measurements are not OSRM measurements. Review-required routes remain unknown,
not infeasible. Policy B and the prospective experiment are candidates only.
No held-out rankings or final supervisor documents are generated here.

Freeze JSON files are canonical UTF-8 and addressed by their actual byte SHA-256.
`write_once` and parent checksum verification enforce append-only workflow
behavior; they are not filesystem write-protection or digital signatures.
