"""Bounded AvZ1 repeat lifecycle tests; real native repick tested separately."""
import pathlib,sys,tempfile,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[3]/"tools/avz-next"))
import host

def state(board=7,round=99,phase="playing",wave=0,mode="SurvivalEndlessStage3"):
    return dict(ok=True,boardSession=board,mode=mode,survival=board is not None,
        round=round if board is not None else None,wave=wave,phase=phase,active=phase=="playing")

class Game:
    def __init__(self,transitions):
        self.current=state();self.transitions=list(transitions);self.calls=[]
        self.ids=[];self.staged=0;self.finished=False;self.rearm=False
        self.serial=0;self.round_probes=0;self.active_new=False
    def ask(self,*q,timeout=60):
        self.calls.append(q);verb=q[0]
        if verb=="capabilities": return dict(ok=True,ordinaryOnly=True,capabilities=["plan.rounds","plan.stage","plan.waveop","autocollect"])
        if verb=="roundstate":
            self.round_probes+=1
            if self.finished and self.transitions:
                self.current=self.transitions.pop(0)
                if self.current["phase"]=="chooser" and self.current["round"]!=99 and not self.transitions:
                    self.finished=False
                if self.current["boardSession"]==8 and self.current["phase"]=="chooser":
                    self.finished=False
            return dict(self.current)
        if verb=="deckstate":
            if self.current["phase"]=="chooser":
                return dict(ok=True,ready=True,modal=False,slots=9,selected=[],available=[])
            return dict(ok=False,error="no-deck-chooser")
        if verb=="snapshot":
            return dict(ok=True,epoch=17+(self.current["round"] or 0),tick=50,wave=self.current["wave"],active=self.current["active"],
                        state=dict(totalWaves=20,seeds=[{"type":"Peashooter"}]))
        if verb=="autocollect":
            return dict(ok=True,result="configured",enabled=bool(q[2]),interval=q[3],mask=q[4])
        if verb=="stage":
            if q[1]=="begin":self.staged=0;return dict(ok=True,result="staging")
            if q[1]=="add":self.staged+=1;return dict(ok=True,result="staged",count=self.staged)
            if q[1]=="arm":
                self.ids=list(range(self.serial+1,self.serial+self.staged+1));self.serial+=self.staged
                return dict(ok=True,result="armed",ids=self.ids)
            if q[1]=="abort":return dict(ok=True,result="aborted")
        if verb=="waveop":
            self.serial+=1;self.ids=[self.serial]
            return dict(ok=True,result="queued",id=self.serial)
        if verb=="ack":
            # Native user finishes choosing when the plan was armed; a real
            # driver must observe the actual engine state/receipts.
            if self.current["phase"]=="chooser":self.current=dict(self.current,phase="playing",active=True,wave=1)
            self.finished=True
            return dict(ok=True,id=q[1],result="planted",observedTick=123)
        raise AssertionError(q)

def plan(mode="survival"):return host.Plan(None,(host.Operation(1,20,"card",(0,1,1)),),None,mode)

class Tests(unittest.TestCase):
    def test_plan3_and_legacy(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"test.plan"
            for mode in ["main","survival"]:
                p.write_text("NEXT-AVZ-PLAN 3\nrepeat "+mode+"\nop 1 20 card 0 1 1\n")
                self.assertEqual(host.read_plan(p),plan(mode))
            for text in ["NEXT-AVZ-PLAN 3\nop 1 20 card 0 1 1\n","NEXT-AVZ-PLAN 2\nrepeat main\nop 1 20 card 0 1 1\n","NEXT-AVZ-PLAN 3\nrepeat unknown\nop 1 20 card 0 1 1\n"]:
                p.write_text(text)
                with self.assertRaises(ValueError):host.read_plan(p)
            p.write_text("NEXT-AVZ-PLAN 1\n1 20 0 1 1\n")
            self.assertEqual(host.read_plan(p),[(1,20,0,1,1)])
    def test_native_repick_not_pause(self):
        g=Game([state(phase="inactive",wave=5),state(wave=5),state(phase="transition",wave=20),state(round=100,phase="intro"),state(round=100,phase="chooser")])
        r=host.drive_rounds(g,plan(),2,timeout=5)
        self.assertEqual([v["round"] for v in r],[99,100])
        self.assertEqual([v["receipts"][0]["id"] for v in r],[1,2])
        self.assertEqual(sum(q[:2]==("stage","arm") for q in g.calls),1)
        self.assertEqual(sum(q[0]=="waveop" for q in g.calls),1)
        self.assertEqual([q[2] for q in g.calls if q[:2]==("autocollect","config")],[1,0,1,0])
    def test_default_waits_for_new_board_not_native_repick(self):
        g=Game([state(round=100,phase="chooser"),state(round=100,phase="playing"),state(board=None,phase="no-board"),state(board=8,round=0,phase="chooser")])
        r=host.drive_rounds(g,plan("main"),2,timeout=5)
        self.assertEqual([v["boardSession"] for v in r],[7,8])
        self.assertEqual([v["round"] for v in r],[99,0])
        self.assertEqual(sum(q[:2]==("stage","arm") for q in g.calls),1)
        self.assertEqual([q[2] for q in g.calls if q[:2]==("autocollect","config")],[1,0,1,0])
    def test_lost_replaced_skip_active_and_modal_no_rearm(self):
        transitions=[
            [state(phase="lost")], [state(board=8,round=100,phase="chooser")],
            [state(round=101,phase="chooser")], [state(round=100,phase="playing")]]
        for t in transitions:
            g=Game(t)
            with self.assertRaises(RuntimeError):host.drive_rounds(g,plan(),2,timeout=5)
            self.assertNotIn(("stage","arm"),g.calls)
            self.assertEqual(g.calls[-1],("autocollect","config",0,10,63))
    def test_repeat_requires_finite_explicit_limit(self):
        with self.assertRaises(ValueError):host.drive(Game([]),plan(),1)
        for i in (0,1001,True):
            with self.assertRaises(ValueError):host.drive_rounds(Game([]),plan(),i,1)
    def test_readonly_observe(self):
        g=Game([])
        def observe(read,result):
            self.assertEqual(read("roundstate")["boardSession"],7)
            with self.assertRaises(ValueError):read("stage","arm")
        host.drive_rounds(g,plan(),1,timeout=2,after_round=observe)

if __name__=="__main__":unittest.main()
