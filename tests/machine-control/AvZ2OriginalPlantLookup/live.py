"""Actual native legal input on the existing isolated maintenance pool fixture."""
import importlib.util,json,os,pathlib,subprocess,sys,tempfile
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('original_plant_lookup_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared);wait,host,trace=shared.wait,shared.host,shared.trace
def run(game,driver,dotnet,output,mode):
    assert mode in ('ordinary','original');original=mode=='original';game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_DSL_ASH_STORED_QA='1',PVZ_AVZ_PRIVATE_FIXTURE='1').items():os.environ[k]=v
    for k in ('PVZ_LAYER_SHOVEL_QA','PVZ_AVZ_PRIVATE_DETAIL_QA','PVZ_AVZ_PRIVATE_MODS_FIXTURE','PVZ_REPLAY_CHECKPOINT_QA','QA_ORIGINAL_PLANT_LOOKUP'):os.environ.pop(k,None)
    if original:os.environ['QA_ORIGINAL_PLANT_LOOKUP']='1'
    with tempfile.TemporaryDirectory(prefix='avz-original-plant-lookup-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted';subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'native.cpp'),'-o',str(exe)],check=True)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-maintenance-fixture'],cwd=game,version=2)
        try:
            ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            deck=[1,16,3,30,14,62,35,36,0];assert ready()['slots']==9
            for i,s in enumerate(deck,1):
                ready();r=c.ask('deckpick',s)
                if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
                assert r.get('result')=='card-picked' and r.get('slot')==i,r
            ready();assert c.ask('deckstart').get('result')=='deck-started'
            native=[];public=[];events=[];source=c.ask;last=None
            def checked(*parts,**kwargs):
                nonlocal last
                res=source(*parts,**kwargs)
                if parts[0]=='avz-debug-entities' and res.get('ok'):
                    rows=[(p['id'],p['type'],p['row']+1,p['col']+1) for p in res['plants'] if (p['row']+1,p['col']+1) in ((3,6),(3,5),(2,4),(2,1))]
                    if last!=rows:native.append((res['tick'],rows));last=rows
                return res
            c.ask=checked;previous=None
            def record(e):
                nonlocal previous
                if e['kind']=='frame':
                    f=e['frame'];rows=[(p['id'],p['type'],p['row'],p['col']) for p in f['plants'] if (p['row'],p['col']) in ((3,6),(3,5),(2,4),(2,1))]
                    if previous!=rows:public.append((f['tick'],rows));previous=rows
                if e['kind'] in ('queued','ack'):events.append(e);print(e,flush=True)
                if e['kind']=='input-wire':assert not any(x.startswith(('PZ ','PZH ','PZD ','PE ')) for x in e['records'])
            stats=host.run_live(c,exe,timeout=160,poll_interval=.001,max_frames=5000,exact_sync=True,private_avz=True,private_entities=True,original_lawn_coordinates=True,original_plant_lookup=original,trace=record)
            acks=[e for e in events if e['kind']=='ack'];assert stats['requests']==stats['receipts']==4 and len(acks)==4,stats
            assert [e['result'] for e in acks]==['shoveled','planted','planted','planted'],acks
            assert native and public
            def types(rows,r,col):return {p[1] for p in rows if (p[2],p[3])==(r,col)}
            assert any(types(rows,3,6)=={0,16,30} for _,rows in native)
            assert any(types(rows,3,5)=={16} for _,rows in native)
            assert any(types(rows,2,4)=={30} for _,rows in native)
            assert any(types(rows,2,1)=={14,35} for _,rows in native)
            result=dict(mode=mode,stats=stats,events=events,nativeOrder=native,publicSnapshots=public,privateTraceRedacted=True,nativeLegalOperations=True)
            pathlib.Path(output).write_text(json.dumps(result,indent=2));print('ORIGINAL PLANT LOOKUP NATIVE PASS',mode,stats,flush=True)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
