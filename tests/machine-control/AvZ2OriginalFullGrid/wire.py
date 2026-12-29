"""Self-authored wire fixtures; all rejected profiles remain fail closed."""
from pathlib import Path
import copy,subprocess,os,json,tempfile,sys,importlib.util
D=Path(__file__).resolve().parent; SDK=D.parents[2]/"tools/avz-next/v2rt"
sys.path.insert(0,str(SDK));import host
def public():
    return [f'GCEN {r} {c} 1 {137+80*c} {120+85*(r-1)}' if c<=3 else f'GCEN {r} {c} 0 0 0' for r in range(1,7) for c in range(1,10)]
def frame(mode,private=True):
    lines=['FRAME 9 100 1 100 -1 500 6 3 1 0 0 0 0','GCENTERS 54',*public()]
    if private:lines+=['PRIVATEWAVE 1 500','PW 0 0'+' -1'*49]
    if mode!='old':
        grid=[f'PGCEN {r} {c} {137+80*c} {120+85*(r-1)}' for r in range(1,7) for c in range(1,10)]
        head='PRIVATEGRID 9 100 54'
        if mode=='wrong_count':head='PRIVATEGRID 9 100 53'
        if mode=='wrong_epoch':head='PRIVATEGRID 8 100 54'
        if mode=='wrong_tick':head='PRIVATEGRID 9 99 54'
        if mode=='duplicate':grid[-1]=grid[-2]
        if mode=='wrong_width':grid[-1]='PGCEN 6 9 858 545'
        if mode=='public_mismatch':grid[0]='PGCEN 1 1 217 121'
        lines+=[head,*grid]
        if mode=='extra_record':lines+=['PGCEN 6 9 857 545']
    return '\n'.join(lines+['END',''])
base={k:v for k,v in os.environ.items() if not k.startswith('PVZ_AVZ2_') and k!='QA_FULL_GRID'}
base.update(PVZ_AVZ2_PRIVATE_COMPAT='1',PVZ_AVZ2_GRID_CENTERS='1',PVZ_AVZ2_ORIGINAL_COORDS='1')
result={}
for std in ('c++20','c++23'):
    with tempfile.TemporaryDirectory(prefix='avz-original-grid-wire-') as t:
        exe=Path(t)/'trusted';subprocess.run(['g++','-std='+std,'-pedantic-errors','-Werror','-Wall','-Wextra','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(D/'wire.cpp'),'-o',str(exe)],check=True)
        authorized=dict(base,QA_FULL_GRID='1',PVZ_AVZ2_ORIGINAL_FULL_GRID='1')
        profiles={'explicit':(authorized,frame('good'),True),'unselected_hidden':(base,frame('old'),True),'old':(authorized,frame('old'),False),'unnegotiated':(base,frame('good'),False),'missing_private':(dict(authorized,PVZ_AVZ2_PRIVATE_COMPAT='0'),frame('good',False),False),'missing_coordinates':(dict(authorized,PVZ_AVZ2_ORIGINAL_COORDS='0'),frame('good'),False)}
        for name in ('wrong_count','wrong_epoch','wrong_tick','duplicate','wrong_width','public_mismatch','extra_record'):profiles[name]=(authorized,frame(name),False)
        result[std]={}
        for label,(env,wire,success) in profiles.items():
            q=subprocess.run([str(exe)],env=env,input=wire,capture_output=True,text=True,timeout=10)
            result[std][label]=dict(code=q.returncode,stdout=q.stdout,stderr=q.stderr)
            assert (q.returncode==0)==success and ('DONE' in q.stdout)==success and 'OP ' not in q.stdout,(label,q.stdout,q.stderr)
        print(std,'2 positive 11 negative',flush=True)
# Independent host schema/schema-negotiation cases.
f=dict(epoch=9,tick=100,rows=6,plantGeometry=True,gridCenters=[dict(row=r,col=c,x=137+80*c if c<=3 else None,y=120+85*(r-1) if c<=3 else None) for r in range(1,7) for c in range(1,10)])
raw=dict(ok=True,profile='private-avz-grid-v1',epoch=9,tick=100,rows=6,centers=[dict(row=r,col=c,x=137+80*c,y=120+85*(r-1)) for r in range(1,7) for c in range(1,10)])
assert len(host._original_full_grid(raw,f))==54
cases={}
for name,change in [('short',lambda q:q['centers'].pop()),('epoch',lambda q:q.update(epoch=8)),('tick',lambda q:q.update(tick=99)),('duplicate',lambda q:q['centers'].__setitem__(53,q['centers'][52])),('public_mismatch',lambda q:q['centers'][0].update(y=121)),('width',lambda q:q['centers'][53].update(x=858)),('nonnull',lambda q:q['centers'][53].update(x=None)),('unrecognized_profile',lambda q:q.update(profile='other')),('extra_field',lambda q:q.update(zombies=[])),('boolean',lambda q:q['centers'][0].update(row=True))]:
    q=copy.deepcopy(raw);change(q)
    try:host._original_full_grid(q,f)
    except ValueError:cases[name]='rejected'
    else:raise AssertionError(name)
for opts in ({},{'private_avz':True},{'exact_sync':True},{'original_lawn_coordinates':True},{'private_avz':True,'exact_sync':True}):
    try:host.run_live(None,None,original_full_grid=True,**opts)
    except ValueError:pass
    else:raise AssertionError(opts)
result['host']={'positive':True,'negatives':cases,'profile_negatives':5}
Path(sys.argv[1]).write_text(json.dumps(result,indent=2))
