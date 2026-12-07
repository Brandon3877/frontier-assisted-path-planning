"""Post-measurement trace explanation; excluded from benchmark timing."""
import json
from pathlib import Path
import sys
from search_core import prepare_grid,search,PAIRS
from policies import suite,POLICIES,ORDER_BY_MODE
out=Path(sys.argv[1]); results=[]
for layout in ('open','repository'):
    grid=prepare_grid(layout,suite()[layout]); start,goal=PAIRS[0]
    for policy in ('O_coordinate','O_higher_g'):
        result=search(grid,start,goal,mode='on_demand_checks',order=ORDER_BY_MODE['on_demand_checks'],trace=True,**POLICIES[policy])
        seen={(0,grid.indices[start]),(1,grid.indices[goal])}; discoveries=improvements=0
        for direction,parent,child,cost in result['update_trace']:
            if (direction,child) in seen: improvements+=1
            else: discoveries+=1; seen.add((direction,child))
        results.append(dict(case=layout+'_1',policy=policy,first_discoveries=discoveries,improvements_to_discovered=improvements,
                            first_route_cost=result['metrics']['first_solution_cost'],final_cost=result['cost'],
                            expansions=result['metrics']['expansions'],first_route_expansion=result['metrics']['first_solution_expansion'],
                            geometry_checks=result['metrics']['geometry_checks']))
(out/'route_diagnostics.json').write_text(json.dumps(results,indent=2),encoding='utf-8'); print(json.dumps(results,indent=2))
