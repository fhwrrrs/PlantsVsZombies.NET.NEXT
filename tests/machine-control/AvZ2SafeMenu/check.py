"""Synthetic menu commands and self-authored C++ opt-in negatives."""
import pathlib,importlib.util,unittest,time,tempfile,subprocess,os
root=pathlib.Path(__file__).resolve().parents[3];sdk=root/'tools/avz-next/v2rt'
spec=importlib.util.spec_from_file_location('safe_menu_host',sdk/'host.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
class Native:
    def __init__(self,states,refuse=None):self.states=iter(states);self.calls=[];self.refuse=refuse
    def __call__(self,*a):
        self.calls.append(a)
        if a==('menu','state'):return next(self.states)
        if a==self.refuse:return dict(ok=False,error='blocked')
        if a==('menu','leave-options'):return dict(ok=True,result='options-opened')
        if a==('menu','leave-request'):return dict(ok=True,result='human-confirmation-required')
        return dict(ok=True,result='clicked')
def state(**kw):return dict(ok=True,modal=False,board=False,scene='Menu')|kw
class Tests(unittest.TestCase):
    def test_survival_explicit_ui(self):
        g=Native([state(main=True),state(survivalEntry=True),state(survivalPage=True),state(board=True,scene='LevelIntro',mode=14)])
        h._start_native_menu(g,14,time.monotonic()+5,lambda x:None)
        self.assertEqual([a for a in g.calls if a[-1]!='state'],[('menu','survival-open'),('menu','survival-page'),('menu','survival-mode',14)])
    def test_modal_not_clicked(self):
        g=Native([state(main=True,modal=True),state(main=True),state(board=True,scene='Playing',mode=0)])
        h._start_native_menu(g,0,time.monotonic()+5,lambda x:None)
        self.assertEqual([a for a in g.calls if a[-1]!='state'],[('menu','adventure')])
    def test_no_replay(self):
        g=Native([state(main=True),state(main=True)])
        with self.assertRaises(RuntimeError):h._start_native_menu(g,0,time.monotonic()+5,lambda x:None)
        self.assertEqual(g.calls.count(('menu','adventure')),1)
    def test_return_wait_never_confirm(self):
        g=Native([])
        self.assertEqual(h._return_native_menu(g,time.monotonic()+5,0,lambda x:None),'human-confirmation-required')
        self.assertEqual(g.calls,[('menu','leave-options'),('menu','leave-request')])
    def test_cancelled(self):
        g=Native([state(board=True,scene='Playing',leavePrompt=False)])
        self.assertEqual(h._return_native_menu(g,time.monotonic()+5,2,lambda x:None),'cancelled-by-player')
    def test_native_refusal(self):
        g=Native([],('menu','leave-options'))
        with self.assertRaises(RuntimeError):h._return_native_menu(g,time.monotonic()+5,0,lambda x:None)
        self.assertEqual(g.calls,[('menu','leave-options')])
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();p=pathlib.Path(cls.tmp.name);cls.exe=p/'worker'
        src=p/'worker.cpp';src.write_text(r'''#include <avz.h>
#include <cstdlib>
void AScript(){
 const int n=std::atoi(std::getenv("CASE"));
 if(n==0)ABackToMain(false);
 if(n==1)AMsgBox::Show("notice");
 if(n==2)AEnterGame(AAsm::SURVIVAL_ENDLESS_STAGE_4);
 if(n==3)AMsgBox::Show("bad\nnotice");
}
''')
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(src),'-o',str(cls.exe)],check=True)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_cpp_fail_closed(self):
        for case,flags,msg in ((0,{},"discard progress"),(1,{},"requires --script-notices"),(2,{"PVZ_AVZ2_MENU_START":"13"},"matching explicit"),(3,{"PVZ_AVZ2_NOTICES":"1"},"control character")):
            env=dict(os.environ,CASE=str(case))
            for k in ("PVZ_AVZ2_MENU_START","PVZ_AVZ2_NOTICES"):env.pop(k,None)
            env.update(flags)
            proc=subprocess.run([self.exe],env=env,input='',text=True,capture_output=True)
            self.assertEqual(proc.returncode,2);self.assertIn(msg,proc.stderr);self.assertNotIn("READY",proc.stdout)
if __name__=='__main__':unittest.main()
