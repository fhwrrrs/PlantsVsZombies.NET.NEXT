"""Unit test the SDK's host/protocol contract with a deterministic fake transport.
This is not a game-engine test; the real-board tests independently verify native receipts.
"""
import pathlib
import tempfile
import sys
import unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[3]/"tools/avz-next"))
from host import Plan,Operation,read_plan,drive

class Fake:
    def __init__(self,board=False,wrong=False,reject=None,legacy=False):
        self.calls=[];self.selections=[0,3];self.board=board
        self.wrong=wrong;self.reject=reject;self.legacy=legacy;self.ops=[]
        self.terminal={};self.first_poll=set()
    def ask(self,*args,timeout=60):
        self.calls.append(args)
        command=args[0]
        if command=="capabilities":
            return {"ok":True,"ordinaryOnly":True,"capabilities":[] if self.legacy else ["plan.stage","plan.waveop"]}
        if command=="deckstate":
            if self.board:return {"ok":False,"error":"no-deck-chooser"}
            return {"ok":True,"ready":True,"slots":4,"available":[0,3,14,35,62],
                    "selected":[{"slot":n+1,"seed":v,"locked":self.wrong and n==1,"settled":True}
                                for n,v in enumerate(self.selections)]}
        if command=="deckremove":
            slot=args[1];self.selections.pop(slot-1)
            return {"ok":True,"result":"card-removed","slot":slot}
        if command=="deckpick":
            seed=args[1];self.selections.append(seed)
            return {"ok":True,"result":"card-picked","seed":seed,"slot":len(self.selections)}
        if command=="deckstart":
            if self.reject=="deckstart":return {"ok":False,"error":"deck-modal"}
            self.board=True;return {"ok":True,"result":"deck-started"}
        if command=="snapshot":
            return {"ok":True,"active":self.board,"epoch":1,"state":{"seeds":[{}],"totalWaves":10}}
        if command=="stage":
            transition=args[1]
            if transition=="begin":return {"ok":True,"result":"staging"}
            if transition=="add":
                self.ops.append(args[2:])
                return {"ok":True,"result":"staged","count":len(self.ops)}
            if transition=="arm":
                for i,o in enumerate(self.ops,1): self.register(i,o[2])
                return {"ok":True,"result":"armed","ids":list(self.terminal)}
            if transition=="abort":return {"ok":True,"result":"aborted"}
        if command in ("waveop","wavecard"):
            id=len(self.terminal)+1
            self.register(id,args[4] if command=="waveop" else "card")
            return {"ok":True,"id":id}
        if command=="ack":
            id=args[1]
            if id not in self.first_poll:
                self.first_poll.add(id);return {"ok":True,"id":id,"result":"pending"}
            return {"ok":True,"id":id,"result":self.terminal[id]}
        raise AssertionError(args)
    def register(self,id,verb):
        if self.reject==verb:result="missed-lead"
        else: result={"list":"configured","ice":"configured","auto":"configured","rawcob":"fired",
                      "fire":"fired","recover":"fired","card":"planted","coffee":"planted"}[verb]
        self.terminal[id]=result

class TestSDKHost(unittest.TestCase):
    def test_parse(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"p"
            p.write_text("NEXT-AVZ-PLAN 1\n1 763 0 3 2\n",encoding="ascii")
            self.assertEqual(read_plan(p),[(1,763,0,3,2)])
            p.write_text("NEXT-AVZ-PLAN 2\ndeck 0 14 62 35\nop 1 -599 list 1 1 1 2 1\nop 2 -95 fire 1 2 770\nop 2 -80 coffee\n",encoding="ascii")
            self.assertEqual(read_plan(p),Plan((0,14,62,35),(Operation(1,-599,"list",(1,1,1,2,1)),Operation(2,-95,"fire",(1,2,770)),Operation(2,-80,"coffee",()))))
            for payload in ("op 1 -1801 coffee","deck 1 1","deck 48 62","op 1 10 fire 1 1 951",
                            "op 1 10 list 1 1 1 1 1","op 1 -8 unknown","op 1 1 card 48 1 10","op 1 1 coffee 0",
                            "op 1 0 coffee\ndeck 0","op 1 1 rawcob 3 9 4 800","op 1 1 fire 25 3 800"):
                p.write_text("NEXT-AVZ-PLAN 2\n"+payload+"\n",encoding="ascii")
                with self.subTest(payload=payload),self.assertRaises(ValueError):read_plan(p)
    def test_staged_order_and_native_receipts(self):
        f=Fake();plan=Plan((0,14,62,35),(Operation(1,-599,"list",(1,1,1)),Operation(2,-95,"fire",(1,2,770)),Operation(2,0,"coffee",())))
        receipts,_=drive(f,plan,5)
        commands=f.calls
        self.assertLess(commands.index(("stage","arm")),commands.index(("deckstart",)))
        self.assertLess(commands.index(("stage","add",1,-599,"list",1,1,1)),commands.index(("stage","arm")))
        self.assertEqual(f.selections,[0,14,62,35])
        self.assertEqual([r["result"] for r in receipts],["configured","fired","planted"])
    def test_locked_rejected_aborts_stage(self):
        f=Fake(wrong=True)
        with self.assertRaisesRegex(RuntimeError,"locked"):drive(f,Plan((0,14,62,35),(Operation(1,-95,"coffee",()),)),5)
        self.assertIn(("stage","abort"),f.calls)
        self.assertNotIn(("deckstart",),f.calls)
        self.assertNotIn(("deckremove",2),f.calls)
    def test_deck_warning_aborts_stage(self):
        f=Fake(reject="deckstart")
        with self.assertRaisesRegex(RuntimeError,"deck-modal"):drive(f,Plan((0,14,62,35),(Operation(1,-95,"coffee",()),)),5)
        self.assertIn(("stage","abort"),f.calls)
    def test_active_and_legacy(self):
        f=Fake(board=True)
        receipts,_=drive(f,Plan(None,(Operation(2,-95,"fire",(1,2,770)),)),5)
        self.assertIn(("waveop",1,2,-95,"fire",1,2,770),f.calls)
        self.assertEqual(receipts[0]["result"],"fired")
        f=Fake(board=True,legacy=True)
        self.assertEqual(drive(f,[(1,8,0,3,2)],5)[0][0]["result"],"planted")
        with self.assertRaisesRegex(RuntimeError,"lacks"):drive(f,Plan(None,(Operation(2,0,"coffee",()),)),5)
    def test_failed_operation_never_counted(self):
        f=Fake(board=True,reject="recover")
        with self.assertRaisesRegex(RuntimeError,"missed-lead"):
            drive(f,Plan(None,(Operation(2,-95,"recover",(1,2,770)),)),5)

if __name__=="__main__":unittest.main()
