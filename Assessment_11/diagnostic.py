"""Independent complete-frontier minima along an unchanged baseline trace."""
import numpy as np
from frontier_check import consultation,EPS

def full_bounds(coordinates,opened,distance):
    left,right=(np.array(sorted(s),dtype=int) for s in opened)
    if not len(left) or not len(right): raise ValueError('No pair bound for an empty frontier')
    lf=lb=float('inf')
    for start in range(0,len(left),64):
        batch=left[start:start+64]
        dx=coordinates[batch,0,None]-coordinates[right,0][None,:]
        dy=coordinates[batch,1,None]-coordinates[right,1][None,:]
        bridge=np.hypot(dx,dy)
        lf=min(lf,float((distance[0][batch,None]+(bridge+distance[1][right][None,:])).min()))
        lb=min(lb,float((distance[1][right][None,:]+(bridge+distance[0][batch,None])).min()))
    return lf,lb

class Observer:
    def __init__(self,coordinates):
        self.coordinates=coordinates; self.events=[]; self.witness=None
    def __call__(self,n,upper,bounds,opened,distance,metrics):
        lf,lb=full_bounds(self.coordinates,opened,distance)
        permits=bool(upper<=max(lf,lb)+EPS)
        # Cross-check the production complete scan, early exit and remembered
        # pair implementation against independently computed full minima.
        for kind in ('bound','early','witness'):
            stop,witness,counts=consultation(self.coordinates,opened,distance,upper,kind,self.witness if kind=='witness' else None)
            assert stop==permits,(n,kind,upper,lf,lb)
            if kind=='witness': self.witness=witness
        self.events.append(dict(expansion=n,incumbent_cost=upper,endpoint_lower_bounds=list(map(float,bounds)),
                                frontier_lower_bounds=[lf,lb],endpoint_permits=bool(upper<=max(bounds)+EPS),
                                frontier_permits=permits,frontier_sizes=list(map(len,opened)),
                                complete_pair_count=len(opened[0])*len(opened[1]),
                                geometry_checks=metrics['geometry_checks'],accepted_relaxations=metrics['accepted_relaxations']))

def opportunity(events,baseline_expansions):
    earlier=[e for e in events if e['frontier_permits'] and e['expansion']<baseline_expansions]
    first=earlier[0] if earlier else None
    return dict(earliest_stop_expansion=first['expansion'] if first else baseline_expansions,
                first_strict_frontier_opportunity=first,
                potential_expansions_saved=baseline_expansions-(first['expansion'] if first else baseline_expansions),
                opportunity_expansions=[e['expansion'] for e in earlier])
