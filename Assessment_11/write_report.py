"""Report diagnostic opportunity, not measured speedup."""
import json
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

out=Path(sys.argv[1]); read=lambda n:json.loads((out/n).read_text(encoding='utf-8'))
s=read('summary.json'); rows=[r for r in read('case_diagnostics.json') if r['mode']=='on_demand_checks']; traces=read('frontier_events.json')
names={'Assessment_09/development':'Original development cases','Assessment_09/new_variations':'Earlier variations',
       'Assessment_10/structured':'Assessment 10 structured','Assessment_10/generated':'Assessment 10 generated','all':'All cases'}
lines=['# Assessment 11: earliest-stopping diagnostic','','28 September 2026. All 112 scenarios retained; the frozen optimized candidate is unchanged.','',
'## Main finding','',
'Scheduling has limited remaining room to improve this stopping-only hybrid. Across 93 reachable cases, perfect free consultation timing could save 971 expansions relative to the octile endpoint baseline. Fixed-32 checking already saves 821, or 84.6% of that available reduction. The remaining opportunity is 150 expansions across ten cases; 147 are in the earlier 32 reachable cases and only three are in the newer 61 reachable cases. These counts are not runtime speedups.','',
'Assessment 10 did contain one missed opportunity, but only a small one: twin_islands_2 could stop at expansion 256 instead of 259. The complete diagnostic therefore refines the previous finding: zero savings at the scheduled checks did not mean literally zero possible savings, but changing consultation timing alone could recover only three expansions and six geometric checks across that suite.','',
'## Method and meaning','',
'An observer follows the unchanged octile endpoint baseline. At every normal between-expansion decision point after a complete route exists, it independently computes the two complete Euclidean-bridge frontier minima on copied state. It records both endpoint lower bounds, both frontier minima, the incumbent route cost, frontier sizes and cumulative work. It includes the baseline\'s final endpoint-bound decision. A frontier value concerns remaining search alternatives; it may exceed the incumbent after its optimality can be certified.','',
'The implementation retains the existing two floating-point sum orders and 1e-10 stopping tolerance. Production full-scan, early-exit and remembered-pair predicates agree with the independently computed result at every observed state. An actual every-expansion hybrid stops exactly where the diagnostic predicts in every case. The observer does not stop or redirect baseline search.','',
'Let NB be baseline expansions, NE the earliest expansion where the current frontier predicate permits earlier stopping (NB if no earlier opportunity exists), and NF the actual fixed-32 stop. Potential saving is NB-NE; captured saving is NB-NF; missed potential is NF-NE. This is the maximum expansion saving for the SAME search trajectory, incumbent updates and stopping predicate if consultation were free and perfectly timed. It is not a limit on other search orders, stronger bounds or different algorithms.','',
'## Opportunity by scenario group','','Counts below sum reachable cases only; blocked cases are listed separately and retained in the evidence. An opportunity case has NE < NB.','',
'| Group | Reachable / blocked | Opportunity cases | Potential saved | Fixed-32 saved | Additional possible | Potential geometry saved | Fixed-32 geometry saved |',
'|---|---:|---:|---:|---:|---:|---:|---:|']
for a in s['aggregates']:
    lines.append(f'| {names[a["group"]]} | {a["reachable"]} / {a["blocked"]} | {a["opportunity_cases"]} | {a["potential_expansions_saved"]} | {a["captured_expansions"]} | {a["missed_expansions"]} | {a["potential_geometry_saved"]} | {a["captured_geometry_saved"]} |')
lines+=['','Across all reachable cases, the extra 150 expansions represent 0.91% of the fixed-32 hybrid\'s 16,440 expansions. The extra 170 geometric checks are the difference between potential 1,055 and captured 885. These small aggregate ceilings can hide local benefits; they do not account for the cost of finding the right checking times.','',
'## Every case with an earlier stopping opportunity','','All eleven opportunity cases are listed; the other 82 reachable cases have no earlier frontier stopping opportunity along this baseline trace.','',
'| Case | First route | Earliest stop | Fixed-32 stop | Baseline stop | Missed expansions |','|---|---:|---:|---:|---:|---:|']
for r in rows:
    if r['potential_expansions_saved']:
        lines.append(f'| {r["case"]} | {r["first_route_expansion"]} | {r["earliest_stop_expansion"]} | {r["fixed32_expansions"]} | {r["baseline_expansions"]} | {r["missed_expansions"]} |')
lines+=['','On repository_1, the first route appears at expansion 352, the frontier condition first succeeds at 358, fixed-32 checks stop at 384, and the baseline stops at 496. Timing improvement could recover 26 expansions there. On twin_islands_2, the last fixed-32 consultation is at 241; the next would be at 273, but the endpoint baseline finishes at 259. The frontier condition becomes sufficient only at 256.','',
'## Additional checking work','','The real every-expansion policy verifies the predicted earliest stop, but incurs more consultations. These deterministic counts are not a timing comparison.','',
'| Group | Fixed-32 consultations | Every-expansion consultations | Fixed-32 pair evaluations | Every-expansion pair evaluations |','|---|---:|---:|---:|---:|']
for group in names:
    selected=[r for r in rows if group=='all' or r['group']==group]
    def total(p,k): return sum(r['policies'][p]['work'][k] for r in selected)
    lines.append(f'| {names[group]} | {total("fixed32","frontier_bound_checks")} | {total("every1","frontier_bound_checks")} | {total("fixed32","frontier_distance_pairs")} | {total("every1","frontier_distance_pairs")} |')
lines+=['','## Verification and path safety','',
f'- {s["diagnostic_searches"]} diagnostic/verification searches cover all 112 cases in both connection modes: plain baseline, observed baseline, fixed-32 hybrid and every-expansion hybrid.',
f'- All {s["historical_records_verified"]} corresponding historical baseline/fixed-32 records preserve costs, paths and non-time counters.',
f'- {s["observed_states_both_modes"]} observed decision states across both modes passed independent predicate comparisons. There are half as many case/decision events because the modes share the same trajectory.',
'- Twelve test methods passed, including tolerance boundaries, observer-copy isolation, start=goal, inherited no-route checks and 80 weighted-graph scenarios in both directions with earliest/every-expansion and oracle verification.',
'- The observer preserves baseline routes, non-time counters and expansion/update/consultation traces. Modes agree on routes and event bounds; their geometric work counters are expected to differ. All policy costs/no-route outcomes agree with Dijkstra.',
f'- {s["reachable_outputs"]} reachable outputs from three real policies use {s["distinct_certified_paths"]} distinct certified grid paths. Accepted splines: {s["accepted_spline_outputs"]}; fallback outputs: {s["reachable_outputs"]-s["accepted_spline_outputs"]}. Minimum certified body clearance is {s["minimum_body_clearance_m"]:.6f} m against 1.25 m.',
'- The 19 blocked cases have no incumbent and no observation events or frontier consultations. All 58 reachable cases finishing at first route have zero earlier opportunity.',
'- Diagnostic source, input manifests/results, frozen candidate and upstream files are hashed. The candidate and upstream sources remain unchanged. audit.json independently reconciles saved events, per-case results and group totals.','',
'## Decision for further work','',
'Do not make another interval-tuning experiment the main next step. On the newer suite, even free perfect timing has negligible room to help. A small, specifically justified timing improvement could benefit selected earlier cases, but no general speed benefit follows. If pursuing incremental engineering, measure consultation overhead and ways to suppress unproductive checks while retaining a valid stopping rule. A substantial new gain on the newer cases would require improving work before first-route discovery or changing the stopping information, both of which are larger changes.','',
'For the article, keep the candidate and strong baseline frozen and include this diagnostic to explain the conditional benefit. All scenarios in this assessment are now diagnostic/development data. Any revised rule needs independent evaluation on fresh cases. Do not omit blocked cases, select only successful opportunities, or interpret the perfect-timing ceiling as a deployable algorithm.','',
'## Reproduction and files','','run_assessment.ps1 runs tests and diagnostics into a fresh folder. Experiment_plan.md fixes the protocol. manifest.json identifies exact source and input hashes. frontier_events.json preserves each decision state and fixed-32 check; case_diagnostics.json preserves all policy counters and differences. paths_and_splines.json stores routes and analytic curves. opportunity_summary.png shows captured versus missed potential; stopping_examples.png plots two contrasting traces. No runtime measurements are reported.','']
(out/'Experiment_report.md').write_text('\n'.join(lines),encoding='utf-8')
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10})
fig,ax=plt.subplots(figsize=(11,5),layout='constrained'); groups=s['aggregates'][:-1]
x=range(len(groups)); captured=[a['captured_expansions'] for a in groups]; missed=[a['missed_expansions'] for a in groups]
ax.bar(x,captured,color='#397c77',label='Already saved by fixed-32'); ax.bar(x,missed,bottom=captured,color='#d88c39',label='Additional possible with perfect timing')
for i,a in enumerate(groups):
    ax.text(i,a['potential_expansions_saved']+12,str(a['potential_expansions_saved']),ha='center')
ax.set_xticks(list(x),['Original cases\n20 reachable','Earlier variations\n12 reachable','New structured\n43 reachable','New generated\n18 reachable'])
ax.set(ylabel='Expansions avoidable relative to octile baseline',ylim=(0,max(a['potential_expansions_saved'] for a in groups)*1.25),title='How much stopping opportunity does fixed-32 already capture?')
ax.legend(frameon=False); ax.spines[['top','right']].set_visible(False)
fig.supxlabel('Upper limit for the current predicate and unchanged search order; consultation cost is excluded. Not a runtime speedup.',fontsize=9)
fig.savefig(out/'opportunity_summary.png',dpi=170); plt.close(fig)
fig,axes=plt.subplots(1,2,figsize=(13,5),layout='constrained')
for ax,key in zip(axes,('Assessment_09/repository_1','Assessment_10/twin_islands_2')):
    r=next(r for r in rows if r['case']==key); events=traces[key]['events']; xs=[e['expansion'] for e in events]
    ax.plot(xs,[e['incumbent_cost']-max(e['endpoint_lower_bounds']) for e in events],label='Gap using endpoint bound',color='#4c789d')
    ax.plot(xs,[e['incumbent_cost']-max(e['frontier_lower_bounds']) for e in events],label='Gap using frontier bound',color='#b5762c')
    ax.axhline(0,color='#777',lw=1,ls='--')
    ax.axvline(r['earliest_stop_expansion'],color='#397c77',ls=':',label=f'Earliest: {r["earliest_stop_expansion"]}')
    ax.axvline(r['fixed32_expansions'],color='#965176',ls='--',label=f'Fixed-32: {r["fixed32_expansions"]}')
    ax.set(title=f'{key.split("/")[1]} — baseline stops at {r["baseline_expansions"]}',xlabel='Expansions completed',ylabel='Incumbent cost minus stopping bound (m)')
    ax.legend(fontsize=8); ax.spines[['top','right']].set_visible(False)
fig.suptitle('A useful earlier opportunity and a very small missed opportunity',fontsize=14,fontweight='bold')
fig.supxlabel('Stopping is permitted when the relevant gap reaches zero (within the existing 1e-10 tolerance).',fontsize=10)
fig.savefig(out/'stopping_examples.png',dpi=170); plt.close(fig)
print('Report and figures written.')
