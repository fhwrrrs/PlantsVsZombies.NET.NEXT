import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[3]/"tools/avz-next/v2rt"))
import host
class Position(unittest.TestCase):
 def test_known_unknown(self):
  f={"plantGeometry":True,"plants":[{"id":1,"position":{"x":-10,"y":80}},{"id":2,"position":None}]}
  self.assertEqual(host._plant_position(f),[(1,1,-10,80),(2,0,0,0)])
 def test_missing_and_malformed(self):
  for f in [{"plantGeometry":False,"plants":[]},{"plantGeometry":True,"plants":[{"id":1}]},
    {"plantGeometry":True,"plants":[{"id":1,"position":{"x":5000,"y":10}}]},
    {"plantGeometry":True,"plants":[{"id":1,"position":{"x":True,"y":10}}]},
    {"plantGeometry":True,"plants":[{"id":1,"position":{"x":1,"y":2,"z":3}}]}]:
   with self.assertRaises((ValueError,KeyError)):host._plant_position(f)
if __name__=="__main__":unittest.main()
