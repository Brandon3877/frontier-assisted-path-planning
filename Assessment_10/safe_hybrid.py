"""Reusable enclosing-circle planner with continuously validated smoothing."""
import time
import numpy as np
from circle_planner import RobotConfig,make_approximation,choose_validated_path
from search_core import prepare_grid,search,MODES
from policies import POLICIES,collision_order

def prepare_environment(obstacles,mode='on_demand_checks',config=RobotConfig()):
    if mode not in MODES: raise ValueError('Unknown connection mode')
    # On-demand preparation deliberately does not validate all edges in advance.
    grid=prepare_grid('user_map',set(obstacles),config,precompute_connections=mode=='cached_connections')
    return dict(grid=grid,mode=mode,config=config)

def plan_prepared(environment,start,goal):
    grid=environment['grid']; mode=environment['mode']; config=environment['config']
    start,goal=tuple(start),tuple(goal)
    if start not in grid.indices or goal not in grid.indices:
        raise ValueError('Start and goal must be grid positions satisfying the robot clearance.')
    begun=time.perf_counter()
    result=search(grid,start,goal,mode=mode,order=collision_order('H_optimized',mode),**POLICIES['H_optimized'])
    answer=dict(status='no_path',grid_path_m=None,path_m=None,grid_cost_m=None,spline=None,
                metrics=result['metrics'],preparation_ms=grid.preparation_ms,smoothing_validation_ms=0.0)
    path=result['path']
    if path is not None:
        before=time.perf_counter(); candidate=spans=spline=None
        if len(path)>=4: candidate,spans,spline=make_approximation(path)
        final,status,grid_min,check=choose_validated_path(path,grid.geometry,grid.threshold,candidate,spans)
        scale=config.metres_per_grid_unit
        bound=check['centre_clearance_lower_bound_grid'] if check['accepted'] else grid_min
        answer.update(status=status,grid_path_m=(path*scale).tolist(),path_m=(final*scale).tolist(),
                      grid_cost_m=result['cost']*scale,body_clearance_lower_bound_m=bound*scale-config.body_radius_m,
                      final_length_m=float(np.linalg.norm(np.diff(final,axis=0),axis=1).sum())*scale,
                      validation=check,smoothing_validation_ms=(time.perf_counter()-before)*1000)
        if check['accepted']:
            answer['spline']=dict(degree=int(spline.k),knots=spline.t.tolist(),coefficients_m=(spline.c*scale).tolist())
    answer['planning_and_validation_ms']=(time.perf_counter()-begun)*1000
    return answer

def plan_safe_path(obstacles,start,goal,mode='on_demand_checks',config=RobotConfig()):
    begun=time.perf_counter()
    answer=plan_prepared(prepare_environment(obstacles,mode,config),start,goal)
    answer['total_wall_ms']=(time.perf_counter()-begun)*1000
    return answer
