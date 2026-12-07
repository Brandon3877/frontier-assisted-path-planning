# PathPlanning: first execution assessment

Date: 20 September 2026. Purpose: learn how the repository runs and assess components relevant to bidirectional A* plus B-spline smoothing. This is not the article's baseline experiment, a novel algorithm, or a completed safe planner.

## Outcome

The original A*, bidirectional A*, and B-spline demonstration entry points all executed successfully with the installed Python environment. No upstream Python source files were changed. A small external assessment script also connected the bidirectional path to both B-spline functions and recorded their behavior on the original map.

Repository inspected and executed:

`vendor/PathPlanning`

Upstream: https://github.com/zhm-real/PathPlanning

## Why these three examples

- **A***: a familiar reference for finding a route through a grid. Its heuristic is an estimate of the distance still to travel; we used Euclidean distance, meaning straight-line distance.
- **Bidirectional A***: the intended search component, with one search proceeding from the start and another from the goal.
- **B-splines**: the intended smoothing component. The approximation function can move away from intermediate input points; the interpolation function passes through them. These are separate choices, with different behavior.

RRT was left out of this assessment because it is not needed to understand the proposed search-and-smoothing workflow.

## How the repository is intended to run

Each chosen Python file is an independent demonstration. Its `main()` function selects example inputs, calls an algorithm, and plots the result. There is no shared experiment runner for these three examples.

The search map is defined in `Search_based_Planning\Search_2D\env.py`. It defines 51 by 31 grid positions, eight allowed directions of movement, and occupied positions representing obstacles. Start and goal are chosen in each demonstration's `main()` function. Both selected search demonstrations use (5, 5) and (45, 25).

The planner classes calculate paths. The separate `plotting.py` module displays obstacles, searched positions, and paths. The B-spline example instead begins with its own six example points and compares several curves. It does not call either search algorithm and contains no obstacle-aware smoothing rule.

To open the original interactive demonstrations in PowerShell, run each command separately and close its plot window before continuing:

```powershell
python -B 'vendor/PathPlanning\Search_based_Planning\Search_2D\Astar.py'
python -B 'vendor/PathPlanning\Search_based_Planning\Search_2D\Bidirectional_a_star.py'
python -B 'vendor/PathPlanning\CurvesGenerator\bspline_curve.py'
```

The assessment executed those same demonstration entry points using a display adapter: animation pauses were skipped and the final plots were saved as images. Algorithm code and example inputs were unchanged. Interactive GUI behavior itself was not tested. The `-B` option prevents Python from writing compiled cache files into the reference repository.

## Search results

| Measure | A* | Bidirectional A* |
|---|---:|---:|
| Valid grid route | Yes | Yes |
| Path length, grid units | 54.041631 | 54.041631 |
| Points in returned path | 48 | 48 |
| Distinct positions in recorded visited lists | 582 | 533 |
| Total recorded visited-list entries | 748 | 742 |
| Median search time, milliseconds | 4.501 | 4.690 |
| Matches independently calculated shortest grid distance | Yes | Yes |

Both paths connect the correct endpoints, use valid neighboring grid positions, avoid occupied cells, and respect the rule against passing diagonally through blocked corners. An independent Dijkstra calculation, which searches without a remaining-distance estimate, returned the same minimum grid distance.

The visited lists contain repeated positions; their total lengths should not be reported as counts of distinct explored cells. Bidirectional A* visited about 8.4% fewer distinct positions here, but its recorded median time was slightly higher. Neither result supports a general speed claim.

Timing consisted of 20 calls per algorithm using a fresh planner for each call, after one warmup. Only the search method was timed: initialization, plotting, validation, and smoothing were excluded. These are local assessment timings from a single deterministic map, not publication-ready performance comparisons. Individual times are preserved in `assessment_results.json`.

## Connecting search to smoothing

The diagnostic passed all 48 points from the bidirectional path, in start-to-goal order, directly into each original B-spline function with degree 3. Degree 3 means the curve is built from cubic polynomial pieces. No point removal, obstacle padding, or smoothing repair was added.

| Measure | Approximation | Interpolation |
|---|---:|---:|
| Approximate curve length, grid units | 52.909015 | 54.511614 |
| Correct start and goal | Yes | Yes |
| Minimum sampled obstacle clearance, grid units | 0.465297 | 0.476876 |
| Sample points inside or on obstacles | 0 | 0 |
| Intersecting segments of the sampled curve | 0 | 0 |

Approximation rounded corners and shortened the path by about 2.10%. Interpolation passed through the supplied points but introduced small bends between them; its path was about 0.87% longer. These length comparisons are observations on this map, not evidence of improved planning quality. The smooth curves also have more freedom than paths restricted to eight grid directions, so a curve shorter than the shortest grid path is not a contradiction.

### What the clearance check means

For this diagnostic, each occupied grid position was treated as a solid unit square centered on that position. This is an explicit geometric interpretation for checking smooth curves; the upstream planner itself uses occupied grid coordinates and a discrete corner rule.

We evaluated 10,001 points on each spline and checked every connecting line segment for intersection with the obstacle squares. The point samples are equally spaced in the curve parameter, not necessarily equally spaced in physical distance. This found no intersections. It does not prove that every point of the exact continuous curve is collision-free.

Clearance is the shortest gap from a checked path point to an obstacle surface. The minimum sampled gaps were about 0.47 grid units. No map-to-meter scale, robot width, localization uncertainty, or required safety margin has been specified. This assessment therefore concerns a point moving through the map and does not establish safe passage for a real robot.

## Design details to remember

1. **Path direction differs.** The A* method returns goal-to-start points; the bidirectional method returns start-to-goal points. The assessment normalizes the order before comparing paths.
2. **Plotting changes visited lists.** Some upstream plot functions remove start or goal entries from the supplied lists. Measurements should be recorded before plotting, or plotting should receive copies.
3. **Visited entries can repeat.** These implementations may process the same grid position more than once. Record distinct positions and total entries separately.
4. **Bidirectional stopping needs care.** The implementation stops when one search reaches a position already discovered by the other. It matched the shortest grid distance here, but that first-meeting rule alone does not justify a claim of shortest paths on every map. A later experiment should check this explicitly.
5. **Smoothing has no obstacle input.** Neither B-spline function can enforce clearance by itself. A safe planner needs a separate geometric check and a response when a smoothed path fails that check.
6. **Input types matter.** The approximation function expects Python lists in its coefficient construction; the adapter supplies lists accordingly.

## A bounded next step for the article

Use these components for a focused implementation study. Start by defining grid scale, robot size, and a required clearance. Obstacle inflation means enlarging obstacles by the robot radius plus a chosen margin, allowing the robot's center to be planned as a point. Validate the resulting smoothed curve and retain the valid unsmoothed route or reject the result if smoothing violates the defined constraint.

Compare the original route with the smoothed route on a small, fixed set of maps using clearly defined measurements: planning time, length, minimum clearance, and failure rate. Any claim of optimality or safety must match the actual stopping rule and validation method. This work can be described as implementation and evaluation of established methods; the present assessment does not establish a novel contribution.

## Reproduction and files

Environment used: Python 3.10.11, NumPy 2.2.6, SciPy 1.15.3, Matplotlib 3.10.8, Pillow 11.3.0. All were already installed. No packages were installed or upgraded.

- `native_astar.png`, `native_bidirectional.png`, `native_bspline.png`: final plots from the original demonstration entry points.
- `assessment_overview.png`: comparison on the original map.
- `smoothing_clearance.png`: magnified views near the least-clear sampled points.
- `search_playback.gif`: replay of recorded visited positions. Animation pacing is illustrative and does not represent computation speed; each search is normalized to finish at the same animation frame.
- `assessment_results.json`: measurements, timing samples, paths, environment, assumptions, and SHA-256 fingerprints of all 67 upstream Python files.
- `approximating_spline_samples.npy`, `interpolating_spline_samples.npy`: the sampled curves, in NumPy's array format.
- `assess.py`: external assessment script.
- `run_native_demo.py`: adapter for saving original demonstrations without opening windows.
- `run_assessment.ps1`: reruns the three native examples and the assessment into a new `rerun` subdirectory.

The source fingerprints matched before and after the assessment. They identify the local snapshot; they do not establish a Git commit or verify all algorithms in the repository.

The upstream license identifies Huiming Zhou. The B-spline module credits Atsushi Sakai, which should be retained when attributing reused code. Consult the original repository and papers when preparing the article's references.
