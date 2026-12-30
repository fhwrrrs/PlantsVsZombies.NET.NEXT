"""QA-only repeated seed and initial checkpoint: no player storage, no source execution."""
import argparse,csv,hashlib,json,os,subprocess
from pathlib import Path
from native import setup_pool,trace,host
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(game,driver,dotnet,checkpoint,checkpoint_sha,out,seed,legacy_sdk):
    game=game.resolve(strict=True);driver=driver.resolve(strict=True);checkpoint=checkpoint.resolve(strict=True)
    if sha(checkpoint)!=checkpoint_sha:raise ValueError("explicit verified first-party checkpoint required")
    out.mkdir()
    SDK=ROOT/'tools/avz-next/v2rt'
    result={'game':sha(game/'Lawn.dll'),'driver':sha(driver),'seed':seed,'checkpoint_sha':checkpoint_sha,'cases':{}}
    for label,sdk in [('baseline',legacy_sdk.resolve(strict=True)),('candidate',SDK)]:
        target=out/label;target.mkdir();exe=target/'worker'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(HERE/'native.cpp'),'-o',str(exe)],check=True)
        for k in list(os.environ):
            if k.startswith('PVZ_'):del os.environ[k]
        os.environ.update(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_QA_TICKS='2200',PVZ_QA_DRAW_MOD='1',PVZ_QA_SEED=str(seed),PVZ_QA_COMMON_INITIAL=str(checkpoint),PVZ_QA_COMMON_SHA=checkpoint_sha)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(target/'fresh'),'--isolated-pool-fixture'],cwd=game,version=2)
        try:
            setup_pool(c,prestart=lambda c: c.ask('sync','arm'))
            records=[]
            def record(x):
                if x['kind'] in ('queued','ack','cob-impacts'):records.append(x);print(label,x,flush=True)
            stats=host.run_live(c,exe,timeout=250,max_frames=2500,poll_interval=.001,trace=record,exact_sync=True,cobs=True,cob_cooldown=True,cob_impacts=True)
            a=[r for r in records if r['kind']=='ack'];imp=[e for r in records if r['kind']=='cob-impacts' for e in r['impacts']]
            assert len(a)==len(imp)==2 and all(r['result']=='fired' for r in a)
            assert (imp[0]['x']==imp[1]['x'])==(label=='candidate')
            c.process.wait(30);assert c.process.returncode==0
            result['cases'][label]=dict(stats=stats,records=records,worker_sha=sha(exe),cob_header_sha=sha(sdk/'include/avz_cob_ordinary.h'))
        finally:
            c.close()
            if c.process.poll() is None:c.process.terminate();c.process.wait(15)
    assert sha(checkpoint)==checkpoint_sha
    def series(case):
        with (out/case/'native-state.tsv').open() as f:return {int(row['tick']):row for row in csv.DictReader(f,delimiter='\t')}
    a,b=series('baseline'),series('candidate'); common=sorted(set(a)&set(b))
    assert 1 in common
    relevant=['board_save_sha','rng_journal','semantic']
    result['state_comparison']={k:{'equal':sum(a[t][k]==b[t][k] for t in common),'common':len(common),'first_different':next((t for t in common if a[t][k]!=b[t][k]),None)} for k in relevant}
    result['state_comparison']['pre_dispatch']={k:{'equal':sum(a[t][k]==b[t][k] for t in common if t<=626),'count':sum(t<=626 for t in common)} for k in relevant}
    # Diagnostic comparison, never assume matching seed means exact trajectory.
    (out/'result.json').write_text(json.dumps(result,indent=2));print('SEEDED QA',result['state_comparison'],flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('game','driver'):p.add_argument(n,type=Path)
    p.add_argument('dotnet');p.add_argument('checkpoint',type=Path);p.add_argument('checkpoint_sha');p.add_argument('out',type=Path);p.add_argument('--seed',type=int,required=True);p.add_argument('--legacy-sdk',type=Path,required=True)
    a=p.parse_args();run(a.game,a.driver,a.dotnet,a.checkpoint,a.checkpoint_sha,a.out,a.seed,a.legacy_sdk)
