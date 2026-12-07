# Opposite-frontier information: controlled experiment

26 September 2026. A small implementation study; no new-algorithm or universal performance claim.

## Result

All 1,008 measured searches agreed with an independent Dijkstra calculation: the same minimum grid-route cost in each of 20 reachable scenarios, and no route in each of 4 blocked scenarios. Repetitions measure timing variability, not additional independent maps.

The tables below describe this implementation with fully refreshed frontier priorities and stopping bounds. Lower work and runtime are better.

With on-demand collision checks, the discovered-cost frontier version changed total search expansions by -42.2% and aggregate runtime by -7.6% relative to endpoint distance. This supports examining a conditional computation tradeoff, not assuming a general speed improvement.

## Reachable scenarios: search work

| Method | Total expansions | Change from endpoint | Scenarios with fewer expansions | Extra frontier distance evaluations |
|---|---:|---:|---:|---:|
| Straight-line endpoint | 11,463 | +0.0% | —/20 | 0 |
| Frontier geometry (user formula) | 8,403 | -26.7% | 17/20 | 8,832,141 |
| Frontier + discovered cost | 6,622 | -42.2% | 17/20 | 6,991,576 |

An expansion processes a grid position and examines its neighboring connections. A position processed more than once is counted more than once. Expansion counts are identical between the two connection-check conditions.

## Reachable scenarios: measured search time

Each entry uses the median of seven timings per scenario. The mean below is the mean of those 20 scenario medians. The overall time ratio is the sum of scenario medians divided by the corresponding endpoint sum; it is not the mean of per-scenario ratios.

| Connection checks | Method | Mean scenario median (ms) | Overall time ratio | Faster scenarios | Geometric-mean ratio |
|---|---|---:|---:|---:|---:|
| Already cached | Straight-line endpoint | 2.410 | 1.000× | —/20 | 1.000× |
| Already cached | Frontier geometry (user formula) | 15.892 | 6.595× | 0/20 | 6.189× |
| Already cached | Frontier + discovered cost | 12.469 | 5.174× | 0/20 | 4.957× |
| During search | Straight-line endpoint | 111.044 | 1.000× | —/20 | 1.000× |
| During search | Frontier geometry (user formula) | 122.490 | 1.103× | 2/20 | 1.102× |
| During search | Frontier + discovered cost | 102.658 | 0.924× | 15/20 | 0.945× |

A ratio below 1 means faster than the straight-line endpoint estimate. Ratios above 1 mean slower. Per-scenario timing quartiles, expansions, evaluation counts, and separate profiling measurements are in `case_results.json`. Every individual measured run is in `raw_runs.json`.

## Original repository map, original start and goal

| Method | Expansions | Grid cost (m) | Cached search median (ms) | On-demand median (ms) | Final smoothing outcome |
|---|---:|---:|---:|---:|---|
| Straight-line endpoint | 536 | 71.213203 | 2.037 | 91.904 | validated_b_spline |
| Frontier geometry (user formula) | 390 | 71.213203 | 10.324 | 98.718 | validated_b_spline |
| Frontier + discovered cost | 258 | 71.213203 | 6.576 | 71.551 | validated_b_spline |

These timings should not be compared directly with Assessment 02: the present runner uses different search management, complete shortest-path termination checks, and defined connection caching.

## Blocked cases

| Connection checks | Method | Total expansions, 4 cases | Mean scenario median (ms) | Time ratio |
|---|---|---:|---:|---:|
| Already cached | Straight-line endpoint | 2,684 | 2.570 | 1.000× |
| Already cached | Frontier geometry (user formula) | 2,684 | 23.140 | 9.006× |
| Already cached | Frontier + discovered cost | 2,684 | 23.219 | 9.036× |
| During search | Straight-line endpoint | 2,684 | 177.114 | 1.000× |
| During search | Frontier geometry (user formula) | 2,684 | 204.354 | 1.154× |
| During search | Frontier + discovered cost | 2,684 | 201.409 | 1.137× |

These cases are reported separately rather than removed or pooled with successful queries.

## Smoothing and clearance

| Method | B-spline accepted | Validated grid fallback |
|---|---:|---:|
| Straight-line endpoint | 20/20 | 0/20 |
| Frontier geometry (user formula) | 20/20 | 0/20 |
| Frontier + discovered cost | 20/20 | 0/20 |

Every final path retained the required 1.25 m geometric clearance under the enclosing-circle model. The smallest conservative body-clearance bound among final outputs was 1.506078 m. Smoothing and its continuous validation were applied after the timing experiment and excluded from search timings. Grid path length equality does not imply identical curves or identical smoothed lengths.

## What was held constant

- Robot: 5 m by 2.5 m rectangle enclosed in a circle of radius 2.795084972 m; clearance 1.25 m; grid scale 1 m; obstacle cells are solid unit squares.
- Six map layouts and four fixed endpoint pairs per layout; no scenario was dropped based on its result.
- Eight movement directions, original conservative blocked-corner rule, and exact segment-to-obstacle clearance checks.
- Alternating forward/backward expansions; forward first; coordinate tie-breaking; relaxation and reopening of improved positions.
- A first meeting only supplies a complete-route candidate. All methods stop when the best known route cost is no greater than a valid global lower bound, or when a frontier empties.
- Independent Dijkstra cost verification on every measured run, and unchanged B-spline generation plus geometric validation afterwards.

The endpoint method uses fixed Euclidean endpoint priorities and heap queues. Frontier geometry uses min[d(opposite root, v)+d(u,v)]. Frontier + discovered cost uses min[g_opposite(v)+d(u,v)]. The complete current opposite OPEN set is used, not all discovered positions and not a selected subset. One pairwise pass recalculates priorities in both directions before every expansion and termination check. NumPy evaluates these distances in batches; no spatial index, approximation, or stale-priority policy is used.

Frontier information is credited in both selection and stopping. For the frontier variants, the minimum refreshed priority gives a global lower bound because an undiscovered optimal route must still have an optimal-prefix/suffix pair on the complete frontiers. The geometric formulation is bounded by replacing a known prefix/suffix cost with a smaller straight-line estimate. This does not claim that either dynamic h is an admissible endpoint heuristic at every individual node. See `Experiment_plan.md` and `search_core.py` for the complete control rule.

The cached condition reuses a prevalidated adjacency list. The on-demand condition performs segment-clearance calculations when each candidate undirected connection is first encountered in a run, caching the result for that run. Both reuse inflated feasible grid positions. Map preparation is recorded separately; it is not included in reported search time. A separately prepared validated graph supplies the oracle but is not queried for edge validity during on-demand search.

## Timing and verification

There were 24 scenarios × 3 methods × 2 conditions × 7 measured repetitions = 1,008 measured runs, plus one warmup and one separately instrumented profiling run for each of the 144 combinations. Run order was shuffled with seed 20260926. Primary timings include search setup, selection, stopping checks, path reconstruction, and on-demand geometry where applicable. They exclude plotting, smoothing, oracle computation and common map preparation.

Six test methods passed, including 120 comparisons against Dijkstra on 20 random weighted graphs in both directions, plus original-map checks in both connection conditions, same-endpoint behavior, first-connection handling, and the user's numerical example. The weighted tests exposed a result-accounting issue during development (geometric length used instead of weighted cost); it was corrected before the measured experiment. All final measured paths matched the independent oracle, and all returned paths were subsequently checked for continuous segment clearance.

The separate profile records selection/dynamic-rescoring time and geometry time. These are diagnostic measurements, not the primary timing samples. Selection timing excludes fixed-bound heap maintenance elsewhere in the loop, so it should not be interpreted as an exhaustive breakdown of all heuristic-related overhead.

Environment: Python 3.10.11, NumPy 2.2.6, SciPy 1.15.3, Matplotlib 3.10.8. Upstream Python sources unchanged: True. Source hashes, map cells, endpoints, configuration and run-order seed are preserved in `manifest.json`.

## Initial pilot retained as a sensitivity record

The first protocol kept endpoint-only stopping bounds for all variants and used frontier information only to choose nodes. Before inspecting comparative statistics, the protocol was refined to let frontier information also strengthen the stopping bound. The six completed initial repetitions (864 runs) and their source/plan/manifest remain in `pilot_endpoint_guard`; they are not pooled with the primary results. This avoids silently discarding the design history.

| Initial pilot, reachable cases | Method | Expansion change | Overall time ratio |
|---|---|---:|---:|
| cached_connections | Straight-line endpoint | +0.0% | 1.000× |
| cached_connections | Frontier geometry (user formula) | +66.2% | 11.289× |
| cached_connections | Frontier + discovered cost | +66.5% | 13.197× |
| on_demand_checks | Straight-line endpoint | +0.0% | 1.000× |
| on_demand_checks | Frontier geometry (user formula) | +66.2% | 1.457× |
| on_demand_checks | Frontier + discovered cost | +66.5% | 1.504× |

## Interpretation limits and use in the article

This experiment measures a concrete tradeoff in a small collection of artificial maps, on one computer and with one explicit refresh policy. It does not establish that opposite-frontier methods are generally faster or slower. Other data structures, update policies, map scales, collision-check costs and search-control algorithms can change the tradeoff. The primary experiment changes how both priority and termination use information; it is not a pure node-order-only comparison. The retained pilot isolates that distinction more narrowly.

The baseline is Euclidean endpoint distance. A stronger inexpensive fixed-grid heuristic, such as the shortest unobstructed eight-direction grid distance, was not included. The results therefore do not establish the best available heuristic. Runtime changes should not be attributed to improved path quality: all grid-route costs were equal to the same oracle for each scenario.

For the article, report the actual savings in expansions alongside runtime and distance-evaluation counts, state the caching condition, include the blocked cases, and retain the physical-clearance validation. The result can support an implementation-and-evaluation conclusion even when a proposed heuristic does not pay for its extra work. It does not establish algorithmic novelty. The initial pilot also shows that the primary improvements cannot be attributed to replacing h alone: using frontier information in the stopping bound materially changed the outcome.

Related work discussed before the experiment: [A*-Connect](https://www.cs.cmu.edu/~venkatrn/papers/icra16b.pdf) and [Front-to-Attractors](https://arxiv.org/html/2606.07047v2). Our runner is not a reproduction of those algorithms.

## Files and rerunning

Working copy: `<original-article-workspace>\Assessment_03`.

`run_assessment.ps1` runs verification, the primary comparison, and this report generator into a new `rerun` folder. `comparison_summary.png` gives aggregate results; `scenario_runtime_ratios.png` shows individual cases; `maps_and_paths.png` shows all layouts. `path_*.json` records grid routes and accepted analytic splines. The original reference repository is required at its existing location.
