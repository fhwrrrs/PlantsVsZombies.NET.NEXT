"""Synthetic wire and explicit host boundary tests, not third-party execution."""
import os,pathlib,subprocess,sys,tempfile,unittest
HERE=pathlib.Path(__file__).resolve().parent;SDK=HERE.parents[2]/'tools/avz-next/v2rt'
sys.path.insert(0,str(SDK));import host
class Stub:
 def __init__(self,fail=None):self.calls=[];self.fail=fail;self.status=0
 def ask(self,*a):
  self.calls.append(a)
  if a==('sync','status'):
   self.status+=1
   return dict(ok=True,held=not(self.fail=='lost' and self.status==2),epoch=2,tick=5)
  if a[:1]==('avz-debug-removal',):
   if self.fail in ('hidden','ambiguous','stale','inactive','capacity'):
    return dict(ok=False,error='held-removal-'+self.fail)
   return dict(ok=True,profile='private-held-removal-visible-v1',epoch=2,tick=6 if self.fail=='tick' else 5,row=1,col=1,status='empty' if self.fail=='empty' else 'target',type=-1 if self.fail=='empty' else 30 if self.fail=='wrong-type' else 1,id=-1 if self.fail=='empty' else 123)
  if a[:2]==('sync','nowop'):
   if self.fail=='dispatch':return dict(ok=False,error='sync-unavailable')
   return dict(ok=True,epoch=2,scheduledTick=5,id=7,result='queued')
  if a==('ack',7):
   if self.fail=='timeout':raise TimeoutError()
   return dict(ok=True,id=8 if self.fail=='wrong-id' else 7,observedTick=6 if self.fail=='ack-tick' else 5,result='pending' if self.fail=='pending' else 'shoveled')
  raise AssertionError(a)
class Check(unittest.TestCase):
 def test_query(self):
  for fail in [None,'hidden','ambiguous','stale','inactive','capacity','empty']:
   s=Stub(fail);r=host._held_remove_target(s.ask,2,5,1,1,[-1])
   self.assertEqual(r,('target',1,123) if fail is None else (fail,-1,-1))
   self.assertEqual(len(s.calls),3)
  for fail in ('tick','wrong-type','lost'):
   s=Stub(fail)
   with self.assertRaises(RuntimeError):host._held_remove_target(s.ask,2,5,1,1,[-1])
   self.assertFalse(any(a[:2]==('sync','nowop') for a in s.calls))
 def test_actual_ack_guards(self):
  s=Stub();self.assertEqual(host._held_remove_op(s.ask,2,5,'shovel',[1,1,1,123]),(7,'shoveled'))
  for fail in ('dispatch','timeout','wrong-id','ack-tick','pending','lost'):
   s=Stub(fail)
   with self.assertRaises((RuntimeError,TimeoutError)):host._held_remove_op(s.ask,2,5,'shovel',[1,1,1,123])
   self.assertLessEqual(sum(a[:2]==('sync','nowop') for a in s.calls),1)
 def test_profile_gate(self):
  for k in ({},{'private_avz':True},{'exact_sync':True},{'private_avz':True,'exact_sync':True,'confirmed_card':True},{'private_avz':True,'exact_sync':True,'card_proof':True},{'private_avz':True,'exact_sync':True,'plant_effects':True}):
   with self.assertRaises(ValueError):host.run_live(None,None,held_removal=True,**k)
 def test_cpp_wire_dual_standard(self):
  def frame(t,receipt=False):
   return f"FRAME 2 {t} 0 -1 -1 150 6 2 0 1 0 0 {int(receipt)}\nS 1 1 1 0\n"+("R 1 planted 5\n" if receipt else "")+"PRIVATEWAVE 1 500\nPW 0"+" -1"*50+"\nEND\n"
  body=frame(5)+"SYNC_REMOVE_RESULT 2 5 dispatched 1 123 shoveled\nSYNC_REMOVE_RESULT 3 5 empty -1 -1 none\n"+frame(6,True)
  for std in ('c++20','c++23'):
   with tempfile.TemporaryDirectory() as d:
    exe=pathlib.Path(d)/'wire'
    subprocess.run(['g++','-std='+std,'-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),str(SDK/'entry.cpp'),str(HERE/'wire.cpp'),'-o',str(exe)],check=True)
    env={k:v for k,v in os.environ.items() if not k.startswith('PVZ_AVZ2_')};env.update(PVZ_AVZ2_PRIVATE_COMPAT='1',PVZ_AVZ2_HELD_REMOVAL='1')
    def run(inp):return subprocess.run([str(exe)],input=inp,text=True,capture_output=True,env=env,timeout=10)
    r=run(body);self.assertEqual(r.returncode,0,r.stderr)
    self.assertIn('SYNC_REMOVE 2 1 1 5 -1 30 33 16 35',r.stdout)
    self.assertIn('DONE',r.stdout)
    for v in ('SYNC_REMOVE_RESULT 3 5 dispatched 1 123 shoveled','SYNC_REMOVE_RESULT 2 6 dispatched 1 123 shoveled','SYNC_REMOVE_RESULT 2 5 dispatched 30 123 pending','SYNC_REMOVE_RESULT 2 5 empty 1 123 none','SYNC_REMOVE_RESULT 2 5 dispatched 1 123 none'):
     bad=run(frame(5)+v+'\n');self.assertNotEqual(bad.returncode,0,v);self.assertNotIn('DONE',bad.stdout)
    env.pop('PVZ_AVZ2_PRIVATE_COMPAT');self.assertNotEqual(run(body).returncode,0)
if __name__=='__main__':unittest.main()
