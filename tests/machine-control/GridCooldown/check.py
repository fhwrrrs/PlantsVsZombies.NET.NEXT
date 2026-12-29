"""Bounded same-frame grid cooldown table and legacy/replay contract."""
from pathlib import Path
import os,subprocess,sys,tempfile
ROOT=Path(__file__).resolve().parents[3];SDK=ROOT/"tools/avz-next/v2rt"
sys.path.insert(0,str(SDK))
import host,research_replay as rr
f=dict(ok=True,kind="full",complete=True,epoch=2,tick=100,wave=1,waveStart=100,
       confirmedNextWaveIn=None,sun=150,rows=6,scene=2,enemiesHidden=False,
       seeds=[],plants=[],zombies=[],placeItemsHidden=False,placeItems=[],
       gridCooldown=dict(columns="111111110",cells=[dict(row=1,col=8,ice=2990,crater=17000),dict(row=2,col=2,ice=0,crater=0)]))
old=list(host._encode(f,[]))
wire=list(host._encode(f,[],True,True,True,True))
assert wire[-4:]==["GRIDCD 111111110 2","GC 1 8 2990 17000","GC 2 2 0 0","END"]
assert rr.Sequence().input(old)==(2,100) and rr.Sequence().input(wire)==(2,100)
for malformed in (
    [x.replace("GC 1 8 ","GC 1 9 ") for x in wire],
    [x.replace("GC 1 8 2990","GC 1 8 3001") for x in wire],
    wire[:-1]+["GC 2 2 0 0","END"]):
    try:rr.Sequence().input(malformed);raise AssertionError("malformed grid cooldown passed")
    except ValueError:pass
with tempfile.TemporaryDirectory(prefix="gridcd-") as d:
    exe=Path(d)/"query"
    subprocess.run(["g++","-std=c++20","-Wall","-Wextra","-Werror","-I"+str(SDK/"include"),str(SDK/"entry.cpp"),
                    str(Path(__file__).with_name("query.cpp")),"-o",str(exe)],check=True)
    env=dict(os.environ,PVZ_AVZ2_PLACE_ITEMS="1",PVZ_AVZ2_SEED_CD="1",PVZ_AVZ2_ZOMBIE_DETAIL="1",PVZ_AVZ2_GRID_COOLDOWN="1")
    for key in ("PVZ_AVZ2_ROSTER","PVZ_AVZ2_SELECT_CARDS"):env.pop(key,None)
    out=subprocess.run([str(exe)],input="\n".join(wire)+"\n",text=True,capture_output=True,env=env,timeout=8)
    assert out.returncode==0 and out.stdout=="READY 12\nDONE\n",(out.stdout,out.stderr)
    rec=rr.Recorder(Path(d)/"tape.jsonl");rec(dict(kind="input-wire",records=wire));rec(dict(kind="output-wire",records=["DONE"]));rec.close(success=True)
    result=rr.replay(Path(d)/"tape.jsonl",exe,timeout=10);assert result["ok"] and result["framesCompared"]==1,result
print("PASS grid cooldown READY12 + old wire + exact replay, invalid and hidden cells not treated as zero")
