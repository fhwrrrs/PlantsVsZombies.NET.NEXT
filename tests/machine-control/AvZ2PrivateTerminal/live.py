"""First-party isolated native loss and terminal-only observation. No recovery/save action."""
import importlib.util,json,os,pathlib,sys,tempfile,subprocess
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('fixture',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
wait,host,trace=s.wait,s.host,s.trace

def run(game,driver,dotnet,output,mode='private'):
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve();private=mode=='private';assert mode in ('private','ordinary')
 for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_PRIVATE_TERMINAL_QA='1').items():os.environ[k]=v
 for k in ('PVZ_AVZ_PRIVATE_FIXTURE','PVZ_AVZ_PRIVATE_MODS_FIXTURE','PVZ_TERMINAL_TEST_PRIVATE'):os.environ.pop(k,None)
 if private:os.environ.update(PVZ_AVZ_PRIVATE_FIXTURE='1',PVZ_AVZ_PRIVATE_MODS_FIXTURE='1',PVZ_TERMINAL_TEST_PRIVATE='1')
 with tempfile.TemporaryDirectory(prefix='avz-terminal-proof-') as t:
  tmp=pathlib.Path(t);exe=tmp/'trusted';subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'fixture.cpp'),'-o',str(exe)],check=True)
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-fog-fixture'],cwd=game,version=2)
  try:
   wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
   state=c.ask('roundstate');assert 'sun' not in state
   refused=c.ask('avz-debug-terminal',state['boardSession'],state['epoch'],state['tick']);assert not refused['ok'],refused
   events=[]
   def record(r):
    if r['kind'] in ('fight-enter','fight-exit','private-terminal-observation'):events.append(r)
   opts=dict(private_avz=True,private_scenario=1,original_private_exit_observation=True) if private else {}
   stats=host.run_live(c,exe,timeout=160,poll_interval=.001,max_frames=2000,exact_sync=True,preview_roster=True,select_cards=True,fight_hooks=True,deck_warning_wait=30,trace=record,**opts)
   assert stats['fightExit']=='lost',stats
   native=None;spawn=None
   while not c.traces.empty():
    row=c.traces.get_nowait().split()
    if row[:2]==['POOLQA','terminal-native']:
     native=dict(zip(('tick','round','wave','sun','flagsCompleted'),map(int,row[2:7])));native.update(scene=row[7],boardResult=row[8])
    elif row[:2]==['POOLQA','terminal-initial']:spawn=row[2:]
   assert native and spawn and native['boardResult']=='Lost' and native['tick']>int(spawn[0]),(native,spawn)
   records=[r['native'] for r in events if r['kind']=='private-terminal-observation']
   if private:
    assert len(records)==1 and all(records[0][k]==native[k] for k in ('tick','round','wave','sun','flagsCompleted','scene')),(records,native)
   else:assert not records
   term=c.ask('roundstate');assert term['phase']=='lost' and 'sun' not in term,term
   after=c.ask('avz-debug-terminal',term['boardSession'],term['epoch'],term['tick']);assert not after['ok'],after
   result=dict(mode=mode,spawn=spawn,native=native,events=events,stats=stats,pre=refused,post=after)
   pathlib.Path(output).write_text(json.dumps(result,indent=2));print('PASS REAL LOST',mode,native,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
