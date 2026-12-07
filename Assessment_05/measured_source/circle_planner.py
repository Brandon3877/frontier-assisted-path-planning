"""Size-aware adapter for zhm-real/PathPlanning; upstream files stay unchanged.

The rectangle is enclosed in a disk for geometric collision checks. This is
not a steering, dynamics, tracking, or localization-uncertainty model.
"""
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path
import math
import sys

import numpy as np
from scipy.interpolate import BSpline, splrep

DEFAULT_REPOSITORY = Path(__file__).resolve().parents[2] / 'vendor/PathPlanning'


@dataclass(frozen=True)
class RobotConfig:
    length_m: float = 5.0
    width_m: float = 2.5
    clearance_m: float = 1.25
    metres_per_grid_unit: float = 1.0
    numeric_guard_m: float = 1e-7

    def __post_init__(self):
        values = asdict(self)
        if not all(math.isfinite(v) for v in values.values()):
            raise ValueError('All robot parameters must be finite.')
        if min(self.length_m, self.width_m, self.metres_per_grid_unit) <= 0:
            raise ValueError('Robot dimensions and grid scale must be positive.')
        if self.clearance_m < 0 or self.numeric_guard_m <= 0:
            raise ValueError('Clearance must be nonnegative and numerical guard positive.')

    @property
    def body_radius_m(self):
        return math.hypot(self.length_m, self.width_m) / 2

    @property
    def required_centre_clearance_m(self):
        return self.body_radius_m + self.clearance_m


class NoPathError(RuntimeError):
    pass


class Geometry:
    """Distances to solid occupied squares, expressed in grid coordinates."""
    def __init__(self, obstacles):
        self.centres = np.asarray(sorted(obstacles), dtype=float).reshape(-1, 2)
        if not len(self.centres):
            raise ValueError('Provide obstacle cells, including the map boundary.')
        self.low, self.high = self.centres - .5, self.centres + .5
        self.corners = np.stack([self.low, self.high,
                                 np.column_stack([self.low[:, 0], self.high[:, 1]]),
                                 np.column_stack([self.high[:, 0], self.low[:, 1]])], axis=1)

    def point_distance(self, p):
        p = np.asarray(p, dtype=float)
        delta = np.maximum(np.maximum(self.low - p, p - self.high), 0)
        return float(np.linalg.norm(delta, axis=-1).min())

    def box_distance(self, low, high):
        """Lower bound for a curve contained in an axis-aligned bounding box."""
        delta = np.maximum(np.maximum(self.low - high, low - self.high), 0)
        return float(np.linalg.norm(delta, axis=-1).min())

    def segment_distance(self, a, b):
        """Minimum segment-to-square distance using intersections and features."""
        a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
        d = b - a
        d2 = float(d @ d)
        if d2 == 0:
            return self.point_distance(a)
        enter, leave = np.zeros(len(self.low)), np.ones(len(self.low))
        possible = np.ones(len(self.low), dtype=bool)
        for axis in range(2):
            if abs(d[axis]) < 1e-15:
                possible &= (a[axis] >= self.low[:, axis]) & (a[axis] <= self.high[:, axis])
            else:
                t0, t1 = (self.low[:, axis] - a[axis]) / d[axis], (self.high[:, axis] - a[axis]) / d[axis]
                enter, leave = np.maximum(enter, np.minimum(t0, t1)), np.minimum(leave, np.maximum(t0, t1))
        if np.any(possible & (enter <= leave)):
            return 0.0
        t = np.clip(np.sum((self.corners - a) * d, axis=-1) / d2, 0, 1)
        corner_dist = np.linalg.norm(self.corners - (a + t[..., None] * d), axis=-1).min()
        return min(self.point_distance(a), self.point_distance(b), float(corner_dist))


def split_bezier(control):
    """de Casteljau subdivision at the halfway parameter; no curve approximation."""
    q = (control[:-1] + control[1:]) / 2
    r = (q[:-1] + q[1:]) / 2
    midpoint = (r[0] + r[1]) / 2
    return np.array([control[0], q[0], r[0], midpoint]), np.array([midpoint, r[1], q[2], control[3]])


def certify_bezier_spans(spans, geometry, threshold, max_depth=24):
    """Conservative continuous-curve clearance check under the nominal geometry.

    A Bezier curve lies in the convex hull of its control points and hence in
    their bounding box. Accept a piece only if that entire box clears every
    obstacle by threshold. Otherwise split and repeat. A violating evaluated
    curve point rejects it; unresolved pieces at the depth limit also reject.
    This is a floating-point bound with a caller-supplied numerical guard,
    not a machine-verified or physical-world safety certificate.
    """
    stack = [(np.asarray(control, dtype=float), 0) for control in spans]
    if not stack:
        return {'accepted': False, 'reason': 'no_curve_spans'}
    accepted_lower_bounds, visited = [], 0
    deepest = 0
    while stack:
        control, depth = stack.pop()
        visited += 1
        deepest = max(deepest, depth)
        if control.shape != (4, 2) or not np.all(np.isfinite(control)):
            return {'accepted': False, 'reason': 'invalid_control_points'}
        lower = geometry.box_distance(control.min(axis=0), control.max(axis=0))
        if lower >= threshold:
            accepted_lower_bounds.append(lower)
            continue
        left, right = split_bezier(control)
        for p in (control[0], left[-1], control[-1]):
            distance = geometry.point_distance(p)
            if distance < threshold:
                return {'accepted': False, 'reason': 'clearance_violation',
                        'witness_point_grid': p.tolist(), 'witness_centre_clearance_grid': distance,
                        'boxes_checked': visited}
        if depth >= max_depth:
            return {'accepted': False, 'reason': 'clearance_not_certified_at_subdivision_limit',
                    'boxes_checked': visited}
        stack.extend([(left, depth + 1), (right, depth + 1)])
    return {'accepted': True, 'reason': 'all_curve_pieces_bounded_clear',
            'centre_clearance_lower_bound_grid': min(accepted_lower_bounds),
            'boxes_checked': visited, 'maximum_subdivision_depth': deepest}


def load_reference(repository):
    repository = Path(repository).resolve()
    sys.path[:0] = [str(repository / 'Search_based_Planning'), str(repository / 'CurvesGenerator')]
    from Search_2D.Bidirectional_a_star import BidirectionalAStar
    from Search_2D.env import Env
    import bspline_curve
    # Prevent silently using a different repository already cached by Python.
    module = sys.modules[BidirectionalAStar.__module__]
    if repository not in Path(module.__file__).resolve().parents:
        raise RuntimeError('A different PathPlanning checkout is already imported.')
    return BidirectionalAStar, Env, bspline_curve


def make_planner(repository=DEFAULT_REPOSITORY, config=RobotConfig(), start=(5, 5), goal=(45, 25), obstacle_override=None):
    Base, _, _ = load_reference(repository)

    class CircleBidirectionalAStar(Base):
        def __init__(self):
            super().__init__(tuple(start), tuple(goal), 'euclidean')
            self.original_obstacles = set(self.obs if obstacle_override is None else obstacle_override)
            self.geometry = Geometry(self.original_obstacles)
            self.threshold = (config.required_centre_clearance_m + config.numeric_guard_m) / config.metres_per_grid_unit
            # Grid positions whose centres lie inside the enlarged obstacles.
            self.obs = {(x, y) for x in range(self.Env.x_range) for y in range(self.Env.y_range)
                        if self.geometry.point_distance((x, y)) < self.threshold}
            for label, p in [('start', self.s_start), ('goal', self.s_goal)]:
                if len(p) != 2 or not all(isinstance(v, (int, np.integer)) for v in p):
                    raise ValueError(f'{label} must be an integer grid coordinate.')
                if not (0 <= p[0] < self.Env.x_range and 0 <= p[1] < self.Env.y_range) or p in self.obs:
                    raise NoPathError(f'{label} does not have the required robot clearance.')

        def get_neighbor(self, p):
            return [q for q in super().get_neighbor(p)
                    if 0 <= q[0] < self.Env.x_range and 0 <= q[1] < self.Env.y_range]

        @lru_cache(maxsize=None)
        def is_collision(self, a, b):
            # Preserve upstream's conservative diagonal corner rule as well.
            return super().is_collision(a, b) or self.geometry.segment_distance(a, b) < self.threshold

        def extract_path(self, meet):
            # Upstream's unsuccessful-search extraction assumes a meeting exists.
            if meet not in self.PARENT_fore or meet not in self.PARENT_back:
                raise NoPathError('No connected route with the required clearance.')
            fore, back = [meet], []
            while fore[-1] != self.s_start:
                fore.append(self.PARENT_fore[fore[-1]])
            p = meet
            while p != self.s_goal:
                p = self.PARENT_back[p]
                back.append(p)
            return list(reversed(fore)) + back

        def searching(self):
            if self.s_start == self.s_goal:
                return [self.s_start], [], []
            return super().searching()

    return CircleBidirectionalAStar()


def make_approximation(path, repository=DEFAULT_REPOSITORY, count=10001):
    """Call the upstream smoother and expose an equivalent analytic spline.

    The coefficient construction mirrors bspline_curve.py so the validator
    checks the same curve, not just line segments between returned samples.
    """
    _, _, smoother = load_reference(repository)
    path = np.asarray(path, dtype=float)
    x, y = path[:, 0].tolist(), path[:, 1].tolist()
    rx, ry = smoother.approximate_b_spline_path(x, y, count, degree=3)
    knots, _, degree = splrep(range(len(x)), x, k=3)
    coefficients = np.column_stack([x + [0.] * 4, y + [0.] * 4])
    spline = BSpline(knots, coefficients, degree, extrapolate=False)
    times = np.linspace(0, len(path) - 1, count)
    samples = np.column_stack([rx, ry])
    if not np.allclose(spline(times), samples, rtol=0, atol=1e-10):
        raise RuntimeError('Analytic spline differs from upstream smoothing output.')
    if not (np.allclose(samples[0], path[0], rtol=0, atol=1e-10) and
            np.allclose(samples[-1], path[-1], rtol=0, atol=1e-10)):
        raise RuntimeError('Smoothing changed an endpoint.')
    derivative = spline.derivative()
    distinct = np.unique(knots[(knots >= 0) & (knots <= len(path) - 1)])
    spans = []
    for a, b in zip(distinct, distinct[1:]):
        p0, p3 = spline(a), spline(b)
        spans.append(np.array([p0, p0 + (b-a) * derivative(a) / 3,
                               p3 - (b-a) * derivative(b) / 3, p3]))
    return samples, spans, spline


def choose_validated_path(grid_path, geometry, threshold, candidate_samples=None, candidate_spans=None):
    grid_path = np.asarray(grid_path, dtype=float)
    if not len(grid_path) or not np.all(np.isfinite(grid_path)):
        raise ValueError('Invalid grid path.')
    grid_min = min((geometry.segment_distance(a, b) for a, b in zip(grid_path, grid_path[1:])),
                   default=geometry.point_distance(grid_path[0]))
    if grid_min < threshold:
        raise NoPathError('Grid route failed continuous segment clearance validation.')
    check = {'accepted': False, 'reason': 'no_smoothing_candidate'}
    if candidate_samples is not None and candidate_spans is not None:
        samples = np.asarray(candidate_samples)
        if not np.all(np.isfinite(samples)) or not (np.allclose(samples[0], grid_path[0], atol=1e-10, rtol=0) and
                np.allclose(samples[-1], grid_path[-1], atol=1e-10, rtol=0)):
            check = {'accepted': False, 'reason': 'invalid_candidate_endpoints_or_values'}
        else:
            check = certify_bezier_spans(candidate_spans, geometry, threshold)
        if check['accepted']:
            return samples, 'validated_b_spline', grid_min, check
    return grid_path.copy(), 'validated_grid_fallback', grid_min, check
