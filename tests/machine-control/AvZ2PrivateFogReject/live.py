"""Self-authored isolated native fog planting-rule proof; no third-party script execution."""
import importlib.util,json,os,pathlib,sys,tempfile,time
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2]
spec=importlib.util.spec_from_file_location('fixture',ROOT/'tests/machine-control/AvZ2ReplayCheckpoint/live.py')
s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
wait,trace=s.wait,s.trace

def run(game,driver,dotnet,output):
 game=pathlib.Path(game).resolve();driver=pathlib.Path(driver).resolve()
 for k,v in dict(SDL_VIDEODRIVER='offscreen',SDL_AUDIODRIVER='dummy',ALSOFT_DRIVERS='null',LIBGL_ALWAYS_SOFTWARE='1',DOTNET_PROCESSOR_COUNT='2',LP_NUM_THREADS='2',PVZ_AVZ_PRIVATE_FIXTURE='1',PVZ_AVZ_PRIVATE_MODS_FIXTURE='1',PVZ_AVZ_PRIVATE_REJECT_QA='1',PVZ_DSL_ASH_QA='1').items():os.environ[k]=v
 with tempfile.TemporaryDirectory(prefix='avz-private-reject-') as t:
  c=trace.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(pathlib.Path(t)/'saves'),'--isolated-fog-fixture'],cwd=game,version=2)
  try:
   ready=lambda:wait(lambda:c.ask('deckstate'),lambda r:r.get('ok') and r.get('ready'))
   deck=[1,16,3,30,14,62,35,36,0];assert ready()['slots']==9
   for i,kind in enumerate(deck,1):
    ready();r=c.ask('deckpick',kind)
    if r.get('error')=='deck-modal':ready();r=c.ask('deckpick',kind)
    assert r.get('result')=='card-picked' and r.get('slot')==i,r
   ready();assert c.ask('sync','arm')['ok'];assert c.ask('deckstart').get('result')=='deck-started'
   q=wait(lambda:c.ask('sync','status'),lambda r:r.get('held'))
   while q['tick']<8:
    assert c.ask('sync','advance',q['epoch'],q['tick'],1000)['ok'];old=q['tick'];q=wait(lambda:c.ask('sync','status'),lambda r:r.get('held') and r['tick']>old)
   e,tick=q['epoch'],q['tick'];assert tick<=20,q
   assert not c.ask('avz-debug-frame','frame-public').get('ok');assert not c.ask('avz-debug-mods',e,tick+1,2).get('ok')
   assert c.ask('avz-debug-mods',e,tick,2)['mask']==2
   ordinary=c.ask('frame-public');private=c.ask('avz-debug-frame','frame-public')
   def table(f):
    assert f['complete'] and f['plantReject']['available'],f
    return {r['type']:r['cells'] for r in f['plantReject']['rows']}
   pub,priv=table(ordinary),table(private)
   expected={}
   while not c.traces.empty():
    row=c.traces.get_nowait().split()
    if row[:2]==['POOLQA','reject-native'] and int(row[2])==tick:expected[int(row[3])]=row[4]
   assert ordinary['tick']==private['tick']==tick and ordinary['epoch']==private['epoch']==e
   assert pub.keys()==priv.keys()==expected.keys() and 2 not in priv
   assert all(len(v)==54 and '?' not in v for v in priv.values()) and priv==expected,(priv,expected)
   assert all('?' in v for v in pub.values())
   assert all(a=='?' or a==b for k in pub for a,b in zip(pub[k],priv[k]))
   assert c.ask('avz-debug-frame','frame')['plantReject'] is None
   stale=c.ask('sync','nowop',e,tick+1,'card',1,1,8);assert stale['error']=='sync-stale-observation',stale
   acks=[]
   for kind,row,col,outcome in [(16,1,8,'illegal-cell:OnlyInPool'),(0,3,8,'illegal-cell:NotOnWater'),(2,1,8,'card-not-selected'),(1,1,8,'planted')]:
    r=c.ask('sync','nowop',e,tick,'card',kind,row,col);assert r['ok'],r
    a=c.ask('ack',r['id']);assert a['result']==outcome,(kind,a);acks.append(a)
   assert c.ask('avz-debug-mods',e,tick,0)['mask']==0
   assert not c.ask('avz-debug-frame','frame-public',e,tick).get('ok')
   assert c.ask('sync','advance',e,tick,1000)['ok'];n=wait(lambda:c.ask('sync','status'),lambda r:r.get('held') and r['tick']>tick)
   assert c.ask('avz-debug-mods',n['epoch'],n['tick'],2)['mask']==2
   after=c.ask('avz-debug-frame','frame-public');assert table(after)[1][7]=='1',after
   assert c.ask('sync','end')['ok'];assert not c.ask('avz-debug-frame','frame-public').get('ok')
   assert not c.ask('avz-debug-mods',e,tick,2).get('ok')
   result=dict(tick=tick,ordinary=pub,private=priv,reference=expected,ack=acks,after=table(after),cancelled=True,stale=stale)
   pathlib.Path(output).write_text(json.dumps(result,indent=2));print('PASS native same-tick all selected*54; hidden ordinary, actual card ACK, stale and cancellation',flush=True)
  finally:c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
