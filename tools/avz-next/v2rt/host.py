"""Local AvZ2 experimental runtime. Launch only an explicitly trusted native script.
The game reads bounded requests from its private inherited stdio, never code.
"""
from __future__ import annotations
import io
import argparse
import importlib.util
import math
import os
import pathlib
import queue
import subprocess
import sys
import threading
import time

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]/"machine-control"))
from client import Client

def _int(v,a,b):
    if type(v) is not int or not a<=v<=b:raise ValueError(f"out of bounds integer: {str(v)[:24]}")
    return v

def _truth(v):
    if type(v) is not bool:raise ValueError("expected boolean")
    return int(v)

def _value(text,a,b):
    if not text.isascii() or not text.isdecimal() or len(text)>20:raise ValueError("invalid native integer")
    return _int(int(text),a,b)

def _ok(r):
    if not isinstance(r,dict) or r.get("ok") is not True:raise RuntimeError("game refused: "+str(r)[:220])
    return r

class Frames:
    """Keep exactly one complete base; never present a truncated table as a complete board."""
    def __init__(self,private_fogless=False):
        self.frame=None
        self.private_fogless=private_fogless is True

    def apply(self,reply):
        kind=reply.get("kind")
        if not reply.get("ok",True):raise RuntimeError("invalid frame")
        if kind=="unchanged":
            if not self.frame or reply["epoch"]!=self.frame["epoch"] or reply["tick"]!=self.frame["tick"]:
                raise RuntimeError("unexpected unchanged cursor")
            return None
        if kind not in ("full","delta") or reply.get("complete") is not True:
            raise RuntimeError("no complete visible frame")
        e=_int(reply["epoch"],0,2**63-1); t=_int(reply["tick"],0,2**31-1)
        old=self.frame
        if old and (e!=old["epoch"] or t<old["tick"]):raise RuntimeError("fight/epoch changed; script not carried into another game")
        same_tick=old is not None and t==old["tick"]
        if same_tick and kind!="full":raise RuntimeError("invalid same-tick delta")
        if kind=="delta" and (not old or reply.get("baseTick")!=old["tick"]):
            raise RuntimeError("delta without its exact base")
        f=dict(reply)
        f.pop("_private_fogless",None)
        if self.private_fogless:f["_private_fogless"]=True
        for label,idkey,maxn,removed in (("seeds","slot",10,"removedSeeds"),("plants","id",256,"removedPlants"),("zombies","id",256,"removedZombies")):
            incoming=f[label]
            if type(incoming)!=list or len(incoming)>maxn:raise ValueError("entity bound")
            keyed=dict((a[idkey],a) for a in (old[label] if kind=="delta" and label!="seeds" else []))
            gone=f.get(removed,[])
            if type(gone)!=list or len(gone)>maxn:raise ValueError("removal bound")
            for i in gone:keyed.pop(_int(i,0,2**63-1),None)
            seen=set()
            for entry in incoming:
                i=_int(entry[idkey],0,2**63-1)
                if i in seen:raise ValueError("duplicate id")
                seen.add(i);keyed[i]=entry
            if len(keyed)>maxn:raise ValueError("expanded entity bound")
            f[label]=sorted(keyed.values(),key=lambda x:x[idkey])
        if f["zombies"] and (f["enemiesHidden"] or _fog_hidden(f)):raise RuntimeError("hidden enemies returned")
        # Full bounded optional table on both full and delta replies.
        # Do not carry old item rows across a reply lacking the extension.
        if "placeItems" in f or "placeItemsHidden" in f:
            _place_items(f)
        if any(any(k in a for k in ("active","initialCd","elapsedCd")) for a in f["seeds"]):
            _seed_cd(f)
        if f.get("plantReject") is not None:_plant_reject(f)
        if f.get("gridCooldown") is not None:_grid_cooldown(f)
        if f.get("entityHealth") is True:_entity_health(f)
        if f.get("plantGeometry") is True:_plant_geometry(f)
        self.frame=f
        # A full reset at the SAME tick can hide a previously visible enemy.
        # Replace the base immediately but never run the decision callbacks twice.
        return None if same_tick else f

class Worker:
    """Strict ASCII record protocol. stdout is not a shell and cannot choose its destination."""
    def __init__(self,path,preview_roster=False,select_cards=False,grid_cooldown=False,*,collect_ordinary=False,visible_items=False,random_roster_list=False,zombie_state=False,zombie_geometry=False,plant_reject=False,entity_health=False,fight_hooks=False,active_script=False,cobs=False,cob_cooldown=False,cob_repair=False,natural_roster_port=False,legacy_exact_roster=False,plant_geometry=False,reload_metadata=False,plant_position=False,grid_centers=False,script_hud=False,seed_cost=False,seed_base=False,script_pace=False,plant_effects=False,cob_state=False,file_log_dir=None,cob_countdown=False,survival_round=False,allow_deck_fill=False,board_keys=False,board_key_press=False,board_mouse=False,worker_hooks=False,script_notices=False,menu_start=None,menu_return=False,card_proof=False,confirmed_card=False,private_avz=False,private_history=False,private_maid=False,private_entities=False,private_scenario=None,private_roster=None,private_wavelength=None,private_exact_roster=None,reload_cancel_key=None,original_lawn_coordinates=False,original_lawn_hud=False,original_full_zombies=False,original_full_grid=False,original_plant_lookup=False,original_zombie_extras=False,held_removal=False,original_full_plants=False,original_private_startup_sun=False,original_ash_timing=False,original_private_exit_observation=False,persist_rounds=False,worker_diagnostics=None):
        exe=pathlib.Path(path).resolve(strict=True)
        if not exe.is_file():raise ValueError("trusted script executable required")
        env=dict(os.environ,PVZ_AVZ2_PLACE_ITEMS="1",PVZ_AVZ2_SEED_CD="1",PVZ_AVZ2_ZOMBIE_DETAIL="1")
        for key,value in (("PVZ_AVZ2_COLLECT_ORDINARY","1" if collect_ordinary else None),("PVZ_AVZ2_VISIBLE_ITEMS","1" if visible_items else None),("PVZ_AVZ2_WORKER_HOOKS","1" if worker_hooks else None),("PVZ_AVZ2_NOTICES","1" if script_notices else None),
                          ("PVZ_AVZ2_MENU_START",str(menu_start) if menu_start is not None else None),("PVZ_AVZ2_MENU_RETURN","1" if menu_return else None)):
            env.pop(key,None)
            if value is not None:env[key]=value
        env.pop("PVZ_AVZ2_PERSIST_ROUNDS",None)
        if persist_rounds:env["PVZ_AVZ2_PERSIST_ROUNDS"]="1"
        env.pop("PVZ_AVZ2_PRIVATE_WAVELENGTH",None)
        if private_wavelength is not None:env["PVZ_AVZ2_PRIVATE_WAVELENGTH"]="1"
        env.pop("PVZ_AVZ2_PRIVATE_EXACT_ROSTER",None)
        if private_exact_roster is not None:env["PVZ_AVZ2_PRIVATE_EXACT_ROSTER"]="1"
        env.pop("PVZ_AVZ2_PRIVATE_ROSTER",None)
        if private_roster is not None:env["PVZ_AVZ2_PRIVATE_ROSTER"]="1"
        env.pop("PVZ_AVZ2_ORIGINAL_PRIVATE_EXIT_OBSERVATION",None)
        if original_private_exit_observation:env["PVZ_AVZ2_ORIGINAL_PRIVATE_EXIT_OBSERVATION"]="1"
        env.pop("PVZ_AVZ2_ORIGINAL_PRIVATE_STARTUP_SUN",None)
        if original_private_startup_sun:env["PVZ_AVZ2_ORIGINAL_PRIVATE_STARTUP_SUN"]="1"
        env.pop("PVZ_AVZ2_PRIVATE_SCENARIO",None)
        if private_scenario is not None:env["PVZ_AVZ2_PRIVATE_SCENARIO"]="1"
        env.pop("PVZ_AVZ2_ORIGINAL_ZOMBIE_EXTRAS",None)
        if original_zombie_extras:env["PVZ_AVZ2_ORIGINAL_ZOMBIE_EXTRAS"]="1"
        env.pop("PVZ_AVZ2_ORIGINAL_FULL_GRID",None)
        if original_full_grid:env["PVZ_AVZ2_ORIGINAL_FULL_GRID"]="1"
        env.pop("PVZ_AVZ2_ORIGINAL_FULL_ZOMBIES",None)
        if original_full_zombies:env["PVZ_AVZ2_ORIGINAL_FULL_ZOMBIES"]="1"
        env.pop("PVZ_AVZ2_ORIGINAL_FULL_PLANTS",None)
        if original_full_plants:env["PVZ_AVZ2_ORIGINAL_FULL_PLANTS"]="1"
        env.pop("PVZ_AVZ2_ORIGINAL_PLANT_LOOKUP",None)
        if original_plant_lookup:env["PVZ_AVZ2_ORIGINAL_PLANT_LOOKUP"]="1"
        env.pop("PVZ_AVZ2_PRIVATE_ENTITIES",None)
        if private_entities:env["PVZ_AVZ2_PRIVATE_ENTITIES"]="1"
        env.pop("PVZ_AVZ2_PRIVATE_MAID",None)
        if private_maid:env["PVZ_AVZ2_PRIVATE_MAID"]="1"
        env.pop("PVZ_AVZ2_PRIVATE_HISTORY",None)
        if private_history:env["PVZ_AVZ2_PRIVATE_HISTORY"]="1"
        env.pop("PVZ_AVZ2_PRIVATE_COMPAT",None)
        if private_avz:env["PVZ_AVZ2_PRIVATE_COMPAT"]="1"
        env.pop("PVZ_AVZ2_CONFIRMED_CARD",None)
        if confirmed_card:env["PVZ_AVZ2_CONFIRMED_CARD"]="1"
        env.pop("PVZ_AVZ2_HELD_REMOVAL",None)
        if held_removal:env["PVZ_AVZ2_HELD_REMOVAL"]="1"
        env.pop("PVZ_AVZ2_CARD_PROOF",None)
        if card_proof:env["PVZ_AVZ2_CARD_PROOF"]="1"
        env.pop("PVZ_AVZ2_BOARD_KEY_PRESS",None)
        if board_key_press:env["PVZ_AVZ2_BOARD_KEY_PRESS"]="1"
        env.pop("PVZ_AVZ2_BOARD_KEYS",None)
        if board_keys:env["PVZ_AVZ2_BOARD_KEYS"]="1"
        env.pop("PVZ_AVZ2_BOARD_MOUSE",None)
        if board_mouse:env["PVZ_AVZ2_BOARD_MOUSE"]="1"
        env.pop("PVZ_AVZ2_RELOAD_CANCEL_KEY",None)
        if reload_cancel_key is not None:env["PVZ_AVZ2_RELOAD_CANCEL_KEY"]=str(reload_cancel_key)
        env.pop("PVZ_AVZ2_DECK_FILL",None)
        if allow_deck_fill:env["PVZ_AVZ2_DECK_FILL"]="1"
        env.pop("PVZ_AVZ2_SURVIVAL_ROUND",None)
        if survival_round:env["PVZ_AVZ2_SURVIVAL_ROUND"]="1"
        env.pop("PVZ_AVZ2_LOG_DIR",None)
        if file_log_dir is not None:env["PVZ_AVZ2_LOG_DIR"]=str(file_log_dir)
        env.pop("PVZ_AVZ2_PLANT_EFFECTS",None)
        env.pop("PVZ_AVZ2_ORIGINAL_ASH_TIMING",None)
        if original_ash_timing:env["PVZ_AVZ2_ORIGINAL_ASH_TIMING"]="1"
        if plant_effects:env["PVZ_AVZ2_PLANT_EFFECTS"]="1"
        env.pop("PVZ_AVZ2_SCRIPT_PACE",None)
        if script_pace:env["PVZ_AVZ2_SCRIPT_PACE"]="1"
        env.pop("PVZ_AVZ2_SEED_BASE",None)
        if seed_base:env["PVZ_AVZ2_SEED_BASE"]="1"
        env.pop("PVZ_AVZ2_SEED_COST",None)
        if seed_cost:env["PVZ_AVZ2_SEED_COST"]="1"
        env.pop("PVZ_AVZ2_COB_REPAIR",None)
        if cob_repair:env["PVZ_AVZ2_COB_REPAIR"]="1"
        env.pop("PVZ_AVZ2_COB_CD",None)
        if cob_cooldown:env["PVZ_AVZ2_COB_CD"]="1"
        env.pop("PVZ_AVZ2_COB_COUNTDOWN",None)
        if cob_countdown:env["PVZ_AVZ2_COB_COUNTDOWN"]="1"
        env.pop("PVZ_AVZ2_COB_STATE",None)
        if cob_state:env["PVZ_AVZ2_COB_STATE"]="1"
        env.pop("PVZ_AVZ2_COBS",None)
        if cobs:env["PVZ_AVZ2_COBS"]="1"
        env.pop("PVZ_AVZ2_ACTIVE_SCRIPT",None)
        if active_script:env["PVZ_AVZ2_ACTIVE_SCRIPT"]="1"
        env.pop("PVZ_AVZ2_FIGHT_HOOKS",None)
        if fight_hooks:env["PVZ_AVZ2_FIGHT_HOOKS"]="1"
        env.pop("PVZ_AVZ2_RELOAD_METADATA",None)
        if reload_metadata:env["PVZ_AVZ2_RELOAD_METADATA"]="1"
        env.pop("PVZ_AVZ2_ENTITY_HEALTH",None)
        if entity_health:env["PVZ_AVZ2_ENTITY_HEALTH"]="1"
        env.pop("PVZ_AVZ2_ZSTATE",None)
        if zombie_state:env["PVZ_AVZ2_ZSTATE"]="1"
        env.pop("PVZ_AVZ2_ZOMBIE_GEOMETRY",None)
        env.pop("PVZ_AVZ2_PLANT_GEOMETRY",None)
        if plant_geometry:env["PVZ_AVZ2_PLANT_GEOMETRY"]="1"
        env.pop("PVZ_AVZ2_PLANT_POSITION",None)
        if plant_position:env["PVZ_AVZ2_PLANT_POSITION"]="1"
        env.pop("PVZ_AVZ2_GRID_CENTERS",None)
        if grid_centers:env["PVZ_AVZ2_GRID_CENTERS"]="1"
        env.pop("PVZ_AVZ2_ORIGINAL_COORDS",None)
        if original_lawn_coordinates:
            if not grid_centers:raise ValueError("original lawn coordinates require native grid centers")
            env["PVZ_AVZ2_ORIGINAL_COORDS"]="1"
        env.pop("PVZ_AVZ2_ORIGINAL_HUD",None)
        if original_lawn_hud:
            if not original_lawn_coordinates or not script_hud:raise ValueError("explicit original HUD map requires original coordinate and HUD profiles")
            env["PVZ_AVZ2_ORIGINAL_HUD"]="1"
        env.pop("PVZ_AVZ2_SCRIPT_HUD",None)
        if script_hud:env["PVZ_AVZ2_SCRIPT_HUD"]="1"
        env.pop("PVZ_AVZ2_PLANT_REJECT",None)
        if zombie_geometry:env["PVZ_AVZ2_ZOMBIE_GEOMETRY"]="1"
        if plant_reject:env["PVZ_AVZ2_PLANT_REJECT"]="1"
        env.pop("PVZ_AVZ2_LEGACY_EXACT_ROSTER",None)
        if legacy_exact_roster:env["PVZ_AVZ2_LEGACY_EXACT_ROSTER"]="1"
        env.pop("PVZ_AVZ2_NATURAL_ROSTER_PORT",None)
        if natural_roster_port:env["PVZ_AVZ2_NATURAL_ROSTER_PORT"]="1"
        env.pop("PVZ_AVZ2_ROSTER",None)
        env.pop("PVZ_AVZ2_SELECT_CARDS",None)
        env.pop("PVZ_AVZ2_GRID_COOLDOWN",None)
        if grid_cooldown:env["PVZ_AVZ2_GRID_COOLDOWN"]="1"
        if preview_roster:env["PVZ_AVZ2_ROSTER"]="1"
        env.pop("PVZ_AVZ2_RANDOM_LIST",None)
        env.pop("PVZ_AVZ2_RANDOM_FIELD_V2",None)
        if random_roster_list:env.update(PVZ_AVZ2_RANDOM_LIST="1",PVZ_AVZ2_RANDOM_FIELD_V2="1")
        if select_cards:env["PVZ_AVZ2_SELECT_CARDS"]="1"
        self.stderr_path=pathlib.Path(worker_diagnostics).resolve() if worker_diagnostics is not None else None
        self.stderr_file=self.stderr_path.open("xb",buffering=0) if self.stderr_path else None
        try:self.proc=subprocess.Popen([str(exe)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.stderr_file,bufsize=0,env=env)
        except BaseException:
            if self.stderr_file:self.stderr_file.close()
            raise
        self.proc.stdout=io.BufferedReader(self.proc.stdout,buffer_size=8192)
        self.lines=queue.Queue(maxsize=64)
        self.writes=queue.Queue(maxsize=1)
        self.closed=threading.Event()
        def read():
            try:
                # Bound unterminated lines as well as commands per response.
                while not self.closed.is_set():
                    wire=self.proc.stdout.readline(513)
                    if not wire:break
                    if len(wire)>512 or not wire.endswith(b"\n"):raise ValueError("invalid native line length")
                    line=wire.decode("ascii").rstrip("\r\n")
                    if not line or not line.isprintable():raise ValueError("invalid native record")
                    self.lines.put(line,timeout=2)
            except Exception as e:
                try:self.lines.put(e,timeout=.1)
                except queue.Full:pass
            finally:
                try:self.lines.put(None,timeout=.1)
                except queue.Full:pass
        self.reader=threading.Thread(target=read,daemon=True);self.reader.start()
        def write():
            while not self.closed.is_set():
                try:item=self.writes.get(timeout=.3)
                except queue.Empty:continue
                data,done=item
                try:
                    at=0
                    while at<len(data):
                        n=self.proc.stdin.write(data[at:])
                        if not n:raise BrokenPipeError("controller pipe closed")
                        at+=n
                    self.proc.stdin.flush();done.put(None)
                except Exception as e:done.put(e);return
        self.writer=threading.Thread(target=write,daemon=True);self.writer.start()

    def line(self,deadline):
        left=deadline-time.monotonic()
        if left<=0:raise TimeoutError("trusted native script timed out")
        try:v=self.lines.get(timeout=left)
        except queue.Empty:raise TimeoutError("trusted native script did not answer")
        if isinstance(v,Exception):raise v
        if v is None:raise EOFError("native script closed its output")
        return v

    def send(self,lines,deadline):
        # A program that stops reading cannot hang the game or the controller.
        payload=("\n".join(lines)+"\n").encode("ascii")
        if len(payload)>128*1024:raise ValueError("frame exceeds wire bound")
        done=queue.SimpleQueue()
        self.writes.put_nowait((payload,done))
        try:r=done.get(timeout=max(.01,deadline-time.monotonic()))
        except queue.Empty:raise TimeoutError("native script stopped reading")
        if r:raise r

    def close(self):
        self.closed.set()
        if self.proc.poll() is None:
            self.proc.terminate()
            try:self.proc.wait(3)
            except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait(3)
        self.proc.stdin.close();self.proc.stdout.close()
        if self.stderr_file:self.stderr_file.close()

class _RoundWorker:
    """Own a single child and immutable permission profile for this bounded game session."""
    def __init__(self):
        self.worker=None;self.profile=None;self.number=0;self.expected=None;self.between=False
    def acquire(self,path,opts,ask,deadline):
        if self.expected is not None:
            live=_fight_state(ask)
            if any(live[k]!=self.expected[k] for k in ("boardSession","mode","round")) or live["phase"] not in ("chooser","playing"):
                raise RuntimeError("persistent worker no longer on approved next round")
        if self.worker is None:
            self.profile=(path,opts.copy())
            self.worker=Worker(path,persist_rounds=True,**opts)
            if self.worker.line(deadline)!="ROUNDSESSION 1":raise RuntimeError("worker lacks persistent-round protocol; rebuild with current SDK")
        elif self.profile!=(path,opts) or not self.between:
            raise RuntimeError("persistent worker profile or lifecycle changed")
        self.number+=1;self.between=False
        self.worker.send([f"BEGIN {self.number}"],deadline)
        return self.worker
    def close(self,normal):
        if self.worker is None:return
        try:
            if normal and self.between:
                deadline=time.monotonic()+3
                self.worker.send(["CLOSE"],deadline)
                if self.worker.line(deadline)!="CLOSED" or self.worker.proc.wait(3)!=0:
                    raise RuntimeError("persistent worker failed orderly shutdown")
        finally:self.worker.close()

def _fog_hidden(f):return f["scene"]==3 and f.get("_private_fogless") is not True

def _place_items(f):
    hidden=f.get("placeItemsHidden")
    items=f.get("placeItems")
    if type(hidden) is not bool or type(items) is not list or len(items)>108:
        raise ValueError("invalid place-item table")
    if (hidden and items) or (not hidden and (f["enemiesHidden"] or _fog_hidden(f))):
        raise ValueError("hidden place-item data")
    output=[];cells=set()
    for x in items:
        k=_int(x["type"],2,3);row=_int(x["row"],1,f["rows"]);col=_int(x["col"],1,9)
        key=k*100+(row-1)*9+col-1
        if key!=_int(x["id"],0,999) or key in cells:raise ValueError("invalid/duplicate place-item cell")
        cells.add(key)
        value=x["value"]
        if k==3 and value is not None:raise ValueError("unsupported ladder value")
        v=-1 if value is None else _int(value,1,18000)
        output.append((k,row,col,v))
    return (not hidden),output

def _seed_cd(f):
    rows=[]
    for s in f["seeds"]:
        slot=_int(s["slot"],1,10)
        names=("active","initialCd","elapsedCd")
        present=[key in s for key in names]
        if not any(present):
            rows.append((slot,-1,-1,-1));continue
        if not all(present):raise ValueError("partial seed cooldown fields")
        active,initial,elapsed=(s[k] for k in names)
        if active is None and initial is None and elapsed is None:
            rows.append((slot,-1,-1,-1));continue
        if _int(s["type"],-1,87)<0:raise ValueError("cooldown state for absent seed")
        actual=_truth(active);total=_int(initial,0,2**31-2);spent=_int(elapsed,0,total)
        rows.append((slot,actual,total,spent))
    return rows

def _zombie_detail(f):
    zombies=f["zombies"]
    if type(zombies) is not list or len(zombies)>256 or (zombies and (f["enemiesHidden"] or _fog_hidden(f))):
        raise ValueError("invalid/hidden zombie detail table")
    result=[];seen=set()
    for z in zombies:
        ident=_int(z["id"],0,2**31-1)
        if ident in seen:raise ValueError("duplicate detail id")
        seen.add(ident)
        fields=[]
        for key in ("existTime","slowCountdown","freezeCountdown","fixationCountdown"):
            if key not in z:raise ValueError("missing negotiated zombie detail field")
            fields.append(-1 if z[key] is None else _int(z[key],0,2**31-1))
        result.append((ident,*fields))
    return result

def _grid_cooldown(f):
    table=f.get("gridCooldown")
    if type(table) is not dict:raise ValueError("missing negotiated grid cooldown table")
    columns=table.get("columns");cells=table.get("cells")
    if not isinstance(columns,str) or len(columns)!=9 or set(columns)-set("01") or type(cells) is not list or len(cells)>54:
        raise ValueError("bad grid cooldown table")
    seen=set();output=[]
    for q in cells:
        row=_int(q["row"],1,f["rows"]);col=_int(q["col"],1,9)
        if columns[col-1]!="1" or (row,col) in seen:raise ValueError("hidden/duplicate grid cooldown cell")
        seen.add((row,col));output.append((row,col,_int(q["ice"],0,3000),_int(q["crater"],0,18000)))
    return columns,output

def _zombie_state(f):
    zombies=f["zombies"]
    if type(zombies) is not list or len(zombies)>256 or (zombies and (f["enemiesHidden"] or _fog_hidden(f))):
        raise ValueError("invalid/hidden zombie state table")
    rows=[];seen=set()
    for z in zombies:
        ident=_int(z["id"],0,2**31-1)
        if ident in seen:raise ValueError("duplicate zombie state id")
        seen.add(ident)
        if not all(k in z for k in ("ordinate","state","stateCountdown","circulationRate")):
            raise ValueError("missing negotiated zombie state field")
        y=z["ordinate"]
        if type(y) not in (int,float) or not math.isfinite(y) or not 0<=y<600:raise ValueError("invalid visible ordinate")
        phase=-1 if z["state"] is None else _int(z["state"],0,95)
        cd=-1 if z["stateCountdown"] is None else _int(z["stateCountdown"],0,110)
        if cd!=-1 and phase!=16:raise ValueError("unsupported visible state countdown")
        rate=-1 if z["circulationRate"] is None else z["circulationRate"]
        if type(rate) not in (int,float) or not math.isfinite(rate) or (rate!=-1 and not (phase in (16,70) and 0<=rate<=1)):
            raise ValueError("unsupported visible animation rate")
        rows.append((ident,y,phase,cd,rate))
    return rows

def _zombie_geometry(f):
    zombies=f["zombies"]
    if type(zombies) is not list or len(zombies)>256 or (zombies and (f["enemiesHidden"] or _fog_hidden(f))):
        raise ValueError("invalid/hidden zombie geometry table")
    keys=("attackAbscissa","attackWidth","bulletAbscissa","hurtWidth","effectiveAttackLeft",
          "effectiveAttackWidth","effectiveHurtLeft","effectiveHurtWidth")
    result=[];seen=set()
    for z in zombies:
        ident=_int(z["id"],0,2**31-1)
        if ident in seen or "geometry" not in z:raise ValueError("missing/duplicate negotiated geometry row")
        seen.add(ident);g=z["geometry"]
        if g is None:result.append((ident,0,0,0,0,0,0,0,0,0));continue
        if type(g) is not dict or set(g)!=set(keys):raise ValueError("invalid geometry fields")
        result.append((ident,1,*(_int(g[k],-4096 if i%2==0 else 0,4096) for i,k in enumerate(keys))))
    return result

def _plant_reject(f):
    table=f.get("plantReject")
    if table is None:return []
    if type(table) is not dict or set(table)!={"available","rows"} or type(table["available"]) is not bool:
        raise ValueError("invalid plant reject table")
    rows=table["rows"]
    if type(rows) is not list or len(rows)>10 or (rows and not table["available"]):
        raise ValueError("invalid plant reject size/availability")
    selected=set()
    for seed in f["seeds"]:
        t=_int(seed["type"],-1,87)
        if t>=0:selected.add(t-48 if t>=48 else t)
    result=[];seen=set();length=_int(f["rows"],1,6)*9
    for item in rows:
        if type(item) is not dict or set(item)!={"type","cells"}:raise ValueError("invalid plant reject row")
        kind=_int(item["type"],0,47);cells=item["cells"]
        if kind not in selected or kind in seen or type(cells) is not str or len(cells)!=length or set(cells)-set("0123456789ABCD?"):
            raise ValueError("invalid plant reject cells or selected type")
        seen.add(kind);result.append((kind,cells))
    return result

def _entity_health(f):
    if f.get("entityHealth") is not True:raise ValueError("missing negotiated entity health marker")
    plants,zombies=f["plants"],f["zombies"]
    if type(plants) is not list or type(zombies) is not list or len(plants)>256 or len(zombies)>256:
        raise ValueError("entity health count bound")
    if zombies and (f["enemiesHidden"] or _fog_hidden(f)):raise ValueError("hidden armor data")
    ph,zh=[],[]
    seen=set()
    for p in plants:
        ident=_int(p["id"],0,2**31-1)
        if ident in seen or "maxHp" not in p:raise ValueError("duplicate/missing plant max HP")
        seen.add(ident)
        maximum=-1 if p["maxHp"] is None else _int(p["maxHp"],1,2**31-1)
        if maximum!=-1 and maximum<_int(p["hp"],1,2**31-1):raise ValueError("inconsistent maximum health")
        ph.append((ident,maximum))
    seen=set()
    for z in zombies:
        ident=_int(z["id"],0,2**31-1)
        if ident in seen or "oneHp" not in z or "twoHp" not in z:raise ValueError("duplicate/missing armor HP")
        seen.add(ident)
        zh.append((ident,*(-1 if z[key] is None else _int(z[key],0,2**31-1) for key in ("oneHp","twoHp"))))
    return ph,zh

def _plant_geometry(f):
    if f.get("plantGeometry") is not True:raise ValueError("missing negotiated plant geometry")
    plants=f.get("plants")
    if type(plants) is not list or len(plants)>256:raise ValueError("invalid plant geometry rows")
    seen=set();rows=[]
    for p in plants:
        ident=_int(p["id"],0,2**31-1)
        if ident in seen or "geometry" not in p:raise ValueError("duplicate/missing plant geometry")
        seen.add(ident);g=p["geometry"]
        if g is None:rows.append((ident,0,0,0));continue
        if type(g) is not dict or set(g)!={"effectiveDefenseLeft","effectiveDefenseWidth"}:raise ValueError("invalid plant geometry")
        rows.append((ident,1,_int(g["effectiveDefenseLeft"],-4096,4096),_int(g["effectiveDefenseWidth"],0,4096)))
    return rows

def _plant_position(f):
    if f.get("plantGeometry") is not True:raise ValueError("plant position requires native geometry")
    rows=[]
    for p in f["plants"]:
        ident=_int(p["id"],0,2**31-1)
        if "position" not in p:raise ValueError("missing native plant position")
        q=p["position"]
        if q is None:rows.append((ident,0,0,0));continue
        if type(q) is not dict or set(q)!={"x","y"}:raise ValueError("invalid native plant position")
        rows.append((ident,1,_int(q["x"],-4096,4096),_int(q["y"],-4096,4096)))
    return rows

def _grid_centers(f):
    rows=_int(f["rows"],5,6)
    if f.get("plantGeometry") is not True or type(f.get("gridCenters")) is not list or len(f["gridCenters"])!=rows*9:
        raise ValueError("missing negotiated native grid centers")
    out=[]
    for i,p in enumerate(f["gridCenters"]):
        row,col=divmod(i,9);row+=1;col+=1
        if type(p) is not dict or set(p)!={"row","col","x","y"} or _int(p["row"],1,6)!=row or _int(p["col"],1,9)!=col:
            raise ValueError("invalid native grid center")
        if p["x"] is None or p["y"] is None:
            if p["x"] is not None or p["y"] is not None:raise ValueError("partial native grid center")
            out.append((row,col,0,0,0));continue
        out.append((row,col,1,_int(p["x"],-4096,4096),_int(p["y"],-4096,4096)))
    return out

def _original_full_plants(raw,f,entities):
    expected={"ok","profile","epoch","tick","plants"}
    if (type(raw) is not dict or set(raw)!=expected or raw["ok"] is not True or
        raw["profile"]!="private-avz-plant-details-v1" or type(raw["epoch"]) is not int or
        type(raw["tick"]) is not int or raw["epoch"]!=f["epoch"] or raw["tick"]!=f["tick"]):
        raise ValueError("stale/unrecognized original full plant detail")
    if type(raw["plants"]) is not list or len(raw["plants"])!=len(entities) or len(entities)>16384:raise ValueError("original full plant detail count")
    def identity(p):
        return (_int(p["id"],0,2**31-1),_int(p["type"],0,95),_int(p["row"],0,f["rows"]-1),_int(p["col"],0,8),_int(p["hp"],1,2**31-1))
    expectedIds={identity(p)[0]:identity(p) for p in entities}
    if len(expectedIds)!=len(entities):raise ValueError("duplicate private native plant identity")
    observed={}
    for p in raw["plants"]:
        if type(p) is not dict or set(p)!={"id","type","row","col","hp","asleep","maxHp","position","defense","state","stateCountdown"}:raise ValueError("malformed original full plant detail")
        base=identity(p);ident=base[0]
        if expectedIds.get(ident)!=base or ident in observed:raise ValueError("original full plant detail identity/state mismatch")
        asleep=_truth(p["asleep"])
        hp=p["maxHp"];health=(0,0) if hp is None else (1,_int(hp,1,2**31-1))
        position=p["position"]
        if position is None:pos=(0,0,0)
        else:
            if type(position) is not dict or set(position)!={"x","y"}:raise ValueError("malformed original plant position")
            pos=(1,_int(position["x"],-4096,4096),_int(position["y"],-4096,4096))
        defense=p["defense"]
        if defense is None:rect=(0,0,0,0,0)
        else:
            if type(defense) is not dict or set(defense)!={"left","top","width","height"}:raise ValueError("malformed original plant defense")
            rect=(1,_int(defense["left"],-4096,4096),_int(defense["top"],-4096,4096),_int(defense["width"],0,4096),_int(defense["height"],0,4096))
        state=p["state"];countdown=p["stateCountdown"]
        if state is not None and (_int(state,35,38)<35 or base[1]!=47):raise ValueError("noncannon original plant state")
        if countdown is not None and state is None:raise ValueError("unrecognized original plant state countdown")
        state=-1 if state is None else state
        countdown=-1 if countdown is None else _int(countdown,0,2**31-1)
        observed[ident]=(ident,asleep,*health,*pos,*rect,state,countdown)
    # Existing public rows remain the independent ordinary projection. A
    # public owner plant must match the authorized detail at this held frame;
    # None in the public profile is allowed and never replaced in-place.
    byId={p["id"]:p for p in raw["plants"]}
    if type(f.get("plants")) is not list:raise ValueError("missing public plant projection")
    publicSeen=set()
    for p in f["plants"]:
        ident=_int(p["id"],0,2**31-1)
        if ident in publicSeen or ident not in byId:raise ValueError("public/private plant identity mismatch")
        publicSeen.add(ident);q=byId[ident]
        if (p["type"],p["row"]-1,p["col"]-1,p["hp"],p["asleep"])!=(q["type"],q["row"],q["col"],q["hp"],q["asleep"]):raise ValueError("public/private plant base mismatch")
        for publicKey,privateKey in (("maxHp","maxHp"),("position","position"),("cobState","state"),("cobStateCountdown","stateCountdown")):
            if p.get(publicKey) is not None and p[publicKey]!=q[privateKey]:raise ValueError("public/private plant detail mismatch")
        if p.get("geometry") is not None:
            g=p["geometry"];h=q["defense"]
            if h is None or g.get("effectiveDefenseLeft")!=h["left"] or g.get("effectiveDefenseWidth")!=h["width"]:raise ValueError("public/private plant defense mismatch")
    return [observed[p["id"]] for p in entities]

def _original_zombie_extras(raw,f,entities):
    expected={"ok","profile","epoch","tick","zombies"}
    if (type(raw) is not dict or set(raw)!=expected or raw["ok"] is not True or
        raw["profile"]!="private-avz-zombie-extras-v1" or type(raw["epoch"]) is not int or
        type(raw["tick"]) is not int or raw["epoch"]!=f["epoch"] or raw["tick"]!=f["tick"]):
        raise ValueError("stale/unrecognized original zombie extras")
    if type(raw["zombies"]) is not list or len(raw["zombies"])!=len(entities) or len(entities)>16384:raise ValueError("original zombie extras count")
    expectedIds={_int(z["id"],0,2**31-1) for z in entities}
    if len(expectedIds)!=len(entities):raise ValueError("duplicate private native identity")
    observed={}
    for z in raw["zombies"]:
        if type(z) is not dict or set(z)!={"id","hurtHeight","bulletOrdinate","attackOrdinate","isEat"}:raise ValueError("malformed original zombie extras")
        ident=_int(z["id"],0,2**31-1)
        if ident not in expectedIds or ident in observed:raise ValueError("original zombie extras identity mismatch")
        def field(name,lo):
            x=z[name]
            return (0,0) if x is None else (1,_int(x,lo,4096))
        observed[ident]=(ident,*field("hurtHeight",0),*field("bulletOrdinate",-4096),*field("attackOrdinate",-4096),_truth(z["isEat"]))
    return [observed[z["id"]] for z in entities]

def _original_full_grid(raw,f):
    expected={"ok","profile","epoch","tick","rows","centers"}
    if (type(raw) is not dict or set(raw)!=expected or raw["ok"] is not True or
        raw["profile"]!="private-avz-grid-v1" or type(raw["epoch"]) is not int or
        type(raw["tick"]) is not int or raw["epoch"]!=f["epoch"] or raw["tick"]!=f["tick"] or
        type(raw["rows"]) is not int or raw["rows"]!=f["rows"]):
        raise ValueError("stale/unrecognized original full grid")
    rows=_grid_centers(f)
    full=raw["centers"]
    if type(full) is not list or len(full)!=len(rows):raise ValueError("original full grid count")
    result=[]
    origin=None
    for i,(row,col,known,x,y) in enumerate(rows):
        q=full[i]
        if type(q) is not dict or set(q)!={"row","col","x","y"} or _int(q["row"],1,6)!=row or _int(q["col"],1,9)!=col:
            raise ValueError("original full grid cell order")
        px,py=_int(q["x"],-4096,4096),_int(q["y"],-4096,4096)
        if known and (px!=x or py!=y):raise ValueError("original full grid diverges from public grid")
        inferred=px-80*col
        if not -4096<=inferred<=4096 or (origin is not None and inferred!=origin):raise ValueError("original full grid origin")
        origin=inferred
        result.append((row,col,px,py))
    return result

def _original_hud_map(raw,f):
    expected={"ok","profile","epoch","tick","boardX","boardY","boardScale","canvasWidth","canvasHeight","screenWidth","screenHeight","screenScale","screenX","screenY"}
    if type(raw) is not dict or set(raw)!=expected or raw["ok"] is not True or raw["profile"]!="original-lawn-hud-map-v1" or type(raw["epoch"]) is not int or type(raw["tick"]) is not int or raw["epoch"]!=f["epoch"] or raw["tick"]!=f["tick"]:
        raise ValueError("stale/unrecognized original HUD map")
    def scale(key,lo,hi):
        v=raw[key]
        if type(v) not in (int,float) or not math.isfinite(v) or not lo<=v<=hi:raise ValueError("invalid HUD scale")
        return format(v,'.9g')
    w,h=_int(raw["screenWidth"],1,16384),_int(raw["screenHeight"],1,16384)
    return (_int(raw["boardX"],-4096,4096),_int(raw["boardY"],-4096,4096),scale("boardScale",.1,4),
            _int(raw["canvasWidth"],1,8192),_int(raw["canvasHeight"],1,8192),w,h,scale("screenScale",.01,16),
            _int(raw["screenX"],0,w),_int(raw["screenY"],0,h))
def _encode(f,acks,place_items=False,seed_cd=False,zombie_detail=False,grid_cooldown=False,*,visible_items=False,zombie_state=False,zombie_geometry=False,plant_reject=False,entity_health=False,cobs=False,cob_cooldown=False,cob_repair=False,plant_geometry=False,plant_position=False,grid_centers=False,seed_cost=False,seed_base=False,effect_rows=None,cob_state=False,cob_countdown=False,round_value=None,key_codes=None,key_mouse=None,card_proofs=None,private_wave=None,private_entities=None,original_hud_map=None,original_full_grid=None,original_zombie_extras=None,original_plant_details=None):
    anchor=f.get("waveStart");lead=f.get("confirmedNextWaveIn")
    a=_int(anchor if anchor is not None else -1,-1,2**31-1)
    l=_int(lead if lead is not None else -1,-1,2**31-1)
    s,p,z=f["seeds"],f["plants"],f["zombies"]
    fields=[_int(f["epoch"],0,2**63-1),_int(f["tick"],0,2**31-1),_int(f["wave"],0,65535),a,l,
            _int(f["sun"],0,2**31-1),_int(f["rows"],1,6),_int(f["scene"],-1,9),_truth(f["enemiesHidden"]),len(s),len(p),len(z),len(acks)]
    yield "FRAME "+" ".join(map(str,fields))
    for v in s:
        yield "S %d %d %d %d"%(_int(v["slot"],1,10),_int(v["type"],-1,10000),_truth(v["ready"]),_int(v["cooldown"],0,2**31-1))
    for v in p:
        yield "P %d %d %d %d %d %d"%(_int(v["id"],0,2**63-1),_int(v["type"],0,10000),_int(v["row"],1,6),_int(v["col"],1,9),_int(v["hp"],0,2**31-1),_truth(v["asleep"]))
    for v in z:
        x=v["x"]
        if type(x) not in (int,float) or not math.isfinite(x) or not -10000<x<10000:raise ValueError("enemy x")
        yield "Z %d %d %d %.8g %d"%(_int(v["id"],0,2**63-1),_int(v["type"],0,10000),_int(v["row"],1,6),x,_int(v["hp"],0,2**31-1))
    for rid,result,tick in acks:
        if not isinstance(result,str) or not result.isascii() or not result.replace("-","").replace(":","").isalnum() or len(result)>64:raise ValueError("unexpected receipt")
        yield f"R {rid} {result} {_int(tick,-1,2**31-1)}"
    if visible_items:
        table=f.get("ordinaryDrops"); rows=table.get("rows") if isinstance(table,dict) else None
        if not isinstance(rows,list) or len(rows)>256 or type(table.get("available"))!=bool or (not table["available"] and rows):raise ValueError("invalid visible drops")
        yield f"DROPS {int(table['available'])} {len(rows)}"
        ids=set()
        for v in rows:
            i=_int(v["id"],0,2**31-1);typ=_int(v["type"],1,23);x=v["x"];y=v["y"]
            if i in ids or typ not in (1,2,3,4,5,6,17,23) or any(type(n) not in (float,int) or not math.isfinite(n) or abs(n)>10000 for n in (x,y)):raise ValueError("invalid visible drop")
            ids.add(i);yield f"D {i} {typ} {x:.9g} {y:.9g}"
    if place_items and "placeItems" in f:
        available,items=_place_items(f)
        yield "ITEMS %d %d"%(int(available),len(items))
        for item in items:yield "I %d %d %d %d"%item
    if seed_cd:
        rows=_seed_cd(f)
        yield "SEEDCD %d"%len(rows)
        for fields in rows:yield "CD %d %d %d %d"%fields
    if zombie_detail:
        details=_zombie_detail(f)
        yield "ZDETAIL %d"%len(details)
        for item in details:yield "ZD %d %d %d %d %d"%item
    if zombie_state:
        rows=_zombie_state(f)
        yield "ZSTATE %d"%len(rows)
        for item in rows:yield "ZS %d %.9g %d %d %.9g"%item
    if zombie_geometry:
        geometry=_zombie_geometry(f)
        yield "ZGEOM %d"%len(geometry)
        for item in geometry:yield "ZG "+" ".join(map(str,item))
    if plant_reject:
        reject=_plant_reject(f)
        yield "REJECT %d"%len(reject)
        for kind,cells in reject:yield "PR %d %s"%(kind,cells)
    if grid_cooldown:
        mask,cells=_grid_cooldown(f)
        yield "GRIDCD %s %d"%(mask,len(cells))
        for cell in cells:yield "GC %d %d %d %d"%cell
    if entity_health:
        plants,zombies=_entity_health(f)
        yield "ENTITYHP %d %d"%(len(plants),len(zombies))
        for row in plants:yield "PH %d %d"%row
        for row in zombies:yield "ZH %d %d %d"%row
    if plant_geometry:
        rows=_plant_geometry(f)
        yield "PGEOM %d"%len(rows)
        for rec in rows:yield "PG %d %d %d %d"%rec
    if plant_position:
        rows=_plant_position(f)
        yield "PPOS %d"%len(rows)
        for rec in rows:yield "PP %d %d %d %d"%rec
    if grid_centers:
        rows=_grid_centers(f)
        yield "GCENTERS %d"%len(rows)
        for rec in rows:yield "GCEN %d %d %d %d %d"%rec
    if cobs:
        rows=[]
        for v in p:
            if _int(v["type"],0,10000)==47:
                if "cobReady" not in v:raise ValueError("missing native cannon observation")
                k=v["cobReady"]
                rows.append((_int(v["id"],0,2**31-1),-1 if k is None else _truth(k)))
            elif v.get("cobReady") is not None:raise ValueError("cannon observation on non-cannon")
        yield "COBS %d"%len(rows)
        for rec in rows:yield "CB %d %d"%rec
    if cob_state:
        if not cobs or f.get("cobCooldown") is not True:raise ValueError("native visible cannon phase profile unavailable")
        states=[]
        for v in p:
            raw=v.get("cobState")
            if _int(v["type"],0,10000)==47:
                phase=-1 if raw is None else _int(raw,35,38);ready=v["cobReady"]
                if (phase>=0 and type(ready) is not bool) or (ready is True and phase!=37):
                    raise ValueError("hidden/contradictory cannon phase")
                states.append((_int(v["id"],0,2**31-1),phase))
            elif raw is not None:raise ValueError("cannon phase on non-cannon")
        yield "COBSTATE %d"%len(states)
        for rec in states:yield "CSTATE %d %d"%rec
    if cob_countdown:
        if not cob_state or f.get("cobCooldown") is not True:raise ValueError("visible cannon countdown requires state profile")
        countdown=[]
        for v in p:
            raw=v.get("cobStateCountdown")
            if _int(v["type"],0,10000)==47:
                current=-1 if raw is None else _int(raw,0,3000)
                if current>=0 and (v.get("cobState")!=35 or type(v.get("cobReady")) is not bool):
                    raise ValueError("hidden/nonarming cannon countdown")
                countdown.append((_int(v["id"],0,2**31-1),current))
            elif raw is not None:raise ValueError("cannon countdown on non-cannon")
        yield "COBCOUNT %d"%len(countdown)
        for rec in countdown:yield "CCNT %d %d"%rec
    if cob_cooldown:
        if not cobs or f.get("cobCooldown") is not True:raise ValueError("cannon cooldown profile unavailable")
        cd=[]
        for v in p:
            if _int(v["type"],0,10000)==47:
                if "cobCooldown" not in v:raise ValueError("missing cannon cooldown field")
                raw=v["cobCooldown"];ready=v["cobReady"]
                rem=-1 if raw is None else _int(raw,0,7000)
                if rem>=0 and (type(ready) is not bool or (rem==0)!=ready):raise ValueError("invalid cannon cooldown/readiness")
                cd.append((_int(v["id"],0,2**31-1),rem))
            elif v.get("cobCooldown") is not None:raise ValueError("cooldown on non-cannon")
        yield "COBCD %d"%len(cd)
        for rec in cd:yield "CC %d %d"%rec
    if cob_repair or seed_cost:
        if (cob_repair and not cob_cooldown) or f.get("cobCooldown") is not True:raise ValueError("native price projection unavailable")
        rows=[]
        for seed in s:
            if "cost" not in seed:raise ValueError("missing actual seed price")
            price=-1 if seed["cost"] is None else _int(seed["cost"],0,100000)
            if price>=0 and seed["type"]<0:raise ValueError("price on empty seed slot")
            rows.append((_int(seed["slot"],1,10),price))
        yield "COST %d"%len(rows)
        for row in rows:yield "CS %d %d"%row
    if seed_base:
        if f.get("cobCooldown") is not True:raise ValueError("native seed definition projection unavailable")
        rows=[]
        for seed in s:
            value=seed.get("baseRecharge")
            value=-1 if value is None else _int(value,0,100000)
            if value>=0 and seed["type"]<0:raise ValueError("base recharge on empty seed slot")
            rows.append((_int(seed["slot"],1,10),value))
        yield "SEEDBASE %d"%len(rows)
        for row in rows:yield "SB %d %d"%row
    if effect_rows is not None:
        yield "EFFECTS %d"%len(effect_rows)
        for e in effect_rows:yield "EF %d %d %d %d %d %d"%(e["seq"],e["id"],e["type"],e["row"],e["col"],e["tick"])
    if key_codes is not None:
        yield "BOARDKEYS %d"%len(key_codes)
        for key in key_codes:yield "BK %d"%key
    if key_mouse is not None:
        yield "BOARDMOUSE %d"%len(key_mouse)
        for code,row,col in key_mouse:yield "BM %d %d %d"%(code,row,col)
    if card_proofs is not None:
        yield "CARDPROOF %d"%len(card_proofs)
        for rid,identity in card_proofs:yield "CP %d %d"%(rid,identity)
    if round_value is not None:yield "SURVROUND %d"%_int(round_value,-1,2**31-1)
    if private_wave is not None:
        refresh,rows=private_wave
        yield "PRIVATEWAVE %d %d"%(len(rows),refresh)
        for i,row in enumerate(rows):yield "PW %d "%i+" ".join(map(str,row))
    if private_entities is not None:
        plants,zombies=private_entities
        yield "PRIVATEENTITY %d %d"%(len(plants),len(zombies))
        def number(v):
            if type(v) not in (int,float) or not math.isfinite(v) or abs(v)>100000:raise ValueError("private entity float")
            return format(v,'.9g')
        def idnum(v):return _int(v,0,2**31-1)
        for p in plants:
            yield "PE %d %d %d %d %d %d"%(idnum(p["id"]),_int(p["type"],0,95),_int(p["row"],0,5),_int(p["col"],0,8),idnum(p["hp"]),idnum(p["recentlyEaten"]))
        for z in zombies:
            values=(idnum(z["id"]),_int(z["type"],0,99),_int(z["row"],0,5),number(z["x"]),idnum(z["hp"]),idnum(z["maxHp"]),idnum(z["age"]),number(z["speed"]),idnum(z["fromWave"]))
            if ("oneHp" in z)!=("twoHp" in z):raise ValueError("partial private native armor observation")
            if "detail" in z:
                if "oneHp" not in z:raise ValueError("private details require actual armor fields")
                d=z["detail"]
                if type(d) is not dict or set(d)!={"state","countdown","slow","freeze","fixation","y","rate","geometry"}:raise ValueError("malformed private zombie details")
                def timer(name,hi=2**31-1):return -1 if d[name] is None else _int(d[name],0,hi)
                yKnown=int(d["y"] is not None);y=number(d["y"]) if yKnown else "0"
                rate="-1" if d["rate"] is None else number(d["rate"])
                if d["rate"] is not None and not 0<=d["rate"]<=1:raise ValueError("private animation rate")
                geom=d["geometry"];names=("attackAbscissa","attackWidth","bulletAbscissa","hurtWidth","effectiveAttackLeft","effectiveAttackWidth","effectiveHurtLeft","effectiveHurtWidth")
                if geom is not None and (type(geom) is not dict or set(geom)!=set(names)):raise ValueError("malformed private geometry")
                g=[_int(geom[k],0 if i%2 else -4096,4096) for i,k in enumerate(names)] if geom is not None else [0]*8
                yield "PZD "+" ".join(map(str,(*values,idnum(z["oneHp"]),idnum(z["twoHp"]),timer("state",95),timer("countdown"),timer("slow"),timer("freeze"),timer("fixation"),yKnown,y,rate,int(geom is not None),*g)))
            elif "oneHp" in z:yield "PZH %d %d %d %s %d %d %d %s %d %d %d"%(*values,idnum(z["oneHp"]),idnum(z["twoHp"]))
            else:yield "PZ %d %d %d %s %d %d %d %s %d"%values
    if original_plant_details is not None:
        yield "PRIVATEPLANTS %d %d %d"%(f["epoch"],f["tick"],len(original_plant_details))
        for rec in original_plant_details:yield "PPD "+" ".join(map(str,rec))
    if original_zombie_extras is not None:
        yield "PRIVATEZEXTRAS %d %d %d"%(f["epoch"],f["tick"],len(original_zombie_extras))
        for rec in original_zombie_extras:yield "PZX %d %d %d %d %d %d %d %d"%tuple(rec)
    if original_full_grid is not None:
        yield "PRIVATEGRID %d %d %d"%(f["epoch"],f["tick"],len(original_full_grid))
        for rec in original_full_grid:yield "PGCEN %d %d %d %d"%tuple(rec)
    if original_hud_map is not None:yield "HUDMAP "+" ".join(map(str,original_hud_map))
    yield "END"

def _hud_record(line):
    a=line.split()
    if a[0]!="HUD":raise ValueError("invalid HUD")
    def integer(s,lo,hi):
        magnitude=s[1:] if lo<0 and s.startswith("-") else s
        if not magnitude or not magnitude.isascii() or not magnitude.isdecimal() or len(s)>20:raise ValueError("HUD integer")
        return str(_int(int(s),lo,hi))
    if len(a)==9 and a[1]=="rect":
        numbers=[integer(v,l,h) for v,(l,h) in zip(a[2:],((-4096,4096),(-4096,4096),(1,1024),(1,1024),(0,3),(0,2**32-1),(1,3000)))]
        return ("rect",*numbers)
    if len(a)==10 and a[1]=="text":
        numbers=[integer(v,l,h) for v,(l,h) in zip(a[2:9],((-4096,4096),(-4096,4096),(0,3),(0,2**32-1),(0,2**32-1),(0,1),(1,3000)))]
        token=a[9]
        if not 2<=len(token)<=160 or len(token)%2 or any(c not in "0123456789abcdef" for c in token):raise ValueError("invalid HUD text token")
        decoded=bytes.fromhex(token).decode("utf-8","strict")
        if not decoded or any(ord(c)<32 or 127<=ord(c)<=159 for c in decoded):raise ValueError("HUD text controls")
        return ("text",*numbers,token)
    raise ValueError("invalid HUD record")

def _operation(line,last):
    parts=line.split()
    if len(parts)<4 or parts[0]!="OP":raise ValueError("invalid native command")
    rid=_value(parts[1],last+1,2**63-1)
    op=parts[2];args=parts[3:]
    if op=="card" and len(args)==3:
        code=_value(args[0],0,110)
        if 88<=code<=100:raise ValueError("no such seed or slot")
        n=[code,_value(args[1],1,6),_value(args[2],1,9)]
    elif op=="wavecard" and len(args)==5:
        wave=_value(args[0],1,999)
        raw=args[1]
        if not raw.isascii() or len(raw)>6 or not (raw.isdecimal() or raw.startswith("-") and raw[1:].isdecimal()):
            raise ValueError("invalid native wave offset")
        offset=_int(int(raw),-1800,30000)
        if str(offset)!=raw:raise ValueError("noncanonical wave offset")
        code=_value(args[2],0,110)
        if 88<=code<=100:raise ValueError("no such seed or slot")
        n=[wave,offset,code,_value(args[3],1,6),_value(args[4],1,9)]
    elif op in ("roofcob","roofrecover"):
        if len(args)!=6:raise ValueError("invalid roof cannon request")
        n=[_value(args[0],1,2**31-1),_value(args[1],1,5),_value(args[2],1,8),
           _value(args[3],1,5),_value(args[4],50,950),_value(args[5],0,2**31-1)]
    elif op=="cobshovel":
        if len(args)!=3:raise ValueError("invalid safe cannon shovel")
        n=[_value(args[0],1,6),_value(args[1],1,8),_value(args[2],0,2**31-1)]
    elif op in ("rawcob","rawrecover","wavecob"):
        if len(args)!=(6 if op=="wavecob" else 5 if op=="rawrecover" else 4):raise ValueError("invalid cannon request length")
        prefix=[]
        if op=="wavecob":
            raw=args[1]
            if not raw.isascii() or len(raw)>6 or not (raw.isdecimal() or raw.startswith("-") and raw[1:].isdecimal()):raise ValueError("invalid cannon wave offset")
            offset=_int(int(raw),-1800,30000)
            if str(offset)!=raw:raise ValueError("noncanonical offset")
            prefix=[_value(args[0],1,999),offset];args=args[2:]
        n=[*prefix,_value(args[0],1,6),_value(args[1],1,8),_value(args[2],1,6),_value(args[3],50,950)]
        if op=="rawrecover":n.append(_value(args[4],0,2**31-1))
    elif op=="cardany" and 3<=len(args)<=49 and len(args)%2==1:
        code=_value(args[0],0,110)
        if 88<=code<=100:raise ValueError("no such seed or slot")
        cells=[(_value(args[i],1,6),_value(args[i+1],1,9)) for i in range(1,len(args),2)]
        if len(set(cells))!=len(cells):raise ValueError("duplicate card alternative")
        n=[code,*[v for cell in cells for v in cell]]
    elif op=="coffeeid" and len(args)==4:
        n=[_value(args[0],1,6),_value(args[1],1,9),_value(args[2],0,47),_value(args[3],0,2**31-1)]
    elif op=="shovel" and len(args) in (2,3,4):
        n=[_value(args[0],1,6),_value(args[1],1,9)]
        if len(args)>=3:n.append(_value(args[2],0,48 if len(args)==4 else 47))
        if len(args)==4:n.append(_value(args[3],0,2**31-1))
    elif op=="collectcfg" and len(args)==3:
        n=[_value(args[0],0,1),_value(args[1],1,3000),_value(args[2],0,63|(1<<16)|(1<<22))]
        if n[2]&~(63|(1<<16)|(1<<22)):raise ValueError("special drop denied")
    else:raise ValueError("unsupported native command")
    return rid,op,n

def _preview_roster(ask,poll_interval,field=False):
    while True:
        r=ask("deckroster")
        if r.get("ok"):
            if r.get("source")!="native-street-preview":raise RuntimeError("unrecognized roster provenance")
            state=r.get("types")
            if not isinstance(state,str) or len(state)!=33 or set(state)-set("01?"):
                raise ValueError("invalid preview roster")
            result=state,_int(r.get("ticket"),1,2**63-1)
            return (*result,_int(r.get("fieldScene"),2,4)) if field else result
        if r.get("error")!="roster-not-ready":raise RuntimeError("preview roster unavailable: "+str(r))
        s=_ok(ask("snapshot"))
        if s.get("active"):raise RuntimeError("missed seed chooser preview")
        time.sleep(min(.1,max(.01,poll_interval)))

def _deck_intent(line):
    words=line.split()
    if len(words)<2 or words[0]!="DECK":raise ValueError("missing explicit deck intent")
    count=_value(words[1],0,10)
    if count==0:
        if len(words)!=2:raise ValueError("invalid no-deck declaration")
        return (),0
    if len(words)!=count+3:raise ValueError("invalid deck intent count")
    interval=_value(words[2],1,3000)
    seeds=tuple(_value(x,0,87) for x in words[3:])
    if len(set(seeds))!=count or sum(x>=48 for x in seeds)>1:raise ValueError("duplicate deck or imitater")
    return seeds,interval

def _complete_deck(desired,d):
    """Explicit deterministic native chooser completion, never randomized or forced."""
    slots=_int(d.get("slots"),1,10)
    if not desired or len(desired)>slots:raise RuntimeError("partial deck exceeds native slots")
    available=d.get("available")
    selected=d.get("selected")
    if not isinstance(available,list) or not isinstance(selected,list):raise ValueError("invalid native deck metadata")
    available=tuple(_int(x,0,87) for x in available)
    current=tuple(_int(x.get("seed"),0,87) for x in selected)
    if len(set(available))!=len(available) or len(set(current))!=len(current):raise ValueError("duplicate native deck metadata")
    if any(s.get("slot")!=i+1 or not s.get("settled") for i,s in enumerate(selected)):raise RuntimeError("native chooser unsettled")
    if any(k not in available and k not in current for k in desired):raise RuntimeError("requested seed unavailable")
    # Standard available cards only. No added imitator, no hidden roster or RNG.
    candidates=(0,1,8,9,10,16,17,33,13,3,*range(48))
    complete=list(desired)
    for card in candidates:
        if len(complete)==slots:break
        if card in available and card not in complete:complete.append(card)
    if len(complete)!=slots:raise RuntimeError("not enough ordinary available cards to fill deck")
    if any(s.get("locked") and (i>=len(complete) or current[i]!=complete[i]) for i,s in enumerate(selected)):
        raise RuntimeError("locked choice incompatible with completed deck")
    return tuple(complete)

def _retry_refused_deckstart(client,ticket,deck,deadline,timeout,deck_codes,reply,report):
    # DeckControl emits this one result exclusively BEFORE mutation. Never retry a modal,
    # uncertain dispatch, already active game, different ticket/deck, or a paused/dragging UI.
    if reply!={"ok":False,"error":"user-dragging"}:return reply
    stop=min(deadline,time.monotonic()+15)
    report(dict(kind="deckstart-drag-wait",ticket=ticket,nativeRefusal=reply))
    consecutive=0
    while time.monotonic()<stop:
        time.sleep(min(.12,max(0,stop-time.monotonic())))
        left=stop-time.monotonic()
        if left<=0:break
        d=client.ask("deckroster","action",ticket,"deckstate",timeout=min(timeout,left))
        if not d.get("ok") or d.get("modal") or d.get("viewLawn") or d.get("flying") or deck_codes(d)!=tuple(deck):
            raise RuntimeError("chooser state/ticket or selected deck changed during native drag; no replay")
        consecutive=consecutive+1 if d.get("ready") is True else 0
        if consecutive<2:continue
        # This endpoint rechecks every requested card at the same native call as the action.
        left=stop-time.monotonic()
        if left<=0:break
        reply=client.ask("deckroster","action",ticket,"deckstart",len(deck),*deck,timeout=min(timeout,left))
        report(dict(kind="deckstart-drag-retry",ticket=ticket,native=reply))
        if reply!={"ok":False,"error":"user-dragging"}:return reply
        consecutive=0
    raise TimeoutError("native chooser remains occupied; no forced click or release")

def _author_performance_request(profile,mask,explicit):
    if type(mask) is not int or not 0<=mask<=31 or type(explicit) is not bool:raise ValueError("invalid declared optimization request")
    requested=mask&24
    if not requested:return 0
    if (not explicit or type(profile) is not dict or profile.get("profile")!="private-avz-scoped-mods-v1" or
        profile.get("isolatedOnly") is not True or profile.get("performanceContract")!="author-scoped-performance-v1" or
        type(profile.get("supportedPerformanceMask")) is not int or not 0<=profile["supportedPerformanceMask"]<=24 or
        profile["supportedPerformanceMask"]&~24 or (profile["supportedPerformanceMask"]&requested)!=requested):
        raise RuntimeError("native original optimization intent incomplete; refuse before chooser, no strategy run")
    return requested

def _native_deck(client,deadline,ticket,deck,interval,warning_wait=0,allow_fill=False,report=lambda x:None):
    # Reuse the AvZ1 host's already-tested ordering/locked/availability checks
    # through a ticket-bound transport, not an unbound second copy of policy.
    name="_next_avz1_deck_policy"
    if name not in sys.modules:
        spec=importlib.util.spec_from_file_location(name,pathlib.Path(__file__).resolve().parents[1]/"host.py")
        policy=importlib.util.module_from_spec(spec);sys.modules[name]=policy;spec.loader.exec_module(policy)
    policy=sys.modules[name]
    class Bound:
        last_mutation=None
        last_ready=None
        def ask(self,*parts,timeout=60):
            if not parts or parts[0] not in ("deckstate","deckpick","deckremove","deckstart"):
                raise ValueError("not a bound deck operation")
            if parts[0]!="deckstate" and self.last_mutation is not None:
                delay=max(0,self.last_mutation+interval/100-time.monotonic())
                if time.monotonic()+delay>=deadline:raise TimeoutError("native chooser interval")
                if delay:time.sleep(delay)
            remaining=deadline-time.monotonic()
            if remaining<=0:raise TimeoutError("native chooser deadline")
            wire=(*parts,len(deck),*deck) if parts==("deckstart",) else parts
            r=client.ask("deckroster","action",ticket,*wire,timeout=min(timeout,remaining))
            if parts[0]=="deckpick" and r.get("acknowledgedNotice")=="NOT_RECOMMENDED_FOR_LEVEL":
                report(dict(kind="native-card-notice",ticket=ticket,seed=parts[1],native=r))
            if parts[0]!="deckstate":self.last_mutation=time.monotonic()
            if parts[0]=="deckstate" and r.get("ok") and r.get("ready"):
                self.last_ready=policy._deck_codes(r)
            # Optional human decision handoff. Do not click or alter warnings;
            # retry a refused pick only after the same ticket proves the
            # identical settled prefix. No retry of uncertain mutations.
            if warning_wait and parts[0]=="deckpick" and r=={"ok":False,"error":"deck-modal"}:
                previous=self.last_ready
                if previous is None:raise RuntimeError("chooser warning without a verified prior deck")
                stop=min(deadline,time.monotonic()+warning_wait)
                print("Native chooser warning: review via game UI; waiting without overriding.",file=sys.stderr,flush=True)
                while time.monotonic()<stop:
                    d=client.ask("deckroster","action",ticket,"deckstate",timeout=min(5,max(.001,stop-time.monotonic())))
                    if d.get("ok") and d.get("ready") and not d.get("modal"):
                        if policy._deck_codes(d)!=previous:raise RuntimeError("deck changed during warning; no retry")
                        time.sleep(min(interval/100,max(0,stop-time.monotonic())))
                        if time.monotonic()>=stop:raise TimeoutError("native chooser warning deadline")
                        r=client.ask("deckroster","action",ticket,*wire,timeout=min(5,max(.001,stop-time.monotonic())))
                        self.last_mutation=time.monotonic()
                        return r
                    if not d.get("ok"):raise RuntimeError(f"native chooser state refused during warning (ticket {ticket}): {d}")
                    time.sleep(.05)
                raise TimeoutError("native chooser warning unresolved; no automatic confirmation")
            return r
    bound=Bound()
    d=policy._wait_deck(bound,deadline)
    if allow_fill:
        requested=deck
        deck=_complete_deck(deck,d)
        report(dict(kind="deck-fill",requested=list(requested),final=list(deck),added=list(deck[len(requested):]),ticket=ticket))
    final=policy._prepare_deck(bound,deadline,deck,d)
    if policy._deck_codes(final)!=deck:raise RuntimeError("native deck changed before starting")
    result=bound.ask("deckstart")
    result=_retry_refused_deckstart(client,ticket,deck,deadline,60,policy._deck_codes,result,report)
    if warning_wait and result=={"ok":False,"error":"deck-modal"}:
        # A modal at Play may already have triggered native asynchronous start.
        # Never replay Play. Observe a human-completed start and confirm the
        # original ticket; the first active frame then independently verifies
        # every selected native seed slot before the script can act.
        stop=min(deadline,time.monotonic()+warning_wait)
        print("Native Play warning: review via game UI; waiting without replaying Play.",file=sys.stderr,flush=True)
        while time.monotonic()<stop:
            snap=_ok(client.ask("snapshot",timeout=min(5,max(.001,stop-time.monotonic()))))
            if snap.get("active"):
                proof=_ok(client.ask("deckroster","verify",ticket,timeout=min(5,max(.001,stop-time.monotonic()))))
                if proof.get("result")!="bound" or proof.get("ticket")!=ticket:
                    raise RuntimeError("native chooser ticket not bound after warning")
                proof={"ok":True,"result":"deck-started","warningResolvedByUI":True}
                return dict(proof,completedDeck=list(deck)) if allow_fill else proof
            time.sleep(.05)
        raise TimeoutError("native Play warning unresolved or declined; no replay")
    result=_ok(result)
    if result.get("result")!="deck-started":raise RuntimeError(result)
    return dict(result,completedDeck=list(deck)) if allow_fill else result

def _fight_state(ask):
    r=_ok(ask("roundstate"))
    _int(r.get("epoch"),0,2**63-1);_int(r.get("tick"),0,2**31-1)
    board=r.get("boardSession")
    if board is not None:_int(board,1,2**63-1)
    if type(r.get("survival")) is not bool or type(r.get("active")) is not bool or type(r.get("mode")) is not str:
        raise ValueError("invalid native fight state")
    if r["survival"]:_int(r.get("round"),0,2**31-1)
    if r.get("fightEnd","missing") not in (None,"survival-transition","lost","completed","board-departed"):
        raise ValueError("game does not support verified fight lifecycle")
    return r

def _private_startup_sun(ask,expected):
    now=_fight_state(ask)
    fields=("boardSession","epoch","tick","round","mode")
    if now.get("phase")!="chooser" or not now["survival"] or now["active"] or now["boardSession"] is None or any(now[key]!=expected[key] for key in fields):
        raise RuntimeError("private startup sun chooser changed")
    native=_ok(ask("avz-debug-startup-sun",now["boardSession"],now["epoch"],now["tick"]))
    if native.get("profile")!="private-avz-startup-sun-v1" or any(native.get(key)!=now[key] for key in fields[:-1]):
        raise RuntimeError("private startup sun native proof mismatch")
    return _int(native.get("sun"),0,2**31-1)

def _private_terminal_observation(ask,initial,terminal,reason):
    if reason not in ("lost","survival-transition") or terminal["boardSession"] is None or terminal["boardSession"]!=initial["boardSession"] or terminal["active"]:
        raise RuntimeError("private terminal observation requires actual same-board survival departure")
    proof=_ok(ask("avz-debug-terminal",terminal["boardSession"],terminal["epoch"],terminal["tick"]))
    if proof.get("profile")!="private-avz-terminal-v1" or proof.get("reason")!=reason or any(proof.get(k)!=terminal[k] for k in ("boardSession","epoch","mode")):
        raise RuntimeError("private terminal identity mismatch")
    _int(proof.get("tick"),initial["tick"],terminal["tick"]);_int(proof.get("round"),initial["round"],terminal["round"])
    _int(proof.get("wave"),0,20);_int(proof.get("sun"),0,2**31-1);_int(proof.get("flagsCompleted"),0,2**31-1)
    if proof.get("scene") not in (("ZombiesWon",) if reason=="lost" else ("Playing","LevelIntro")):
        raise RuntimeError("private terminal native scene mismatch")
    return proof

def _departure(initial,now):
    if now["boardSession"]!=initial["boardSession"]:
        return "board-departed"
    if now["mode"]!=initial["mode"] or now["survival"]!=initial["survival"]:
        raise RuntimeError("ambiguous native fight identity")
    if now["survival"] and now["round"]!=initial["round"]:
        if now["round"]==initial["round"]+1 and not now["active"]:
            return "survival-transition"
        raise RuntimeError("ambiguous native round identity")
    if not now["active"] and now["fightEnd"] in ("survival-transition","lost","completed"):
        return now["fightEnd"]
    return None

def _start_native_menu(ask,mode,deadline,report):
    """Explicit mode chosen by caller, true ordinary UI navigation once per step."""
    sent=set()
    while time.monotonic()<deadline:
        d=_ok(ask("menu","state"))
        if d.get("modal"):
            # No native modal is confirmed by the host. Continue only after
            # the player independently makes a decision.
            time.sleep(.05);continue
        scene=d.get("scene")
        if d.get("board") and scene in ("LevelIntro","Playing"):
            if d.get("mode")!=mode:raise RuntimeError("native menu produced different mode")
            report(dict(kind="menu-started",native=d));return
        step=None
        if d.get("main"):
            step=("adventure",) if mode==0 else ("survival-open",)
        elif mode and d.get("survivalEntry"):
            step=("survival-page",)
        elif mode and d.get("survivalPage"):
            step=("survival-mode",mode)
        if step:
            if step in sent:raise RuntimeError("native menu did not advance; no click replay")
            r=_ok(ask("menu",*step));sent.add(step)
            report(dict(kind="menu-step",step=step,native=r))
        time.sleep(.1)
    raise TimeoutError("native start pending player/UI decision")

def _return_native_menu(ask,deadline,wait,report):
    first=_ok(ask("menu","leave-options"))
    if first.get("result")!="options-opened":raise RuntimeError("native options not opened")
    second=_ok(ask("menu","leave-request"))
    if second.get("result")!="human-confirmation-required":raise RuntimeError("no native leave confirmation")
    report(dict(kind="menu-return-request",native=second))
    print("Native Leave Game confirmation is open. Review the game UI; nothing has been confirmed for you.",file=sys.stderr,flush=True)
    if not wait:return "human-confirmation-required"
    until=min(deadline,time.monotonic()+wait)
    while time.monotonic()<until:
        d=_ok(ask("menu","state"))
        if d.get("main") and not d.get("board") and not d.get("modal"):
            report(dict(kind="menu-returned",native=d));return "main-menu"
        if not d.get("leavePrompt") and d.get("board") and not d.get("modal"):
            return "cancelled-by-player"
        time.sleep(.05)
    return "human-confirmation-pending"

def _strict_ash_selection(ask,epoch,tick,typ,target,*,certified_slots=None):
    # Read only. Native List ordinal is not a 1051 slot. If 2+ state-2 plants
    # match we cannot establish DataArray order and must not mutate any timer.
    if typ not in (14,15) or tick!=target-10:raise ValueError("strict ash selection outside the authorized target frame")
    _held_remove_state(ask,epoch,tick)
    q=_ok(ask("avz-debug-ash-timing","inspect",epoch,tick,typ))
    if (set(q)!={"ok","profile","epoch","tick","type","owners"} or q["profile"]!="private-original-ash-inspect-v2"
        or type(q["epoch"]) is not int or type(q["tick"]) is not int or type(q["type"]) is not int
        or (q["epoch"],q["tick"],q["type"])!=(epoch,tick,typ) or type(q["owners"]) is not list or len(q["owners"])>64):
        raise ValueError("stale or incomplete strict ash selection")
    matches=[];ids=set();previous=-1
    for p in q["owners"]:
        if type(p) is not dict or set(p) not in ({"ordinal","id","row","col","eligible","state2"},{"ordinal","id","row","col","eligible","state2","countdown"}) or type(p["state2"]) is not bool or type(p["eligible"]) is not bool:
            raise ValueError("malformed strict ash owner row")
        idx=_int(p["ordinal"],0,16383);pid=_int(p["id"],0,2**31-1)
        if idx<=previous or pid in ids:raise ValueError("duplicate/reordered strict ash owner")
        ids.add(pid);previous=idx
        r=_int(p["row"],1,6);c=_int(p["col"],1,9)
        if p["state2"]:matches.append((pid,r,c,p["eligible"]))
    if certified_slots is not None:
        # Trusted host side proof only, never a worker-supplied map. All
        # active identities/epoch must already be checked versus native
        # full living set by the allocating ledger. Check typed projection
        # here once again, so an incomplete or wrong-tick proof cannot sort.
        proof=certified_slots
        if (type(proof) is not dict or set(proof)!={"epoch","tick","entries","complete"}
            or type(proof["epoch"]) is not int or type(proof["tick"]) is not int
            or (proof["epoch"],proof["tick"])!=(epoch,tick) or proof["complete"] is not True
            or type(proof["entries"]) is not list or len(proof["entries"])>1024):
            raise ValueError("strict ash: stale or incomplete certified slots")
        slot_ids={};typed={};slots=set()
        for entry in proof["entries"]:
            if type(entry) not in (list,tuple) or len(entry)!=5:raise ValueError("malformed certified slot")
            pid,slot,kind,r,c=entry
            _int(pid,0,2**31-1);_int(slot,0,1023);_int(kind,0,95);_int(r,1,6);_int(c,1,9)
            if pid in slot_ids or slot in slots:raise ValueError("duplicate/reused certified slot")
            slot_ids[pid]=slot;slots.add(slot)
            if kind==typ:typed[pid]=(r,c)
        if typed!={p["id"]:(p["row"],p["col"]) for p in q["owners"]}:
            raise ValueError("strict ash: native typed set differs from certified slots")
        if matches:matches=[min(matches,key=lambda owner:slot_ids[owner[0]])]
    elif len(matches)>1:
        raise RuntimeError("strict ash: multiple state-2 candidates, original DataArray slot order unavailable")
    _held_remove_state(ask,epoch,tick)
    return q,matches

def _strict_ash_owner(ask,epoch,tick,typ,row,col,identity,target,*,certified_slots=None):
    q,matches=_strict_ash_selection(ask,epoch,tick,typ,target,certified_slots=certified_slots)
    if matches!=[(identity,row,col,True)]:raise RuntimeError("strict ash: no unique eligible state-2 match for the registered ordinary owner")
    return q

def _delayed_ash_resolution(ask,epoch,tick,typ,row,col,source,target,*,certified_slots,ash_requests):
    if certified_slots is None:raise ValueError("delayed ash requires certified original slot order")
    q,matches=_strict_ash_selection(ask,epoch,tick,typ,target,certified_slots=certified_slots)
    expected=matches[0] if matches else (-1,-1,-1,False)
    ident,r,c,eligible=expected
    countdown=_int(next(p for p in q["owners"] if p["id"]==ident).get("countdown"),0,10000) if matches else -1
    def check(native):
        if (native.get("epoch"),native.get("tick"),native.get("type"),native.get("row"),native.get("col"),native.get("id"),native.get("target"),
            native.get("selectedId"),native.get("selectedRow"),native.get("selectedCol"),native.get("before")) != (epoch,tick,typ,row,col,source,target,ident,r,c,countdown):
            raise RuntimeError("delayed ash native selection disagrees with certified slots")
    native=_ok(ask("avz-debug-ash-timing","inspect-delayed",epoch,tick,typ,row,col,source,target))
    check(native);status=native.get("status");pt=_int(native.get("proofTick"),-1,tick)
    expect="no-candidate" if not matches else "outside-tolerance" if not 7<=countdown<=13 else "eligible"
    if status!=expect or native.get("after")!=countdown:raise RuntimeError("delayed ash invalid native inspection")
    if expect=="eligible":
        if not eligible or pt<0:raise RuntimeError("delayed ash selected object lacks its own ordinary receipt")
        proofs=[(rid,v) for rid,v in ash_requests.items() if tuple(v[1:])==(pt,typ,r,c)]
        good=[]
        for rid,v in proofs:
            ack=_ok(ask("ack",v[0]))
            if ack.get("result")=="planted" and ack.get("observedTick")==pt:good.append(rid)
        if len(good)!=1:raise RuntimeError("delayed ash selected object independently planted ACK not unique")
    _held_remove_state(ask,epoch,tick)
    result=_ok(ask("avz-debug-ash-timing","apply-delayed",epoch,tick,typ,row,col,source,target,ident,pt,countdown))
    check(result)
    after=_int(result.get("after"),-1,10000)
    if result.get("proofTick")!=pt or result.get("status")!=("corrected" if expect=="eligible" else expect) or after!=(10 if expect=="eligible" else countdown):
        raise RuntimeError("delayed ash native result is not the expected bounded correction")
    _held_remove_state(ask,epoch,tick)
    return result.get("status"),ident,countdown,after,result


def _strict_ash_clock(ask,epoch,tick,line,*,certified_slots=None):
    fields=line.split()
    if len(fields)!=8 or fields[0]!="ASH_OBSERVE_CLOCK":raise ValueError("invalid ash clock query")
    e=_value(fields[1],0,2**63-1);at=_value(fields[2],0,2**31-1);typ=_value(fields[3],14,15)
    row=_value(fields[4],1,6);col=_value(fields[5],1,9);pid=_value(fields[6],0,2**31-1);target=_value(fields[7],1,2**31-1)
    if (e,at)!=(epoch,tick):raise ValueError("read-only ash clock stale")
    q=_strict_ash_owner(ask,e,at,typ,row,col,pid,target,certified_slots=certified_slots)
    owner=next(p for p in q["owners"] if p["id"]==pid)
    remaining=_int(owner.get("countdown"),0,10000)
    return f"ASH_CLOCK_RESULT {e} {at} {typ} {row} {col} {pid} {target} {remaining}"


def _strict_legality_rows(ask, frame, prefix, pending, *, observed=None):
    """No synthesized success: each prefix op needs its terminal native result at this tick."""
    epoch,tick=frame["epoch"],frame["tick"]
    if not prefix or len(prefix)>16:raise ValueError("strict fresh requires a bounded mutation prefix")
    _held_remove_state(ask,epoch,tick)
    for rid,op,args in prefix:
        if op not in ("card","shovel","cardany","coffeeid") or rid not in pending:raise ValueError("strict fresh unproved mutation")
        gid,pending_op=pending[rid]
        if op!=pending_op:raise ValueError("strict fresh pending kind mismatch")
        ack=_ok(ask("ack",gid));status=ack.get("result")
        if (ack.get("id")!=gid or ack.get("observedTick")!=tick or type(status) is not str or not 1<=len(status)<=64 or
            status in ("queued","pending","none") or not all(c.isascii() and (c.isalnum() or c in ":-") for c in status)):
            raise RuntimeError("strict fresh needs terminal same-tick ordinary ACK")
    reply=_ok(ask("avz-debug-fresh-legality",epoch,tick))
    if reply.get("kind")!="full" or reply.get("epoch")!=epoch or reply.get("tick")!=tick:
        raise RuntimeError("strict fresh requires newly captured full frame at same tick")
    fresh=Frames(private_fogless=True).apply(reply)
    if fresh is None or fresh["scene"]!=frame["scene"] or fresh["rows"]!=frame["rows"] or fresh["wave"]!=frame["wave"]:
        raise RuntimeError("strict fresh board mismatch")
    if fresh.get("plantReject",{}).get("available") is not True:raise RuntimeError("strict fresh plant reject unavailable")
    prior={s["slot"]:s["type"] for s in frame["seeds"]}
    seen={s["slot"]:s["type"] for s in fresh["seeds"]}
    if prior!=seen or len(seen)!=len(fresh["seeds"]):raise RuntimeError("same-tick deck changed")
    rows=_plant_reject(fresh)
    selected={s["type"]-48 if s["type"]>=48 else s["type"] for s in fresh["seeds"] if s["type"]>=0}
    if {kind for kind,_ in rows}!=selected:raise RuntimeError("missing selected-card native placement row")
    _held_remove_state(ask,epoch,tick)
    sun=fresh.get("sun")
    if type(sun) is not int or not 0<=sun<=2147483647:raise RuntimeError("strict fresh native sun unavailable")
    out=[f"FRESH_LEGALITY_RESULT {epoch} {tick} {prefix[-1][0]} {len(seen)} {len(rows)} {sun}"]
    for seed in fresh["seeds"]:
        t=seed["type"]
        if t<0 or any(k not in seed or seed[k] is None for k in ("cooldown","active","initialCd","elapsedCd")):raise RuntimeError("complete native author cooldown fields unavailable")
        remaining=_int(seed["cooldown"],0,2**31-1)
        active=_truth(seed["active"]);initial=_int(seed["initialCd"],0,2**31-2);elapsed=_int(seed["elapsedCd"],0,initial)
        out.append(f"FS {seed['slot']-1} {t+1 if t>=48 else t} {_truth(seed['ready'])} {remaining} {active} {initial} {elapsed}")
    if observed is not None:observed.update(fresh)
    return out+[f"FR {k} {s}" for k,s in rows]


def _strict_plant_rows(ask, fresh, serial):
    """Read the live held native list, not the retained delta snapshot or a guessed raw PC index."""
    epoch,tick=fresh["epoch"],fresh["tick"]
    _held_remove_state(ask,epoch,tick)
    raw=_ok(ask("avz-debug-entities",epoch,tick))
    if (raw.get("profile")!="private-avz-entities-v1" or type(raw.get("epoch")) is not int or
        type(raw.get("tick")) is not int or raw["epoch"]!=epoch or raw["tick"]!=tick):
        raise RuntimeError("stale strict plant entities")
    entries=raw.get("plants")
    if type(entries) is not list or len(entries)>16384 or any(type(x) is not dict for x in entries):
        raise ValueError("strict fresh invalid entity list")
    raw2=_ok(ask("avz-debug-plantdetails",epoch,tick))
    details=_original_full_plants(raw2,fresh,entries)
    if [x["id"] for x in entries]!=[x["id"] for x in raw2["plants"]]:
        raise RuntimeError("strict plant order diverged inside held read")
    _held_remove_state(ask,epoch,tick)
    rows=[f"FRESH_PLANTS_RESULT {epoch} {tick} {serial} {len(entries)}"]
    for ent,detail in zip(entries,details,strict=True):
        ident,asleep,hasMax,maxHp,*rest=detail
        row=(ident,ent["type"],ent["row"],ent["col"],ent["hp"],asleep,maxHp if hasMax else -1,*rest)
        if len(row)!=17:raise RuntimeError("strict plant detail width changed")
        rows.append("FP "+" ".join(map(str,row)))
    return rows

class _StrictHeldRead:
    """Scoped to one frame. Cache only the matching serial's terminal observation, never a mutation."""
    def __init__(self):
        self.serial=None
        self.frame=None
        self.legality=None
        self.served=set()
    def request(self,line,ask,f,last,batch,pending,flush):
        parts=line.split()
        if (len(parts)!=4 or parts[0] not in ("FRESH_LEGALITY","FRESH_PLANTS") or
            _value(parts[1],0,2**63-1)!=f["epoch"] or _value(parts[2],0,2**31-1)!=f["tick"] or
            _value(parts[3],1,2**63-1)!=last):
            raise ValueError("strict fresh read not authorized or stale")
        if batch:
            if batch[-1][0]!=last or (self.serial is not None and last<=self.serial):
                raise ValueError("strict read invalid mutation sequence")
            new=list(batch)
            flush()
            if batch:raise ValueError("strict read mutation prefix not flushed")
            fresh={}
            self.legality=_strict_legality_rows(ask,f,new,pending,observed=fresh)
            self.frame=fresh
            self.serial=last
            self.served.clear()
        if (self.serial!=last or self.frame is None or self.frame["epoch"]!=f["epoch"] or self.frame["tick"]!=f["tick"]
            or parts[0] in self.served):raise ValueError("unproved or repeated strict held read")
        self.served.add(parts[0])
        if parts[0]=="FRESH_PLANTS":return _strict_plant_rows(ask,self.frame,last)
        _held_remove_state(ask,f["epoch"],f["tick"])
        return self.legality

def _held_card_result(ask,epoch,tick,argv,*,want_view=False):
    """Never retry ambiguous clicks. Only a terminal same-native-tick ACK counts.
    The additional held-tick checks guard game pause/departure/timeout.
    """
    def held():
        state=_ok(ask("sync","status"))
        if state.get("held") is not True or state.get("epoch")!=epoch or state.get("tick")!=tick:
            raise RuntimeError("confirmed card native held tick lost")
    held()
    r=_ok(ask("sync","cardview" if want_view else "nowop",epoch,tick,"card",*argv))
    gid=_int(r.get("id"),1,2**63-1)
    if r.get("epoch")!=epoch or r.get("scheduledTick")!=tick or r.get("result")!="queued":
        raise RuntimeError("confirmed card dispatch is not bound to native tick")
    ack=_ok(ask("ack",gid))
    value=ack.get("result")
    if (ack.get("id")!=gid or ack.get("observedTick")!=tick or type(value) is not str or
            not 1<=len(value)<=64 or value in ("queued","pending") or
            not all(c.isascii() and (c.isalnum() or c in ":-") for c in value)):
        raise RuntimeError("confirmed card native terminal acknowledgement missing or invalid")
    held()
    if want_view:
        if "plantView" not in r:raise RuntimeError("native card view missing")
        p=r["plantView"]
        if p is None:return gid,value,None
        if value!="planted" or type(p) is not dict or set(p)!={"id","type","row","col","hp","asleep"}:
            raise ValueError("unexpected native card view")
        if type(p["asleep"]) is not bool or (_int(p["row"],1,6),_int(p["col"],1,9))!=tuple(argv[1:]):
            raise ValueError("native card view target mismatch")
        return gid,value,(_int(p["id"],0,2**31-1),_int(p["type"],0,48),p["row"],p["col"],_int(p["hp"],1,2**31-1),int(p["asleep"]))
    return gid,value

def _held_remove_state(ask,epoch,tick):
    state=_ok(ask("sync","status"))
    if state.get("held") is not True or state.get("epoch")!=epoch or state.get("tick")!=tick:
        raise RuntimeError("held removal native tick lost")

def _held_remove_op(ask,epoch,tick,op,args):
    if op not in ("card","shovel","cardany","coffeeid"):raise ValueError("unsupported held-removal prefix")
    _held_remove_state(ask,epoch,tick)
    r=_ok(ask("sync","nowop",epoch,tick,op,*args))
    gid=_int(r.get("id"),1,2**63-1)
    if r.get("epoch")!=epoch or r.get("scheduledTick")!=tick or r.get("result")!="queued":
        raise RuntimeError("held removal native dispatch tick mismatch")
    a=_ok(ask("ack",gid));v=a.get("result")
    if (a.get("id")!=gid or a.get("observedTick")!=tick or type(v) is not str or not 1<=len(v)<=64 or
        v in ("pending","queued","none") or not all(c.isascii() and (c.isalnum() or c in ":-") for c in v)):
        raise RuntimeError("held removal terminal native acknowledgement missing or invalid")
    _held_remove_state(ask,epoch,tick)
    return gid,v

def _held_remove_target(ask,epoch,tick,row,col,priorities):
    _held_remove_state(ask,epoch,tick)
    r=ask("avz-debug-removal",epoch,tick,row,col,len(priorities),*priorities)
    _held_remove_state(ask,epoch,tick)
    if not r.get("ok"):
        error=r.get("error")
        allowed={"held-removal-hidden":"hidden","held-removal-ambiguous":"ambiguous","held-removal-inactive":"inactive",
                 "held-removal-stale":"stale","held-removal-capacity":"capacity"}
        if error not in allowed:raise RuntimeError("held removal native query refused: "+str(error)[:120])
        return allowed[error],-1,-1
    if r.get("profile")!="private-held-removal-visible-v1" or (r.get("epoch"),r.get("tick"),r.get("row"),r.get("col"))!=(epoch,tick,row,col):
        raise RuntimeError("held removal native query mismatched")
    status=r.get("status")
    if status=="empty":
        if (r.get("type"),r.get("id"))!=(-1,-1):raise RuntimeError("invalid empty removal response")
        return status,-1,-1
    if status!="target":raise RuntimeError("invalid held removal query status")
    typ=_int(r.get("type"),0,48);identity=_int(r.get("id"),0,2**31-1)
    if typ not in priorities and not (-1 in priorities and typ not in (16,30,33,35)):
        raise RuntimeError("native held removal target outside requested priority")
    return "target",typ,identity

def _avz2_roster_plan(line,before):
    # From independent AvZ2 261220 implementation, not AvZ1's unconditional
    # bungees or older wave-relative out-of-bounds flag writes.
    fields=line.split()
    if fields[:2]!=["V2EXACT","1"]:raise ValueError("unsupported AvZ2 roster version")
    pos=2
    legal={0,2,3,4,5,6,7,8,11,12,14,15,16,17,18,20,21,22,23,32}
    def number(lo,hi):
        nonlocal pos
        if pos>=len(fields):raise ValueError("truncated AvZ2 roster")
        v=_value(fields[pos],lo,hi);pos+=1;return v
    def types(lo):
        ts=[number(0,32) for _ in range(number(lo,50))]
        if any(t not in legal for t in ts):raise ValueError("unsupported AvZ2 roster type")
        return ts
    base=types(0);changes={}
    for _ in range(number(0,20)):
        w=number(1,20)
        if w in changes:raise ValueError("duplicate wire override")
        changes[w]=types(1)
    if pos!=len(fields) or (not base and not changes) or (base and 0 not in base):
        raise ValueError("invalid AvZ2 roster declaration")
    if base:
        cycle=[t for t in base if t!=20]
        rows=[[cycle[(w*50+j)%len(cycle)] for j in range(50)] for w in range(20)]
        for w in (10,20):
            rows[w-1][0]=1
            if 20 in base:rows[w-1][1:5]=[20]*4
        allowed="".join("1" if t in base else "0" for t in range(33))
    else:
        if before is None:raise ValueError("wave-only declaration requires native chooser roster")
        rows=[row[:] for row in before["rows"]];allowed=before["allowed"]
    for w,ts in changes.items():
        flag=w in (10,20)
        rows[w-1]=([1] if flag else [])+[ts[j%len(ts)] for j in range(50-int(flag))]
    import hashlib
    digest=hashlib.sha256(bytes(t+1 for row in rows for t in row)).hexdigest()
    return dict(raw={0:base,**changes},base=base,changes=changes,rows=rows,sha256=digest,
                allowed=allowed,preserve=False,rule=2)

def _legacy_roster_plan(line,before=None):
    if line.startswith("V2EXACT "):return _avz2_roster_plan(line,before)
    # Worker wire carries raw source lists, not a host supplied guessed roster.
    fields=line.split()
    if fields==["LEGACYEXACT","0"]:return None
    if len(fields)<5 or fields[:2]!=["LEGACYEXACT","1"]:raise ValueError("missing explicit legacy roster declaration")
    pos=2
    def number(lo,hi):
        nonlocal pos
        if pos>=len(fields):raise ValueError("truncated legacy roster declaration")
        value=_value(fields[pos],lo,hi);pos+=1;return value
    preserve=bool(number(0,1))
    raw={}
    excluded={1,9,13,19,20,24}
    legal={0,2,3,4,5,6,7,8,11,12,14,15,16,17,18,21,22,23,32}
    def types(w):
        values=[number(0,32) for _ in range(number(1,50))]
        raw[w]=values
        filtered=[t for t in values if t not in excluded]
        if not filtered or any(t not in legal for t in filtered):raise ValueError("unsupported historical roster type")
        return filtered
    base=types(0);changes={}
    for _ in range(number(0,20)):
        w=number(1,20)
        if w in changes:raise ValueError("duplicate legacy wave override")
        changes[w]=types(w)
    if pos!=len(fields):raise ValueError("extra legacy roster declaration fields")
    rows=[[changes[w][j%len(changes[w])] if w in changes else base[((w-1)*50+j)%len(base)] for j in range(50)] for w in range(1,21)]
    rows[9][0]=rows[19][0]=1
    for flag in (10,20):
        if preserve or flag not in changes:rows[flag-1][1:5]=[20]*4
    allowed=set(base).union(*(set(v) for v in changes.values()))
    if preserve or 10 not in changes or 20 not in changes:allowed.add(20)
    import hashlib
    digest=hashlib.sha256(bytes(v+1 for row in rows for v in row)).hexdigest()
    return dict(raw=raw,base=base,changes=changes,rows=rows,sha256=digest,
        allowed="".join("1" if t in allowed else "0" for t in range(33)),preserve=preserve)

def _legacy_roster_current(ask,start,reply=None):
    native=_ok(ask("avz-legacy-exact-roster-current") if reply is None else reply)
    if native.get("profile")!="legacy-avz-exact-roster-v1" or any(native.get(k)!=start[k] for k in ("epoch","tick","round")) or native.get("poisoned") is not False:
        raise RuntimeError("invalid native legacy roster state")
    rows=native.get("rows");allowed=native.get("allowed")
    if type(rows) is not list or len(rows)!=20 or any(type(r) is not list or len(r)!=50 or any(type(t) is not int or not -1<=t<=32 for t in r) for r in rows) or type(allowed) is not str or len(allowed)!=33 or set(allowed)-set("01"):
        raise RuntimeError("malformed native roster")
    import hashlib
    if native.get("sha256")!=hashlib.sha256(bytes(v+1 for row in rows for v in row)).hexdigest():
        raise RuntimeError("native roster hash mismatch")
    return native

def _await_legacy_roster_chooser(ask,deadline,poll_interval):
    # Deck preview may appear before the native chooser animation has settled.
    # Retry only the documented read-only readiness refusal, never a write.
    end=min(deadline,time.monotonic()+30)
    initial=_fight_state(ask)
    identity=("boardSession","epoch","round")
    def check(now):
        if not now["survival"] or now.get("phase")!="chooser" or now["active"] or now["boardSession"] is None or any(now[k]!=initial[k] for k in identity):
            raise RuntimeError("legacy roster startup chooser changed or not available")
    while time.monotonic()<end:
        now=_fight_state(ask);check(now)
        reply=ask("avz-legacy-exact-roster-current")
        if reply=={"ok":False,"error":"private-roster-chooser-not-ready"}:
            time.sleep(min(.1,max(.01,poll_interval),max(0,end-time.monotonic())))
            continue
        native=_legacy_roster_current(ask,now,reply)
        after=_fight_state(ask);check(after)
        if after["tick"]!=now["tick"]:raise RuntimeError("settled legacy native chooser tick changed")
        if native.get("configured") is not False:raise RuntimeError("legacy roster already configured")
        return now,native
    raise TimeoutError("legacy roster native chooser did not settle within 30 seconds")

def _configure_legacy_roster(ask,line,start,before,report,*,bound_ticket=None,budget=1):
    intent=_legacy_roster_plan(line,before)
    now=_fight_state(ask)
    if now.get("phase")!="chooser" or now.get("active") or any(now[k]!=start[k] for k in ("boardSession","epoch","tick","round")):
        raise RuntimeError("legacy roster chooser changed during worker registration")
    if _legacy_roster_current(ask,start)!=before:raise RuntimeError("native natural roster changed during worker registration")
    if intent is None:
        report(dict(kind="legacy-exact-roster",declared=False,nativeRosterUnchanged=True,sha256=before["sha256"],rows=before["rows"]))
        return None
    base,changes,preserve=intent["base"],intent["changes"],intent["preserve"]
    args=[intent.get("rule",int(preserve)),len(base),*base,len(changes),*[v for w,ts in sorted(changes.items()) for v in (w,len(ts),*ts)]]
    cmd=("avz-legacy-exact-roster-config",) if bound_ticket is None else ("avz-legacy-exact-roster-config-bound",start["boardSession"],bound_ticket,budget)
    native=_ok(ask(*cmd,start["epoch"],start["tick"],start["round"],*args))
    if native.get("profile")!="legacy-avz-exact-roster-v1" or any(native.get(k)!=start[k] for k in ("epoch","tick","round")) or native.get("configured") is not True or native.get("poisoned") is not False or native.get("rows")!=intent["rows"] or native.get("allowed")!=intent["allowed"] or native.get("sha256")!=intent["sha256"] or native.get("preserveFlagBungees") is not preserve:
        raise RuntimeError("native exact roster differs from declared historical 1000-slot plan")
    after=_fight_state(ask)
    if after.get("phase")!="chooser" or after.get("active") or any(after[k]!=start[k] for k in ("boardSession","epoch","tick","round")):
        raise RuntimeError("legacy roster chooser changed after native commit")
    readback=_legacy_roster_current(ask,start)
    if readback.get("configured") is not True or any(readback.get(k)!=native[k] for k in ("rows","allowed","sha256")):
        raise RuntimeError("native legacy roster readback differs from committed plan")
    report(dict(kind="legacy-exact-roster",declared=True,sourceDeclaration=intent["raw"],round=start["round"],preserveFlagBungees=preserve,sha256=intent["sha256"],rows=intent["rows"],native=readback))
    return intent

def run_live(client,trusted_exe,timeout=180,poll_interval=.025,max_frames=10000,trace=None,preview_roster=False,select_cards=False,grid_cooldown=False,*,visible_items=False,random_roster_list=False,zombie_state=False,zombie_geometry=False,plant_reject=False,entity_health=False,fight_hooks=False,active_script=False,cobs=False,cob_cooldown=False,cob_repair=False,exact_sync=False,natural_roster_port=False,legacy_exact_roster=False,plant_geometry=False,reload_metadata=False,plant_position=False,grid_centers=False,script_hud=False,seed_cost=False,seed_base=False,script_pace=False,plant_effects=False,cob_impacts=False,deck_warning_wait=0,cob_state=False,file_log_root=None,cob_countdown=False,survival_round=False,allow_deck_fill=False,board_keys=False,board_key_press=False,board_mouse=False,worker_hooks=False,script_notices=False,menu_start=None,menu_return=False,menu_wait=0,card_proof=False,confirmed_card=False,private_avz=False,private_history=None,private_maid=False,private_entities=False,private_scenario=None,private_roster=None,private_wavelength=None,private_exact_roster=None,reload_cancel_key=None,original_lawn_coordinates=False,original_lawn_hud=False,original_full_zombies=False,original_full_grid=False,original_plant_lookup=False,original_zombie_extras=False,held_removal=False,original_full_plants=False,original_private_startup_sun=False,original_ash_effects=False,original_ash_timing=False,original_private_exit_observation=False,recording_pace_1x=False,strict_author_legality=False,background=False,_legacy_bound=0,_legacy_expected=None,_round_worker=None,strict_slot_authority=None,strict_zombie_slots=False,author_optimization_parity=False,worker_diagnostics=None):
    if random_roster_list and (not (preview_roster and select_cards and background and exact_sync and fight_hooks and legacy_exact_roster) or private_avz or active_script):
        raise ValueError("random roster list requires ordinary exact native startup with preview/select/background/fight-hooks")
    if type(background) is not bool or (background and (not exact_sync or private_avz)):
        raise ValueError("background mode requires ordinary exact sync, never a private profile")
    if type(legacy_exact_roster) is not bool or (legacy_exact_roster and (not (background and exact_sync and preview_roster and select_cards and fight_hooks) or natural_roster_port or private_avz or private_scenario is not None or private_exact_roster is not None or private_roster is not None or private_wavelength is not None or active_script)):
        raise ValueError("legacy exact roster requires explicit roster-only background survival chooser")
    if card_proof and not exact_sync:raise ValueError("card proof requires exact sync")
    if held_removal and (not private_avz or not exact_sync or confirmed_card or card_proof or plant_effects or private_history is not None):
        raise ValueError("held removal requires explicit private exact-sync without other card/effect/history proof profiles")
    if confirmed_card and (not exact_sync or card_proof or plant_effects):raise ValueError("confirmed card requires exact sync without card-proof/effect profile")
    if worker_hooks and active_script:raise ValueError("worker startup hooks require startup registration")
    if menu_start is not None:_int(menu_start,0,15)
    if not 0<=menu_wait<=300 or (menu_wait and not menu_return):raise ValueError("menu wait requires menu-return, maximum 300 seconds")
    if board_keys and (not exact_sync or active_script):raise ValueError("board keys require exact sync and startup registration")
    if type(board_key_press) is not bool or (board_key_press and not board_keys):raise ValueError("typed key press requires board keys")
    if board_mouse and not board_keys:raise ValueError("board mouse requires explicitly registered board keys")
    if reload_cancel_key is not None and (type(reload_cancel_key) is not int or not (48<=reload_cancel_key<=57 or 65<=reload_cancel_key<=90) or not (reload_metadata and board_keys and exact_sync and fight_hooks) or active_script):
        raise ValueError("reload cancellation requires explicit A-Z/0-9 key and exact startup reload profile")
    if cob_impacts and not exact_sync:raise ValueError("cob impact observation requires held exact native tick lease")
    if plant_effects and not exact_sync:raise ValueError("plant effect observation requires held exact native tick lease")
    if original_ash_effects and not (plant_effects and exact_sync and private_avz and
        type(private_scenario) is int and private_scenario&2):
        raise ValueError("original fogless ash observation requires explicit authorized private fogless scenario and held effect profile")
    if strict_author_legality and not (private_avz and exact_sync and plant_reject and original_ash_timing and original_full_plants):
        raise ValueError("strict fresh legality requires reviewed exact private plant/ash profiles")
    if type(strict_zombie_slots) is not bool or (strict_zombie_slots and (not strict_slot_authority or not original_full_zombies or not original_zombie_extras or not private_entities)):
        raise ValueError("verified zombies require verified plant authority and full native zombie detail/extras")
    if strict_slot_authority is not None:
        if (not callable(strict_slot_authority) or not strict_author_legality or background or held_removal or confirmed_card or card_proof or
            private_history is not None or _round_worker is not None or _legacy_bound or menu_start is not None or menu_return):
            raise ValueError("verified slots require explicit trusted local single-board ordinary private exact profile")
    if original_ash_timing and not original_ash_effects:
        raise ValueError("original ash timing requires explicitly authorized original fogless effect observer")
    if script_pace and not exact_sync:raise ValueError("script pace requires exact one-native-tick lease")
    if type(recording_pace_1x) is not bool or (recording_pace_1x and not (script_pace and exact_sync and private_avz)):
        raise ValueError("recording pace requires an explicitly private exact script-paced fixture")
    if type(original_full_grid) is not bool or (original_full_grid and not (private_avz is True and exact_sync is True and original_lawn_coordinates is True)):raise ValueError("original full grid requires private AvZ, original coordinates and exact held survival")
    if type(original_zombie_extras) is not bool or (original_zombie_extras and not (private_avz is True and private_entities is True and exact_sync is True and original_lawn_coordinates is True and original_full_zombies is True)):raise ValueError("original zombie extras require authorized private full zombies, original coordinates and exact held survival")
    if type(original_full_plants) is not bool or (original_full_plants and not (private_avz is True and private_entities is True and exact_sync is True and original_lawn_coordinates is True and original_plant_lookup is True)):raise ValueError("original full plants require authorized private entities, original coordinates, plant lookup and held survival")
    if type(original_plant_lookup) is not bool or (original_plant_lookup and not (private_avz is True and private_entities is True and exact_sync is True and original_lawn_coordinates is True)):raise ValueError("original plant lookup requires authorized private ordering, original coordinates and held survival")
    if type(original_full_zombies) is not bool or (original_full_zombies and not (private_avz and private_entities and exact_sync and original_lawn_coordinates)):raise ValueError("original full zombie view requires authorized private entities, original coordinates, exact held survival")
    if type(original_lawn_coordinates) is not bool:raise ValueError("explicit original coordinate profile must be boolean")
    if original_lawn_coordinates:grid_centers=True
    if type(original_lawn_hud) is not bool or (original_lawn_hud and not (original_lawn_coordinates and script_hud and exact_sync)):raise ValueError("explicit original HUD map requires original coordinates, HUD and held exact sync")
    if plant_position or grid_centers:plant_geometry=True
    if natural_roster_port and (not preview_roster or not select_cards):raise ValueError("natural roster port requires explicit native preview and deck selection")
    if timeout<=0 or not 0<=poll_interval<=10 or not 1<=max_frames<=1000000:raise ValueError("invalid run limit")
    if allow_deck_fill and not select_cards:raise ValueError("deck fill requires native selection")
    if select_cards and not preview_roster:raise ValueError("automatic deck requires explicit preview roster")
    if not 0<=deck_warning_wait<=300 or (deck_warning_wait and not select_cards):raise ValueError("deck warning wait requires selection; max 300 seconds")
    if reload_metadata and (not fight_hooks or active_script):raise ValueError("reload metadata requires normal registration and fight hooks")
    if active_script and (not fight_hooks or preview_roster or select_cards):raise ValueError("active-script requires fight hooks and no chooser/roster startup")
    deadline=time.monotonic()+timeout; report=trace if trace else (lambda _:None)
    # Optional private timing evidence. Keep this off by default and bounded;
    # no packet contents or player data. Write once on return, not per tick.
    native_pacing=os.environ.get("PVZ_EXACT_RELEASE_INTENT")=="1"
    if native_pacing and not recording_pace_1x:raise ValueError("native release intent requires explicit private recording pace 1x")
    perf_path=os.environ.get("PVZ_EXACT_HOST_TRACE")
    perf=[] if perf_path else None
    def mark_perf(kind,start):
        if perf is not None and len(perf)<131072:perf.append((kind,start,time.perf_counter_ns()))
    def ask(*parts):
        remaining=deadline-time.monotonic()
        if remaining<=0:raise TimeoutError("game runtime limit")
        if perf is None:return client.ask(*parts,timeout=min(60,remaining))
        start=time.perf_counter_ns()
        try:return client.ask(*parts,timeout=min(60,remaining))
        finally:mark_perf("rpcRoundtrip",start)
    def release_exact(epoch,tick,pace=1000):
        advanced=_ok(ask("sync","intent",epoch,tick) if native_pacing else
            ask("sync","advance",epoch,tick,pace))
        if advanced.get("result")!=("released" if native_pacing else "advanced"):raise RuntimeError("native exact tick release failed")
        if (advanced.get("epoch"),advanced.get("tick"))!=(epoch,tick):raise RuntimeError("native release observation mismatch")
    verified_slots=None
    if strict_slot_authority is not None:
        sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
        from slot_adapter import VerifiedSlots
        verified_slots=VerifiedSlots(sys.modules[__name__] if __name__ in sys.modules else argparse.Namespace(**globals()),ask,client,strict_slot_authority)
    verified_zombies=None
    if strict_zombie_slots:
        from zombie_adapter import VerifiedZombies
        verified_zombies=VerifiedZombies(sys.modules[__name__] if __name__ in sys.modules else argparse.Namespace(**globals()),ask,client,strict_slot_authority)
    cap=_ok(ask("capabilities"));needed={"frame.visible.delta","runtime.now"}
    if exact_sync:
        negotiated=_ok(ask("sync","pacing"))
        if (negotiated.get("profile"),negotiated.get("defaultUs"),negotiated.get("minimumUs"),
            negotiated.get("minPaceMilli"),negotiated.get("maxPaceMilli"))!=("cooperative-v2",10000,1000,50,10000):
            raise RuntimeError("native cooperative-v2 pacing required; update the game and host together")
    if not needed<=set(cap.get("capabilities",[])):raise RuntimeError("wrong game build: AvZ2 live capabilities absent")
    if background:
        owned=_ok(ask("background","state"))
        if owned.get("profile")!="background-owned-v1" or owned.get("enabled") is not True or owned.get("revoked") is not False:
            raise RuntimeError("game is not an explicitly background-authorized ordinary process")
        if owned.get("claimed") is not True:
            if _legacy_expected is not None:raise RuntimeError("legacy reload lost original owner")
            claim=_ok(ask("background","claim"))
            if claim.get("result")!="owned" or claim.get("profile")!="background-owned-v1":
                raise RuntimeError("native background ownership not acquired")
        report(dict(kind="background-owner",native=_ok(ask("background","state"))))
    scenario_start=None
    if private_scenario is not None:
        if type(author_optimization_parity) is not bool:raise ValueError("explicit author performance negotiation")
        _int(private_scenario,0,31 if author_optimization_parity else 7)
        if not private_avz or not exact_sync or not select_cards or not preview_roster or natural_roster_port or active_script:
            raise ValueError("private scenario requires dedicated authorized private chooser with exact synchronization")
        info=_ok(ask("avz-debug-mods-info"))
        if info.get("profile")!="private-avz-scoped-mods-v1" or info.get("isolatedOnly") is not True:raise RuntimeError("private scenario not authorized")
        requested_performance=_author_performance_request(info,private_scenario,author_optimization_parity)
        scenario_start=_fight_state(ask)
        if not scenario_start["survival"] or scenario_start["phase"]!="chooser" or scenario_start["active"] is not False:
            raise RuntimeError("private scenario requires native survival chooser")
    if type(original_private_startup_sun) is not bool or (original_private_startup_sun and scenario_start is None):
        raise ValueError("original startup sun requires separately authorized private chooser profile")
    if type(original_private_exit_observation) is not bool or (original_private_exit_observation and (scenario_start is None or not(private_scenario&1) or not fight_hooks)):
        raise ValueError("original terminal observation requires private read-only scope and fight hooks")
    wavelength_intent=[];wavelength_applied=set()
    if private_wavelength is not None:
        if scenario_start is None or type(private_wavelength) not in (tuple,list) or not 1<=len(private_wavelength)<=20:
            raise ValueError("private wavelength needs independently authorized native scenario")
        info=_ok(ask("avz-debug-wavelength-info"))
        if info.get("profile")!="private-avz-wavelength-v1" or info.get("isolatedOnly") is not True or info.get("altersWaveTiming") is not True:
            raise RuntimeError("private native wavelength not authorized")
        for entry in private_wavelength:
            if type(entry) not in (tuple,list) or len(entry)!=2:raise ValueError("invalid wavelength pair")
            wave=_int(entry[0],1,99);flag=wave%10==9
            length=_int(entry[1],1346 if flag else 601,5245 if flag else 3100)
            if any(x==wave for x,_ in wavelength_intent):raise ValueError("duplicate wavelength wave")
            wavelength_intent.append((wave,length))
        wavelength_intent.sort()
    scenario_roster=None;scenario_types=[];scenario_limits=[]
    if private_roster is not None:
        if scenario_start is None or type(private_roster) is not dict or set(private_roster)-{"round","types","limits"}:
            raise ValueError("private native roster requires dedicated explicit scenario")
        info=_ok(ask("avz-debug-roster-info"))
        if info.get("profile")!="private-avz-native-roster-v1" or info.get("isolatedOnly") is not True:raise RuntimeError("private roster not authorized")
        before=_ok(ask("avz-debug-roster-current"))
        if before.get("round")!=scenario_start["round"] or before.get("epoch")!=scenario_start["epoch"] or before.get("tick")!=scenario_start["tick"] or before.get("configured") or before.get("poisoned"):
            raise RuntimeError("private roster chooser changed or already configured")
        desired=private_roster.get("types",[])
        raw_limits=private_roster.get("limits",[])
        if desired or raw_limits:
            stage=_int(private_roster.get("round"),0,100000)
            if type(desired) is not list or len(desired)<2 or len(desired)>20 or len(set(desired))!=len(desired) or any(_int(t,0,32)<0 for t in desired) or 0 not in desired:
                raise ValueError("invalid private roster type declaration")
            if type(raw_limits) is not list or len(raw_limits)>8:raise ValueError("private limits bound")
            operators={"==":"eq","!=":"ne","<":"lt","<=":"le",">":"gt",">=":"ge"}
            for row in raw_limits:
                if type(row) not in (tuple,list) or len(row)!=4 or _int(row[0],1,20)<1 or _int(row[1],0,32) not in desired or row[2] not in operators or _int(row[3],0,50)<0:
                    raise ValueError("invalid private conditional wave declaration")
            if scenario_start["round"]==stage:
                scenario_types=sorted(desired);scenario_limits=[list(row) for row in raw_limits]
                flat=[v for w,t,op,count in scenario_limits for v in (w,t,operators[op],count)]
                scenario_roster=_ok(ask("avz-debug-roster-config",before["epoch"],before["tick"],stage,len(scenario_types),*scenario_types,len(scenario_limits),*flat))
                if scenario_roster.get("configured") is not True:raise RuntimeError("native roster did not configure")
        if scenario_roster is None:scenario_roster=before
        if scenario_roster.get("profile")!="private-avz-native-roster-v1" or scenario_roster.get("epoch")!=before["epoch"] or scenario_roster.get("tick")!=before["tick"] or scenario_roster.get("round")!=before["round"] or scenario_roster.get("poisoned"):
            raise RuntimeError("invalid native private roster acknowledgement")
        allowed=scenario_roster.get("allowed");rows=scenario_roster.get("rows")
        if type(allowed) is not str or len(allowed)!=33 or set(allowed)-set("01") or type(rows) is not list or not 1<=len(rows)<=100:
            raise ValueError("private roster proof malformed")
        import hashlib
        wire=[]
        for row in rows:
            if type(row) is not list or len(row)!=50:raise ValueError("private roster wave row")
            ended=False
            for v in row:
                _int(v,-1,32)
                if ended and v!=-1:raise ValueError("private roster sentinel tail")
                if v==-1:ended=True
                wire.append(v+1)
        if hashlib.sha256(bytes(wire)).hexdigest()!=scenario_roster.get("sha256"):raise RuntimeError("private roster plan proof mismatch")
        if scenario_types and allowed!="".join("1" if i in scenario_types else "0" for i in range(33)):raise RuntimeError("configured allowed types differ")
        report(dict(kind="private-custom-roster",round=before["round"],configured=bool(scenario_types),types=scenario_types,limits=scenario_limits,sha256=scenario_roster["sha256"]))
    exact_roster_intent=None
    if private_exact_roster is not None:
        if scenario_start is None or private_roster is not None or type(private_exact_roster) is not dict or not {"round","base","waves"}<=set(private_exact_roster) or set(private_exact_roster)-{"round","base","waves","preserve_flag_bungees"}:
            raise ValueError("explicit exact-roster scenario requires separate native chooser")
        info=_ok(ask("avz-debug-exact-roster-info"))
        if info.get("profile")!="private-avz-exact-roster-v1" or info.get("isolatedOnly") is not True or info.get("altersWavePlan") is not True:raise RuntimeError("private exact roster unavailable")
        round_num=_int(private_exact_roster["round"],0,100000)
        if round_num!=scenario_start["round"]:raise ValueError("exact roster round mismatch")
        def types(values):
            if type(values) is not list or not 1<=len(values)<=50:raise ValueError("private exact roster type list bounds")
            permitted=[_int(t,0,32) for t in values if _int(t,0,32) not in (1,9,13,19,20,24)]
            if not permitted:raise ValueError("private exact roster has no permitted type")
            return permitted
        preserve=private_exact_roster.get("preserve_flag_bungees",False)
        if type(preserve) is not bool:raise ValueError("explicit exact roster version flag rule must be boolean")
        basis=types(private_exact_roster["base"]);changes={}
        if type(private_exact_roster["waves"]) is not list or len(private_exact_roster["waves"])>20:raise ValueError("private exact wave bounds")
        for entry in private_exact_roster["waves"]:
            if type(entry) is not list or len(entry)!=2:raise ValueError("bad exact wave override")
            w=_int(entry[0],1,20)
            if w in changes:raise ValueError("duplicate exact wave override")
            changes[w]=types(entry[1])
        args=[int(preserve),len(basis),*basis,len(changes),*[v for w,ts in sorted(changes.items()) for v in (w,len(ts),*ts)]]
        native=_ok(ask("avz-debug-exact-roster-config",scenario_start["epoch"],scenario_start["tick"],round_num,*args))
        expected=[[changes[w][j%len(changes[w])] if w in changes else basis[((w-1)*50+j)%len(basis)] for j in range(50)] for w in range(1,21)]
        expected[9][0]=expected[19][0]=1
        for flag in (10,20):
            if preserve or flag not in changes:expected[flag-1][1:5]=[20]*4
        import hashlib
        digest=hashlib.sha256(bytes(v+1 for row in expected for v in row)).hexdigest()
        allowed_types=set(basis).union(*(set(v) for v in changes.values()))
        if preserve or 10 not in changes or 20 not in changes:allowed_types.add(20)
        allowed="".join("1" if t in allowed_types else "0" for t in range(33))
        if native.get("profile")!="private-avz-exact-roster-v1" or native.get("epoch")!=scenario_start["epoch"] or native.get("tick")!=scenario_start["tick"] or native.get("round")!=round_num or native.get("configured") is not True or native.get("poisoned") or native.get("rows")!=expected or native.get("sha256")!=digest or native.get("allowed")!=allowed or native.get("preserveFlagBungees") is not preserve:
            raise RuntimeError("native exact roster plan differs from explicit approved plan")
        exact_roster_intent="PRIVATEEXACT "+" ".join(map(str,args));report(dict(kind="private-exact-roster",round=round_num,base=basis,overrides=changes,preserveFlagBungees=preserve,sha256=digest))
    if original_full_plants:
        info=_ok(ask("avz-debug-plantdetails-info"))
        if type(info) is not dict or set(info)!={"ok","profile","readOnly"} or info["ok"] is not True or info["profile"]!="private-avz-plant-details-v1" or info["readOnly"] is not True:raise RuntimeError("private original full plant details unavailable")
    if original_zombie_extras:
        info=_ok(ask("avz-debug-zombieextras-info"))
        if type(info) is not dict or set(info)!={"ok","profile","readOnly"} or info["ok"] is not True or info["profile"]!="private-avz-zombie-extras-v1" or info["readOnly"] is not True:raise RuntimeError("private original zombie extras unavailable")
    if original_full_grid:
        info=_ok(ask("avz-debug-grid-info"))
        if type(info) is not dict or set(info)!={"ok","profile","readOnly","staticGeometryOnly"} or info["ok"] is not True or info["profile"]!="private-avz-grid-v1" or info["readOnly"] is not True or info["staticGeometryOnly"] is not True:raise RuntimeError("private static grid observation unavailable")
    if private_entities:
        if not private_avz or not exact_sync:raise ValueError("private entities require separate private AvZ and held exact tick")
        info=_ok(ask("avz-debug-entity-info"))
        if info.get("profile")!="private-avz-entities-v1" or info.get("readOnly") is not True:raise RuntimeError("private entity observation not authorized")
    if private_maid:
        if not private_avz or not exact_sync:raise ValueError("private maid requires separate private AvZ and exact held tick")
        info=_ok(ask("avz-debug-maid-info"))
        if info.get("profile")!="private-avz-maid-v1" or info.get("altersDanceBehavior") is not True:raise RuntimeError("private maid is not explicitly authorized")
    if private_history is not None and not private_avz:raise ValueError("private history requires separate private AvZ profile")
    if held_removal:
        info=_ok(ask("avz-debug-removal-info"))
        if info.get("profile")!="private-held-removal-visible-v1" or info.get("readOnly") is not True or "shovel.visible-identity" not in cap.get("capabilities",[]):
            raise RuntimeError("visible native held removal profile unavailable")
    if private_avz:
        if not exact_sync:raise ValueError("private AvZ requires exact held tick")
        info=_ok(ask("avz-debug-info"))
        if info.get("profile")!="private-avz-local-v1" or info.get("readOnly") is not True:raise RuntimeError("private AvZ profile is not authorized")
    if exact_sync and "runtime.sync-tick" not in cap.get("capabilities",[]):raise RuntimeError("native exact tick lease unavailable")
    if card_proof and "card.visible-identity" not in cap.get("capabilities",[]):raise RuntimeError("native card identity proof unavailable")
    if (menu_start is not None or menu_return) and "menu.ordinary" not in cap.get("capabilities",[]):raise RuntimeError("ordinary menu profile unavailable")
    if board_key_press and "events.board-key-held-v1" not in cap.get("capabilities",[]):raise RuntimeError("native typed key press unavailable")
    if board_keys and "events.board-keys" not in cap.get("capabilities",[]):raise RuntimeError("native board action keys unavailable")
    if board_mouse and "events.board-key-mouse" not in cap.get("capabilities",[]):raise RuntimeError("native key mouse observation unavailable")
    if plant_effects and "events.plant-effects" not in cap.get("capabilities",[]):raise RuntimeError("native actual plant effect observation unavailable")
    if cob_impacts and "events.cob-impacts" not in cap.get("capabilities",[]):raise RuntimeError("native actual cannon impact observation unavailable")
    collector_supported="autocollect" in cap.get("capabilities",[])
    extended_collector="autocollect.ordinary-drops" in cap.get("capabilities",[])
    if visible_items and "frame.ordinary-drops" not in cap.get("capabilities",[]):raise RuntimeError("game lacks visible ordinary drop support")
    collector_configured=False
    if seed_base and "frame.seed-base-recharge" not in cap.get("capabilities",[]):raise RuntimeError("native selected seed definition recharge unavailable")
    if seed_cost and "frame.seed-cost" not in cap.get("capabilities",[]):raise RuntimeError("native selected price projection unavailable")
    if cob_repair and not cob_cooldown:raise ValueError("repair requires cannon cooldown")
    if cob_repair and not {"frame.seed-cost","cob.safe-shovel"}<=set(cap.get("capabilities",[])):raise RuntimeError("native repair support unavailable")
    if survival_round and (not fight_hooks or not exact_sync):raise ValueError("survival round requires --fight-hooks --exact-sync")
    if cob_countdown and not cob_state:raise ValueError("cannon countdown requires --cob-state")
    if cob_countdown and "frame.cob-state-countdown" not in cap.get("capabilities",[]):raise RuntimeError("native visible cannon countdown unavailable")
    if cob_state and (not cobs or not exact_sync):raise ValueError("cannon state requires --cobs --exact-sync")
    if cob_state and "frame.cob-state" not in cap.get("capabilities",[]):raise RuntimeError("native visible cannon phase unavailable")
    if cob_cooldown and not cobs:raise ValueError("cannon cooldown requires cobs")
    if cob_cooldown and "frame.cob-cooldown" not in cap.get("capabilities",[]):raise RuntimeError("native cannon cooldown projection unavailable")
    if cobs and not {"frame.cob-ready","cob.raw-recover","cob.wave-raw"}<=set(cap.get("capabilities",[])):raise RuntimeError("game lacks cannon extensions")
    if entity_health and "frame.entity-health" not in cap.get("capabilities",[]):raise RuntimeError("game lacks visible entity health capability")
    if zombie_geometry and "frame.zombie-geometry" not in cap.get("capabilities",[]):raise RuntimeError("game lacks zombie geometry capability")
    if script_hud and "hud.native" not in cap.get("capabilities",[]):raise RuntimeError("native script HUD unavailable")
    if grid_centers and "frame.grid-centers" not in cap.get("capabilities",[]):raise RuntimeError("game lacks native grid centers capability")
    if original_lawn_hud and "hud.original-board-map" not in cap.get("capabilities",[]):raise RuntimeError("game lacks native original-lawn HUD mapping")
    if plant_position and "frame.plant-position" not in cap.get("capabilities",[]):raise RuntimeError("game lacks visible plant position capability")
    if plant_geometry and "frame.plant-geometry" not in cap.get("capabilities",[]):raise RuntimeError("game lacks plant geometry capability")
    if plant_reject and "frame.plant-reject" not in cap.get("capabilities",[]):raise RuntimeError("game lacks plant reject capability")
    if zombie_state and "frame.zombie-state" not in cap.get("capabilities",[]):raise RuntimeError("game lacks zombie-state")
    if grid_cooldown and "frame.grid-cooldown" not in cap.get("capabilities",[]):raise RuntimeError("game lacks public grid cooldown")
    if menu_start is not None:_start_native_menu(ask,menu_start,deadline,report)
    if select_cards and "deck.roster-select" not in cap.get("capabilities",[]):raise RuntimeError("game lacks bound native chooser selection")
    if preview_roster:
        if "deck.roster-preview" not in cap.get("capabilities",[]):raise RuntimeError("game lacks native preview roster")
        roster,ticket=_preview_roster(ask,poll_interval)
        report(dict(kind="preview-roster",types=roster,source="native-street-preview",ticket=ticket))
    legacy_start=None;legacy_before=None
    if legacy_exact_roster:
        info=_ok(ask("avz-legacy-exact-roster-info"))
        if info.get("profile")!="legacy-avz-exact-roster-v1" or info.get("isolatedOnly") is not True or info.get("altersWavePlan") is not True:raise RuntimeError("dedicated native legacy roster capability unavailable")
        legacy_start,legacy_before=_await_legacy_roster_chooser(ask,deadline,poll_interval)
        # Bind the final settled native chooser ticket before sending preview to
        # the worker. This is read-only; prior unready tickets are not reused.
        roster_data=_preview_roster(ask,poll_interval,field=random_roster_list)
        roster,ticket=roster_data[:2]
        legacy_ticket=ticket
        if random_roster_list:
            random_field=roster_data[2]
            if _legacy_expected is not None and random_field!=_legacy_expected.get("randomField"):
                raise RuntimeError("random roster chooser field changed on continuation")
        if _legacy_expected is not None:
            if any(legacy_start[k]!=_legacy_expected[k] for k in ("boardSession","mode","round","epoch")) or ticket<=_legacy_expected["lastTicket"]:
                raise RuntimeError("legacy reload expected fresh ticket on the natural next chooser")
        report(dict(kind="legacy-roster-ready",types=roster,ticket=ticket,round=legacy_start["round"],sha256=legacy_before["sha256"]))
    startup_sun=_private_startup_sun(ask,scenario_start) if original_private_startup_sun else None
    if startup_sun is not None:report(dict(kind="private-startup-sun",sun=startup_sun,boardSession=scenario_start["boardSession"],epoch=scenario_start["epoch"],tick=scenario_start["tick"]))
    extension_count=sum((grid_cooldown,zombie_state,zombie_geometry,plant_reject,entity_health))
    file_log_dir=None
    if file_log_root is not None:
        import tempfile
        root=pathlib.Path(file_log_root).resolve(strict=True)
        if not root.is_dir():raise ValueError("file-log root must be an existing directory")
        file_log_dir=pathlib.Path(tempfile.mkdtemp(prefix="avz-log-",dir=root))
        report(dict(kind="file-logs",directory=str(file_log_dir)))
    if random_roster_list or visible_items or extended_collector or extension_count or fight_hooks or cobs or natural_roster_port or legacy_exact_roster or plant_geometry or script_hud or seed_cost or seed_base or script_pace or plant_effects or file_log_dir is not None or allow_deck_fill or board_keys or worker_hooks or script_notices or menu_start is not None or menu_return or card_proof or confirmed_card or private_avz:
        opts=dict(preview_roster=preview_roster,select_cards=select_cards,grid_cooldown=grid_cooldown,zombie_state=zombie_state,zombie_geometry=zombie_geometry,plant_reject=plant_reject,entity_health=entity_health)
        if fight_hooks:opts["fight_hooks"]=True
        if survival_round:opts["survival_round"]=True
        if allow_deck_fill:opts["allow_deck_fill"]=True
        if board_keys:opts["board_keys"]=True
        if board_key_press:opts["board_key_press"]=True
        if board_mouse:opts["board_mouse"]=True
        if reload_cancel_key is not None:opts["reload_cancel_key"]=reload_cancel_key
        if worker_hooks:opts["worker_hooks"]=True
        if script_notices:opts["script_notices"]=True
        if menu_start is not None:opts["menu_start"]=menu_start
        if menu_return:opts["menu_return"]=True
        if private_maid:opts["private_maid"]=True
        if private_entities:opts["private_entities"]=True
        if original_full_zombies:opts["original_full_zombies"]=True
        if original_full_grid:opts["original_full_grid"]=True
        if original_full_plants:opts["original_full_plants"]=True
        if original_plant_lookup:opts["original_plant_lookup"]=True
        if original_zombie_extras:opts["original_zombie_extras"]=True
        if original_private_exit_observation:opts["original_private_exit_observation"]=True
        if original_private_startup_sun:opts["original_private_startup_sun"]=True
        if private_scenario is not None:opts["private_scenario"]=private_scenario
        if private_roster is not None:opts["private_roster"]=private_roster
        if private_wavelength is not None:opts["private_wavelength"]=private_wavelength
        if private_exact_roster is not None:opts["private_exact_roster"]=private_exact_roster
        if private_avz:opts["private_avz"]=True
        if private_history is not None:opts["private_history"]=True
        if card_proof:opts["card_proof"]=True
        if confirmed_card:opts["confirmed_card"]=True
        if held_removal:opts["held_removal"]=True
        if reload_metadata:opts["reload_metadata"]=True
        if active_script:opts["active_script"]=True
        if cobs:opts["cobs"]=True
        if cob_state:opts["cob_state"]=True
        if cob_countdown:opts["cob_countdown"]=True
        if cob_cooldown:opts["cob_cooldown"]=True
        if cob_repair:opts["cob_repair"]=True
        if natural_roster_port:opts["natural_roster_port"]=True
        if legacy_exact_roster:opts["legacy_exact_roster"]=True
        if random_roster_list:opts["random_roster_list"]=True
        if plant_geometry:opts["plant_geometry"]=True
        if plant_position:opts["plant_position"]=True
        if visible_items:opts["visible_items"]=True
        if extended_collector:opts["collect_ordinary"]=True
        if grid_centers:opts["grid_centers"]=True
        if original_lawn_coordinates:opts["original_lawn_coordinates"]=True
        if original_lawn_hud:opts["original_lawn_hud"]=True
        if script_hud:opts["script_hud"]=True
        if seed_cost:opts["seed_cost"]=True
        if seed_base:opts["seed_base"]=True
        if script_pace:opts["script_pace"]=True
        if plant_effects:opts["plant_effects"]=True
        if original_ash_timing:opts["original_ash_timing"]=True
        if file_log_dir is not None:opts["file_log_dir"]=file_log_dir
        if worker_diagnostics is not None:
            if _round_worker is not None:raise ValueError("single worker diagnostic file only")
            opts["worker_diagnostics"]=worker_diagnostics
        worker=Worker(trusted_exe,**opts) if _round_worker is None else _round_worker.acquire(trusted_exe,opts,ask,min(deadline,time.monotonic()+5))
    else:
        worker=Worker(trusted_exe,preview_roster=True,select_cards=True) if select_cards else Worker(trusted_exe,preview_roster=True) if preview_roster else Worker(trusted_exe)
    pending={};acks=[];identity_proofs={};frames=Frames(private_fogless=scenario_start is not None and bool(private_scenario&2));count=0;last=0;receipt_count=0;issued=0;initial_fight=None
    try:
        if preview_roster:worker.send(["ROSTER "+roster],min(deadline,time.monotonic()+5))
        if random_roster_list:
            scene=roster_data[2]
            worker.send([f"STARTFIELD2 {scene} {legacy_start['boardSession']} {legacy_start['round']} {legacy_start['epoch']} {ticket}"],min(deadline,time.monotonic()+5))
            report(dict(kind="random-roster-field",scene=scene,ticket=ticket,boardSession=legacy_start["boardSession"],round=legacy_start["round"],epoch=legacy_start["epoch"]))
        if scenario_start is not None:worker.send([f"PRIVATESTART {scenario_start['round']}"],min(deadline,time.monotonic()+5))
        if startup_sun is not None:worker.send([f"PRIVATESTARTSUN {startup_sun}"],min(deadline,time.monotonic()+5))
        if scenario_roster is not None:
            values=[scenario_roster["allowed"],len(scenario_types),*scenario_types,len(scenario_limits),*[v for row in scenario_limits for v in row]]
            worker.send(["PRIVATEROSTER "+" ".join(map(str,values))],min(deadline,time.monotonic()+5))
        ready=worker.line(min(deadline,time.monotonic()+5))
        if extension_count:
            level=(19 if select_cards else 18 if preview_roster else 17 if extension_count>1 else 16) if entity_health else (15 if select_cards else 14 if preview_roster else 13) if extension_count>1 or preview_roster or select_cards else 9 if plant_reject else 10 if zombie_state else 11 if zombie_geometry else 12
            if ready!=f"READY {level}":raise RuntimeError("requested native extension unavailable")
        elif (select_cards and ready!="READY 8") or (preview_roster and not select_cards and ready not in ("READY 5","READY 7")) or (not preview_roster and ready not in ("READY 1","READY 2","READY 3","READY 4","READY 6")):
            raise RuntimeError("native runtime version")
        reload_mode=0;reload_cancelled=False
        desired_deck=()
        if select_cards:
            desired_deck,interval=_deck_intent(worker.line(min(deadline,time.monotonic()+5)))
        if allow_deck_fill and worker.line(min(deadline,time.monotonic()+5))!="DECKFILL 1":raise RuntimeError("C++ deck fill unavailable")
        if legacy_exact_roster:
            declaration=worker.line(min(deadline,time.monotonic()+5))
            if declaration!="LEGACYEXACT 0" and not desired_deck:raise RuntimeError("declared legacy roster requires explicit native chooser deck")
            intent=_configure_legacy_roster(ask,declaration,legacy_start,legacy_before,report,bound_ticket=(ticket if _legacy_bound else None),budget=_legacy_bound or 1)
            if intent is not None:
                old_ticket=ticket
                if random_roster_list:
                    refreshed=_preview_roster(ask,poll_interval,field=True)
                    if refreshed[2]!=roster_data[2]:raise RuntimeError("chooser field changed during exact roster registration")
                    roster,ticket=refreshed[:2]
                else:roster,ticket=_preview_roster(ask,poll_interval)
                if old_ticket==ticket:raise RuntimeError("legacy roster did not invalidate stale chooser ticket")
                report(dict(kind="legacy-exact-roster-preview",types=roster,ticket=ticket,oldTicket=old_ticket,sha256=intent["sha256"]))
        if natural_roster_port:
            words=worker.line(min(deadline,time.monotonic()+5)).split()
            if len(words)<4 or words[0]!="NATURAL":raise ValueError("missing explicit natural roster declaration")
            n=_value(words[1],1,33);mode=_value(words[2],0,1)
            declared=tuple(_value(x,0,32) for x in words[3:])
            if len(declared)!=n or tuple(sorted(set(declared)))!=declared:raise ValueError("invalid natural roster declaration")
            disclosure=dict(kind="natural-roster-port",declared=list(declared),originalMode="average" if mode==0 else "internal",preview=roster,
                        declaredAbsent=[i for i in declared if roster[i]=="0"],declaredUnknown=[i for i in declared if roster[i]=="?"],
                        naturalExtra=[i for i,c in enumerate(roster) if c=="1" and i not in declared],nativeRosterUnchanged=True)
            report(disclosure)
            print("Natural roster port: original forced roster ignored only by explicit opt-in; native street preview differences:",disclosure,file=sys.stderr,flush=True)
            if not desired_deck:raise RuntimeError("explicit natural roster port requires full chooser deck")
        if plant_geometry and worker.line(min(deadline,time.monotonic()+5))!="PGEOM 1":raise RuntimeError("native C++ plant geometry unavailable")
        if plant_position and worker.line(min(deadline,time.monotonic()+5))!="PPOS 1":raise RuntimeError("C++ plant position unavailable")
        if grid_centers and worker.line(min(deadline,time.monotonic()+5))!="GCENTERS 1":raise RuntimeError("C++ grid centers unavailable")
        if visible_items and worker.line(min(deadline,time.monotonic()+5))!="DROPS 1":raise RuntimeError("worker lacks visible ordinary drop support")
        if original_lawn_coordinates and worker.line(min(deadline,time.monotonic()+5))!="ORIGINALCOORDS 1":raise RuntimeError("C++ original lawn coordinate profile unavailable")
        if original_lawn_hud and worker.line(min(deadline,time.monotonic()+5))!="ORIGINALHUD 1":raise RuntimeError("C++ original lawn HUD map unavailable")
        if script_hud:
            if worker.line(min(deadline,time.monotonic()+5))!="HUD 1":raise RuntimeError("C++ script HUD unavailable")
            if not _ok(ask("hud","enable")).get("enabled"):raise RuntimeError("native HUD refused")
        if fight_hooks and worker.line(min(deadline,time.monotonic()+5))!="HOOKS 1":
            raise RuntimeError("requested C++ fight hooks unavailable")
        if reload_metadata:
            words=worker.line(min(deadline,time.monotonic()+5)).split()
            if len(words)!=2 or words[0]!="RELOAD":raise RuntimeError("missing explicit C++ reload mode")
            reload_mode=_value(words[1],0,2)
        def result(**values):
            if _round_worker is not None:
                _round_worker.between=True
                values.update(workerPID=worker.proc.pid,registration=_round_worker.number)
            if file_log_dir is not None:values["fileLogDirectory"]=str(file_log_dir)
            if reload_metadata:values.update(reloadMode=reload_mode,initialFight=initial_fight)
            if _legacy_bound:values.update(legacyChooser={k:legacy_start[k] for k in ("boardSession","epoch","tick","round","mode")},legacyTicketBefore=legacy_ticket,legacyTicketAfter=ticket)
            if random_roster_list:values.update(randomField=random_field,randomFieldTicket=legacy_ticket)
            if reload_cancel_key is not None:values["reloadCancelled"]=reload_cancelled
            return values
        if active_script and worker.line(min(deadline,time.monotonic()+5))!="ACTIVE 1":
            raise RuntimeError("requested active script startup unavailable")
        if cobs and worker.line(min(deadline,time.monotonic()+5))!="COBS 1":raise RuntimeError("requested C++ cannon extension unavailable")
        if cob_state and worker.line(min(deadline,time.monotonic()+5))!="COBSTATE 1":raise RuntimeError("requested C++ visible cannon state unavailable")
        if cob_countdown and worker.line(min(deadline,time.monotonic()+5))!="COBCOUNT 1":raise RuntimeError("requested C++ visible cannon countdown unavailable")
        if cob_cooldown and worker.line(min(deadline,time.monotonic()+5))!="COBCD 1":raise RuntimeError("requested C++ cannon cooldown extension unavailable")
        if cob_repair and worker.line(min(deadline,time.monotonic()+5))!="COBREPAIR 1":raise RuntimeError("requested C++ repair support unavailable")
        if seed_cost and worker.line(min(deadline,time.monotonic()+5))!="SEEDCOST 1":raise RuntimeError("requested C++ current seed price extension unavailable")
        if seed_base and worker.line(min(deadline,time.monotonic()+5))!="SEEDBASE 1":raise RuntimeError("requested C++ seed definition recharge unavailable")
        pace_milli=1000
        def pace_value(text,tag):
            words=text.split()
            if len(words)!=2 or words[0]!=tag:raise ValueError("invalid explicit script pace record")
            return _value(words[1],50,10000)
        if script_pace:
            requested=pace_value(worker.line(min(deadline,time.monotonic()+5)),"PACE_INIT")
            pace_milli=1000 if recording_pace_1x else requested
            report(dict(kind="script-pace",tick=None,milli=pace_milli,hostOnly=not native_pacing,nativeClock=True,requestedMilli=requested) if recording_pace_1x else dict(kind="script-pace",tick=None,milli=pace_milli,hostOnly=True,nativeClock=True))
        if plant_effects and worker.line(min(deadline,time.monotonic()+5))!="PLANTEFFECTS 1":
            raise RuntimeError("SDK plant effect observation unavailable")
        subscribed_keys=()
        if board_keys:
            words=worker.line(min(deadline,time.monotonic()+5)).split()
            if len(words)<3 or words[0]!="KEYTRIG":raise ValueError("missing startup game action keys")
            count_keys=_value(words[1],1,36)
            subscribed_keys=tuple(_value(k,48,90) for k in words[2:])
            if len(subscribed_keys)!=count_keys or tuple(sorted(set(subscribed_keys)))!=subscribed_keys or any(58<=k<=64 for k in subscribed_keys):raise ValueError("invalid subscribed action keys")
            if board_key_press:
                held=worker.line(min(deadline,time.monotonic()+5)).split()
                if len(held)<2 or held[0]!="HELDKEYS" or _value(held[1],0,count_keys)!=len(held)-2:
                    raise ValueError("missing typed key press negotiation")
                press_codes=tuple(_value(k,48,90) for k in held[2:])
                if tuple(sorted(set(press_codes)))!=press_codes or not set(press_codes).issubset(subscribed_keys) or reload_cancel_key in press_codes:
                    raise ValueError("invalid typed key press subscription")
        if reload_cancel_key is not None:
            if reload_mode==0 or reload_cancel_key not in subscribed_keys or worker.line(min(deadline,time.monotonic()+5))!=f"RELOADCANCELKEY {reload_cancel_key}":
                raise RuntimeError("reload cancel key was not the explicit registered close key")
        keys_ready=False;key_cursor=0
        if file_log_dir is not None and worker.line(min(deadline,time.monotonic()+5))!="FILELOGS 1":
            raise RuntimeError("requested isolated C++ file logger unavailable")
        if survival_round and worker.line(min(deadline,time.monotonic()+5))!="SURVROUND 1":raise RuntimeError("requested public survival round unavailable")
        if private_avz and worker.line(min(deadline,time.monotonic()+5))!="PRIVATEAVZ 1":raise RuntimeError("private AvZ worker profile unavailable")
        if private_history is not None and worker.line(min(deadline,time.monotonic()+5))!="PRIVATEHISTORY 1":raise RuntimeError("private history worker profile unavailable")
        if private_maid and worker.line(min(deadline,time.monotonic()+5))!="PRIVATEMAID 1":raise RuntimeError("private maid worker profile unavailable")
        if private_entities and worker.line(min(deadline,time.monotonic()+5))!="PRIVATEENTITIES 1":raise RuntimeError("private entity worker profile unavailable")
        if original_full_grid and worker.line(min(deadline,time.monotonic()+5))!="ORIGINALFULLGRID 1":raise RuntimeError("original full grid compatibility unavailable")
        if original_full_zombies and worker.line(min(deadline,time.monotonic()+5))!="ORIGINALFULLZOMBIES 1":raise RuntimeError("original full zombie compatibility view unavailable")
        if original_plant_lookup and worker.line(min(deadline,time.monotonic()+5))!="ORIGINALPLANTLOOKUP 1":raise RuntimeError("original plant layer lookup profile unavailable")
        if original_full_plants and worker.line(min(deadline,time.monotonic()+5))!="ORIGINALFULLPLANTS 1":raise RuntimeError("original full plant details compatibility unavailable")
        if original_zombie_extras and worker.line(min(deadline,time.monotonic()+5))!="ORIGINALZOMBIEEXTRAS 1":raise RuntimeError("original zombie extras compatibility unavailable")
        if scenario_start is not None:
            if worker.line(min(deadline,time.monotonic()+5))!=f"PRIVATEMODS {private_scenario}":raise RuntimeError("private scoped modifier intent was not authorized")
        if scenario_roster is not None:
            if worker.line(min(deadline,time.monotonic()+5))!=f"PRIVATEROACK {int(bool(scenario_types))} {int(bool(scenario_limits))}":raise RuntimeError("private C++ declaration no longer matches native scenario")
        if exact_roster_intent is not None and worker.line(min(deadline,time.monotonic()+5))!=exact_roster_intent:
            raise RuntimeError("script exact roster declaration differs from explicit host approval")
        if wavelength_intent:
            expected="PRIVATEWAVELENGTH "+" ".join(map(str,[len(wavelength_intent),*[v for pair in wavelength_intent for v in pair]]))
            if worker.line(min(deadline,time.monotonic()+5))!=expected:raise RuntimeError("script wavelength declaration differs from explicit private host approval")
        for enabled,tag in ((worker_hooks,"WORKERHOOKS 1"),(script_notices,"NOTICES 1"),(menu_start is not None,f"MENUSTART {menu_start}"),(menu_return,"MENURETURN 1"),(card_proof,"CARDPROOF 1"),(confirmed_card,"CONFIRMEDCARD 1"),(held_removal,"HELDREMOVAL 1")):
            if enabled and worker.line(min(deadline,time.monotonic()+5))!=tag:raise RuntimeError("requested script lifecycle profile unavailable")
        effects_ready=False;effect_cursor=0
        ash_requests={};ash_registered={};ash_delayed={};ash_delayed_used=set()
        cob_impacts_ready=False;cob_impact_cursor=0
        exact_armed=False
        def arm_exact():
            nonlocal exact_armed
            if not exact_sync or exact_armed:return
            while True:
                q=ask("sync","arm")
                if q.get("ok") and q.get("result")=="armed":break
                if q.get("error")!="sync-unavailable":raise RuntimeError(q)
                time.sleep(.05)
            exact_armed=True
            report(dict(kind="exact-sync-armed",native=q))
        if select_cards:
            if scenario_start is not None and not desired_deck:raise RuntimeError("private scenario requires explicit native deck intent")
            if desired_deck:
                arm_exact() # attach at first actual active tick, before ordinary Play
                if scenario_start is not None:
                    now=_fight_state(ask)
                    if now["phase"]!="chooser" or now["boardSession"]!=scenario_start["boardSession"] or now["round"]!=scenario_start["round"]:raise RuntimeError("private chooser changed")
                    native=_ok(ask("avz-debug-mods",now["epoch"],now["tick"],private_scenario))
                    if native.get("mask")!=private_scenario or native.get("epoch")!=now["epoch"] or native.get("tick")!=now["tick"]:raise RuntimeError("native scoped modifiers not confirmed")
                    if private_scenario&24 and (native.get("activePerformanceMask")!=(private_scenario&24) or native.get("performanceEvidence")!="offline-source-mapped"):
                        raise RuntimeError("native did not explicitly instantiate requested scoped optimization")
                    report(dict(kind="private-scenario-mods",mask=private_scenario,round=now["round"],native=native))
                if startup_sun is not None and _private_startup_sun(ask,scenario_start)!=startup_sun:
                    raise RuntimeError("private startup sun changed before native selection")
                report(dict(kind="deck-intent",seeds=list(desired_deck),interval=interval,ticket=ticket))
                # Older natural-port mode implicitly waited for a user to
                # handle native warnings. Keep that opt-in workflow, but do
                # not restart the whole deck selection or undo human changes.
                effective_warning_wait=deck_warning_wait or (min(300,max(0,deadline-time.monotonic())) if natural_roster_port else 0)
                confirmed=_native_deck(client,deadline,ticket,desired_deck,interval,effective_warning_wait,allow_deck_fill,report)
                if allow_deck_fill:desired_deck=tuple(confirmed["completedDeck"])
                report(dict(kind="deck-started",seeds=list(desired_deck),native=confirmed,ticket=ticket))
        extended=ready!="READY 1" and "frame.place-items" in cap.get("capabilities",[])
        seed_cd=ready in ("READY 3","READY 6","READY 7","READY 8","READY 9","READY 10","READY 11","READY 12","READY 13","READY 14","READY 15","READY 16","READY 17","READY 18","READY 19") and "frame.seed-cd" in cap.get("capabilities",[])
        details=ready in ("READY 4","READY 6","READY 7","READY 8","READY 9","READY 10","READY 11","READY 12","READY 13","READY 14","READY 15","READY 16","READY 17","READY 18","READY 19") and "frame.zombie-detail" in cap.get("capabilities",[])
        states=zombie_state
        arm_exact()
        coordinate_epoch=None;reported_hud_map=None
        # Each exact release is paced by the native monotonic clock; no backlog or catch-up.
        while count<max_frames:
            old=frames.frame
            frame_command="frame-public" if grid_cooldown and plant_reject else "frame-grid" if grid_cooldown else "frame-reject" if plant_reject else "frame"
            frame_command+= "-hp" if entity_health else ""
            if cob_cooldown or seed_cost or seed_base or cob_state:frame_command+="-cobs"
            if plant_geometry:frame_command+="-pg"
            if grid_centers:frame_command+="-gc"
            if visible_items:frame_command+="-drops"
            if wavelength_intent:
                reply=ask("avz-debug-wavelength-frame",frame_command,old["epoch"],old["tick"]) if old else ask("avz-debug-wavelength-frame",frame_command)
            elif scenario_start is not None and private_scenario&2:
                reply=ask("avz-debug-frame",frame_command,old["epoch"],old["tick"]) if old else ask("avz-debug-frame",frame_command)
            else:reply=ask(frame_command,old["epoch"],old["tick"]) if old else ask(frame_command)
            if fight_hooks and old and (not reply.get("ok") or reply.get("epoch")!=old["epoch"]):
                # The ordinary frame protocol's epoch also changes on pause.
                # A failed frame alone is never proof of fight departure.
                terminal=_fight_state(ask)
                reason=_departure(initial_fight,terminal)
                if reason is None:raise RuntimeError("battle observation interrupted without confirmed departure")
                for rid,(gid,verb) in list(pending.items()):
                    r=_ok(ask("ack",gid));res=r["result"]
                    if res=="pending":raise RuntimeError("confirmed exit has unresolved native action")
                    t=_int(r.get("observedTick",-1),-1,2**31-1)
                    acks.append((rid,res,t));del pending[rid];receipt_count+=1
                    report(dict(kind="ack",rid=rid,gameId=gid,op=verb,result=res,observedTick=t))
                for rid,res,t in acks:
                    if not isinstance(res,str) or not res or len(res)>64 or any(not (c.isascii() and (c.isalnum() or c in ":-")) for c in res):
                        raise ValueError("invalid native exit receipt")
                records=[f"EXIT {reason} {len(acks)}",*[f"R {rid} {res} {t}" for rid,res,t in acks]]
                if original_private_exit_observation:
                    proof=_private_terminal_observation(ask,initial_fight,terminal,reason)
                    records.append("PRIVATEEXIT "+" ".join(str(proof[k]) for k in ("boardSession","epoch","tick","round","wave","sun","flagsCompleted","reason","scene")))
                    report(dict(kind="private-terminal-observation",native=proof))
                records.append("END")
                end=min(deadline,time.monotonic()+5);worker.send(records,end)
                report(dict(kind="fight-exit",reason=reason,native=terminal,records=records))
                if worker.line(end)!="DONE":raise RuntimeError("fight exit hook did not finish")
                return result(frames=count,requests=issued,receipts=receipt_count,fightExit=reason)
            if not reply.get("ok"):
                if not old and reply.get("error") in ("inactive","not-playing"):time.sleep(min(.1,max(.01,poll_interval)));continue
                raise RuntimeError("live scene unavailable: "+str(reply)[:160])
            if exact_sync:
                status=_ok(ask("sync","status"))
                if not status.get("held") or status.get("epoch")!=reply.get("epoch") or status.get("tick")!=reply.get("tick"):
                    raise RuntimeError("native exact lease expired or frame no longer held")
            f=frames.apply(reply)
            if f is None:
                if verified_slots is not None:raise RuntimeError("verified slots cannot skip an unobserved held tick")
                if exact_sync:release_exact(status["epoch"],status["tick"],pace_milli)
                else:time.sleep(max(.001,poll_interval))
                continue
            if fight_hooks and old is None:
                initial_fight=_fight_state(ask)
                if not initial_fight["active"] or initial_fight["boardSession"] is None or initial_fight["epoch"]!=f["epoch"] or initial_fight["tick"]<f["tick"]:
                    raise RuntimeError("first active frame is not bound to the native fight")
                if _round_worker is not None and _round_worker.expected is not None and any(initial_fight[k]!=_round_worker.expected[k] for k in ("boardSession","mode","round")):
                    raise RuntimeError("persistent first frame not on approved next round")
                if _legacy_bound and any(initial_fight[k]!=legacy_start[k] for k in ("boardSession","round","mode")):
                    raise RuntimeError("legacy fight does not belong to the committed chooser")
                if survival_round and initial_fight["tick"]!=f["tick"]:raise RuntimeError("survival round not bound to held native tick")
                report(dict(kind="fight-enter",native=initial_fight))
            if preview_roster and old is None:
                r=_ok(ask("deckroster","verify",ticket))
                if r.get("result")!="bound" or r.get("ticket")!=ticket:
                    raise RuntimeError("roster not bound to this native board")
                report(dict(kind="preview-bound",ticket=ticket,epoch=f["epoch"]))
                if desired_deck:
                    actual=tuple(v["type"] for v in f["seeds"])
                    if actual!=desired_deck:raise RuntimeError("native active seed deck differs from explicit choice")
                    report(dict(kind="deck-confirmed",seeds=list(actual),epoch=f["epoch"]))
            # Read game acknowledgments without asking the trusted script to guess success.
            for rid,(gid,verb) in list(pending.items()):
                r=_ok(ask("ack",gid));res=r["result"]
                if res!="pending":
                    t=r.get("observedTick",-1);acks.append((rid,res,t));del pending[rid];receipt_count+=1
                    report(dict(kind="ack",rid=rid,gameId=gid,op=verb,result=res,observedTick=t))
            if verified_slots is not None:
                if pending:raise RuntimeError("previous held frame left mutation pending")
                verified_slots.begin(f)
            count+=1;report(dict(kind="frame",frame=f))
            # ACK polls occur after capture. Do not tell a script at tick N that an action at N+1
            # has already completed: atomically defer future receipts to a sufficiently recent frame.
            eligible=[r for r in acks if r[2]<=f["tick"]];acks=[r for r in acks if r[2]>f["tick"]]
            card_proofs=None
            if card_proof:
                card_proofs=[]
                visible={p["id"]:p for p in f["plants"]}
                for rid,res,t in eligible:
                    proof=identity_proofs.pop(rid,None)
                    if proof is None:continue
                    identity,row,col,dispatch_tick,expected=proof
                    if res!="planted" or t!=dispatch_tick:raise RuntimeError("card identity does not match native terminal receipt")
                    plant=visible.get(identity)
                    if plant and plant["row"]==row and plant["col"]==col and plant["type"]==expected:
                        card_proofs.append((rid,identity))
                        report(dict(kind="card-identity",rid=rid,identity=identity,tick=f["tick"],observedTick=t,row=row,col=col,type=expected))
            effect_rows=None
            if plant_effects:
                if not effects_ready:
                    enabled=_ok(ask("effects","enable-original" if original_ash_effects else "enable"))
                    if original_ash_effects and enabled.get("scope")!="original-fogless":raise RuntimeError("native original fogless effect observer not authorized")
                    if enabled.get("enabled") is not True or enabled.get("epoch")!=f["epoch"] or enabled.get("tick")!=f["tick"] or enabled.get("next")!=0:raise RuntimeError("native effect observer did not bind current held tick")
                    if original_ash_timing:
                        bound=_ok(ask("avz-debug-ash-timing","enable"))
                        if bound.get("enabled") is not True or bound.get("epoch")!=f["epoch"] or bound.get("tick")!=f["tick"]:
                            raise RuntimeError("native original ash timing not authorized")
                    effects_ready=True
                reply_effect=_ok(ask("effects","read",f["epoch"],effect_cursor))
                if reply_effect.get("epoch")!=f["epoch"] or reply_effect.get("tick")!=f["tick"]:raise RuntimeError("native effect observation not current")
                effect_rows=reply_effect.get("effects");next_seq=_int(reply_effect.get("next"),0,2**63-1)
                if type(effect_rows) is not list or len(effect_rows)>128 or next_seq!=effect_cursor+len(effect_rows):raise RuntimeError("native effect observer lost data")
                for e in effect_rows:
                    effect_cursor+=1
                    if (type(e) is not dict or _int(e["seq"],1,2**63-1)!=effect_cursor or _int(e["id"],0,2**31-1)<0 or
                        _int(e["type"],0,47) not in (2,14,15,20) or _int(e["row"],1,f["rows"])<1 or
                        _int(e["col"],1,9)<1 or _int(e["tick"],old["tick"] if old else 0,f["tick"])<0):raise ValueError("invalid native plant effect row")
                if effect_rows:report(dict(kind="plant-effects",tick=f["tick"],effects=effect_rows))
            key_codes=None;key_mouse=None
            if board_keys:
                if not keys_ready:
                    mode="enable-held" if board_key_press else "enable"
                    codes=[f"H{k}" if board_key_press and k in press_codes else k for k in subscribed_keys]
                    enabled=_ok(ask("boardkeys",mode+"-mouse" if board_mouse else mode,len(codes),*codes))
                    if board_key_press and enabled.get("held")!=list(press_codes):raise RuntimeError("typed key press binding not confirmed")
                    if enabled.get("enabled") is not True or enabled.get("epoch")!=f["epoch"] or enabled.get("tick")!=f["tick"] or enabled.get("next")!=0:raise RuntimeError("native board action key binding failed")
                    keys_ready=True
                native=_ok(ask("boardkeys","read",f["epoch"],key_cursor))
                if native.get("epoch")!=f["epoch"] or native.get("tick")!=f["tick"]:raise RuntimeError("native key observation not held")
                keys=native.get("keys")
                if type(keys) is not list or len(keys)>128 or _int(native.get("next"),0,2**63-1)!=key_cursor+len(keys):raise RuntimeError("native board key gap")
                observed=set();positions={}
                for e in keys:
                    key_cursor+=1
                    if type(e) is not dict or _int(e["seq"],1,2**63-1)!=key_cursor or _int(e["code"],48,90) not in subscribed_keys or _int(e["tick"],old["tick"] if old else 0,f["tick"])<0:raise ValueError("invalid native game action edge")
                    code=e["code"];observed.add(code)
                    if board_mouse:
                        row,col=e.get("row"),e.get("col100")
                        if row is None and col is None:pos=(-1,-1)
                        elif row is not None and col is not None:pos=(_int(row,1,f["rows"]),_int(col,50,949))
                        else:raise ValueError("partial native board key pointer")
                        if code in positions and positions[code]!=pos:raise RuntimeError("same-tick key contains distinct cursor positions")
                        positions[code]=pos
                key_codes=tuple(sorted(observed))
                if board_mouse:key_mouse=tuple((code,*positions[code]) for code in key_codes)
            if cob_impacts:
                if not cob_impacts_ready:
                    enabled=_ok(ask("cobimpacts","enable"))
                    if enabled.get("enabled") is not True or enabled.get("epoch")!=f["epoch"] or enabled.get("tick")!=f["tick"] or enabled.get("next")!=0:raise RuntimeError("native cannon impact observer did not bind held tick")
                    cob_impacts_ready=True
                r_impact=_ok(ask("cobimpacts","read",f["epoch"],cob_impact_cursor))
                if r_impact.get("epoch")!=f["epoch"] or r_impact.get("tick")!=f["tick"]:raise RuntimeError("native cannon impact observation is not current")
                impacts=r_impact.get("impacts");next_seq=_int(r_impact.get("next"),0,2**63-1)
                if type(impacts) is not list or len(impacts)>128 or next_seq!=cob_impact_cursor+len(impacts):raise RuntimeError("native cannon impact observer lost data")
                for e in impacts:
                    cob_impact_cursor+=1
                    if type(e) is not dict:raise ValueError("invalid native cannon impact row")
                    x=e["x"]
                    if (_int(e["seq"],1,2**63-1)!=cob_impact_cursor or _int(e["id"],0,2**31-1)<0 or
                        _int(e["row"],1,f["rows"])<1 or type(x) not in (int,float) or not math.isfinite(x) or not 0<=x<800 or
                        _int(e["age"],0,10000)<0 or _int(e["tick"],old["tick"] if old else 0,f["tick"])<0):
                        raise ValueError("invalid native cannon impact row")
                if impacts:report(dict(kind="cob-impacts",tick=f["tick"],impacts=impacts))
            private_wave=None
            if private_avz:
                raw=_ok(ask("avz-debug-read",f["epoch"],f["tick"]))
                if raw.get("profile")!="private-avz-local-v1" or raw.get("epoch")!=f["epoch"] or raw.get("tick")!=f["tick"] or raw.get("wave")!=f["wave"]:raise RuntimeError("stale private compatibility observation")
                rows=raw.get("rows")
                if type(rows) is not list or not 1<=len(rows)<=100 or f["wave"]>len(rows):raise ValueError("invalid private wave plan length")
                for row in rows:
                    if type(row) is not list or len(row)!=50:raise ValueError("invalid private wave row")
                    ended=False
                    for v in row:
                        _int(v,-1,32)
                        if ended and v!=-1:raise ValueError("invalid private wave sentinel tail")
                        if v==-1:ended=True
                private_wave=(_int(raw.get("refreshCountdown"),-1,2**31-1),rows)
            entity_rows=None
            if private_entities:
                raw=_ok(ask("avz-debug-entities",f["epoch"],f["tick"]))
                if raw.get("profile")!="private-avz-entities-v1" or raw.get("epoch")!=f["epoch"] or raw.get("tick")!=f["tick"]:raise RuntimeError("stale private entity frame")
                p,z=raw.get("plants"),raw.get("zombies")
                for rows in (p,z):
                    if type(rows) is not list or len(rows)>16384 or any(type(row) is not dict for row in rows):raise ValueError("private entity rows")
                    if len({row.get("id") for row in rows})!=len(rows):raise ValueError("duplicate private identity")
                if original_full_zombies and any(type(row.get("detail")) is not dict for row in z):raise ValueError("full original zombie view requires actual native detailed rows")
                entity_rows=(p,z)
            plant_details=None
            if original_full_plants:
                plant_details=_original_full_plants(_ok(ask("avz-debug-plantdetails",f["epoch"],f["tick"])),f,entity_rows[0])
            zombie_extras=None
            if original_zombie_extras:
                zombie_extras=_original_zombie_extras(_ok(ask("avz-debug-zombieextras",f["epoch"],f["tick"])),f,entity_rows[1])
            if verified_zombies is not None:
                verified_zombies.begin(f,entity_rows[1],zombie_extras,verified_slots.board)
            if original_lawn_coordinates:
                centers=_grid_centers(f)
                known=[(c,x-80*c) for _,c,present,x,_ in centers if present]
                offsets={x for _,x in known}
                if len({c for c,_ in known})<2 or len(offsets)!=1:raise ValueError("observed grid cannot establish original lawn coordinate origin")
                offset=next(iter(offsets))
                if not -4096<=offset<=4096:raise ValueError("original lawn origin out of range")
                if coordinate_epoch!=(f["epoch"],offset):
                    coordinate_epoch=(f["epoch"],offset);report(dict(kind="original-lawn-coordinate-origin",epoch=f["epoch"],tick=f["tick"],offset=offset,ordinaryWireUnchanged=True))
            full_grid=None
            if original_full_grid:
                full_grid=_original_full_grid(_ok(ask("avz-debug-grid",f["epoch"],f["tick"])),f)
            hud_map=None
            if original_lawn_hud:
                native_hud=_ok(ask("hud","original-map",f["epoch"],f["tick"]))
                hud_map=_original_hud_map(native_hud,f)
                if reported_hud_map!=hud_map:
                    reported_hud_map=hud_map;report(dict(kind="original-lawn-hud-map",native=native_hud))
            end=min(deadline,time.monotonic()+5);records=list(_encode(f,eligible,extended,seed_cd,details,grid_cooldown,visible_items=visible_items,zombie_state=states,zombie_geometry=zombie_geometry,plant_reject=plant_reject,entity_health=entity_health,cobs=cobs,cob_cooldown=cob_cooldown,cob_repair=cob_repair,plant_geometry=plant_geometry,plant_position=plant_position,grid_centers=grid_centers,seed_cost=seed_cost,seed_base=seed_base,effect_rows=effect_rows,cob_state=cob_state,cob_countdown=cob_countdown,round_value=(initial_fight["round"] if initial_fight["survival"] else -1) if survival_round else None,key_codes=key_codes,key_mouse=key_mouse,card_proofs=card_proofs,private_wave=private_wave,private_entities=entity_rows,original_hud_map=hud_map,original_full_grid=full_grid,original_zombie_extras=zombie_extras,original_plant_details=plant_details))
            worker.send(records,end)
            report(dict(kind="input-wire",records=records if not private_avz else [r for r in records if not r.startswith(("PW ","PRIVATEWAVE ","PRIVATEENTITY ","PE ","PZ ","PZH ","PZD ","PRIVATEGRID ","PGCEN ","PRIVATEZEXTRAS ","PZX ","PRIVATEPLANTS ","PPD "))]))
            batch=[];prefix_rows=[];hud_batch=[];pace_update=None;want_menu=False;seen_ops=0;removal_prefix_failed=False
            strict_read=_StrictHeldRead() if strict_author_legality else None
            if original_ash_timing:ash_requests={k:v for k,v in ash_requests.items() if f["tick"]-v[1]<=(240 if strict_slot_authority is not None else 3)}
            def flush_before_confirmed_card():
                # Preserve exact submission order, including an ordinary prior
                # shovel or card. Explicitly refuse scheduler/HUD/collector
                # prefixes rather than silently reorder those profiles.
                nonlocal issued,receipt_count
                immediate={"card","shovel","cardany","coffeeid"}
                if any(op not in immediate for _,op,_ in batch) or (verified_slots is None and (hud_batch or pace_update is not None)) or want_menu:
                    raise ValueError("unsupported mixed prefix before confirmed card")
                if any(op=="cardany" for _,op,_ in batch) and "card.alternatives" not in cap.get("capabilities",[]):
                    raise RuntimeError("native card alternatives unavailable")
                if any(op=="shovel" and len(argv)==4 for _,op,argv in batch) and "shovel.visible-identity" not in cap.get("capabilities",[]):raise RuntimeError("native identity shovel unavailable")
                if any(op=="coffeeid" for _,op,_ in batch) and "coffee.identity" not in cap.get("capabilities",[]):
                    raise RuntimeError("native identity coffee unavailable")
                for rid,op,argv in batch:
                    issued+=1
                    r=ask("sync","nowop",f["epoch"],f["tick"],op,*argv)
                    if r.get("ok"):
                        gid=_int(r.get("id"),1,2**63-1)
                        if r.get("epoch")!=f["epoch"] or r.get("scheduledTick")!=f["tick"]:
                            raise RuntimeError("confirmed prefix dispatch tick mismatch")
                        pending[rid]=(gid,op)
                        if strict_author_legality and original_ash_timing and op=="card" and argv[0] in (14,15):
                            ash_requests[rid]=(gid,f["tick"],argv[0],argv[1],argv[2])
                        report(dict(kind="queued",rid=rid,gameId=gid,op=op,tick=f["tick"],args=argv))
                    else:
                        # Any transport/protocol refusal is ambiguous for the
                        # ordering contract. No sync request or retry follows.
                        raise RuntimeError("confirmed prefix native dispatch refused: "+str(r)[:120])
                if verified_slots is not None and batch:
                    actual_acks=verified_slots.commit(f,list(batch),pending)
                    if verified_zombies is not None:verified_zombies.commit(f,actual_acks)
                prefix_rows.extend(batch);batch.clear()
            while True:
                line=worker.line(end)
                if line in ("DONE","END"):break
                if reload_cancelled:raise ValueError("worker emitted operation after reload cancellation")
                if line.startswith("RELOAD_CANCEL "):
                    words=line.split()
                    if reload_cancel_key is None or len(words)!=2 or _value(words[1],48,90)!=reload_cancel_key or reload_cancel_key not in (key_codes or ()) or reload_mode==0 or batch or prefix_rows or hud_batch or pace_update is not None or want_menu:
                        raise ValueError("unapproved or stale reload cancellation")
                    reload_cancelled=True;reload_mode=0
                    report(dict(kind="reload-cancel",key=reload_cancel_key,tick=f["tick"],epoch=f["epoch"]))
                    continue
                if line=="MENU_RETURN":
                    if not menu_return or want_menu:raise ValueError("unapproved menu return")
                    want_menu=True;continue
                if line.startswith("PACE "):
                    if not script_pace or pace_update is not None:raise ValueError("script pace disabled or duplicate request")
                    pace_update=pace_value(line,"PACE");continue
                if line.startswith("WAVELENGTH "):
                    if not wavelength_intent:raise ValueError("private wavelength disabled")
                    words=line.split()
                    if len(words)!=3:raise ValueError("invalid wavelength request")
                    wave,length=_value(words[1],1,99),_value(words[2],601,5245)
                    if (wave,length) not in wavelength_intent or wave in wavelength_applied or f["wave"]!=wave or f.get("waveStart")!=f["tick"]-1:
                        raise RuntimeError("unapproved or stale native wavelength operation")
                    r=_ok(ask("avz-debug-wavelength",f["epoch"],f["tick"],wave,length))
                    flag=wave%10==9;expected=length-(745 if flag else 0)-1
                    if r.get("epoch")!=f["epoch"] or r.get("tick")!=f["tick"] or r.get("wave")!=wave or r.get("length")!=length or r.get("flag") is not flag or r.get("countdown")!=expected:
                        raise RuntimeError("native wavelength acknowledgement mismatch")
                    wavelength_applied.add(wave)
                    worker.send([f"WAVELENGTH_RESULT {f['tick']} {wave} {length} {expected}"],end)
                    report(dict(kind="private-wavelength",wave=wave,length=length,tick=f["tick"],native=r))
                    continue
                if line.startswith("MOTION "):
                    if not private_entities:raise ValueError("private motion disabled")
                    words=line.split()
                    if len(words)!=3:raise ValueError("private motion request")
                    identity,horizon=_value(words[1],0,2**31-1),_value(words[2],1,820)
                    r=ask("avz-debug-estimate",f["epoch"],f["tick"],identity,horizon)
                    if not r.get("ok"):
                        worker.send([f"MOTION_RESULT {f['tick']} {identity} 0"],end)
                        report(dict(kind="private-motion-refused",tick=f["tick"],id=identity,result=r));continue
                    if r.get("profile")!="private-avz-motion-assumption-v1" or r.get("epoch")!=f["epoch"] or r.get("tick")!=f["tick"] or r.get("id")!=identity or r.get("assumption")!="unobstructed-unchilled-stable-ground-animation":raise RuntimeError("invalid motion proof")
                    path=r.get("path")
                    if type(path) is not list or len(path)!=horizon+1 or any(type(v) not in (int,float) or not math.isfinite(v) or abs(v)>100000 for v in path):raise ValueError("invalid motion path")
                    worker.send([f"MOTION_RESULT {f['tick']} {identity} {len(path)}"]+["MX "+format(v,'.9g') for v in path],end)
                    report(dict(kind="private-motion-estimate",tick=f["tick"],id=identity,horizon=horizon))
                    continue
                if line.startswith("MAID "):
                    if not private_maid:raise ValueError("private maid disabled")
                    words=line.split()
                    if len(words)!=2:raise ValueError("invalid private maid request")
                    mode=_value(words[1],0,3)
                    r=_ok(ask("avz-debug-maid",f["epoch"],f["tick"],mode))
                    if r.get("epoch")!=f["epoch"] or r.get("tick")!=f["tick"] or r.get("mode")!=mode:raise RuntimeError("native private maid acknowledgement mismatch")
                    worker.send([f"MAID_RESULT {f['tick']} {mode}"],end)
                    report(dict(kind="private-maid",tick=f["tick"],mode=mode))
                    continue
                if line.startswith("HISTORY "):
                    if private_history is None:raise ValueError("private history disabled")
                    words=line.split()
                    if len(words)>=2 and words[1] in ("show","play","step","pauseplay","resumeplay","stopplay") and (batch or prefix_rows or pending or seen_ops or hud_batch or pace_update is not None or want_menu):
                        raise RuntimeError("historical viewing requires all prior native actions acknowledged and no same-frame action")
                    ok,start_idx,end_idx=private_history.command(ask,f,words)
                    worker.send([f"HIST_RESULT {words[1]} {f['tick']} {ok} {start_idx} {end_idx}"],end)
                    report(dict(kind="private-history",op=words[1],tick=f["tick"],start=start_idx,end=end_idx,ok=bool(ok)))
                    continue
                if line.startswith("ASH_OBSERVE_CLOCK "):
                    if verified_slots is not None and batch:flush_before_confirmed_card()
                    if not (strict_author_legality and original_ash_timing and not want_menu) or batch:
                        raise RuntimeError("strict same-tick ash query not authorized or ordered")
                    worker.send([_strict_ash_clock(ask,f["epoch"],f["tick"],line,certified_slots=verified_slots.certified() if verified_slots is not None else None)],end)
                    continue
                if line.startswith(("ASH_DELAYED_REGISTER ","ASH_DELAYED_RESOLVE ")):
                    if not (strict_author_legality and original_ash_timing and verified_slots is not None) or want_menu:
                        raise ValueError("delayed ash requires reviewed single-board original slot authority")
                    words=line.split()
                    if len(words)!=7:raise ValueError("malformed delayed ash observation")
                    tag=words[0];rid=_value(words[1],1,2**63-1);typ=_value(words[2],14,15)
                    row=_value(words[3],1,f["rows"]);col=_value(words[4],1,9);identity=_value(words[5],0,2**31-1);target=_value(words[6],1,2**31-1)
                    if batch:flush_before_confirmed_card()
                    if batch:raise RuntimeError("delayed ash observation cannot overtake pending actions")
                    if tag=="ASH_DELAYED_REGISTER":
                        proof=ash_requests.get(rid)
                        if proof is None or rid in ash_delayed_used or len(ash_delayed)>=16 or len(ash_delayed_used)>=4096:
                            raise RuntimeError("delayed ash lacks unique original receipt")
                        gid,dispatch,card_type,card_row,card_col=proof
                        if (typ,row,col)!=(card_type,card_row,card_col) or not 3<f["tick"]-dispatch<=120 or target!=f["tick"]+100:
                            raise RuntimeError("delayed ash registration identity or age mismatch")
                        ack=_ok(ask("ack",gid))
                        if ack.get("result")!="planted" or ack.get("observedTick")!=dispatch:
                            raise RuntimeError("delayed ash lacks terminal native planted ACK")
                        _held_remove_state(ask,f["epoch"],f["tick"])
                        certified=verified_slots.certified()
                        if certified.get("complete") is not True or (certified.get("epoch"),certified.get("tick"))!=(f["epoch"],f["tick"]):
                            raise RuntimeError("delayed ash stale slot authority")
                        owners=[e for e in certified["entries"] if e[2]==typ and e[0]==identity]
                        if len(owners)!=1 or (owners[0][0],owners[0][3],owners[0][4])!=(identity,row,col):
                            raise RuntimeError("delayed ash registration ambiguous typed slot")
                        native=_ok(ask("avz-debug-ash-timing","register-delayed",f["epoch"],f["tick"],typ,row,col,identity,target))
                        if (native.get("epoch"),native.get("tick"),native.get("type"),native.get("row"),native.get("col"),native.get("id"),native.get("target"),native.get("status"),native.get("proofTick"))!=(f["epoch"],f["tick"],typ,row,col,identity,target,"registered",dispatch):
                            raise RuntimeError("delayed ash native source proof mismatch")
                        ash_delayed[rid]=(f["epoch"],typ,row,col,identity,target)
                        ash_delayed_used.add(rid)
                        status,out_id,count,after="registered-observation",identity,-1,-1
                    else:
                        if ash_delayed.get(rid)!=(f["epoch"],typ,row,col,identity,target) or f["tick"]!=target-10:
                            raise RuntimeError("delayed ash stale or mismatched resolution")
                        status,out_id,count,after,native=_delayed_ash_resolution(ask,f["epoch"],f["tick"],typ,row,col,identity,target,certified_slots=verified_slots.certified(),ash_requests=ash_requests)
                        del ash_delayed[rid]
                    report(dict(kind="delayed-ash-observation",command=tag,request=rid,epoch=f["epoch"],tick=f["tick"],target=target,status=status,selectedId=out_id,before=count,after=after,timerWrite=status=="corrected",native=native))
                    worker.send([f"ASH_DELAYED_RESULT {f['epoch']} {f['tick']} {rid} {status} {out_id} {count} {after}"],end)
                    continue
                if line.startswith(("ASH_TIMING_REGISTER ","ASH_TIMING_REGISTER_SAME ","ASH_TIMING_APPLY ","ASH_TIMING_APPLY_UNIQUE ")):
                    if not original_ash_timing or want_menu:raise ValueError("original ash timing not explicitly authorized")
                    words=line.split()
                    if len(words)!=7:raise ValueError("malformed original ash timing request")
                    tag=words[0];rid=_value(words[1],1,2**63-1);typ=_value(words[2],14,15)
                    row=_value(words[3],1,f["rows"]);col=_value(words[4],1,9)
                    identity=_value(words[5],0,2**31-1);target=_value(words[6],1,2**31-1)
                    # Do not reorder same-cell mutation relative to this strict
                    # private callback. The normal queued operation path stays unchanged.
                    if any((verb=="card" and argv[1:3]==[row,col]) or
                           (verb=="shovel" and argv[:2]==[row,col]) for _,verb,argv in batch):
                        raise ValueError("same-cell operation precedes original ash timing request")
                    if tag in ("ASH_TIMING_REGISTER","ASH_TIMING_REGISTER_SAME"):
                        same=tag=="ASH_TIMING_REGISTER_SAME"
                        if same and not strict_author_legality:raise RuntimeError("same-frame registration requires strict original profile")
                        proof=ash_requests.get(rid)
                        if proof is None or rid in ash_registered or len(ash_registered)>=16:
                            raise RuntimeError("original ash registration lacks unique recent card proof")
                        gid,dispatch,card_type,card_row,card_col=proof
                        if (typ,row,col)!=(card_type,card_row,card_col) or not 1<=f["tick"]-dispatch<=3 or target!=(dispatch+100 if same else f["tick"]+100) or (same and f["tick"]!=dispatch+1):
                            raise RuntimeError("original ash registration mismatches actual recent placement")
                        ack=_ok(ask("ack",gid))
                        if ack.get("result")!="planted" or ack.get("observedTick")!=dispatch:
                            raise RuntimeError("original ash registration lacks terminal native planted ACK")
                        owners=[p for p in f["plants"] if (p["type"],p["row"],p["col"])==(typ,row,col)]
                        if len(owners)!=1 or owners[0]["id"]!=identity or owners[0]["asleep"] or owners[0]["hp"]<=0:
                            raise RuntimeError("original ash registration lacks actual current owner identity")
                        command="register-same" if same else "register"
                    else:
                        if ash_registered.get(rid)!=(typ,row,col,identity,target) or f["tick"]!=target-10:
                            raise RuntimeError("original ash correction has stale or mismatched registration")
                        if tag=="ASH_TIMING_APPLY_UNIQUE":
                            if verified_slots is not None and batch:flush_before_confirmed_card()
                            if batch:raise RuntimeError("strict ash selection cannot overtake pending operations")
                            _strict_ash_owner(ask,f["epoch"],f["tick"],typ,row,col,identity,target,certified_slots=verified_slots.certified() if verified_slots is not None else None)
                        elif strict_author_legality:
                            raise RuntimeError("strict ash requires current state-2 selector")
                        command="apply"
                    native=_ok(ask("avz-debug-ash-timing",command,f["epoch"],f["tick"],typ,row,col,identity,target))
                    if (native.get("epoch"),native.get("tick"),native.get("type"),native.get("row"),native.get("col"),native.get("id"),native.get("target"))!=(f["epoch"],f["tick"],typ,row,col,identity,target):
                        raise RuntimeError("native original ash timing identity acknowledgement mismatch")
                    status=native.get("status")
                    if command in ("register","register-same"):
                        if status!="registered":raise RuntimeError("native ash registration refused")
                        before=after=_int(native.get("countdown"),95,100)
                        ash_registered[rid]=(typ,row,col,identity,target)
                    else:
                        before,after=_int(native.get("before"),0,10000),_int(native.get("after"),0,10000)
                        if status=="corrected":
                            if not 7<=before<=13 or after!=10:raise RuntimeError("invalid native original ash correction")
                        elif status=="outside-tolerance":
                            if 7<=before<=13 or before!=after:raise RuntimeError("native ash refusal changed countdown")
                        else:raise RuntimeError("unknown native ash correction status")
                        del ash_registered[rid]
                    report(dict(kind="original-ash-timing",request=rid,command=command,native=native))
                    worker.send([f"ASH_TIMING_RESULT {f['tick']} {rid} {status} {before} {after}"],end)
                    continue
                if line.startswith("SYNC_REMOVE "):
                    if not held_removal or seen_ops>=16 or len(batch)+len(pending)>=64:
                        raise ValueError("held removal disabled or frame capacity")
                    words=line.split()
                    if len(words)<6:raise ValueError("invalid held removal wire")
                    rid=_value(words[1],1,2**63-1);row=_value(words[2],1,f["rows"]);col=_value(words[3],1,9)
                    n=_value(words[4],1,32)
                    if rid!=last+1 or len(words)!=5+n:raise ValueError("held removal candidate identity/length mismatch")
                    priorities=[-1 if v=="-1" else _value(v,0,47) for v in words[5:]]
                    seen_ops+=1
                    if pending or hud_batch or pace_update is not None or want_menu or any(op not in ("card","shovel","cardany","coffeeid") for _,op,_ in batch):
                        raise RuntimeError("unsupported pending or mixed prefix before held removal")
                    if any(op=="cardany" for _,op,_ in batch) and "card.alternatives" not in cap.get("capabilities",[]):raise RuntimeError("native card alternatives unavailable")
                    if any(op=="coffeeid" for _,op,_ in batch) and "coffee.identity" not in cap.get("capabilities",[]):raise RuntimeError("native identity coffee unavailable")
                    for oldrid,op,argv in batch:
                        gid,v=_held_remove_op(ask,f["epoch"],f["tick"],op,argv)
                        issued+=1;receipt_count+=1;acks.append((oldrid,v,f["tick"]))
                        report(dict(kind="queued",rid=oldrid,gameId=gid,op=op,tick=f["tick"],args=argv))
                        report(dict(kind="ack",rid=oldrid,gameId=gid,op=op,result=v,observedTick=f["tick"]))
                        if v!=("shoveled" if op=="shovel" else "planted"):removal_prefix_failed=True
                    prefix_rows.extend(batch);batch.clear()
                    status,typ,identity=("prefix-failed",-1,-1) if removal_prefix_failed else _held_remove_target(ask,f["epoch"],f["tick"],row,col,priorities)
                    v="none"
                    if status=="target":
                        gid,v=_held_remove_op(ask,f["epoch"],f["tick"],"shovel",[row,col,typ,identity])
                        last=rid;issued+=1;receipt_count+=1;status="dispatched"
                        report(dict(kind="queued",rid=rid,gameId=gid,op="shovel",tick=f["tick"],args=[row,col,typ,identity]))
                        report(dict(kind="ack",rid=rid,gameId=gid,op="held-removal",result=v,observedTick=f["tick"]))
                        # A failed live shovel must not become a successful prefix for another removal.
                        if v!="shoveled":removal_prefix_failed=True
                    report(dict(kind="held-removal",tick=f["tick"],row=row,col=col,status=status,type=typ,identity=identity,requestId=rid if status=="dispatched" else None,result=v if status=="dispatched" else None))
                    worker.send([f"SYNC_REMOVE_RESULT {rid} {f['tick']} {status} {typ} {identity} {v}"],end)
                    continue
                if line.startswith(("SYNC_CARD ","SYNC_PLANT ")):
                    if not confirmed_card or seen_ops>=16 or len(batch)+len(pending)>=64:
                        raise ValueError("confirmed card disabled or frame capacity")
                    words=line.split()
                    if len(words)!=5:raise ValueError("invalid confirmed card wire")
                    rid,op,argv=_operation("OP "+words[1]+" card "+" ".join(words[2:]),last)
                    last=rid;seen_ops+=1
                    flush_before_confirmed_card()
                    plant_req=words[0]=="SYNC_PLANT"
                    if plant_req:
                        gid,value,view=_held_card_result(ask,f["epoch"],f["tick"],argv,want_view=True)
                        if view is not None:
                            raw=argv[0]
                            if raw>=101:raw=next((s["type"] for s in f["seeds"] if s["slot"]==raw-100),-1)
                            if view[1]!=(48 if raw>=48 else raw):raise RuntimeError("native confirmed plant type mismatch")
                        payload=" ".join(map(str,view)) if view is not None else "none"
                        report(dict(kind="confirmed-plant",rid=rid,tick=f["tick"],row=argv[1],col=argv[2],result=value,plant=view))
                    else:gid,value=_held_card_result(ask,f["epoch"],f["tick"],argv)
                    issued+=1;receipt_count+=1
                    report(dict(kind="confirmed-card",rid=rid,gameId=gid,args=argv,tick=f["tick"],result=value,heldTick=True))
                    report(dict(kind="ack",rid=rid,gameId=gid,op="confirmed-card",result=value,observedTick=f["tick"]))
                    worker.send([f"SYNC_PLANT_RESULT {rid} {f['tick']} {value} {payload}" if plant_req else f"SYNC_CARD_RESULT {rid} {f['tick']} {value}"],end)
                    continue
                if line.startswith("FRESH_ZOMBIE_SLOTS "):
                    if verified_zombies is None:raise RuntimeError("original zombie slots require native authority")
                    if batch:flush_before_confirmed_card()
                    worker.send(verified_zombies.read(line),end)
                    continue
                if line.startswith(("FRESH_LEGALITY ","FRESH_PLANTS ","FRESH_PLANT_SLOTS ")):
                    if verified_slots is not None:
                        if batch:flush_before_confirmed_card()
                        worker.send(verified_slots.read(line),end)
                        continue
                    if line.startswith("FRESH_PLANT_SLOTS "):raise RuntimeError("original slots require native authority")
                    if strict_read is None:raise ValueError("strict fresh read not authorized")
                    n=len(batch)
                    values=strict_read.request(line,ask,f,last,batch,pending,flush_before_confirmed_card)
                    worker.send(values,end)
                    report(dict(kind="strict-native-plants" if line.startswith("FRESH_PLANTS ") else "strict-native-legality",tick=f["tick"],last=last,actions=n))
                    continue
                if line.startswith("HUD "):
                    if not script_hud or len(hud_batch)>=16:raise ValueError("HUD disabled or frame capacity")
                    hud_batch.append(_hud_record(line));continue
                if seen_ops>=16 or len(batch)+len(pending)>=64:raise ValueError("native command capacity exceeded")
                rid,op,argv=_operation(line,last)
                if verified_slots is not None and op not in ("card","shovel","cardany","coffeeid","collectcfg"):
                    raise ValueError("unsupported verified slot mutation path")
                last=rid;seen_ops+=1;batch.append((rid,op,argv))
            if any(op=="cardany" for _,op,_ in batch) and "card.alternatives" not in cap.get("capabilities",[]):
                raise RuntimeError("game lacks native card.alternatives")
            for shape in hud_batch:
                accepted=_ok(ask("hud",shape[0],f["epoch"],f["tick"],*shape[1:]))
                if accepted.get("result")!="hud-accepted":raise RuntimeError("native script HUD refused")
                report(dict(kind="hud-accepted",shape=shape,native=accepted))
            if line=="DONE":
                report(dict(kind="output-wire",records=["DONE"]))
                if batch or pending or acks:raise RuntimeError("native client stopped with actions outstanding")
                if want_menu:
                    if exact_sync:_ok(ask("sync","end"))
                    if collector_supported:_ok(ask("autocollect","config",0,10,63))
                    status=_return_native_menu(ask,deadline,menu_wait,report)
                    return result(frames=count,requests=issued,receipts=receipt_count,menuReturn=status)
                return result(frames=count,requests=issued,receipts=receipt_count)
            if want_menu:raise RuntimeError("menu return must terminate worker")
            report(dict(kind="output-wire",records=["OP "+str(rid)+" "+op+" "+" ".join(map(str,args)) for rid,op,args in prefix_rows+batch]+["END"]))
            # Explicit OFF applies before dispatch; enabling waits until after
            # ordinary requests are queued, so the collector cannot preempt them.
            configs=[(rid,args) for rid,op,args in batch if op=="collectcfg"]
            if len(configs)>1:raise ValueError("multiple collector configurations for one observed frame")
            def configure(rid,args):
                nonlocal collector_configured,issued,receipt_count
                if not collector_supported or (args[2]&~63 and not extended_collector):raise RuntimeError("game lacks requested automatic collection support")
                r=_ok(ask("autocollect","config",*args))
                if r.get("result")!="configured" or (r.get("enabled"),r.get("interval"),r.get("mask"))!=tuple(args):
                    raise RuntimeError(r)
                collector_configured=True
                if rid is not None:
                    issued+=1;receipt_count+=1
                    # Server confirmed settings only, not a pickup or action tick.
                    acks.append((rid,"configured",-1))
                    report(dict(kind="ack",rid=rid,op="collectcfg",result="configured",observedTick=-1))
            if configs and configs[0][1][0]==0:configure(*configs[0])
            for rid,op,args in batch:
                if op=="collectcfg":continue
                if op=="shovel" and len(args)==4 and "shovel.visible-identity" not in cap.get("capabilities",[]):raise RuntimeError("native identity shovel unavailable")
                if op=="coffeeid" and "coffee.identity" not in cap.get("capabilities",[]):raise RuntimeError("native identity coffee unavailable")
                issued+=1
                if op in ("rawcob","rawrecover","wavecob","roofcob","roofrecover","cobshovel") and not cobs:raise RuntimeError("cannon actions require --cobs")
                if op in ("roofcob","roofrecover"):
                    if "cob.tick-bound" not in cap.get("capabilities",[]):raise RuntimeError("native exact roof timing unavailable")
                    if args[0]<=f["tick"] or args[0]-f["tick"]>3000:raise ValueError("roof deadline outside current observation")
                    r=ask("tickop",f["epoch"],0,args[0],"rawrecover" if op=="roofrecover" else "rawcobid",*args[1:])
                elif op=="cobshovel":
                    if "cob.safe-shovel" not in cap.get("capabilities",[]):raise RuntimeError("native safe cannon shovel unavailable")
                    r=ask("sync","nowop",f["epoch"],f["tick"],"cobshovel",*args) if exact_sync else ask("nowop",f["epoch"],f["tick"],32,"cobshovel",*args)
                elif op=="wavecob":r=ask("waveop",f["epoch"],args[0],args[1],"rawcob",*args[2:])
                elif op=="wavecard":
                    if not {"card.wave.nonnegative","wave.committed-lead"}<=set(cap.get("capabilities",[])):
                        raise RuntimeError("game lacks native wave scheduling")
                    r=ask("waveop",f["epoch"],args[0],args[1],"card",*args[2:])
                elif card_proof and op=="card":
                    r=ask("sync","cardproof",f["epoch"],f["tick"],op,*args)
                    if r.get("ok"):
                        if "plantIdentity" not in r:raise RuntimeError("native card identity declaration missing")
                        if r["plantIdentity"] is not None:
                            raw=args[0]
                            if 101<=raw<=110:
                                seed=next((q["type"] for q in f["seeds"] if q["slot"]==raw-100),None)
                                if seed is None:raise RuntimeError("identity seed slot unavailable")
                                raw=seed
                            expected=48 if raw>=48 else raw
                            identity_proofs[rid]=(_int(r["plantIdentity"],0,2**31-1),args[1],args[2],f["tick"],expected)
                else:r=ask("sync","nowop",f["epoch"],f["tick"],op,*args) if exact_sync else ask("nowop",f["epoch"],f["tick"],32,op,*args)
                if r.get("ok"):
                    gid=_int(r["id"],1,2**63-1);pending[rid]=(gid,op)
                    if original_ash_timing and op=="card" and args[0] in (14,15):
                        ash_requests[rid]=(gid,f["tick"],args[0],args[1],args[2])
                    report(dict(kind="queued",rid=rid,gameId=gid,op=op,tick=f["tick"],args=args))
                else:
                    if verified_slots is not None:raise RuntimeError("verified slot dispatch without native terminal action identity")
                    err=r.get("error","game-rejected");acks.append((rid,err,-1));receipt_count+=1
                    report(dict(kind="ack",rid=rid,op=op,result=err,observedTick=-1))
            if verified_slots is not None:
                new=[item for item in batch if item[1]!="collectcfg"]
                if new:
                    actual_acks=verified_slots.commit(f,new,pending)
                    if verified_zombies is not None:verified_zombies.commit(f,actual_acks)
            if configs and configs[0][1][0]==1:configure(*configs[0])
            elif not collector_configured and collector_supported:configure(None,[1,10,(63|(1<<16)|(1<<22)) if extended_collector else 63])
            if exact_sync:
                if script_pace:
                    if pace_update is not None:
                        pace_milli=1000 if recording_pace_1x else pace_update
                        report(dict(kind="script-pace",tick=f["tick"],milli=pace_milli,hostOnly=not native_pacing,nativeClock=True,requestedMilli=pace_update) if recording_pace_1x else dict(kind="script-pace",tick=f["tick"],milli=pace_milli,hostOnly=True,nativeClock=True))
                # Native monotonic scheduling enforces the requested host
                # ceiling without sleeping inside the game thread or doubling
                # the delay in Python. Every actual step is still one tick.
                if verified_zombies is not None:verified_zombies.before_release()
                if verified_slots is not None:verified_slots.before_release()
                release_exact(f["epoch"],f["tick"],pace_milli)
            else:time.sleep(max(.001,poll_interval))
        raise TimeoutError("observed frame limit reached before native DONE")
    finally:
        if perf is not None:
            try:
                with open(perf_path,"x",encoding="ascii") as timing:
                    timing.write("kind,start_ns,stop_ns\n")
                    timing.writelines(f"{k},{a},{b}\n" for k,a,b in perf)
            except (OSError,ValueError) as exc:print("Exact host timing evidence not saved:",type(exc).__name__,file=sys.stderr)
        if board_keys:
            try:client.ask("boardkeys","disable",timeout=2)
            except Exception:pass
        if cob_impacts:
            try:client.ask("cobimpacts","disable",timeout=2)
            except Exception:pass
        if plant_effects:
            try:client.ask("effects","disable",timeout=2)
            except Exception:pass
        if script_hud:
            try:
                native=client.ask("hud","status",timeout=2)
                report(dict(kind="hud-status",native=native))
                client.ask("hud","disable",timeout=2)
            except Exception:pass
        if exact_sync:
            try:client.ask("sync","end",timeout=2)
            except Exception:pass
        if collector_supported:
            try:client.ask("autocollect","config",0,10,63,timeout=2)
            except Exception:pass
        if private_history is not None:
            private_history.active=False;private_history.playing=False;private_history.paused=False;private_history.play_index=None
        if _round_worker is None:
            pre=worker.proc.poll()
            if worker_diagnostics is not None and pre is None:
                try:pre=worker.proc.wait(.5)
                except subprocess.TimeoutExpired:pass
            worker.close()
            if worker_diagnostics is not None:
                report(dict(kind="worker-exit",pid=worker.proc.pid,beforeCleanup=pre,afterCleanup=worker.proc.poll(),stderr=str(worker.stderr_path),cleanupTerminated=pre is None))

def _reload_transition(initial,now,mode,departed=False):
    """Read-only gate, never infer reload from a pause or protocol epoch."""
    if mode not in (1,2):return "disabled"
    phase=now.get("phase")
    if phase not in ("no-board","lost","chooser","transition","playing","intro","inactive"):
        raise RuntimeError("invalid native reload phase")
    _int(now.get("wave"),0,2**31-1)
    if phase=="chooser" and (now.get("active") is not False or not now["survival"]):
        raise RuntimeError("ambiguous native chooser")
    if phase=="lost" or now.get("fightEnd")=="lost":return "lost"
    if now.get("boardSession") is None:return "departed"
    if now["boardSession"]!=initial["boardSession"]:
        return "ready" if now.get("phase")=="chooser" and now.get("wave")==0 else "wait"
    if departed:raise RuntimeError("departed native board identity reappeared")
    if now["mode"]!=initial["mode"] or now["survival"]!=initial["survival"]:
        raise RuntimeError("ambiguous reload board identity")
    if now["survival"]:
        delta=now["round"]-initial["round"]
        if delta<0 or (mode==2 and delta>1):raise RuntimeError("skipped or regressed native round")
        if mode==2 and delta==1 and phase=="playing":raise RuntimeError("next native chooser missed")
        if delta==1 and mode==2 and now.get("phase")=="chooser" and now.get("wave")==0:return "ready"
    return "wait"

def run_reloading(client,trusted_exe,timeout=180,poll_interval=.025,max_rounds=2,*,before_round=None,persist_rounds=False,**options):
    if options.get("random_roster_list") and not (options.get("legacy_exact_roster") and options.get("background") and options.get("exact_sync") and options.get("preview_roster") and options.get("select_cards") and options.get("fight_hooks")):
        raise ValueError("random roster list continuation requires dedicated ordinary native exact chooser")
    if type(persist_rounds) is not bool:raise ValueError("invalid persistent-worker option")
    if persist_rounds and (options.get("private_avz") or options.get("file_log_root") is not None or options.get("menu_start") is not None or options.get("menu_return")):
        raise ValueError("persistent workers support ordinary same-board fights only, without menus/private/file-log profiles")
    session=_RoundWorker() if persist_rounds else None
    normal=False
    try:
        result=_run_rounds(client,trusted_exe,timeout,poll_interval,max_rounds,before_round,session,options)
        normal=True
        return result
    finally:
        if session is not None:session.close(normal)

def _run_rounds(client,trusted_exe,timeout,poll_interval,max_rounds,before_round,session,options):
    """Finite supervised same-process reload; only the normal native chooser.
    New worker has fresh C++ globals. No memory reinjection or automatic game restart.
    before_round is harness-only trusted native chooser input, not script code.
    """
    if type(max_rounds) is not int or not 1<=max_rounds<=20:raise ValueError("max-rounds must be 1..20")
    if not options.get("fight_hooks") or options.get("active_script"):raise ValueError("reload requires fight hooks and registration")
    end=time.monotonic()+timeout
    def remaining():
        t=end-time.monotonic()
        if t<=0:raise TimeoutError("finite reload observation deadline")
        return t
    def ask(*args):return client.ask(*args,timeout=min(60,remaining()))
    legacy=options.get("legacy_exact_roster",False)
    runs=[];expected=None
    for index in range(max_rounds):
        if before_round:before_round(index,expected)
        scope={"_legacy_bound":max_rounds,"_legacy_expected":expected} if legacy else {}
        if session is not None:
            session.expected=expected
            scope["_round_worker"]=session
        summary=run_live(client,trusted_exe,remaining(),poll_interval,reload_metadata=True,**scope,**options)
        initial=summary["initialFight"];mode=summary["reloadMode"]
        if initial is None:raise RuntimeError("reload worker did not enter a native fight")
        if expected is not None and (initial["boardSession"],initial["round"])!=(expected["boardSession"],expected["round"]):
            raise RuntimeError("worker entered an unexpected board or round")
        runs.append(summary)
        if (legacy or session is not None) and mode==2 and not summary.get("reloadCancelled") and summary.get("fightExit") not in ("lost","survival-transition"):
            return dict(runs=runs,stopped="worker-stopped-before-terminal")
        if mode==0 or summary.get("fightExit")=="lost" or index+1==max_rounds:break
        if legacy or session is not None:
            if mode!=2:return dict(runs=runs,stopped="script-mode-not-same-board")
        departed=False
        while True:
            now=_fight_state(ask)
            if (legacy or session is not None) and now["boardSession"]!=initial["boardSession"]:raise RuntimeError("legacy reload board departed")
            decision=_reload_transition(initial,now,mode,departed)
            if decision=="lost":return dict(runs=runs,stopped="lost")
            if decision=="departed":departed=True
            if decision=="ready":
                expected=dict(now,lastTicket=summary["legacyTicketAfter"]) if legacy else now
                if options.get("random_roster_list"):expected["randomField"]=summary["randomField"]
                break
            time.sleep(min(.1,max(.01,poll_interval)))
    return dict(runs=runs,stopped="close-key" if runs[-1].get("reloadCancelled") else "lost" if runs[-1].get("fightExit")=="lost" else "script-mode-none" if runs[-1]["reloadMode"]==0 else "round-budget")

def main():
    p=argparse.ArgumentParser(description="Run a trusted AvZ2 native script against opt-in PvZ NEXT. Not a sandbox.")
    p.add_argument("--game",required=True); p.add_argument("--saves",required=True)
    p.add_argument("--trusted-script",required=True,help="Path to YOUR compiled and reviewed local executable, not downloaded scripts")
    p.add_argument("--timeout",type=float,default=300);p.add_argument("--poll",type=float,default=.025)
    p.add_argument("--max-frames",type=int,default=10000,help="finite native frame budget; exact lease supports up to 120000 active updates")
    p.add_argument("--record",help="Optional NEW visible-only decision tape for offline replay; never overwrite a file")
    p.add_argument("--random-roster-list",action="store_true",help="explicit ordinary same-board native exact-roster per-round field observation")
    p.add_argument("--preview-roster",action="store_true",help="wait for the native pool/fog survival seed chooser; read only its street-preview types")
    p.add_argument("--deck-warning-wait",type=float,default=0,help="optional human UI warning wait during selection/Play, 0–300 seconds; never confirms automatically")
    p.add_argument("--select-cards",action="store_true",help="explicitly allow your AScript full deck to be selected through the same native chooser")
    p.add_argument("--card-proof",action="store_true",help="optional real visible identity proof on exact ordinary card ACK; no immediate pointer")
    p.add_argument("--confirmed-card",action="store_true",help="same-held-tick ordinary click ACK; ConfirmedPlant can borrow a proven visible new plant")
    p.add_argument("--menu-start",type=int,choices=range(16),help="click ordinary main-menu buttons for the explicitly selected mode; native dialogs always need human choice")
    p.add_argument("--menu-return",action="store_true",help="allow save-preserving native Leave Game confirmation request on script stop, never confirm")
    p.add_argument("--menu-wait",type=float,default=0,help="wait for human Leave Game choice, 0..300 seconds")
    p.add_argument("--worker-start-hooks",action="store_true",help="explicit AOnAfterInject migration: local worker startup, not injection")
    p.add_argument("--script-notices",action="store_true",help="allow bounded nonblocking AMsgBox text notices on local console")
    p.add_argument("--board-mouse",action="store_true",help="optional current in-lawn pointer position only on registered board key edges; requires --board-keys")
    p.add_argument("--board-key-press",action="store_true",help="AKey only: require new down and still held on focused board observation; requires --board-keys")
    p.add_argument("--board-keys",action="store_true",help="explicit startup registered A-Z/0-9 action keys on the focused native fight board only; requires --exact-sync")
    p.add_argument("--reload-cancel-key",help="explicit focused-board close key A-Z/0-9; requires --max-rounds --board-keys --exact-sync")
    p.add_argument("--allow-deck-fill",action="store_true",help="explicitly complete a nonempty partial deck using available ordinary cards, preserving requested order")
    p.add_argument("--grid-cooldown",action="store_true",help="request visible-cell native ice/crater cooldowns")
    p.add_argument("--zombie-state",action="store_true",help="query visible zombie-state and attack animation")
    p.add_argument("--zombie-geometry",action="store_true",help="query visible native horizontal zombie rectangles")
    p.add_argument("--script-hud",action="store_true",help="explicitly allow bounded native fight HUD drawing by trusted local script")
    p.add_argument("--visible-items",action="store_true",help="observe current visible ordinary coin, sun, plant present and chocolate drops")
    p.add_argument("--grid-centers",action="store_true",help="request current native logical grid coordinates; implies plant geometry")
    p.add_argument("--original-lawn-coordinates",action="store_true",help="explicit original AvZ X-coordinate normalization; derives actual native origin from grid centers without changing native input or ordinary frame values")
    p.add_argument("--original-lawn-hud",action="store_true",help="explicit grid/world-to-HUD map; requires --original-lawn-coordinates --script-hud --exact-sync")
    p.add_argument("--plant-position",action="store_true",help="request native visible plant x/y; implies plant geometry")
    p.add_argument("--plant-geometry",action="store_true",help="query public native plant defense rectangles")
    p.add_argument("--plant-reject",action="store_true",help="query selected card native public placement reasons")
    p.add_argument("--entity-health",action="store_true",help="query observable plant maximum HP and zombie armor HP")
    p.add_argument("--cob-impacts",action="store_true",help="explicit native visible cannon impact trace under --exact-sync; no cannon action permission")
    p.add_argument("--plant-effects",action="store_true",help="explicit actual plant effect read-only events under --exact-sync, no timer changes")
    p.add_argument("--script-pace",action="store_true",help="explicit host-requested 0.05–10x ceiling under --exact-sync, paced by native monotonic clock; no simulation change")
    p.add_argument("--seed-base",action="store_true",help="selected native card definition recharge (for automatic fodder), never raw addresses")
    p.add_argument("--seed-cost",action="store_true",help="read current native visible selected card displayed prices; no cannon actions")
    p.add_argument("--cob-repair",action="store_true",help="enable actual seed prices and safe cannon repair (requires --cob-cooldown)")
    p.add_argument("--cob-cooldown",action="store_true",help="enable exact ordinary projected cannon recovery (requires --cobs)")
    p.add_argument("--file-log-root",help="existing approved local directory; each worker creates a fresh isolated log subdirectory")
    p.add_argument("--survival-round",action="store_true",help="current public survival round bound to native fight; requires --fight-hooks --exact-sync")
    p.add_argument("--cob-countdown",action="store_true",help="explicit current visible arming count; requires --cob-state")
    p.add_argument("--cob-state",action="store_true",help="explicit current visible cannon phases 35–38; requires --cobs --exact-sync")
    p.add_argument("--cobs",action="store_true",help="enable observed cannon readiness and ordinary legal cannon actions")
    p.add_argument("--fight-hooks",action="store_true",help="bind C++ state hooks to one native fight and verified terminal transition")
    p.add_argument("--persist-rounds",action="store_true",help="keep ordinary C++ globals/static across verified same-board survival rounds (rebuild worker)")
    p.add_argument("--max-rounds",type=int,help="explicit finite normal native chooser reload (1..20), requires --fight-hooks; fresh isolated worker per round")
    p.add_argument("--active-script",action="store_true",help="start AScript after first native fight frame (requires --fight-hooks, no chooser/roster)")
    p.add_argument("--exact-sync",action="store_true",help="bounded cooperative one-tick native lease for exact AConnect callbacks (default 1x; no blocking fallback)")
    p.add_argument("--background",action="store_true",help="explicitly own this launched ordinary game while unfocused/hidden; local game input transfers ownership; requires --exact-sync")
    p.add_argument("--legacy-exact-roster",action="store_true",help="explicitly apply declared historical AVERAGE roster to fresh-storage survival chooser; requires background, exact sync, preview, card selection and fight hooks")
    p.add_argument("--allow-natural-roster-port",action="store_true",help="explicitly accept natural native roster instead of original ASetZombies; requires preview/chooser")
    args=p.parse_args()
    if args.persist_rounds and args.max_rounds is None:p.error("--persist-rounds requires --max-rounds")
    reload_cancel_key=None
    if args.reload_cancel_key is not None:
        k=args.reload_cancel_key
        if len(k)!=1 or not k.isascii() or not k.isalnum() or args.max_rounds is None or not args.board_keys or not args.exact_sync:
            p.error("--reload-cancel-key requires A-Z/0-9, --max-rounds, --board-keys, --exact-sync")
        reload_cancel_key=ord(k.upper())
    if args.max_rounds is not None and (not args.fight_hooks or args.active_script or not 1<=args.max_rounds<=20):p.error("--max-rounds 1..20 requires --fight-hooks, not --active-script")
    if args.allow_natural_roster_port and (not args.preview_roster or not args.select_cards):p.error("natural roster port requires --preview-roster --select-cards")
    if args.record and args.script_hud:p.error("HUD display is not replay-recorded")
    if args.record and (args.visible_items or args.plant_geometry or args.plant_position or args.grid_centers or args.original_lawn_coordinates or args.original_lawn_hud):p.error("plant geometry recording is not yet supported")
    if args.record and args.exact_sync:p.error("exact synchronous tick recording not supported")
    if args.cob_repair and not args.cob_cooldown:p.error("--cob-repair requires --cob-cooldown")
    if args.cob_cooldown and not args.cobs:p.error("--cob-cooldown requires --cobs")
    if args.cob_impacts and not args.exact_sync:p.error("--cob-impacts requires --exact-sync")
    if args.record and args.cob_impacts:p.error("cannon impact recording is not supported")
    if args.plant_effects and not args.exact_sync:p.error("--plant-effects requires --exact-sync")
    if args.record and args.plant_effects:p.error("plant effect recording is not supported")
    if args.background and not args.exact_sync:p.error("--background requires --exact-sync")
    if args.script_pace and not args.exact_sync:p.error("--script-pace requires --exact-sync")
    if args.record and args.script_pace:p.error("script pace recording is not supported")
    if args.record and (args.seed_cost or args.seed_base):p.error("seed price recording is not yet supported")
    if args.survival_round and (not args.fight_hooks or not args.exact_sync):p.error("--survival-round requires --fight-hooks --exact-sync")
    if args.cob_countdown and not args.cob_state:p.error("--cob-countdown requires --cob-state")
    if args.cob_state and (not args.cobs or not args.exact_sync):p.error("--cob-state requires --cobs --exact-sync")
    if args.record and args.cob_state:p.error("visible cannon state recording unsupported")
    if args.record and args.cobs:p.error("cannon observation recording is not yet supported")
    if args.record and args.fight_hooks:p.error("fight lifecycle records are not yet supported by offline recording")
    if args.card_proof and not args.exact_sync:p.error("--card-proof requires --exact-sync")
    if args.confirmed_card and (not args.exact_sync or args.card_proof or args.plant_effects):p.error("--confirmed-card requires --exact-sync without card-proof/effect profile")
    if args.worker_start_hooks and args.active_script:p.error("worker start hooks require startup registration")
    if args.menu_wait<0 or args.menu_wait>300 or (args.menu_wait and not args.menu_return):p.error("menu wait requires --menu-return; maximum 300")
    if args.max_rounds is not None and (args.menu_start is not None or args.menu_return):p.error("menu automation is single worker only")
    if args.board_keys and (not args.exact_sync or args.active_script):p.error("--board-keys requires --exact-sync and startup registration")
    if args.board_key_press and not args.board_keys:p.error("--board-key-press requires --board-keys")
    if args.board_mouse and not args.board_keys:p.error("--board-mouse requires --board-keys")
    if args.allow_deck_fill and not args.select_cards:p.error("--allow-deck-fill requires --select-cards")
    if args.random_roster_list and not (args.legacy_exact_roster and args.background and args.exact_sync and args.preview_roster and args.select_cards and args.fight_hooks):p.error("--random-roster-list requires dedicated ordinary native exact chooser")
    if args.select_cards and not args.preview_roster:p.error("--select-cards requires --preview-roster")
    if not 0<=args.deck_warning_wait<=300 or (args.deck_warning_wait and not args.select_cards):p.error("--deck-warning-wait requires --select-cards; max 300 seconds")
    if args.record and args.preview_roster:p.error("preview startup is not yet supported by offline recordings")
    if args.legacy_exact_roster:
        if not (args.background and args.exact_sync and args.preview_roster and args.select_cards and args.fight_hooks) or args.allow_natural_roster_port or args.active_script or args.record or (args.max_rounds is not None and not 1<=args.max_rounds<=20):p.error("legacy exact roster requires a single explicit roster-only background survival round or explicit --max-rounds 1..20")
        if pathlib.Path(args.saves).exists():p.error("legacy exact roster requires fresh isolated --saves storage")
    game=pathlib.Path(args.game).resolve(strict=True)
    recorder=None
    if args.record:
        from research_replay import Recorder
        recorder=Recorder(args.record)
    c=None;success=False
    try:
        c=Client([str(game),"-machine-control=stdio-v2-background-legacy-roster" if args.legacy_exact_roster else "-machine-control=stdio-v2-background" if args.background else "-machine-control=stdio-v2","-storage="+str(pathlib.Path(args.saves).resolve())],cwd=game.parent,version=2)
        runner=run_reloading if args.max_rounds is not None else run_live
        reload_options={"max_rounds":args.max_rounds,"persist_rounds":args.persist_rounds} if args.max_rounds is not None else {}
        stats=runner(c,args.trusted_script,args.timeout,args.poll,**reload_options,random_roster_list=args.random_roster_list,max_frames=args.max_frames,trace=recorder,preview_roster=args.preview_roster,select_cards=args.select_cards,grid_cooldown=args.grid_cooldown,zombie_state=args.zombie_state,zombie_geometry=args.zombie_geometry,plant_reject=args.plant_reject,entity_health=args.entity_health,fight_hooks=args.fight_hooks,active_script=args.active_script,cobs=args.cobs,cob_cooldown=args.cob_cooldown,cob_repair=args.cob_repair,exact_sync=args.exact_sync,natural_roster_port=args.allow_natural_roster_port,legacy_exact_roster=args.legacy_exact_roster,plant_geometry=args.plant_geometry,plant_position=args.plant_position,visible_items=args.visible_items,grid_centers=args.grid_centers,script_hud=args.script_hud,seed_cost=args.seed_cost,seed_base=args.seed_base,script_pace=args.script_pace,plant_effects=args.plant_effects,cob_impacts=args.cob_impacts,deck_warning_wait=args.deck_warning_wait,cob_state=args.cob_state,file_log_root=args.file_log_root,cob_countdown=args.cob_countdown,survival_round=args.survival_round,allow_deck_fill=args.allow_deck_fill,board_keys=args.board_keys,board_key_press=args.board_key_press,board_mouse=args.board_mouse,reload_cancel_key=reload_cancel_key,worker_hooks=args.worker_start_hooks,script_notices=args.script_notices,menu_start=args.menu_start,menu_return=args.menu_return,menu_wait=args.menu_wait,card_proof=args.card_proof,confirmed_card=args.confirmed_card,original_lawn_coordinates=args.original_lawn_coordinates,original_lawn_hud=args.original_lawn_hud,background=args.background);success=True
        print(stats)
    finally:
        try:
            if c is not None:c.close() # leave a regular game started by the user open
        finally:
            if recorder is not None:recorder.close(success=success)
if __name__=="__main__": main()
