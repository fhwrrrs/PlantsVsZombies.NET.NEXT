"""First-party boundary fixtures; real pinned source is read only for hashes.
Native ACKs in exact-history tests are synthetic, never claim game execution.
"""
import pathlib,sys,unittest,zipfile,hashlib,json
ROOT=pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tools/avz-next/v2rt'))
from legacy_ring_state import MigrationRejected, SPECS
from legacy_exact_history import *
from source_map import LEGACY_SAVE_GROUPS
ARCHIVE=pathlib.Path(sys.argv.pop(1)); NATIVE=pathlib.Path(sys.argv.pop(1));

def exact_files():
    z=zipfile.ZipFile(ARCHIVE);out={}
    for group in LEGACY_SAVE_GROUPS:
        files={}
        for name,want in group.items():
            candidates=[p for p in z.namelist() if p.rsplit('/',1)[-1]==name]
            for p in candidates:
                b=z.read(p)
                for s in [b.decode('utf-8'),b.decode('utf-8-sig')]:
                    t=s.replace('\r\n','\n').replace('\r','\n')
                    if hashlib.sha256(t.encode()).hexdigest()==want:files[name]=t
            assert name in files,(name,want)
        pin=authorized_group(files);out[pin]=files
    return out
FILES=exact_files()

def model(pin):return ExactLegacyHistory(FILES[pin],private_fixture=True,profile_id=1,generation=7)

def receipt(plan,round_=None):
    # Synthetic receipt of proposed ABI, NOT native observed evidence.
    r=plan.sequence-1 if round_ is None else round_
    tick=1000*(r+1);sha=hashlib.sha256(f'own synthetic {plan.sequence} {plan.key}'.encode()).hexdigest().upper()
    a=dict(ok=True,abi=ABI,result='captured',pin=plan.pin,generation=plan.generation,sequence=plan.sequence,profile=plan.profile,mode=plan.mode,scriptFlag=plan.flag,key=plan.key,slot=plan.slot,kind=plan.kind,size=1200,sha=sha,source='normal',boardSession=55,savedRound=r,savedTick=tick,savedWave=20,savedWaves=20,savedFlags=2*(r+1))
    if plan.kind=='initial-normal-loaded':a['loadAck']=dict(ok=True,result='normal-loaded',sha=sha,profile=1,mode=plan.mode,generation=plan.generation,boardSession=55,round=r,wave=20,tick=tick)
    else:a.update(saveAck='native-round-normal-written',countdown=1)
    chooser=dict(ok=True,phase='chooser',active=False,survival=True,mode=f'SurvivalEndlessStage{plan.mode-10}',wave=0,round=r+1,tick=tick+1,boardSession=55)
    return a,chooser,sha

def bind(m,p):
    a,q,h=receipt(p);c=m.before(worker=m.worker+1,capture=a,chooser=q,observed_sha=h,imported=m.snapshot())
    n=dict(q,phase='playing',active=True,tick=c.tick+2)
    s=m.snapshot();s['flagCnt']+=2
    for k,v in [('stopTickSkip',False),('cobCannonUsable',True),('isNeedSyc',False),('isBoxExplode',False),('isCobUsable',True),('isNeedFire',False)]:
        if k in s:s[k]=v
    m.enter(m.worker,n,s)
    return a,n,s

def finish(m,n,s,lost=False):
    t=dict(n,phase='lost' if lost else 'chooser',active=False,fightEnd='lost' if lost else 'survival-transition',round=n['round']+(0 if lost else 1))
    s=dict(s);o=dict(s)
    if m.spec.explicit:
        s['isNeedSL']=lost;o['isNeedSL']=False
    if lost:
        o['flagCnt']=s['flagCnt']-10 if m.spec.explicit else max(0,s['flagCnt']-10)
        if not m.spec.explicit:o['usedSLCnt']+=1
    return m.exit(m.worker,t,s,o,all_native_acks=True)

class Tests(unittest.TestCase):
    def test_complete_group_pin_and_missing_judge(self):
        for pin,files in FILES.items():
            self.assertEqual(authorized_group(files),pin)
            with self.assertRaises(MigrationRejected):authorized_group({k:v+' ' for k,v in files.items()})
            if len(files)==2:
                with self.assertRaises(MigrationRejected):authorized_group({k:v for k,v in files.items() if k.endswith('.cpp')})
        with self.assertRaises(MigrationRejected):ExactLegacyHistory(FILES[SHALLOW],profile_id=1,generation=1)
    def test_initial_real_receipt_contract_and_missing(self):
        m=model(SHALLOW);p=m.plan_capture();self.assertEqual((p.kind,p.flag,p.key,p.slot),('initial-normal-loaded',-2,-2,5))
        a,q,h=receipt(p)
        for bad in (None,{},dict(a,source='recovery'),dict(a,loadAck=None),dict(a,loadAck=dict(a['loadAck'],result='fake')),dict(a,loadAck=dict(a['loadAck'],sha='F'*64)),dict(a,loadAck=dict(a['loadAck'],boardSession=999)),dict(a,sequence=2),dict(a,generation=8),dict(a,profile=99),dict(a,scriptFlag=8),dict(a,key=8),dict(a,slot=4),dict(a,savedFlags=0),dict(a,abi='private-native-normal-save-ring-v1')):
            with self.assertRaises(MigrationRejected):m.before(worker=1,capture=bad,chooser=q,observed_sha=h,imported=m.snapshot())
            self.assertEqual(m.seq,0);self.assertEqual(m.slots,{})
        with self.assertRaises(MigrationRejected):m.before(worker=1,capture=a,chooser=dict(q,tick=q['tick']+1),observed_sha=h,imported=m.snapshot())
        c=m.before(worker=1,capture=a,chooser=q,observed_sha=h,imported=m.snapshot());self.assertEqual((c.slot,c.key),(5,-2))
    def test_shallow_six_named_slots_and_positive_wrap(self):
        m=model(SHALLOW);p=m.plan_capture();neg=None;history=[]
        for w in range(1,13):
            a,n,s=bind(m,p);history.append((m.capture.key,m.capture.slot))
            if w==1:neg=m.slots[-2]
            self.assertEqual(m.slots[-2],neg)
            self.assertEqual(m.slot_capacity,6)
            p=m.plan_capture();finish(m,n,s)
        self.assertEqual(history,[(-2,5),(0,0),(2,1),(4,2),(6,3),(8,4),(0,0),(2,1),(4,2),(6,3),(8,4),(0,0)])
        self.assertEqual(len(m.slots),6);self.assertEqual(m.slots[-2],neg);self.assertEqual(m.slots[0].sequence,12)
        with self.assertRaises(MigrationRejected):m.check_next_slot(-8)
    def test_other_pins_five_slots(self):
        for pin in FILES:
            if pin==SHALLOW:continue
            m=model(pin);p=m.plan_capture();hist=[]
            for w in range(1,7):
                a,n,s=bind(m,p);hist.append(m.capture.slot);p=m.plan_capture();finish(m,n,s)
            self.assertEqual(hist,[0,1,2,3,4,0]);self.assertEqual(m.slot_capacity,5)
            with self.assertRaises(MigrationRejected):m.check_next_slot(-2)
            with self.assertRaises(MigrationRejected):m.check_next_slot(1)
    def test_no_rearm_after_verified_synthetic_restore(self):
        m=model(SHALLOW);p=m.plan_capture()
        for i in range(6):
            a,n,s=bind(m,p)
            if i<5:p=m.plan_capture();finish(m,n,s)
        # After -2,0,2,4,6,8 capture, enter flag10; failure restores key0,
        # not slot5 and not positive key8. Negative history remains intact.
        intent=finish(m,n,s,lost=True)
        self.assertEqual((intent.target.key,intent.target.slot,intent.target.sequence),(0,0,2));old=m.snapshot()
        r=dict(ok=True,abi=ABI,result='restored',pin=m.pin,generation=7,key=0,sequence=2,slot=0,mode=13,profile=1,before='A'*64,after=intent.target.sha,size=1200)
        for bad in (dict(r,key=-2),dict(r,sequence=7),dict(r,generation=8),dict(r,slot=5),dict(r,after='F'*64)):
            with self.assertRaises(MigrationRejected):m.confirm_restore(intent,bad,observed_current_sha='A'*64)
        self.assertEqual(m.snapshot(),old)
        m.confirm_restore(intent,r,observed_current_sha='A'*64);self.assertEqual(m.snapshot()['flagCnt'],0)
        self.assertEqual(m.phase,'restore-confirmed-stop');self.assertEqual(m.slots[-2].slot,5)
        with self.assertRaises(MigrationRejected):m.plan_capture()
    def test_old_actual_receipts_not_relabelled(self):
        a=json.loads(NATIVE.read_text());rows=a['completedCaptures'];self.assertEqual(len(rows),3)
        self.assertTrue(all(x['capture']['sha']==x['observedNormalSha'] for x in rows))
        m=model(SHALLOW);m.plan_capture()
        for row in rows:
            with self.assertRaises(MigrationRejected):m.before(worker=1,capture=row['capture'],chooser=row['nextChooser'],observed_sha=row['observedNormalSha'],imported=m.snapshot())
        self.assertEqual(m.seq,0)
    def test_natural_requires_prior_plan_and_true_boundary(self):
        m=model(SHALLOW);p=m.plan_capture();a,n,s=bind(m,p);finish(m,n,s)
        with self.assertRaises(MigrationRejected):m.plan_capture() # no longer in actual fight
        # Recreate correctly, plan while active, then verify exact successor.
        m=model(SHALLOW);p=m.plan_capture();a,n,s=bind(m,p);p=m.plan_capture();finish(m,n,s)
        a,q,h=receipt(p)
        for bad in (dict(a,saveAck='unknown'),dict(a,countdown=0),dict(a,boardSession=101),dict(a,savedRound=99),dict(a,savedWave=19),dict(a,slot=5),dict(a,sequence=3)):
            with self.assertRaises(MigrationRejected):m.before(worker=2,capture=bad,chooser=q,observed_sha=h,imported=m.snapshot())
        self.assertEqual(m.seq,1);self.assertEqual(m.slots[-2].sequence,1)
        bind(m,p);self.assertEqual(m.capture.slot,0)

if __name__=='__main__':unittest.main(verbosity=2)
