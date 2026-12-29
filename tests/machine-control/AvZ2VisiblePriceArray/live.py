import pathlib,sys,tempfile,subprocess,importlib.util
ROOT=pathlib.Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
from check import wait
def imp(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
trace=imp('trace',ROOT/'tests/machine-control/CobSmoke/check.py')
host=imp('price_host',ROOT/'tools/avz-next/v2rt/host.py')
class NativeTrace(trace.TraceClient):
 def _read(self):
  import json
  try:
   for line in self.process.stdout:
    if line.startswith(self._prefix):self._answers.put(json.loads(line[8:]))
    elif line.startswith((b'POOLQA ',b'FOGQA ')):
     msg=line.decode('ascii',errors='replace').strip();self.traces.put(msg);print(msg,flush=True)
    else:self.recent_output.append(line.decode('utf-8',errors='replace').strip())
  finally:self._answers.put(None)
def run(game,driver,dotnet,mode):
 assert mode in ('day','fog','off');fog=mode=='fog';price=mode!='off'
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve();sdk=ROOT/'tools/avz-next/v2rt'
 with tempfile.TemporaryDirectory(prefix='avz23-visible-price-') as t:
  tmp=pathlib.Path(t);exe=tmp/'fixture'
  subprocess.run(['g++',f'-DQA_FOG={int(fog)}',f'-DQA_PRICE={int(price)}','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(pathlib.Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
  c=NativeTrace([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-fog-fixture' if fog else '--isolated-maintenance-fixture'],cwd=game,version=2)
  try:
   deck=[14,62,1,16,3,30,35,8,33] if fog else [34,47,1,16,3,30,14,35,0]
   ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
   assert ready()['slots']==9
   for i,s in enumerate(deck,1):
    ready();r=c.ask('deckpick',s)
    if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
    assert r.get('result')=='card-picked' and r.get('slot')==i,r
   ready();assert c.ask('deckstart').get('result')=='deck-started'
   events=[];frames={}
   def record(r):
    if r['kind'] in ('queued','ack'):events.append(r);print('PRICEQA',r,flush=True)
    if r['kind']=='frame':
     f=r['frame'];t=f['tick']
     if not frames:print('PRICEQA first native',t,[(x['type'],x.get('cost')) for x in f['seeds']],flush=True)
     if price:
      assert all('cost' in p and p['cost'] is not None for p in f['seeds'])
      if not fog:
       card=next(p for p in f['seeds'] if p['type']==47)
       if not frames or card['cost']!=frames[max(frames)]:print('PRICEQA native price change',t,card['cost'],flush=True)
       frames[t]=card['cost']
      else:
       assert f['enemiesHidden'] and not f['zombies']
       frames[t]=1
     else:
      assert all(p.get('cost') is None for p in f['seeds']);frames[t]=0
   result=host.run_live(c,exe,timeout=230,max_frames=7000,poll_interval=.001,trace=record,exact_sync=True,seed_cost=price)
   acks=[e for e in events if e['kind']=='ack' and e['op']!='collectcfg']
   if mode=='day':
    assert 3<=len(acks)<=10 and all(e['result']=='planted' for e in acks[:2]) and acks[-1]['result']=='planted' and all(e['result'] in ('occluded','cursor-busy') for e in acks[2:-1]),acks
    assert frames[max(frames)]-frames[min(frames)]==50
   else:assert not acks
   if fog:
    actual=[]
    while not c.traces.empty():
     line=c.traces.get_nowait()
     if line.startswith('FOGQA spawn '):actual.append(line)
    assert actual and int(actual[-1].split()[3])>0,actual
    print('PRICEQA independent native spawn evidence (count only)',actual[-1],flush=True)
   print('PASS native visible array and selected seed price',mode,result,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
