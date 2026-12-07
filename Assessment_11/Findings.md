# Earliest-stopping diagnostic: findings

Completed 28 September 2026. The diagnostic covers all 112 existing scenarios: 93 reachable and 19 blocked. It preserves the frozen candidate and asks how early its existing frontier stopping rule could succeed along the unchanged octile baseline search.

## Result

| Scenario group | Reachable cases | Maximum avoidable expansions | Already saved by fixed-32 | Additional possible |
|---|---:|---:|---:|---:|
| Original development cases | 20 | 740 | 627 | 113 |
| Earlier variations | 12 | 228 | 194 | 34 |
| Assessment 10 structured | 43 | 3 | 0 | 3 |
| Assessment 10 generated | 18 | 0 | 0 | 0 |
| Total | 93 | 971 | 821 | 150 |

Fixed-32 captures 84.6% of the available expansion reduction. Perfect free check timing could remove another 150 expansions, just 0.91% of the fixed-32 total. It could also avoid 170 additional geometric checks. These are upper limits on saved work for this exact trajectory and stopping predicate, not predictions of runtime improvement.

## What the newer cases tell us

Only one of Assessment 10's 61 reachable cases has an earlier opportunity: twin_islands_2 could stop at expansion 256 instead of 259, avoiding three expansions and six geometric checks. The other 60 have no earlier opportunity. Thus fixed-32 missed a small opportunity, but its lack of benefit on this suite was predominantly a limit of the available stopping information, rather than infrequent checking.

## A useful earlier case

On the familiar repository map from (5,5) to (45,25), the first route appears at expansion 352. The frontier condition becomes sufficient at 358. Fixed-32 stops at 384; the octile baseline stops at 496. Better timing could save another 26 expansions there, beyond the 112 already saved. The benefit is real but case-dependent.

## Why checking constantly is not automatically the solution

The actual every-expansion hybrid matched the earliest predicted stopping point on every case. Across the suite, it performed 1,466 consultations versus 78 for fixed-32, and 70,352 pair evaluations versus 22,041. The 150 additional saved expansions therefore come with extra work. No runtime comparison was made in this diagnostic.

## Verification

896 diagnostic searches covered baseline, observed baseline, fixed-32 and every-expansion policies in both connection modes. All costs/no-route outcomes matched Dijkstra. All 448 corresponding historical records retained paths, costs and non-time counters. Independent complete-frontier calculations agreed with production full-scan, early-exit and remembered-pair predicates at 5,038 observed states across both modes. Twelve test methods passed.

All 279 reachable outputs from the three real policies passed spline validation, representing 95 distinct grid paths. Minimum certified body clearance remained 1.285153 m against a 1.25 m requirement. The enclosing-circle model and its limitations are unchanged. The frozen candidate and upstream sources were verified unchanged by hashes.

## Recommendation

Keep this result in the article: it explains why a method that helps earlier cases may add little to others. Do not prioritize further interval tuning for a broad improvement; the newer suite offers almost no recoverable work under this stopping rule. Small engineering gains may come from cheaper or fewer unsuccessful consultations. Larger gains would require changes to exploration or stopping information and a separate evaluation.

The cases are now diagnostic/development evidence, not fresh validation for a future revised rule. Experiment_report.md contains all eleven opportunity cases, consultation counts and limitations. opportunity_summary.png and stopping_examples.png visualize the findings. The full event traces are retained in frontier_events.json.
