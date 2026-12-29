"""Natural day/night fixture: compare exact private native centers to independent driver, retain hidden public records."""
import importlib.util,json,os,pathlib,subprocess,sys,tempfile,time
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('original_full_grid_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared);wait,host,trace=shared.wait,shared.host,shared.trace
def run(game,driver,dotnet,output,mode):
    assert mode in ('full','ordinary','ordinary-build');full=mode=='full';game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_GRID_CENTER_QA='1').items():os.environ[k]=v
    for k in list(os.environ):
        if k.startswith(('PVZ_AVZ_PRIVATE_','PVZ_AVZ2_')) or k=='QA_FULL_GRID':os.environ.pop(k,None)
    if mode!='ordinary-build':os.environ['PVZ_AVZ_PRIVATE_FIXTURE']='1'
    if full:os.environ['QA_FULL_GRID']='1'
    with tempfile.TemporaryDirectory(prefix='avz-original-full-grid-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'native.cpp'),'-o',str(exe)],check=True)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-fog-fixture'],cwd=game,version=2)
        try:
            wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            if mode=='ordinary-build':
                assert not c.ask('avz-debug-grid-info').get('ok')
            else:
                assert c.ask('avz-debug-grid-info')=={'ok':True,'profile':'private-avz-grid-v1','readOnly':True,'staticGeometryOnly':True}
                assert c.ask('avz-debug-grid',1,1).get('error')=='private-grid-requires-held-survival'
            source=c.ask;private=[];public=[];native=[];rejected=[]
            def checked(*parts,**kwargs):
                r=source(*parts,**kwargs)
                if parts[0]=='avz-debug-grid' and r.get('ok'):
                    private.append(r)
                    rejected.append(source('avz-debug-grid',parts[1],parts[2]+1))
                return r
            c.ask=checked
            def record(e):
                if e['kind']=='frame':public.append((e['frame']['tick'],e['frame']['enemiesHidden'],e['frame']['gridCenters']))
                if e['kind']=='input-wire':assert not any(x.startswith(('PRIVATEGRID ','PGCEN ')) for x in e['records'])
            stats=host.run_live(c,exe,timeout=220,poll_interval=.001,max_frames=100,exact_sync=True,private_avz=full,original_lawn_coordinates=True,original_full_grid=full,preview_roster=True,select_cards=True,deck_warning_wait=30,trace=record)
            time.sleep(.1)
            while not c.traces.empty():
                row=c.traces.get_nowait()
                if row.startswith('POOLQA gridcenter '):
                    r,col,x,y=map(int,row.split()[2:]);native.append(dict(row=r,col=col,x=x,y=y))
            assert stats['frames']>=1 and stats['requests']==stats['receipts']==0,stats
            assert public and all(hidden and len(centers)==54 and any(q['x'] is None for q in centers) for _,hidden,centers in public),public
            assert len(native)==54,native
            assert bool(private)==full and all(p['centers']==native for p in private),private
            assert all(r.get('error')=='private-grid-stale-or-malformed' for r in rejected),rejected
            result=dict(mode=mode,stats=stats,nativeCount=len(native),publicKnownCounts=[sum(q['x'] is not None for q in centers) for _,_,centers in public],privateNativeMatches=len(private),staleRejected=len(rejected),privateTraceRedacted=True,noFogRemoval=True)
            pathlib.Path(output).write_text(json.dumps(result,indent=2));print('ORIGINAL FULL GRID PASS',result,flush=True)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
