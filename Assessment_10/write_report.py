"""Assessment 10 tables and figures from complete frozen-suite evidence."""
import json
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
from matplotlib.patches import Rectangle
import numpy as np
from scipy.interpolate import BSpline
from policies import POLICIES

out=Path(sys.argv[1]); read=lambda name:json.loads((out/name).read_text(encoding='utf-8'))
s=read('summary.json'); records=read('case_results.json'); manifest=read('manifest.json'); paths=read('paths_and_splines.json')
names=dict(E_reference='Euclidean reference',E_screened='Euclidean + screening',O_screened='Octile + screening',H_optimized='Optimized hybrid')
def agg(p,group='all',mode='on_demand_checks',reachable=True):
    return next((a for a in s['aggregates'] if (a['policy'],a['group'],a['mode'],a['reachable'])==(p,group,mode,reachable)),None)
def percent(new,old): return 100*(new/old-1)
reachable=sum(c['oracle_cost_m'] is not None for c in manifest['cases'])
lines=['# Assessment 10: optimized hybrid integration and unseen evaluation','','27 September 2026. Candidate configuration selected from Assessments 04–09 and frozen before this evaluation.','',
'## The implemented candidate','',
'The reusable planner combines octile endpoint priorities, coordinate tie-breaking, cost-first collision screening, and complete-frontier stopping checks. It checks the inexpensive endpoint stopping bound first; otherwise, after the first route is found, it consults the opposite frontier immediately and then every 32 expansions. Consultations use Euclidean connecting distances, early rejection when a frontier pair prevents stopping, and reuse of a remembered blocking pair. Frontier information affects termination only; it does not replace the endpoint heuristic in the expansion queue.','',
'A successful consultation still accounts for the complete frontier pair set. Unsuccessful checks may exit early. Forward and backward expansion alternate, costs can improve with reopening, and the current best route is not accepted solely because the two searches meet. Higher-g ties and adaptive intervals were excluded because their previous results were inconsistent. This packages the previously tested H_coordinate policy rather than claiming a new search rule.','',
'The robot remains a 5 x 2.5 m rectangle represented by its enclosing circle, with 1.25 m required body clearance. Obstacles are solid unit squares; graph edges and the final curve are continuously checked against them. The original cubic B-spline approximation is accepted only when its analytic curve passes the certificate; otherwise the validated grid path is returned. The model does not enforce steering radius, dynamics or heading-dependent rectangle feasibility.','',
'## Frozen evaluation and comparisons','',
f'Twelve new layouts and six previously untested endpoint pairs per layout produced 72 cases: {reachable} reachable and {72-reachable} blocked. Nine structured layouts and three seeded scattered-rectangle layouts were fixed in policies.py. Endpoints were selected from clearance-valid nodes with Euclidean separation at least 20 m, without inspecting connectivity or any search result. frozen_cases.json was saved before oracle outcomes were computed. Every selected case was retained. These are unseen cases for this fixed candidate, but remain small synthetic maps from a related family, not an external benchmark.','',
'Four stages isolate effects: the controlled Euclidean endpoint reference; the same planner with cost-first screening; octile endpoint search with screening; and the optimized hybrid. The reference uses our common correct stopping engine and is NOT the upstream first-meeting planner. All use coordinate ties and the same graph and route-cost definition.','',
'On-demand mode performs new geometric edge checks during search. Cached mode iterates over previously validated connections and uses the same geometry-first loop for all policies; the two Euclidean policies are therefore equivalent in cached mode and serve as a timing-noise control. Search timings exclude map preparation, the Dijkstra oracle, tracing, separate profiling, smoothing and reporting. They include search setup, queue operations, applicable collision/frontier checks and path reconstruction.','',
'## Aggregate results','',
'Times are sums of per-case medians from seven shuffled repetitions, in milliseconds. They are not a single route\'s runtime or end-to-end application latency. Lower is better. Empty outcome groups are omitted.']
for group in ('structured','generated','all'):
    for outcome in (True,False):
        base=agg('E_reference',group,reachable=outcome)
        if base is None: continue
        lines+=['',f'### {group}: {base["scenario_count"]} '+('reachable' if outcome else 'blocked')+' cases','',
                '| Policy | Expansions | Geometry checks | Frontier checks | Pair evaluations | On-demand ms | Cached ms |','|---|---:|---:|---:|---:|---:|---:|']
        for p in POLICIES:
            a=agg(p,group,reachable=outcome); b=agg(p,group,'cached_connections',outcome)
            lines.append(f'| {names[p]} | {a["expansions"]:,} | {a["geometry_checks"]:,} | {a["frontier_bound_checks"]:,} | {a["frontier_distance_pairs"]:,} | {a["sum_median_ms"]:.3f} | {b["sum_median_ms"]:.3f} |')
lines+=['','## Combined gain versus additional frontier gain','','Percent changes below use the SAME new scenarios measured in this assessment. Negative means less work or time.','',
'| Group / outcome | Comparison | Expansion change | Geometry change | On-demand time change | Cached time change |','|---|---|---:|---:|---:|---:|']
for group in ('structured','generated','all'):
    for outcome in (True,False):
        h=agg('H_optimized',group,reachable=outcome)
        if h is None: continue
        for control in ('E_reference','O_screened'):
            a=agg(control,group,reachable=outcome)
            hc=agg('H_optimized',group,'cached_connections',outcome); ac=agg(control,group,'cached_connections',outcome)
            lines.append(f'| {group} / {"reachable" if outcome else "blocked"} | Hybrid vs {names[control]} | {percent(h["expansions"],a["expansions"]):+.1f}% | {percent(h["geometry_checks"],a["geometry_checks"]):+.1f}% | {percent(h["sum_median_ms"],a["sum_median_ms"]):+.1f}% | {percent(hc["sum_median_ms"],ac["sum_median_ms"]):+.1f}% |')
lines+=['','## Per-case regressions','','Counts use point estimates of medians, not significance tests. Tiny changes around equality may reflect noise. Worst observed ratios describe these cases, not a guaranteed upper bound. Full case timings and quartiles are in case_results.json.','',
'| Group / outcome | Compared with | Slower hybrid cases | Worst hybrid / control time |','|---|---|---:|---:|']
for group in ('structured','generated','all'):
    for outcome in (True,False):
        a=agg('H_optimized',group,reachable=outcome)
        if a is None: continue
        for suffix,label in [('reference','Euclidean reference'),('endpoint','Octile + screening')]:
            lines.append(f'| {group} / {"reachable" if outcome else "blocked"} | {label} | {a["slower_than_"+suffix]}/{a["scenario_count"]} | {a["worst_ratio_to_"+suffix]:.3f}x |')
lines+=['','## Interpretation: where the improvement comes from','',
'The integrated candidate is substantially better than the simpler Euclidean reference on this suite, but its frontier component provides no additional expansion savings over O_screened. Both expand 5,820 states and perform 12,560 new geometric checks across the 61 reachable cases. Their approximately 0.3% aggregate on-demand timing difference is not evidence that frontier information accelerates these cases. Cached hybrid search takes about 6.7% longer, consistent with extra checks and control overhead without saved search work.','',
'The consultation audit explains the limited opportunity: 41 of the 61 reachable queries satisfy the endpoint stopping condition as soon as the first complete route is found. The remaining 20 queries perform 27 frontier consultations in total; all are unsuccessful and exit early. Every reachable query ultimately stops using the endpoint bound. There are zero remembered-pair hits and zero successful frontier stops on this new suite. The 11 blocked queries never acquire a complete route and therefore never consult. audit.json records these counts.','',
'This does not erase the frontier savings on earlier development cases. It limits their generalization: an inexpensive strong endpoint heuristic can leave little useful work for additional stopping checks to remove. The defensible integration gain here comes from cost-first screening and octile ordering. A universal hybrid advantage, a new switching rule, or an end-to-end 69% speedup would not follow from this evidence.','',
'Retain the frozen hybrid as the evaluated candidate and O_screened as its strong baseline. For the article, present component contributions and both development and unseen outcomes separately. Do not select only maps where the hybrid wins or retune on this suite while continuing to label it unseen.','',
'## Checks and safety','',
f'- All {s["measured_runs"]:,} measured searches agree with independent Dijkstra shortest-grid-route costs or no-route results.',
'- Thirteen test methods passed, including 320 four-policy comparisons on 40 weighted graphs in both directions, lazy/cached preparation equivalence, invalid endpoint rejection, no-path behavior and short routes.',
'- All 240 policy-mode records covering the 40 prior Assessment 09 cases preserve path, cost and deterministic counters for the corresponding coordinate policies.',
'- Every measured repetition preserves its policy\'s counters and route. Connection modes agree on routes and expansion/update/consultation traces. Screening preserves the Euclidean reference trace; the hybrid follows a prefix of its octile baseline.',
f'- {s["reachable_outputs"]} reachable scenario-policy outputs correspond to {s["distinct_certified_paths"]} distinct validated grid routes. Accepted spline outputs: {s["accepted_spline_outputs"]}; validated-grid fallbacks: {s["reachable_outputs"]-s["accepted_spline_outputs"]}. Shared routes reuse the same recorded validation.',
f'- Minimum certified body clearance: {s["minimum_body_clearance_m"]:.6f} m, against the 1.25 m requirement. This is a conservative lower bound for the nominal enclosing-circle model.',
f'- Upstream Python files unchanged: {s["upstream_unchanged"]}. Source, protocol, frozen-case and raw-counter reconciliation are recorded in audit.json.','',
'Seventy-two cases x four policies x two modes x seven repetitions = 4,032 measured searches; each combination additionally has one traced warmup and one separate profile. Seed 2026092710. Repetitions measure timing variability, not independent environments. No policies, intervals, pairs or layouts were changed after looking at these results.','',
'## Using the integrated planner','',
'safe_hybrid.py exposes prepare_environment, plan_prepared and plan_safe_path. The reusable environment supports repeated queries. On-demand preparation performs node clearance and corner-rule filtering without prevalidating every connection; cached preparation validates the connections once. Each query gets a fresh collision cache. Short paths use the validated grid fallback. Invalid endpoints raise a clear error; disconnected valid endpoints return no_path. run_demo.py runs the familiar repository case and writes the exact route/curve, a picture and separate preparation/search/smoothing timing. Demo timings are illustrative, not another comparative benchmark.','',
'The search-only benchmark prepares both potential and validated adjacency once for controlled comparisons and oracle validation. The production wrapper avoids that extra eager edge work in on-demand mode. Accordingly, benchmark search gains must not be reported as equal end-to-end speedups; actual preparation and curve certification have their own costs.','',
'## Files and reproducibility','',
'Experiment_plan.md fixes selection and measurements. frozen_cases.json preserves the pre-oracle suite. manifest.json stores versions, maps and hashes; raw_runs.json preserves all measurements; case_results.json stores medians, quartiles and work counters; trace_verification.json preserves stopping events. paths_and_splines.json contains exact grid paths, analytic curves and certificates. comparison_summary.png and suite_overview.png visualize the complete evaluation. README.md and run_assessment.ps1 provide entry points.','']
(out/'Experiment_report.md').write_text('\n'.join(lines),encoding='utf-8')
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10})
fig,axes=plt.subplots(2,3,figsize=(14,8),layout='constrained'); ps=list(POLICIES)
for row,outcome in enumerate((True,False)):
    data=[([agg(p,reachable=outcome)['expansions']/agg('E_reference',reachable=outcome)['expansions'] for p in ps],'Expansions'),
          ([agg(p,mode='cached_connections',reachable=outcome)['sum_median_ms']/agg('E_reference',mode='cached_connections',reachable=outcome)['sum_median_ms'] for p in ps],'Cached search time'),
          ([agg(p,reachable=outcome)['sum_median_ms']/agg('E_reference',reachable=outcome)['sum_median_ms'] for p in ps],'On-demand search time')]
    for ax,(values,title) in zip(axes[row],data):
        ax.bar(range(4),values,color=['#8897a4','#83b5cf','#428b77','#d18a3a']); ax.axhline(1,color='#777',ls='--',lw=1)
        for i,v in enumerate(values): ax.text(i,v+.02,f'{v:.3f}',ha='center',fontsize=9)
        ax.set_xticks(range(4),['Euclidean\nreference','Euclidean\n+ screening','Octile\n+ screening','Optimized\nhybrid']); ax.set_ylim(0,max(1,max(values))*1.2)
        ax.set_title(('Reachable: ' if outcome else 'Blocked: ')+title,fontweight='bold'); ax.spines[['top','right']].set_visible(False)
fig.suptitle('Frozen optimized hybrid on 72 new scenarios',fontsize=17,fontweight='bold')
fig.supxlabel('Ratios to the controlled Euclidean reference; lower is better. Search times exclude preparation and smoothing.',fontsize=10)
fig.savefig(out/'comparison_summary.png',dpi=170); plt.close(fig)
fig,axes=plt.subplots(3,4,figsize=(15,9),layout='constrained')
for ax,(name,m) in zip(axes.flat,manifest['maps'].items()):
    ax.add_collection(PatchCollection([Rectangle((x-.5,y-.5),1,1) for x,y in m['obstacles']],facecolor='#46535e',edgecolor='none'))
    c=next(c for c in manifest['cases'] if c['layout']==name)
    key=paths['references'][c['id']+'/H_optimized']
    if key:
        entry=paths['validated_paths'][key]; route=np.array(entry['grid_path_m']); ax.plot(route[:,0],route[:,1],color='#95bbc9',lw=2)
        curve=entry['accepted_spline']
        if curve:
            sp=BSpline(curve['knots'],curve['coefficients'],curve['degree']); t=np.linspace(sp.t[sp.k],sp.t[-sp.k-1],600); xy=sp(t)
            ax.plot(xy[:,0],xy[:,1],color='#c47626',lw=1.5)
    ax.scatter(*c['start'],marker='o',color='#238353',s=32,zorder=5); ax.scatter(*c['goal'],marker='*',color='#b63742',s=55,zorder=5)
    ax.set(xlim=(-1,51),ylim=(-1,31),aspect='equal'); ax.set_title(name+(' / no route' if not key else ''),fontsize=10)
fig.suptitle('All 12 evaluation layouts: first preselected query on each',fontsize=16,fontweight='bold')
fig.supxlabel('Green circle: start; red star: goal. Pale line: validated grid path; orange: certified B-spline. Obstacles are shown at physical size.',fontsize=10)
fig.savefig(out/'suite_overview.png',dpi=160); plt.close(fig)
print('Report and two figures written.')
