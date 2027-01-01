"""Real Python run_reloading + native compiled worker. Only the game stdio boundary is a deterministic fixture."""
import json,os,pathlib,sys
ROOT=pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tools/avz-next/v2rt'))
import host
EXE=pathlib.Path(sys.argv[1]).resolve(strict=True)
class Game:
    def __init__(self,mode=""):
        self.mode=mode;self.stage=0;self.phase="playing";self.board=17;self.tick=0;self.step=0;self.gid=0;self.commands=[];self.polls=0
    def start(self,i,expected):
        self.phase="playing";self.stage=i;self.step=0;self.tick=100*(1+i)
        if self.mode=="swapped-after-chooser" and i==1:self.board=19
    def ask(self,*arg,timeout):
        key,*a=arg;ok=dict(ok=True);tick=self.tick;ep=self.stage*5+2
        if key=="capabilities":return dict(**ok,capabilities=["frame.visible.delta","runtime.now","runtime.sync-tick","events.board-keys"])
        if key=="roundstate":
            return dict(**ok,survival=True,boardSession=self.board,phase=self.phase,round=self.stage,mode="SurvivalEndlessStage3",wave=1 if self.phase=="playing" else 0,active=self.phase=="playing",epoch=ep,tick=tick,fightEnd="lost" if self.phase=="lost" else "survival-transition" if self.phase=="chooser" else None)
        if key=="sync":
            if a[0]=="pacing":return dict(**ok,profile="cooperative-v2",defaultUs=10000,minimumUs=1000,minPaceMilli=50,maxPaceMilli=10000)
            if a[0]=="arm":return dict(**ok,result="armed")
            if a[0]=="status":return dict(**ok,held=True,epoch=ep,tick=tick)
            if a[0]=="advance":return dict(**ok,result="advanced",epoch=ep,tick=tick)
            if a[0]=="end":return ok
            if a[0]=="nowop":self.gid+=1;self.commands.append(tuple(a[3:]));return dict(**ok,id=self.gid,epoch=ep,scheduledTick=tick)
        if key=="boardkeys":
            if a[0]=="enable":return dict(**ok,enabled=True,epoch=ep,tick=tick,next=0)
            if a[0]=="disable":return ok
            if a[0]=="read":return dict(**ok,keys=[dict(seq=1,code=81,tick=tick)],next=1,epoch=ep,tick=tick)
        if key=="frame":
            if self.step >= (1 if self.stage==0 else 2):
                if self.mode=="lost":self.phase="lost"
                elif self.mode=="interrupted":self.phase="inactive"
                else:
                    self.phase="chooser";self.stage+=1
                    if self.mode=="swapped":self.board+=1
                return dict(ok=False,error="not-playing")
            self.tick=(self.stage+1)*100+self.step;self.step+=1
            return dict(**ok,kind="full",complete=True,epoch=ep,tick=self.tick,waveStart=(self.stage+1)*100,wave=1,rows=6,scene=2,sun=50,enemiesHidden=False,seeds=[],plants=[],zombies=[])
        if key=="nowop":self.gid+=1;self.commands.append(tuple(a[3:]));return dict(**ok,id=self.gid)
        if key=="ack":
            self.polls+=1
            if self.mode=="unacked":return dict(**ok,result="pending")
            return dict(**ok,result="shoveled",observedTick=tick)
        raise AssertionError(arg)


from collections import Counter
from unittest.mock import patch
from contextlib import redirect_stdout
import ast,hashlib,io,tempfile
class ChooserGame(Game):
    def __init__(self,variant=""):
        super().__init__("swapped" if variant=="swapped" else "")
        self.phase="chooser";self.configured=False;self.selected=False;self.proofs=[];self.tickets=[];self.closed=False;self.variant=variant;self.plan=None;self.started=[];self.fields=[]
    @property
    def ticket(self):
        if self.variant=="stale" and self.stage>=1:return 2
        return self.stage*3+1+int(self.configured)
    @property
    def scene(self):
        if self.variant=="initial-invalid":return 1
        if self.variant=="changed-after-config" and self.configured:return 3
        if self.variant=="changed-next" and self.stage>=1:return 3
        return 2
    def close(self):self.closed=True
    def roster(self):
        if self.configured:rows,allowed=self.plan
        else:rows,allowed=[[0]*50 for _ in range(20)],"1"+"0"*32
        return dict(ok=True,profile="legacy-avz-exact-roster-v1",configured=self.configured,poisoned=False,
            epoch=self.stage*5+2,tick=self.tick,round=self.stage,rows=rows,allowed=allowed,
            sha256=hashlib.sha256(bytes(v+1 for row in rows for v in row)).hexdigest(),preserveFlagBungees=False)
    def ask(self,*arg,timeout):
        op,*a=arg
        if op=="capabilities":
            out=super().ask(*arg,timeout=timeout);out["capabilities"]+=["deck.roster-select","deck.roster-preview"];return out
        if op=="background":return dict(ok=True,profile="background-owned-v1",enabled=True,claimed=True,revoked=False)
        if op=="avz-legacy-exact-roster-info":return dict(ok=True,profile="legacy-avz-exact-roster-v1",isolatedOnly=True,altersWavePlan=True)
        if op=="avz-legacy-exact-roster-current":return self.roster()
        if op=="avz-legacy-exact-roster-config-bound":
            assert not self.configured and a[:7]==[self.board,self.ticket,3,self.stage*5+2,self.tick,self.stage,2],a
            n=a[7];ts=a[8:8+n];assert a[8+n:]==[0] and len(ts)==len(set(ts)) and set([0,2]).issubset(ts) and 3<=len(ts)<=11
            assert not any(t in {12,16,17,18,20,22,23,32} for t in ts)
            rows=[[ts[(w*50+j)%len(ts)] for j in range(50)] for w in range(20)]
            for w in (9,19):rows[w][0]=1
            self.plan=(rows,"".join("1" if i in ts else "0" for i in range(33)));self.tickets.append(self.ticket);self.configured=True;self.proofs.append(self.roster()["sha256"])
            return self.roster()
        if op=="deckroster":
            if not a:
                x=dict(ok=True,source="native-street-preview",ticket=self.ticket,types="1"+"?"*32)
                if self.variant!="missing-field":x["fieldScene"]=self.scene
                self.fields.append((self.stage,self.ticket,self.scene));return x
            if a[0]=="verify":assert a[1]==self.ticket;return dict(ok=True,result="bound",ticket=self.ticket)
            assert a[:2]==["action",self.ticket] and self.configured
            if a[2]=="deckstate":return dict(ok=True,ready=True,slots=1,available=[1],selected=[dict(seed=1,slot=1,settled=True)] if self.selected else [])
            if a[2]=="deckpick":assert a[3:]==[1] and not self.selected;self.selected=True;return dict(ok=True,result="card-picked",slot=1,seed=1)
            if a[2]=="deckstart":assert self.selected and a[3:]==[1,1];self.started.append(self.stage);self.start(self.stage,None);return dict(ok=True,result="deck-started")
        out=super().ask(*arg,timeout=timeout)
        if op=="frame":
            if out["ok"]:out["seeds"]=[dict(slot=1,type=1,cooldown=0,ready=True)]
            else:self.selected=False;self.configured=False;self.plan=None;self.tick=self.stage*100
        return out
def cli(persist,variant=""):
    c=ChooserGame(variant);out=io.StringIO()
    with tempfile.TemporaryDirectory() as td:
        args=['host.py','--game',str(EXE),'--saves',str(pathlib.Path(td)/'unused-save'),'--trusted-script',str(EXE),'--timeout','12','--max-rounds','3','--fight-hooks','--legacy-exact-roster','--background','--exact-sync','--select-cards','--preview-roster','--random-roster-list']
        if persist:args.append('--persist-rounds')
        def client(argv,**kw):
            assert argv[1]=="-machine-control=stdio-v2-background-legacy-roster" and kw["version"]==2
            return c
        try:
            with patch.object(sys,"argv",args),patch.object(host,"Client",client),redirect_stdout(out):
                host.main()
        except (RuntimeError,ValueError) as e:
            if not variant:raise
            assert len(c.started)==(0 if variant in ("missing-field","initial-invalid","changed-after-config") else 1),(variant,c.started,e)
            print("REJECT",persist,variant,str(e),"config",c.tickets,"started",c.started,flush=True);return
        if variant=="swapped":
            result=ast.literal_eval(out.getvalue().strip())
            assert c.started==[0] and c.tickets==[1] and result["stopped"]=="worker-stopped-before-terminal"
            print("STOP",persist,variant,result["stopped"]);return
        assert not variant,variant
    result=ast.literal_eval(out.getvalue().strip())
    assert c.closed and result["stopped"]=="round-budget" and len(result["runs"])==3 and c.tickets==[1,4,7] and len(set(c.proofs))==3
    assert [v["randomField"] for v in result["runs"]]==[2]*3
    assert [v["randomFieldTicket"] for v in result["runs"]]==c.tickets
    assert [v["legacyTicketAfter"] for v in result["runs"]]==[2,5,8]
    assert c.commands==[("shovel",i,i) for i in ([1,2,3] if persist else [1,1,1])]
    assert all(v["receipts"]==v["requests"]==1 for v in result["runs"])
    if persist:assert len({v["workerPID"] for v in result["runs"]})==1 and [v["registration"] for v in result["runs"]]==[1,2,3]
    print("PASS",persist,"three native mock registrations",c.tickets,c.proofs,"actions",c.commands)
for p in (False,True):
    cli(p)
    for variant in ("missing-field","initial-invalid","changed-after-config","stale","changed-next","swapped"):cli(p,variant)
# Prohibit private/active and missing ordinary authorization prelaunch.
for opts in (dict(random_roster_list=True),dict(random_roster_list=True,legacy_exact_roster=True,background=True,exact_sync=True,preview_roster=True,select_cards=True,fight_hooks=True,private_avz=True)):
    try:host.run_live(None,EXE,**opts)
    except ValueError:pass
    else:raise AssertionError("forbidden random profile")
