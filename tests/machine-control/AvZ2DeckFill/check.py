import pathlib,sys,importlib.util,unittest
root=pathlib.Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location("fill",root/"tools/avz-next/v2rt/host.py")
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
def state(slots=10,available=range(88),selected=()):
    return dict(slots=slots,available=list(available),selected=[dict(slot=i+1,seed=key,settled=True,locked=locked) for i,(key,locked) in enumerate(selected)])
class Tests(unittest.TestCase):
    def test_order_and_native_ordinary_fill(self):
        self.assertEqual(h._complete_deck((8,16,27,10,25,9,62),state()),(8,16,27,10,25,9,62,0,1,17))
    def test_no_imitator_fill(self):
        self.assertEqual(h._complete_deck((8,),state(3,[8,48,49,1,9])),(8,1,9))
    def test_unavailable(self):
        with self.assertRaises(RuntimeError):h._complete_deck((8,32),state(3,[8,0,1]))
    def test_short_ordinary_deck(self):
        with self.assertRaises(RuntimeError):h._complete_deck((8,),state(4,[8,9,62]))
    def test_locked(self):
        with self.assertRaises(RuntimeError):h._complete_deck((8,),state(4,selected=[(0,True)]))
        self.assertEqual(h._complete_deck((0,8),state(3,selected=[(0,True)])),(0,8,1))
    def test_excess(self):
        with self.assertRaises(RuntimeError):h._complete_deck((8,9,16),state(2))
if __name__=="__main__":unittest.main()
