POLICIES={
    'endpoint':dict(method='endpoint',endpoint_metric='octile',bridge_metric='euclidean'),
    'fixed_1':dict(method='witness_1',endpoint_metric='octile',bridge_metric='euclidean'),
    'fixed_32':dict(method='witness_32',endpoint_metric='octile',bridge_metric='euclidean'),
    'backoff':dict(method='adaptive_backoff',endpoint_metric='octile',bridge_metric='euclidean'),
    'backoff_reset':dict(method='adaptive_reset',endpoint_metric='octile',bridge_metric='euclidean'),
}
ORDER_BY_MODE={'cached_connections':'geometry_first','on_demand_checks':'cost_first'}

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
