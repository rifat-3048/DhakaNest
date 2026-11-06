# ORS cloud routing acquisition

Research-only Windows Python workflow; no local graph, new packages or server.
Credential is loaded ONLY from research/.env (ORS_API_KEY), required Git-ignored
and untracked. Never print/paste it or add it to a report. Authorization goes only
to the verified official api.heigit.org authority. Redirects are blocked.

Official current-host, documentation, published quota and outage evidence is in
official_evidence.json. Account quota/permission is not inferred from published
defaults. Observe the sanitized response headers and error journals. Requests are
serial, at least 2.1s apart, at most three attempts/batch and 90 reserved attempts
in any 24h across acquisition-version journals. Respect Retry-After, stop on daily
exhaustion/authentication errors, never rotate keys/accounts or configure billing.

```powershell
.\backend\.venv\Scripts\python.exe -B -m unittest research.routing.openrouteservice_cloud.tests -v
.\backend\.venv\Scripts\python.exe -B -m research.routing.openrouteservice_cloud.run --execute
```

No actual acquisition runs from unit tests: all HTTP test responses are explicitly
software fixtures. Execute performs integrity checks, a four-cell smoke, a 120-cell
validation and up to 25 bulk matrices. It uses validation rows as final results;
smoke rows remain probes, avoiding duplicate measurements in the final domain.
All 30000 physical and logical keys are represented even when acquisition is
blocked; missing rows are explicitly PENDING with no invented numbers.

Durable validated batches are never requested again. Interrupted response receipts
can be replayed into their checkpoint without another HTTP call. JSON .part files
or conflicting evidence fail closed. An unsealed interrupted run can resume with
the same command and unchanged configuration; a SEALED result cannot be overwritten.
A new version requires --result-id ors_commute_acquisition_v2. Historical versions
stay unchanged. To continue a sealed partial acquisition, add
`--continue-from ors_commute_acquisition_v1` with a NEW result ID: configuration,
checksums and every inherited response mapping are verified; successful batches
are copied without new requests, prior journals are referenced rather than duplicated,
and the quota guard includes all version journals. Local SQLite is a rebuildable
index only; final exports are rebuilt from verified API responses, never trusted
merely because values appear in the SQLite cache. No MongoDB is accessed.
The key is never serialized; response copies are sanitized and original HTTP
body SHA-256 is retained. Exceptions use constant codes, not credential-bearing
request dumps. Only quota/date/content-type headers are retained.

Review acquisition_report.json for actual success versus unresolved counts and
request receipts. Workflow attempt count is not necessarily exact provider-billed
quota; unknown transport receipts are counted conservatively. Graph builds are
not traffic timestamps. Null cells do not prove no real-world road exists.
At most three additional uncertainty probes are documented without automatic
replacement of primary records. Large snap offsets need review before integration.

METHODOLOGY_AND_INTEGRATION.md is DRAFT. Acquisition does not approve the provider
change or reactivate original hypotheses. No production changes, OSRM-dataset
mutation, KNN/WSM/model changes, human evaluation or non-commute package edits.
