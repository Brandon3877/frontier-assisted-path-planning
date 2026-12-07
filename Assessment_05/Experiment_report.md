# Assessment 05: stopping-only checks with early exit

27 September 2026. Evaluation on the existing development suite; no novelty or general-performance claim.

## What changed

The search keeps the same Euclidean endpoint ordering, collision-check order, consultation schedule, tie breaks, robot geometry and path validation. At each of two fixed intervals (1 and 32 expansions), compare four ways to answer the same stopping question:

- Full scores: the prior forward/backward per-position scores and their global minima; full pair scan in batches of 128 forward positions.
- Bound only: global minima without per-position priority arrays; full scan in batches of 128.
- Early exit: bound-only scan in batches of 8; stop a consultation once evaluated pairs prevent both directional bounds from justifying termination.
- Previous pair first: try the last pair that blocked both bounds before the early-exit scan, only if both positions remain on their current frontiers; re-read costs and re-evaluate distance and the incumbent.

A pair with a sufficiently low score makes the consultation inconclusive; it does not establish a shorter feasible route. A successful check still accounts for every pair. Both floating-point addition orders and the original stopping tolerance are retained, including at rounding boundaries. Chunk sizes were fixed before comparative results. The smaller batch allows earlier rejection but may increase Python/NumPy call overhead, especially for successful full scans.

## Search behavior and safety

All 3,024 measured runs agreed with the independent Dijkstra calculation. On every scenario, at each fixed interval, all four checkers produced identical exploration sequences, consultation decisions and final routes. Cached and on-demand modes also agreed. These are calculation savings, not additional reductions in expanded positions.

All 180 reachable scenario-method outputs retained the required 1.25 m clearance under the same 5 x 2.5 m robot enclosing-circle model. There were 30 distinct representative grid paths; identical paths transparently share one spline/continuous-clearance validation result. Accepted spline outputs: 180. Minimum certified body-clearance bound: 1.506078 m. Upstream source unchanged: True.

## Reachable scenarios: consultation work

Counts sum 20 reachable scenarios once; repetitions do not multiply work counts. Pair counts include every computed distance, including all pairs in an evaluated batch and any remembered-pair recheck, even if repeated later in a scan.

| Interval | Checker | Expansions | Consultations | Pair evaluations | Change vs full scores | Early rejections | Previous-pair hits |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | Full scores | 8,405 | 1,511 | 5,460,883 | +0.0% | 0 | 0 |
| 1 | Bound only | 8,405 | 1,511 | 5,460,883 | +0.0% | 0 | 0 |
| 1 | Early exit | 8,405 | 1,511 | 2,015,108 | -63.1% | 1,494 | 0 |
| 1 | Previous pair first | 8,405 | 1,511 | 104,030 | -98.1% | 1,494 | 1,416 |
| 32 | Full scores | 8,575 | 69 | 199,885 | +0.0% | 0 | 0 |
| 32 | Bound only | 8,575 | 69 | 199,885 | +0.0% | 0 | 0 |
| 32 | Early exit | 8,575 | 69 | 86,809 | -56.6% | 52 | 0 |
| 32 | Previous pair first | 8,575 | 69 | 66,981 | -66.5% | 52 | 12 |

## Reachable scenarios: runtime

Each runtime ratio divides the sum of per-scenario medians by that of the full-score checker at the SAME interval, remeasured in this session. Seven repetitions per combination. Below 1 means faster. Separate profiling includes instrumentation overhead and is diagnostic, not the primary timing sample.

| Interval | Checker | Cached sum medians (ms) | Cached ratio | On-demand sum medians (ms) | On-demand ratio | Cached consultation profile (ms) |
|---|---|---:|---:|---:|---:|---:|
| 1 | Full scores | 132.248 | 1.000x | 2145.546 | 1.000x | 96.460 |
| 1 | Bound only | 126.826 | 0.959x | 2146.533 | 1.000x | 88.431 |
| 1 | Early exit | 113.147 | 0.856x | 2128.951 | 0.992x | 78.005 |
| 1 | Previous pair first | 46.095 | 0.349x | 2062.606 | 0.961x | 9.257 |
| 32 | Full scores | 41.714 | 1.000x | 2077.838 | 1.000x | 4.247 |
| 32 | Bound only | 41.021 | 0.983x | 2079.706 | 1.001x | 4.255 |
| 32 | Early exit | 40.691 | 0.975x | 2083.021 | 1.002x | 4.353 |
| 32 | Previous pair first | 39.735 | 0.953x | 2080.684 | 1.001x | 4.627 |

The full-score control uses the same calculations as Assessment 04, factored through a common consultation helper. Every method uses that helper interface. Cross-assessment timings are not used to estimate speedups.

## Relationship to endpoint-only search

These ratios use endpoint-only search remeasured in this session. All interval-1 variants share one expansion count; all interval-32 variants share another.

| Interval | Checker | Cached / endpoint | On demand / endpoint |
|---|---|---:|---:|
| 1 | Full scores | 2.731x | 0.962x |
| 1 | Bound only | 2.619x | 0.962x |
| 1 | Early exit | 2.337x | 0.954x |
| 1 | Previous pair first | 0.952x | 0.925x |
| 32 | Full scores | 0.862x | 0.932x |
| 32 | Bound only | 0.847x | 0.932x |
| 32 | Early exit | 0.840x | 0.934x |
| 32 | Previous pair first | 0.821x | 0.933x |

## Blocked cases

All four blocked scenarios remain in the study. No complete route is found, so no checker is called. Expansions and collision-check counts are unchanged. Timing differences between variants in these cases reflect variability or wrapper overhead, not avoided consultations.

| Interval | Checker | Consultations | Cached ratio to full scores | On-demand ratio to full scores |
|---|---|---:|---:|---:|
| 1 | Full scores | 0 | 1.000x | 1.000x |
| 1 | Bound only | 0 | 0.993x | 1.011x |
| 1 | Early exit | 0 | 0.992x | 1.005x |
| 1 | Previous pair first | 0 | 0.965x | 0.997x |
| 32 | Full scores | 0 | 1.000x | 1.000x |
| 32 | Bound only | 0 | 0.992x | 1.009x |
| 32 | Early exit | 0 | 0.980x | 1.008x |
| 32 | Previous pair first | 0 | 0.988x | 1.012x |

## Layout variation

On-demand time ratio against full scores at the same interval; each layout has four start/goal pairs.

| Layout | Bound 1 | Early 1 | Previous pair 1 | Bound 32 | Early 32 | Previous pair 32 |
|---|---:|---:|---:|---:|---:|---:|
| open | 1.004x | 0.970x | 0.816x | 1.008x | 1.002x | 1.003x |
| repository | 0.978x | 0.986x | 0.990x | 1.007x | 1.010x | 1.008x |
| top_passage | 1.004x | 0.995x | 0.998x | 1.003x | 0.993x | 1.001x |
| two_passages | 1.009x | 1.006x | 1.006x | 1.003x | 1.017x | 1.002x |
| alternating_walls | 1.002x | 1.001x | 0.985x | 0.989x | 0.996x | 0.996x |
| blocked | 1.011x | 1.005x | 0.997x | 1.009x | 1.008x | 1.012x |

## Verification and interpretation limits

Eleven test methods passed: weighted-graph shortest-path comparisons, exact search and consultation trace comparisons, 60 randomized frontier snapshots with five incumbent thresholds and four checkers (1,200 comparisons, plus witness rechecks), numerical-boundary behavior, expired witnesses, refreshed costs and incumbent, nonoptimal first connection, no-route cases, identical endpoints and connection-mode agreement. Per-scenario checks additionally compare all four variants at both intervals in both connection modes. Every measured path and deterministic counter matches its representative run.

The 24 scenarios are the existing development suite, not held-out evidence. Seven timing repetitions are not seven independent maps. Small runtime differences are not claimed statistically significant. Lower pair counts need not imply proportionally lower time: batch processing, sorting, allocation, interpreter overhead and collision checking also cost time. Cached mode excludes common graph preparation; on-demand mode includes newly encountered geometric edge checks. Smoothing, trace validation and oracle costs are outside search timing.

No octile heuristic, collision-check reordering, obstacle filtering, adaptive interval or rectangular-heading model was added. The experiment isolates the stopping-calculation change. Chunk size 8 and fixed coordinate-order scans are implementation choices, not established optima. Successful checks remain potentially expensive. Witness invalidation and scan restart cost are included in timings.

## Reproduction and files

run_assessment.ps1 runs tests, the 3,024-search experiment, and report generation in a new output directory. The reference repository must remain at the configured local path. Experiment_plan.md fixes the protocol; manifest.json records scenarios, source/plan hashes and environment; raw_runs.json retains every measured timing; case_results.json includes medians, quartiles, work counters and profiles; equivalence.json preserves consultation events and expansion-trace digests; paths_and_splines.json stores exact paths and certified analytic curves. comparison_summary.png is the standalone figure.
