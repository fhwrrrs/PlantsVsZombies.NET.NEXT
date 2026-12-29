"""Strict host JSON-to-wire detailed row coverage, synthetic only."""
import copy,importlib.util,json,pathlib,sys
HERE=pathlib.Path(__file__).resolve().parent;SDK=HERE.parents[2]/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('private_detail_host',SDK/'host.py');host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)
f=dict(epoch=2,tick=10,wave=0,sun=150,rows=6,scene=2,enemiesHidden=False,seeds=[],plants=[],zombies=[])
z=dict(id=8,type=15,row=0,x=1150,hp=270,maxHp=270,age=1,speed=.2,fromWave=0,oneHp=0,twoHp=0)
g=dict(attackAbscissa=-10,attackWidth=40,bulletAbscissa=10,hurtWidth=50,effectiveAttackLeft=1140,effectiveAttackWidth=40,effectiveHurtLeft=1160,effectiveHurtWidth=50)
d=dict(state=15,countdown=1700,slow=0,freeze=321,fixation=0,y=100,rate=.25,geometry=g)
def encode(row):return list(host._encode(f,[],private_entities=([],[row])))[-2]
new=dict(z,detail=d)
assert encode(new)=='PZD 8 15 0 1150 270 270 1 0.2 0 0 0 15 1700 0 321 0 1 100 0.25 1 -10 40 10 50 1140 40 1160 50'
assert encode(z).startswith('PZH ')
assert encode({k:v for k,v in z.items() if k not in ('oneHp','twoHp')}).startswith('PZ ')
assert encode(dict(z,detail={k:None for k in d})).endswith('-1 -1 -1 -1 -1 0 0 -1 0 0 0 0 0 0 0 0 0')
variants={
 'bad_state':dict(d,state=96),'bad_timer':dict(d,slow=-1),'bad_rate':dict(d,rate=1.1),'bool_rate':dict(d,rate=True),
 'bad_y':dict(d,y=float('inf')),'bad_rectangle':dict(d,geometry=dict(g,attackWidth=-1)),
 'unknown_field':dict(d,memoryAddress=1),'missing_field':{k:v for k,v in d.items() if k!='rate'}
}
for k,v in variants.items():
    try:encode(dict(z,detail=v))
    except ValueError:pass
    else:raise AssertionError(k)
for missing in ('oneHp','twoHp'):
    bad=copy.deepcopy(new);del bad[missing]
    try:encode(bad)
    except ValueError:pass
    else:raise AssertionError(missing)
result=dict(valid=4,rejected=len(variants)+2)
print(result)
if len(sys.argv)==2:pathlib.Path(sys.argv[1]).write_text(json.dumps(result,indent=2))
