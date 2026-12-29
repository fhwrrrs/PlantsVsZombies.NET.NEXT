#!/usr/bin/env python3
"""Syntax-check exact, separately scoped FE function excerpts against NEXT AvZ2.

Only whitelisted complete original functions with ordinary/observable
semantics are parsed; no original plugin, address helper implementation,
legacy SDK includes, project build files, or untrusted executable is loaded.
The temporary TU contains only original pinned byte spans and standard/NEXT
SDK includes. It is never linked/executed or stored in the repository.
"""
import argparse
import hashlib
import json
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
from audit import read_pinned, PIN

PREAMBLE = b"""#include <algorithm>
#include <cmath>
#include <functional>
#include <iterator>
#include <unordered_set>
#include <utility>
#include <vector>
#include <avz.h>
"""
# Each tuple is (source filename, inclusive 1-based start, inclusive end).
# Class/namespace delimiters below are also byte-exact original spans: no
# simulated declarations or substitute implementations are supplied.
JUDGE_OPEN=("global.h",17,18)
JUDGE_CLOSE=("global.h",157,157)
CRESC_OPEN=("avz_more.h",9,9)
CRESC_CLOSE=("avz_more.h",228,228)
CASES = {
 "visible_plant_hp": {
   "functions":["PlantHp"],
   "spans":[("global.h",182,186)],
 },
 "visible_judge": {
   "functions":["Judge::IsExistAsh","Judge::IsZombieExist","Judge::IsExist"],
   "spans":[JUDGE_OPEN,("global.h",60,71),("global.h",89,99),JUDGE_CLOSE],
 },
 "coordinate_and_range": {
   "functions":["cresc::GetPlantCoord","cresc::GetDefenseRange","cresc::GetExplodeDefenseRange"],
   "spans":[CRESC_OPEN,("avz_more.h",42,50),("avz_more.h",55,67),("avz_more.h",70,82),CRESC_CLOSE],
 },
 # Current visible-age support permits this exact FE predicate.
 "refresh_zombie_dependency": {
   "functions":["Judge::IsZombieExist","Judge::IsRefreshZombie"],
   "spans":[JUDGE_OPEN,("global.h",89,92),("global.h",102,105),JUDGE_CLOSE],
 },
 "seed_elapsed_cooldown_dependency": {
   "functions":["cresc::CardCD"],
   "spans":[CRESC_OPEN,("avz_more.h",170,181),CRESC_CLOSE],
 },
 "preview_type_queries": {
   "functions":["cresc::TypeExist","cresc::TypeOr","cresc::TypeAnd"],
   "spans":[CRESC_OPEN,("avz_more.h",184,188),("avz_more.h",191,198),("avz_more.h",201,208),CRESC_CLOSE],
 },
 "plant_placement_rules": {
   "functions":["cresc::Plantable","Judge::IsExistAsh","Judge::CanPlant(APlantType,int,int)","Judge::CanPlant(APlantType,AGrid)"],
   "spans":[CRESC_OPEN,("avz_more.h",163,167),CRESC_CLOSE,JUDGE_OPEN,("global.h",60,86),JUDGE_CLOSE],
 },
 "visible_attack_animation": {
   "functions":["Judge::HammerRate"],
   "spans":[JUDGE_OPEN,("global.h",110,114),("global.h",145,145),("global.h",156,157)],
 },
 "visible_geometry_cherry": {
   "functions":["HasIntersection","cresc::GetPlantCoord","Judge::IsCherryExplode","Judge::_GetDefenseRange"],
   "spans":[("util.h",10,21),CRESC_OPEN,("avz_more.h",42,50),CRESC_CLOSE,JUDGE_OPEN,("global.h",138,143),("global.h",145,153),JUDGE_CLOSE],
 },
 "visible_explosion_geometry": {
   "functions":["cresc::GetPlantCoord","cresc::GetExplodeDefenseRange","cresc::JudgeExplode"],
   "spans":[CRESC_OPEN,("avz_more.h",42,50),("avz_more.h",70,82),("avz_more.h",94,108),CRESC_CLOSE],
 },
 "visible_place_items": {
   "functions":["Judge::IsExistLadder","cresc::DoomCD(int,int)","cresc::DoomCD(AGrid)"],
   "spans":[CRESC_OPEN,("avz_more.h",111,123),CRESC_CLOSE,JUDGE_OPEN,("global.h",20,27),JUDGE_CLOSE],
 },
 "white_level_callback_dependencies": {
   "functions":["WhiteLevel"],
   "spans":[("util.h",24,37),("main.cpp",53,61),("main.cpp",169,169),
             CRESC_OPEN,("avz_more.h",184,188),CRESC_CLOSE,("main.cpp",495,518)],
 },
}
SUCCESS_CASES={"visible_plant_hp","visible_judge","coordinate_and_range","refresh_zombie_dependency","seed_elapsed_cooldown_dependency","preview_type_queries","plant_placement_rules","visible_attack_animation","visible_geometry_cherry","visible_explosion_geometry","visible_place_items"}

def exact_span(files,span):
    src,first,last=span
    lines=files[src].splitlines(keepends=True)
    if not 1 <= first <= last <= len(lines):
        raise ValueError(f"invalid original span: {span}")
    return b"".join(lines[first-1:last])

def run(args):
    files=read_pinned(args.checkout)
    sdk=args.include.resolve()
    header=sdk/"avz.h"
    if not header.is_file():
        raise FileNotFoundError(header)
    # Capture the independent self-contained v2 SDK header once, so concurrent
    # local SDK edits cannot make the six compiler cases use different versions.
    sdk_bytes=header.read_bytes()
    local_utils=(sdk/"avz_local_utils.h").read_bytes()
    compiler=shutil.which(args.cxx)
    if not compiler:
        raise FileNotFoundError(args.cxx)
    compiler=str(Path(compiler).resolve())
    environment={"PATH":"/usr/bin:/bin","LC_ALL":"C","LANG":"C"}

    def invoke(argv):
        return subprocess.run([compiler,*argv],stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                              timeout=45,env=environment,text=True)
    report={"commit_pin":PIN,
            "header_sha256":hashlib.sha256(sdk_bytes).hexdigest(),
            "local_utils_sha256":hashlib.sha256(local_utils).hexdigest(),
            "compiler":invoke(["--version"]).stdout.splitlines()[0],
            "compiler_mode":"-std=c++23 -pedantic-errors -fsyntax-only",
            "scope":"byte-exact independent function ranges; no link, no execution, no entire original translation unit/plugin",
            "cases":{}}
    with tempfile.TemporaryDirectory(prefix="fe-original-syntax-only-") as tmp:
        d=Path(tmp)
        include=d/"next-include"
        include.mkdir()
        (include/"avz.h").write_bytes(sdk_bytes)
        (include/"avz_local_utils.h").write_bytes(local_utils)
        for test,case in CASES.items():
            data=bytearray(PREAMBLE)
            details=[]
            for span in case["spans"]:
                original=exact_span(files,span)
                # No line-ending normalization or source rewrite.
                data.extend(original)
                # A final source line may be EOF without a line terminator.
                if not original.endswith(b"\n"): data.extend(b"\n")
                details.append({"file":span[0],"lines":list(span[1:]),"bytes":len(original),
                                "sha256":hashlib.sha256(original).hexdigest()})
            f=d/(test+".cpp")
            f.write_bytes(data)
            p=invoke(["-std=c++23","-pedantic-errors","-fsyntax-only",
                      "-fno-diagnostics-show-caret","-fmax-errors=12",
                      "-I"+str(include),str(f)])
            diagnostics=[line.replace(str(d)+"/","") for line in p.stderr.splitlines()
                         if "error:" in line]
            report["cases"][test]={"original_functions":case["functions"],"spans":details,
                "compiled":p.returncode==0,"exit":p.returncode,"diagnostic_errors":diagnostics,
                "translation_unit_sha256":hashlib.sha256(data).hexdigest()}
    # We confirm intended positives or report a failing positive as a regression.
    report["positive_cases_ok"]=all(report["cases"][name]["compiled"] for name in SUCCESS_CASES)
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout",type=Path)
    parser.add_argument("--include",type=Path,default=Path(__file__).resolve().parents[3]/"tools/avz-next/v2rt/include")
    parser.add_argument("--cxx",default="g++")
    args=parser.parse_args()
    report=run(args)
    print(json.dumps(report,indent=2,ensure_ascii=False,sort_keys=True))
    return 0 if report["positive_cases_ok"] else 1

if __name__=="__main__":raise SystemExit(main())
