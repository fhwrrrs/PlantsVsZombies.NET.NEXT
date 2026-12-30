#!/usr/bin/env python3
"""Fixed TemporalShards input migration; no third-party plugin/source bundled."""
from pathlib import Path
import argparse, base64, difflib, hashlib, json, re, sys
PINS={
"LICENSE":"33672ecc99e506d5d38710215300c3cf29a81ef3266eb5e5ac7505552c6e2862",
"README.md":"a1e725cb57e517520615ac9bfaa622e3c889946849ac0e50f4aaa0cb56ed8dc3",
"avz_more.h":"8ae7cb5b72f437cde4c37ddcd4fa7f445d712f77b1abe01d858c8c48dff8e29e",
"global.h":"03a56794c506beb8f8497e70ffc0d9fdf98d525177f8bcdc0a4092c58b1d12fd",
"processor.h":"b9a2c65bb62f2fb5d2bb3a88ab1718e6da7ec4ed48cac83ed2775abe8cf18267",
"util.h":"851e8778c249a22546c23ac1752f5d34a68ad20dfbf745522c24b3887573c879",
"main.cpp":"e55757867e577bd2a78423199ec6e440b3e24f2e98e42ebeb9b96f0a5c92add8"}
GENERATED_NAMES=frozenset(PINS)|{"libavz.h","temporal_port.h"}
def sha(b):return hashlib.sha256(b).hexdigest()
class Rewrite:
    def __init__(self,raw):
        self.text=raw.decode('utf-8-sig').replace('\r\n','\n');self.edits=[]
    def mark(self,label,old,new,count):
        self.edits.append(dict(operation=label,occurrences=count,removed_sha256=sha(old.encode()),added_sha256=sha(new.encode())))
    def exact(self,old,new,label,count=1):
        n=self.text.count(old)
        if n!=count:raise ValueError(f"pinned shape mismatch {label}: {n} != {count}")
        self.text=self.text.replace(old,new);self.mark(label,old,new,n)
    def block(self,begin,end,new,label):
        if self.text.count(begin)!=1:raise ValueError(f"pinned start mismatch {label}")
        a=self.text.index(begin);b=self.text.index(end,a)
        old=self.text[a:b];self.text=self.text[:a]+new+self.text[b:];self.mark(label,old,new,1)
    def regex(self,pat,new,label):
        m=list(re.finditer(pat,self.text,flags=re.M|re.S))
        if len(m)!=1:raise ValueError(f"pinned regex mismatch {label}")
        self.exact(m[0].group(),new,label)
def transform(source):
    raw={f:(source/f).read_bytes() for f in PINS}
    if any(sha(b)!=PINS[f] for f,b in raw.items()):raise ValueError("unrecognized or modified fixed input")
    rewrites={}
    # Original source's active raw memory offsets become actual native fields.
    r=Rewrite(raw['avz_more.h'])
    r.block('// 自定义僵尸子类\nstruct ZombieAZM','// 获得row行col列无偏移植物的内存坐标',
            '// Explicit native observation mapping, no original process layout.\n','remove unsafe subclass casts/private addresses')
    r.exact('auto z = (ZombieAZM*)zombie;','auto* z = zombie;','native real attack geometry')
    r.exact('AZombie* zombie','const TemporalNativeZombie* zombie','owned actual private zombie values',2)
    r.exact('aAliveZombieFilter','TemporalPrivateZombies()','actual full private living entities')
    r.block('inline int IceTrailCD(int row)','inline int IceTrailCD(AGrid g)',
            '''inline int IceTrailCD(int row,int col){
    if(row<1||row>6||col<1||col>9)return -1;
    auto observed=AvZNext::PublicGridCooldown(row,col);
    if(!observed)throw std::logic_error("native ice observation unavailable");
    return observed->ice;
}
''','real per-cell ice countdown; obsolete row-only internal helper removed')
    r.exact('return AAsm::GetPlantRejectType(_type, row - 1, col - 1) == AAsm::NIL;','auto reason=AAsm::GetPlantRejectType(_type,row-1,col-1);\n    if(reason==AAsm::UNAVAILABLE)throw std::logic_error("native plant rejection observation unavailable");\n    return reason==AAsm::NIL;','unknown placement observation fails closed')
    r.exact('#include "libavz.h"','#include "libavz.h"\n#include "temporal_port.h"','explicit native port header')
    rewrites['avz_more.h']=r
    r=Rewrite(raw['global.h'])
    r.regex(r'(?m)^#if __has_include\("GetZombieAbscissas/GetZombieAbscissas_2_0.h"\)\n.*?^#endif\n',
            '// Explicit conditional native predictor; no external plugin imported.\n','replace external prediction dependency')
    r.exact('auto zombie_index = zombie->Index();\n        auto abscVec = _qrmd::AGetZombieAbscissas(zombie_index, time);',
            'auto abscVec = TemporalTryForecast(zombie->Id(), time);','identity-bound native prediction; domain refusal becomes counted empty unsafe result')
    r.exact('std::function<bool(AZombie*)>','std::function<bool(const TemporalNativeZombie*)>','private predicate actual values')
    r.exact('return !AAliveFilter<AZombie>(zombies).Empty();',
            'auto all=TemporalPrivateZombies();\n        return std::any_of(all.begin(),all.end(),[&](const auto& z){return zombies(&z);});',
            'actual full living native predicate')
    r.exact('AZombie* z)','const TemporalNativeZombie* z)','actual private predicate arg',2)
    r.exact('AZombie* zombie','const TemporalNativeZombie* zombie','actual private geometry arg',4)
    r.exact('auto PlantRejectType = AAsm::GetPlantRejectType(type, row - 1, col - 1);','auto PlantRejectType = AAsm::GetPlantRejectType(type, row - 1, col - 1);\n    if(PlantRejectType==AAsm::UNAVAILABLE)throw std::logic_error("native plant rejection observation unavailable");','unknown placement prerequisite fails closed')
    r.exact('inline void UseCard(APlantType plant_type, int row, int col)', 'inline void UseCard(APlantType plant_type, int row, int col, const void* repairOwner = nullptr)', 'explicit identity only for the two recurring missing-fume repair callers', 1)
    r.exact('    ACoLaunch([=]() -> ACoroutine {\n        co_await [=] { return cresc::Plantable(type, row, col); };', '    if (repairOwner) {\n        TemporalPlantIntent::wait(repairOwner, plant_type, row, col, [=] { return cresc::Plantable(type, row, col); });\n        return;\n    }\n    ACoLaunch([=]() -> ACoroutine {\n        co_await [=] { return cresc::Plantable(type, row, col); };', 'coalesce wait only for marked ongoing repairs; all unmarked original coroutines preserved', 1)
    r.block('inline void KeyController(float speed)','#endif //!__GLOBAL_H__',
            'inline void KeyController(float speed){TemporalKeyController(speed);}\n\n',
            'explicit native focus key/host pace migration; original modal deferred cancellation absent')
    rewrites['global.h']=r
    r=Rewrite(raw['processor.h'])
    r.exact('UseCard(AFUME_SHROOM, row, col);', 'UseCard(AFUME_SHROOM, row, col, this);', 'mark only the two repeated missing-fume maintenance callers', 2)
    r.exact('std::vector<AZombie*>','std::vector<TemporalZombieHandle>','owned current-frame view with token',3)
    r.exact('.push_back(&zombie);','.emplace_back(zombie);','retain value not original borrowed pointer',3)
    r.exact('aAliveZombieFilter','TemporalPrivateZombies()','full actual private alive observation',2)
    for a,b in [('JudgeHit(gigaPtr,','JudgeHit(gigaPtr.get(),'),('HammerRate(gigaPtr)','HammerRate(gigaPtr.get())'),
                ('JudgeExplode(boxPtr,','JudgeExplode(boxPtr.get(),'),('IsWillBeCrushed(zomboniPtr,','IsWillBeCrushed(zomboniPtr.get(),'),
                ('JudgeHit(zombie,','JudgeHit(zombie.get(),')]:
        r.exact(a,b,'explicit current-token checked private value reference')
    # Original helper tests hammering state; use actual native state 70.
    r.exact('!gigaPtr->IsHammering()','gigaPtr->State() != 70','actual native hammer state; preserve negation precedence')
    r.exact('virtual void _EnterFight() override',
            'void _BeforeTick() override {_Observe();_GetDangerGridVec();}\n\n    virtual void _EnterFight() override',
            'refresh actual current view before timed callbacks; old time order not inferred')
    r.exact('static int lock = -1;','static std::pair<long long,int> lock{-1,-1};','frame identity instead of bare clock',2)
    r.exact('lock == AGetMainObject()->GameClock()','lock == TemporalFrameStamp()','frame identity equality',2)
    r.exact('lock = AGetMainObject()->GameClock();','lock = TemporalFrameStamp();','record current native epoch and tick',2)
    r.exact('for (int i = 0; i < gridList.size(); ++i)','for (std::size_t i = 0; i < gridList.size(); ++i)','strict signed indexing only')
    r.exact('[=, this] -> ACoroutine','[=, this]() -> ACoroutine','explicit empty lambda parameter list for C++20',4)
    r.exact('[=] -> ACoroutine','[=]() -> ACoroutine','explicit empty lambda parameter list for C++20')
    # Preserve the author's exact selected cell and the original limited timer
    # correction after the actual native plant ACK/next-frame observation.
    r.exact('co_await [=] { return CheckPlant(NuclearGrid, ADOOM_SHROOM); };',
            'co_await [=] { return AvZNext::OriginalObservedAshPlacementReady(ADOOM_SHROOM, NuclearGrid); };',
            'ordinary Doom confirmation uses fresh verified identity if attacking Squash overlaps')
    r.exact('co_await [this] { return CheckPlant(_iceGrid, AICE_SHROOM); };',
            'co_await [this] { return AvZNext::OriginalObservedAshPlacementReady(AICE_SHROOM, _iceGrid); };',
            'ordinary Ice confirmation uses fresh verified identity if attacking Squash overlaps')
    r.exact('ASetPlantActiveTime(ADOOM_SHROOM, 100);','AvZNext::CorrectOriginalObservedAshEffect(ADOOM_SHROOM, NuclearGrid, 100);','native acknowledged Doom identity, target-minus-ten bounded correction')
    r.exact('ASetPlantActiveTime(AICE_SHROOM, 100);','AvZNext::CorrectOriginalObservedAshEffect(AICE_SHROOM, _iceGrid, 100);','native acknowledged Ice identity, target-minus-ten bounded correction')
    rewrites['processor.h']=r
    r=Rewrite(raw['main.cpp'])
    r.exact('static constexpr auto MessageStr =', '[[maybe_unused]] static constexpr auto MessageStr =',
            'original modal text retained but unused in non-modal port')
    r.regex(r'(?m)^#if __has_include\("mod/mod.h"\)\n.*?^#endif\n',
            '#define HEADER_MOD_EXIST 0\n','explicitly do not load optional external mod; native private fog scope separate')
    r.regex(r'(?m)^#if __AVZ_VERSION__ < 241030\n.*?^#endif\n','// Explicit pinned original version branch.\n','fixed original source version, no identity spoof')
    r.exact('#ifdef HEADER_MOD_EXIST','#if HEADER_MOD_EXIST','correct false optional extension preprocessor branch')
    r.exact('#elifdef DEMO','#elif defined(DEMO)','equivalent portable preprocessor spelling')
    r.block('    if (!init) {','#ifdef TEST','    if (!init) {TemporalRequireConsent();init=true;}\n',
            'explicit local startup approval instead of original modal dialog')
    r.exact('AAsm::SetImprovePerformance(true);','TemporalDeclareScope(); // original performance toggle not implemented','explicit private native fog scope; original performance option absent')
    # TEST remains rejected by helper header, no raw source path is used.
    r.exact('consoleLogger.Debug("{}轮 {} 阳光: {}", 2 * AGetMainObject()->CompletedRounds()','consoleLogger.Debug("{}轮 {} 阳光: {}", 2 * AvZNext::PrivateStartupRound()','authorized actual startup round')
    r.exact('2 * AvZNext::PrivateStartupRound(), levelInfo.at(levelType).first, AGetMainObject()->Sun());','2 * AvZNext::PrivateStartupRound(), levelInfo.at(levelType).first, AvZNext::PrivateStartupSun());','authorized actual native chooser sun; startup log only')
    r.exact("(GetAsyncKeyState('Q') & 0x8001) != 0x8001","!TemporalBoardEdge('Q')",'focused native key edge only, original global held state absent')
    r.exact("AConnect(AKey('T'),","AConnect('T',",'registered real native key')
    r.exact('[=](AZombie* zombie) { return __VA_ARGS__; }','[=](const TemporalNativeZombie* zombie) { return __VA_ARGS__; }','actual private predicate type')
    r.exact('[=] -> ACoroutine','[=]() -> ACoroutine','explicit empty lambda parameter list for C++20',12)
    r.exact('[=, list = std::move(list)] -> ACoroutine','[=, list = std::move(list)]() -> ACoroutine','explicit empty lambda parameter list for C++20')
    r.exact('[=] -> bool','[=]() -> bool','explicit empty lambda parameter list for C++20')
    r.exact('[=, list = std::move(list)] mutable','[=, list = std::move(list)]() mutable','explicit empty mutable lambda parameter list for C++20')
    rewrites['main.cpp']=r
    files={f:r.text.encode() for f,r in rewrites.items()}
    files['util.h']=raw['util.h'];files['libavz.h']=b'#pragma once\n#include "avz.h"\n'
    # The converted copy remains derived from the author's MIT source.
    # Preserve the exact notice and original documentation alongside it.
    files['LICENSE']=raw['LICENSE'];files['README.md']=raw['README.md']
    files['temporal_port.h']=(Path(__file__).parent/'temporal_port.h').read_bytes()
    if set(files)!=GENERATED_NAMES:raise ValueError("generated file group does not match fixed port schema")
    result={"original_commit":"11217f6d6be5396e361edb6ac92584f47ee06297","input_sha256":PINS,"generated_sha256":{f:sha(b) for f,b in files.items()},
      "edits":{f:r.edits for f,r in rewrites.items()},"original_unchanged":all(sha((source/f).read_bytes())==s for f,s in PINS.items()),
      "mode":"private native default/DEMO strategy migration; TEST rejected; no execution proven",
      "normalization":"transformed files newline normalized CRLF to LF; original directory intact",
      "limitations":["whole script not executed","original optional AccelerateGame and SetImprovePerformance absent","original modal startup/deferred Q and global key held state not equivalent","ASkipTick uses native host pace instead of original raw frame skipping","actual private motion is conditional; empty vector blocks planting","refresh current entity membership before timed callbacks; original raw pointer membership could lag one native tick","unknown placement/details observations reject rather than treating unknown as absence","finite supervised reload rather than indefinite injected lifetime","native board X normalized to original FE lawn X using actual 54-cell lattice; original Y/local geometry unchanged; unknown lattice rejects","preserve source algorithm including by-value RemoveDuplicates and old empty danger grid behavior"],
      "required_profiles":["explicit PVZ_TEMPORAL_PRIVATE_PORT=1","private survival RemoveFog scope 2","private full entity details","explicit --original-lawn-coordinates (automatic native grid centers; no second normalization)","exact sync","native preview/chooser","native grid cooldown/placement reject/seed cooldown (explicit fogless selected-cell profile)","original full plant lookup/order and full plants","native observed ash effect and limited original timer correction (plant_effects=True, original_ash_effects=True, original_ash_timing=True, private scenario 2, exact sync)","fight hooks","script pace","reload metadata","original_private_startup_sun true (native chooser value)","board keys Q immediate reload cancel"]}
    return files,result
def make_reverse_ledger(source,generated):
    # User-local optional inverse. Original source bytes never shipped in our
    # converter or evidence package. These hunks derive only from user input.
    ledger={"original_sha256":PINS,"generated_sha256":{f:sha(b) for f,b in generated.items()},"files":{}}
    for f,old_sha in PINS.items():
        original=(source/f).read_bytes()
        if sha(original)!=old_sha:raise ValueError("pinned original changed")
        if f not in generated:
            ledger["files"][f]={"original_only_b64":base64.b64encode(original).decode("ascii")}
            continue
        converted=generated[f]
        old=original.splitlines(keepends=True);new=converted.splitlines(keepends=True)
        ends=[0]
        for line in new:ends.append(ends[-1]+len(line))
        inverse=[]
        for tag,i,j,k,l in difflib.SequenceMatcher(None,old,new,autojunk=False).get_opcodes():
            if tag=="equal":continue
            a,b=ends[k],ends[l]
            inverse.append(dict(start=a,end=b,converted_sha256=sha(converted[a:b]),
                original_b64=base64.b64encode(b"".join(old[i:j])).decode("ascii")))
        ledger["files"][f]={"inverse":inverse}
    return ledger

def restore_bytes(generated,ledger):
    if set(generated)!=GENERATED_NAMES or set(ledger["generated_sha256"])!=GENERATED_NAMES:
        raise ValueError("incomplete or unknown generated file group")
    if ledger["original_sha256"]!=PINS or set(ledger["files"])!=set(PINS):raise ValueError("unrecognized inverse scope")
    if {f:sha(b) for f,b in generated.items()}!=ledger["generated_sha256"]:raise ValueError("converted file group changed")
    restored={}
    for f,meta in ledger["files"].items():
        if "original_only_b64" in meta:raw=base64.b64decode(meta["original_only_b64"],validate=True)
        else:
            raw=generated[f];boundary=len(raw)
            for h in reversed(meta["inverse"]):
                a,b=h["start"],h["end"]
                if not 0<=a<=b<=boundary or sha(generated[f][a:b])!=h["converted_sha256"]:
                    raise ValueError("inverse hunk range/digest mismatch")
                raw=raw[:a]+base64.b64decode(h["original_b64"],validate=True)+raw[b:];boundary=a
        if sha(raw)!=PINS[f]:raise ValueError("restored original file digest mismatch")
        restored[f]=raw
    return restored

def main():
    a=argparse.ArgumentParser();a.add_argument("source",type=Path);a.add_argument("--output",type=Path);a.add_argument("--accept-private-lifecycle-port",action="store_true")
    a.add_argument("--reverse-ledger",type=Path,help="optional new USER-LOCAL reverse ledger; contains caller-provided source fragments")
    a.add_argument("--restore-ledger",type=Path,help="restore exact original group from matching port and user-local ledger")
    x=a.parse_args()
    if x.output is None or x.output.exists() or x.output.resolve().is_relative_to(x.source.resolve()):
        print(json.dumps({"status":"REJECT_NEEDS_DISTINCT_NEW_OUTPUT"}));return 3
    if x.restore_ledger is not None:
        try:
            ledger=json.loads(x.restore_ledger.read_text())
            generated={f:(x.source/f).read_bytes() for f in sorted(GENERATED_NAMES)}
            restored=restore_bytes(generated,ledger)
        except (ValueError,OSError,KeyError,TypeError) as e:
            print(json.dumps({"status":"REJECT_INVALID_PORT_OR_LEDGER","message":str(e)}));return 3
        x.output.mkdir()
        for f,b in restored.items():
            with (x.output/f).open("xb") as out:out.write(b)
        print(json.dumps({"status":"RESTORED_EXACT_ORIGINAL_GROUP","sha256":{f:sha(b) for f,b in restored.items()}}));return 0
    if not x.accept_private_lifecycle_port:print(json.dumps({"status":"REJECT_NEEDS_EXPLICIT_PRIVATE_LIFECYCLE_PORT"}));return 3
    if x.reverse_ledger is not None and (x.reverse_ledger.exists() or x.reverse_ledger.resolve().is_relative_to(x.source.resolve()) or x.reverse_ledger.resolve()==x.output.resolve()):
        print(json.dumps({"status":"REJECT_NEEDS_DISTINCT_LOCAL_LEDGER"}));return 3
    try:files,result=transform(x.source)
    except (ValueError,OSError) as e:print(json.dumps({"status":"REJECT_UNKNOWN_OR_CHANGED_INPUT","message":str(e)}));return 3
    if x.reverse_ledger is not None:
        ledger=make_reverse_ledger(x.source,files)
        if any(b!=(x.source/f).read_bytes() for f,b in restore_bytes(files,ledger).items()):raise RuntimeError("inverse self-check failed")
        with x.reverse_ledger.open("x") as out:json.dump(ledger,out,indent=2)
    x.output.mkdir()
    for f,b in files.items():
        with (x.output/f).open("xb") as out:out.write(b)
    result['status']='EMITTED_UNVERIFIED_PRIVATE_PORT';result['local_reverse_ledger']=x.reverse_ledger is not None
    (x.output/'port-report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps(result,ensure_ascii=False));return 0
if __name__=='__main__':sys.exit(main())
