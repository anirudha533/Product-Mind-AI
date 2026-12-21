"""Replay the reviewed Step 8 transcripts with both active adapters and isolated tickets."""
from score_step8 import ROOT, questions, clean, json, out
import ask_novatech as app
import model_activation
import conversation
from tempfile import TemporaryDirectory
from pathlib import Path

def main():
    report=[]
    selection=json.loads((ROOT/'final_release.json').read_text())
    verification=json.loads((out/'verification.json').read_text())
    for name,release in selection.items():
        assert model_activation.active(name)[0]==release['id']
        baseline=list(map(json.loads,(out/'final'/release['adapter']/(name+'.jsonl')).read_text().splitlines()))
        expected=[r['answer'] for r in baseline[:36]]+[r['answer'] for r in verification if r['model']==name]
        assert len(expected)==len(questions)==48
        app.routed_answer=lambda q,c,s:(name,app.tuned_answer(name,q,c))
        with TemporaryDirectory() as folder:
            for i,((tag,q,_),wanted) in enumerate(zip(questions,expected),1):
                if i%6==1:
                    state={}
                    db=Path(folder)/f'{i}.db'
                answer,state=conversation.chat_turn(q,state,db)
                same=clean(answer)==clean(wanted)
                report.append(dict(model=name,id=i,question=q,answer=answer,matched=same))
                if not same:print(name,i,clean(answer),flush=True)
                if i%12==0:print(name,i,flush=True)
    path=out.parent/'step9'
    path.mkdir(exist_ok=True)
    (path/'replay.json').write_text(json.dumps(report,indent=2)+'\n')
    print(sum(r['matched'] for r in report),'of',len(report),'reproduced')
if __name__=='__main__':main()
