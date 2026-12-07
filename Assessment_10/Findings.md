# Assessment 10: optimized hybrid implemented and evaluated

We have enough evidence to assemble and evaluate an improved safe-planning package. The implementation is complete and runnable. The new evaluation supports a substantial combined improvement over the simpler reference, while showing that the frontier component's benefit is conditional.

## Implemented configuration

- Octile endpoint priorities: estimate remaining cost using the grid's straight and diagonal moves.
- Coordinate tie-breaking: preserve the existing choice when priorities are equal.
- Cost-first screening: skip geometric checks for connections that cannot improve a recorded route cost.
- Periodic frontier stopping: consult immediately after finding a route, then every 32 expansions; try the cheap endpoint bound first.
- Early rejection and remembered blocking pairs: avoid unnecessary work in unsuccessful consultations without weakening a successful stopping check.
- B-spline smoothing with continuous clearance certification and a validated grid fallback.

The enclosing-circle robot remains 5 x 2.5 m with 1.25 m required body clearance. This integrates the prior H_coordinate policy into a reusable planner; it does not introduce a new heuristic or claim novelty.

## New evaluation

We froze 12 new synthetic layouts and six endpoint pairs per layout before measuring performance. Pair selection used clearance validity and separation, never route existence or measured performance. All 72 cases were retained: 61 reachable and 11 blocked. Four policies, two collision modes and seven repetitions produced 4,032 measured searches.

For reachable cases with geometric checks performed during search:

| Planner | Expansions | Geometry checks | Sum of case-median search times |
|---|---:|---:|---:|
| Controlled Euclidean reference | 13,215 | 41,936 | 3,005.552 ms |
| Euclidean + cost-first screening | 13,215 | 20,143 | 1,512.356 ms |
| Octile + cost-first screening | 5,820 | 12,560 | 929.023 ms |
| Optimized hybrid | 5,820 | 12,560 | 925.860 ms |

Against the controlled Euclidean reference, the complete hybrid reduced expansions by 56.0%, new geometric checks by 70.0%, and aggregate search time by 69.2%. On the 11 blocked cases, it reduced geometric checks by 61.3% and search time by 59.8%, without reducing expansions. The reference is our common stopping engine, not the upstream first-meeting planner. These are search-only comparisons; preparation and smoothing are excluded.

## The important limitation

The frontier component saved **zero additional expansions** beyond the stronger octile baseline on this new suite. Their approximately 0.3% on-demand timing difference is too small to establish a speed benefit, particularly with identical search and collision work. With connections already prevalidated, the hybrid took 6.7% longer on reachable cases.

Why: 41 of 61 reachable cases finished using the inexpensive endpoint condition immediately after the first complete route. The other 20 performed 27 frontier consultations, all unsuccessful. All reachable cases ultimately stopped using the endpoint bound; blocked cases performed no consultations. The earlier development benefits remain real observations, but they did not generalize to these new cases.

This supports an article about integration, component evaluation and conditional benefits. It does not support saying that opposite-frontier information is universally responsible for the package's speedup. Cost-first screening and octile ordering explain the gains here.

## Verification and usable output

All 4,032 results matched independent Dijkstra route costs or no-route outcomes. Thirteen test methods passed. All 240 comparable records across the 40 previous cases preserved paths, costs and counters. All 244 reachable scenario-policy outputs accepted certified splines, representing 112 distinct grid paths. Minimum certified body clearance was 1.285153 m, above 1.25 m. Upstream source files remain unchanged.

The reusable safe_hybrid.py offers one-call planning or preparation followed by repeated queries. On-demand preparation avoids validating every edge in advance. run_demo.py was run successfully on the familiar repository map; both modes returned the same validated route. The demo records preparation, search and curve-validation time separately, and its single-run times are illustrative only.

README.md explains use. Experiment_report.md contains the complete results and limitations. comparison_summary.png and suite_overview.png show the measurements and layouts. demo/safe_hybrid_demo.png shows the integrated output and enclosing-circle clearance model.

## Recommended writing decision

Keep this frozen hybrid candidate and the optimized octile baseline in the article. Report the large combined improvement and the frontier component's limited generalization separately. More tuning is not necessary to claim a working optimized package; stronger claims about a generally superior hybrid would require further independent evidence. Do not retune on these results and call the same cases unseen again.
