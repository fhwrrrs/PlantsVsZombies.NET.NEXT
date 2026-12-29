"""Actual isolated high-stage pool native observation + C++ ordinary card.
Compare the wire/SDK health data against independently sampled same-tick native
fields. The exact original arithmetic and predicate are locally compiled from
reviewed pinned archive spans and never copied into the repository.
"""
import os,sys,tempfile,subprocess,json,importlib.util,threading
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/"tools/avz-next/v2rt"
sys.path.insert(0,str(ROOT/"tools/machine-control"));sys.path.insert(0,str(SDK))
from client import Client
import host
from original import data_header
spec=importlib.util.spec_from_file_location("health_pool",HERE.parent/"PoolSmoke/check.py");pool=importlib.util.module_from_spec(spec);spec.loader.exec_module(pool)
class Trace(Client):
    def __init__(self,*a,**kw):
        self.native={};self.marker=None;self.recent=[];self.chooser=threading.Event()
        super().__init__(*a,**kw)
    def _read(self):
        try:
            for line in self.process.stdout:
                if line.startswith(self._prefix):self._answers.put(json.loads(line[8:]))
                elif line.strip()==b"HPQA_CHOOSER_READY":self.chooser.set()
                elif line.startswith(b"HPQA INIT "):
                    self.marker=line.decode().strip()
                    print(self.marker,flush=True)
                elif line.startswith(b"HPQA "):
                    _,kind,t,id,*data=line.decode().split()
                    self.native[(kind,int(t),int(id))]=tuple(map(int,data))
                else:self.recent.append(line.decode("utf8","replace").strip());self.recent=self.recent[-25:]
        finally:self._answers.put(None);self.chooser.set()
def main(game,driver,dotnet,reference):
    g,d=Path(game).resolve(),Path(driver).resolve()
    if d.parent!=g or not (g/"Content/resources.xml").is_file():raise ValueError("native driver must be beside isolated authorized game output")
    for k,v in dict(SDL_VIDEODRIVER="offscreen",SDL_AUDIODRIVER="dummy",ALSOFT_DRIVERS="null",LIBGL_ALWAYS_SOFTWARE="1",DOTNET_PROCESSOR_COUNT="2",LP_NUM_THREADS="2",MESA_SHADER_CACHE_DISABLE="true").items():os.environ.setdefault(k,v)
    with tempfile.TemporaryDirectory(prefix="pvz-entityhp-") as tmp:
        t=Path(tmp);exe=t/"runner";data_header(reference,t/"health_excerpt.h")
        subprocess.run(["g++","-std=c++20","-Wall","-Wextra","-Werror","-I"+str(SDK/"include"),"-I"+str(t),str(SDK/"entry.cpp"),str(HERE/"live.cpp"),"-o",str(exe)],check=True)
        c=Trace([dotnet,"exec","--runtimeconfig",str(g/"Lawn.runtimeconfig.json"),"--depsfile",str(g/"Lawn.deps.json"),str(d),str(t/"saves"),"--isolated-pool-fixture"],cwd=g,version=2)
        trace=[]
        try:
            if not c.chooser.wait(120) or c.process.poll() is not None:raise RuntimeError("native chooser readiness unavailable")
            print("Native chooser marker observed",flush=True)
            pool.setup_pool(c,deck=[1,16,3,34,47,35,14,62,0])
            assert c.marker is not None
            result=host.run_live(c,str(exe),timeout=120,poll_interval=.035,max_frames=2400,trace=trace.append,entity_health=True)
            assert any(e.get("result")=="planted" for e in trace),result
            counts={"plant":0,"helm":0,"shield":0,"noArmor":0,"newSunflower":0};examples={}
            for e in trace:
                if e["kind"]!="frame":continue
                f=e["frame"];tick=f["tick"]
                for p in f["plants"]:
                    n=c.native.get(("P",tick,p["id"]))
                    if n is None or p["maxHp"] is None:continue
                    if tuple((p["hp"],p["maxHp"]))!=n:raise AssertionError(("plant same tick",p,n,tick))
                    counts["plant"]+=1
                    if p["type"]==1:counts["newSunflower"]+=1;examples.setdefault("newSunflower",(tick,p["id"],n))
                for z in f["zombies"]:
                    n=c.native.get(("Z",tick,z["id"]))
                    if n is None or z["oneHp"] is None or z["twoHp"] is None:continue
                    if (z["hp"],z["oneHp"],z["twoHp"])!=n[:3]:raise AssertionError(("armor same tick",z,n,tick))
                    for label,truth in (("helm",z["oneHp"]>0),("shield",z["twoHp"]>0),("noArmor",z["oneHp"]==z["twoHp"]==0)):
                        if truth:counts[label]+=1;examples.setdefault(label,(tick,z["id"],n))
            assert all(counts[k]>0 for k in ("newSunflower","plant","helm","shield")),counts
            print("PASS real C++ exact original bounded HP arithmetic and full-cob predicate + native same-tick fields + legitimate plant ACK",json.dumps({"host":result,"compared":counts,"examples":examples}),flush=True)
        except Exception:
            print("PARTIAL",c.marker,"native samples",len(c.native),"frames",sum(e["kind"]=="frame" for e in trace),"recent",c.recent,flush=True);raise
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=="__main__":main(*sys.argv[1:])
