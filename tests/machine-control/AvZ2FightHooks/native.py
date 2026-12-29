"""Run one complete ordinary Adventure1-1 through the actual C++ host.
Use fresh disposable profile, existing UI-only AdventureClear driver, and
read-only native award verification. This is not a test of third-party scripts.
"""
import argparse,hashlib,json,pathlib,subprocess,sys,tempfile,os,queue,time
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SDK=ROOT/"tools/avz-next/v2rt"
sys.path.insert(0,str(ROOT/"tools/machine-control"))
sys.path.insert(0,str(SDK))
from client import Client
from host import run_live
class Trace(Client):
    def __init__(self,*a,**kw):self.messages=queue.SimpleQueue();super().__init__(*a,**kw)
    def _read(self):
        try:
            for line in self.process.stdout:
                if line.startswith(self._prefix):self._answers.put(json.loads(line[8:]))
                elif line.startswith(b"ADVENTUREQA "):
                    s=line.decode("ascii","replace").strip();self.messages.put(s);print(s,flush=True)
        finally:self._answers.put(None)
def main():
    p=argparse.ArgumentParser();p.add_argument("game",type=pathlib.Path);p.add_argument("driver",type=pathlib.Path);p.add_argument("dotnet");p.add_argument("--reference",type=pathlib.Path);p.add_argument("--reference-kind",choices=("logger","coroutine"),default="logger");a=p.parse_args()
    game=a.game.resolve(strict=True);driver=a.driver.resolve(strict=True)
    assert driver.parent==game and (game/"Content"/"resources.xml").is_file()
    for k,v in (("SDL_VIDEODRIVER","offscreen"),("SDL_AUDIODRIVER","dummy"),("ALSOFT_DRIVERS","null"),
                ("LIBGL_ALWAYS_SOFTWARE","1"),("DOTNET_PROCESSOR_COUNT","2"),("LP_NUM_THREADS","2")):os.environ.setdefault(k,v)
    with tempfile.TemporaryDirectory(prefix="avz7-adventure-") as tmp:
        exe=pathlib.Path(tmp)/"script"
        extras=[]
        if a.reference:
            from original import source
            data=source(a.reference,a.reference_kind)
            raw=pathlib.Path(tmp)/"official.cpp";raw.write_bytes(data)
            extras=["-DAVZ7_ORIGINAL_TUTORIAL",str(raw)]
            print("HOOKQA full exact original tutorial AScript",len(data),hashlib.sha256(data).hexdigest(),flush=True)
        subprocess.run(["g++","-std=c++20","-Wall","-Wextra","-Werror","-I"+str(SDK/"include"),
                        str(SDK/"entry.cpp"),str(HERE/"adventure.cpp"),*extras,"-o",str(exe)],check=True)
        c=Trace([a.dotnet,"exec","--runtimeconfig",str(game/"Lawn.runtimeconfig.json"),"--depsfile",str(game/"Lawn.deps.json"),str(driver),str(pathlib.Path(tmp)/"saves")],cwd=game,version=2)
        logs=[];acts={};acks={};anchors={};exit_event=None
        def trace(e):
            nonlocal exit_event
            kind=e["kind"]
            if kind=="frame":
                f=e["frame"];w=f["wave"];anchor=f.get("waveStart")
                if anchor is not None and w not in anchors:anchors[w]=anchor;print("HOOKQA WAVE",w,anchor,flush=True)
            elif kind=="queued":acts[e["rid"]]=e;print("HOOKQA QUEUED",json.dumps(e),flush=True)
            elif kind=="ack":acks[e["rid"]]=e;print("HOOKQA ACK",json.dumps(e),flush=True)
            elif kind in ("fight-enter","fight-exit"):
                print("HOOKQA",kind,json.dumps(e),flush=True)
                if kind=="fight-exit":exit_event=e
        try:
            result=run_live(c,str(exe),timeout=240,poll_interval=.05,max_frames=5000,trace=trace,fight_hooks=True,active_script=bool(a.reference and a.reference_kind=="coroutine"))
            assert exit_event and result["fightExit"] in ("completed","board-departed") and not exit_event["native"]["active"]
            assert result["requests"]==result["receipts"] and set(acts)<=set(acks)
            exact=[]
            for rid,act in acts.items():
                if act["op"]!="wavecard" or acks[rid]["result"]!="planted":continue
                w,offset,*_=act["args"];actual=acks[rid]["observedTick"]
                assert w in anchors and actual==anchors[w]+offset,(w,offset,actual,anchors)
                exact.append([rid,w,offset,anchors[w],actual])
            assert exact
            until=time.monotonic()+25
            while time.monotonic()<until:
                try:logs.append(c.messages.get(timeout=.2))
                except queue.Empty:pass
                if any("AWARD_SCREEN level=2 sunflower=True nativeAwardClick=True" in l for l in logs):break
            assert any("REWARD_VISIBLE seed=Sunflower" in l for l in logs),logs
            assert any("AWARD_SCREEN level=2 sunflower=True nativeAwardClick=True" in l for l in logs),logs
            print("PASS native fight hooks, actual exact wave timestamps and natural Adventure1-1 award",json.dumps(dict(result=result,exact=exact,anchors=anchors)),flush=True)
        finally:
            try:c.close()
            finally:
                if c.process.poll() is None:c.process.terminate();c.process.wait(timeout=15)
if __name__=="__main__":main()
