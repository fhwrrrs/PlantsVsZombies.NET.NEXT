"""Native local rectangle/eating witness; old worker private PZD still accepted without extras."""
import importlib.util,json,os,pathlib,subprocess,sys,tempfile,time
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('original_extras_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared);wait,host,trace=shared.wait,shared.host,shared.trace
def run(game,driver,dotnet,output,mode):
    assert mode in ('extras','old','combined');extras=mode!='old';combined=mode=='combined';game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k in list(os.environ):
        if k.startswith(('PVZ_AVZ_PRIVATE_','PVZ_AVZ2_')) or k in ('QA_ORIGINAL_EXTRAS','QA_COMBINED_ORIGINAL'):os.environ.pop(k,None)
    os.environ.update(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_AVZ_PRIVATE_FIXTURE='1',PVZ_AVZ_PRIVATE_DETAIL_QA='1',PVZ_AVZ_ORIGINAL_EXTRAS_QA='1')
    if extras:os.environ['QA_ORIGINAL_EXTRAS']='1'
    if combined:os.environ['QA_COMBINED_ORIGINAL']='1'
    with tempfile.TemporaryDirectory(prefix='avz-original-extras-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'native.cpp'),'-o',str(exe)],check=True)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-maintenance-fixture'],cwd=game,version=2)
        try:
            wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            assert c.ask('avz-debug-zombieextras-info')=={'ok':True,'profile':'private-avz-zombie-extras-v1','readOnly':True}
            assert c.ask('avz-debug-zombieextras',1,1).get('error')=='private-zombieextras-requires-held-survival'
            source=c.ask;private={};native={};public=[];rejected=[];eaters=[]
            def checked(*parts,**kwargs):
                r=source(*parts,**kwargs)
                if parts[0]=='avz-debug-zombieextras' and r.get('ok'):
                    for z in r['zombies']:private[(r['tick'],z['id'])]=z
                    rejected.append(source('avz-debug-zombieextras',parts[1],parts[2]+1))
                return r
            c.ask=checked
            def record(e):
                if e['kind']=='frame':
                    public.append((e['frame']['tick'],len(e['frame']['zombies'])))
                    for z in e['frame']['zombies']:assert not any(key in z for key in ('hurtHeight','bulletOrdinate','attackOrdinate','isEat'))
                if e['kind']=='input-wire':assert not any(x.startswith(('PRIVATEZEXTRAS ','PZX ','PZD ','PE ','PRIVATEGRID ','PGCEN ')) for x in e['records'])
            stats=host.run_live(c,exe,timeout=220,poll_interval=.001,max_frames=300,exact_sync=True,private_avz=True,private_entities=True,original_lawn_coordinates=True,original_full_zombies=True,original_zombie_extras=extras,original_full_grid=combined,original_plant_lookup=combined,preview_roster=True,select_cards=True,deck_warning_wait=30,trace=record)
            time.sleep(.1)
            while not c.traces.empty():
                row=c.traces.get_nowait()
                if row.startswith('POOLQA native-extras '):
                    tick,ident,typ,h,b,a,e=map(int,row.split()[2:]);native[(tick,ident)]=dict(id=ident,hurtHeight=h,bulletOrdinate=b,attackOrdinate=a,isEat=bool(e))
                if row.startswith('POOLQA extras-eater '):eaters.append(int(row.split()[-1]))
            assert len(eaters)==1 and native and stats['requests']==stats['receipts']==0,(eaters,native,stats)
            if extras:
                keys=private.keys()&native.keys()
                assert len(keys)>=24 and all(private[key]==native[key] for key in keys),(len(keys),len(private),len(native))
                assert any(private[k]['isEat'] for k in keys) and any(not private[k]['isEat'] for k in keys) and any(private[k]['attackOrdinate']<0 for k in keys),private
                assert all(r.get('error')=='private-zombieextras-stale-or-malformed' for r in rejected),rejected
            else:
                assert not private and not rejected;keys=set()
            result=dict(mode=mode,stats=stats,nativeMatched=len(keys),privateCount=len(private),publicObserved=public,matched=[dict(tick=k[0],**private[k]) for k in sorted(keys)],nativeChewFixtureId=eaters[0],staleRejected=len(rejected),privateTraceRedacted=True)
            pathlib.Path(output).write_text(json.dumps(result,indent=2));print('ORIGINAL ZOMBIE EXTRAS PASS',mode,len(keys),stats,flush=True)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
