"""Actual ordinary game + compiled first-party worker. No production saves."""
import argparse,csv,importlib.util,json,os,statistics,subprocess,sys,time
from pathlib import Path
root=Path(__file__).resolve().parents[3]
def imp(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
pool=imp('pool',root/'tests/machine-control/PoolSmoke/check.py')
ct=imp('trace',root/'tests/machine-control/CobSmoke/check.py')
host=imp('host_current',root/'tools/avz-next/v2rt/host.py')
def run(game,driver,dotnet,o,mode,old_host=None):
 o.mkdir();game=game.resolve();driver=driver.resolve()
 for k in ('PVZ_EXACT_COOPERATIVE_1X','PVZ_EXACT_1X_PRESENT','PVZ_EXACT_RELEASE_INTENT'):os.environ.pop(k,None)
 os.environ.update(PVZ_QA_TICKS='600',PVZ_EXACT_NATIVE_TRACE=str(o/'native.csv'),PVZ_EXACT_HOST_TRACE=str(o/'host.csv'))
 sdk=root/'tools/avz-next/v2rt';worker=o/'worker'
 strategy=Path(__file__).with_name('pace.cpp') if mode=='pace' else root/'tests/machine-control/AvZ2SkipPace/live.cpp' if mode=='skip' else root/'tests/machine-control/AvZ2ExactSync/live.cpp'
 if mode in ('private-intent','invalid-intent'):os.environ['PVZ_EXACT_RELEASE_INTENT']='1'
 subprocess.check_call(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(strategy),'-o',str(worker)])
 c=ct.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(o/'fresh'),'--isolated-private-pool-fixture' if mode=='private-intent' else '--isolated-pool-fixture'],cwd=game,version=2)
 try:
  pool.setup_pool(c)
  before=c.ask('sync','status');frames=[];paces=[];acks=[]
  def trace(r):
   if r['kind']=='frame':frames.append(r['frame']['tick'])
   if r['kind']=='script-pace':paces.append((r['tick'],r['milli']))
   if r['kind']=='ack':acks.append(r)
  if mode in ('old-host','old-game','invalid-intent'):
   active=imp('host_old',old_host) if old_host else host
   want='sync-explicit-pace-required' if mode=='old-host' else 'native cooperative-v2 pacing required' if mode=='old-game' else 'native release intent requires explicit private recording pace 1x'
   try:active.run_live(c,worker,timeout=40,max_frames=100,poll_interval=.001,exact_sync=True,trace=trace)
   except (RuntimeError,ValueError) as e:
    assert want in str(e),e
    error=str(e)
   else:raise AssertionError('mixed-version session incorrectly succeeded')
   a=c.ask('sync','status');time.sleep(.2);b=c.ask('sync','status')
   assert not a['armed'] and not b['armed'] and b['tick']>a['tick'] and not acks,(a,b,acks)
   assert not frames if mode!='old-host' else len(frames)<=1
   c.close();assert c.process.wait(15)==0
   result={'mode':mode,'error':error,'noActions':True,'nativeProgress':[a['tick'],b['tick']]}
  else:
   stats=host.run_live(c,worker,timeout=60,max_frames=500,poll_interval=.001,exact_sync=True,script_pace=mode in ('pace','skip','private-intent'),private_avz=mode=='private-intent',recording_pace_1x=mode=='private-intent',trace=trace)
   assert frames==list(range(frames[0],frames[-1]+1))
   assert not c.ask('sync','status')['armed']
   assert c.process.wait(15)==0
   assert 'hostPacing' not in (o/'host.csv').read_text()
   rows=list(csv.DictReader((o/'native.csv').open()))
   freq=int(rows[0]['frequency'])
   marks={int(r['tick']):int(r['start']) for r in rows if r['kind']=='clockMark'}
   assert not any(r['kind']=='pipeWait' for r in rows)
   first=frames[0]
   if mode=='pace':
    assert len(frames)==401,frames
    assert paces==[(None,1000),(first+100,2000),(first+200,10000),(first+300,500),(first+350,1000)],paces
    assert not acks
    segments=[]
    for start,end,milli in [(5,100,1000),(100,200,2000),(200,300,10000),(300,350,500),(350,400,1000)]:
     ds=[marks[t]-marks[t-1] for t in range(first+start,first+end)]
     assert all(d*milli>=freq*10 for d in ds),(milli,min(ds),freq)
     intervals=[d*1000/freq for d in ds]
     segments.append({'paceMilli':milli,'intervals':len(ds),'minimumMs':min(intervals),'medianMs':statistics.median(intervals),'actualTicksPerSecond':len(ds)*freq/sum(ds)})
    result={'mode':mode,'stats':stats,'frames':[first,frames[-1]],'paceChanges':paces,'segments':segments}
   elif mode=='skip':
    assert frames[-1]==60 and paces==[(None,10000),(40,1500)] and not acks,(frames,paces,acks)
    segments=[]
    for start,end,milli in [(first+1,40,10000),(40,60,1500)]:
     ds=[marks[t]-marks[t-1] for t in range(start,end)]
     assert ds and all(d*milli>=freq*10 for d in ds),(milli,ds)
     segments.append({'paceMilli':milli,'intervals':len(ds),'actualTicksPerSecond':len(ds)*freq/sum(ds)})
    result={'mode':mode,'stats':stats,'frames':[first,frames[-1]],'paceChanges':paces,'segments':segments}
   else:
    assert [r['result'] for r in acks]==['planted','planted'] and [r['observedTick'] for r in acks]==[250,251],acks
    result={'mode':mode,'stats':stats,'frames':[first,frames[-1]],'acks':acks}
   spends=[r for r in rows if r['kind']=='draw' and first<=int(r['tick'])<frames[-1]]
   starts=[int(r['start']) for r in spends]
   assert len(starts)>5 and len({r['tick'] for r in spends})==len(spends)
   result.update(drawCount=len(starts),softwareDrawPerSecond=(len(starts)-1)*freq/(starts[-1]-starts[0]),displayedFPS=None,hostDoublePacing=False)
  (o/'result.json').write_text(json.dumps(result,indent=2))
  print(result)
 finally:
  if c.process.poll() is None:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('game','driver','dotnet','out'):p.add_argument(k)
 p.add_argument('mode',choices=('pace','ordinary','old-host','old-game','skip','private-intent','invalid-intent'))
 p.add_argument('--old-host',type=Path)
 a=p.parse_args()
 run(Path(a.game),Path(a.driver),a.dotnet,Path(a.out).resolve(),a.mode,a.old_host)
