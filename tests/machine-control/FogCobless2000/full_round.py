"""One declared representative FE round, W1..20, fresh profile only; no result-based seed selection."""
from pathlib import Path
import argparse, collections, hashlib, json, os, subprocess, tempfile, time
from check import Trace, wait, host, hashfile
from formation_codec import decode,from_fe_board
HERE=Path(__file__).resolve().parent
DECLARED_SEEDS={"slow":3,"variable":5,"fast":7,"top":24}
PINNED_STRATEGY_SHA="9e652ffbe6fb437c9331c359254b1870c9962ca81691136d3b9ed3aabe84f46a"
PINNED_NATIVE_SHA="1cc303bb63deacc76a22ce50d1ef11a5225e3db28f5fa9ed8ccfc5662ef3c1a2"
def run(game,driver,dotnet,base,exe,mode="slow"):
 if mode not in DECLARED_SEEDS:raise ValueError("unknown declared mode")
 game,driver,exe=map(lambda x:Path(x).resolve(strict=True),(game,driver,exe));base=Path(base).resolve()
 if hashfile(exe)!=PINNED_STRATEGY_SHA or hashfile(game/"Lawn.dll")!=PINNED_NATIVE_SHA:raise ValueError("full-round comparison requires exact previously tested executable and native game binary")
 if base.parent!=Path(tempfile.gettempdir()) or not base.name.startswith('pvz-fogcobless2000-full-') or base.exists():raise ValueError("new dedicated isolated full root required")
 base.mkdir();root=base/'isolated'
 for k in list(os.environ):
  if k.startswith('PVZ_AVZ') or k.startswith('PVZ_FE_'):os.environ.pop(k)
 os.environ.update(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_FE_FULL_ROUND_QA='1')
 first=last=None;frame_count=0;max_gap=0;life=[];queued={};acks=[];origin=[];private_redacted=True;rt=None;error=None
 with (base/'trace.log').open('x') as log:
  c=Trace([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),'run-full',mode,str(root)],cwd=game,version=2,log=log)
  def record(e):
   nonlocal first,last,frame_count,max_gap,private_redacted
   k=e['kind']
   if k=='frame':
    f=e['frame'];assert f['active'] and f['complete'] and f['enemiesHidden'] and not f['zombies'],f
    tick=f['tick']
    if first is None:first=tick
    if last is not None:
     max_gap=max(max_gap,tick-last)
     if tick!=last+1:raise RuntimeError("exact native frame gap")
    last=tick;frame_count+=1
    if frame_count%500==0:print("FULL_PROGRESS",frame_count,tick,"native waves",[(w['wave'],w['tick']) for w in c.qa['WAVE'][-2:]],flush=True)
   elif k=='input-wire':
    assert not any(r.startswith(("PW ","PZD ","PZH ","PZ ","PE ","PRIVATEENTITY ","PRIVATEWAVE ")) for r in e['records'])
   elif k in ('queued','ack','fight-enter','fight-exit','original-lawn-coordinate-origin'):
    c.write(k.upper(),e)
    if k=='queued':queued[e['rid']]=e
    elif k=='ack':acks.append(e)
    elif k.startswith('fight-'):life.append(e)
    else:origin.append(e)
  try:
   plan=wait(lambda:c.qa['PLAN'][-1] if c.qa['PLAN'] else None,timeout=120)
   assert plan['kind']==mode and plan['seed']==DECLARED_SEEDS[mode],plan
   deck=plan['deck'];ready=lambda:wait(lambda:s if (s:=c.ask('deckstate')).get('ready') else None)
   assert len(deck)==10 and len(set(deck))==10 and ready()['slots']==10
   for i,seed in enumerate(deck):
    ready();r=c.ask('deckpick',seed);c.write('DECK_PICK',r)
    if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',seed);c.write('DECK_PICK_RETRY',r)
    assert r.get('ok') and r['slot']==i+1,r
   assert [q["seed"] for q in ready()["selected"]]==deck # settle final native flying card before Play
   r=c.ask('deckstart');c.write('DECK_START',r)
   assert r.get('result')=='deck-started' or r.get('error')=='deck-modal',r
   start=wait(lambda:c.qa['FULL_START'][-1] if c.qa['FULL_START'] else None,timeout=90)
   assert start['stage']==99 and start['wave']==0 and start['spawned']==0 and start['flags']==198 and start['sun']==5000 and start['cobs']==0 and len(start['plants'])==64 and len(start['ladders'])==4 and start['deck']==deck,start
   f=decode((HERE/'fe-toolkit.txt').read_text().strip())
   assert from_fe_board(start).encode()==f.encode(), "native full round initial formation differs"
   rt=host.run_live(c,exe,timeout=1800,max_frames=140000,poll_interval=.001,trace=record,private_avz=True,private_entities=True,original_lawn_coordinates=True,exact_sync=True,fight_hooks=True,grid_cooldown=True,plant_reject=True,seed_cost=True,seed_base=True,entity_health=True)
  except BaseException as ex:error=repr(ex);c.write('HOST_STOP',error);print("FULL_STOP",error,flush=True)
  finally:
   c.finished.wait(35 if error is None else 1)
   if c.process.poll() is None:c.process.terminate();c.process.wait(10)
   c.finished.wait(4)
   try:c.close()
   except BrokenPipeError:pass
  waves=c.qa['WAVE'];terminal=c.qa['TERMINAL'][-1] if c.qa['TERMINAL'] else None;nextChooser=c.qa['NEXT_CHOOSER'][-1] if c.qa['NEXT_CHOOSER'] else None
  result=dict(declaredMode=mode,declaredSeed=DECLARED_SEEDS[mode],sdkCommit='37cfc97ad8ad47334749f1695116a2fe2059bfe0',nativeLawnSha=hashfile(game/'Lawn.dll'),driverSha=hashfile(driver),strategySha=hashfile(exe),start=c.qa['FULL_START'],plan=c.qa['PLAN'],waves=waves,terminal=terminal,nextChooser=nextChooser,frames=frame_count,firstTick=first,lastTick=last,maxGap=max_gap,hostResult=rt,hostError=error,queued=list(queued.values()),acks=acks,life=life,origins=origin,privateTraceRedacted=private_redacted,freeze=c.qa['FREEZE'],craters=c.qa['CRATER'],morph=c.qa['MORPH'],plantEvents=c.qa['NATIVE_PLANT'],removed=c.qa['REMOVED'],collector=c.qa['COLLECT'],driverCode=c.process.returncode,traceSha=hashfile(base/'trace.log'))
  (base/'result.json').write_text(json.dumps(result,indent=2))
  print("FULL_RESULT",json.dumps(dict(waves=[w['wave'] for w in waves],terminal=terminal and {k:terminal[k] for k in ('outcome','stage','tick','sun','combatRemaining','missingPermanent','ladders')},nextChooser=bool(nextChooser),frames=frame_count,first=first,last=last,errors=error,acks=dict(collections.Counter(a['result'] for a in acks)))),flush=True)
  if error or not terminal or not nextChooser or terminal['outcome']!='stage-transition' or [w['wave'] for w in waves]!=list(range(21)) or not nextChooser['sameBoard'] or nextChooser['stage']!=100 or nextChooser['flags']!=200 or max_gap!=1:
   raise RuntimeError("full native round not verified; preserve actual attempt")
if __name__=='__main__':
 import sys
 run(*sys.argv[1:])
