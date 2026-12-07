"""Regenerate the two Results draft figures from saved or fresh evidence (MIT)."""
import argparse,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

root=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--evaluation',type=Path,default=root/'Assessment_10')
parser.add_argument('--diagnostic',type=Path,default=root/'Assessment_11')
parser.add_argument('--out',type=Path,required=True)
args=parser.parse_args()
args.out.mkdir(parents=True,exist_ok=True)
records=json.loads((args.evaluation/'case_results.json').read_text(encoding='utf-8'))
diagnostic=json.loads((args.diagnostic/'summary.json').read_text(encoding='utf-8'))
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.titlesize':10,
                     'axes.labelsize':9,'xtick.labelsize':8,'ytick.labelsize':8,
                     'axes.spines.top':False,'axes.spines.right':False,
                     'savefig.facecolor':'white','figure.facecolor':'white'})
teal,orange='#287C78','#C46E24'
ratios_by_outcome={}
for reachable in (True,False):
    base={r['case']:r for r in records if r['policy']=='O_screened' and r['reachable']==reachable and r['mode']=='on_demand_checks'}
    rows=[r for r in records if r['policy']=='H_optimized' and r['reachable']==reachable and r['mode']=='on_demand_checks']
    ratios_by_outcome[reachable]=sorted(r['median_search_ms']/base[r['case']]['median_search_ms'] for r in rows)
all_ratios=sum(ratios_by_outcome.values(),[])
fig,axes=plt.subplots(1,2,figsize=(6.95,2.85),sharey=True,gridspec_kw={'width_ratios':[2.1,1]})
for ax,reachable,label in zip(axes,[True,False],['(a) Reachable queries','(b) No valid route']):
    ratios=ratios_by_outcome[reachable]; x=np.arange(1,len(ratios)+1)
    colors=[orange if v>1 else teal for v in ratios]
    ax.axhline(1,color='#666666',lw=1,ls='--',zorder=1)
    ax.vlines(x,1,ratios,colors=colors,lw=.8,alpha=.65,zorder=2)
    ax.scatter(x,ratios,c=colors,s=14,zorder=3)
    ax.set_title(label,loc='left',fontweight='bold',pad=8)
    ax.text(.03,.95,f'{sum(r>1 for r in ratios)}/{len(ratios)} above 1',transform=ax.transAxes,va='top',fontsize=9)
    ax.set_ylim(min(.78,min(all_ratios)-.03),max(1.18,max(all_ratios)+.03))
    ax.set_xlim(0,len(ratios)+1)
    ax.set_xticks([1,20,40,61] if reachable else [1,6,11])
    ax.set_xlabel('Query rank within outcome');ax.grid(axis='y',color='#E4E4E4',lw=.5)
axes[0].set_ylabel('Hybrid / octile baseline\nmedian search time')
fig.subplots_adjust(left=.11,right=.99,bottom=.22,top=.87,wspace=.17)
fig.savefig(args.out/'Figure_2_case_timing.png',dpi=300);plt.close(fig)
groups=diagnostic['aggregates'][:4]
saved=[g['captured_expansions'] for g in groups];missed=[g['missed_expansions'] for g in groups]
fig,ax=plt.subplots(figsize=(6.95,2.55));y=np.arange(4)
ax.barh(y,saved,color=teal,height=.58,label='Saved by fixed-32')
ax.barh(y,missed,left=saved,color=orange,height=.58,label='Additional with perfect timing')
names=['Original development','Later variations','New structured','New generated']
ax.set_yticks(y,[f'{name} ({g["reachable"]})' for name,g in zip(names,groups)]);ax.invert_yaxis()
for i,(s,m) in enumerate(zip(saved,missed)):
    if s: ax.text(s/2,i,str(s),ha='center',va='center',color='white',fontsize=9)
    if m>=30: ax.text(s+m/2,i,str(m),ha='center',va='center',color='white',fontsize=8)
    ax.text(s+m+12,i,str(s+m),va='center',fontsize=9)
ax.set_xlim(0,840);ax.set_xticks([0,200,400,600,800])
ax.set_xlabel('Expansions avoidable relative to the octile baseline')
ax.grid(axis='x',color='#E4E4E4',lw=.5);ax.set_axisbelow(True)
ax.legend(loc='lower left',bbox_to_anchor=(-.01,1.01),ncol=2,frameon=False,fontsize=8.5,handlelength=1.2,columnspacing=1)
fig.subplots_adjust(left=.285,right=.99,bottom=.23,top=.83)
fig.savefig(args.out/'Figure_3_stopping_opportunity.png',dpi=300);plt.close(fig)
(args.out/'figure_data.json').write_text(json.dumps(dict(timing_ratios={str(k):v for k,v in ratios_by_outcome.items()},stopping_groups=groups),indent=2),encoding='utf-8')
print(f'Created two figures and their numerical data in {args.out}')
