"""Private, first-party migration domain model; not wired into the script host.

No file, subprocess, native command, environment, or network access. Only a
trusted isolated harness may supply independently verified native receipts.
The model is not a sandbox, does not open a profile or enable source output.
"""
from dataclasses import dataclass
from types import MappingProxyType
import re


class MigrationRejected(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise MigrationRejected(reason)


def integer(x, low=-(2**31), high=2**31-1):
    require(type(x) is int and low <= x <= high, 'invalid integer')
    return x


def signed_key(flag):
    """C++ remainder truncates toward zero; Python modulo does not."""
    integer(flag)
    return -(abs(flag)%10) if flag < 0 else flag%10


@dataclass(frozen=True)
class Spec:
    mode: int
    initial: tuple
    explicit: bool = False
    goal: bool = False


# Pin-specific scalar inventory, not a general serialization mechanism.
# Pointer caches and local statics in jing_dian_2 remain deliberately unmapped.
SPECS=MappingProxyType({
    'a30e03a8fd32150aad6fb4787c713769f618868228a0636f2320f8d021f6e516': Spec(14,(('flagCnt',0),('usedSLCnt',0),('safe',True))),
    '4cb4999ac5f5fc38edc2802ce62c2b33c32d965f01f0f6c1eb269dae6d635711': Spec(15,(('flagCnt',0),('usedSLCnt',0),('achieveGoal',False),('cobFixingRow',-1),('cobFixingCol',-1),('stopTickSkip',False)),goal=True),
    '4bbde52f6d0815bad5a5222ccae34434778ebe50f6d14bb2bc3a91d05928abb1': Spec(13,(('flagCnt',2020),('usedSLCnt',20),('isNeedSL',False)),explicit=True),
    '7fd5374bc2fdc926199e6dc2e47f026a7871dbd9a6eaf29fd21a93f9412a7568': Spec(13,(('flagCnt',-2),('slNum',0),('isNeedSL',False),('cobCannonUsable',True),('isNeedSyc',False)),explicit=True),
    '2572f602f40b40ebe57799efe7c99e4b52cf5445807843a69940a7c79eeadda2': Spec(13,(('flagCnt',0),('usedSLCnt',0),('isBoxExplode',False),('isCobUsable',True),('isNeedSyc',False),('isNeedFire',False))),
})


def validate_state(spec,state):
    require(type(state) is dict and set(state)=={k for k,_ in spec.initial},'unknown/missing scalar')
    for key,initial in spec.initial:
        val=state[key]
        if type(initial) is bool:require(type(val) is bool,'invalid boolean')
        else:integer(val)
    for key in ('usedSLCnt','slNum'):
        if key in state:integer(state[key],0)
    if 'cobFixingRow' in state:
        integer(state['cobFixingRow'],-1,5);integer(state['cobFixingCol'],-1,8)
    return {k:state[k] for k,_ in spec.initial}


def parse_state_line(spec, line, worker, stage):
    """A bounded fixed-schema fixture wire packet, never arbitrary payload."""
    require(type(line) is str and len(line)<=256 and line.isascii(),'invalid scalar packet')
    p=line.split(' ')
    require(p[:3]==['RINGSTATE',str(worker),stage] and len(p)==3+len(spec.initial),'stale worker or scalar packet arity')
    out={}
    for (key,initial),v in zip(spec.initial,p[3:]):
        require(re.fullmatch(r'0|-?[1-9][0-9]{0,9}',v) is not None,'invalid scalar spelling')
        n=int(v)
        if type(initial) is bool:
            require(n in (0,1),'invalid bool wire');n=bool(n)
        out[key]=n
    return validate_state(spec,out)


def digest(x):
    require(type(x) is str and re.fullmatch('[0-9A-F]{64}',x) is not None,'invalid native SHA')
    return x


@dataclass(frozen=True)
class Capture:
    key: int
    sequence: int
    slot: int
    board: int
    round: int
    tick: int
    sha: str


@dataclass(frozen=True)
class RestoreIntent:
    worker: int
    target: Capture
    exit_reason: str
    leave: str


class LegacyRingState:
    """A staged scalar/slot ledger. Fresh worker must import exact committed dict.

    The trusted host must first prove native normal byte SHA independently of
    the worker. No initial/after-restore capture is available on the current
    native ring ABI: it cannot be invented here. A fresh audit can attach to a
    real natural checkpoint before the first first-party worker, if present.
    """
    def __init__(self,source_pin,*,private_fixture=False,profile_id=None):
        require(private_fixture is True and source_pin in SPECS,'private pin authorization required')
        self.spec=SPECS[source_pin];self.pin=source_pin;self.profile_id=integer(profile_id,1)
        self.state=dict(self.spec.initial);self.slots={};self.seq=0
        self.worker=0;self.phase='before';self.capture=None;self.entered=None;self.pending=None
        self._pending_state=None

    def snapshot(self):return dict(self.state)

    def check_next_slot(self, flag):
        """Pure prospective guard; a future host must call before native overwrite."""
        key=signed_key(flag);slot=self.seq%5
        occupied=next((k for k,c in self.slots.items() if c.slot==slot),None)
        require(occupied is None or occupied==key,'five-slot history capacity/key collision')
        require(key not in self.slots or self.slots[key].slot==slot,'native slot cannot preserve exact overwrite')
        return key,slot

    def before(self, *, worker, capture, chooser, observed_sha, imported):
        require(self.phase=='before' and worker==self.worker+1,'unexpected worker/BeforeScript')
        require(validate_state(self.spec,imported)==self.state,'worker import differs from committed state')
        require(type(capture) is dict and type(chooser) is dict,'missing native capture or chooser')
        # Parse strictly as native QA numeric strings; this is NOT a restore API.
        def n(k):
            v=capture.get(k);require(type(v) is str and re.fullmatch('0|[1-9][0-9]{0,9}',v) is not None,'invalid native capture field');return integer(int(v),0)
        seq,slot,round_,tick=n('sequence'),n('slot'),n('round'),n('tick')
        require(seq==self.seq+1 and slot==(seq-1)%5,'native capture gap/slot')
        require(n('countdown')==1 and n('wave')==n('waves')==20 and n('flags')==2*(round_+1) and 0<n('bytes')<=4*1024*1024,'not natural normal-save boundary')
        require(digest(capture.get('sha'))==digest(observed_sha),'normal byte SHA mismatch')
        require(chooser.get('ok') is True and chooser.get('phase')=='chooser' and chooser.get('active') is False and chooser.get('survival') is True and chooser.get('mode')==f'SurvivalEndlessStage{self.spec.mode-10}' and chooser.get('wave')==0 and chooser.get('round')==round_+1 and chooser.get('tick')==tick+1,'not immediate native next chooser')
        board=integer(chooser.get('boardSession'),1)
        if self.capture:require(board==self.capture.board and round_==self.capture.round+1,'native capture board/round mismatch')
        key,expected_slot=self.check_next_slot(self.state['flagCnt'])
        require(slot==expected_slot,'physical slot mismatch')
        row=Capture(key,seq,slot,board,round_,tick,observed_sha)
        self.slots[key]=row;self.capture=row;self.seq=seq;self.worker=worker;self.phase='enter'
        return row

    def enter(self,worker,native,reported):
        require(self.phase=='enter' and worker==self.worker,'unexpected EnterFight')
        c=self.capture
        require(type(native) is dict and native.get('ok') is True and native.get('active') is True and native.get('phase')=='playing' and native.get('boardSession')==c.board and native.get('round')==c.round+1 and native.get('mode')==f'SurvivalEndlessStage{self.spec.mode-10}' and native.get('survival') is True and integer(native.get('tick'),0)>c.tick,'native enter identity')
        expected=dict(self.state);expected['flagCnt']=integer(expected['flagCnt']+2)
        if self.spec.goal:
            expected['stopTickSkip']=False
            if expected['flagCnt']>240000:expected.update(flagCnt=0,achieveGoal=True)
        for key,value in (('cobCannonUsable',True),('isNeedSyc',False),('isBoxExplode',False),('isCobUsable',True),('isNeedFire',False)):
            if key in expected:expected[key]=value
        require(validate_state(self.spec,reported)==expected,'EnterFight scalar transition differs from original')
        self.entered=expected;self.phase='fight'

    def exit(self,worker,terminal,before,after,*,all_native_acks=False):
        require(self.phase=='fight' and worker==self.worker and all_native_acks is True,'unexpected ExitFight or unresolved actions')
        before=validate_state(self.spec,before);after=validate_state(self.spec,after)
        require(before['flagCnt']==self.entered['flagCnt'],'fight flag counter changed unexpectedly')
        if self.spec.goal:require(before['achieveGoal']==self.entered['achieveGoal'],'unexpected goal mutation')
        c=self.capture
        require(type(terminal) is dict and terminal.get('ok') is True and terminal.get('active') is False,'not native inactive terminal')
        phase=terminal.get('phase');reason=terminal.get('fightEnd')
        if phase=='chooser':
            require(terminal.get('boardSession')==c.board and terminal.get('round')==c.round+2 and terminal.get('mode')==f'SurvivalEndlessStage{self.spec.mode-10}' and terminal.get('wave')==0,'unverified natural transition')
            exit_reason='intro'
        elif phase=='lost' and reason=='lost':
            require(terminal.get('boardSession')==c.board and terminal.get('round')==c.round+1 and terminal.get('mode')==f'SurvivalEndlessStage{self.spec.mode-10}','unverified native loss')
            exit_reason='lost'
        elif phase=='no-board':
            raise MigrationRejected('no-board requires independent departure provenance')
        else:raise MigrationRejected('unverified terminal phase')
        rollback=(before['isNeedSL'] if self.spec.explicit else exit_reason!='intro' and not before.get('achieveGoal',False))
        expected=dict(before)
        if self.spec.explicit:expected['isNeedSL']=False
        if rollback:
            key=signed_key(before['flagCnt']);target=self.slots.get(key)
            require(target is not None,'historical key not captured')
            if self.spec.explicit:expected['flagCnt']=integer(before['flagCnt']-10)
            else:expected.update(flagCnt=max(0,before['flagCnt']-10),usedSLCnt=integer(before['usedSLCnt']+1,0))
            require(after==expected,'ExitFight rollback state differs from original')
            intent=RestoreIntent(worker,target,exit_reason,'default-save' if self.spec.explicit else 'no-save')
            self.pending=intent;self._pending_state=expected;self.phase='restore-pending'
            return intent
        require(after==expected,'ExitFight scalar transition differs from original')
        self.state=expected;self.phase='before' if exit_reason=='intro' else 'stopped';self.entered=None
        return None

    def confirm_restore(self,intent,receipt,*,observed_current_sha):
        """Commit staged scalar state only after typed native ACK; no I/O here.

        Re-arm/Continue is intentionally not implemented; current native ABI
        disables natural capture after restore. A later proof is required.
        """
        require(self.phase=='restore-pending' and intent is self.pending,'stale restore intent')
        require(type(receipt) is dict and receipt.get('ok') is True and receipt.get('result')=='restored' and receipt.get('slot')==intent.target.slot and receipt.get('mode')==self.spec.mode and receipt.get('after')==intent.target.sha and type(receipt.get('profile')) is int and receipt['profile']==self.profile_id and 0<integer(receipt.get('size'),0)<=4*1024*1024,'native restore ACK mismatch')
        require(digest(receipt.get('before'))==digest(observed_current_sha),'native restore current SHA mismatch');self.state=self._pending_state;self.phase='restore-confirmed-stop'
        self.pending=None;self._pending_state=None;self.entered=None
