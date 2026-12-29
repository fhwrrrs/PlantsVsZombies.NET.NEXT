import os
from pathlib import Path
import sys,subprocess,tempfile,json,os,importlib.util
D=Path(__file__).resolve().parent;SDK=Path(os.environ.get('PVZ_LEGACY_SDK_ROOT',str(D.parent/'v2rt' if (D.parent/'v2rt').is_dir() else D/'sdk56/tools/avz-next/v2rt')))
env={k:v for k,v in os.environ.items() if not k.startswith('PVZ_AVZ2_')}
env.update(PVZ_AVZ2_BOARD_KEYS='1',PVZ_AVZ2_FIGHT_HOOKS='1',PVZ_AVZ2_RELOAD_METADATA='1',PVZ_AVZ2_RELOAD_CANCEL_KEY='67')
def frame(t,w,a,l,keys,acks=()):
 x=[f'FRAME 9 {t} {w} {a} {l} 100 6 2 0 1 0 0 {len(acks)}','S 1 1 1 0']
 x += [f'R {i} {status} {when}' for i,status,when in acks]
 x += [f"BOARDKEYS {len(keys)}", *[f"BK {k}" for k in keys]]
 return '\n'.join([*x,'END',''])
prefix=frame(99,0,-1,1,[])
cancel=frame(100,1,100,-1,[67,81])
ack=frame(101,1,100,-1,[],[(1,'planted',100)])
out={}
for std in ['c++20','c++23']:
 with tempfile.TemporaryDirectory(dir=D,prefix='self-cancel-') as tmp:
  exe=Path(tmp)/'self'
  subprocess.run(['g++','-std='+std,'-Wall','-Wextra','-Werror','-pedantic-errors','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(D/'cancel_fixture.cpp'),'-o',str(exe)],check=True)
  def run(wire,e=env):return subprocess.run([str(exe)],env=e,input=wire,text=True,capture_output=True,timeout=10)
  valid=run(prefix+cancel+ack)
  assert valid.returncode==0,(valid.stdout,valid.stderr)
  expected='READY 1\nHOOKS 1\nRELOAD 1\nKEYTRIG 2 67 81\nRELOADCANCELKEY 67\nOP 1 card 1 3 2\nEND\nRELOAD_CANCEL 67\nEND\nDONE\n'
  assert valid.stdout==expected,valid.stdout
  missing=run(prefix+cancel)
  assert missing.returncode!=0 and 'DONE' not in missing.stdout and 'before real operation acknowledgements' in missing.stderr,missing.stderr
  wrong=run('',dict(env,PVZ_AVZ2_RELOAD_CANCEL_KEY='88'))
  assert wrong.returncode!=0 and 'authorized startup' in wrong.stderr,wrong.stderr
  disabled=run('',{k:v for k,v in env.items() if k!='PVZ_AVZ2_RELOAD_CANCEL_KEY'})
  assert disabled.returncode!=0 and 'authorized startup' in disabled.stderr,disabled.stderr
  out[std]={name:{'return':p.returncode,'stdout':p.stdout,'stderr':p.stderr} for name,p in [('valid',valid),('missing_ack',missing),('wrong_key',wrong),('disabled',disabled)]}
  print(std,'cancel wins over same-tick timed/key actions, waits for prior ACK; wrong/no approval and disconnect rejected',flush=True)
# Validate the real host reload supervisor, with an instrumented run_live result.
spec=importlib.util.spec_from_file_location('host_close',SDK/'host.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
calls=[]
def fake(*args,**kwargs):
 calls.append(kwargs);return dict(initialFight={'boardSession':1,'round':0},reloadMode=0,reloadCancelled=True)
module.run_live=fake
got=module.run_reloading(None,None,max_rounds=3,fight_hooks=True,board_keys=True,exact_sync=True,reload_cancel_key=67)
assert len(calls)==1 and got['stopped']=='close-key',got
out['host_supervisor_mock']={'result':got,'run_live_calls':len(calls)}
(D/'cancel-evidence.json').write_text(json.dumps(out,indent=2))
print('host supervisor: cancel result does not start another worker',flush=True)
