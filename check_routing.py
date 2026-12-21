"""Real local inference under controlled resource and failure signals."""
from unittest.mock import patch
import ask_novatech as app
import routing
from test_routing import DESK,WIFI,OK

real = app.tuned_answer
for question,offline,state,expected in [
    (WIFI,"qwen",OK,"smol"),
    (DESK,"smol",OK,"qwen"),
    (DESK,None,dict(OK,pressure="warning"),"qwen"),
    (DESK,None,dict(OK,pressure="critical"),"reference"),
]:
    def simulate(name,*args):
        if name==offline:
            raise RuntimeError("simulated outage")
        return real(name,*args)
    with patch.object(app,"tuned_answer",simulate),patch.object(routing,"resources",return_value=state):
        answer=app.reply(question)
        print(question,answer,flush=True)
        assert "Model: "+expected in answer
        if question==DESK:
            assert 'Room 12' in answer and 'recycling.txt' in answer
        else:
            assert 'password' in answer and 'troubleshooting.md' in answer
