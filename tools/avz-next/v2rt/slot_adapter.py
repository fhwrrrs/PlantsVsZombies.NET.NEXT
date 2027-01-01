"""Strict V4 local host adapter. No launch/remote input; caller must own verified local game transport."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from strict_ledger import StrictLedger,Request,SlotRejected,need,integer
class VerifiedSlots:
    def __init__(self,host,ask,client,authorize):
        need(callable(authorize),'explicit local native transport authority required')
        self.h=host;self.ask=ask;self.client=client;self.auth=authorize
        self.board=None;self.epoch=None;self.tick=None;self.cursor=0;self.ack=0;self.serial=0;self.last_gid=0
        self.ledger=None;self.proof=None;self._raw=None;self._packet=None;self.bad=False
    def invalidate(self):
        self.bad=True;self.proof=None;self._raw=None;self._packet=None
        if self.ledger:self.ledger.invalidate()
    def _guard(self,fn,*args):
        need(not self.bad,'slot authority poisoned')
        try:return fn(*args)
        except Exception:
            self.invalidate();raise
    def _journal(self,e,t,cursor):
        self.h._held_remove_state(self.ask,e,t)
        q=self.h._ok(self.ask('avz-debug-slotjournal',e,t,cursor))
        need(set(q)=={'ok','profile','board','epoch','tick','held','event_cursor','events','allocated'} and q['profile']=='native-slot-source-v2' and q['held'] is True and (q['epoch'],q['tick'])==(e,t),'native journal V4 profile')
        need(type(q['board']) is str and len(q['board'])==32 and all(c in '0123456789abcdef' for c in q['board']),'native board identity')
        need(integer(q['event_cursor']) and type(q['events']) is list and q['event_cursor']==cursor+len(q['events']),'native journal cursor')
        need(self.auth(self.client,q,e,t) is True,'independent local native authority refused')
        if self.board is not None:need(q['board']==self.board and e==self.epoch,'native board epoch changed')
        return q
    def _verify(self,req,packet):
        self.h._held_remove_state(self.ask,req.epoch,req.tick)
        return packet is self._packet and self.auth(self.client,self._raw,req.epoch,req.tick) is True
    def begin(self,frame):
        return self._guard(self._begin,frame)
    def _begin(self,f):
        e,t=f['epoch'],f['tick'];self.proof=None
        self._raw=self._journal(e,t,self.cursor)
        if self.ledger is None:
            self.board=self._raw['board'];self.epoch=e
            self.ledger=StrictLedger(lambda req:self._packet,self.board,e,authorize_native=self._verify)
        self.tick=t;self.serial=0
        self._publish(f,[],self._raw)
    def commit(self,frame,prefix,pending):
        return self._guard(self._commit,frame,prefix,pending)
    def _commit(self,f,prefix,pending):
        need(prefix and len(prefix)<=16 and (f['epoch'],f['tick'])==(self.epoch,self.tick),'held ordinary batch')
        self.proof=None
        acks=[];receipts={};last=self.serial;last_gid=self.last_gid
        for rid,op,args in prefix:
            need(op in ('card','shovel','cardany','coffeeid') and rid>last and rid in pending,'unproved mutation')
            gid,verb=pending[rid];need(verb==op and integer(gid,1) and gid>last_gid,'duplicate/reordered native game receipt')
            a=self.h._ok(self.ask('ack',gid));status=a.get('result')
            need(type(a.get('id')) is int and a['id']==gid and type(a.get('observedTick')) is int and a['observedTick']==self.tick and type(status) is str and status not in ('pending','queued','none'),'native terminal action ack')
            receipts[gid]=a.copy()
            last=rid;last_gid=gid
            acks.append(dict(board=self.board,epoch=self.epoch,cursor=self.ack+len(acks)+1,serial=rid,tick=self.tick,terminal=True,status=status))
        fresh={}
        def verified_ask(*args):
            q=self.ask(*args)
            if args[0]=='ack':
                need(args[1] in receipts and q==receipts[args[1]],'native terminal ack changed between validations')
            return q
        legality=self.h._strict_legality_rows(verified_ask,f,prefix,pending,observed=fresh)
        self.serial=last;self.last_gid=last_gid
        self._raw=self._journal(self.epoch,self.tick,self.cursor)
        self._publish(fresh,acks,self._raw,legality)
        return [a.copy() for a in acks]
    def _publish(self,f,acks,raw,legality=None):
        e,t=self.epoch,self.tick
        entities=self.h._ok(self.ask('avz-debug-entities',e,t));details=self.h._ok(self.ask('avz-debug-plantdetails',e,t))
        need(entities.get('profile')=='private-avz-entities-v1' and (entities.get('epoch'),entities.get('tick'))==(e,t),'private live entity source')
        entries=entities['plants'];details_rows=self.h._original_full_plants(details,f,entries)
        need([x['id'] for x in entries]==[x['id'] for x in details['plants']],'private living order mismatch')
        select=lambda p:{k:p[k] for k in ('id','row','col','type','hp')}
        packet=dict(raw);del packet['ok'];packet['profile']='native-slot-v1'
        packet.update(serial=self.serial,ack_cursor=self.ack+len(acks),acks=acks,alive=[select(p) for p in entries],details=[select(p) for p in details['plants']])
        self._packet=packet
        fsls=self.ledger.query(Request(self.board,e,t,self.serial,self.ack+len(acks)))
        fp=[f'FRESH_PLANTS_RESULT {e} {t} {self.serial} {len(entries)}']
        for ent,dt in zip(entries,details_rows,strict=True):
            ident,asleep,hasMax,maxHp,*rest=dt
            line=(ident,ent['type'],ent['row'],ent['col'],ent['hp'],asleep,maxHp if hasMax else -1,*rest)
            need(len(line)==17,'FP row width');fp.append('FP '+' '.join(map(str,line)))
        slots=dict(tuple(map(int,x.split()[1:])) for x in fsls[1:])
        certified=dict(epoch=e,tick=t,complete=True,entries=[(p['id'],slots[p['id']],p['type'],p['row']+1,p['col']+1) for p in entries])
        self.cursor=raw['event_cursor'];self.ack+=len(acks)
        self.proof=dict(fp=tuple(fp),fsl=tuple(fsls),legality=tuple(legality) if legality is not None else None,certified=certified,allocated=raw['allocated'])
        self._packet=None;self._raw=None
    def _cached(self):
        need(self.proof is not None and self.ledger is not None and not self.ledger.poisoned,'slot proof unavailable')
        q=self._journal(self.epoch,self.tick,self.cursor)
        need(not q['events'] and q['allocated']==self.proof['allocated'],'post-proof native slot mutation')
        return self.proof
    def read(self,line):
        return self._guard(self._read,line)
    def _read(self,line):
        parts=line.split()
        need(len(parts)==4 and parts[0] in ('FRESH_PLANTS','FRESH_PLANT_SLOTS','FRESH_LEGALITY') and all(x.isdecimal() and x.isascii() and len(x)<=20 for x in parts[1:]),'invalid strict query')
        need(tuple(map(int,parts[1:]))==(self.epoch,self.tick,self.serial),'strict stale serial/tick')
        proof=self._cached()
        rows=proof[{'FRESH_PLANTS':'fp','FRESH_PLANT_SLOTS':'fsl','FRESH_LEGALITY':'legality'}[parts[0]]]
        need(rows is not None,'legality query before any ordinary action')
        return list(rows)
    def certified(self):
        return self._guard(lambda:self._cached()['certified'])
    def before_release(self):
        self._guard(self._cached)
        self.proof=None
