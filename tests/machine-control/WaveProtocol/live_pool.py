"""Actual C++→plan→host→software-GL game integration.
Compile/run only our own fixture's C++ source; original attachments are separate compile-only checks.
The same real read_plan and drive functions used by the shipped host CLI drive the test fixture.
"""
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
from host import Client,read_plan,drive,Plan

class ObservedClient(Client):
    def __init__(self,*args,**kwargs):
        self.trace=queue.SimpleQueue()
        super().__init__(*args,**kwargs)
    def _read(self):
        try:
            for line in self.process.stdout:
                if line.startswith(self._prefix):
                    self._answers.put(json.loads(line[8:]))
                elif line.startswith(b"POOLQA "):
                    msg=line.decode("ascii","replace").strip()
                    self.trace.put(msg)
                    print(msg,flush=True)
        finally:self._answers.put(None)

def run(game_dir,driver,dotnet,cxx="g++"):
    game_dir=pathlib.Path(game_dir).resolve();driver=pathlib.Path(driver).resolve()
    dotnet=str(pathlib.Path(dotnet).resolve()) if pathlib.Path(dotnet).exists() else dotnet
    with tempfile.TemporaryDirectory(prefix="avz-native-sdk-pool-") as tmp:
        tmp=pathlib.Path(tmp);exe=tmp/"avz-live";plan_file=tmp/"pool.plan"
        subprocess.run([cxx,"-std=c++17","-Wall","-Wextra","-Werror","-I"+str(SDK/"include"),
                        str(SDK/"entry.cpp"),str(HERE/"live_pool.cpp"),"-o",str(exe)],check=True)
        with plan_file.open("wb") as stream:subprocess.run([str(exe)],stdout=stream,check=True)
        plan=read_plan(plan_file);assert isinstance(plan,Plan)
        print("SELF-WRITTEN NATIVE C++ PLAN:\n"+plan_file.read_text(),flush=True)
        client=ObservedClient([dotnet,"exec","--runtimeconfig",str(game_dir/"Lawn.runtimeconfig.json"),
                               "--depsfile",str(game_dir/"Lawn.deps.json"),str(driver),
                               str(tmp/"saves"),"--isolated-pool-fixture"],cwd=game_dir,version=2)
        try:
            receipts,snapshot=drive(client,plan,180)
            assert [r["result"] for r in receipts]==["planted","configured","fired","fired","planted"],receipts
            assert snapshot["active"],snapshot
            board=snapshot["state"]
            assert board["rows"]==6,board
            seeds=[c["type"] for c in board["seeds"]]
            expected=["Sunflower","Lilypad","Kernelpult","Cobcannon","InstantCoffee","Iceshroom","Imitater","Blover","Peashooter"]
            assert seeds==expected,seeds
            assert board["seeds"][6]["imitates"]=="Iceshroom"
            positions={(p["type"],p["row"],p["col"]) for p in board["plants"]}
            assert {("Sunflower",6,1),("Lilypad",3,2)}<=positions,positions
            events=client.ask("events",0)
            assert events["ok"],events
            waves={e["wave"]:e["tick"] for e in events["events"] if e["kind"]=="wave"}
            assert 1 in waves,waves
            for receipt,op in zip(receipts,plan.operations):
                assert receipt["observedTick"]==waves[op.wave]+op.offset,(receipt,waves,op)
            print("REAL NATIVE HOST RECEIPTS",waves,receipts,flush=True)
            # The test fixture observes actual engine projectiles from creation to removal.
            traces=[];end=time.monotonic()+45
            while time.monotonic()<end:
                while True:
                    try:traces.append(client.trace.get_nowait().split())
                    except queue.Empty:break
                targets=[r for r in traces if r[1]=="projectile"]
                impact={r[2] for r in traces if r[1]=="impact"}
                a=[r for r in targets if int(r[3])==2 and abs(float(r[4])-629)<=2]
                b=[r for r in targets if int(r[3])==4 and abs(float(r[4])-717)<=2]
                if a and b and {a[0][2],b[0][2]}<=impact:break
                time.sleep(.05)
            else:raise AssertionError("native fractional impact evidence missing: "+str(traces))
            print("PASS: Native C++ SDK → staged host → real normal deck, exact -599/-95/+10 game ticks; two real cobs produced fractional-target projectiles and completed flight.",flush=True)
        finally:
            client.close()
            client.process.terminate()
            client.process.wait(timeout=15)

if __name__=="__main__":run(*sys.argv[1:])
