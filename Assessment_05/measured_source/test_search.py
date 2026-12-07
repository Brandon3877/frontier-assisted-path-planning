import math
import unittest
import numpy as np
from search_core import Grid,Geometry,METHODS,prepare_grid,map_suite,search,dijkstra


def small_graph(seed):
    rng = np.random.default_rng(seed)
    coordinates = [(x,y) for x in range(10) for y in range(8)
                   if (x,y) in ((0,0),(9,7)) or rng.random()>.24]
    index = {p:i for i,p in enumerate(coordinates)}
    adjacency = [[] for p in coordinates]
    for i,(x,y) in enumerate(coordinates):
        for dx,dy in [(1,0),(0,1),(1,1),(1,-1)]:
            q = x+dx,y+dy
            if q in index:
                # Positive nonuniform weights >= Euclidean edge length.
                weight = math.hypot(dx,dy)*float(rng.uniform(1,3))
                j = index[q]
                adjacency[i].append((j,weight))
                adjacency[j].append((i,weight))
    return Grid('random_test',set(),np.array(coordinates,dtype=float),index,adjacency,adjacency,
                Geometry({(100,100)}),0,0)


class SearchTests(unittest.TestCase):
    def test_proposed_numbers(self):
        s,b = np.array([5,5]),np.array([44,23])
        frontier = np.array([[5,9],[7,9],[8,8],[9,7],[9,5]])
        values = np.linalg.norm(frontier-s,axis=1)+np.linalg.norm(frontier-b,axis=1)
        self.assertAlmostEqual(float(values.min()),42.95589876478729)
        self.assertEqual(int(values.argmin()),3)

    def test_including_root_collapses_geometric_estimate(self):
        s,b = np.array([5,5]),np.array([44,23])
        frontier = np.array([[5,5],[5,9],[8,8]])
        self.assertAlmostEqual(float((np.linalg.norm(frontier-s,axis=1)+np.linalg.norm(frontier-b,axis=1)).min()),float(np.linalg.norm(s-b)))

    def test_all_policies_match_oracle_on_random_weighted_graphs(self):
        for seed in range(20):
            grid = small_graph(seed)
            for start,goal in [((0,0),(9,7)),((9,7),(0,0))]:
                reference = dijkstra(grid,start,goal)
                for method in METHODS:
                    with self.subTest(seed=seed,method=method,start=start):
                        result = search(grid,start,goal,method)
                        if reference is None:
                            self.assertIsNone(result['cost'])
                        else:
                            self.assertAlmostEqual(result['cost'],reference)

    def test_same_endpoint(self):
        grid = small_graph(0)
        for method in METHODS:
            result = search(grid,(0,0),(0,0),method)
            self.assertEqual(result['cost'],0)

    def test_periodic_expansion_order_is_endpoint_prefix(self):
        for seed in range(20):
            grid = small_graph(seed)
            base = search(grid,(0,0),(9,7),'endpoint',trace=True)
            for method in METHODS[1:]:
                result = search(grid,(0,0),(9,7),method,trace=True)
                self.assertEqual(result['trace'],base['trace'][:len(result['trace'])])
                self.assertEqual(result['metrics']['first_solution_expansion'],base['metrics']['first_solution_expansion'])
                self.assertEqual(result['metrics']['first_solution_cost'],base['metrics']['first_solution_cost'])

    def test_disconnected_skips_frontier_consultations(self):
        coords = np.array([(0,0),(1,0),(3,0),(4,0)],dtype=float)
        adj = [[(1,1)],[(0,1)],[(3,1)],[(2,1)]]
        grid = Grid('disconnected',set(),coords,{tuple(p):i for i,p in enumerate(coords)},adj,adj,Geometry({(100,100)}),0,0)
        for method in METHODS[1:]:
            result = search(grid,(0,0),(4,0),method)
            self.assertIsNone(result['cost'])
            self.assertEqual(result['metrics']['frontier_bound_checks'],0)

    def test_first_connection_is_not_termination(self):
        points = [(0,0),(1,0),(2,0),(1,1)]
        adj = [[(1,1),(3,2)],[(0,1),(2,7)],[(1,7),(3,4)],[(0,2),(2,4)]]
        grid = Grid('two_routes',set(),np.array(points,dtype=float),{p:i for i,p in enumerate(points)},adj,adj,Geometry({(100,100)}),0,0)
        for method in METHODS:
            self.assertAlmostEqual(search(grid,(0,0),(2,0),method)['cost'],6)

    def test_stock_map_modes_agree(self):
        grid = prepare_grid('repository',map_suite()['repository'])
        reference = dijkstra(grid,(5,5),(45,25))
        for method in METHODS:
            cached = search(grid,(5,5),(45,25),method,'cached_connections')
            fresh = search(grid,(5,5),(45,25),method,'on_demand_checks')
            self.assertAlmostEqual(cached['cost'],reference)
            self.assertAlmostEqual(fresh['cost'],reference)
            np.testing.assert_array_equal(cached['path'],fresh['path'])
            self.assertEqual(cached['metrics']['expansions'],fresh['metrics']['expansions'])
            self.assertGreater(fresh['metrics']['geometry_checks'],0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
