"""Offline regression: self-written real SDK C++ + restricted visible wire.
No real game process or save is opened in these tests.
"""
import hashlib
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=pathlib.Path(__file__).resolve().parents[3]
SDK=ROOT/"tools/avz-next/v2rt"
sys.path.insert(0,str(SDK))
import host
import research_replay as rr

SOURCE=r'''
#include <avz.h>
void AScript() {
    static long long request=0;
    AConnect([] {return request==0 && AGetMainObject()->Sun()==150 && AIsSeedUsable(ASUNFLOWER);},
             [] {ACard(ASUNFLOWER,2,3);request=AvZNext::LastRequestId();});
    AConnect([] {return request!=0;}, [] {
        if (auto* ack=AvZNext::Ack(request)) {
            if(ack->result!="planted")throw std::runtime_error("unexpected fixture ack");
            AvZNext::RequestStop();
        }
    });
}
'''

class FixtureGame:
    """Visible snapshots and acknowledgments only; not evidence of game behavior."""
    def __init__(self):
        self.tick=9;self.queued=False;self.calls=[]
    def ask(self,*fields,timeout):
        self.calls.append(fields)
        if fields[0]=="capabilities":return dict(ok=True,capabilities=["frame.visible.delta","runtime.now"])
        if fields[0]=="frame":
            self.tick+=1
            return dict(ok=True,kind="full",complete=True,epoch=2,tick=self.tick,wave=0,waveStart=None,
                        confirmedNextWaveIn=50,sun=100 if self.queued else 150,rows=6,scene=2,active=True,
                        enemiesHidden=False,seeds=[dict(slot=1,type=1,ready=not self.queued,cooldown=600 if self.queued else 0)],
                        plants=[dict(id=30,type=1,row=2,col=3,hp=300,asleep=False)] if self.queued else [],
                        zombies=[dict(id=55,type=0,row=4,x=300,hp=200)])
        if fields[0]=="nowop":
            assert fields[-4:]==("card",1,2,3),fields
            self.queued=True
            return dict(ok=True,id=8,result="queued")
        if fields[0]=="ack":return dict(ok=True,id=8,result="planted",observedTick=self.tick)
        raise AssertionError(fields)

def input_frame(t,hidden=False,receipt=None):
    rows=["FRAME 2 "+str(t)+" 0 -1 50 150 6 "+("3 1" if hidden else "2 0")+" 1 0 0 "+("1" if receipt else "0"),
          "S 1 1 1 0"]
    if receipt:rows.append(receipt)
    return rows+["END"]

def event(kind,records):return {"kind":kind+"-wire","records":records}
def pair(r,inp,out):
    r(event("input",inp));r(event("output",out))

class ResearchReplayChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix="trusted-avz2-offline-qa-")
        cls.d=pathlib.Path(cls.tmp.name)
        source=cls.d/"decision.cpp";source.write_text(SOURCE)
        alt=cls.d/"alternative.cpp";alt.write_text(SOURCE.replace("ACard(ASUNFLOWER,2,3)","ACard(ASUNFLOWER,2,4)"))
        cls.exe=cls.d/"trusted-decision";cls.alt=cls.d/"trusted-alternative"
        for cpp,exe in ((source,cls.exe),(alt,cls.alt)):
            subprocess.run(["g++","-std=c++20","-Wall","-Wextra","-Werror","-I"+str(SDK/"include"),str(SDK/"entry.cpp"),str(cpp),"-o",str(exe)],check=True)
        cls.log=cls.d/"actual-wire.jsonl"
        game=FixtureGame();rec=rr.Recorder(cls.log)
        ok=False
        try:
            result=host.run_live(game,str(cls.exe),10,0,8,rec)
            assert result["requests"]==1 and result["receipts"]==1 and result["frames"]==2,result
            ok=True
        finally:assert rec.close(success=ok),result
        assert sum(x[0]=="nowop" for x in game.calls)==1
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()

    def test_identical_cpp(self):
        report=rr.replay(self.log,self.exe,10)
        self.assertEqual(report,dict(ok=True,framesCompared=2,firstMismatch=None))
        f=rr.load(self.log)
        self.assertEqual(f[0]["output"],["OP 1 card 1 2 3","END"])
        self.assertEqual(f[1]["output"],["DONE"])
        self.assertEqual(f[1]["input"][-2],"R 1 planted 11")
        self.assertFalse(any("gameId" in line for line in self.log.read_text().splitlines()))
    def test_divergent_cpp(self):
        report=rr.replay(self.log,self.alt,10)
        self.assertFalse(report["ok"])
        self.assertEqual(report["firstMismatch"],dict(seq=1,epoch=2,tick=10,record=1,expected="OP 1 card 1 2 3",actual="OP 1 card 1 2 4"))
    def test_exclusive_path(self):
        original=self.log.read_bytes()
        with self.assertRaises(FileExistsError):rr.Recorder(self.log)
        self.assertEqual(self.log.read_bytes(),original)
    def test_interrupted_and_footer(self):
        raw=self.log.read_bytes()
        tests=[raw[:raw.rfind(b"\n",0,len(raw)-1)+1],raw[:-2],raw+b"x\n",
               raw.replace(b"OP 1 card 1 2 3",b"OP 1 card 1 2 4",1)]
        for i,data in enumerate(tests):
            p=self.d/f"bad{i}.jsonl";p.write_bytes(data)
            # A nonexistent executable must not be opened: invalid log preflight runs first.
            with self.assertRaises(ValueError):rr.replay(p,self.d/"does-not-exist")
    def test_fail_and_incomplete(self):
        p=self.d/"failed.jsonl";r=rr.Recorder(p)
        pair(r,input_frame(1),["END"])
        self.assertFalse(r.close(success=False))
        with self.assertRaises(ValueError):rr.load(p)
        p=self.d/"unfinished.jsonl";r=rr.Recorder(p)
        pair(r,input_frame(1),["END"])
        self.assertFalse(r.close(success=True))
        with self.assertRaises(ValueError):rr.load(p)
    def test_invalid_wire(self):
        invalid=[
            ["FRAME 2 1 0 -1 50 150 6 3 1 0 0 1 0","Z 55 0 1 300 100","END"],
            ["FRAME 2 1 0 -1 50 150 6 2 0 0 0 1 0","Z 55 0 1 800 100","END"],
            ["FRAME 2 1 0 -1 50 150 6 2 0 0 0 1 0","Z 55 0 1 nan 100","END"],
            ["FRAME 2 1 0 -1 50 150 6 2 0 0 0 0 1","R 1 planted 1","END"],
            ["FRAME 2 1 0 -1 50 150 6 2 0 0 0 0 0","READ memory 1","END"],
            ["X"*513],
            ["X"]*(rr.MAX_RECORDS+1),
        ]
        for i,inp in enumerate(invalid):
            p=self.d/f"invalid{i}.jsonl";r=rr.Recorder(p)
            with self.assertRaises(ValueError):r(event("input",inp))
            self.assertFalse(r.close(success=True))
            with self.assertRaises(ValueError):rr.load(p)
    def test_invalid_pair_sequence(self):
        for i,out in enumerate((["OP 1 shell x","END"],["DONE","END"])):
            r=rr.Recorder(self.d/f"output-invalid{i}.jsonl")
            r(event("input",input_frame(1)))
            with self.assertRaises(ValueError):r(event("output",out))
            self.assertFalse(r.close(success=True))
        r=rr.Recorder(self.d/"pending.jsonl")
        pair(r,input_frame(1),["OP 1 card 1 2 3","END"])
        r(event("input",input_frame(2)))
        with self.assertRaises(ValueError):r(event("output",["DONE"]))
        self.assertFalse(r.close(success=True))
        r=rr.Recorder(self.d/"regress.jsonl")
        pair(r,input_frame(2),["END"])
        with self.assertRaises(ValueError):r(event("input",input_frame(1)))
        self.assertFalse(r.close(success=True))
    def test_bound(self):
        r=rr.Recorder(self.d/"frame-cap.jsonl")
        with patch.object(rr,"MAX_FRAMES",1):
            pair(r,input_frame(1),["END"])
            with self.assertRaises(ValueError):r(event("input",input_frame(2)))
        self.assertFalse(r.close(success=True))
        p=self.d/"byte-cap.jsonl"
        with patch.object(rr,"MAX_FILE",1200):
            r=rr.Recorder(p)
            pair(r,input_frame(1),["END"])
            count=2
            with self.assertRaises(ValueError):
                while count<20:
                    pair(r,input_frame(count),["END"]);count+=1
            self.assertFalse(r.close(success=True))
            self.assertLessEqual(p.stat().st_size,1200)
    def test_digest_not_authority(self):
        # A maliciously constructed file recalculates its checksum. Still reject
        # hidden enemies and nonprotocol content; checksum is never authorization.
        header=rr._jsonline(rr.HEADER)
        inp=["FRAME 2 1 0 -1 50 150 6 3 1 0 0 1 0","Z 55 0 1 300 100","END"]
        frame=rr._jsonline(dict(kind="frame",seq=1,epoch=2,tick=1,input=inp,output=["DONE"]))
        footer=rr._jsonline(dict(kind="complete",frames=1,sha256=hashlib.sha256(header+frame).hexdigest()))
        p=self.d/"forged.jsonl";p.write_bytes(header+frame+footer)
        with self.assertRaises(ValueError):rr.load(p)

if __name__=="__main__":unittest.main()
