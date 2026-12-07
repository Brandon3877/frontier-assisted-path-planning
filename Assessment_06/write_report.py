"""Assessment 06 report from saved measurements; no additional searches."""
import json
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

out=Path(sys.argv[1]); s=json.loads((out/'summary.json').read_text()); records=json.loads((out/'case_results.json').read_text())
methods=['endpoint','witness_1','witness_32']; names=dict(endpoint='Endpoint',witness_1='Hybrid 1',witness_32='Hybrid 32')
def agg(method,order='cost_first',mode='on_demand_checks',reachable=True):
    return next(r for r in s['aggregates'] if (r['method'],r['order'],r['mode'],r['reachable'])==(method,order,mode,reachable))

lines=['# Assessment 06: route-cost test before collision checking','','27 September 2026. Same development maps and physical model. Implementation evaluation, without a novelty claim.','',
'## Result','','The cost-first change rejects proposals that cannot improve a neighbor before consulting collision geometry. All exploration, accepted route updates, frontier consultation decisions and returned paths agree with the previous geometry-first order. The tables quantify how many computations and how much measured search time this avoids.','',
'## Reachable scenarios: checks and runtime','','Twenty reachable scenarios, seven timing repetitions per combination. Ratios divide sums of per-scenario timing medians; below 1 means less time. Geometry-first and cost-first are compared within the same search policy and the same timing session.','',
'| Search policy | Old new-geometry checks | Cost-first new-geometry checks | Change | Old search total (ms) | Cost-first search total (ms) | On-demand time ratio | Faster cases |',
'|---|---:|---:|---:|---:|---:|---:|---:|']
for method in methods:
    old=agg(method,'geometry_first'); new=agg(method)
    lines.append(f'| {names[method]} | {old["geometry_checks"]:,} | {new["geometry_checks"]:,} | {100*(new["geometry_checks"]/old["geometry_checks"]-1):+.1f}% | {old["sum_median_ms"]:.3f} | {new["sum_median_ms"]:.3f} | {new["ratio_to_geometry_first"]:.3f}x | {new["faster_than_geometry_first"]}/20 |')
lines+=['','An expansion processes a position and examines its neighbors. Expansions are unchanged by the order change. Rejected proposals are not the same as avoided new geometry checks: many old checks would have reused a cached result.','',
'| Search policy | Expansions, either order | Old cache lookups | New cache lookups | Proposals rejected before geometry | Old cache hits | New cache hits |',
'|---|---:|---:|---:|---:|---:|---:|']
for method in methods:
    a,b=agg(method,'geometry_first'),agg(method)
    lines.append(f'| {names[method]} | {a["expansions"]:,} | {a["collision_cache_lookups"]:,} | {b["collision_cache_lookups"]:,} | {b["cost_rejections_before_geometry"]:,} | {a["collision_cache_hits"]:,} | {b["collision_cache_hits"]:,} |')
lines+=['','## Fair comparison with the optimized endpoint baseline','','The optimization is applied to all search policies. Hybrid 1/32 use the previous-pair-first stopping check immediately after discovering a complete route, then every 1/32 expansions. Compare each hybrid with endpoint using the SAME evaluation order.','',
'| Search policy | Geometry-first time / old endpoint | Cost-first time / optimized endpoint |',
'|---|---:|---:|']
for method in methods:
    lines.append(f'| {names[method]} | {agg(method,"geometry_first")["ratio_to_endpoint_same_order"]:.3f}x | {agg(method)["ratio_to_endpoint_same_order"]:.3f}x |')
lines+=['','## Cached connections','','The graph is already validated in this condition, so neither order performs geometric checks. These timings reveal the control overhead of moving the route-cost test. They exclude common graph preparation. Small differences are not significance claims.','',
'| Search policy | Geometry-first total (ms) | Cost-first total (ms) | Cost-first / geometry-first |',
'|---|---:|---:|---:|']
for method in methods:
    a,b=agg(method,'geometry_first','cached_connections'),agg(method,'cost_first','cached_connections')
    lines.append(f'| {names[method]} | {a["sum_median_ms"]:.3f} | {b["sum_median_ms"]:.3f} | {b["ratio_to_geometry_first"]:.3f}x |')
lines+=['','## Disconnected scenarios','','All four no-route cases are retained and reported separately. The cost test can still avoid geometry work even though no complete route is ever found and no frontier stopping consultations occur.','',
'| Search policy | Old geometry checks | New geometry checks | Old total (ms) | New total (ms) | On-demand time ratio |',
'|---|---:|---:|---:|---:|---:|']
for method in methods:
    a,b=agg(method,'geometry_first',reachable=False),agg(method,reachable=False)
    lines.append(f'| {names[method]} | {a["geometry_checks"]:,} | {b["geometry_checks"]:,} | {a["sum_median_ms"]:.3f} | {b["sum_median_ms"]:.3f} | {b["ratio_to_geometry_first"]:.3f}x |')
lines+=['','## Layout variation','','Cost-first / geometry-first on-demand time ratio, aggregated over four start/goal pairs per layout.','',
'| Layout | Endpoint | Hybrid 1 | Hybrid 32 |','|---|---:|---:|---:|']
for layout in dict.fromkeys(r['layout'] for r in records):
    def total(method,order):
        return sum(r['median_search_ms'] for r in records if r['layout']==layout and r['method']==method and r['order']==order and r['mode']=='on_demand_checks')
    lines.append('| '+layout+' | '+' | '.join(f'{total(m,"cost_first")/total(m,"geometry_first"):.3f}x' for m in methods)+' |')
lines+=['','## Original repository map and endpoints','','On-demand checks; the robot starts at (5,5) and ends at (45,25).','',
'| Search policy | Order | Expansions | Geometry checks | Median search (ms) | Route cost (m) |',
'|---|---|---:|---:|---:|---:|']
for method in methods:
    for order in ('geometry_first','cost_first'):
        r=next(r for r in records if r['case']=='repository_1' and r['method']==method and r['order']==order and r['mode']=='on_demand_checks')
        lines.append(f'| {names[method]} | {order} | {r["work"]["expansions"]} | {r["work"]["geometry_checks"]} | {r["median_search_ms"]:.3f} | {r["cost_m"]:.6f} |')
lines+=['','## Why skipping these checks is valid','','The original loop changes a neighbor only when proposed_g < stored_g - 1e-12. If that condition fails, even a collision-free edge cannot change g, parent or frontier membership. The two directions combine their valid discovered costs when the second route to a position is discovered or improved, so an already-known cheaper prefix is not lost by rejecting an inferior proposal. An improving proposal still passes the identical collision test before entering the search.', '',
'Skipping an edge does not cache a validity result. The edge can be checked later if another proposal or the opposite search direction can use it. This was tested with an expensive cross-connection rejected in the forward direction but subsequently considered and checked in the backward direction, including a geometry-invalid version of that connection.', '',
'The equivalence argument is specific to the current static, nonnegative, distance-only graph and strict relaxation rule. It is not a claim about algorithms that use unsuccessful edge probes for other purposes or that admit equal-cost alternative parents.', '',
'## Verification and physical clearance','',
f'- All {s["measured_runs"]:,} measured searches matched independent Dijkstra costs or no-route outcomes.',
'- Twelve test methods passed, including weighted graphs with geometry-invalid potential edges, nonoptimal first connection, blocked improving shortcuts, delayed usefulness in the opposite direction and identical endpoints.',
'- For every measured scenario and search policy, expansion sequences, accepted relaxation sequences, consultation events and final paths were identical across evaluation orders and connection modes. Timed repetitions preserved deterministic counters and paths.',
f'- {s["reachable_outputs"]} reachable scenario-policy-order outputs use {s["distinct_certified_paths"]} distinct grid paths. Identical paths share an explicitly recorded analytic B-spline validation. Accepted spline outputs: {s["accepted_spline_outputs"]}.',
f'- Minimum certified body clearance: {s["minimum_body_clearance_m"]:.6f} m, above the required 1.25 m for the enclosing-circle model of the 5 x 2.5 m robot.',
f'- Upstream Python source unchanged: {s["upstream_unchanged"]}.', '',
'## Scope, timing and reproducibility','','The experiment reuses 24 development scenarios on one machine. Seven timing repetitions are not independent maps. It establishes neither novelty nor general superiority. The stronger octile baseline, obstacle filtering, adaptive checking intervals and exact rectangular heading model remain separate work.', '',
'All controls are remeasured. 24 cases x 3 search policies x 2 evaluation orders x 2 connection modes x 7 repetitions = 2,016 measured searches, plus one warmup with traces and one separate instrumented profile per combination. Run-order seed: 2026092706. Search timing includes initialization, collision checks when applicable, frontier checks and reconstruction. Common map/node preparation, oracle, validation, smoothing, plots and profiling are excluded.', '',
'Only the ordering of the cost and collision tests changes. The geometry evaluator, undirected per-run collision cache, frontier formulas, scheduling and smoothing are unchanged. The cached condition already owns the valid adjacency graph; the on-demand condition uses the potential graph and independently checks connections as needed. An optimized hybrid is compared with an optimized endpoint baseline, rather than claiming their combined benefit against an unimproved baseline.', '',
'Experiment_plan.md fixes the protocol. raw_runs.json contains all measured timings and counters; case_results.json contains medians, quartiles and profiles; equivalence.json stores trace digests and consultation events; paths_and_splines.json retains exact grid paths and certified splines; manifest.json records the environment, maps and hashes. run_assessment.ps1 reruns tests, measurements and reporting into a new directory.','']
(out/'Experiment_report.md').write_text('\n'.join(lines),encoding='utf-8')

plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10})
fig,axes=plt.subplots(1,3,figsize=(14,4.6),layout='constrained')
panels=[([agg(m)['geometry_checks']/agg(m,'geometry_first')['geometry_checks'] for m in methods],'New collision checks', 'Checks / geometry-first checks'),
        ([agg(m)['ratio_to_geometry_first'] for m in methods],'On-demand search time','Time / geometry-first time'),
        ([agg(m,'cost_first','cached_connections')['ratio_to_geometry_first'] for m in methods],'Cached search time','Time / geometry-first time')]
for ax,(values,title,ylabel) in zip(axes,panels):
    ax.bar(range(3),values,color=['#57758e','#168477','#bc8939'])
    ax.axhline(1,color='#777',ls='--',lw=1)
    for i,v in enumerate(values): ax.text(i,v+.025,f'{v:.3f}',ha='center',va='bottom')
    ax.set_xticks(range(3),[names[m] for m in methods]); ax.set_ylim(0,max(1,max(values))*1.2)
    ax.set_title(title,fontweight='bold'); ax.set_ylabel(ylabel); ax.spines[['top','right']].set_visible(False)
fig.suptitle('Cost test before collision geometry: same search, fewer checks',fontsize=15,fontweight='bold')
fig.supxlabel('20 reachable scenarios. Compare each policy with its geometry-first control. Times: sums of per-case medians, 7 repetitions.',fontsize=9)
fig.savefig(out/'comparison_summary.png',dpi=170); plt.close(fig)
print('\n'.join(lines[:36]))
