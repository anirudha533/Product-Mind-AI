"""Create the comparison report and charts. Requires matplotlib."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.colors import LinearSegmentedColormap
from textwrap import fill
import numpy as np
from score_five_way import *

labels=['Original','Original + RAG','Tuned','Tuned + RAG','Full agent']
models=['Qwen 2.5','SmolLM2']
colors=['#2559bf','#09816f']
ink='#142942'
plt.rcParams.update({'font.size':10,'text.color':ink,'axes.labelcolor':ink,'axes.edgecolor':'#bacbda',
 'ytick.color':ink,'xtick.color':ink,'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False})
def frame(title,sub,n):
    f=plt.figure(figsize=(12,7.4),facecolor='white')
    f.text(.055,.925,'PRODUCTMIND AI    /    ENGLISH SUPPORT EVALUATION                                      %02d    /    05'%n,color=colors[0],weight='bold')
    f.text(.055,.845,title,fontsize=23,weight='bold')
    f.text(.055,.79,sub,fontsize=11,color='#445979')
    return f
def save(f,key,note,pdf):
    f.text(.055,.043,fill(note,148),fontsize=9.5,color='#42556f',linespacing=1.5)
    f.savefig(OUT/(key+'.png'),dpi=160)
    pdf.savefig(f)
    plt.close(f)
def losses():
    data={}
    for m in MODELS:
        run=(json.loads((ROOT/'final_release.json').read_text())[m]['id'] if m=='qwen'
             else 'clean-v2/smol/runs/'+json.loads((ROOT/'training/evaluation/clean-v2/selection.json').read_text())[m]['best'])
        log=ROOT/'training/adapters'/run/'train.log'
        if not log.exists():return json.loads((OUT/'losses.json').read_text())
        txt=re.sub(r'\x1b\[[0-9;]*m','',log.read_text())
        data[m]={k:[[int(i),float(v)] for i,v in re.findall(r'(?m)^\s*(\d+)\s+'+prefix+r'(\d+\.\d+)\s+',txt)] for k,prefix in [('train',''),('valid',r'val\s+')]}
    (OUT/'losses.json').write_text(json.dumps(data))
    return data

def report():
    summary,rows=aggregate()
    with PdfPages(OUT/'ProductMind-evaluation.pdf') as pdf:
        f=frame('How often did the customer get a correct reply?',
            '150 conversations   /   170 customer turns per setup   /   1,700 replies in total',1)
        ax=f.add_axes([.225,.18,.68,.54])
        y=np.arange(5)
        for j in range(2):
            counts=[r['correct'] for r in summary[j::2]]
            for i,c in enumerate(counts):
                w=100*c/170
                ax.barh(i+(j-.5)*.34,w,.28,color=colors[j],label=models[j] if not i else None)
                ax.text(w+1,i+(j-.5)*.34,f'{w:.1f}%  ({c}/170)',va='center',weight='bold',color=colors[j])
        ax.set(yticks=y,yticklabels=labels,xlim=(0,127),xticks=range(0,101,20))
        ax.invert_yaxis();ax.set_axisbelow(True);ax.grid(axis='x',color='#e3eaf3')
        ax.legend(loc='upper right',frameon=False,ncol=2,bbox_to_anchor=(1,1.13))
        save(f,'accuracy','RAG searches the local knowledge base. Tuned runs use Qwen Expanded v3 and SmolLM2 Clean v2. Each full agent keeps its designated model and uses the live chat rules, tools and memory. Scores include reviewed equivalent answers.',pdf)
        f=frame('Response time and memory use','Warm runs on one Apple Silicon Mac. Lower values are better for both measures.',2)
        for j,(key,title,unit) in enumerate([('mean_s','Mean time per reply','s'),('peak_gib','Peak MLX allocation','GiB')]):
            ax=f.add_axes([.205+j*.402,.2,.35,.47])
            for k in range(2):
                vs=[x[key] for x in summary[k::2]]
                p=ax.barh(y+(k-.5)*.35,vs,.28,color=colors[k],label=models[k])
                ax.bar_label(p,fmt='%.2f',padding=3,fontsize=9)
            ax.set_xlim(0,max(x[key] for x in summary)*1.22)
            ax.set_yticks(y,labels if not j else ['']*5)
            ax.invert_yaxis();ax.set_title(title+' ('+unit+')',loc='left',weight='bold',pad=12)
            if not j:ax.legend(ncol=2,loc='upper left',bbox_to_anchor=(0,-.085),frameon=False)
        save(f,'resources','Time includes live retrieval or tool work where applicable. Loading, warm-up and browser time are excluded. MLX memory excludes the separate Ollama process. Process RSS overlaps MLX and is recorded separately in the CSV.',pdf)
        f=frame('Which tasks worked best?','Reviewed correct replies by category, as a percentage. Numbers in parentheses show turns per setup.',3)
        cats=['product','policy','recommendation','troubleshooting','conversation','tool','unknown']
        cmap=LinearSegmentedColormap.from_list('blue',['#f0f5fa','#9fd2e2','#356db8','#132e68'])
        for j,m in enumerate(MODELS):
            ax=f.add_axes([.225+j*.37,.245,.348,.43])
            mat=[]
            counts=Counter(x['category'] for x in GOLD)
            for c in cats:
                mat.append([100*sum(x['correct'] for x in rows if x['category']==c and x['model']==m and x['arm']==a)/counts[c] for a in ARMS])
            ax.imshow(mat,aspect='auto',cmap=cmap,vmin=0,vmax=100)
            ax.set_xticks(range(5),['Original','+ RAG','Tuned','+ RAG','Agent'],fontsize=9)
            ax.set_yticks(range(7),[f'{c.capitalize()} ({counts[c]})' for c in cats] if not j else ['']*7)
            ax.set_title(models[j],weight='bold',pad=12)
            for i,line in enumerate(mat):
                for k,val in enumerate(line):
                    ax.text(k,i,f'{val:.0f}',va='center',ha='center',color='white' if val>56 else ink)
        save(f,'categories','Each + RAG column adds search to the column immediately to its left. Tool measures customer answers to catalogue questions. Actual tool execution is counted separately. Unknown asks about information absent from the documents.',pdf)
        f=frame('What changed during training?','Final continuation runs for Qwen Expanded v3 and SmolLM2 Clean v2. Lower loss means a closer fit to the reference answers.',4)
        data=losses()
        for k,m in enumerate(MODELS):
            ax=f.add_axes([.085+.47*k,.215,.39,.45])
            for series,style,col in [('train','-',colors[k]),('valid','o-','#c65531')]:
                pts=np.array(data[m][series])
                ax.plot(pts[:,0],pts[:,1],style,color=col,label='Training' if series=='train' else 'Validation',lw=1.3,ms=4)
            ax.set_yscale('log');ax.grid(axis='y',alpha=.3);ax.set_xlabel('Training step');ax.set_ylabel('Loss (log scale)')
            ax.set_title(models[k],weight='bold',pad=12);ax.legend(frameon=False)
        save(f,'loss','Loss is measured on training batches and periodic validation samples. It does not measure whether live search found the right evidence. The runs used different data and step counts. Compare trends within each panel.',pdf)
        f=frame('Where did the system need extra checks?',
                'Flags cover selected numbers and product codes. A flagged answer needs review. Other mistakes can go undetected.',5)
        for j,(key,title) in enumerate([('flagged','Replies flagged out of 170'),('generated','Replies with a model call')]):
            ax=f.add_axes([.205+j*.402,.2,.35,.47])
            for k in range(2):
                values=[x[key] for x in summary[k::2]]
                bars=ax.barh(y+(k-.5)*.35,values,.28,color=colors[k],label=models[k])
                ax.bar_label(bars,padding=3,fontsize=9)
            ax.set_xlim(0,max(1,max(x[key] for x in summary))*1.2)
            ax.set_yticks(y,labels if not j else ['']*5)
            ax.invert_yaxis()
            ax.set_title(title,loc='left',weight='bold',pad=12)
            if not j:ax.legend(ncol=2,loc='upper left',bbox_to_anchor=(0,-.085),frameon=False)
        save(f,'checks','Tools can bypass generation. App rules can also replace a model draft. This affects response time and how much the selected model contributes. The flag counts alone cannot measure hallucination rates.',pdf)
if __name__=='__main__':report()
