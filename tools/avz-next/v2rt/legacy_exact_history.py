"""Prospective private original signed-history adapter, no I/O or host wiring.

The prior native ordinal five-ring is untouched. Only a separately authorized
trusted native capture provider may produce the exact receipts below. Never
reinterpret an old five-ring receipt as this new ABI.
"""
from dataclasses import dataclass
from types import MappingProxyType
from legacy_ring_state import (Capture, LegacyRingState, SPECS, digest, integer,
                               require, signed_key, validate_state)
from source_map import verify_legacy_save_context, legacy_ring_candidate_plan, DIGEST

SHALLOW='7fd5374bc2fdc926199e6dc2e47f026a7871dbd9a6eaf29fd21a93f9412a7568'
POSITIVE_SLOTS=MappingProxyType({0:0,2:1,4:2,6:3,8:4})
ABI='private-native-exact-legacy-history-v1'


def authorized_group(files):
    """Same complete file group gate as the existing blocked converter.

    Files are supplied by the trusted static audit; no source retained, no
    compile/run, no path opened, and no converter output gate changed.
    """
    require(type(files) is dict and 1<=len(files)<=2 and
            all(type(k) is str and type(v) is str and len(v)<=256*1024 for k,v in files.items()),'invalid source group')
    verified=verify_legacy_save_context(files)
    require(bool(verified),'source_map complete pinned group required')
    candidates=[(DIGEST(s),legacy_ring_candidate_plan(s,verified)) for s in files.values() if DIGEST(s) in SPECS]
    require(len(candidates)==1 and candidates[0][1] is not None,'pinned ring plan not verified')
    pin,plan=candidates[0]
    spec=SPECS[pin]
    require(plan['historical_filename_mode']==spec.mode and plan['flag_counter']['initial']==dict(spec.initial)['flagCnt'] and plan['flag_counter']['increment']==2 and plan['flag_counter']['subtract']==10 and plan['runtime_rewrite'] is False,'source_map ring plan mismatch')
    return pin


@dataclass(frozen=True)
class CapturePlan:
    pin: str
    generation: int
    sequence: int
    profile: int
    mode: int
    flag: int
    key: int
    slot: int
    kind: str


class ExactLegacyHistory(LegacyRingState):
    """Six names where needed; never six-ordinal rotation.

    Sequence is an audit ordinal, not a physical slot. The initial capture is
    one genuinely loaded *normal* archive; later captures are true round-end
    normal saves. A present native receipt is necessary but cannot prove its
    own authenticity: production trusted protocol must obtain it directly.
    """
    def __init__(self,files,*,private_fixture=False,profile_id=None,generation=None):
        require(private_fixture is True,'private fixture authorization required')
        pin=authorized_group(files)
        super().__init__(pin,private_fixture=True,profile_id=profile_id)
        self.generation=integer(generation,1)
        self._planned=None

    @property
    def slot_capacity(self):return 6 if self.pin==SHALLOW else 5

    def check_next_slot(self,flag):
        key=signed_key(flag)
        if key==-2:
            require(self.pin==SHALLOW,'negative key only authorized for shallow initial schema')
            slot=5
        else:
            require(key in POSITIVE_SLOTS,'unmapped signed historical key')
            slot=POSITIVE_SLOTS[key]
        require(all(c.key==k and c.slot==(5 if k==-2 else POSITIVE_SLOTS[k]) for k,c in self.slots.items()),'history slot ledger corrupted')
        return key,slot

    def plan_capture(self):
        """Initial plan before load; natural plan before the round-end write.

        The future native host receives exactly this key, never a path/slot
        chosen by the script. If the later worker differs, stop rather than
        reinterpret already captured history.
        """
        require(self._planned is None,'capture plan already pending')
        if self.seq==0:
            require(self.phase=='before' and self.worker==0,'initial capture only before first worker')
            flag=self.state['flagCnt'];kind='initial-normal-loaded'
        else:
            require(self.phase=='fight' and self.entered is not None,'natural capture only during current fight')
            flag=self.entered['flagCnt'];kind='natural-round-save'
            require(not self.entered.get('achieveGoal',False),'goal ended capture sequence')
        key,slot=self.check_next_slot(flag)
        plan=CapturePlan(self.pin,self.generation,self.seq+1,self.profile_id,self.spec.mode,flag,key,slot,kind)
        self._planned=plan
        return plan

    def _receipt_identity(self,r,plan):
        require(type(r) is dict and r.get('ok') is True and r.get('abi')==ABI and r.get('result')=='captured','missing successful exact-history native ACK')
        for name,value in (('pin',plan.pin),('generation',plan.generation),('sequence',plan.sequence),('profile',plan.profile),('mode',plan.mode),('scriptFlag',plan.flag),('key',plan.key),('slot',plan.slot),('kind',plan.kind)):
            require(type(r.get(name)) is type(value) and r[name]==value,'native capture ACK identity mismatch: '+name)
        require(0<integer(r.get('size'),0)<=4*1024*1024,'native bytes capacity')
        return digest(r.get('sha'))

    def before(self,*,worker,capture,chooser,observed_sha,imported):
        require(self.phase=='before' and worker==self.worker+1,'unexpected worker/BeforeScript')
        require(validate_state(self.spec,imported)==self.state,'worker import differs from committed state')
        plan=self._planned
        require(plan is not None and plan.sequence==self.seq+1 and plan.flag==self.state['flagCnt'],'no exact prospective capture plan')
        sha=self._receipt_identity(capture,plan)
        require(sha==digest(observed_sha),'normal byte SHA mismatch')
        saved_round=integer(capture.get('savedRound'),0);tick=integer(capture.get('savedTick'),0)
        wave=integer(capture.get('savedWave'),0);waves=integer(capture.get('savedWaves'),1)
        require(wave==waves==20 and integer(capture.get('savedFlags'),0)==2*(saved_round+1),'not supported exact round-end normal save')
        board=integer(capture.get('boardSession'),1)
        require(type(chooser) is dict and chooser.get('ok') is True and chooser.get('phase')=='chooser' and chooser.get('active') is False and chooser.get('survival') is True and chooser.get('mode')==f'SurvivalEndlessStage{self.spec.mode-10}' and chooser.get('wave')==0 and chooser.get('round')==saved_round+1 and chooser.get('tick')==tick+1 and chooser.get('boardSession')==board,'next chooser not verified')
        if plan.kind=='initial-normal-loaded':
            # A success ACK from the actual normal-file deserialization must
            # bind exactly this receipt and newly established board identity.
            require(self.seq==0 and self.capture is None and capture.get('source')=='normal','initial normal load required')
            a=capture.get('loadAck')
            require(type(a) is dict and a.get('ok') is True and a.get('result')=='normal-loaded' and a.get('sha')==sha and type(a.get('profile')) is int and a['profile']==self.profile_id and type(a.get('mode')) is int and a['mode']==self.spec.mode and type(a.get('generation')) is int and a['generation']==self.generation and a.get('boardSession')==board and a.get('round')==saved_round and a.get('wave')==wave and a.get('tick')==tick,'initial successful native normal-load ACK mismatch')
        else:
            require(self.capture is not None and self.capture.board==board and self.capture.round+1==saved_round and capture.get('source')=='normal' and capture.get('saveAck')=='native-round-normal-written' and type(capture.get('countdown')) is int and capture['countdown']==1,'natural native save boundary/identity mismatch')
        row=Capture(plan.key,plan.sequence,plan.slot,board,saved_round,tick,sha)
        # Exact key replaces only the previous entry of that very key.
        self.slots[plan.key]=row;self.capture=row;self.seq=plan.sequence;self.worker=worker;self.phase='enter';self._planned=None
        return row

    def confirm_restore(self,intent,receipt,*,observed_current_sha):
        require(self.phase=='restore-pending' and intent is self.pending,'stale restore intent')
        require(type(receipt) is dict and receipt.get('abi')==ABI and receipt.get('pin')==self.pin and type(receipt.get('generation')) is int and receipt['generation']==self.generation and type(receipt.get('key')) is int and receipt['key']==intent.target.key and type(receipt.get('sequence')) is int and receipt['sequence']==intent.target.sequence,'exact restore ACK provenance mismatch')
        super().confirm_restore(intent,receipt,observed_current_sha=observed_current_sha)
        # Current native implementation cannot re-arm safely. A plan that
        # may have been prepared before a loss is no longer usable.
        self._planned=None
