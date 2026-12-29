"""Real isolated Pool, ordinary first-legal alternative requests through C++ SDK."""
import argparse,importlib.util,json,os,pathlib,subprocess,sys,tempfile,time,threading
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];RT=ROOT/'tools/avz-next/v2rt'
sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
from check import setup_pool,wait
sys.path.insert(0,str(RT))
spec=importlib.util.spec_from_file_location('rt_cardany',RT/'host.py');host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)
from client import Client
class StartupClient(Client):
    def __init__(self,*args,**kwargs):
        self.chooser=threading.Event();super().__init__(*args,**kwargs)
    def _read(self):
        try:
            for line in self.process.stdout:
                if line.startswith(self._prefix):self._answers.put(json.loads(line[8:]))
                elif line.strip()==b'FEQA_CHOOSER_READY':self.chooser.set()
        finally:self._answers.put(None);self.chooser.set()
    def ask(self,*parts,timeout=120):return super().ask(*parts,timeout=timeout)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('game',type=pathlib.Path);p.add_argument('driver',type=pathlib.Path);p.add_argument('dotnet',type=pathlib.Path);a=p.parse_args()
    G=a.game.resolve(strict=True);D=a.driver.resolve(strict=True)
    assert (G/'Content'/'resources.xml').is_file() and D.parent==G,"driver and authorized Content must be beside native game"
    for key,value in {'SDL_VIDEODRIVER':'offscreen','SDL_AUDIODRIVER':'dummy','ALSOFT_DRIVERS':'null','LIBGL_ALWAYS_SOFTWARE':'1','MESA_SHADER_CACHE_DISABLE':'true','LP_NUM_THREADS':'2','DOTNET_PROCESSOR_COUNT':'2'}.items():os.environ.setdefault(key,value)
    with tempfile.TemporaryDirectory(prefix='pvz-cardany-real-') as tmp:
        root=pathlib.Path(tmp);exe=root/'trusted-sdk';storage=root/'fresh-save'
        subprocess.run(['g++','-std=c++20','-Wall','-Wextra','-Werror','-I'+str(RT/'include'),str(RT/'entry.cpp'),str(HERE/'live.cpp'),'-o',str(exe)],check=True)
        c=StartupClient([str(a.dotnet.resolve(strict=True)),'exec','--runtimeconfig',str(G/'Lawn.runtimeconfig.json'),'--depsfile',str(G/'Lawn.deps.json'),str(D),str(storage),'--isolated-pool-fixture'],cwd=G,version=2)
        try:
            # The shared FE native test driver emits this marker only from
            # an actual native chooser; avoid early control startup races.
            if not c.chooser.wait(90) or c.process.poll() is not None:raise RuntimeError("native chooser marker unavailable; no battle started")
            print("Native chooser readiness observed",flush=True)
            setup_pool(c,deck=[1,16,0,34,47,35,14,62,3])
            ev=[]
            def trace(e):
                if e['kind'] in ('queued','ack'):print('REAL',json.dumps(e,sort_keys=True),flush=True)
                if e['kind'] in ('queued','ack'):ev.append(e)
            result=host.run_live(c,exe,timeout=90,poll_interval=.025,trace=trace)
            cards=[e for e in ev if e['kind']=='ack' and e.get('op')=='cardany']
            definitive=[e for e in cards if e['result']!='expired-observation']
            assert [e['result'] for e in definitive]==['planted','no-legal-alternative','planted','planted'],cards
            assert all(e['observedTick']>=0 for e in definitive)
            f=wait(lambda:c.ask('frame'),lambda r:r.get('complete') is True)
            state=[(x['row'],x['col'],x['type']) for x in f['plants']]
            assert (1,6,0) in state and (3,5,16) in state and (3,5,34) in state
            assert (6,8,0) not in state and (4,5,16) not in state and (4,5,34) not in state and (1,3,1) not in state
            assert f['sun']==1275, f['sun']
            print('PASS native cardany first-legal named+slot, no-legal case, actual own plant confirmation',json.dumps(dict(host=result,plants=state,sun=f['sun'],acks=definitive),sort_keys=True),flush=True)
        finally:
            c.close()
            if c.process.poll() is None:c.process.terminate();c.process.wait(15)
if __name__=='__main__':main()
