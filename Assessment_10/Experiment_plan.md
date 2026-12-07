# Assessment 10: frozen optimized hybrid integration

Fixed 27 September 2026 before constructing comparative results on this suite. This is an integration and evaluation candidate, not a novel search algorithm or a guarantee of speed superiority.

## Selected implementation

Use octile endpoint f=g+h ordering, coordinate ties, alternating forward/backward expansion, strict relaxation with reopening, and the existing valid global stopping bounds. Use Euclidean bridges only for complete-frontier stopping consultations, immediately after a first complete route and every 32 expansions afterward. Check the inexpensive endpoint bound first. An unsuccessful consultation exits on a blocking pair, remembering that pair to try first next time. A successful consultation still accounts for all frontier pairs. No higher-g ties, adaptive intervals, heuristic switching, map-solvability predictions or post-result tuning.

Use the 5 x 2.5 m robot's enclosing circle and 1.25 m body clearance, unit-square obstacles, eight-direction unit grid, conservative corner rule, exact segment/square checks, original cubic B-spline approximation and continuous curve certification with grid fallback. Heading/steering constraints remain outside this model.

Four policies isolate integration steps: E_reference is the controlled Euclidean endpoint engine with geometry-first checks; E_screened changes only to cost-first screening; O_screened adds octile endpoint distance; H_optimized adds periodic early-exit/remembered-pair frontier stopping. All coordinate ties and common termination rules are identical. E_reference is NOT the original upstream first-meeting algorithm. In cached mode all use geometry-first iteration over prevalidated adjacency; the E policies are algorithmically identical there, providing a timing-noise control. In on-demand mode only E_reference retains geometry-first checks. All use per-search collision caching.

## Unseen evaluation procedure

Twelve layouts in policies.py: horizontal_left, horizontal_right, short_column, twin_islands, elbow, open_u, offset_bars, sealed_horizontal, sealed_column and three scattered-rectangle layouts with seeds 171,389,641. All occupy the same 51 x 31 domain. The nine structured layouts and three generated layouts form separately reported groups. This extends the same synthetic map family, not an external benchmark.

For each map choose six distinct ordered pairs of valid free grid nodes using random.Random(2026092710+layout_index), requiring straight-line separation >=20 grid units. Select using node validity and separation only; never inspect connectivity, path costs or planner performance to select pairs. Keep all 72 cases, including disconnected cases and same-component pairs on a map that also has a sealed divider. Do not assume outcomes from map names. If pair selection is impossible, fail rather than silently replace a map. Save exact maps/endpoints before computing oracle outcomes. These cases are not used for parameter tuning; any later changes require separate validation.

Four policies x 72 cases x two connection modes x seven repetitions = 4032 measured searches. One traced warmup and one separate profile per combination. Randomize each repetition using seed 2026092710. Search timing includes initialization, search, applicable collision/consultation work and reconstruction. Common map preparation, oracle, traces, profiles, spline validation and reporting are excluded. This isolates planning effort, not total application latency.

## Checks and interpretation

Every result must match independent Dijkstra grid cost/no-path outcome. Connection modes must agree on routes/traces within policy. E_screened must preserve E_reference expansion/update/consultation traces; H_optimized must follow a prefix of O_screened. Compare total candidate gain against E_reference and marginal frontier gain against O_screened, separately by outcome and suite group. Report each policy's expansions, geometry checks, frontier checks/pairs, timing medians/quartiles, regressions, smoothing acceptance and conservative body clearance. Publish all cases and raw runs. Small timing differences are not significance claims; repeated runs are not independent environments.

The reusable safe_hybrid.py wrapper must also work with actual lazy edge preparation for on-demand mode and full precomputation for cached mode. Test wrapper equivalence, rejected unsafe endpoints, no-route results, start=goal, short routes, and unchanged behavior on all 40 prior cases. Save a runnable demonstration and distinct preparation/search/validation timing. Do not count these demonstrations or regression checks as unseen evaluation cases. Upstream files remain unchanged.
