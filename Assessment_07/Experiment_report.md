# Assessment 07: octile endpoint and frontier distances

27 September 2026. Stronger-baseline evaluation on the fixed development suite.

## What the comparison tests

Octile distance is the shortest obstacle-free route length on an eight-connected grid with horizontal/vertical cost 1 and diagonal cost sqrt(2): max(dx,dy)+(sqrt(2)-1)min(dx,dy), using absolute coordinate differences. The standard heuristic is described by [Moving AI Lab](https://www.movingai.com/astar.html). Obstacles and clearance only remove connections, so this distance remains a lower bound for our grid. It would not automatically apply to arbitrary-angle shortcuts.

In E/E, O/E and O/O, the first letter selects endpoint distance for search ordering and cheap stopping bounds; the second selects distance between opposite-frontier positions. E means Euclidean; O means octile. Hybrid 1 and 32 use the prior remembered-pair-first stopping test at the fixed interval after the initial complete route is found. Endpoint methods have no frontier consultations.

E/E to O/E isolates the endpoint change. O/E to O/O isolates the bridge change. The collision check is cost-first for ALL on-demand policies and uses the original loop for ALL cached policies. Coordinate tie breaks and alternating directions remain fixed. No adaptive scheduling, obstacle filtering or vehicle-heading change.

## Reachable scenarios

20 cases, seven measured repetitions each. Search times below sum per-case medians; ratios are ratios of those sums. The matching endpoint baseline uses the same first-letter metric. Ratios below 1 mean less time.

| Policy | Expansions | New collision checks | Frontier checks | Pair evaluations | Cached time (ms) | On-demand time (ms) | On demand / matching endpoint |
|---|---:|---:|---:|---:|---:|---:|---:|
| Euclidean endpoint | 11,463 | 17,052 | 0 | 0 | 50.560 | 1282.692 | 1.000x |
| E/E hybrid 1 | 8,405 | 13,300 | 1,511 | 104,030 | 48.125 | 1010.533 | 0.788x |
| E/E hybrid 32 | 8,575 | 13,476 | 69 | 66,981 | 43.181 | 1010.294 | 0.788x |
| Octile endpoint | 7,419 | 13,171 | 0 | 0 | 33.467 | 995.242 | 1.000x |
| O/E hybrid 1 | 6,679 | 12,391 | 713 | 16,125 | 35.789 | 932.828 | 0.937x |
| O/E hybrid 32 | 6,792 | 12,510 | 34 | 7,147 | 32.050 | 939.414 | 0.944x |
| O/O hybrid 1 | 6,640 | 12,335 | 675 | 23,796 | 36.971 | 924.543 | 0.929x |
| O/O hybrid 32 | 6,792 | 12,510 | 34 | 8,441 | 33.110 | 934.991 | 0.939x |

## Separate the two changes

Compare octile endpoint-only against Euclidean endpoint-only, O/E against E/E at the same interval, then O/O against O/E. This avoids attributing all gains to frontier information.

| Comparison | Expansion change | Cached time ratio | On-demand time ratio |
|---|---:|---:|---:|
| Octile endpoint / Euclidean endpoint | -35.3% | 0.662x | 0.776x |
| O/E hybrid 1 / E/E hybrid 1 | -20.5% | 0.744x | 0.923x |
| O/E hybrid 32 / E/E hybrid 32 | -20.8% | 0.742x | 0.930x |
| O/O hybrid 1 / O/E hybrid 1 | -0.6% | 1.033x | 0.991x |
| O/O hybrid 32 / O/E hybrid 32 | +0.0% | 1.033x | 0.995x |

## Remaining hybrid benefit

Each hybrid is compared against the stronger OCTILE endpoint baseline. Faster-case counts are descriptive, not significance tests.

| Policy | Expansion change vs octile endpoint | Cached / octile endpoint | On demand / octile endpoint | Faster on-demand cases |
|---|---:|---:|---:|---:|
| O/E hybrid 1 | -10.0% | 1.069x | 0.937x | 17/20 |
| O/E hybrid 32 | -8.5% | 0.958x | 0.944x | 18/20 |
| O/O hybrid 1 | -10.5% | 1.105x | 0.929x | 16/20 |
| O/O hybrid 32 | -8.5% | 0.989x | 0.939x | 19/20 |

## First route and further search

All hybrids retain their endpoint method's exploration order, stopping at a prefix of it. A metric change may alter first-route discovery, equal-cost tie behavior and the amount of work left after discovering a route.

| Policy | Expansions until first route, summed | Expansions after first route |
|---|---:|---:|
| Euclidean endpoint | 6,911 | 4,552 |
| E/E hybrid 1 | 6,911 | 1,494 |
| E/E hybrid 32 | 6,911 | 1,664 |
| Octile endpoint | 5,974 | 1,445 |
| O/E hybrid 1 | 5,974 | 705 |
| O/E hybrid 32 | 5,974 | 818 |
| O/O hybrid 1 | 5,974 | 666 |
| O/O hybrid 32 | 5,974 | 818 |

## Blocked cases

All four disconnected cases remain in the study. There are no complete routes and no frontier consultations. Differences in endpoint ordering may still change how work is distributed before a frontier exhausts; no-route results are checked by Dijkstra.

| Policy | Expansions | Geometry checks | Cached time (ms) | On-demand time (ms) |
|---|---:|---:|---:|---:|
| Euclidean endpoint | 2,684 | 4,224 | 11.141 | 318.813 |
| E/E hybrid 1 | 2,684 | 4,224 | 11.271 | 319.604 |
| E/E hybrid 32 | 2,684 | 4,224 | 11.260 | 321.902 |
| Octile endpoint | 2,684 | 4,874 | 12.115 | 371.525 |
| O/E hybrid 1 | 2,684 | 4,874 | 11.876 | 366.050 |
| O/E hybrid 32 | 2,684 | 4,874 | 12.217 | 371.695 |
| O/O hybrid 1 | 2,684 | 4,874 | 11.989 | 368.517 |
| O/O hybrid 32 | 2,684 | 4,874 | 11.827 | 371.347 |

## Original map, original endpoints

Start (5,5), goal (45,25), on-demand collision checking. Different grid paths and splines can have equal shortest grid cost.

| Policy | Expansions | Geometry checks | Median time (ms) | Grid cost (m) | Final-path sampled length (m) | Smoothing |
|---|---:|---:|---:|---:|---:|---|
| Euclidean endpoint | 536 | 659 | 54.784 | 71.213203 | 70.146 | validated_b_spline |
| E/E hybrid 1 | 346 | 496 | 40.045 | 71.213203 | 70.146 | validated_b_spline |
| E/E hybrid 32 | 346 | 496 | 39.566 | 71.213203 | 70.146 | validated_b_spline |
| Octile endpoint | 496 | 635 | 50.981 | 71.213203 | 70.300 | validated_b_spline |
| O/E hybrid 1 | 358 | 500 | 40.155 | 71.213203 | 70.300 | validated_b_spline |
| O/E hybrid 32 | 384 | 536 | 44.002 | 71.213203 | 70.300 | validated_b_spline |
| O/O hybrid 1 | 358 | 500 | 40.822 | 71.213203 | 70.300 | validated_b_spline |
| O/O hybrid 32 | 384 | 536 | 43.150 | 71.213203 | 70.300 | validated_b_spline |

## Layout variation

On-demand time against OCTILE endpoint, aggregated over four endpoint pairs per layout. Euclidean endpoint is included to show the baseline change.

| Layout | Euclidean endpoint | O/E hybrid 1 | O/E hybrid 32 | O/O hybrid 1 | O/O hybrid 32 |
|---|---:|---:|---:|---:|---:|
| open | 3.077x | 0.986x | 0.993x | 0.985x | 0.985x |
| repository | 0.968x | 0.814x | 0.849x | 0.808x | 0.846x |
| top_passage | 1.182x | 0.983x | 0.978x | 0.976x | 0.957x |
| two_passages | 1.353x | 0.984x | 0.985x | 0.991x | 0.993x |
| alternating_walls | 1.098x | 0.941x | 0.941x | 0.918x | 0.943x |
| blocked | 0.858x | 0.985x | 1.000x | 0.992x | 1.000x |

## Verification, clearance and limits

- All 2,688 measured searches matched the Dijkstra optimum or its no-route outcome.
- Twelve test methods passed, including 640 policy/oracle comparisons on randomized weighted eight-connected graphs in both directions; grid formula and edge-consistency checks; and 800 direct octile frontier-predicate boundary comparisons plus remembered-pair rechecks.
- For each measured policy, cached and on-demand modes have identical expansion/update/consultation traces and paths. Each hybrid follows a prefix of its matching endpoint search; O/O follows a prefix of O/E at the same interval. Repeated paths and work counters are deterministic.
- 160 reachable scenario-policy outputs use 40 distinct grid paths. Identical paths share one recorded continuous spline validation. Accepted spline outputs: 160; validated-grid fallback outputs: 0.
- Minimum certified body clearance: 1.506078 m, above the 1.25 m requirement for the 5 x 2.5 m enclosing-circle robot.
- Upstream Python source unchanged: True.

The map suite is small and reused, on one machine. Seven timings per case are not independent maps. No statistical significance or universal-best-policy claim is made. The original coordinate tie break was deliberately retained: octile priorities can have many ties, so these results are not a comparison with the best-tuned octile implementation. Octile estimates are appropriate for this grid model; they do not establish feasibility for a heading-constrained rectangular vehicle. The sampled final-path length is an approximate curve length, not an independently optimized continuous-path objective.

All timing controls were remeasured. 24 x 8 x 2 x 7 = 2,688 measured searches, plus one warmup and one separate profile per combination. Seed 2026092707. Initialization, search, checks and reconstruction are timed; shared map preparation, oracle, trace checking, smoothing and reporting are excluded. The chosen collision order is held fixed within each connection mode. Comparing times across connection modes does not include preparation cost.

## Files and reproduction

Experiment_plan.md fixes the protocol; manifest.json stores policies, maps, environment and hashes; raw_runs.json retains all repetitions; case_results.json provides medians, quartiles and profiles; trace_verification.json contains trace digests and consultation events; paths_and_splines.json preserves grid paths and certified analytic curves. run_assessment.ps1 repeats tests, measurements and reporting in a new directory.
