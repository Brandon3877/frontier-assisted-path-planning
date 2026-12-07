import math
import random
import unittest
from search_core import priority_key,search,dijkstra
from test_search import small_graph
from policies import POLICIES,endpoint_control

class TieTests(unittest.TestCase):
    def test_primary_priority_is_preserved(self):
        for tie in ('coordinate','higher_g'):
            self.assertLess(priority_key(1,1,99,tie),priority_key(100,0,0,tie))
            self.assertLess(priority_key(1,1,99,tie),priority_key(math.nextafter(2,math.inf),0,0,tie))

    def test_secondary_and_tertiary_order(self):
        self.assertLess(priority_key(9,1,99,'higher_g'),priority_key(1,9,0,'higher_g'))
        self.assertLess(priority_key(9,1,0,'higher_g'),priority_key(9,1,99,'higher_g'))
        self.assertLess(priority_key(1,9,0,'coordinate'),priority_key(9,1,99,'coordinate'))

    def test_coordinate_order_matches_legacy(self):
        rng=random.Random(1729)
        entries=[(float(rng.randrange(10)),float(rng.randrange(10)),rng.randrange(100)) for _ in range(1000)]
        self.assertEqual(sorted(entries,key=lambda e:(e[0]+e[1],e[2],e[0])),
                         sorted(entries,key=lambda e:priority_key(*e,'coordinate')))

    def test_all_six_policies_weighted_graphs_both_directions(self):
        for seed in range(40):
            grid=small_graph(seed)
            for start,goal in [((0,0),(9,7)),((9,7),(0,0))]:
                oracle=dijkstra(grid,start,goal)
                results={p:search(grid,start,goal,trace=True,**config) for p,config in POLICIES.items()}
                for p,result in results.items():
                    with self.subTest(seed=seed,start=start,policy=p):
                        if oracle is None: self.assertIsNone(result['cost'])
                        else: self.assertAlmostEqual(result['cost'],oracle)
                        base=results[endpoint_control(p)]
                        self.assertEqual(result['trace'],base['trace'][:len(result['trace'])])

    def test_same_endpoint_all_policies(self):
        for config in POLICIES.values():
            self.assertEqual(search(small_graph(0),(0,0),(0,0),**config)['cost'],0)

if __name__=='__main__': unittest.main(verbosity=2)
