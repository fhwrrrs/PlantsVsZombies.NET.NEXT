"""Verify pinned author's priority/candidate and wave schedule regions.
Only mechanically accepted lambda spelling differences are normalized.
This is a static assertion, not executing the author's strategy.
"""
if not __debug__:raise SystemExit("QA assertions disabled: run Python without -O/-OO")
from pathlib import Path
import argparse,json,re
from temporal_convert import transform,sha

def normalized(b):
    return b.decode("utf-8-sig").replace("\r\n","\n")

def region(s,start,end=None):
    if s.count(start)!=1:raise ValueError("strategy region anchor changed: "+start)
    a=s.index(start)
    if end is None:return s[a:]
    if s.count(end)!=1:raise ValueError("strategy region end changed: "+end)
    b=s.index(end,a)
    return s[a:b]

def lambda_spelling(s):
    return re.sub(r'(\[=\]|\[=, list = std::move\(list\)\])\s*\(\)\s*(?=->|mutable)',r'\1 ',s)

def candidates(s):
    return "\n".join(line for line in s.splitlines() if re.match(r"^\s*const std::vector<AGrid> _(copy)?CraterList\s*=",line))

def check(source):
    generated,report=transform(source)
    old={f:normalized((source/f).read_bytes()) for f in ("main.cpp","processor.h","avz_more.h")}
    new={f:normalized(generated[f]) for f in old}
    pieces={}
    def exact(name,one,two):
        if one!=two:raise ValueError("unexpected strategy-region change: "+name)
        pieces[name]={"sha256":sha(one.encode()),"bytesCompared":len(one.encode()),"identical":True}
    exact("five-wave-schedules-and-tail",lambda_spelling(region(old["main.cpp"],"void SlowLevel()\n{")),lambda_spelling(region(new["main.cpp"],"void SlowLevel()\n{")))
    for label,begin,end in (
      ("land-ash-and-endwave-choices","void PutNuclearOnGround(std::vector<AGrid> list)\n{","void SlowLevel()\n{"),
      ):
        exact(label,lambda_spelling(region(old["main.cpp"],begin,end)),lambda_spelling(region(new["main.cpp"],begin,end)))
    exact("nuclear-candidate-lists",candidates(old["processor.h"]),candidates(new["processor.h"]))
    assert len(candidates(old["processor.h"]).splitlines())==2
    for label,begin,end in (
      ("cherry-target-order","    void _UpdateCherryGrid(PlaceType place_type)","    void _GetNuclearGrid()"),
      ("normal-nuclear-target-order","    void _GetNuclearGrid()","    void _GetCopyNuclearGrid()"),
      ("imitated-nuclear-target-order","    void _GetCopyNuclearGrid()","    void _GetIceGrid()"),
    ):
        before=region(old["processor.h"],begin,end);after=region(new["processor.h"],begin,end)
        if label=="cherry-target-order":
            # The fixed loop starts at zero; nonnegative std::size_t preserves
            # every original candidate index while satisfying strict C++20.
            if after.count("for (std::size_t i = 0; i < gridList.size(); ++i)")!=1:raise ValueError("unexpected cherry index spelling")
            after=after.replace("for (std::size_t i = 0; i < gridList.size(); ++i)","for (int i = 0; i < gridList.size(); ++i)")
        exact(label,before,after)
    exact("native-target-defense-formulas",region(old["avz_more.h"],"inline std::pair<int, int> GetDefenseRange(","inline bool JudgeHit("),region(new["avz_more.h"],"inline std::pair<int, int> GetDefenseRange(","inline bool JudgeHit("))
    return {"originalCommit":report["original_commit"],"sourceSha256":report["input_sha256"],"regions":pieces,"mechanicalNormalizationOnly":"CRLF/BOM, empty lambda parameter list, cherry nonnegative loop index type", "externalExecuted":False,"scope":"Selected strategy-critical regions; mapping and runtime differences remain separately documented."}
if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("source",type=Path);ap.add_argument("report",type=Path)
    args=ap.parse_args();src=args.source.resolve(strict=True);out=args.report.resolve()
    if out.exists() or out.is_relative_to(src):raise ValueError("distinct new report path required")
    data=check(src);out.write_text(json.dumps(data,ensure_ascii=False,indent=2));print("Preserved",len(data["regions"]),"pinned strategy-critical regions; original author not executed")
