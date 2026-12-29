"""Actual native pixels at two or more window sizes, literal screen vs grid source."""
import importlib.util,json,os,pathlib,subprocess,sys,tempfile,time
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('original_hud_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared);wait,host,trace=shared.wait,shared.host,shared.trace
def run(game,driver,dotnet,output,size,surface="default-framebuffer"):
    assert surface in ("default-framebuffer","render-target")
    if surface=="render-target":os.environ["PVZ_ORIGINAL_HUD_QA_TARGET"]="1"
    else:os.environ.pop("PVZ_ORIGINAL_HUD_QA_TARGET",None)
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_ORIGINAL_HUD_QA='1',PVZ_ORIGINAL_HUD_QA_SIZE=size).items():os.environ[k]=v
    with tempfile.TemporaryDirectory(prefix='avz-original-hud-') as t:
        tmp=pathlib.Path(t);exe=tmp/'trusted'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'native.cpp'),'-o',str(exe)],check=True)
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-maintenance-fixture'],cwd=game,version=2)
        try:
            ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            deck=[1,16,3,30,14,62,35,36,0];assert ready()['slots']==9
            for i,s in enumerate(deck,1):
                ready();r=c.ask('deckpick',s)
                if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
                assert r.get('result')=='card-picked' and r.get('slot')==i,r
            ready();assert c.ask('deckstart').get('result')=='deck-started'
            assert c.ask('hud','original-map',0,0).get('error')=='hud-map-requires-held-native-board'
            events=[]
            def record(e):
                if e['kind'] in ('original-lawn-hud-map','hud-accepted','hud-status','original-lawn-coordinate-origin','queued','ack'):
                    events.append(e);print('HUD EVENT',e,flush=True)
            stats=host.run_live(c,exe,timeout=100,max_frames=100,poll_interval=.005,trace=record,script_hud=True,exact_sync=True,original_lawn_coordinates=True,original_lawn_hud=True)
            time.sleep(.1);pixels=[];surfaces=[]
            while not c.traces.empty():
                a=c.traces.get_nowait().split()
                if a[:2]==['POOLQA','original-hud-pixels']:pixels.append(a[2:])
                if a[:2]==['POOLQA','original-hud-surface']:surfaces.append(a[2])
            assert len(pixels)==1 and surfaces==[surface],(pixels,surfaces,surface)
            a=pixels[0];w,h=int(a[0]),int(a[1]);s=float(a[2]);tx,ty=int(a[3]),int(a[4]);grid=list(map(int,a[5:10]));gexpect=list(map(int,a[10:14]));literal=list(map(int,a[14:19]));lexpect=list(map(int,a[19:23]))
            assert [w,h]==list(map(int,size.split('x'))),(size,a)
            for shape,expect in ((grid,gexpect),(literal,lexpect)):
                assert max(abs(p-q) for p,q in zip(shape[:4],expect))<=2,(size,shape,expect)
                assert shape[4]>20
            maps=[e['native'] for e in events if e['kind']=='original-lawn-hud-map'];assert maps and all((m['screenWidth'],m['screenHeight'])==(w,h) for m in maps)
            assert stats['requests']==stats['receipts']==1 and len([e for e in events if e['kind']=='hud-accepted'])==2,(stats,events)
            acks=[e for e in events if e['kind']=='ack'];assert len(acks)==1 and acks[0]['op']=='collectcfg' and acks[0]['result']=='configured' and not any(e['kind']=='queued' for e in events),acks
            state=c.ask('hud','status');assert state.get('error')=='hud-disabled',state
            proof=dict(size=size,surface=surface,stats=stats,events=events,actualGrid=grid,expectedGrid=gexpect,actualLiteral=literal,expectedLiteral=lexpect,physicalScale=s,translation=[tx,ty])
            pathlib.Path(output).write_text(json.dumps(proof,indent=2));print('PASS original HUD pixels',size,proof,flush=True)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
