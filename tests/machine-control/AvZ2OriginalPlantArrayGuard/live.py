"""Observe a real dense-index shift after one native legal shovel in disposable pool profile."""
import importlib.util,json,os,pathlib,subprocess,sys,tempfile
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('original_plant_array_guard_shared',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py');shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared);wait,host,trace=shared.wait,shared.host,shared.trace
def run(game,driver,dotnet,output,mode):
 original=mode=='original';assert original or mode=='ordinary';game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
 for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2').items():os.environ[k]=v
 for k in ('PVZ_LAYER_SHOVEL_QA','PVZ_AVZ_PRIVATE_DETAIL_QA','PVZ_AVZ_PRIVATE_MODS_FIXTURE','PVZ_REPLAY_CHECKPOINT_QA','QA_ORIGINAL_PLANT_LOOKUP','PVZ_AVZ_PRIVATE_FIXTURE','PVZ_DSL_ASH_STORED_QA'):os.environ.pop(k,None)
 if original:os.environ.update(QA_ORIGINAL_PLANT_LOOKUP='1',PVZ_AVZ_PRIVATE_FIXTURE='1')
 with tempfile.TemporaryDirectory(prefix='avz-original-plant-guard-') as t:
  tmp=pathlib.Path(t);exe=tmp/'trusted';subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'native.cpp'),'-o',str(exe)],check=True)
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-maintenance-fixture'],cwd=game,version=2)
  try:
   ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'));deck=[1,16,3,30,14,62,35,36,0];assert ready()['slots']==9
   for i,s in enumerate(deck,1):
    ready();r=c.ask('deckpick',s)
    if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
    assert r.get('result')=='card-picked' and r.get('slot')==i,r
   ready();assert c.ask('deckstart').get('result')=='deck-started'
   frames=[];events=[]
   def record(e):
    if e['kind']=='frame':
     f=e['frame'];frames.append(dict(tick=f['tick'],plants=[(p['id'],p['type'],p['row'],p['col']) for p in f['plants']]))
    if e['kind'] in ('queued','ack'):events.append(e);print(e,flush=True)
    if e['kind']=='input-wire':assert not any(x.startswith(('PE ','PZ ','PZH ','PZD ')) for x in e['records'])
   stats=host.run_live(c,exe,timeout=90,poll_interval=.001,max_frames=40,exact_sync=True,private_avz=original,private_entities=original,original_lawn_coordinates=original,original_plant_lookup=original,trace=record)
   assert stats['frames']==2 and stats['requests']==stats['receipts']==1,stats
   acks=[e for e in events if e['kind']=='ack'];assert len(acks)==1 and acks[0]['result']=='shoveled',acks
   before=frames[0]['plants'];after=frames[1]['plants'];idx=next(i for i,p in enumerate(before) if p[1:]==(0,2,4));assert after[idx][1:]==(30,2,4)
   result=dict(mode=mode,stats=stats,events=events,realDenseIndexShift=[idx,before[idx],after[idx]],privateTraceRedacted=True)
   pathlib.Path(output).write_text(json.dumps(result,indent=2));print('PLANT ARRAY GUARD NATIVE PASS',mode,result,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
