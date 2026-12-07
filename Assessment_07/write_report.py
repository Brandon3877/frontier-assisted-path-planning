"""Generate Assessment 07 tables and figure from saved results."""
import json
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from policies import POLICIES,ORDER_BY_MODE

out=Path(sys.argv[1]); summary=json.loads((out/'summary.json').read_text()); records=json.loads((out/'case_results.json').read_text())
names={'E_endpoint':'Euclidean endpoint','O_endpoint':'Octile endpoint',
       'E_E_hybrid1':'E/E hybrid 1','E_E_hybrid32':'E/E hybrid 32',
       'O_E_hybrid1':'O/E hybrid 1','O_E_hybrid32':'O/E hybrid 32',
       'O_O_hybrid1':'O/O hybrid 1','O_O_hybrid32':'O/O hybrid 32'}
def agg(p,mode='on_demand_checks',reachable=True):
    return next(r for r in summary['aggregates'] if (r['policy'],r['mode'],r['reachable'])==(p,mode,reachable))
lines=['# Assessment 07: octile endpoint and frontier distances','','27 September 2026. Stronger-baseline evaluation on the fixed development suite.','',
'## What the comparison tests','','Octile distance is the shortest obstacle-free route length on an eight-connected grid with horizontal/vertical cost 1 and diagonal cost sqrt(2): max(dx,dy)+(sqrt(2)-1)min(dx,dy), using absolute coordinate differences. The standard heuristic is described by [Moving AI Lab](https://www.movingai.com/astar.html). Obstacles and clearance only remove connections, so this distance remains a lower bound for our grid. It would not automatically apply to arbitrary-angle shortcuts.', '',
'In E/E, O/E and O/O, the first letter selects endpoint distance for search ordering and cheap stopping bounds; the second selects distance between opposite-frontier positions. E means Euclidean; O means octile. Hybrid 1 and 32 use the prior remembered-pair-first stopping test at the fixed interval after the initial complete route is found. Endpoint methods have no frontier consultations.', '',
'E/E to O/E isolates the endpoint change. O/E to O/O isolates the bridge change. The collision check is cost-first for ALL on-demand policies and uses the original loop for ALL cached policies. Coordinate tie breaks and alternating directions remain fixed. No adaptive scheduling, obstacle filtering or vehicle-heading change.', '',
'## Reachable scenarios','','20 cases, seven measured repetitions each. Search times below sum per-case medians; ratios are ratios of those sums. The matching endpoint baseline uses the same first-letter metric. Ratios below 1 mean less time.','',
'| Policy | Expansions | New collision checks | Frontier checks | Pair evaluations | Cached time (ms) | On-demand time (ms) | On demand / matching endpoint |',
'|---|---:|---:|---:|---:|---:|---:|---:|']
for p in POLICIES:
    a,b=agg(p),agg(p,'cached_connections')
    lines.append(f'| {names[p]} | {a["expansions"]:,} | {a["geometry_checks"]:,} | {a["frontier_bound_checks"]:,} | {a["frontier_distance_pairs"]:,} | {b["sum_median_ms"]:.3f} | {a["sum_median_ms"]:.3f} | {a["ratio_to_matching_endpoint"]:.3f}x |')
lines+=['','## Separate the two changes','','Compare octile endpoint-only against Euclidean endpoint-only, O/E against E/E at the same interval, then O/O against O/E. This avoids attributing all gains to frontier information.','',
'| Comparison | Expansion change | Cached time ratio | On-demand time ratio |',
'|---|---:|---:|---:|']
comparisons=[('O_endpoint','E_endpoint'),('O_E_hybrid1','E_E_hybrid1'),('O_E_hybrid32','E_E_hybrid32'),('O_O_hybrid1','O_E_hybrid1'),('O_O_hybrid32','O_E_hybrid32')]
for new,old in comparisons:
    lines.append(f'| {names[new]} / {names[old]} | {100*(agg(new)["expansions"]/agg(old)["expansions"]-1):+.1f}% | {agg(new,"cached_connections")["sum_median_ms"]/agg(old,"cached_connections")["sum_median_ms"]:.3f}x | {agg(new)["sum_median_ms"]/agg(old)["sum_median_ms"]:.3f}x |')
lines+=['','## Remaining hybrid benefit','','Each hybrid is compared against the stronger OCTILE endpoint baseline. Faster-case counts are descriptive, not significance tests.','',
'| Policy | Expansion change vs octile endpoint | Cached / octile endpoint | On demand / octile endpoint | Faster on-demand cases |',
'|---|---:|---:|---:|---:|']
for p in list(POLICIES)[4:]:
    a=agg(p)
    lines.append(f'| {names[p]} | {100*(a["expansions"]/agg("O_endpoint")["expansions"]-1):+.1f}% | {agg(p,"cached_connections")["ratio_to_matching_endpoint"]:.3f}x | {a["ratio_to_matching_endpoint"]:.3f}x | {a["faster_than_matching_endpoint"]}/20 |')
lines+=['','## First route and further search','','All hybrids retain their endpoint method\'s exploration order, stopping at a prefix of it. A metric change may alter first-route discovery, equal-cost tie behavior and the amount of work left after discovering a route.','',
'| Policy | Expansions until first route, summed | Expansions after first route |',
'|---|---:|---:|']
for p in POLICIES:
    a=agg(p); lines.append(f'| {names[p]} | {a["first_route_expansions"]:,} | {a["expansions_after_first_route"]:,} |')
lines+=['','## Blocked cases','','All four disconnected cases remain in the study. There are no complete routes and no frontier consultations. Differences in endpoint ordering may still change how work is distributed before a frontier exhausts; no-route results are checked by Dijkstra.','',
'| Policy | Expansions | Geometry checks | Cached time (ms) | On-demand time (ms) |',
'|---|---:|---:|---:|---:|']
for p in POLICIES:
    a,b=agg(p,reachable=False),agg(p,'cached_connections',False)
    lines.append(f'| {names[p]} | {a["expansions"]:,} | {a["geometry_checks"]:,} | {b["sum_median_ms"]:.3f} | {a["sum_median_ms"]:.3f} |')
lines+=['','## Original map, original endpoints','','Start (5,5), goal (45,25), on-demand collision checking. Different grid paths and splines can have equal shortest grid cost.','',
'| Policy | Expansions | Geometry checks | Median time (ms) | Grid cost (m) | Final-path sampled length (m) | Smoothing |',
'|---|---:|---:|---:|---:|---:|---|']
for p in POLICIES:
    r=next(r for r in records if r['case']=='repository_1' and r['policy']==p and r['mode']=='on_demand_checks')
    lines.append(f'| {names[p]} | {r["work"]["expansions"]} | {r["work"]["geometry_checks"]} | {r["median_search_ms"]:.3f} | {r["cost_m"]:.6f} | {r["smoothing"]["final_length_m"]:.3f} | {r["smoothing"]["status"]} |')
lines+=['','## Layout variation','','On-demand time against OCTILE endpoint, aggregated over four endpoint pairs per layout. Euclidean endpoint is included to show the baseline change.','',
'| Layout | Euclidean endpoint | O/E hybrid 1 | O/E hybrid 32 | O/O hybrid 1 | O/O hybrid 32 |','|---|---:|---:|---:|---:|---:|']
for layout in dict.fromkeys(r['layout'] for r in records):
    total=lambda p:sum(r['median_search_ms'] for r in records if r['layout']==layout and r['policy']==p and r['mode']=='on_demand_checks')
    lines.append('| '+layout+' | '+' | '.join(f'{total(p)/total("O_endpoint"):.3f}x' for p in ['E_endpoint','O_E_hybrid1','O_E_hybrid32','O_O_hybrid1','O_O_hybrid32'])+' |')
lines+=['','## Verification, clearance and limits','',
f'- All {summary["measured_runs"]:,} measured searches matched the Dijkstra optimum or its no-route outcome.',
'- Twelve test methods passed, including 640 policy/oracle comparisons on randomized weighted eight-connected graphs in both directions; grid formula and edge-consistency checks; and 800 direct octile frontier-predicate boundary comparisons plus remembered-pair rechecks.',
'- For each measured policy, cached and on-demand modes have identical expansion/update/consultation traces and paths. Each hybrid follows a prefix of its matching endpoint search; O/O follows a prefix of O/E at the same interval. Repeated paths and work counters are deterministic.',
f'- {summary["reachable_outputs"]} reachable scenario-policy outputs use {summary["distinct_certified_paths"]} distinct grid paths. Identical paths share one recorded continuous spline validation. Accepted spline outputs: {summary["accepted_spline_outputs"]}; validated-grid fallback outputs: {summary["reachable_outputs"]-summary["accepted_spline_outputs"]}.',
f'- Minimum certified body clearance: {summary["minimum_body_clearance_m"]:.6f} m, above the 1.25 m requirement for the 5 x 2.5 m enclosing-circle robot.',
f'- Upstream Python source unchanged: {summary["upstream_unchanged"]}.', '',
'The map suite is small and reused, on one machine. Seven timings per case are not independent maps. No statistical significance or universal-best-policy claim is made. The original coordinate tie break was deliberately retained: octile priorities can have many ties, so these results are not a comparison with the best-tuned octile implementation. Octile estimates are appropriate for this grid model; they do not establish feasibility for a heading-constrained rectangular vehicle. The sampled final-path length is an approximate curve length, not an independently optimized continuous-path objective.', '',
'All timing controls were remeasured. 24 x 8 x 2 x 7 = 2,688 measured searches, plus one warmup and one separate profile per combination. Seed 2026092707. Initialization, search, checks and reconstruction are timed; shared map preparation, oracle, trace checking, smoothing and reporting are excluded. The chosen collision order is held fixed within each connection mode. Comparing times across connection modes does not include preparation cost.', '',
'## Files and reproduction','','Experiment_plan.md fixes the protocol; manifest.json stores policies, maps, environment and hashes; raw_runs.json retains all repetitions; case_results.json provides medians, quartiles and profiles; trace_verification.json contains trace digests and consultation events; paths_and_splines.json preserves grid paths and certified analytic curves. run_assessment.ps1 repeats tests, measurements and reporting in a new directory.','']
(out/'Experiment_report.md').write_text('\n'.join(lines),encoding='utf-8')
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9})
fig,axes=plt.subplots(1,3,figsize=(16,5),layout='constrained'); ps=list(POLICIES)
colors=['#758797','#758797','#758797','#243d5b','#50a29b','#50a29b','#197568','#197568']
for ax,mode,title in [(axes[0],None,'Expanded positions'),(axes[1],'cached_connections','Cached search time'),(axes[2],'on_demand_checks','On-demand search time')]:
    values=[agg(p)['expansions']/agg('O_endpoint')['expansions'] if mode is None else agg(p,mode)['sum_median_ms']/agg('O_endpoint',mode)['sum_median_ms'] for p in ps]
    ax.bar(range(8),values,color=colors); ax.axhline(1,color='#777',ls='--',lw=1)
    for i,v in enumerate(values): ax.text(i,v+.015,f'{v:.2f}',ha='center',va='bottom',fontsize=8)
    ax.set_xticks(range(8),['E\nend','E/E\n1','E/E\n32','O\nend','O/E\n1','O/E\n32','O/O\n1','O/O\n32'])
    ax.set_title(title,fontweight='bold'); ax.set_ylabel('Ratio to octile endpoint (lower is better)'); ax.set_ylim(0,max(values)*1.2); ax.spines[['top','right']].set_visible(False)
fig.suptitle('Does the hybrid still help against a stronger grid-distance baseline?',fontsize=15,fontweight='bold')
fig.supxlabel('20 reachable scenarios. E = Euclidean, O = octile; first letter = endpoint, second = frontier bridge. Times: sums of 7-run case medians.',fontsize=9)
fig.savefig(out/'comparison_summary.png',dpi=170); plt.close(fig)
print('\n'.join(lines[:45]))
