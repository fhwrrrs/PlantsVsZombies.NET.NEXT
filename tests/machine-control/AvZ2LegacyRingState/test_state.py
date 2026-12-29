"""Self-authored synthetic lifecycle + separately captured genuine native rows.
Never compiles/executes third-party sources. Pass an already built fixture.
"""
import pathlib, sys, subprocess, unittest, hashlib, json, copy
ROOT=pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tools/avz-next/v2rt'))
from legacy_ring_state import *
PINS=list(SPECS)
EXE=pathlib.Path(sys.argv.pop(1)).resolve()
NATIVE=pathlib.Path(sys.argv.pop(1))
LIFECYCLE=pathlib.Path(sys.argv.pop(1)).resolve()

def wire(m,w,stage,state):
    line=' '.join(['RINGSTATE',str(w),stage,*[str(int(state[k])) for k,_ in m.spec.initial]])
    result=subprocess.run([str(EXE)],input=line+'\n',text=True,capture_output=True,check=True,timeout=5).stdout.splitlines()
    assert result[0]=='KEY '+str(signed_key(state['flagCnt']))
    return parse_state_line(m.spec,result[1],w,stage)

def synthetic(m, seq):
    tick=1000*seq; sha=hashlib.sha256(f'own synthetic test {seq}'.encode()).hexdigest().upper()
    return dict(capture=dict(sequence=str(seq),slot=str((seq-1)%5),round=str(seq-1),flags=str(2*seq),wave='20',waves='20',tick=str(tick),countdown='1',bytes='1000',sha=sha),
        chooser=dict(ok=True,boardSession=9,mode=f'SurvivalEndlessStage{m.spec.mode-10}',survival=True,round=seq,wave=0,phase='chooser',active=False,epoch=2*seq+1,tick=tick+1),observed_sha=sha)

def start(m,w,row=None):
    row=row or synthetic(m,w)
    cap=m.before(worker=w,imported=wire(m,w,'IMPORT',m.snapshot()),**row)
    s=m.snapshot();s['flagCnt']+=2
    for k,v in [('stopTickSkip',False),('cobCannonUsable',True),('isNeedSyc',False),('isBoxExplode',False),('isCobUsable',True),('isNeedFire',False)]:
        if k in s:s[k]=v
    if m.spec.goal and s['flagCnt']>240000:s.update(flagCnt=0,achieveGoal=True)
    n=dict(row['chooser'],active=True,phase='playing',tick=cap.tick+2)
    m.enter(w,n,wire(m,w,'ENTER',s));return s,n

def stop(m,w,s,n,lost=False,explicit=False):
    if explicit:s['isNeedSL']=True
    after=dict(s)
    if m.spec.explicit:after['isNeedSL']=False
    if (m.spec.explicit and explicit) or (not m.spec.explicit and lost and not s.get('achieveGoal')):
        after['flagCnt']=s['flagCnt']-10 if m.spec.explicit else max(0,s['flagCnt']-10)
        if not m.spec.explicit:after['usedSLCnt']+=1
    terminal=dict(n,active=False,phase='lost' if lost else 'chooser',fightEnd='lost' if lost else 'survival-transition',round=n['round']+(0 if lost else 1))
    return m.exit(w,terminal,wire(m,w,'PREEXIT',s),wire(m,w,'EXIT',after),all_native_acks=True)

class Tests(unittest.TestCase):
    def model(self,p):return LegacyRingState(p,private_fixture=True,profile_id=1)
    def test_five_profiles_five_slots_and_restore(self):
        for p in PINS:
            with self.subTest(p=p):
                m=self.model(p);initial=m.snapshot()['flagCnt']
                for w in range(1,6):
                    s,n=start(m,w)
                    if w<5:
                        if 'safe' in s:s['safe']=False
                        if 'cobFixingRow' in s:s.update(cobFixingRow=2,cobFixingCol=6,stopTickSkip=True)
                        if 'usedSLCnt' in s:s['usedSLCnt']+=1
                        if 'slNum' in s:s['slNum']+=1
                        self.assertIsNone(stop(m,w,s,n))
                    elif p==PINS[3]:
                        # -2 and +8 are DIFFERENT filenames, so at the fifth
                        # entry (flag now +8) the old positive key is absent.
                        with self.assertRaisesRegex(MigrationRejected,'historical key'):stop(m,w,s,n,lost=True,explicit=True)
                        self.assertEqual(m.phase,'fight')
                    else:
                        old=m.snapshot();intent=stop(m,w,s,n,lost=True,explicit=m.spec.explicit)
                        self.assertEqual(intent.target.key,signed_key(initial));self.assertEqual(intent.target.slot,0)
                        self.assertEqual(m.snapshot(),old)
                        r=dict(ok=True,result='restored',slot=0,mode=m.spec.mode,profile=1,before='A'*64,after=intent.target.sha,size=1024)
                        with self.assertRaisesRegex(MigrationRejected,'ACK mismatch'):m.confirm_restore(intent,dict(r,profile=2),observed_current_sha='A'*64)
                        with self.assertRaisesRegex(MigrationRejected,'current SHA'):m.confirm_restore(intent,r,observed_current_sha='B'*64)
                        self.assertEqual(m.snapshot(),old)
                        m.confirm_restore(intent,r,observed_current_sha='A'*64)
                        self.assertEqual(m.snapshot()['flagCnt'],initial);self.assertEqual(m.phase,'restore-confirmed-stop')
                        with self.assertRaises(MigrationRejected):m.confirm_restore(intent,r,observed_current_sha='A'*64)
    def test_negative_key_capacity(self):
        m=self.model(PINS[3]);keys=[]
        for w in range(1,6):
            s,n=start(m,w);keys.append(m.capture.key);stop(m,w,s,n)
        self.assertEqual(keys,[-2,0,2,4,6]);self.assertEqual(signed_key(m.snapshot()['flagCnt']),8)
        with self.assertRaisesRegex(MigrationRejected,'capacity/key collision'):m.check_next_slot(m.snapshot()['flagCnt'])
        with self.assertRaisesRegex(MigrationRejected,'capacity/key collision'): start(m,6)
        self.assertEqual(sorted(m.slots),[-2,0,2,4,6]);self.assertEqual(m.seq,5)
    def test_same_key_overwrite(self):
        m=self.model(PINS[0]);old=None
        for w in range(1,7):
            s,n=start(m,w);stop(m,w,s,n)
            if w==1:old=m.capture
        self.assertEqual(m.slots[0].sequence,6);self.assertNotEqual(m.slots[0].sha,old.sha)
    def test_early_missing_pin_or_state(self):
        with self.assertRaises(MigrationRejected):LegacyRingState(PINS[0],profile_id=1)
        with self.assertRaises(MigrationRejected):LegacyRingState('bad',private_fixture=True,profile_id=1)
        m=self.model(PINS[0]);r=synthetic(m,1)
        with self.assertRaises(MigrationRejected):m.before(worker=1,capture=None,chooser=r['chooser'],observed_sha=r['observed_sha'],imported=m.snapshot())
        with self.assertRaisesRegex(MigrationRejected,'unknown/missing'):validate_state(m.spec,dict(m.snapshot(),evil='path'))
        with self.assertRaisesRegex(MigrationRejected,'boolean'):validate_state(m.spec,dict(m.snapshot(),safe=1))
        with self.assertRaisesRegex(MigrationRejected,'stale worker'):parse_state_line(m.spec,'RINGSTATE 2 IMPORT 0 0 1',1,'IMPORT')
        with self.assertRaisesRegex(MigrationRejected,'native capture gap'):m.before(worker=1,imported=m.snapshot(),**synthetic(m,2))
        with self.assertRaisesRegex(MigrationRejected,'SHA mismatch'):m.before(worker=1,imported=m.snapshot(),**dict(r,observed_sha='A'*64))
        with self.assertRaisesRegex(MigrationRejected,'next chooser'):m.before(worker=1,imported=m.snapshot(),**dict(r,chooser=dict(r['chooser'],active=True)))
        s,n=start(m,1)
        with self.assertRaisesRegex(MigrationRejected,'unresolved actions'):m.exit(1,dict(n,active=False),s,s)
        with self.assertRaisesRegex(MigrationRejected,'historical key'):stop(m,1,s,n,lost=True)
    def test_actual_native_record_rows(self):
        a=json.loads(NATIVE.read_text());rows=a['completedCaptures'];self.assertEqual(len(rows),3)
        m=self.model(PINS[2]);flags=[]
        for w,raw in enumerate(rows,1):
            r=dict(capture=raw['capture'],chooser=raw['nextChooser'],observed_sha=raw['observedNormalSha'])
            # Actual capture and next chooser bind real saved bytes evidence.
            # Entry/exit worker stimulus in this test is synthetic explicitly.
            if w>1:
                # Existing trace independently confirms real next chooser;
                # preceding scalar callback came from synthetic first-party worker.
                self.assertEqual(m.state['flagCnt'],2020+2*(w-1))
            s,n=start(m,w,r);flags.append(m.capture.key);stop(m,w,s,n)
        self.assertEqual(flags,[0,2,4]);self.assertEqual(m.state['flagCnt'],2026)
        self.assertEqual(a['result'],"RuntimeError: {'ok': False, 'error': 'deck-modal'}")
    def test_distinct_worker_processes_real_scalar_handoff(self):
        for idx,p in enumerate(PINS):
            m=self.model(p)
            for worker in range(1,6):
                loss=worker==5 and idx!=3
                line=' '.join(map(str,[idx,worker,int(loss),*[int(m.snapshot()[k]) for k,_ in m.spec.initial]]))
                # One fresh real C++ process per round; it computes the four
                # lifecycle records from only imported values, then exits.
                lines=subprocess.run([str(LIFECYCLE)],input=line+'\n',capture_output=True,text=True,check=True,timeout=5).stdout.splitlines()
                self.assertEqual(len(lines),4)
                imported,entered,pre,post=[parse_state_line(m.spec,l,worker,stage) for l,stage in zip(lines,['IMPORT','ENTER','PREEXIT','EXIT'])]
                row=synthetic(m,worker);m.before(worker=worker,imported=imported,**row)
                n=dict(row['chooser'],active=True,phase='playing',tick=m.capture.tick+2)
                m.enter(worker,n,entered)
                terminal=dict(n,active=False,phase='lost' if loss else 'chooser',fightEnd='lost' if loss else 'survival-transition',round=n['round']+(0 if loss else 1))
                result=m.exit(worker,terminal,pre,post,all_native_acks=True)
                if loss:self.assertIsNotNone(result);self.assertEqual(m.phase,'restore-pending')
                else:self.assertEqual(m.snapshot(),post)
            # None of the fixture workers can open, read, or write a save.
            if idx==3:self.assertEqual(m.snapshot()['slNum'],5)
    def test_signed_residue(self):
        m=self.model(PINS[0]);
        for val in (-2147483648,-2020,-12,-10,-9,-2,-1,0,1,2,8,9,10,2020,2147483647):
            state=m.snapshot();state['flagCnt']=val;self.assertEqual(wire(m,1,'IMPORT',state),state)
        self.assertEqual((signed_key(-2),signed_key(8)),(-2,8))
    def test_goal_termination(self):
        m=self.model(PINS[1]);m.state['flagCnt']=240000 # synthetic boundary only
        s,n=start(m,1);self.assertEqual((s['flagCnt'],s['achieveGoal']),(0,True));self.assertIsNone(stop(m,1,s,n,lost=True));self.assertEqual(m.phase,'stopped')
    def test_ordinary_or_unverified_terminal_refused(self):
        m=self.model(PINS[0]);s,n=start(m,1)
        with self.assertRaisesRegex(MigrationRejected,'departure provenance'):m.exit(1,dict(n,active=False,boardSession=None,phase='no-board'),s,s,all_native_acks=True)
        with self.assertRaisesRegex(MigrationRejected,'terminal phase'):m.exit(1,dict(n,active=False,phase='inactive'),s,s,all_native_acks=True)
        with self.assertRaisesRegex(MigrationRejected,'native loss'):m.exit(1,dict(n,active=False,phase='lost',fightEnd='lost',boardSession=2),s,s,all_native_acks=True)

if __name__=='__main__':unittest.main(verbosity=2)
