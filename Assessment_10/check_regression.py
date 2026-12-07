"""Untimed compatibility with every Assessment 09 coordinate control."""
import json
from pathlib import Path
import sys
import numpy as np
from search_core import prepare_grid,search
from policies import POLICIES,collision_order
prior=Path(__file__).resolve().parents[1] / 'Assessment_09'
read=lambda name:json.loads((prior/name).read_text(encoding='utf-8'))
manifest=read('manifest.json'); previous=read('case_results.json'); paths=read('paths_and_splines.json')
cases={c['id']:c for c in manifest['cases']}
grids={n:prepare_grid(n,{tuple(p) for p in m['obstacles']}) for n,m in manifest['maps'].items()}
mapping={'E_coordinate':'E_screened','O_coordinate':'O_screened','H_coordinate':'H_optimized'}
checked=0
for old in previous:
    if old['policy'] not in mapping: continue
    p=mapping[old['policy']]; case=cases[old['case']]; mode=old['mode']
    result=search(grids[case['layout']],tuple(case['start']),tuple(case['goal']),mode=mode,order=collision_order(p,mode),**POLICIES[p])
    assert result['cost']==old['cost_m']
    assert {k:v for k,v in result['metrics'].items() if not k.endswith('_ms')}==old['work']
    pathkey=paths['references'][case['id']+'/'+old['policy']]
    expected=paths['validated_paths'][pathkey]['grid_path_m'] if pathkey else None
    np.testing.assert_array_equal(result['path'],expected); checked+=1
answer=dict(prior_cases=40,policy_mode_records_checked=checked,counters_costs_and_paths_unchanged=True)
Path(sys.argv[1]).write_text(json.dumps(answer,indent=2),encoding='utf-8'); print(json.dumps(answer))
