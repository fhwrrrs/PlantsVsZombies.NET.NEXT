"""Deterministic C++ observed-frame protocol tests, not gameplay measurements."""
import pathlib
import subprocess
import tempfile
import unittest

HERE=pathlib.Path(__file__).resolve().parent
SDK=HERE.parents[2]/"tools/avz-next/v2rt"

def frame(t,w,anchor,lead,sun,acks=(),hidden=False):
    lines=[f"FRAME 9 {t} {w} {anchor} {lead} {sun} 6 2 {int(hidden)} 2 1 {int(not hidden)} {len(acks)}",
           "S 1 1 1 0","S 2 62 0 300","P 44 0 3 1 100 0"]
    if not hidden:lines.append("Z 8 0 3 500 200")
    lines.extend(f"R {i} {result} {tick}" for i,result,tick in acks)
    return "\n".join([*lines,"END",""])

class TestSDK(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix="avz2-sdk-test-")
        cls.exe={}
        for name,source in (("runtime",HERE/"runtime.cpp"),("fog",HERE/"fog.cpp"),("timed",HERE/"timed_coroutine.cpp"),("observe",SDK/"examples/observe.cpp")):
            exe=pathlib.Path(cls.tmp.name)/name
            subprocess.run(["g++","-std=c++20","-Wall","-Wextra","-Werror","-I"+str(SDK/"include"),
                            str(SDK/"entry.cpp"),str(source),"-o",str(exe)],check=True)
            cls.exe[name]=exe
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def run_frames(self,name,wire):
        return subprocess.run([str(self.exe[name])],input=wire,text=True,capture_output=True,timeout=8)
    def test_coroutine_and_exact_observed_times(self):
        wire=frame(99,0,-1,1,50)+frame(99,0,-1,1,50)+frame(100,1,100,-1,100)
        wire+=frame(102,1,100,-1,100,[(1,"planted",101)])+frame(105,1,100,-1,100)
        wire+=frame(106,1,100,-1,100,[(2,"shoveled",106)])
        run=self.run_frames("runtime",wire)
        self.assertEqual(run.returncode,0,run.stderr)
        self.assertEqual(run.stdout,"READY 1\nEND\nEND\nOP 1 card 1 3 2\nEND\nEND\nOP 2 shovel 3 2 1\nEND\nDONE\n")
    def test_timed_coroutine_connection(self):
        run=self.run_frames("timed",frame(100,1,100,-1,100)+frame(102,1,100,-1,100)+frame(103,1,100,-1,100))
        self.assertEqual((run.returncode,run.stdout),(0,"READY 1\nEND\nEND\nDONE\n"),run.stderr)
    def test_hidden_is_unobservable(self):
        run=self.run_frames("fog",frame(10,0,-1,-1,100,hidden=True))
        self.assertEqual((run.returncode,run.stdout),(0,"READY 1\nDONE\n"),run.stderr)
    def test_host_reject_without_fake_pointer(self):
        # The sample asks for sunflower R3C1, not R3C2. Existing P 3,1 must
        # therefore be filtered out to make the example's condition true.
        first=frame(10,0,-1,-1,100).replace(" 2 1 1 0\n"," 2 0 1 0\n").replace("P 44 0 3 1 100 0\n","")
        second=frame(11,0,-1,-1,100,[(1,"stale-epoch",-1)]).replace(" 2 1 1 1\n"," 2 0 1 1\n").replace("P 44 0 3 1 100 0\n","")
        run=self.run_frames("observe",first+second)
        self.assertEqual(run.returncode,2)
        self.assertIn("OP 1 card 1 3 1",run.stdout)
        self.assertIn("stale-epoch",run.stderr)
        self.assertNotIn("DONE",run.stdout)
    def test_malformed_frames(self):
        bad=[frame(10,0,-1,-1,100,hidden=True).replace(" 2 1 0 0\n"," 2 1 1 0\n"),
             frame(10,0,-1,-1,100).replace("S 2 62","S 1 62"),
             frame(10,0,-1,-1,100,[(99,"planted",10)]),
             frame(10,0,-1,-1,100,[(99,"queued",10)]),
             frame(10,0,-1,-1,100)+frame(9,0,-1,-1,100),
             frame(10,0,-1,-1,100)+frame(11,0,-1,-1,100).replace("FRAME 9","FRAME 10")]
        for payload in bad:
            with self.subTest(payload=payload):
                run=self.run_frames("fog",payload)
                self.assertEqual(run.returncode,2,run.stderr)
                self.assertNotIn("DONE",run.stdout)
if __name__=="__main__":unittest.main()
