# Fixed small-experiment plan

Protocol v2, 26 September 2026. Initial plan was recorded before collecting comparison results. The stopping-bound refinement below was made before inspecting comparative statistics; six completed timing repetitions of the initial protocol are retained in `pilot_endpoint_guard`.

Question: does opposite-frontier information reduce search work enough to offset the computation needed to evaluate it for this robot-clearance model?

Compare three priorities. Let u be a node in the selected search direction, v a node in the complete opposite OPEN set, and R the opposite search root:

1. Endpoint: g(u) + d(u,R).
2. Frontier geometry, the user's formula: g(u) + min_v [d(R,v) + d(u,v)].
3. Frontier g, incorporating discovered route costs: g(u) + min_v [g_opposite(v) + d(u,v)].

All d values are Euclidean. In each frontier variant, one full pairwise pass refreshes every candidate in both OPEN sets before selection and termination checking. This explicitly studies fully refreshed priorities, not stale values assigned only on insertion. It is a transparent implementation, not a claim to the fastest known front-to-front algorithm.

Six 51 by 31 grid layouts: open; original repository; a wall with an upper passage; a central wall with upper and lower passages; alternating walls forcing detours; and a full blocking divider. Four start/goal pairs per layout: (5,5) to (45,25); (5,15) to (45,15); (5,25) to (45,5); and (5,5) to (45,5). This gives 24 fixed scenarios. Disconnected cases remain in the results.

The robot and geometric assumptions are unchanged: 5 m by 2.5 m rectangle enclosed in a disk of radius 2.795084972 m; 1.25 m clearance; 1 m grid scale; occupied cells are solid unit squares; numerical guard 1e-7 m. Grid connections obey the original conservative diagonal rule and continuous line-segment clearance checks.

Two execution conditions: cached validated connections, and on-demand segment checks cached once per undirected connection within each run. The second condition includes the cost of discovering which candidate connections are geometrically valid. Map inflation is common preprocessing in both. The full validated graph is also prepared independently for the shortest-path oracle and cached condition; that preprocessing is recorded separately, not charged to each search.

All variants alternate forward and backward expansions, begin forward, use coordinate order to break equal numerical priorities, permit improved states to reopen, and share the stopping rule U <= L. U is the cost of the best complete route found so far; L is a global lower bound on the cost of a better route. A first connection only updates U. The endpoint variant uses the maximum of its two minimum endpoint-based f values. Each frontier variant additionally uses the minimum of its fully refreshed priorities in each direction to strengthen L. This credits frontier information for both selection and termination. An independent Dijkstra search checks returned costs on every run.

Bound rationale: while a cheaper optimal route remains undiscovered, an optimal-prefix node and optimal-suffix node exist on the complete forward and backward frontiers with their optimal g costs. Their connecting Euclidean distance is no greater than the actual connection cost. Therefore min over frontier pairs of g_F(u)+d(u,v)+g_B(v) is no greater than that optimal route cost. The geometric variant replaces one of those g terms with an even smaller straight-line distance to its root, so its global minimum is also a lower bound. This argument concerns global frontier minima, not unrestricted admissibility of h at every individual node. Complete frontiers, relaxation, reopening, and incumbent updates are required.

Protocol refinement: the initial version allowed opposite-frontier information only for node selection, while all methods used endpoint-only termination bounds. That is a useful sensitivity condition, but would omit a main use of frontier information. Its six completed repetitions (864 search runs) are retained separately, not pooled with the primary seven-repetition results. The refinement was a design correction, not chosen after inspecting comparative outcomes.

This is a controlled experiment search implementation built around the repository's map and the preceding geometry adapter. It changes the upstream search management, first-meeting termination, duplicate handling, and priority refresh behavior equally where applicable. It is not a byte-for-byte reproduction of the upstream bidirectional search.

One warmup for each scenario/method/condition combination; seven measured repetitions in reproducibly shuffled order, seed 20260926. Timings cover search initialization, priority handling, stopping checks and path reconstruction, plus on-demand geometry in that condition. Timings exclude map preparation, Dijkstra verification, plotting and smoothing. Separate instrumented runs measure selection and geometry time; their timings are not used for the primary runtime comparisons.

Record total and distinct expansions, repeat expansions, frontier distance evaluations, geometric checks, runtime median and quartiles, optimal path cost agreement, and no-path outcome. Repeated deterministic runs measure timing variability, not independent planning problems. Summaries must show reachable and blocked cases separately. Small artificial maps and this implementation limit generalization.

After search measurement, apply the same original approximating cubic B-spline function and continuous clearance acceptance/fallback check to each distinct scenario/method result. Record acceptance, length and clearance bounds separately; do not use smoothing to hide a search-cost difference.

The experiment evaluates established families of heuristics. Prior context includes A*-Connect (https://www.cs.cmu.edu/~venkatrn/papers/icra16b.pdf) and Front-to-Attractors (https://arxiv.org/html/2606.07047v2). It does not claim a novel algorithm or reproduce either publication.
