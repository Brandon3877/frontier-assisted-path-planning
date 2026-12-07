"""Untimed earliest-stopping audit of all 112 prior scenarios."""
import argparse,hashlib,json,math
from pathlib import Path
import numpy as np
from diagnostic import Observer,opportunity
from search_core import prepare_grid,search,dijkstra,MODES
from circle_planner import DEFAULT_REPOSITORY,RobotConfig,make_approximation,choose_validated_path

ROOT=Path(__file__).resolve().parents[1]
CONFIG=dict(endpoint_metric='octile',bridge_metric='euclidean',tie_break='coordinate')
METHODS={'endpoint':'endpoint','fixed32':'witness_32','every1':'witness_1'}
def read(path): return json.loads(path.read_text(encoding='utf-8'))
def save(path,value): path.write_text(json.dumps(value,indent=2),encoding='utf-8')
def hash_file(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def counters(result): return {k:v for k,v in result['metrics'].items() if not k.endswith('_ms')}
def same(a,b):
    for key in ('path','trace','update_trace','check_trace','schedule_trace'): np.testing.assert_array_equal(a[key],b[key])
    assert counters(a)==counters(b)
def event_core(events): return [{k:v for k,v in e.items() if k!='geometry_checks'} for e in events]

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--out',type=Path,required=True); args=parser.parse_args()
    out=args.out; out.mkdir(parents=True,exist_ok=True); source=Path(__file__).parent
    sources={name:hash_file(source/name) for name in ('search_core.py','diagnostic.py','run_diagnostic.py','circle_planner.py','frontier_check.py','distance_metric.py','schedule.py','test_diagnostic.py','test_search.py')}
    frozen={str(p.relative_to(ROOT)):hash_file(p) for p in (ROOT/'Assessment_10').glob('*.py')}
    upstream={str(p.relative_to(DEFAULT_REPOSITORY)):hash_file(p) for p in DEFAULT_REPOSITORY.rglob('*.py')}
    manifest=dict(date='2026-09-28',protocol='earliest_stopping_v1',source_sha256=sources,plan_sha256=hash_file(source/'Experiment_plan.md'),
                  frozen_candidate_sha256=frozen,upstream_python_sha256=upstream,input_sha256={},timing_claims=False)
    cases=[]; previous={}; oldpaths={}; maps={}
    for assessment in ('Assessment_09','Assessment_10'):
        folder=ROOT/assessment
        for name in ('manifest.json','case_results.json','paths_and_splines.json'):
            manifest['input_sha256'][str((folder/name).relative_to(ROOT))]=hash_file(folder/name)
        m=read(folder/'manifest.json'); oldpaths[assessment]=read(folder/'paths_and_splines.json')
        for name,spec in m['maps'].items(): maps[assessment+'/'+name]={tuple(p) for p in spec['obstacles']}
        for c in m['cases']:
            cases.append(dict(c,assessment=assessment,key=assessment+'/'+c['id'],group=assessment+'/'+c['group']))
        for r in read(folder/'case_results.json'): previous[assessment,r['case'],r['policy'],r['mode']]=r
    manifest['cases']=cases; save(out/'manifest.json',manifest)
    grids={}; records=[]; traces={}; outputs={}; certified={}; historical=0; inspected=0
    for number,case in enumerate(cases,1):
        layout=case['assessment']+'/'+case['layout']
        if layout not in grids: grids[layout]=prepare_grid(layout,maps[layout])
        grid=grids[layout]; start,goal=tuple(case['start']),tuple(case['goal']); oracle=dijkstra(grid,start,goal)
        assert (oracle is None)==(case['oracle_cost_m'] is None)
        if oracle is not None: assert math.isclose(oracle,case['oracle_cost_m'],abs_tol=1e-8)
        saved_modes={}; saved_events={}
        for mode in MODES:
            order='geometry_first' if mode=='cached_connections' else 'cost_first'
            results={p:search(grid,start,goal,method=method,mode=mode,order=order,trace=True,**CONFIG) for p,method in METHODS.items()}
            obs=Observer(grid.coordinates)
            observed=search(grid,start,goal,method='endpoint',mode=mode,order=order,trace=True,observer=obs,**CONFIG)
            same(results['endpoint'],observed); inspected+=len(obs.events)
            base=results['endpoint']; nb=base['metrics']['expansions']; potential=opportunity(obs.events,nb); ne=potential['earliest_stop_expansion']
            assert results['every1']['metrics']['expansions']==ne
            for p,r in results.items():
                assert (r['cost'] is None)==(oracle is None)
                if oracle is not None: assert math.isclose(r['cost'],oracle,abs_tol=1e-8)
                assert r['trace']==base['trace'][:len(r['trace'])]
                if oracle is None: assert r['metrics']['frontier_bound_checks']==0
                if p in ('endpoint','fixed32'):
                    label=({'endpoint':'O_coordinate','fixed32':'H_coordinate'} if case['assessment']=='Assessment_09' else {'endpoint':'O_screened','fixed32':'H_optimized'})[p]
                    old=previous[case['assessment'],case['id'],label,mode]; assert r['cost']==old['cost_m']; assert counters(r)==old['work']
                    catalog=oldpaths[case['assessment']]; key=catalog['references'][case['id']+'/'+label]
                    np.testing.assert_array_equal(r['path'],catalog['validated_paths'][key]['grid_path_m'] if key else None); historical+=1
            for event in obs.events:
                if event['frontier_permits']: assert math.isclose(event['incumbent_cost'],oracle,abs_tol=1e-8)
            nf=results['fixed32']['metrics']['expansions']; assert ne<=nf<=nb
            event_lookup={e['expansion']:e for e in obs.events}
            for n,u,stop in results['fixed32']['check_trace']:
                assert event_lookup[n]['frontier_permits']==stop; assert event_lookup[n]['incumbent_cost']==u
            all_n=[e['expansion'] for e in obs.events]
            if all_n: assert all_n==list(range(all_n[0],all_n[-1]+1))
            if oracle is None: assert not obs.events
            early_event=potential['first_strict_frontier_opportunity']
            potential_geo=base['metrics']['geometry_checks']-(early_event['geometry_checks'] if early_event else base['metrics']['geometry_checks'])
            assert potential_geo==base['metrics']['geometry_checks']-results['every1']['metrics']['geometry_checks']
            save_fields={p:dict(cost_m=r['cost'],work=counters(r)) for p,r in results.items()}
            records.append(dict(case=case['key'],layout=layout,group=case['group'],mode=mode,reachable=oracle is not None,
                                first_route_expansion=base['metrics']['first_solution_expansion'],baseline_expansions=nb,fixed32_expansions=nf,
                                earliest_stop_expansion=ne,potential_expansions_saved=nb-ne,captured_expansions=nb-nf,missed_expansions=nf-ne,
                                potential_geometry_saved=potential_geo,captured_geometry_saved=base['metrics']['geometry_checks']-results['fixed32']['metrics']['geometry_checks'],
                                category='blocked' if oracle is None else 'missed_opportunity' if nf>ne else 'captured_opportunity' if nb>ne else 'no_earlier_opportunity',
                                policies=save_fields))
            saved_modes[mode]=results; saved_events[mode]=obs.events
        for p in METHODS:
            a,b=(saved_modes[m][p] for m in MODES)
            for field in ('path','trace','update_trace','check_trace'): np.testing.assert_array_equal(a[field],b[field])
        assert event_core(saved_events[MODES[0]])==event_core(saved_events[MODES[1]])
        traces[case['key']]=dict(events=saved_events['on_demand_checks'],fixed32_checks=saved_modes['on_demand_checks']['fixed32']['check_trace'])
        for p,result in saved_modes['on_demand_checks'].items():
            path=result['path']; pathkey=None
            if path is not None:
                pathkey=hashlib.sha256(json.dumps([layout,path.tolist()]).encode()).hexdigest()
                if pathkey not in certified:
                    candidate,spans,spline=make_approximation(path)
                    final,status,grid_min,check=choose_validated_path(path,grid.geometry,grid.threshold,candidate,spans)
                    bound=check['centre_clearance_lower_bound_grid'] if check['accepted'] else grid_min
                    clearance=bound-RobotConfig().body_radius_m; assert clearance>=1.25
                    certified[pathkey]=dict(grid_path_m=path.tolist(),status=status,body_clearance_lower_bound_m=clearance,check=check,
                                           spline=dict(degree=int(spline.k),knots=spline.t.tolist(),coefficients=spline.c.tolist()) if check['accepted'] else None)
                outputs[case['key']+'/'+p]=pathkey
            else: outputs[case['key']+'/'+p]=None
        if number%8==0: print(f'Diagnosed {number}/{len(cases)} cases; all checks passed.',flush=True)
    groups=list(dict.fromkeys(c['group'] for c in cases))+['all']; aggregates=[]
    for group in groups:
        rows=[r for r in records if r['mode']=='on_demand_checks' and (group=='all' or r['group']==group)]
        reachable=[r for r in rows if r['reachable']]
        totals={k:sum(r[k] for r in reachable) for k in ('baseline_expansions','fixed32_expansions','earliest_stop_expansion','potential_expansions_saved','captured_expansions','missed_expansions','potential_geometry_saved','captured_geometry_saved')}
        aggregates.append(dict(group=group,cases=len(rows),reachable=len(reachable),blocked=len(rows)-len(reachable),
                               opportunity_cases=sum(r['potential_expansions_saved']>0 for r in reachable),missed_cases=sum(r['missed_expansions']>0 for r in reachable),
                               immediate_endpoint_cases=sum(r['first_route_expansion']==r['baseline_expansions'] for r in reachable),**totals))
    assert all(hash_file(source/name)==h for name,h in sources.items())
    assert all(hash_file(ROOT/name)==h for name,h in frozen.items())
    assert all(hash_file(DEFAULT_REPOSITORY/name)==h for name,h in upstream.items())
    summary=dict(cases=len(cases),diagnostic_searches=8*len(cases),observed_states_both_modes=inspected,historical_records_verified=historical,
                 aggregates=aggregates,distinct_certified_paths=len(certified),reachable_outputs=sum(v is not None for v in outputs.values()),
                 accepted_spline_outputs=sum(certified[v]['status']=='validated_b_spline' for v in outputs.values() if v),
                 minimum_body_clearance_m=min(v['body_clearance_lower_bound_m'] for v in certified.values()),
                 source_hashes_match=True,frozen_candidate_unchanged=True,upstream_unchanged=True,all_checks_passed=True,timing_claims=False)
    save(out/'case_diagnostics.json',records); save(out/'frontier_events.json',traces)
    save(out/'paths_and_splines.json',dict(references=outputs,validated_paths=certified)); save(out/'summary.json',summary)
    print(json.dumps(summary,indent=2),flush=True)

if __name__=='__main__': main()
