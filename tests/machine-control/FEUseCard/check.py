"""Exercise the actual SDK runner and pinned reviewed subset, no game assets."""
import os, pathlib, subprocess, sys, tempfile
from extract import generate
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SDK=ROOT/"tools/avz-next/v2rt"
sys.path.insert(0,str(SDK))
import host, research_replay

def build(ref, temporary, source):
    generate(ref,temporary/"fe-reviewed.h")
    exe=temporary/"probe"
    cmd=["g++","-std=c++20","-Wall","-Wextra","-Werror","-I"+str(SDK/"include"),"-I"+str(temporary)]
    # Qualify exact real source subset with no declaration-only stand-ins.
    subprocess.run(cmd+["-fsyntax-only",str(HERE/source)],check=True)
    subprocess.run(cmd+[str(SDK/"entry.cpp"),str(HERE/source),"-o",str(exe)],check=True)
    return exe

def usecard_wire(ref, folder):
    """Actual C++ coroutine through strict frame protocol, synthetic fixture only."""
    exe=build(ref,folder,"wire.cpp")
    env={k:v for k,v in os.environ.items() if not k.startswith("PVZ_AVZ2_")}
    env.update(PVZ_AVZ2_GRID_COOLDOWN="1",PVZ_AVZ2_PLANT_REJECT="1")
    def frame(tick,reason,cd,ash,acks):
        f=dict(epoch=7,tick=tick,wave=1,waveStart=100,confirmedNextWaveIn=None,sun=1500,rows=6,scene=2,
              enemiesHidden=False,seeds=[dict(slot=i,type=t,ready=True,cooldown=0)
                  for i,t in enumerate((1,16,33),1)],
              plants=[dict(id=12,type=14,row=1,col=1,hp=300,asleep=False)] if ash else [],zombies=[],
              plantReject=dict(available=True,rows=[dict(type=1,cells=reason+"?"*53)]),
              gridCooldown=dict(columns="100000000",cells=[] if cd is None else [dict(row=1,col=1,ice=0,crater=cd)]))
        return list(host._encode(f,acks,grid_cooldown=True,plant_reject=True))
    for case,reason,cd,ash,op in [
        ("pot","5",0,False,"OP 1 card 33 1 1"),
        ("lily","B",0,False,"OP 1 card 16 1 1"),
        ("replace","1",0,False,"OP 1 shovel 1 1"),
        ("unknown grid","1",None,False,None),
        ("blocked grid","1",150,False,None),
        ("protected ash","1",0,True,None),
        ("unavailable preflight","?",0,False,None)]:
        r=[frame(100,reason,cd,ash,[])]
        expected=["READY 13"]
        if op:
            expected.append(op)
        expected.append("END")
        if op:
            ackresult="shoveled" if case=="replace" else "planted"
            r.append(frame(101,"0",cd,False,[(1,ackresult,101)]))
            expected+=["OP 2 card 1 1 1","END"]
            r.append(frame(102,"1",cd,False,[(2,"planted",102)]))
        else:
            r.append(frame(101,reason,cd,ash,[]))
            expected.append("END")
            r.append(frame(102,reason,cd,ash,[]))
        expected.append("END")
        r.append(frame(103,reason,cd,ash,[]))
        expected.append("DONE")
        wire=[x for f in r for x in f]
        seq=research_replay.Sequence()
        parts=([[op,"END"],["OP 2 card 1 1 1","END"],["END"],["DONE"]]
               if op else [["END"],["END"],["END"],["DONE"]])
        for f,out in zip(r,parts):seq.input(f);seq.output(out)
        got=subprocess.run([str(exe)],input="\n".join(wire)+"\n",text=True,capture_output=True,env=env,timeout=8)
        assert got.returncode==0 and got.stdout.splitlines()==expected,(case,got.stdout,got.stderr,expected)
    print("PASS actual compiled original UseCard: pot/lily/replacement coroutine, unknown/blocked/ash/unavailable no actions (synthetic wire)")

def main(ref):
    f=dict(ok=True,kind="full",complete=True,epoch=2,tick=100,wave=1,waveStart=100,
           confirmedNextWaveIn=None,sun=150,rows=6,scene=2,enemiesHidden=False,
           seeds=[],plants=[],zombies=[],placeItemsHidden=False,placeItems=[],
           gridCooldown=dict(columns="110000000",cells=[
               dict(row=1,col=1,ice=2990,crater=17000),dict(row=1,col=2,ice=2990,crater=0),
               dict(row=2,col=1,ice=0,crater=1700),dict(row=2,col=2,ice=0,crater=0)]))
    with tempfile.TemporaryDirectory(prefix="avz-fe-usecard-") as tmp:
        exe=build(ref,pathlib.Path(tmp),"runner.cpp")
        for extended,ver in ((False,1),(True,12)):
            env={k:v for k,v in os.environ.items() if not k.startswith("PVZ_AVZ2_")}
            if extended:env["PVZ_AVZ2_GRID_COOLDOWN"]="1"
            wire=list(host._encode(f,[],grid_cooldown=extended))
            result=subprocess.run([str(exe)],input="\n".join(wire)+"\n",text=True,capture_output=True,env=env,timeout=8)
            assert result.returncode==0 and result.stdout==f"READY {ver}\nDONE\n",(result.stdout,result.stderr)
        tape=pathlib.Path(tmp)/"replay.jsonl"
        rec=research_replay.Recorder(tape)
        rec(dict(kind="input-wire",records=wire));rec(dict(kind="output-wire",records=["DONE"]))
        rec.close(success=True)
        r=research_replay.replay(tape,exe,timeout=10)
        assert r["ok"] and r["framesCompared"]==1,r
        usecard_wire(ref,pathlib.Path(tmp))
    print("PASS pinned exact Plantable/IsExistAsh/UseCard compiled, actual C++ helper values/unknowns READY1/12 and replay")

if __name__=="__main__":main(sys.argv[1])
