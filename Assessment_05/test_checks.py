import math
import json
import unittest
import numpy as np
from frontier_check import consultation,KINDS,EPS
from search_core import search,METHODS
from test_search import small_graph


class CheckTests(unittest.TestCase):
    def test_random_snapshots_and_threshold_boundaries(self):
        rng=np.random.default_rng(903)
        for seed in range(60):
            n=45
            coords=rng.normal(size=(n,2))*10**(seed%7)
            opened=[set(rng.choice(n,size=17,replace=False)),set(rng.choice(n,size=19,replace=False))]
            distance=[rng.uniform(0,100,n)*10**(seed%7) for _ in range(2)]
            f,b=sorted(opened[0]),sorted(opened[1])
            delta=coords[f,None,:]-coords[None,b,:]
            bridge=np.hypot(delta[:,:,0],delta[:,:,1])
            lf=float((distance[0][f,None]+(bridge+distance[1][None,b])).min())
            lb=float((distance[1][None,b]+(bridge+distance[0][f,None])).min())
            boundary=max(lf,lb)+EPS
            for upper in (boundary-2, boundary, np.nextafter(boundary,-np.inf),np.nextafter(boundary,np.inf),boundary+2):
                expected=upper<=boundary
                for kind in KINDS:
                    result,witness,stats=consultation(coords,opened,distance,upper,kind)
                    self.assertEqual(result,expected,(seed,upper,kind))
                    if witness is not None:
                        again,_,_=consultation(coords,opened,distance,upper,kind,witness)
                        self.assertEqual(again,expected)

    def test_witness_membership_cost_and_incumbent_are_refreshed(self):
        coords=np.array([[0.,0.],[1.,0.],[2.,0.],[3.,0.]])
        opened=[{0,1},{2,3}]
        distance=[np.zeros(4),np.zeros(4)]
        stop,witness,_=consultation(coords,opened,distance,10.,'witness')
        self.assertFalse(stop)
        self.assertIsNotNone(witness)
        _,_,stats=consultation(coords,opened,distance,10.,'witness',witness)
        self.assertEqual(stats['witness_hits'],1)
        # Improved incumbent makes the old low pair no longer a blocker.
        self.assertTrue(consultation(coords,opened,distance,.5,'witness',witness)[0])
        distance[0][:]=20
        self.assertTrue(consultation(coords,opened,distance,10.,'witness',witness)[0])
        opened[0].remove(witness[0])
        _,_,stats=consultation(coords,opened,distance,10.,'witness',witness)
        self.assertEqual(stats['witness_invalidations'],1)

    def test_equal_search_and_consultation_traces(self):
        for seed in range(20):
            grid=small_graph(seed)
            for interval in (1,32):
                base=search(grid,(0,0),(9,7),f'scores_{interval}',trace=True)
                for kind in KINDS[1:]:
                    result=search(grid,(0,0),(9,7),f'{kind}_{interval}',trace=True)
                    self.assertEqual(result['trace'],base['trace'])
                    self.assertEqual(result['check_trace'],base['check_trace'])
                    json.dumps(result['check_trace'])
                    np.testing.assert_array_equal(result['path'],base['path'])


if __name__=='__main__':
    unittest.main(verbosity=2)
