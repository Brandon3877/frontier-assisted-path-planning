import unittest
import numpy as np
from distance_metric import octile
from policies import POLICIES,endpoint_control
from search_core import search,dijkstra
from test_search import small_graph
from frontier_check import consultation,KINDS,EPS


class OctileTests(unittest.TestCase):
    def test_formula_matches_empty_grid_moves(self):
        for x in range(-12,13):
            for y in range(-12,13):
                expected=abs(abs(x)-abs(y))+min(abs(x),abs(y))*np.sqrt(2)
                self.assertAlmostEqual(float(octile(x,y)),expected)
                self.assertGreaterEqual(float(octile(x,y))+1e-12,np.hypot(x,y))

    def test_edge_consistency_and_weighted_graph_oracle(self):
        for seed in range(40):
            grid=small_graph(seed)
            for start,goal in [((0,0),(9,7)),((9,7),(0,0))]:
                target=grid.coordinates[grid.indices[goal]]
                h=octile(grid.coordinates[:,0]-target[0],grid.coordinates[:,1]-target[1])
                for u,edges in enumerate(grid.adjacency):
                    for v,w in edges: self.assertLessEqual(h[u],w+h[v]+1e-10)
                oracle=dijkstra(grid,start,goal)
                results={}
                for policy,kwargs in POLICIES.items():
                    result=search(grid,start,goal,trace=True,order='cost_first',**kwargs)
                    results[policy]=result
                    if oracle is None: self.assertIsNone(result['cost'])
                    else: self.assertAlmostEqual(result['cost'],oracle)
                for policy,result in results.items():
                    base=results[endpoint_control(policy)]
                    self.assertEqual(result['trace'],base['trace'][:len(result['trace'])])
                    if policy.startswith('O_O'):
                        other=results[policy.replace('O_O','O_E')]
                        self.assertEqual(result['trace'],other['trace'][:len(result['trace'])])

    def test_octile_frontier_predicates_at_boundaries(self):
        rng=np.random.default_rng(907)
        for seed in range(40):
            coords=rng.integers(-40,41,(32,2)).astype(float)
            fronts=[set(rng.choice(32,13,replace=False)),set(rng.choice(32,17,replace=False))]
            g=[rng.uniform(0,100,32),rng.uniform(0,100,32)]
            f,b=sorted(fronts[0]),sorted(fronts[1]); delta=coords[f,None,:]-coords[None,b,:]
            bridges=octile(delta[:,:,0],delta[:,:,1])
            lf=float((g[0][f,None]+(bridges+g[1][None,b])).min())
            lb=float((g[1][None,b]+(bridges+g[0][f,None])).min())
            threshold=max(lf,lb)+EPS
            for upper in (threshold-1,threshold,np.nextafter(threshold,-np.inf),np.nextafter(threshold,np.inf),threshold+1):
                for kind in KINDS:
                    stop,witness,_=consultation(coords,fronts,g,upper,kind,metric='octile')
                    self.assertEqual(stop,upper<=threshold)
                    if witness is not None:
                        self.assertEqual(consultation(coords,fronts,g,upper,kind,witness,metric='octile')[0],stop)

    def test_identical_endpoint_for_each_policy(self):
        grid=small_graph(0)
        for kwargs in POLICIES.values():
            self.assertEqual(search(grid,(0,0),(0,0),**kwargs)['cost'],0)


if __name__=='__main__': unittest.main(verbosity=2)
