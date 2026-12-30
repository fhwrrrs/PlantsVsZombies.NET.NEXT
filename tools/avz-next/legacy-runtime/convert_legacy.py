#!/usr/bin/env python3
"""Exact-source prototype, no automatic conversion of unknown or blocked scripts."""
import argparse, hashlib, json, re, sys
from pathlib import Path
PINS={
"28f848cf990cc9bdef91b687df73dd5446c8b7717b1682ad632089d8557d3053":("200710",["string-deck-select","old-error-dialog","plant-fixer-dynamic","RangeIn","repeat-close-key","original-roster"]),
"015cea1e4a7f713566b4eb9650d31a6eaa3dd179f80d2297a0f28b04bbcb1bf9":("200915",["legacy-TickRunner","live-mutable-mainObject","WaitUntil","plant-card-slot-queries","repeat-close-key","original-roster"]),
"c4ba6e3425f0e346f994c53dfdcd4519232b8037981c86ce45aaea9d727799d7":("201226",["per-wave-ordered-50-slot-roster","original-roster","negative-time-native-lead-proof","private-wavelength-and-maid-host-profile"]),
"9b07be2beb69ed5b275bc918746e55c75ca789068af12780f0e016f2b1bcbb4b":("210820",["key-event-native-coordinate-invalid-fallback-difference","repeat-close-key","negative-time-native-lead-proof","roof-repair-effect-multi-card-native-proof","original-roster"]),
"b4d59b3fea4db4096f69ea1dae88b4c2e896e0a5fb286d8c6dd4c7a972f70c7d":("211212",["key-event-native-coordinate-invalid-fallback-difference","repeat-close-key","private-maid-host-profile","original-roster"]),
"789f9b6c77756779945e5228efb2e3630e52de5464d540718327aff0283aa96a":("220630",[]),
}
def digest(b):return hashlib.sha256(b).hexdigest()
def verified_sample_group(root):
    """Audit the stated six exact files or stop without publishing a zero/partial result."""
    rows = [(p, p.read_bytes()) for p in sorted(root.glob("*/*.cpp"))]
    if len(rows) != len(PINS) or {digest(raw) for _, raw in rows} != set(PINS):
        raise ValueError(f"expected all {len(PINS)} distinct pinned legacy samples; found {len(rows)} files")
    return rows

def transform(raw,version,*,guard_only=False):
    # Process one physical line at a time. No regex is allowed to consume a
    # newline or the first code line inside a matched preprocessor branch.
    text=raw.decode("utf-8-sig")
    lines=text.splitlines(keepends=True);out=[]
    counts={"outer guard":0,"version guard":0,"diagnostic punctuation":0,
        "explicit runtime adapter":0,"runtime registration entry":0,"explicit namespace migration":0}
    needs_namespace=not guard_only and not any(line.strip()=="using namespace AvZ;" for line in lines)
    expected_code=[];actual_code=[]
    for line in lines:
        body=line.rstrip("\r\n");ending=line[len(body):]
        if re.fullmatch(r'[ \t]*#[ \t]*ifdef[ \t]+__AVZ_VERSION__[ \t]*',body):
            result="#if 1 /* exact pinned source branch */";counts["outer guard"]+=1
        elif re.fullmatch(r'[ \t]*#[ \t]*if[ \t]+__AVZ_VERSION__[ \t]*==[ \t]*'+version+r'(?:[ \t]*//[^\r\n]*)?[ \t]*',body):
            result="#if 1 /* exact historical branch selected */";counts["version guard"]+=1
        elif re.fullmatch(r'[ \t]*#[ \t]*error[ \t]+您的版本号与此脚本不对应！[ \t]*',body):
            result='#error "Original historical release branch only"';counts["diagnostic punctuation"]+=1
        elif re.match(r'[ \t]*#[ \t]*(?:if|ifdef)\b',body) and '__AVZ_VERSION__' in body:
            raise ValueError("unexpected version conditional")
        elif not guard_only and body.strip()=='#include "avz.h"':
            result=f"#define PVZNEXT_LEGACY_PRESERVE_FLAG_BUNGEES {int(version!='220630')}"+ending+'#include "legacy_runtime.h"';counts["explicit runtime adapter"]+=1
            if needs_namespace:
                result+=ending+"using namespace AvZ;";counts["explicit namespace migration"]+=1
        elif not guard_only and re.fullmatch(r'[ \t]*void[ \t]+Script[ \t]*\([ \t]*\)[ \t]*',body):
            result=body.replace("Script","AScript",1);counts["runtime registration entry"]+=1
            expected_code.append(result+ending);actual_code.append(result+ending)
        else:
            result=body
            # Every ordinary source line must remain byte-identical; changes
            # are limited to named guards, include and sole entry rename.
            if not body.lstrip().startswith('#'):
                expected_code.append(line);actual_code.append(result+ending)
        out.append(result+ending)
    if counts["outer guard"]<1 or counts["version guard"]!=counts["outer guard"]:
        raise ValueError("incorrect pinned source branch count")
    if not guard_only and (counts["explicit runtime adapter"]!=1 or counts["runtime registration entry"]!=1):
        raise ValueError("unexpected include or entry count")
    if expected_code!=actual_code:raise ValueError("ordinary source code changed")
    # Independent post-transform comparison, ignoring only exact permitted lines.
    normalized=[]
    for line in ''.join(out).splitlines(keepends=True):
        if line.lstrip().startswith('#'):continue
        if needs_namespace and line.strip()=="using namespace AvZ;":
            needs_namespace=False;continue
        normalized.append(line)
    if normalized!=expected_code:raise ValueError("non-preprocessor source line preservation failure")
    edits=[{"operation":label,"occurrences":n} for label,n in counts.items()]
    return ''.join(out).encode("utf-8"),edits

RELEASE_COMMITS={
    "200710":"1410a4132c573788a67381c1d78b7c9034065f44","200915":"82d02d71faff6119b2d37be67140c893a933ce44",
    "201226":"694bfa212db682aae0736c0464578d49698f0815",
    "210820":"baab3fb24f19c77c0b965b0a82f4c5c50e87f083",
    "211212":"1559b9424316b37aca4e1360ecbadf648a844b14",
    "220630":"4668cbc6de887d677ec6dab2ae0fd8772cf8bc72"}
def main():
    a=argparse.ArgumentParser()
    a.add_argument("source",type=Path);a.add_argument("--output",type=Path)
    a.add_argument("--accept-unverified-port",action="store_true")
    modes=a.add_mutually_exclusive_group()
    modes.add_argument("--accept-private-exact-roster-port",action="store_true")
    modes.add_argument("--accept-live-exact-roster-port",action="store_true")
    modes.add_argument("--accept-natural-roster-port",action="store_true")
    a.add_argument("--accept-fight-close-port",action="store_true")
    x=a.parse_args();raw=x.source.read_bytes();sha=digest(raw)
    if sha not in PINS:
        print(json.dumps({"status":"REJECT_UNKNOWN_SOURCE","sha256":sha}));return 3
    ver,oldblockers=PINS[sha]
    # Runtime ports below are explicit migration choices, not claims of
    # end-to-end execution or exact original local-memory timing.
    blockers={
       "200710":["native-full-script-timing-and-maintenance-not-tested","menu-close-not-supported"],
       "200915":["dynamic-coroutine-and-current-frame-view-source-conversion-not-implemented"],
       "201226":["native-full-script-negative-time-and-wavelength-cohort-not-tested"],
       "210820":["native-full-script-roof-repair-and-key-events-not-tested","menu-close-not-supported"],
       "211212":["native-full-script-timing-and-key-events-not-tested","menu-close-not-supported"],
       "220630":["native-full-script-timing-and-cannon-cohort-not-tested"],
    }[ver]
    needs_close=ver in ("200710","210820","211212")
    result={"source_sha256":sha,"source_version":ver,"original_release_commit":RELEASE_COMMITS[ver],
        "sdk_commit":"388133ba7fa133666c867a6fb9bc5022e7b36dbb",
        "semantic_limitations":blockers,"historical_preserve_flag_bungees":ver!="220630",
        "execution_proven":False,"full_original_equivalence":False}
    if ver=="200915":
        result["status"]="REJECT_REQUIRES_DYNAMIC_CONVERTER";result["converter"]="dynamic_convert.py --accept-dynamic-private-port";print(json.dumps(result,ensure_ascii=False));return 3
    if not x.accept_unverified_port or x.output is None or not (x.accept_private_exact_roster_port or x.accept_live_exact_roster_port or x.accept_natural_roster_port):
        result["status"]="REJECT_NEEDS_EXPLICIT_PORT_APPROVAL_AND_NEW_OUTPUT";print(json.dumps(result,ensure_ascii=False));return 3
    if x.accept_natural_roster_port and ver!="220630":
        result["status"]="REJECT_NATURAL_ROSTER_FOR_THIS_SAMPLE";print(json.dumps(result,ensure_ascii=False));return 3
    if needs_close and not x.accept_fight_close_port:
        result["status"]="REJECT_MENU_CLOSE_LIMITATION_NOT_APPROVED";print(json.dumps(result,ensure_ascii=False));return 3
    out,edits=transform(raw,ver)
    if x.output.resolve()==x.source.resolve() or x.output.exists():raise SystemExit("refuse overwrite")
    with x.output.open("xb") as fh:fh.write(out)
    defines=["PVZNEXT_LEGACY_EXACT_ROSTER_PORT" if x.accept_private_exact_roster_port else "PVZNEXT_LEGACY_LIVE_EXACT_ROSTER_PORT" if x.accept_live_exact_roster_port else "PVZ_NEXT_NATURAL_ROSTER_PORT"]
    if x.accept_live_exact_roster_port:defines.append("PVZNEXT_LEGACY_PRESERVE_FLAG_BUNGEES="+str(int(ver!="220630")))
    if needs_close:defines.append("PVZNEXT_LEGACY_FIGHT_CLOSE_PORT")
    result.update(status="EMITTED_COMPILE_ONLY_PORT",sha256=digest(out),edits=edits,
                  compile_definitions=defines,original_unchanged=digest(x.source.read_bytes())==sha,
                  profile="isolated-private-exact-roster" if x.accept_private_exact_roster_port else "legacy-exact-roster-only-live" if x.accept_live_exact_roster_port else "natural-roster-different-from-original")
    print(json.dumps(result,ensure_ascii=False));return 0
if __name__=="__main__":sys.exit(main())
