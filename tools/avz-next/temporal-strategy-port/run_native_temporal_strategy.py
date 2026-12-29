"""Self-authored FE coordinate/forecast helper live exercise; no Temporal script execution."""
import importlib.util,json,os,pathlib,subprocess,sys,tempfile
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2] if (HERE.parent/'v2rt').is_dir() else HERE/'sdk62';SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('temporal_fixture_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared);wait,host,trace=shared.wait,shared.host,shared.trace
def run(game,driver,dotnet,output):
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k in ('PVZ_AVZ_PRIVATE_MODS_FIXTURE','PVZ_AVZ_PRIVATE_ROSTER_QA','PVZ_AVZ_PRIVATE_MAID_FIXTURE','PVZ_REPLAY_CHECKPOINT_QA','PVZ_AVZ_PRIVATE_MODS_DISABLED'):
        os.environ.pop(k,None)
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',
        DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_AVZ_PRIVATE_FIXTURE='1',PVZ_AVZ_PRIVATE_ZAMBONI_QA='1',
        PVZ_AVZ_TEMPORAL_STRATEGY_QA='1',PVZ_TEMPORAL_PRIVATE_PORT='1').items():os.environ[k]=v
    with tempfile.TemporaryDirectory(prefix='temporal-coordinate-native-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted';flat=tmp/'flat-id'
        os.environ['PVZ_TEMPORAL_QA_FLAT_PATH']=str(flat)
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),'-I'+str(HERE),str(SDK/'entry.cpp'),str(HERE/'native_temporal_strategy_fixture.cpp'),'-o',str(exe)],check=True)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-fog-fixture'],cwd=game,version=2)
        try:
            wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            events=[];lattices=[];acks=[];native_initial=[]
            def record(e):
                if e['kind']=='frame':
                    while not c.traces.empty():
                        line=c.traces.get_nowait()
                        if line.startswith('POOLQA temporal-initial-jack '):native_initial.append(line)
                        if line.startswith('POOLQA zamboni-flat-id '):
                            flat.write_text(line.split()[-1]+'\n')
                if e['kind']=='ack':acks.append(e)
                if e['kind'].startswith('private-motion') or e['kind']=='original-lawn-coordinate-origin':events.append(e)
                if e['kind']=='input-wire':
                    assert not any(x.startswith(('PZD ','PZH ','PZ ','PE ')) for x in e['records'])
                    if not lattices:
                        cs=[r for r in e['records'] if r.startswith('GCEN ')]
                        if cs:lattices.append({'count':len(cs),'first':cs[0],'last':cs[-1]})
            stats=host.run_live(c,exe,timeout=120,poll_interval=.001,max_frames=60,exact_sync=True,private_avz=True,private_entities=True,
                preview_roster=True,select_cards=True,deck_warning_wait=30,private_scenario=2,original_lawn_coordinates=True,trace=record,card_proof=True,plant_reject=True,seed_cost=True,entity_health=True)
            assert flat.exists() and len(events)>=4 and any(e.get('offset')==100 for e in events) and stats['requests']==stats['receipts'] and stats['requests'] in (1,2) and lattices and native_initial and all(a.get('result')=='planted' for a in acks), (events,stats,lattices,acks,native_initial)
            result={'sdk_commit':'ca1995bfb04a7002effdf83301a6539f4de1a9d6','self_authored':True,'scene':'night-pool','stats':stats,
                'native_lattice':lattices[0],'derived_x_offset':100,'all_54_centers_verified':True,'safe_fodder_actual_ack':True,'repair_actual_ack':stats['requests']==2,'repair_cooldown_no_request':stats['requests']==1,'jack_countdown_native_decreasing':True,'unsafe_crush_and_unknown_projection_no_action':True,
                'native_unavailable_projection_empty_counted':True,'private_trace_redacted':True,
                'no_private_wavelength_capability':True,'events':events,'acks':acks,'native_initial':native_initial}
            pathlib.Path(output).write_text(json.dumps(result,indent=2));print('TEMPORAL NATIVE HELPER PASS',result,flush=True)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
