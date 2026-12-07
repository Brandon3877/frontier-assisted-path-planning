# Assessment 08: adaptive frontier-check scheduling

27 September 2026. Fixed rules tested on the prior development cases and new synthetic map variations.

## Rules and scope

Every policy uses octile endpoint priorities, Euclidean frontier bridges where applicable, identical tie breaks and collision rules, and the same robot model. Fixed intervals 1 and 32 are remeasured against octile endpoint-only search. Both adaptive variants check immediately after a complete route is found, unless the cheap endpoint bound already permits stopping.

Backoff: after unsuccessful consultations, wait 8,16,32,64,128,128,... expansions. Backoff + reset: use the same schedule, but immediately consult again when a shorter incumbent route is available; an unsuccessful such check resets the next delay to 8. The improvement threshold is 1e-10. No wall-clock feedback, map-solvability information or learned classifier is used. Rules were fixed before these results and were not tuned afterward.

This targets the cost of frontier consultations, not the earlier Euclidean-to-octile regressions. All policies retain octile ordering, and no-route cases perform zero frontier consultations. Thus adaptation cannot repair a no-route slowdown caused by the choice of endpoint heuristic.

## Reachable scenarios: prior development suite

Ratios use sums of per-case timing medians. Below 1 means less time. Seven repetitions per scenario-policy-mode. Repetition count is not the number of independent maps.

| Policy | Expansions | Geometry checks | Frontier consultations | Pair evaluations | Resets | Cached / endpoint | On demand / endpoint | On demand / fixed 32 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Octile endpoint | 7,419 | 13,171 | 0 | 0 | 0 | 1.000x | 1.000x | 1.061x |
| Fixed 1 | 6,679 | 12,391 | 713 | 16,125 | 0 | 1.070x | 0.939x | 0.997x |
| Fixed 32 | 6,792 | 12,510 | 34 | 7,147 | 0 | 0.973x | 0.942x | 1.000x |
| Backoff | 6,756 | 12,449 | 32 | 5,373 | 0 | 0.976x | 0.937x | 0.994x |
| Backoff + reset | 6,757 | 12,469 | 47 | 6,899 | 8 | 0.983x | 0.939x | 0.997x |

## Reachable scenarios: new map variations

Four layouts and the four established endpoint pairs were fixed before measurement: an offset bottom-attached wall, an interior wall with upper/lower passages, two staggered walls, and a sealed divider. None was removed based on performance. These are related synthetic variations, not broad external benchmark validation.

| Policy | Expansions | Geometry checks | Frontier consultations | Pair evaluations | Resets | Cached / endpoint | On demand / endpoint | On demand / fixed 32 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Octile endpoint | 4,022 | 8,058 | 0 | 0 | 0 | 1.000x | 1.000x | 1.047x |
| Fixed 1 | 3,794 | 7,789 | 356 | 32,690 | 0 | 1.124x | 0.966x | 1.011x |
| Fixed 32 | 3,828 | 7,834 | 17 | 6,652 | 0 | 0.981x | 0.955x | 1.000x |
| Backoff | 3,820 | 7,826 | 15 | 4,629 | 0 | 0.998x | 0.964x | 1.009x |
| Backoff + reset | 3,810 | 7,808 | 21 | 5,269 | 7 | 0.989x | 0.965x | 1.010x |

## Individual regressions

Counts use point estimates of per-scenario medians, not statistical significance. A small difference near 1 can reflect timing variability. Worst observed ratio is not a guaranteed worst-case bound.

| Group | Policy | Slower than endpoint | Slower than fixed 32 | Geometric-mean ratio to endpoint | Worst ratio to endpoint | Worst ratio to fixed 32 |
|---|---|---:|---:|---:|---:|---:|
| development | Fixed 1 | 6/20 | 9/20 | 0.944x | 1.040x | 1.057x |
| development | Fixed 32 | 3/20 | 0/20 | 0.947x | 1.045x | 1.000x |
| development | Backoff | 6/20 | 7/20 | 0.940x | 1.042x | 1.111x |
| development | Backoff + reset | 6/20 | 8/20 | 0.945x | 1.056x | 1.126x |
| new_variations | Fixed 1 | 4/12 | 8/12 | 0.979x | 1.043x | 1.059x |
| new_variations | Fixed 32 | 1/12 | 0/12 | 0.965x | 1.004x | 1.000x |
| new_variations | Backoff | 4/12 | 7/12 | 0.973x | 1.041x | 1.043x |
| new_variations | Backoff + reset | 6/12 | 7/12 | 0.978x | 1.035x | 1.062x |

## Complete timing totals

Milliseconds are sums of per-scenario medians within each group. Cached mode uses the existing loop over already validated adjacency; on-demand mode uses cost-first screening before new geometric checks. Common graph preparation is outside both timings.

| Group | Policy | Cached reachable (ms) | On-demand reachable (ms) | On-demand blocked (ms) |
|---|---|---:|---:|---:|
| development | Octile endpoint | 33.528 | 1005.672 | 366.722 |
| development | Fixed 1 | 35.862 | 944.780 | 367.182 |
| development | Fixed 32 | 32.635 | 947.418 | 372.151 |
| development | Backoff | 32.734 | 941.842 | 370.273 |
| development | Backoff + reset | 32.972 | 944.683 | 371.658 |
| new_variations | Octile endpoint | 19.369 | 604.276 | 265.339 |
| new_variations | Fixed 1 | 21.774 | 583.464 | 265.308 |
| new_variations | Fixed 32 | 18.992 | 577.084 | 264.152 |
| new_variations | Backoff | 19.324 | 582.368 | 268.836 |
| new_variations | Backoff + reset | 19.163 | 583.132 | 267.802 |

## Blocked cases

There are four prior and four new blocked cases. All policies have no incumbent and perform no frontier consultations. Within each group their expansions, accepted route updates and geometry checks are identical. Timing differences there arise from scheduling/control overhead or variability, not saved search work.

| Group | Policy | Expansions | Geometry checks | Consultations | On demand / endpoint |
|---|---|---:|---:|---:|---:|
| development | Octile endpoint | 2,684 | 4,874 | 0 | 1.000x |
| development | Fixed 1 | 2,684 | 4,874 | 0 | 1.001x |
| development | Fixed 32 | 2,684 | 4,874 | 0 | 1.015x |
| development | Backoff | 2,684 | 4,874 | 0 | 1.010x |
| development | Backoff + reset | 2,684 | 4,874 | 0 | 1.013x |
| new_variations | Octile endpoint | 2,016 | 3,500 | 0 | 1.000x |
| new_variations | Fixed 1 | 2,016 | 3,500 | 0 | 1.000x |
| new_variations | Fixed 32 | 2,016 | 3,500 | 0 | 0.996x |
| new_variations | Backoff | 2,016 | 3,500 | 0 | 1.013x |
| new_variations | Backoff + reset | 2,016 | 3,500 | 0 | 1.009x |

## Why a schedule can help or hurt

All methods use the same valid stopping predicate. Checking more often can recognize completion earlier but incurs extra work; checking less often can miss a useful opportunity and expand additional positions. A shorter incumbent may make stopping possible sooner, which motivates the reset variant. That motivation does not guarantee a benefit: a cheaper route can still require further search, and every reset has a cost.

The scheduler uses expansion counts and current incumbent costs only, so runs remain deterministic and it cannot know whether a route will eventually exist. Endpoint bounds are checked before expensive consultations and remain active throughout. A successful frontier check still accounts for all current pairs; early exits and the remembered pair can only make a check inconclusive. Skipping or delaying a check changes when a valid proof is attempted, not the proof itself.

## Original repository map and endpoints

On-demand collision checking, start (5,5), goal (45,25).

| Policy | Expansions | Consultations | Resets | Median search (ms) | Route cost (m) |
|---|---:|---:|---:|---:|---:|
| Octile endpoint | 496 | 0 | 0 | 51.882 | 71.213203 |
| Fixed 1 | 358 | 7 | 0 | 41.253 | 71.213203 |
| Fixed 32 | 384 | 2 | 0 | 44.034 | 71.213203 |
| Backoff | 360 | 2 | 0 | 40.641 | 71.213203 |
| Backoff + reset | 360 | 2 | 0 | 41.304 | 71.213203 |

## Verification and limits

- All 2,800 measured searches matched independent Dijkstra shortest-path costs or no-route outcomes.
- Twelve test methods passed, including direct schedule boundary/cap/reset tests and 400 policy comparisons on 40 random weighted grids in both directions, in addition to the inherited search tests.
- Every measured policy has identical paths and expansion/update/consultation/schedule traces across connection modes. Each policy expands a prefix of endpoint search, and every-expansion checking ends no later than the other policies. All repetitions preserve deterministic counters and routes.
- 160 reachable scenario-policy outputs use 34 distinct grid paths. All distinct paths pass the unchanged grid/analytic-spline validation; identical paths share recorded results. Accepted spline outputs: 160; validated-grid fallbacks: 0.
- Minimum certified body clearance: 1.506078 m against a 1.25 m requirement for the enclosing circle of the 5 x 2.5 m robot.
- Upstream Python files unchanged: True.

This is a small implementation study on one machine. The new variations were not used to tune these rules, but they share the prior artificial-map family and are not evidence of general performance on unrelated environments. No adaptive method is guaranteed to avoid regressions, and small timing differences do not establish superiority. Backoff parameters 8 and 128 were fixed before results, not optimized. This schedule does not use frontier size or measured collision/consultation cost; those would be different algorithms and experiments.

Forty scenarios x five policies x two modes x seven repetitions = 2,800 measured runs, plus one traced warmup and one separate profile per combination. Seed 2026092708. Timing includes initialization, search, consultation, collision checks where applicable, and reconstruction. Common map preparation, oracle, tracing, smoothing, plotting and profiling are excluded. Repetitions quantify timing variability, not additional independent scenarios.

## Files and rerunning

Experiment_plan.md fixes policies and the four new maps. manifest.json stores all cases, map cells, environment and source hashes. raw_runs.json contains each timing and counter record; case_results.json includes medians, quartiles and profiles; trace_verification.json contains consulted expansion numbers, decisions, scheduler reasons and waits; paths_and_splines.json stores exact routes and certified analytic curves. run_assessment.ps1 reruns tests, measurements and reporting into a fresh directory.
