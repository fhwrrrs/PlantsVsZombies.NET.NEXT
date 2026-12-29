"""Actual roof fixture: ordinary deck, stock projectile and repair receipts."""
import pathlib,sys,tempfile,os,subprocess,queue
ROOT=pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tests/machine-control/PoolSmoke'))
import importlib.util
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
pool=load('poolfixture',ROOT/'tests/machine-control/PoolSmoke/check.py');sys.modules['check']=pool
cobs=load('cobfixture',ROOT/'tests/machine-control/CobSmoke/check.py')
host=load('hostphase10',ROOT/'tools/avz-next/v2rt/host.py')
def setup(c):
 deck=[1,33,34,47,35,14,82,0,3]
 ready=lambda:pool.wait(lambda:c.ask('deckstate'),lambda s:s.get('ok') and s.get('ready'))
 first=ready()
 assert first['slots']==len(deck) and not first['selected'],first
 assert set(deck)<=set(first['available']),first
 for i,seed in enumerate(deck,1):
  x=c.ask('deckpick',seed);assert x.get('result')=='card-picked' and x['slot']==i,x
  y=ready();assert [p['seed'] for p in y['selected']]==deck[:i],y
 assert c.ask('deckstart').get('result')=='deck-started'
 s=pool.wait(lambda:c.ask('snapshot'),lambda x:x.get('active') and x.get('state',{}).get('rows')==5 and len([p for p in x['state']['plants'] if p['type']=='Cobcannon'])==2)
 pots=[(p['row'],p['col']) for p in s['state']['plants'] if p['type']=='Flowerpot']
 assert len(set(pots))==len(pots),(pots,s)
 print('PASS real roof deck and preformed two potted cobs',[(p['row'],p['col']) for p in s['state']['plants'] if p['type']=='Cobcannon'],'existing pots',pots,flush=True)
 return s
def run(gamedir,driver,dotnet,mode):
 game=pathlib.Path(gamedir).resolve();driver=pathlib.Path(driver).resolve()
 with tempfile.TemporaryDirectory(prefix='avz10-roof-') as tmp:
  d=pathlib.Path(tmp);exe=d/'runner'
  subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror',f'-DQA_PLANT={int(mode=="plant")}',f'-DQA_REJECT={int(mode=="reject")}',f'-DQA_COLLISION={int(mode=="collision")}', '-I',str(ROOT/'tools/avz-next/v2rt/include'),str(ROOT/'tools/avz-next/v2rt/entry.cpp'),str(pathlib.Path(__file__).with_name('live.cpp')),'-o',str(exe)],check=True)
  c=cobs.TraceClient([dotnet,'exec','--runtimeconfig',str(game/'Lawn.runtimeconfig.json'),'--depsfile',str(game/'Lawn.deps.json'),str(driver),str(d/'saves'),'--isolated-roof-low-sun' if mode=='reject' else '--isolated-roof-fixture'],cwd=game,version=2)
  rows=[];engine_impacts=[]
  def trace(r):
   if r['kind'] in ('ack','queued'):rows.append(r);print('ROOFQA',r,flush=True)
   elif r['kind']=='cob-impacts':engine_impacts.extend(r['impacts']);print('ROOFQA actual engine impact',r,flush=True)
  try:
   initial=setup(c)
   if mode=='reject':
    sources=pool.wait(lambda:c.ask('cobs'),lambda x:len(x.get('cobs',[]))==2 and all(p['ready'] for p in x['cobs']))['cobs']
    source={(p['row'],p['col']):p['id'] for p in sources}
    def op(*words):
     snap=c.ask('snapshot')
     r=c.ask('nowop',snap['epoch'],snap['tick'],32,*words);assert r.get('ok'),r
     return pool.wait(lambda:c.ask('ack',r['id']),lambda q:q.get('result')!='pending',timeout=10)
    direct=op('rawcob',1,1,2,900);assert direct['result']=='fired',direct
    early=op('cobshovel',1,1,source[(1,1)])
    wrong=op('cobshovel',5,6,source[(5,6)]+100000)
    assert early['result']=='cob-not-released' and wrong['result']=='cob-replaced',(early,wrong)
    print('ROOFQA expected native rejections',direct,early,wrong,flush=True)
   stats=host.run_live(c,exe,timeout=250,poll_interval=.002,trace=trace,cobs=True,cob_cooldown=True,cob_repair=True,exact_sync=True,cob_impacts=True)
   ack=[r for r in rows if r['kind']=='ack' and r['op']!='collectcfg']
   planted=[r for r in ack if r['result']=='planted']
   trace_rows=[]
   while True:
    try:trace_rows.append(c.traces.get_nowait())
    except queue.Empty:break
   if mode=='reject':
    assert len(ack)==1 and ack[0]['result']=='fired',ack
   elif mode=='plant':
    pots={(p['row'],p['col']) for p in initial['state']['plants'] if p['type']=='Flowerpot'}
    expected=3+sum(g not in pots for g in ((3,3),(3,4)))
    assert len(planted)==expected and all(r['op']=='card' for r in planted),(ack,expected)
    print('ROOFQA direct plant expected from initial support state',expected,flush=True)
   elif mode=='collision':
    fire=[r for r in ack if r['result']=='fired'];assert len(fire)==1,ack
    impacts=[line.split() for line in trace_rows if line.startswith('POOLQA impact ')]
    assert len(impacts)==1,impacts
    end,age=map(int,impacts[0][3:5]);t=fire[0]['observedTick']
    assert 169<=age<172 and end==t+205+age-1,(t,end,age,impacts)
    assert len(engine_impacts)==1 and engine_impacts[0]["tick"]==end-1,engine_impacts
    print('ROOFQA actual early collision observation',end,age,'actual engine',end-1,'nominal engine',t+375,'early',t+376-end,flush=True)
   else:
    fire=[r for r in ack if r['result']=='fired'];shovel=[r for r in ack if r['result']=='shoveled']
    assert len(fire)==2 and len(shovel)==1 and len(planted)==3,ack
    assert fire[0]['observedTick']==fire[1]['observedTick']
    # Both empty-target projectiles must survive source repair until nominal
    # impact. Driver records actual age and observation tick, never writes.
    launch={};impact={}
    for line in trace_rows:
     a=line.split()
     if a[:2]==['POOLQA','projectile']:launch[int(a[2])]=(int(a[3]),float(a[4]),int(a[5]),int(a[6]))
     elif a[:2]==['POOLQA','impact']:impact[int(a[2])]=(int(a[3]),int(a[4]))
    assert len(launch)==2 and len(impact)==2,(launch,impact)
    t=fire[0]['observedTick']
    for k,v in launch.items():
     end,age=impact[k]
     assert age==172 and end==t+376 and v[2]==t+205+v[3]-1,(t,v,impact)
    assert len(engine_impacts)==2 and all(e['tick']==t+375 for e in engine_impacts),engine_impacts
    print('ROOFQA exact nominal actual engine impacts',engine_impacts,'observed next frames',impact,'fire',t,flush=True)
   print('ROOFQA HOST_RESULT',stats,flush=True)
   print('PASS real ordinary roof',mode,flush=True)
  finally:
   c.close();c.process.terminate();c.process.wait(15)
if __name__=='__main__':run(*sys.argv[1:])
