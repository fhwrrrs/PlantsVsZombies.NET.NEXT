from pathlib import Path
import copy,subprocess,os,json,tempfile,sys
D=Path(__file__).resolve().parent;SDK=D.parents[2]/"tools/avz-next/v2rt"
sys.path.insert(0,str(SDK));import host
def frame(t,mode='good',private=True):
    lines=[f'FRAME 9 {t} 1 100 -1 500 6 3 1 0 0 0 0','GCENTERS 54']
    lines += [f'GCEN {r} {c} 1 {137+80*c} {120+85*(r-1)}' for r in range(1,7) for c in range(1,10)]
    if private:
        lines += ['PRIVATEWAVE 1 500','PW 0 0'+' -1'*49,'PRIVATEENTITY 0 2']
        lines += [f'PZD 101 23 0 1100 3000 3000 10 .2 1 0 0 70 {8-(t-100)} 30 {12-(t-100)} 0 1 80 .5 1 20 80 10 90 1120 80 1110 90','PZD 102 12 1 1100 1000 1000 10 .2 1 0 0 0 0 0 0 0 1 165 .2 1 10 133 20 80 1110 133 1120 80']
    if mode!='old':
        hdr=f'PRIVATEZEXTRAS 9 {t} 2';a='PZX 101 1 154 1 -38 1 -38 1';b='PZX 102 1 115 1 0 1 0 0'
        if mode=='partial':a='PZX 101 0 0 1 -38 1 -38 1'
        if mode=='wrong_epoch':hdr=f'PRIVATEZEXTRAS 8 {t} 2'
        if mode=='wrong_tick':hdr=f'PRIVATEZEXTRAS 9 {t-1} 2'
        if mode=='wrong_count':hdr=f'PRIVATEZEXTRAS 9 {t} 1'
        if mode=='wrong_identity':a=a.replace('101','103')
        if mode=='dup_identity':b=b.replace('102','101')
        if mode=='invalid_height':a=a.replace('154','-1')
        if mode=='invalid_known':a=a.replace('1 154','0 154')
        if mode=='bad_eat':a=a[:-1]+'2'
        if mode=='bad_y':a=a.replace('-38','-4097')
        lines += [hdr,a,b]
    return '\n'.join(lines+['END',''])
base={k:v for k,v in os.environ.items() if not k.startswith('PVZ_AVZ2_') and not k.startswith('QA_')}
base.update(PVZ_AVZ2_PRIVATE_COMPAT='1',PVZ_AVZ2_PRIVATE_ENTITIES='1',PVZ_AVZ2_GRID_CENTERS='1',PVZ_AVZ2_ORIGINAL_COORDS='1',PVZ_AVZ2_ORIGINAL_FULL_ZOMBIES='1')
result={}
for std in ('c++20','c++23'):
    with tempfile.TemporaryDirectory(prefix='avz-original-extras-wire-') as t:
        exe=Path(t)/'trusted';subprocess.run(['g++','-std='+std,'-pedantic-errors','-Werror','-Wall','-Wextra','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(D/'wire.cpp'),'-o',str(exe)],check=True)
        authorized=dict(base,QA_FULL_EXTRAS='1',PVZ_AVZ2_ORIGINAL_ZOMBIE_EXTRAS='1')
        profiles={'explicit':(authorized,frame(100)+frame(101),True),'partial':(dict(authorized,QA_PARTIAL_EXTRAS='1'),frame(100,'partial')+frame(101,'partial'),True),'old_unselected':(base,frame(100,'old'),True),'ordinary_missing':(dict(QA_ORDINARY_DIRECT='1',PATH=os.environ.get('PATH','')), 'FRAME 9 100 1 100 -1 500 6 3 1 0 0 0 0\nEND\n',True),'old_required':(authorized,frame(100,'old'),False),'unnegotiated':(base,frame(100),False),'missing_private':(dict(authorized,PVZ_AVZ2_PRIVATE_COMPAT='0'),frame(100,'good',False),False),'missing_entity':(dict(authorized,PVZ_AVZ2_PRIVATE_ENTITIES='0'),frame(100),False),'missing_fullz':(dict(authorized,PVZ_AVZ2_ORIGINAL_FULL_ZOMBIES='0'),frame(100),False),'missing_coords':(dict(authorized,PVZ_AVZ2_ORIGINAL_COORDS='0'),frame(100),False)}
        for name in ('wrong_epoch','wrong_tick','wrong_count','wrong_identity','dup_identity','invalid_height','invalid_known','bad_eat','bad_y'):profiles[name]=(authorized,frame(100,name),False)
        result[std]={}
        for label,(env,wire,success) in profiles.items():
            q=subprocess.run([str(exe)],env=env,input=wire,capture_output=True,text=True,timeout=10)
            result[std][label]=dict(code=q.returncode,stdout=q.stdout,stderr=q.stderr)
            assert (q.returncode==0)==success and ('DONE' in q.stdout)==success and 'OP ' not in q.stdout,(label,q.stdout,q.stderr)
        print(std,'4 positive/15 negative',flush=True)
f={'epoch':9,'tick':100}
entities=[{'id':101},{'id':102}]
raw=dict(ok=True,profile='private-avz-zombie-extras-v1',epoch=9,tick=100,zombies=[dict(id=101,hurtHeight=154,bulletOrdinate=-38,attackOrdinate=-38,isEat=True),dict(id=102,hurtHeight=115,bulletOrdinate=0,attackOrdinate=0,isEat=False)])
assert host._original_zombie_extras(raw,f,entities)==[(101,1,154,1,-38,1,-38,1),(102,1,115,1,0,1,0,0)]
q=copy.deepcopy(raw);q['zombies'][0]['hurtHeight']=None
assert host._original_zombie_extras(q,f,entities)[0]==(101,0,0,1,-38,1,-38,1)
cases={}
for name,change in [('short',lambda q:q['zombies'].pop()),('epoch',lambda q:q.update(epoch=8)),('tick',lambda q:q.update(tick=99)),('duplicate',lambda q:q['zombies'][1].update(id=101)),('unknown_id',lambda q:q['zombies'][0].update(id=103)),('negative_height',lambda q:q['zombies'][0].update(hurtHeight=-1)),('invalid_y',lambda q:q['zombies'][0].update(bulletOrdinate=-4097)),('integer_eat',lambda q:q['zombies'][0].update(isEat=1)),('unrecognized_profile',lambda q:q.update(profile='other')),('extra_field',lambda q:q['zombies'][0].update(stealth=False)),('missing_field',lambda q:q['zombies'][0].pop('attackOrdinate')),('boolean_id',lambda q:q['zombies'][0].update(id=True))]:
    q=copy.deepcopy(raw);change(q)
    try:host._original_zombie_extras(q,f,entities)
    except ValueError:cases[name]='rejected'
    else:raise AssertionError(name)
scope={'private_avz':True,'private_entities':True,'exact_sync':True,'original_lawn_coordinates':True,'original_full_zombies':True}
for missing in scope:
    opts=dict(scope);opts.pop(missing)
    try:host.run_live(None,None,original_zombie_extras=True,**opts)
    except ValueError:pass
    else:raise AssertionError(missing)
result['host']={'positive':2,'negatives':cases,'profile_negatives':5}
Path(sys.argv[1]).write_text(json.dumps(result,indent=2))
