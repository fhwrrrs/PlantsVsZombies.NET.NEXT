import pathlib,sys,tempfile,subprocess,importlib.util,os
ROOT=pathlib.Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
from check import wait
def imp(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
trace=imp('trace',ROOT/'tests/machine-control/CobSmoke/check.py')
host=imp('hud_host',ROOT/'tools/avz-next/v2rt/host.py')
def run(game,driver,dotnet,mode):
 assert mode in ('on','off')
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve();sdk=ROOT/'tools/avz-next/v2rt'
 with tempfile.TemporaryDirectory(prefix='avz19-hud-') as t:
  tmp=pathlib.Path(t);exe=tmp/'fixture'
  subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(pathlib.Path(__file__).with_name('native.cpp')),'-o',str(exe)],check=True)
  os.environ['PVZ_HUD_QA']='1'
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(tmp/'saves'),'--isolated-maintenance-fixture'],cwd=game,version=2)
  try:
   deck=[1,16,3,30,14,62,35,36,0]
   ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
   assert ready()['slots']==9
   for i,s in enumerate(deck,1):
    ready();r=c.ask('deckpick',s)
    if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',s)
    assert r.get('result')=='card-picked' and r.get('slot')==i,r
   ready();r=c.ask('deckstart');assert r.get('result')=='deck-started' or r.get('error')=='deck-modal',r
   assert c.ask('hud','status').get('error')=='hud-disabled'
   events=[]
   def record(r):
    if r['kind'].startswith('hud-'):
     events.append(r);print('HUDQA',r,flush=True)
   if mode=='off':
    try:host.run_live(c,exe,timeout=60,max_frames=200,poll_interval=.01,trace=record)
    except (RuntimeError,EOFError,ValueError) as e:print('PASS disabled worker explicitly refused',type(e).__name__,str(e),flush=True)
    else:raise AssertionError('HUD unexpectedly accepted without opt-in')
    assert not events and c.ask('hud','status').get('error')=='hud-disabled';return
   result=host.run_live(c,exe,timeout=120,max_frames=300,poll_interval=.001,trace=record,script_hud=True,exact_sync=True)
   accepted=[r for r in events if r['kind']=='hud-accepted'];status=[r['native'] for r in events if r['kind']=='hud-status']
   assert len(accepted)==3 and len(status)==1 and status[0]['rectDraws']>0 and status[0]['textDraws']>0 and status[0]['count']==0 and status[0]['drawRejected']==0,(accepted,status)
   assert c.ask('hud','status').get('error')=='hud-disabled'
   armed=c.ask('sync','arm');assert armed.get('ok'),armed
   try:
    r=wait(lambda:c.ask('sync','status'),lambda q:q.get('held') is True)
    assert c.ask('hud','enable').get('enabled')
    stale=c.ask('hud','rect',r['epoch']+1,r['tick'],0,0,20,20,1,4294902015,20)
    bad=c.ask('hud','text',r['epoch'],r['tick'],0,0,1,0,0,0,20,'ff')
    badsize=c.ask('hud','rect',r['epoch'],r['tick'],0,0,0,20,1,4294902015,20)
    assert stale.get('error')=='hud-stale-observation' and bad.get('error')=='hud-invalid-text' and badsize.get('error')=='hud-invalid-shape',(stale,bad,badsize)
    assert c.ask('hud','status')['count']==0
    assert c.ask('hud','disable').get('enabled') is False
   finally:c.ask('sync','end')
   print('HUDQA native malformed and stale requests refused',stale,bad,badsize,flush=True)
   pixels=[]
   while not c.traces.empty():
    a=c.traces.get_nowait().split()
    if a[:2]==['POOLQA','hudpixels']:pixels.append(tuple(map(int,a[2:])))
   if pixels:
    peakmag=max(p[3] for p in pixels);peakgreen=max(p[4] for p in pixels)
    peakblue=max(p[5] for p in pixels);tailmag=pixels[-1][3];tailgreen=pixels[-1][4];tailblue=pixels[-1][5]
    print('HUDQA actual framebuffer samples',len(pixels),'peak',peakmag,peakgreen,peakblue,'final',tailmag,tailgreen,tailblue,flush=True)
    assert peakmag>tailmag+500 and peakgreen>tailgreen+5 and peakblue>tailblue+5,pixels
   else:print('HUDQA actual draw count verified; native framebuffer capture unavailable',flush=True)
   print('PASS actual native rectangle/text HUD and expiry, no game operations',result,status,flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
