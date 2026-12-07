# Baseline role and heading-aware repository review

26 September 2026. Source inspection only for the additional heading-related modules; no Dubins, Reeds-Shepp, or oriented-box demonstration was run or validated in this review.

## What the current result supports

The circle-model implementation is a working, reproducible reference implementation. It may serve as a baseline once its comparison role is defined. A baseline is a fixed method used for comparison; it does not have to be new or state of the art. Testing one map does not prevent a method from being designated a baseline, but limits the conclusions that can be drawn from its results.

For an article evaluating the effect of smoothing, the size-aware bidirectional A* route without smoothing is a natural baseline, and the same route followed by validated B-spline smoothing is the evaluated pipeline. Both must use the same robot, clearance, maps, start/goal conditions, and validation assumptions. The earlier point-robot result uses different constraints and is not a fair direct comparator for safe finite-size planning.

For a later study comparing circle and rectangle planning models, the existing full circle pipeline can instead be the baseline. Such a comparison should distinguish a change in robot representation from a change in search algorithm or turning constraints.

The existing run establishes feasibility of the pipeline on the original map. It does not establish general superiority, speed gains, completeness, global optimality, or vehicle driveability. A compact fixed set of maps and cases should include an open layout, tight corners or passages, and an impossible-clearance case. Compare path length, validated clearance, success/fallback outcomes, computation time excluding visualization, and a defined measure of turning behavior. Repeat timings; repeating an identical deterministic search is not a set of independent navigation scenarios.

## What is present in the local repository

Root: `vendor/PathPlanning`

| Source | Relevant behavior | What it does not provide |
|---|---|---|
| `Sampling_based_Planning\rrt_2D\dubins_rrt_star.py`, `Node` at line 24, `Steer` at line 209 | Stores x, y, yaw; constructs Dubins connections with heading | A rectangle-aware collision check |
| Same file, `is_collision` at line 243 | Tests sampled path-center distances against circular obstacles plus `delta` | Rectangle dimensions, heading-dependent clearance, or continuous swept-body checking |
| Same file, line 40 | Stores `vehicle_radius` as `self.vr` | The stored value is not used elsewhere in this file; the collision test uses `self.delta` instead |
| `Sampling_based_Planning\rrt_2D\utils.py`, line 22 | Sets that `delta` to 0.5 | An implementation of our 5 m by 2.5 m body and 1.25 m clearance |
| `CurvesGenerator\dubins_path.py` | Connects positions and headings using forward-motion path primitives with a curvature parameter | Obstacle-aware rectangular-robot planning |
| `CurvesGenerator\reeds_shepp.py`, lines 15–60 | Generates paths with positions, headings, and forward/backward directions | An integrated obstacle-aware rectangular-body planner |
| `CurvesGenerator\draw.py`, `Car` at line 35 | Draws a rotated rectangle using width and length | Collision or minimum-distance checks; its reference point is offset from the body's center |
| `Search_based_Planning\Search_3D\utils3D.py`, `OBBOBB` at line 137 | Contains a helper intended to test overlap of two oriented 3D boxes | A tested 2D rectangle planner, a clearance-distance calculation, or motion validation; no call sites were found in the Python source scan |
| `Search_based_Planning\Search_3D\Astar3D.py` | Searches three spatial coordinates x, y, z | A planar position-plus-heading search; its third coordinate is height, not heading |
| `README.md`, line 130 | Cites a Hybrid A* paper | No corresponding Hybrid A* implementation was found in the local Python files |

These observations establish that useful ingredients exist, not that they are ready-to-use validated components. In particular, merely tracking a heading or displaying a car outline does not establish rectangular-body clearance.

## Implications for a rectangle extension

The current circle encloses the entire centered rectangle at every heading, so its validated clearance already bounds the rectangle's clearance conservatively. Rectangle-specific checking is not required to make that geometric argument valid. Its potential benefit is reduced conservatism: the rectangle may fit through some passages that the enclosing circle excludes.

There are two distinct tasks:

1. Evaluate an existing curve with a rectangle placed at each position and an explicitly chosen heading rule. For example, the heading may follow the curve's direction. This measures a fixed path; it does not make the search heading-aware or find newly available passages.
2. Search over position and heading together, commonly written `(x, y, theta)`. Here theta is the angle the robot faces. This requires checking the body and required clearance through each movement and rotation, including between checked poses. If the robot is intended to move like a car, turning limits and whether reversing is allowed must also be defined.

A rectangular overlap test alone is insufficient for a 1.25 m minimum-distance requirement. Motion checks must also prevent collisions or clearance violations between checked configurations. The chosen robot reference point must remain consistent with the existing center-based circle model.

For the present article schedule, the bounded next step is to retain the circle implementation as a reference version, define the main comparison, and run a small fixed experiment set. Rectangle validation can be a subsequent diagnostic; a full heading-aware planning extension is a separate scope decision.
