# Assessment 02 — robot size and clearance

26 September 2026. Initial implementation using the existing PathPlanning repository. This is still an assessment on its original map, not the article's baseline benchmark.

## What now works

The original bidirectional A* search and approximating cubic B-spline function are reused through an external adapter. The search accounts for a 5 m by 2.5 m robot enclosed in a circle, with at least 1.25 m of clearance around that circle. The returned grid path is checked along every line segment. The complete smoothed curve is then checked using conservative geometric bounds. If the curve fails or cannot be bounded clear, the valid grid path is retained and explicitly labeled as an unsmoothed fallback.

All 67 upstream Python files remained unchanged. No packages were installed or upgraded.

## Parameters and interpretation

| Quantity | Value |
|---|---:|
| Grid scale | 1 m per grid unit |
| Rectangular body length | 5 m |
| Rectangular body width | 2.5 m |
| Required body-to-obstacle clearance | 1.25 m, all around |
| Circle enclosing the body, radius | 2.795084972 m |
| Required centre-to-obstacle clearance | 4.045084972 m |
| Numerical acceptance guard | 0.0000001 m |

An occupied grid coordinate represents a solid square of side 1 m, centered on that coordinate. Distances are measured to the surfaces of those squares, not just to their centers. The boundary cells are obstacles too.

The enclosing circle's radius is half the rectangle's diagonal: sqrt((5/2)^2 + (2.5/2)^2). Because the rectangle fits inside that circle in every orientation, checking clearance for the circle is conservative for the rectangle. The planner does not need to choose a heading at each grid position. Some routes a carefully oriented rectangle could traverse may be excluded.

The tiny numerical guard helps avoid accepting a curve on a floating-point boundary. It is not an allowance for physical measurement errors or robot tracking errors.

## What is reused and what was added

| Component | Existing repository | Adapter addition |
|---|---|---|
| Map | Original 51 by 31 grid and obstacles | Metric interpretation of occupied squares |
| Search | `BidirectionalAStar` and its forward/backward search loop | Enlarged obstacle exclusions, bounded neighbors, and segment-clearance checks |
| Diagonal movements | Original corner-blocking rule | Preserved on the enlarged obstacle map |
| Returned path | Existing parent relationships | Handles no-route and identical-start/goal cases explicitly |
| Smoothing | `approximate_b_spline_path`, degree 3 | Supplies the size-aware grid path and checks endpoint preservation |
| Curve acceptance | No obstacle-aware spline acceptance in the selected upstream function | Bounds every cubic piece against obstacles; rejects failures and unresolved checks |

Obstacle inflation means excluding robot-center positions within 4.045084972 m of an obstacle surface. This turns the finite-size robot problem into a point-search problem with a larger exclusion area. In addition to rejecting occupied grid positions, the adapter checks complete movement segments; valid endpoints alone are not enough.

The upstream first-meeting stopping rule is retained. This implementation makes no claim that bidirectional A* always returns the globally shortest route.

## Run results

Start: (5, 5) m. Goal: (45, 25) m. Original obstacle layout retained.

| Measurement | Result |
|---|---:|
| Grid route found | Yes |
| Grid route length | 71.213203 m |
| Grid route points | 66 |
| Minimum grid centerline clearance | 4.500000 m |
| Grid enclosing-circle clearance | At least 1.704915 m |
| B-spline accepted | Yes |
| Approximate B-spline length | 70.113235 m |
| Continuous centerline-clearance lower bound | 4.301163 m |
| Continuous enclosing-circle-clearance lower bound | **1.506078 m** |
| Required clearance | **1.250000 m** |
| Minimum enclosing-circle clearance among dense samples | 1.704915 m |

The curve satisfies the required margin under the defined geometric model. The 1.506078 m value is a conservative lower bound covering the entire curve; it is not the exact minimum. The larger 1.704915 m value comes from 10,001 evaluated points and is recorded separately. Curve length is approximated from those dense samples.

The previous point-robot route has only 0.5 m of centerline clearance from obstacle squares. It does not satisfy the new 4.045 m requirement, so replanning was necessary. Its shorter length is not a suitable direct performance comparison because the constraints differ.

## How the full-curve check works

A spline is a curve made from joined polynomial pieces. Here each piece is cubic. Each cubic piece can be represented by four Bezier control points, which are points defining its shape. The whole piece lies inside the bounding box around those control points.

The checker accepts a piece only when its entire bounding box is far enough from every obstacle. If the box is too broad to establish this, the piece is divided into two mathematically equivalent pieces and checked again. A curve point that violates clearance causes rejection. If the maximum subdivision depth is reached without establishing clearance, that also causes rejection.

On this map, all 63 cubic pieces passed using their initial boxes; additional subdivision was unnecessary. Tests separately exercise the subdivision and rejection paths.

The analytic spline representation used for these bounds is checked against the original smoother's output. Its Bezier representations are also tested at interior parameter values. The final analytic spline's knots, coefficients, and degree are saved in `paths.json`, alongside the grid path and display samples. A later consumer should use that analytic representation, or validate its own interpolation; the display samples alone do not define the continuous result checked here.

The bounds use floating-point arithmetic and a numerical guard. This is a geometric validation under the assumed map, rather than a formally verified arithmetic proof or a real-world safety certification.

## Verification

All **14 focused tests passed**. They cover obstacle-crossing segments with clear endpoints, distances beside edges and corners, near-threshold rejection, accepted and rejected curves, adaptive subdivision, unresolved-check rejection, safe fallback, rejection of an invalid fallback, invalid parameters, insufficient starting clearance, no connected route, identical start and goal, metric scaling, and agreement with the upstream smoother. Several related assertions share a test case.

The saved `verification.txt` contains the test output. `results.json` includes measurements, environment versions, individual stage times for this one run, and source fingerprints. These timings are not a benchmark comparison; geometry checks add work not present in the earlier point-robot assessment.

## What this model does not yet address

The result checks geometric clearance for an enclosing circle. It does not impose a vehicle steering limit or minimum turning radius, simulate motion, or account for localization and tracking uncertainty. A smooth geometric curve is not automatically a trajectory a particular vehicle can drive. The unsmoothed fallback may contain sharp corners. The exact orientation-dependent rectangular model remains deferred as requested.

## Files and rerunning

The working copy and outputs are saved in:

`<original-article-workspace>\Assessment_02`

- `circle_planner.py`: the adapter and geometric checks.
- `run_experiment.py`: runs the original map and writes figures and measurements.
- `test_circle_planner.py`: the 14 focused tests.
- `robot_config.json`: the agreed physical parameters and scale.
- `results.json`: measured results and assumptions.
- `paths.json`: grid path, final display samples, and accepted analytic spline.
- `circle_planner_result.png`: new route and smoothed result.
- `clearance_profile.png`: clearance along the path.
- `verification.txt`: successful test output.
- `REFERENCE_LICENSE.txt`: upstream MIT license; retained for reused and adapted code.
- `run_assessment.ps1`: reruns tests and the experiment into a separate `rerun` subdirectory.

To rerun in PowerShell:

```powershell
& '<original-article-workspace>\Assessment_02\run_assessment.ps1'
```

The runner uses the locally installed Python 3.10 executable and the existing NumPy, SciPy, and Matplotlib packages. Paths can be supplied as parameters if the files move. No reference-repository edits are required.

Attribution: the reference repository is https://github.com/zhm-real/PathPlanning. Its license names Huiming Zhou; the B-spline module credits Atsushi Sakai. This work combines and adapts established methods and does not establish a novel algorithmic contribution.
