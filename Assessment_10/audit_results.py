"""Reconcile frozen cases, source hashes, raw runs and hybrid contribution."""
import hashlib,json,statistics
from pathlib import Path
import sys
out=Path(sys.argv[1]); source=Path(__file__).parent
read=lambda name:json.loads((out/name).read_text(encoding='utf-8'))
manifest=read('manifest.json'); frozen=read('frozen_cases.json'); rows=read('case_results.json'); raw=read('raw_runs.json'); summary=read('summary.json')
for name,h in manifest['source_sha256'].items(): assert hashlib.sha256((source/name).read_bytes()).hexdigest()==h,name
assert hashlib.sha256((source/'Experiment_plan.md').read_bytes()).hexdigest()==manifest['plan_sha256']
assert hashlib.sha256((out/'frozen_cases.json').read_bytes()).hexdigest()==manifest['frozen_cases_sha256']
assert frozen['cases']==[{k:v for k,v in c.items() if k!='oracle_cost_m'} for c in manifest['cases']]
prior=Path(__file__).resolve().parents[1] / 'Assessment_09/manifest.json'
prior_maps=json.loads(prior.read_text())['maps']
assert all(set(map(tuple,cells))!=set(map(tuple,m['obstacles'])) for cells in frozen['maps'].values() for m in prior_maps.values())
index={(r['case'],r['policy'],r['mode']):r for r in rows}; times={k:[] for k in index}
for r in raw:
    key=r['case'],r['policy'],r['mode']; counters={k:v for k,v in r['metrics'].items() if not k.endswith('_ms')}
    assert counters==index[key]['work']; times[key].append(r['metrics']['search_ms'])
    assert counters['geometry_checks']==counters['valid_geometry_checks']+counters['blocked_geometry_checks']
    assert counters['collision_cache_lookups']==counters['geometry_checks']+counters['collision_cache_hits']
for key,values in times.items():
    assert len(values)==manifest['repetitions']; assert statistics.median(values)==index[key]['median_search_ms']
for a in summary['aggregates']:
    selected=[r for r in rows if r['policy']==a['policy'] and r['mode']==a['mode'] and r['reachable']==a['reachable'] and (a['group']=='all' or r['group']==a['group'])]
    assert sum(r['median_search_ms'] for r in selected)==a['sum_median_ms']
    for field in ('expansions','geometry_checks','frontier_bound_checks','frontier_distance_pairs'):
        assert sum(r['work'][field] for r in selected)==a[field]
h=[r for r in rows if r['policy']=='H_optimized' and r['mode']=='on_demand_checks']
diagnosis=dict(reachable=sum(r['reachable'] for r in h),blocked=sum(not r['reachable'] for r in h),
              reachable_stopping_at_first_route=sum(r['reachable'] and r['work']['expansions_after_first_solution']==0 for r in h),
              reachable_with_consultations=sum(r['reachable'] and r['work']['frontier_bound_checks']>0 for r in h),
              successful_frontier_stops=sum(r['work']['stop_reason']=='frontier_bound' for r in h),
              consultation_count=sum(r['work']['frontier_bound_checks'] for r in h),
              rejected_consultations=sum(r['work']['early_rejections'] for r in h),
              witness_hits=sum(r['work']['witness_hits'] for r in h),
              expansions_saved_against_octile=sum(index[r['case'],'O_screened',r['mode']]['work']['expansions']-r['work']['expansions'] for r in h))
result=dict(source_hashes_match=True,protocol_hash_matches=True,frozen_cases_hash_matches=True,pre_oracle_cases_match=True,
            no_layout_duplicates_prior_suite=True,raw_records_reconciled=len(raw),case_medians_reconciled=len(rows),aggregates_reconciled=len(summary['aggregates']),geometry_accounting=True,frontier_diagnosis=diagnosis)
(out/'audit.json').write_text(json.dumps(result,indent=2),encoding='utf-8'); print(json.dumps(result,indent=2))
