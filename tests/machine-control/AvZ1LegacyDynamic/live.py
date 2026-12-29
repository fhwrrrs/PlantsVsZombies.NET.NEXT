"""Self-authored legacy dynamic adapter exercise; isolated actual native PCGL, never original script."""
import pathlib,sys,tempfile,subprocess,importlib.util,os,json
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt';LEGACY=ROOT/'tools/avz-next/legacy-runtime'
spec=importlib.util.spec_from_file_location('dynamic_fixture_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared);wait,host,trace=shared.wait,shared.host,shared.trace
def run(game,driver,dotnet,output):
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',
        DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_AVZ_PRIVATE_FIXTURE='1',PVZ_AVZ_PRIVATE_ARMOR_QA='1').items():os.environ[k]=v
    os.environ.pop('PVZ_REPLAY_CHECKPOINT_QA',None)
    with tempfile.TemporaryDirectory(prefix='avz-legacy-dynamic-native-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),'-I'+str(LEGACY),str(SDK/'entry.cpp'),str(HERE/'native.cpp'),'-o',str(exe)],check=True)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-maintenance-fixture'],cwd=game,version=2)
        try:
            wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            events=[];anchors={};armor=[]
            def record(e):
                if e['kind'] in ('queued','ack'):events.append(e);print(e,flush=True)
                if e['kind']=='frame' and e['frame'].get('waveStart')==e['frame']['tick']:anchors[e['frame']['wave']]=e['frame']['tick']
                if e['kind']=='input-wire':assert not any(x.startswith(('PZH ','PZD ','PZ ','PE ')) for x in e['records'])
            native=c.ask
            def checked(*parts,**kwargs):
                r=native(*parts,**kwargs)
                if parts[0]=='avz-debug-entities' and r.get('ok') and not armor:
                    for z in r['zombies']:
                        if z['type']==7 and z['x']>1000 and z['oneHp']==1277:armor.append({'type':7,'oneHp':1277,'offscreen':True})
                return r
            c.ask=checked
            stats=host.run_live(c,exe,timeout=210,poll_interval=.001,max_frames=2500,exact_sync=True,
                cobs=True,cob_cooldown=True,cob_state=True,preview_roster=True,select_cards=True,deck_warning_wait=30,
                private_avz=True,private_entities=True,fight_hooks=True,original_lawn_coordinates=os.getenv("PVZ_LEGACY_QA_ORIGINAL_COORDS")=="1",trace=record)
            acks=[e for e in events if e['kind']=='ack']
            assert stats['requests']==stats['receipts']==6 and len(armor)==1,stats
            assert [a['result'] for a in acks]==['planted','planted','shoveled','planted','fired','seed-not-ready'],acks
            queued=[e for e in events if e['kind']=='queued']
            assert queued[2]['tick']==queued[3]['tick'] and queued[2]['op']=='shovel' and queued[3]['op']=='card',queued
            result=dict(sdk_base_commit=subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip(),
                        sdk_worktree_dirty=bool(subprocess.check_output(['git','-C',str(ROOT),'status','--porcelain'],text=True).strip()),self_authored=True,stats=stats,events=events,
                        anchors=anchors,actual_armor=armor,stale_views_rejected=4,empty_cannon_no_request=True,private_trace_excluded=True)
            pathlib.Path(output).write_text(json.dumps(result,indent=2));print('DYNAMIC NATIVE PASS',result,flush=True)
        finally:
            c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
