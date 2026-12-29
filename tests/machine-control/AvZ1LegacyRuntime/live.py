"""Self-authored old-style static registration through actual native pool game."""
import pathlib,sys,tempfile,subprocess,importlib.util,os,json
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt';LEGACY=ROOT/'tools/avz-next/legacy-runtime'
spec=importlib.util.spec_from_file_location('legacy_fixture_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py');shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared);wait,host,trace=shared.wait,shared.host,shared.trace
def run(game,driver,dotnet,output):
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2').items():os.environ[k]=v
    for k in ('PVZ_AVZ_PRIVATE_FIXTURE','PVZ_REPLAY_CHECKPOINT_QA'):os.environ.pop(k,None)
    with tempfile.TemporaryDirectory(prefix='avz58-legacy-live-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),'-I'+str(LEGACY),str(SDK/'entry.cpp'),str(HERE/'native.cpp'),'-o',str(exe)],check=True)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-maintenance-fixture'],cwd=game,version=2)
        try:
            wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            events=[];anchors={}
            def record(e):
                if e['kind'] in ('queued','ack'):events.append(e);print(e,flush=True)
                if e['kind']=='frame' and e['frame'].get('waveStart')==e['frame']['tick']:anchors[e['frame']['wave']]=e['frame']['tick']
            stats=host.run_live(c,exe,timeout=170,poll_interval=.001,max_frames=2500,exact_sync=True,cobs=True,cob_cooldown=True,preview_roster=True,select_cards=True,deck_warning_wait=30,trace=record)
            assert stats['requests']==stats['receipts']==6,stats
            acks=[e for e in events if e['kind']=='ack'];assert [a['result'] for a in acks]==['planted','planted','shoveled','fired','seed-not-ready','planted'],acks
            proof=dict(stats=stats,events=events,anchors=anchors);pathlib.Path(output).write_text(json.dumps(proof,indent=2));print('LEGACYQA native pass',proof,flush=True)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
