"""Build the step 3 chart from reviewed scores."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

out=Path(__file__).parent/'evaluation/agent-v3'
rows=list(csv.DictReader((out/'comparison.csv').open()))
assert len(rows)==2
fig,axes=plt.subplots(1,3,figsize=(11,4.2))
fig.subplots_adjust(left=.07,right=.96,top=.68,bottom=.22,wspace=.4)
fig.text(.05,.86,'ProductMind AI   /   Full chatbot results',fontsize=18,weight='bold',color='#17344d')
for ax,(title,b,a,total) in zip(axes,[('Correct replies','before','after',170),('Correct follow-ups','before_followups','after_followups',20),('Exact search calls','old_search','new_search',20)]):
    for offset,key,color,label in [(-.18,b,'#8495ac','Step 2'),(.18,a,'#00796b','Step 3')]:
        bar=ax.bar([offset,1+offset],[int(r[key]) for r in rows],width=.34,color=color,label=label)
        ax.bar_label(bar,padding=3)
    ax.set_title(title+' / '+str(total),loc='left',fontsize=12,weight='bold')
    ax.set_xticks([0,1],['Qwen','SmolLM2'])
    ax.set_ylim(0,total*1.2)
    ax.set_yticks([0,total/2,total])
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0)
    ax.set_axisbelow(True)
    ax.grid(axis='y',alpha=.2)
fig.legend(*axes[0].get_legend_handles_labels(),loc='upper right',bbox_to_anchor=(.96,.96),ncol=2,frameon=False)
fig.text(.05,.06,'Same 150 English conversations per model. Exact search calls require the correct tool, product query and a returned result.',fontsize=9)
fig.savefig(out/'results.png',dpi=150)
