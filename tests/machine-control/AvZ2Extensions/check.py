"""Integration regression: two new observed-frame tables + place items + optional real-preview startup.
All data here is explicit test data; the native game is tested separately."""
from pathlib import Path
import os,subprocess,sys,tempfile
ROOT=Path(__file__).resolve().parents[3];SDK=ROOT/"tools/avz-next/v2rt"
sys.path.insert(0,str(SDK))
import host,research_replay as rr
f=dict(ok=True,kind="full",complete=True,epoch=2,tick=100,wave=1,waveStart=100,
       confirmedNextWaveIn=None,sun=150,rows=6,scene=2,enemiesHidden=False,
       seeds=[dict(slot=1,type=0,ready=False,cooldown=400,active=False,initialCd=750,elapsedCd=350)],
       plants=[],zombies=[dict(id=11,type=0,row=2,x=500,hp=200,existTime=50,slowCountdown=100,freezeCountdown=30,fixationCountdown=5)],
       placeItemsHidden=False,placeItems=[dict(id=244,type=2,row=5,col=9,value=17999)])
wire=list(host._encode(f,[],True,True,True))
assert wire[-7:]==["ITEMS 1 1","I 2 5 9 17999","SEEDCD 1","CD 1 0 750 350","ZDETAIL 1","ZD 11 50 100 30 5","END"]
assert rr.Sequence().input(wire)==(2,100)
for invalid in (wire[:-7]+wire[-3:-1]+wire[-7:-3]+["END"],
                [x.replace("CD 1 0","CD 9 0") for x in wire],
                [x.replace("ZD 11 ","ZD 12 ") for x in wire]):
    try:rr.Sequence().input(invalid);raise AssertionError("malformed combined tape accepted")
    except ValueError:pass
with tempfile.TemporaryDirectory(prefix="avz-ext-check-") as d:
    exe=Path(d)/"combined"
    subprocess.run(["g++","-std=c++20","-Wall","-Wextra","-Werror","-I"+str(SDK/"include"),str(SDK/"entry.cpp"),
                    str(Path(__file__).with_name("combined.cpp")),"-o",str(exe)],check=True)
    env=dict(os.environ,PVZ_AVZ2_PLACE_ITEMS="1",PVZ_AVZ2_SEED_CD="1",PVZ_AVZ2_ZOMBIE_DETAIL="1")
    env.pop("PVZ_AVZ2_ROSTER",None)
    def run(lines,env):return subprocess.run([str(exe)],input="\n".join(lines)+"\n",text=True,capture_output=True,env=env,timeout=8)
    out=run(wire,env);assert out.returncode==0 and out.stdout=="READY 6\nDONE\n",(out.stdout,out.stderr)
    state=list("?"*33);state[4]="1";state="".join(state)
    out=run(["ROSTER "+state]+wire,dict(env,PVZ_AVZ2_ROSTER="1"))
    assert out.returncode==0 and out.stdout=="READY 7\nDONE\n",(out.stdout,out.stderr)
    rec=rr.Recorder(Path(d)/"tape.jsonl")
    rec(dict(kind="input-wire",records=wire));rec(dict(kind="output-wire",records=["DONE"]));rec.close(success=True)
    result=rr.replay(Path(d)/"tape.jsonl",exe,timeout=10)
    assert result["ok"] and result["framesCompared"]==1,result
print("PASS combined READY6/7, preserved S/Z lines, ITEMS→SEEDCD→ZDETAIL, exact replay and malformed records")
