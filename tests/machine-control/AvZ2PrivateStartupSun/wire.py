"""Strict C++20/23 worker startup records and host same-chooser proof boundaries."""
import importlib.util,os,pathlib,subprocess,tempfile,sys,json
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2];SDK=ROOT/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('startup_host',SDK/'host.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
base=dict(ok=True,boardSession=12,mode='SurvivalEndlessStage4',survival=True,round=99,wave=20,phase='chooser',active=False,epoch=8,tick=7,fightEnd=None)
native=dict(ok=True,profile='private-avz-startup-sun-v1',boardSession=12,epoch=8,tick=7,round=99,sun=1234)
def ask_factory(state=base,value=native):
 def ask(*p):
  if p==('roundstate',):return state
  assert p==('avz-debug-startup-sun',12,8,7),p
  return value
 return ask
assert h._private_startup_sun(ask_factory(),base)==1234
for field,v in [('boardSession',13),('epoch',9),('tick',8),('round',100),('mode','other'),('phase','playing'),('active',True)]:
 try:h._private_startup_sun(ask_factory(dict(base,**{field:v})),base)
 except (RuntimeError,ValueError):pass
 else:raise AssertionError(field)
for field,v in [('boardSession',13),('epoch',9),('tick',8),('round',100),('profile','unknown'),('sun',-1),('sun',True),('sun',2**31)]:
 try:h._private_startup_sun(ask_factory(value=dict(native,**{field:v})),base)
 except (RuntimeError,ValueError):pass
 else:raise AssertionError(field)
print('HOST PASS 1 positive 15 negatives')
roster='ROSTER '+('1'*33)+'\nPRIVATESTART 99\n';cases=[('positive',True,True,'PRIVATESTARTSUN 1234\n',True),('zero',True,True,'PRIVATESTARTSUN 0\n',True),('old-private',False,False,'',True),('missing',True,True,'',False),('negative',True,True,'PRIVATESTARTSUN -1\n',False),('overflow',True,True,'PRIVATESTARTSUN 2147483648\n',False),('extra',True,True,'PRIVATESTARTSUN 1234 2\n',False),('wrong-tag',True,True,'PRIVATESTART 1234\n',False),('no-optin',False,True,'',False)]
with tempfile.TemporaryDirectory() as d:
 for std in ('c++20','c++23'):
  exe=pathlib.Path(d)/std;subprocess.run(['g++','-std='+std,'-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'fixture.cpp'),'-o',str(exe)],check=True)
  for name,optin,expected,record,ready in cases:
   env={k:v for k,v in os.environ.items() if not k.startswith('PVZ_AVZ2_') and k!='PVZ_STARTUP_SUN_EXPECTED'}
   env.update(PVZ_AVZ2_ROSTER='1',PVZ_AVZ2_SELECT_CARDS='1',PVZ_AVZ2_PRIVATE_COMPAT='1',PVZ_AVZ2_PRIVATE_SCENARIO='1')
   if optin:env['PVZ_AVZ2_ORIGINAL_PRIVATE_STARTUP_SUN']='1'
   if expected:env['PVZ_STARTUP_SUN_EXPECTED']='0' if name=='zero' else '1234'
   p=subprocess.run([exe],input=roster+record,text=True,capture_output=True,env=env,timeout=10)
   assert ('READY ' in p.stdout)==ready,(std,name,p.stdout,p.stderr)
   if ready:assert ('QA_ACTUAL_STARTUP_SUN' if expected else 'QA_NO_STARTUP_SUN') in p.stderr,(std,name,p.stderr)
   print(std,name,'PASS')
