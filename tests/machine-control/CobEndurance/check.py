"""Resource-backed short AvZ1 cannon endurance test. Fixture only; not a full 12-cob match."""
import json
import pathlib
import queue
import subprocess
import sys
import tempfile
import time
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SDK=ROOT/"tools/avz-next"
sys.path.insert(0,str(SDK))
from host import Client,Plan,read_plan,drive

class EnduranceClient(Client):
    def __init__(self,*args,**kwargs):
        self.traces=queue.SimpleQueue();self.terminal={};self.registered=[]
        self.defense_pending=None;self.defense_terminal=[];self.last_defense=0;self.rotate=0
        super().__init__(*args,**kwargs)
    def _read(self):
        try:
            for line in self.process.stdout:
                if line.startswith(self._prefix):self._answers.put(json.loads(line[8:]))
                elif line.startswith(b"POOLQA "):
                    s=line.decode("ascii","replace").strip();self.traces.put(s.split());print(s,flush=True)
        finally:self._answers.put(None)
    def ask(self,*fields,timeout=60):
        reply=super().ask(*fields,timeout=timeout)
        if fields[:2]==("stage","add"):print("REQUEST",fields[2:],reply,flush=True)
        if fields[:2]==("stage","arm"):self.registered=reply.get("ids",[]);print("ARM",reply,flush=True)
        if fields and fields[0]=="ack" and reply.get("result")!="pending" and fields[1] not in self.terminal:
            self.terminal[fields[1]]=reply
            print("TERMINAL",reply,flush=True)
        if fields and fields[0]=="ack" and time.monotonic()-self.last_defense>.65:
            self.last_defense=time.monotonic()
            self.defend()
        return reply
    def defend(self):
        # Independent *ordinary* feedback controller, not a required C++ timeline action.
        # A failed click is an honest rejection and may lead to another candidate later.
        if self.defense_pending:
            id,action=self.defense_pending
            r=super().ask("ack",id)
            if r.get("result")=="pending":return
            print("OPTIONAL-DEFENSE-TERMINAL",action,r,flush=True)
            self.defense_terminal.append((action,r));self.defense_pending=None
        snap=super().ask("snapshot")
        if not snap.get("active"):return
        state=snap["state"];plants=state.get("plants",[])
        def at(row,col):return [p["type"] for p in plants if p["row"]==row and p["col"]==col]
        ready={p["type"] for p in state.get("seeds",[]) if p.get("ready")}
        candidates=[]
        if "Sunflower" in ready and not any(p["type"]=="Sunflower" for p in plants):
            candidates += [(1,r,c) for r,c in [(6,1),(2,1),(5,1)] if not at(r,c)]
        if "Peashooter" in ready:
            for r in [2,6,1,5,3,4]:
                if any(p["row"]==r and p["type"]=="Peashooter" for p in plants):continue
                for c in (2,1):
                    found=at(r,c)
                    if r in (3,4):
                        if found==["Lilypad"]:candidates.append((0,r,c))
                    elif not found:candidates.append((0,r,c))
            if not candidates:
                candidates += [(0,r,c) for r in (2,6,1,5) for c in (1,2) if not at(r,c)]
        if "Lilypad" in ready:
            candidates += [(16,r,c) for r in (3,4) for c in (2,1) if not at(r,c)]
        if not candidates:return
        action=candidates[self.rotate%len(candidates)];self.rotate+=1
        q=super().ask("nowop",snap["epoch"],snap["tick"],32,"card",*action)
        print("OPTIONAL-DEFENSE-REQUEST",snap["tick"],action,q,flush=True)
        if q.get("ok"):self.defense_pending=(q["id"],action)
        else:self.defense_terminal.append((action,q))

def run(game,driver,dotnet,cxx="g++"):
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    dotnet=str(pathlib.Path(dotnet).resolve()) if pathlib.Path(dotnet).exists() else dotnet
    with tempfile.TemporaryDirectory(prefix="avz-cob-endurance-") as tmp:
        d=pathlib.Path(tmp);exe=d/"salvo";planfile=d/"salvo.plan"
        subprocess.run([cxx,"-std=c++17","-Wall","-Wextra","-Werror","-I"+str(SDK/"include"),
                        str(SDK/"entry.cpp"),str(HERE/"short_salvo.cpp"),"-o",str(exe)],check=True)
        with planfile.open("wb") as f:subprocess.run([str(exe)],stdout=f,check=True)
        plan=read_plan(planfile);assert isinstance(plan,Plan)
        print("NATIVE SELF-WRITTEN SHORT SEQUENCE\n"+planfile.read_text(),flush=True)
        client=EnduranceClient([dotnet,"exec","--runtimeconfig",str(game/"Lawn.runtimeconfig.json"),
                                "--depsfile",str(game/"Lawn.deps.json"),str(driver),str(d/"saves"),
                                "--isolated-pool-fixture"],cwd=game,version=2)
        start=time.monotonic();traces=[]
        def drain():
            while True:
                try:traces.append(client.traces.get_nowait())
                except queue.Empty:return
        def evidence():
            drain()
            try:
                snap=client.ask("snapshot",timeout=4);events=client.ask("events",0,timeout=4)
            except Exception as e:
                print("PARTIAL: no final snapshot",repr(e),flush=True);return {}
            print("END STATE epoch/tick/wave/active/sun",snap.get("epoch"),snap.get("tick"),snap.get("wave"),
                  snap.get("active"),snap.get("state",{}).get("sun"),flush=True)
            print("WAVE EVENTS",events,flush=True)
            targets=[p for p in traces if p[1]=="projectile"];impacts=[p for p in traces if p[1]=="impact"]
            print("PARTIAL OR FINAL",{"wallSeconds":round(time.monotonic()-start,2),"actualFiredAcks":sum(r.get("result")=="fired" for r in client.terminal.values()),
                    "projectiles":targets,"impacts":impacts,"terminal":client.terminal,"ordinaryDefense":client.defense_terminal},flush=True)
            return {"snapshot":snap,"events":events,"targets":targets,"impacts":impacts}
        try:
            receipts,_=drive(client,plan,160)
            deadline=time.monotonic()+25
            while True:
                drain()
                if len([p for p in traces if p[1]=="impact"])>=6:break
                if time.monotonic()>deadline:raise TimeoutError("six cannon impacts not observed")
                time.sleep(.1)
            result=evidence();wave_ticks={e["wave"]:e["tick"] for e in result["events"]["events"] if e["kind"]=="wave"}
            assert {1,2,3}<=wave_ticks.keys(),wave_ticks
            shots=[(o,r) for o,r in zip(plan.operations,receipts) if o.verb in ("fire","recover")]
            assert len(shots)==6
            for op,r in shots:
                assert r["result"]=="fired" and (r["observedTick"]==wave_ticks[op.wave]+op.offset if op.verb=="fire" else
                           r["observedTick"]>=wave_ticks[op.wave]+op.offset),(op,r,wave_ticks)
            targets=result["targets"];impacts=result["impacts"]
            assert len(targets)==6 and len(impacts)==6
            assert {t[2] for t in targets}=={t[2] for t in impacts}
            ready=[p for p in traces if p[1]=="ready"];firing=[p for p in traces if p[1]=="state" and p[4]=="CobcannonFiring"]
            for row in ("1","5"):
                ticks=[int(p[5]) for p in firing if p[2]==row]
                observed_ready=[int(p[4]) for p in ready if p[2]==row]
                assert len(ticks)==3 and all(any(a<r<b for r in observed_ready) for a,b in zip(ticks,ticks[1:])),(row,ticks,observed_ready)
            print("PASS: 3 or more natural waves, 3 salvos, 6 real fires/impacts, both stock cannons rearmed twice, normal cards and native C++ staged receipts.",flush=True)
        except Exception:
            evidence()
            raise
        finally:
            client.close();client.process.terminate();client.process.wait(timeout=15)

if __name__=="__main__":run(*sys.argv[1:])
