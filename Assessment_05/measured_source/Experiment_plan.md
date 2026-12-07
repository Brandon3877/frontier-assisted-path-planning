# Assessment 05: stopping-only consultation and early exit

Protocol fixed 27 September 2026 before inspecting comparative results.

Question: Can replacing complete per-node frontier scores with an equivalent stopping predicate reduce work and time without changing explored positions, stopping decisions or routes?

Methods: endpoint control; for each interval k=1 and k=32, four consultation implementations:
1. scores: inherited full per-node forward/backward scores, batches of 128 forward positions, all pairs;
2. bound: only global stopping bounds, same batches of 128, all pairs;
3. early: bound-only scan in fixed batches of 8 forward positions, abort after a batch makes BOTH directional global bounds unable to justify stopping;
4. witness: early scan plus first re-evaluating the last pair that blocked BOTH bounds, if still on both current frontiers, with fresh g costs and incumbent U.

These intervals represent a high-consultation-overhead setting and the prior practical setting. Batch sizes are fixed, not tuned to these results. One batch evaluates all pairs in that batch, even if its first pair would suffice; pair counters count computed distances, including witness rechecks and any duplicated evaluation during a subsequent full scan. Retain sorting for the main scans. A successful check always accounts for all pairs. A witness can only establish that this particular check cannot justify stopping; it does not establish a shorter feasible route. In exact arithmetic LF=LB=min[gF(u)+d(u,v)+gB(v)]. Keep both floating-point addition orders and the original U <= max(LF,LB)+1e-10 predicate for numerical equivalence.

Search remains Euclidean endpoint ordered, alternates directions with the same tie breaks, uses the same first-route consultation and k-expansion schedule, and checks the cheap endpoint bound first. No changes to collision check ordering, octile distance, robot shape, smoothing or adaptive scheduling in this experiment. Those are separate proposed directions.

The six maps, four pairs per map, robot 5x2.5 m, enclosing circle and 1.25 m clearance remain unchanged. Compare both cached and on-demand connections. Re-run all controls alongside candidates. 24 scenarios x 9 methods x 2 modes x 7 repetitions = 3024 measured searches, shuffled per repetition with seed 2026092705; one warmup and one separate profile run per combination. Common map preparation, oracle, trace validation, smoothing and plots are excluded from search time. Setup, consultation, search and reconstruction are included.

Before timing, assert exact expansion sequence, consultation expansion/decision/incumbent sequence, path and search-work agreement with scores at the same interval for every scenario and mode. Validate every measured route cost with independent Dijkstra, assert paths and deterministic counters equal the representative run. Check random weighted graphs, direct synthetic frontier snapshots, boundary rounding, stale witnesses, changed g costs, changed incumbent, identical endpoints, disconnected cases and nonoptimal first connection. Validate the final B-spline and full route clearance for each distinct representative grid path; identical paths share that result transparently.

Primary outputs: per-scenario timing median and quartiles, ratios relative to the same-interval scores control, pair evaluations, full potential pairs, early rejections, complete scans, witness hits and consultation time from separate profiling. Report reachable and blocked cases separately and both intervals even when unfavorable. Raw times, source hashes, unchanged upstream hashes, traces or their digests, paths, smoothing outcomes and reproducible runner are retained. Repeated timings are not independent maps. This reused development suite is not external validation, and small runtime differences are not significance claims.
