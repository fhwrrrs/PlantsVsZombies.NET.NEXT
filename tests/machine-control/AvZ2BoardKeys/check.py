"""Trusted generated C++ worker and synthetic protocol edge negatives."""
import importlib.util,pathlib,os,subprocess,tempfile,unittest
root=pathlib.Path(__file__).resolve().parents[3];sdk=root/"tools/avz-next/v2rt"
spec=importlib.util.spec_from_file_location("host",sdk/"host.py")
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
src="""#include <avz.h>
#include <cstdlib>
void AScript(){auto k=std::getenv("QA_KEY");AConnect(k?*k:'p',[]{AvZNext::RequestStop();});}
"""
class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();p=pathlib.Path(cls.tmp.name);(p/"self.cpp").write_text(src);cls.exe=p/"worker"
        subprocess.run(["g++","-std=c++23","-pedantic-errors","-Wall","-Wextra","-Werror","-I"+str(sdk/"include"),str(sdk/"entry.cpp"),str(p/"self.cpp"),"-o",str(cls.exe)],check=True)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def run_key(self,enabled,key,wire="",mouse=False):
        env=dict(os.environ,QA_KEY=key);env.pop("PVZ_AVZ2_BOARD_KEYS",None)
        if enabled:env["PVZ_AVZ2_BOARD_KEYS"]="1"
        env.pop("PVZ_AVZ2_BOARD_MOUSE",None)
        if mouse:env["PVZ_AVZ2_BOARD_MOUSE"]="1"
        return subprocess.run([self.exe],env=env,input=wire,text=True,capture_output=True,timeout=5)
    def test_opt_in_required(self):
        p=self.run_key(False,"P");self.assertEqual(p.returncode,2);self.assertIn("requires startup",p.stderr)
    def test_invalid_key(self):
        for char in (" ","[","?"):
            self.assertEqual(self.run_key(True,char).returncode,2)
    def test_normalized_registration(self):
        p=self.run_key(True,"p");self.assertIn("KEYTRIG 1 80",p.stdout)
    def test_no_active_registration(self):
        with self.assertRaises(ValueError):h.run_live(None,None,board_keys=True)
        with self.assertRaises(ValueError):h.run_live(None,None,board_keys=True,exact_sync=True,active_script=True)
    def test_wire_unregistered_and_duplicate(self):
        frame="FRAME 2 10 0 -1 50 150 6 2 0 1 0 0 0\nS 1 0 1 0\n"
        positive=self.run_key(True,"P",frame+"BOARDKEYS 1\nBK 80\nEND\n")
        self.assertEqual(positive.returncode,0,positive.stderr);self.assertIn("DONE",positive.stdout)
        # Frame validation fails closed for undeclared or duplicate event codes.
        for block in ("BOARDKEYS 1\nBK 88","BOARDKEYS 2\nBK 80\nBK 80"):
            self.assertEqual(self.run_key(True,"P",frame+block+"\nEND\n").returncode,2)
    def test_pointer_wire(self):
        frame="FRAME 2 10 0 -1 50 150 6 2 0 1 0 0 0\nS 1 0 1 0\nBOARDKEYS 1\nBK 80\n"
        for block in ("BOARDMOUSE 1\nBM 80 1 400","BOARDMOUSE 1\nBM 80 -1 -1"):
            p=self.run_key(True,"P",frame+block+"\nEND\n",True)
            self.assertEqual(p.returncode,0,p.stderr)
        for block in ("", "BOARDMOUSE 1\nBM 88 1 400", "BOARDMOUSE 1\nBM 80 -1 400", "BOARDMOUSE 1\nBM 80 7 400", "BOARDMOUSE 1\nBM 80 1 950", "BOARDMOUSE 2\nBM 80 1 400\nBM 80 2 700"):
            self.assertEqual(self.run_key(True,"P",frame+block+"\nEND\n",True).returncode,2)
        self.assertEqual(self.run_key(True,"P",frame+"BOARDMOUSE 1\nBM 80 1 400\nEND\n").returncode,2)
        self.assertEqual(self.run_key(False,"P",mouse=True).returncode,2)
        with self.assertRaises(ValueError):h.run_live(None,None,board_mouse=True)
if __name__=="__main__":unittest.main()
