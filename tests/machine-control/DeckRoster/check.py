"""Trusted C++ source and host startup roster contract against deterministic transport."""
import importlib.util,pathlib,tempfile,subprocess,unittest,sys,os
root=pathlib.Path(__file__).resolve().parents[3];sdk=root/'tools/avz-next/v2rt'
def load(n,p):
    spec=importlib.util.spec_from_file_location(n,p); m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
h=load('roster_host',sdk/'host.py')
fx=load('old_host_fixture',root/'tests/machine-control/AvZ2Host/check.py')
state=list('?'*33)
for type,val in ((4,'1'),(7,'0'),(12,'0'),(16,'1'),(23,'0'),(32,'1')):state[type]=val
state=''.join(state)
class Game(fx.Game):
    def __init__(self,bind=True):super().__init__();self.bind=bind
    def ask(self,*v,timeout):
        if v[0]=='capabilities':
            r=super().ask(*v,timeout=timeout);r['capabilities'].append('deck.roster-preview');return r
        if v==('deckroster',):
            self.calls.append(v);return dict(ok=True,source="native-street-preview",types=state,ticket=8)
        if v==('deckroster','verify',8):
            self.calls.append(v);return dict(ok=True,result="bound",ticket=8) if self.bind else dict(ok=False,error="roster-binding-unavailable")
        return super().ask(*v,timeout=timeout)
SCRIPT='''#include <avz.h>
#include <cassert>
void AScript(){
 auto types=AGetZombieTypeList();
 assert(types[ABUCKETHEAD_ZOMBIE]&&types[ABALLOON_ZOMBIE]&&types[AGIGA_GARGANTUAR]);
 assert(!types[AFOOTBALL_ZOMBIE]&&!types[AZOMBONI]&&!types[AGARGANTUAR]);
 assert(!AvZNext::PreviewZombieType(AZOMBIE_YETI).has_value());
 bool threw=false;try{(void)types[AZOMBIE_YETI];}catch(const std::runtime_error&){threw=true;}assert(threw);
 AConnect([]{return true;}, []{assert(AGetZombieTypeList()[AGIGA_GARGANTUAR]);AvZNext::RequestStop();});
}
'''
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();p=pathlib.Path(cls.tmp.name);src=p/'test.cpp';src.write_text(SCRIPT);cls.exe=p/'test'
        subprocess.run(['g++','-std=c++20','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(src),'-o',str(cls.exe)],check=True)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_declared_preview_available_before_AScript_and_in_fight(self):
        g=Game();events=[];r=h.run_live(g,self.exe,5,0,8,events.append,preview_roster=True)
        self.assertEqual(r['frames'],1);self.assertEqual(r['requests'],0)
        self.assertIn(('deckroster','verify',8),g.calls)
        self.assertLess(g.calls.index(('deckroster',)),g.calls.index(('deckroster','verify',8)))
        self.assertTrue(any(e['kind']=='preview-bound' for e in events))
    def test_binding_fail_prevents_first_callback(self):
        g=Game(bind=False);events=[]
        with self.assertRaisesRegex(RuntimeError,'roster-binding-unavailable'):
            h.run_live(g,self.exe,5,0,8,events.append,preview_roster=True)
        self.assertFalse(any(e['kind']=='input-wire' for e in events))
    def test_unrequested_preview_rejects_unknown(self):
        p=subprocess.run([str(self.exe)],input='',text=True,capture_output=True,timeout=5)
        self.assertEqual(p.returncode,2);self.assertIn('zombie preview type unknown',p.stderr)
    def test_bad_startup_rejected(self):
        env=dict(os.environ,PVZ_AVZ2_ROSTER='1')
        for wire in ('ROSTER 12\n','ROSTER '+'0'*32+'x\n','FRAME xx\n'):
            r=subprocess.run([self.exe],env=env,input=wire,text=True,capture_output=True,timeout=5)
            self.assertEqual(r.returncode,2);self.assertNotIn('READY 5',r.stdout)
    def test_unsupported_preview_build(self):
        with self.assertRaisesRegex(RuntimeError,'lacks native preview roster'):
            h.run_live(fx.Game(),self.exe,5,0,8,preview_roster=True)
if __name__=='__main__':unittest.main()
