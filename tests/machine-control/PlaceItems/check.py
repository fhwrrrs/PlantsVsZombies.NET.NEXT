"""Bounded optional item wire: host, C++20 entry, and old/new replay formats."""
import copy,importlib.util,os,pathlib,subprocess,tempfile,unittest
HERE=pathlib.Path(__file__).resolve().parent
SDK=HERE.parents[2]/"tools/avz-next/v2rt"
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
h=load("items_host",SDK/"host.py");replay=load("items_replay",SDK/"research_replay.py")
def reply():
    return dict(ok=True,kind="full",epoch=2,tick=100,wave=1,waveStart=100,confirmedNextWaveIn=None,sun=50,rows=6,scene=2,
                complete=True,enemiesHidden=False,seeds=[],plants=[],zombies=[],placeItemsHidden=False,
                placeItems=[dict(id=311,type=3,row=2,col=3,value=None),dict(id=244,type=2,row=5,col=9,value=17999)])
class Checks(unittest.TestCase):
    def test_legacy_and_optional_encoding(self):
        f=reply()
        normal=list(h._encode(f,[]));ext=list(h._encode(f,[],True))
        self.assertEqual(normal,ext[:1]+["END"])
        self.assertEqual(ext[1:],["ITEMS 1 2","I 3 2 3 -1","I 2 5 9 17999","END"])
        self.assertEqual(replay.Sequence().input(normal),(2,100))
        self.assertEqual(replay.Sequence().input(ext),(2,100))
    def test_hidden_and_invalid_tables(self):
        for mut in (
            lambda f:f.update(enemiesHidden=True),
            lambda f:f.update(scene=3),
            lambda f:f.update(placeItemsHidden=True),
            lambda f:f["placeItems"].append(f["placeItems"][0]),
            lambda f:f["placeItems"][0].update(value=1),
            lambda f:f["placeItems"][1].update(value=18001),
            lambda f:f["placeItems"][0].update(id=999),
        ):
            r=reply();mut(r)
            with self.assertRaises((ValueError,RuntimeError)):h.Frames().apply(r)
        r=reply();r.update(enemiesHidden=True,scene=3,placeItemsHidden=True,placeItems=[])
        self.assertEqual(list(h._encode(h.Frames().apply(r),[],True))[1:],["ITEMS 0 0","END"])
    def test_delta_replaces_items(self):
        f=h.Frames();f.apply(reply())
        r=reply();r.update(kind="delta",tick=101,baseTick=100,placeItems=[])
        self.assertEqual(f.apply(r)["placeItems"],[])
        r=reply();r.update(kind="delta",tick=102,baseTick=101)
        del r["placeItems"];del r["placeItemsHidden"]
        self.assertNotIn("placeItems",f.apply(r))
    def test_replay_rejects_hidden_value_duplicate_and_counts(self):
        base=list(h._encode(reply(),[],True))
        for records in (base[:1]+["ITEMS 0 2",*base[2:]],base[:3]+["I 3 2 3 -1","END"],
                        base[:2]+["I 3 2 3 7",*base[3:]],base[:1]+["ITEMS 1 3",*base[2:]]):
            with self.assertRaises(ValueError):replay.Sequence().input(records)
    def test_cpp_actual_entry(self):
        with tempfile.TemporaryDirectory() as d:
            exe=pathlib.Path(d)/"query"
            subprocess.run(["g++","-std=c++20","-Wall","-Wextra","-Werror","-I"+str(SDK/"include"),str(SDK/"entry.cpp"),str(HERE/"query.cpp"),"-o",str(exe)],check=True)
            ext=list(h._encode(reply(),[],True));legacy=list(h._encode(reply(),[]))
            env=dict(os.environ,PVZ_AVZ2_PLACE_ITEMS="1")
            def run(w):return subprocess.run([str(exe)],input="\n".join(w)+"\n",text=True,capture_output=True,env=env,timeout=10)
            good=run(ext);self.assertEqual((good.returncode,good.stdout),(0,"READY 2\nDONE\n"),good.stderr)
            unavailable=run(legacy);self.assertEqual(unavailable.returncode,2);self.assertIn("observation unavailable",unavailable.stderr)
            hidden=run(ext[:1]+["ITEMS 0 0","END"]);self.assertEqual(hidden.returncode,2);self.assertIn("observation unavailable",hidden.stderr)
            recording=pathlib.Path(d)/"items.jsonl"
            rec=replay.Recorder(recording)
            rec(dict(kind="input-wire",records=ext))
            rec(dict(kind="output-wire",records=["DONE"]))
            rec.close(success=True)
            result=replay.replay(recording,exe,timeout=10)
            self.assertTrue(result["ok"],result)
            self.assertEqual(result["framesCompared"],1)
if __name__=="__main__":unittest.main()
