"""First-party mock transport contract; not real game authority or author execution."""
from pathlib import Path
import sys,importlib.util,copy,json
d=Path(__file__).resolve().parents[3]/'tools/avz-next/v2rt'
sys.path[:0]=[str(d),str(d.parents[1]/'machine-control')]
spec=importlib.util.spec_from_file_location('zv5host',d/'host.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
from zombie_adapter import VerifiedZombies
from zombie_ledger import need
B='1234567890abcdef1234567890abcdef'
class Native:
 def __init__(self):
    self.tick=1;self.events=[];self.alloc={};self.held=True;self.trusted=True;self.calls=[];self.change=False;self.event('origin')
 def event(self,kind,**v):self.events.append(dict(board=B,epoch=2,tick=self.tick,seq=len(self.events)+1,count=len(self.alloc),kind=kind,**v))
 def add(self,i,row,typ):
    a=dict(id=i,row=row,type=typ,fromWave=0,hp=300,dead=False,dying=False,headless=False,phase=0,active=True)
    self.alloc[i]=a;self.event('allocated',group=0,**self.base(a))
 def base(self,a):return {k:a[k] for k in ('id','row','type','fromWave','hp','dead')}
 def die(self,i):
    a=self.alloc[i];a.update(dead=True,dying=True,active=False,hp=0);self.event('dead',group=0,**self.base(a))
 def release(self,i):
    self.event('release-begin',group=1,ids=[i]);self.event('release',group=1,**self.base(self.alloc[i]));del self.alloc[i];self.event('release-end',group=1)
 def rows(self):
    return [dict(id=a['id'],row=a['row'],type=a['type'],fromWave=a['fromWave'],hp=a['hp'],detail={'state':a['phase'],'x':800 if not self.change else 799}) for a in self.alloc.values() if a['active']]
 def extras(self):return dict(ok=True,profile='private-avz-zombie-extras-v1',epoch=2,tick=self.tick,zombies=[dict(id=a['id'],hurtHeight=100,bulletOrdinate=20,attackOrdinate=20,isEat=False) for a in self.rows()])
 def f(self):return dict(epoch=2,tick=self.tick)
 def auth(self,client,j,e,t):return client is self and self.trusted and j['board']==B and e==2 and t==self.tick
 def ask(self,*a):
    self.calls.append(a)
    if a==('sync','status'):return dict(ok=True,epoch=2,tick=self.tick,held=self.held)
    if a[0]=='avz-debug-zombieslotjournal':return copy.deepcopy(dict(ok=True,profile='native-zombie-slot-source-v1',board=B,epoch=2,tick=self.tick,held=self.held,event_cursor=len(self.events),events=self.events[a[3]:],allocated=list(self.alloc.values())))
    if a[0]=='avz-debug-entities':return dict(ok=True,profile='private-avz-entities-v1',epoch=2,tick=self.tick,zombies=self.rows(),plants=[])
    if a[0]=='avz-debug-zombieextras':return self.extras()
    raise RuntimeError(a)
 def begin(self,v,board=B):v.begin(self.f(),self.rows(),h._original_zombie_extras(self.extras(),self.f(),self.rows()),board)
 def ack(self,serial,cursor):return [dict(board=B,epoch=2,tick=self.tick,serial=serial,cursor=cursor,terminal=True,status='planted')]
def pairs(rows):return dict(tuple(map(int,x.split()[1:])) for x in rows[1:])
def make():
 n=Native();v=VerifiedZombies(h,n.ask,n,n.auth);n.begin(v);return n,v
n,v=make()
need(v.read('FRESH_ZOMBIE_SLOTS 2 1 0')==['FRESH_ZOMBIE_SLOTS_RESULT 2 1 0 0'],'zero census')
v.before_release();n.tick=2;n.add(100,0,7);n.add(101,1,7);n.begin(v)
# No original script plant query; one actual-ACK-shaped mock ordinary plant operation leaves zombies unmodified.
v.commit(n.f(),n.ack(1,1))
need(pairs(v.read('FRESH_ZOMBIE_SLOTS 2 2 1'))=={100:0,101:1},'same tick FZSL')
need(pairs(v.read('FRESH_ZOMBIE_SLOTS 2 2 1'))=={100:0,101:1},'repeat')
v.before_release();n.tick=3
# Same ID naturally changes type,row and HP; slot stable. Positive HP death-animation row explicitly nonactive.
n.alloc[100].update(row=3,type=8,hp=100)
n.alloc[101].update(dying=True,phase=1,active=False,hp=50)
n.begin(v)
need(pairs(v.read('FRESH_ZOMBIE_SLOTS 2 3 0'))=={100:0},'dying row occupies physical slot but not active')
v.before_release();n.tick=4;n.die(101);n.release(101);n.add(102,2,8);n.begin(v)
need(pairs(v.read('FRESH_ZOMBIE_SLOTS 2 4 0'))=={100:0,102:1},'actual lifecycle release mock')
v.before_release()
cases=[]
def case(name,action):
 n,v=make()
 try:action(n,v)
 except (RuntimeError,ValueError,KeyError) as e:
    need(v.bad and v.ledger.poisoned,'poison '+name);before=len(n.calls)
    try:v.read('FRESH_ZOMBIE_SLOTS 2 1 0')
    except RuntimeError:pass
    else:raise RuntimeError('poison ignored')
    need(len(n.calls)==before,'source called after poison');cases.append(dict(name=name,error=str(e)))
 else:raise RuntimeError(name+' accepted')
def nextf(n,v):v.before_release();n.tick=2;n.add(10,1,7);n.begin(v)
case('wrong-tick',lambda n,v:v.read('FRESH_ZOMBIE_SLOTS 2 3 0'))
case('wrong-serial',lambda n,v:v.read('FRESH_ZOMBIE_SLOTS 2 1 1'))
case('lost-authority',lambda n,v:(setattr(n,'trusted',False),v.read('FRESH_ZOMBIE_SLOTS 2 1 0')))
case('lost-held',lambda n,v:(setattr(n,'held',False),v.before_release()))
case('skip-frame',lambda n,v:(v.before_release(),setattr(n,'tick',3),n.begin(v)))
case('mismatched-plant-board',lambda n,v:(v.before_release(),setattr(n,'tick',2),n.begin(v,'0'*32)))
case('mutation-changes-detail',lambda n,v:(nextf(n,v),setattr(n,'change',True),v.commit(n.f(),n.ack(1,1))))
case('mutation-changes-membership',lambda n,v:(nextf(n,v),n.add(11,1,7),v.commit(n.f(),n.ack(1,1))))
case('mutation-ack-gap',lambda n,v:v.commit(n.f(),n.ack(1,2)))
case('cache-detail-changes',lambda n,v:(nextf(n,v),setattr(n,'change',True),v.read('FRESH_ZOMBIE_SLOTS 2 2 0')))
case('post-proof-event',lambda n,v:(n.add(20,0,7),v.read('FRESH_ZOMBIE_SLOTS 2 1 0')))
print(json.dumps(dict(mock_first_party=True,positive_frames=4,negative_count=len(cases),negatives=cases),indent=2))
