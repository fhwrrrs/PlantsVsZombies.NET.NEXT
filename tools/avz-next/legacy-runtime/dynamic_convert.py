#!/usr/bin/env python3
"""Audited conversion for one fixed historical 200915 source SHA.

No GPL script source is embedded here. Every moved/replaced fragment is taken
from the caller-supplied pinned file and recorded by digest; output is separate.
"""
import argparse, base64, difflib, json, re, sys
from pathlib import Path
from convert_legacy import digest,transform,PINS,RELEASE_COMMITS
PIN="015cea1e4a7f713566b4eb9650d31a6eaa3dd179f80d2297a0f28b04bbcb1bf9"

def mask_code(s):
    """Blank comments and strings without changing indices/newlines."""
    chars=list(s);i=0
    def blank(a,b):
        for p in range(a,b):
            if chars[p] not in "\r\n":chars[p]=" "
    while i<len(s):
        if s.startswith("//",i):
            j=s.find("\n",i);j=len(s) if j<0 else j;blank(i,j);i=j
        elif s.startswith("/*",i):
            j=s.find("*/",i+2)
            if j<0:raise ValueError("unterminated block comment")
            j+=2;blank(i,j);i=j
        elif s[i] in ("'",'"'):
            q=s[i];j=i+1
            while j<len(s):
                if s[j]=="\\":j+=2
                elif s[j]==q:j+=1;break
                else:j+=1
            else:raise ValueError("unterminated quoted token")
            blank(i,j);i=j
        else:i+=1
    return "".join(chars)

def match_one(pattern,s):
    entries=list(re.finditer(pattern,mask_code(s),flags=re.M))
    if len(entries)!=1:raise ValueError(f"expected one audited syntactic shape; got {len(entries)}")
    return entries[0]
def block_end(s,start):
    m=mask_code(s)
    if m[start]!="{":raise ValueError("missing opening block")
    depth=0
    for i in range(start,len(m)):
        if m[i]=="{":depth+=1
        elif m[i]=="}":
            depth-=1
            if depth==0:return i+1
    raise ValueError("unterminated block")

def dynamic_transform(raw):
    if digest(raw)!=PIN:raise ValueError("unknown dynamic source SHA")
    guarded,edits=transform(raw,"200915")
    s=guarded.decode("utf-8")
    def span(a,b,new,label):
        nonlocal s
        old=s[a:b]
        edits.append(dict(operation=label,position=a,old_sha256=digest(old.encode()),new_sha256=digest(new.encode()),old_chars=len(old),new_chars=len(new)))
        s=s[:a]+new+s[b:]
    def exact(old,new,label,count=1):
        # Literal source identifiers are known input shapes; never match a hidden
        # occurrence unexpectedly. Record each exact edit in sequence.
        positions=[m.start() for m in re.finditer(re.escape(old),s)]
        if len(positions)!=count:raise ValueError(f"audit count mismatch {label}: {len(positions)} vs {count}")
        for a in reversed(positions):span(a,a+len(old),new,label)

    exact('#include "legacy_runtime.h"','#include "legacy_dynamic.h"',"dynamic header opt-in")
    decl=match_one(r'\bvoid[ \t]+DealWave[ \t]*\(int[ \t]+wave\)[ \t]*;',s)
    span(decl.start(),decl.end(),"/* migrated: helper body is moved into the owning coroutine below */","remove former helper declaration")
    fn=match_one(r'\bvoid[ \t]+DealWave[ \t]*\(int[ \t]+wave\)[ \t\r\n]*\{',s)
    body_start=fn.end()-1;end=block_end(s,body_start);body=s[body_start:end]
    body_sha=digest(body.encode())
    span(fn.start(),end,"/* migrated: helper body moved unchanged before await/field rewrites */","move helper definition")
    call=match_one(r'\bDealWave[ \t]*\(wave\)[ \t]*;',s)
    span(call.start(),call.end(),body,"inline original helper at sole callsite")
    # Four actual wait operations; old synchronous Script-thread blocks are
    # translated to exact held native coroutine waits.
    waits=list(re.finditer(r'(?m)^([ \t]*)WaitUntil\(([^,\r\n]+),[ \t]*wave\);[ \t]*$',s))
    if len(waits)!=4:raise ValueError("unexpected WaitUntil count")
    for m in reversed(waits):span(m.start(),m.end(),m[1]+"co_await ATime(wave, "+m[2]+");","explicit exact coroutine wait")
    loop=match_one(r'\bfor[ \t]*\(int wave = 1; wave < 21; \+\+wave\)[ \t\r\n]*\{',s)
    loop_end=block_end(s,loop.end()-1)
    span(loop_end,loop_end,"\n    });","close owning coroutine")
    span(loop.start(),loop.start(),"AvZ::LegacyDynamicBegin();\n    ACoLaunch([]() -> ACoroutine {\n    ","start owning coroutine after original startup registrations")
    exact("AvZ::TickRunner","AvZ::LegacyTickRunner","native periodic callback",2)
    exact("AvZ::MaidCheats::dancing","AvZ::StartMaidCheats","authorized native dancer mode")
    exact("AvZ::mainObject()->seedArray()","AvZ::LegacySeeds","owned current native seed view",3)
    # Add the actual call parentheses independently, preserving source shape.
    exact("AvZ::LegacySeeds","AvZ::LegacySeeds()","call owned seed view",3)
    exact("_clover->isUsable()","_clover.isUsable()","owned seed value instead of pointer")
    exact("AvZ::mainObject()->zombieArray()","AvZ::LegacyZombies()","owned private living native entity view",2)
    exact("AvZ::mainObject()->zombieTotal()","zombie.Count()","iterate exact same owned view",2)
    exact("AvZ::mainObject()->plantArray()","AvZ::LegacyPlants()","owned current native plant view")
    exact("AvZ::getPlantIndexs","AvZ::LegacyPlantIndices","native current plant indices")
    exact("AvZ::isZombieExist","AvZ::LegacyZombieExists","actual private living zombie test")
    exact("AvZ::cardNotInQueue","AvZ::Card","current held tick legal card action",2)
    exact("AvZ::shovelNotInQueue","AvZ::Shovel","current held tick legal shovel action")
    exact("cannon[ele].state()","cannon[ele].State()","actual observed cannon readiness state")
    cannon=match_one(r'\bfor[ \t]*\(const auto &ele : cannon_indexs\)[ \t\r\n]*\{',s)
    span(cannon.end(),cannon.end(),"\n        if (ele < 0) continue; // explicit safe absence handling; old negative native index was undefined","skip missing native cannon instead of undefined pointer access")
    if "WaitUntil(" in mask_code(s) or "mainObject()->" in mask_code(s) or "DealWave(" in mask_code(s):
        raise ValueError("unmapped active raw or blocked wait operation remains")
    result=s.encode("utf-8")
    return result,edits,body_sha

def reverse_ledger(original,converted):
    # Reversible byte-level hunks generated solely from the caller's input.
    # Sidecar is optional and local; never distributed with the product.
    old=original.splitlines(keepends=True);new=converted.splitlines(keepends=True)
    ends=[0]
    for line in new:ends.append(ends[-1]+len(line))
    hunks=[]
    for tag,i,j,k,l in difflib.SequenceMatcher(None,old,new,autojunk=False).get_opcodes():
        if tag=="equal":continue
        start,end=ends[k],ends[l]
        hunks.append(dict(start=start,end=end,converted_sha256=digest(converted[start:end]),
            original_b64=base64.b64encode(b"".join(old[i:j])).decode("ascii")))
    return dict(original_sha256=digest(original),converted_sha256=digest(converted),hunks=hunks)
def restore_bytes(converted,ledger):
    if digest(converted)!=ledger["converted_sha256"]:raise ValueError("converted source digest mismatch")
    restored=converted;boundary=len(converted)
    for h in reversed(ledger["hunks"]):
        a,b=h["start"],h["end"]
        if not (0<=a<=b<=boundary) or digest(converted[a:b])!=h["converted_sha256"]:
            raise ValueError("reverse hunk digest or range mismatch")
        restored=restored[:a]+base64.b64decode(h["original_b64"],validate=True)+restored[b:]
        boundary=a
    if digest(restored)!=ledger["original_sha256"] or digest(restored)!=PIN:raise ValueError("restored pinned source digest mismatch")
    return restored

def main():
    a=argparse.ArgumentParser();a.add_argument("source",type=Path);a.add_argument("--output",type=Path)
    a.add_argument("--accept-dynamic-private-port",action="store_true")
    a.add_argument("--reverse-ledger",type=Path,help="new optional local inverse ledger; contains caller-provided source fragments")
    a.add_argument("--restore-ledger",type=Path,help="restore a matching converted file to a new output, preserving exact original bytes")
    x=a.parse_args();raw=x.source.read_bytes()
    if x.restore_ledger is not None:
        if x.output is None or x.output.exists() or x.output.resolve()==x.source.resolve():raise SystemExit("restore requires a new output")
        restored=restore_bytes(raw,json.loads(x.restore_ledger.read_text()))
        with x.output.open("xb") as f:f.write(restored)
        print(json.dumps({"status":"RESTORED_PINNED_ORIGINAL","sha256":digest(restored)}));return 0
    result={"source_sha256":digest(raw),"version":"200915","original_release_commit":RELEASE_COMMITS["200915"],
        "sdk_commit":"a02205b9c4780ecff72a25431b1fe517cceb718c",
        "executed":False,"full_original_equivalence":False,
        "semantic_differences":["owned, compact living native private entity enumeration, not original memory addresses",
            "missing cannon negative index safely skipped instead of original undefined access",
            "exact native coroutine waits, fail closed when missed",
            "focused-fight close key only; menu close unsupported",
            "native held frame observation, same-tick legal command ordering; not instantaneous mutable native memory",
            "timed queue then periodic callbacks then coroutine; original internal thread order is not assumed",
            "whole original script runtime unverified"]}
    if digest(raw)!=PIN or not x.accept_dynamic_private_port or x.output is None:
        result["status"]="REJECT_NEEDS_PIN_AND_EXPLICIT_PORT_APPROVAL";print(json.dumps(result));return 3
    if x.output.exists() or x.output.resolve()==x.source.resolve():raise SystemExit("refuse overwrite")
    if x.reverse_ledger is not None and (x.reverse_ledger.exists() or x.reverse_ledger.resolve() in (x.source.resolve(),x.output.resolve())):
        raise SystemExit("inverse ledger requires distinct new output")
    out,edits,bodysha=dynamic_transform(raw)
    with x.output.open("xb") as fh:fh.write(out)
    if x.reverse_ledger is not None:
        ledger=reverse_ledger(raw,out)
        if restore_bytes(out,ledger)!=raw:raise RuntimeError("internal reverse ledger self-check failed")
        with x.reverse_ledger.open("x") as fh:json.dump(ledger,fh,indent=2)
    result.update(status="EMITTED_UNVERIFIED_DYNAMIC_PORT",sha256=digest(out),original_unchanged=digest(x.source.read_bytes())==PIN,
                  edits=edits,moved_helper_body_sha256=bodysha,reversible_local_ledger=x.reverse_ledger is not None,
                  compile_definitions=["PVZNEXT_LEGACY_EXACT_ROSTER_PORT","PVZNEXT_LEGACY_FIGHT_CLOSE_PORT"],
                  required_profiles=["isolated-private-exact-roster-preserveFlagBungees=true","private-entities-with-native-armour",
                   "exact-sync","native-seed-cooldown","cobs","cob-state","fight-hooks","board-keys","reload-cancel-key=Q","private-maid"])
    print(json.dumps(result,ensure_ascii=False));return 0
if __name__=="__main__":sys.exit(main())
