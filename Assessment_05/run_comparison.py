"""Frozen Assessment 05 experiment; no result-dependent tuning."""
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
from search_core import METHODS,MODES,PAIRS,map_suite,prepare_grid,search,dijkstra
from frontier_check import KINDS
from circle_planner import RobotConfig,DEFAULT_REPOSITORY,make_approximation,choose_validated_path


def save(path,obj):
    path.write_text(json.dumps(obj,indent=2),encoding='utf-8')


def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()


def validate(result,oracle):
    assert (result['cost'] is None)==(oracle is None)
    if oracle is not None:
        assert math.isclose(result['cost'],oracle,abs_tol=1e-8),(result['cost'],oracle)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--repetitions',type=int,default=7)
    args=parser.parse_args()
    out=args.out.resolve(); out.mkdir(parents=True,exist_ok=True)
    config=RobotConfig()
    maps=map_suite(); grids={}; cases=[]
    for name,obstacles in maps.items():
        grid=prepare_grid(name,obstacles); grids[name]=grid
        for i,(start,goal) in enumerate(PAIRS,1):
            cases.append(dict(id=f'{name}_{i}',layout=name,start=start,goal=goal,oracle_cost_m=dijkstra(grid,start,goal)))
        print(f'Prepared {name}',flush=True)
    manifest=dict(date='2026-09-27',protocol='v4_stopping_predicate_early_exit',robot=asdict(config),
                  seed=2026092705,methods=METHODS,modes=MODES,repetitions=args.repetitions,
                  warmups=1,separate_profiles=1,cases=cases,
                  maps={n:dict(obstacles=sorted(o),preparation_ms=grids[n].preparation_ms) for n,o in maps.items()},
                  environment=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,processor=platform.processor()),
                  source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(__file__).parent.glob('*.py')},
                  plan_sha256=hashlib.sha256((Path(__file__).parent/'Experiment_plan.md').read_bytes()).hexdigest(),
                  upstream_python_sha256={str(p.relative_to(DEFAULT_REPOSITORY)):hashlib.sha256(p.read_bytes()).hexdigest() for p in DEFAULT_REPOSITORY.rglob('*.py')})
    save(out/'manifest.json',manifest)
    jobs=[(c,m,mode) for c in cases for m in METHODS for mode in MODES]
    representatives={}; profiles={}; equivalence=[]
    for i,(case,method,mode) in enumerate(jobs,1):
        grid=grids[case['layout']]; key=(case['id'],method,mode)
        warm=search(grid,case['start'],case['goal'],method,mode,trace=True)
        validate(warm,case['oracle_cost_m'])
        representatives[key]=warm
        prof=search(grid,case['start'],case['goal'],method,mode,profile=True)
        validate(prof,case['oracle_cost_m'])
        profiles[key]=prof['metrics']
        if i%36==0: print(f'Warmup, traces and profiles: {i}/{len(jobs)}',flush=True)
    for case in cases:
        for method in METHODS:
            a=representatives[(case['id'],method,MODES[0])]
            b=representatives[(case['id'],method,MODES[1])]
            assert a['trace']==b['trace'] and a['check_trace']==b['check_trace']
            np.testing.assert_array_equal(a['path'],b['path'])
            for mode in MODES:
                result=representatives[(case['id'],method,mode)]
                control='endpoint' if method=='endpoint' else 'scores_'+method.split('_')[1]
                base=representatives[(case['id'],control,mode)]
                assert result['trace']==base['trace']
                assert result['check_trace']==base['check_trace']
                np.testing.assert_array_equal(result['path'],base['path'])
                for counter in ('expansions','geometry_checks','neighbor_edges_considered','first_solution_expansion','first_solution_cost','frontier_bound_checks','stop_reason'):
                    assert result['metrics'][counter]==base['metrics'][counter],(case['id'],method,counter)
                equivalence.append(dict(case=case['id'],method=method,mode=mode,control=control,
                                        trace_sha256=digest(result['trace']),checks_sha256=digest(result['check_trace']),
                                        check_events=result['check_trace'],equal_to_control=True))
    save(out/'equivalence.json',equivalence)
    print('Every scenario: identical exploration, consultation decisions and paths within each interval.',flush=True)
    raw=[]; rng=random.Random(2026092705)
    for repetition in range(1,args.repetitions+1):
        order=jobs.copy(); rng.shuffle(order)
        for case,method,mode in order:
            result=search(grids[case['layout']],case['start'],case['goal'],method,mode)
            validate(result,case['oracle_cost_m'])
            base=representatives[(case['id'],method,mode)]
            for field,value in result['metrics'].items():
                if not field.endswith('_ms'):
                    assert value==base['metrics'][field],(case['id'],method,field)
            np.testing.assert_array_equal(result['path'],base['path'])
            raw.append(dict(case=case['id'],method=method,mode=mode,repetition=repetition,
                            cost_m=result['cost'],oracle_agreement=True,metrics=result['metrics']))
        save(out/'raw_runs.json',raw)
        print(f'Measured repetition {repetition}/{args.repetitions} complete; all oracle checks passed.',flush=True)
    # Identical paths share identical analytic spline validation results.
    certified={}; paths={}; records=[]
    for case in cases:
        grid=grids[case['layout']]
        for method in METHODS:
            result=representatives[(case['id'],method,MODES[0])]
            path=result['path']; smooth=dict(status='no_path')
            pathkey=None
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
            paths[f'{case["id"]}/{method}']=pathkey
            for mode in MODES:
                key=case['id'],method,mode
                times=[r['metrics']['search_ms'] for r in raw if (r['case'],r['method'],r['mode'])==key]
                records.append(dict(case=case['id'],layout=case['layout'],method=method,mode=mode,reachable=path is not None,
                                    median_search_ms=statistics.median(times),q25_search_ms=float(np.percentile(times,25)),
                                    q75_search_ms=float(np.percentile(times,75)),cost_m=result['cost'],
                                    work={k:v for k,v in representatives[key]['metrics'].items() if not k.endswith('_ms')},
                                    separate_profile=profiles[key],smoothing=smooth))
    save(out/'paths_and_splines.json',dict(references=paths,validated_paths=certified))
    save(out/'case_results.json',records)
    aggregates=[]
    for mode in MODES:
        for reachable in (True,False):
            for method in METHODS:
                select=lambda m:[r for r in records if r['method']==m and r['mode']==mode and r['reachable']==reachable]
                rows=select(method)
                control='endpoint' if method=='endpoint' else 'scores_'+method.split('_')[1]
                controls={r['case']:r for r in select(control)}
                sums={name:sum(r['work'][name] for r in rows) for name in ('expansions','geometry_checks','frontier_distance_pairs','potential_pairs','frontier_bound_checks','witness_probes','witness_hits','witness_invalidations','early_rejections','completed_scans')}
                total=sum(r['median_search_ms'] for r in rows)
                controltime=sum(r['median_search_ms'] for r in controls.values())
                aggregates.append(dict(method=method,mode=mode,reachable=reachable,scenario_count=len(rows),
                                       sum_median_ms=total,ratio_to_scores=total/controltime,
                                       ratio_to_endpoint=total/sum(r['median_search_ms'] for r in select('endpoint')),
                                       faster_than_scores=sum(r['median_search_ms']<controls[r['case']]['median_search_ms'] for r in rows),
                                       profile_consultation_ms=sum(r['separate_profile']['consultation_ms'] for r in rows),
                                       profile_geometry_ms=sum(r['separate_profile']['geometry_ms'] for r in rows),
                                       profile_search_ms=sum(r['separate_profile']['search_ms'] for r in rows),
                                       **sums))
    summary=dict(measured_runs=len(raw),oracle_agreement=True,all_consultation_and_expansion_traces_agree=True,
                 aggregates=aggregates,distinct_certified_paths=len(certified),
                 reachable_outputs=sum(r['reachable'] for r in records if r['mode']==MODES[0]),
                 accepted_spline_outputs=sum(r['smoothing']['status']=='validated_b_spline' for r in records if r['mode']==MODES[0]),
                 minimum_body_clearance_m=min(v['smoothing']['body_clearance_lower_bound_m'] for v in certified.values()),
                 upstream_unchanged=all(hashlib.sha256((DEFAULT_REPOSITORY/p).read_bytes()).hexdigest()==h for p,h in manifest['upstream_python_sha256'].items()))
    save(out/'summary.json',summary)
    print(f'Finished {len(raw)} measured runs; {len(certified)} distinct paths validated.',flush=True)


if __name__=='__main__':
    main()
