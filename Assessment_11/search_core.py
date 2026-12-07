"""Controlled bidirectional comparison with complete-frontier stopping bounds.

Primary priority is endpoint f=g+h. Exact f ties use coordinates or higher g.
Optional complete-frontier bounds affect stopping only. This is a controlled
experimental engine, not a reproduction of the upstream planner.
"""
import heapq
import math
import time
from dataclasses import dataclass

import numpy as np
from distance_metric import octile,METRICS
from schedule import Backoff
from frontier_check import consultation,KINDS
from circle_planner import RobotConfig, Geometry, load_reference, DEFAULT_REPOSITORY

METHODS = ('endpoint','witness_1','witness_32','adaptive_backoff','adaptive_reset')
ORDERS = ('geometry_first','cost_first')
MODES = ('cached_connections', 'on_demand_checks')
MOVES = [(-1,0),(-1,1),(0,1),(1,1),(1,0),(1,-1),(0,-1),(-1,-1)]
TIE_BREAKS = ('coordinate','higher_g')

def priority_key(g,h,node,tie_break):
    return (g+h, -g if tie_break=='higher_g' else 0.0, node, g)


@dataclass
class Grid:
    name: str
    obstacles: set
    coordinates: np.ndarray
    indices: dict
    potential: list
    adjacency: list
    geometry: Geometry
    threshold: float
    preparation_ms: float


def map_suite():
    border = {(x,0) for x in range(51)} | {(x,30) for x in range(51)}
    border |= {(0,y) for y in range(31)} | {(50,y) for y in range(31)}
    _,Env,_ = load_reference(DEFAULT_REPOSITORY)
    return {
        'open': set(border),
        'repository': Env().obs,
        'top_passage': border | {(25,y) for y in range(20)},
        'two_passages': border | {(25,y) for y in range(10,21)},
        'alternating_walls': border | {(18,y) for y in range(18)} | {(33,y) for y in range(13,31)},
        'blocked': border | {(25,y) for y in range(31)},
    }


PAIRS = [((5,5),(45,25)), ((5,15),(45,15)), ((5,25),(45,5)), ((5,5),(45,5))]


def prepare_grid(name, obstacles, config=RobotConfig(),precompute_connections=True):
    before = time.perf_counter()
    geometry = Geometry(obstacles)
    threshold = (config.required_centre_clearance_m + config.numeric_guard_m) / config.metres_per_grid_unit
    nodes = [(x,y) for x in range(51) for y in range(31) if geometry.point_distance((x,y)) >= threshold]
    index = {p:i for i,p in enumerate(nodes)}
    potential, adjacency = [[] for _ in nodes], [[] for _ in nodes]
    cache = {}
    for i,(x,y) in enumerate(nodes):
        for dx,dy in MOVES:
            q = x+dx,y+dy
            if q not in index:
                continue
            if dx and dy and ((x+dx,y) not in index or (x,y+dy) not in index):
                continue
            j = index[q]
            w = math.hypot(dx,dy)
            potential[i].append((j,w))
            if not precompute_connections:
                continue
            key = min(i,j),max(i,j)
            if key not in cache:
                cache[key] = geometry.segment_distance(nodes[i],q) >= threshold
            if cache[key]:
                adjacency[i].append((j,w))
    return Grid(name,obstacles,np.asarray(nodes,dtype=float),index,potential,adjacency,
                geometry,threshold,(time.perf_counter()-before)*1000)


def dijkstra(grid,start,goal):
    """Independent one-direction oracle on the common validated graph."""
    source,target = grid.indices[start],grid.indices[goal]
    best = {source:0.0}
    heap = [(0.0,source)]
    while heap:
        value,node = heapq.heappop(heap)
        if value != best[node]:
            continue
        if node == target:
            return value
        for child,weight in grid.adjacency[node]:
            proposal = value+weight
            if proposal < best.get(child,math.inf):
                best[child] = proposal
                heapq.heappush(heap,(proposal,child))
    return None


def search(grid,start,goal,method='endpoint',mode='cached_connections',profile=False,trace=False,order='geometry_first',endpoint_metric='euclidean',bridge_metric='euclidean',tie_break='coordinate',observer=None):
    if method not in METHODS or mode not in MODES or order not in ORDERS or endpoint_metric not in METRICS or bridge_metric not in METRICS or tie_break not in TIE_BREAKS:
        raise ValueError('Unknown method or connection-check mode')
    begun = time.perf_counter()
    periodic = method != 'endpoint'
    adaptive = method.startswith('adaptive_')
    scheduler = Backoff(reset_on_improvement=method=='adaptive_reset') if adaptive else None
    check_kind,interval = ('witness',None) if adaptive else ((method.split('_')[0],int(method.split('_')[1])) if periodic else (None,None))
    endpoint_order = method == 'endpoint' or periodic
    last_check = None
    witness = None
    check_trace = [] if trace else None
    expansion_trace = [] if trace else None
    update_trace = [] if trace else None
    schedule_trace = [] if trace else None
    count = len(grid.coordinates)
    roots = [grid.indices[start],grid.indices[goal]]
    # Shared fixed endpoint distances: used for the stopping bound in all variants.
    if endpoint_metric == 'euclidean':
        root_distance = [np.linalg.norm(grid.coordinates-grid.coordinates[root],axis=1) for root in roots]
    else:
        root_distance = [octile(grid.coordinates[:,0]-grid.coordinates[root,0],grid.coordinates[:,1]-grid.coordinates[root,1]) for root in roots]
    distance = [np.full(count,np.inf),np.full(count,np.inf)]
    parent = [np.full(count,-1,dtype=int),np.full(count,-1,dtype=int)]
    opened = [set(),set()]
    lower_heaps = [[],[]]
    expanded = [set(),set()]
    metrics = {'expansions':0,'reexpansions':0,'neighbor_edges_considered':0,
               'geometry_checks':0,'frontier_distance_pairs':0,'dynamic_candidate_scores':0,
               'frontier_selections':0,'maximum_combined_frontier':2,
               'selection_ms':0.0,'geometry_ms':0.0,
               'endpoint_distances_precomputed':2*count,
               'frontier_bound_checks':0,'first_solution_expansion':None,
               'first_solution_cost':None,'stop_reason':'frontier_exhausted'}
    metrics.update(dict(potential_pairs=0,witness_probes=0,witness_hits=0,
                        witness_invalidations=0,early_rejections=0,completed_scans=0,
                        consultation_ms=0.0))
    metrics.update(dict(cost_rejections_before_geometry=0,collision_cache_lookups=0,
                        collision_cache_hits=0,valid_geometry_checks=0,blocked_geometry_checks=0,
                        accepted_relaxations=0))
    metrics.update(dict(adaptive_resets=0,maximum_scheduled_interval=0))
    collision_cache = {}
    upper = math.inf
    meeting = None

    def push(direction,node,value,ancestor):
        distance[direction][node] = value
        parent[direction][node] = ancestor
        opened[direction].add(node)
        heapq.heappush(lower_heaps[direction],priority_key(value,root_distance[1-direction][node],node,tie_break))

    def lower_bound(direction):
        heap = lower_heaps[direction]
        while heap and (heap[0][2] not in opened[direction] or heap[0][3] != distance[direction][heap[0][2]]):
            heapq.heappop(heap)
        return heap[0][0] if heap else math.inf

    for direction in range(2):
        push(direction,roots[direction],0.0,roots[direction])
    if roots[0] == roots[1]:
        upper,meeting = 0.0,roots[0]
    direction = 0
    while opened[0] and opened[1]:
        bounds = [lower_bound(0),lower_bound(1)]
        # Diagnostic only: inspect copies at the normal between-expansion
        # decision point, including the final endpoint-bound decision.
        # The observer cannot alter the running search state through these copies.
        if observer is not None and math.isfinite(upper):
            observer(metrics['expansions'],float(upper),tuple(bounds),
                     tuple(frozenset(s) for s in opened),
                     tuple(d.copy() for d in distance),dict(metrics))
        # Preserve the old endpoint's cheap exit before any expensive consultation.
        if endpoint_order and upper < math.inf and upper <= max(bounds) + 1e-10:
            metrics['stop_reason'] = 'endpoint_bound'
            break
        selection_begin = time.perf_counter() if profile else 0
        if endpoint_order:
            node = lower_heaps[direction][0][2]
        if adaptive:
            check_reason = scheduler.reason(metrics['expansions'],upper)
            consult = check_reason is not None
        else:
            check_reason = 'fixed'
            consult = (periodic and upper < math.inf and
                      (last_check is None or metrics['expansions']-last_check >= interval))
        if consult:
            check_begin = time.perf_counter() if profile else 0
            stop,witness,counts = consultation(grid.coordinates,opened,distance,upper,check_kind,witness,metric=bridge_metric)
            if profile:
                metrics['consultation_ms'] += (time.perf_counter()-check_begin)*1000
            for key,value in counts.items():
                metrics[key] += value
            metrics['frontier_bound_checks'] += 1
            last_check = metrics['expansions']
            if adaptive:
                delay = scheduler.record(metrics['expansions'],upper,check_reason)
                metrics['adaptive_resets'] += int(check_reason=='shorter_route')
                if not stop:
                    metrics['maximum_scheduled_interval'] = max(metrics['maximum_scheduled_interval'],delay)
                if trace:
                    schedule_trace.append((metrics['expansions'],check_reason,delay,bool(stop)))
            if trace:
                check_trace.append((metrics['expansions'],upper,stop))
            if stop:
                bounds.append(upper)
        if profile:
            metrics['selection_ms'] += (time.perf_counter()-selection_begin)*1000
        # The common rule is U <= L; frontier policies can strengthen L using
        # their fully refreshed pairwise information. Reopening is retained.
        if upper < math.inf and upper <= max(bounds) + 1e-10:
            metrics['stop_reason'] = 'frontier_bound' if max(bounds[2:],default=-math.inf) >= upper-1e-10 else 'endpoint_bound'
            break
        if endpoint_order:
            heapq.heappop(lower_heaps[direction])
        metrics['frontier_selections'] += 1
        opened[direction].remove(node)
        metrics['expansions'] += 1
        if trace:
            expansion_trace.append((direction,node))
        metrics['reexpansions'] += int(node in expanded[direction])
        expanded[direction].add(node)
        if math.isfinite(distance[1-direction][node]):
            candidate_cost = distance[direction][node]+distance[1-direction][node]
            if candidate_cost < upper:
                upper,meeting = candidate_cost,node
        neighbors = grid.adjacency[node] if mode == 'cached_connections' else grid.potential[node]
        for child,weight in neighbors:
            metrics['neighbor_edges_considered'] += 1
            if order == 'cost_first':
                proposal = distance[direction][node]+weight
                # Reject only proposals the original strict relaxation test
                # would discard. No invalid edge is inserted in the search.
                if not proposal < distance[direction][child]-1e-12:
                    metrics['cost_rejections_before_geometry'] += 1
                    continue
            if mode == 'on_demand_checks':
                metrics['collision_cache_lookups'] += 1
                key = min(node,child),max(node,child)
                if key not in collision_cache:
                    geometry_begin = time.perf_counter() if profile else 0
                    collision_cache[key] = grid.geometry.segment_distance(grid.coordinates[node],grid.coordinates[child]) >= grid.threshold
                    metrics['geometry_checks'] += 1
                    metrics['valid_geometry_checks' if collision_cache[key] else 'blocked_geometry_checks'] += 1
                    if profile:
                        metrics['geometry_ms'] += (time.perf_counter()-geometry_begin)*1000
                else:
                    metrics['collision_cache_hits'] += 1
                if not collision_cache[key]:
                    continue
            if order == 'geometry_first':
                proposal = distance[direction][node]+weight
            if proposal < distance[direction][child]-1e-12:
                metrics['accepted_relaxations'] += 1
                if trace:
                    update_trace.append((direction,node,child,float(proposal)))
                push(direction,child,proposal,node)
                if math.isfinite(distance[1-direction][child]):
                    candidate_cost = proposal+distance[1-direction][child]
                    if candidate_cost < upper:
                        upper,meeting = candidate_cost,child
        if upper < math.inf and metrics['first_solution_expansion'] is None:
            metrics['first_solution_expansion'] = metrics['expansions']
            metrics['first_solution_cost'] = upper
        metrics['maximum_combined_frontier'] = max(metrics['maximum_combined_frontier'],len(opened[0])+len(opened[1]))
        direction = 1-direction

    path = None
    if meeting is not None:
        fore,back = [meeting],[]
        while fore[-1] != roots[0]:
            fore.append(int(parent[0][fore[-1]]))
            if len(fore)>count:
                raise AssertionError('Forward parent cycle')
        node = meeting
        while node != roots[1]:
            node = int(parent[1][node])
            back.append(node)
            if len(back)>count:
                raise AssertionError('Backward parent cycle')
        ids = list(reversed(fore))+back
        path = grid.coordinates[ids]
        cost = float(sum(next(w for v,w in grid.potential[u] if v == target)
                         for u,target in zip(ids,ids[1:])))
        if not math.isclose(cost,upper,abs_tol=1e-8):
            raise AssertionError(('Path cost disagrees with incumbent',cost,upper))
    else:
        cost = None
    metrics['unique_positions_expanded'] = len(expanded[0] | expanded[1])
    metrics['expansions_after_first_solution'] = (metrics['expansions']-metrics['first_solution_expansion']
                                                if metrics['first_solution_expansion'] is not None else None)
    metrics['unique_directional_states_expanded'] = len(expanded[0])+len(expanded[1])
    metrics['search_ms'] = (time.perf_counter()-begun)*1000
    return {'cost':cost,'path':path,'metrics':metrics,'trace':expansion_trace,'check_trace':check_trace,'update_trace':update_trace,'schedule_trace':schedule_trace}
