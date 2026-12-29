import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[3]/"tools/avz-next/v2rt"))
import host
class Hud(unittest.TestCase):
 def test_valid(self):
  self.assertEqual(host._hud_record("HUD rect -10 20 80 40 1 4294902015 80"),("rect","-10","20","80","40","1","4294902015","80"))
  self.assertEqual(host._hud_record("HUD text 0 1 1 4294967295 0 0 80 e78ab6e68081")[-1],"e78ab6e68081")
 def test_invalid(self):
  for line in ["HUD rect 0 0 0 2 1 0 1","HUD rect 0 0 1 1 5 0 1","HUD rect 0 0 1 1 0 4294967296 1","HUD rect 0 0 1 1 0 0 3001","HUD text 0 1 1 0 0 0 80 ff","HUD text 0 1 1 0 0 0 80 00","HUD text 0 1 1 0 0 0 80 abc","HUD text 0 1 1 0 0 0 80 "+"61"*81]:
   with self.assertRaises((ValueError,UnicodeDecodeError)):host._hud_record(line)
if __name__=="__main__":unittest.main()
