import math
import unittest
import numpy as np
from safe_hybrid import prepare_environment,plan_prepared,plan_safe_path
from search_core import map_suite,search,dijkstra
from policies import POLICIES,collision_order
from test_search import small_graph

class IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lazy=prepare_environment(map_suite()['open'])
        cls.cached=prepare_environment(map_suite()['open'],'cached_connections')

    def test_lazy_and_cached_real_preparation_agree(self):
        self.assertTrue(all(not edges for edges in self.lazy['grid'].adjacency))
        self.assertTrue(any(self.cached['grid'].adjacency))
        a=plan_prepared(self.lazy,(6,7),(43,22)); b=plan_prepared(self.cached,(6,7),(43,22))
        self.assertEqual(a['grid_cost_m'],b['grid_cost_m'])
        self.assertEqual(a['grid_path_m'],b['grid_path_m'])
        self.assertEqual(a['path_m'],b['path_m'])
        self.assertGreaterEqual(a['body_clearance_lower_bound_m'],1.25)

    def test_same_position_and_short_routes(self):
        for goal in ((6,7),(7,7),(8,7)):
            a=plan_prepared(self.lazy,(6,7),goal)
            self.assertEqual(a['status'],'validated_grid_fallback')
            self.assertAlmostEqual(a['grid_cost_m'],goal[0]-6)
            self.assertGreaterEqual(a['body_clearance_lower_bound_m'],1.25)

    def test_unsafe_endpoints_rejected(self):
        for position in ((1,1),(6.5,7),(100,100)):
            with self.assertRaises(ValueError): plan_prepared(self.lazy,position,(43,22))

    def test_no_path_with_lazy_preparation(self):
        answer=plan_safe_path(map_suite()['blocked'],(5,15),(45,15))
        self.assertEqual(answer['status'],'no_path'); self.assertIsNone(answer['path_m'])
        self.assertEqual(answer['metrics']['frontier_bound_checks'],0)

    def test_all_policies_weighted_oracle_and_screening_equivalence(self):
        for seed in range(40):
            grid=small_graph(seed)
            for start,goal in [((0,0),(9,7)),((9,7),(0,0))]:
                oracle=dijkstra(grid,start,goal)
                results={p:search(grid,start,goal,mode='on_demand_checks',order=collision_order(p,'on_demand_checks'),trace=True,**config) for p,config in POLICIES.items()}
                for p,r in results.items():
                    if oracle is None: self.assertIsNone(r['cost'])
                    else: self.assertAlmostEqual(r['cost'],oracle)
                for field in ('path','trace','update_trace','check_trace'):
                    np.testing.assert_array_equal(results['E_reference'][field],results['E_screened'][field])
                h,o=results['H_optimized'],results['O_screened']
                self.assertEqual(h['trace'],o['trace'][:len(h['trace'])])

if __name__=='__main__': unittest.main(verbosity=2)
