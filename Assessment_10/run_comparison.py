"""Assessment 10: frozen optimized hybrid on predeclared unseen cases."""
import argparse
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
import platform
import random
import statistics
import numpy as np
import scipy
from search_core import MODES,PAIRS,map_suite,prepare_grid,search,dijkstra
from policies import POLICIES,collision_order,suite,endpoint_pairs,endpoint_control,coordinate_control
from circle_planner import RobotConfig,DEFAULT_REPOSITORY,make_approximation,choose_validated_path

def save(path,obj): path.write_text(json.dumps(obj,indent=2),encoding='utf-8')
def digest(obj): return hashlib.sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()
def validate(result,oracle):
    assert (result['cost'] is None)==(oracle is None)
    if oracle is not None: assert math.isclose(result['cost'],oracle,abs_tol=1e-8)
def execute(grid,case,policy,mode,**extra):
    return search(grid,case['start'],case['goal'],mode=mode,order=collision_order(policy,mode),**POLICIES[policy],**extra)

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--out',type=Path,required=True); parser.add_argument('--repetitions',type=int,default=7)
    args=parser.parse_args(); out=args.out.resolve(); out.mkdir(parents=True,exist_ok=True)
    config=RobotConfig(); maps=suite(); grids={}; cases=[]
    for layout_index,(name,obstacles) in enumerate(maps.items()):
        grid=prepare_grid(name,obstacles); grids[name]=grid
        for i,(start,goal) in enumerate(endpoint_pairs(grid,layout_index),1):
            cases.append(dict(id=f'{name}_{i}',layout=name,group='generated' if name.startswith('scatter_') else 'structured',start=start,goal=goal))
        print(f'Prepared {name}',flush=True)
    save(out/'frozen_cases.json',dict(cases=cases,maps={n:sorted(o) for n,o in maps.items()}))
    for case in cases: case['oracle_cost_m']=dijkstra(grids[case['layout']],case['start'],case['goal'])
    manifest=dict(date='2026-09-27',protocol='v9_frozen_optimized_hybrid',robot=asdict(config),seed=2026092710,
                  policies=POLICIES,modes=MODES,collision_orders={p:{m:collision_order(p,m) for m in MODES} for p in POLICIES},repetitions=args.repetitions,warmups=1,separate_profiles=1,cases=cases,
                  frozen_cases_sha256=hashlib.sha256((out/'frozen_cases.json').read_bytes()).hexdigest(),
                  maps={n:dict(obstacles=sorted(o),preparation_ms=grids[n].preparation_ms) for n,o in maps.items()},
                  environment=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,processor=platform.processor()),
                  source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(__file__).parent.glob('*.py')},
                  plan_sha256=hashlib.sha256((Path(__file__).parent/'Experiment_plan.md').read_bytes()).hexdigest(),
                  upstream_python_sha256={str(p.relative_to(DEFAULT_REPOSITORY)):hashlib.sha256(p.read_bytes()).hexdigest() for p in DEFAULT_REPOSITORY.rglob('*.py')})
    save(out/'manifest.json',manifest)
    jobs=[(c,p,mode) for c in cases for p in POLICIES for mode in MODES]
    representatives={}; profiles={}; checks=[]
    for i,(case,policy,mode) in enumerate(jobs,1):
        grid=grids[case['layout']]; key=case['id'],policy,mode
        warm=execute(grid,case,policy,mode,trace=True); validate(warm,case['oracle_cost_m']); representatives[key]=warm
        prof=execute(grid,case,policy,mode,profile=True); validate(prof,case['oracle_cost_m']); profiles[key]=prof['metrics']
        if i%32==0: print(f'Warmup, traces and profiles: {i}/{len(jobs)}',flush=True)
    for case,policy,mode in jobs:
        result=representatives[case['id'],policy,mode]; cached=representatives[case['id'],policy,'cached_connections']
        for trace in ('trace','check_trace','update_trace','schedule_trace'): assert result[trace]==cached[trace]
        np.testing.assert_array_equal(result['path'],cached['path'])
        base=representatives[case['id'],endpoint_control(policy),mode]
        assert result['trace']==base['trace'][:len(result['trace'])]
        assert result['metrics']['first_solution_expansion']==base['metrics']['first_solution_expansion']
        assert result['metrics']['first_solution_cost']==base['metrics']['first_solution_cost']
        if policy=='E_screened':
            for field in ('trace','update_trace','check_trace'):
                assert result[field]==base[field]
        if case['oracle_cost_m'] is None:
            assert result['metrics']['frontier_bound_checks']==0
        checks.append(dict(case=case['id'],policy=policy,mode=mode,mode_equivalence=True,endpoint_prefix=True,
                           trace_sha256=digest(result['trace']),updates_sha256=digest(result['update_trace']),
                           check_events=result['check_trace'],schedule_events=result['schedule_trace']))
    save(out/'trace_verification.json',checks)
    print('Mode agreement and hybrid expansion-prefix checks passed.',flush=True)
    raw=[]; rng=random.Random(2026092710)
    for repetition in range(1,args.repetitions+1):
        order=jobs.copy(); rng.shuffle(order)
        for case,policy,mode in order:
            result=execute(grids[case['layout']],case,policy,mode); validate(result,case['oracle_cost_m'])
            base=representatives[case['id'],policy,mode]
            for field,value in result['metrics'].items():
                if not field.endswith('_ms'): assert value==base['metrics'][field]
            np.testing.assert_array_equal(result['path'],base['path'])
            raw.append(dict(case=case['id'],group=case['group'],policy=policy,mode=mode,repetition=repetition,cost_m=result['cost'],oracle_agreement=True,metrics=result['metrics']))
        save(out/'raw_runs.json',raw)
        print(f'Measured repetition {repetition}/{args.repetitions} finished; all oracle checks passed.',flush=True)
    certified={}; paths={}; records=[]
    for case in cases:
        grid=grids[case['layout']]
        for policy in POLICIES:
            result=representatives[case['id'],policy,'cached_connections']; path=result['path']
            pathkey=None; smooth=dict(status='no_path')
            if path is not None:
                pathkey=digest([case['layout'],path.tolist()])
                if pathkey not in certified:
                    candidate,spans,spline=make_approximation(path)
                    final,status,grid_min,check=choose_validated_path(path,grid.geometry,grid.threshold,candidate,spans)
                    bound=check['centre_clearance_lower_bound_grid'] if check['accepted'] else grid_min
                    smooth=dict(status=status,body_clearance_lower_bound_m=bound-config.body_radius_m,
                                final_length_m=float(np.linalg.norm(np.diff(final,axis=0),axis=1).sum()),check=check)
                    assert smooth['body_clearance_lower_bound_m']>=config.clearance_m
                    certified[pathkey]=dict(grid_path_m=path.tolist(),smoothing=smooth,
                                           accepted_spline=dict(degree=int(spline.k),knots=spline.t.tolist(),coefficients=spline.c.tolist()) if check['accepted'] else None)
                smooth=certified[pathkey]['smoothing']
            paths[f'{case["id"]}/{policy}']=pathkey
            for mode in MODES:
                key=case['id'],policy,mode; matches=[r for r in raw if (r['case'],r['policy'],r['mode'])==key]
                times=[r['metrics']['search_ms'] for r in matches]
                work={k:v for k,v in representatives[key]['metrics'].items() if not k.endswith('_ms')}
                assert work=={k:v for k,v in matches[0]['metrics'].items() if not k.endswith('_ms')}
                records.append(dict(case=case['id'],layout=case['layout'],group=case['group'],policy=policy,mode=mode,reachable=path is not None,
                                    median_search_ms=statistics.median(times),q25_search_ms=float(np.percentile(times,25)),q75_search_ms=float(np.percentile(times,75)),
                                    cost_m=result['cost'],work=work,separate_profile=profiles[key],smoothing=smooth))
    save(out/'paths_and_splines.json',dict(references=paths,validated_paths=certified)); save(out/'case_results.json',records)
    aggregates=[]
    for group in ('structured','generated','all'):
        for mode in MODES:
            for reachable in (True,False):
                select=lambda p:[r for r in records if r['policy']==p and r['mode']==mode and r['reachable']==reachable and (group=='all' or r['group']==group)]
                for policy in POLICIES:
                    rows=select(policy); controls={r['case']:r for r in select(endpoint_control(policy))}; fixed={r['case']:r for r in select(coordinate_control(policy))}
                    if not rows: continue
                    total=sum(r['median_search_ms'] for r in rows)
                    ratios=[r['median_search_ms']/controls[r['case']]['median_search_ms'] for r in rows]
                    fixed_ratios=[r['median_search_ms']/fixed[r['case']]['median_search_ms'] for r in rows]
                    sums={name:sum(r['work'][name] for r in rows) for name in ('expansions','geometry_checks','frontier_bound_checks','frontier_distance_pairs','witness_hits','accepted_relaxations','adaptive_resets')}
                    aggregates.append(dict(group=group,policy=policy,mode=mode,reachable=reachable,scenario_count=len(rows),sum_median_ms=total,
                                           ratio_to_endpoint=total/sum(r['median_search_ms'] for r in controls.values()),
                                           ratio_to_reference=total/sum(r['median_search_ms'] for r in fixed.values()),
                                           slower_than_endpoint=sum(x>1 for x in ratios),slower_than_reference=sum(x>1 for x in fixed_ratios),
                                           geometric_mean_ratio_to_endpoint=math.exp(statistics.mean(math.log(x) for x in ratios)),
                                           worst_ratio_to_endpoint=max(ratios),worst_ratio_to_reference=max(fixed_ratios),
                                           profile_geometry_ms=sum(r['separate_profile']['geometry_ms'] for r in rows),
                                           profile_consultation_ms=sum(r['separate_profile']['consultation_ms'] for r in rows),
                                           first_route_expansions=sum(r['work']['first_solution_expansion'] or 0 for r in rows),
                                           expansions_after_first_route=sum(r['work']['expansions_after_first_solution'] or 0 for r in rows),
                                           spline_accepted=sum(r['smoothing']['status']=='validated_b_spline' for r in rows),
                                           grid_fallback=sum(r['smoothing']['status']=='validated_grid_fallback' for r in rows),**sums))
    summary=dict(measured_runs=len(raw),oracle_agreement=True,mode_equivalence_and_prefix_checks=True,aggregates=aggregates,
                 distinct_certified_paths=len(certified),reachable_outputs=sum(r['reachable'] for r in records if r['mode']=='cached_connections'),
                 accepted_spline_outputs=sum(r['smoothing']['status']=='validated_b_spline' for r in records if r['mode']=='cached_connections'),
                 minimum_body_clearance_m=min(v['smoothing']['body_clearance_lower_bound_m'] for v in certified.values()),
                 upstream_unchanged=all(hashlib.sha256((DEFAULT_REPOSITORY/p).read_bytes()).hexdigest()==h for p,h in manifest['upstream_python_sha256'].items()))
    save(out/'summary.json',summary); print(f'Finished {len(raw)} measured runs; {len(certified)} distinct grid paths validated.',flush=True)

if __name__=='__main__': main()
