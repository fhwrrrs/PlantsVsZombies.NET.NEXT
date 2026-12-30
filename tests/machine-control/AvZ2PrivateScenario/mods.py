"""Isolated real native scenario modifier checks. Never runs third-party original programs."""
import hashlib,importlib.util,json,os,pathlib,sys,tempfile,time
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2]
spec=importlib.util.spec_from_file_location('scenario_fixture_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
wait,trace=shared.wait,shared.trace

def manifest(root):
    return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file() and ('userdata' in p.parts or 'board-recovery' in p.parts)}

def run(game,driver,dotnet,output,mode="active"):
    assert mode in ("active","control","disabled")
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_AVZ_PRIVATE_FIXTURE='1',PVZ_AVZ_PRIVATE_MODS_FIXTURE='1').items():os.environ[k]=v
    os.environ.pop('PVZ_AVZ_PRIVATE_MODS_DISABLED',None)
    if mode=='disabled':os.environ['PVZ_AVZ_PRIVATE_MODS_DISABLED']='1'
    with tempfile.TemporaryDirectory(prefix='avz49-private-scenario-') as t:
        tmp=pathlib.Path(t);root=tmp/'saves'
        c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(root),'--isolated-fog-fixture'],cwd=game,version=2)
        try:
            info=c.ask('avz-debug-mods-info')
            if mode=='disabled':assert not info.get('ok'),info
            else:assert info.get('profile')=='private-avz-scoped-mods-v1' and info.get('isolatedOnly') is True,info
            ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
            deck=[1,16,3,30,14,62,35,36,0]
            assert ready()['slots']==9
            for i,s in enumerate(deck,1):
                ready();r=c.ask('deckpick',s)
                if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
                assert r.get('result')=='card-picked' and r.get('slot')==i,r
            ready();assert c.ask('sync','arm')['ok']
            assert c.ask('deckstart').get('result')=='deck-started'
            q=wait(lambda:c.ask('sync','status'),lambda r:r.get('ok') and r.get('held'))
            samples=[];before=None;during=None;after=None;fogProof=0
            while q['tick']<1100:
                e,tick=q['epoch'],q['tick']
                if tick>=5 and before is None:
                    before=manifest(root)
                    assert any('phase49-baseline.dat' in p for p in before),before
                    refuse=c.ask('avz-debug-mods',e,tick+1,7);assert not refuse.get('ok')
                    if mode=='active':
                        good=c.ask('avz-debug-mods',e,tick,7);assert good.get('mask')==7,good
                    elif mode=='disabled':assert not c.ask('avz-debug-mods',e,tick,7).get('ok')
                if mode=='active' and 6<=tick<950 and tick%10==0:
                    ordinary=c.ask('frame');private=c.ask('avz-debug-frame','frame')
                    assert ordinary.get('enemiesHidden') is True and not ordinary.get('zombies'),ordinary
                    assert private.get('enemiesHidden') is False,private
                    if private.get('zombies'):fogProof+=1
                if tick>=950 and during is None:
                    during=manifest(root)
                    if mode=='active':
                        assert during==before,(before,during)
                        assert c.ask('avz-debug-mods',e,tick,0).get('mask')==0
                        assert not c.ask('avz-debug-frame','frame').get('ok')
                    else:assert any('phase49-board.dat' in p for p in during)
                if tick%100==0:print('SCENARIOQA tick',tick,flush=True)
                r=c.ask('sync','advance',e,tick,1000)
                assert r.get('ok'),r
                q=wait(lambda:c.ask('sync','status'),lambda r:r.get('ok') and r.get('held') and r.get('tick',-1)>tick)
            after=manifest(root)
            assert any('phase49-restored.dat' in p for p in after),after
            assert after!=before
            assert mode!='active' or fogProof>0
            assert c.ask('sync','end').get('ok')
            while not c.traces.empty():
                row=c.traces.get_nowait().split()
                if row[:2] in (['POOLQA','mods-native'],['POOLQA','mods-save'],['POOLQA','mods-restored-save'],['POOLQA','mods-pixels']):
                    samples.append(row[1:])
            native=[r for r in samples if r[0]=='mods-native']
            assert native and min(int(r[7]) for r in native)==0,native[:3]
            max_diamonds=max(int(r[5]) for r in native);max_sun=max(int(r[6]) for r in native)
            assert max_sun>0,(mode,native[-5:])
            if mode=='active':assert max_diamonds==0,(max_diamonds,native[-5:])
            else:assert max_diamonds>=4,max_diamonds
            pixel=[r for r in samples if r[0]=='mods-pixels']
            if mode=='active':assert {int(r[2]) for r in pixel}=={0,1},pixel
            proof=dict(mode=mode,profile=info,before=before,during=during,after=after,maxDiamonds=max_diamonds,maxSun=max_sun,fogProof=fogProof,pixel=pixel,modSamples=native)
            pathlib.Path(output).write_text(json.dumps(proof,indent=2))
            print('SCENARIOQA PASS',mode,max_diamonds,max_sun,fogProof,pixel,flush=True)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
