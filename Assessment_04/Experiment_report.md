# Assessment 04: periodic frontier stopping checks

27 September 2026. A controlled follow-up on the same development scenarios; an evaluation of this implementation, not a novelty or general superiority claim.

## Question and answer

Checking every 32 expansions after an initial check at first route discovery changed expansions by -25.2%, used 97.1% fewer frontier pair evaluations than the full-frontier control, and had runtime ratios 0.844x (cached) and 0.938x (on demand) relative to endpoint. Ratios below 1 mean less time. This recovers some, not all, of the full-frontier expansion benefit. Intervals 8 and 128 also illustrate the tradeoff; none is declared universally best. All intervals were fixed before inspecting results.

## Reachable scenarios: search work and time

Twenty reachable scenarios; seven timed repetitions per case, method and connection mode. Time ratio is the sum of per-case timing medians divided by the corresponding endpoint sum. It is not the mean of case ratios.

| Method | Expansions | Change | Frontier pair evaluations | Consultations | Cached time ratio | On-demand time ratio | Faster on-demand cases |
|---|---:|---:|---:|---:|---:|---:|---:|
| Endpoint | 11,463 | +0.0% | 0 | 0 | 1.000x | 1.000x | —/20 |
| Full frontier | 6,622 | -42.2% | 6,991,576 | 6,642 | 5.315x | 0.929x | 12/20 |
| Periodic 1 | 8,405 | -26.7% | 5,460,883 | 1,511 | 2.697x | 0.967x | 15/20 |
| Periodic 8 | 8,439 | -26.4% | 708,050 | 208 | 1.060x | 0.933x | 16/20 |
| Periodic 32 | 8,575 | -25.2% | 199,885 | 69 | 0.844x | 0.938x | 15/20 |
| Periodic 128 | 9,087 | -20.7% | 70,735 | 34 | 0.845x | 0.945x | 14/20 |

## Why work can be saved

The periodic methods preserve the endpoint priority, tie breaks, alternating direction, relaxations and connection updates. Their expansion sequence is an exact prefix of endpoint search. Only termination can occur earlier. Therefore their first complete route is found at the same expansion and with the same cost as endpoint search; this was checked on every scenario. They cannot save expansions before that first route. Skipping an expensive bound check cannot create a premature acceptance: the ordinary cheap endpoint stopping bound remains active.

| Method | Expansions after first route, summed over 20 cases | Cases stopped by frontier bound | New connection checks, on demand |
|---|---:|---:|---:|
| Endpoint | 4,552 | 0/20 | 31,285 |
| Full frontier | 174 | 20/20 | 25,119 |
| Periodic 1 | 1,494 | 17/20 | 28,938 |
| Periodic 8 | 1,528 | 17/20 | 29,004 |
| Periodic 32 | 1,664 | 17/20 | 29,246 |
| Periodic 128 | 2,176 | 17/20 | 29,598 |

Endpoint search spent 4,552 of 11,463 expansions after discovering its first route. This is a hard ceiling on what these after-discovery-only policies can save on these runs.

The first endpoint-discovered route was already optimal in 16/20 reachable cases, but the search could not assume this in advance. In 8/20 cases, the first full-frontier consultation certified termination immediately. Finding a route and certifying its optimality are empirically distinct here.

A consultation uses the minimum of gF(u) + Euclidean(u,v) + gB(v) over the complete current forward and backward OPEN sets. Until a shortest route has been discovered, an optimal prefix/suffix pair remains represented on the frontiers, so this minimum cannot exceed the optimum while the incumbent is suboptimal. We stop only when the best discovered complete-route cost is no greater than a valid bound (within the stated numerical tolerance). Individual frontier h values are not asserted to be ordinary admissible endpoint heuristics. See Experiment_plan.md for the argument and implementation constraints.

Periodic 1 checks every expansion after the first route. Periodic 8, 32 and 128 check immediately after first route discovery and then after that many additional expansions. All skip the consultation if the cheap bound has already justified termination. An empty frontier also ends search. Each consultation recomputes the full current pair set; no sampled subsets or stale bounds are used.

## Original repository map, original endpoints

| Method | First route at expansion | Total expansions | Checks of frontier bound | Grid cost (m) | Cached median (ms) | On-demand median (ms) |
|---|---:|---:|---:|---:|---:|---:|
| Endpoint | 346 | 536 | 0 | 71.213203 | 2.063 | 96.734 |
| Full frontier | 257 | 258 | 259 | 71.213203 | 7.335 | 75.238 |
| Periodic 1 | 346 | 346 | 1 | 71.213203 | 1.515 | 93.222 |
| Periodic 8 | 346 | 346 | 1 | 71.213203 | 1.559 | 92.475 |
| Periodic 32 | 346 | 346 | 1 | 71.213203 | 1.454 | 89.133 |
| Periodic 128 | 346 | 346 | 1 | 71.213203 | 1.526 | 93.793 |

## No-route cases and all-case totals

All four disconnected cases are retained. Since no incumbent route exists, periodic methods perform zero frontier consultations and exactly the same expansion work as endpoint. Small timing differences there reflect control overhead and measurement variability, not avoided exploration.

| Method | Blocked expansions | Blocked cached ratio | Blocked on-demand ratio | All 24 cases on-demand ratio |
|---|---:|---:|---:|---:|
| Endpoint | 2,684 | 1.000x | 1.000x | 1.000x |
| Full frontier | 2,684 | 9.055x | 1.132x | 0.979x |
| Periodic 1 | 2,684 | 1.023x | 0.997x | 0.975x |
| Periodic 8 | 2,684 | 1.033x | 0.988x | 0.947x |
| Periodic 32 | 2,684 | 1.053x | 0.987x | 0.950x |
| Periodic 128 | 2,684 | 1.019x | 0.982x | 0.954x |

## Variation across layouts

Ratio of summed per-case medians for on-demand checks; each row has four start/goal pairs. Below 1 is faster.

| Layout | Full frontier | Periodic 1 | Periodic 8 | Periodic 32 | Periodic 128 |
|---|---:|---:|---:|---:|---:|
| open | 1.020x | 1.247x | 1.025x | 0.998x | 0.980x |
| repository | 0.862x | 0.911x | 0.916x | 0.913x | 0.980x |
| top_passage | 0.897x | 0.923x | 0.934x | 0.935x | 0.931x |
| two_passages | 0.975x | 0.909x | 0.892x | 0.899x | 0.885x |
| alternating_walls | 0.916x | 0.929x | 0.921x | 0.954x | 0.963x |
| blocked | 1.132x | 0.997x | 0.988x | 0.987x | 0.982x |

## Correctness, clearance and reproducibility

- All 2,016 measured runs matched independent Dijkstra shortest-path costs or its no-route outcome.
- Eight test methods passed, including 240 weighted-graph oracle comparisons, 80 hybrid expansion-prefix comparisons, nonoptimal-first-connection behavior, identical endpoints, disconnected graphs and cached/on-demand agreement.
- The run additionally checked matching first-route discovery and no-more-than-endpoint expansions for every periodic method and scenario. Deterministic counters and paths were checked across repetitions.
- All reachable outputs were passed through the unchanged B-spline and continuous-clearance validation workflow. Accepted splines: Endpoint 20/20, Full frontier 20/20, Periodic 1 20/20, Periodic 8 20/20, Periodic 32 20/20, Periodic 128 20/20.
- Minimum certified body-clearance lower bound: 1.506078 m (requirement 1.25 m). The 5 x 2.5 m robot still uses its enclosing-circle model.
- Upstream repository Python files unchanged: True.
- Controls were remeasured alongside hybrids. 24 cases x 6 methods x 2 modes x 7 repetitions = 2,016 measured runs, plus one warmup and one separate profiling run per combination. Run order seed: 20260927.
- Timings include setup, search, any on-demand edge geometry, and path reconstruction; exclude shared map/geometry preparation, independent oracle, smoothing, plotting and profiling. The cached condition uses prepared valid connections. The on-demand condition checks each encountered undirected candidate connection once per run and caches it.
- raw_runs.json preserves every timed repetition; case_results.json includes medians, quartiles, work counters and separate profiles. manifest.json contains scenarios, robot parameters, environment and source hashes. The plan fixes the tested intervals. Per-path JSON files retain grid routes and accepted analytic splines.

## Interpretation limits

These are small, reused development maps on one computer, not held-out evidence. Timing repetitions do not increase the number of independent scenarios. The best measured interval on this suite is not necessarily best elsewhere. A future adaptive rule needs independently specified triggers and evaluation on additional maps.

In particular, all four periodic variants perform identical work on the original map and endpoint pair, but their timing medians differ. Those differences cannot be attributed to the interval; they illustrate run-to-run timing variability. Small differences between aggregate timings also should not be treated as statistically established rankings. No formal significance claim is made.

The full-frontier control changes both search ordering and stopping; periodic methods change stopping only. Even identical expansion counts do not imply identical route geometry or smoothing. Cached results exclude the cost of preparing the graph, so those ratios describe the search phase only. The new implementation retains the prior full pairwise routine, computing both score arrays at each consultation; a specialized bound-only evaluator could be cheaper and has not been implemented or timed.

The baseline still uses Euclidean endpoint distance, rather than a stronger inexpensive eight-direction-grid heuristic. This experiment does not establish superiority over the best grid planner or a novel search algorithm. No adaptive map classification, rectangle-heading model or other engineering was added.

## Run again

Use run_assessment.ps1 to execute tests, the fixed experiment and report generation into a new rerun directory. The reference repository must remain available at the path configured in circle_planner.py.
