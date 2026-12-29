"""Actual native private offscreen armor values and old ordinary frame absence."""
import importlib.util,json,os,pathlib,subprocess,sys,tempfile
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('private_armor_fixture_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared);wait,host,trace=shared.wait,shared.host,shared.trace
def run(game,driver,dotnet,output):
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_AVZ_PRIVATE_FIXTURE='1',PVZ_AVZ_PRIVATE_ARMOR_QA='1').items():os.environ[k]=v
    with tempfile.TemporaryDirectory(prefix='avz58-native-armor-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'native.cpp'),'-o',str(exe)],check=True)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-maintenance-fixture'],cwd=game,version=2)
        try:
            ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            deck=[1,16,3,30,14,62,35,36,0]
            assert ready()['slots']==9
            for i,s in enumerate(deck,1):
                ready();r=c.ask('deckpick',s)
                if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
                assert r.get('result')=='card-picked' and r.get('slot')==i,r
            ready();assert c.ask('deckstart').get('result')=='deck-started'
            native=c.ask;observed=[];frames=[]
            def checked(*parts,**kwargs):
                r=native(*parts,**kwargs)
                if parts[0]=='avz-debug-entities' and r.get('ok') and r['zombies']:
                    observed.append([(x['type'],x['id'],x['oneHp'],x['twoHp']) for x in r['zombies']])
                return r
            c.ask=checked
            def record(e):
                if e['kind']=='frame':frames.append(len(e['frame']['zombies']))
                if e['kind']=='input-wire':assert not any(x.startswith(('PZ ','PZH ','PZD ','PE ')) for x in e['records'])
            stats=host.run_live(c,exe,timeout=100,poll_interval=.001,max_frames=30,exact_sync=True,private_avz=True,private_entities=True,trace=record)
            assert observed and max(frames)==0, (stats,frames,observed)
            proof=dict(stats=stats,armor=observed[-1],ordinaryVisibleCounts=frames);pathlib.Path(output).write_text(json.dumps(proof,indent=2));print('ARMORQA PASS',proof,flush=True)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
