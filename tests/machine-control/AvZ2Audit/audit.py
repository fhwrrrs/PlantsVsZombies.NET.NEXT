#!/usr/bin/env python3
"""Read-only audit of one exact FE checkout, with no source execution or plugin build.

The only external-source compiler invocation is PREPROCESSOR only, against an
isolated temporary copy of the five pinned source files. No real SDK/plugin
headers or executables are fetched, copied, loaded, compiled or linked. The
self-written compiler probes are independent and use -fsyntax-only.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile

PIN="11217f6d6be5396e361edb6ac92584f47ee06297"
DIGEST={
 "main.cpp":"e55757867e577bd2a78423199ec6e440b3e24f2e98e42ebeb9b96f0a5c92add8",
 "avz_more.h":"8ae7cb5b72f437cde4c37ddcd4fa7f445d712f77b1abe01d858c8c48dff8e29e",
 "global.h":"03a56794c506beb8f8497e70ffc0d9fdf98d525177f8bcdc0a4092c58b1d12fd",
 "processor.h":"b9a2c65bb62f2fb5d2bb3a88ab1718e6da7ec4ed48cac83ed2775abe8cf18267",
 "util.h":"851e8778c249a22546c23ac1752f5d34a68ad20dfbf745522c24b3887573c879",
 "README.md":"a1e725cb57e517520615ac9bfaa622e3c889946849ac0e50f4aaa0cb56ed8dc3",
 "LICENSE":"33672ecc99e506d5d38710215300c3cf29a81ef3266eb5e5ac7505552c6e2862",
}
SOURCES=tuple(n for n in DIGEST if n.endswith((".cpp",".h")))
# Lexer only for inventory: remove comments, character/string and raw strings,
# preserving all line breaks, so inactive branches remain listed with evidence.
MASK=re.compile(r'''(?:u8|u|U|L)?R"(?P<rawdelim>[^\s\\()]{0,16})\([\s\S]*?\)(?P=rawdelim)"|//[^\n]*|/\*[\s\S]*?\*/|(?:u8|u|U|L)?"(?:\\.|[^"\\])*"|(?:u8|u|U|L)?'(?:\\.|[^'\\])*' ''', re.X)
CALL=re.compile(r"\b(A[A-Z][A-Za-z0-9_]*|MRef|MVal|EnableModsScoped|MessageBoxW|GetAsyncKeyState)\b(?=\s*(?:\(|<|::))")
MEMBER=re.compile(r"(?:->|\.)\s*([A-Z][A-Za-z0-9_]*)\s*\(")
FEATURES=(
 "AScript","ACoroutine","AStateHook","AOperation","ATickRunner","AConnect","ACoLaunch","co_await",
 "ATime","ANowTime","ANowWave","ANowDelayTime","ASelectCards","ACard","AShovel",
 "AGetSeedIndex","AIsSeedUsable","AGetPlantIndex","AGetPlantIndices","AGetPlantPtr",
 "AGetMainObject","AGetPvzBase","AGetZombieTypeList","AAliveFilter","aAlivePlantFilter",
 "aAliveZombieFilter","aAlivePlaceItemFilter","AIsZombieExist","aRandom","ARangeIn",
 "AGetZombieAbscissas","MRef","MVal","AAsm","GetPlantRejectType","ASetPlantActiveTime",
 "ASetGameSpeed","ASetReloadMode","ASkipTick","SetImprovePerformance","EnableModsScoped",
 "AccelerateGame","RemoveFog","AOnAfterInject","AOnEnterFight","AOnExitFight","AOnBeforeScript",
 "ABackToMain","AEnterGame","MessageBoxW","GetAsyncKeyState","ATerminate","ALogger",
)
def masked(src):
    return MASK.sub(lambda m: "".join("\n" if ch=="\n" else " " for ch in m.group()),src)

def read_pinned(root):
    result={}
    for name,digest in DIGEST.items():
        p=root/name
        st=p.lstat()
        if not stat.S_ISREG(st.st_mode) or st.st_size>128*1024:
            raise ValueError(f"{name}: not a bounded regular file")
        # O_NOFOLLOW also protects against an unexpected symlink replacement.
        fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
        with os.fdopen(fd,"rb") as f:
            data=f.read(128*1024+1)
        if hashlib.sha256(data).hexdigest()!=digest:
            raise ValueError(f"{name}: not the audited pinned bytes")
        result[name]=data
    return result

def inventory(files):
    rows={}; feature_map={feature:[] for feature in FEATURES}
    for name in SOURCES:
        code=files[name].decode("utf-8-sig")
        m=masked(code)
        calls=Counter(CALL.findall(m));members=Counter(MEMBER.findall(m))
        rows[name]={"api_lexical_counts":dict(sorted(calls.items())),
                    "member_name_counts":dict(sorted(members.items())),
                    "include_names":re.findall(r'^\s*#\s*include\s*[<"]([^>"]+)[>"]',code,re.M),
                    "co_await_count":len(re.findall(r"\bco_await\b",m))}
        for token in FEATURES:
            lines=[m.count("\n",0,x.start())+1 for x in re.finditer(r"\b"+token+r"\b",m)]
            if lines: feature_map[token].append({"file":name,"line_numbers":lines})
    return {"files":rows,"features":feature_map}

# These probes are newly written and intentionally do not include any AvZ header.
PORTABLE_PROBE=r"""
#include <algorithm>
#include <array>
#include <coroutine>
#include <format>
#include <unordered_set>
struct LocalTask {
  struct promise_type {
    LocalTask get_return_object() { return {}; }
    std::suspend_always initial_suspend() noexcept { return {}; }
    std::suspend_always final_suspend() noexcept { return {}; }
    void return_void() {}
    void unhandled_exception() {}
  };
};
LocalTask local_wait() { co_await std::suspend_always{}; }
void language_probe() {
  std::array<int, 3> xs{2,3,1}; std::ranges::sort(xs);
  std::unordered_set<int> known{1,2,3};
  auto choose = [known]() -> bool { return known.contains(1); };
  auto label = std::format("{}", choose());
}
"""
LAMBDA_PROBE=r"""void syntax_only() {
  int x=1; auto trailing=[x] -> int { return x; }; (void)trailing;
}"""
def compile_check(cxx,files):
    # Only known executable from our toolchain. No inherited CPATH/CPLUS_INCLUDE_PATH
    # or build-script/environment compiler wrapper configuration.
    compiler=shutil.which(cxx)
    if compiler is None: raise FileNotFoundError(cxx)
    compiler=str(Path(compiler).resolve())
    env={"PATH":"/usr/bin:/bin", "LC_ALL":"C","LANG":"C"}
    def run(args,stdin=None,cwd=None):
        return subprocess.run([compiler,*args],input=stdin,text=True,stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE,timeout=30,env=env,cwd=cwd)
    version=run(["--version"]).stdout.splitlines()[0]
    portable=run(["-std=c++20","-pedantic-errors","-fsyntax-only","-x","c++","-"],PORTABLE_PROBE)
    lambda20=run(["-std=c++20","-pedantic-errors","-fsyntax-only","-x","c++","-"],LAMBDA_PROBE)
    lambda23=run(["-std=c++23","-pedantic-errors","-fsyntax-only","-x","c++","-"],LAMBDA_PROBE)
    with tempfile.TemporaryDirectory(prefix="fe-audit-no-plugins-") as d:
        # Exact pinned bytes; no extraction and no other files from the checkout.
        for name in SOURCES: (Path(d)/name).write_bytes(files[name])
        result=run(["-std=c++23","-E","-nostdinc","-nostdinc++","-fno-diagnostics-show-caret",
                    "-x","c++","main.cpp","-o",os.devnull],cwd=d)
        # Only preserve abstract diagnostics; never forward raw source bodies.
        required="GetZombieAbscissas" in result.stderr
        missing_sdk="libavz.h" in result.stderr and "No such file" in result.stderr
        assert result.returncode!=0 and required and missing_sdk, "unexpected preflight; do not proceed"
    return {"compiler":version,
            "independent_cpp20_coroutine_ranges_format_contains":portable.returncode==0,
            "independent_omitted_lambda_parameters_strict_cpp20":lambda20.returncode==0,
            "independent_omitted_lambda_parameters_strict_cpp23":lambda23.returncode==0,
            "original_preprocess_exit":result.returncode,
            "required_prediction_plugin_missing":required,
            "legacy_libavz_header_missing":missing_sdk,
            "original_preprocess":"BLOCKED EXPECTED; no full syntax compilation, no object, no link, no execution"}

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("checkout",type=Path)
    ap.add_argument("--cxx",default="g++")
    args=ap.parse_args()
    files=read_pinned(args.checkout)
    report={"source_commit_pin":PIN,"hashes":DIGEST,"inventory":inventory(files),
            "preflight":compile_check(args.cxx,files)}
    print(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True))
if __name__=="__main__":main()
