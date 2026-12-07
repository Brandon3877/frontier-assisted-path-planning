"""Equivalent stopping predicates; preserve both floating-point sum orders.

In exact arithmetic the two global minima agree. We retain the old calculation's
two orders and U <= max(LF, LB) + EPS test even at floating-point boundaries.
Only a current pair blocking BOTH bounds may be reused as an early-exit witness.
"""
import math
import numpy as np
from distance_metric import bridge_distance,METRICS

KINDS = ('scores', 'bound', 'early', 'witness')
EPS = 1e-10


def consultation(coordinates, opened, distance, upper, kind, witness=None,metric='euclidean'):
    if kind not in KINDS or metric not in METRICS:
        raise ValueError(kind)
    stats = dict(frontier_distance_pairs=0, potential_pairs=len(opened[0])*len(opened[1]),
                 witness_probes=0, witness_hits=0, witness_invalidations=0,
                 early_rejections=0, completed_scans=0)
    if kind == 'witness' and witness is not None:
        u,v = witness
        if u in opened[0] and v in opened[1]:
            stats['witness_probes'] = 1
            stats['frontier_distance_pairs'] = 1
            delta = coordinates[u]-coordinates[v]
            bridge = bridge_distance(delta[0],delta[1],metric)
            fore = distance[0][u]+(bridge+distance[1][v])
            back = distance[1][v]+(bridge+distance[0][u])
            if upper > fore+EPS and upper > back+EPS:
                stats['witness_hits'] = stats['early_rejections'] = 1
                return False,witness,stats
        else:
            stats['witness_invalidations'] = 1
    fronts = [np.array(sorted(s),dtype=int) for s in opened]
    candidates,opposite = fronts
    # Keep sorting and fixed coordinate order common; tune neither after timing.
    chunk = 8 if kind in ('early','witness') else 128
    mins = [math.inf,math.inf]
    if kind == 'scores':
        scores = [np.empty(len(candidates)),np.full(len(opposite),np.inf)]
    for offset in range(0,len(candidates),chunk):
        batch = candidates[offset:offset+chunk]
        delta = coordinates[batch,None,:]-coordinates[None,opposite,:]
        bridges = bridge_distance(delta[:,:,0],delta[:,:,1],metric)
        stats['frontier_distance_pairs'] += len(batch)*len(opposite)
        if kind == 'scores':
            scores[0][offset:offset+len(batch)] = distance[0][batch]+np.min(bridges+distance[1][opposite][None,:],axis=1)
            scores[1] = np.minimum(scores[1],distance[1][opposite]+np.min(bridges+distance[0][batch][:,None],axis=0))
        else:
            fore = distance[0][batch][:,None]+(bridges+distance[1][opposite][None,:])
            back = distance[1][opposite][None,:]+(bridges+distance[0][batch][:,None])
            mins[0] = min(mins[0],float(fore.min()))
            mins[1] = min(mins[1],float(back.min()))
            if kind in ('early','witness') and upper > max(mins)+EPS:
                stats['early_rejections'] = 1
                saved = None
                if kind == 'witness':
                    blocking = np.flatnonzero((upper > fore+EPS)&(upper > back+EPS))
                    if len(blocking):
                        row,col = np.unravel_index(int(blocking[0]),fore.shape)
                        saved = int(batch[row]),int(opposite[col])
                return False,saved,stats
    if kind == 'scores':
        mins = [float(s.min()) for s in scores]
    stats['completed_scans'] = 1
    return bool(upper <= max(mins)+EPS),None,stats
