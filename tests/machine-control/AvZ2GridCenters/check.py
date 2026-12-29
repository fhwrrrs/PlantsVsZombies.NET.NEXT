import pathlib,sys,unittest,copy
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[3]/"tools/avz-next/v2rt"))
import host
def table(rows=6):
 return dict(rows=rows,plantGeometry=True,gridCenters=[dict(row=r,col=c,x=80*c,y=100*r) for r in range(1,rows+1) for c in range(1,10)])
class Grid(unittest.TestCase):
 def test_complete_and_unknown(self):
  f=table();f['gridCenters'][8].update(x=None,y=None)
  p=host._grid_centers(f);self.assertEqual(len(p),54);self.assertEqual(p[8],(1,9,0,0,0))
  self.assertEqual(len(host._grid_centers(table(5))),45)
 def test_negatives(self):
  for change in ('short','duplicate','partial','bad-coordinate','no-geometry'):
   f=table()
   if change=='short':f['gridCenters'].pop()
   if change=='duplicate':f['gridCenters'][1]=copy.copy(f['gridCenters'][0])
   if change=='partial':f['gridCenters'][0]['x']=None
   if change=='bad-coordinate':f['gridCenters'][0]['x']=True
   if change=='no-geometry':f['plantGeometry']=False
   with self.assertRaises(ValueError):host._grid_centers(f)
if __name__=="__main__":unittest.main()
