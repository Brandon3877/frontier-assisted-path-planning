import json,hashlib
from pathlib import Path
import sys
out=Path(sys.argv[1]); source=Path(__file__).parent
root=Path(__file__).resolve().parents[1]
read=lambda name:json.loads((out/name).read_text(encoding='utf-8'))
digest=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
m=read('manifest.json'); s=read('summary.json'); rows=read('case_diagnostics.json'); events=read('frontier_events.json')
for name,h in m['source_sha256'].items(): assert digest(source/name)==h
assert digest(source/'Experiment_plan.md')==m['plan_sha256']
for mapping in ('input_sha256','frozen_candidate_sha256'):
    for name,h in m[mapping].items(): assert digest(root/name)==h
from circle_planner import DEFAULT_REPOSITORY
for name,h in m['upstream_python_sha256'].items(): assert digest(DEFAULT_REPOSITORY/name)==h
for r in rows:
    nb,nf,ne=(r[k] for k in ('baseline_expansions','fixed32_expansions','earliest_stop_expansion'))
    es=events[r['case']]['events']; successes=[e['expansion'] for e in es if e['frontier_permits'] and e['expansion']<nb]
    assert ne==(min(successes) if successes else nb)
    assert nb-ne==r['potential_expansions_saved']; assert nb-nf==r['captured_expansions']; assert nf-ne==r['missed_expansions']
    assert r['policies']['every1']['work']['expansions']==ne
    if not r['reachable']: assert not es
for a in s['aggregates']:
    selected=[r for r in rows if r['mode']=='on_demand_checks' and r['reachable'] and (a['group']=='all' or r['group']==a['group'])]
    for field in ('baseline_expansions','fixed32_expansions','earliest_stop_expansion','potential_expansions_saved','captured_expansions','missed_expansions','potential_geometry_saved','captured_geometry_saved'):
        assert sum(r[field] for r in selected)==a[field]
result=dict(source_and_protocol_hashes_match=True,input_hashes_match=True,frozen_candidate_unchanged=True,upstream_unchanged=True,case_mode_records_reconciled=len(rows),aggregate_groups_reconciled=len(s['aggregates']),earliest_events_match_every_expansion=True)
(out/'audit.json').write_text(json.dumps(result,indent=2),encoding='utf-8'); print(json.dumps(result))
