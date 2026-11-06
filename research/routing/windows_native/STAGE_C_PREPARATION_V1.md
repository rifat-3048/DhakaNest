# Stage C controlled preparation v1

Stage C validation is authorized; replacing OSRM and methodology approval are not.
No real-map ingestion or routes have been executed by this preparation tool.
All original Stage B sources, reports and frozen datasets remain unchanged.

## Stop conditions found

Windows initially reported only 1,150,578,688 bytes available physical memory,
below the required 3,221,225,472 bytes. Do not start substantial processing.
The report records a second measurement at the real-map entry gate.

A focused synthetic audit found a HIGH correctness defect in Stage B's barrier
loop in `graph.py`: `barrier=gate, motorcar=no, motor_vehicle=yes` opens the gate
because it accepts ANY permission, ignoring the documented access precedence.
The three-node reproduction returns success, 199.906778021835 meters and
35.9832200439303 modeled seconds through the prohibited node. Expected result:
no route through that gate. This is not evidence about a real Dhaka road.
Existing tests passing do not resolve the coverage gap. No fix is applied here.
The user's stop-on-Stage-B-discrepancy rule blocks further Stage C implementation
and routing until the finding is reviewed and corrected.

## Prepared sample

`stage_c_sample.py` selects ten origins in ten geographic strata: five equal-count
latitude bands, each divided into west/east longitude halves. Each stratum has
250 frozen origins. Selection is minimum SHA256(seed + newline + origin ID), with
seed `DhakaNest-stage-c-spatial-120-v1`. All twelve frozen destinations are used.
No rents, suitability, travel results or labels influence membership. The audit
freezes policy and original 120 physical/logical records in a new result folder.
Preserve these exact bytes and membership for future execution. The run stays a
validation sample, not a benchmark replacement. Do not relabel missing old OSRM
records as measured routes.

## Windows worker containment (synthetic validation only)

`stage_c_job.py` creates a Windows Job Object with JOB_MEMORY and KILL_ON_JOB_CLOSE.
It verifies the configured limit, starts the fixed worker suspended, assigns it
to the job, confirms membership, and only then resumes it. Descendants inherit
containment; no breakaway flags are enabled. Cleanup terminates the job and checks
that its process list is empty. Failure to assign/monitor/clean up fails closed.

Real-map policy remains: 3 GiB available at entry, 2 GiB job committed-memory
budget, 1 GiB system-available floor. The kernel-enforced cap is **committed
memory**, not a guaranteed aggregate resident-memory cap. The external watchdog
samples Windows available physical RAM, tree working sets/private memory, wall
time and kernel peak counter. Physical-memory polling is not a hard guarantee;
shared/mapped pages and other applications remain a risk. Do not claim otherwise.

Only five fixed bounded synthetic worker modes are exposed. They have an explicit
128 MiB available-memory exemption and at most a 128 MiB job cap, like Stage B's
bounded-fixture exemption. There is no real-map bypass or enlarged synthetic
budget. Tests exercise denied allocation at a 64 MiB kernel cap, containment of
descendants, floor-drop shutdown, timeouts, errors and cleanup. A separate
metadata-only readback verifies the real 2 GiB limit without allocating 2 GiB.

During testing, a rejected 96 MiB allocation sometimes raised the raw kernel peak
counter above the configured 64 MiB limit while the allocation failed. Record
the raw counter and sampled private/working memory separately; do not reinterpret
the counter as proof of successful allocation or assert an undocumented invariant.

Microsoft references:
- [Job memory flags](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_basic_limit_information)
- [Suspended assignment and descendant jobs](https://learn.microsoft.com/en-us/windows/win32/api/jobapi2/nf-jobapi2-assignprocesstojobobject)
- [Extended limit counters](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_extended_limit_information)

## Map and scientific validation pending

Candidate: [Geofabrik Bangladesh](https://download.geofabrik.de/asia/bangladesh.html).
Only its metadata page was inspected; no map bytes were downloaded. Retrieval
timestamp, actual source timestamp, byte size and SHA-256 are therefore null in
the report, not invented. Freeze these on the eventual approved download.
Use OpenStreetMap contributor attribution and review
[ODbL requirements](https://www.openstreetmap.org/copyright) before distributing
derived extracts or databases.

After correctness review and a green memory gate, enable real-source streaming
inside the contained worker rather than changing Stage B's synthetic permit.
Reuse the existing engine; retain explicit node/edge/transition/disk/time caps.
Then compare the SAME sealed sample under a 15 km buffered region and a wider
25 km region, retaining complete crossing ways and referenced nodes. Rectangular
coverage never proves global optimality. Inspect uncertain paths, snap offsets,
access/turn/barrier restrictions, reference path replay, speeds and paired metrics.
Perform interrupted/resumed equality checks on real data before declaring Stage C
validated. Unknown semantics or missing coverage remain uncertain, not no-path.

3,000-route or 30,000-route acquisition is neither justified by these synthetic
tests nor authorized. Feasibility on this laptop is unestablished until real
bounded graph size, turn-expansion memory, coverage and runtime are measured.

## Reproduce preparation, not acquisition

From the project root:

```powershell
.\research\routing\windows_native\runtime\.venv\Scripts\python.exe -B -m research.routing.windows_native.stage_c_preflight
```

This creates `research/results/windows_native_stage_c_v1` exclusively. If it
already exists, inspect its evidence; use a fresh `--result-id` only for a new
explicit audit. It never downloads maps, routes real pairs, repairs the discovered
barrier defect, approves methodology, or automatically starts another stage.
