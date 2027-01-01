"""Strict plant slot ledger contract. No game launch or automatic native source.
Only the privileged host that owns an audited game transport may bind a source.
Replay/mock test results are diagnostic receipts, never a native capability.
"""
from dataclasses import dataclass
from typing import Callable
import copy

class SlotRejected(RuntimeError): pass
def need(ok,msg):
    if not ok:raise SlotRejected(msg)
def integer(x,lo=0,hi=2**63-1):return type(x) is int and lo<=x<=hi
def keys(x,k):return type(x) is dict and set(x)==set(k.split())
def base(e):
    return all(integer(e[k],0,limit) for k,limit in [('id',2**31-1),('type',95),('row',5),('col',8)])
def binding(e,b,ep):
    return e.get('board')==b and type(e.get('epoch')) is int and e['epoch']==ep
@dataclass(frozen=True)
class Request:
    board:str
    epoch:int
    tick:int
    serial:int
    ack_cursor:int

class StrictLedger:
    """Internal host-only state, fail closed and permanently poison on any failure."""
    def __init__(self,read_native:Callable,board:str,epoch:int,*,diagnostic=False,authorize_native=None):
        need(callable(read_native) and type(board) is str and 8<=len(board)<=128 and integer(epoch,1), 'authority binding')
        need(type(diagnostic) is bool,'diagnostic flag')
        self._read=read_native;self._board=board;self._epoch=epoch;self._diagnostic=diagnostic
        self._authorize=authorize_native
        self._poison=False;self._state=dict(seq=0,eventTick=0,used={},free=[],next=0,seen=set(),lastGroup=0,group=None)
        self._tick=-1;self._serial=0;self._ack=0;self._historySerial=0
    def invalidate(self):
        self._state=None;self._poison=True
    @property
    def poisoned(self):return self._poison
    @property
    def diagnostic(self):return self._diagnostic
    def _fail(self,msg):
        self._state=None;self._poison=True
        raise SlotRejected(msg)
    def query(self,req):
        if self._poison:raise SlotRejected('permanently poisoned')
        try:return self._query(req)
        except Exception as e:self._fail(str(e))
    def _event(self,st,e,request):
        need(type(e) is dict and binding(e,self._board,self._epoch),'event board/epoch')
        need(integer(e.get('seq'),1) and e['seq']==st['seq']+1 and integer(e.get('tick')) and st['eventTick']<=e['tick']<=request.tick,'event order/tick')
        need(integer(e.get('count'),0,1024),'event count')
        seq,kind,count=e['seq'],e.get('kind'),e['count'];st['seq']=seq;st['eventTick']=e['tick'];used=st['used'];group=st['group']
        common='board epoch tick seq kind count'
        if kind=='origin':
            need(keys(e,common) and seq==1 and count==0 and not used,'origin must be exact empty board')
            return
        need(seq>1,'missing origin')
        if kind=='release-begin':
            need(keys(e,common+' group ids'),'begin schema')
            ids,g=e['ids'],e['group']
            need(group is None and integer(g,1) and g==st['lastGroup']+1 and count==len(used),'group begin')
            need(type(ids) is list and 1<=len(ids)<=1024 and all(integer(x,0,2**31-1) for x in ids),'group ids')
            need(len(ids)==len(set(ids)) and set(ids)=={i for i,u in used.items() if u['dead']},'group dead set')
            st['group']=dict(g=g,remaining=ids.copy(),slots=[],tick=e['tick']);st['lastGroup']=g
            return
        if kind=='release-end':
            need(keys(e,common+' group') and group is not None and type(e['group']) is int and e['group']==group['g'] and e['tick']==group['tick'] and not group['remaining'] and count==len(used),'group end')
            st['free'].extend(sorted(group['slots']));st['group']=None;return
        need(keys(e,common+' group id row col type dead squished hp') and base(e) and type(e['dead']) is bool and type(e['squished']) is bool and integer(e['hp'],-2**31,2**31-1) and integer(e['group']), 'entity event schema')
        ident=e['id'];state=(e['row'],e['col'],e['type'])
        if kind=='allocated':
            need(group is None and e['group']==0 and ident not in st['seen'] and not e['dead'] and not e['squished'] and e['hp']>0 and count==len(used)+1,'allocation')
            slot=st['free'].pop() if st['free'] else st['next']
            if slot==st['next']:st['next']+=1
            need(integer(slot,0,1023) and st['next']<=1024 and all(u['slot']!=slot for u in used.values()),'slot capacity/collision')
            need(len(st['seen'])<1_000_000,'event history capacity')
            st['seen'].add(ident);used[ident]=dict(slot=slot,dead=False,squished=False,state=state)
        elif kind=='dead':
            need(group is None and e['group']==0 and count==len(used) and ident in used and not used[ident]['dead'] and e['dead'] and e['squished']==used[ident]['squished'] and state==used[ident]['state'],'death')
            used[ident]['dead']=True
        elif kind=='squished':
            need(group is None and e['group']==0 and count==len(used) and ident in used and not used[ident]['dead'] and not used[ident]['squished'] and not e['dead'] and e['squished'] and state==used[ident]['state'],'squished transition')
            used[ident]['squished']=True
        elif kind=='release':
            need(group is not None and e['group']==group['g'] and e['tick']==group['tick'] and group['remaining'] and ident==group['remaining'][0] and count==len(used) and ident in used and used[ident]['dead'] and e['dead'] and e['squished']==used[ident]['squished'] and state==used[ident]['state'],'release')
            group['remaining'].pop(0);group['slots'].append(used.pop(ident)['slot'])
        else:raise SlotRejected('unknown or invalidating event')
    def _query(self,req):
        need(type(req) is Request and req.board==self._board and type(req.epoch) is int and req.epoch==self._epoch and all(integer(x) for x in (req.tick,req.serial,req.ack_cursor)),'request binding')
        need(req.tick>=self._tick and req.ack_cursor>=self._ack,'request regressed')
        if self._tick<0:need(req.serial==0 and req.ack_cursor==0,'first held query must precede actions')
        if req.serial==0:
            need((self._tick<0 or req.tick==self._tick+1) and req.ack_cursor==self._ack,'must initialize every held tick before mutation')
        else:
            need(req.tick==self._tick and req.serial>self._historySerial and req.ack_cursor>self._ack,'must account mutation during initialized held tick')
        # No verifier exists for V2 recorded logs. Privileged host must independently
        # validate current board/cursor capability from its own native pipe.
        if not self._diagnostic:need(callable(self._authorize),'no production native authority')
        x=self._read(req)
        if not self._diagnostic:
            need(self._authorize(req,x) is True,'native transport authority refused')
        need(keys(x,'profile board epoch tick serial ack_cursor event_cursor held events allocated alive details acks') and x['profile']==('diagnostic-slot-v1' if self._diagnostic else 'native-slot-v1') and binding(x,self._board,self._epoch),'read authority/profile')
        need(x['held'] is True and type(x['tick']) is int and x['tick']==req.tick and type(x['serial']) is int and x['serial']==req.serial and type(x['ack_cursor']) is int and x['ack_cursor']==req.ack_cursor,'held query binding')
        acks=x['acks'];need(type(acks) is list and len(acks)<=64 and len(acks)==req.ack_cursor-self._ack,'ack gap')
        prevSerial=self._historySerial
        for offset,a in enumerate(acks,1):
            need(keys(a,'board epoch cursor serial tick terminal status') and binding(a,self._board,self._epoch) and a['terminal'] is True and integer(a['tick']) and a['tick']==req.tick and integer(a['cursor'],1) and a['cursor']==self._ack+offset and integer(a['serial'],1) and prevSerial<a['serial']<=req.serial,'ack binding')
            status=a['status'];need(type(status) is str and 1<=len(status)<=64 and status not in ('none','queued','pending') and all(c.isascii() and (c.isalnum() or c in ':-') for c in status),'ack terminal status')
            prevSerial=a['serial']
        if acks:need(prevSerial==req.serial,'last ack serial mismatch')
        events=x['events'];need(type(events) is list and len(events)<=4096 and integer(x['event_cursor']) and x['event_cursor']==self._state['seq']+len(events),'event cursor')
        # Full ledger checkpoint is tentative. Any error destroys state; no stale FSL survives.
        st=copy.deepcopy(self._state)
        for e in events:self._event(st,e,req)
        need(st['seq']>=1 and st['group'] is None and st['seq']==x['event_cursor'],'incomplete event batch')
        used=st['used']
        alloc=x['allocated'];need(type(alloc) is list and len(alloc)==len(used) and len(alloc)<=1024,'allocated length')
        actual={};allocatedHp={}
        for e in alloc:
            need(keys(e,'id row col type dead squished hp') and base(e) and type(e['dead']) is bool and type(e['squished']) is bool and integer(e['hp'],-2**31,2**31-1) and e['id'] not in actual,'allocated schema')
            need(e['dead'] or e['squished'] or e['hp']>0,'nondead nonsquished zero-health is not proved')
            actual[e['id']]=((e['row'],e['col'],e['type']),e['dead'],e['squished'])
            allocatedHp[e['id']]=e['hp']
        need(actual=={ident:(u['state'],u['dead'],u['squished']) for ident,u in used.items()},'allocated membership/dead mismatch')
        def active(rows):
            need(type(rows) is list and len(rows)<=1024,'active length');r={}
            for e in rows:
                need(keys(e,'id row col type hp') and base(e) and integer(e['hp'],1,2**31-1) and e['id'] not in r,'active schema')
                r[e['id']]=((e['row'],e['col'],e['type']),e['hp'])
            return r
        vivo=active(x['alive']);detail=active(x['details']);need(vivo==detail,'independent active view mismatch')
        need({i:s for i,(s,h) in vivo.items()}=={i:u['state'] for i,u in used.items() if not u['dead'] and not u['squished']},'active membership mismatch')
        need(all(h==allocatedHp[i] for i,(s,h) in vivo.items()),'allocated/live hp mismatch')
        slots=tuple(sorted((i,used[i]['slot']) for i in vivo))
        self._state=st;self._tick=req.tick;self._serial=req.serial;self._ack=req.ack_cursor;self._historySerial=prevSerial
        if self._diagnostic:return {'status':'diagnostic-only','pairs':slots,'serial':req.serial,'epoch':req.epoch,'tick':req.tick}
        # This branch requires a genuinely native source supplied by the trusted host, unavailable in V2 recordings.
        return tuple([f'FRESH_PLANT_SLOTS_RESULT {req.epoch} {req.tick} {req.serial} {len(slots)}']+[f'FSL {i} {slot}' for i,slot in slots])
