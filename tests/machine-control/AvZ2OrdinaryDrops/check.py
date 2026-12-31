"""Resource-backed desktop GL, C++ worker -> ordinary host -> native board. Test fixture installs real drops."""
import json,os,pathlib,subprocess,sys,tempfile
from importlib.util import spec_from_file_location,module_from_spec
D=pathlib.Path(__file__).resolve().parent;root=D.parents[2];sdk=root/'tools/avz-next/v2rt'
sys.path.insert(0,str(root/'tools/machine-control'));from client import Client
spec=spec_from_file_location('host',sdk/'host.py');h=module_from_spec(spec);spec.loader.exec_module(h)
game,driver,net=map(lambda x:pathlib.Path(x).resolve(),sys.argv[1:4])
for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',LP_NUM_THREADS='2',DOTNET_PROCESSOR_COUNT='2').items():os.environ.setdefault(k,v)
with tempfile.TemporaryDirectory() as temp:
 t=pathlib.Path(temp);exe=t/'worker';save=t/'saves'
 subprocess.run(['g++','-std=c++20','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(D/'worker.cpp'),'-o',exe],check=True)
 c=Client([str(net),'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(save)],cwd=game,version=2)
 try:
    last=None
    def trace(event):
        global last
        if event['kind']=='frame':
            f=event['frame'];table=f.get('ordinaryDrops') or {};v=[(i['id'],i['type']) for i in table.get('rows',[])]
            if v!=last:
                print('OBSERVED',f['tick'],v,flush=True);last=v
    result=h.run_live(c,str(exe),timeout=75,visible_items=True,trace=trace,poll_interval=.015,max_frames=1600)
    status=c.ask('autocollect','status');rs=status['receipts'];won=[r for r in rs if r['result']=='collected']
    assert {r['type'] for r in won}=={1,2,3,4,5,6,17,23} and len(won)==len({r['id'] for r in won})==8,rs
    assert all(r['tick']%5==0 for r in won) and won[0]['type'] in [4,5,6] and (save/'fixture-proof').exists(),rs
    print('PASS real visible filter/worker/native-click',result,[(r['type'],r['tick']) for r in won],flush=True)
 except Exception:
    print("PARTIAL",c.ask('autocollect','status'),flush=True);raise
 finally:c.close();c.process.terminate();c.process.wait(10)
