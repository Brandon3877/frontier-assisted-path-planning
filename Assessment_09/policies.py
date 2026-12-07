POLICIES={
    'E_coordinate':dict(method='endpoint',endpoint_metric='euclidean',bridge_metric='euclidean',tie_break='coordinate'),
    'E_higher_g':dict(method='endpoint',endpoint_metric='euclidean',bridge_metric='euclidean',tie_break='higher_g'),
    'O_coordinate':dict(method='endpoint',endpoint_metric='octile',bridge_metric='euclidean',tie_break='coordinate'),
    'O_higher_g':dict(method='endpoint',endpoint_metric='octile',bridge_metric='euclidean',tie_break='higher_g'),
    'H_coordinate':dict(method='witness_32',endpoint_metric='octile',bridge_metric='euclidean',tie_break='coordinate'),
    'H_higher_g':dict(method='witness_32',endpoint_metric='octile',bridge_metric='euclidean',tie_break='higher_g'),
}
ORDER_BY_MODE={'cached_connections':'geometry_first','on_demand_checks':'cost_first'}

def endpoint_control(p):
    return 'O_'+p.split('_',1)[1] if p.startswith('H_') else p

def coordinate_control(p):
    return p[0]+'_coordinate'

def suite():
    from search_core import map_suite
    maps=map_suite()
    border=set(maps['open'])
    maps.update({
        'new_offset_gate':border|{(22,y) for y in range(17)},
        'new_two_gates':border|{(27,y) for y in range(11,20)},
        'new_staggered':border|{(17,y) for y in range(16)}|{(35,y) for y in range(16,31)},
        'new_sealed':border|{(29,y) for y in range(31)},
    })
    return maps
