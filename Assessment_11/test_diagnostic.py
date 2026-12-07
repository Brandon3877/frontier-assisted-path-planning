import unittest
import numpy as np
from diagnostic import Observer,full_bounds,opportunity
from search_core import search,dijkstra
from test_search import small_graph
from frontier_check import consultation,EPS

CONFIG=dict(endpoint_metric='octile',bridge_metric='euclidean',tie_break='coordinate')
class DiagnosticTests(unittest.TestCase):
    def test_observer_preserves_search_even_if_copies_changed(self):
        grid=small_graph(4)
        def meddle(n,u,b,o,d,m):
            d[0][:]=0; d[1][:]=0; m['expansions']=-999
        a=search(grid,(0,0),(9,7),trace=True,**CONFIG)
        b=search(grid,(0,0),(9,7),trace=True,observer=meddle,**CONFIG)
        for key in ('path','trace','update_trace'): np.testing.assert_array_equal(a[key],b[key])
        self.assertEqual({k:v for k,v in a['metrics'].items() if not k.endswith('_ms')},{k:v for k,v in b['metrics'].items() if not k.endswith('_ms')})

    def test_full_bounds_and_tolerance_boundary(self):
        xy=np.array([[0.,0.],[3.,4.]])
        opened=({0},{1}); distance=(np.array([2.,np.inf]),np.array([np.inf,7.]))
        self.assertEqual(full_bounds(xy,opened,distance),(14.,14.))
        for upper,expected in ((14.,True),(14.+EPS/2,True),(14.+2*EPS,False)):
            for kind in ('bound','early','witness'):
                self.assertEqual(consultation(xy,opened,distance,upper,kind)[0],expected)
        with self.assertRaises(ValueError): full_bounds(xy,(set(),{1}),distance)

    def test_random_graph_opportunities_and_prefixes(self):
        for seed in range(40):
            grid=small_graph(seed)
            for start,goal in (((0,0),(9,7)),((9,7),(0,0))):
                obs=Observer(grid.coordinates)
                base=search(grid,start,goal,trace=True,observer=obs,**CONFIG)
                predicted=opportunity(obs.events,base['metrics']['expansions'])
                oracle=dijkstra(grid,start,goal)
                for method in ('witness_1','witness_32'):
                    r=search(grid,start,goal,method=method,trace=True,**CONFIG)
                    self.assertEqual(r['trace'],base['trace'][:len(r['trace'])])
                    if oracle is None: self.assertIsNone(r['cost'])
                    else: self.assertAlmostEqual(r['cost'],oracle)
                    if method=='witness_1': self.assertEqual(r['metrics']['expansions'],predicted['earliest_stop_expansion'])
                for event in obs.events:
                    if event['frontier_permits']: self.assertAlmostEqual(event['incumbent_cost'],oracle)

    def test_zero_length_route(self):
        grid=small_graph(0); observer=Observer(grid.coordinates)
        result=search(grid,(0,0),(0,0),observer=observer,**CONFIG)
        self.assertEqual(result['cost'],0); self.assertEqual(len(observer.events),1)
        self.assertEqual(opportunity(observer.events,0)['potential_expansions_saved'],0)

if __name__=='__main__': unittest.main(verbosity=2)
