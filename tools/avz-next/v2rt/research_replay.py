"""Offline decision replay of ordinary AvZ2 native-wire observations.

This file never launches a game, opens saves, dispatches OPs, reads memory, or
executes a path found in a recording. The selected executable is native code:
use only your own reviewed local --trusted-script (this is not a sandbox).
Wire digests catch corruption, not authenticity or trustworthy game provenance.
"""
from __future__ import annotations
import argparse
import hashlib
import hmac
import io
import importlib.util
import json
import math
import pathlib
import re
import sys
import time

# Both the AvZ1 plan toolkit and this AvZ2 toolkit have a "host.py".
# Bind the Worker from this exact checked-out module even when embedded in a
# combined QA process that has already imported the other one.
def _local_host():
    path=pathlib.Path(__file__).resolve().with_name("host.py")
    candidate=sys.modules.get("host")
    if candidate is not None and getattr(candidate,"__file__",None) and pathlib.Path(candidate.__file__).resolve()==path:
        return candidate
    spec=importlib.util.spec_from_file_location("_pvznext_avz2_wire_host",path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module
_wire=_local_host()
Worker,_operation=_wire.Worker,_wire._operation

FORMAT="PVZ-NEXT-AVZ2-VISIBLE-WIRE"
VERSION=1
MAX_FRAMES=10000
MAX_FILE=32*1024*1024
MAX_LINE=256*1024
MAX_WIRE=128*1024
MAX_RECORDS=1+10+256+256+256+1+108+1+10+1+256+1+256+1+256+1+10+1+54+1+256+256+1
HEADER={"kind":"header","format":FORMAT,"version":VERSION}
RECEIPT=re.compile(r"^[a-zA-Z0-9:-]{1,64}$")

def _require(flag,reason):
    if not flag:raise ValueError(reason)

def _wire_integer(v,lo,hi):
    _require(isinstance(v,str) and len(v)<=20 and v.isascii() and
             (v.isdecimal() or v.startswith("-") and v[1:].isdecimal()),"invalid wire integer")
    n=int(v)
    _require(lo<=n<=hi and str(n)==v,"wire integer out of range/noncanonical")
    return n

def _fields(line,tag,arity):
    fields=line.split(" ")
    _require(len(fields)==arity+1 and fields[0]==tag and all(fields),"invalid "+tag+" record")
    return fields[1:]

def _records(records,max_count):
    _require(type(records) is list and 1<=len(records)<=max_count,"record count bound")
    size=0
    for line in records:
        _require(type(line) is str and 1<=len(line)<=512 and line.isascii() and line.isprintable(),"invalid native wire record")
        size+=len(line)+1
    _require(size<=MAX_WIRE,"native wire payload bound")

class Sequence:
    """Validates only the restricted observed-frame wire, never game's private state."""
    def __init__(self):
        self.epoch=None;self.tick=-1;self.wave=0;self.last=0;self.pending=set();self.done=False

    def input(self,records):
        _records(records,MAX_RECORDS)
        _require(not self.done and records[-1]=="END","missing FRAME END/records after DONE")
        f=_fields(records[0],"FRAME",13)
        epoch=_wire_integer(f[0],0,2**63-1)
        tick=_wire_integer(f[1],0,2**31-1)
        wave=_wire_integer(f[2],0,999)
        _wire_integer(f[3],-1,tick)
        _wire_integer(f[4],-1,1800)
        _wire_integer(f[5],0,2**31-1)
        rows=_wire_integer(f[6],1,6)
        scene=_wire_integer(f[7],-1,5)
        hidden=_wire_integer(f[8],0,1)
        nseed=_wire_integer(f[9],0,10);nplant=_wire_integer(f[10],0,256)
        nzombie=_wire_integer(f[11],0,256);nack=_wire_integer(f[12],0,256)
        _require(self.epoch in (None,epoch) and tick>self.tick and wave>=self.wave,"frame epoch/tick/wave regression")
        _require((not hidden or nzombie==0) and (scene!=3 or hidden),"obscured enemies cannot enter recordings")
        old_count=2+nseed+nplant+nzombie+nack
        _require(len(records)>=old_count,"FRAME record counts do not match")
        cursor=1;slots=set();seed_types={};plants=set();zombies=set();zombie_order=[];plant_order=[];plant_hp={};acks=set()
        for _ in range(nseed):
            r=_fields(records[cursor],"S",4);cursor+=1
            slot=_wire_integer(r[0],1,10);_require(slot not in slots,"duplicate card slot");slots.add(slot)
            seed=_wire_integer(r[1],-1,87);seed_types[slot]=seed;ready=_wire_integer(r[2],0,1)
            _require(seed!=-1 or not ready,"empty card slot claims readiness")
            _wire_integer(r[3],0,2**31-1)
        for _ in range(nplant):
            r=_fields(records[cursor],"P",6);cursor+=1
            pid=_wire_integer(r[0],0,2**31-1);_require(pid not in plants,"duplicate plant id");plants.add(pid);plant_order.append(pid)
            _wire_integer(r[1],0,95);_wire_integer(r[2],1,rows);_wire_integer(r[3],1,9)
            plant_hp[pid]=_wire_integer(r[4],1,2**31-1);_wire_integer(r[5],0,1)
        for _ in range(nzombie):
            r=_fields(records[cursor],"Z",5);cursor+=1
            zid=_wire_integer(r[0],0,2**31-1);_require(zid not in zombies,"duplicate zombie id");zombies.add(zid);zombie_order.append(zid)
            _wire_integer(r[1],0,99);_wire_integer(r[2],1,rows)
            try:x=float(r[3])
            except ValueError:raise ValueError("invalid visible enemy x") from None
            _require(math.isfinite(x) and 0<=x<800 and len(r[3])<=32,"offscreen/invalid visible enemy x")
            _wire_integer(r[4],1,2**31-1)
        for _ in range(nack):
            r=_fields(records[cursor],"R",3);cursor+=1
            rid=_wire_integer(r[0],1,2**63-1);_require(rid in self.pending and rid not in acks,"unmatched/repeated operation receipt")
            acks.add(rid);_require(RECEIPT.fullmatch(r[1]) is not None,"invalid receipt status")
            _wire_integer(r[2],-1,tick)
        if records[cursor].startswith("ITEMS "):
            a=_fields(records[cursor],"ITEMS",2);cursor+=1
            available=_wire_integer(a[0],0,1);count=_wire_integer(a[1],0,108)
            _require(cursor+count<len(records) and (available or not count)
                     and (not available or (not hidden and scene!=3)),"hidden or malformed place-item table")
            cells=set()
            for _ in range(count):
                r=_fields(records[cursor],"I",4);cursor+=1
                k=_wire_integer(r[0],2,3);row=_wire_integer(r[1],1,rows);col=_wire_integer(r[2],1,9)
                value=_wire_integer(r[3],-1,18000)
                _require((k,row,col) not in cells and (value==-1 or k==2 and value>0),"invalid place-item value/cell")
                cells.add((k,row,col))
        if records[cursor].startswith("SEEDCD "):
            a=_fields(records[cursor],"SEEDCD",1);cursor+=1
            count=_wire_integer(a[0],0,10)
            _require(count==nseed and cursor+count<len(records),"seed cooldown table count")
            seen=set()
            for _ in range(count):
                r=_fields(records[cursor],"CD",4);cursor+=1
                slot=_wire_integer(r[0],1,10);active=_wire_integer(r[1],-1,1)
                initial=_wire_integer(r[2],-1,2**31-2);elapsed=_wire_integer(r[3],-1,2**31-2)
                _require(slot in slots and slot not in seen,"unknown/duplicate seed cooldown slot")
                unknown=active==initial==elapsed==-1
                _require(unknown or (active>=0 and initial>=0 and 0<=elapsed<=initial and seed_types[slot]>=0),"invalid seed cooldown values")
                seen.add(slot)
        if records[cursor].startswith("ZDETAIL "):
            count=_wire_integer(_fields(records[cursor],"ZDETAIL",1)[0],0,256);cursor+=1
            _require(count==nzombie and len(records)>=cursor+count+1 and
                     (not count or not hidden and scene!=3),"invalid/hidden zombie detail table")
            for zid in zombie_order:
                r=_fields(records[cursor],"ZD",5);cursor+=1
                _require(_wire_integer(r[0],0,2**31-1)==zid,"detail id must match visible Z row")
                for field in r[1:]:_wire_integer(field,-1,2**31-1)
        if records[cursor].startswith("ZSTATE "):
            count=_wire_integer(_fields(records[cursor],"ZSTATE",1)[0],0,256);cursor+=1
            _require(count==nzombie and len(records)>=cursor+count+1 and
                     (not count or not hidden and scene!=3),"invalid/hidden zombie state table")
            for zid in zombie_order:
                r=_fields(records[cursor],"ZS",5);cursor+=1
                _require(_wire_integer(r[0],0,2**31-1)==zid,"state id must match visible Z row")
                state=_wire_integer(r[2],-1,95);cd=_wire_integer(r[3],-1,110)
                try:y=float(r[1]);rate=float(r[4])
                except ValueError:raise ValueError("invalid observed state float") from None
                _require(len(r[1])<=32 and len(r[4])<=32 and math.isfinite(y) and 0<=y<600
                         and (cd==-1 or state==16) and math.isfinite(rate) and
                         (rate==-1 or state in (16,70) and 0<=rate<=1),"invalid/unsupported state observation")
        if records[cursor].startswith("ZGEOM "):
            count=_wire_integer(_fields(records[cursor],"ZGEOM",1)[0],0,256);cursor+=1
            _require(count==nzombie and len(records)>=cursor+count+1 and
                     (not count or not hidden and scene!=3),"invalid/hidden zombie geometry table")
            for zid in zombie_order:
                r=_fields(records[cursor],"ZG",10);cursor+=1
                _require(_wire_integer(r[0],0,2**31-1)==zid,"geometry id must match visible Z row")
                available=_wire_integer(r[1],0,1)
                for i,value in enumerate(r[2:]):
                    _wire_integer(value,(-4096 if i%2==0 else 0) if available else 0,4096 if available else 0)
        if records[cursor].startswith("REJECT "):
            count=_wire_integer(_fields(records[cursor],"REJECT",1)[0],0,10);cursor+=1
            _require(cursor+count<len(records),"plant reject table count")
            selected={t-48 if t>=48 else t for t in seed_types.values() if t>=0}
            seen=set()
            for _ in range(count):
                kind,cells=_fields(records[cursor],"PR",2);cursor+=1
                kind=_wire_integer(kind,0,47)
                _require(kind in selected and kind not in seen and len(cells)==rows*9 and
                         not set(cells)-set("0123456789ABCD?"),"invalid plant reject cells or selected type")
                seen.add(kind)
        if records[cursor].startswith("GRIDCD "):
            a=_fields(records[cursor],"GRIDCD",2);cursor+=1
            mask=a[0];count=_wire_integer(a[1],0,54)
            _require(len(mask)==9 and not set(mask)-set("01") and count<=rows*9 and cursor+count<len(records),"invalid grid cooldown bound")
            known=set()
            for _ in range(count):
                r=_fields(records[cursor],"GC",4);cursor+=1
                row=_wire_integer(r[0],1,rows);col=_wire_integer(r[1],1,9)
                _require(mask[col-1]=="1" and (row,col) not in known,"hidden/duplicate grid cooldown")
                known.add((row,col));_wire_integer(r[2],0,3000);_wire_integer(r[3],0,18000)
        if records[cursor].startswith("ENTITYHP "):
            a=_fields(records[cursor],"ENTITYHP",2);cursor+=1
            pp,zz=(_wire_integer(v,0,256) for v in a)
            _require(pp==nplant and zz==nzombie and cursor+pp+zz<len(records) and
                     (not zz or not hidden and scene!=3),"invalid entity health table")
            for pid in plant_order:
                r=_fields(records[cursor],"PH",2);cursor+=1
                _require(_wire_integer(r[0],0,2**31-1)==pid,"plant max hp row id mismatch")
                maximum=_wire_integer(r[1],-1,2**31-1)
                _require(maximum==-1 or maximum>=plant_hp[pid],"invalid maximum plant health")
            for zid in zombie_order:
                r=_fields(records[cursor],"ZH",3);cursor+=1
                _require(_wire_integer(r[0],0,2**31-1)==zid,"armor id mismatch")
                _wire_integer(r[1],-1,2**31-1);_wire_integer(r[2],-1,2**31-1)
        _require(cursor==len(records)-1,"unexpected trailing FRAME record")
        self.pending.difference_update(acks)
        self.epoch,self.tick,self.wave=epoch,tick,wave
        return epoch,tick

    def output(self,records):
        _records(records,17)
        _require(not self.done,"records after DONE")
        if records==["DONE"]:
            _require(not self.pending,"DONE with pending operations")
            self.done=True
            return
        _require(records[-1]=="END","missing operation END")
        for line in records[:-1]:
            rid,op,args=_operation(line,self.last)
            normalized="OP "+str(rid)+" "+op+" "+" ".join(map(str,args))
            _require(line==normalized,"noncanonical recorded OP")
            self.last=rid;self.pending.add(rid)
            _require(len(self.pending)<=64,"operation capacity")

def _jsonline(obj):
    return (json.dumps(obj,ensure_ascii=True,separators=(",",":"),allow_nan=False)+"\n").encode("ascii")

def _unique(items):
    out={}
    for k,v in items:
        if k in out:raise ValueError("duplicate JSON key")
        out[k]=v
    return out

def _parse(raw):
    _require(len(raw)<=MAX_LINE and raw.endswith(b"\n"),"unterminated/oversized log record")
    try:obj=json.loads(raw.decode("ascii"),object_pairs_hook=_unique,parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON value")))
    except (UnicodeError,json.JSONDecodeError,RecursionError) as e:raise ValueError("malformed ASCII JSON record") from e
    _require(type(obj) is dict,"log record must be an object")
    return obj

class Recorder:
    """Trace callback. Exclusive new path; failed sessions remain explicitly incomplete."""
    def __init__(self,path):
        self.path=pathlib.Path(path)
        self.stream=self.path.open("xb")
        self.digest=hashlib.sha256();self.bytes=0;self.frames=0;self.seq=Sequence()
        self.staged=None;self.failed=False;self.closed=False
        try:self._write(HEADER,hashed=True)
        except BaseException:self.stream.close();raise

    def _write(self,obj,hashed=False):
        data=_jsonline(obj)
        reserve=512 if hashed else 0
        _require(len(data)<=MAX_LINE and self.bytes+len(data)+reserve<=MAX_FILE,"recording byte limit")
        self.stream.write(data);self.stream.flush()
        self.bytes+=len(data)
        if hashed:self.digest.update(data)

    def __call__(self,event):
        if not isinstance(event,dict) or event.get("kind") not in ("input-wire","output-wire"):return
        if self.closed or self.failed:raise ValueError("recording is closed/failed")
        records=event.get("records")
        try:
            if event["kind"]=="input-wire":
                _require(self.staged is None and self.frames<MAX_FRAMES,"unmatched input or recording frame limit")
                e,t=self.seq.input(records)
                self.staged=(e,t,list(records))
            else:
                _require(self.staged is not None,"output without matching input frame")
                self.seq.output(records)
                e,t,inputs=self.staged
                self._write({"kind":"frame","seq":self.frames+1,"epoch":e,"tick":t,"input":inputs,"output":list(records)},hashed=True)
                self.frames+=1;self.staged=None
        except BaseException:
            self.failed=True
            raise

    def close(self,success=False):
        if self.closed:return self.complete
        self.complete=bool(success and not self.failed and self.staged is None and self.seq.done and self.frames)
        try:
            self._write({"kind":"complete" if self.complete else "incomplete","frames":self.frames,
                         "sha256":self.digest.hexdigest()})
        finally:
            self.closed=True
            self.stream.close()
        return self.complete

def load(path):
    """Validate the whole file before executing the expressly chosen native script."""
    with pathlib.Path(path).open("rb") as stream:
        data=stream.read(MAX_FILE+1)
    _require(len(data)<=MAX_FILE,"recording byte limit")
    stream=io.BytesIO(data);raw=stream.readline(MAX_LINE+1);header=_parse(raw)
    _require(header==HEADER,"unsupported or missing recording header")
    digest=hashlib.sha256(raw);sequence=Sequence();frames=[]
    while True:
        raw=stream.readline(MAX_LINE+1)
        _require(bool(raw),"missing complete footer; interrupted/incomplete recording")
        item=_parse(raw)
        if item.get("kind") in ("complete","incomplete"):
            _require(item.get("kind")=="complete" and set(item)=={"kind","frames","sha256"},
                     "failed/incomplete recording")
            _require(type(item["frames"]) is int and item["frames"]==len(frames) and frames and sequence.done,
                     "incomplete frame sequence")
            _require(type(item["sha256"]) is str and re.fullmatch(r"[0-9a-f]{64}",item["sha256"]) is not None and hmac.compare_digest(digest.hexdigest(),item["sha256"]),"recording digest mismatch")
            _require(not stream.read(1),"trailing data after recording footer")
            return frames
        _require(item.get("kind")=="frame" and set(item)=={"kind","seq","epoch","tick","input","output"},"invalid frame envelope")
        _require(len(frames)<MAX_FRAMES and type(item["seq"]) is int and item["seq"]==len(frames)+1,"frame sequence bound/regression")
        e,t=sequence.input(item["input"])
        _require(type(item["epoch"]) is int and type(item["tick"]) is int and (item["epoch"],item["tick"])==(e,t),"frame envelope cursor mismatch")
        sequence.output(item["output"]);frames.append(item);digest.update(raw)

def replay(path,trusted_script,timeout=180):
    if not isinstance(timeout,(int,float)) or not math.isfinite(timeout) or timeout<=0:raise ValueError("invalid replay timeout")
    frames=load(path)
    deadline=time.monotonic()+timeout
    def needs(prefix):return any(any(r.startswith(prefix+" ") for r in f["input"]) for f in frames)
    needs_grid,needs_state,needs_geometry,needs_reject,needs_health=(needs(name) for name in ("GRIDCD","ZSTATE","ZGEOM","REJECT","ENTITYHP"))
    extension_count=sum((needs_grid,needs_state,needs_geometry,needs_reject,needs_health))
    worker=Worker(trusted_script,grid_cooldown=needs_grid,zombie_state=needs_state,zombie_geometry=needs_geometry,plant_reject=needs_reject,entity_health=needs_health) if extension_count else Worker(trusted_script);last=0;compared=0
    def divergence(f,index,expected,actual):
        return {"ok":False,"framesCompared":compared,"firstMismatch":{"seq":f["seq"],"epoch":f["epoch"],
            "tick":f["tick"],"record":index,"expected":expected,"actual":actual}}
    try:
        ready=worker.line(min(deadline,time.monotonic()+5))
        if extension_count:
            level=(17 if extension_count>1 else 16) if needs_health else 13 if extension_count>1 else 9 if needs_reject else 10 if needs_state else 11 if needs_geometry else 12
            if ready!=f"READY {level}":raise RuntimeError("required playback extension unavailable")
        elif ready not in ("READY 1","READY 2","READY 3","READY 4","READY 6"):raise RuntimeError("native runtime version")
        if ready=="READY 1" and needs("ITEMS"):raise RuntimeError("recording requires place-item capable runtime")
        if not extension_count and ready not in ("READY 3","READY 6") and needs("SEEDCD"):raise RuntimeError("recording requires seed cooldown capable runtime")
        if not extension_count and ready not in ("READY 4","READY 6") and needs("ZDETAIL"):raise RuntimeError("recording requires zombie-detail capable runtime")
        for f in frames:
            end=min(deadline,time.monotonic()+5)
            wanted=f["output"];index=0
            try:
                worker.send(f["input"],end)
                while True:
                    line=worker.line(end)
                    if line in ("END","DONE"):actual=line
                    else:
                        try:rid,op,args=_operation(line,last)
                        except ValueError:return divergence(f,index+1,wanted[index] if index<len(wanted) else None,line)
                        last=rid
                        # Live host traces validated canonical OPs, not user whitespace.
                        actual="OP "+str(rid)+" "+op+" "+" ".join(map(str,args))
                    if index>=len(wanted) or actual!=wanted[index]:
                        return divergence(f,index+1,wanted[index] if index<len(wanted) else None,actual)
                    index+=1
                    if line in ("END","DONE"):break
                    if index>=17:return divergence(f,index+1,None,"operation bound")
                if index!=len(wanted):return divergence(f,index+1,wanted[index],None)
            except (TimeoutError,EOFError,ValueError,OSError) as e:
                return divergence(f,index+1,wanted[index] if index<len(wanted) else None,type(e).__name__+": "+str(e)[:120])
            compared+=1
        return {"ok":True,"framesCompared":compared,"firstMismatch":None}
    finally:worker.close()

def main():
    p=argparse.ArgumentParser(description="Replay an ordinary-visible AvZ2 decision log entirely offline; never starts PvZ or performs recorded actions.")
    p.add_argument("log");p.add_argument("--trusted-script",required=True,help="YOUR locally reviewed/compiled native executable; not a sandbox")
    p.add_argument("--timeout",type=float,default=180)
    a=p.parse_args()
    try:r=replay(a.log,a.trusted_script,a.timeout)
    except (OSError,ValueError,RuntimeError,TimeoutError,EOFError) as e:
        print(json.dumps({"ok":False,"error":str(e)[:300]},ensure_ascii=False));return 2
    print(json.dumps(r,ensure_ascii=False));return 0 if r["ok"] else 1
if __name__=="__main__":sys.exit(main())
