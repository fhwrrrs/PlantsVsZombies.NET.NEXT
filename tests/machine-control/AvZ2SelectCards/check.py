"""Real C++ startup and deterministic native-deck transport; not gameplay evidence."""
import importlib.util, pathlib, subprocess, tempfile, os, unittest
root=pathlib.Path(__file__).resolve().parents[3];sdk=root/'tools/avz-next/v2rt'
def load(n,p):
    q=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(q);q.loader.exec_module(m);return m
h=load('selectcards_host',sdk/'host.py');fx=load('selectcards_fixture',root/'tests/machine-control/AvZ2Host/check.py')
roster='1?1010000??00?00000?0000????????0'
DECK=(8,9,14,16,27,10,25,30,3,62)
class Game:
    def __init__(self,locked=False,modal=False,wrong=False,unavailable=False):
        self.calls=[];self.cards=[0,3];self.locked=locked;self.modal=modal;self.wrong=wrong;self.unavailable=unavailable
        self.t=0;self.started=False
    def ask(self,*v,timeout=60):
        self.calls.append(v)
        if v[0]=='capabilities':return dict(ok=True,capabilities=['frame.visible.delta','runtime.now','deck.roster-preview','deck.roster-select'])
        if v==('deckroster',):return dict(ok=True,source='native-street-preview',types=roster,ticket=9)
        if v==('deckroster','verify',9):return dict(ok=True,result='bound',ticket=9) if self.started else dict(ok=False,error='unbound')
        if v[0]=='deckroster':
            assert v[1:3]==('action',9),v;cmd=v[3]
            if cmd=='deckstate':return dict(ok=True,ready=True,slots=10,modal=False,selected=[dict(slot=i+1,seed=k,locked=self.locked and i==0,settled=True) for i,k in enumerate(self.cards)],available=[k for k in range(88) if not self.unavailable or k!=62])
            if cmd=='deckremove':i=v[4];self.cards.pop(i-1);return dict(ok=True,result='card-removed',slot=i)
            if cmd=='deckpick':self.cards.append(v[4]);return dict(ok=True,result='card-picked',slot=len(self.cards),seed=v[4])
            if cmd=='deckstart':
                assert tuple(v[5:])==DECK and v[4]==len(DECK) and tuple(self.cards)==DECK
                if self.modal:return dict(ok=False,error='deck-modal')
                self.started=True;return dict(ok=True,result='deck-started')
        if v[0]=='frame':
            assert self.started;self.t+=1
            types=list(self.cards)
            if self.wrong:types[0]=0
            return fx.f(self.t)|dict(seeds=[dict(slot=i+1,type=k,ready=True,cooldown=0) for i,k in enumerate(types)])
        raise AssertionError(v)
SCRIPT='''#include <avz.h>
#include <cstdlib>
#include <cassert>
void AScript(){
 auto c=std::getenv("QA_CARD_CASE");int n=c?std::atoi(c):0;
 if(n==1){ASelectCards();return;}
 if(n==2){ASelectCards({APUFF_SHROOM},0);return;}
 if(n==3){ASelectCards({APUFF_SHROOM,APUFF_SHROOM});return;}
 if(n==4){ASelectCards({AM_ICE_SHROOM,AM_DOOM_SHROOM});return;}
 if(n==5){ASelectCards({48});return;}
 if(n==6){ASelectCards({APUFF_SHROOM});ASelectCards({APUFF_SHROOM});return;}
 if(n==7){return;}
 assert(AGetZombieTypeList()[ABUCKETHEAD_ZOMBIE]);
 ASelectCards(std::vector<int>{APUFF_SHROOM,ASUN_SHROOM,AICE_SHROOM,ALILY_PAD,ABLOVER,AFUME_SHROOM,APLANTERN,APUMPKIN,AWALL_NUT,AM_ICE_SHROOM},1);
 AConnect([]{return true;},[]{AvZNext::RequestStop();});
}
'''
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();p=pathlib.Path(cls.tmp.name);src=p/'test.cpp';src.write_text(SCRIPT);cls.exe=p/'test'
        subprocess.run(['g++','-std=c++20','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(src),'-o',str(cls.exe)],check=True)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_real_cpp_order_and_imitater_wire_remap(self):
        g=Game();events=[]
        r=h.run_live(g,self.exe,8,0,6,events.append,preview_roster=True,select_cards=True)
        self.assertEqual(r['frames'],1);self.assertEqual(g.cards,list(DECK))
        self.assertTrue(any(x['kind']=='deck-confirmed' and tuple(x['seeds'])==DECK for x in events))
    def test_locked_or_unavailable_refused_before_any_pick(self):
        for g in (Game(locked=True),Game(unavailable=True)):
            with self.assertRaises(RuntimeError):h.run_live(g,self.exe,8,0,6,preview_roster=True,select_cards=True)
            self.assertFalse(any(v[:3]==('deckroster','action',9) and v[3] in ('deckpick','deckremove','deckstart') for v in g.calls))
    def test_modal_and_active_mismatch_never_start_callback(self):
        for g in (Game(modal=True),Game(wrong=True)):
            events=[]
            with self.assertRaises(RuntimeError):h.run_live(g,self.exe,8,0,6,events.append,preview_roster=True,select_cards=True)
            self.assertFalse(any(x['kind']=='input-wire' for x in events))
            self.assertEqual(sum(v[:4]==('deckroster','action',9,'deckstart') for v in g.calls),1)
    def test_bad_intents(self):
        for text in ('DECK 0 2','DECK 1 0 2','DECK 2 1 0 0','DECK 2 1 48 49','DECK 1 1 88','DECK 3 1 2'):
            with self.assertRaises(ValueError):h._deck_intent(text)
    def test_bad_cpp_declarations_fail_before_ready(self):
        for case in range(1,7):
            env=dict(os.environ,PVZ_AVZ2_ROSTER='1',PVZ_AVZ2_SELECT_CARDS='1',QA_CARD_CASE=str(case))
            r=subprocess.run([self.exe],env=env,input='ROSTER '+roster+'\n',text=True,capture_output=True,timeout=5)
            self.assertEqual(r.returncode,2,r.stderr);self.assertNotIn('READY 8',r.stdout)
    def test_no_declaration_outputs_deck_zero(self):
        env=dict(os.environ,PVZ_AVZ2_ROSTER='1',PVZ_AVZ2_SELECT_CARDS='1',QA_CARD_CASE='7')
        r=subprocess.run([self.exe],env=env,input='ROSTER '+roster+'\n',text=True,capture_output=True,timeout=5)
        self.assertEqual(r.stdout,'READY 8\nDECK 0\n')
    def test_without_select_opt_in_fails(self):
        env=dict(os.environ,PVZ_AVZ2_ROSTER='1');env.pop('PVZ_AVZ2_SELECT_CARDS',None)
        r=subprocess.run([self.exe],env=env,input='ROSTER '+roster+'\n',text=True,capture_output=True,timeout=5)
        self.assertEqual(r.returncode,2);self.assertIn('opt-in native chooser',r.stderr)
        with self.assertRaises(ValueError):h.run_live(Game(),self.exe,5,select_cards=True)
if __name__=='__main__':unittest.main()
