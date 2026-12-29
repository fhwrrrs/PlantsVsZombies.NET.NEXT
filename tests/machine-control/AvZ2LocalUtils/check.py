"""Local utility behavior & real worker frame protocol, no game modification."""
import pathlib,subprocess,tempfile,unittest
here=pathlib.Path(__file__).resolve().parent;root=here.parents[2];sdk=root/'tools/avz-next/v2rt'
class Tests(unittest.TestCase):
    def test_local_random_logger_frame_aliases(self):
        with tempfile.TemporaryDirectory() as d:
            exe=pathlib.Path(d)/'qa'
            subprocess.run(['g++','-std=c++20','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),str(sdk/'entry.cpp'),str(here/'local.cpp'),'-o',str(exe)],check=True)
            wire='FRAME 2 10 0 -1 50 100 6 2 0 1 0 1 0\nS 1 8 1 0\nZ 1 23 3 500 300\nEND\n'
            p=subprocess.run([str(exe)],input=wire,text=True,capture_output=True,timeout=10)
            self.assertEqual(p.returncode,0,p.stderr[-500:])
            self.assertEqual(p.stdout,'READY 1\nDONE\n')
            self.assertNotIn('FILTERED',p.stderr)
            self.assertIn('NEXT [DEBUG] N (3, 8)',p.stderr)
            self.assertIn('NEXT [WARNING] Use PUFF to c(1, 4)',p.stderr)
            self.assertIn('NEXT [DEBUG] {escaped} a?b?',p.stderr)
            self.assertIn('<unsupported log format>',p.stderr)
            self.assertIn('NEXT [DEBUG] fallback 7',p.stderr)
            self.assertNotIn('\033',p.stderr)
            lines=p.stderr.splitlines()
            self.assertLessEqual(len(lines),1024)
            self.assertLessEqual(len(p.stderr.encode()),256*1024)
            self.assertLessEqual(max(len(l.encode()) for l in lines),511)
if __name__=='__main__':unittest.main()
