"""Check the selected local adapters through the same chat backend used by /chat."""
from score_step8 import *
import ask_novatech as app,conversation,model_activation
import tempfile
from pathlib import Path
def check():
    records=[]
    for name,selection in json.loads((out/'selection.json').read_text()).items():
        assert model_activation.active(name)[0]==selection['id']
        app.routed_answer=lambda q,c,s:(name,app.tuned_answer(name,q,c))
        with tempfile.TemporaryDirectory() as tmp:
            for i,(tag,q,target) in enumerate(questions[36:],37):
                if i in [37,43]:memory={}
                a,memory=conversation.chat_turn(q,memory,Path(tmp)/'demo.db')
                records.append(dict(model=name,id=i,question=q,target=target,answer=a))
                print(name,i,clean(a)[:120],flush=True)
    (out/'verification.json').write_text(json.dumps(records,indent=2))
if __name__=='__main__':check()
