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

def run(mode="",persist=True):
    game=Game(mode);rows=[]
    os.environ["PVZ_R56_FIRST_PARTY_FIXTURE"]=mode
    args=dict(exact_sync=True,board_keys=True,reload_cancel_key=81) if mode=="cancel" else {}
    r=host.run_reloading(game,EXE,timeout=12,max_rounds=3,poll_interval=.001,fight_hooks=True,persist_rounds=persist,before_round=game.start,trace=rows.append,**args)
    return r,game,rows
def success():
    r,g,events=run()
    pids=[x["workerPID"] for x in r["runs"]]
    assert len(set(pids))==1 and [x["registration"] for x in r["runs"]]==[1,2,3] and r["stopped"]=="round-budget",r
    assert g.commands==[("shovel",1,1),("shovel",2,2),("shovel",3,3)],g.commands
    assert [x["rid"] for x in events if x["kind"]=="ack"]==[1,2,3],events
    return dict(pid=pids[0],rows=g.commands,regs=[x["registration"] for x in r["runs"]],reason=r["stopped"])
a,b=success(),success();print("TWO FRESH SESSIONS",json.dumps([a,b]))
for mode,why in (("lost","lost"),("swapped","worker-stopped-before-terminal"),("early","worker-stopped-before-terminal"),("main-only","script-mode-not-same-board"),("cancel","close-key")):
    r,g,_=run(mode);assert len(r["runs"])==1 and r["stopped"]==why,r
    print("STOP",mode,why)
for mode,word in (("interrupted","interrupted"),("unacked","unresolved"),("swapped-after-chooser","approved next round")):
    try:run(mode)
    except RuntimeError as e:assert word in str(e),e;print("REJECTED",mode,str(e))
    else:raise AssertionError(mode)
# Old fresh-worker path checked with one native fight; basic switch-off semantics.
os.environ["PVZ_R56_FIRST_PARTY_FIXTURE"]="";g=Game()
r=host.run_reloading(g,EXE,timeout=10,max_rounds=1,before_round=g.start,fight_hooks=True)
assert len(r["runs"])==1 and "workerPID" not in r["runs"][0] and g.commands==[("shovel",1,1)]
print("PASS one-shot compatibility, no persist flag")

# Exercise the delivered argparse CLI (both switches), injecting only the external game transport.
# First-party fixture emulates a native chooser, including exact-roster 1000-slot readback.
from unittest.mock import patch
from contextlib import redirect_stdout
import ast,hashlib,io,tempfile
class ChooserGame(Game):
    def __init__(self):
        super().__init__("legacy-cli");self.phase="chooser";self.configured=False;self.selected=False;self.proofs=[];self.tickets=[];self.closed=False
    @property
    def ticket(self):return self.stage*2+1+int(self.configured)
    def close(self):self.closed=True
    def roster(self):
        cycle=(0,2,3)
        arr=[cycle[i%3] if self.configured else 0 for i in range(1000)]
        if self.configured:
            for pos in (450,950):arr[pos:pos+5]=[1,20,20,20,20]
        rows=[arr[i:i+50] for i in range(0,1000,50)];allowed={0,2,3,20} if self.configured else {0}
        return dict(ok=True,profile="legacy-avz-exact-roster-v1",configured=self.configured,poisoned=False,
            epoch=self.stage*5+2,tick=self.tick,round=self.stage,rows=rows,allowed="".join("1" if i in allowed else "0" for i in range(33)),
            sha256=hashlib.sha256(bytes(x+1 for x in arr)).hexdigest(),preserveFlagBungees=False)
    def ask(self,*arg,timeout):
        op,*a=arg
        if op=="capabilities":
            r=super().ask(*arg,timeout=timeout);r["capabilities"]+=["deck.roster-select","deck.roster-preview"];return r
        if op=="background":return dict(ok=True,profile="background-owned-v1",enabled=True,claimed=True,revoked=False)
        if op=="avz-legacy-exact-roster-info":return dict(ok=True,profile="legacy-avz-exact-roster-v1",isolatedOnly=True,altersWavePlan=True)
        if op=="avz-legacy-exact-roster-current":return self.roster()
        if op=="avz-legacy-exact-roster-config-bound":
            assert not self.configured and a==[self.board,self.ticket,3,self.stage*5+2,self.tick,self.stage,0,3,0,2,3,0],a
            self.tickets.append(self.ticket);self.configured=True;self.proofs.append(self.roster()["sha256"]);return self.roster()
        if op=="deckroster":
            if not a:return dict(ok=True,source="native-street-preview",ticket=self.ticket,types="1"+"?"*32)
            if a[0]=="verify":assert a[1]==self.ticket;return dict(ok=True,result="bound",ticket=self.ticket)
            assert a[:2]==["action",self.ticket] and self.configured
            if a[2]=="deckstate":return dict(ok=True,ready=True,slots=1,available=[1],selected=[dict(seed=1,slot=1,settled=True)] if self.selected else [])
            if a[2]=="deckpick":assert a[3:]==[1] and not self.selected;self.selected=True;return dict(ok=True,result="card-picked",slot=1,seed=1)
            if a[2]=="deckstart":assert self.selected and a[3:]==[1,1];self.start(self.stage,None);return dict(ok=True,result="deck-started")
        r=super().ask(*arg,timeout=timeout)
        if op=="frame":
            if r["ok"]:r["seeds"]=[dict(slot=1,type=1,cooldown=0,ready=True)]
            else:self.selected=False;self.configured=False;self.tick=self.stage*100
        return r
def cli(persist):
    c=ChooserGame();out=io.StringIO()
    with tempfile.TemporaryDirectory() as td:
        args=['host.py','--game',str(EXE),'--saves',str(pathlib.Path(td)/'unused-save'),'--trusted-script',str(EXE),'--timeout','12','--max-rounds','3','--fight-hooks','--legacy-exact-roster','--background','--exact-sync','--select-cards','--preview-roster']
        if persist:args.append('--persist-rounds')
        def client(argv,**kw):
            assert argv[1]=="-machine-control=stdio-v2-background-legacy-roster" and kw["version"]==2
            return c
        with patch.object(sys,"argv",args),patch.object(host,"Client",client),patch.dict(os.environ,{"PVZ_R56_FIRST_PARTY_FIXTURE":"legacy-cli"}),redirect_stdout(out):
            host.main()
    result=ast.literal_eval(out.getvalue().strip())
    assert c.closed and result["stopped"]=="round-budget" and len(result["runs"])==3 and c.tickets==[1,3,5] and len(set(c.proofs))==1
    expected=[("shovel",i,i) for i in ([1,2,3] if persist else [1,1,1])]
    assert c.commands==expected,c.commands
    assert all(r["receipts"]==1 and r["requests"]==1 for r in result["runs"])
    if persist:
        assert len({r["workerPID"] for r in result["runs"]})==1 and [r["registration"] for r in result["runs"]]==[1,2,3]
    print("CLI",("persist" if persist else "fresh"),"registrations",c.commands,"chooser tickets",c.tickets,"1000 slots x3, actions/ACKs 3/3",result["stopped"])
cli(False);cli(True)
