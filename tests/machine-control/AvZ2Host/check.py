"""Transport/visibility regressions. All native-worker stand-ins are generated trusted test text."""
import copy,importlib.util,pathlib,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[3]
mod=importlib.util.spec_from_file_location("avz2rt_host", ROOT/"tools/avz-next/v2rt/host.py")
h=importlib.util.module_from_spec(mod);mod.loader.exec_module(h)
def f(t=10):
    return dict(ok=True,kind="full",complete=True,epoch=2,tick=t,wave=0,waveStart=None,confirmedNextWaveIn=50,sun=150,
                rows=6,scene=2,active=True,enemiesHidden=False,seeds=[dict(slot=1,type=0,ready=True,cooldown=0)],
                plants=[],zombies=[dict(id=55,type=2,row=1,x=300,hp=50)])
class Game:
    def __init__(self,refuse=False,pause=False):
        self.t=9;self.pending=False;self.calls=[];self.refuse=refuse;self.pause=pause
    def ask(self,*v,timeout):
        self.calls.append(v);self.t+=1
        if v[0]=="capabilities": return dict(ok=True,capabilities=["frame.visible.delta","runtime.now"])
        if v[0]=="frame":
            if self.pause and self.pending:return dict(ok=False,error="inactive")
            return f(self.t)
        if v[0]=="nowop":
            if self.refuse:return dict(ok=False,error="stale-epoch")
            self.pending=True;return dict(ok=True,id=9,result="queued")
        if v[0]=="ack":return dict(ok=True,id=9,result="planted",observedTick=15)
        raise ValueError(v)
WORKER="""#!/usr/bin/env python3
import sys
print("READY 1",flush=True)
sent=False;ack=None
for line in sys.stdin:
    if line.startswith("R "): ack=line.split()[2]
    if line.startswith("END"):
        if not sent:
            print("OP 1 card 0 1 2",flush=True);print("END",flush=True);sent=True
        elif ack is None:print("END",flush=True)
        else:
            assert ack in ("planted","stale-epoch")
            print("DONE",flush=True);break
"""
def exe(tmp,s):
    p=pathlib.Path(tmp)/"trusted-qa";p.write_text(s);p.chmod(0o700);return p
class Checks(unittest.TestCase):
    def test_delta(self):
        a=h.Frames();x=a.apply(f());self.assertEqual(x["zombies"][0]["id"],55)
        d=f(11)|dict(kind="delta",baseTick=10,zombies=[],removedZombies=[55],seeds=[])
        self.assertEqual(a.apply(d)["zombies"],[]);self.assertEqual(a.frame["seeds"],[])
        self.assertIsNone(a.apply(dict(kind="unchanged",epoch=2,tick=11)))
        d["baseTick"]=3;d["tick"]=12
        with self.assertRaises(RuntimeError):a.apply(d)
    def test_same_tick_visibility_transition_rebases(self):
        a=h.Frames();a.apply(f())
        self.assertIsNone(a.apply(f()|dict(kind="full",reset=True,enemiesHidden=True,zombies=[])))
        self.assertTrue(a.frame["enemiesHidden"]);self.assertFalse(a.frame["zombies"])
        self.assertFalse(a.apply(f(11)|dict(kind="delta",baseTick=10,enemiesHidden=True,zombies=[]))["zombies"])
        with self.assertRaises(RuntimeError):a.apply(f(11)|dict(kind="delta",baseTick=11))

    def test_incomplete_and_fog(self):
        for modified in [dict(complete=False),dict(enemiesHidden=True)]:
            with self.assertRaises(RuntimeError):h.Frames().apply(f()|modified)
        x=f()|dict(zombies=[f()["zombies"][0]]*257)
        with self.assertRaises(ValueError):h.Frames().apply(x)
    def test_no_cross_epoch(self):
        a=h.Frames();a.apply(f())
        with self.assertRaises(RuntimeError):a.apply(f(11)|dict(epoch=3))
        with self.assertRaises(RuntimeError):a.apply(dict(kind="unchanged",epoch=2,tick=9))
    def test_private_fog_marker_not_accepted_from_remote(self):
        remote=f()|dict(scene=3,_private_fogless=True)
        with self.assertRaises(RuntimeError):h.Frames().apply(remote)
        self.assertEqual(h.Frames(private_fogless=True).apply(remote)["zombies"][0]["id"],55)
        remote|=dict(enemiesHidden=True)
        with self.assertRaises(RuntimeError):h.Frames(private_fogless=True).apply(remote)

    def test_wire(self):
        z=list(h._encode(f(),[(7,"seed-not-ready",45)]))
        self.assertEqual(z[0],"FRAME 2 10 0 -1 50 150 6 2 0 1 0 1 1")
        self.assertIn("R 7 seed-not-ready 45",z);self.assertIn("Z 55 2 1 300 50",z)
        a=f();a["zombies"][0]["x"]=float("nan")
        with self.assertRaises(ValueError):list(h._encode(a,[]))
    def test_selected_seed_definition_is_independent_of_ready_packet_timer(self):
        a=f()|dict(cobCooldown=True,seeds=[dict(slot=1,type=0,ready=True,cooldown=0,baseRecharge=750,cost=100)])
        records=list(h._encode(a,[],seed_base=True,seed_cost=True))
        self.assertIn("SB 1 750",records)
        self.assertIn("CS 1 100",records)
        a["seeds"][0]["baseRecharge"]=-1
        with self.assertRaises(ValueError):list(h._encode(a,[],seed_base=True))
        a["seeds"][0]["baseRecharge"]=750;a["seeds"][0]["type"]=-1
        with self.assertRaises(ValueError):list(h._encode(a,[],seed_base=True))
        a["seeds"][0]["type"]=0
        self.assertNotIn("SEEDBASE 1",list(h._encode(a,[])))

    def test_commands(self):
        for bad in ["OP 1 quit","OP 1 card 0 0 1","OP 1 card 0 1 10","OP 1 shovel 1 1 88","OP 1 shell abc","OP 4 card -1 1 1"]:
            with self.assertRaises(ValueError):h._operation(bad,0)
        self.assertEqual(h._operation("OP 2 shovel 1 1 3",0),(2,"shovel",[1,1,3]))
        with self.assertRaises(ValueError):h._operation("OP 2 shovel 1 1",2)
    def test_numbered_seed_slots(self):
        for i in (87,101,110):self.assertEqual(h._operation(f"OP 1 card {i} 1 9",0),(1,"card",[i,1,9]))
        for i in (88,99,100,111):
            with self.assertRaises(ValueError):h._operation(f"OP 1 card {i} 1 9",0)

    def test_runtime(self):
        for refuse in [False,True]:
            with tempfile.TemporaryDirectory() as tmp:
                events=[];g=Game(refuse=refuse);r=h.run_live(g,exe(tmp,WORKER),5,0,8,events.append)
                self.assertEqual(r["requests"],1);self.assertEqual(r["receipts"],1)
                self.assertEqual([e["result"] for e in events if e["kind"]=="ack"],["stale-epoch" if refuse else "planted"])
                call=next(c for c in g.calls if c[0]=="nowop");self.assertEqual(call[1:],(2,11,32,"card",0,1,2))
    def test_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(RuntimeError):
                h.run_live(Game(pause=True),exe(tmp,WORKER),5,0,8)
        bad=WORKER.replace('print("OP 1 card 0 1 2",flush=True)','print("OP 1 card 0 1 2",flush=True);print("OP 2 shell x",flush=True)')
        with tempfile.TemporaryDirectory() as tmp:
            g=Game()
            with self.assertRaises(ValueError):h.run_live(g,exe(tmp,bad),5,0,8)
            self.assertFalse(any(c[0]=="nowop" for c in g.calls))
if __name__=="__main__":unittest.main()
