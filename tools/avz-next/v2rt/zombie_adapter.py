"""V5 local verified zombie slot adapter: original slot ordering, not stale details."""
import copy
from zombie_ledger import ZombieLedger,Request,need,integer
class VerifiedZombies:
    def __init__(self,host,ask,client,authorize):
        need(callable(authorize),'local zombie source authority required')
        self.h=host;self.ask=ask;self.client=client;self.auth=authorize
        self.board=None;self.epoch=None;self.tick=None;self.cursor=0;self.ack=0;self.serial=0
        self.ledger=None;self.packet=None;self.raw=None;self.cache=None;self.initial=None;self.frame=None;self.bad=False
    def invalidate(self):
        self.bad=True;self.packet=None;self.raw=None;self.cache=None;self.initial=None
        if self.ledger:self.ledger.invalidate()
    def guard(self,fn,*args):
        need(not self.bad,'zombie authority poisoned')
        try:return fn(*args)
        except Exception:self.invalidate();raise
    def journal(self,e,t,cursor):
        self.h._held_remove_state(self.ask,e,t)
        j=self.h._ok(self.ask('avz-debug-zombieslotjournal',e,t,cursor))
        need(set(j)=={'ok','profile','board','epoch','tick','held','event_cursor','events','allocated'} and j['profile']=='native-zombie-slot-source-v1' and j['held'] is True and (j['epoch'],j['tick'])==(e,t),'native zombie source')
        need(type(j['board']) is str and len(j['board'])==32 and all(c in '0123456789abcdef' for c in j['board']) and integer(j['event_cursor']) and type(j['events']) is list and j['event_cursor']==cursor+len(j['events']),'native zombie identity/cursor')
        need(self.auth(self.client,j,e,t) is True,'local zombie authority refused')
        if self.board is not None:need(j['board']==self.board and e==self.epoch,'zombie board epoch changed')
        return j
    def verify(self,q,packet):
        self.h._held_remove_state(self.ask,q.epoch,q.tick)
        return packet is self.packet and self.auth(self.client,self.raw,q.epoch,q.tick) is True
    @staticmethod
    def normalize(rows,extras):
        need(type(rows) is list and len(rows)<=1024 and all(type(x) is dict and type(x.get('detail')) is dict and integer(x.get('id'),0,2**31-1) for x in rows),'zombie complete private detail')
        need(len({x['id'] for x in rows})==len(rows),'duplicate zombie identity')
        need(type(extras) is list and len(extras)==len(rows),'zombie full extras')
        return copy.deepcopy((sorted(rows,key=lambda x:x['id']),sorted(extras,key=lambda x:x[0])))
    def observe(self):
        e,t=self.epoch,self.tick
        private=self.h._ok(self.ask('avz-debug-entities',e,t))
        need(private.get('profile')=='private-avz-entities-v1' and (private.get('epoch'),private.get('tick'))==(e,t),'zombie private observation')
        rows=private['zombies'];extras=self.h._original_zombie_extras(self.h._ok(self.ask('avz-debug-zombieextras',e,t)),self.frame,rows)
        return self.normalize(rows,extras)
    def begin(self,frame,rows,extras,plant_board):
        return self.guard(self._begin,frame,rows,extras,plant_board)
    def _begin(self,f,rows,extras,plant_board):
        e,t=f['epoch'],f['tick'];self.cache=None
        self.raw=self.journal(e,t,self.cursor)
        need(self.raw['board']==plant_board,'plant and zombie board authorities differ')
        if self.ledger is None:
            self.board=self.raw['board'];self.epoch=e
            self.ledger=ZombieLedger(lambda req:self.packet,self.verify,self.board,e)
        self.frame=f;self.tick=t;self.serial=0
        self.initial=self.normalize(rows,extras)
        self.publish([])
    def commit(self,frame,acks):
        return self.guard(self._commit,frame,acks)
    def _commit(self,f,acks):
        need(type(acks) is list and acks and (f['epoch'],f['tick'])==(self.epoch,self.tick),'zombie mutation batch')
        self.cache=None;self.serial=acks[-1]['serial'];self.raw=self.journal(self.epoch,self.tick,self.cursor)
        need(self.observe()==self.initial,'same-tick zombie details/membership changed; SDK only has initial observation')
        self.publish(acks)
    def publish(self,acks):
        raw=self.raw;packet=dict(raw);del packet['ok'];packet['profile']='native-zombie-slot-v1'
        packet['alive']=[{k:p[k] for k in ('id','row','type','fromWave','hp')} for p in self.initial[0]]
        self.packet=packet
        rows=self.ledger.query(Request(self.board,self.epoch,self.tick,self.serial,self.ack+len(acks)),acks)
        self.cursor=raw['event_cursor'];self.ack+=len(acks)
        self.cache=dict(rows=rows,allocated=copy.deepcopy(raw['allocated']))
        self.raw=None;self.packet=None
    def cached(self):
        need(self.cache is not None and not self.ledger.poisoned,'zombie cached observation unavailable')
        j=self.journal(self.epoch,self.tick,self.cursor)
        need(not j['events'] and j['allocated']==self.cache['allocated'] and self.observe()==self.initial,'post-proof zombie state changed')
        return self.cache
    def read(self,line):
        return self.guard(self._read,line)
    def _read(self,line):
        p=line.split()
        need(len(p)==4 and p[0]=='FRESH_ZOMBIE_SLOTS' and all(x.isascii() and x.isdecimal() and len(x)<=20 for x in p[1:]),'zombie slot wire')
        need(tuple(map(int,p[1:]))==(self.epoch,self.tick,self.serial),'zombie stale serial')
        return list(self.cached()['rows'])
    def before_release(self):
        self.guard(self.cached)
        self.cache=None;self.initial=None
