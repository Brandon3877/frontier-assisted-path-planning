# Assessment 09 findings

Completed 27 September 2026. Higher-g tie-breaking is not a consistent improvement in this bidirectional, clearance-checking implementation. Retain coordinate ordering as the working reference and report higher-g ordering as a sensitivity experiment.

## What changed

When two queue entries have exactly the same f=g+h, the alternative prefers the entry with larger accumulated g from its own search origin. Primary f, edge costs, endpoint bounds, collision rules and spline validation are unchanged. We tested Euclidean endpoint, octile endpoint and fixed-32 hybrid with both tie rules. This is an established queue-ordering choice, not a novelty claim.

## Reachable results

Changes below compare higher g with coordinate ordering in the same planner. Time is the sum of seven-run per-case medians with collision checks performed during search.

| Cases | Planner | Expansions | Geometric checks | Search time |
|---|---|---:|---:|---:|
| Original 20 | Octile endpoint | -2.2% | +9.7% | +9.8% |
| Original 20 | Fixed-32 hybrid | -2.5% | +10.9% | +10.5% |
| Previously seen 12 variations | Octile endpoint | -12.5% | -1.3% | -1.0% |
| Previously seen 12 variations | Fixed-32 hybrid | -13.1% | -0.9% | approximately unchanged |

Euclidean endpoint expansion counts did not change in either group. Its timing differences were small. Higher g increased octile on-demand time on blocked cases by approximately 12.5% in the original group and 23.5% in the variations. Both tie rules exhausted the same number of states in each blocked group; extra geometric checks explain much of the difference.

Against an octile baseline with the SAME tie rule, the hybrid reduced aggregate on-demand time by 4.4% and 3.1% across the original and variation groups with coordinate ordering. With higher-g ordering, reductions were 3.7% and 2.1%. These are modest aggregate differences, not uniform per-case gains or statistical significance claims. Coordinate hybrid point medians were slower on 10/20 original and 6/12 variation cases; higher-g hybrid was slower on 9/20 and 5/12. Timing noise can change such counts near equality.

## Why this matters

The planner's work includes exploring positions, updating tentative routes, checking geometry and consulting frontiers. Reducing one count does not guarantee reducing the total cost.

On the original repository case, both octile tie rules expanded 496 states. Higher g increased improvements to already discovered directional states from 175 to 299 and geometric checks from 635 to 730. A directional state is a position associated with either forward or backward search. Different discovery order changes whether a proposed connection can improve its recorded route cost, and therefore whether cost-first screening can avoid checking its geometry.

On the open-map diagonal case, higher g found a complete route earlier (expansion 55 versus 92), but its first route was longer than optimal. It needed 107 expansions to finish; coordinate ordering finished at 92. Finding a route early and establishing the shortest route are different milestones.

## Verification

- 3,360 measured runs; every shortest-route/no-route result agreed with independent Dijkstra search.
- Thirteen test methods passed; 480 additional six-policy weighted-graph comparisons were included.
- All 208 comparable historical coordinate-control records preserved their deterministic work counters and route costs.
- All 192 reachable scenario-policy outputs accepted the validated spline, covering 65 distinct grid paths. Minimum certified enclosing-circle body clearance was 1.506078 m, exceeding 1.25 m.
- Raw counters reconcile with reported records; timed source and protocol hashes match; upstream Python files remain unchanged.

## Implication for the article

Keep the octile endpoint planner and fixed-32 hybrid with coordinate ties as the working comparison. This assessment strengthens the evaluation by documenting a plausible alternative that did not improve overall performance consistently. It supports the article's central lesson that search effort must be evaluated together with collision-check and consultation costs.

Before adding more adaptive rules, freeze the implementation and evaluate these selected methods on a genuinely unseen, predeclared set of maps and endpoint pairs. Both scenario groups used here have now been examined; neither should be presented as held-out validation. Preserve blocked cases and regressions. The result remains an implementation study on synthetic maps, not evidence of universal speed superiority or vehicle-heading feasibility.

See Experiment_report.md for full tables and comparison_summary.png for the figure. Experiment_plan.md and run_assessment.ps1 document the protocol and rerun procedure.
