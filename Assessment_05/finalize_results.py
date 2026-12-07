"""Reconcile summary work with raw, mode-specific counters before reporting.

The representative path/spline is shared across modes. Counters must instead
come from each mode's measured records (not the cached-mode representative).
This postprocessing does not alter measurements or search execution.
"""
import hashlib
import json
from pathlib import Path
import sys

out=Path(sys.argv[1])
raw=json.loads((out/'raw_runs.json').read_text())
records=json.loads((out/'case_results.json').read_text())
summary=json.loads((out/'summary.json').read_text())
first={}
for row in raw:
    key=(row['case'],row['method'],row['mode'])
    work={k:v for k,v in row['metrics'].items() if not k.endswith('_ms')}
    if key in first:
        assert first[key]==work
    else:
        first[key]=work
corrected=[]
for row in records:
    key=(row['case'],row['method'],row['mode'])
    for field,value in first[key].items():
        if row['work'].get(field)!=value:
            corrected.append(dict(case=row['case'],method=row['method'],mode=row['mode'],field=field,
                                  old=row['work'].get(field),measured=value))
    row['work']=first[key]
for aggregate in summary['aggregates']:
    selected=[r for r in records if r['method']==aggregate['method'] and r['mode']==aggregate['mode'] and r['reachable']==aggregate['reachable']]
    for field in ('expansions','geometry_checks','frontier_distance_pairs','potential_pairs','frontier_bound_checks','witness_probes','witness_hits','witness_invalidations','early_rejections','completed_scans'):
        aggregate[field]=sum(r['work'][field] for r in selected)
for name,data in [('case_results.json',records),('summary.json',summary)]:
    (out/name).write_text(json.dumps(data,indent=2),encoding='utf-8')
audit=out/'counter_reconciliation.json'
if not audit.exists():
    audit.write_text(json.dumps(dict(source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                                    corrections=corrected,raw_measurements_unchanged=True),indent=2),encoding='utf-8')
print(f'Raw work counters reconciled for {len(records)} scenario/method/mode combinations.')
