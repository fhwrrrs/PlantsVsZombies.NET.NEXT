"""First-party physical zombie slot ledger, never infer PC slots from compact native order."""
from strict_ledger import need,integer,keys,binding,SlotRejected,Request
import copy
def entity(x):
    return (integer(x['id'],0,2**31-1) and integer(x['row'],0,5) and integer(x['type'],0,95)
            and integer(x['fromWave'],-2**31,2**31-1) and type(x['dead']) is bool and integer(x['hp'],-2**31,2**31-1))
def state(x):return (x['row'],x['type'],x['fromWave'],x['hp'])
class ZombieLedger:
    def __init__(self,source,authorize,board,epoch,*,diagnostic=False):
        need(callable(source) and callable(authorize) and type(board) is str and len(board)==32 and integer(epoch,1),'zombie ledger source authority')
        self.source=source;self.authorize=authorize;self.board=board;self.epoch=epoch
        self.st=dict(seq=0,eventTick=0,used={},seen=set(),free=[],next=0,lastGroup=0,group=None)
        self.tick=-1;self.serial=0;self.last_serial=0;self.ack=0;self.poisoned=False;self.diagnostic=diagnostic
    def invalidate(self):self.poisoned=True;self.st=None
    def event(self,st,x,q):
        need(type(x) is dict and binding(x,self.board,self.epoch) and integer(x.get('seq'),1) and x['seq']==st['seq']+1 and integer(x.get('tick')) and st['eventTick']<=x['tick']<=q.tick,'zombie event identity/sequence')
        need(integer(x.get('count'),0,1024),'zombie capacity/count')
        common='board epoch tick seq kind count'
        seq,kind,count=x['seq'],x.get('kind'),x['count'];st['seq']=seq;st['eventTick']=x['tick'];used=st['used'];g=st['group']
        if kind=='origin':
            need(keys(x,common) and seq==1 and count==0 and not used,'zombie origin not empty');return
        need(seq>1,'zombie origin missing')
        if kind=='release-begin':
            need(keys(x,common+' group ids') and g is None and integer(x['group'],1) and x['group']==st['lastGroup']+1 and count==len(used),'zombie group begin')
            ids=x['ids'];need(type(ids) is list and 1<=len(ids)<=1024 and all(integer(i,0,2**31-1) for i in ids) and len(ids)==len(set(ids)) and set(ids)=={i for i,u in used.items() if u['dead']},'zombie release group membership')
            st['group']=dict(group=x['group'],tick=x['tick'],remaining=ids.copy(),slots=[]);st['lastGroup']=x['group'];return
        if kind=='release-end':
            need(keys(x,common+' group') and g is not None and type(x['group']) is int and x['group']==g['group'] and x['tick']==g['tick'] and not g['remaining'] and count==len(used),'zombie group end')
            st['free'].extend(sorted(g['slots']));st['group']=None;return
        need(keys(x,common+' group id row fromWave type dead hp') and integer(x['group']) and entity(x),'zombie event schema')
        ident=x['id']
        if kind=='allocated':
            need(g is None and x['group']==0 and not x['dead'] and ident not in st['seen'] and count==len(used)+1,'zombie allocation')
            slot=st['free'].pop() if st['free'] else st['next']
            if slot==st['next']:st['next']+=1
            need(integer(slot,0,1023) and st['next']<=1024 and all(u['slot']!=slot for u in used.values()) and len(st['seen'])<1_000_000,'zombie slot capacity/collision')
            used[ident]=dict(slot=slot,dead=False);st['seen'].add(ident)
        elif kind=='dead':
            need(g is None and x['group']==0 and count==len(used) and ident in used and not used[ident]['dead'] and x['dead'],'zombie death')
            # Native type, row, wave and HP can change without allocation. Slot remains original identity.
            used[ident]['dead']=True
        elif kind=='release':
            need(g is not None and x['group']==g['group'] and x['tick']==g['tick'] and g['remaining'] and ident==g['remaining'][0] and count==len(used) and ident in used and used[ident]['dead'] and x['dead'],'zombie release')
            g['remaining'].pop(0);g['slots'].append(used.pop(ident)['slot'])
        else:raise SlotRejected('unknown/invalidation zombie lifecycle event')
    def query(self,q,acks):
        need(not self.poisoned,'zombie authority poisoned')
        try:return self._query(q,acks)
        except Exception:
            self.invalidate();raise
    def _query(self,q,acks):
        need(type(q) is Request and q.board==self.board and q.epoch==self.epoch and all(integer(x) for x in (q.tick,q.serial,q.ack_cursor)),'zombie request binding')
        if q.serial==0:need((self.tick<0 or q.tick==self.tick+1) and q.ack_cursor==self.ack,'zombie every-frame origin')
        else:need(q.tick==self.tick and q.serial>self.last_serial and q.ack_cursor>self.ack,'zombie mutation frame')
        need(type(acks) is list and len(acks)==q.ack_cursor-self.ack and len(acks)<=64,'zombie ack gap')
        last=self.last_serial
        for offset,a in enumerate(acks,1):
            need(keys(a,'board epoch cursor serial tick terminal status') and binding(a,self.board,self.epoch) and integer(a['cursor'],1) and a['cursor']==self.ack+offset and integer(a['serial'],1) and last<a['serial']<=q.serial and a['tick']==q.tick and a['terminal'] is True and type(a['status']) is str and 1<=len(a['status'])<=64 and a['status'] not in ('pending','queued','none'),'zombie ack binding')
            last=a['serial']
        if acks:need(last==q.serial,'zombie ack final')
        packet=self.source(q)
        need(self.authorize(q,packet) is True and keys(packet,'profile board epoch tick held event_cursor events allocated alive') and packet['profile']==('diagnostic-zombie-slot-v1' if self.diagnostic else 'native-zombie-slot-v1') and binding(packet,self.board,self.epoch) and packet['tick']==q.tick and packet['held'] is True,'zombie source authority')
        ev=packet['events'];need(type(ev) is list and len(ev)<=4096 and integer(packet['event_cursor']) and packet['event_cursor']==self.st['seq']+len(ev),'zombie event cursor')
        st=copy.deepcopy(self.st)
        for x in ev:self.event(st,x,q)
        need(st['seq']>=1 and st['group'] is None and st['seq']==packet['event_cursor'],'zombie incomplete batch')
        used=st['used'];alloc=packet['allocated']
        need(type(alloc) is list and len(alloc)==len(used) and len(alloc)<=1024,'zombie physical allocated set')
        snap={}
        for p in alloc:
            need(keys(p,'id row fromWave type dead hp dying headless phase active') and entity(p) and p['id'] not in snap and all(type(p[k]) is bool for k in ('dying','headless','active')) and integer(p['phase'],0,95),'zombie allocated schema')
            need(p['dying']==(p['dead'] or p['phase'] in (1,2,3)) and p['active']==(not p['dead'] and not p['dying']),'explicit zombie phase/active mismatch')
            snap[p['id']]=p
        need({i:p['dead'] for i,p in snap.items()}=={i:u['dead'] for i,u in used.items()},'zombie allocated membership/dead')
        alive=packet['alive'];need(type(alive) is list and len(alive)<=1024,'zombie active set')
        active={}
        for p in alive:
            need(keys(p,'id row fromWave type hp') and entity(dict(p,dead=False)) and p['hp']>0 and p['fromWave']>=0 and p['id'] not in active,'zombie active schema')
            active[p['id']]=state(p)
        # Native phase/active predicate comes from actual IsDeadOrDying, not HP guesses.
        # Independent private projection must agree; native active zero/negative HP or negative wave is refused rather than omitted.
        need(active=={i:state(p) for i,p in snap.items() if p['active']},'zombie active projection differs; phase/HP/fromWave not equivalent')
        self.st=st;self.tick=q.tick;self.serial=q.serial;self.ack=q.ack_cursor;self.last_serial=last
        if self.diagnostic:return {'status':'diagnostic-only','pairs':tuple((i,used[i]['slot']) for i in sorted(active))}
        return tuple([f'FRESH_ZOMBIE_SLOTS_RESULT {q.epoch} {q.tick} {q.serial} {len(active)}']+[f'FZSL {i} {used[i]["slot"]}' for i in sorted(active)])
