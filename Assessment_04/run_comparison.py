"""Execute the fixed frontier-information experiment and save raw repetitions."""
import argparse
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
import platform
import random
import statistics
import time

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
from matplotlib.patches import Rectangle
import numpy as np
import scipy

from search_core import METHODS,MODES,PAIRS,map_suite,prepare_grid,search,dijkstra
from circle_planner import RobotConfig,make_approximation,choose_validated_path,DEFAULT_REPOSITORY

LABELS = {'endpoint':'Endpoint', 'frontier_g':'Full frontier', **{f'periodic_{k}':f'Periodic {k}' for k in (1,8,32,128)}}
COLORS = dict(zip(METHODS,['#57758e','#b45148','#168477','#459ecc','#bc8939','#8563a8']))


def write_json(path,data):
    path.write_text(json.dumps(data,indent=2),encoding='utf-8')


def validate(outcome,oracle):
    if oracle is None:
        assert outcome['cost'] is None, 'False reachable result'
    else:
        assert outcome['cost'] is not None and math.isclose(outcome['cost'],oracle,abs_tol=1e-8), (outcome['cost'],oracle)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--repetitions',type=int,default=7)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    config = RobotConfig()
    maps = map_suite()
    grid_by_name = {}
    cases = []
    for name,obstacles in maps.items():
        grid = prepare_grid(name,obstacles)
        grid_by_name[name] = grid
        for i,(start,goal) in enumerate(PAIRS,1):
            cases.append({'id':f'{name}_{i}','layout':name,'start':start,'goal':goal,
                          'oracle_cost_m':dijkstra(grid,start,goal)})
        print(f'Prepared {name}: {len(grid.coordinates)} feasible grid positions',flush=True)
    manifest = {
        'date':'2026-09-27','protocol':'v3_periodic_frontier_stopping_endpoint_order','robot':asdict(config),'randomized_run_order_seed':20260927,
        'measured_repetitions':args.repetitions,'warmups_per_combination':1,
        'profile_runs_per_combination':1,'cases':cases,
        'maps':{name:{'obstacles':sorted(obstacles),'preparation_ms':grid_by_name[name].preparation_ms}
                for name,obstacles in maps.items()},
        'environment':{'python':platform.python_version(),'numpy':np.__version__,
                       'scipy':scipy.__version__,'matplotlib':matplotlib.__version__,
                       'processor':platform.processor()},
        'source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(__file__).parent.glob('*.py')},
        'upstream_python_sha256':{str(p.relative_to(DEFAULT_REPOSITORY)):hashlib.sha256(p.read_bytes()).hexdigest()
                                 for p in DEFAULT_REPOSITORY.rglob('*.py')},
        'notes':['Timing repetitions are not independent scenarios.',
                 'All variants stop when the best known solution meets a valid global lower bound; reopening is enabled.',
                 'Full frontier rescores both frontiers each iteration for ordering and stopping.',
                 'Periodic variants retain endpoint ordering and endpoint stopping, consult the full current frontier after first route discovery and then every k expansions, unless the cheap bound already stops search.',
                 'Intervals 1, 8, 32, 128 were fixed before comparative results. No interval selected as a universal optimum.',
                 'Map preparation, oracle computation, profiling, plotting, smoothing are outside measured search time.',
                 'Timing includes search initialization and reconstruction; fresh condition includes geometric edge checks.']}
    write_json(out/'manifest.json',manifest)
    profiles,representatives = {},{}
    jobs = [(case,method,mode) for case in cases for method in METHODS for mode in MODES]
    for i,(case,method,mode) in enumerate(jobs,1):
        grid = grid_by_name[case['layout']]
        warm = search(grid,case['start'],case['goal'],method,mode)
        validate(warm,case['oracle_cost_m'])
        profiled = search(grid,case['start'],case['goal'],method,mode,profile=True)
        validate(profiled,case['oracle_cost_m'])
        key = case['id'],method,mode
        profiles[key] = profiled['metrics']
        representatives[key] = warm
        if i%12==0:
            print(f'Warmup and profiling: {i}/{len(jobs)} combinations',flush=True)
    raw = []
    for case in cases:
        base = representatives[(case['id'],'endpoint',MODES[0])]['metrics']
        for method in METHODS[2:]:
            item = representatives[(case['id'],method,MODES[0])]['metrics']
            assert item['expansions'] <= base['expansions']
            assert item['first_solution_expansion'] == base['first_solution_expansion']
            assert item['first_solution_cost'] == base['first_solution_cost']
            if case['oracle_cost_m'] is None:
                assert item['frontier_bound_checks'] == 0
    rng = random.Random(20260927)
    for repetition in range(args.repetitions):
        order = jobs.copy()
        rng.shuffle(order)
        for case,method,mode in order:
            outcome = search(grid_by_name[case['layout']],case['start'],case['goal'],method,mode)
            validate(outcome,case['oracle_cost_m'])
            key = case['id'],method,mode
            first = representatives[key]
            for counter in ['expansions','frontier_distance_pairs','geometry_checks']:
                assert first['metrics'][counter] == outcome['metrics'][counter], ('Nondeterministic work',key,counter)
            if outcome['path'] is not None:
                np.testing.assert_array_equal(outcome['path'],first['path'])
            raw.append({'case':case['id'],'method':method,'mode':mode,'repetition':repetition+1,
                        'oracle_agreement':True,'cost_m':outcome['cost'],'metrics':outcome['metrics']})
        write_json(out/'raw_runs.json',raw)
        print(f'Measured repetition {repetition+1}/{args.repetitions} finished; all costs match Dijkstra',flush=True)

    records = []
    curves = {}
    for case in cases:
        grid = grid_by_name[case['layout']]
        for method in METHODS:
            representative = representatives[(case['id'],method,MODES[0])]
            smooth = {'status':'no_path'}
            if representative['path'] is not None:
                path = representative['path']
                candidate,spans,spline = make_approximation(path)
                final,status,grid_min,check = choose_validated_path(path,grid.geometry,grid.threshold,candidate,spans)
                bound = check['centre_clearance_lower_bound_grid'] if check['accepted'] else grid_min
                smooth = {'status':status,'final_length_m':float(np.linalg.norm(np.diff(final,axis=0),axis=1).sum()),
                          'body_clearance_lower_bound_m':bound-config.body_radius_m,'check':check}
                assert smooth['body_clearance_lower_bound_m'] >= config.clearance_m
                curves[(case['id'],method)] = final
                write_json(out/f'path_{case["id"]}_{method}.json',{
                    'grid_path_m':path.tolist(),'smoothing':smooth,
                    'accepted_spline':{'degree':int(spline.k),'knots':spline.t.tolist(),'coefficients':spline.c.tolist()}
                    if check['accepted'] else None})
            for mode in MODES:
                key = case['id'],method,mode
                values = [r['metrics']['search_ms'] for r in raw if (r['case'],r['method'],r['mode'])==key]
                counters = {k:v for k,v in representatives[key]['metrics'].items()
                            if k not in ('selection_ms','geometry_ms','search_ms')}
                records.append({'case':case['id'],'layout':case['layout'],'method':method,'mode':mode,
                                'reachable':case['oracle_cost_m'] is not None,'optimal_grid_cost_m':case['oracle_cost_m'],
                                'median_search_ms':statistics.median(values),
                                'q25_search_ms':float(np.percentile(values,25)),
                                'q75_search_ms':float(np.percentile(values,75)),
                                'work':counters,'separate_profile':profiles[key],'smoothing':smooth})
    write_json(out/'case_results.json',records)
    aggregates = []
    for mode in MODES:
        for reachable in [True,False]:
            baseline = {r['case']:r for r in records if r['mode']==mode and r['reachable']==reachable and r['method']=='endpoint'}
            for method in METHODS:
                selected = [r for r in records if r['mode']==mode and r['reachable']==reachable and r['method']==method]
                baseline_time = sum(r['median_search_ms'] for r in baseline.values())
                baseline_work = sum(r['work']['expansions'] for r in baseline.values())
                total_time = sum(r['median_search_ms'] for r in selected)
                total_work = sum(r['work']['expansions'] for r in selected)
                aggregates.append({'mode':mode,'reachable':reachable,'method':method,'scenario_count':len(selected),
                    'sum_of_scenario_median_ms':total_time,'runtime_ratio_to_endpoint':total_time/baseline_time,
                    'geometric_mean_runtime_ratio':math.exp(statistics.mean(math.log(r['median_search_ms']/baseline[r['case']]['median_search_ms']) for r in selected)),
                    'total_expansions':total_work,'expansion_change_percent':100*(total_work/baseline_work-1),
                    'frontier_distance_pairs':sum(r['work']['frontier_distance_pairs'] for r in selected),
                    'geometry_checks':sum(r['work']['geometry_checks'] for r in selected),
                    'frontier_bound_checks':sum(r['work']['frontier_bound_checks'] for r in selected),
                    'frontier_stops':sum(r['work']['stop_reason']=='frontier_bound' for r in selected),
                    'expansions_after_first_solution':sum(r['work']['expansions_after_first_solution'] or 0 for r in selected),
                    'faster_scenarios':sum(r['median_search_ms']<baseline[r['case']]['median_search_ms'] for r in selected) if method!='endpoint' else None,
                    'fewer_expansion_scenarios':sum(r['work']['expansions']<baseline[r['case']]['work']['expansions'] for r in selected) if method!='endpoint' else None,
                    'spline_accepted':sum(r['smoothing']['status']=='validated_b_spline' for r in selected),
                    'grid_fallback':sum(r['smoothing']['status']=='validated_grid_fallback' for r in selected)})
    summary = {'all_measured_runs_match_oracle':True,'measured_search_runs':len(raw),
               'aggregates':aggregates,'reachable_scenarios':sum(c['oracle_cost_m'] is not None for c in cases),
               'blocked_scenarios':sum(c['oracle_cost_m'] is None for c in cases),
               'minimum_accepted_body_clearance_bound_m':min(r['smoothing']['body_clearance_lower_bound_m'] for r in records if r['reachable']),
               'upstream_unchanged':all(hashlib.sha256((DEFAULT_REPOSITORY/p).read_bytes()).hexdigest()==h for p,h in manifest['upstream_python_sha256'].items())}
    write_json(out/'summary.json',summary)
    plot_results(out,records,aggregates,cases,grid_by_name,representatives,curves)
    print(json.dumps(summary,indent=2),flush=True)


def plot_results(out,records,aggregates,cases,grids,representatives,curves):
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10})
    fig,axes = plt.subplots(1,3,figsize=(15,5),layout='constrained')
    data = [r for r in aggregates if r['reachable'] and r['mode']==MODES[0]]
    for j,method in enumerate(METHODS):
        r = next(r for r in data if r['method']==method)
        axes[0].bar(j,r['total_expansions'],color=COLORS[method])
        axes[0].text(j,r['total_expansions'],f'{r["total_expansions"]:,}',ha='center',va='bottom')
    axes[0].set_title('Search work | 20 reachable scenarios',fontweight='bold')
    axes[0].set_ylabel('Total expansions (repeat processing included)')
    for ax,mode,title in zip(axes[1:],MODES,['Connections already checked','Connections checked during search']):
        for j,method in enumerate(METHODS):
            r = next(r for r in aggregates if r['reachable'] and r['mode']==mode and r['method']==method)
            ratio = r['runtime_ratio_to_endpoint']
            ax.bar(j,ratio,color=COLORS[method])
            ax.text(j,ratio,f'{ratio:.2f}×',ha='center',va='bottom')
        ax.axhline(1,color='#777777',ls='--',lw=1)
        ax.set_title(title,fontweight='bold')
        ax.set_ylabel('Search time relative to straight-line endpoint')
    for ax in axes:
        ax.set_xticks(range(len(METHODS)),[LABELS[m].replace(' ','\n') for m in METHODS],fontsize=8)
        ax.set_ylim(0,ax.get_ylim()[1]*1.15)
        ax.spines[['top','right']].set_visible(False)
    fig.suptitle('Can occasional frontier stopping checks pay for themselves?',fontsize=16,fontweight='bold')
    fig.supxlabel('Time ratios use sums of per-scenario medians (7 repetitions). Smaller is better. Same shortest-path checks and robot clearance.',fontsize=10)
    fig.savefig(out/'comparison_summary.png',dpi=170)
    plt.close(fig)

    fig,axes = plt.subplots(1,2,figsize=(13,6.2),layout='constrained')
    for ax,mode,title in zip(axes,MODES,['Cached connections','On-demand collision checks']):
        ids = [c['id'] for c in cases if c['oracle_cost_m'] is not None]
        for shift,method in zip(np.linspace(-.28,.28,5),METHODS[1:]):
            ratios=[]
            for case_id in ids:
                base = next(r for r in records if r['case']==case_id and r['mode']==mode and r['method']=='endpoint')
                item = next(r for r in records if r['case']==case_id and r['mode']==mode and r['method']==method)
                ratios.append(item['median_search_ms']/base['median_search_ms'])
            ax.scatter(ratios,np.arange(len(ids))+shift,color=COLORS[method],s=28,label=LABELS[method])
        ax.axvline(1,color='#777',ls='--')
        ax.set_xscale('log')
        ax.set_yticks(range(len(ids)),[p.replace('_',' ') for p in ids],fontsize=8)
        ax.invert_yaxis()
        ax.set_title(title,fontweight='bold')
        ax.set_xlabel('Runtime / endpoint runtime (log scale; below 1 is faster)')
        ax.legend(fontsize=8,loc='best')
        ax.grid(axis='x',alpha=.2)
    fig.suptitle('Results vary by layout and start–goal pair',fontsize=15,fontweight='bold')
    fig.savefig(out/'scenario_runtime_ratios.png',dpi=160)
    plt.close(fig)

    fig,axes = plt.subplots(2,3,figsize=(14,8),layout='constrained')
    for ax,(name,grid) in zip(axes.flat,grids.items()):
        ax.add_collection(PatchCollection([Rectangle((x-.5,y-.5),1,1) for x,y in grid.obstacles],facecolor='#303944',edgecolor='none'))
        for method in METHODS:
            if method not in ('endpoint','frontier_g','periodic_32'):
                continue
            path = representatives[(f'{name}_1',method,MODES[0])]['path']
            if path is not None:
                curve = curves[(f'{name}_1',method)]
                ax.plot(curve[:,0],curve[:,1],color=COLORS[method],lw=1.8,alpha=.85,label=LABELS[method])
        ax.scatter([5,45],[5,25],c=['#00896e','#bd334b'],s=35,zorder=8)
        ax.set(xlim=(-1,51),ylim=(-1,31),aspect='equal',xlabel='x (m)',ylabel='y (m)')
        ax.set_title(name.replace('_',' ').title(),fontweight='bold')
        if name=='open':
            ax.legend(fontsize=7,loc='upper left')
        if name=='blocked':
            ax.text(25,15,'No valid route',ha='center',bbox={'facecolor':'white','alpha':.9,'edgecolor':'none'})
    fig.suptitle('Six fixed layouts | first start–goal pair shown | same 5 m × 2.5 m robot and 1.25 m clearance',fontsize=13,fontweight='bold')
    fig.savefig(out/'maps_and_paths.png',dpi=160)
    plt.close(fig)


if __name__=='__main__':
    main()
