"""First-party game-local takeover and held lease expiry, hidden and unfocused."""
import pathlib,sys,time,json,csv
from check import trace,wait,setup_pool
def run(game,dotnet,driver,out):
 game=pathlib.Path(game).resolve();out=pathlib.Path(out).resolve();out.mkdir()
 results={}
 for case in ('timeout','takeover','eof'):
  folder=out/case
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),driver,str(folder),'manual'],cwd=game,version=2)
  n=0
  def command(op):
   nonlocal n
   (folder/('cmd'+str(n))).write_text(op)
   stop=time.monotonic()+5
   while time.monotonic()<stop and not (folder/('ack'+str(n))).exists():time.sleep(.02)
   assert (folder/('ack'+str(n))).exists(),op
   n+=1
  try:
   state=wait(lambda:c.ask('background','state'),lambda s:s.get('enabled') and not s.get('focused'),timeout=60)
   assert c.ask('deckstate').get('error')=='background-owner-required'
   assert c.ask('background','claim')['ok']
   setup_pool(c)
   assert c.ask('sync','arm').get('result')=='armed'
   st=c.ask('sync','status');assert st['held']
   if case=='timeout':
    command('hide')
    time.sleep(2.4)
    v=c.ask('background','state',timeout=10)
    assert v['revoked'] and v['reason']=='sync-lease-expired',v
    assert not c.ask('sync','status')['armed']
    assert c.ask('background','claim')['error']=='background-owner-revoked'
    results[case]=v
   elif case=='takeover':
    command('focus')
    assert c.ask('background','state')['focused']
    assert c.ask('sync','status')['held']
    command('space') # actual game-local widget path, not external key injection
    v=wait(lambda:c.ask('background','state',timeout=5),lambda s:s.get('revoked'),timeout=5)
    assert not c.ask('sync','status')['armed'] and c.ask('sync','arm')['error']=='background-owner-revoked',v
    results[case]=v
   else:
    before=st['tick'];c.close();time.sleep(1)
    rows=list(csv.DictReader((folder/'samples.csv').open()))
    last=max(int(x['tick']) for x in rows)
    # Hidden/never-focused ordinary post-handoff may stop; no continued lease.
    results[case]={'heldTick':before,'lastNativeTick':last,'gameAlive':c.process.poll() is None}
    assert c.process.poll() is None
   print(case,results[case],flush=True)
  finally:
   (out/'results.json').write_text(json.dumps(results,indent=2))
   c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
