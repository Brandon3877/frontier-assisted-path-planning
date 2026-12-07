# Assessment 10: optimized hybrid integration and unseen evaluation

27 September 2026. Candidate configuration selected from Assessments 04–09 and frozen before this evaluation.

## The implemented candidate

The reusable planner combines octile endpoint priorities, coordinate tie-breaking, cost-first collision screening, and complete-frontier stopping checks. It checks the inexpensive endpoint stopping bound first; otherwise, after the first route is found, it consults the opposite frontier immediately and then every 32 expansions. Consultations use Euclidean connecting distances, early rejection when a frontier pair prevents stopping, and reuse of a remembered blocking pair. Frontier information affects termination only; it does not replace the endpoint heuristic in the expansion queue.

A successful consultation still accounts for the complete frontier pair set. Unsuccessful checks may exit early. Forward and backward expansion alternate, costs can improve with reopening, and the current best route is not accepted solely because the two searches meet. Higher-g ties and adaptive intervals were excluded because their previous results were inconsistent. This packages the previously tested H_coordinate policy rather than claiming a new search rule.

The robot remains a 5 x 2.5 m rectangle represented by its enclosing circle, with 1.25 m required body clearance. Obstacles are solid unit squares; graph edges and the final curve are continuously checked against them. The original cubic B-spline approximation is accepted only when its analytic curve passes the certificate; otherwise the validated grid path is returned. The model does not enforce steering radius, dynamics or heading-dependent rectangle feasibility.

## Frozen evaluation and comparisons

Twelve new layouts and six previously untested endpoint pairs per layout produced 72 cases: 61 reachable and 11 blocked. Nine structured layouts and three seeded scattered-rectangle layouts were fixed in policies.py. Endpoints were selected from clearance-valid nodes with Euclidean separation at least 20 m, without inspecting connectivity or any search result. frozen_cases.json was saved before oracle outcomes were computed. Every selected case was retained. These are unseen cases for this fixed candidate, but remain small synthetic maps from a related family, not an external benchmark.

Four stages isolate effects: the controlled Euclidean endpoint reference; the same planner with cost-first screening; octile endpoint search with screening; and the optimized hybrid. The reference uses our common correct stopping engine and is NOT the upstream first-meeting planner. All use coordinate ties and the same graph and route-cost definition.

On-demand mode performs new geometric edge checks during search. Cached mode iterates over previously validated connections and uses the same geometry-first loop for all policies; the two Euclidean policies are therefore equivalent in cached mode and serve as a timing-noise control. Search timings exclude map preparation, the Dijkstra oracle, tracing, separate profiling, smoothing and reporting. They include search setup, queue operations, applicable collision/frontier checks and path reconstruction.

## Aggregate results

Times are sums of per-case medians from seven shuffled repetitions, in milliseconds. They are not a single route's runtime or end-to-end application latency. Lower is better. Empty outcome groups are omitted.

### structured: 43 reachable cases

| Policy | Expansions | Geometry checks | Frontier checks | Pair evaluations | On-demand ms | Cached ms |
|---|---:|---:|---:|---:|---:|---:|
| Euclidean reference | 8,894 | 28,322 | 0 | 0 | 2056.203 | 41.228 |
| Euclidean + screening | 8,894 | 13,605 | 0 | 0 | 1031.775 | 41.760 |
| Octile + screening | 4,203 | 8,868 | 0 | 0 | 662.804 | 21.028 |
| Optimized hybrid | 4,203 | 8,868 | 24 | 7,394 | 662.066 | 22.621 |

### structured: 11 blocked cases

| Policy | Expansions | Geometry checks | Frontier checks | Pair evaluations | On-demand ms | Cached ms |
|---|---:|---:|---:|---:|---:|---:|
| Euclidean reference | 5,043 | 18,155 | 0 | 0 | 1361.714 | 20.089 |
| Euclidean + screening | 5,043 | 7,030 | 0 | 0 | 550.017 | 20.050 |
| Octile + screening | 5,043 | 7,029 | 0 | 0 | 553.516 | 19.890 |
| Optimized hybrid | 5,043 | 7,029 | 0 | 0 | 547.069 | 20.625 |

### generated: 18 reachable cases

| Policy | Expansions | Geometry checks | Frontier checks | Pair evaluations | On-demand ms | Cached ms |
|---|---:|---:|---:|---:|---:|---:|
| Euclidean reference | 4,321 | 13,614 | 0 | 0 | 949.349 | 19.969 |
| Euclidean + screening | 4,321 | 6,538 | 0 | 0 | 480.581 | 20.375 |
| Octile + screening | 1,617 | 3,692 | 0 | 0 | 266.219 | 8.460 |
| Optimized hybrid | 1,617 | 3,692 | 3 | 848 | 263.794 | 8.847 |

### all: 61 reachable cases

| Policy | Expansions | Geometry checks | Frontier checks | Pair evaluations | On-demand ms | Cached ms |
|---|---:|---:|---:|---:|---:|---:|
| Euclidean reference | 13,215 | 41,936 | 0 | 0 | 3005.552 | 61.197 |
| Euclidean + screening | 13,215 | 20,143 | 0 | 0 | 1512.356 | 62.135 |
| Octile + screening | 5,820 | 12,560 | 0 | 0 | 929.023 | 29.488 |
| Optimized hybrid | 5,820 | 12,560 | 27 | 8,242 | 925.860 | 31.468 |

### all: 11 blocked cases

| Policy | Expansions | Geometry checks | Frontier checks | Pair evaluations | On-demand ms | Cached ms |
|---|---:|---:|---:|---:|---:|---:|
| Euclidean reference | 5,043 | 18,155 | 0 | 0 | 1361.714 | 20.089 |
| Euclidean + screening | 5,043 | 7,030 | 0 | 0 | 550.017 | 20.050 |
| Octile + screening | 5,043 | 7,029 | 0 | 0 | 553.516 | 19.890 |
| Optimized hybrid | 5,043 | 7,029 | 0 | 0 | 547.069 | 20.625 |

## Combined gain versus additional frontier gain

Percent changes below use the SAME new scenarios measured in this assessment. Negative means less work or time.

| Group / outcome | Comparison | Expansion change | Geometry change | On-demand time change | Cached time change |
|---|---|---:|---:|---:|---:|
| structured / reachable | Hybrid vs Euclidean reference | -52.7% | -68.7% | -67.8% | -45.1% |
| structured / reachable | Hybrid vs Octile + screening | +0.0% | +0.0% | -0.1% | +7.6% |
| structured / blocked | Hybrid vs Euclidean reference | +0.0% | -61.3% | -59.8% | +2.7% |
| structured / blocked | Hybrid vs Octile + screening | +0.0% | +0.0% | -1.2% | +3.7% |
| generated / reachable | Hybrid vs Euclidean reference | -62.6% | -72.9% | -72.2% | -55.7% |
| generated / reachable | Hybrid vs Octile + screening | +0.0% | +0.0% | -0.9% | +4.6% |
| all / reachable | Hybrid vs Euclidean reference | -56.0% | -70.0% | -69.2% | -48.6% |
| all / reachable | Hybrid vs Octile + screening | +0.0% | +0.0% | -0.3% | +6.7% |
| all / blocked | Hybrid vs Euclidean reference | +0.0% | -61.3% | -59.8% | +2.7% |
| all / blocked | Hybrid vs Octile + screening | +0.0% | +0.0% | -1.2% | +3.7% |

## Per-case regressions

Counts use point estimates of medians, not significance tests. Tiny changes around equality may reflect noise. Worst observed ratios describe these cases, not a guaranteed upper bound. Full case timings and quartiles are in case_results.json.

| Group / outcome | Compared with | Slower hybrid cases | Worst hybrid / control time |
|---|---|---:|---:|
| structured / reachable | Euclidean reference | 0/43 | 0.830x |
| structured / reachable | Octile + screening | 21/43 | 1.121x |
| structured / blocked | Euclidean reference | 0/11 | 0.475x |
| structured / blocked | Octile + screening | 3/11 | 1.024x |
| generated / reachable | Euclidean reference | 0/18 | 0.416x |
| generated / reachable | Octile + screening | 6/18 | 1.045x |
| all / reachable | Euclidean reference | 0/61 | 0.830x |
| all / reachable | Octile + screening | 27/61 | 1.121x |
| all / blocked | Euclidean reference | 0/11 | 0.475x |
| all / blocked | Octile + screening | 3/11 | 1.024x |

## Interpretation: where the improvement comes from

The integrated candidate is substantially better than the simpler Euclidean reference on this suite, but its frontier component provides no additional expansion savings over O_screened. Both expand 5,820 states and perform 12,560 new geometric checks across the 61 reachable cases. Their approximately 0.3% aggregate on-demand timing difference is not evidence that frontier information accelerates these cases. Cached hybrid search takes about 6.7% longer, consistent with extra checks and control overhead without saved search work.

The consultation audit explains the limited opportunity: 41 of the 61 reachable queries satisfy the endpoint stopping condition as soon as the first complete route is found. The remaining 20 queries perform 27 frontier consultations in total; all are unsuccessful and exit early. Every reachable query ultimately stops using the endpoint bound. There are zero remembered-pair hits and zero successful frontier stops on this new suite. The 11 blocked queries never acquire a complete route and therefore never consult. audit.json records these counts.

This does not erase the frontier savings on earlier development cases. It limits their generalization: an inexpensive strong endpoint heuristic can leave little useful work for additional stopping checks to remove. The defensible integration gain here comes from cost-first screening and octile ordering. A universal hybrid advantage, a new switching rule, or an end-to-end 69% speedup would not follow from this evidence.

Retain the frozen hybrid as the evaluated candidate and O_screened as its strong baseline. For the article, present component contributions and both development and unseen outcomes separately. Do not select only maps where the hybrid wins or retune on this suite while continuing to label it unseen.

## Checks and safety

- All 4,032 measured searches agree with independent Dijkstra shortest-grid-route costs or no-route results.
- Thirteen test methods passed, including 320 four-policy comparisons on 40 weighted graphs in both directions, lazy/cached preparation equivalence, invalid endpoint rejection, no-path behavior and short routes.
- All 240 policy-mode records covering the 40 prior Assessment 09 cases preserve path, cost and deterministic counters for the corresponding coordinate policies.
- Every measured repetition preserves its policy's counters and route. Connection modes agree on routes and expansion/update/consultation traces. Screening preserves the Euclidean reference trace; the hybrid follows a prefix of its octile baseline.
- 244 reachable scenario-policy outputs correspond to 112 distinct validated grid routes. Accepted spline outputs: 244; validated-grid fallbacks: 0. Shared routes reuse the same recorded validation.
- Minimum certified body clearance: 1.285153 m, against the 1.25 m requirement. This is a conservative lower bound for the nominal enclosing-circle model.
- Upstream Python files unchanged: True. Source, protocol, frozen-case and raw-counter reconciliation are recorded in audit.json.

Seventy-two cases x four policies x two modes x seven repetitions = 4,032 measured searches; each combination additionally has one traced warmup and one separate profile. Seed 2026092710. Repetitions measure timing variability, not independent environments. No policies, intervals, pairs or layouts were changed after looking at these results.

## Using the integrated planner

safe_hybrid.py exposes prepare_environment, plan_prepared and plan_safe_path. The reusable environment supports repeated queries. On-demand preparation performs node clearance and corner-rule filtering without prevalidating every connection; cached preparation validates the connections once. Each query gets a fresh collision cache. Short paths use the validated grid fallback. Invalid endpoints raise a clear error; disconnected valid endpoints return no_path. run_demo.py runs the familiar repository case and writes the exact route/curve, a picture and separate preparation/search/smoothing timing. Demo timings are illustrative, not another comparative benchmark.

The search-only benchmark prepares both potential and validated adjacency once for controlled comparisons and oracle validation. The production wrapper avoids that extra eager edge work in on-demand mode. Accordingly, benchmark search gains must not be reported as equal end-to-end speedups; actual preparation and curve certification have their own costs.

## Files and reproducibility

Experiment_plan.md fixes selection and measurements. frozen_cases.json preserves the pre-oracle suite. manifest.json stores versions, maps and hashes; raw_runs.json preserves all measurements; case_results.json stores medians, quartiles and work counters; trace_verification.json preserves stopping events. paths_and_splines.json contains exact grid paths, analytic curves and certificates. comparison_summary.png and suite_overview.png visualize the complete evaluation. README.md and run_assessment.ps1 provide entry points.
