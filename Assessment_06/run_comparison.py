"""Assessment 06: frozen geometry-first versus cost-first comparison."""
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
from search_core import METHODS,MODES,ORDERS,PAIRS,map_suite,prepare_grid,search,dijkstra
from circle_planner import RobotConfig,DEFAULT_REPOSITORY,make_approximation,choose_validated_path


def save(path,obj):
    path.write_text(json.dumps(obj,indent=2),encoding='utf-8')


def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()


def validate(result,oracle):
    assert (result['cost'] is None)==(oracle is None)
    if oracle is not None:
        assert math.isclose(result['cost'],oracle,abs_tol=1e-8)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--repetitions',type=int,default=7)
    args=parser.parse_args(); out=args.out.resolve(); out.mkdir(parents=True,exist_ok=True)
    config=RobotConfig(); maps=map_suite(); grids={}; cases=[]
    for name,obstacles in maps.items():
        grid=prepare_grid(name,obstacles); grids[name]=grid
        for i,(start,goal) in enumerate(PAIRS,1):
            cases.append(dict(id=f'{name}_{i}',layout=name,start=start,goal=goal,oracle_cost_m=dijkstra(grid,start,goal)))
        print(f'Prepared {name}',flush=True)
    manifest=dict(date='2026-09-27',protocol='v5_cost_test_before_geometry',robot=asdict(config),
                  seed=2026092706,methods=METHODS,orders=ORDERS,modes=MODES,repetitions=args.repetitions,
                  warmups=1,separate_profiles=1,cases=cases,
                  maps={n:dict(obstacles=sorted(o),preparation_ms=grids[n].preparation_ms) for n,o in maps.items()},
                  environment=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,processor=platform.processor()),
                  source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(__file__).parent.glob('*.py')},
                  plan_sha256=hashlib.sha256((Path(__file__).parent/'Experiment_plan.md').read_bytes()).hexdigest(),
                  upstream_python_sha256={str(p.relative_to(DEFAULT_REPOSITORY)):hashlib.sha256(p.read_bytes()).hexdigest() for p in DEFAULT_REPOSITORY.rglob('*.py')})
    save(out/'manifest.json',manifest)
    jobs=[(c,m,order,mode) for c in cases for m in METHODS for order in ORDERS for mode in MODES]
    representatives={}; profiles={}; equivalence=[]
    for i,(case,method,order,mode) in enumerate(jobs,1):
        grid=grids[case['layout']]; key=(case['id'],method,order,mode)
        warm=search(grid,case['start'],case['goal'],method,mode,trace=True,order=order)
        validate(warm,case['oracle_cost_m']); representatives[key]=warm
        prof=search(grid,case['start'],case['goal'],method,mode,profile=True,order=order)
        validate(prof,case['oracle_cost_m']); profiles[key]=prof['metrics']
        if i%24==0: print(f'Warmup, traces and profiles: {i}/{len(jobs)}',flush=True)
    for case,method,order,mode in jobs:
        result=representatives[(case['id'],method,order,mode)]
        base=representatives[(case['id'],method,'geometry_first',mode)]
        cached=representatives[(case['id'],method,'geometry_first','cached_connections')]
        for trace in ('trace','check_trace','update_trace'):
            assert result[trace]==base[trace]==cached[trace],(case['id'],method,order,mode,trace)
        np.testing.assert_array_equal(result['path'],base['path'])
        np.testing.assert_array_equal(result['path'],cached['path'])
        for counter in ('expansions','neighbor_edges_considered','first_solution_expansion','first_solution_cost','frontier_bound_checks','frontier_distance_pairs','stop_reason','accepted_relaxations'):
            assert result['metrics'][counter]==base['metrics'][counter],(case['id'],method,counter)
        assert result['metrics']['geometry_checks']<=base['metrics']['geometry_checks']
        equivalence.append(dict(case=case['id'],method=method,order=order,mode=mode,
                                trace_sha256=digest(result['trace']),updates_sha256=digest(result['update_trace']),
                                checks_sha256=digest(result['check_trace']),check_events=result['check_trace'],equal_to_control=True))
    save(out/'equivalence.json',equivalence)
    print('Every scenario: identical expansion, relaxation and consultation sequences across orders and modes.',flush=True)
    raw=[]; rng=random.Random(2026092706)
    for repetition in range(1,args.repetitions+1):
        ordered=jobs.copy(); rng.shuffle(ordered)
        for case,method,order,mode in ordered:
            result=search(grids[case['layout']],case['start'],case['goal'],method,mode,order=order)
            validate(result,case['oracle_cost_m'])
            base=representatives[(case['id'],method,order,mode)]
            for field,value in result['metrics'].items():
                if not field.endswith('_ms'): assert value==base['metrics'][field],(case['id'],method,order,mode,field)
            np.testing.assert_array_equal(result['path'],base['path'])
            raw.append(dict(case=case['id'],method=method,order=order,mode=mode,repetition=repetition,
                            cost_m=result['cost'],oracle_agreement=True,metrics=result['metrics']))
        save(out/'raw_runs.json',raw)
        print(f'Measured repetition {repetition}/{args.repetitions} complete; all oracle checks passed.',flush=True)
    certified={}; paths={}; records=[]
    for case in cases:
        grid=grids[case['layout']]
        for method in METHODS:
            result=representatives[(case['id'],method,'geometry_first','cached_connections')]
            path=result['path']; smooth=dict(status='no_path'); pathkey=None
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
            for order in ORDERS:
                paths[f'{case["id"]}/{method}/{order}']=pathkey
                for mode in MODES:
                    key=case['id'],method,order,mode
                    matches=[r for r in raw if (r['case'],r['method'],r['order'],r['mode'])==key]
                    times=[r['metrics']['search_ms'] for r in matches]
                    work={k:v for k,v in representatives[key]['metrics'].items() if not k.endswith('_ms')}
                    assert work=={k:v for k,v in matches[0]['metrics'].items() if not k.endswith('_ms')}
                    records.append(dict(case=case['id'],layout=case['layout'],method=method,order=order,mode=mode,reachable=path is not None,
                                        median_search_ms=statistics.median(times),q25_search_ms=float(np.percentile(times,25)),
                                        q75_search_ms=float(np.percentile(times,75)),cost_m=result['cost'],work=work,
                                        separate_profile=profiles[key],smoothing=smooth))
    save(out/'paths_and_splines.json',dict(references=paths,validated_paths=certified)); save(out/'case_results.json',records)
    aggregates=[]
    for mode in MODES:
        for reachable in (True,False):
            for method in METHODS:
                for order in ORDERS:
                    def select(m,o):
                        return [r for r in records if r['method']==m and r['order']==o and r['mode']==mode and r['reachable']==reachable]
                    rows=select(method,order); controls={r['case']:r for r in select(method,'geometry_first')}
                    fields=('expansions','geometry_checks','collision_cache_lookups','collision_cache_hits','cost_rejections_before_geometry',
                            'valid_geometry_checks','blocked_geometry_checks','accepted_relaxations','frontier_distance_pairs','frontier_bound_checks')
                    sums={name:sum(r['work'][name] for r in rows) for name in fields}
                    total=sum(r['median_search_ms'] for r in rows); controltime=sum(r['median_search_ms'] for r in controls.values())
                    aggregates.append(dict(method=method,order=order,mode=mode,reachable=reachable,scenario_count=len(rows),
                                           sum_median_ms=total,ratio_to_geometry_first=total/controltime,
                                           ratio_to_endpoint_same_order=total/sum(r['median_search_ms'] for r in select('endpoint',order)),
                                           faster_than_geometry_first=sum(r['median_search_ms']<controls[r['case']]['median_search_ms'] for r in rows),
                                           profile_consultation_ms=sum(r['separate_profile']['consultation_ms'] for r in rows),
                                           profile_geometry_ms=sum(r['separate_profile']['geometry_ms'] for r in rows),
                                           profile_search_ms=sum(r['separate_profile']['search_ms'] for r in rows),**sums))
    summary=dict(measured_runs=len(raw),oracle_agreement=True,all_expansion_relaxation_and_consultation_traces_agree=True,
                 aggregates=aggregates,distinct_certified_paths=len(certified),
                 reachable_outputs=sum(r['reachable'] for r in records if r['mode']=='cached_connections'),
                 accepted_spline_outputs=sum(r['smoothing']['status']=='validated_b_spline' for r in records if r['mode']=='cached_connections'),
                 minimum_body_clearance_m=min(v['smoothing']['body_clearance_lower_bound_m'] for v in certified.values()),
                 upstream_unchanged=all(hashlib.sha256((DEFAULT_REPOSITORY/p).read_bytes()).hexdigest()==h for p,h in manifest['upstream_python_sha256'].items()))
    save(out/'summary.json',summary)
    print(f'Finished {len(raw)} measured runs; {len(certified)} distinct paths validated.',flush=True)


if __name__=='__main__':
    main()
