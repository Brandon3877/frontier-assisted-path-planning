"""Small, reproducible assessment of unmodified PathPlanning examples.

This is an assessment of one stock map, not a benchmark or a safety certificate.
Run with --repo PATH --out PATH. No source modifications or package installs.
"""
import argparse
import hashlib
import heapq
import json
import math
import platform
import statistics
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
from matplotlib.patches import Rectangle
from matplotlib.animation import FuncAnimation, PillowWriter
import numpy as np
import scipy

parser = argparse.ArgumentParser()
parser.add_argument('--repo', type=Path, required=True)
parser.add_argument('--out', type=Path, required=True)
args = parser.parse_args()
repo, out = args.repo.resolve(), args.out.resolve()
out.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [str(repo / 'Search_based_Planning'), str(repo / 'CurvesGenerator')]
from Search_2D.Astar import AStar
from Search_2D.Bidirectional_a_star import BidirectionalAStar
from Search_2D.env import Env
import bspline_curve

start, goal = (5, 5), (45, 25)
environment = Env()
obstacles = environment.obs
obstacle_array = np.array(sorted(obstacles), dtype=float)
source_hashes = {str(p.relative_to(repo)): hashlib.sha256(p.read_bytes()).hexdigest()
                 for p in sorted(repo.rglob('*.py'))}

def length(points):
    return float(np.linalg.norm(np.diff(points, axis=0), axis=1).sum())

def grid_path_check(points):
    """Independent validation of bounds, endpoints, and the grid's corner rule."""
    errors = []
    if tuple(points[0]) != start or tuple(points[-1]) != goal:
        errors.append('wrong endpoints')
    for index, (a, b) in enumerate(zip(points, points[1:])):
        a, b = tuple(a), tuple(b)
        dx, dy = b[0] - a[0], b[1] - a[1]
        if max(abs(dx), abs(dy)) != 1:
            errors.append(f'nonadjacent step {index}')
        if a in obstacles or b in obstacles:
            errors.append(f'occupied cell at step {index}')
        if dx and dy and ((a[0], b[1]) in obstacles or (b[0], a[1]) in obstacles):
            errors.append(f'blocked corner at step {index}')
        if not (0 <= b[0] < environment.x_range and 0 <= b[1] < environment.y_range):
            errors.append(f'out of bounds at step {index}')
    return {'valid': not errors, 'errors': errors}

def shortest_grid_distance():
    """Independent Dijkstra calculation, used only to check stock-map path cost."""
    distances, queue = {start: 0.0}, [(0.0, start)]
    while queue:
        cost, a = heapq.heappop(queue)
        if cost > distances[a]:
            continue
        if a == goal:
            return cost
        for dx, dy in environment.motions:
            b = a[0] + dx, a[1] + dy
            if not (0 <= b[0] < environment.x_range and 0 <= b[1] < environment.y_range):
                continue
            if b in obstacles or (dx and dy and ((a[0], b[1]) in obstacles or (b[0], a[1]) in obstacles)):
                continue
            new_cost = cost + math.hypot(dx, dy)
            if new_cost < distances.get(b, math.inf):
                distances[b] = new_cost
                heapq.heappush(queue, (new_cost, b))
    return None

def point_clearance(points):
    """Distance from sampled centerline points to closed unit obstacle squares.

    Assumption for this assessment: occupied cell (i,j) fills a square centered
    on (i,j), of side 1. Zero robot radius. A positive sampled minimum is NOT
    a certified lower bound for the continuous curve.
    """
    distances = []
    for chunk in np.array_split(np.asarray(points), max(1, len(points) // 500)):
        gap = np.maximum(np.abs(chunk[:, None, :] - obstacle_array[None, :, :]) - 0.5, 0)
        distances.extend(np.linalg.norm(gap, axis=2).min(axis=1).tolist())
    return np.array(distances)

def segment_hits(points):
    """Slab intersection test of each finite polyline segment with all squares."""
    hits = []
    low, high = obstacle_array - 0.5, obstacle_array + 0.5
    for i, (a, b) in enumerate(zip(points, points[1:])):
        delta = b - a
        enter, leave = np.zeros(len(low)), np.ones(len(low))
        possible = np.ones(len(low), dtype=bool)
        for axis in range(2):
            if abs(delta[axis]) < 1e-14:
                possible &= (a[axis] >= low[:, axis]) & (a[axis] <= high[:, axis])
            else:
                t0 = (low[:, axis] - a[axis]) / delta[axis]
                t1 = (high[:, axis] - a[axis]) / delta[axis]
                enter = np.maximum(enter, np.minimum(t0, t1))
                leave = np.minimum(leave, np.maximum(t0, t1))
        if np.any(possible & (enter <= leave)):
            hits.append(i)
    return hits

records, paths, visits = {}, {}, {}
optimal_cost = shortest_grid_distance()
for name, cls in [('A*', AStar), ('Bidirectional A*', BidirectionalAStar)]:
    # Warm up once. Measure searching() only, excluding initialization and plots.
    cls(start, goal, 'euclidean').searching()
    timings = []
    for repeat in range(20):
        planner = cls(start, goal, 'euclidean')
        before = time.perf_counter()
        result = planner.searching()
        timings.append((time.perf_counter() - before) * 1000)
    raw = np.array(result[0], dtype=float)
    normalized = raw[::-1].copy() if tuple(raw[0]) == goal else raw
    paths[name], visits[name] = normalized, result[1:]
    flat_visits = [tuple(p) for group in result[1:] for p in group]
    records[name] = {
        'path_points': len(normalized), 'path_length_grid_units': length(normalized),
        'original_return_order': 'goal-to-start' if tuple(raw[0]) == goal else 'start-to-goal',
        'grid_validity': grid_path_check(normalized),
        'closed_list_entries': len(flat_visits), 'unique_visited_positions': len(set(flat_visits)),
        'median_search_ms': statistics.median(timings), 'search_ms_all_20_runs': timings,
        'matches_independent_shortest_grid_cost': math.isclose(length(normalized), optimal_cost, abs_tol=1e-9),
        'polyline_obstacle_intersections': len(segment_hits(normalized)),
        'path_start_to_goal': normalized.tolist(),
    }

bi_path = paths['Bidirectional A*']
smoothed, smooth_records, clearances = {}, {}, {}
for label, function in [('Approximating B-spline', bspline_curve.approximate_b_spline_path),
                        ('Interpolating B-spline', bspline_curve.interpolate_b_spline_path)]:
    # Lists are intentional: upstream approximation uses list concatenation.
    x, y = function(bi_path[:, 0].tolist(), bi_path[:, 1].tolist(), 10001, degree=3)
    points = np.column_stack([x, y])
    distances = point_clearance(points)
    intersections = segment_hits(points)
    smoothed[label], clearances[label] = points, distances
    smooth_records[label] = {
        'sample_count': len(points), 'degree': 3,
        'approximate_length_grid_units': length(points),
        'start_error_grid_units': float(np.linalg.norm(points[0] - start)),
        'goal_error_grid_units': float(np.linalg.norm(points[-1] - goal)),
        'minimum_sampled_clearance_grid_units': float(distances.min()),
        'samples_inside_or_on_obstacle_squares': int(np.sum(distances <= 1e-12)),
        'sampled_polyline_intersecting_segments': len(intersections),
        'first_intersection_point': points[intersections[0]].tolist() if intersections else None,
    }
    slug = 'approximating' if label.startswith('Approximating') else 'interpolating'
    np.save(out / f'{slug}_spline_samples.npy', points)

def draw_map(ax):
    patches = [Rectangle((x - 0.5, y - 0.5), 1, 1) for x, y in obstacles]
    ax.add_collection(PatchCollection(patches, facecolor='#303944', edgecolor='none', zorder=1))
    ax.scatter(*start, s=55, color='#009b77', marker='o', zorder=8, label='Start')
    ax.scatter(*goal, s=70, color='#d1495b', marker='*', zorder=8, label='Goal')
    ax.set(xlim=(-1, 51), ylim=(-1, 31), aspect='equal', xlabel='x (grid units)', ylabel='y (grid units)')
    ax.set_facecolor('#f7f9fb')
    ax.spines[['top', 'right']].set_visible(False)

plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10})
fig, axes = plt.subplots(1, 3, figsize=(17, 5.6), layout='constrained')
for ax, name in zip(axes[:2], paths):
    draw_map(ax)
    for j, group in enumerate(visits[name]):
        points = np.array(group)
        ax.scatter(points[:, 0], points[:, 1], s=9, alpha=.45,
                   c=['#69859a', '#dfaa49'][j], label=['Forward search', 'Backward search'][j])
    p = paths[name]
    ax.plot(p[:, 0], p[:, 1], color='#1769aa', lw=2.4, label='Returned path', zorder=5)
    item = records[name]
    ax.set_title(f'{name}\nLength {item["path_length_grid_units"]:.2f} | {item["unique_visited_positions"]} visited positions', fontweight='bold')
    ax.legend(loc='upper left', fontsize=8, framealpha=.95)
draw_map(axes[2])
axes[2].plot(bi_path[:, 0], bi_path[:, 1], color='#85919c', lw=1.5, ls='--', label='Grid path')
for (name, points), color in zip(smoothed.items(), ['#e1812c', '#7752ae']):
    axes[2].plot(points[:, 0], points[:, 1], lw=1.8, color=color, label=name.replace(' B-spline', ' spline'))
    bad = clearances[name] <= 1e-12
    if np.any(bad):
        axes[2].scatter(points[bad, 0][::8], points[bad, 1][::8], color='#cf3345', s=8, zorder=9)
axes[2].set_title('Smoothing the bidirectional path\nNo obstacle constraints in the smoother', fontweight='bold')
axes[2].legend(loc='upper left', fontsize=8, framealpha=.95)
fig.suptitle('Repository assessment | original 2D map | point robot', fontsize=16, fontweight='bold')
fig.savefig(out / 'assessment_overview.png', dpi=170)
plt.close(fig)

# Magnify the least-clear part of each smoothed path.
fig, axes = plt.subplots(1, 2, figsize=(12, 5), layout='constrained')
for ax, ((name, points), color) in zip(axes, zip(smoothed.items(), ['#e1812c', '#7752ae'])):
    draw_map(ax)
    closest = points[int(np.argmin(clearances[name]))]
    ax.plot(bi_path[:, 0], bi_path[:, 1], '.--', color='#678398', lw=1, label='Original grid path')
    ax.plot(points[:, 0], points[:, 1], color=color, lw=2, label='Smoothed curve')
    ax.scatter(*closest, facecolors='none', edgecolors='#cf3345', s=120, lw=2, zorder=10, label='Least-clear sampled point')
    ax.set(xlim=(closest[0]-3, closest[0]+3), ylim=(closest[1]-3, closest[1]+3))
    ax.set_title(f'{name}\nMinimum sampled clearance: {clearances[name].min():.4f} grid units')
    ax.legend(loc='best', fontsize=8)
fig.suptitle('Obstacle clearance detail | occupied cells shown as unit squares', fontsize=14, fontweight='bold')
fig.savefig(out / 'smoothing_clearance.png', dpi=160)
plt.close(fig)

# Playback of recorded searches; frame pacing is illustrative, not computation time.
fig, axes = plt.subplots(1, 2, figsize=(10, 4.3), layout='constrained')
artists = []
for ax, name in zip(axes, paths):
    draw_map(ax)
    ax.set_title(name)
    scatters = [ax.scatter([], [], s=10, alpha=.55, c=c) for c in ['#69859a', '#dfaa49'][:len(visits[name])]]
    line, = ax.plot([], [], color='#1769aa', lw=2.5)
    artists.append((name, scatters, line))
fig.suptitle('Recorded search progress | animation speed is not execution time', fontsize=11)
def animate(frame):
    fraction = min(frame / 40, 1)
    for name, scatters, line in artists:
        for scatter, group in zip(scatters, visits[name]):
            p = np.asarray(group[:int(len(group)*fraction)], dtype=float).reshape(-1, 2)
            scatter.set_offsets(p)
        p = paths[name] if frame >= 40 else np.empty((0, 2))
        line.set_data(p[:, 0], p[:, 1])
animation = FuncAnimation(fig, animate, frames=51, interval=120)
animation.save(out / 'search_playback.gif', writer=PillowWriter(fps=8), dpi=95)
plt.close(fig)

assert all(item['grid_validity']['valid'] for item in records.values())
assert all(item['polyline_obstacle_intersections'] == 0 for item in records.values())
assert all(math.isclose(item['start_error_grid_units'], 0, abs_tol=1e-9) and
           math.isclose(item['goal_error_grid_units'], 0, abs_tol=1e-9) for item in smooth_records.values())
unchanged = all(hashlib.sha256((repo / p).read_bytes()).hexdigest() == value for p, value in source_hashes.items())
assert unchanged
summary = {
    'scope': 'Initial assessment only; one stock map; not a baseline benchmark',
    'repository': str(repo), 'environment': {'python': platform.python_version(),
    'numpy': np.__version__, 'scipy': scipy.__version__, 'matplotlib': matplotlib.__version__},
    'start': start, 'goal': goal, 'map_size': [51, 31],
    'heuristic': 'Euclidean (straight-line distance)', 'robot_radius_grid_units': 0,
    'obstacle_geometry_for_smoothing_check': 'Closed unit squares centered on occupied grid coordinates',
    'independent_shortest_grid_cost': optimal_cost,
    'search': records, 'smoothing': smooth_records,
    'timing_method': '20 searching() calls with fresh planners after one warmup; initialization, validation, and plotting excluded',
    'limits': ['One stock map only', 'No physical robot dimensions or map scale',
               'Spline sampled at 10001 parameter values; absence of collision is not proof for the continuous curve',
               'Bidirectional first-meeting termination is not a general optimality certificate',
               'GUI interaction not tested; native demo final plots rendered without a window'],
    'source_sha256_before': source_hashes, 'source_files_unchanged': unchanged,
}
(out / 'assessment_results.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
print(json.dumps({'search': {k: {a: b for a, b in v.items() if a not in ('path_start_to_goal', 'search_ms_all_20_runs')} for k,v in records.items()},
                  'smoothing': smooth_records, 'source_files_unchanged': unchanged}, indent=2))
