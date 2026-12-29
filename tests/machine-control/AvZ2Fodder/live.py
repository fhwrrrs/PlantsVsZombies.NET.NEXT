"""Exercise actual private C++ worker startup and independent native fogless route."""
import pathlib,sys,tempfile,subprocess,importlib.util,os,json
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('scenario_fixture_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
wait,host,trace=shared.wait,shared.host,shared.trace

def run(game,driver,dotnet,output):
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_AVZ_PRIVATE_FIXTURE='1',PVZ_AVZ_PRIVATE_MODS_FIXTURE='1',PVZ_DSL_ASH_QA='1').items():os.environ[k]=v
    with tempfile.TemporaryDirectory(prefix='avz49-startup-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'native.cpp'),'-o',str(exe)],check=True)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-fog-fixture'],cwd=game,version=2)
        try:
            wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            events=[];seen=0;acks=[];ops=[]
            def record(r):
                nonlocal seen
                if r['kind']=='private-scenario-mods':events.append(r)
                if r['kind']=='ack':acks.append(r);print('FODDER_ACK',r,flush=True)
                if r['kind']=='queued':ops.append(r)
                if r['kind']=='frame' and r['frame'].get('zombies'):seen+=1
            stats=host.run_live(c,exe,timeout=160,poll_interval=.001,max_frames=100,exact_sync=True,private_avz=True,private_scenario=2,private_entities=True,card_proof=True,seed_cost=True,seed_base=True,preview_roster=True,select_cards=True,zombie_state=True,entity_health=True,deck_warning_wait=30,trace=record)
            assert events and events[0]['mask']==2 and stats['frames']>=36,(events,stats,seen)
            assert sum(r.get('result')=='planted' for r in acks)==5 and sum(r.get('result')=='shoveled' for r in acks)==4,acks
            assert not c.ask('avz-debug-frame','frame').get('ok')
            pathlib.Path(output).write_text(json.dumps(dict(events=events,stats=stats,seen=seen,acks=acks,ops=ops),indent=2))
            print('FODDERQA PASS',stats,seen,flush=True)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
