# Assessment 11: earliest-stopping diagnostic

28 September 2026. All 112 scenarios retained; the frozen optimized candidate is unchanged.

## Main finding

Scheduling has limited remaining room to improve this stopping-only hybrid. Across 93 reachable cases, perfect free consultation timing could save 971 expansions relative to the octile endpoint baseline. Fixed-32 checking already saves 821, or 84.6% of that available reduction. The remaining opportunity is 150 expansions across ten cases; 147 are in the earlier 32 reachable cases and only three are in the newer 61 reachable cases. These counts are not runtime speedups.

Assessment 10 did contain one missed opportunity, but only a small one: twin_islands_2 could stop at expansion 256 instead of 259. The complete diagnostic therefore refines the previous finding: zero savings at the scheduled checks did not mean literally zero possible savings, but changing consultation timing alone could recover only three expansions and six geometric checks across that suite.

## Method and meaning

An observer follows the unchanged octile endpoint baseline. At every normal between-expansion decision point after a complete route exists, it independently computes the two complete Euclidean-bridge frontier minima on copied state. It records both endpoint lower bounds, both frontier minima, the incumbent route cost, frontier sizes and cumulative work. It includes the baseline's final endpoint-bound decision. A frontier value concerns remaining search alternatives; it may exceed the incumbent after its optimality can be certified.

The implementation retains the existing two floating-point sum orders and 1e-10 stopping tolerance. Production full-scan, early-exit and remembered-pair predicates agree with the independently computed result at every observed state. An actual every-expansion hybrid stops exactly where the diagnostic predicts in every case. The observer does not stop or redirect baseline search.

Let NB be baseline expansions, NE the earliest expansion where the current frontier predicate permits earlier stopping (NB if no earlier opportunity exists), and NF the actual fixed-32 stop. Potential saving is NB-NE; captured saving is NB-NF; missed potential is NF-NE. This is the maximum expansion saving for the SAME search trajectory, incumbent updates and stopping predicate if consultation were free and perfectly timed. It is not a limit on other search orders, stronger bounds or different algorithms.

## Opportunity by scenario group

Counts below sum reachable cases only; blocked cases are listed separately and retained in the evidence. An opportunity case has NE < NB.

| Group | Reachable / blocked | Opportunity cases | Potential saved | Fixed-32 saved | Additional possible | Potential geometry saved | Fixed-32 geometry saved |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original development cases | 20 / 4 | 8 | 740 | 627 | 113 | 780 | 661 |
| Earlier variations | 12 / 4 | 2 | 228 | 194 | 34 | 269 | 224 |
| Assessment 10 structured | 43 / 11 | 1 | 3 | 0 | 3 | 6 | 0 |
| Assessment 10 generated | 18 / 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| All cases | 93 / 19 | 11 | 971 | 821 | 150 | 1055 | 885 |

Across all reachable cases, the extra 150 expansions represent 0.91% of the fixed-32 hybrid's 16,440 expansions. The extra 170 geometric checks are the difference between potential 1,055 and captured 885. These small aggregate ceilings can hide local benefits; they do not account for the cost of finding the right checking times.

## Every case with an earlier stopping opportunity

All eleven opportunity cases are listed; the other 82 reachable cases have no earlier frontier stopping opportunity along this baseline trace.

| Case | First route | Earliest stop | Fixed-32 stop | Baseline stop | Missed expansions |
|---|---:|---:|---:|---:|---:|
| Assessment_09/repository_1 | 352 | 358 | 384 | 496 | 26 |
| Assessment_09/repository_2 | 230 | 349 | 358 | 444 | 9 |
| Assessment_09/repository_3 | 253 | 273 | 285 | 306 | 12 |
| Assessment_09/repository_4 | 297 | 344 | 361 | 496 | 17 |
| Assessment_09/top_passage_4 | 510 | 510 | 510 | 549 | 0 |
| Assessment_09/alternating_walls_1 | 534 | 542 | 566 | 670 | 24 |
| Assessment_09/alternating_walls_2 | 282 | 562 | 570 | 614 | 8 |
| Assessment_09/alternating_walls_4 | 309 | 420 | 437 | 523 | 17 |
| Assessment_09/new_staggered_1 | 500 | 512 | 532 | 726 | 20 |
| Assessment_09/new_staggered_2 | 173 | 462 | 476 | 476 | 14 |
| Assessment_10/twin_islands_2 | 113 | 256 | 259 | 259 | 3 |

On repository_1, the first route appears at expansion 352, the frontier condition first succeeds at 358, fixed-32 checks stop at 384, and the baseline stops at 496. Timing improvement could recover 26 expansions there. On twin_islands_2, the last fixed-32 consultation is at 241; the next would be at 273, but the endpoint baseline finishes at 259. The frontier condition becomes sufficient only at 256.

## Additional checking work

The real every-expansion policy verifies the predicted earliest stop, but incurs more consultations. These deterministic counts are not a timing comparison.

| Group | Fixed-32 consultations | Every-expansion consultations | Fixed-32 pair evaluations | Every-expansion pair evaluations |
|---|---:|---:|---:|---:|
| Original development cases | 34 | 713 | 7147 | 16125 |
| Earlier variations | 17 | 356 | 6652 | 32690 |
| Assessment 10 structured | 24 | 375 | 7394 | 20112 |
| Assessment 10 generated | 3 | 22 | 848 | 1425 |
| All cases | 78 | 1466 | 22041 | 70352 |

## Verification and path safety

- 896 diagnostic/verification searches cover all 112 cases in both connection modes: plain baseline, observed baseline, fixed-32 hybrid and every-expansion hybrid.
- All 448 corresponding historical baseline/fixed-32 records preserve costs, paths and non-time counters.
- 5038 observed decision states across both modes passed independent predicate comparisons. There are half as many case/decision events because the modes share the same trajectory.
- Twelve test methods passed, including tolerance boundaries, observer-copy isolation, start=goal, inherited no-route checks and 80 weighted-graph scenarios in both directions with earliest/every-expansion and oracle verification.
- The observer preserves baseline routes, non-time counters and expansion/update/consultation traces. Modes agree on routes and event bounds; their geometric work counters are expected to differ. All policy costs/no-route outcomes agree with Dijkstra.
- 279 reachable outputs from three real policies use 95 distinct certified grid paths. Accepted splines: 279; fallback outputs: 0. Minimum certified body clearance is 1.285153 m against 1.25 m.
- The 19 blocked cases have no incumbent and no observation events or frontier consultations. All 58 reachable cases finishing at first route have zero earlier opportunity.
- Diagnostic source, input manifests/results, frozen candidate and upstream files are hashed. The candidate and upstream sources remain unchanged. audit.json independently reconciles saved events, per-case results and group totals.

## Decision for further work

Do not make another interval-tuning experiment the main next step. On the newer suite, even free perfect timing has negligible room to help. A small, specifically justified timing improvement could benefit selected earlier cases, but no general speed benefit follows. If pursuing incremental engineering, measure consultation overhead and ways to suppress unproductive checks while retaining a valid stopping rule. A substantial new gain on the newer cases would require improving work before first-route discovery or changing the stopping information, both of which are larger changes.

For the article, keep the candidate and strong baseline frozen and include this diagnostic to explain the conditional benefit. All scenarios in this assessment are now diagnostic/development data. Any revised rule needs independent evaluation on fresh cases. Do not omit blocked cases, select only successful opportunities, or interpret the perfect-timing ceiling as a deployable algorithm.

## Reproduction and files

run_assessment.ps1 runs tests and diagnostics into a fresh folder. Experiment_plan.md fixes the protocol. manifest.json identifies exact source and input hashes. frontier_events.json preserves each decision state and fixed-32 check; case_diagnostics.json preserves all policy counters and differences. paths_and_splines.json stores routes and analytic curves. opportunity_summary.png shows captured versus missed potential; stopping_examples.png plots two contrasting traces. No runtime measurements are reported.
