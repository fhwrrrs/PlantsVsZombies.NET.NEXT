"""Four sealed W2000 synthetic checkpoint segments, one attempt per class.
Uses the actual AvZ1 SDK plan exporter and product host; no external script,
clock acceleration, player save or fake hold command. Native observer ends
on transition/loss. Test snapshots are read-only, and receipt failures are
recorded (never retried). Only the requested final game SHA is accepted.
"""
import argparse
import concurrent.futures
import hashlib
import inspect
import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/"tools/avz-next"))
sys.path.insert(0,str(ROOT/"tools/machine-control"))
from client import Client
import host

SOURCE={
    "slow":("f130f6540eb8801ac059bd5b4b62499ef890132ac5e5d7eccd138172f37de24b",4),
    "variable":("3e862f3ca195d26224f23c127ef4a333b29ee795d2b6fa8a6f640b0346167be0",6),
    "fast":("d06be00f3b43d002dfd1f8170140131b71e3b38944810b21ecae86daa91ab234",1),
    "top":("739a80b053f522e5ac78db170ae16cd31eb9812cf6af401f6d53fe567415dc24",25),
}
PIN="b87b361d4dab8aea4a99c5bb74506a52c8a55c517739a56a6e21e242ebcd04fb"
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def fields(t): return dict(re.findall(r"([A-Za-z]+)=([^ ]+)",t))
def type_counts(t): return {k:int(v) for k,v in (part.split(":") for part in t.split(",") if part)}

class Observe(Client):
    def __init__(self,path,*args,**kwargs):
        self.log=open(path,"x",encoding="utf-8",buffering=1)
        self.log_lock=threading.Lock()
        self.traces=[]; self.ended=threading.Event(); self.last=0; self.active=False
        self.status=None; self.attempts={}; self.configs=[]; self.acks={}
        super().__init__(*args,**kwargs)
    def write(self,prefix,value):
        with self.log_lock:
            print(prefix,value,flush=True,file=self.log)
    def _read(self):
        try:
            for line in self.process.stdout:
                if line.startswith(self._prefix):
                    self._answers.put(json.loads(line[8:]))
                elif line.startswith(b"LATEQA "):
                    t=line.decode("utf-8","replace").strip()
                    self.traces.append(t)
                    self.write("NATIVE",t)
                elif b"Error" in line or b"failed" in line.lower():
                    self.write("LOG",line.decode("utf-8","replace").strip())
        finally:
            self._answers.put(None); self.ended.set()
    def capture(self,s):
        if not s.get("ok"): raise RuntimeError(s)
        for r in s.get("receipts",[]): self.attempts[r["sequence"]]=r
        if self.status is None or any(s[k]!=self.status[k] for k in ("enabled","attempted","collected","skippedBusy")):
            self.write("PICKUP",json.dumps(s,ensure_ascii=False))
        self.status=s
    def ask(self,*parts,**kwargs):
        r=super().ask(*parts,**kwargs)
        if parts[0]=="snapshot" and r.get("active"): self.active=True
        if parts[:2]==("autocollect","config"):
            self.configs.append(r); self.write("CONFIG",(parts,r))
        if parts[0]=="waveop": self.write("ORDER",(parts,r))
        if parts[0]=="ack" and r.get("result")!="pending":
            self.acks[parts[1]]=r; self.write("ACK",r)
        if parts[:2]==("autocollect","status"):
            self.capture(r)
        elif self.active and time.monotonic()-self.last>=.12:
            self.last=time.monotonic()
            self.capture(super().ask("autocollect","status",timeout=3))
        return r
    def terminal(self):
        return any(x.startswith("LATEQA TERMINAL ") for x in self.traces)
    def event(self,prefix):
        values=[x for x in self.traces if x.startswith(prefix)]
        if len(values)!=1: raise RuntimeError((prefix,len(values)))
        return values[0]

def run_case(a,plan,kind):
    expected,seed=SOURCE[kind]
    source=Path(a.source)/f"{kind}-source"/"isolated"
    sourcefile=source/"docs/userdata/game1_13.dat"
    if not (source/f"qa-generated-checkpoint-{kind}").is_file() or sha(sourcefile)!=expected:
        raise ValueError("not a sealed synthetic source: "+kind)
    case=a.out/kind; case.mkdir()
    clone=case/"isolated"; shutil.copytree(source,clone)
    game=a.game
    c=Observe(case/"trace.log",[str(a.dotnet),"exec","--runtimeconfig",str(game/"Lawn.runtimeconfig.json"),
          "--depsfile",str(game/"Lawn.deps.json"),str(a.driver),"play",kind,str(clone)],cwd=game,version=2)
    receipts=[]; snapshot=None
    def until_terminal(read,done,last):
        # Keep the actual host alive (and its default collector enabled).
        # No commands here mutate state. The native observer reads terminal
        # state and exits on the same game tick, so EOF is expected then.
        nonlocal receipts,snapshot
        receipts=list(done); snapshot=last
        cap=last["waveStart"]+a.max_segment_ticks
        c.write("HOLD",f"start={last['tick']} anchor={last['waveStart']} cap={cap}")
        while not c.terminal() and c.process.poll() is None:
            try:
                s=read("snapshot"); snapshot=s
                if s.get("tick",0)>cap+2:
                    raise RuntimeError("native target step cap exceeded")
            except (EOFError,BrokenPipeError):
                c.ended.wait(2)
                if not c.terminal(): raise
                break
            time.sleep(.12)
    try:
        initial=c.ask("autocollect","status")
        if not initial.get("ok") or initial["enabled"]:
            raise RuntimeError("unconfigured collector must be OFF")
        receipts,_=host.drive(c,plan,timeout=210,after_plan=until_terminal,allow_rejected_receipts=True)
        c.process.wait(15); c.ended.wait(2)
        loaded=fields(c.event("LATEQA RELOADED "))
        start=fields(c.event("LATEQA WAVE 20 "))
        end=fields(c.event("LATEQA TERMINAL "))
        exact=json.loads(c.event("LATEQA TERMINAL_COLLECT ").split(" ",2)[2]); c.capture(exact)
        assert c.process.returncode==0,(kind,c.process.returncode)
        assert int(loaded["seed"])==seed and int(loaded["slots"])==10 and int(loaded["flags"])==199
        assert len(receipts)==8 and receipts[0]["result"]=="configured"
        anchor=int(start["tick"]); assert int(end["tick"])<=anchor+a.max_segment_ticks
        fires=[]
        for op,r in zip(plan.operations[1:],receipts[1:]):
            assert r["observedTick"]>=anchor+op.offset
            if op.verb!="recover": assert r["observedTick"]==anchor+op.offset
            fires.append(dict(r,verb=op.verb,target=[op.args[1],op.args[2]/100]))
        fired=[r for r in fires if r["result"]=="fired"]
        assert int(end["flights"])==len(fired)
        assert int(end["disposed"])<=int(end["flights"])
        assert exact["enabled"] and exact["interval"]==10 and exact["mask"]==63
        assert sum(r.get("enabled") is True for r in c.configs)==1,c.configs
        assert len(c.attempts)==exact["attempted"],("receipt history gap",len(c.attempts),exact["attempted"])
        accepted=[r for r in c.attempts.values() if r["result"]=="collected"]
        assert len(accepted)==exact["collected"]==sum(exact["byType"].values())
        assert len({r["tick"] for r in accepted})==len(accepted)
        assert not {r["tick"] for r in c.attempts.values()} & {r["observedTick"] for r in fired}
        result=dict(kind=kind,sourceSHA=expected,boardSeed=seed,slots=10,initialCannons=12,
             initialSun=int(loaded["sun"]),initialMoney=int(loaded["money"]),
             spawnTick=anchor,firstEnemies=type_counts(start["actual"]),firstAlive=int(start["alive"]),
             nativeOutcome=end["outcome"],endTick=int(end["tick"]),endStage=int(end["stage"]),endFlags=int(end["flags"]),
             peakAlive=int(end["peak"]),seenEnemies=int(end["seen"]),remainingEnemies=int(end["remaining"]),
             remainingCannons=int(end["cobs"]),finalSun=int(end["sun"]),finalMoney=int(end["money"]),
             flights=int(end["flights"]),disposed=int(end["disposed"]),fired=len(fired),receipts=fires,
             autoStatus={k:exact[k] for k in ("enabled","interval","mask","attempted","collected","byType","scans","skippedBusy")},
             autoAttempts=list(c.attempts.values()),elapsedWallSeconds=float(end["elapsed"]))
        (case/"result.json").write_text(json.dumps(result,indent=2)+"\n")
        print(kind,result["nativeOutcome"],"fired",result["fired"],"cobs",result["remainingCannons"],
              "remaining",result["remainingEnemies"],"sun",result["finalSun"],"money",result["finalMoney"],
              "auto",result["autoStatus"],flush=True)
        return result
    except Exception as e:
        c.write("FAIL",repr(e))
        print(kind,"FAILED without retry:",repr(e),flush=True)
        (case/"error.txt").write_text(repr(e)+"\n")
        return dict(kind=kind,error=repr(e),receipts=receipts or list(c.acks.values()))
    finally:
        if c.process.poll() is None:
            c.process.terminate()
            try:c.process.wait(15)
            except subprocess.TimeoutExpired: c.process.kill();c.process.wait(5)
        c.ended.wait(2)
        try:c.close()
        except BrokenPipeError:pass
        c.log.close()
        assert sha(sourcefile)==expected,"sealed source changed"
        assert sha(game/"Lawn.dll")==a.sha,"game pin changed while testing"

def main():
    p=argparse.ArgumentParser()
    for k in ("game","driver","dotnet","source","out"): p.add_argument(k,type=Path)
    p.add_argument("--sha",default=PIN)
    p.add_argument("--jobs",type=int,choices=(1,2),default=2)
    p.add_argument("--max-segment-ticks",type=int,default=15000,choices=(5500,15000))
    p.add_argument("--cxx",default="g++")
    a=p.parse_args()
    for k in ("game","driver","dotnet","source","out"): setattr(a,k,getattr(a,k).resolve())
    # Explicit new synthetic test destination; never touch prior results.
    if a.out.parent!=Path(tempfile.gettempdir()) or not a.out.name.startswith("pvz-wave2000-"):
        raise ValueError("fresh dedicated tmp output only")
    if sha(a.game/"Lawn.dll")!=a.sha: raise ValueError("unexpected game pin")
    if not {"after_plan","allow_rejected_receipts"}.issubset(inspect.signature(host.drive).parameters):
        raise RuntimeError("required actual SDK host lifecycle extension missing")
    a.out.mkdir()
    exe=a.out/"full-plan"
    subprocess.run([a.cxx,"-std=c++17","-O2","-I"+str(ROOT/"tools/avz-next/include"),
                    str(ROOT/"tools/avz-next/entry.cpp"),str(HERE/"full.cpp"),"-o",str(exe)],check=True,timeout=30)
    result=subprocess.run([str(exe)],capture_output=True,check=True,timeout=5)
    planfile=a.out/"full.plan";planfile.write_bytes(result.stdout); exe.unlink()
    plan=host.read_plan(planfile)
    assert plan.collector is None and len(plan.operations)==8
    print("PIN",a.sha,"driver",sha(a.driver),"host",sha(ROOT/"tools/avz-next/host.py"),flush=True)
    print(result.stdout.decode(),flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.jobs) as pool:
        futures=[pool.submit(run_case,a,plan,kind) for kind in SOURCE]
        observations=[f.result() for f in futures]
    (a.out/"comparison.json").write_text(json.dumps(observations,indent=2)+"\n")
    assert len(observations)==4 and not any("error" in v for v in observations),observations
    print("FOUR independent native target segments completed. No retries.",flush=True)
if __name__=="__main__": main()
