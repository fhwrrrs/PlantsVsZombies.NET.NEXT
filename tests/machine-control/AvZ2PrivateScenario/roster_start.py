"""Exercise actual private C++ worker startup and independent native fogless route."""
import pathlib,sys,tempfile,subprocess,importlib.util,os,json
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('scenario_fixture_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
wait,host,trace=shared.wait,shared.host,shared.trace

def run(game,driver,dotnet,output):
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_AVZ_PRIVATE_FIXTURE='1',PVZ_AVZ_PRIVATE_ROSTER_QA='1').items():os.environ[k]=v
    with tempfile.TemporaryDirectory(prefix='avz49-startup-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'roster_start.cpp'),'-o',str(exe)],check=True)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-fog-fixture'],cwd=game,version=2)
        try:
            wait(lambda:c.ask('roundstate'),lambda r:r.get('round')==1000 and r.get('phase')=='chooser')
            wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            events=[];seen=0
            def record(r):
                nonlocal seen
                if r['kind'] in ('private-scenario-mods','private-custom-roster'):events.append(r)
                if r['kind']=='frame' and r['frame'].get('zombies'):seen+=1
            stats=host.run_live(c,exe,timeout=160,poll_interval=.001,max_frames=800,exact_sync=True,private_avz=True,private_scenario=7,private_entities=True,private_roster={'round':1000,'types':[0,3,8,14,16,18,20,21,22,23,32]},preview_roster=True,select_cards=True,zombie_state=True,entity_health=True,deck_warning_wait=30,trace=record)
            assert len(events)==2 and events[0]['configured'] and events[1]['mask']==7 and stats['frames']>=600,(events,stats,seen)
            assert not c.ask('avz-debug-frame','frame').get('ok')
            pathlib.Path(output).write_text(json.dumps(dict(events=events,stats=stats,seen=seen),indent=2))
            print('SCOPEDQA STARTUP PASS',stats,seen,flush=True)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
