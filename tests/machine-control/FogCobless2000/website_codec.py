"""Narrow, independently implemented FE static formation exchange.
Format facts verified from jadepeakpoet/pvz-formation-editor public website
codec, domain and tests. No external source is imported or executed.
Supports the exact static fog layout's object types/rows, not every web frame.
Also verifies source-derived native ladder XY attributes for the user's local
read-only pvz-bool replica (actual browser roundtrip proof recorded separately).
"""
from __future__ import annotations
import argparse,dataclasses,json,re
from pathlib import Path
from formation_codec import Cell,Formation,decode

MAIN={10,37,41,42,44}
MUSHROOM={10,42}

def standard_ladder_xy(row,col):
    # Local replica main.js ARRAY_COORD[21] x=80*c, yp=75+85*r;
    # add() uses GetXYP and index.html dLadder has PY=85, side=0.
    if type(row) is not int or type(col) is not int or row not in (1,2,5,6) or not 1<=col<=9:raise ValueError('unsupported ladder grid')
    return 80*col,85*row-10

def to_website(f):
    f.validate()
    if f.scene!=3 or f.rake!=0:raise ValueError('FE exchange supports fog/no rake only')
    out=['1'] # website fog map, different from RFC1437 scene 3
    def add(i,r,c,awake=0,imit=False):
        record=f'{i:X} {r} {c} {awake} 0 {int(imit)} 1 '
        if i==48:
            x,y=standard_ladder_xy(r,c)
            record+=f' 0 {x} {y}'
        out.append(record)
    for i,v in enumerate(f.cells):
        r,c=divmod(i,9);r+=1;c+=1
        if v.base not in (0,1) or v.coffee or v.coffeeImitator:raise ValueError('unsupported FE web layer')
        # The local webpage Save enumerates main, container, shell, then Prop.
        if v.plant is not None:
            if v.plant not in MAIN or (v.plant not in MUSHROOM and not v.awake):raise ValueError('not representable by FE web subset')
            add(v.plant,r,c,awake=int(v.awake and v.plant in MUSHROOM),imit=v.plantImitator)
        if v.base:
            if r not in (3,4):raise ValueError('lily outside pool')
            add(16,r,c,imit=v.baseImitator)
        if v.pumpkin:add(30,r,c,imit=v.pumpkinImitator)
        if v.ladder:
            if r in (3,4) or not v.pumpkin:raise ValueError('unsupported FE ladder cell')
            add(48,r,c) # web object 0x30 is ladder, not main plant
        if r in (3,4) and (v.plant is not None or v.pumpkin) and not v.base:raise ValueError('water plant lacks lily')
    return ','.join(out)

def from_website(code):
    if not isinstance(code,str) or len(code)>4096 or not code.isascii():raise ValueError('bounded FE text required')
    records=code.strip().split(',')
    if not records or records[0]!='1' or len(records)>217:raise ValueError('expected web fog scene 1 and bounded objects')
    cells=[{} for _ in range(54)]
    seen=set()
    for record in records[1:]:
        fields=record.split()
        if len(fields) not in (7,10) or not re.fullmatch('[0-9A-Fa-f]{1,2}',fields[0]) or any(not re.fullmatch('[0-9]',s) for s in fields[1:7]):raise ValueError('malformed FE web object')
        typ=int(fields[0],16);r,c,frame,frame_col,effect,opacity=map(int,fields[1:7])
        if not 1<=r<=6 or not 1<=c<=9 or frame_col!=0 or effect not in (0,1) or opacity!=1 or frame not in (0,1):raise ValueError('unsupported web coordinates/frame/effect/opacity')
        if typ not in MAIN|{16,30,48} or (typ not in MUSHROOM and frame!=0) or (typ==48 and effect):raise ValueError('unsupported web object or animation')
        if len(fields)==10:
            if typ!=48 or fields[7]!='0' or any(not re.fullmatch('[1-9][0-9]{0,2}',s) for s in fields[8:]):raise ValueError('unrepresentable item transform or coordinate')
            if tuple(map(int,fields[8:]))!=standard_ladder_xy(r,c):raise ValueError('nonstandard ladder XY cannot be represented by Toolkit')
        elif typ==48:
            # Compact 7-field input means the native standard grid placement.
            standard_ladder_xy(r,c)
        layer='base' if typ==16 else 'pumpkin' if typ==30 else 'ladder' if typ==48 else 'plant'
        if (r,c,layer) in seen:raise ValueError('duplicate layer')
        seen.add((r,c,layer));v=cells[(r-1)*9+c-1]
        if typ==16:v.update(base=1,baseImitator=bool(effect))
        elif typ==30:v.update(pumpkin=True,pumpkinImitator=bool(effect))
        elif typ==48:v.update(ladder=True)
        else:v.update(plant=typ,plantImitator=bool(effect),awake=bool(frame) if typ in MUSHROOM else True)
    f=Formation(3,0,tuple(Cell(**v) for v in cells)).validate()
    # Fail closed on invalid combinations instead of returning a different array.
    to_website(f)
    return f

def main():
    p=argparse.ArgumentParser(description='Static FE fog formation conversion, no game interaction')
    p.add_argument('direction',choices=['toolkit-to-web','web-to-toolkit']);p.add_argument('input',type=Path);a=p.parse_args();code=a.input.read_text().strip()
    if a.direction=='toolkit-to-web':
        f=decode(code);v=to_website(f);assert from_website(v)==f;print(v)
    else:
        f=from_website(code);v=f.encode();assert decode(v)==f;print(v)
if __name__=='__main__':main()
