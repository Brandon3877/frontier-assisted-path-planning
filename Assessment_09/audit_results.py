"""Reconcile raw evidence and historical coordinate-order controls."""
import hashlib
import json
from pathlib import Path
import sys
out=Path(sys.argv[1]); source=Path(__file__).parent
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
manifest=read(out/'manifest.json'); records=read(out/'case_results.json'); raw=read(out/'raw_runs.json')
assert all(hashlib.sha256((source/p).read_bytes()).hexdigest()==h for p,h in manifest['source_sha256'].items())
assert hashlib.sha256((source/'Experiment_plan.md').read_bytes()).hexdigest()==manifest['plan_sha256']
indexed={(r['case'],r['policy'],r['mode']):r for r in records}
for r in raw:
    counters={k:v for k,v in r['metrics'].items() if not k.endswith('_ms')}
    assert counters==indexed[r['case'],r['policy'],r['mode']]['work']
    assert counters['valid_geometry_checks']+counters['blocked_geometry_checks']==counters['geometry_checks']
    assert counters['collision_cache_lookups']==counters['collision_cache_hits']+counters['geometry_checks']
root=Path(__file__).resolve().parents[1]
compared=0
for folder,mapping in [('Assessment_08',{'endpoint':'O_coordinate','fixed_32':'H_coordinate'}),('Assessment_07',{'E_endpoint':'E_coordinate'})]:
    previous=read(root/folder/'case_results.json')
    if folder=='Assessment_07':
        candidates=sorted({r['policy'] for r in previous})
        euclidean=next(p for p in candidates if p.lower() in ('e_endpoint','euclidean_endpoint'))
        mapping={euclidean:'E_coordinate'}
    for r in previous:
        if r['policy'] not in mapping: continue
        current=indexed[r['case'],mapping[r['policy']],r['mode']]
        assert r['cost_m']==current['cost_m']
        for key,value in r['work'].items():
            assert value==current['work'][key],(folder,r['case'],key,value,current['work'][key])
        compared+=1
result=dict(source_hashes_match=True,plan_hash_matches=True,raw_records_reconciled=len(raw),historical_coordinate_records_match=compared,geometry_accounting=True)
(out/'audit.json').write_text(json.dumps(result,indent=2),encoding='utf-8'); print(json.dumps(result))
