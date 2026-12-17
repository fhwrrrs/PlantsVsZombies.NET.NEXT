#!/usr/bin/env python3
"""Read-only inspection and conservative PC 1.0.0.1051 <-> PvZ.NET profile conversion."""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from datetime import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import struct
import sys

NET_COMMIT = "d0234ee2d1f1ad5229d56312ce7a3e7d988b47c7"
PC_BUILD = "Windows PC English 1.0.0.1051"
PC_MAGIC = 0xFEEDDEAD
PC_STAMP = 0xB7EFF6A8
PC_OLD_REWRITE_STAMP = 0x5B8C8F8A
MAX_FILE = 16 * 1024 * 1024
MAX_PROFILES = 200
INDEX_NAME = "users.dat"
PROFILE_RE = re.compile(r"user([1-9][0-9]{0,9})\.dat\Z", re.ASCII)
SNAPSHOT_RE = re.compile(r"game([1-9][0-9]{0,9})_(0|[1-9][0-9]{0,8})\.dat\Z", re.ASCII)
MAX_ID = (1 << 31) - 2  # both implementations increment the ID; avoid signed filename / overflow ambiguity
PC_EFFECTIVE_PURCHASES = frozenset(range(30)) - {10, 11, 12, 20}
# Values are enum positions (not offsets in mChallengeRecords); both arrays subtract 1.
PC_NET_MODES = {**{i: i for i in range(1, 23)}, **{i: i - 1 for i in range(24, 71)}, 23: 122}
PC_FLAGS = (
    "used_cheats", "woken_stinky", "unlocked_minigames", "unlocked_puzzles",
    "new_minigame", "new_vasebreaker", "new_izombie", "new_survival",
    "unlocked_survival", "selector_message", "magic_taco", "seen_stinky", "seen_upsell",
)
PC_TAIL = (
    "active_seconds", "inactive_seconds", "used_cheats", "woken_stinky",
    "packet_upgrade", "stinky_timestamp", "stinky_x", "stinky_y",
    "unlocked_minigames", "unlocked_puzzles", "new_minigame", "new_vasebreaker",
    "new_izombie", "new_survival", "unlocked_survival", "selector_message",
    "magic_taco", "seen_stinky", "seen_upsell", "placeholder",
)
NET_WIRE = (
    ("first_run","b"), ("money_spent","i"), ("stinky_date","d"), ("sound","f"), ("music","f"),
    ("zen_tutorial_complete","b"), ("dave_zen_tutorial","b"), ("in_zen_tutorial","b"), ("zen_message","i"),
    ("records","i200"), ("coins","i"), ("packet_upgrade","i"), ("vibration","b"), ("run_locked","b"),
    ("finished","i"), ("new_izombie","b"), ("new_minigame","b"), ("new_survival","b"), ("new_vasebreaker","b"),
    ("seen_stinky","b"), ("seen_upsell","b"), ("unlocked_minigames","b"), ("unlocked_puzzles","b"),
    ("unlocked_survival","b"), ("used_cheats","b"), ("woken_stinky","b"), ("finished_tutorial","b"),
    ("ident","u"), ("level","i"), ("name","s"), ("gray_warning","b"), ("magic_bacon","b"),
    ("trial_reset","b"), ("magic_taco","b"), ("selector_message","b"), ("placeholder","i1"), ("plant_types","b49"),
    ("active_seconds","i"), ("inactive_seconds","i"), ("purchases","i80"), ("shown_achievements","b18"),
    ("stinky_x","i"), ("stinky_y","i"), ("use_seq","u"), ("zombies_killed","i"), ("vasebreaker_score","i"), ("izombie_score","i"),
    ("minigames_unlocked","i"), ("minigames_unlockable","i"), ("vasebreaker_unlocked","i"), ("izombie_unlocked","i"),
    ("seen_leaderboard_arrow","b"), ("seen_achievement_dialog","b"), ("potted_count","i"),
)
NET_ZERO_DATE = (0, 0, 0, 0, 1, 1, 1)
NET_PRIVATE_DEFAULTS = {
    "first_run": False, "money_spent": 0, "sound": 0.8, "music": 0.8,
    "zen_tutorial_complete": False, "dave_zen_tutorial": False, "in_zen_tutorial": False,
    "zen_message": -1, "vibration": True, "run_locked": False, "finished_tutorial": False,
    "gray_warning": True, "magic_bacon": False, "trial_reset": False,
    "plant_types": (False,) * 49, "shown_achievements": (False,) * 18,
    "zombies_killed": 0, "vasebreaker_score": 0, "izombie_score": 0,
    "seen_leaderboard_arrow": False, "seen_achievement_dialog": False,
}
# These are .NET fields with no PC gameplay equivalent; an explicit archival export may
# preserve them out-of-band. It does not enable restore, unlock new modes, or copy snapshots.
NET_ARCHIVABLE = frozenset({"first_run", "money_spent", "sound", "music", "vibration", "run_locked",
                          "finished_tutorial", "gray_warning", "plant_types", "shown_achievements",
                          "zombies_killed", "vasebreaker_score", "izombie_score",
                          "seen_leaderboard_arrow", "seen_achievement_dialog"})
NET_UNLOCK_FIELDS = ("minigames_unlocked","minigames_unlockable","vasebreaker_unlocked","izombie_unlocked")
SHARED = ("level","coins","finished","packet_upgrade","stinky_x","stinky_y","placeholder","active_seconds","inactive_seconds",*PC_FLAGS)

class SaveError(ValueError):
    pass


def require(ok, text):
    if not ok:
        raise SaveError(text)


class Reader:
    def __init__(self, data: bytes, label: str):
        require(len(data) <= MAX_FILE, f"{label}: file exceeds {MAX_FILE} bytes")
        self.buf = data
        self.label = label
        self.at = 0

    def error(self, field: str, text: str):
        raise SaveError(f"{self.label} @ 0x{self.at:x}, {field}: {text}")

    def take(self, n: int, field: str) -> bytes:
        if n < 0 or n > len(self.buf) - self.at:
            self.error(field, f"truncated or invalid length ({n} bytes requested)")
        value = self.buf[self.at:self.at + n]
        self.at += n
        return value

    def num(self, fmt: str, field: str):
        return struct.unpack("<" + fmt, self.take(struct.calcsize("<" + fmt), field))[0]

    def tag(self, expected: int, field: str) -> None:
        got = self.num("I", field)
        if got != expected:
            self.error(field, f"expected {expected} (0x{expected:x}), got {got} (0x{got:x})")

    def count(self, fmt: str, maximum: int, field: str, exact=None) -> int:
        count = self.num(fmt, field)
        if count < 0 or count > maximum or (exact is not None and count != exact):
            self.error(field, f"count {count} outside {'required count ' + str(exact) if exact is not None else '0..' + str(maximum)}")
        return count

    def name(self, fmt: str, field: str, *, optional=False):
        n = self.count(fmt, 4096, field + ".length")
        raw = self.take(n, field)
        try:
            name = raw.decode("utf-8" if fmt == "i" else "ascii", "strict")
        except UnicodeError:
            self.error(field, "unsupported text encoding (PC requires unambiguous ASCII, .NET strict UTF-8)")
        if (not optional or name) and (not name or any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in name)):
            self.error(field, "empty name or control character")
        if "\x00" in name:
            self.error(field, "embedded NUL")
        return name

    def end(self, *, net: bool) -> int:
        tail = self.buf[self.at:]
        if tail and (not net or any(tail)):
            self.error("EOF", f"{len(tail)} trailing bytes (nonzero or undocumented; possibly stale data from .NET File.OpenWrite)")
        return len(tail)

    def val(self, spec: str, name: str):
        if len(spec) > 1:
            n = int(spec[1:])
            self.count("i", n, name + ".length", n)
            return tuple(self.val(spec[0], f"{name}[{i}]") for i in range(n))
        if spec == "b":
            v = self.num("B", name)
            if v > 1:
                self.error(name, f"noncanonical boolean {v}")
            return bool(v)
        if spec == "s":
            return self.name("i", name)
        if spec == "d":
            dt = tuple(self.num("i", name + ".time") for _ in range(7))
            ms, ss, mm, hh, dd, mo, yy = dt
            try:
                datetime(yy, mo, dd, hh, mm, ss, ms * 1000)
            except (ValueError, OverflowError):
                self.error(name, "invalid DateTime calendar components")
            return dt
        if spec == "f":
            x = self.num("d", name)
            if not math.isfinite(x) or not 0 <= x <= 1:
                self.error(name, "volume is not finite or outside 0..1")
            return x
        return self.num("I" if spec == "u" else "i", name)


class Writer:
    def __init__(self):
        self.buf = bytearray()

    def val(self, spec: str, x):
        if len(spec) > 1:
            self.num("i", len(x))
            for item in x:
                self.val(spec[0], item)
        elif spec == "b":
            self.num("B", int(x))
        elif spec == "s":
            self.name("i", x)
        elif spec == "d":
            for item in x:
                self.num("i", item)
        else:
            self.num({"f": "d", "u": "I", "i": "i"}[spec], x)

    def num(self, fmt, x):
        self.buf.extend(struct.pack("<" + fmt, x))

    def name(self, fmt, x):
        blob = x.encode("ascii" if fmt == "H" else "utf-8")
        self.num(fmt, len(blob))
        self.buf.extend(blob)


def read_file(p: Path) -> bytes:
    try:
        # Linux O_NOFOLLOW and O_NONBLOCK avoid following a link or opening a blocking FIFO.
        fd = os.open(p, os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as f:
            meta = os.fstat(f.fileno())
            require(stat.S_ISREG(meta.st_mode), f"{p}: must be a regular file")
            require(meta.st_size <= MAX_FILE, f"{p}: exceeds {MAX_FILE} bytes")
            data = f.read(MAX_FILE + 1)
            require(len(data) <= MAX_FILE, f"{p}: exceeds {MAX_FILE} bytes")
            end = os.fstat(f.fileno())
            require(len(data) == meta.st_size == end.st_size and meta.st_mtime_ns == end.st_mtime_ns,
                    f"{p}: input changed during read; close the game and retry")
            return data
    except OSError as e:
        raise SaveError(f"{p}: {e.strerror}") from None


@dataclass
class Slot:
    ident: int
    name: str
    use_seq: int
    details: dict = field(default_factory=dict)
    padding: int = 0


@dataclass
class ProfileSet:
    slots: list[Slot]
    active: str | None
    index_padding: int = 0


def validate_identity(ident, name, seq):
    require(1 <= ident <= MAX_ID, f"unsupported profile ID {ident}; expected 1..{MAX_ID}")
    require(0 <= seq <= MAX_ID, f"unsupported profile {ident} usage sequence {seq}")
    require(name and len(name.encode("utf-8")) <= 4096, f"profile {ident}: invalid name length")


def validate_common_details(d, label):
    require(1 <= d["level"] <= 50, f"{label}: level outside reviewed Adventure range 1..50")
    require(0 <= d["coins"] <= 99999, f"{label}: coins outside 0..99999")
    for field in ("finished", "active_seconds", "inactive_seconds", "packet_upgrade"):
        require(d[field] >= 0, f"{label}: negative {field}")


def read_details(data, fmt, label):
    r = Reader(data, label)
    if fmt == "pc":
        r.tag(12, "PC detail version")
        d = {k:r.num("i", k) for k in ("level","coins","finished")}
        d["records"] = tuple(r.num("i", f"records[{i}]") for i in range(100))
        d["purchases"] = tuple(r.num("i", f"purchases[{i}]") for i in range(80))
        d.update((k,r.num("i", k)) for k in PC_TAIL)
        for k in PC_FLAGS:
            require(d[k] in (0,1), f"{label}: {k} has noncanonical PC boolean {d[k]}")
            d[k] = bool(d[k])
        d["potted_count"] = r.count("i", 200, "potted_count")
        r.take(d["potted_count"] * 88, "PC 88-byte potted plant records")
    else:
        d = {name:r.val(spec,name) for name,spec in NET_WIRE}
        require(0 <= d["potted_count"] <= 200, f"{label}: invalid potted_count")
        d["placeholder"] = d["placeholder"][0]
        for i in range(d["potted_count"]):
            prefix = f"potted[{i}]"
            r.take(20, prefix + ".seed/garden/position/facing")
            r.val("d", prefix + ".watered")
            r.take(20, prefix + ".variation/age/feed/need")
            for action in ("need_fulfilled", "fertilized", "chocolate"):
                r.val("d", prefix + "." + action)
            r.val("i1", prefix + ".future_attribute")
        r.tag(666, ".NET player terminator")
    pad = r.end(net=fmt == "net")
    validate_common_details(d, label)
    return d, pad


def write_details(slot, fmt):
    d = slot.details
    w = Writer()
    if fmt == "pc":
        for val in (12, d["level"], d["coins"], d["finished"], *d["records"], *d["purchases"], *(d[k] for k in PC_TAIL), 0):
            w.num("i", val)
    else:
        values = {**d, "ident":slot.ident, "name":slot.name, "use_seq":slot.use_seq, "placeholder":(d["placeholder"],)}
        for name, spec in NET_WIRE:
            w.val(spec, values[name])
        w.num("i", 666)
    return bytes(w.buf)


def read_index(data, fmt, label):
    r = Reader(data, label)
    r.tag(14 if fmt == "pc" else 1, "index version")
    n = r.count("H" if fmt == "pc" else "i", MAX_PROFILES, "profile count")
    slots: list[Slot] = []
    if fmt == "pc":
        for i in range(n):
            name = r.name("H", f"slot[{i}].name")
            seq = r.num("I", f"slot[{i}].use_seq")
            ident = r.num("I", f"slot[{i}].id")
            validate_identity(ident, name, seq)
            slots.append(Slot(ident,name,seq))
        active = None
    else:
        for i in range(n):
            ident = r.num("I", f"slot[{i}].id")
            require(1 <= ident <= MAX_ID, f"{label}: unsupported profile ID {ident}")
            slots.append(Slot(ident,"",0))
        active = r.name("i", "active profile", optional=True)
        r.tag(555, ".NET index terminator")
    require(len({x.ident for x in slots}) == len(slots), f"{label}: duplicate profile IDs")
    return ProfileSet(slots, active, r.end(net=fmt == "net"))


def write_index(profile, fmt):
    w = Writer()
    w.num("i", 14 if fmt == "pc" else 1)
    w.num("H" if fmt == "pc" else "i", len(profile.slots))
    if fmt == "pc":
        for s in sorted(profile.slots, key=lambda s:s.name.lower()):
            w.name("H", s.name)
            w.num("I", s.use_seq)
            w.num("I", s.ident)
    else:
        for s in profile.slots:
            w.num("I", s.ident)
        w.name("i", profile.active or "")
        w.num("i", 555)
    return bytes(w.buf)


def strict_destination_name(name):
    require(1 <= len(name) <= 12 and re.fullmatch(r"[A-Za-z0-9]+(?: [A-Za-z0-9]+)*", name, re.ASCII) is not None,
            "cross-edition names must follow the PC UI: 1..12 ASCII letters/digits, separated by single spaces")
    return name


def verify_unique_names(profile):
    names = [s.name.lower() for s in profile.slots]
    require(len(set(names)) == len(names), "profile names collide under the PC case-insensitive name lookup")


def load_dir(part: Path, fmt: str):
    require(part.is_dir(), f"{part}: expect the directory containing users.dat and userN.dat")
    entries = {p.name for p in part.iterdir()}
    require(len(entries) <= 10000, f"{part}: too many files")
    require(INDEX_NAME in entries, f"{part}: missing {INDEX_NAME}")
    index = read_file(part/INDEX_NAME)
    profile = read_index(index, fmt, INDEX_NAME)
    hashes = {INDEX_NAME: sha(index)}
    used = {INDEX_NAME}
    for slot in profile.slots:
        n = f"user{slot.ident}.dat"
        require(n in entries, f"index points to missing {n}")
        data = read_file(part/n)
        hashes[n] = sha(data)
        details,pad = read_details(data,fmt,n)
        if fmt == "net":
            require(details["ident"] == slot.ident, f"{n}: filename and embedded player ID differ")
            slot.name,slot.use_seq = details["name"],details["use_seq"]
        validate_identity(slot.ident,slot.name,slot.use_seq)
        slot.details,slot.padding = details,pad
        used.add(n)
    verify_unique_names(profile)
    names = {s.name for s in profile.slots}
    require(not profile.active or profile.active in names, ".NET index active profile does not exactly match any indexed profile")
    # Every unmatched file is accounted for; no globs. Snapshots only skipped on explicit request.
    return profile, hashes, sorted(entries-used)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def unpack_raw_board(block, absolute):
    return struct.unpack_from("<i", block, absolute-0x164)[0]


def inspect_snapshot(data: bytes, supplied_mode: int | None, label: str):
    r = Reader(data,label)
    magic = len(data)>=8 and struct.unpack_from("<I",data,4)[0] == PC_MAGIC
    if magic:
        r.tag(12, "Win32 header size")
        r.tag(PC_MAGIC, "Win32 magic")
        r.tag(2, "Win32 snapshot version")
        stamp = r.num("I", "build stamp")
        require(stamp in (PC_STAMP, PC_OLD_REWRITE_STAMP), f"{label}: unknown Win32 build stamp 0x{stamp:08x}; not the checked PC format")
        r.tag(0x564C, "Win32 Board size")
        board = r.take(0x564C, "Win32 Board")
        objects = {}
        sizes = {"zombies":348,"plants":332,"mowers":72,"particle_systems":44,"emitters":176,"particles":160,"reanimations":160}
        for field in ("zombies","plants","projectiles","coins","mowers","grid","particle_systems","emitters","particles","reanimations","trails","attachments"):
            free,used,active,length = (r.num("I",field) for _ in range(4))
            require(active<=used and free<=used and (not used or length>=used>0) and (not used or length%used==0) and
                    (used or length==0), f"{label}: inconsistent object-pool header: {field}")
            if field in sizes:
                require(length==sizes[field]*used,f"{label}: unexpected {field} record stride")
            r.take(length,field)
            objects[field] = {"active":active,"high_water":used,"payload_bytes":length}
        # Six lengths are independent delimiters. Do not claim the variable effect/track tail is parsed.
        known_tail = [0x4C,0x2C,0x31C,0x350,None,0x4C]
        end = len(data)-4
        require(end>=r.at and struct.unpack_from("<I",data,end)[0]==PC_MAGIC,f"{label}: Win32 snapshot footer mismatch")
        width = None
        cursor = end - (4+0x4C)
        require(cursor-4>=r.at,f"{label}: missing Win32 Challenge/Music tail")
        for candidate in (0xBC,0x164):
            offset = cursor-candidate-4
            if offset>=r.at and struct.unpack_from("<I",data,offset)[0]==candidate:
                require(width is None,f"{label}: ambiguous Win32 Challenge layout")
                width=candidate
        require(width is not None,f"{label}: unsupported Win32 Challenge size")
        require(stamp==PC_STAMP or width==0x164,f"{label}: unexpected legacy stamp / narrow Challenge pairing")
        known_tail[4]=width
        ptr=end
        chal=b""
        for i in range(len(known_tail)-1,-1,-1):
            size=known_tail[i]
            entry=ptr-size-4
            require(entry>=r.at and struct.unpack_from("<I",data,entry)[0]==size,
                    f"{label}: invalid Win32 fixed tail at index {i}")
            if i==4:
                chal=data[entry+4:ptr]
            ptr=entry
        def cval(off):
            return struct.unpack_from("<i",chal,off+(width-0xBC))[0]
        return {
            "kind":"win32-original-snapshot" if stamp==PC_STAMP and width==0xBC else "win32-rewrite-snapshot",
            "build_stamp":f"0x{stamp:08x}","challenge_block_bytes":width,
            "source_mode_from_filename":supplied_mode,"board_level":unpack_raw_board(board,0x5550),
            "sun":unpack_raw_board(board,0x5560),"current_wave":unpack_raw_board(board,0x557C),
            "waves_in_stage":unpack_raw_board(board,0x5564),"next_stage_counter":unpack_raw_board(board,0x5604),
            "survival_stage_zero_based":cval(0x6C),"challenge_state":cval(0x54),
            "challenge_score":cval(0x60),"pools":objects,
            "variable_effect_payload_bytes":ptr-r.at,
            "validation":"Win32 framing, Board fields, 12 raw pool boundaries and six fixed tail blocks; variable nested effect graph not decoded",
            "convertible":False,
        }
    level = r.num("i","Board.level")
    scene = r.num("i","Board.scene")
    require(0 <= level <= 50 and 0 <= scene <= 8, f"{label}: not a known .NET Board prefix")
    r.num("i","Board.peashooters")
    r.val("b","nom_nom")
    r.val("b","no_fungus")
    for k in ("background","fade","random_seed","bonus_mowers"):
        r.num("i",k)
    r.val("b","catapult")
    r.count("i",9,"beghouled.cols",9)
    r.count("i",6,"beghouled.rows",6)
    for i in range(54):
        r.val("b",f"beghouled[{i}]")
    r.num("i","beghouled.matches")
    r.val("b","beghouled.capture")
    r.num("i","beghouled.mouse_x")
    r.num("i","beghouled.mouse_y")
    r.val("b3","beghouled.upgrades")
    for k in ("grid_x","grid_y","score","state","state_counter"):
        x=r.num("i","Challenge."+k)
        if k=="score": score=x
        if k=="state": state=x
    r.val("i6","clouds")
    for k in ("conveyor","last_conveyor_seed","rain","pots"):
        r.num("i","Challenge."+k)
    r.val("b","bowling_line")
    r.num("i","slot_roll")
    stage = r.num("i","survival_stage")
    r.num("i","tree_talk")
    return {"kind":"possible-dotnet-snapshot", "source_mode_from_filename":supplied_mode,
            "board_level":level,"game_scene":scene,"survival_stage_zero_based":stage,"challenge_score":score,
            "challenge_state":state,"validation":".NET Board+Challenge prefix ONLY; the remainder is not validated",
            "prefix_end_offset":r.at,"convertible":False}


def inspect_file(p,fmt):
    data = read_file(p)
    match=SNAPSHOT_RE.fullmatch(p.name)
    if match or re.search(r"(?:^|-)game[0-9]+_[0-9]+\.dat$",p.name,re.ASCII):
        supplied = int(p.stem.rsplit("_",1)[1])
        info = inspect_snapshot(data,supplied,p.name)
        if supplied==13:
            info["mode_name"] = "Pool Endless"
        return {"file":p.name,"bytes":len(data),"sha256":sha(data),**info}
    if p.name == INDEX_NAME:
        z=read_index(data,fmt,p.name)
        return {"file":p.name,"kind":"index","ids":[s.ident for s in z.slots],
                "active":z.active,"zero_padding":z.index_padding,"sha256":sha(data)}
    if PROFILE_RE.fullmatch(p.name):
        d,pad = read_details(data,fmt,p.name)
        return {"file":p.name,"kind":"details","level":d["level"],"coins":d["coins"],
                "adventure_completions":d["finished"],"pool_endless_record_flags":d["records"][12],
                "potted_plants":d["potted_count"],"zero_padding":pad,"sha256":sha(data)}
    raise SaveError(f"{p}: unknown filename; use users.dat, userN.dat, or gameN_M.dat")


def snapshot_error(file):
    return f"{file}: active Board/object/effect snapshot not converted; use inspect; --profiles-only is required to leave it out"


def to_gameslot(source, fmt, archive):
    name = strict_destination_name(source.name)
    d = source.details
    label = f"user{source.ident}.dat"
    supports = {k:d[k] for k in SHARED}
    require(not d["potted_count"], f"{label}: {d['potted_count']} garden plants; enum/timestamp representation not proven equivalent")
    require(not d["unlocked_minigames"] and not d["unlocked_puzzles"],
            f"{label}: unlocked minigame/puzzle gates differ between editions; not safe to synthesize target unlock counters")
    if fmt == "pc":
        require(d["stinky_timestamp"]==0, f"{label}: PC Stinky timestamp cannot map to .NET local DateTime without assumptions")
        support_modes=PC_NET_MODES
    else:
        require(d["stinky_date"]==NET_ZERO_DATE, f"{label}: .NET Stinky local DateTime cannot map to PC timestamp without assumptions")
        bad=[k for k in NET_UNLOCK_FIELDS if d[k]!=0]
        require(not bad,f"{label}: .NET exclusive unlock state: {', '.join(bad)}")
        support_modes={v:k for k,v in PC_NET_MODES.items()}
    require(all(value >= 0 for value in d["purchases"]), f"{label}: negative purchase values outside reviewed contract")
    bad=[i for i,value in enumerate(d["purchases"]) if value and i not in PC_EFFECTIVE_PURCHASES]
    require(not bad, f"{label}: purchases indices {bad} carry edition-specific clock data or unverified entries")
    extra={}
    if fmt=="net":
        extra={k:d[k] for k,v in NET_PRIVATE_DEFAULTS.items() if d[k]!=v}
        blocked=set(extra)-(NET_ARCHIVABLE if archive else set())
        require(not blocked,f"{label}: .NET-specific fields not present in original: {', '.join(sorted(blocked))}"
                + (" (some metadata can be kept in a sidecar via --archive-net-metadata)" if not archive else ""))
    require(all(value>=0 for value in d["records"]),f"{label}: negative challenge record values are outside the checked semantic contract")
    missing_modes=[idx+1 for idx,value in enumerate(d["records"]) if value and idx+1 not in support_modes]
    require(not missing_modes,f"{label}: unsupported or edition-exclusive mode IDs in challenge records: {missing_modes}")
    new_records=[0]*(200 if fmt=="pc" else 100)
    for a,b in support_modes.items():
        new_records[b-1]=d["records"][a-1]
    # Prove the reversible mapping itself, independently of target game startup.
    check=[0]*len(d["records"])
    for a,b in support_modes.items():
        check[a-1]=new_records[b-1]
    require(tuple(check)==d["records"],f"{label}: internal challenge record round-trip mismatch")
    supports.update(potted_count=0,records=tuple(new_records),purchases=d["purchases"])
    if fmt=="pc":
        supports.update(NET_PRIVATE_DEFAULTS)
        supports.update({k:0 for k in NET_UNLOCK_FIELDS})
        supports["stinky_date"]=NET_ZERO_DATE
    else:
        supports["stinky_timestamp"]=0
    return Slot(source.ident,name,source.use_seq,supports),extra


def plan(src, fmt, profiles_only, active, archive):
    profiles, inputs, unhandled = load_dir(src,fmt)
    require(not archive or fmt=="net","--archive-net-metadata only applies .NET -> PC")
    skipped=[]
    for file in unhandled:
        m=SNAPSHOT_RE.fullmatch(file)
        if not m:
            raise SaveError(f"{file}: unexpected or orphan input; select a complete userdata copy")
        require(profiles_only,snapshot_error(file))
        require(int(m[1]) in {x.ident for x in profiles.slots},f"{file}: orphan snapshot; index does not contain its profile ID")
        skipped.append(file)
    target_fmt="net" if fmt=="pc" else "pc"
    has_names={z.name for z in profiles.slots}
    if fmt=="pc":
        require(active is None or active in has_names,"--active-profile must exactly match a name in PC users.dat")
        require(len(has_names)<=1 or active is not None,"PC stores active selection outside users.dat; set --active-profile NAME explicitly for multiple profiles")
        target_active = active if active is not None else next(iter(has_names),"")
    else:
        require(active is None,"--active-profile is only for PC -> .NET")
        target_active=None
    target=ProfileSet([],target_active)
    metadata={}
    for slot in profiles.slots:
        new,extra=to_gameslot(slot,fmt,archive)
        target.slots.append(new)
        if extra:
            metadata[f"user{slot.ident}.dat"]=extra
    if skipped:
        # Extra-file omission is explicit, and recorded in the output report.
        require(profiles_only,"internal skipped-file guard")
    contents={}
    for slot in target.slots:
        n=f"user{slot.ident}.dat"
        blob=write_details(slot,target_fmt)
        got,pad=read_details(blob,target_fmt,n)
        require(pad==0,"internal output unexpectedly padded")
        expected=slot.details if target_fmt=="pc" else {**slot.details,"ident":slot.ident,"name":slot.name,"use_seq":slot.use_seq}
        require(got==expected,f"{n}: output self-check mismatch")
        contents[n]=blob
    contents[INDEX_NAME]=write_index(target,target_fmt)
    readback=read_index(contents[INDEX_NAME],target_fmt,INDEX_NAME)
    require(len(readback.slots)==len(target.slots) and set(x.ident for x in readback.slots)==set(x.ident for x in target.slots) and readback.active==target.active,
            "internal output index mismatch")
    if target_fmt=="pc":
        require({(x.ident,x.name,x.use_seq) for x in readback.slots}=={(x.ident,x.name,x.use_seq) for x in target.slots},
                "internal output PC identity mismatch")
    return contents,{"version":1, "source":fmt, "target":target_fmt, "pc_build":PC_BUILD, "dotnet_commit":NET_COMMIT,
                     "profile_count":len(target.slots),"input_sha256":inputs,
                     "output_sha256":{key:sha(blob) for key,blob in contents.items()},
                     "input_zero_padding":{INDEX_NAME:profiles.index_padding,**{f"user{x.ident}.dat":x.padding for x in profiles.slots}},
                     "snapshots_not_converted":skipped,
                     "pc_active_profile_manual_selection":profiles.active if fmt=="net" else None,
                     "dotnet_active_profile":target.active,
                     "net_metadata_archived_not_in_pc_game":metadata,
                     "no_snapshots_converted":True}


def write_new(out: Path, src: Path, contents, report):
    parent=out.parent.resolve(strict=True)
    resolved=parent/out.name
    input_path=src.resolve(strict=True)
    require(resolved != input_path and not resolved.is_relative_to(input_path) and not input_path.is_relative_to(resolved),
            "output must not contain or reside within the input userdata")
    require(out.name not in ("", ".", ".."),"output must be a new directory name")
    created=[]
    try:
        os.mkdir(resolved,0o700)  # exclusive; errors on any existing directory, file, or symlink
    except FileExistsError:
        raise SaveError(f"{out}: will not overwrite an existing path") from None
    try:
        userdata=resolved/"userdata"
        userdata.mkdir(mode=0o700)
        for name,data in contents.items():
            with (userdata/name).open("xb") as out_file:
                created.append(userdata/name)
                out_file.write(data)
                out_file.flush()
                os.fsync(out_file.fileno())
        # This marker is written after all data. Copy only complete output directories.
        marker=resolved/"conversion.json"
        with marker.open("xb") as out_file:
            created.append(marker)
            out_file.write((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
            out_file.flush()
            os.fsync(out_file.fileno())
    except BaseException:
        for path in reversed(created):
            path.unlink(missing_ok=True)
        if (resolved/"userdata").exists():
            (resolved/"userdata").rmdir()
        resolved.rmdir()
        raise


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    what=sub.add_parser("inspect",help="read only; inspect an index, details, snapshot (partial), or whole userdata")
    what.add_argument("--format",required=True,choices=("pc","net"))
    what.add_argument("path",type=Path)
    c=sub.add_parser("convert",help="convert only representable profiles; never convert active snapshots")
    c.add_argument("--from",required=True,choices=("pc","net"),dest="fmt")
    c.add_argument("input",type=Path,help="directory containing users.dat and the userN.dat files")
    c.add_argument("--output",type=Path,help="brand-new separate directory; never overwritten")
    c.add_argument("--dry-run",action="store_true",help="run all validation without writing anything")
    c.add_argument("--profiles-only",action="store_true",help="explicitly leave all gameN_M.dat snapshots out")
    c.add_argument("--active-profile",help="exact active player name for PC -> .NET (required for multiple profiles)")
    c.add_argument("--archive-net-metadata",action="store_true",help=".NET -> PC only; record selected edition-only metadata in conversion.json, not as active PC game data")
    args=p.parse_args(argv)
    try:
        if args.cmd=="inspect":
            if args.path.is_dir():
                z, hashes, unrelated=load_dir(args.path,args.format)
                result={"kind":"userdata","active":z.active,"files_sha256":hashes,
                        "profiles":[{"id":s.ident,"level":s.details["level"],"coins":s.details["coins"],"potted_plants":s.details["potted_count"],
                                     "pool_endless_record_flags":s.details["records"][12]} for s in z.slots],
                        "other_files":unrelated,
                        "snapshots":[inspect_file(args.path/n,args.format) for n in unrelated if SNAPSHOT_RE.fullmatch(n)]}
            else:
                result=inspect_file(args.path,args.format)
        else:
            require(args.dry_run or args.output is not None,"use --output NEW_PATH or --dry-run")
            contents,result=plan(args.input,args.fmt,args.profiles_only,args.active_profile,args.archive_net_metadata)
            if not args.dry_run:
                write_new(args.output,args.input,contents,result)
            result={**result,"wrote_files":not args.dry_run}
        print(json.dumps(result,indent=2,ensure_ascii=False))
        return 0
    except (SaveError,OSError,struct.error,UnicodeError) as err:
        print(f"Refused: {err}",file=sys.stderr)
        return 2


if __name__=="__main__":
    sys.exit(main())
