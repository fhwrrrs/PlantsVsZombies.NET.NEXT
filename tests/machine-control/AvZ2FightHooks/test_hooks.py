"""Wire-level tests, not native gameplay."""
import os,pathlib,subprocess,tempfile,unittest,sys
HERE=pathlib.Path(__file__).resolve().parent
SDK=HERE.parents[2]/"tools/avz-next/v2rt"
sys.path.insert(0,str(SDK))
from host import _operation,_departure
def frame(t):
    return f"FRAME 4 {t} 0 -1 -1 100 5 0 0 1 0 0 0\nS 1 0 1 0\nEND\n"
class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix="avz7-hooks-")
        cls.exe=pathlib.Path(cls.temp.name)/"hooks"
        cls.stop_exe=pathlib.Path(cls.temp.name)/"stop"
        for exe,name in ((cls.exe,"hooks.cpp"),(cls.stop_exe,"stop.cpp")):
            subprocess.run(["g++","-std=c++20","-Wall","-Wextra","-Werror","-I"+str(SDK/"include"),str(SDK/"entry.cpp"),str(HERE/name),"-o",str(exe)],check=True)
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()
    def run_wire(self,data,hooks=True,exe=None):
        env=os.environ.copy();env.pop("PVZ_AVZ2_FIGHT_HOOKS",None)
        if hooks:env["PVZ_AVZ2_FIGHT_HOOKS"]="1"
        return subprocess.run([str(exe or self.exe)],input=data,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,timeout=8)
    def test_terminal(self):
        p=self.run_wire(frame(5)+frame(5)+frame(7)+"EXIT survival-transition 1\nR 1 cancelled-state-changed 9\nEND\n")
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(p.stdout,"READY 1\nHOOKS 1\nOP 1 wavecard 1 20 0 3 2\nEND\nEND\nEND\nDONE\n")
        self.assertIn("HOOKQA",p.stderr)
    def test_legacy_declines_hooks(self):
        p=self.run_wire("",False);self.assertEqual(p.returncode,2);self.assertIn("--fight-hooks",p.stderr)
    def test_disconnect_not_exit(self):
        p=self.run_wire(frame(5)+frame(7));self.assertEqual(p.returncode,2)
        self.assertNotIn("HOOKQA",p.stderr);self.assertNotIn("DONE",p.stdout)
    def test_bad_exit(self):
        for payload in ("EXIT paused 1\nR 1 cancelled-state-changed 9\nEND\n",
                        "EXIT survival-transition 0\nEND\n",
                        "EXIT survival-transition 1\nR 99 cancelled-state-changed 9\nEND\n",
                        "EXIT survival-transition 1\nR 1 pending 9\nEND\n"):
            with self.subTest(payload=payload):
                p=self.run_wire(frame(5)+frame(7)+payload);self.assertEqual(p.returncode,2,p.stderr)
                self.assertNotIn("HOOKQA",p.stderr);self.assertNotIn("DONE",p.stdout)
    def test_script_stop_not_exit(self):
        p=self.run_wire(frame(5),exe=self.stop_exe)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(p.stdout,"READY 1\nHOOKS 1\nDONE\n")
        self.assertEqual(p.stderr,"ENTER ONLY\n")
    def test_departure(self):
        initial=dict(boardSession=9,mode="Survival",survival=True,round=5,active=True,fightEnd=None)
        self.assertIsNone(_departure(initial,{**initial,"active":False}))
        self.assertEqual(_departure(initial,{**initial,"active":False,"fightEnd":"lost"}),"lost")
        self.assertEqual(_departure(initial,{**initial,"active":False,"fightEnd":"survival-transition"}),"survival-transition")
        self.assertEqual(_departure(initial,{**initial,"active":False,"round":6}),"survival-transition")
        self.assertEqual(_departure(initial,{**initial,"boardSession":None,"active":False}),"board-departed")
        with self.assertRaises(RuntimeError):_departure(initial,{**initial,"round":7})
    def test_native_schedule_wire(self):
        self.assertEqual(_operation("OP 1 wavecard 1 -95 0 3 2",0),(1,"wavecard",[1,-95,0,3,2]))
        for text in ("OP 1 wavecard 0 1 0 3 2","OP 1 wavecard 1 -1801 0 3 2","OP 1 wavecard 1 +1 0 3 2",
                     "OP 1 wavecard 1 30001 0 3 2","OP 1 wavecard 1 -0 0 3 2","OP 1 wavecard 1 1 99 3 2"):
            with self.subTest(text=text),self.assertRaises(ValueError):_operation(text,0)
if __name__=="__main__":unittest.main()
