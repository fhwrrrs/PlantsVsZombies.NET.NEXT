"""Longer true native night/fog regression. Stops at requested natural wave+tail.
A failed or stopped game reports its last observed board; never edits game state.
Uses only the test-owned C++ source and ordinary stdio-v2/runtime host.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

from check import HERE,SDK,ObservedClient,setup_fog,runtime

class Evidence:
    def __init__(self):
        self.first=None;self.last=None
        self.frames=0;self.delta=0;self.waves={}
        self.queued={};self.acks=[]
    def trace(self,e):
        kind=e["kind"]
        if kind=="frame":
            f=e["frame"]
            assert f["complete"] and f["active"] and f["enemiesHidden"] and not f["zombies"],f
            if self.last:
                assert f["epoch"]==self.last["epoch"] and f["tick"]>self.last["tick"],f
            else:self.first=f
            self.last=f; self.frames+=1; self.delta+=(f["kind"]=="delta")
            w=f["wave"]
            if w and isinstance(f.get("waveStart"),int) and w not in self.waves:
                self.waves[w]=f["waveStart"]
                print("HOST natural wave anchor",w,self.waves[w],"observed at",f["tick"],"own visible plants",len(f["plants"]),flush=True)
        elif kind=="queued":
            assert e["op"]=="card" and e["args"][0] in (8,16),e
            self.queued[e["rid"]]=e
        elif kind=="ack":self.acks.append(e)
    def report(self,result=None,error=None):
        first,last=self.first,self.last
        counts=Counter(a["result"] for a in self.acks)
        placed=Counter(self.queued[a["rid"]]["args"][0] for a in self.acks if a["result"]=="planted")
        if first and last:
            active_plants=Counter(p["type"] for p in last["plants"])
            rows=Counter(p["row"] for p in last["plants"] if p["type"]==8)
            summary={"startTick":first["tick"],"endTick":last["tick"],"lastWave":last["wave"],
                     "waveAnchors":self.waves,"initialSun":first["sun"],"lastSun":last["sun"],
                     "visiblePlantsByType":dict(active_plants),"livePuffsByRow":dict(rows),
                     "observations":self.frames,"deltaObservations":self.delta,
                     "actualAcknowledgements":dict(counts),"ackPlantedBySeed":dict(placed),"queuedCommands":len(self.queued),
                     "runner":result,"error":str(error) if error else None}
        else:
            summary={"error":str(error) if error else "no active frames","observations":self.frames}
        print("ENDURANCE SUMMARY",json.dumps(summary,sort_keys=True),flush=True)
        return counts,placed

def run(a):
    game=a.game_dir.resolve();driver=a.driver.resolve()
    dotnet=str(Path(a.dotnet).resolve()) if Path(a.dotnet).exists() else a.dotnet
    with tempfile.TemporaryDirectory(prefix="avz2rt-native-endurance-") as tmp:
        tmp=Path(tmp);exe=tmp/("endurance.exe" if os.name=="nt" else "endurance")
        subprocess.run([a.cxx,"-std=c++20","-Wall","-Wextra","-Werror","-I"+str(SDK/"include"),
            f"-DQA_TARGET_WAVE={a.target_wave}",f"-DQA_TAIL_TICKS={a.tail_ticks}",f"-DQA_UNTIL_TERMINAL={int(a.until_terminal)}",
            str(SDK/"entry.cpp"),str(HERE/"endurance.cpp"),"-o",str(exe)],check=True)
        c=ObservedClient([dotnet,"exec","--runtimeconfig",str(game/"Lawn.runtimeconfig.json"),
            "--depsfile",str(game/"Lawn.deps.json"),str(driver),str(tmp/"saves"),"--isolated-fog-fixture"],cwd=game,version=2)
        ev=Evidence()
        try:
            before=setup_fog(c)
            assert before["state"]["sun"]==50 and not before["state"]["plants"]
            r=runtime.run_live(c,str(exe),timeout=a.timeout,poll_interval=.08,max_frames=6000,trace=ev.trace)
            counts,placed=ev.report(result=r)
            s=c.ask("snapshot")
            assert s["active"] and s["state"]["enemiesHidden"] and not s["state"]["zombies"],s
            assert ev.last["wave"]>=a.target_wave and all(w in ev.waves for w in range(1,a.target_wave+1)),ev.waves
            assert ev.last["tick"]>=ev.waves[a.target_wave]+a.tail_ticks,ev.last
            assert counts["planted"]>=5 and placed[8]>=3,(counts,placed)
            assert r["requests"]==r["receipts"]==len(ev.acks),r
            # Only two 25-sun lily pads; free puffs cannot change sun.
            assert placed[16]<=2 and ev.last["sun"]==50-25*placed[16],(placed,ev.last["sun"])
            spawn=next(q for q in c.qa if q[:2]==["FOGQA","spawn"])
            assert int(spawn[3])>0,spawn
            events=c.ask("events",before["eventSequence"])
            actual={e["wave"]:e["tick"] for e in events["events"] if e["kind"]=="wave"}
            assert all(actual.get(w)==tick for w,tick in ev.waves.items()),(actual,ev.waves)
            print("PASS endurance: actual natural wave anchors",actual,"active at stop",
                  s["tick"],"successful ordinary placements",counts["planted"],"native fog enemies present but unobserved.",flush=True)
        except Exception as error:
            ev.report(error=error)
            # A runtime intentionally stops accepting observations upon
            # inactive/epoch changes. Do not label that alone a game loss.
            # Observe the actual scene after the last active frame, without
            # sending game actions or beginning another round. The fixture
            # remains within its original six-minute lifetime.
            outcome="unresolved-runtime-or-environment-stop"; end=None
            until=time.monotonic()+8
            try:
                while True:
                    end=c.ask("snapshot",timeout=3)
                    st=end.get("state",{});scene=st.get("scene")
                    if scene=="ZombiesWon":
                        outcome="natural-loss";break
                    if scene=="LevelIntro" and ev.last and ev.last["wave"]>=a.target_wave:
                        d=c.ask("deckstate",timeout=3)
                        if d.get("ok"):
                            print("NEXT ROUND actual native chooser",d,flush=True)
                            outcome="natural-stage-completed-next-chooser";break
                    if end.get("active"):
                        outcome="qa-time-limit-still-active" if isinstance(error,TimeoutError) else "runtime-stop-still-active"
                        break
                    if time.monotonic()>=until:break
                    time.sleep(.15)
            except Exception as state_error:
                print("final state unavailable:",str(state_error),"process",c.process.poll(),flush=True)
            print("ENDURANCE TERMINAL",json.dumps({"outcome":outcome,"error":str(error),
                  "scene":end.get("state",{}).get("scene") if end else None,
                  "tick":end.get("tick") if end else None,"wave":ev.last["wave"] if ev.last else None,
                  "active":end.get("active") if end else None,"processCode":c.process.poll()},sort_keys=True),flush=True)
            if end is not None:print("ENDURANCE FINAL GAME STATE",end,flush=True)
            print("recent game output",list(c.recent_output),flush=True)
            # An explicit natural loss is a valid long-game test outcome,
            # not a claim of winning. No proof of terminal scene => failure.
            if a.until_terminal and outcome in ("natural-loss","natural-stage-completed-next-chooser"):
                return
            raise
        finally:
            c.close();c.process.terminate();c.process.wait(15)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("game_dir",type=Path)
    p.add_argument("driver",type=Path)
    p.add_argument("dotnet")
    p.add_argument("--cxx",default="g++")
    p.add_argument("--target-wave",type=int,default=3)
    p.add_argument("--tail-ticks",type=int,default=500)
    p.add_argument("--timeout",type=int,default=180)
    p.add_argument("--until-terminal",action="store_true",help="Continue ordinary policy until natural loss/stage transition or QA time limit; not a target+tail stop.")
    a=p.parse_args()
    if not 2<=a.target_wave<=20 or not 100<=a.tail_ticks<=10000 or not 30<=a.timeout<=350:
        p.error("invalid endurance limits")
    if a.until_terminal and a.target_wave!=20:
        p.error("--until-terminal currently targets one native twenty-wave survival stage")
    os.environ.setdefault("DOTNET_PROCESSOR_COUNT","2")
    os.environ.setdefault("LP_NUM_THREADS","2")
    run(a)
