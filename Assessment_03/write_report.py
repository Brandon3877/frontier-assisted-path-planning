"""Build the experiment report from measured data, without rerunning searches."""
import argparse
import json
import math
from pathlib import Path
import statistics


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    out=args.out
    summary=json.loads((out/'summary.json').read_text())
    records=json.loads((out/'case_results.json').read_text())
    manifest=json.loads((out/'manifest.json').read_text())
    names={'endpoint':'Straight-line endpoint','frontier_geometry':'Frontier geometry (user formula)','frontier_g':'Frontier + discovered cost'}
    main_effects={a['method']:a for a in summary['aggregates'] if a['reachable'] and a['mode']=='on_demand_checks'}
    timing_effect=100*(main_effects['frontier_g']['runtime_ratio_to_endpoint']-1)
    lines=['# Opposite-frontier information: controlled experiment','',
           '26 September 2026. A small implementation study; no new-algorithm or universal performance claim.','',
           '## Result','',
           f'All {summary["measured_search_runs"]:,} measured searches agreed with an independent Dijkstra calculation: the same minimum grid-route cost in each of {summary["reachable_scenarios"]} reachable scenarios, and no route in each of {summary["blocked_scenarios"]} blocked scenarios. Repetitions measure timing variability, not additional independent maps.','',
           'The tables below describe this implementation with fully refreshed frontier priorities and stopping bounds. Lower work and runtime are better.','',
           f'With on-demand collision checks, the discovered-cost frontier version changed total search expansions by {main_effects["frontier_g"]["expansion_change_percent"]:+.1f}% and aggregate runtime by {timing_effect:+.1f}% relative to endpoint distance. This supports examining a conditional computation tradeoff, not assuming a general speed improvement.','',
           '## Reachable scenarios: search work','',
           '| Method | Total expansions | Change from endpoint | Scenarios with fewer expansions | Extra frontier distance evaluations |',
           '|---|---:|---:|---:|---:|']
    for a in summary['aggregates']:
        if a['reachable'] and a['mode']=='cached_connections':
            lines.append(f'| {names[a["method"]]} | {a["total_expansions"]:,} | {a["expansion_change_percent"]:+.1f}% | {a["fewer_expansion_scenarios"] if a["method"]!="endpoint" else "—"}/20 | {a["frontier_distance_pairs"]:,} |')
    lines += ['', 'An expansion processes a grid position and examines its neighboring connections. A position processed more than once is counted more than once. Expansion counts are identical between the two connection-check conditions.','',
              '## Reachable scenarios: measured search time','',
              'Each entry uses the median of seven timings per scenario. The mean below is the mean of those 20 scenario medians. The overall time ratio is the sum of scenario medians divided by the corresponding endpoint sum; it is not the mean of per-scenario ratios.','',
              '| Connection checks | Method | Mean scenario median (ms) | Overall time ratio | Faster scenarios | Geometric-mean ratio |',
              '|---|---|---:|---:|---:|---:|']
    for a in summary['aggregates']:
        if a['reachable']:
            condition='Already cached' if a['mode']=='cached_connections' else 'During search'
            lines.append(f'| {condition} | {names[a["method"]]} | {a["sum_of_scenario_median_ms"]/a["scenario_count"]:.3f} | {a["runtime_ratio_to_endpoint"]:.3f}× | {a["faster_scenarios"] if a["method"]!="endpoint" else "—"}/20 | {a["geometric_mean_runtime_ratio"]:.3f}× |')
    lines += ['', 'A ratio below 1 means faster than the straight-line endpoint estimate. Ratios above 1 mean slower. Per-scenario timing quartiles, expansions, evaluation counts, and separate profiling measurements are in `case_results.json`. Every individual measured run is in `raw_runs.json`.','',
              '## Original repository map, original start and goal','',
              '| Method | Expansions | Grid cost (m) | Cached search median (ms) | On-demand median (ms) | Final smoothing outcome |',
              '|---|---:|---:|---:|---:|---|']
    for method in names:
        a=next(r for r in records if r['case']=='repository_1' and r['method']==method and r['mode']=='cached_connections')
        b=next(r for r in records if r['case']=='repository_1' and r['method']==method and r['mode']=='on_demand_checks')
        lines.append(f'| {names[method]} | {a["work"]["expansions"]} | {a["optimal_grid_cost_m"]:.6f} | {a["median_search_ms"]:.3f} | {b["median_search_ms"]:.3f} | {a["smoothing"]["status"]} |')
    lines += ['', 'These timings should not be compared directly with Assessment 02: the present runner uses different search management, complete shortest-path termination checks, and defined connection caching.','',
              '## Blocked cases','',
              '| Connection checks | Method | Total expansions, 4 cases | Mean scenario median (ms) | Time ratio |',
              '|---|---|---:|---:|---:|']
    for a in summary['aggregates']:
        if not a['reachable']:
            condition='Already cached' if a['mode']=='cached_connections' else 'During search'
            lines.append(f'| {condition} | {names[a["method"]]} | {a["total_expansions"]:,} | {a["sum_of_scenario_median_ms"]/4:.3f} | {a["runtime_ratio_to_endpoint"]:.3f}× |')
    lines += ['', 'These cases are reported separately rather than removed or pooled with successful queries.','',
              '## Smoothing and clearance','',
              '| Method | B-spline accepted | Validated grid fallback |',
              '|---|---:|---:|']
    for a in summary['aggregates']:
        if a['reachable'] and a['mode']=='cached_connections':
            lines.append(f'| {names[a["method"]]} | {a["spline_accepted"]}/20 | {a["grid_fallback"]}/20 |')
    lines += ['', f'Every final path retained the required 1.25 m geometric clearance under the enclosing-circle model. The smallest conservative body-clearance bound among final outputs was {summary["minimum_accepted_body_clearance_bound_m"]:.6f} m. Smoothing and its continuous validation were applied after the timing experiment and excluded from search timings. Grid path length equality does not imply identical curves or identical smoothed lengths.','',
              '## What was held constant','',
              '- Robot: 5 m by 2.5 m rectangle enclosed in a circle of radius 2.795084972 m; clearance 1.25 m; grid scale 1 m; obstacle cells are solid unit squares.',
              '- Six map layouts and four fixed endpoint pairs per layout; no scenario was dropped based on its result.',
              '- Eight movement directions, original conservative blocked-corner rule, and exact segment-to-obstacle clearance checks.',
              '- Alternating forward/backward expansions; forward first; coordinate tie-breaking; relaxation and reopening of improved positions.',
              '- A first meeting only supplies a complete-route candidate. All methods stop when the best known route cost is no greater than a valid global lower bound, or when a frontier empties.',
              '- Independent Dijkstra cost verification on every measured run, and unchanged B-spline generation plus geometric validation afterwards.','',
              'The endpoint method uses fixed Euclidean endpoint priorities and heap queues. Frontier geometry uses min[d(opposite root, v)+d(u,v)]. Frontier + discovered cost uses min[g_opposite(v)+d(u,v)]. The complete current opposite OPEN set is used, not all discovered positions and not a selected subset. One pairwise pass recalculates priorities in both directions before every expansion and termination check. NumPy evaluates these distances in batches; no spatial index, approximation, or stale-priority policy is used.','',
              'Frontier information is credited in both selection and stopping. For the frontier variants, the minimum refreshed priority gives a global lower bound because an undiscovered optimal route must still have an optimal-prefix/suffix pair on the complete frontiers. The geometric formulation is bounded by replacing a known prefix/suffix cost with a smaller straight-line estimate. This does not claim that either dynamic h is an admissible endpoint heuristic at every individual node. See `Experiment_plan.md` and `search_core.py` for the complete control rule.','',
              'The cached condition reuses a prevalidated adjacency list. The on-demand condition performs segment-clearance calculations when each candidate undirected connection is first encountered in a run, caching the result for that run. Both reuse inflated feasible grid positions. Map preparation is recorded separately; it is not included in reported search time. A separately prepared validated graph supplies the oracle but is not queried for edge validity during on-demand search.','',
              '## Timing and verification','',
              f'There were {len(manifest["cases"])} scenarios × 3 methods × 2 conditions × {manifest["measured_repetitions"]} measured repetitions = {summary["measured_search_runs"]:,} measured runs, plus one warmup and one separately instrumented profiling run for each of the 144 combinations. Run order was shuffled with seed 20260926. Primary timings include search setup, selection, stopping checks, path reconstruction, and on-demand geometry where applicable. They exclude plotting, smoothing, oracle computation and common map preparation.',
              '', 'Six test methods passed, including 120 comparisons against Dijkstra on 20 random weighted graphs in both directions, plus original-map checks in both connection conditions, same-endpoint behavior, first-connection handling, and the user\'s numerical example. The weighted tests exposed a result-accounting issue during development (geometric length used instead of weighted cost); it was corrected before the measured experiment. All final measured paths matched the independent oracle, and all returned paths were subsequently checked for continuous segment clearance.','',
              'The separate profile records selection/dynamic-rescoring time and geometry time. These are diagnostic measurements, not the primary timing samples. Selection timing excludes fixed-bound heap maintenance elsewhere in the loop, so it should not be interpreted as an exhaustive breakdown of all heuristic-related overhead.',
              '',f'Environment: Python {manifest["environment"]["python"]}, NumPy {manifest["environment"]["numpy"]}, SciPy {manifest["environment"]["scipy"]}, Matplotlib {manifest["environment"]["matplotlib"]}. Upstream Python sources unchanged: {summary["upstream_unchanged"]}. Source hashes, map cells, endpoints, configuration and run-order seed are preserved in `manifest.json`.','',
              '## Initial pilot retained as a sensitivity record','',
              'The first protocol kept endpoint-only stopping bounds for all variants and used frontier information only to choose nodes. Before inspecting comparative statistics, the protocol was refined to let frontier information also strengthen the stopping bound. The six completed initial repetitions (864 runs) and their source/plan/manifest remain in `pilot_endpoint_guard`; they are not pooled with the primary results. This avoids silently discarding the design history.','']
    pilot_file=out/'pilot_endpoint_guard'/'raw_runs.json'
    if pilot_file.exists():
        raw=json.loads(pilot_file.read_text())
        reachable={c['id'] for c in manifest['cases'] if c['oracle_cost_m'] is not None}
        lines += ['| Initial pilot, reachable cases | Method | Expansion change | Overall time ratio |',
                  '|---|---|---:|---:|']
        pilot_summary=[]
        for mode in ('cached_connections','on_demand_checks'):
            totals={}
            for method in names:
                entries=[r for r in raw if r['mode']==mode and r['method']==method and r['case'] in reachable]
                totals[method]=(sum(statistics.median(r['metrics']['search_ms'] for r in entries if r['case']==c) for c in reachable),
                                sum(next(r['metrics']['expansions'] for r in entries if r['case']==c) for c in reachable))
            for method in names:
                ratio=totals[method][0]/totals['endpoint'][0]
                change=100*(totals[method][1]/totals['endpoint'][1]-1)
                lines.append(f'| {mode} | {names[method]} | {change:+.1f}% | {ratio:.3f}× |')
                pilot_summary.append({'mode':mode,'method':method,'time_ratio':ratio,'expansion_change_percent':change})
        write=out/'pilot_sensitivity_summary.json'
        write.write_text(json.dumps(pilot_summary,indent=2),encoding='utf-8')
    lines += ['', '## Interpretation limits and use in the article','',
              'This experiment measures a concrete tradeoff in a small collection of artificial maps, on one computer and with one explicit refresh policy. It does not establish that opposite-frontier methods are generally faster or slower. Other data structures, update policies, map scales, collision-check costs and search-control algorithms can change the tradeoff. The primary experiment changes how both priority and termination use information; it is not a pure node-order-only comparison. The retained pilot isolates that distinction more narrowly.',
              '', 'The baseline is Euclidean endpoint distance. A stronger inexpensive fixed-grid heuristic, such as the shortest unobstructed eight-direction grid distance, was not included. The results therefore do not establish the best available heuristic. Runtime changes should not be attributed to improved path quality: all grid-route costs were equal to the same oracle for each scenario.',
              '', 'For the article, report the actual savings in expansions alongside runtime and distance-evaluation counts, state the caching condition, include the blocked cases, and retain the physical-clearance validation. The result can support an implementation-and-evaluation conclusion even when a proposed heuristic does not pay for its extra work. It does not establish algorithmic novelty. The initial pilot also shows that the primary improvements cannot be attributed to replacing h alone: using frontier information in the stopping bound materially changed the outcome.',
              '', 'Related work discussed before the experiment: [A*-Connect](https://www.cs.cmu.edu/~venkatrn/papers/icra16b.pdf) and [Front-to-Attractors](https://arxiv.org/html/2606.07047v2). Our runner is not a reproduction of those algorithms.',
              '', '## Files and rerunning','',
              r'Working copy: `<original-article-workspace>\Assessment_03`.',
              '', '`run_assessment.ps1` runs verification, the primary comparison, and this report generator into a new `rerun` folder. `comparison_summary.png` gives aggregate results; `scenario_runtime_ratios.png` shows individual cases; `maps_and_paths.png` shows all layouts. `path_*.json` records grid routes and accepted analytic splines. The original reference repository is required at its existing location.']
    (out/'Experiment_report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
