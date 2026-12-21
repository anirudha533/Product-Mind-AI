from compare_retrieval import compare,NEW
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
import numpy as np

rows,answers=compare()
fig=plt.figure(figsize=(11,6),facecolor='white')
ink='#172d45'
fig.text(.06,.91,'PRODUCTMIND  /  RETRIEVAL TEST',color='#247477',weight='bold')
fig.text(.06,.81,'Can the chatbot find the right product and answer?',fontsize=20,color=ink,weight='bold')
fig.text(.06,.74,'Same 170 English customer turns in every run  •  Clean v2 adapters  •  Tool rules unchanged',color='#48627d')
for i,(title,fmt,d) in enumerate([('Correct SKU in retrieved passage','hit','labelled_searches'),('Correct customer replies','correct','total')]):
    ax=fig.add_axes([.195+i*.41,.21,.33,.43])
    for j,(key,color) in enumerate([('old','#8197ac'),('new','#097975')]):
        data=[100*r[key+'_'+fmt]/r[d] for r in rows]
        b=ax.barh(np.arange(4)+(j-.5)*.33,data,height=.28,color=color,label='Before' if not j else 'After')
        for bar,val in zip(b,data):
            ax.text(val+2,bar.get_y()+bar.get_height()/2,f'{val:.1f}%',va='center',color=ink,fontsize=9)
    ax.set_yticks(range(4),['Qwen + RAG','SmolLM2 + RAG','Qwen agent','SmolLM2 agent'] if not i else ['']*4)
    ax.invert_yaxis()
    ax.set_xlim(0,120)
    ax.set_xticks([0,25,50,75,100])
    ax.tick_params(colors=ink,length=0,pad=6)
    ax.set_axisbelow(True)
    ax.grid(axis='x',alpha=.25)
    ax.spines[:].set_visible(False)
    ax.set_title(title,color=ink,loc='left',weight='bold',pad=13)
    if i==0:fig.legend(*ax.get_legend_handles_labels(),ncol=2,loc='upper right',bbox_to_anchor=(.94,.97),frameon=False)
fig.text(.06,.072,'SKU checks cover labelled searches only (150 for RAG, 131 for the full agent). Reply scores include reviewed paraphrases.',fontsize=9,color=ink)
fig.savefig(NEW/'comparison.png',dpi=155)
