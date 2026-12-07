import unittest
import numpy as np
from search_core import Grid,METHODS,MODES,ORDERS,search,dijkstra
from test_search import small_graph


class EdgeGeometry:
    def __init__(self,coordinates,blocked):
        self.index={tuple(p):i for i,p in enumerate(coordinates)}
        self.blocked=blocked
        self.calls=[]
    def segment_distance(self,a,b):
        key=tuple(sorted((self.index[tuple(a)],self.index[tuple(b)])))
        self.calls.append(key)
        return 0.0 if key in self.blocked else 1.0


class OrderTests(unittest.TestCase):
    def assert_same(self,a,b):
        for name in ('trace','check_trace','update_trace','cost'):
            self.assertEqual(a[name],b[name],name)
        np.testing.assert_array_equal(a['path'],b['path'])

    def test_weighted_graphs_with_invalid_potential_edges(self):
        for seed in range(40):
            grid=small_graph(seed)
            rng=np.random.default_rng(4000+seed)
            edges={(min(i,j),max(i,j)) for i,neighbors in enumerate(grid.potential) for j,_ in neighbors}
            blocked={edge for edge in sorted(edges) if rng.random()<.25}
            grid.adjacency=[[(j,w) for j,w in edges if tuple(sorted((i,j))) not in blocked] for i,edges in enumerate(grid.potential)]
            grid.geometry=EdgeGeometry(grid.coordinates,blocked); grid.threshold=.5
            for start,goal in [((0,0),(9,7)),((9,7),(0,0))]:
                oracle=dijkstra(grid,start,goal)
                for method in METHODS:
                    base=search(grid,start,goal,method,'cached_connections',trace=True)
                    if oracle is None: self.assertIsNone(base['cost'])
                    else: self.assertAlmostEqual(base['cost'],oracle)
                    for mode in MODES:
                        old=search(grid,start,goal,method,mode,trace=True,order='geometry_first')
                        new=search(grid,start,goal,method,mode,trace=True,order='cost_first')
                        self.assert_same(base,old); self.assert_same(old,new)
                        self.assertLessEqual(new['metrics']['geometry_checks'],old['metrics']['geometry_checks'])

    def test_skipped_edge_can_be_checked_later_from_opposite_direction(self):
        coords=np.array([(0,0),(1,0),(2,0),(3,0)],dtype=float)
        adj=[[(1,1),(2,20)],[(0,1),(2,100),(3,1000)],[(0,20),(1,100),(3,10)],[(1,1000),(2,10)]]
        for blocked in (set(),{(1,2)}):
            valid=[[(j,w) for j,w in edges if tuple(sorted((i,j))) not in blocked] for i,edges in enumerate(adj)]
            geom=EdgeGeometry(coords,blocked)
            grid=Grid('later',set(),coords,{tuple(p):i for i,p in enumerate(coords)},adj,valid,geom,.5,0)
            old=search(grid,(0,0),(3,0),'endpoint','on_demand_checks',trace=True)
            geom.calls=[]
            new=search(grid,(0,0),(3,0),'endpoint','on_demand_checks',trace=True,order='cost_first')
            self.assert_same(old,new)
            self.assertEqual(geom.calls.count((1,2)),1)
            self.assertNotIn((0,1,2,101.0),new['update_trace'])
            self.assertEqual((1,2,1,110.0) in new['update_trace'],not blocked)
            self.assertEqual(new['cost'],30)

    def test_improving_invalid_shortcut_is_not_accepted(self):
        coords=np.array([(0,0),(1,0),(2,0)],dtype=float)
        potential=[[(1,1),(2,2)],[(0,1),(2,1)],[(0,2),(1,1)]]
        blocked={(0,2),(1,2)}
        valid=[[(j,w) for j,w in edges if tuple(sorted((i,j))) not in blocked] for i,edges in enumerate(potential)]
        grid=Grid('blocked_shortcuts',set(),coords,{tuple(p):i for i,p in enumerate(coords)},potential,valid,EdgeGeometry(coords,blocked),.5,0)
        for method in METHODS:
            for order in ORDERS:
                result=search(grid,(0,0),(2,0),method,'on_demand_checks',order=order)
                self.assertIsNone(result['cost'])
                self.assertGreater(result['metrics']['blocked_geometry_checks'],0)

    def test_same_endpoint_both_orders(self):
        grid=small_graph(0)
        for method in METHODS:
            for order in ORDERS:
                result=search(grid,(0,0),(0,0),method,order=order)
                self.assertEqual(result['cost'],0)
                self.assertEqual(result['metrics']['geometry_checks'],0)


if __name__=='__main__':
    unittest.main(verbosity=2)
