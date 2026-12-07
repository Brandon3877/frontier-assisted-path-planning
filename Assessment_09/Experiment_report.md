# Assessment 09: exact-priority tie-breaking

27 September 2026. Evaluation of a standard queue-ordering choice, with all prior scenarios retained.

## Question and controlled change

When f=g+h is exactly equal, should the planner prefer a larger g (the cost already accumulated from that direction's origin)? We compare this with the existing coordinate order. Primary f is unchanged; this is not weighted A*. Remaining ties use node id, which orders x then y. Forward g starts at the start position; backward g starts at the goal.

The six policies cross coordinate/higher-g ordering with Euclidean endpoint, octile endpoint, and the octile-endpoint/Euclidean-bridge fixed-32 stopping hybrid. The hybrid first consults after finding a route, then every 32 expansions, unless the cheap endpoint bound permits stopping first. Only the stopping decision uses opposite-frontier information. All other rules are fixed.

Higher-g tie-breaking is established practice: [Moving AI Lab explains and illustrates it](https://www.movingai.com/astar.html). An equal f may cover many possible continuations; favoring larger accumulated g can avoid exploring some alternatives before reaching a useful connection. It can also change the chosen route and subsequent collision work, so performance must be measured rather than presumed.

Only EXACT floating-point ties invoke the secondary rule. Mathematically equal costs may differ slightly in machine representation. No rounding or tolerance grouping is added. The global stopping bounds still use the minimum unmodified f and the inherited numerical tolerances.

## Reachable scenarios

Twenty reachable cases are from the original development suite; twelve are variations introduced in Assessment 08. Both sets have already been seen. The latter is not held-out validation for this experiment. Times below are sums of per-case medians from seven shuffled repetitions. Lower is better. Cached mode has already validated connections; on-demand mode performs geometric checks during search and uses cost-first screening. Preparation is outside both timings.

### Original development cases

| Policy | Expansions | Geometry checks | Frontier pairs | Cached ms | On-demand ms | Time / coordinate counterpart |
|---|---:|---:|---:|---:|---:|---:|
| Euclidean endpoint / coordinate | 11,463 | 17,052 | 0 | 52.365 | 1268.534 | 1.000x |
| Euclidean endpoint / higher g | 11,463 | 17,052 | 0 | 52.842 | 1273.515 | 1.004x |
| Octile endpoint / coordinate | 7,419 | 13,171 | 0 | 34.482 | 977.811 | 1.000x |
| Octile endpoint / higher g | 7,253 | 14,443 | 0 | 35.559 | 1073.317 | 1.098x |
| Fixed-32 hybrid / coordinate | 6,792 | 12,510 | 7,147 | 33.227 | 934.875 | 1.000x |
| Fixed-32 hybrid / higher g | 6,620 | 13,877 | 9,152 | 34.907 | 1033.301 | 1.105x |

### Previously seen variations

| Policy | Expansions | Geometry checks | Frontier pairs | Cached ms | On-demand ms | Time / coordinate counterpart |
|---|---:|---:|---:|---:|---:|---:|
| Euclidean endpoint / coordinate | 6,778 | 10,234 | 0 | 30.990 | 760.922 | 1.000x |
| Euclidean endpoint / higher g | 6,778 | 10,241 | 0 | 30.762 | 761.764 | 1.001x |
| Octile endpoint / coordinate | 4,022 | 8,058 | 0 | 19.417 | 587.796 | 1.000x |
| Octile endpoint / higher g | 3,520 | 7,954 | 0 | 18.608 | 582.199 | 0.990x |
| Fixed-32 hybrid / coordinate | 3,828 | 7,834 | 6,652 | 19.369 | 569.821 | 1.000x |
| Fixed-32 hybrid / higher g | 3,325 | 7,761 | 7,933 | 18.322 | 569.880 | 1.000x |

## Fair hybrid comparisons

Compare each hybrid with octile endpoint search using the SAME tie rule. Point-median regression counts and worst observed ratios describe this run, not significance tests or theoretical bounds.

| Group | Hybrid tie | Expansion reduction | On-demand / endpoint | Cached / endpoint | On-demand slower cases | Worst on-demand ratio |
|---|---|---:|---:|---:|---:|---:|
| development | coordinate | 8.5% | 0.956x | 0.964x | 10/20 | 1.050x |
| development | higher_g | 8.7% | 0.963x | 0.982x | 9/20 | 1.068x |
| new_variations | coordinate | 4.8% | 0.969x | 0.998x | 6/12 | 1.035x |
| new_variations | higher_g | 5.5% | 0.979x | 0.985x | 5/12 | 1.032x |

## Tie-rule regressions

Counts compare higher g with coordinate ordering, within the same planner, on reachable cases. Small timing differences may be noise.

| Group | Planner | Slower cases | Worst time ratio |
|---|---|---:|---:|
| development | Euclidean endpoint / higher g | 12/20 | 1.041x |
| development | Octile endpoint / higher g | 16/20 | 1.599x |
| development | Fixed-32 hybrid / higher g | 15/20 | 1.535x |
| new_variations | Euclidean endpoint / higher g | 6/12 | 1.030x |
| new_variations | Octile endpoint / higher g | 8/12 | 1.297x |
| new_variations | Fixed-32 hybrid / higher g | 7/12 | 1.355x |

## Blocked scenarios

There are four blocked cases in each group. No complete route exists, so no policy performs a frontier consultation. Tie ordering can still change route updates and collision checks while exhausting the reachable search regions.

| Group | Policy | Expansions | Geometry checks | On-demand ms | Cached ms |
|---|---|---:|---:|---:|---:|
| development | Euclidean endpoint / coordinate | 2,684 | 4,224 | 314.887 | 11.319 |
| development | Euclidean endpoint / higher g | 2,684 | 4,224 | 316.928 | 11.906 |
| development | Octile endpoint / coordinate | 2,684 | 4,874 | 360.940 | 12.103 |
| development | Octile endpoint / higher g | 2,684 | 5,418 | 406.221 | 12.787 |
| development | Fixed-32 hybrid / coordinate | 2,684 | 4,874 | 359.551 | 12.309 |
| development | Fixed-32 hybrid / higher g | 2,684 | 5,418 | 406.907 | 13.257 |
| new_variations | Euclidean endpoint / coordinate | 2,016 | 3,178 | 240.287 | 8.424 |
| new_variations | Euclidean endpoint / higher g | 2,016 | 3,178 | 238.799 | 8.677 |
| new_variations | Octile endpoint / coordinate | 2,016 | 3,500 | 260.072 | 8.863 |
| new_variations | Octile endpoint / higher g | 2,016 | 4,322 | 321.083 | 9.979 |
| new_variations | Fixed-32 hybrid / coordinate | 2,016 | 3,500 | 261.136 | 8.940 |
| new_variations | Fixed-32 hybrid / higher g | 2,016 | 4,322 | 321.593 | 9.876 |

## Original repository map: (5,5) to (45,25)

| Policy | Expansions | First-route expansion | Geometry checks | On-demand ms | Grid cost m |
|---|---:|---:|---:|---:|---:|
| Euclidean endpoint / coordinate | 536 | 346 | 659 | 53.476 | 71.213203 |
| Euclidean endpoint / higher g | 536 | 346 | 659 | 54.102 | 71.213203 |
| Octile endpoint / coordinate | 496 | 352 | 635 | 51.686 | 71.213203 |
| Octile endpoint / higher g | 496 | 352 | 730 | 57.519 | 71.213203 |
| Fixed-32 hybrid / coordinate | 384 | 352 | 536 | 43.522 | 71.213203 |
| Fixed-32 hybrid / higher g | 384 | 352 | 650 | 52.444 | 71.213203 |

## Explaining the extra work

In the original reachable cases, octile higher-g ordering reduces expansions from 7,419 to 7,253 but increases accepted route updates from 13,740 to 15,159 and geometry checks from 13,171 to 14,443. Cost-first screening discards a neighbor proposal only when it cannot improve the recorded cost. Changing exploration order changes those recorded costs when proposals arrive. Consequently, fewer expansions need not mean fewer accepted proposals or geometric checks.

A separate, untimed trace inspection provides two concrete examples (route_diagnostics.json). On the repository map, the octile policies both expand 496 states and discover their first route at expansion 352. Yet improvements to already discovered directional states rise from 175 to 299 under higher g, while geometry checks rise from 635 to 730. Thus the additional work is not explained by more expansions.

On the open map from (5,5) to (45,25), higher g finds a first route at expansion 55, earlier than coordinate ordering at 92. But that first route costs 49.941125 m, above the final optimum 48.284271 m. It finishes at expansion 107, with 363 geometry checks, compared with 92 expansions and 223 checks for coordinate ordering. Earlier connection is not necessarily earlier completion of the shortest-route search. These are post-measurement illustrations, not additional tuning cases.

The smaller variation suite shows a different balance: octile higher g reduces expansions from 4,022 to 3,520 but geometric checks only from 8,058 to 7,954. This helps explain why its reduction in on-demand time is much smaller than its reduction in expansion count.

## Verification, safety and reproducibility

- All 3,360 measured searches matched independent Dijkstra shortest-grid-route cost or no-route outcome.
- Thirteen test methods passed, including 480 comparisons of all six policies on 40 random weighted graphs in both directions, exact and close-but-unequal priority ordering, coordinate-order compatibility and inherited search checks.
- Connection modes agree on paths and expansion/update/consultation traces within each policy. Each hybrid expands a prefix of its matching endpoint baseline. All repetitions reproduce counters and routes.
- 192 reachable scenario-policy outputs correspond to 65 distinct validated grid paths. Accepted spline outputs: 192; validated-grid fallbacks: 0. Duplicate paths share one recorded validation.
- Minimum certified body clearance: 1.506078 m for the 5 x 2.5 m robot modeled by its enclosing circle, against the required 1.25 m. Analytic cubic B-spline validation and grid fallback are unchanged.
- Upstream Python files unchanged: True.

Forty cases x six policies x two modes x seven repetitions = 3,360 measured searches, plus one traced warmup and one separate profile per combination. Seed 2026092709. Search timing includes initialization, queue operations, consultation, applicable collision checks and reconstruction. Map preparation, oracle, traces, profiles, smoothing and reporting are excluded. Timings from different assessments are not directly compared.

These are small synthetic maps on one machine, with repeated endpoint pairs and previously examined layouts. Repetitions measure timing variability, not independent environmental diversity. Exact-f ordering effects depend on the implementation and floating-point representation. Grid shortest-path agreement is distinct from optimality or vehicle feasibility of the smoothed curve; heading and turning-radius constraints remain outside this enclosing-circle model.

Experiment_plan.md records the protocol. manifest.json records maps, versions and source hashes. raw_runs.json preserves every run; case_results.json includes timing quartiles and counters. trace_verification.json and paths_and_splines.json preserve trace checks and exact curves. audit.json reconciles raw counters, source hashes and historical coordinate controls. run_assessment.ps1 reproduces tests, measurements and reporting into a fresh output folder.
