import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[3]/"tools/avz-next/v2rt"))
import host
def s(board=7,round=99,phase="playing",wave=1,mode="SurvivalEndlessStage3",end=None):
 return dict(boardSession=board,round=round if board else None,phase=phase,wave=wave,mode=mode,survival=board is not None,active=phase=="playing",fightEnd=end)
class Gate(unittest.TestCase):
 def test_native_chooser_not_pause(self):
  a=s()
  for b in [s(phase="inactive"),s(),s(phase="transition",wave=20,end="survival-transition"),s(round=100,phase="intro",wave=0),s(round=100,phase="chooser",wave=1)]:
   self.assertEqual(host._reload_transition(a,b,2),"wait")
  self.assertEqual(host._reload_transition(a,s(round=100,phase="chooser",wave=0),2),"ready")
 def test_main_only(self):
  a=s()
  self.assertEqual(host._reload_transition(a,s(round=100,phase="chooser",wave=0),1),"wait")
  self.assertEqual(host._reload_transition(a,s(round=102,phase="chooser",wave=0),1),"wait")
  self.assertEqual(host._reload_transition(a,s(board=None,phase="no-board"),1),"departed")
  self.assertEqual(host._reload_transition(a,s(board=8,round=0,phase="chooser",wave=0),1,True),"ready")
 def test_terminal_and_invalid(self):
  a=s()
  self.assertEqual(host._reload_transition(a,s(phase="lost",end="lost"),2),"lost")
  self.assertEqual(host._reload_transition(a,s(round=100,phase="chooser",wave=0),0),"disabled")
  for b in [s(round=101,phase="chooser",wave=0),s(round=98),s(mode="wrong"),s(round=100,phase="playing")]:
   with self.assertRaises(RuntimeError):host._reload_transition(a,b,2)
  with self.assertRaises(RuntimeError):host._reload_transition(a,a,2,True)
if __name__=="__main__":unittest.main()
