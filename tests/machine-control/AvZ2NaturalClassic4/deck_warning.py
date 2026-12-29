"""Host-only proof: declined modal is never clicked or bypassed."""
import importlib.util,pathlib,time,unittest
ROOT=pathlib.Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('deck_warning_host',ROOT/'tools/avz-next/v2rt/host.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
class Fake:
    def __init__(self,mode):
        self.mode=mode;self.cards=[];self.picks=0;self.calls=[];self.warn=False;self.have_modal=False
    def ask(self,*p,timeout=60):
        if p==('snapshot',):return dict(ok=True,active=self.mode=='start-success')
        if p==('deckroster','verify',7):return dict(ok=True,result='bound',ticket=7)
        assert p[:3]==('deckroster','action',7),p
        self.calls.append(p[3:])
        if p[3]=='deckstate':
            if self.have_modal and self.mode=='changed':self.cards=[3];self.have_modal=False
            if self.have_modal and self.mode in ('success','start-success','start-declined'):self.have_modal=False
            if self.have_modal and self.mode=='stale':return {'ok':False,'error':'preview-stale'}
            return dict(ok=True,ready=not self.have_modal,modal=self.have_modal,slots=2,selected=[dict(slot=i+1,seed=s,locked=False,settled=True) for i,s in enumerate(self.cards)],available=[1,2,3])
        if p[3]=='deckpick':
            self.picks+=1
            if p[4]==2 and not self.warn:
                self.warn=True;self.have_modal=True
                return {'ok':False,'error':'deck-modal'}
            self.cards.append(p[4]);return dict(ok=True,result='card-picked',slot=len(self.cards),seed=p[4])
        if p[3]=='deckstart':
            assert p[4:]==(2,1,2) and self.cards==[1,2]
            if self.mode.startswith('start-'):return dict(ok=False,error='deck-modal')
            return dict(ok=True,result='deck-started')
        raise AssertionError(p)
class Tests(unittest.TestCase):
    def run_host(self,c,w):return h._native_deck(c,time.monotonic()+5,7,(1,2),1,w)
    def test_default_refuses(self):
        c=Fake('success')
        with self.assertRaises(RuntimeError):self.run_host(c,0)
        self.assertEqual(c.picks,2);self.assertNotIn(('deckstart',2,1,2),c.calls)
    def test_actual_human_handled_same_prefix(self):
        c=Fake('success')
        self.assertEqual(self.run_host(c,1)['result'],'deck-started')
        self.assertEqual(c.picks,3);self.assertEqual(c.cards,[1,2])
    def test_changed_prefix_refuses(self):
        c=Fake('changed')
        with self.assertRaisesRegex(RuntimeError,'deck changed'):self.run_host(c,1)
        self.assertEqual(c.picks,2)
    def test_stale_ticket_refuses(self):
        c=Fake('stale')
        with self.assertRaisesRegex(RuntimeError,'ticket changed'):self.run_host(c,1)
        self.assertEqual(c.picks,2)
    def test_start_wait_no_replay(self):
        c=Fake('start-success');self.assertTrue(self.run_host(c,1)['warningResolvedByUI']);self.assertEqual(c.calls.count(('deckstart',2,1,2)),1)
    def test_start_declined_no_replay(self):
        c=Fake('start-declined')
        with self.assertRaises(TimeoutError):self.run_host(c,.08)
        self.assertEqual(c.calls.count(('deckstart',2,1,2)),1)
    def test_unresolved_refuses(self):
        c=Fake('unresolved')
        with self.assertRaises(TimeoutError):self.run_host(c,.08)
        self.assertEqual(c.picks,2)
if __name__=='__main__':unittest.main()
