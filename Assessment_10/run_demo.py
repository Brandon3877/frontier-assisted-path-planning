"""Run the integrated safe planner and save its route, certificate and picture."""
import argparse,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle
from matplotlib.collections import PatchCollection
import numpy as np
from safe_hybrid import plan_safe_path
from search_core import map_suite
from policies import suite
from circle_planner import RobotConfig

parser=argparse.ArgumentParser()
parser.add_argument('--out',type=Path,default=Path(__file__).parent/'demo_output')
parser.add_argument('--layout',default='repository',choices=list(map_suite())+list(suite()))
parser.add_argument('--start',nargs=2,type=int,default=(5,5)); parser.add_argument('--goal',nargs=2,type=int,default=(45,25))
args=parser.parse_args(); args.out.mkdir(parents=True,exist_ok=True)
maps={**map_suite(),**suite()}; obstacles=maps[args.layout]; outputs={}
for mode in ('on_demand_checks','cached_connections'):
    answer=plan_safe_path(obstacles,args.start,args.goal,mode); outputs[mode]=answer
    (args.out/(mode+'.json')).write_text(json.dumps(answer,indent=2),encoding='utf-8')
assert outputs['on_demand_checks']['grid_path_m']==outputs['cached_connections']['grid_path_m']
assert outputs['on_demand_checks']['path_m']==outputs['cached_connections']['path_m']
answer=outputs['on_demand_checks']; config=RobotConfig()
fig,ax=plt.subplots(figsize=(11,7),layout='constrained')
ax.add_collection(PatchCollection([Rectangle((x-.5,y-.5),1,1) for x,y in obstacles],facecolor='#4e5964',edgecolor='none'))
if answer['path_m'] is not None:
    grid=np.array(answer['grid_path_m']); path=np.array(answer['path_m'])
    ax.plot(grid[:,0],grid[:,1],color='#87b3c3',lw=3,label='Validated grid path')
    ax.plot(path[:,0],path[:,1],color='#c67825',lw=2,label='Certified output path')
    point=path[len(path)//2]
    ax.add_patch(Circle(point,config.body_radius_m,fill=False,ec='#287c5c',lw=2,label='Robot enclosing circle'))
    ax.add_patch(Circle(point,config.required_centre_clearance_m,fill=False,ec='#287c5c',lw=1,ls='--',label='Circle + required clearance'))
ax.scatter(*args.start,c='#238353',s=65,label='Start',zorder=5); ax.scatter(*args.goal,c='#b63742',s=100,marker='*',label='Goal',zorder=5)
ax.set(xlim=(-1,51),ylim=(-1,31),aspect='equal',xlabel='x (m)',ylabel='y (m)',title='Optimized safe hybrid: '+args.layout)
ax.legend(loc='upper center',bbox_to_anchor=(.5,-.1),ncol=3,fontsize=9)
fig.savefig(args.out/'safe_hybrid_demo.png',dpi=160); plt.close(fig)
compact={m:{k:a[k] for k in ('status','grid_cost_m','preparation_ms','smoothing_validation_ms','planning_and_validation_ms','total_wall_ms')}|{'search_ms':a['metrics']['search_ms']} for m,a in outputs.items()}
(args.out/'demo_summary.json').write_text(json.dumps(compact,indent=2),encoding='utf-8'); print(json.dumps(compact,indent=2))
