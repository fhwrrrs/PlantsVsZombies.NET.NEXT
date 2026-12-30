"""Five-row roof native caught-invalid DSL regression; first-party QA only."""
import argparse,hashlib,importlib.util,json,os,subprocess,tempfile
from pathlib import Path
D=Path(__file__).resolve().parent;ROOT=D.parents[2]
spec=importlib.util.spec_from_file_location('roof_smoke_setup',ROOT/'tests/machine-control/AvZ2RoofRepair/live.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def run(game,driver,dotnet,out,sdk,baseline):
    game=game.resolve(strict=True);driver=driver.resolve(strict=True);sdk=sdk.resolve(strict=True)
    if out.exists():raise ValueError('new evidence required')
    for k in list(os.environ):
        if k.startswith('PVZ_'):del os.environ[k]
    os.environ.update(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2')
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    with tempfile.TemporaryDirectory(prefix='cob-dsl-roof-') as t:
        d=Path(t);exe=d/'worker'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror',f'-DQA_BASELINE={int(baseline)}','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(D/'native.cpp'),'-o',str(exe)],check=True)
        c=m.cobs.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(d/'fresh'),'--isolated-roof-fixture'],cwd=game,version=2)
        try:
            m.setup(c)
            rows=[]
            def record(x):
                if x['kind'] in ('ack','queued','cob-impacts'):rows.append(x);print(x,flush=True)
            stats=m.host.run_live(c,exe,timeout=150,poll_interval=.002,max_frames=1800,trace=record,cobs=True,cob_cooldown=True,exact_sync=True,cob_impacts=True)
            q=[r for r in rows if r['kind']=='queued'];a=[r for r in rows if r['kind']=='ack'];e=[i for r in rows if r['kind']=='cob-impacts' for i in r['impacts']]
            assert len(q)==len(a)==len(e)==1 and a[0]['result']=='fired'
            row=1 if baseline else 4
            assert q[0]['args'][3]==row and e[0]['row']==row
            report=dict(game=sha(game/'Lawn.dll'),driver=sha(driver),host=sha(ROOT/'tools/avz-next/v2rt/host.py'),dsl_header=sha(sdk/'include/dsl/shorthand.h'),worker=sha(exe),baseline=baseline,stats=stats,records=rows,pass_=True)
            with out.open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
            print('NATIVE DSL boundary PASS',stats,flush=True)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('game',type=Path);p.add_argument('driver',type=Path);p.add_argument('dotnet');p.add_argument('out',type=Path);p.add_argument('--sdk',type=Path,default=ROOT/'tools/avz-next/v2rt');p.add_argument('--baseline',action='store_true')
    a=p.parse_args();run(a.game,a.driver,a.dotnet,a.out,a.sdk,a.baseline)
