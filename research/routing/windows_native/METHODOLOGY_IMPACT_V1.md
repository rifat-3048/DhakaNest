# Windows-native routing: methodology-impact draft v1

Status: **DRAFT, NOT APPROVED**. Stage B implementation approval does not approve
replacement of OSRM, Stage C real-map execution, or full acquisition. The frozen
OSRM records retain zero valid measurements and are not rewritten.

## Original versus proposed method

The registered research records use a driving OSRM matrix, raw Table responses,
engine/profile/map provenance and OSRM-specific validators. This implementation
instead uses PyOsmium road data, a bounded directed graph and edge-state sparse
Dijkstra. Its provider is `osm_python_car_stage_b_v1`, never `osrm`.
No synthetic response is wrapped in a fake OSRM Table payload.

The new graph, access rules, snapping, assumed speeds and supported restrictions
are NOT equivalent to the OSRM car profile. Replacing the method requires a new
versioned protocol amendment, schema/validator and research-only adapter. Preserve
all previous input IDs, coordinates, hashes, benchmark overlays and histories.
All compared route-aware methods must eventually use the SAME approved matrix.
Do not compare methods on different engines/maps and attribute changes to KNN/WSM.

## Exactly modeled semantics

OSM vertex IDs define topology; crossing lines are not connected geometrically.
Each consecutive way-node pair becomes one or two positive-weight directed edges.
Parallel ways retain distinct edge states. Known oneway yes/no/-1 values,
motorcar/motor_vehicle overrides, and implied motorway/roundabout direction are
supported. Access precedence is motorcar > motor_vehicle > vehicle > access.
The explicit road whitelist and public-car exclusions are in the draft JSON.
Destination-only/private/customer roads are excluded rather than silently used
as through shortcuts. This can differ substantially from OSRM.

Known blocking barriers prevent through transitions, but allow arrival/departure
at the barrier node; explicit motorcar/motor_vehicle permission opens the modeled
gate. Unknown barriers remain unsupported. Heading/lane-specific gate access is
not inferred. Missing way-node references are coverage problems, never unreachable.
Unambiguous via-node no/only turn relations are supported on an edge-state graph.
No-u-turn checks physical-segment reversal, not all continuation on the same way.
Ambiguous approaches, via-way/conditional/malformed restrictions and material
unknown access/direction/barrier rules produce conservative graph-wide unsupported
outcomes. This can over-quarantine unaffected paths; it is intentional, not full
OSM restriction support. Ferry and car-area routing are not implemented.

Geodesic WGS84 vertex-pair lengths are in meters. EPSG:32646 projected geometry
supports nearest-segment snapping. Virtual split points preserve one-way edges;
both directions receive consistent length/time fractions. Original input floats
and identifiers are retained unchanged in snap evidence. Snap offsets are NOT
added as fabricated driving links. Same snapped location can produce a real
zero-length network path; inspect original locations and snap distances together.
No lane, carriageway entrance or heading inference is claimed. A 150 m threshold
is provisional; large offsets and synthetic benchmark positions need Stage C review.

Speeds in the JSON are draft modeled priors, not Dhaka observations. Directional
numeric maxspeed limits cap the road prior, with mph conversion. Missing or
nonnumeric values use the recorded prior and fallback count. Edge time is
length/speed. There are no congestion, traffic-light, turn or intersection-delay
estimates. Both output distance and duration are sums along the SAME selected
path. Fastest-time and shortest-distance are different explicit objectives.
No straight-line substitution or claim of observed commute time is permitted.

## Scientific impact

Different paths/durations can change commute feasibility, eligible candidate sets,
location suitability, weighted destination scores, transport spending estimates,
baseline results and final ranking. KNN/WSM v4/XGBoost code is not changed, but
claims based on their route-dependent inputs cannot simply inherit OSRM validity.
Freeze priors/access/restriction policies and validation criteria before viewing
ranking outcomes or held-out labels. Report model-based uncertainty and scenario
sensitivity instead of asserting accurate real-world travel times.

## Provenance, resource and failure policy

PyOsmium streams fixture XML/PBF into SQLite, with explicit row/byte limits and no
country-wide in-memory node cache. Only bounded fixture nodes are materialized.
Graph construction, virtual nodes and turn transitions have separate caps before
sparse allocation. Sequential destination searches use sparse reverse edge-state
transitions; there is no 30,000-source path matrix. NetworkX is a small-fixture
reference only, not a Bangladesh graph store. Windows physical memory and process
peak working set are measured natively and continuously monitored.

Non-synthetic execution first requires at least 3 GiB free RAM and then refuses
because Stage C is not authorized. Synthetic exemptions have non-expandable hard
caps (2 MiB input, 2,048 nodes, 8,192 edges, 50,000 transitions, 128 coordinates,
256 pairs) and a 128 MiB available-memory safety floor. Library calls cannot be
preempted by a Python thread; bounded fixtures, projected-allocation checks and
post-call checks limit this Stage B risk. Real Stage C work needs a killable worker
and separately reviewed graph/resource budgets, not merely a larger synthetic cap.

Supported statuses are success, no_route_in_modeled_network,
unsnappable_coordinate, insufficient_map_coverage, unsupported_routing_semantics,
and processing_error (failure journal, not a completed measurement). Resource,
parse and algorithm errors stop execution; no false unreachable result is emitted.
Successful paths touching incomplete boundary ways are coverage-unresolved. No path
in an incompletely cropped graph is not confirmed physical disconnection. Positive
paths remain optimal only within the modeled graph, not a guarantee of global
optimality outside it. Wider-buffer stability must be tested before real acquisition.

Atomic per-destination checkpoints bind exact workload, graph/map, policy, source
code and environment fingerprints. Commit checksums, payload checksums and key
coverage are verified on resume. Partial publications and conflicting/corrupt
records stop for inspection; no silent repair/deletion. Windows locks prevent
concurrent writers. Final output remains inside disposable synthetic runtime,
not a frozen benchmark. Retain source fixture files and package wheel provenance.

## Stage C acceptance and Stage D stop conditions

Stage C is not started. After separate approval, first enable a scoped real-source
permit/killable worker and reviewed limits; current Stage B APIs intentionally
reject real sources and 30,000-pair workloads. Freeze a small sample (proposed
10 origins x all 12 destinations = 120 pairs) BEFORE outcomes. Download only an
approved source, record URL/time/OSM date/SHA/bytes/license, then validate:

- Exact mapping/coordinate integrity and no production/data changes.
- Positive network paths, snap distances, one-way/turn/barrier/access behavior.
- Independent NetworkX edge-state agreement where tractable; path/metric replay.
- At least two geographic buffers (proposed 15/25 km), with boundary-path and
  no-path investigation; thresholds/speeds are proposals pending approval.
- Unsupported/missing geometry counts, exceptions, measured peak RAM and runtime.
- Determinism, interruption/resume and provenance/checksum reproducibility.

Full acquisition remains blocked by memory exhaustion, unavailable wheels,
incomplete coverage, unknown material semantics, excessive snap offsets, failed
reference validation, processing errors, incomplete provenance, or unapproved
methodology. Successful Stage B synthetic tests do not approve or scientifically
validate Stage C, commute accuracy, real addresses, or replacement of OSRM.
