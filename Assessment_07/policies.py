POLICIES={
    'E_endpoint':dict(method='endpoint',endpoint_metric='euclidean',bridge_metric='euclidean'),
    'E_E_hybrid1':dict(method='witness_1',endpoint_metric='euclidean',bridge_metric='euclidean'),
    'E_E_hybrid32':dict(method='witness_32',endpoint_metric='euclidean',bridge_metric='euclidean'),
    'O_endpoint':dict(method='endpoint',endpoint_metric='octile',bridge_metric='euclidean'),
    'O_E_hybrid1':dict(method='witness_1',endpoint_metric='octile',bridge_metric='euclidean'),
    'O_E_hybrid32':dict(method='witness_32',endpoint_metric='octile',bridge_metric='euclidean'),
    'O_O_hybrid1':dict(method='witness_1',endpoint_metric='octile',bridge_metric='octile'),
    'O_O_hybrid32':dict(method='witness_32',endpoint_metric='octile',bridge_metric='octile'),
}
ORDER_BY_MODE={'cached_connections':'geometry_first','on_demand_checks':'cost_first'}

def endpoint_control(policy):
    return policy[0]+'_endpoint'
