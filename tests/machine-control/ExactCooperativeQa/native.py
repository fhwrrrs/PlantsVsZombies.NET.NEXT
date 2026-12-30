"""Run a first-party real native pool fixture; never accepts production storage."""
import argparse,collections,csv,importlib.util,json,math,os,pathlib,statistics,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
from check import setup_pool
sp=importlib.util.spec_from_file_location('ct',ROOT/'tests/machine-control/CobSmoke/check.py');ct=importlib.util.module_from_spec(sp);sp.loader.exec_module(ct)
def run(game,driver,dotnet,out,mode,n,drawmod,seed,retired_env=None):
 game=Path(game).resolve(strict=True);driver=Path(driver).resolve(strict=True);out=Path(out).resolve();out.mkdir()
 if n<50 or n>10000 or drawmod not in (0,1,2,3,4):raise ValueError('bounded first-party test required')
 os.environ.pop('PVZ_EXACT_COOPERATIVE_1X',None)
 os.environ.pop('PVZ_EXACT_1X_PRESENT',None)
 if retired_env is not None:
  os.environ.update(PVZ_EXACT_COOPERATIVE_1X=retired_env,PVZ_EXACT_1X_PRESENT=retired_env)
 os.environ.update(PVZ_QA_TICKS=str(n),PVZ_QA_DRAW_MOD=str(drawmod),PVZ_QA_SEED=str(seed),PVZ_EXACT_NATIVE_TRACE=str(out/'native.csv'))
 c=ct.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(out/'fresh'),'--isolated-pool-fixture'],cwd=game,version=2)
 try:
  def arm(x):
   r=x.ask('sync','arm');assert r.get('result')=='armed',r
  setup_pool(c,prestart=arm)
  obs=c.ask('sync','status');assert obs['tick']==1 and obs['held'],obs
  epoch=obs['epoch']; assert c.ask('sync','pacing')['profile']=='cooperative-v2'
  assert c.ask('sync','advance',epoch,1).get('error')=='sync-explicit-pace-required'
  for value in [49,10001,'bad']:
   assert c.ask('sync','advance',epoch,1,value).get('error')=='sync-invalid-pace'
  if mode=='intent':assert c.ask('sync','intent',epoch,1,2000).get('error')=='invalid-sync-command'
  assert c.ask('sync','status')['tick']==1
  def release(ep,t):
   return c.ask('sync','intent',ep,t) if mode=='intent' else c.ask('sync','advance',ep,t,1000)
  last=time.monotonic();times=[];acks=[];roundTrips=[];sleep=[]
  for tick in range(1,n+1):
   start=time.perf_counter_ns()
   s=c.ask('sync','status');assert s['held'] and s['epoch']==epoch and s['tick']==tick,s
   if tick==5:
    for ep,t in [(epoch,tick+1),(epoch+1,tick)]:
     wrong=release(ep,t)
     assert wrong.get('error')=='sync-stale-observation',wrong
   if tick in (46,47):
    slot,r,col=(1,2,5) if tick==46 else (16,3,2)
    q=c.ask('sync','nowop',epoch,tick,'card',slot,r,col);assert q['ok'],q
    a=c.ask('ack',q['id']); assert a['result']=='planted' and a['observedTick']==tick,a
    acks.append(dict(tick=tick,id=q['id'],result=a['result'],slot=slot,row=r,col=col))
   assert c.ask('roundstate')['ok']
   if tick%16==1 or tick==n: assert c.ask('snapshot')['tick']==tick
   roundTrips.append((time.perf_counter_ns()-start)/1e6)
   last=time.monotonic();r=release(epoch,tick)
   assert r.get('result')==('released' if mode=='intent' else 'advanced') and (r['epoch'],r['tick'])==(epoch,tick),r
   times.append(last)
  assert c.ask('sync','end')['result']=='ended'
  assert not c.ask('sync','status')['armed']
  assert c.process.wait(15)==0
  c.close()
  rows=list(csv.DictReader((out/'native.csv').open()))
  freq=int(rows[0]['frequency']);assert len(rows)<131072
  rows=[r for r in rows if 5<=int(r['tick'])<=n-1]
  def bucket(kind):
   grp=[r for r in rows if r['kind']==kind]
   if not grp:return {}
   elapsed=[(int(r['stop'])-int(r['start']))*1000/freq for r in grp];ts=[int(r['start']) for r in grp]
   qs=statistics.quantiles(elapsed,n=100,method='inclusive') if len(elapsed)>1 else [elapsed[0]]*99
   return {'n':len(grp),'P50ms':statistics.median(elapsed),'P95ms':qs[94],'P99ms':qs[98],
        'rate':(len(ts)-1)*freq/(ts[-1]-ts[0]) if ts[-1]>ts[0] else None}
  commits=[r for r in rows if r['kind']=='commit']
  assert [int(r['tick']) for r in commits]==list(range(5,n)),(commits[:2],commits[-2:])
  gaps=[(int(b['start'])-int(a['start']))*1000/freq for a,b in zip(commits,commits[1:])]
  draw=[int(r['tick']) for r in rows if r['kind']=='draw']
  # Guard stamps, not Draw or update duration, prove actual minimum period.
  marks=[int(r['start']) for r in rows if r['kind']=='clockMark']
  assert len(marks)==len(commits)
  assert min(b-a for a,b in zip(marks,marks[1:]))*100>=freq
  assert draw==sorted(set(draw)) and not any(r['kind']=='pipeWait' for r in rows)
  result=dict(mode=mode,retiredEnv=retired_env,seed=seed,drawMod=drawmod,ticks=n,roundTripBundleMedianMs=statistics.median(roundTrips),
    hostPaceSleepMedianMs=statistics.median(sleep) if sleep else 0,acks=acks,
    native={k:bucket(k) for k in ('commit','draw','endDraw','rpcService','pipeWait','coopWait')},
    minObservedCommitIntervalMs=min(gaps),uniqueDrawnTicks=len(set(draw)),displayedFPS=None,
    note="Software GL Draw and EndDraw return are not display/PresentMon FPS.")
  (out/'result.json').write_text(json.dumps(result,indent=2))
  print(json.dumps(result),flush=True)
 finally:
  if c.process.poll() is None:c.close();c.process.terminate();c.process.wait(10)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('game');p.add_argument('driver');p.add_argument('dotnet');p.add_argument('out');p.add_argument('mode',choices=['advance','intent']);p.add_argument('--retired-env',choices=['0','1']);p.add_argument('--ticks',type=int,default=320);p.add_argument('--draw-mod',type=int,default=1);p.add_argument('--seed',type=int,default=20261229);a=p.parse_args()
 run(a.game,a.driver,a.dotnet,a.out,a.mode,a.ticks,a.draw_mod,a.seed,a.retired_env)
