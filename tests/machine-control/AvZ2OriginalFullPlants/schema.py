"""Strict independent host raw detail/identity schema before the SDK integration."""
from pathlib import Path
import copy,sys,json
D=Path(__file__).resolve().parent;SDK=D.parents[2]/"tools/avz-next/v2rt";sys.path.insert(0,str(SDK));import host
base=[dict(id=1,type=47,row=2,col=7,hp=150),dict(id=2,type=0,row=4,col=0,hp=300)]
f=dict(epoch=9,tick=100,rows=6,plants=[dict(id=1,type=47,row=3,col=8,hp=150,asleep=False,maxHp=None,position=None,geometry=None,cobState=None,cobStateCountdown=None)])
raw=dict(ok=True,profile='private-avz-plant-details-v1',epoch=9,tick=100,plants=[dict(**base[0],asleep=False,maxHp=300,position=dict(x=700,y=200),defense=dict(left=700,top=200,width=140,height=80),state=35,stateCountdown=99),dict(**base[1],asleep=False,maxHp=300,position=dict(x=140,y=420),defense=dict(left=150,top=420,width=60,height=80),state=None,stateCountdown=None)])
rows=host._original_full_plants(raw,f,base)
assert rows==[(1,0,1,300,1,700,200,1,700,200,140,80,35,99),(2,0,1,300,1,140,420,1,150,420,60,80,-1,-1)]
q=copy.deepcopy(raw);q['plants'][0].update(maxHp=None,position=None,defense=None,state=None,stateCountdown=None)
assert host._original_full_plants(q,f,base)[0]==(1,0,0,0,0,0,0,0,0,0,0,0,-1,-1)
tests={}
for name,change in [('short',lambda q:q['plants'].pop()),('epoch',lambda q:q.update(epoch=8)),('tick',lambda q:q.update(tick=99)),('duplicate',lambda q:q['plants'][1].update(**base[0])),('unknown_id',lambda q:q['plants'][0].update(id=3)),('wrong_hp',lambda q:q['plants'][0].update(hp=151)),('wrong_col',lambda q:q['plants'][0].update(col=8)),('negative_max',lambda q:q['plants'][0].update(maxHp=-1)),('bad_sleep',lambda q:q['plants'][0].update(asleep=0)),('invalid_y',lambda q:q['plants'][0]['position'].update(y=4097)),('invalid_width',lambda q:q['plants'][0]['defense'].update(width=-1)),('noncob_state',lambda q:q['plants'][1].update(state=35)),('unknown_state',lambda q:q['plants'][0].update(state=10)),('unknown_state_countdown',lambda q:q['plants'][1].update(stateCountdown=10)),('unrecognized_profile',lambda q:q.update(profile='other')),('extra_field',lambda q:q['plants'][0].update(ready=True)),('missing_field',lambda q:q['plants'][0].pop('defense')),('boolean_id',lambda q:q['plants'][0].update(id=True))]:
    q=copy.deepcopy(raw);change(q)
    try:host._original_full_plants(q,f,base)
    except ValueError:tests[name]='rejected'
    else:raise AssertionError(name)
for name,update in [('public_id',{'id':3}),('public_hp',{'hp':151}),('public_max',{'maxHp':301}),('public_geometry',{'geometry':{'effectiveDefenseLeft':699,'effectiveDefenseWidth':140}}),('public_cobstate',{'cobState':36})]:
    z=copy.deepcopy(f);z['plants'][0].update(update)
    try:host._original_full_plants(raw,z,base)
    except ValueError:tests[name]='rejected'
    else:raise AssertionError(name)
Path(sys.argv[1]).write_text(json.dumps(dict(positive=2,negative=tests),indent=2));print('FULL PLANT HOST schema 2 positive',len(tests),'negative')
