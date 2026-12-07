import math
import unittest
import numpy as np
from schedule import Backoff
from policies import POLICIES
from search_core import search,dijkstra
from test_search import small_graph

class AdaptiveTests(unittest.TestCase):
    def test_waits_double_and_cap(self):
        scheduler=Backoff()
        self.assertIsNone(scheduler.reason(999,math.inf))
        n=13
        self.assertEqual(scheduler.reason(n,100),'first_route')
        for wait in (8,16,32,64,128,128):
            self.assertEqual(scheduler.record(n,100,scheduler.reason(n,100)),wait)
            self.assertIsNone(scheduler.reason(n+wait-1,100))
            n+=wait
            self.assertEqual(scheduler.reason(n,100),'scheduled')

    def test_reset_only_on_meaningful_improvement(self):
        scheduler=Backoff(True)
        scheduler.record(20,100,'first_route')
        scheduler.record(28,100,'scheduled')
        scheduler.record(44,100,'scheduled')
        self.assertIsNone(scheduler.reason(45,100))
        self.assertIsNone(scheduler.reason(45,100-1e-12))
        self.assertEqual(scheduler.reason(45,99),'shorter_route')
        self.assertEqual(scheduler.record(45,99,'shorter_route'),8)
        self.assertIsNone(scheduler.reason(52,99))
        self.assertEqual(scheduler.reason(53,99),'scheduled')
        plain=Backoff(False); plain.record(20,100,'first_route')
        self.assertIsNone(plain.reason(21,90))

    def test_weighted_graph_optimum_and_prefixes(self):
        for seed in range(40):
            grid=small_graph(seed)
            for start,goal in [((0,0),(9,7)),((9,7),(0,0))]:
                oracle=dijkstra(grid,start,goal)
                results={p:search(grid,start,goal,trace=True,order='cost_first',**kw) for p,kw in POLICIES.items()}
                for p,r in results.items():
                    if oracle is None: self.assertIsNone(r['cost'])
                    else: self.assertAlmostEqual(r['cost'],oracle)
                    self.assertEqual(r['trace'],results['endpoint']['trace'][:len(r['trace'])])
                    first=results['fixed_1']['trace']
                    self.assertEqual(first,r['trace'][:len(first)])
                    self.assertEqual(r['metrics']['first_solution_cost'],results['endpoint']['metrics']['first_solution_cost'])
                    np.testing.assert_allclose(r['cost'] or 0,oracle or 0)

    def test_same_endpoint_skips_consultation(self):
        grid=small_graph(0)
        for kw in POLICIES.values():
            r=search(grid,(0,0),(0,0),**kw)
            self.assertEqual(r['cost'],0)
            self.assertEqual(r['metrics']['frontier_bound_checks'],0)

if __name__=='__main__': unittest.main(verbosity=2)
