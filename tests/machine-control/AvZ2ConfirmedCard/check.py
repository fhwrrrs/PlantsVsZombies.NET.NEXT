"""Unit protocol validation for the same held tick ACK; no external script."""
from pathlib import Path
import sys
import subprocess
import os
import tempfile
import unittest
HERE=Path(__file__).resolve().parent
SDK=HERE.parents[2]/'tools/avz-next/v2rt'
sys.path.insert(0,str(SDK))
import host

class NativeStub:
    def __init__(self,fail=None,result="planted"):
        self.calls=[];self.fail=fail;self.result=result;self.status_count=0
    def ask(self,*fields):
        self.calls.append(fields)
        if fields==("sync","status"):
            self.status_count+=1
            if self.fail=="early" and self.status_count==1 or self.fail=="late" and self.status_count==2:
                return dict(ok=True,held=False,epoch=4,tick=10)
            if self.fail=="wrong-epoch" and self.status_count==2:
                return dict(ok=True,held=True,epoch=5,tick=10)
            return dict(ok=True,held=True,epoch=4,tick=10)
        if fields[:2]==("sync","nowop"):
            assert fields==("sync","nowop",4,10,"card",1,2,3)
            if self.fail=="refuse":return dict(ok=False,error="sync-unavailable")
            return dict(ok=True,id=7,epoch=4,scheduledTick=11 if self.fail=="dispatch-tick" else 10,result="queued")
        if fields==("ack",7):
            if self.fail=="timeout":raise TimeoutError("native ACK missing")
            return dict(ok=True,id=8 if self.fail=="wrong-id" else 7,
                        observedTick=11 if self.fail=="ack-tick" else 10,
                        result="pending" if self.fail=="pending" else "not valid" if self.fail=="bad-value" else self.result)
        raise AssertionError(fields)

class Tests(unittest.TestCase):
    def test_success_and_real_rejections(self):
        for result in ("planted","seed-not-ready","illegal-cell:NeedsLilyPad","card-not-selected","occluded","dispatched-unconfirmed"):
            with self.subTest(result=result):
                stub=NativeStub(result=result)
                self.assertEqual(host._held_card_result(stub.ask,4,10,[1,2,3]),(7,result))
                self.assertEqual(len(stub.calls),4)
    def test_no_retry_after_failure(self):
        for fail in ("early","late","wrong-epoch","refuse","dispatch-tick","timeout","wrong-id","ack-tick","pending","bad-value"):
            with self.subTest(fail=fail):
                stub=NativeStub(fail)
                with self.assertRaises((RuntimeError,TimeoutError)):
                    host._held_card_result(stub.ask,4,10,[1,2,3])
                self.assertLessEqual(sum(x[:2]==("sync","nowop") for x in stub.calls),1)
                if fail=="early":self.assertEqual(stub.calls,[("sync","status")])
    def test_profile_gate(self):
        for kwargs in ({"confirmed_card":True},{"confirmed_card":True,"exact_sync":True,"card_proof":True},
                       {"confirmed_card":True,"exact_sync":True,"plant_effects":True}):
            with self.assertRaises(ValueError):host.run_live(None,None,**kwargs)
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix='avz38-confirm-wire-')
        cls.exe=Path(cls.tmp.name)/'fixture'
        subprocess.run(['g++','-std=c++23','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(SDK/'include'),
                        str(SDK/'entry.cpp'),str(HERE/'wire.cpp'),'-o',str(cls.exe)],check=True)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def run_wire(self,body,enabled=True):
        env=os.environ.copy();env.pop("PVZ_AVZ2_CONFIRMED_CARD",None)
        if enabled:env["PVZ_AVZ2_CONFIRMED_CARD"]="1"
        return subprocess.run([str(self.exe)],input=body,text=True,capture_output=True,env=env,timeout=10)
    def test_actual_cpp_protocol(self):
        head="FRAME 2 5 0 -1 -1 150 5 0 0 1 0 0 0\nS 1 1 1 0\nEND\n"
        r=self.run_wire(head+"SYNC_CARD_RESULT 1 5 planted\nSYNC_CARD_RESULT 2 5 seed-not-ready\n")
        self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,"READY 1\nCONFIRMEDCARD 1\nSYNC_CARD 1 1 2 3\nSYNC_CARD 2 101 2 4\nDONE\n")
        for body in ("","SYNC_CARD_RESULT 2 5 planted\n","SYNC_CARD_RESULT 1 6 planted\n","SYNC_CARD_RESULT 1 5 queued\n",
                     "SYNC_CARD_RESULT 1 5 planted excess\n","NOPE 1 5 planted\n"):
            r=self.run_wire(head+body)
            self.assertNotEqual(r.returncode,0,body)
            self.assertNotIn("SYNC_CARD 2",r.stdout)
        r=self.run_wire(head,False);self.assertNotEqual(r.returncode,0);self.assertNotIn("SYNC_CARD ",r.stdout)

if __name__=="__main__":unittest.main()
