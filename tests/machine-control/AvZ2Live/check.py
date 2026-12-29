"""Actual self-written C++20 realtime SDK -> shipped runner -> real game.
No external script executes; each day/fog run has its own disposable profile.
"""
import argparse
from collections import deque
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SDK=ROOT/"tools/avz-next/v2rt"
sys.path.insert(0,str(ROOT/"tools/machine-control"))
sys.path.insert(0,str(SDK))
from client import Client

def load_module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    spec.loader.exec_module(module)
    return module

pool=load_module("_avz2_live_pool_setup",HERE.parent/"PoolSmoke/check.py")
runtime=load_module("_avz2_live_runtime_host",SDK/"host.py")
NIGHT_DECK=[8,9,14,16,27,10,25,30,3]

class ObservedClient(Client):
    def __init__(self,*args,**kwargs):
        self.qa=[]
        self.recent_output=deque(maxlen=20)
        self.requests=[]
        self.recording=False
        super().__init__(*args,**kwargs)
    def _read(self):
        try:
            for line in self.process.stdout:
                if line.startswith(self._prefix):
                    self._answers.put(json.loads(line[8:]))
                elif line.startswith((b"POOLQA ",b"FOGQA ")):
                    msg=line.decode("ascii","replace").strip().split()
                    self.qa.append(msg)
                    print(" ".join(msg),flush=True)
                else:self.recent_output.append(line.decode("utf-8","replace").strip())
        finally:self._answers.put(None)
    def ask(self,*fields,**kwargs):
        answer=super().ask(*fields,**kwargs)
        if self.recording:self.requests.append((fields,answer))
        return answer

def setup_fog(client):
    ready=lambda:pool.wait(lambda:client.ask("deckstate"),lambda s:s.get("ok") and s.get("ready"))
    first=ready()
    assert first["slots"]==len(NIGHT_DECK) and not first["selected"],first
    for i,seed in enumerate(NIGHT_DECK):
        r=client.ask("deckpick",seed)
        assert r.get("ok") and r["slot"]==i+1,r
        assert [p["seed"] for p in ready()["selected"]]==NIGHT_DECK[:i+1]
    assert client.ask("deckstart").get("result")=="deck-started"
    s=pool.wait(lambda:client.ask("snapshot"),lambda s:s.get("active") and s["state"].get("mode")=="SurvivalEndlessStage4")
    assert s["state"]["rows"]==6 and s["state"]["enemiesHidden"] and not s["state"]["zombies"],s
    assert not s["state"]["plants"] and s["state"]["sun"]==50,s
    return s

def check_case(game_dir,driver,dotnet,cxx,case):
    day=case!="fog"; key=("Sunflower",2,5) if day else ("Puffshroom",1,4)
    seed=1 if day else 8
    with tempfile.TemporaryDirectory(prefix="avz2rt-native-"+case+"-") as tmp:
        tmp=Path(tmp); exe=tmp/("fixture.exe" if os.name=="nt" else "fixture")
        subprocess.run([cxx,"-std=c++20","-Wall","-Wextra","-Werror","-I"+str(SDK/"include"),
            str(SDK/"entry.cpp"),str(HERE/(case+".cpp")),"-o",str(exe)],check=True)
        c=ObservedClient([dotnet,"exec","--runtimeconfig",str(game_dir/"Lawn.runtimeconfig.json"),
            "--depsfile",str(game_dir/"Lawn.deps.json"),str(driver),str(tmp/"saves"),
            "--isolated-pool-fixture" if day else "--isolated-fog-fixture"],cwd=game_dir,version=2)
        try:
            before=(pool.setup_pool(c) if day else setup_fog(c))
            plants=lambda frame:{(p["type"],p["row"],p["col"]) for p in frame["state"]["plants"]}
            assert key not in plants(before),before
            assert before["state"]["sun"]==(1500 if day else 50),before
            if day:assert ("Cobcannon",1,3) in plants(before),before
            trace=[]
            c.recording=True
            result=runtime.run_live(c,str(exe),timeout=100,poll_interval=.05,max_frames=1500,trace=trace.append)
            final=c.ask("snapshot");c.recording=False
            assert result["requests"]==1 and result["receipts"]==1,result
            assert final["active"] and key in plants(final),final
            assert final["state"]["sun"]==(1450 if day else 50),final
            packet=next(p for p in final["state"]["seeds"] if p["type"]==key[0])
            assert not packet["ready"] and packet["cooldown"]>0,packet
            commands=[(f,r) for f,r in c.requests if f[0] in ("nowop","nowcard","tickcard","waveop","wavecard")]
            assert len(commands)==1,commands
            fields,queued=commands[0]
            assert fields[0] in ("nowop","nowcard"),fields
            assert tuple(map(int,fields[-3:]))==(seed,key[1],key[2]),fields
            assert queued.get("ok"),queued
            acks=[r for f,r in c.requests if f[0]=="ack" and str(f[1])==str(queued["id"]) and r.get("result")=="planted"]
            assert acks,commands
            receipt=acks[-1]
            assert receipt["observedTick"]==queued["scheduledTick"],receipt
            actions=[e for e in trace if e.get("kind")=="queued"]
            assert len(actions)==1,actions
            actual_acks=[e for e in trace if e.get("kind")=="ack" and
                       e.get("result")=="planted"]
            assert len(actual_acks)==1,actual_acks
            after_ack=trace[trace.index(actual_acks[0])+1:]
            assert sum(e.get("kind")=="frame" for e in after_ack)>=5,after_ack
            frames=[e["frame"] for e in trace if e.get("kind")=="frame"]
            assert len(frames)==result["frames"] and frames[0]["kind"]=="full"
            assert all(f["complete"] and f["active"] for f in frames)
            assert all(a["tick"]<b["tick"] for a,b in zip(frames,frames[1:]))
            assert any(f["kind"]=="delta" for f in frames[1:]),"realtime runner did not use successive delta frames"
            assert all(f["epoch"]==frames[0]["epoch"] for f in frames)
            assert frames[0]["sun"]==(1500 if day else 50),frames[0]
            public_after=[f for f in frames if f["tick"]>receipt["observedTick"] and
                          any((p["type"],p["row"],p["col"])==(seed,key[1],key[2]) for p in f["plants"])]
            assert len(public_after)>=5,frames[-1]
            if not day:
                assert any(f["wave"]>=1 for f in frames),frames[-1]
                assert all(f["enemiesHidden"] and not f["zombies"] for f in frames),frames[-1]
                spawn=next(q for q in c.qa if q[0:2]==["FOGQA","spawn"])
                assert int(spawn[3])>0,spawn
                exact=any(f["wave"]==1 and f.get("waveStart")==f["tick"] for f in frames)
                print("FOG actual native enemies:",int(spawn[3]),"public wire entities: zero, C++ enemy filter unavailable",
                      "exact wave-1 anchor observed:",exact,flush=True)
            print("PASS realtime native C++",case,"one receipt",receipt,"sun",before["state"]["sun"],"->",final["state"]["sun"],
                  "plant",key,"cooldown",packet["cooldown"],"host result",result,flush=True)
            if case=="day":
                # Separately exercise the real game action surface after the
                # native worker has stopped; these are not extra C++ actions.
                def shovel(expected):
                    s=c.ask("snapshot")
                    q=c.ask("nowop",s["epoch"],s["tick"],32,"shovel",key[1],key[2],expected)
                    assert q.get("ok"),q
                    r=pool.wait(lambda:c.ask("ack",q["id"]),lambda a:a.get("result")!="pending",timeout=12)
                    assert r["observedTick"]==q["scheduledTick"],r
                    return r
                wrong=shovel(30)
                unaltered=c.ask("snapshot")
                assert wrong["result"]=="wrong-target-plant" and key in plants(unaltered),wrong
                assert unaltered["state"]["sun"]==1450 and unaltered["state"]["cursor"]=="Normal",unaltered
                dug=shovel(seed)
                removed=c.ask("snapshot")
                assert dug["result"]=="shoveled" and key not in plants(removed),dug
                assert removed["state"]["sun"]==1450 and removed["state"]["cursor"]=="Normal",removed
                print("PASS separate real shovel protocol: wrong expected plant",wrong,"then removed",dug,"sun unchanged 1450",flush=True)
        except Exception:
            print("Recent game output:",list(c.recent_output),flush=True)
            raise
        finally:
            c.close();c.process.terminate();c.process.wait(15)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("game_dir",type=Path)
    p.add_argument("driver",type=Path)
    p.add_argument("dotnet")
    p.add_argument("--cxx",default="g++")
    p.add_argument("--case",choices=["day","fog","coroutine","both"],default="both")
    a=p.parse_args()
    # Bound software rendering and runtime thread pools, especially on cloud
    # machines where the other independent QA processes use the same CPUs.
    os.environ.setdefault("DOTNET_PROCESSOR_COUNT","2")
    os.environ.setdefault("LP_NUM_THREADS","2")
    dotnet=str(Path(a.dotnet).resolve()) if Path(a.dotnet).exists() else a.dotnet
    for case in ("day","fog") if a.case=="both" else (a.case,):
        check_case(a.game_dir.resolve(),a.driver.resolve(),dotnet,a.cxx,case)

if __name__=="__main__":main()
