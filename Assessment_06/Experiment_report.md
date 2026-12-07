# Assessment 06: route-cost test before collision checking

27 September 2026. Same development maps and physical model. Implementation evaluation, without a novelty claim.

## Result

The cost-first change rejects proposals that cannot improve a neighbor before consulting collision geometry. All exploration, accepted route updates, frontier consultation decisions and returned paths agree with the previous geometry-first order. The tables quantify how many computations and how much measured search time this avoids.

## Reachable scenarios: checks and runtime

Twenty reachable scenarios, seven timing repetitions per combination. Ratios divide sums of per-scenario timing medians; below 1 means less time. Geometry-first and cost-first are compared within the same search policy and the same timing session.

| Search policy | Old new-geometry checks | Cost-first new-geometry checks | Change | Old search total (ms) | Cost-first search total (ms) | On-demand time ratio | Faster cases |
|---|---:|---:|---:|---:|---:|---:|---:|
| Endpoint | 31,285 | 17,052 | -45.5% | 2349.198 | 1318.950 | 0.561x | 20/20 |
| Hybrid 1 | 28,938 | 13,300 | -54.0% | 2169.107 | 1039.489 | 0.479x | 20/20 |
| Hybrid 32 | 29,246 | 13,476 | -53.9% | 2185.713 | 1041.040 | 0.476x | 20/20 |

An expansion processes a position and examines its neighbors. Expansions are unchanged by the order change. Rejected proposals are not the same as avoided new geometry checks: many old checks would have reused a cached result.

| Search policy | Expansions, either order | Old cache lookups | New cache lookups | Proposals rejected before geometry | Old cache hits | New cache hits |
|---|---:|---:|---:|---:|---:|---:|
| Endpoint | 11,463 | 82,025 | 19,244 | 62,781 | 50,740 | 2,192 |
| Hybrid 1 | 8,405 | 60,454 | 13,655 | 46,799 | 31,516 | 355 |
| Hybrid 32 | 8,575 | 61,564 | 13,882 | 47,682 | 32,318 | 406 |

## Fair comparison with the optimized endpoint baseline

The optimization is applied to all search policies. Hybrid 1/32 use the previous-pair-first stopping check immediately after discovering a complete route, then every 1/32 expansions. Compare each hybrid with endpoint using the SAME evaluation order.

| Search policy | Geometry-first time / old endpoint | Cost-first time / optimized endpoint |
|---|---:|---:|
| Endpoint | 1.000x | 1.000x |
| Hybrid 1 | 0.923x | 0.788x |
| Hybrid 32 | 0.930x | 0.789x |

## Cached connections

The graph is already validated in this condition, so neither order performs geometric checks. These timings reveal the control overhead of moving the route-cost test. They exclude common graph preparation. Small differences are not significance claims.

| Search policy | Geometry-first total (ms) | Cost-first total (ms) | Cost-first / geometry-first |
|---|---:|---:|---:|
| Endpoint | 51.512 | 54.299 | 1.054x |
| Hybrid 1 | 48.766 | 51.338 | 1.053x |
| Hybrid 32 | 43.779 | 45.271 | 1.034x |

## Disconnected scenarios

All four no-route cases are retained and reported separately. The cost test can still avoid geometry work even though no complete route is ever found and no frontier stopping consultations occur.

| Search policy | Old geometry checks | New geometry checks | Old total (ms) | New total (ms) | On-demand time ratio |
|---|---:|---:|---:|---:|---:|
| Endpoint | 9,880 | 4,224 | 740.145 | 330.282 | 0.446x |
| Hybrid 1 | 9,880 | 4,224 | 735.064 | 328.147 | 0.446x |
| Hybrid 32 | 9,880 | 4,224 | 744.284 | 327.479 | 0.440x |

## Layout variation

Cost-first / geometry-first on-demand time ratio, aggregated over four start/goal pairs per layout.

| Layout | Endpoint | Hybrid 1 | Hybrid 32 |
|---|---:|---:|---:|
| open | 0.678x | 0.658x | 0.648x |
| repository | 0.540x | 0.450x | 0.442x |
| top_passage | 0.496x | 0.430x | 0.430x |
| two_passages | 0.573x | 0.437x | 0.443x |
| alternating_walls | 0.563x | 0.465x | 0.461x |
| blocked | 0.446x | 0.446x | 0.440x |

## Original repository map and endpoints

On-demand checks; the robot starts at (5,5) and ends at (45,25).

| Search policy | Order | Expansions | Geometry checks | Median search (ms) | Route cost (m) |
|---|---|---:|---:|---:|---:|
| Endpoint | geometry_first | 536 | 1199 | 94.099 | 71.213203 |
| Endpoint | cost_first | 536 | 659 | 55.071 | 71.213203 |
| Hybrid 1 | geometry_first | 346 | 1125 | 88.077 | 71.213203 |
| Hybrid 1 | cost_first | 346 | 496 | 41.214 | 71.213203 |
| Hybrid 32 | geometry_first | 346 | 1125 | 90.080 | 71.213203 |
| Hybrid 32 | cost_first | 346 | 496 | 40.727 | 71.213203 |

## Why skipping these checks is valid

The original loop changes a neighbor only when proposed_g < stored_g - 1e-12. If that condition fails, even a collision-free edge cannot change g, parent or frontier membership. The two directions combine their valid discovered costs when the second route to a position is discovered or improved, so an already-known cheaper prefix is not lost by rejecting an inferior proposal. An improving proposal still passes the identical collision test before entering the search.

Skipping an edge does not cache a validity result. The edge can be checked later if another proposal or the opposite search direction can use it. This was tested with an expensive cross-connection rejected in the forward direction but subsequently considered and checked in the backward direction, including a geometry-invalid version of that connection.

The equivalence argument is specific to the current static, nonnegative, distance-only graph and strict relaxation rule. It is not a claim about algorithms that use unsuccessful edge probes for other purposes or that admit equal-cost alternative parents.

## Verification and physical clearance

- All 2,016 measured searches matched independent Dijkstra costs or no-route outcomes.
- Twelve test methods passed, including weighted graphs with geometry-invalid potential edges, nonoptimal first connection, blocked improving shortcuts, delayed usefulness in the opposite direction and identical endpoints.
- For every measured scenario and search policy, expansion sequences, accepted relaxation sequences, consultation events and final paths were identical across evaluation orders and connection modes. Timed repetitions preserved deterministic counters and paths.
- 120 reachable scenario-policy-order outputs use 30 distinct grid paths. Identical paths share an explicitly recorded analytic B-spline validation. Accepted spline outputs: 120.
- Minimum certified body clearance: 1.506078 m, above the required 1.25 m for the enclosing-circle model of the 5 x 2.5 m robot.
- Upstream Python source unchanged: True.

## Scope, timing and reproducibility

The experiment reuses 24 development scenarios on one machine. Seven timing repetitions are not independent maps. It establishes neither novelty nor general superiority. The stronger octile baseline, obstacle filtering, adaptive checking intervals and exact rectangular heading model remain separate work.

All controls are remeasured. 24 cases x 3 search policies x 2 evaluation orders x 2 connection modes x 7 repetitions = 2,016 measured searches, plus one warmup with traces and one separate instrumented profile per combination. Run-order seed: 2026092706. Search timing includes initialization, collision checks when applicable, frontier checks and reconstruction. Common map/node preparation, oracle, validation, smoothing, plots and profiling are excluded.

Only the ordering of the cost and collision tests changes. The geometry evaluator, undirected per-run collision cache, frontier formulas, scheduling and smoothing are unchanged. The cached condition already owns the valid adjacency graph; the on-demand condition uses the potential graph and independently checks connections as needed. An optimized hybrid is compared with an optimized endpoint baseline, rather than claiming their combined benefit against an unimproved baseline.

Experiment_plan.md fixes the protocol. raw_runs.json contains all measured timings and counters; case_results.json contains medians, quartiles and profiles; equivalence.json stores trace digests and consultation events; paths_and_splines.json retains exact grid paths and certified splines; manifest.json records the environment, maps and hashes. run_assessment.ps1 reruns tests, measurements and reporting into a new directory.
