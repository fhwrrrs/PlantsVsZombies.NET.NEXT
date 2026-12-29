"""Run checked *data* exported from a trusted AvZ C++ program. Never loads or executes a script."""
from __future__ import annotations
import argparse
from dataclasses import dataclass
import re
import sys
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"machine-control"))
from client import Client

@dataclass(frozen=True)
class Operation:
    wave:int
    offset:int
    verb:str
    args:tuple
    @property
    def fields(self):
        return self.wave,self.offset,self.verb,*self.args

@dataclass(frozen=True)
class Plan:
    deck:tuple|None
    operations:tuple
    collector:tuple|None=None
    repeat:str|None=None
    natural_roster:tuple|None=None

def _int(s):
    if len(s)>8 or not re.fullmatch(r"-?[0-9]+",s): raise ValueError("invalid integer")
    return int(s)

def _grid(row,col): return 1<=row<=6 and 1<=col<=9
def _target(row,col): return 1<=row<=6 and 50<=col<=950
def _seed(k): return 0<=k<=87
def _group(n): return 1<=n<=24

def _valid_op(w,t,verb,args):
    if not (1<=w<=999 and -1800<=t<=30000): return False
    if verb=="card":
        return len(args)==3 and (_seed(args[0]) or 101<=args[0]<=110) and _grid(*args[1:])
    if verb=="cardany":
        if not 3<=len(args)<=49 or len(args)%2!=1 or not (_seed(args[0]) or 101<=args[0]<=110):return False
        cells=list(zip(args[1::2],args[2::2]))
        return len(set(cells))==len(cells) and all(_grid(*cell) for cell in cells)
    if verb=="rawcob":
        return len(args)==4 and _grid(*args[:2]) and args[1]<=8 and _target(*args[2:])
    if verb in ("fire","recover","boundfire","boundrecover"):
        return len(args)==3 and _group(args[0]) and _target(*args[1:])
    if verb=="auto": return len(args)==1 and _group(args[0])
    if verb in ("list","ice"):
        if verb=="list" and (not args or not _group(args[0])): return False
        points=args[1:] if verb=="list" else args
        if len(points)%2 or not 2<=len(points)<=(48 if verb=="list" else 108): return False
        grids=list(zip(points[::2],points[1::2]))
        return len(set(grids))==len(grids) and all(_grid(r,c) and (c<=8 or verb=="ice") for r,c in grids)
    if verb=="coffee": return not args
    if verb=="collectcfg": return _collector_valid(args)
    return False

def _collector_valid(args):
    return len(args)==3 and args[0] in (0,1) and 1<=args[1]<=3000 and 0<=args[2]<=63

def read_plan(path):
    # Each operation must fit the fixed 256-byte stdio request (including epoch/verb).
    with open(path,"rb") as f: data=f.read(65537)
    if len(data)>65536: raise ValueError("plan too large")
    lines=data.decode("ascii").splitlines()
    if not lines: raise ValueError("bad plan header/count")
    if lines[0]=="NEXT-AVZ-PLAN 1":
        # Return exactly the old API shape for existing clients and integration tests.
        if not 1<=len(lines)-1<=256: raise ValueError("bad plan header/count")
        entries=[]
        for l in lines[1:]:
            a=l.split()
            if len(a)!=5 or any(not s.isdecimal() for s in a): raise ValueError("bad plan row")
            w,t,k,r,c=map(_int,a)
            if t<0 or not _valid_op(w,t,"card",(k,r,c)): raise ValueError("invalid plan fields")
            entries.append((w,t,k,r,c))
        return entries
    repeat=None;natural_roster=None
    if lines[0]=="NEXT-AVZ-PLAN 4":
        if len(lines)<4 or lines[1] not in ("repeat once","repeat main","repeat survival"):
            raise ValueError("missing exact natural roster repeat intent")
        repeat=lines[1].split()[1];repeat=None if repeat=="once" else repeat
        roster=lines[2].split()
        if len(roster)<2 or roster[0]!="natural-roster":raise ValueError("missing explicit natural roster metadata")
        natural_roster=tuple(map(_int,roster[1:]))
        if not 1<=len(natural_roster)<=33 or tuple(sorted(set(natural_roster)))!=natural_roster or not all(0<=x<=32 for x in natural_roster):
            raise ValueError("invalid natural roster metadata")
        body=lines[3:]
    elif lines[0]=="NEXT-AVZ-PLAN 3":
        if len(lines)<3 or lines[1] not in ("repeat main","repeat survival"):raise ValueError("missing exact repeat intent")
        repeat=lines[1].split()[1]
        body=lines[2:]
    else:
        if lines[0]!="NEXT-AVZ-PLAN 2":raise ValueError("bad plan header/count")
        body=lines[1:]
    if not 1<=len(body)<=258:raise ValueError("bad plan header/count")
    deck=None;operations=[];collector=None
    for l in body:
        if len(l)>256: raise ValueError("plan row too long")
        a=l.split()
        if a and a[0]=="collector":
            if collector is not None or deck is not None or operations: raise ValueError("collector must precede deck and operations")
            collector=tuple(map(_int,a[1:]))
            if not _collector_valid(collector):raise ValueError("invalid collector config")
        elif a and a[0]=="deck":
            if deck is not None or operations: raise ValueError("deck must occur at most once before operations")
            deck=tuple(map(_int,a[1:]))
            if not 1<=len(deck)<=10 or not all(map(_seed,deck)) or len(set(deck))!=len(deck) or sum(k>=48 for k in deck)>1:
                raise ValueError("invalid or repeated deck")
        elif len(a)>=4 and a[0]=="op":
            w,t=map(_int,a[1:3]);verb=a[3];args=tuple(map(_int,a[4:]))
            if not _valid_op(w,t,verb,args) or verb in ("boundfire","boundrecover") and natural_roster is None: raise ValueError("invalid plan operation")
            operations.append(Operation(w,t,verb,args))
        else:
            raise ValueError("bad plan row")
    if len(operations)>256 or (not operations and deck is None): raise ValueError("bad plan operation count")
    # The same operation must fit stage add and waveop with an Int64 epoch.
    for op in operations:
        if len("waveop 9223372036854775807 "+" ".join(map(str,op.fields)))>256:
            raise ValueError("operation cannot fit request")
    return Plan(deck,tuple(operations),collector,repeat,natural_roster)

def _ok(result):
    if not isinstance(result,dict) or not result.get("ok"): raise RuntimeError(result)
    return result

def _ask(client,deadline,*fields):
    remaining=deadline-time.monotonic()
    if remaining<=0: raise TimeoutError("waiting for game")
    return client.ask(*fields,timeout=min(remaining,60))

def _wait_deck(client,deadline):
    """Observe rather than bypass a chooser's animation/modal."""
    while True:
        d=_ok(_ask(client,deadline,"deckstate"))
        if d.get("ready"): return d
        if d.get("modal"): raise RuntimeError("native chooser needs a human decision (modal); nothing overridden")
        time.sleep(.05)

def _deck_codes(d):
    selected=d.get("selected",[])
    if any(s.get("slot")!=i+1 or not s.get("settled") for i,s in enumerate(selected)):
        raise RuntimeError("unexpected deck selection state")
    return tuple(s["seed"] for s in selected)

def _prepare_deck(client,deadline,desired,d):
    if d.get("slots")!=len(desired): raise RuntimeError("selected deck size does not match available slots")
    current=_deck_codes(d); available=d.get("available",[])
    if any(k not in available and k not in current for k in desired):
        raise RuntimeError("at least one requested card is locked or unavailable")
    if len(current)>len(desired): raise RuntimeError("unexpected number of currently selected cards")
    keep=0
    while keep<len(current) and current[keep]==desired[keep]: keep+=1
    if any(s.get("locked") for s in d["selected"][keep:]):
        raise RuntimeError("locked card would have to be removed; refusing deck change")
    # Work from the end because removing a card reorders ordinary chooser slots.
    while len(current)>keep:
        n=len(current);r=_ok(_ask(client,deadline,"deckremove",n))
        if r.get("result")!="card-removed" or r.get("slot")!=n: raise RuntimeError(r)
        expect=current[:-1]
        d=_wait_deck(client,deadline);current=_deck_codes(d)
        if current!=expect: raise RuntimeError("deck changed during removal")
    for requested in desired[keep:]:
        slot=len(current)+1;r=_ok(_ask(client,deadline,"deckpick",requested))
        if r.get("result")!="card-picked" or r.get("slot")!=slot or r.get("seed")!=requested:
            raise RuntimeError(r)
        expect=current+(requested,)
        d=_wait_deck(client,deadline);current=_deck_codes(d)
        if current!=expect: raise RuntimeError("deck changed during selection")
    if current!=desired: raise RuntimeError("deck mismatch before play")
    return d

# Known definitive game-side terminal refusals. Unknown, transport failures
# and "dispatched-unconfirmed" are not safely recordable as rejected actions.
_KNOWN_REJECTIONS=frozenset((
    "inactive","outside-board","cursor-busy","user-dragging","card-not-selected",
    "seed-not-ready","slot-or-cursor","no-legal-alternative","alternative-unavailable","occluded","ambiguous-cell","selection-rejected",
    "missing-cob","no-cob-list","no-such-cob","cob-not-ready","cob-target-occluded",
    "cob-source-occluded","cob-selection-rejected","cob-target-too-close","cob-fire-rejected",
    "cob-reservation-unsupported","cob-cooldown-unavailable","cob-recovery-expired","cob-replaced","ice-storage-unavailable","ice-not-started","ice-board-changed",
    "ice-paused","ice-seed-not-ready","ice-storage-no-free-cell","coffee-not-ready","ice-not-asleep",
    "shovel-unavailable","shovel-not-picked","no-target-plant","wrong-target-plant",
    "missed-lead","missed-time","cancelled-state-changed",
))
def _known_rejection(r):
    result=r.get("result")
    return (type(result)==str and (result in _KNOWN_REJECTIONS or re.fullmatch(r"illegal-cell:[A-Za-z0-9_]{1,60}",result))
            and type(r.get("observedTick"))==int and r["observedTick"]>=0)
def _receipts(client,deadline,ids,expected,allow_rejected_receipts=False):
    if len(ids)!=len(expected) or len(set(ids))!=len(ids) or any(type(i)!=int or i<=0 for i in ids):
        raise RuntimeError("invalid/duplicate order ids")
    pending=dict(zip(ids,expected));done={}
    # Poll all, so a rejection arriving before an earlier recoverPao terminal receipt does not hide.
    while pending:
        for id,success in list(pending.items()):
            r=_ok(_ask(client,deadline,"ack",id))
            result=r.get("result")
            if result=="pending": continue
            if r.get("id")!=id:raise RuntimeError(r)
            if result!=success and not (allow_rejected_receipts and _known_rejection(r)):raise RuntimeError(r)
            if allow_rejected_receipts and (type(r.get("observedTick"))!=int or r["observedTick"]<0):
                raise RuntimeError("missing native terminal tick: "+str(r))
            done[id]=r;del pending[id]
        if pending: time.sleep(.05)
    return [done[i] for i in ids],_ok(_ask(client,deadline,"snapshot"))

def _drive_v1(client,entries,deadline,configure=lambda:None,allow_rejected_receipts=False):
    while True:
        state=_ok(_ask(client,deadline,"snapshot"))
        if state["active"] and state["state"].get("seeds"): break
        time.sleep(.08)
    epoch=state["epoch"]
    if any(e[0]>state["state"]["totalWaves"] for e in entries): raise ValueError("plan wave not present on this board")
    ids=[]
    # Game thread validates each registration and each actual plant; no late fallback.
    for e in entries: ids.append(_ok(_ask(client,deadline,"wavecard",epoch,*e))["id"])
    configure()
    return _receipts(client,deadline,ids,["planted"]*len(ids),allow_rejected_receipts)

def _drive_v2(client,plan,deadline,caps,configure=lambda:None,allow_rejected_receipts=False,guard=lambda:None):
    required={"plan.stage","plan.waveop"}
    if not required.issubset(caps.get("capabilities",[])):
        raise RuntimeError("this game lacks v2 staged/wave operation support")
    if any(o.verb=="cardany" for o in plan.operations) and "card.alternatives" not in caps.get("capabilities",[]):
        raise RuntimeError("game lacks native card.alternatives")
    while True:
        guard()
        deck=_ask(client,deadline,"deckstate")
        if deck.get("ok"):
            if deck.get("modal"): raise RuntimeError("native chooser needs human attention; no override")
            if deck.get("ready"): break
        elif deck.get("error")!="no-deck-chooser": raise RuntimeError(deck)
        state=_ok(_ask(client,deadline,"snapshot"))
        if state.get("active") and state["state"].get("seeds"):
            deck=None;break
        time.sleep(.05)
    if plan.natural_roster is not None:
        if deck is None:raise RuntimeError("natural roster port requires actual native chooser")
        if not {"deck.roster-preview","cob.bound-list-recover"}.issubset(caps.get("capabilities",[])):
            raise RuntimeError("game lacks explicit port capabilities")
        from v2rt.host import _preview_roster,_native_deck
        preview,ticket=_preview_roster(lambda *args:_ask(client,deadline,*args),.05)
        declared=set(plan.natural_roster)
        print({"naturalRosterPort":True,"declared":sorted(declared),"preview":preview,
               "declaredAbsent":[i for i in declared if preview[i]=="0"],"declaredUnknown":[i for i in declared if preview[i]=="?"],
               "naturalExtra":[i for i,c in enumerate(preview) if c=="1" and i not in declared],
               "note":"roster not forced; native public preview only"},flush=True)
        def verify_ticket():
            r=_ok(_ask(client,deadline,"deckroster","verify",ticket))
            if r.get("result")!="bound":raise RuntimeError("native roster binding changed")
    else:verify_ticket=lambda:None
    expected={"card":"planted","cardany":"planted","rawcob":"fired","fire":"fired","recover":"fired","boundfire":"fired","boundrecover":"fired","list":"configured",
              "auto":"configured","ice":"configured","coffee":"planted","collectcfg":"configured"}
    success=[expected[o.verb] for o in plan.operations]
    if deck is not None:
        # Validate/load the complete timeline on a legitimate intro Board before it advances.
        ids=[];stage_started=False
        try:
            if plan.operations:
                reply=_ok(_ask(client,deadline,"stage","begin"))
                if reply.get("result")!="staging": raise RuntimeError(reply)
                stage_started=True
                for count,o in enumerate(plan.operations,1):
                    reply=_ok(_ask(client,deadline,"stage","add",*o.fields))
                    if reply.get("result")!="staged" or reply.get("count")!=count: raise RuntimeError(reply)
                reply=_ok(_ask(client,deadline,"stage","arm"))
                if reply.get("result")!="armed": raise RuntimeError(reply)
                ids=reply["ids"]
                if len(ids)!=len(success) or len(set(ids))!=len(ids) or any(type(i)!=int or i<=0 for i in ids):
                    raise RuntimeError("staged order ids invalid")
            if plan.deck is not None:
                guard()
                if plan.natural_roster is not None:
                    guard();configure()
                    while True:
                        try:r=_native_deck(client,deadline,ticket,plan.deck,17);break
                        except RuntimeError as failure:
                            detail=failure.args[0] if failure.args else None
                            if not (isinstance(detail,dict) and detail.get("error")=="deck-modal" or isinstance(detail,str) and ("human decision" in detail or detail=="game refused: {'ok': False, 'error': 'deck-modal'}")):raise
                            # Human/ordinary test UI must accept the visible native warning.
                            # The production host never chooses a dialog response.
                            print("Native chooser warning: review and acknowledge via the game UI; waiting.",flush=True)
                            while True:
                                state=_ok(_ask(client,deadline,"snapshot"))
                                if state.get("active"):
                                    r={"ok":True,"result":"deck-started"};break
                                d=_ask(client,deadline,"deckstate")
                                if d.get("ok") and d.get("ready") and not d.get("modal"):break
                                time.sleep(.05)
                            if state.get("active"):break
                else:
                    _prepare_deck(client,deadline,plan.deck,_wait_deck(client,deadline))
                    guard();configure()
                    r=_ok(_ask(client,deadline,"deckstart"))
                if r.get("result")!="deck-started": raise RuntimeError(r)
                if plan.natural_roster is not None:
                    while not _ok(_ask(client,deadline,"snapshot")).get("active"):time.sleep(.05)
                    verify_ticket()
                    frame=_ok(_ask(client,deadline,"frame"))
                    if tuple(seed.get("type") for seed in frame.get("seeds",[]))!=plan.deck:
                        raise RuntimeError("actual active deck differs from natural roster port intent")
            else:
                if plan.natural_roster is not None:raise RuntimeError("natural roster port needs complete deck for bound chooser")
                guard()
                configure()
                print("Timeline armed. Finish choosing cards and start from the normal game UI.",flush=True)
        except Exception:
            if stage_started:
                # Most rejections occur while the chooser is still active; drop that staged
                # timeline instead of leaving it silently armed behind a native warning.
                try: client.ask("stage","abort",timeout=2)
                except Exception: pass
            raise
        # Zero operations is valid for deck-only plans; observe the new active board before returning.
        if not ids:
            while True:
                s=_ok(_ask(client,deadline,"snapshot"))
                if s.get("active"): break
                time.sleep(.05)
        return _receipts(client,deadline,ids,success,allow_rejected_receipts)
    # Existing board: never attempt to replay a chooser request.
    if plan.deck is not None:
        raise RuntimeError("select cards requires the actual chooser before Play")
    # Signed leads may still be registered if the game's confirmed gate has not passed.
    # The engine alone decides this; missed-lead is a terminal rejection.
    guard()
    epoch=state["epoch"]
    if any(o.wave>state["state"]["totalWaves"] for o in plan.operations): raise ValueError("plan wave not present on this board")
    # Active-board scheduler can execute a near-term operation during later
    # registrations. Initialize the collector once BEFORE a queued config
    # could run; a late default must never undo an already executed stop.
    timed_collector=any(o.verb=="collectcfg" for o in plan.operations)
    if timed_collector:configure()
    ids=[_ok(_ask(client,deadline,"waveop",epoch,*o.fields))["id"] for o in plan.operations]
    if not timed_collector:configure()
    return _receipts(client,deadline,ids,success,allow_rejected_receipts)

class PlanObservation:
    """Bounded read-only view during the live session after all plan receipts.

    A trusted callback must return cooperatively; its protocol requests consume
    the original plan deadline and can never issue new gameplay/config actions.
    """
    def __init__(self,client,deadline):
        self._client=client;self._deadline=deadline;self._closed=False
    def remaining(self):
        return 0 if self._closed else max(0,self._deadline-time.monotonic())
    def close(self):
        self._closed=True
    def __call__(self,*parts):
        if self._closed:raise RuntimeError("plan observation ended")
        def unsigned(v):return type(v)==int and 0<=v<=2**63-1
        valid=(parts in (("snapshot",),("cobs",),("frame",),("roundstate",),("autocollect","status"),("v1","state"))
            or len(parts)==3 and parts[0]=="frame" and all(map(unsigned,parts[1:]))
            or len(parts)==2 and parts[0]=="ack" and unsigned(parts[1])
            or len(parts)==3 and parts[:2] in (("v1","state"),("v1","result")) and unsigned(parts[2]))
        if not valid:raise ValueError("post-plan observation only allows read-only commands")
        return _ask(self._client,self._deadline,*parts)

def drive(client,entries,timeout=180,after_plan=None,allow_rejected_receipts=False,allow_natural_roster_port=False):
    if isinstance(entries,Plan) and entries.natural_roster is not None and not allow_natural_roster_port:raise ValueError("explicit natural roster port approval required")
    if isinstance(entries,Plan) and entries.repeat:raise ValueError("repeat plan needs explicit drive_rounds/max_rounds")
    deadline=time.monotonic()+timeout
    caps=_ok(_ask(client,deadline,"capabilities"))
    if not caps.get("ordinaryOnly"): raise RuntimeError("not a NEXT v2 ordinary-control session")
    collector=entries.collector if isinstance(entries,Plan) else None
    explicit=collector is not None or (isinstance(entries,Plan) and any(o.verb=="collectcfg" for o in entries.operations))
    supported="autocollect" in caps.get("capabilities",[])
    if explicit and not supported:raise RuntimeError("game lacks requested automatic collection support")
    def configure():
        if supported:
            args=collector or (1,10,63)
            r=_ok(_ask(client,deadline,"autocollect","config",*args))
            if r.get("result")!="configured" or (r.get("enabled"),r.get("interval"),r.get("mask"))!=args:
                raise RuntimeError("collector configuration mismatch")
    if after_plan is not None and not callable(after_plan):raise TypeError("after_plan must be callable")
    observation=None
    try:
        if isinstance(entries,Plan): result=_drive_v2(client,entries,deadline,caps,configure,allow_rejected_receipts)
        else:result=_drive_v1(client,entries,deadline,configure,allow_rejected_receipts)
        if after_plan is not None:
            observation=PlanObservation(client,deadline)
            if observation.remaining()<=0:raise TimeoutError("post-plan observation deadline")
            after_plan(observation,*result)
            if observation.remaining()<=0:raise TimeoutError("post-plan observation deadline")
        return result
    finally:
        if observation is not None:observation.close()
        if supported:
            # Never leave opt-in auto clicks after the finite plan host returns.
            try:client.ask("autocollect","config",0,10,63,timeout=2)
            except Exception:pass

def _roundstate(client,deadline):
    r=_ok(_ask(client,deadline,"roundstate"))
    if type(r.get("survival")) is not bool or type(r.get("active")) is not bool or type(r.get("wave")) is not int or r["wave"]<0 or type(r.get("mode")) is not str:
        raise RuntimeError("invalid native round state")
    if r.get("boardSession") is not None and (type(r["boardSession"]) is not int or r["boardSession"]<=0):
        raise RuntimeError("invalid board identity")
    if r["survival"] and (type(r.get("round")) is not int or r["round"]<0 or r["boardSession"] is None):
        raise RuntimeError("invalid native survival round")
    if r.get("phase") not in ("no-board","lost","chooser","transition","playing","intro","inactive"):
        raise RuntimeError("invalid native round phase")
    return r

def _same_round(a,b):
    return a["survival"] and b["survival"] and all(a[k]==b[k] for k in ("boardSession","mode","round"))

def _initial_round(client,deadline):
    while True:
        r=_roundstate(client,deadline)
        if r["phase"]=="lost":raise RuntimeError("game lost, repeat not armed")
        if r["boardSession"] is not None and not r["survival"]:
            raise RuntimeError("repeat requires a real survival board")
        if r["survival"] and r["phase"] in ("chooser","playing"):
            return r
        time.sleep(.05)

def _next_round(client,deadline,old,on_departure=lambda:None):
    suspended=False
    while True:
        r=_roundstate(client,deadline)
        if not suspended and (not _same_round(old,r) or r["phase"] in ("transition","lost","no-board")):
            on_departure();suspended=True
        if r["phase"]=="lost":raise RuntimeError("native survival lost")
        if not r["survival"] or r["boardSession"]!=old["boardSession"] or r["mode"]!=old["mode"]:
            raise RuntimeError("survival ended or board changed; repeat stopped")
        if r["round"]==old["round"]:
            # A pause changes epochs but must never replay the old timeline.
            time.sleep(.08);continue
        if r["round"]!=old["round"]+1:
            raise RuntimeError("native round skipped or regressed; repeat stopped")
        if r["phase"]=="chooser" and r["wave"]==0 and not r["active"]:
            d=_ok(_ask(client,deadline,"deckstate"))
            if d.get("modal"):raise RuntimeError("native repick needs human attention")
            if d.get("ready"):return r
        elif r["phase"] not in ("intro","transition","inactive"):
            raise RuntimeError("new round already active or invalid; repeat stopped")
        time.sleep(.05)

def _next_board(client,deadline,old,on_departure=lambda:None):
    # Default AvZ1 repeat waits for the old mainObject to go away. Do not
    # mistake a same-board survival repick for a fresh MAIN_UI script run.
    departed=False;suspended=False
    while True:
        r=_roundstate(client,deadline)
        if not suspended and (not _same_round(old,r) or r["phase"] in ("transition","lost","no-board")):
            on_departure();suspended=True
        if r["boardSession"] is None:
            departed=True
        elif r["boardSession"]!=old["boardSession"]:
            if not departed:raise RuntimeError("board replaced without observed departure")
            if not r["survival"] or r["mode"]!=old["mode"]:
                raise RuntimeError("new board is not the original survival mode")
            if r["phase"]=="chooser" and r["wave"]==0 and not r["active"]:
                d=_ok(_ask(client,deadline,"deckstate"))
                if d.get("modal"):raise RuntimeError("native new board needs human attention")
                if d.get("ready"):return r
            elif r["phase"] not in ("intro","inactive"):
                raise RuntimeError("fresh chooser missed; repeat stopped")
        elif departed:
            raise RuntimeError("previous board identity returned")
        time.sleep(.08)

def drive_rounds(client,plan,max_rounds,timeout=900,after_round=None,allow_rejected_receipts=False,allow_natural_roster_port=False):
    """Explicitly repeat a declarative plan at bounded native survival repicks.

    No arbitrary scene/restart traversal. MAIN_UI waits for manual departure
    and a fresh normal chooser; MAIN_UI_OR_FIGHT_UI accepts a same-board
    native survival repick. Every operation receives a new ID. Completion means plan
    receipts, NOT victory in the final round. Auto collection stays active according to its script state after
    the last receipt until native departure, and is suspended until re-registration.
    """
    if not isinstance(plan,Plan) or plan.repeat not in ("main","survival"):raise ValueError("repeat metadata required")
    if plan.natural_roster is not None and not allow_natural_roster_port:raise ValueError("explicit natural roster port approval required")
    if type(max_rounds) is not int or not 1<=max_rounds<=1000:raise ValueError("max_rounds must be 1..1000")
    if after_round is not None and not callable(after_round):raise TypeError("after_round must be callable")
    deadline=time.monotonic()+timeout
    caps=_ok(_ask(client,deadline,"capabilities"))
    if not caps.get("ordinaryOnly") or "plan.rounds" not in caps.get("capabilities",[]):
        raise RuntimeError("game lacks ordinary native-round capability")
    supported="autocollect" in caps.get("capabilities",[])
    explicit=plan.collector is not None or any(o.verb=="collectcfg" for o in plan.operations)
    if explicit and not supported:raise RuntimeError("game lacks requested automatic collection support")
    def configure():
        if supported:
            args=plan.collector or (1,10,63)
            r=_ok(_ask(client,deadline,"autocollect","config",*args))
            if r.get("result")!="configured" or (r.get("enabled"),r.get("interval"),r.get("mask"))!=args:
                raise RuntimeError("collector configuration mismatch")
    def suspend_collector():
        if supported:
            r=_ok(_ask(client,deadline,"autocollect","config",0,10,63))
            if r.get("result")!="configured" or r.get("enabled") is not False:
                raise RuntimeError("could not suspend collector at native round departure")
    results=[]; all_ids=set()
    try:
        current=_initial_round(client,deadline)
        for i in range(max_rounds):
            def guard():
                now=_roundstate(client,deadline)
                if not _same_round(current,now) or now["phase"]=="lost":
                    raise RuntimeError("native round changed during registration")
            receipts,last=_drive_v2(client,plan,deadline,caps,configure,allow_rejected_receipts,guard)
            ids={r["id"] for r in receipts}
            if ids&all_ids:raise RuntimeError("native operation ID reused")
            all_ids.update(ids)
            result={"boardSession":current["boardSession"],"round":current["round"],"mode":current["mode"],"receipts":receipts,"last":last}
            results.append(result)
            if after_round is not None:
                observe=PlanObservation(client,deadline)
                try:after_round(observe,result)
                finally:observe.close()
            if i+1<max_rounds:
                current=(_next_board if plan.repeat=="main" else _next_round)(client,deadline,current,suspend_collector)
        return results
    finally:
        if supported:
            try:client.ask("autocollect","config",0,10,63,timeout=2)
            except Exception:pass

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("plan");p.add_argument("game");p.add_argument("saves");p.add_argument("--timeout",type=int,default=900)
    p.add_argument("--observe-after-plan",type=float,default=0,metavar="SECONDS",
                   help="keep ordinary auto collection active while observing the same board after the last receipt, bounded by --timeout")
    p.add_argument("--max-rounds",type=int,default=None,help="required finite execution count for repeat-survival plans")
    p.add_argument("--allow-natural-roster-port",action="store_true",help="explicitly accept native natural roster instead of original forced roster")
    a=p.parse_args()
    if not 0<=a.observe_after_plan<a.timeout:p.error("--observe-after-plan must be nonnegative and smaller than --timeout")
    plan=read_plan(a.plan);game=Path(a.game).resolve()
    if isinstance(plan,Plan) and plan.natural_roster is not None and not a.allow_natural_roster_port:p.error("natural roster port needs explicit --allow-natural-roster-port")
    repeating=isinstance(plan,Plan) and plan.repeat
    if repeating and (a.max_rounds is None or not 1<=a.max_rounds<=1000):p.error("repeat plan requires --max-rounds 1..1000")
    if not repeating and a.max_rounds is not None:p.error("--max-rounds only for repeat plans")
    if repeating and a.observe_after_plan:p.error("use a separate observer for repeat rounds")
    c=Client([str(game),"-machine-control=stdio-v2","-storage="+str(Path(a.saves).resolve())],cwd=game.parent,version=2)
    try:
        print("Enter a game using the usual menus. Do not touch the cursor during scripted inputs.",flush=True)
        def observe(read,receipts,last):
            end=time.monotonic()+a.observe_after_plan
            epoch=last.get("epoch")
            print("All plan actions acknowledged; observing the same board (no new scripted actions).",flush=True)
            while True:
                state=read("snapshot")
                b=state.get("state") or {}
                print({"observation":True,"tick":state.get("tick"),"wave":state.get("wave"),"active":state.get("active"),"scene":b.get("scene")},flush=True)
                if state.get("epoch")!=epoch or b.get("scene") not in (None,"Playing") or time.monotonic()>=end:break
                time.sleep(min(.25,max(0,end-time.monotonic()),read.remaining()))
        if repeating:
            def print_round(read,result):
                print({"nativeRound":result["round"],"boardSession":result["boardSession"],"mode":result["mode"]},flush=True)
                for r in result["receipts"]:print(r,flush=True)
            drive_rounds(c,plan,a.max_rounds,a.timeout,after_round=print_round,allow_natural_roster_port=a.allow_natural_roster_port)
        else:
            receipts,_=drive(c,plan,a.timeout,after_plan=observe if a.observe_after_plan else None,allow_natural_roster_port=a.allow_natural_roster_port)
            for r in receipts: print(r,flush=True)
    finally: c.close()
