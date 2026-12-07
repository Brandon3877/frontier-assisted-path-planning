# Fixed small-experiment plan

Recorded before collecting comparison results, 26 September 2026.

Question: does opposite-frontier information reduce search work enough to offset the computation needed to evaluate it for this robot-clearance model?

Compare three priorities. Let u be a node in the selected search direction, v a node in the complete opposite OPEN set, and R the opposite search root:

1. Endpoint: g(u) + d(u,R).
2. Frontier geometry, the user's formula: g(u) + min_v [d(R,v) + d(u,v)].
3. Frontier g, incorporating discovered route costs: g(u) + min_v [g_opposite(v) + d(u,v)].

All d values are Euclidean. In each frontier variant, every candidate in the selected OPEN set is rescored against the entire current opposite OPEN set before selection. This explicitly studies fully refreshed priorities, not stale values assigned only on insertion. It is a transparent implementation, not a claim to the fastest known front-to-front algorithm.

Six 51 by 31 grid layouts: open; original repository; a wall with an upper passage; a central wall with upper and lower passages; alternating walls forcing detours; and a full blocking divider. Four start/goal pairs per layout: (5,5) to (45,25); (5,15) to (45,15); (5,25) to (45,5); and (5,5) to (45,5). This gives 24 fixed scenarios. Disconnected cases remain in the results.

The robot and geometric assumptions are unchanged: 5 m by 2.5 m rectangle enclosed in a disk of radius 2.795084972 m; 1.25 m clearance; 1 m grid scale; occupied cells are solid unit squares; numerical guard 1e-7 m. Grid connections obey the original conservative diagonal rule and continuous line-segment clearance checks.

Two execution conditions: cached validated connections, and on-demand segment checks cached once per undirected connection within each run. The second condition includes the cost of discovering which candidate connections are geometrically valid. Map inflation is common preprocessing in both. The full validated graph is also prepared independently for the shortest-path oracle and cached condition; that preprocessing is recorded separately, not charged to each search.

All variants alternate forward and backward expansions, begin forward, use coordinate order to break equal numerical priorities, permit improved states to reopen, and share a stopping rule. A first connection records a candidate solution; it does not terminate search. Termination uses fixed endpoint-Euclidean lower-bound queues in both directions, independent of the experimental priority. At every completed iteration, the best solution must be no greater than the larger of the two minimum endpoint-based f values before it is accepted. Positive edge costs, reopening and updated best solution costs support this common control rule. An independent Dijkstra search checks returned costs on every run.

This is a controlled experiment search implementation built around the repository's map and the preceding geometry adapter. It changes the upstream search management, first-meeting termination, duplicate handling, and priority refresh behavior equally where applicable. It is not a byte-for-byte reproduction of the upstream bidirectional search.

One warmup for each scenario/method/condition combination; seven measured repetitions in reproducibly shuffled order, seed 20260926. Timings cover search initialization, priority handling, stopping checks and path reconstruction, plus on-demand geometry in that condition. Timings exclude map preparation, Dijkstra verification, plotting and smoothing. Separate instrumented runs measure selection and geometry time; their timings are not used for the primary runtime comparisons.

Record total and distinct expansions, repeat expansions, frontier distance evaluations, geometric checks, runtime median and quartiles, optimal path cost agreement, and no-path outcome. Repeated deterministic runs measure timing variability, not independent planning problems. Summaries must show reachable and blocked cases separately. Small artificial maps and this implementation limit generalization.

After search measurement, apply the same original approximating cubic B-spline function and continuous clearance acceptance/fallback check to each distinct scenario/method result. Record acceptance, length and clearance bounds separately; do not use smoothing to hide a search-cost difference.

The experiment evaluates established families of heuristics. Prior context includes A*-Connect (https://www.cs.cmu.edu/~venkatrn/papers/icra16b.pdf) and Front-to-Attractors (https://arxiv.org/html/2606.07047v2). It does not claim a novel algorithm or reproduce either publication.
