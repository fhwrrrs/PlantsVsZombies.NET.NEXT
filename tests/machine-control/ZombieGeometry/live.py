"""Actual fresh 1-1, ordinary trusted script, compare observed geometry to native getters."""
import sys,os,subprocess, tempfile, importlib.util,json
from collections import deque
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
sys.path.insert(0,str(ROOT/'tools/machine-control'));from client import Client
s=importlib.util.spec_from_file_location('geom_host',SDK/'host.py');host=importlib.util.module_from_spec(s);sys.modules[s.name]=host;s.loader.exec_module(host)
class TraceClient(Client):
    def __init__(self,*args,**kwargs):self.native={};self.recent=deque(maxlen=25);super().__init__(*args,**kwargs)
    def _read(self):
        try:
            for line in self.process.stdout:
                if line.startswith(self._prefix):self._answers.put(json.loads(line[8:]))
                elif line.startswith(b'ZGEOMQA '):
                    tick,id,*fields=map(int,line.split()[1:]);self.native[(tick,id)]=tuple(fields)
                else:self.recent.append(line.decode('utf-8','replace').strip())
        finally:self._answers.put(None)
def main(game,driver,dotnet):
    game=Path(game).resolve();driver=Path(driver).resolve()
    # The desktop Main changes cwd to AppContext.BaseDirectory: launching a
    # driver from an unrelated bin would look for the wrong resource directory.
    if driver.parent!=game or not (game/'Content/resources.xml').is_file():
        raise ValueError('copy the test DLL beside the isolated legitimate game output (same directory as Content/resources.xml)')
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2').items():os.environ.setdefault(k,v)
    with tempfile.TemporaryDirectory(prefix='avz-geometry-live-') as d:
        d=Path(d);exe=d/'live'
        subprocess.run(['g++','-std=c++20','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'live.cpp'),'-o',str(exe)],check=True)
        c=TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(d/'saves')],cwd=game,version=2)
        trace=[]
        try:
            result=host.run_live(c,str(exe),timeout=165,poll_interval=.03,max_frames=3500,trace=trace.append,zombie_geometry=True)
            assert result['requests']==result['receipts']==1,result
            assert any(e.get('result')=='planted' for e in trace),result
            compared=[]
            keys=('attackAbscissa','attackWidth','bulletAbscissa','hurtWidth','effectiveAttackLeft','effectiveAttackWidth','effectiveHurtLeft','effectiveHurtWidth')
            for e in trace:
                if e['kind']!='frame':continue
                f=e['frame']
                for z in f['zombies']:
                    key=(f['tick'],z['id']);g=z['geometry']
                    if key not in c.native:continue
                    assert g is not None and tuple(g[k] for k in keys)==c.native[key],(key,z,c.native[key]);compared.append((key,tuple(g[k] for k in keys)))
            assert len(compared)>=10,('insufficient matching native same-tick rects',len(compared),len(c.native))
            print('PASS real native 1-1 geometry',result,'same-tick native rectangle comparisons',len(compared),'first/last',compared[0],compared[-1],flush=True)
        except Exception:
            print('PARTIAL',list(c.recent),'native samples',len(c.native),'trace frames',sum(x['kind']=='frame' for x in trace),flush=True);raise
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':main(*sys.argv[1:])
