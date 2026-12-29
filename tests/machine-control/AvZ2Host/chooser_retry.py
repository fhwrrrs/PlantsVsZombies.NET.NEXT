from pathlib import Path
import importlib.util
q=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location("r4",q/"tools/avz-next/v2rt/host.py");h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
class Clock:
    now=0.
    def monotonic(self):return self.now
    def sleep(self,x):self.now+=x
h.time=Clock()
drag={"ok":False,"error":"user-dragging"};ok={"ok":True,"result":"deck-started"}
def state(ready=True,cards=(1,2),**kw):return {"ok":True,"ready":ready,"selected":cards,"modal":False,"flying":0,"viewLawn":False,**kw}
class C:
    def __init__(self,states,starts):self.state=list(states);self.start=list(starts);self.opens=0;self.reads=0
    def ask(self,*a,**kw):
        assert tuple(a[:3])==("deckroster","action",7)
        if a[3]=="deckstate":
            self.reads+=1;return self.state.pop(0) if len(self.state)>1 else self.state[0]
        assert a[3:]==("deckstart",2,1,2);self.opens+=1;return self.start.pop(0)
def run(case,states,starts,reply=drag,exc=None,opens=0,expect=ok):
    c=C(states,starts);h.time.now=0
    try:
        v=h._retry_refused_deckstart(c,7,(1,2),1,5,lambda d:tuple(d["selected"]),reply,lambda _:None)
        assert exc is None and v==expect
    except (RuntimeError,TimeoutError) as e:assert exc is not None and type(e) is exc,(case,e)
    assert c.opens==opens
    print("PASS",case,c.reads,c.opens)
run("native ready twice, same deck", [state(False),state(),state()], [ok], opens=1)
run("still dragging deadline",[state(False)],[],exc=TimeoutError)
run("other human deck",[state(cards=(2,1))],[],exc=RuntimeError)
run("ticket expired",[{"ok":False,"error":"stale"}],[],exc=RuntimeError)
run("modal before replay",[state(modal=True)],[],exc=RuntimeError)
run("flying before replay",[state(flying=1)],[],exc=RuntimeError)
run("human viewing lawn",[state(viewLawn=True)],[],exc=RuntimeError)
run("unknown original result",[],[],reply={"ok":False,"error":"transport-error"},expect={"ok":False,"error":"transport-error"})
run("actual native warning not replayed",[state()],[{"ok":False,"error":"deck-modal"}],opens=1,expect={"ok":False,"error":"deck-modal"})
run("second drag requires fresh state",[state()],[drag,ok],opens=2)
