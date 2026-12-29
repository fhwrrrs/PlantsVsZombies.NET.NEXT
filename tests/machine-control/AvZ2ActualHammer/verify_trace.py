"""Compare independently recorded raw native and C++ hammer traces from one real run."""
import pathlib,sys
for name in sys.argv[1:]:
 raw={};cpp={};terminal=None
 for line in pathlib.Path(name).read_text().splitlines():
  a=line.split()
  if a[:2]==['LATEQA','HAMMER']:raw[int(a[2]),int(a[3])]=(int(a[4]),float(a[5]))
  elif a[:1]==['HAMMERQA'] and len(a)==5:cpp[int(a[1]),int(a[2])]=(int(a[3]),float(a[4]))
  elif a[:2]==['LATEQA','TERMINAL']:terminal=line
 common=raw.keys()&cpp.keys()
 if not common:
  print('INCONCLUSIVE no positive sample',name,'native',len(raw),'C++',len(cpp),'terminal',terminal)
  continue
 assert common==cpp.keys() and len(common)>=10
 assert all(raw[k][0]==cpp[k][0] for k in common)
 delta=max(abs(raw[k][1]-cpp[k][1]) for k in common);assert delta<=1e-6
 rates=[raw[k][1] for k in common];assert max(rates)-min(rates)>.05
 print('PASS actual native observation',name,'matched',len(common),'raw',len(raw),'max_delta',delta,'range',min(rates),max(rates),'terminal',terminal)
