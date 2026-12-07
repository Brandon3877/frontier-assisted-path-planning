# Optimized safe hybrid planner

This is the reusable integration from Assessment 10. It combines the favorable choices from Assessments 04–09, retaining the exact prior H_coordinate search behavior. Its evaluation distinguishes the complete package from the marginal contribution of frontier stopping.

## Fixed recipe

1. Represent the 5 x 2.5 m robot by a circle of radius 2.795085 m. Require its centre to remain at least 4.045085 m from solid obstacle squares, plus a numerical guard.
2. Search a 51 x 31, eight-direction grid with octile f=g+h priorities and coordinate ties. Alternate forward and backward expansion.
3. In on-demand mode, discard proposals that cannot improve a route cost before doing geometric checks. Cache each checked undirected connection during that query.
4. Check the ordinary endpoint stopping bound first. After finding a complete route, additionally consult the two complete frontiers immediately and every 32 expansions. Use Euclidean bridges, early rejection and a remembered blocking pair.
5. Apply the upstream cubic B-spline approximation. Certify the continuous curve; return the validated grid path if certification fails or there are too few points for a cubic spline.

## Run the demonstration

From this directory, with the installed Python environment:

```powershell
& 'python' -B run_demo.py
```

This runs the repository map from (5,5) to (45,25) in both connection modes. It creates demo_output with the paths, analytic spline, certificate, separate timing fields and a PNG. Optional arguments include --layout, --start X Y, --goal X Y and --out. Endpoints must be integer grid positions satisfying the configured clearance.

## Use the planner

```python
from safe_hybrid import prepare_environment, plan_prepared, plan_safe_path
from search_core import map_suite

obstacles = map_suite()['repository']  # occupied cell coordinates, including boundary
environment = prepare_environment(obstacles, mode='on_demand_checks')
result = plan_prepared(environment, (5, 5), (45, 25))
# Reuse environment for another query. Collision cache is fresh per query.
another = plan_prepared(environment, (5, 25), (45, 5))
```

plan_safe_path is the one-call equivalent, including preparation. An unsafe/non-grid endpoint raises ValueError. A valid but disconnected query returns status='no_path'. A successful result contains grid_path_m, path_m, grid_cost_m, a conservative body_clearance_lower_bound_m, validation, metrics and, when accepted, the exact analytic spline. A short route uses status='validated_grid_fallback'.

On-demand preparation does not prevalidate every edge. Cached mode validates all edges once and can amortize that cost over repeated queries. Changing obstacle geometry requires a new environment. Existing dimensions/coordinate range are fixed to this article's map; this is not a general map-loading platform.

## Evidence and limits

See Findings.md and Experiment_report.md for the measured conclusion. In particular, improvements over the simpler Euclidean reference must not be attributed entirely to the frontier component. Search-only timing excludes map preparation and curve validation; the demo reports these separately.

The enclosing circle is conservative for the rectangle but does not model heading, turning radius or vehicle dynamics. Certification applies to the nominal static geometry. Grid optimality and smooth-curve feasibility are separate claims. This is a controlled integration/evaluation study, not a claim of algorithmic novelty.

run_assessment.ps1 runs tests, historical compatibility checks, all 4,032 benchmark searches, reconciliation, report generation and the demo in a fresh output directory. Historical verification expects Assessment_09 to remain available in the article workspace. Do not retune against Assessment 10 and continue calling it unseen evaluation.

Tested with Python 3.10.11, NumPy 2.2.6, SciPy 1.15.3 and Matplotlib 3.10.8. The upstream reference repository remains at the DEFAULT_REPOSITORY path in circle_planner.py and is unchanged. REFERENCE_LICENSE.txt preserves its license; the spline adapter calls its smoother. Source hashes and map definitions are recorded in manifest.json.
