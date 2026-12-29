"""Offline read-only synthetic Pool Endless board prefix reader.
Layout from this branch's Board.SaveToFile/Challenge/Coin/GameObject/
GridItem/LawnMower/Plant and Sexy.Buffer. Little-endian scalar sizes.
Only for sealed QA fixtures, not a general save converter. Never executes game,
writes saves, or infers cause or time of any missing plant.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct

class Reader:
    def __init__(self,path):
        self.data=Path(path).read_bytes()
        self.pos=0
    def skip(self,n):
        if not 0<=n<=len(self.data)-self.pos: raise ValueError("out-of-bounds field")
        self.pos+=n
    def i(self):
        value=struct.unpack_from("<i",self.data,self.pos)[0]
        self.skip(4)
        return value
    def boolean(self):
        value=self.data[self.pos]; self.skip(1)
        if value not in (0,1): raise ValueError("invalid bool")
        return bool(value)
    def count(self,max_value=2000):
        value=self.i()
        if not 0<=value<=max_value: raise ValueError("invalid count")
        return value
    def array(self,dims,width=4):
        lengths=[self.count() for _ in range(dims)]
        self.skip(math.prod(lengths)*width)
    def string(self):
        self.skip(self.count(8000))
    def game_object(self):
        ident=self.i()
        self.skip(4); self.boolean(); self.skip(12)
        row=self.i()
        self.boolean(); self.skip(12)
        return ident,row
    def coin(self):
        self.game_object()
        self.skip(20); self.boolean(); self.skip(12)
        self.boolean(); self.boolean(); self.boolean(); self.skip(8)
        if self.boolean():  # PottedPlantSpec, fixed date/time and integer fields
            self.skip(152); self.array(1)
        self.skip(28)
    def grid_item(self):
        self.boolean(); self.skip(28); self.boolean()
        self.skip(self.count()*12) # MotionTrailFrame records
        self.skip(32)
    def plant(self):
        ident,row=self.game_object()
        self.string(); self.skip(4+1+4)
        seed=self.i(); self.i(); self.boolean() # imitator, on-board
        self.skip(4); self.boolean(); self.skip(8)
        dead=self.boolean()
        self.skip(20); self.boolean(); self.boolean(); self.boolean(); self.skip(8)
        for _ in range(5): # GameConstants.MAX_MAGNET_ITEMS
            if self.boolean(): self.skip(20)
        self.skip(24) # num frames, bungee state, attack rect
        col=self.i(); hp=self.i(); maxhp=self.i()
        self.skip(36); self.boolean(); self.skip(36)
        return dict(id=ident,row=row+1,col=col+1,seed=seed,dead=dead,hp=hp,maxhp=maxhp)
    def parse(self):
        # Board scalar header followed by Challenge.SaveToFile.
        self.i(); scene=self.i(); self.i()
        self.boolean();self.boolean();self.skip(16);self.boolean()
        self.array(2,1);self.skip(4);self.boolean();self.skip(8);self.array(1,1)
        self.skip(20);self.array(1);self.skip(16);self.boolean();self.skip(4)
        stage=self.i();self.skip(4)
        # Board fields, coin list and embedded CursorObject.
        self.skip(20)
        for _ in range(self.count()):self.coin()
        self.skip(8);wave=self.i();self.game_object();self.skip(20)
        self.boolean();self.boolean();self.skip(8);self.boolean();self.skip(4)
        self.boolean();self.boolean();self.skip(32)
        # Fog/look/offset arrays, GridItems, grid square array, mower list.
        self.array(2);self.array(2);self.array(3)
        for _ in range(self.count()):self.grid_item()
        self.array(2);self.array(1,1);self.skip(8);self.array(1);self.array(1)
        self.skip(4);self.boolean();self.boolean();self.skip(16)
        for _ in range(self.count()):self.skip(54)
        # Board timer, mode flags, then full Plant records.
        self.boolean();self.boolean();self.skip(4);self.string()
        tick=self.i()
        self.skip(8);self.boolean();self.boolean();self.skip(12);self.boolean()
        self.skip(4);self.boolean();self.boolean();self.boolean()
        plants=[self.plant() for _ in range(self.count())]
        cobs=[p for p in plants if p["seed"]==47 and not p["dead"]]
        if any(p["seed"] not in (16,47) or not 1<=p["row"]<=6 or not 1<=p["col"]<=9 for p in plants):
            raise ValueError("not the expected synthetic lily/cob-only layout")
        return dict(tick=tick,stage=stage,wave=wave,scene=scene,sha256=hashlib.sha256(self.data).hexdigest(),
                    cobs=sorted(({k:v for k,v in p.items() if k not in ("id","dead","seed")} for p in cobs),
                                key=lambda p:(p["row"],p["col"])))
def main():
    p=argparse.ArgumentParser()
    p.add_argument("file",type=Path)
    a=p.parse_args()
    print(json.dumps(Reader(a.file).parse(),indent=2))
if __name__=="__main__":main()
