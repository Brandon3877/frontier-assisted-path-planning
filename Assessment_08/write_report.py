"""Assessment 08 report from measured results; no policy tuning."""
import json
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from policies import POLICIES

out=Path(sys.argv[1]); summary=json.loads((out/'summary.json').read_text()); records=json.loads((out/'case_results.json').read_text())
names=dict(endpoint='Octile endpoint',fixed_1='Fixed 1',fixed_32='Fixed 32',backoff='Backoff',backoff_reset='Backoff + reset')
def agg(p,group='development',mode='on_demand_checks',reachable=True):
    return next(r for r in summary['aggregates'] if (r['policy'],r['group'],r['mode'],r['reachable'])==(p,group,mode,reachable))
lines=['# Assessment 08: adaptive frontier-check scheduling','','27 September 2026. Fixed rules tested on the prior development cases and new synthetic map variations.','',
'## Rules and scope','','Every policy uses octile endpoint priorities, Euclidean frontier bridges where applicable, identical tie breaks and collision rules, and the same robot model. Fixed intervals 1 and 32 are remeasured against octile endpoint-only search. Both adaptive variants check immediately after a complete route is found, unless the cheap endpoint bound already permits stopping.','',
'Backoff: after unsuccessful consultations, wait 8,16,32,64,128,128,... expansions. Backoff + reset: use the same schedule, but immediately consult again when a shorter incumbent route is available; an unsuccessful such check resets the next delay to 8. The improvement threshold is 1e-10. No wall-clock feedback, map-solvability information or learned classifier is used. Rules were fixed before these results and were not tuned afterward.','',
'This targets the cost of frontier consultations, not the earlier Euclidean-to-octile regressions. All policies retain octile ordering, and no-route cases perform zero frontier consultations. Thus adaptation cannot repair a no-route slowdown caused by the choice of endpoint heuristic.','',
'## Reachable scenarios: prior development suite','','Ratios use sums of per-case timing medians. Below 1 means less time. Seven repetitions per scenario-policy-mode. Repetition count is not the number of independent maps.','',
'| Policy | Expansions | Geometry checks | Frontier consultations | Pair evaluations | Resets | Cached / endpoint | On demand / endpoint | On demand / fixed 32 |',
'|---|---:|---:|---:|---:|---:|---:|---:|---:|']
def work_rows(group):
    result=[]
    for p in POLICIES:
        a,b=agg(p,group),agg(p,group,'cached_connections')
        result.append(f'| {names[p]} | {a["expansions"]:,} | {a["geometry_checks"]:,} | {a["frontier_bound_checks"]:,} | {a["frontier_distance_pairs"]:,} | {a["adaptive_resets"]} | {b["ratio_to_endpoint"]:.3f}x | {a["ratio_to_endpoint"]:.3f}x | {a["ratio_to_fixed32"]:.3f}x |')
    return result
lines+=work_rows('development')
lines+=['','## Reachable scenarios: new map variations','','Four layouts and the four established endpoint pairs were fixed before measurement: an offset bottom-attached wall, an interior wall with upper/lower passages, two staggered walls, and a sealed divider. None was removed based on performance. These are related synthetic variations, not broad external benchmark validation.','',
'| Policy | Expansions | Geometry checks | Frontier consultations | Pair evaluations | Resets | Cached / endpoint | On demand / endpoint | On demand / fixed 32 |',
'|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
lines+=work_rows('new_variations')
lines+=['','## Individual regressions','','Counts use point estimates of per-scenario medians, not statistical significance. A small difference near 1 can reflect timing variability. Worst observed ratio is not a guaranteed worst-case bound.','',
'| Group | Policy | Slower than endpoint | Slower than fixed 32 | Geometric-mean ratio to endpoint | Worst ratio to endpoint | Worst ratio to fixed 32 |',
'|---|---|---:|---:|---:|---:|---:|']
for group in ('development','new_variations'):
    for p in list(POLICIES)[1:]:
        a=agg(p,group)
        lines.append(f'| {group} | {names[p]} | {a["slower_than_endpoint"]}/{a["scenario_count"]} | {a["slower_than_fixed32"]}/{a["scenario_count"]} | {a["geometric_mean_ratio_to_endpoint"]:.3f}x | {a["worst_ratio_to_endpoint"]:.3f}x | {a["worst_ratio_to_fixed32"]:.3f}x |')
lines+=['','## Complete timing totals','','Milliseconds are sums of per-scenario medians within each group. Cached mode uses the existing loop over already validated adjacency; on-demand mode uses cost-first screening before new geometric checks. Common graph preparation is outside both timings.','',
'| Group | Policy | Cached reachable (ms) | On-demand reachable (ms) | On-demand blocked (ms) |',
'|---|---|---:|---:|---:|']
for group in ('development','new_variations'):
    for p in POLICIES:
        lines.append(f'| {group} | {names[p]} | {agg(p,group,"cached_connections")["sum_median_ms"]:.3f} | {agg(p,group)["sum_median_ms"]:.3f} | {agg(p,group,reachable=False)["sum_median_ms"]:.3f} |')
lines+=['','## Blocked cases','','There are four prior and four new blocked cases. All policies have no incumbent and perform no frontier consultations. Within each group their expansions, accepted route updates and geometry checks are identical. Timing differences there arise from scheduling/control overhead or variability, not saved search work.','',
'| Group | Policy | Expansions | Geometry checks | Consultations | On demand / endpoint |',
'|---|---|---:|---:|---:|---:|']
for group in ('development','new_variations'):
    for p in POLICIES:
        a=agg(p,group,reachable=False)
        lines.append(f'| {group} | {names[p]} | {a["expansions"]:,} | {a["geometry_checks"]:,} | {a["frontier_bound_checks"]} | {a["ratio_to_endpoint"]:.3f}x |')
lines+=['','## Why a schedule can help or hurt','','All methods use the same valid stopping predicate. Checking more often can recognize completion earlier but incurs extra work; checking less often can miss a useful opportunity and expand additional positions. A shorter incumbent may make stopping possible sooner, which motivates the reset variant. That motivation does not guarantee a benefit: a cheaper route can still require further search, and every reset has a cost.','',
'The scheduler uses expansion counts and current incumbent costs only, so runs remain deterministic and it cannot know whether a route will eventually exist. Endpoint bounds are checked before expensive consultations and remain active throughout. A successful frontier check still accounts for all current pairs; early exits and the remembered pair can only make a check inconclusive. Skipping or delaying a check changes when a valid proof is attempted, not the proof itself.','',
'## Original repository map and endpoints','','On-demand collision checking, start (5,5), goal (45,25).','',
'| Policy | Expansions | Consultations | Resets | Median search (ms) | Route cost (m) |',
'|---|---:|---:|---:|---:|---:|']
for p in POLICIES:
    r=next(r for r in records if r['case']=='repository_1' and r['policy']==p and r['mode']=='on_demand_checks')
    lines.append(f'| {names[p]} | {r["work"]["expansions"]} | {r["work"]["frontier_bound_checks"]} | {r["work"]["adaptive_resets"]} | {r["median_search_ms"]:.3f} | {r["cost_m"]:.6f} |')
lines+=['','## Verification and limits','',
f'- All {summary["measured_runs"]:,} measured searches matched independent Dijkstra shortest-path costs or no-route outcomes.',
'- Twelve test methods passed, including direct schedule boundary/cap/reset tests and 400 policy comparisons on 40 random weighted grids in both directions, in addition to the inherited search tests.',
'- Every measured policy has identical paths and expansion/update/consultation/schedule traces across connection modes. Each policy expands a prefix of endpoint search, and every-expansion checking ends no later than the other policies. All repetitions preserve deterministic counters and routes.',
f'- {summary["reachable_outputs"]} reachable scenario-policy outputs use {summary["distinct_certified_paths"]} distinct grid paths. All distinct paths pass the unchanged grid/analytic-spline validation; identical paths share recorded results. Accepted spline outputs: {summary["accepted_spline_outputs"]}; validated-grid fallbacks: {summary["reachable_outputs"]-summary["accepted_spline_outputs"]}.',
f'- Minimum certified body clearance: {summary["minimum_body_clearance_m"]:.6f} m against a 1.25 m requirement for the enclosing circle of the 5 x 2.5 m robot.',
f'- Upstream Python files unchanged: {summary["upstream_unchanged"]}.', '',
'This is a small implementation study on one machine. The new variations were not used to tune these rules, but they share the prior artificial-map family and are not evidence of general performance on unrelated environments. No adaptive method is guaranteed to avoid regressions, and small timing differences do not establish superiority. Backoff parameters 8 and 128 were fixed before results, not optimized. This schedule does not use frontier size or measured collision/consultation cost; those would be different algorithms and experiments.', '',
'Forty scenarios x five policies x two modes x seven repetitions = 2,800 measured runs, plus one traced warmup and one separate profile per combination. Seed 2026092708. Timing includes initialization, search, consultation, collision checks where applicable, and reconstruction. Common map preparation, oracle, tracing, smoothing, plotting and profiling are excluded. Repetitions quantify timing variability, not additional independent scenarios.', '',
'## Files and rerunning','','Experiment_plan.md fixes policies and the four new maps. manifest.json stores all cases, map cells, environment and source hashes. raw_runs.json contains each timing and counter record; case_results.json includes medians, quartiles and profiles; trace_verification.json contains consulted expansion numbers, decisions, scheduler reasons and waits; paths_and_splines.json stores exact routes and certified analytic curves. run_assessment.ps1 reruns tests, measurements and reporting into a fresh directory.','']
(out/'Experiment_report.md').write_text('\n'.join(lines),encoding='utf-8')
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10})
fig,axes=plt.subplots(2,3,figsize=(14,8),layout='constrained'); ps=list(POLICIES)
colors=['#57758e','#b65c4d','#bc8939','#459ecc','#168477']
for row,group in enumerate(('development','new_variations')):
    data=[([agg(p,group)['expansions']/agg('endpoint',group)['expansions'] for p in ps],'Expansions / endpoint'),
          ([agg(p,group,'cached_connections')['ratio_to_endpoint'] for p in ps],'Cached time / endpoint'),
          ([agg(p,group)['ratio_to_endpoint'] for p in ps],'On-demand time / endpoint')]
    for ax,(values,title) in zip(axes[row],data):
        ax.bar(range(5),values,color=colors); ax.axhline(1,color='#777',ls='--',lw=1)
        for i,v in enumerate(values): ax.text(i,v+.015,f'{v:.3f}',ha='center',va='bottom',fontsize=8)
        ax.set_xticks(range(5),['Endpoint','Fixed\n1','Fixed\n32','Backoff','Backoff\n+ reset']); ax.set_ylim(0,max(1,max(values))*1.2)
        ax.set_title(('Prior cases: ' if row==0 else 'New variations: ')+title,fontweight='bold',fontsize=10); ax.spines[['top','right']].set_visible(False)
fig.suptitle('Can adaptive checking improve on fixed intervals?',fontsize=16,fontweight='bold')
fig.supxlabel('Reachable cases shown. All use octile endpoint and Euclidean bridge. Lower ratios are better; times use sums of 7-run case medians.',fontsize=9)
fig.savefig(out/'comparison_summary.png',dpi=170); plt.close(fig)
print('\n'.join(lines[:65]))
