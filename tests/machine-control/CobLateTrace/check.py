"""One AvZ1 host-driven short W2000 slow-source QA run, with default auto pickup.
Never executes or imports external scripts, never writes original/player saves.
The supplied GAME and DRIVER must be matching Release builds and authorized test resources.
"""
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/"tests/machine-control/LatePool2000"))
from check import Trace
sys.path.insert(0,str(ROOT/"tools/avz-next"))
import host
HASH="f130f6540eb8801ac059bd5b4b62499ef890132ac5e5d7eccd138172f37de24b"
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
class Observe(Trace):
    def __init__(self,*a,**kw):
        self.status=[]; self.last=0; self.active=False; self.logs=[]
        super().__init__(*a,**kw)
    def _read(self):
        try:
            for line in self.process.stdout:
                if line.startswith(self._prefix): self._answers.put(json.loads(line[8:]))
                elif line.startswith((b"LATEQA ",b"COBTRACE ")):
                    t=line.decode("utf-8","replace").strip()
                    self.traces.append(t); print(t,flush=True)
                elif b"Error" in line or b"failed" in line.lower(): print(line.decode("utf-8","replace").strip(),flush=True)
        finally: self._answers.put(None); self.ended.set()
    def ask(self,*fields,**kwargs):
        r=super().ask(*fields,**kwargs)
        if fields[0]=="snapshot" and r.get("active"): self.active=True
        if fields[0] in {"waveop","nowop"} or (fields[0]=="ack" and r.get("result")!="pending"):
            print("WIRE",fields,r,flush=True)
        if fields[:2]==("autocollect","config"):
            self.logs.append((fields,r))
            print("CONFIG",fields,r,flush=True)
        # Serial observation only, not a second control owner. Only the actual SDK host
        # sends configuration/operations, and the server arbitrates collection.
        if self.active and fields[:2]!=("autocollect","status") and time.monotonic()-self.last>=.11:
            self.last=time.monotonic()
            s=super().ask("autocollect","status",timeout=3)
            if not s.get("ok"): raise RuntimeError(s)
            self.status.append(s)
            print("PICKUP",json.dumps(s,ensure_ascii=False),flush=True)
        return r
def run(a):
    source=Path(a.source).resolve()
    origin=source/"docs/userdata/game1_13.dat"
    if not (source/"qa-generated-checkpoint-slow").is_file() or sha(origin)!=HASH:
        raise ValueError("Refuse any source except the sealed synthetic slow checkpoint")
    game=Path(a.game).resolve()
    driver=Path(a.driver).resolve()
    dotnet=Path(a.dotnet).resolve()
    with tempfile.TemporaryDirectory(prefix="pvz-wave2000-pickup-") as t:
        temp=Path(t); clone=temp/"isolated"; shutil.copytree(source,clone)
        binary=temp/"short"
        subprocess.run([a.cxx,"-std=c++17","-O2","-I"+str(ROOT/"tools/avz-next/include"),
                        str(ROOT/"tools/avz-next/entry.cpp"),str(HERE/"short.cpp"),"-o",str(binary)],check=True,timeout=30)
        plan=temp/"short.plan"
        result=subprocess.run([str(binary)],capture_output=True,check=True,timeout=5)
        plan.write_bytes(result.stdout)
        entries=host.read_plan(plan); print("LOCAL PLAN",result.stdout.decode(),flush=True)
        c=Observe([str(dotnet),"exec","--runtimeconfig",str(game/"Lawn.runtimeconfig.json"),
                   "--depsfile",str(game/"Lawn.deps.json"),str(driver),"play","slow",str(clone)],
                  cwd=game,version=2)
        try:
            pre=c.ask("autocollect","status"); print("UNCONFIGURED",pre,flush=True)
            assert pre.get("ok") and not pre["enabled"],pre
            receipts,final=host.drive(c,entries,timeout=60)
            final_status=c.ask("autocollect","status"); print("FINAL",json.dumps(final_status),flush=True)
            print("TRAJECTORY",[(i.get("enabled"),i.get("attempted"),i.get("collected"),i.get("skippedBusy")) for i in c.status],flush=True)
            print("RECEIPTS",json.dumps(receipts),flush=True)
            print("STOP",final["tick"],final["wave"],final["waveStart"],flush=True)
            assert len(receipts)==10 and sum(r["result"]=="fired" for r in receipts)==7,receipts
            assert final["wave"]==20 and 278<=final["tick"]-final["waveStart"]<=310,final
            states=[s["enabled"] for s in c.status]
            first=states.index(True); stopped=states.index(False,first+1); restored=states.index(True,stopped+1)
            disabled=[s for s in c.status[stopped:restored] if not s["enabled"]]
            assert len(disabled)>=2 and len({s["attempted"] for s in disabled})==1,disabled
            assert final_status.get("ok") and not final_status["enabled"],final_status
            assert final_status["collected"]>0,final_status
            all_attempts={r["sequence"]:r for state in [*c.status,final_status] for r in state.get("receipts",[])}
            fired_ticks={r["observedTick"] for r in receipts if r["result"]=="fired"}
            successful=[r for r in all_attempts.values() if r["result"]=="collected"]
            assert len(successful)==final_status["collected"],(len(successful),final_status["collected"])
            assert len({r["tick"] for r in successful})==len(successful),successful
            assert not {r["tick"] for r in all_attempts.values()} & fired_ticks,(all_attempts,fired_ticks)
            print("COLLECTED",json.dumps(successful),flush=True)
            print("COUNTERS",json.dumps({k:final_status[k] for k in ("attempted","collected","scans","skippedBusy","byType")}),flush=True)
            print("PASS real SDK host default-on / stop / resume / seven cannon receipts / exit cleanup",flush=True)
        finally:
            if c.process.poll() is None:c.process.terminate()
            c.process.wait(15);c.ended.wait(2)
            try:c.close()
            except BrokenPipeError:pass
            assert sha(origin)==HASH,"source mutated"
            print("SOURCE SHA unchanged; only ephemeral clone touched",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("game");p.add_argument("driver");p.add_argument("dotnet");p.add_argument("source")
    p.add_argument("--cxx",default="g++")
    run(p.parse_args())
