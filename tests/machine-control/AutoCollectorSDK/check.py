"""SDK source / host fake-transport checks; real pickup is a separate game regression."""
import importlib.util, pathlib, subprocess, tempfile, unittest, sys
root=pathlib.Path(__file__).resolve().parents[3]; sdk=root/'tools/avz-next'
sys.path.insert(0,str(sdk))
import host as v1
def load(name,p):
    spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
legacy=load('legacy_fixture',root/'tests/machine-control/WaveProtocol/host_test.py')
runtime=load('rt_fixture',root/'tests/machine-control/AvZ2Host/check.py')
class OldGame(legacy.Fake):
    def __init__(self): super().__init__(board=True)
    def ask(self,*v,timeout=60):
        if v[0]=='capabilities':
            r=super().ask(*v,timeout=timeout);r['capabilities']+=['autocollect'];return r
        if v[:2]==('autocollect','config'):
            self.calls.append(v);return dict(ok=True,result='configured',enabled=bool(v[2]),interval=v[3],mask=v[4])
        return super().ask(*v,timeout=timeout)
    def register(self,id,verb):
        if verb=='collectcfg':self.terminal[id]='configured'
        else:super().register(id,verb)
class LiveGame(runtime.Game):
    def ask(self,*v,timeout):
        if v[0]=='capabilities':
            r=super().ask(*v,timeout=timeout);r['capabilities']+=['autocollect'];return r
        if v[:2]==('autocollect','config'):
            self.calls.append(v);return dict(ok=True,result='configured',enabled=bool(v[2]),interval=v[3],mask=v[4])
        return super().ask(*v,timeout=timeout)
class Tests(unittest.TestCase):
    def compile(self,work,prog,v2=False):
        path=pathlib.Path(work);source=path/'source.cpp';source.write_text(prog)
        out=path/'script'
        sdkdir=sdk/'v2rt' if v2 else sdk
        subprocess.run(['g++','-std=c++20' if v2 else '-std=c++17','-Wall','-Wextra','-Werror','-I'+str(sdkdir/'include'),
                   str(sdkdir/'entry.cpp'),str(source),'-o',str(out)],check=True)
        return out
    def test_v1_plan_timed_and_initial_disable(self):
        with tempfile.TemporaryDirectory() as d:
            out=self.compile(d,'''#include <avz.h>
using namespace AvZ;
void Script(){
 item_collector.stop(); item_collector.setInterval(17);
 SetTime(-90,1); item_collector.start();
 SetTime(0,1); item_collector.pause();
 SetTime(15,1); item_collector.goOn();
 Card(WDSS_0,3,2);
}''')
            plan=pathlib.Path(d)/'plan';plan.write_text(subprocess.check_output([out],text=True))
            q=v1.read_plan(plan)
            self.assertEqual(q.collector,(0,17,63))
            self.assertEqual([o.args for o in q.operations[:3]],[(1,17,63),(0,17,63),(1,17,63)])
            g=OldGame();receipts,_=v1.drive(g,q,4)
            cfg=[v for v in g.calls if v[:2]==('autocollect','config')]
            self.assertEqual(cfg,[('autocollect','config',0,17,63),('autocollect','config',0,10,63)])
            self.assertEqual([r['result'] for r in receipts],['configured']*3+['planted'])
            self.assertLess(g.calls.index(cfg[0]),g.calls.index(('waveop',1,1,-90,'collectcfg',1,17,63)))
    def test_v1_stop_can_execute_while_other_orders_register(self):
        class EarlyStop(OldGame):
            enabled=False
            def ask(self,*v,timeout=60):
                if v[:2]==('autocollect','config'):self.enabled=bool(v[2])
                if v[:4]==('waveop',1,1,1) and v[4]=='collectcfg':
                    self.enabled=False # stop executes on real scheduler before later registration
                if v[:4]==('waveop',1,1,20):assert not self.enabled
                if v[0]=='ack':assert not self.enabled
                return super().ask(*v,timeout=timeout)
        g=EarlyStop()
        v1.drive(g,v1.Plan(None,(v1.Operation(1,1,'collectcfg',(0,10,63)),v1.Operation(1,20,'card',(0,3,2)))),4)
        self.assertEqual([v[2] for v in g.calls if v[:2]==('autocollect','config')],[1,0])
    def test_v1_default_ordinary_after_registration(self):
        g=OldGame();v1.drive(g,[(1,8,0,3,2)],4)
        self.assertLess(g.calls.index(('wavecard',1,1,8,0,3,2)),g.calls.index(('autocollect','config',1,10,63)))
        self.assertEqual(g.calls[-1],('autocollect','config',0,10,63))
    def test_v1_out_of_order_declarations_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            out=self.compile(d,'''#include <avz.h>
using namespace AvZ;
void Script(){
 SetTime(100,1);item_collector.stop();
 SetTime(0,1);item_collector.pause();
 Card(WDSS_0,3,2);
}''')
            r=subprocess.run([out],text=True,capture_output=True)
            self.assertEqual(r.returncode,2)
            self.assertIn("collector-time-order",r.stderr)
            self.assertEqual(r.stdout,"")
    def test_observation_keeps_collector_enabled_and_closes_on_return(self):
        g=OldGame();saved=[]
        def observe(read,receipts,snapshot):
            saved.append(read)
            self.assertEqual(receipts[0]['result'],'planted')
            self.assertTrue(read('snapshot')['active'])
            self.assertGreater(read.remaining(),0)
            self.assertNotIn(('autocollect','config',0,10,63),g.calls)
            with self.assertRaises(ValueError):read('autocollect','config',0,1,0)
        receipts,last=v1.drive(g,[(1,8,0,3,2)],4,after_plan=observe)
        self.assertEqual(receipts[0]['result'],'planted')
        self.assertTrue(last['active'])
        self.assertEqual(g.calls[-1],('autocollect','config',0,10,63))
        with self.assertRaises(RuntimeError):saved[0]('snapshot')
    def test_observation_error_closes(self):
        g=OldGame()
        def observe(read,receipts,snapshot):raise RuntimeError("QA observation failed")
        with self.assertRaisesRegex(RuntimeError,"QA observation failed"):
            v1.drive(g,[(1,8,0,3,2)],4,after_plan=observe)
        self.assertEqual(g.calls[-1],('autocollect','config',0,10,63))
    def test_observation_respects_original_deadline(self):
        import time
        g=OldGame()
        def observe(read,receipts,snapshot):
            time.sleep(read.remaining()+.01)
            read('snapshot')
        with self.assertRaises(TimeoutError):
            v1.drive(g,[(1,8,0,3,2)],.3,after_plan=observe)
        self.assertEqual(g.calls[-1],('autocollect','config',0,10,63))
    def test_qa_rejected_receipts_record_all_but_never_retry(self):
        class Reject(OldGame):
            def register(self,id,verb):self.terminal[id]='occluded' if id==1 else 'planted'
            def ask(self,*v,timeout=60):
                r=super().ask(*v,timeout=timeout)
                if v[0]=='ack' and r['result']!='pending':r['observedTick']=10+v[1]
                return r
        q=[(1,8,0,3,2),(1,10,0,3,3)]
        g=Reject();observed=[]
        r,_=v1.drive(g,q,4,after_plan=lambda _,receipts,last:observed.extend(receipts),allow_rejected_receipts=True)
        self.assertEqual(r,observed)
        self.assertEqual([(a['result'],a['observedTick']) for a in observed],[('occluded',11),('planted',12)])
        self.assertEqual(len([c for c in g.calls if c[0]=='wavecard']),2)
        self.assertEqual(g.calls[-1],('autocollect','config',0,10,63))
        with self.assertRaises(RuntimeError):v1.drive(Reject(),q,4)
        class Uncertain(Reject):
            def register(self,id,verb):self.terminal[id]='dispatched-unconfirmed'
        with self.assertRaises(RuntimeError):v1.drive(Uncertain(),q,4,allow_rejected_receipts=True)
    def test_v1_bad_config_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'p'
            for row in ('collector 2 10 63','collector 1 0 63','collector 1 3001 63','collector 1 1 64','op 1 8 collectcfg 1 10 64'):
                p.write_text('NEXT-AVZ-PLAN 2\n'+row+'\nop 1 1 coffee\n')
                with self.assertRaises(ValueError):v1.read_plan(p)
    def test_v2_default_after_native_actions(self):
        with tempfile.TemporaryDirectory() as d:
            g=LiveGame();runtime.h.run_live(g,runtime.exe(d,runtime.WORKER),5,0,12)
            config=('autocollect','config',1,10,63)
            self.assertLess(next(i for i,v in enumerate(g.calls) if v[0]=='nowop'),g.calls.index(config))
            self.assertEqual(g.calls[-1],('autocollect','config',0,10,63))
    def test_v2_real_source_initial_off_resume_mask(self):
        prog='''#include <avz.h>
#include <cassert>
void AScript(){
 aItemCollector.Stop();aItemCollector.SetInterval(17);aItemCollector.SetTypeList({4,5,6});
 AConnect([]{return true;}, []{
 static int n=0; ++n;
 if(n==2){const auto* a=AvZNext::Ack(1);assert(a&&a->result=="configured"); aItemCollector.Start();}
 if(n==3){const auto* a=AvZNext::Ack(2);assert(a&&a->result=="configured");aItemCollector.Pause();}
 if(n==4){const auto* a=AvZNext::Ack(3);assert(a&&a->result=="configured");aItemCollector.GoOn();}
 if(n==5){const auto* a=AvZNext::Ack(4);assert(a&&a->result=="configured");AvZNext::RequestStop();}
 });
}'''
        with tempfile.TemporaryDirectory() as d:
            g=LiveGame();events=[];out=self.compile(d,prog,True);r=runtime.h.run_live(g,out,5,0,12,events.append)
            self.assertEqual([v[2:] for v in g.calls if v[:2]==('autocollect','config')],
                            [(0,17,56),(1,17,56),(0,17,56),(1,17,56),(0,10,63)])
            self.assertEqual(r['receipts'],4)
            self.assertTrue(all(e['result']=='configured' and e['observedTick']==-1
                for e in events if e['kind']=='ack'))
    def test_v2_reject_bad_config(self):
        for text in ('OP 1 collectcfg 2 1 63','OP 1 collectcfg 1 0 63','OP 1 collectcfg 1 3001 63','OP 1 collectcfg 1 10 64'):
            with self.assertRaises(ValueError):runtime.h._operation(text,0)
    def test_v2_explicit_config_requires_capability(self):
        with tempfile.TemporaryDirectory() as d:
            s=runtime.WORKER.replace('OP 1 card 0 1 2','OP 1 collectcfg 0 10 63')
            with self.assertRaisesRegex(RuntimeError,'lacks requested'):
                runtime.h.run_live(runtime.Game(),runtime.exe(d,s),5,0,12)
if __name__=='__main__':unittest.main()
