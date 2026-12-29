"""Data-only RFC1437 Toolkit array code for QA formation alignment.
Format facts: lmintlcx/pvztoolkit docs/rfc1437.txt (1.0.4, 2024-05-05).
Independent implementation; not Toolkit source. No game process or save writes.
"""
from __future__ import annotations
import argparse,base64,binascii,dataclasses,json,struct,zlib
from pathlib import Path

@dataclasses.dataclass(frozen=True)
class Cell:
    plant:int|None=None
    plantImitator:bool=False
    awake:bool=False
    base:int=0  # 0 none,1 lily,2 pot,3 grave
    baseImitator:bool=False
    pumpkin:bool=False
    pumpkinImitator:bool=False
    coffee:bool=False
    coffeeImitator:bool=False
    ladder:bool=False
    def validate(self):
        if self.plant is None:
            if self.plantImitator or self.awake:raise ValueError('main plant flags without main plant')
        elif type(self.plant) is not int or not 0<=self.plant<=47 or self.plant in (16,30,33,35):raise ValueError('invalid main plant identifier')
        if type(self.base) is not int or self.base not in (0,1,2,3):raise ValueError('invalid base')
        if self.baseImitator and self.base not in (1,2):raise ValueError('imitator without plant base')
        if self.pumpkinImitator and not self.pumpkin:raise ValueError('imitator without pumpkin')
        if self.coffeeImitator and not self.coffee:raise ValueError('imitator without coffee')
        return self
    def to_word(self):
        self.validate()
        return ((0 if self.plant is None else self.plant+1)<<10)|(self.plantImitator<<9)|(self.awake<<8)|(self.base<<6)|(self.baseImitator<<5)|(self.pumpkin<<4)|(self.pumpkinImitator<<3)|(self.coffee<<2)|(self.coffeeImitator<<1)|self.ladder
    @staticmethod
    def from_word(word):
        field=word>>10
        return Cell(None if field==0 else field-1,bool(word&512),bool(word&256),(word>>6)&3,bool(word&32),bool(word&16),bool(word&8),bool(word&4),bool(word&2),bool(word&1)).validate()

@dataclasses.dataclass(frozen=True)
class Formation:
    scene:int
    rake:int
    cells:tuple[Cell,...]
    def validate(self):
        if type(self.scene) is not int or not 0<=self.scene<=5:raise ValueError('unsupported scene')
        rows=6 if self.scene in (2,3) else 5
        if type(self.rake) is not int or not 0<=self.rake<=rows or (rows==6 and self.rake in (3,4)):raise ValueError('invalid rake row')
        if len(self.cells)!=rows*9:raise ValueError('invalid cell count')
        for cell in self.cells:cell.validate()
        return self
    def encode(self):
        self.validate();payload=struct.pack('<'+'H'*len(self.cells),*(c.to_word() for c in self.cells))
        raw=zlib.compress(payload,9)+bytes([(self.rake<<4)|self.scene]);return base64.b64encode(bytes(b^0x54 for b in raw)).decode('ascii')
    def canonical(self):
        return {'format':'rfc1437-layered-v1','coordinateBase':1,'scene':self.scene,'rakeRow':self.rake,'rows':len(self.cells)//9,'cols':9,
                'cells':[dict(row=i//9+1,col=i%9+1,**dataclasses.asdict(c)) for i,c in enumerate(self.cells)]}

def decode(code):
    if not isinstance(code,str) or not code.isascii() or not 8<=len(code)<=176 or any(c.isspace() for c in code):raise ValueError('invalid array code length/characters')
    try:raw=bytes(b^0x54 for b in base64.b64decode(code,altchars=b'-_',validate=True))
    except (ValueError,binascii.Error) as e:raise ValueError('malformed Base64') from e
    if len(raw)<2:raise ValueError('short code')
    s,rs=raw[:-1],raw[-1];scene,rake=rs&15,rs>>4
    if not 0<=scene<=5:raise ValueError('unknown scene')
    maxsize=108 if scene in (2,3) else 90
    try:
        p=zlib.decompressobj();plain=p.decompress(s,maxsize+1)
        if len(plain)!=maxsize or not p.eof or p.unused_data or p.unconsumed_tail:raise ValueError('incorrect compressed cell size/trailing bytes')
    except zlib.error as e:raise ValueError('invalid zlib data') from e
    return Formation(scene,rake,tuple(Cell.from_word(w) for w in struct.unpack('<'+'H'*(maxsize//2),plain))).validate()

def from_fe_board(state):
    """Strict conversion of the sealed, completed FE fixture native readback.
    Toolkit codes are layout data only, never a full saved HP/time/zombie snapshot.
    Reject unsupported layers, active imitater morph and invalid/duplicate cells.
    """
    if state.get('scene',3)!=3 or state.get('cobs',0)!=0:raise ValueError('only the static FE fixture is accepted here')
    cells=[{} for _ in range(54)]
    seen=set()
    for p in state['plants']:
        r,c,t,imit=p['row'],p['col'],p['type'],p['imitator']
        if type(r) is not int or type(c) is not int or not 1<=r<=6 or not 1<=c<=9 or type(t) is not int or t not in (10,16,30,37,41,42,44) or imit not in (-1,48) or p['hp']<=0 or type(p['asleep']) is not bool:raise ValueError('unrepresentable FE plant')
        layer='base' if t==16 else ('pumpkin' if t==30 else 'plant')
        if (r,c,layer) in seen:raise ValueError('duplicate FE layer')
        seen.add((r,c,layer));v=cells[(r-1)*9+c-1]
        if t==16:
            if r not in (3,4):raise ValueError('lily outside water')
            v.update(base=1,baseImitator=imit==48)
        elif t==30:v.update(pumpkin=True,pumpkinImitator=imit==48)
        else:v.update(plant=t,plantImitator=imit==48,awake=not p['asleep'])
    for value in state['ladders']:
        r,c=map(int,value.split(','))
        if not 1<=r<=6 or not 1<=c<=9 or r in (3,4):raise ValueError('unsupported FE ladder grid')
        v=cells[(r-1)*9+c-1]
        if v.get('ladder') or not v.get('pumpkin'):raise ValueError('duplicate ladder or no native shell')
        v['ladder']=True
    for i,v in enumerate(cells):
        if i//9 in (2,3) and (('plant' in v or v.get('pumpkin')) and v.get('base')!=1):raise ValueError('water plant without lily')
    return Formation(3,0,tuple(Cell(**v) for v in cells)).validate()

def main():
    p=argparse.ArgumentParser(description='Read-only RFC1437 formation array decoder/FE readback verification')
    p.add_argument('array_code');p.add_argument('--fe-readback',type=Path,action='append',default=[]);a=p.parse_args()
    f=decode(a.array_code)
    for path in a.fe_readback:
        g=from_fe_board(json.loads(path.read_text()));assert f==g and g.encode()==f.encode(),path
    print(json.dumps(dict(code=f.encode(),formation=f.canonical(),verifiedReadbacks=len(a.fe_readback)),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
