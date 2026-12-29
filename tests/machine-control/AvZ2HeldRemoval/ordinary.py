"""Explicit source spelling adapter: real list and preference fallback via legal shovel."""
import importlib.util,json,os,pathlib,subprocess,sys,tempfile
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('priority_shovel_fixture_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
wait,host,trace=shared.wait,shared.host,shared.trace
def run(game,driver,dotnet,output):
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_LAYER_SHOVEL_QA='1').items():os.environ[k]=v
    for k in ('PVZ_AVZ_PRIVATE_FIXTURE','PVZ_REPLAY_CHECKPOINT_QA'):os.environ.pop(k,None)
    with tempfile.TemporaryDirectory(prefix='avz53-removal-spelling-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-DAVZNEXT_MAP_DIRECT_REMOVAL_TO_SHOVEL','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE.parent/'AvZ2RemovalSpelling/native.cpp'),'-o',str(exe)],check=True)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-maintenance-fixture'],cwd=game,version=2)
        try:
            ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            deck=[1,16,3,30,14,62,35,36,0]
            assert ready()['slots']==9
            no=c.ask('avz-debug-removal-info');assert not no.get('ok'),no
            for i,s in enumerate(deck,1):
                ready();r=c.ask('deckpick',s)
                if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
                assert r.get('result')=='card-picked' and r.get('slot')==i,r
            ready();assert c.ask('deckstart').get('result')=='deck-started'
            events=[]
            def record(e):
                if e['kind'] in ('ack','queued'):
                    events.append(e);print(e,flush=True)
            stats=host.run_live(c,exe,timeout=95,poll_interval=.001,max_frames=40,exact_sync=True,trace=record)
            assert stats['frames']==3 and stats['requests']==stats['receipts']==6,stats
            acks=[e for e in events if e['kind']=='ack']
            assert [e['result'] for e in acks]==['shoveled']*5+['wrong-target-plant'],acks
            assert [e['observedTick'] for e in acks]==[1]*3+[2]*3
            proof=dict(stats=stats,events=events,ordinaryProfile=True,privateHeldRemovalUnavailable=no)
            pathlib.Path(output).write_text(json.dumps(proof,indent=2))
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
