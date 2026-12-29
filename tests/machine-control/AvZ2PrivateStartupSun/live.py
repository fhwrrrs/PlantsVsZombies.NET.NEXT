"""Real isolated native fog-survival chooser and actual C++ startup test."""
import importlib.util,json,os,pathlib,sys,tempfile,subprocess
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
wait,host,trace=s.wait,s.host,s.trace

def run(game,driver,dotnet,output,mode='private'):
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
 for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_STARTUP_SUN_QA='1').items():os.environ[k]=v
 if mode=='private':os.environ.update(PVZ_AVZ_PRIVATE_FIXTURE='1',PVZ_AVZ_PRIVATE_MODS_FIXTURE='1')
 elif mode=='ordinary':
  for k in ('PVZ_AVZ_PRIVATE_FIXTURE','PVZ_AVZ_PRIVATE_MODS_FIXTURE'):os.environ.pop(k,None)
 else:raise ValueError(mode)
 with tempfile.TemporaryDirectory(prefix='avz-startup-sun-') as t:
  tmp=pathlib.Path(t);exe=tmp/'trusted';subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'fixture.cpp'),'-o',str(exe)],check=True)
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-fog-fixture'],cwd=game,version=2)
  try:
   wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
   state=c.ask('roundstate');assert state['phase']=='chooser' and 'sun' not in state,state
   call=lambda *args:c.ask(*args)
   real=None
   while not c.traces.empty():
    row=c.traces.get_nowait().split()
    if row[:2]==['POOLQA','startup-native']:real=dict(tick=int(row[2]),round=int(row[3]),sun=int(row[4]))
   assert real is not None and real['round']==state['round'] and real['tick']==state['tick'],(real,state)
   request=('avz-debug-startup-sun',state['boardSession'],state['epoch'],state['tick'])
   native=c.ask(*request)
   if mode=='ordinary':
    assert not native['ok'] and native['error']=='private-startup-sun-disabled',native
    result=dict(mode=mode,native=native,actual=real,ordinaryNoSun=True)
   else:
    assert native['sun']==real['sun'],(native,real)
    for j in (1,2,3):
     bad=list(request);bad[j]+=1;r=c.ask(*bad);assert r['error']=='private-startup-sun-stale',r
    assert host._private_startup_sun(call,state)==real['sun']
    os.environ['PVZ_STARTUP_SUN_EXPECTED']=str(real['sun'])
    events=[]
    def record(r):
     if r['kind'] in ('private-startup-sun','deck-intent','private-scenario-mods','exact-sync-armed'):events.append(r)
    stats=host.run_live(c,exe,timeout=160,poll_interval=.001,max_frames=20,exact_sync=True,private_avz=True,private_scenario=2,original_private_startup_sun=True,preview_roster=True,select_cards=True,deck_warning_wait=30,trace=record)
    assert stats['frames']==1,stats
    assert [x['sun'] for x in events if x['kind']=='private-startup-sun']==[real['sun']],events
    r=c.ask(*request);assert r['error']=='private-startup-sun-requires-chooser',r
    assert 'sun' not in c.ask('roundstate')
    result=dict(mode=mode,actual=real,native=native,events=events,stats=stats,staleRejected=3,activeRejected=r,ordinaryNoSun=True)
   pathlib.Path(output).write_text(json.dumps(result,indent=2));print('PASS native startup sun',mode,real,native,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
