# Assessment 06: interpretation

Testing whether a proposed move improves the stored route cost before checking collision geometry produced a substantial improvement in on-demand planning on this suite. It preserves the explored positions, accepted route updates, frontier consultation decisions, final routes and physical clearance.

Across 20 reachable cases, new geometry evaluations decreased by 45.5% for endpoint search, 54.0% for the every-expansion hybrid and 53.9% for the interval-32 hybrid. Search time decreased by 43.9%, 52.1% and 52.4%, respectively, against each policy's original geometry-first evaluation order. All 20 cases improved for each policy. These ratios use sums of seven-run per-case medians, with controls remeasured in the same session.

This improvement is additional to the previous stopping-check optimization. It changes the cost of exploring a position, not the number of explored positions. For example, the interval-32 hybrid still expands 8,575 positions across reachable cases, but new geometry checks fall from 29,246 to 13,476. Cache lookups also fall from 61,564 to 13,882. New geometry savings must not be conflated with avoiding already-cached checks.

Both hybrids remain faster than endpoint search after applying the optimization fairly to all three policies: the cost-first every-expansion hybrid uses 0.788 times the optimized endpoint time, and interval 32 uses 0.789 times. These two hybrid aggregate times are effectively tied for interpretation purposes; do not declare one superior from that small difference. The geometry work saved by avoiding proposals now depends more closely on accepted route updates, and the hybrid's earlier stopping retains a measured benefit even with the faster baseline.

On the original map and endpoints, interval-32 hybrid search falls from 90.080 ms to 40.727 ms while retaining 346 expansions and the same 71.213203 m grid route. Geometry checks fall from 1,125 to 496. Optimized endpoint search takes 55.071 ms on that case.

All four disconnected cases also benefit: new geometry checks fall from 9,880 to 4,224 across the four cases; on-demand time falls approximately 55–56%. No frontier consultations are needed in these no-route cases.

The cached-connection condition does not benefit: it has no geometric calculations to eliminate. The cost-first implementation measured 3.4–5.4% slower there. This includes the branch/counter bookkeeping of the tested implementation; it is not an inherent lower bound on overhead. Keep the geometric-workload distinction explicit rather than claiming a universal speed improvement.

All 2,016 measured runs agree with Dijkstra. Twelve test methods passed, including invalid improving shortcuts and an edge skipped in one direction but later checked in the opposite direction. All 120 reachable scenario-policy-order outputs use 30 distinct paths whose B-splines retain a certified body-clearance lower bound of at least 1.506078 m, exceeding the required 1.25 m. The reference repository is unchanged. Mode- and order-specific counters were audited directly against raw records; 144 geometry-first control records retain the previous assessment's work counts.

The result supports retaining cost-first screening for on-demand collision checking, applied equally to the baseline and hybrid. It is an implementation optimization in the current static distance-only graph. The octile baseline and evaluation on additional maps remain necessary before broader comparisons. Obstacle filtering, adaptive scheduling and the rectangular heading model were not added.
