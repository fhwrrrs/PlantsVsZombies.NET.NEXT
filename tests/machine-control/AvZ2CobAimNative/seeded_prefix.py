"""Independent same-binary/no-action diagnosis for pre-first-shot RNG mismatch."""
import argparse,csv,hashlib,json,os,subprocess
from pathlib import Path
from native import setup_pool,trace,host
HERE=Path(__file__).resolve().parent;SDK=HERE.parents[2]/'tools/avz-next/v2rt'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(game,driver,dotnet,checkpoint,h,out,seed,draw_mod):
    game=game.resolve(strict=True);driver=driver.resolve(strict=True);checkpoint=checkpoint.resolve(strict=True)
    if sha(checkpoint)!=h:raise ValueError('verified QA initial checkpoint required')
    out.mkdir()
    src=out/'no-commands.cpp';exe=out/'no-commands'
    src.write_text('#include <avz.h>\nvoid AScript(){AConnect([]{return AGetMainObject()->GameClock()>=620;},[]{AvZNext::RequestStop();});}\n')
    subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(src),'-o',str(exe)],check=True)
    reports=[]
    for n in range(2):
        d=out/f'run-{n}';d.mkdir()
        for k in tuple(os.environ):
            if k.startswith('PVZ_'):del os.environ[k]
        os.environ.update(SDL_VIDEODRIVER='offscreen', SDL_AUDIODRIVER='dummy', ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_QA_TICKS='650',PVZ_QA_DRAW_MOD=str(draw_mod),PVZ_QA_SEED=str(seed),PVZ_QA_COMMON_INITIAL=str(checkpoint),PVZ_QA_COMMON_SHA=h)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(d/'fresh'),'--isolated-pool-fixture'],cwd=game,version=2)
        try:
            setup_pool(c,prestart=lambda c:c.ask('sync','arm'));rows=[]
            stats=host.run_live(c,exe,timeout=180,max_frames=650,poll_interval=.001,trace=lambda x:rows.append(x) if x['kind'] in ('queued','ack') else None,exact_sync=True,cobs=True,cob_cooldown=True,cob_impacts=True)
            assert stats['requests']==stats['receipts']==len(rows)==0,stats
            c.process.wait(30);assert c.process.returncode==0
            with (d/'native-state.tsv').open() as f:reports.append((stats,{int(x['tick']):x for x in csv.DictReader(f,delimiter='\t')}))
        finally:
            c.close()
            if c.process.poll() is None:c.process.terminate();c.process.wait(15)
    a,b=reports[0][1],reports[1][1];ticks=sorted(set(a)&set(b)&set(range(1,621)))
    assert len(ticks)==620
    result=dict(game=sha(game/'Lawn.dll'),driver=sha(driver),worker=sha(exe),seed=seed,draw_mod=draw_mod,initial=h,stats=[x[0] for x in reports],comparison={})
    for k in ('rng_journal','semantic','board_save_sha'):
        differing=[t for t in ticks if a[t][k]!=b[t][k]]
        result['comparison'][k]={'equal':len(ticks)-len(differing),'total':len(ticks),'first_different':differing[0] if differing else None,'first_values':[a[differing[0]][k],b[differing[0]][k]] if differing else None}
    (out/'result.json').write_text(json.dumps(result,indent=2));print('PREFIX NO-ACTION COMPARISON',result,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('game',type=Path);p.add_argument('driver',type=Path);p.add_argument('dotnet');p.add_argument('checkpoint',type=Path);p.add_argument('checkpoint_sha');p.add_argument('out',type=Path);p.add_argument('--seed',type=int,required=True);p.add_argument('--draw-mod',type=int,choices=(0,1),default=1)
    a=p.parse_args();run(a.game,a.driver,a.dotnet,a.checkpoint,a.checkpoint_sha,a.out,a.seed,a.draw_mod)
