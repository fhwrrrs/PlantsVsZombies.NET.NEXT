"""First-party interface regression using mock transport, never launching game or author."""
from pathlib import Path
import sys,importlib.util,copy,json
d=Path(__file__).resolve().parents[3]/'tools/avz-next/v2rt'
sys.path[:0]=[str(d),str(d.parents[1]/'machine-control')]
spec=importlib.util.spec_from_file_location('v4host',d/'host.py')
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
from slot_adapter import VerifiedSlots
B='0123456789abcdef0123456789abcdef'
def need(x,msg):
    if not x:raise RuntimeError(msg)
class Native:
    def __init__(self):
        self.tick=1;self.events=[];self.alloc={};self.acks={};self.calls=[];self.trusted=True;self.held=True;self.failure=None
        self.event('origin')
        self.add(10,14,0,0);self.add(11,14,0,1)
    def event(self,kind,**v):self.events.append(dict(seq=len(self.events)+1,board=B,epoch=2,tick=self.tick,kind=kind,count=len(self.alloc),**v))
    def add(self,i,typ,row,col):
        p=dict(id=i,type=typ,row=row,col=col,dead=False,squished=False,hp=300)
        self.alloc[i]=p;self.event('allocated',group=0,**p)
    def squish(self,i):
        p=self.alloc[i];p['squished']=True;self.event('squished',group=0,**p)
    def die(self,i):
        p=self.alloc[i];p['dead']=True;self.event('dead',group=0,**p)
    def release(self,i):
        self.event('release-begin',group=1,ids=[i]);self.event('release',group=1,**self.alloc[i]);del self.alloc[i];self.event('release-end',group=1)
    def active(self):return [{k:p[k] for k in ('id','type','row','col','hp')} for p in self.alloc.values() if not p['dead'] and not p['squished'] and p['hp']>0]
    def full(self):
        return dict(ok=True,kind='full',complete=True,epoch=2,tick=self.tick,scene=3,rows=6,wave=1,sun=5000,enemiesHidden=True,zombies=[],
            plants=[dict(p,row=p['row']+1,col=p['col']+1,asleep=False) for p in self.active()],
            seeds=[dict(slot=1,type=10,ready=True,cooldown=0,active=True,initialCd=750,elapsedCd=750)],
            plantReject={'available':True,'rows':[{'type':10,'cells':'0'*54}]})
    def auth(self,client,q,e,t):return client is self and self.trusted and q is not None and q.get('board')==B and e==2 and t==self.tick
    def ask(self,*a):
        self.calls.append(a)
        if a==('sync','status'):return dict(ok=True,held=self.held,epoch=2,tick=self.tick)
        if a[0]=='avz-debug-slotjournal':
            cursor=a[3];q=dict(ok=True,profile='native-slot-source-v2',board=B,epoch=2,tick=self.tick,held=self.held,event_cursor=len(self.events),events=self.events[cursor:],allocated=list(self.alloc.values()))
            q=copy.deepcopy(q)
            if self.failure=='wrong-board':q['board']='0'*32
            return q
        if a[0]=='avz-debug-entities':return dict(ok=True,profile='private-avz-entities-v1',epoch=2,tick=self.tick,plants=self.active(),zombies=[])
        if a[0]=='avz-debug-plantdetails':
            rows=[dict(p,asleep=False,maxHp=300,position=None,defense=None,state=None,stateCountdown=None) for p in self.active()]
            if self.failure=='detail-hp':rows[0]['hp']-=1
            return dict(ok=True,profile='private-avz-plant-details-v1',epoch=2,tick=self.tick,plants=rows)
        if a[0]=='ack':
            result=self.acks[a[1]]
            if self.failure=='changes-ack' and sum(x==a for x in self.calls)%2==0:result='not-here'
            return dict(ok=True,id=a[1],result=result,observedTick=self.tick)
        if a[0]=='avz-debug-fresh-legality':return self.full()
        raise RuntimeError(a)
def make():
    n=Native();v=VerifiedSlots(h,n.ask,n,n.auth);v.begin(n.full());return n,v
def pairs(rows):return dict(tuple(map(int,r.split()[1:])) for r in rows[1:])
n,v=make()
need(pairs(v.read('FRESH_PLANT_SLOTS 2 1 0'))=={10:0,11:1},'initial')
# No worker plant query on next actual frame; host nevertheless records squish and retains allocated slot.
v.before_release();n.tick=2;n.squish(10);v.begin(n.full());n.add(12,10,1,2);n.acks[1]='planted'
v.commit(n.full(),[(1,'card',[10,2,3])],{1:(1,'card')})
need(pairs(v.read('FRESH_PLANT_SLOTS 2 2 1'))=={11:1,12:2},'squished slot retained')
need(pairs(v.read('FRESH_PLANT_SLOTS 2 2 1'))=={11:1,12:2},'repeat proof')
need(v.certified()['entries']==[(11,1,14,1,2),(12,2,10,2,3)],'current ash typed proof')
need(v.read('FRESH_PLANTS 2 2 1')[0]=='FRESH_PLANTS_RESULT 2 2 1 2','FP')
need(v.read('FRESH_LEGALITY 2 2 1')[0].startswith('FRESH_LEGALITY_RESULT 2 2 1 '),'legality')
v.before_release();n.tick=3;n.die(10);n.release(10);v.begin(n.full());n.add(13,10,1,3);n.acks[2]='planted'
v.commit(n.full(),[(3,'card',[10,2,4])],{3:(2,'card')})
need(pairs(v.read('FRESH_PLANT_SLOTS 2 3 3'))=={11:1,12:2,13:0},'released squished slot reused')
v.before_release()
need(v.ack==2 and not v.bad,'two actual ack only; serial gap not fake collector ack')
cases=[]
def case(name,action):
    n,v=make()
    try:action(n,v)
    except (RuntimeError,ValueError,KeyError) as e:
        need(v.bad and v.ledger.poisoned,name+' not poisoned');before=len(n.calls)
        try:v.read('FRESH_PLANT_SLOTS 2 1 0')
        except RuntimeError:pass
        else:raise RuntimeError('stale served')
        need(len(n.calls)==before,'poison contacted source')
        cases.append(dict(name=name,refused=str(e)))
    else:raise RuntimeError(name+' accepted')
def nextframe(n,v,t=2):v.before_release();n.tick=t;v.begin(n.full())
case('stale-serial',lambda n,v:v.read('FRESH_PLANT_SLOTS 2 1 99'))
case('unheld',lambda n,v:(setattr(n,'held',False),v.certified()))
case('authority',lambda n,v:(setattr(n,'trusted',False),v.certified()))
case('wrong-board',lambda n,v:(setattr(n,'failure','wrong-board'),v.certified()))
case('postproof-change',lambda n,v:(n.squish(10),v.certified()))
case('skipped-frame',lambda n,v:nextframe(n,v,3))
case('hidden-without-event',lambda n,v:(v.before_release(),setattr(n,'tick',2),n.alloc[10].__setitem__('squished',True),v.begin(n.full())))
case('zeroHP-nonsquished',lambda n,v:(v.before_release(),setattr(n,'tick',2),n.alloc[10].__setitem__('hp',0),v.begin(n.full())))
case('unproved-imitater-transform',lambda n,v:(v.before_release(),setattr(n,'tick',2),n.alloc[10].__setitem__('type',15),v.begin(n.full())))
case('detail-disagreement',lambda n,v:(v.before_release(),setattr(n,'tick',2),setattr(n,'failure','detail-hp'),v.begin(n.full())))
case('fake-collector-ack',lambda n,v:v.commit(n.full(),[(1,'collectcfg',[1,10,63])],{1:(1,'collectcfg')}))
case('pending-ack',lambda n,v:(n.acks.__setitem__(1,'pending'),v.commit(n.full(),[(1,'card',[10,2,3])],{1:(1,'card')})))
case('changed-ack',lambda n,v:(n.acks.__setitem__(1,'planted'),setattr(n,'failure','changes-ack'),v.commit(n.full(),[(1,'card',[10,2,3])],{1:(1,'card')})))
print(json.dumps(dict(mock_first_party=True,positive_frames=3,native_mutation_acks=2,negative_count=len(cases),negative=cases),indent=2))
