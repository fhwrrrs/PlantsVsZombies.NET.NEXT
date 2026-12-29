"""Observe native-visible timers; no private zombie array and no old-wire fabrication."""
import importlib.util,os,pathlib,subprocess,tempfile,unittest
HERE=pathlib.Path(__file__).resolve().parent
SDK=HERE.parents[2]/"tools/avz-next/v2rt"
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load("zdetail_host",SDK/"host.py");replay=load("zdetail_replay",SDK/"research_replay.py")
def reply():
    return dict(ok=True,kind="full",epoch=2,tick=100,wave=1,waveStart=100,confirmedNextWaveIn=None,sun=50,rows=6,scene=2,complete=True,enemiesHidden=False,
        seeds=[],plants=[],zombies=[dict(id=11,type=0,row=2,x=500,hp=200,existTime=0,slowCountdown=100,freezeCountdown=30,fixationCountdown=5)],
        placeItemsHidden=False,placeItems=[])
class Checks(unittest.TestCase):
    def test_legacy_and_extended(self):
        old=list(h._encode(reply(),[]))
        items=list(h._encode(reply(),[],True))
        ext=list(h._encode(reply(),[],True,zombie_detail=True))
        self.assertEqual(ext[-3:],["ZDETAIL 1","ZD 11 0 100 30 5","END"])
        self.assertEqual(items[:-1],ext[:-3]);self.assertEqual(old[:-1],items[:-2])
        for wire in(old,items,ext):self.assertEqual(replay.Sequence().input(wire),(2,100))
    def test_unknown_and_hidden(self):
        r=reply();r["zombies"][0]["slowCountdown"]=None
        self.assertEqual(list(h._encode(r,[],False,zombie_detail=True))[-2],"ZD 11 0 -1 30 5")
        for mut in(lambda f:f.update(enemiesHidden=True),lambda f:f.update(scene=3),
                   lambda f:f["zombies"][0].update(existTime=-10),
                   lambda f:f["zombies"][0].pop("freezeCountdown"),
                   lambda f:f["zombies"].append(f["zombies"][0])):
            r=reply();mut(r)
            with self.assertRaises(ValueError):list(h._encode(r,[],False,zombie_detail=True))
        r=reply();r.update(enemiesHidden=True,scene=3,zombies=[],placeItemsHidden=True)
        lines=list(h._encode(r,[],True,zombie_detail=True));self.assertEqual(lines[-2],"ZDETAIL 0")
        self.assertEqual(replay.Sequence().input(lines),(2,100))
    def test_wire_rejects_id_count_or_unsupported_values(self):
        ext=list(h._encode(reply(),[],True,zombie_detail=True))
        for payload in(ext[:-2]+["ZD 12 0 100 30 5","END"],
                       ext[:-3]+["ZDETAIL 2",*ext[-2:]],
                       ext[:-2]+["ZD 11 0 -10 30 5","END"],
                       ext[:-2]+["ZD 11 0 100 30 5","ZD 11 0 100 30 5","END"]):
            with self.assertRaises(ValueError):replay.Sequence().input(payload)
    def test_delta_only_updates_and_removes_visible_id(self):
        f=h.Frames();f.apply(reply())
        r=reply();r.update(kind="delta",tick=101,baseTick=100);r["zombies"][0]["slowCountdown"]=99
        self.assertEqual(f.apply(r)["zombies"][0]["slowCountdown"],99)
        r=reply();r.update(kind="delta",tick=102,baseTick=101,zombies=[],removedZombies=[11],enemiesHidden=True,scene=3,placeItemsHidden=True)
        self.assertEqual(f.apply(r)["zombies"],[])
        self.assertEqual(list(h._encode(f.frame,[],True,zombie_detail=True))[-2],"ZDETAIL 0")
    def test_native_entry_and_recording(self):
        with tempfile.TemporaryDirectory() as d:
            exe=pathlib.Path(d)/"query"
            subprocess.run(["g++","-std=c++20","-Wall","-Wextra","-Werror","-I"+str(SDK/"include"),str(SDK/"entry.cpp"),str(HERE/"query.cpp"),"-o",str(exe)],check=True)
            old=list(h._encode(reply(),[]));ext=list(h._encode(reply(),[],True,zombie_detail=True))
            env=dict(os.environ,PVZ_AVZ2_ZOMBIE_DETAIL="1",PVZ_AVZ2_PLACE_ITEMS="1")
            def run(lines):return subprocess.run([str(exe)],input="\n".join(lines)+"\n",text=True,capture_output=True,env=env,timeout=8)
            good=run(ext);self.assertEqual((good.returncode,good.stdout),(0,"READY 4\nDONE\n"),good.stderr)
            unknown=run(old);self.assertEqual(unknown.returncode,2);self.assertIn("timer unavailable",unknown.stderr)
            unknown=run(ext[:-2]+["ZD 11 0 -1 30 5","END"]);self.assertEqual(unknown.returncode,2);self.assertIn("timer unavailable",unknown.stderr)
            bad=run(ext[:-2]+["ZD 99 0 100 30 5","END"]);self.assertEqual(bad.returncode,2)
            recfile=pathlib.Path(d)/"record.jsonl";rec=replay.Recorder(recfile)
            rec(dict(kind="input-wire",records=ext));rec(dict(kind="output-wire",records=["DONE"]));rec.close(success=True)
            result=replay.replay(recfile,exe,timeout=10)
            self.assertTrue(result["ok"],result)
            self.assertEqual(result["framesCompared"],1)
if __name__=="__main__":unittest.main()
