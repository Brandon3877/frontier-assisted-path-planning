"""Build an auditable report from Assessment 04 raw results (no extra search)."""
import json
import math
from pathlib import Path
import sys

out = Path(sys.argv[1])
summary = json.loads((out/'summary.json').read_text())
records = json.loads((out/'case_results.json').read_text())
methods = ['endpoint','frontier_g','periodic_1','periodic_8','periodic_32','periodic_128']
labels = dict(zip(methods,['Endpoint','Full frontier','Periodic 1','Periodic 8','Periodic 32','Periodic 128']))
def agg(m,mode='on_demand_checks',reachable=True):
    return next(r for r in summary['aggregates'] if r['method']==m and r['mode']==mode and r['reachable']==reachable)
def rec(case,m,mode='on_demand_checks'):
    return next(r for r in records if r['case']==case and r['method']==m and r['mode']==mode)

lines = ['# Assessment 04: periodic frontier stopping checks', '',
'27 September 2026. A controlled follow-up on the same development scenarios; an evaluation of this implementation, not a novelty or general superiority claim.', '',
'## Question and answer', '',
f'Checking every 32 expansions after an initial check at first route discovery changed expansions by {agg("periodic_32")["expansion_change_percent"]:+.1f}%, used {100*(1-agg("periodic_32")["frontier_distance_pairs"]/agg("frontier_g")["frontier_distance_pairs"]):.1f}% fewer frontier pair evaluations than the full-frontier control, and had runtime ratios {agg("periodic_32","cached_connections")["runtime_ratio_to_endpoint"]:.3f}x (cached) and {agg("periodic_32")["runtime_ratio_to_endpoint"]:.3f}x (on demand) relative to endpoint. Ratios below 1 mean less time. This recovers some, not all, of the full-frontier expansion benefit. Intervals 8 and 128 also illustrate the tradeoff; none is declared universally best. All intervals were fixed before inspecting results.', '',
'## Reachable scenarios: search work and time', '',
'Twenty reachable scenarios; seven timed repetitions per case, method and connection mode. Time ratio is the sum of per-case timing medians divided by the corresponding endpoint sum. It is not the mean of case ratios.', '',
'| Method | Expansions | Change | Frontier pair evaluations | Consultations | Cached time ratio | On-demand time ratio | Faster on-demand cases |',
'|---|---:|---:|---:|---:|---:|---:|---:|']
for m in methods:
    a,b = agg(m),agg(m,'cached_connections')
    lines.append(f'| {labels[m]} | {a["total_expansions"]:,} | {a["expansion_change_percent"]:+.1f}% | {a["frontier_distance_pairs"]:,} | {a["frontier_bound_checks"]:,} | {b["runtime_ratio_to_endpoint"]:.3f}x | {a["runtime_ratio_to_endpoint"]:.3f}x | {a["faster_scenarios"] if m!="endpoint" else "—"}/20 |')
lines += ['', '## Why work can be saved', '',
'The periodic methods preserve the endpoint priority, tie breaks, alternating direction, relaxations and connection updates. Their expansion sequence is an exact prefix of endpoint search. Only termination can occur earlier. Therefore their first complete route is found at the same expansion and with the same cost as endpoint search; this was checked on every scenario. They cannot save expansions before that first route. Skipping an expensive bound check cannot create a premature acceptance: the ordinary cheap endpoint stopping bound remains active.', '',
'| Method | Expansions after first route, summed over 20 cases | Cases stopped by frontier bound | New connection checks, on demand |',
'|---|---:|---:|---:|']
for m in methods:
    a=agg(m)
    lines.append(f'| {labels[m]} | {a["expansions_after_first_solution"]:,} | {a["frontier_stops"]}/20 | {a["geometry_checks"]:,} |')
base = agg('endpoint')
endpoint_cases=[r for r in records if r['reachable'] and r['method']=='endpoint' and r['mode']=='on_demand_checks']
already_optimal=sum(math.isclose(r['work']['first_solution_cost'],r['optimal_grid_cost_m'],abs_tol=1e-8) for r in endpoint_cases)
immediate=sum(r['work']['stop_reason']=='frontier_bound' and r['work']['expansions_after_first_solution']==0 for r in records if r['method']=='periodic_1' and r['mode']=='on_demand_checks' and r['reachable'])
lines += ['',f'Endpoint search spent {base["expansions_after_first_solution"]:,} of {base["total_expansions"]:,} expansions after discovering its first route. This is a hard ceiling on what these after-discovery-only policies can save on these runs.', '',
f'The first endpoint-discovered route was already optimal in {already_optimal}/20 reachable cases, but the search could not assume this in advance. In {immediate}/20 cases, the first full-frontier consultation certified termination immediately. Finding a route and certifying its optimality are empirically distinct here.', '',
'A consultation uses the minimum of gF(u) + Euclidean(u,v) + gB(v) over the complete current forward and backward OPEN sets. Until a shortest route has been discovered, an optimal prefix/suffix pair remains represented on the frontiers, so this minimum cannot exceed the optimum while the incumbent is suboptimal. We stop only when the best discovered complete-route cost is no greater than a valid bound (within the stated numerical tolerance). Individual frontier h values are not asserted to be ordinary admissible endpoint heuristics. See Experiment_plan.md for the argument and implementation constraints.', '',
'Periodic 1 checks every expansion after the first route. Periodic 8, 32 and 128 check immediately after first route discovery and then after that many additional expansions. All skip the consultation if the cheap bound has already justified termination. An empty frontier also ends search. Each consultation recomputes the full current pair set; no sampled subsets or stale bounds are used.', '',
'## Original repository map, original endpoints', '',
'| Method | First route at expansion | Total expansions | Checks of frontier bound | Grid cost (m) | Cached median (ms) | On-demand median (ms) |',
'|---|---:|---:|---:|---:|---:|---:|']
for m in methods:
    r=rec('repository_1',m); c=rec('repository_1',m,'cached_connections'); w=r['work']
    lines.append(f'| {labels[m]} | {w["first_solution_expansion"]} | {w["expansions"]} | {w["frontier_bound_checks"]} | {r["optimal_grid_cost_m"]:.6f} | {c["median_search_ms"]:.3f} | {r["median_search_ms"]:.3f} |')
lines += ['', '## No-route cases and all-case totals', '',
'All four disconnected cases are retained. Since no incumbent route exists, periodic methods perform zero frontier consultations and exactly the same expansion work as endpoint. Small timing differences there reflect control overhead and measurement variability, not avoided exploration.', '',
'| Method | Blocked expansions | Blocked cached ratio | Blocked on-demand ratio | All 24 cases on-demand ratio |',
'|---|---:|---:|---:|---:|']
for m in methods:
    a=agg(m,reachable=False); b=agg(m,'cached_connections',False)
    allratio=(a['sum_of_scenario_median_ms']+agg(m)['sum_of_scenario_median_ms'])/(agg('endpoint',reachable=False)['sum_of_scenario_median_ms']+agg('endpoint')['sum_of_scenario_median_ms'])
    lines.append(f'| {labels[m]} | {a["total_expansions"]:,} | {b["runtime_ratio_to_endpoint"]:.3f}x | {a["runtime_ratio_to_endpoint"]:.3f}x | {allratio:.3f}x |')
lines += ['', '## Variation across layouts', '',
'Ratio of summed per-case medians for on-demand checks; each row has four start/goal pairs. Below 1 is faster.', '',
'| Layout | Full frontier | Periodic 1 | Periodic 8 | Periodic 32 | Periodic 128 |',
'|---|---:|---:|---:|---:|---:|']
for layout in dict.fromkeys(r['layout'] for r in records):
    def total(m):
        return sum(r['median_search_ms'] for r in records if r['layout']==layout and r['mode']=='on_demand_checks' and r['method']==m)
    lines.append('| '+layout+' | '+' | '.join(f'{total(m)/total("endpoint"):.3f}x' for m in methods[1:])+' |')
lines += ['', '## Correctness, clearance and reproducibility', '',
f'- All {summary["measured_search_runs"]:,} measured runs matched independent Dijkstra shortest-path costs or its no-route outcome.',
'- Eight test methods passed, including 240 weighted-graph oracle comparisons, 80 hybrid expansion-prefix comparisons, nonoptimal-first-connection behavior, identical endpoints, disconnected graphs and cached/on-demand agreement.',
'- The run additionally checked matching first-route discovery and no-more-than-endpoint expansions for every periodic method and scenario. Deterministic counters and paths were checked across repetitions.',
f'- All reachable outputs were passed through the unchanged B-spline and continuous-clearance validation workflow. Accepted splines: '+', '.join(f'{labels[m]} {agg(m)["spline_accepted"]}/20' for m in methods)+'.',
f'- Minimum certified body-clearance lower bound: {summary["minimum_accepted_body_clearance_bound_m"]:.6f} m (requirement 1.25 m). The 5 x 2.5 m robot still uses its enclosing-circle model.',
f'- Upstream repository Python files unchanged: {summary["upstream_unchanged"]}.',
'- Controls were remeasured alongside hybrids. 24 cases x 6 methods x 2 modes x 7 repetitions = 2,016 measured runs, plus one warmup and one separate profiling run per combination. Run order seed: 20260927.',
'- Timings include setup, search, any on-demand edge geometry, and path reconstruction; exclude shared map/geometry preparation, independent oracle, smoothing, plotting and profiling. The cached condition uses prepared valid connections. The on-demand condition checks each encountered undirected candidate connection once per run and caches it.',
'- raw_runs.json preserves every timed repetition; case_results.json includes medians, quartiles, work counters and separate profiles. manifest.json contains scenarios, robot parameters, environment and source hashes. The plan fixes the tested intervals. Per-path JSON files retain grid routes and accepted analytic splines.', '',
'## Interpretation limits', '',
'These are small, reused development maps on one computer, not held-out evidence. Timing repetitions do not increase the number of independent scenarios. The best measured interval on this suite is not necessarily best elsewhere. A future adaptive rule needs independently specified triggers and evaluation on additional maps.', '',
'In particular, all four periodic variants perform identical work on the original map and endpoint pair, but their timing medians differ. Those differences cannot be attributed to the interval; they illustrate run-to-run timing variability. Small differences between aggregate timings also should not be treated as statistically established rankings. No formal significance claim is made.', '',
'The full-frontier control changes both search ordering and stopping; periodic methods change stopping only. Even identical expansion counts do not imply identical route geometry or smoothing. Cached results exclude the cost of preparing the graph, so those ratios describe the search phase only. The new implementation retains the prior full pairwise routine, computing both score arrays at each consultation; a specialized bound-only evaluator could be cheaper and has not been implemented or timed.', '',
'The baseline still uses Euclidean endpoint distance, rather than a stronger inexpensive eight-direction-grid heuristic. This experiment does not establish superiority over the best grid planner or a novel search algorithm. No adaptive map classification, rectangle-heading model or other engineering was added.', '',
'## Run again', '',
'Use run_assessment.ps1 to execute tests, the fixed experiment and report generation into a new rerun directory. The reference repository must remain available at the path configured in circle_planner.py.', '']
(out/'Experiment_report.md').write_text('\n'.join(lines),encoding='utf-8')
print('\n'.join(lines[:25]))
