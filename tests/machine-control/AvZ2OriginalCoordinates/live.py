"""Actual normalized original threshold and native reverse check, ordinary baseline retained."""
import importlib.util,json,os,pathlib,subprocess,sys,tempfile,time
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('origin_fixture_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared);wait,host,trace=shared.wait,shared.host,shared.trace
def run(game,driver,dotnet,output,scene,mode):
    assert scene in ('pool','roof') and mode in ('native','original')
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_GRID_CENTER_QA='1').items():os.environ[k]=v
    for k in ('PVZ_AVZ_PRIVATE_FIXTURE','PVZ_AVZ_ORIGINAL_COORD_QA','QA_ORIGINAL_COORDS'):os.environ.pop(k,None)
    if scene=='pool':os.environ.update(PVZ_AVZ_PRIVATE_FIXTURE='1',PVZ_AVZ_ORIGINAL_COORD_QA='1')
    if mode=='original':os.environ['QA_ORIGINAL_COORDS']='1'
    with tempfile.TemporaryDirectory(prefix='avz-original-coord-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'native.cpp'),'-o',str(exe)],check=True)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-maintenance-fixture' if scene=='pool' else '--isolated-roof-fixture'],cwd=game,version=2)
        try:
            ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            deck=[1,16,3,30,14,62,35,36,0] if scene=='pool' else [1,33,34,47,35,14,82,0,3]
            assert ready()['slots']==9
            for i,s in enumerate(deck,1):
                ready();r=c.ask('deckpick',s)
                if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
                assert r.get('result')=='card-picked' and r.get('slot')==i,r
            ready();assert c.ask('deckstart').get('result')=='deck-started'
            raw={};native={};events=[]
            def record(e):
                if e['kind']=='frame':
                    for p in e['frame']['gridCenters']:raw[(p['row'],p['col'])]=(p['x'],p['y'])
                if e['kind'] in ('original-lawn-coordinate-origin','private-motion-estimate'):events.append(e)
            stats=host.run_live(c,exe,timeout=110,max_frames=400,poll_interval=.005,exact_sync=True,trace=record,plant_position=True,grid_centers=True,zombie_geometry=True,private_avz=scene=='pool',private_entities=scene=='pool',original_lawn_coordinates=mode=='original')
            time.sleep(.1)
            while not c.traces.empty():
                row=c.traces.get_nowait().split()
                if row[:2]==['POOLQA','gridcenter']:
                    r,col,x,y=map(int,row[2:]);native[(r,col)]=(x,y)
            assert len(native)==len(raw)==(54 if scene=='pool' else 45) and native==raw,(native,raw)
            origins=[e for e in events if e['kind']=='original-lawn-coordinate-origin']
            assert len(origins)==(1 if mode=='original' else 0),events
            if origins:assert origins[0]['offset']==100
            assert stats['requests']==stats['receipts']==0
            result=dict(scene=scene,mode=mode,stats=stats,events=events,rawGrid=[dict(row=r,col=k,x=p[0],y=p[1])for (r,k),p in sorted(raw.items())],nativeMatches=len(native))
            pathlib.Path(output).write_text(json.dumps(result,indent=2));print('ORIGIN NATIVE PASS',scene,mode,len(native),stats,flush=True)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
