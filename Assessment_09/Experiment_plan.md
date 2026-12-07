# Assessment 09: priority tie-breaking sensitivity

Fixed 27 September 2026 before comparative results.

Question: Does preferring larger accumulated g when f=g+h ties improve the baseline, and does periodic frontier stopping retain a benefit after applying the same tie rule to both baseline and hybrid?

Six policies: Euclidean endpoint with coordinate or higher-g tie breaking; octile endpoint with coordinate or higher-g tie breaking; octile-endpoint/Euclidean-bridge fixed-32 hybrid with coordinate or higher-g tie breaking. The hybrid retains remembered-pair-first consultation and checks immediately after first route discovery, then every 32 expansions. Adaptive schedules are not used. Comparing E versus O with both tie rules helps distinguish heuristic choice from equal-priority ordering.

Coordinate order is the existing lexicographic grid position order (node ids enumerate x then y). Priorities now have a common four-component tuple (f, tie, node, g_snapshot), with tie=0 for coordinate and tie=-g for higher-g. The added common tuple field preserves previous coordinate decisions. Larger g is preferred ONLY when f is exactly equal in floating-point representation; no f weighting, rounding or epsilon bucketing is introduced. Node id breaks remaining ties. Stale heap entries are checked against the current g and OPEN set using the new tuple positions. The stopping bound always uses the minimum unmodified f. Each direction's g is measured from its own origin.

Larger-g tie breaking is a standard heuristic-search implementation choice; see Nathan Sturtevant's Moving AI Lab explanation at https://www.movingai.com/astar.html. No novelty claim. Mathematically equal path costs can differ slightly in floating-point representation; this experiment deliberately retains the existing numerical representation and changes only the secondary key.

Use all 40 scenarios from Assessment 08, with groups kept separate: 24 original development cases and 16 variations introduced in Assessment 08. Both groups have now been seen, so the latter is NOT held-out data for this experiment. Thirty-two cases are reachable and eight are blocked. No maps or endpoint pairs are changed or dropped. All controls are remeasured.

Same 5 x 2.5 m enclosing-circle robot and 1.25 m clearance; same graph, movement costs, collision evaluator, per-run cache, smoothing and continuous validation. On-demand mode uses cost-first screening; cached mode retains its existing loop. Six policies x 40 cases x two modes x seven repetitions = 3360 measured searches. One traced warmup and one separate profile per combination; timing order shuffled per repetition with seed 2026092709.

Measure expansions, first-route discovery, further expansions, accepted route updates, new geometry checks, frontier work, median/quartile runtime, smoothed-path acceptance and length. Compare higher-g with coordinate within each policy; compare the hybrid with the endpoint using the SAME tie rule. Report blocked and reachable cases separately and each layout group separately. Show per-case regressions and worst observed timing ratios without treating small differences as statistically significant.

Every measured result must match independent Dijkstra cost/no-route outcome. Connection modes must agree within each policy on paths and expansion/update/consultation traces. Each hybrid must follow a prefix of its matching endpoint exploration. Different tie rules may produce different optimal routes and curves. Test queue primary/secondary/tertiary order, close-but-unequal priorities, stale entries through weighted graphs, exact prefix behavior, and cost agreement. Validate each distinct grid route/spline, retaining fallback if needed. Repetitions must reproduce counters and paths. Common map preparation, oracle, trace checking, smoothing and reporting are outside search timing; initialization, queue work, checks and reconstruction are inside.

No tuning or case removal after results; no universal superiority claim. This is a sensitivity/stronger-baseline assessment within the article's existing implementation study.
