"""Actual native isolated Zamboni conditional trajectory and unsupported flat-tire state."""
import importlib.util,json,os,pathlib,subprocess,sys,tempfile
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('private_maid_fixture_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
wait,host,trace=shared.wait,shared.host,shared.trace
def run(game,driver,dotnet,output):
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_AVZ_PRIVATE_FIXTURE='1',PVZ_AVZ_PRIVATE_ZAMBONI_QA='1').items():os.environ[k]=v
    os.environ.pop("PVZ_AVZ_PRIVATE_MAID_FIXTURE",None)
    os.environ.pop("PVZ_REPLAY_CHECKPOINT_QA",None)
    with tempfile.TemporaryDirectory(prefix='avz60-private-zamboni-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'native.cpp'),'-o',str(exe)],check=True)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-fog-fixture'],cwd=game,version=2)
        try:
            assert c.ask('avz-debug-entity-info')==dict(ok=True,profile='private-avz-entities-v1',readOnly=True)
            ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            deck=[1,16,3,30,14,62,35,36,0]
            assert ready()['slots']==9
            for i,s in enumerate(deck,1):
                ready();r=c.ask('deckpick',s)
                if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
                assert r.get('result')=='card-picked' and r.get('slot')==i,r
            ready();assert c.ask('deckstart').get('result')=='deck-started'
            events=[];flat=[]
            def record(e):
                if e['kind'].startswith('private-motion'):events.append(e)
                if e['kind']=='frame' and not flat:
                    while not c.traces.empty():
                        line=c.traces.get_nowait()
                        if line.startswith('POOLQA zamboni-flat-id '):
                            identity=int(line.split()[-1]);f=e['frame'];r=c.ask('avz-debug-estimate',f['epoch'],f['tick'],identity,820)
                            assert r.get('error')=='private-motion-id-unavailable',r
                            flat.append(dict(identity=identity,native=r))

            stats=host.run_live(c,exe,timeout=180,poll_interval=.001,max_frames=1200,exact_sync=True,private_avz=True,private_entities=True,trace=record)
            assert len(flat)==1
            pathlib.Path(output).write_text(json.dumps(dict(events=events,stats=stats,flatTireRejected=flat),indent=2))
            print(stats)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
