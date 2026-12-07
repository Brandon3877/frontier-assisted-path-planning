"""Generate the report and standalone scientific figure from saved data."""
import json
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from frontier_check import KINDS

out=Path(sys.argv[1])
summary=json.loads((out/'summary.json').read_text())
records=json.loads((out/'case_results.json').read_text())
labels=dict(scores='Full scores',bound='Bound only',early='Early exit',witness='Previous pair first')
def agg(kind,k,mode='cached_connections',reachable=True):
    method='endpoint' if kind=='endpoint' else f'{kind}_{k}'
    return next(r for r in summary['aggregates'] if r['method']==method and r['mode']==mode and r['reachable']==reachable)

lines=['# Assessment 05: stopping-only checks with early exit','','27 September 2026. Evaluation on the existing development suite; no novelty or general-performance claim.','',
'## What changed','',
'The search keeps the same Euclidean endpoint ordering, collision-check order, consultation schedule, tie breaks, robot geometry and path validation. At each of two fixed intervals (1 and 32 expansions), compare four ways to answer the same stopping question:','',
'- Full scores: the prior forward/backward per-position scores and their global minima; full pair scan in batches of 128 forward positions.',
'- Bound only: global minima without per-position priority arrays; full scan in batches of 128.',
'- Early exit: bound-only scan in batches of 8; stop a consultation once evaluated pairs prevent both directional bounds from justifying termination.',
'- Previous pair first: try the last pair that blocked both bounds before the early-exit scan, only if both positions remain on their current frontiers; re-read costs and re-evaluate distance and the incumbent.', '',
'A pair with a sufficiently low score makes the consultation inconclusive; it does not establish a shorter feasible route. A successful check still accounts for every pair. Both floating-point addition orders and the original stopping tolerance are retained, including at rounding boundaries. Chunk sizes were fixed before comparative results. The smaller batch allows earlier rejection but may increase Python/NumPy call overhead, especially for successful full scans.', '',
'## Search behavior and safety','',
f'All {summary["measured_runs"]:,} measured runs agreed with the independent Dijkstra calculation. On every scenario, at each fixed interval, all four checkers produced identical exploration sequences, consultation decisions and final routes. Cached and on-demand modes also agreed. These are calculation savings, not additional reductions in expanded positions.', '',
f'All {summary["reachable_outputs"]} reachable scenario-method outputs retained the required 1.25 m clearance under the same 5 x 2.5 m robot enclosing-circle model. There were {summary["distinct_certified_paths"]} distinct representative grid paths; identical paths transparently share one spline/continuous-clearance validation result. Accepted spline outputs: {summary["accepted_spline_outputs"]}. Minimum certified body-clearance bound: {summary["minimum_body_clearance_m"]:.6f} m. Upstream source unchanged: {summary["upstream_unchanged"]}.', '',
'## Reachable scenarios: consultation work','',
'Counts sum 20 reachable scenarios once; repetitions do not multiply work counts. Pair counts include every computed distance, including all pairs in an evaluated batch and any remembered-pair recheck, even if repeated later in a scan.', '',
'| Interval | Checker | Expansions | Consultations | Pair evaluations | Change vs full scores | Early rejections | Previous-pair hits |',
'|---|---|---:|---:|---:|---:|---:|---:|']
for k in (1,32):
    base=agg('scores',k)
    for kind in KINDS:
        a=agg(kind,k)
        lines.append(f'| {k} | {labels[kind]} | {a["expansions"]:,} | {a["frontier_bound_checks"]:,} | {a["frontier_distance_pairs"]:,} | {100*(a["frontier_distance_pairs"]/base["frontier_distance_pairs"]-1):+.1f}% | {a["early_rejections"]:,} | {a["witness_hits"]:,} |')
lines+=['','## Reachable scenarios: runtime','','Each runtime ratio divides the sum of per-scenario medians by that of the full-score checker at the SAME interval, remeasured in this session. Seven repetitions per combination. Below 1 means faster. Separate profiling includes instrumentation overhead and is diagnostic, not the primary timing sample.','',
'| Interval | Checker | Cached sum medians (ms) | Cached ratio | On-demand sum medians (ms) | On-demand ratio | Cached consultation profile (ms) |',
'|---|---|---:|---:|---:|---:|---:|']
for k in (1,32):
    for kind in KINDS:
        a=agg(kind,k);b=agg(kind,k,'on_demand_checks')
        lines.append(f'| {k} | {labels[kind]} | {a["sum_median_ms"]:.3f} | {a["ratio_to_scores"]:.3f}x | {b["sum_median_ms"]:.3f} | {b["ratio_to_scores"]:.3f}x | {a["profile_consultation_ms"]:.3f} |')
lines+=['','The full-score control uses the same calculations as Assessment 04, factored through a common consultation helper. Every method uses that helper interface. Cross-assessment timings are not used to estimate speedups.','',
'## Relationship to endpoint-only search','','These ratios use endpoint-only search remeasured in this session. All interval-1 variants share one expansion count; all interval-32 variants share another.','',
'| Interval | Checker | Cached / endpoint | On demand / endpoint |',
'|---|---|---:|---:|']
for k in (1,32):
    for kind in KINDS:
        lines.append(f'| {k} | {labels[kind]} | {agg(kind,k)["ratio_to_endpoint"]:.3f}x | {agg(kind,k,"on_demand_checks")["ratio_to_endpoint"]:.3f}x |')
lines+=['','## Blocked cases','','All four blocked scenarios remain in the study. No complete route is found, so no checker is called. Expansions and collision-check counts are unchanged. Timing differences between variants in these cases reflect variability or wrapper overhead, not avoided consultations.','',
'| Interval | Checker | Consultations | Cached ratio to full scores | On-demand ratio to full scores |',
'|---|---|---:|---:|---:|']
for k in (1,32):
    for kind in KINDS:
        a=agg(kind,k,reachable=False);b=agg(kind,k,'on_demand_checks',False)
        lines.append(f'| {k} | {labels[kind]} | {a["frontier_bound_checks"]} | {a["ratio_to_scores"]:.3f}x | {b["ratio_to_scores"]:.3f}x |')
lines+=['','## Layout variation','','On-demand time ratio against full scores at the same interval; each layout has four start/goal pairs.','',
'| Layout | Bound 1 | Early 1 | Previous pair 1 | Bound 32 | Early 32 | Previous pair 32 |',
'|---|---:|---:|---:|---:|---:|---:|']
for layout in dict.fromkeys(r['layout'] for r in records):
    def total(kind,k):
        return sum(r['median_search_ms'] for r in records if r['layout']==layout and r['method']==f'{kind}_{k}' and r['mode']=='on_demand_checks')
    lines.append('| '+layout+' | '+' | '.join(f'{total(kind,k)/total("scores",k):.3f}x' for k in (1,32) for kind in KINDS[1:])+' |')
lines+=['','## Verification and interpretation limits','',
'Eleven test methods passed: weighted-graph shortest-path comparisons, exact search and consultation trace comparisons, 60 randomized frontier snapshots with five incumbent thresholds and four checkers (1,200 comparisons, plus witness rechecks), numerical-boundary behavior, expired witnesses, refreshed costs and incumbent, nonoptimal first connection, no-route cases, identical endpoints and connection-mode agreement. Per-scenario checks additionally compare all four variants at both intervals in both connection modes. Every measured path and deterministic counter matches its representative run.', '',
'The 24 scenarios are the existing development suite, not held-out evidence. Seven timing repetitions are not seven independent maps. Small runtime differences are not claimed statistically significant. Lower pair counts need not imply proportionally lower time: batch processing, sorting, allocation, interpreter overhead and collision checking also cost time. Cached mode excludes common graph preparation; on-demand mode includes newly encountered geometric edge checks. Smoothing, trace validation and oracle costs are outside search timing.', '',
'No octile heuristic, collision-check reordering, obstacle filtering, adaptive interval or rectangular-heading model was added. The experiment isolates the stopping-calculation change. Chunk size 8 and fixed coordinate-order scans are implementation choices, not established optima. Successful checks remain potentially expensive. Witness invalidation and scan restart cost are included in timings.', '',
'## Reproduction and files','',
'run_assessment.ps1 runs tests, the 3,024-search experiment, and report generation in a new output directory. The reference repository must remain at the configured local path. Experiment_plan.md fixes the protocol; manifest.json records scenarios, source/plan hashes and environment; raw_runs.json retains every measured timing; case_results.json includes medians, quartiles, work counters and profiles; equivalence.json preserves consultation events and expansion-trace digests; paths_and_splines.json stores exact paths and certified analytic curves. comparison_summary.png is the standalone figure.','']
(out/'Experiment_report.md').write_text('\n'.join(lines),encoding='utf-8')
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10})
fig,axes=plt.subplots(2,3,figsize=(14,8),layout='constrained')
colors=['#57758e','#bc8939','#459ecc','#168477']
for row,k in enumerate((1,32)):
    base=agg('scores',k)
    datasets=[([agg(kind,k)['frontier_distance_pairs']/base['frontier_distance_pairs'] for kind in KINDS],'Pair evaluations / full scores'),
              ([agg(kind,k)['ratio_to_scores'] for kind in KINDS],'Cached search time / full scores'),
              ([agg(kind,k,'on_demand_checks')['ratio_to_scores'] for kind in KINDS],'On-demand search time / full scores')]
    for ax,(values,title) in zip(axes[row],datasets):
        ax.bar(range(4),values,color=colors)
        for j,value in enumerate(values): ax.text(j,value+.015,f'{value:.3f}',ha='center',va='bottom',fontsize=9)
        ax.axhline(1,color='#777',ls='--',lw=1)
        ax.set_xticks(range(4),['Full\nscores','Bound\nonly','Early\nexit','Previous\npair first'])
        ax.set_ylim(0,max(1,max(values))*1.2)
        ax.set_title(f'Interval {k}: {title}',fontsize=10,fontweight='bold')
        ax.spines[['top','right']].set_visible(False)
fig.suptitle('Same search decisions, less work per stopping check?',fontsize=16,fontweight='bold')
fig.supxlabel('20 reachable scenarios. Each row compares the same checking interval. Lower ratios are better. Timing: sums of 7-run case medians.',fontsize=10)
fig.savefig(out/'comparison_summary.png',dpi=170)
plt.close(fig)
print('\n'.join(lines[20:55]))
