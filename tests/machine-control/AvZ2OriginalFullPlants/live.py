"""Before SDK integration, prove native endpoint against private base and ordinary frame."""
import importlib.util,json,os,pathlib,subprocess,sys,tempfile,time
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('full_plant_probe_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared);wait,host,trace=shared.wait,shared.host,shared.trace
def run(game,driver,dotnet,output,scene,mode):
    assert scene in ('fog','day');fog=scene=='fog';full=mode in ('full','full-held');held=mode=='full-held';assert mode in ('full','ordinary','full-held');assert not held or fog;game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k in list(os.environ):
        if k.startswith(('PVZ_AVZ_PRIVATE_','PVZ_AVZ2_')) or k in ('PVZ_COBSTATE_FOG_QA','PVZ_DSL_ASH_STORED_QA','QA_FULL_PLANT_FOG','QA_FULL_PLANTS','QA_FULL_PLANT_HELD','PVZ_AVZ_ORIGINAL_FULL_PLANTS_QA'):os.environ.pop(k,None)
    os.environ.update(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_AVZ_PRIVATE_FIXTURE='1',PVZ_AVZ_ORIGINAL_FULL_PLANTS_QA='1')
    if held:os.environ['QA_FULL_PLANT_HELD']='1'
    if full:os.environ['QA_FULL_PLANTS']='1'
    if fog:os.environ.update(QA_FULL_PLANT_FOG='1',PVZ_COBSTATE_FOG_QA='1')
    else:os.environ['PVZ_DSL_ASH_STORED_QA']='1'
    with tempfile.TemporaryDirectory(prefix='avz-full-plant-native-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted';subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'live.cpp'),'-o',str(exe)],check=True)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-fog-fixture' if fog else '--isolated-maintenance-fixture'],cwd=game,version=2)
        try:
            wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            assert c.ask('avz-debug-plantdetails-info')=={'ok':True,'profile':'private-avz-plant-details-v1','readOnly':True}
            assert c.ask('avz-debug-plantdetails',1,1).get('error')=='private-plantdetails-requires-held-survival'
            source=c.ask;public={};private={};base={};native={};rejected=[];lift=[];heldEvents=[]
            def checked(*parts,**kwargs):
                r=source(*parts,**kwargs)
                if parts[0]=='avz-debug-entities' and r.get('ok'):
                    tick=r['tick'];base[tick]=r['plants']
                if parts[0]=='avz-debug-plantdetails' and r.get('ok'):
                    tick=r['tick'];private[tick]=r
                    rejected.append(source('avz-debug-plantdetails',r['epoch'],tick+1))
                if parts[0]=='avz-debug-plantdetails':assert full
                return r
            c.ask=checked
            def record(e):
                if e['kind']=='frame':public[e['frame']['tick']]=e['frame']
                if e['kind']=='held-removal':heldEvents.append(e)
                if e['kind']=='input-wire':
                    assert not any(x.startswith(('PRIVATEPLANTS ','PPD ')) for x in e['records'])
            stats=host.run_live(c,exe,timeout=220,poll_interval=.001,max_frames=100,exact_sync=True,private_avz=True,private_entities=True,original_lawn_coordinates=True,original_plant_lookup=True,original_full_plants=full,held_removal=held,preview_roster=True,select_cards=True,deck_warning_wait=30,cobs=True,cob_state=True,cob_cooldown=True,cob_countdown=True,entity_health=True,plant_geometry=True,plant_position=True,trace=record)
            time.sleep(.1)
            while not c.traces.empty():
                msg=c.traces.get_nowait()
                if msg.startswith('POOLQA native-plant-details '):
                    tick,ident,typ,row,col,hp,maxhp,sleep,x,y,left,top,width,height,state,cd,bungee=map(int,msg.split()[2:])
                    native[(tick,ident)]=dict(id=ident,type=typ,row=row,col=col,hp=hp,maxHp=maxhp if maxhp>0 else None,asleep=bool(sleep),position=dict(x=x,y=y),defense=dict(left=left,top=top,width=width,height=height),state=state if typ==47 and 35<=state<=38 else None,stateCountdown=cd if typ==47 and 35<=state<=38 and cd>=0 else None,bungee=bungee)
                if msg.startswith('POOLQA native-plant-lift '):lift.append(int(msg.split()[-1]))
            assert stats['requests']==stats['receipts']==0,stats
            if not full:
                assert not private and not rejected and public
                pathlib.Path(output).write_text(json.dumps(dict(scene=scene,mode=mode,stats=stats,publicFrames=len(public),privateEndpointCalls=0,privateTraceRedacted=True),indent=2));print('ORDINARY PROFILE PASS',scene,stats,flush=True);return
            assert len(private)>=5
            if held:assert len(heldEvents)==10 and all(e['status']=='hidden' for e in heldEvents),heldEvents
            assert all(x.get('error')=='private-plantdetails-stale-or-malformed' for x in rejected),rejected
            observed={};hiddenCobs=[];missing=[]
            for tick,raw in private.items():
                frame=public[tick]
                rows=host._original_full_plants(raw,frame,base[tick]);assert len(rows)==len(raw['plants'])
                pub={p['id']:p for p in frame['plants']}
                for p in raw['plants']:
                    key=tick,p['id']
                    observed[key]=p
                    if p['id'] not in pub:missing.append(key)
                    elif p['type']==47 and pub[p['id']].get('maxHp') is None and pub[p['id']].get('geometry') is None and p['maxHp'] is not None and p['defense'] is not None and p['state'] is not None:hiddenCobs.append(key)
            keys=set(observed)&set(native)
            assert keys and len(keys)>=5
            for k in keys:
                expected=dict(native[k]);expected.pop('bungee');assert observed[k]==expected,(k,observed[k],expected)
            if fog:assert hiddenCobs and lift and any(k[1]==lift[0] for k in missing) and any(k[1]==lift[0] and native[k]['bungee']==2 for k in keys), (hiddenCobs,lift,missing)
            else:assert any(observed[k]['asleep'] for k in keys), list(observed.values())
            result=dict(scene=scene,mode=mode,heldEvents=heldEvents,stats=stats,privateRows=len(observed),nativeMatched=len(keys),liftIdentity=lift,publicMissing=missing,fogHiddenCobFields=hiddenCobs,matched=[dict(tick=k[0],**observed[k]) for k in sorted(keys)],staleRejected=len(rejected),privateTraceRedacted=True,ordinaryWireUnchanged=True)
            pathlib.Path(output).write_text(json.dumps(result,indent=2));print('ORIGINAL OWNER PLANT NATIVE PROBE PASS',scene,len(keys),stats,flush=True)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
