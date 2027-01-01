#!/usr/bin/env python3
"""Prepare an external, reviewed local source copy. Never compile or launch."""
import argparse,hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from temporal_convert import transform,PINS
from strict_gate import inspect_pair
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source",type=Path)
    ap.add_argument("output",type=Path,help="fresh external directory (outside this repository)")
    x=ap.parse_args();src=x.source.resolve(strict=True);out=x.output.resolve()
    here=Path(__file__).resolve().parent; repo=here.parents[3]
    if out==repo or repo in out.parents or out.exists() or out==src or out in src.parents or src in out.parents:
        ap.error("output must be a fresh external directory unrelated to input or repository")
    sdk=here.parent/"include/avz.h"
    pins=json.loads((here/"strict-source-pins.json").read_text("utf8"))
    pin=pins["../include/avz.h"]
    if any(hashlib.sha256((here/name).read_bytes().replace(b"\r\n",b"\n")).hexdigest()!=digest for name,digest in pins.items()):
        raise ValueError("reviewed runtime source group has changed")
    if hashlib.sha256(sdk.read_bytes().replace(b"\r\n",b"\n")).hexdigest()!=pin:
        raise ValueError("SDK source hash differs from this reviewed mapping")
    raw={f:(src/f).read_bytes() for f in PINS};gen,meta=transform(src)
    checks=inspect_pair(raw,gen)
    if not all(checks[k] for k in ("unchanged_fume_method","two_plain_fume_calls","independent_wait_untouched","original_ice_and_doom","original_qrmd_call","no_added_pretick")):
        raise ValueError("source strategy invariant failed")
    if any((src/f).read_bytes()!=raw[f] for f in PINS):raise ValueError("input changed during read")
    out.mkdir(parents=False,exist_ok=False)
    for f,b in gen.items():
        with (out/f).open("xb") as fh:fh.write(b)
    with (out/"mapping.json").open("x",encoding="utf8") as fh:
        json.dump(dict(meta,checks=checks,launched=False),fh,ensure_ascii=False,indent=2)
    print(json.dumps(dict(prepared=True,sourceUnchanged=True,launched=False,files=len(gen))))
if __name__=="__main__":
    try:main()
    except (OSError,ValueError) as ex:
        print(f"refused: {ex}",file=sys.stderr);raise SystemExit(3)
