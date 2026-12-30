from pathlib import Path
import subprocess,os,json,tempfile,sys
D=Path(__file__).resolve().parent;SDK=D.parents[2]/'tools/avz-next/v2rt'
def frame(t,mode='good'):
 lines=[f'FRAME 9 {t} 1 100 -1 500 6 3 1 0 2 0 0','P 11 47 3 1 300 0','P 22 47 3 8 150 0','ENTITYHP 2 0','PH 11 300','PH 22 -1',
 'PGEOM 2','PG 11 1 140 140','PG 22 0 0 0','PPOS 2','PP 11 1 140 210','PP 22 0 0 0','GCENTERS 54']
 lines += [f'GCEN {r} {c} 1 {137+80*c} {120+85*(r-1)}' if c<=4 else f'GCEN {r} {c} 0 0 0' for r in range(1,7) for c in range(1,10)]
 lines += ['COBS 2','CB 11 1','CB 22 -1','COBSTATE 2','CSTATE 11 37','CSTATE 22 -1','PRIVATEWAVE 1 500','PW 0 0'+' -1'*49,'PRIVATEENTITY 3 0','PE 33 14 5 0 300 0','PE 22 47 2 7 150 0','PE 11 47 2 0 300 0']
 if mode!='old':
  head=f'PRIVATEPLANTS 9 {t} 3';a='PPD 33 1 1 300 1 140 505 1 150 505 60 80 -1 -1';b='PPD 22 0 1 300 1 700 210 1 700 210 140 80 35 99';c='PPD 11 0 1 300 1 140 210 1 140 210 140 80 37 0'
  if mode=='partial':b='PPD 22 0 0 0 0 0 0 0 0 0 0 0 -1 -1'
  if mode=='bad_epoch':head=f'PRIVATEPLANTS 8 {t} 3'
  if mode=='bad_tick':head=f'PRIVATEPLANTS 9 {t-1} 3'
  if mode=='bad_count':head=f'PRIVATEPLANTS 9 {t} 2'
  if mode=='bad_id':a=a.replace('33','34',1)
  if mode=='duplicate_id':b=b.replace('22','33',1)
  if mode=='bad_max':b=b.replace('1 300','0 300',1)
  if mode=='bad_sleep':a=a.replace('33 1','33 2',1)
  if mode=='bad_position':b=b.replace('700 210','4097 210',1)
  if mode=='bad_rect':b=b.replace('140 80','-1 80',1)
  if mode=='noncob_state':a=a.replace('-1 -1','35 10')
  if mode=='bad_state':b=b.replace('35 99','10 99')
  if mode=='bad_cd':b=b.replace('35 99','-1 99')
  if mode=='public_mismatch':c=c.replace('1 300','1 301',1)
  lines += [head,a,b,c]
 return '\n'.join(lines+['END',''])
base={k:v for k,v in os.environ.items() if not k.startswith('PVZ_AVZ2_') and not k.startswith('QA_')}
base.update(PVZ_AVZ2_PRIVATE_COMPAT='1',PVZ_AVZ2_PRIVATE_ENTITIES='1',PVZ_AVZ2_GRID_CENTERS='1',PVZ_AVZ2_ORIGINAL_COORDS='1',PVZ_AVZ2_ORIGINAL_PLANT_LOOKUP='1',PVZ_AVZ2_COBS='1',PVZ_AVZ2_COB_STATE='1')
full=dict(base,PVZ_AVZ2_ORIGINAL_FULL_PLANTS='1',QA_FULL_PLANTS='1')
result={}
for std in ('c++20','c++23'):
 with tempfile.TemporaryDirectory(prefix='avz-full-plants-wire-') as t:
  exe=Path(t)/'trusted';subprocess.run(['g++','-std='+std,'-pedantic-errors','-Werror','-Wall','-Wextra','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(D/'wire.cpp'),'-o',str(exe)],check=True)
  profiles={'explicit':(full,frame(100)+frame(101),True),'partial':(dict(full,QA_PARTIAL_PLANTS='1'),frame(100,'partial')+frame(101,'partial'),True),'old_unselected':(base,frame(100,'old'),True),'old_required':(full,frame(100,'old'),False),'unnegotiated':(base,frame(100),False),'missing_private':(dict(full,PVZ_AVZ2_PRIVATE_COMPAT='0'),frame(100),False),'missing_entities':(dict(full,PVZ_AVZ2_PRIVATE_ENTITIES='0'),frame(100),False),'missing_coords':(dict(full,PVZ_AVZ2_ORIGINAL_COORDS='0'),frame(100),False),'missing_lookup':(dict(full,PVZ_AVZ2_ORIGINAL_PLANT_LOOKUP='0'),frame(100),False)}
  for name in ('bad_epoch','bad_tick','bad_count','bad_id','duplicate_id','bad_max','bad_sleep','bad_position','bad_rect','noncob_state','bad_state','bad_cd','public_mismatch'):profiles[name]=(full,frame(100,name),False)
  result[std]={}
  for label,(env,wire,success) in profiles.items():
   q=subprocess.run([str(exe)],env=env,input=wire,capture_output=True,text=True,timeout=10)
   result[std][label]=dict(code=q.returncode,stdout=q.stdout,stderr=q.stderr)
   assert (q.returncode==0)==success and ('DONE' in q.stdout)==success and 'OP ' not in q.stdout,(label,q.stdout,q.stderr)
   if label=="explicit":
    assert "PRIVATE_CURRENT plant[id=33,row=6,col=1]" in q.stderr and "PUBLIC_CURRENT plant[id=11,row=3,col=1]" in q.stderr and "DETACHED <unbound plant observation>" in q.stderr, q.stderr
 print(std,'3 positive 19 negative',flush=True)
Path(sys.argv[1]).write_text(json.dumps(result,indent=2))
