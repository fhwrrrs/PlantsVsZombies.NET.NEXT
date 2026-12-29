"""Independent ZSTATE protocol, legacy records, and frame-scoped animation."""
import importlib.util,os,pathlib,subprocess,tempfile,unittest
HERE=pathlib.Path(__file__).resolve().parent
SDK=HERE.parents[2]/"tools/avz-next/v2rt"
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load("zstate_host",SDK/"host.py");replay=load("zstate_replay",SDK/"research_replay.py")
def reply(t=100):
 d=t-100
 return dict(ok=True,kind="full",epoch=2,tick=t,wave=1,waveStart=100,confirmedNextWaveIn=None,sun=50,rows=6,scene=2,complete=True,enemiesHidden=False,
  seeds=[],plants=[],zombies=[
   dict(id=11,type=23,row=5,x=500,hp=200,existTime=0+d,slowCountdown=0,freezeCountdown=0,fixationCountdown=0,ordinate=420,state=70,stateCountdown=None,circulationRate=.25+.25*d),
   dict(id=12,type=15,row=2,x=500,hp=200,existTime=0+d,slowCountdown=0,freezeCountdown=0,fixationCountdown=0,ordinate=234.5,state=16,stateCountdown=110-d,circulationRate=.2)],
  placeItemsHidden=False,placeItems=[])
class Checks(unittest.TestCase):
 def test_wire_legacy_and_optional(self):
  old=list(h._encode(reply(),[],True,True,True))
  ext=list(h._encode(reply(),[],True,True,True,zombie_state=True))
  self.assertEqual(old[:-1],ext[:-4])
  self.assertEqual(ext[-4:],["ZSTATE 2","ZS 11 420 70 -1 0.25","ZS 12 234.5 16 110 0.2","END"])
  self.assertEqual(replay.Sequence().input(old),(2,100));self.assertEqual(replay.Sequence().input(ext),(2,100))
 def test_unknown_and_hidden(self):
  f=reply();f["zombies"][0].update(state=None,circulationRate=None)
  self.assertIn("ZS 11 420 -1 -1 -1",list(h._encode(f,[],False,False,False,zombie_state=True)))
  for mut in (lambda f:f.update(enemiesHidden=True),lambda f:f.update(scene=3),
      lambda f:f["zombies"][0].update(stateCountdown=10),
      lambda f:f["zombies"][0].update(ordinate=600),
      lambda f:f["zombies"][0].update(circulationRate=float("nan")),
      lambda f:f["zombies"][0].pop("state"),
      lambda f:f["zombies"].append(f["zombies"][0])):
   f=reply();mut(f)
   with self.assertRaises(ValueError):list(h._encode(f,[],False,False,False,zombie_state=True))
  f=reply();f.update(zombies=[],enemiesHidden=True,scene=3,placeItemsHidden=True)
  ext=list(h._encode(f,[],True,True,True,zombie_state=True))
  self.assertEqual(ext[-2],"ZSTATE 0");self.assertEqual(replay.Sequence().input(ext),(2,100))
 def test_replay_rejects_bad_rows(self):
  ext=list(h._encode(reply(),[],True,True,True,zombie_state=True))
  for rows in (
      ext[:-3]+["ZS 77 420 70 -1 .25",*ext[-2:]],
      ext[:-4]+["ZSTATE 3",*ext[-3:]],
      ext[:-3]+["ZS 11 420 70 100 .25",*ext[-2:]],
      ext[:-3]+["ZS 11 420 70 -1 1.1",*ext[-2:]],
      ext[:-3]+["ZS 11 nan 70 -1 .25",*ext[-2:]]):
   with self.assertRaises(ValueError):replay.Sequence().input(rows)
 def test_native_entry_and_replay(self):
  with tempfile.TemporaryDirectory() as d:
   exe=pathlib.Path(d)/"query"
   subprocess.run(["g++","-std=c++20","-Wall","-Wextra","-Werror","-I"+str(SDK/"include"),str(SDK/"entry.cpp"),str(HERE/"query.cpp"),"-o",str(exe)],check=True)
   frames=[list(h._encode(reply(t),[],True,True,True,zombie_state=True)) for t in (100,101)]
   env=dict(os.environ,PVZ_AVZ2_ZSTATE="1")
   def run(rows):return subprocess.run([str(exe)],input="\n".join(rows)+"\n",text=True,capture_output=True,env=env,timeout=10)
   ok=run(frames[0]+frames[1]);self.assertEqual((ok.returncode,ok.stdout),(0,"READY 10\nEND\nDONE\n"),ok.stderr)
   old=run(list(h._encode(reply(),[],True,True,True)));self.assertEqual(old.returncode,2);self.assertIn("state unavailable",old.stderr)
   bad=run(frames[0][:-3]+["ZS 99 420 70 -1 .25",*frames[0][-2:]]);self.assertEqual(bad.returncode,2)
   record=pathlib.Path(d)/"record.jsonl";rec=replay.Recorder(record)
   for inp,out in zip(frames,(["END"],["DONE"])):
    rec(dict(kind="input-wire",records=inp));rec(dict(kind="output-wire",records=out))
   rec.close(success=True)
   result=replay.replay(record,exe,timeout=10);self.assertTrue(result["ok"],result);self.assertEqual(result["framesCompared"],2)
if __name__=="__main__":unittest.main()
