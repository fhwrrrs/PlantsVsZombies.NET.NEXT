"""Exact-author candidate preflight. Never starts or emits a runnable strategy.
Exit 0 reserved for an approved complete profile; 4 is an honest semantic blocker.
"""
import argparse, hashlib, json
from pathlib import Path
SDK_SHA="552c0648a832255b3a524afe55281eac57b5d3725307b5dff9f94adfe7792c06"
def sha(b): return hashlib.sha256(b).hexdigest()
def text(b): return b.decode("utf-8-sig").replace("\r\n","\n")
def body(s, head, indent):
    start=s.index(head)
    end=s.index("\n"+indent+"}",start)+len(indent)+2
    return s[start:end]
def inspect_pair(raw, mapped):
    a,b=map(text,[raw["processor.h"],mapped["processor.h"]])
    og,mg=map(text,[raw["global.h"],mapped["global.h"]])
    fume="void _FixFumeShroom()"
    ao,bo=(body(s,fume,"    ") for s in (a,b))
    wait="    ACoLaunch([=]() -> ACoroutine {\n        co_await [=] { return cresc::Plantable(type, row, col); };\n        ACard(plant_type, row, col);\n    });"
    ice="co_await [this] { return CheckPlant(_iceGrid, AICE_SHROOM); };"
    doom="co_await [=] { return CheckPlant(NuclearGrid, ADOOM_SHROOM); };"
    return dict(
        unchanged_fume_method=(ao==bo), fume_hash=sha(bo.encode()), author_fume_hash=sha(ao.encode()),
        two_plain_fume_calls=bo.count("UseCard(AFUME_SHROOM, row, col);")==2,
        independent_wait_untouched=og.count(wait)==mg.count(wait)==1 and "repairOwner" not in mg and "TemporalPlantIntent::wait(" not in mg,
        original_ice_and_doom=all(a.count(x)==b.count(x)==1 for x in (ice,doom,"ASetPlantActiveTime(AICE_SHROOM, 100);","ASetPlantActiveTime(ADOOM_SHROOM, 100);")) and "CorrectOriginalObservedAshEffect" not in b,
        original_qrmd_call=(og.count("auto zombie_index = zombie->Index();")==mg.count("auto zombie_index = zombie->Index();")==1 and og.count("_qrmd::AGetZombieAbscissas(zombie_index, time);")==mg.count("_qrmd::AGetZombieAbscissas(zombie_index, time);")==1),
        no_added_pretick="_BeforeTick" not in a and "_BeforeTick" not in b)
def original_entry(transform,pins):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path);p.add_argument("--output",type=Path)
    p.add_argument("--sdk",type=Path,required=True,help="final R62 SDK header")
    p.add_argument("--compare-existing",type=Path,help="optional local legacy conversion for read-only comparison")
    x=p.parse_args()
    try:
        orig={f:(x.source/f).read_bytes() for f in pins}
        if {f:sha(v) for f,v in orig.items()}!=pins: raise ValueError("author input file hash mismatch; not accepted")
        sdk=sha(x.sdk.read_bytes().replace(b"\r\n",b"\n"))
        candidate_dir=Path(__file__).resolve().parent
        pinsfile=candidate_dir/"strict-source-pins.json"
        pmap=json.loads(pinsfile.read_text(encoding="utf-8"))
        if sdk==SDK_SHA:profile="R62-release-baseline"
        elif sdk==pmap["../include/avz.h"]:profile="V7.2-reviewed-source-only"
        else:raise ValueError("unreviewed SDK identity; not accepted")
        if any(sha((candidate_dir/name).read_bytes().replace(b"\r\n",b"\n"))!=digest for name,digest in pmap.items()):
            raise ValueError("candidate source group/hash mismatch")
        if x.output is not None and (x.output.exists() or x.output.resolve().is_relative_to(x.source.resolve())):raise ValueError("output must be a distinct new path")
        gen,_=transform(x.source)
        observation=inspect_pair(orig,gen)
        if "#ifdef HEADER_MOD_EXIST\n    EnableModsScoped(AccelerateGame, RemoveFog);" not in text(gen["main.cpp"]):
            raise ValueError("original accelerator/fog request was skipped")
        # Strict status projection can only be used by these exact, SHA-pinned source sites.
        code={name:"\n".join(line.split("//",1)[0] for line in text(blob).splitlines()) for name,blob in orig.items() if name.endswith((".cpp",".h"))}
        observed={(file,i) for file,src in code.items() for i,line in enumerate(src.splitlines(),1) if "AGetPlantIndex(" in line}
        if observed!={("global.h",15),("global.h",67),("processor.h",316),("processor.h",391),("processor.h",427)}:
            raise ValueError("unreviewed numeric use of plant index")
        if any("PlantArray(" in x for x in code.values()) or code["processor.h"].count("pumpkinIdx")!=2 or "if (pumpkinIdx < 0)" not in code["processor.h"]:
            raise ValueError("original numeric indexing no longer restricted to existence checks")
        if code["main.cpp"].count("AGetPlantIndices(")!=4 or "if (idx < 0)" not in code["main.cpp"]:raise ValueError("unreviewed plant index vector consumer")
        observation["mod_call_preserved_not_silently_disabled"]=True
        originalMain=text(orig["main.cpp"]);mappedMain=text(gen["main.cpp"])
        exactCall="AAsm::SetImprovePerformance(true);"
        if originalMain.count(exactCall)!=1 or mappedMain.count(exactCall)!=1 or "TemporalDeclareScope();" in mappedMain:
            raise ValueError("performance call no longer preserved exactly")
        observation["improve_performance_call_preserved"]=True
        observation["source_index_usage_only_sign"]=True
        invariants=["unchanged_fume_method","two_plain_fume_calls","independent_wait_untouched","original_ice_and_doom","no_added_pretick","original_qrmd_call"]
        if not all(observation[k] for k in invariants):raise ValueError("candidate source-level fidelity regression: "+str(observation))
        legacy=None
        if x.compare_existing:
            legacy=inspect_pair(orig,{f:(x.compare_existing/f).read_bytes() for f in ("global.h","processor.h")})
        if any((x.source/f).read_bytes()!=v for f,v in orig.items()):raise ValueError("original changed during read")
    except (OSError,ValueError,TypeError,KeyError) as e:
        print(json.dumps({"status":"REJECT_INPUT_OR_INVARIANT","diagnostic":str(e),"launched":False})); return 3
    report=dict(status="REVIEW_ONLY_NO_LAUNCH_AUTHORIZATION",commit="11217f6d6be5396e361edb6ac92584f47ee06297",source_sha256=pins,sdk_sha256=sdk,
        generated_in_memory_only=True,package_written=False,launched=False,candidate_checks=observation,legacy_checks=legacy,
        checked_profile=profile,
        residual_blockers=[
        {"id":"finite-source-subset","reason":"1024 live / 256 new waiters per held frame only in strict profile. Not a detected fixed-fixture failure; no proof of unlimited or arbitrary full rounds, explicit overflow remains a stop."},
        {"id":"ash-selector","reason":"Same-tick registration retains ordinary planted-ID evidence. The separate delayed path binds an actual source proof and independently verifies the due first state-2 owner, only correcting within 3cs; unknown or conflicting identity rejects."},
        {"id":"retained-identity","reason":"Stable same-identity refresh verified in SDK. No substitution for removed/reused original slots."},
        {"id":"held-action-observation","reason":"Real held plants, named card cooldown, identity-safe pointers, health, source-proved boolean lookup are available. The fresh-origin full FSL and FZSL producer is wired and tested through actual first-party host.run_live. Ordered iteration/index/overlapping candidates require a native event ledger from proved empty origin or a mapped original 1051 save, never just List position. Fixed actual empty origin has 603-frame real V5 host proof; arbitrary game saves/cross-board epoch outside current single-round scope."},
        {"id":"author-runtime-entry","reason":"Only the dedicated original-author-round fixture path is eligible for a future reviewed launch. The existing fixture private opt-in is not user consent. This check never auto-fills RUN-DESKTOP or emits/runs a strategy. Explicit user consent and a reviewed one-case launch are still required."},
        {"id":"other-api-mappings","reason":"Original main.cpp:236 tests #ifdef HEADER_MOD_EXIST even if defined to 0; it calls EnableModsScoped(AccelerateGame, RemoveFog). V7 retains both source calls. Official ImprovePerformance boolean and shared locale state naming differ from proven full Win32 behavior; .NET native ASCII managed path verified without culture change. AccelerateGame source branches mapped including real early dying-zombie cleanup, particles and Foley RNG effects; not purely visual. One reviewed Windows natural-transition round was tested; full battle/RNG equivalence remains unverified. Default keyboard/modal/reload scope remains explicit."}])
    print(json.dumps(report,ensure_ascii=True));return 4
