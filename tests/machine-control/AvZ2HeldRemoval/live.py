"""Native private held current-visible removal; no save/clock changes."""
import importlib.util,json,os,pathlib,subprocess,sys,tempfile
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('held_removal_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared);wait,host,trace=shared.wait,shared.host,shared.trace
def run(game,driver,dotnet,output,scene,mode="ordinary"):
    full=mode=='full';assert mode in ('full','ordinary');fog=scene=='fog';ambiguous=scene=='ambiguous';game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_AVZ_PRIVATE_FIXTURE='1').items():os.environ[k]=v
    os.environ.pop('QA_HELD_REMOVAL_FOG',None)
    os.environ.pop('PVZ_HELD_REMOVAL_AMBIGUOUS_QA',None)
    os.environ.pop('QA_HELD_REMOVAL_FULL_PLANTS',None)
    if full:os.environ['QA_HELD_REMOVAL_FULL_PLANTS']='1'
    if ambiguous:os.environ['PVZ_HELD_REMOVAL_AMBIGUOUS_QA']='1'
    if fog:os.environ['QA_HELD_REMOVAL_FOG']='1'
    with tempfile.TemporaryDirectory(prefix='avz-held-removal-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-DAVZNEXT_MAP_DIRECT_REMOVAL_TO_HELD_SHOVEL','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'native.cpp'),'-o',str(exe)],check=True)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-fog-fixture' if fog else '--isolated-maintenance-fixture'],cwd=game,version=2)
        try:
            ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            deck=[1,16,3,30,14,62,35,36,0]
            assert ready()['slots']==9
            no=c.ask('avz-debug-removal',0,0,1,1,1,-1);assert no=={'ok':False,'error':'held-removal-inactive'},no
            for i,s in enumerate(deck,1):
                ready();r=c.ask('deckpick',s)
                if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
                assert r.get('result')=='card-picked' and r.get('slot')==i,r
            ready();assert c.ask('deckstart').get('result')=='deck-started'
            events=[];checked=False;existing={};fullQueries=[]
            source=c.ask
            def checkedAsk(*parts,**kwargs):
                r=source(*parts,**kwargs)
                if parts[0]=='avz-debug-plantdetails' and r.get('ok'):
                    fullQueries.append((r['epoch'],r['tick'],len(r['plants'])))
                return r
            c.ask=checkedAsk
            def record(e):
                nonlocal checked
                if e['kind']=='frame' and not checked:
                    checked=True;f=e['frame']
                    existing.update({str(p['type']):p['id'] for p in f['plants'] if p['row']==2 and p['col']==4})
                    stale=c.ask('avz-debug-removal',f['epoch'],f['tick']+1,1,1,1,-1)
                    assert stale=={'ok':False,'error':'held-removal-stale'},stale
                if e['kind']=='input-wire':assert not any(x.startswith(('PRIVATEPLANTS ','PPD ')) for x in e['records'])
                if e['kind'] in ('queued','ack','held-removal'):events.append(e);print('HELD EVENT',e,flush=True)
            stats=host.run_live(c,exe,timeout=120,max_frames=50,poll_interval=.001,trace=record,private_avz=True,exact_sync=True,held_removal=True,private_entities=full,original_lawn_coordinates=full,original_plant_lookup=full,original_full_plants=full)
            assert bool(fullQueries)==full
            expected=['ambiguous'] if ambiguous else ['hidden','empty'] if fog else ['dispatched','empty','dispatched','dispatched','prefix-failed']
            assert [e['status'] for e in events if e['kind']=='held-removal']==expected,(events,stats)
            acks=[e for e in events if e['kind']=='ack']
            if fog or ambiguous: assert stats['requests']==stats['receipts']==0
            else:
                assert stats['requests']==stats['receipts']==6 and [e['result'] for e in acks][:5]==['planted','planted','shoveled','shoveled','shoveled'],(acks,stats)
                assert len(set(e['observedTick'] for e in acks[:5]))==1 and acks[5]['result']!='planted'
                targets=[e for e in events if e['kind']=='held-removal' and e['status']=='dispatched']
                assert targets[1]['identity']==existing['0'] and targets[2]['identity']==existing['30'],(targets,existing)
            pathlib.Path(output).write_text(json.dumps(dict(scene=scene,mode=mode,fullQueries=fullQueries,stats=stats,events=events,staleRejected=checked,existingVisibleIds=existing),indent=2));print('HELD REMOVAL NATIVE PASS',scene,stats,flush=True)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
