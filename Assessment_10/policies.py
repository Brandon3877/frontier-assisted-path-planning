"""Frozen integration choices selected from Assessments 04--09."""
POLICIES={
 'E_reference':dict(method='endpoint',endpoint_metric='euclidean',bridge_metric='euclidean',tie_break='coordinate'),
 'E_screened':dict(method='endpoint',endpoint_metric='euclidean',bridge_metric='euclidean',tie_break='coordinate'),
 'O_screened':dict(method='endpoint',endpoint_metric='octile',bridge_metric='euclidean',tie_break='coordinate'),
 'H_optimized':dict(method='witness_32',endpoint_metric='octile',bridge_metric='euclidean',tie_break='coordinate'),
}
def collision_order(policy,mode):
    return 'geometry_first' if mode=='cached_connections' or policy=='E_reference' else 'cost_first'
def endpoint_control(policy):
    return {'E_reference':'E_reference','E_screened':'E_reference','O_screened':'O_screened','H_optimized':'O_screened'}[policy]
def coordinate_control(policy): return 'E_reference'

def suite():
    """New layouts fixed without checking any planner outcome."""
    import random
    border={(x,y) for x in range(51) for y in (0,30)}|{(x,y) for x in (0,50) for y in range(31)}
    rect=lambda x0,x1,y0,y1:{(x,y) for x in range(x0,x1+1) for y in range(y0,y1+1)}
    layouts={
      'horizontal_left':border|rect(0,28,11,11),
      'horizontal_right':border|rect(22,50,19,19),
      'short_column':border|rect(19,19,12,18),
      'twin_islands':border|rect(18,20,12,14)|rect(33,35,17,19),
      'elbow':border|rect(25,25,11,20)|rect(25,36,11,11),
      'open_u':border|rect(34,34,10,20)|rect(20,34,10,10)|rect(20,34,20,20),
      'offset_bars':border|rect(0,18,12,12)|rect(32,50,19,19),
      'sealed_horizontal':border|rect(0,50,15,15),
      'sealed_column':border|rect(31,31,0,30),
    }
    for seed in (171,389,641):
        rng=random.Random(seed); obstacles=set(border)
        for _ in range(3):
            x,y=rng.randint(13,37),rng.randint(9,21)
            obstacles|=rect(x,x+rng.randint(0,2),y,y+rng.randint(0,2))
        layouts[f'scatter_{seed}']=obstacles
    return layouts

def endpoint_pairs(grid,index):
    """Six distinct safe, well-separated endpoint pairs; no connectivity filtering."""
    import random,math
    rng=random.Random(2026092710+index)
    nodes=sorted(grid.indices); pairs=[]
    for _ in range(100000):
        start,goal=rng.sample(nodes,2)
        if math.dist(start,goal)>=20 and (start,goal) not in pairs:
            pairs.append((start,goal))
            if len(pairs)==6: return pairs
    raise RuntimeError('Protocol cannot select six endpoint pairs; do not silently change rules.')
