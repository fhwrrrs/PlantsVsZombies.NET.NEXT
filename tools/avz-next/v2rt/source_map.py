#!/usr/bin/env python3
"""Auditable, non-executing AvZ C++ source migration for NEXT.

Only recognized token structures are rewritten. The original directory remains
untouched; outputs are separate files. Partial conversions are never advertised
as runnable. Nothing here compiles or executes a script.
"""
import argparse
import dataclasses
import hashlib
import json
import pathlib
import re
import sys

@dataclasses.dataclass(frozen=True)
class Token:
    value: str
    start: int
    end: int
    kind: str = "code"

IDENT = re.compile(r"[A-Za-z_]\w*")
LEX = re.compile(r"""\s+|//[^\r\n]*|/\*[\s\S]*?\*/|(?:u8|[uUL])?R"[^\s()\\]{0,16}\(|(?:u8|[uUL])?"(?:\\[\s\S]|[^"\\])*"|(?:u8|[uUL])?'(?:\\[\s\S]|[^'\\])*'|[A-Za-z_]\w*|0[xX][0-9a-fA-F]+[uUlL]*|[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?[fFuUlL]*|->|::|==|!=|<=|>=|&&|\|\||\+\+|--|\+=|-=|[^\s]""")
EXTENSIONS = {".cpp", ".cc", ".cxx", ".h", ".hpp", ".hh", ".hxx"}
DIGEST = lambda s: hashlib.sha256(s.encode("utf-8")).hexdigest()
# Pinned, audited isolated single-translation-unit examples and associated
# local headers. No original source body lives in the converter.
UNUSED_REPLAY_GROUPS = (
    {"artificialabyss__re_10.cpp":"4cb4999ac5f5fc38edc2802ce62c2b33c32d965f01f0f6c1eb269dae6d635711"},
    {"pokey8__fe_10.cpp":"4bbde52f6d0815bad5a5222ccae34434778ebe50f6d14bb2bc3a91d05928abb1",
     "judge.h":"63b5573cc8322f08aeb7336eb08f2f0e53f9e68d589b802711aa9f0074b344be"},
    {"shallow_dream__pe_alternative_16.cpp":"7fd5374bc2fdc926199e6dc2e47f026a7871dbd9a6eaf29fd21a93f9412a7568"},
    {"jing_dian_2.cpp":"2572f602f40b40ebe57799efe7c99e4b52cf5445807843a69940a7c79eeadda2"},
)
# Separate from optional Replay: these five fixed groups contain active
# native filesystem backup/overwrite calls. A matching digest is NOT a
# permission to execute. Only a compile/link-only temporary audit may retain
# these calls, and every CLI output is refused until real ring migration exists.
LEGACY_SAVE_GROUPS=UNUSED_REPLAY_GROUPS+(
    {"alterit__fe_97_no_cob.cpp":"a30e03a8fd32150aad6fb4787c713769f618868228a0636f2320f8d021f6e516"},
)
LEGACY_SAVE_PINNED_DIGESTS=frozenset(h for group in LEGACY_SAVE_GROUPS for h in group.values())
PRIVATE_MOTION_GROUP={
    "GetZombieAbscissa.h":"a5b5b003cb7392d5300a7ff85493db2f364e8071eb0e8f2171fa7bdbc43b147e",
    "PlantOperator.h":"3d3b79ae9c6917696cd2ef9db270693c04a51a22a3706f8fca2ab741999d1324",
    "TickPlanterPlus.h":"18347abbfcc6046fa332f02e305fad97da151c7d1d6e37a6f5d7dc12f710d877",
    "h2o__pe_3c8p.cpp":"2a8e239bf363b4725682f94e4c192693f9bbaccfa2919edb0a223826845a92e7",
}
ORIGINAL_HUD_GROUP={
    "judge.h":"63b5573cc8322f08aeb7336eb08f2f0e53f9e68d589b802711aa9f0074b344be",
    "liang_yi.cpp":"96e176c2d6a545a4c41d1784e421dc3e90f3e9509758ee5cf3f8e2cfc7aeccd4",
    "processor.h":"bdaa0a529ae029401526c4baae232fafb259c9428c82911158f6d64c0cb1eec3",
}
def verify_original_hud_context(files):
    hashes={name:DIGEST(text) for name,text in files.items()}
    return frozenset(hashes.values()) if hashes==ORIGINAL_HUD_GROUP else frozenset()
PRIVATE_REISEN_GROUP={"reisen__fe_24.cpp":"3828c22fd953ebd8bcc2625cc68b1e61c6a1c0c244270fbb68d06d958aa4f00d"}
PRIVATE_REISEN_LATEST={"reisen__fe_24.cpp":"047394680f19189cec115a8b89e7d8d2d33904e9c92f5b77b5a342ee2aafe9c0"}
def verify_private_reisen_context(files):
    hashes={name:DIGEST(text) for name,text in files.items()}
    return frozenset(hashes.values()) if hashes in (PRIVATE_REISEN_GROUP,PRIVATE_REISEN_LATEST) else frozenset()

def verify_private_motion_context(files):
    hashes={name:DIGEST(text) for name,text in files.items()}
    return frozenset(hashes.values()) if hashes==PRIVATE_MOTION_GROUP else frozenset()

def verify_unused_replay_context(files):
    """Whole audited local source group, single standalone TU + SDK only.
    Return a source digest only if the debug function has no code references.
    """
    hashes={name:DIGEST(text) for name,text in files.items()}
    if hashes not in UNUSED_REPLAY_GROUPS:return frozenset()
    refs=[(name,t) for name,text in files.items() for t in lex(text) if t.kind=="code" and t.value=="Replay"]
    if len(refs)!=1:return frozenset()
    name,token=refs[0]
    if not name.endswith(".cpp"):return frozenset()
    if any(a<=token.start<b for a,b in directives(files[name])):return frozenset()
    return frozenset([hashes[name]])


def lex(source):
    """Tokenize enough of C++ to refuse strings/comments/macros, not a C++ parser."""
    if re.search(r"\\\r?\n", source):
        raise ValueError("source contains backslash-newline splicing; manual review required")
    tokens = []
    i = 0
    while i < len(source):
        m = LEX.match(source, i)
        if not m:
            raise ValueError(f"unrecognized source at character {i}")
        value, start, end = m.group(), i, m.end()
        if value.isspace():
            i = end
            continue
        if value.startswith(("//", "/*")):
            kind = "comment"
        elif re.match(r'(?:u8|[uUL])?R"', value):
            delim = value[value.index('"') + 1:-1]
            marker = ")" + delim + '"'
            close = source.find(marker, end)
            if close < 0:
                raise ValueError("unterminated raw literal")
            end = close + len(marker)
            value = source[start:end]
            kind = "literal"
        elif re.match(r"""(?:u8|[uUL])?["']""", value):
            kind = "literal"
        else:
            kind = "code"
        # Reject malformed delimiters instead of interpreting their interior.
        if source.startswith("/*", start) and kind != "comment":
            raise ValueError("unterminated block comment")
        if source[start:start+1] in {'"', "'"} and kind != "literal":
            raise ValueError("unterminated literal")
        tokens.append(Token(value, start, end, kind))
        i = end
    return tokens

def directives(source, all_tokens=None):
    """C++ preprocessing replaces comments with whitespace before recognizing #."""
    masked = list(source)
    if masked and masked[0] == "\ufeff":
        masked[0] = " "
    for t in lex(source) if all_tokens is None else all_tokens:
        if t.kind == "comment":
            for i in range(t.start, t.end):
                if masked[i] not in "\r\n":
                    masked[i] = " "
    # Keep physical byte/character offsets; do not use splitlines(), which
    # would treat form feed and vertical tab as additional source lines.
    text = "".join(masked)
    return [(m.start(), m.end()) for m in re.finditer(
        r"(?:^|(?<=[\r\n]))[ \t\f\v]*(?:#|%:)[^\r\n]*", text)]

def match_at(tokens, offset, pattern):
    bind = {}
    chunks = pattern.split()
    for t, s in zip(tokens[offset:offset+len(chunks)], chunks):
        if t.kind != "code":
            return None
        if s.startswith("@"):
            if not IDENT.fullmatch(t.value) or (s in bind and bind[s] != t.value):
                return None
            bind[s] = t.value
        elif s.startswith("%"):
            if not (IDENT.fullmatch(t.value) or re.fullmatch(r"\d+(?:\.\d+)?[fF]?", t.value)):
                return None
            if s in bind and bind[s] != t.value:
                return None
            bind[s] = t.value
        elif t.value != s:
            return None
    return (offset+len(chunks), bind) if len(tokens)-offset >= len(chunks) else None

def paired(tokens, start, left, right):
    """Closing delimiter index, or None on malformed source."""
    count = 0
    for i in range(start, len(tokens)):
        if tokens[i].kind != "code":
            continue
        if tokens[i].value == left:
            count += 1
        elif tokens[i].value == right:
            count -= 1
            if not count:
                return i
    return None

# Conservative source-migration risk detection, not a general C++ security
# sandbox. Exact pinned call structures are the only compile-audit exception.
# Other aliases, filesystem APIs, native I/O and save paths fail closed.
_DIRECT_FILE_IO_IDENTIFIERS=frozenset({"fstream","ofstream","ifstream","fopen","_wfopen","fopen_s","_wfopen_s","freopen","fwrite","fread","CopyFile","CopyFileA","CopyFileW","CopyFileEx","CopyFileExA","CopyFileExW","CreateFile","CreateFileA","CreateFileW","WriteFile","ReadFile","DeleteFile","DeleteFileA","DeleteFileW","MoveFile","MoveFileA","MoveFileW","MoveFileEx","MoveFileExA","MoveFileExW","CreateDirectory","CreateDirectoryA","CreateDirectoryW","RemoveDirectory","RemoveDirectoryA","RemoveDirectoryW","SetFileAttributes","SetFileAttributesA","SetFileAttributesW","rename","remove","unlink","_unlink","_wunlink","mkdir","_mkdir","_wmkdir","rmdir","_rmdir","system","_wsystem","popen","_popen","CreateProcess","CreateProcessA","CreateProcessW","ShellExecute","ShellExecuteA","ShellExecuteW"})
_SAVE_PATH_LITERAL=re.compile(r"(?i)(?:userdata|(?:game[0-9]+_[0-9]+|tmp)\.dat)")
_LEGACY_CAPTURE="std :: filesystem :: copy ( GAME_DAT_PATH , TMP_DAT_PATH + std :: to_string ( flagCnt % 10 ) , std :: filesystem :: copy_options :: overwrite_existing )"
_LEGACY_RESTORE="std :: filesystem :: copy ( TMP_DAT_PATH + std :: to_string ( flagCnt % 10 ) , GAME_DAT_PATH , std :: filesystem :: copy_options :: overwrite_existing )"

def inspect_legacy_file_effects(source):
    tokens=[t for t in lex(source) if t.kind!="comment"]
    effects=[];covered=set()
    def mark(t,kind,operation,direction=None):
        effects.append(dict(start=t.start,line=source.count("\n",0,t.start)+1,
                            column=t.start-source.rfind("\n",0,t.start),kind=kind,operation=operation,direction=direction))
    for i,t in enumerate(tokens):
        if t.kind!="code" or i in covered:continue
        for pattern,direction in ((_LEGACY_CAPTURE,"capture"),(_LEGACY_RESTORE,"restore")):
            expected=pattern.split();end=i+len(expected)
            if end<=len(tokens) and all(q.kind=="code" and q.value==v for q,v in zip(tokens[i:end],expected)):
                mark(t,"exact-copy-form","std::filesystem::copy",direction);covered.update(range(i,end));break
        else:
            if t.value=="filesystem":
                # Includes use the same token, and aliases can hide the actual
                # call. No unknown filesystem usage gets an audit exception.
                mark(t,"unreviewed-file-api","filesystem")
            elif t.value in _DIRECT_FILE_IO_IDENTIFIERS:
                # std::remove may be an algorithm; treat the ambiguity as a
                # migration blocker, not permission for an unverified file write.
                mark(t,"unreviewed-file-api",t.value)
    for t in tokens:
        if t.kind=="literal" and _SAVE_PATH_LITERAL.search(t.value):
            # Report classification only; avoid exposing arbitrary path values.
            mark(t,"legacy-save-path","save-file literal")
    return sorted(effects,key=lambda e:e["start"])

def verify_legacy_save_context(files):
    hashes={name:DIGEST(text) for name,text in files.items()}
    if hashes not in LEGACY_SAVE_GROUPS:return frozenset()
    reviewed=[]
    for name,text in files.items():
        effects=inspect_legacy_file_effects(text)
        if not effects:continue
        calls=[e["direction"] for e in effects if e["kind"]=="exact-copy-form"]
        if not name.endswith(".cpp") or calls!=["capture","restore"] or any(e["kind"]=="unreviewed-file-api" for e in effects):return frozenset()
        if sum(e["kind"]=="legacy-save-path" for e in effects)!=2:return frozenset()
        reviewed.append(name)
    return frozenset(hashes.values()) if len(reviewed)==1 else frozenset()

# Pin-specific *diagnostic* plan. No runtime lowering is permitted until
# the native round/callback and worker-persistence semantics are validated.
# Historical filename mode is evidence only; it never authorizes a save slot.
_LEGACY_RING_PLAN = {
    "a30e03a8fd32150aad6fb4787c713769f618868228a0636f2320f8d021f6e516": (14,38,72,0,"usedSLCnt=0","non-intro-after-exit","clamp-to-zero","no-save-request"),
    "4cb4999ac5f5fc38edc2802ce62c2b33c32d965f01f0f6c1eb269dae6d635711": (15,271,313,0,"usedSLCnt=0; achieveGoal=false","non-intro-after-exit-unless-goal","clamp-to-zero","no-save-request"),
    "4bbde52f6d0815bad5a5222ccae34434778ebe50f6d14bb2bc3a91d05928abb1": (13,279,287,2020,"usedSLCnt=20; isNeedSL=false","explicit-isNeedSL","subtract-ten","default-save-request"),
    "7fd5374bc2fdc926199e6dc2e47f026a7871dbd9a6eaf29fd21a93f9412a7568": (13,44,52,-2,"slNum=0; isNeedSL=false","explicit-isNeedSL","subtract-ten","default-save-request"),
    "2572f602f40b40ebe57799efe7c99e4b52cf5445807843a69940a7c79eeadda2": (13,52,86,0,"usedSLCnt=0","non-intro-after-exit","clamp-to-zero","no-save-request"),
}

def legacy_ring_candidate_plan(source, context_verified):
    data=_LEGACY_RING_PLAN.get(DIGEST(source))
    if not context_verified or data is None:return None
    mode,capture,restore,initial,counters,condition,rewind,leave=data
    calls=[e for e in inspect_legacy_file_effects(source) if e["kind"]=="exact-copy-form"]
    if [(e["direction"],e["line"]) for e in calls]!=[("capture",capture),("restore",restore)]:return None
    return dict(status="blocked-pending-real-round-callback-and-state-validation",runtime_rewrite=False,
        historical_filename_mode=mode,capability="private-native-normal-save-ring-v1",
        capture=dict(before_script=True,line=capture),restore=dict(exit_fight=True,line=restore,condition=condition),
        flag_counter=dict(initial=initial,increment=2,original_key="C++ signed remainder flagCnt % 10",
            rewind=rewind,subtract=10,other_state=counters),
        leave_request=leave,slot_mapping_verified=False,complete_round_test=False,
        blockers=["original-before-script vs native round-save boundary",
            "original-exit-fight vs no-board native menu restore boundary",
            "preserve persistent script state across worker lifetimes",
            "signed negative remainder, missing initial save, exact five-round history",
            "native normal-save bytes are not full RNG/process rollback"])

def convert(source, adaptations=False, private_compat=False, unused_replay_context=frozenset(), private_maid=False,private_motion_context=frozenset(),private_reisen_context=frozenset(),original_hud_context=frozenset(),legacy_save_context=frozenset(),compile_audit_only=False,reisen_default_demo_only=False):
    legacy_file_effects=inspect_legacy_file_effects(source)
    legacy_context_verified=(frozenset(legacy_save_context) in tuple(frozenset(group.values()) for group in LEGACY_SAVE_GROUPS) and DIGEST(source) in legacy_save_context and DIGEST(source) in LEGACY_SAVE_PINNED_DIGESTS and not any(e["kind"]=="unreviewed-file-api" for e in legacy_file_effects))
    audit_copy_retained=bool(legacy_file_effects and compile_audit_only is True and legacy_context_verified and [e["direction"] for e in legacy_file_effects if e["kind"]=="exact-copy-form"]==["capture","restore"])
    all_tokens = lex(source)
    tokens = [t for t in all_tokens if t.kind != "comment"]
    unsafe = directives(source, all_tokens)
    token_at = {t.start: i for i, t in enumerate(tokens)}
    edits = []
    findings = []
    def loc(pos):
        return {"line":source.count("\n",0,pos)+1,
                "column":pos-source.rfind("\n",0,pos)}
    def note(pos, code, message, level="blocked"):
        findings.append(dict(loc(pos), code=code, level=level, message=message))
    def replace(a,b,replacement,rule,why,needs_adapt=False,allow_comments=False):
        if needs_adapt and not adaptations:
            note(a, rule, why+"; rerun with explicit --adapt-observations after reviewing semantics","review-required")
            return
        i = token_at.get(a)
        if i is not None and i > 0 and tokens[i].value.startswith("A") and tokens[i-1].value in (".", "->", "::"):
            note(a, rule, "qualified/member expression is not proven to be the unqualified AvZ API")
            return
        if any(a<j and b>i for i,j in unsafe) or (not allow_comments and any(t.kind=="comment" and a<t.end and b>t.start for t in all_tokens)):
            note(a,rule,"mapping crosses a comment or macro; manual review required")
            return
        if any(a<e["end"] and b>e["start"] for e in edits):
            raise ValueError("overlapping mappings")
        edits.append(dict(loc(a),start=a,end=b,
                          original_sha256=DIGEST(source[a:b]),replacement=replacement,
                          rule=rule,semantics=why,adaptation=needs_adapt))
    def rule(pattern, rule, replacement, why, needs_adapt=False, predicate=lambda *_:True):
        for i in range(len(tokens)):
            m=match_at(tokens,i,pattern)
            if m:
                end, bind=m
                if predicate(i,end,bind):
                    replace(tokens[i].start,tokens[end-1].end,replacement(bind),rule,why,needs_adapt)
    if DIGEST(source)==ORIGINAL_HUD_GROUP["processor.h"] and DIGEST(source) in original_hud_context:
        def inside_show(i,end,_):
            matches=[]
            for j in range(len(tokens)):
                m=match_at(tokens,j,"void Show ( ) {")
                if m:
                    close=paired(tokens,m[0]-1,"{","}")
                    if close is not None:matches.append((j,close))
            return len(matches)==1 and matches[0][0]<i<end<matches[0][1]
        rule("AGridToCoordinate ( row + 1 , col + 1 , x , y ) ;","original-hud-grid-count",
             lambda _:"AGridToCoordinate(row+1,col+1,x,y); const auto nativeHud=AvZNext::OriginalLawnToHud(x,y); x=nativeHud.first; y=nativeHud.second;",
             "grid-derived display only: actual native widget projection; gameplay and literal anchors unchanged",True,inside_show)
        rule("y -= 20 ;","original-hud-danger-grid",
             lambda _:"y-=20; const auto nativeHud=AvZNext::OriginalLawnToHud(x,y); x=nativeHud.first; y=nativeHud.second;",
             "apply original lawn offset before actual HUD projection",True,inside_show)
        rule("y += 20 ;","original-hud-jalapeno-grid",
             lambda _:"y+=20; const auto lawnRect=AvZNext::OriginalLawnHudRect(x+120,y,80*8,10); const auto nativeHud=AvZNext::OriginalLawnToHud(x,y); x=nativeHud.first; y=nativeHud.second;",
             "project the original lawn text and rectangle independently, preserving screen anchors",True,inside_show)
        rule("ARect ( x + 120 , y , 80 * 8 , 10 )","original-hud-jalapeno-rectangle",
             lambda _:"lawnRect","consume the already mapped grid-world rectangle; no double offset",True,inside_show)
    reisen=private_compat and adaptations and DIGEST(source) in private_reisen_context and DIGEST(source) in tuple(PRIVATE_REISEN_GROUP.values())+tuple(PRIVATE_REISEN_LATEST.values())
    # The one historical file has a TEST-only native restart callback which is
    # not equivalent to a NEXT worker. Require the complete pinned context,
    # retain the disabled body, and forbid compiling TEST even with TEST=0 or
    # headers that define it. The regular mapper remains conservative.
    if reisen_default_demo_only and not (reisen and private_maid and
        frozenset(private_reisen_context)==frozenset(PRIVATE_REISEN_GROUP.values()) and
        DIGEST(source)==PRIVATE_REISEN_GROUP["reisen__fe_24.cpp"]):
        raise ValueError("Reisen default/DEMO-only gate requires exact historical full source context and explicit private maid/scenario adaptation")
    reisen_inactive_test_span=None
    if reisen_default_demo_only:
        test_directives=list(re.finditer(r"(?m)^[ \t]*#ifdef TEST[ \t]*$",source))
        if [loc(m.start())["line"] for m in test_directives]!=[117,134,172]:
            raise ValueError("Reisen TEST directive audit shape changed")
        start=test_directives[1].start()
        end=re.search(r"(?m)^[ \t]*#endif[ \t]*$",source[start:])
        if end is None or loc(start+end.start())["line"]!=153:raise ValueError("Reisen TEST callback boundary changed")
        reisen_inactive_test_span=(start,start+end.end())
        # Include an early guard before headers, and another immediately before
        # each exact original TEST directive. #line preserves source line values.
        for pos in [0]+[m.start() for m in test_directives]:
            guard=("#if defined(TEST)\n#error PVZ_NEXT_REISEN_TEST_UNSUPPORTED: compile only default or DEMO\n#endif\n"
                   +f"#line {loc(pos)['line']}\n")
            edits.append(dict(loc(pos),start=pos,end=pos,original_sha256=DIGEST(""),replacement=guard,
                rule="reisen-default-demo-compile-gate",semantics="hard compile rejection of any defined TEST macro; preserve original source and line values",adaptation=True))
    if reisen:
        # The exact pinned source group only. Replace external plugin headers
        # with independently implemented NEXT declarations, not copied code.
        for m in re.finditer(r'(?m)^#include "(?:mod/mod\.h|SetZombiesPlus/main\.h)"$',source):
            if not any(t.kind=="comment" and t.start<=m.start()<t.end for t in all_tokens):
                edits.append(dict(loc(m.start()),start=m.start(),end=m.end(),original_sha256=DIGEST(m.group()),
                                  replacement="#include <avz.h> // NEXT explicitly isolated semantic adapter",
                                  rule="private-reisen-independent-module",semantics="no external binary patch or AvZLib source copied; native scoped modules and configured roster required",adaptation=True))
        rule("EnableModsScoped ( SaveDataReadOnly , RemoveFog , DisableItemDrop )","private-reisen-scoped-mods",
             lambda _:"AvZNext::DeclarePrivateScopedMods(7)","native isolated save protection, actual fog removal, suppress zombie death loot only; host must authorize",True)
        rule("AMRef < int > ( 0x6a9ec0 , 0x768 , 0x160 , 0x6c )","private-reisen-startup-round",
             lambda _:"AvZNext::PrivateStartupRound()","actual native survival chooser round before script startup; no address read",True)
        rule("ASetZombies (","private-reisen-configured-roster",
             lambda _:"AvZNext::RequirePrivateScenarioRoster(","host must have actually generated and acknowledged this exact native INTERNAL roster; never ordinary mode",True)
        rule("ASetZombiesLimits (","private-reisen-wave-limits",
             lambda _:"AvZNext::RequirePrivateScenarioLimits(","host must actually have accepted these exact per-wave conditions via bounded native re-generation; explicit failure",True)
        rule("AMainObject * operator -> ( ) {","read-only-main-object-proxy",
             lambda _:"const AMainObject* operator->(){","native main observation is immutable; no original writable pointer",True)
        rule("} mo ;","preserve-unused-test-proxy",lambda _:"} mo [[maybe_unused]];","default variant references the proxy only in disabled TEST; standard attribute",True)
        rule("PropFilter ( & AZombie :: ExistTime , 0 )","private-native-new-wave-cohort",
             lambda _:"AvZNext::PrivateNewWaveZombies()","current actual native wave anchor and born-from-wave cohort, avoids assuming original age tick convention",True)
        rule("PropFilter ( & AZombie :: AtWave , ANowWave ( ) - 1 )","private-native-zombie-wave-origin",
             lambda _:"AvZNext::PrivateZombiesFromWave(ANowWave()-1)","actual current native active entities with same native origin wave, including offscreen; private profile required",True)
        rule("aFieldInfo . isRoof","native-observed-roof-scene",
             lambda _:"(AGetMainObject()->Scene()==4)","read actual current native scene, not original field-info memory",True)
        rule("ATerminate ( )","observed-worker-stop",
             lambda _:"AvZNext::RequestStop()","stop script and let host release native ownership/scoped mods; no guessed key injection",True)
        rule("a ( 5 , 9 )","legacy-squash-alias",
             lambda _:"W(5,9)","AvZ old 240205 shorthand a is squash at nominal -182cs; existing native squash action adapter has same nominal offset, not measured guaranteed explosion",True)
        rule("AGetZombieTypeList ( )","private-reisen-native-allowed-types",
             lambda _:"AvZNext::PrivateStartupZombieTypeList()","actual private native allowed types, not partial street preview; requires authorized chooser",True)
    motion=private_compat and DIGEST(source) in private_motion_context and DIGEST(source) in PRIVATE_MOTION_GROUP.values()
    if motion and DIGEST(source)==PRIVATE_MOTION_GROUP["GetZombieAbscissa.h"]:
        for i in range(len(tokens)):
            m=match_at(tokens,i,"inline std :: vector < float > AGetZombieAbscissas ( int index , int timeLength ) {")
            if m:
                end,_=m;close=paired(tokens,end-1,"{","}")
                if close is None:raise ValueError("motion helper shape changed")
                replace(tokens[end].start,tokens[close-1].end,
                        "return AvZNext::EstimatePrivateGroundMotion(AvZNext::PrivateCurrentZombieArray().at(static_cast<std::size_t>(index)).Id(),timeLength);",
                        "private-conditional-ground-motion","native current ground animation estimate only; no original address, supports live unobstructed unchilled basic ground zombies; unsupported throws",True,True)
    if motion and DIGEST(source)==PRIVATE_MOTION_GROUP["TickPlanterPlus.h"]:
        rule("index < plantQueue [ i ] . size ( )","explicit-indexed-integral-loop-comparison",
             lambda _:"AvZNext::LegacyIndexLessThanSize(index,plantQueue[i].size())","same built-in usual integral promotions, preserve index type",True)
    if motion and DIGEST(source)==PRIVATE_MOTION_GROUP["h2o__pe_3c8p.cpp"]:
        rule("gameSpeedGear < _gameSpeeds . size ( ) - 1","explicit-indexed-integral-limit",
             lambda _:"AvZNext::LegacyIndexLessThanSize(gameSpeedGear,_gameSpeeds.size()-1)","same built-in usual integral promotions; fixed nonempty original speed list",True)

        def inside_separation(i,end,_):
            for j in range(len(tokens)):
                m=match_at(tokens,j,"void SeparateLastZombie ( int wave ) {")
                if m:
                    close=paired(tokens,m[0]-1,"{","}")
                    return close is not None and j<i<end<close
            return False
        rule("AGetMainObject ( ) -> ZombieArray ( )","private-current-all-zombies",
             lambda _:"AvZNext::PrivateCurrentZombieArray()",
             "dedicated private held survival frame including actual offscreen entities; matching immutable index restricted to this callback",True,inside_separation)
        rule("AGetMainObject ( ) -> ZombieTotal ( )","private-current-zombie-count",
             lambda _:"static_cast<int>(zombies.size())","same captured private entity list as adjacent array",True,inside_separation)
        rule("zombieEnterMovements . emplace_back ( temp ) ;","private-motion-crossing-proof",
             lambda _:'if(std::none_of(temp.absccisas.begin(),temp.absccisas.end(),[](float x){return x<765;})){throw std::domain_error("ground zombie does not enter within supported prediction horizon");} zombieEnterMovements.emplace_back(temp);',
             "do not reuse previous candidate time when this conditional prediction does not cross x=765 within 820 ticks",True,inside_separation)
        rule("int maxEnterTime = zombieEnterMovements [ 0 ] . enter_time ;","private-motion-empty-refusal",
             lambda _:'if(zombieEnterMovements.empty()){throw std::domain_error("no eligible current ground zombie for motion strategy");} int maxEnterTime = zombieEnterMovements[0].enter_time;',
             "explicit fail-closed on missing candidate; no invalid vector indexing or fabricated estimate",True,inside_separation)
        rule("p . MRef < int > ( 0xb4 )","private-plant-recently-eaten",
             lambda _:"AvZNext::PrivateRecentlyEaten(p)","actual native recently eaten countdown, not visual flash",True)
        rule("zombies . MRef < int > ( 0xcc )","private-zombie-body-max",
             lambda _:"AvZNext::PrivateZombieBodyMax(zombies)","actual current native maximum body HP, not armor or arbitrary memory",True)
        rule("int index_ready_Fire = - 1 ;","cannon-grid-source",
             lambda _:"std::optional<AGrid> index_ready_Fire;","retain first ready cannon choice, no original array index",True)
        rule("index_ready_Fire = plants . MRef < uint16_t > ( 0x148 ) ;","cannon-grid-identity",
             lambda _:"index_ready_Fire = AGrid{plants.Row()+1,plants.Col()+1};","native visible cannon coordinates",True)
        rule("index_ready_Fire >= 0","cannon-source-exists",lambda _:"index_ready_Fire.has_value()","no sentinel fabricated",True)
        for row,col in [(2,8),(5,7)]:
            rule(f"AAsm :: ReleaseMouse ( ) ; AAsm :: Fire ( 80 * {col} , 55 + 85 * {row} , index_ready_Fire ) ; AAsm :: ReleaseMouse ( ) ;",
                 "ordinary-cannon-crosshair",lambda _,row=row,col=col:f"ACobManager::RawFire(index_ready_Fire->row,index_ready_Fire->col,{row},{col}.0f);",
                 "native ordinary visible cannon dispatch, same crosshair grid destination; never release human cursor, may refuse busy state",True)
    if DIGEST(source) in unused_replay_context and DIGEST(source) in {
        group[name] for group in UNUSED_REPLAY_GROUPS for name in group if name.endswith(".cpp")}:
        matches=[]
        for i in range(len(tokens)):
            found=match_at(tokens,i,"void Replay ( ) {")
            if found:
                end,_=found
                closing=paired(tokens,end-1,"{","}")
                if closing is not None:matches.append((i,closing))
        references=[t for t in tokens if t.kind=="code" and t.value=="Replay"]
        if len(matches)==1 and len(references)==1:
            i,closing=matches[0]
            names=[t.value for t in tokens[i:closing+1] if t.kind=="code"]
            required={"aReplay","SetSaveDirPath","SetMaxSaveCnt","StartRecord","StartPlay","Stop","Pause","GoOn","ShowOneTick","GetPlayIdx"}
            if required<=set(names) and names.count("AConnect")==5:
                replace(tokens[i].start,tokens[closing].end,
                    "/* NEXT explicit migration: uncalled optional original Replay debug routine excluded; original source retained. */",
                    "exclude-unused-replay-debug",
                    "exact audited standalone source group, no code reference to this optional debug definition; active game body unchanged; original AReplay interaction remains unsupported",
                    True,True)
    # The iteration itself may be the intentional condition/side effect.
    # Suppress only the unused binding diagnostic, never remove the loop.
    for i in range(len(tokens)):
        found=match_at(tokens,i,"for ( auto && @name : aAliveZombieFilter ) {")
        if not found:continue
        end,bind=found;close=paired(tokens,end-1,"{","}")
        if close is None:continue
        body=tokens[end:close]
        if any(t.kind=="code" and t.value==bind["@name"] for t in body):continue
        a,b=tokens[i].start,tokens[close].end
        if any(a<j and b>x for x,j in unsafe):continue
        t=tokens[i+2]
        replace(t.start,t.end,"[[maybe_unused]] auto","range-binding-unused",
                "preserve native visible filter iteration, body, break and binding; C++ standard warning annotation only")
    rule("ARemovePlant ( %row , %col )","priority-normal-shovel",
         lambda b:f"AvZNext::PriorityShovel({b['%row']}, {b['%col']})",
         "current visible unique priority layer, actual ordinary shovel with native identity guard and terminal ACK; not direct deletion, can reject inaccessible target",
         True)
    # Preserve the original shared gargantuar classification control flow.
    # The explicit standard attribute changes no executed operation.
    for i in range(len(tokens)):
        found=match_at(tokens,i,"case AHY_32 : isNeedFire = true ; case ABY_23 :")
        if found:
            t=tokens[i+6]
            replace(t.start,t.end,"; [[fallthrough]];","explicit-existing-fallthrough",
                    "retain exact original fallthrough into ABY_23; standard warning annotation only")
    hook_ranges=[]
    for i,t in enumerate(tokens[:-1]):
        if t.kind=="code" and t.value=="AOnExitFight" and tokens[i+1].value=="(":
            end=paired(tokens,i+1,"(",")")
            if end is not None:
                hook_ranges.append((i,end))
    within_exit=lambda start,end,_:any(a<start and end<=b for a,b in hook_ranges)
    rule("AGetMainObject ( ) -> MPtr ( 0x160 ) -> MRef < int > ( 0x6C )","public-survival-round",
         lambda _:"AGetMainObject()->SurvivalRound()",
         "read-only current observed native survival round; unavailable outside a verified survival frame")
    for op in ("==","!="):
        for old,new in (("ZOMBIES_WON","lost"),("LEVEL_INTRO","survival-transition")):
            rule(f"AGetPvzBase ( ) -> GameUi ( ) {op} AAsm :: {old}","observed-fight-exit",
                 lambda _,op=op,new=new:f'(AvZNext::RequireObservedFightExitReason() {op} "{new}")',
                 "map only in AOnExitFight; confirmed NEXT terminal reason rather than the original UI memory enum",
                 True,within_exit)
    rule("10.0 / AGetPvzBase ( ) -> TickMs ( )","requested-host-pace",
         lambda _:"AvZNext::RequestedHostPace()",
         "configured host pacing multiplier, not native update milliseconds or measured FPS",True,
         # Only rewrite a syntactically independent quotient. E.g.
         # x / 10.0 / TickMs() associates left; replacing the tail changes it.
         lambda i,end,b: i == 0 or tokens[i-1].value in {
             "return", "co_return", "(", "[", "{", ",", "=", "?", ":", ";", "==", "!=", "&&", "||"
         })

    # Preserve the old int index type and integer promotions explicitly.
    # The C++ helper only accepts an integral container size, not a custom
    # operator< or object proxy, so unknown semantics fail at compilation.
    for i in range(len(tokens)):
        m=match_at(tokens,i,"for ( int @idx = 0 ; @idx < @container . size ( ) ; ++ @idx )")
        if m:
            end,b=m
            replace(tokens[i+7].start,tokens[i+13].end,
                    f"AvZNext::LegacyIndexLessThanSize({b['@idx']}, {b['@container']}.size())",
                    "explicit-integral-loop-comparison",
                    "keep int counter and the original built-in usual arithmetic conversions; custom size return types rejected")

    # The complete bounded helper shape proves the two removed locals cannot be
    # used by the remainder of this function. All identifiers are captured.
    pattern=("float @fn ( AZombie * @z ) { auto @code = @z -> MRef < uint16_t > ( 0x118 ) ; "
             "auto @arr = AGetPvzBase ( ) -> AnimationMain ( ) -> AnimationOffset ( ) -> AnimationArray ( ) ; "
             "auto @rate = @arr [ @code ] . CirculationRate ( ) ; return @rate - %threshold ; }")
    for i in range(len(tokens)):
        m=match_at(tokens,i,pattern)
        if m:
            end,b=m
            # Leave the declaration and original threshold/return statement
            # intact; replace only the three-declaration private index lookup.
            body=i+8
            ret=next(j for j in range(body,end) if tokens[j].value=="return")
            replace(tokens[body].start,tokens[ret-1].end,
                    f"auto {b['@rate']} = {b['@z']}->AnimationPtr().CirculationRate();",
                    "native-visible-animation-rate",
                    "current visible native circulation rate; hidden or stale throws; original hammer threshold needs game-level validation",True)

    # An audited complete original recovery helper uses private animation
    # codes and old-engine timing constants. Match the normalized body digest
    # (not an arbitrary same-named function) before switching to actual NEXT
    # cooldown. No original source body is included in this tool.
    for i in range(len(tokens)):
        m=match_at(tokens,i,"int GetCobRecoverTime ( APlant * @p ) {")
        if m:
            end,b=m
            closing=paired(tokens,end-1,"{","}")
            if closing is not None:
                digest=DIGEST(" ".join(t.value for t in tokens[end:closing]))
                if digest=="47ae3ae0e129e3a798d03b60a52b42477a7ede4c7c3c586dd875dac1e59ee540":
                    replace(tokens[end].start,tokens[closing-1].end,
                            f"return AGetCobRecoverTime({b['@p']});",
                            "native-cannon-cooldown",
                            "actual current native cannon recovery; old-engine constants and animation indices are not equivalent",True)

    # Preserve boolean-only uses separately from the narrowly mapped public
    # same-frame observation borrow. Ordinary valueless requests stay async.
    def simple_card_call(i):
        if i+1>=len(tokens) or tokens[i].value!="ACard" or tokens[i+1].value!="(":
            return None
        close=paired(tokens,i+1,"(",")")
        if close is None:return None
        depth=0;commas=0
        for t in tokens[i+2:close]:
            if t.kind!="code":continue
            if t.value in {"{","}"}:return None  # initializer-list/vector overload is not a single card
            if t.value in {"(","["}:depth+=1
            elif t.value in {")","]"}:depth-=1
            elif t.value=="," and depth==0:commas+=1
        return close if commas==2 and depth==0 else None
    why="terminal ordinary native card ACK on held tick; boolean success only, no immediate pointer; requires --confirmed-card --exact-sync"
    for i in range(len(tokens)):
        close=simple_card_call(i)
        if close is None:continue
        following=[t.value for t in tokens[close+1:close+3]]
        preceding=[t.value for t in tokens[max(0,i-2):i]]
        if (i>=4 and [t.value for t in tokens[i-4:i-2]]==["auto","*"] and
                IDENT.fullmatch(tokens[i-2].value) and tokens[i-1].value=="=" and following[:1]==[";"]):
            replace(tokens[i].start,tokens[i].end,"AvZNext::ConfirmedPlant","confirmed-card-plant-borrow",
                    "held tick checked public new plant; read-only until next frame, unavailable or failed returns nullptr; requires --confirmed-card --exact-sync",True)
        elif preceding in (["if","("],["while","("]) and following[:1]==[")"]:
            replace(tokens[i].start,tokens[i].end,"AvZNext::ConfirmedCard","confirmed-card-bool",why,True)
        elif preceding in (["if","("],["while","("]) and following in (["!=","nullptr"],["==","nullptr"]):
            call=source[tokens[i].end:tokens[close].end]
            neg="!" if following[0]=="==" else ""
            replace(tokens[i].start,tokens[close+2].end,neg+"AvZNext::ConfirmedCard"+call,
                    "confirmed-card-null-test",why,True)
        elif i>=3 and tokens[i-3].value=="auto" and IDENT.fullmatch(tokens[i-2].value) and tokens[i-1].value=="=":
            name=tokens[i-2].value
            shape=match_at(tokens,close+1,"; if ( @var != nullptr )")
            if (shape and shape[1]["@var"]==name and
                    sum(t.value==name for t in tokens)==2):
                end=shape[0]
                # Keep both statements and original formatting. The bounded
                # variable occurrence proof rules out pointer dereferences.
                a=tokens[i].start;b=tokens[end-1].end
                comp_start=tokens[close+4].start
                comp_end=tokens[close+6].end
                replacement="AvZNext::ConfirmedCard"+source[tokens[i].end:comp_start]+name+source[comp_end:b]
                replace(a,b,replacement,"confirmed-card-local-predicate",why,True)

    # An audited former pointer-returning lambda is used only as a condition
    # or for effects. Verify the complete body digest and every use before
    # converting its return type to bool and nullptr returns to false.
    shape=("auto @name = [ ] ( int @row , int @col , const std :: vector < APlantType > & @list ) -> APlant * {")
    for i in range(len(tokens)):
        m=match_at(tokens,i,shape)
        if not m:continue
        end,b=m;closing=paired(tokens,end-1,"{","}")
        if closing is None:continue
        body=tokens[end:closing]
        if DIGEST(" ".join(t.value for t in body))!="13a09b123a0904f5db52925d86f0fb4ea67f1213dc5ccb8ad86c68ed9d25f2c8":continue
        uses=[j for j,t in enumerate(tokens) if t.value==b["@name"] and j!=i+1]
        if len(uses)!=3:continue
        valid=True
        for j in uses:
            if j<=closing or j+1>=len(tokens) or tokens[j+1].value!="(":valid=False;break
            last=paired(tokens,j+1,"(",")")
            if last is None or last+1>=len(tokens):valid=False;break
            cond=j>=2 and [v.value for v in tokens[j-2:j]]==["if","("] and tokens[last+1].value==")"
            standalone=tokens[last+1].value==";" and j>0 and tokens[j-1].value in {"{",";","}"}
            if not(cond or standalone):valid=False;break
        if not valid:continue
        a=tokens[end-3].start
        replacements=[(a,tokens[end-2].end,"bool")]
        for j in range(end,closing-1):
            if tokens[j].value=="return":
                if tokens[j+1].value=="nullptr":
                    replacements.append((tokens[j+1].start,tokens[j+1].end,"false"))
                elif tokens[j+1].value=="ACard" and simple_card_call(j+1) is not None:
                    replacements.append((tokens[j+1].start,tokens[j+1].end,"AvZNext::ConfirmedCard"))
        # Only emit individual token edits, never retain the external
        # function body in the audit report or product source.
        if any(u<e["end"] and v>e["start"] for u,v,_ in replacements for e in edits):
            raise ValueError("overlapping audited helper mappings")
        if any(u<j and v>k for u,v,_ in replacements for k,j in unsafe):
            note(a,"confirmed-card-bool-only-helper","helper transformation crosses a macro")
            continue
        for u,v,repl in replacements:
            replace(u,v,repl,"confirmed-card-bool-only-helper",why,True)

    # Deliberate version adaptation only for a literal minimum of 230501.
    # Do not spoof __AVZ_VERSION__, remove other preprocessor guards or imply
    # support for arbitrary versions. The source is still audited/compiled.
    version=re.compile(r"(?m)^[ \t]*#[ \t]*if[ \t]+__AVZ_VERSION__[ \t]*<[ \t]*230501[ \t]*(?=\r?$)")
    for m in version.finditer(source):
        # Confirm the original location really is a preprocessing directive,
        # not a multiline comment/raw literal containing an example.
        if not any(t.kind != "code" and t.start<=m.start()<t.end for t in all_tokens):
            if adaptations:
                edits.append(dict(loc(m.start()),start=m.start(),end=m.end(),
                                  original_sha256=DIGEST(m.group()),
                                  replacement="#if !defined(PVZ_NEXT_SOURCE_MAP_V1)",
                                  rule="explicit-minimum-version-port",
                                  semantics="select audited NEXT source-map API, not a forged AvZ version; requires regression",
                                  adaptation=True))
            else:
                note(m.start(),"explicit-minimum-version-port","original minimum-version guard requires explicit --adapt-observations","review-required")
    if legacy_file_effects:
        for effect in legacy_file_effects:
            note(effect["start"],"legacy-file-effect-blocked","active or unreviewed legacy filesystem/save path: no runnable migration; only exact complete pinned group may be compiled as an isolated audit")
        if not audit_copy_retained:
            # Fail closed even for programmatic converter users who ignore
            # findings. The guard is an explicit reversible zero-length edit;
            # the original source remains untouched and CLI output is refused.
            edits.append(dict(loc(0),start=0,end=0,original_sha256=DIGEST(""),
                replacement='#error "NEXT source migration blocked: active or unreviewed legacy file effects"\n',
                rule="legacy-file-effects-compile-gate",semantics="active file writes not migrated; no executable may be produced by default",adaptation=False))
    # At shared offset zero, the hard fail guard must be applied LAST in
    # reverse order, so a normal edit cannot overwrite its inserted bytes.
    edits.sort(key=lambda e:(e["start"],0 if e["rule"]=="legacy-file-effects-compile-gate" else 1))
    out=source
    for e in reversed(edits):
        out=out[:e["start"]]+e["replacement"]+out[e["end"]:]
    remaining=[t for t in tokens if not any(e["start"]<=t.start<e["end"] for e in edits)]
    prohibited={
        "AOnBeforeExit":"original injected process-exit hook has no equivalent in the ordinary worker; no callback emitted",
        "MRef":"unmapped typed private reference; identify public semantics or refuse access",
        "MPtr":"unmapped private pointer chain",
        "AMRef":"arbitrary original-process address access",
        "AGetPvzBase":"unmapped original process base/metadata access",
        "AnimationCode":"private animation index; use a current visible semantic observation",
        "ZombieList":"future/internal spawn list, not equivalent to observed roster",
        "RefreshCountdown":"private future wave timer; use a confirmed observed anchor",
        "aReplay":"full game memory replay/seek is not yet mapped; observation playback is not equivalent",
        "AMaidCheats":"original cheat state mutation is not ordinary input",
        "ARemovePlant":"original direct game deletion is not an ordinary shovel operation",
        "Speed":"private original movement speed; native observed motion adaptation requires review",
        "AGetZombieAbscissas":"original private motion prediction; migrate explicitly to current visible decision inputs",
        "ReleaseMouse":"original low-level input manipulation; use ordinary host action",
    }
    review={
        "AOnAfterInject":"requires explicit --worker-start-hooks; worker startup is not original process injection",
        "ASetWavelength":"only the separately negotiated private native wavelength profile is supported; not an ordinary timing control",
        "ASetZombies":"native random roster is not the original forced spawn list; use only explicitly allowed natural migration",
        "ASetPlantActiveTime":"validate actual native effect timing; do not write timers",
        "AAssumeWavelength":"validate actual natural committed wave; no time writes",
        "AEnterGame":"require explicitly launched native mode; runtime automatic restart not equivalent",
        "Trig":"natural observed wave timing must match explicit strategy assumptions",
    }
    # Audited 241030 public API names whose actual NEXT contracts differ.
    # Direct unqualified calls only; unrelated class members/namespaces are not
    # inferred. The lexical report is not a parser nor an execution guarantee.
    missing_calls={
        "AGetGraves":"original grave scan unavailable; current place-item observation exposes crater/ladder only, not hidden graves",
        "AGameIsPaused":"original pause query not available in this SDK",
        "AClickGrid":"raw original grid click not mapped; use ordinary typed card/shovel/cannon action with terminal receipt",
        "AClickSeed":"raw original seed click not mapped; use an ordinary typed card action with terminal receipt",
        "ALeftClick":"raw original pixel click not mapped; use a typed ordinary action",
        "ASetAdvancedPause":"original advanced pause mutates engine state; not implemented by ordinary SDK",
        "ASetUpdateWindow":"original rendering toggle has no ordinary SDK mapping",
        "AWaitUntil":"original synchronous blocking wait unavailable; use AConnect or ACoScript/co_await ATime with the reviewed scheduler",
    }
    limited_calls={
        "ACreateRandomTypeList":"requires separately enabled --random-roster-list with PVZNEXT_AVZ2_LIVE_EXACT_ROSTER_PORT, each fresh ordinary same-board native pool/fog/roof chooser; returns local list only, separate explicit native ASetZombies exact registration",
        "ASetWaveZombies":"only a worker compiled with PVZNEXT_AVZ2_LIVE_EXACT_ROSTER_PORT and explicitly enabled exact startup roster; no mid-fight replacement",
        "ASetGameSpeed":"host pacing only with --script-pace --exact-sync; no original game-loop speed mutation",
    }
    # DSL names P/PP/D/DD are too short to classify without an explicit
    # shorthand header. Keep the original calls and ask for game-level timing
    # review; the original nominal horizon is not a guaranteed actual impact.
    def is_dsl_include(a,b):
        values=[t.value for t in all_tokens if a<=t.start<b and t.kind!="comment"]
        if values and values[0]=="\ufeff":values=values[1:]
        if values[:2]==["%",":"]:values=["#"]+values[2:]
        return values in (["#","include",'"dsl/shorthand.h"'],
                          ["#","include","<","dsl","/","shorthand",".","h",">"])
    dsl_header=any(is_dsl_include(a,b) for a,b in unsafe)
    def unqualified(i,namespaces=()):
        # Don't classify unrelated object members or unknown namespaces.
        # A leading global :: is allowed; known legacy namespace is exact.
        if not i:return True
        prev=remaining[i-1].value
        if prev in {".","->"}:return False
        if prev!="::":return True
        if i==1:return True
        owner=remaining[i-2].value
        if owner in namespaces:
            if i<3:return True
            before=remaining[i-3].value
            if before!="::":return before not in {".","->"}
            return i==3 or remaining[i-4].value in {";","{","}","(","[",",","=","return"}
        return owner in {";","{","}","(","[",",","=","return"}
    def direct_cannon_type_declaration(i):
        j=i+1
        if j<len(remaining) and remaining[j].value in {"*","&","&&"}:j+=1
        return j<len(remaining) and IDENT.fullmatch(remaining[j].value) is not None
    legacy_namespace=any(match_at(remaining,i,"using namespace AvZ ;") or match_at(remaining,i,"using AvZ :: PaoOperator ;")
                         for i in range(len(remaining)))
    for i,t in enumerate(remaining):
        if t.kind != "code":continue
        v=t.value
        if private_maid and v=="AMaidCheats" and any(match_at(remaining,i,"AMaidCheats :: "+method+" ( )") for method in ("Dancing","CallPartner","Move","Stop")):
            note(t.start,"private-AMaidCheats",
                 "explicit separately authorized private local debug dancer clock; this changes gameplay, never ordinary AI; no original memory write",
                 "review-required")
        elif private_compat and v in {"RefreshCountdown","ZombieList"}:
            note(t.start,"private-"+v,
                 "requires separately authorized local private AvZ fixture and exact held survival tick; read-only copy, not original writable memory or pointer",
                 "review-required")
        elif reisen and v=="ASetWavelength":
            note(t.start,"private-reisen-demo-wavelength","requires independently authorized private native timing profile and exact wave-anchor+1; never ordinary play","review-required")
        elif motion and v=="AGetZombieAbscissas":
            note(t.start,"private-conditional-ground-motion","native model estimate only; original animation constants not assumed equal","review-required")
        elif v in missing_calls and unqualified(i) and i+1<len(remaining) and remaining[i+1].value=="(":
            note(t.start,v,missing_calls[v])
        elif v in limited_calls and unqualified(i) and i+1<len(remaining) and remaining[i+1].value=="(":
            note(t.start,v,limited_calls[v],"review-required")
        elif v=="AWaitForFight" and unqualified(i) and i+1<len(remaining) and remaining[i+1].value=="(":
            if match_at(remaining,i,"AWaitForFight ( )"):
                note(t.start,v,"already active native fight only; requires --active-script, not chooser registration or skip-tick waiting","review-required")
            else:
                note(t.start,v,"original bool overload/skip-tick wait not implemented; only no-argument --active-script contract available")
        elif v=="AReplay" and unqualified(i):
            note(t.start,v,"original replay/rollback class not provided; NEXT observation playback is not equivalent")
        elif v in {"AItem","aAliveItemFilter"} and unqualified(i):
            note(t.start,v,"requires --visible-items; only current visible ordinary drop observations; no hidden items, original array slot, or mutable pointer","review-required")
        elif v=="AKey" and unqualified(i):
            note(t.start,v,"only explicit startup AConnect(AKey(code), callback) for uppercase A-Z/digits with --board-keys --exact-sync; add --board-key-press for new-and-still-held AKey; no original GLOBAL/priority/other virtual keys; verify actual focus and edge behavior","review-required")
        elif v=="AConnect" and unqualified(i) and i+3<len(remaining) and [x.value for x in remaining[i+1:i+3]]==["(","AKey"] and remaining[i+3].value in {"(","{"}:
            end=paired(remaining,i+1,"(",")")
            if end is not None:
                depth=0;commas=0
                for x in remaining[i+2:end]:
                    if x.kind!="code":continue
                    if x.value in {"(","{","["}:depth+=1
                    elif x.value in {")","}","]"}:depth-=1
                    elif x.value=="," and depth==0:commas+=1
                if commas>1:
                    note(t.start,"AKey-overload","original priority/runMode overload is not available on the startup board-key bridge")
        elif v in prohibited:
            note(t.start,v,prohibited[v])
        elif v in review:
            note(t.start,v,review[v],"review-required")
        elif v=="ABackToMain" and match_at(remaining,i,"ABackToMain ( false )"):
            if reisen_inactive_test_span and reisen_inactive_test_span[0]<t.start<reisen_inactive_test_span[1] and loc(t.start)["line"]==145:
                note(t.start,"unsaved-return","original automatic unsaved exit retained in inactive TEST-only hook; TEST hard-rejected by explicit default/DEMO gate; not runtime-equivalent","review-required")
            else:note(t.start,"unsaved-return","original automatic unsaved exit is not a player-confirmed ordinary return")
        elif v=="std" and match_at(remaining,i,"std :: filesystem :: copy"):
            note(t.start,"legacy-save-copy","external save rollback path; migrate to a disposable native save workflow explicitly")
        elif v=="AAsm" and unqualified(i) and any(match_at(remaining,i,"AAsm :: "+name) for name in ("Fire","RoofFire")):
            note(t.start,"raw-cannon","raw original index and coordinate must map to a unique visible ordinary cannon")
        elif v=="pao_operator" and unqualified(i,("AvZ",)) and any(match_at(remaining,i,"pao_operator . "+name+" (")
                for name in ("resetPaoList","autoGetPaoList","pao","recoverPao","roofPao","fixLatestPao")):
            note(t.start,"legacy-cannon-runtime","AvZ1 cannon operator is not the AvZ2 SDK; use a separately reviewed legacy plan/runtime port, preserving registration order and verifying native acknowledgements")
        elif v=="PaoOperator" and unqualified(i,("AvZ",)) and direct_cannon_type_declaration(i) and (
                legacy_namespace or (i>=2 and [q.value for q in remaining[i-2:i]]==["AvZ","::"])):
            note(t.start,"legacy-cannon-runtime","known AvZ1 cannon manager type requires the separate reviewed legacy port; v2rt does not provide it")
        elif v=="AvZNext" and unqualified(i) and match_at(remaining,i,"AvZNext :: ScheduleRawFire ("):
            note(t.start,"native-cannon-schedule","requires --cobs and current observed source grid (not fixed plant identity), exact observed wave/tick proof and terminal native ACK; scheduling is not a firing receipt","review-required")
        elif dsl_header and v in {"P","PP","D","DD"} and i+1<len(remaining) and remaining[i+1].value=="(" and (
                i==0 or remaining[i-1].value not in {".","->","::"}):
            note(t.start,"native-dsl-cannon-timing","DSL shorthand schedules the stock NEXT nominal impact horizon; verify actual scene, legal source/terminal ACK, wave anchor and collision effects",
                 "review-required")
        elif v=="AGetCobRecoverTime" and unqualified(i) and i+1<len(remaining) and remaining[i+1].value=="(":
            note(t.start,"native-cannon-recovery-profile","requires current observed cannon with --cobs; exact cooldown needs --cob-cooldown; unknown is -1, absent INT_MIN, not ready",
                 "review-required")
        elif v in {"aCobManager","ACobManager"} and unqualified(i):
            sep="." if v=="aCobManager" else "::"
            methods=("Fire","RawFire","RecoverFire","RoofFire","RawRoofFire","RecoverRoofFire",
                     "GetUsableList","GetUsablePtr","GetRecoverList","GetRecoverPtr","GetRoofFlyTime",
                     "GetRoofUsablePtr","GetRoofRecoverPtr","GetRoofUsableList","GetRoofRecoverList","Plant","FixLatest")
            method=next((name for name in methods if match_at(remaining,i,f"{v} {sep} {name} (")),None)
            if method:
                if method=="GetRoofFlyTime":
                    message="returns stock NEXT nominal empty-target horizon, not original per-column actual impact timing"
                elif method in {"Plant","FixLatest"}:
                    message="requires explicit native cannon repair profile and ordinary legal operations; inspect repair status and terminal native ACK"
                else:
                    message="requires --cobs; fire result is local selection, not terminal native ACK; verify cooldown, roof timing and native impacts explicitly"
                note(t.start,"native-cannon-contract",message,"review-required")
            elif v=="ACobManager" and direct_cannon_type_declaration(i):
                # Review at declaration rather than guessing the type of same-named
                # members or shadowed locals at later call sites.
                note(t.start,"native-cannon-contract","explicit cannon manager instance needs matching native observation, cooldown, timing and ACK profiles; verify actual later calls","review-required")
        elif v=="ACard" and i+1<len(remaining) and remaining[i+1].value=="(":
            closing=paired(remaining,i+1,"(",")")
            prev=remaining[i-1].value if i else ""
            nxt=remaining[closing+1].value if closing is not None and closing+1<len(remaining) else ""
            cond=i>1 and prev=="(" and remaining[i-2].value in {"if","while","switch"}
            if cond or prev in {"=","return","!","&&","||"} or nxt in {"==","!=","->"}:
                note(t.start,"synchronous-card-result","map to RequestObservedCard, terminal ACK and later unique current value; do not invent immediate success")
    # Check literal include directives against a bounded list of known absent APIs.
    for t in all_tokens:
        if t.kind=="literal" and t.value in {'"mod/mod.h"','"SetZombiesPlus/main.h"'} and not any(e["start"]<=t.start<e["end"] for e in edits):
            note(t.start,"external-mod","third-party mod dependency needs separate authorized implementation")
    return out, {"input_sha256":DIGEST(source),"output_sha256":DIGEST(out),
                 "edits":edits,"findings":sorted(findings,key=lambda e:(e["line"],e["column"],e["code"])),
                 **({"reisen_default_demo_only":True,"reisen_supported_modes":["default","DEMO"],"reisen_hard_rejected_modes":["TEST"]} if reisen_default_demo_only else {}),
                 "legacy_file_effects":legacy_file_effects,"legacy_save_context_verified":legacy_context_verified,
                 "legacy_ring_candidate_plan":legacy_ring_candidate_plan(source,legacy_context_verified),
                 "legacy_file_output_forbidden":bool(legacy_file_effects),"legacy_copy_retained_for_compile_audit":audit_copy_retained,
                 "status":"blocked" if any(x["level"]=="blocked" for x in findings) else
                          "requires-review" if findings or any(e["adaptation"] for e in edits) else "mapped"}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=pathlib.Path,help="reviewed C++ source file or source directory")
    p.add_argument("--out",type=pathlib.Path,help="new directory for converted files; default report only")
    p.add_argument("--adapt-observations",action="store_true",help="explicitly adopt documented NEXT observation semantics")
    p.add_argument("--private-compat-observations",action="store_true",help="explicitly review native private AvZ wave-plan/countdown mapping; does not enable ordinary game or training access")
    p.add_argument("--reisen-default-demo-only",action="store_true",help="exact historical Reisen group only: retain inactive TEST body and hard-reject any defined TEST macro; default/DEMO compile audit, not runtime compatibility")
    p.add_argument("--private-reisen-scenario",action="store_true",help="exact audited Reisen source group; independent real private scenario startup, no external mods")
    p.add_argument("--private-motion-estimate",action="store_true",help="audited complete H2O source group only; conditional native ground motion and private entities")
    p.add_argument("--private-maid-debug",action="store_true",help="explicitly review isolated dancer clock debugging mode; modifies native dancer gameplay, never ordinary sessions")
    p.add_argument("--original-hud-map",action="store_true",help="exact pinned LiangYi complete group; map only grid-derived original lawn HUD to actual screen, requires original-lawn-coordinate HUD host profile")
    p.add_argument("--exclude-unused-replay-debug",action="store_true",help="explicitly exclude only the proven uncalled optional debug function from an exact pinned complete source group; original retained")
    p.add_argument("--write-partial",action="store_true",help="write incomplete migration for manual work (exit 2)")
    p.add_argument("--compile-audit-only",action="store_true",help="report-only exact pinned legacy save group audit; no source output or runnable migration")
    p.add_argument("--report",type=pathlib.Path,help="new JSON report file; default stdout")
    a=p.parse_args(argv)
    if a.compile_audit_only and (a.out or a.write_partial):p.error("--compile-audit-only is report only; source output is forbidden")
    src=a.source.resolve(strict=True)
    if a.source.is_symlink():
        p.error("source symlinks not accepted")
    root=src.parent if src.is_file() else src
    paths=[src] if src.is_file() else sorted(src.rglob("*"))
    group={}
    for path in paths:
        if path.is_symlink():p.error("source tree must not contain symlinks")
        if path.is_file() and path.suffix.lower() in EXTENSIONS:group[str(path.relative_to(root))]=path.read_bytes().decode("utf-8")
    if a.exclude_unused_replay_debug and (src.is_file() or not a.adapt_observations):
        p.error("--exclude-unused-replay-debug requires complete source directory and --adapt-observations")
    if a.private_reisen_scenario and (src.is_file() or not a.adapt_observations or not a.private_compat_observations):
        p.error("--private-reisen-scenario requires complete audited directory and explicit private observation adaptation")
    reisen_context=verify_private_reisen_context(group) if a.private_reisen_scenario else frozenset()
    if a.private_reisen_scenario and not reisen_context:p.error("private Reisen source group digest mismatch")
    if a.reisen_default_demo_only and (not a.private_reisen_scenario or not a.private_maid_debug or reisen_context!=frozenset(PRIVATE_REISEN_GROUP.values())):
        p.error("--reisen-default-demo-only requires complete historical Reisen group, --private-reisen-scenario and --private-maid-debug")
    if a.private_motion_estimate and (src.is_file() or not a.adapt_observations or not a.private_compat_observations):
        p.error("--private-motion-estimate requires complete audited directory, explicit observation adaptation and private compatibility")
    motion_context=verify_private_motion_context(group) if a.private_motion_estimate else frozenset()
    if a.private_motion_estimate and not motion_context:p.error("private-motion source group digest mismatch")
    context=verify_unused_replay_context(group) if a.exclude_unused_replay_debug else frozenset()
    hud_context=verify_original_hud_context(group) if a.original_hud_map else frozenset()
    if a.original_hud_map and (src.is_file() or not a.adapt_observations or not hud_context):
        p.error("original HUD mapping requires complete pinned source directory and explicit observation adaptation")
    legacy_context=verify_legacy_save_context(group)
    if a.compile_audit_only and (src.is_file() or not legacy_context):p.error("compile-only legacy save audit requires the complete exact pinned source group")
    outputs={}
    for path in paths:
        if path.is_symlink():p.error("source tree must not contain symlinks")
        if not path.is_file() or path.suffix.lower() not in EXTENSIONS:continue
        data=path.read_bytes()
        converted,result=convert(data.decode("utf-8"),a.adapt_observations,a.private_compat_observations,context,a.private_maid_debug,motion_context,reisen_context,hud_context,legacy_context,a.compile_audit_only,a.reisen_default_demo_only)
        result["original_bytes"]=len(data)
        outputs[path.relative_to(root)]=(converted,result)
    if not outputs:p.error("no C++ source files found")
    unresolved=any(r["status"]!="mapped" for _,r in outputs.values())
    legacy_forbidden=any(r["legacy_file_output_forbidden"] for _,r in outputs.values())
    summary={"schema":1,"adapt_observations":a.adapt_observations,
             "private_maid_debug":a.private_maid_debug,"private_motion_context_verified":bool(motion_context),"private_reisen_context_verified":bool(reisen_context),
             **({"reisen_default_demo_only":True} if a.reisen_default_demo_only else {}),"original_lawn_hud_context_verified":bool(hud_context),
             "exclude_unused_replay_debug":a.exclude_unused_replay_debug,"unused_replay_debug_context_verified":bool(context),
             "source_unchanged":True,"status":"requires-review" if unresolved else "mapped",
             "does_not_assert_runtime_compatibility":True,"compiler_checked":False,"api_classification_exhaustive":False,"compile_audit_only":a.compile_audit_only,
             "legacy_save_group_verified":bool(legacy_context),"legacy_file_output_forbidden":legacy_forbidden,
             "legacy_file_migration_status":"blocked" if legacy_forbidden else "no-detected-legacy-file-effects",
             "files":[dict(path=str(path),**r) for path,(_,r) in outputs.items()]}
    if a.out:
        out=a.out.resolve()
        if out.exists() or out==root or root in out.parents:p.error("output must be a new directory outside the source tree")
        if legacy_forbidden or (unresolved and not a.write_partial):
            summary["output_written"]=False
        else:
            out.mkdir(parents=False)
            for rel,(converted,_) in outputs.items():
                dest=out/rel;dest.parent.mkdir(parents=True,exist_ok=True)
                with dest.open("xb") as f:f.write(converted.encode("utf-8"))
            summary["output_written"]=True
    report=json.dumps(summary,ensure_ascii=False,indent=2)+"\n"
    if a.report:
        with a.report.open("x",encoding="utf-8") as f:f.write(report)
    else:print(report,end="")
    return 2 if unresolved else 0

if __name__=="__main__":
    sys.exit(main())
