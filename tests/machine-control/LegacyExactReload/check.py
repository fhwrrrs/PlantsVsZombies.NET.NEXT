"""Host supervision contract; no mock combat presented as a 40-wave run."""
from pathlib import Path
from unittest.mock import patch
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/"tools/avz-next/v2rt"))
import host
def state(round=500,board=7,phase="chooser"):
    return dict(boardSession=board,round=round,mode="SurvivalEndlessStage3",survival=True,phase=phase,wave=0,active=False,epoch=round,tick=123,fightEnd=None)
class Supervisor(unittest.TestCase):
    def run_scope(self, max_rounds=3, **kw):
        count=[];opts=kw.pop("results",[{}]*max_rounds)
        nexts=iter(kw.pop("nexts",[state(501+i) for i in range(max_rounds-1)]))
        def live(*args,**scope):
            count.append(scope)
            idx=len(count)-1
            self.assertEqual(scope["_legacy_bound"],max_rounds)
            if idx:
                self.assertEqual(scope["_legacy_expected"]["lastTicket"],idx*2)
                self.assertEqual(scope["_legacy_expected"]["round"],500+idx)
            result=dict(reloadMode=2,initialFight=state(500+idx),fightExit="survival-transition",legacyTicketAfter=(idx+1)*2)
            return dict(result,**opts[idx])
        with patch.object(host,"run_live",live),patch.object(host,"_fight_state",lambda ask: next(nexts)):
            result=host.run_reloading(None,None,max_rounds=max_rounds,fight_hooks=True,legacy_exact_roster=True,**kw)
        return len(count),result["stopped"]
    def test_third_round_stops_at_budget(self):self.assertEqual(self.run_scope(),(3,"round-budget"))
    def test_first_only(self):self.assertEqual(self.run_scope(1),(1,"round-budget"))
    def test_budget_out_of_range(self):
        for n in (0,21,True):
            with self.assertRaises(ValueError):self.run_scope(n)
    def test_lost_cancel_mainonly(self):
        for item,why in [({"reloadCancelled":True,"reloadMode":0},"close-key"),({"fightExit":"lost"},"lost"),({"reloadMode":1},"script-mode-not-same-board")]:
            self.assertEqual(self.run_scope(results=[item]),(1,why))
    def test_wrong_board_round_phase(self):
        for nxt in (state(501,8),state(499),state(502),state(501,7,"playing")):
            with self.assertRaises(RuntimeError):self.run_scope(nexts=[nxt])
        self.assertEqual(self.run_scope(results=[{"fightExit":"board-departed"}]),(1,"worker-stopped-before-terminal"))
        self.assertEqual(self.run_scope(1,results=[{"fightExit":None}]),(1,"worker-stopped-before-terminal"))
if __name__=='__main__':unittest.main()
