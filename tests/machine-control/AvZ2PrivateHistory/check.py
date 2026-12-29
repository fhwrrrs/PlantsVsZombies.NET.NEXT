"""Private history ring validation; synthetic transport records only."""
import base64,hashlib,pathlib,sys,unittest
SDK=pathlib.Path(__file__).resolve().parents[3]/'tools/avz-next/v2rt'
sys.path.insert(0,str(SDK))
from private_history import PrivateHistory
class Ring(unittest.TestCase):
    def ask(self,tick=10,blob=b'x'*32,mutate=None):
        def function(*args):
            if args==('sync','status'):return dict(ok=True,held=True,epoch=4,tick=tick)
            assert args==('avz-debug-capture',4,tick),args
            raw=dict(ok=True,profile='private-avz-history-v1',epoch=4,tick=tick,
                     sha256=hashlib.sha256(blob).hexdigest().upper(),size=len(blob),data=base64.b64encode(blob).decode(),
                     sun=100,wave=1,sunflower=False)
            if mutate:raw.update(mutate)
            return raw
        return function
    def start(self,h,count=4,start=2,interval=5):
        return h.command(self.ask(),dict(epoch=4,tick=10),['HISTORY','start',str(interval),str(count),str(start)])
    def capture(self,h,index,tick,blob=b'x'*32,mutate=None):
        return h.command(self.ask(tick,blob,mutate),dict(epoch=4,tick=tick),['HISTORY','capture',str(index)])
    def test_capacity(self):
        with PrivateHistory(byte_limit=70) as h:
            self.start(h)
            for i in range(5):self.capture(h,i+2,10+5*i)
            self.assertEqual((h.start,h.end,h.used),(5,7,64))
            self.assertEqual(sorted(x.name for x in h.root.iterdir()),['5.dat','6.dat'])
            h.command(self.ask(),dict(epoch=4,tick=30),['HISTORY','stop'])
            with self.assertRaises(ValueError):self.capture(h,7,35)
            root=h.root
        self.assertFalse(root.exists())
    def test_invalid_native_reply(self):
        for change in (dict(sha256='bad'),dict(size=31),dict(data='!!'),dict(epoch=9),dict(tick=9),dict(ok=False)):
            with self.subTest(change=change),PrivateHistory() as h:
                self.start(h)
                with self.assertRaises((ValueError,RuntimeError)):self.capture(h,2,10,mutate=change)
                self.assertFalse(h.rows);self.assertFalse(list(h.root.iterdir()))
    def test_out_of_order(self):
        with PrivateHistory() as h:
            self.start(h);self.capture(h,2,10)
            for index,tick in ((2,15),(4,15),(3,14),(3,16)):
                with self.assertRaises(ValueError):self.capture(h,index,tick)
            self.assertEqual((h.start,h.end,h.used),(2,3,32))
    def test_loss_of_lease(self):
        with PrivateHistory() as h:
            self.start(h);counter=0
            def ask(*args):
                nonlocal counter
                if args==('sync','status'):
                    counter+=1
                    return dict(held=counter==1,epoch=4,tick=10)
                return self.ask()(*args)
            with self.assertRaises(RuntimeError):h.command(ask,dict(epoch=4,tick=10),['HISTORY','capture','2'])
            self.assertFalse(h.rows);self.assertFalse(list(h.root.iterdir()))
    def test_bad_config(self):
        with PrivateHistory() as h:
            for count,start,interval in ((0,0,1),(2001,0,1),(1,-1,1),(1,0,0),(1,0,10001)):
                with self.assertRaises(ValueError):self.start(h,count,start,interval)
            self.assertFalse(h.configured)
    def test_viewer_controls_and_recovery(self):
        calls=[];viewed=[]
        def ask(*args):
            calls.append(args[0]);base=dict(ok=True,epoch=4,tick=20,sha256="LIVE")
            if args[0]=='avz-debug-freeze':return dict(base,frozen=True)
            if args[0]=='avz-debug-resume':return dict(base,frozen=False,sameBoard=True,sameEffect=True,sameBytes=True,sameRng=True)
            raise AssertionError(args)
        def viewer(index,data,meta):
            viewed.append(index)
            return dict(index=index,tick=meta['tick'],sha=meta['sha256'],sameSemantic=True,unique=100,pixelSha256='a'*64)
        frame=dict(epoch=4,tick=20)
        with PrivateHistory(viewer=viewer) as h:
            self.start(h);self.capture(h,2,10);self.capture(h,3,15);h.command(self.ask(),frame,['HISTORY','stop'])
            def op(*words):return h.command(ask,frame,['HISTORY',*words])
            self.assertEqual(op('show','1')[0],0);self.assertEqual(calls,[])
            self.assertEqual(op('play','2')[0],1);self.assertEqual(op('pauseplay')[0],1);self.assertEqual(op('step')[0],0)
            self.assertEqual(op('resumeplay')[0],1);self.assertEqual(op('step')[0],1);self.assertEqual(op('step')[0],0)
            self.assertEqual(op('stopplay')[0],1);self.assertEqual(viewed,[2,3])
            self.assertEqual(calls,['avz-debug-freeze','avz-debug-resume']*2)
            h.viewer=lambda *_: (_ for _ in ()).throw(RuntimeError('viewer failure'))
            with self.assertRaisesRegex(RuntimeError,'viewer failure'):op('show','2')
            self.assertEqual(calls[-2:],['avz-debug-freeze','avz-debug-resume'])
            h.viewer=viewer;(h.root/'2.dat').write_bytes(b'z'*32)
            with self.assertRaisesRegex(ValueError,'snapshot changed'):op('show','2')
            self.assertEqual(viewed,[2,3])
        with PrivateHistory() as h:
            self.start(h);self.capture(h,2,10);h.command(self.ask(),frame,['HISTORY','stop'])
            with self.assertRaises(ValueError):h.command(ask,frame,['HISTORY','show','2'])
if __name__=='__main__':unittest.main()
