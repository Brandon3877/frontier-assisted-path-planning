"""Run the circle-model implementation on the upstream example map."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import platform
import time

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
from matplotlib.patches import Circle, Rectangle
import numpy as np
import scipy

from circle_planner import (DEFAULT_REPOSITORY, RobotConfig, load_reference,
                            make_planner, make_approximation, choose_validated_path)


def distances(points, geometry):
    chunks = []
    for p in np.array_split(points, max(1, len(points)//500)):
        delta = np.maximum(np.maximum(geometry.low[None, :, :] - p[:, None, :],
                                      p[:, None, :] - geometry.high[None, :, :]), 0)
        chunks.append(np.linalg.norm(delta, axis=2).min(axis=1))
    return np.concatenate(chunks)


def path_length(points):
    return float(np.linalg.norm(np.diff(points, axis=0), axis=1).sum())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', type=Path, default=DEFAULT_REPOSITORY)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--config', type=Path)
    args = parser.parse_args()
    config = RobotConfig(**json.loads(args.config.read_text()) if args.config else {})
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    source_hashes = {str(p.relative_to(args.repo)): hashlib.sha256(p.read_bytes()).hexdigest()
                     for p in args.repo.rglob('*.py')}
    started = time.perf_counter()
    planner = make_planner(args.repo, config)
    initialized = time.perf_counter()
    grid, forward, backward = planner.searching()
    searched = time.perf_counter()
    grid = np.asarray(grid, dtype=float)
    samples = spans = spline = None
    if len(grid) >= 4:
        samples, spans, spline = make_approximation(grid, args.repo)
    final_path, status, grid_min, check = choose_validated_path(grid, planner.geometry,
                                                              planner.threshold, samples, spans)
    validated = time.perf_counter()
    scale = config.metres_per_grid_unit
    sampled_centre_distance = distances(final_path, planner.geometry) * scale
    certified_centre = (check['centre_clearance_lower_bound_grid'] if check['accepted'] else grid_min) * scale
    Base, _, _ = load_reference(args.repo)
    original_path = np.asarray(Base((5, 5), (45, 25), 'euclidean').searching()[0], dtype=float)
    original_min = min(planner.geometry.segment_distance(a, b) for a, b in zip(original_path, original_path[1:])) * scale
    result = {
        'scope': 'Initial enclosing-circle implementation; one stock map, not a baseline benchmark',
        'config': asdict(config), 'enclosing_circle_radius_m': config.body_radius_m,
        'required_centre_to_obstacle_surface_m': config.required_centre_clearance_m,
        'status': status, 'grid_length_m': path_length(grid) * scale,
        'grid_minimum_centre_clearance_m': grid_min * scale,
        'grid_body_clearance_lower_bound_m': grid_min * scale - config.body_radius_m,
        'final_length_m_approximate_for_spline': path_length(final_path) * scale,
        'continuous_centre_clearance_lower_bound_m': certified_centre,
        'continuous_body_clearance_lower_bound_m': certified_centre - config.body_radius_m,
        'minimum_sampled_centre_clearance_m': float(sampled_centre_distance.min()),
        'minimum_sampled_body_clearance_bound_m': float(sampled_centre_distance.min() - config.body_radius_m),
        'smoothing_check': check,
        'original_point_robot_path_minimum_centre_clearance_m': original_min,
        'original_point_robot_path_satisfies_new_model': original_min >= config.required_centre_clearance_m,
        'grid_points': len(grid), 'distinct_visited_positions': len(set(forward) | set(backward)),
        'timings_seconds_single_run_not_comparative': {
            'map_inflation_and_initialization': initialized-started,
            'search_with_segment_checks': searched-initialized,
            'smoothing_and_continuous_validation': validated-searched},
        'validation_model': 'Solid unit obstacle squares; disk enclosing rectangle plus 1.25 m clearance. '
                            'Continuous cubic pieces bounded with subdivided Bezier control-point boxes. '
                            'Numerical guard is applied before acceptance. Uncertified smoothing is rejected.',
        'limitations': ['No steering or minimum turning-radius constraint', 'No dynamics, tracking or localization uncertainty',
                       'Upstream first-meeting search termination retained; no general shortest-path claim',
                       'Conservative circle and grid corner rule can exclude feasible rectangular-robot paths',
                       'Floating-point geometric bounds, not formally verified arithmetic or real-world safety certification'],
        'environment': {'python': platform.python_version(), 'numpy': np.__version__,
                        'scipy': scipy.__version__, 'matplotlib': matplotlib.__version__},
        'repository': str(args.repo), 'upstream_python_sha256': source_hashes,
        'upstream_python_unchanged': all(hashlib.sha256((args.repo/p).read_bytes()).hexdigest() == h for p,h in source_hashes.items()),
    }
    assert result['upstream_python_unchanged']
    assert result['continuous_body_clearance_lower_bound_m'] >= config.clearance_m
    (out / 'results.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    (out / 'robot_config.json').write_text(json.dumps(asdict(config), indent=2), encoding='utf-8')
    (out / 'paths.json').write_text(json.dumps({'coordinates': 'grid units; multiply by metres_per_grid_unit',
        'grid_path': grid.tolist(), 'final_display_samples': final_path.tolist(),
        'accepted_bspline': {'degree': int(spline.k), 'knots': spline.t.tolist(), 'coefficients': spline.c.tolist()}
        if status == 'validated_b_spline' else None}, indent=2), encoding='utf-8')

    plt.rcParams.update({'font.size': 10, 'font.family': 'DejaVu Sans'})
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.8), layout='constrained')
    xx, yy = np.meshgrid(np.linspace(0, 50, 401), np.linspace(0, 30, 241))
    field = distances(np.column_stack([xx.ravel(), yy.ravel()]), planner.geometry).reshape(xx.shape) * scale
    for ax in axes:
        ax.contourf(xx*scale, yy*scale, field, levels=[-1, config.required_centre_clearance_m], colors=['#f5dfbc'], zorder=0)
        ax.contour(xx*scale, yy*scale, field, levels=[config.required_centre_clearance_m], colors=['#cf9d5c'], linewidths=.65)
        patches = [Rectangle(((x-.5)*scale, (y-.5)*scale), scale, scale) for x,y in planner.original_obstacles]
        ax.add_collection(PatchCollection(patches, facecolor='#303944', edgecolor='none', zorder=1))
        ax.scatter(5*scale, 5*scale, c='#00896e', s=65, zorder=8, label='Start')
        ax.scatter(45*scale, 25*scale, c='#bd334b', marker='*', s=90, zorder=8, label='Goal')
        ax.set(xlim=(-1*scale,51*scale), ylim=(-1*scale,31*scale), aspect='equal', xlabel='x (m)', ylabel='y (m)')
        ax.set_facecolor('#f8fafc')
        ax.spines[['top','right']].set_visible(False)
    axes[0].plot(original_path[:,0]*scale, original_path[:,1]*scale, '--', c='#8a929a', lw=1.7, label='Previous point-robot route')
    axes[0].plot(grid[:,0]*scale, grid[:,1]*scale, c='#1769aa', lw=2.3, label='New grid route')
    axes[0].set_title('Replanning for the robot body and clearance', fontweight='bold')
    axes[0].legend(loc='upper left', fontsize=8, framealpha=.95)
    axes[1].plot(grid[:,0]*scale, grid[:,1]*scale, '--', c='#8a929a', lw=1, label='Grid route')
    axes[1].plot(final_path[:,0]*scale, final_path[:,1]*scale, c='#00896e', lw=2.5, label='Accepted B-spline' if check['accepted'] else 'Validated grid fallback')
    for j, fraction in enumerate([.16, .48, .80]):
        index = int((len(final_path)-1)*fraction)
        p = final_path[index]*scale
        axes[1].add_patch(Circle(p, config.body_radius_m, facecolor='#56b9b0', edgecolor='#007d74', alpha=.25,
                                label='Circle enclosing the robot' if j == 0 else None, zorder=3))
        axes[1].add_patch(Circle(p, config.required_centre_clearance_m, fill=False, edgecolor='#007d74', ls=':', lw=1.3,
                                label='Circle + clearance' if j == 0 else None, zorder=4))
    axes[1].set_title('Smoothed path checked continuously' if check['accepted'] else 'Smoothing rejected; grid route retained', fontweight='bold')
    axes[1].legend(loc='upper left', fontsize=8, framealpha=.95)
    fig.suptitle('5 m × 2.5 m robot | 1.25 m clearance | 1 grid unit = 1 m', fontsize=16, fontweight='bold')
    fig.supxlabel('Dark: obstacles    Beige: excluded robot-centre positions    Circle radius: 2.795 m    Required centre clearance: 4.045 m', fontsize=10)
    fig.savefig(out / 'circle_planner_result.png', dpi=170)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(11,4.5), layout='constrained')
    travelled = np.r_[0, np.cumsum(np.linalg.norm(np.diff(final_path,axis=0),axis=1))]*scale
    ax.plot(travelled, sampled_centre_distance - config.body_radius_m, c='#00896e', lw=1.8, label='Sampled clearance of enclosing circle')
    ax.axhline(config.clearance_m, color='#bd334b', ls='--', label='Required clearance: 1.25 m')
    bound = result['continuous_body_clearance_lower_bound_m']
    ax.axhline(bound, color='#1769aa', ls=':', label=f'Conservative continuous lower bound: {bound:.3f} m')
    ax.set(xlabel='Distance along displayed path (m)', ylabel='Clearance to obstacle surface (m)',
           title='Clearance for the enclosing circle; the rectangle fits inside it')
    ax.legend(loc='best', fontsize=9)
    ax.grid(alpha=.2)
    fig.savefig(out / 'clearance_profile.png', dpi=160)
    plt.close(fig)
    print(json.dumps({k:v for k,v in result.items() if k not in ('upstream_python_sha256','limitations','environment','validation_model')},indent=2))


if __name__ == '__main__':
    main()
