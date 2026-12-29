"""Actual native focused C close edge cancels a supervised reload without new worker."""
import pathlib,sys,tempfile,subprocess,importlib.util,os,json,time
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('native_key_trace',ROOT/'tests/machine-control/AvZ2BoardKeys/live.py');shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
def run(game,driver,dotnet,output):
    game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
    for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_DSL_CHOOSER_QA='1',PVZ_RELOAD_CANCEL_QA='1').items():os.environ[k]=v
    with tempfile.TemporaryDirectory(prefix='avz56-native-reload-cancel-') as d:
        d=pathlib.Path(d);exe=d/'trusted'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'native.cpp'),'-o',str(exe)],check=True)
        c=shared.Trace([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(d/'saves')],cwd=game,version=2)
        try:
            events=[];launches=[]
            def record(e):
                if e['kind'] in ('ack','queued','reload-cancel','fight-enter','deck-confirmed'):events.append(e);print(e,flush=True)
                if e['kind']=='input-wire' and any(r=='BK 67' for r in e['records']):
                    assert 'BK 80' in e['records'];events.append(dict(kind='simultaneous-keys',keys=[r for r in e['records'] if r.startswith('BK ')]))
            result=shared.h.run_reloading(c,exe,timeout=130,poll_interval=.001,max_rounds=3,preview_roster=True,select_cards=True,board_keys=True,exact_sync=True,fight_hooks=True,reload_cancel_key=67,deck_warning_wait=30,before_round=lambda i,e:launches.append(i),trace=record)
            assert result['stopped']=='close-key' and len(result['runs'])==1 and launches==[0],result
            run=result['runs'][0];assert run['reloadMode']==0 and run['reloadCancelled'] and run['requests']==run['receipts']==2 and run['frames']==40,run
            assert [e['result'] for e in events if e['kind']=='ack']==['planted','planted']
            assert [e['tick'] for e in events if e['kind']=='reload-cancel']==[40]
            after=c.ask('snapshot');time.sleep(.4);continued=c.ask('snapshot');assert continued['tick']>after['tick']
            assert any(p['type']=='Puffshroom' and p['row']==1 and p['col']==4 for p in continued['state']['plants'])
            assert any(p['type']=='Sunshroom' and p['row']==1 and p['col']==5 for p in continued['state']['plants'])
            proof=dict(result=result,events=events,launches=launches,after=after['tick'],continued=continued['tick']);pathlib.Path(output).write_text(json.dumps(proof,indent=2));print('NATIVE RELOAD CANCEL PASS',proof,flush=True)
        finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
