"""Render Assessment 09 evidence without changing experimental policies."""
import json
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from policies import POLICIES

out=Path(sys.argv[1]); summary=json.loads((out/'summary.json').read_text()); records=json.loads((out/'case_results.json').read_text())
names={p:('Euclidean endpoint' if p[0]=='E' else 'Octile endpoint' if p[0]=='O' else 'Fixed-32 hybrid')+' / '+('coordinate' if p.endswith('coordinate') else 'higher g') for p in POLICIES}
def agg(p,group='development',mode='on_demand_checks',reachable=True):
    return next(r for r in summary['aggregates'] if (r['policy'],r['group'],r['mode'],r['reachable'])==(p,group,mode,reachable))
lines=['# Assessment 09: exact-priority tie-breaking','','27 September 2026. Evaluation of a standard queue-ordering choice, with all prior scenarios retained.','',
'## Question and controlled change','',
'When f=g+h is exactly equal, should the planner prefer a larger g (the cost already accumulated from that direction\'s origin)? We compare this with the existing coordinate order. Primary f is unchanged; this is not weighted A*. Remaining ties use node id, which orders x then y. Forward g starts at the start position; backward g starts at the goal.','',
'The six policies cross coordinate/higher-g ordering with Euclidean endpoint, octile endpoint, and the octile-endpoint/Euclidean-bridge fixed-32 stopping hybrid. The hybrid first consults after finding a route, then every 32 expansions, unless the cheap endpoint bound permits stopping first. Only the stopping decision uses opposite-frontier information. All other rules are fixed.','',
'Higher-g tie-breaking is established practice: [Moving AI Lab explains and illustrates it](https://www.movingai.com/astar.html). An equal f may cover many possible continuations; favoring larger accumulated g can avoid exploring some alternatives before reaching a useful connection. It can also change the chosen route and subsequent collision work, so performance must be measured rather than presumed.','',
'Only EXACT floating-point ties invoke the secondary rule. Mathematically equal costs may differ slightly in machine representation. No rounding or tolerance grouping is added. The global stopping bounds still use the minimum unmodified f and the inherited numerical tolerances.','',
'## Reachable scenarios','',
'Twenty reachable cases are from the original development suite; twelve are variations introduced in Assessment 08. Both sets have already been seen. The latter is not held-out validation for this experiment. Times below are sums of per-case medians from seven shuffled repetitions. Lower is better. Cached mode has already validated connections; on-demand mode performs geometric checks during search and uses cost-first screening. Preparation is outside both timings.']
for group,title in [('development','Original development cases'),('new_variations','Previously seen variations')]:
    lines+=['',f'### {title}','','| Policy | Expansions | Geometry checks | Frontier pairs | Cached ms | On-demand ms | Time / coordinate counterpart |','|---|---:|---:|---:|---:|---:|---:|']
    for p in POLICIES:
        a,b=agg(p,group),agg(p,group,'cached_connections')
        lines.append(f'| {names[p]} | {a["expansions"]:,} | {a["geometry_checks"]:,} | {a["frontier_distance_pairs"]:,} | {b["sum_median_ms"]:.3f} | {a["sum_median_ms"]:.3f} | {a["ratio_to_coordinate"]:.3f}x |')
lines+=['','## Fair hybrid comparisons','','Compare each hybrid with octile endpoint search using the SAME tie rule. Point-median regression counts and worst observed ratios describe this run, not significance tests or theoretical bounds.','',
'| Group | Hybrid tie | Expansion reduction | On-demand / endpoint | Cached / endpoint | On-demand slower cases | Worst on-demand ratio |','|---|---|---:|---:|---:|---:|---:|']
for group in ('development','new_variations'):
    for tie in ('coordinate','higher_g'):
        a,b=agg('H_'+tie,group),agg('O_'+tie,group)
        lines.append(f'| {group} | {tie} | {100*(1-a["expansions"]/b["expansions"]):.1f}% | {a["ratio_to_endpoint"]:.3f}x | {agg("H_"+tie,group,"cached_connections")["ratio_to_endpoint"]:.3f}x | {a["slower_than_endpoint"]}/{a["scenario_count"]} | {a["worst_ratio_to_endpoint"]:.3f}x |')
lines+=['','## Tie-rule regressions','','Counts compare higher g with coordinate ordering, within the same planner, on reachable cases. Small timing differences may be noise.','',
'| Group | Planner | Slower cases | Worst time ratio |','|---|---|---:|---:|']
for group in ('development','new_variations'):
    for p in ('E_higher_g','O_higher_g','H_higher_g'):
        a=agg(p,group)
        lines.append(f'| {group} | {names[p]} | {a["slower_than_coordinate"]}/{a["scenario_count"]} | {a["worst_ratio_to_coordinate"]:.3f}x |')
lines+=['','## Blocked scenarios','','There are four blocked cases in each group. No complete route exists, so no policy performs a frontier consultation. Tie ordering can still change route updates and collision checks while exhausting the reachable search regions.','',
'| Group | Policy | Expansions | Geometry checks | On-demand ms | Cached ms |','|---|---|---:|---:|---:|---:|']
for group in ('development','new_variations'):
    for p in POLICIES:
        a=agg(p,group,reachable=False)
        lines.append(f'| {group} | {names[p]} | {a["expansions"]:,} | {a["geometry_checks"]:,} | {a["sum_median_ms"]:.3f} | {agg(p,group,"cached_connections",False)["sum_median_ms"]:.3f} |')
lines+=['','## Original repository map: (5,5) to (45,25)','','| Policy | Expansions | First-route expansion | Geometry checks | On-demand ms | Grid cost m |','|---|---:|---:|---:|---:|---:|']
for p in POLICIES:
    r=next(r for r in records if r['case']=='repository_1' and r['policy']==p and r['mode']=='on_demand_checks')
    lines.append(f'| {names[p]} | {r["work"]["expansions"]} | {r["work"]["first_solution_expansion"]} | {r["work"]["geometry_checks"]} | {r["median_search_ms"]:.3f} | {r["cost_m"]:.6f} |')
lines+=['','## Explaining the extra work','',
'In the original reachable cases, octile higher-g ordering reduces expansions from 7,419 to 7,253 but increases accepted route updates from 13,740 to 15,159 and geometry checks from 13,171 to 14,443. Cost-first screening discards a neighbor proposal only when it cannot improve the recorded cost. Changing exploration order changes those recorded costs when proposals arrive. Consequently, fewer expansions need not mean fewer accepted proposals or geometric checks.','',
'A separate, untimed trace inspection provides two concrete examples (route_diagnostics.json). On the repository map, the octile policies both expand 496 states and discover their first route at expansion 352. Yet improvements to already discovered directional states rise from 175 to 299 under higher g, while geometry checks rise from 635 to 730. Thus the additional work is not explained by more expansions.','',
'On the open map from (5,5) to (45,25), higher g finds a first route at expansion 55, earlier than coordinate ordering at 92. But that first route costs 49.941125 m, above the final optimum 48.284271 m. It finishes at expansion 107, with 363 geometry checks, compared with 92 expansions and 223 checks for coordinate ordering. Earlier connection is not necessarily earlier completion of the shortest-route search. These are post-measurement illustrations, not additional tuning cases.','',
'The smaller variation suite shows a different balance: octile higher g reduces expansions from 4,022 to 3,520 but geometric checks only from 8,058 to 7,954. This helps explain why its reduction in on-demand time is much smaller than its reduction in expansion count.','',
'## Verification, safety and reproducibility','',
f'- All {summary["measured_runs"]:,} measured searches matched independent Dijkstra shortest-grid-route cost or no-route outcome.',
'- Thirteen test methods passed, including 480 comparisons of all six policies on 40 random weighted graphs in both directions, exact and close-but-unequal priority ordering, coordinate-order compatibility and inherited search checks.',
'- Connection modes agree on paths and expansion/update/consultation traces within each policy. Each hybrid expands a prefix of its matching endpoint baseline. All repetitions reproduce counters and routes.',
f'- {summary["reachable_outputs"]} reachable scenario-policy outputs correspond to {summary["distinct_certified_paths"]} distinct validated grid paths. Accepted spline outputs: {summary["accepted_spline_outputs"]}; validated-grid fallbacks: {summary["reachable_outputs"]-summary["accepted_spline_outputs"]}. Duplicate paths share one recorded validation.',
f'- Minimum certified body clearance: {summary["minimum_body_clearance_m"]:.6f} m for the 5 x 2.5 m robot modeled by its enclosing circle, against the required 1.25 m. Analytic cubic B-spline validation and grid fallback are unchanged.',
f'- Upstream Python files unchanged: {summary["upstream_unchanged"]}.','',
'Forty cases x six policies x two modes x seven repetitions = 3,360 measured searches, plus one traced warmup and one separate profile per combination. Seed 2026092709. Search timing includes initialization, queue operations, consultation, applicable collision checks and reconstruction. Map preparation, oracle, traces, profiles, smoothing and reporting are excluded. Timings from different assessments are not directly compared.','',
'These are small synthetic maps on one machine, with repeated endpoint pairs and previously examined layouts. Repetitions measure timing variability, not independent environmental diversity. Exact-f ordering effects depend on the implementation and floating-point representation. Grid shortest-path agreement is distinct from optimality or vehicle feasibility of the smoothed curve; heading and turning-radius constraints remain outside this enclosing-circle model.','',
'Experiment_plan.md records the protocol. manifest.json records maps, versions and source hashes. raw_runs.json preserves every run; case_results.json includes timing quartiles and counters. trace_verification.json and paths_and_splines.json preserve trace checks and exact curves. audit.json reconciles raw counters, source hashes and historical coordinate controls. run_assessment.ps1 reproduces tests, measurements and reporting into a fresh output folder.','']
(out/'Experiment_report.md').write_text('\n'.join(lines),encoding='utf-8')
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10})
fig,axes=plt.subplots(2,3,figsize=(14,8),layout='constrained'); ps=list(POLICIES)
colors=['#91b7ce','#245b7e','#94c1aa','#23674b','#e1b681','#ad6325']
for row,group in enumerate(('development','new_variations')):
    data=[([agg(p,group)['expansions']/agg('O_coordinate',group)['expansions'] for p in ps],'Expansions'),
          ([agg(p,group,'cached_connections')['sum_median_ms']/agg('O_coordinate',group,'cached_connections')['sum_median_ms'] for p in ps],'Cached search time'),
          ([agg(p,group)['sum_median_ms']/agg('O_coordinate',group)['sum_median_ms'] for p in ps],'On-demand search time')]
    for ax,(values,title) in zip(axes[row],data):
        ax.bar(range(6),values,color=colors); ax.axhline(1,color='#777',ls='--',lw=1)
        for i,v in enumerate(values): ax.text(i,v+.02,f'{v:.2f}',ha='center',fontsize=8)
        ax.set_xticks(range(6),['E\ncoord.','E\nhigh g','O\ncoord.','O\nhigh g','H\ncoord.','H\nhigh g']); ax.set_ylim(0,max(1,max(values))*1.2)
        ax.set_title(('Original cases: ' if row==0 else 'Seen variations: ')+title,fontsize=10,fontweight='bold'); ax.spines[['top','right']].set_visible(False)
fig.suptitle('Does choosing higher g when priorities tie strengthen the baseline?',fontsize=16,fontweight='bold')
fig.supxlabel('Reachable cases. Ratios to octile endpoint with coordinate ties. E: Euclidean; O: octile; H: fixed-32 hybrid. Lower is better.',fontsize=9)
fig.savefig(out/'comparison_summary.png',dpi=170); plt.close(fig)
print('Report and comparison figure written.')
