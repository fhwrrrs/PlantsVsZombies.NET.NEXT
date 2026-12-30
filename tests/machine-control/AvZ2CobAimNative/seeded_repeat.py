"""Repeat a previously built, first-party QA worker byte-for-byte, in a new save."""
import argparse,csv,hashlib,json,os
from pathlib import Path
from native import setup_pool,trace,host
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):
    with p.open() as f:return {int(x['tick']):x for x in csv.DictReader(f,delimiter='\t')}
def run(game,driver,dotnet,checkpoint,h,worker,worker_h,old_state,out,seed):
    game=game.resolve(strict=True);driver=driver.resolve(strict=True);checkpoint=checkpoint.resolve(strict=True);worker=worker.resolve(strict=True)
    if sha(checkpoint)!=h or sha(worker)!=worker_h:raise ValueError('verified first-party QA artifacts required')
    out.mkdir()
    for k in tuple(os.environ):
        if k.startswith('PVZ_'):del os.environ[k]
    os.environ.update(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_QA_TICKS='2200',PVZ_QA_DRAW_MOD='1',PVZ_QA_SEED=str(seed),PVZ_QA_COMMON_INITIAL=str(checkpoint),PVZ_QA_COMMON_SHA=h)
    c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(out/'fresh'),'--isolated-pool-fixture'],cwd=game,version=2)
    rec=[]
    try:
        setup_pool(c,prestart=lambda c:c.ask('sync','arm'))
        def record(q):
            if q['kind'] in ('queued','ack','cob-impacts'):rec.append(q);print(q,flush=True)
        stats=host.run_live(c,worker,timeout=250,max_frames=2500,poll_interval=.001,trace=record,exact_sync=True,cobs=True,cob_cooldown=True,cob_impacts=True)
        assert stats['requests']==stats['receipts']==2
        assert all(x['result']=='fired' for x in rec if x['kind']=='ack')
        c.process.wait(30);assert c.process.returncode==0
    finally:
        c.close()
        if c.process.poll() is None:c.process.terminate();c.process.wait(15)
    a,b=rows(old_state),rows(out/'native-state.tsv')
    t=sorted(set(a)&set(b));assert len(t)==2200
    result=dict(game=sha(game/'Lawn.dll'),driver=sha(driver),same_first_party_worker=worker_h,checkpoint=h,seed=seed,stats=stats,records=rec,comparison={})
    for k in ('board_save_sha','rng_journal','semantic'):
        differing=[tick for tick in t if a[tick][k]!=b[tick][k]]
        result['comparison'][k]=dict(equal=len(t)-len(differing),total=len(t),first_diff=differing[0] if differing else None)
    (out/'result.json').write_text(json.dumps(result,indent=2));print('SAME-BINARY REPEAT',result['comparison'],flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('game',type=Path);p.add_argument('driver',type=Path);p.add_argument('dotnet');p.add_argument('checkpoint',type=Path);p.add_argument('checkpoint_sha');p.add_argument('worker',type=Path);p.add_argument('worker_sha');p.add_argument('old_state',type=Path);p.add_argument('out',type=Path);p.add_argument('--seed',type=int,required=True)
    a=p.parse_args();run(a.game,a.driver,a.dotnet,a.checkpoint,a.checkpoint_sha,a.worker,a.worker_sha,a.old_state,a.out,a.seed)
