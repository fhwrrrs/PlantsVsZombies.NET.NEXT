"""Strict synthetic wire/host boundaries; native death requires live.py."""
import os,pathlib,subprocess,tempfile,sys
HERE=pathlib.Path(__file__).resolve().parent;SDK=HERE.parents[2]/'tools/avz-next/v2rt';sys.path.insert(0,str(SDK))
from host import _private_terminal_observation
initial=dict(boardSession=9,mode='SurvivalEndlessStage4',round=3,tick=5,epoch=4,active=True)
terminal=dict(initial,tick=10,epoch=5,active=False)
proof=dict(ok=True,profile='private-avz-terminal-v1',boardSession=9,epoch=5,mode=initial['mode'],tick=9,round=3,wave=5,sun=50,flagsCompleted=6,reason='lost',scene='ZombiesWon')
def run_host(p=proof,t=terminal,reason='lost'):
 def ask(*args):assert args==('avz-debug-terminal',9,5,10);return p
 return _private_terminal_observation(ask,initial,t,reason)
assert run_host()==proof
for field,v in [('boardSession',10),('epoch',4),('mode','other'),('tick',4),('tick',11),('round',2),('round',4),('wave',21),('sun',-1),('flagsCompleted',-1),('scene','Playing'),('reason','completed'),('profile','wrong')]:
 try:run_host(dict(proof,**{field:v}))
 except (RuntimeError,ValueError):pass
 else:raise AssertionError(field)
for t,reason in [(dict(terminal,active=True),'lost'),(dict(terminal,boardSession=None),'lost'),(terminal,'board-departed')]:
 try:run_host(t=t,reason=reason)
 except RuntimeError:pass
 else:raise AssertionError((t,reason))
print('HOST 1 positive 16 negative PASS')
frame='FRAME 4 5 0 -1 -1 100 5 0 0 1 0 0 0\nS 1 0 1 0\nEND\n'
roster='ROSTER '+'1'*33+'\nPRIVATESTART 3\n'
exit='EXIT lost 0\n';line='PRIVATEEXIT 9 5 9 3 5 50 6 lost ZombiesWon\n'
cases=[('actual-shaped',True,line,True),('missing',True,'',False),('wrong-reason',True,line.replace('lost','completed'),False),('wrong-scene',True,line.replace('ZombiesWon','Playing'),False),('negative',True,line.replace(' 50 ',' -1 '),False),('old-tick',True,line.replace(' 5 9 3',' 5 4 3'),False),('overflow',True,line.replace(' 50 ',' 2147483648 '),False),('duplicate',True,line+line,False),('ordinary-old',False,'',True),('ordinary-extra',False,line,False)]
with tempfile.TemporaryDirectory() as d:
 for std in ('c++20','c++23'):
  exe=pathlib.Path(d)/std;subprocess.run(['g++','-std='+std,'-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'fixture.cpp'),'-o',str(exe)],check=True)
  for name,private,record,good in cases:
   env={k:v for k,v in os.environ.items() if not k.startswith('PVZ_AVZ2_') and k!='PVZ_TERMINAL_TEST_PRIVATE'}
   env.update(PVZ_AVZ2_ROSTER='1',PVZ_AVZ2_SELECT_CARDS='1',PVZ_AVZ2_FIGHT_HOOKS='1')
   if private:env.update(PVZ_AVZ2_PRIVATE_COMPAT='1',PVZ_AVZ2_PRIVATE_SCENARIO='1',PVZ_AVZ2_ORIGINAL_PRIVATE_EXIT_OBSERVATION='1',PVZ_TERMINAL_TEST_PRIVATE='1')
   prefix=roster if private else roster.split('PRIVATESTART')[0]
   current=frame.replace('END\n','PRIVATEWAVE 1 100\nPW 0 '+' '.join(['-1']*50)+'\nEND\n') if private else frame
   p=subprocess.run([exe],input=prefix+current+exit+record+'END\n',text=True,capture_output=True,env=env,timeout=10)
   assert (p.returncode==0)==good,(std,name,p.stdout,p.stderr)
   if good:assert ('QA_TERMINAL ' if private else 'QA_ORDINARY_TERMINAL_UNAVAILABLE') in p.stderr
   else:assert 'QA_TERMINAL ' not in p.stderr and 'QA_ORDINARY_TERMINAL_UNAVAILABLE' not in p.stderr
   print(std,name,'PASS')
