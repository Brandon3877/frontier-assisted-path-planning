"""Focused checks for the added geometric constraints and fallback behavior."""
import unittest
import numpy as np
from circle_planner import (RobotConfig, Geometry, NoPathError, certify_bezier_spans,
                            make_planner, make_approximation, choose_validated_path)


class GeometryTests(unittest.TestCase):
    def setUp(self):
        self.geometry = Geometry({(0, 0)})

    def test_segment_crossing_obstacle_with_clear_endpoints(self):
        self.assertEqual(self.geometry.segment_distance((-5,0),(5,0)), 0)

    def test_parallel_segment_and_corner_distances(self):
        self.assertAlmostEqual(self.geometry.segment_distance((-2,2),(2,2)),1.5)
        self.assertAlmostEqual(self.geometry.segment_distance((1,1),(2,2)),np.sqrt(.5))

    def test_tangent_is_not_given_numerical_guard(self):
        curve = np.array([[-5,1.75],[-2,1.75],[2,1.75],[5,1.75]])
        self.assertFalse(certify_bezier_spans([curve],self.geometry,1.25+1e-7)['accepted'])

    def test_safe_full_curve_is_accepted(self):
        curve = np.array([[-5,3],[-2,4],[2,4],[5,3]])
        result = certify_bezier_spans([curve],self.geometry,1.25+1e-7)
        self.assertTrue(result['accepted'])
        self.assertGreaterEqual(result['centre_clearance_lower_bound_grid'],1.25)

    def test_unsafe_curve_is_rejected_and_grid_route_retained(self):
        grid = np.array([[-5,0],[-5,5],[5,5],[5,0]],dtype=float)
        curve = np.array([[-5,0],[-2,0],[2,0],[5,0]],dtype=float)
        chosen,status,_,check = choose_validated_path(grid,self.geometry,1.25+1e-7,grid[[0,-1]],[curve])
        self.assertFalse(check['accepted'])
        self.assertEqual(status,'validated_grid_fallback')
        np.testing.assert_array_equal(chosen,grid)

    def test_uncertified_curve_is_rejected(self):
        # A bounding box crosses the obstacle but endpoints and midpoint clear it.
        curve = np.array([[-5,2],[-5,-2],[5,-2],[5,2]],dtype=float)
        result = certify_bezier_spans([curve],self.geometry,.1,max_depth=0)
        self.assertFalse(result['accepted'])

    def test_subdivision_accepts_safe_curve_with_loose_initial_box(self):
        curve = np.array([[-5,2],[-5,-2],[5,-2],[5,2]],dtype=float)
        result = certify_bezier_spans([curve],self.geometry,.1)
        self.assertTrue(result['accepted'])
        self.assertGreater(result['maximum_subdivision_depth'],0)
        self.assertGreaterEqual(result['centre_clearance_lower_bound_grid'],.1)

    def test_invalid_grid_route_cannot_be_used_as_fallback(self):
        with self.assertRaises(NoPathError):
            choose_validated_path([[-5,0],[5,0]],self.geometry,1.25)


class PlannerTests(unittest.TestCase):
    def test_robot_parameters_and_units(self):
        cfg = RobotConfig()
        self.assertAlmostEqual(cfg.body_radius_m,2.7950849718747373)
        self.assertAlmostEqual(cfg.required_centre_clearance_m,4.045084971874737)
        with self.assertRaises(ValueError):
            RobotConfig(width_m=-1)
        with self.assertRaises(ValueError):
            RobotConfig(clearance_m=float('nan'))

    def test_start_with_insufficient_clearance_rejected(self):
        with self.assertRaises(NoPathError):
            make_planner(start=(1,1))

    def test_same_start_and_goal(self):
        path,_,_ = make_planner(goal=(5,5)).searching()
        self.assertEqual(path,[(5,5)])

    def test_disconnected_map_reports_no_path(self):
        obstacles = {(x,0) for x in range(51)} | {(x,30) for x in range(51)}
        obstacles |= {(0,y) for y in range(31)} | {(50,y) for y in range(31)} | {(25,y) for y in range(31)}
        with self.assertRaises(NoPathError):
            make_planner(obstacle_override=obstacles).searching()

    def test_metric_scale_changes_exclusion_distance(self):
        planner = make_planner(config=RobotConfig(metres_per_grid_unit=2))
        self.assertAlmostEqual(planner.threshold,(4.045084971874737+1e-7)/2)

    def test_stock_map_and_upstream_curve_agree(self):
        planner = make_planner()
        path,_,_ = planner.searching()
        samples,spans,spline = make_approximation(path,count=5001)
        chosen,status,grid_min,check = choose_validated_path(path,planner.geometry,planner.threshold,samples,spans)
        self.assertGreaterEqual(grid_min,planner.threshold)
        self.assertIn(status,('validated_b_spline','validated_grid_fallback'))
        self.assertTrue(np.isfinite(chosen).all())
        # Independently evaluate the exact cubic representation inside each knot interval.
        knots = np.unique(spline.t)
        for a,b,control in zip(knots,knots[1:],spans):
            u = np.array([.13,.37,.73])[:,None]
            bezier = (1-u)**3*control[0]+3*(1-u)**2*u*control[1]+3*(1-u)*u**2*control[2]+u**3*control[3]
            np.testing.assert_allclose(bezier,spline(a+(b-a)*u[:,0]),rtol=0,atol=1e-10)


if __name__ == '__main__':
    unittest.main(verbosity=2)
