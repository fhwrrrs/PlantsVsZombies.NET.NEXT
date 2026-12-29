"""Private native history ring. No ordinary CLI or training entry point.

Holds actual native Board.SaveToFile bytes in a new restrictive temporary
directory. C++ receives only synchronous acknowledgement and retained indexes.
"""
from __future__ import annotations
import base64
import collections
import hashlib
import os
from pathlib import Path
import tempfile
class PrivateHistory:
    MAX_NATIVE=2*1024*1024
    MAX_BYTES=256*1024*1024
    def __init__(self,*,byte_limit=MAX_BYTES,viewer=None):
        if not 16<=byte_limit<=self.MAX_BYTES:raise ValueError("private history byte cap")
        self._temp=tempfile.TemporaryDirectory(prefix="pvz-private-history-")
        self.root=Path(self._temp.name);self.root.chmod(0o700)
        self.byte_limit=byte_limit;self.used=0;self.rows=collections.OrderedDict()
        self.active=False;self.configured=False;self.end=0;self.start=0;self.limit=0;self.interval=0;self.last_tick=None
        self.viewer=viewer;self.view_events=[];self.playing=False;self.paused=False;self.play_index=None
    def close(self):
        self.active=False;self.playing=False;self.paused=False;self.rows.clear();self.used=0;self._temp.cleanup()
    def __enter__(self):return self
    def __exit__(self,*_):self.close()
    def _ack(self,ok=True):return int(ok),self.start,self.end
    def _show(self,ask,frame,index):
        if index not in self.rows:return False
        if self.active or self.viewer is None:raise RuntimeError("history viewer requires stopped recording and separately authorized local viewer")
        if len(self.view_events)>=128:raise RuntimeError("private history viewer bound")
        tick,epoch=frame["tick"],frame["epoch"]
        metadata=self.rows[index].copy();path=self.root/f"{index}.dat"
        data=path.read_bytes()
        if len(data)!=metadata["size"] or hashlib.sha256(data).hexdigest().upper()!=metadata["sha256"]:raise ValueError("retained native snapshot changed")
        freeze=ask("avz-debug-freeze",epoch,tick)
        if freeze.get("ok") is not True or freeze.get("frozen") is not True or freeze.get("epoch")!=epoch or freeze.get("tick")!=tick:
            raise RuntimeError("private live freeze refused")
        try:
            proof=self.viewer(index,data,metadata)
            if type(proof) is not dict or proof.get("index")!=index or proof.get("tick")!=metadata["tick"] or proof.get("sha")!=metadata["sha256"] or proof.get("sameSemantic") is not True or proof.get("unique",0)<100 or not isinstance(proof.get("pixelSha256"),str) or len(proof["pixelSha256"])!=64 or set(proof["pixelSha256"].lower())-set("0123456789abcdef"):
                raise RuntimeError("independent native viewer did not verify actual snapshot")
        finally:
            resume=ask("avz-debug-resume",epoch,tick)
            if resume.get("ok") is not True or resume.get("frozen") is not False or resume.get("epoch")!=epoch or resume.get("tick")!=tick or resume.get("sha256")!=freeze.get("sha256") or not all(resume.get(k) is True for k in ("sameBoard","sameEffect","sameBytes")) or resume.get("sameRng") is False:
                raise RuntimeError("private viewer did not return unchanged live scene")
        self.view_events.append(dict(index=index,viewer=proof,live=resume))
        return True
    def command(self,ask,frame,words):
        if len(words)<2 or words[0]!="HISTORY":raise ValueError("invalid private history operation")
        op=words[1];tick=frame["tick"];epoch=frame["epoch"]
        if op=="start":
            if self.configured or len(words)!=5:raise ValueError("private history already configured")
            interval,max_count,index=map(int,words[2:])
            if not 1<=interval<=10000 or not 1<=max_count<=2000 or not 0<=index<=2**31-1:raise ValueError("private history configuration bounds")
            self.interval=interval;self.limit=max_count;self.start=self.end=index;self.configured=self.active=True
            return self._ack()
        if op=="stop":
            if len(words)!=2 or not self.active:raise ValueError("private history not recording")
            self.active=False;return self._ack()
        if op in ("show","play","step","pauseplay","resumeplay","stopplay"):
            if self.viewer is None or self.active or not self.configured:raise ValueError("private playback requires explicitly authorized viewer after recording")
            if op in ("show","play"):
                if len(words)!=3:raise ValueError("private history seek index")
                index=int(words[2]);ok=self._show(ask,frame,index)
                if op=="play" and ok:self.playing=True;self.paused=False;self.play_index=index
                return self._ack(ok)
            if len(words)!=2 or not self.playing:raise ValueError("private history playback state")
            if op=="step":
                if self.paused:return self._ack(False)
                ok=self._show(ask,frame,self.play_index+1)
                if ok:self.play_index+=1
                return self._ack(ok)
            if op=="pauseplay":self.paused=True
            elif op=="resumeplay":self.paused=False
            else:self.playing=False;self.paused=False;self.play_index=None
            return self._ack()
        if op!="capture" or len(words)!=3 or not self.active:raise ValueError("invalid private history capture")
        index=int(words[2])
        if index!=self.end or index>=2**31-1 or (self.last_tick is not None and tick-self.last_tick!=self.interval):raise ValueError("private history cadence/index mismatch")
        status=ask("sync","status")
        if not status.get("held") or status.get("epoch")!=epoch or status.get("tick")!=tick:raise RuntimeError("history lost held tick before capture")
        raw=ask("avz-debug-capture",epoch,tick)
        if raw.get("ok") is not True or raw.get("profile")!="private-avz-history-v1" or raw.get("epoch")!=epoch or raw.get("tick")!=tick:raise RuntimeError("native private snapshot refused")
        data=raw.get("data")
        if type(data) is not str or len(data)>((self.MAX_NATIVE+2)//3)*4:raise ValueError("private history native data size")
        blob=base64.b64decode(data,validate=True)
        if not 16<=len(blob)<=min(self.MAX_NATIVE,self.byte_limit) or len(blob)!=raw.get("size") or hashlib.sha256(blob).hexdigest().upper()!=raw.get("sha256"):raise ValueError("private history checksum/length mismatch")
        status=ask("sync","status")
        if not status.get("held") or status.get("epoch")!=epoch or status.get("tick")!=tick:raise RuntimeError("history lost held tick after capture")
        # Evict before writing, never exceed native byte budget and count.
        while self.rows and (len(self.rows)>=self.limit or self.used+len(blob)>self.byte_limit):
            old,meta=self.rows.popitem(last=False);(self.root/f"{old}.dat").unlink();self.used-=meta["size"]
        path=self.root/f"{index}.dat"
        with open(path,"xb") as f:f.write(blob)
        path.chmod(0o600)
        self.rows[index]={k:raw[k] for k in ("tick","sha256","size","sun","wave","sunflower")}
        self.used+=len(blob);self.end=index+1;self.start=next(iter(self.rows));self.last_tick=tick
        return self._ack()
    def evidence(self):return dict(start=self.start,end=self.end,active=self.active,used=self.used,rows=[dict(index=i,**r) for i,r in self.rows.items()],views=list(self.view_events),playing=self.playing,paused=self.paused)
