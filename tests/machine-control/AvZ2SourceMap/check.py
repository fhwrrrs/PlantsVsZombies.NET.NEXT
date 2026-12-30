"""Independent authored fixture migration and compile/run checks, no external source execution."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
HERE=Path(__file__).resolve().parent
SDK=HERE.parents[2]/"tools/avz-next/v2rt"
spec=importlib.util.spec_from_file_location("source_map",SDK/"source_map.py")
m=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=m
spec.loader.exec_module(m)

ROUND="AGetMainObject()->MPtr(0x160)->MRef<int>(0x6C)"
EXIT="AGetPvzBase()->GameUi()==AAsm::ZOMBIES_WON"
PACE="10.0 / AGetPvzBase()->TickMs()"
class SourceMap(unittest.TestCase):
    def test_opaque_directives_after_bom_whitespace_and_comments(self):
        for header in ("\ufeff#define", "/* note */ #define", "/* first\n second */ #define",
                       "\v#define", "/* note */ %:define"):
            source = header + " X " + ROUND + "\r\nint f(){return " + ROUND + ";}\r\n"
            out, report = m.convert(source)
            self.assertIn(header + " X " + ROUND + "\r\n", out)
            self.assertIn("return AGetMainObject()->SurvivalRound();", out)
            self.assertNotEqual(report["status"], "mapped")
    def test_quotient_requires_expression_boundary(self):
        for prefix in ("2 / ", "factor * ", "sizeof ", "-"):
            source = "double f(){return " + prefix + PACE + ";}"
            out, report = m.convert(source, True)
            self.assertEqual(out, source)
            self.assertEqual(report["status"], "blocked")
        src = "double f(){return 2 / (" + PACE + ");}"
        self.assertEqual(m.convert(src, True)[0], "double f(){return 2 / (AvZNext::RequestedHostPace());}")
    def test_unproven_qualified_api_keeps_spelling(self):
        for prefix in ("bot.", "bot->", "Other::", "::"):
            src = "void f(){" + prefix + "ARemovePlant(2,3);}"
            out, report = m.convert(src, True)
            self.assertEqual(out, src)
            self.assertNotEqual(report["status"], "mapped")

    def test_documented_lifecycle_and_wavelength_boundaries(self):
        for api in ("AOnBeforeExit","AOnAfterInject","ASetWavelength"):
            source=api+"(0);"
            out,report=m.convert(source,True)
            self.assertEqual(out,source)
            self.assertEqual(report["status"],"blocked" if api=="AOnBeforeExit" else "requires-review")
            self.assertEqual(report["findings"][0]["code"],api)
    def test_round(self):
        text=f"int stage(){{return {ROUND};}}"
        converted,report=m.convert(text)
        self.assertEqual(converted,"int stage(){return AGetMainObject()->SurvivalRound();}")
        self.assertEqual(report["status"],"mapped")
        self.assertEqual(len(report["edits"]),1)
        e=report["edits"][0]
        self.assertEqual(m.DIGEST(text[e["start"]:e["end"]]),e["original_sha256"])
        self.assertEqual(m.convert(converted)[0],converted)
    def test_literals_and_comments(self):
        text=f'// {ROUND}\n/* {ROUND} */\nconst char* c="{ROUND}";\nauto raw=R"tag({ROUND}\n#if __AVZ_VERSION__ < 230501\n)tag";\n'
        self.assertEqual(m.convert(text,True)[0],text)
        self.assertEqual(m.convert(text,True)[1]["edits"],[])
    def test_semantic_opt_in(self):
        text="AOnExitFight({ if("+EXIT+") {} });\n"
        self.assertEqual(m.convert(text)[0],text)
        x,r=m.convert(text,True)
        self.assertIn('RequireObservedFightExitReason() == "lost"',x)
        self.assertEqual(r["status"],"requires-review")
        self.assertEqual(len(r["edits"]),1)
    def test_exit_outside_supported_hook(self):
        x,r=m.convert("auto a = "+EXIT+";",True)
        self.assertIn(EXIT,x)
        self.assertTrue(any(q["code"]=="AGetPvzBase" for q in r["findings"]))
    def test_opaque_macros_and_comments(self):
        x="#define GET_ROUND "+ROUND+"\n"
        self.assertEqual(m.convert(x,True)[0],x)
        x=ROUND.replace("->MPtr","-> /* keep */ MPtr")
        self.assertEqual(m.convert(x,True)[0],x)
    def test_raw_unknown_offsets(self):
        x=ROUND.replace("0x6C","0x80")
        y,r=m.convert(x,True)
        self.assertEqual(x,y)
        self.assertEqual(r["status"],"blocked")
    def test_card_return_cannot_be_manufactured(self):
        x="void f(){auto p=ACard(1,2,3);if(p!=nullptr){p->Hp();} ACard(1,2,3);}"
        y,r=m.convert(x,True)
        self.assertEqual(x,y)
        self.assertEqual(sum(e["code"]=="synchronous-card-result" for e in r["findings"]),1)
    def test_confirmed_card_bool_only(self):
        x="void f(){if(ACard(1,2,3)!=nullptr){} if(ACard(1,2,3)){} if(ACard(1,2,3)==nullptr){} ACard(1,2,3);}"
        self.assertEqual(m.convert(x)[0],x)
        y,r=m.convert(x,True)
        self.assertEqual(y,"void f(){if(AvZNext::ConfirmedCard(1,2,3)){} if(AvZNext::ConfirmedCard(1,2,3)){} if(!AvZNext::ConfirmedCard(1,2,3)){} ACard(1,2,3);}")
        self.assertEqual(len(r["edits"]),3)
        self.assertEqual(r["status"],"requires-review")
    def test_confirmed_card_local_predicate(self):
        x="void f(){auto s=ACard(1,2,3); if(s!=nullptr){}}"
        y,r=m.convert(x,True)
        self.assertEqual(y,"void f(){auto s=AvZNext::ConfirmedCard(1,2,3); if(s){}}")
        self.assertEqual(len(r["edits"]),1)
    def test_confirmed_card_multicard_unmapped(self):
        x="void f(){if(ACard({1,2},2,3)){} }"
        self.assertEqual(m.convert(x,True)[0],x)

    def test_unused_range_annotation_preserves_iteration(self):
        x="void f(){for(auto&& z : aAliveZombieFilter){g();break;}}"
        y,r=m.convert(x)
        self.assertEqual(y,x.replace("auto","[[maybe_unused]] auto"))
        self.assertEqual(r["edits"][0]["rule"],"range-binding-unused")
        used=x.replace("g()","g(z)")
        self.assertEqual(m.convert(used)[0],used)
    def test_unused_debug_exclusion_is_not_general_dead_code_removal(self):
        text="void Replay(){aReplay.StartRecord();} void AScript() { Replay(); }"
        self.assertFalse(m.verify_unused_replay_context({"script.cpp":text}))
        out,report=m.convert(text,True,unused_replay_context=frozenset([m.DIGEST(text)]))
        self.assertEqual(out,text)
        self.assertTrue(any(e["code"]=="aReplay" for e in report["findings"]))
        uncalled="void Replay(){aReplay.StartRecord();}"
        self.assertFalse(m.verify_unused_replay_context({"script.cpp":uncalled}))
        self.assertEqual(m.convert(uncalled,True,unused_replay_context=frozenset([m.DIGEST(uncalled)]))[0],uncalled)
    def test_existing_fallthrough_annotation(self):
        x="switch(v){case AHY_32: isNeedFire=true; case ABY_23: f();break;}"
        y,r=m.convert(x)
        self.assertEqual(y,"switch(v){case AHY_32: isNeedFire=true; [[fallthrough]]; case ABY_23: f();break;}")
        self.assertEqual(r["edits"][0]["rule"],"explicit-existing-fallthrough")
    def test_priority_shovel_explicit_adaptation(self):
        x="void f(){ARemovePlant(2,6); ARemovePlant(2,6,APUMPKIN);}"
        self.assertEqual(m.convert(x)[0],x)
        y,r=m.convert(x,True)
        self.assertEqual(y,"void f(){AvZNext::PriorityShovel(2, 6); ARemovePlant(2,6,APUMPKIN);}")
        self.assertEqual(r["edits"][0]["rule"],"priority-normal-shovel")
        self.assertTrue(any(e["code"]=="ARemovePlant" for e in r["findings"]))
    def test_maid_requires_separate_explicit_gameplay_mutation(self):
        x="void f(){AMaidCheats::Dancing();AMaidCheats::Stop();AMaidCheats::Phase();}"
        _,r=m.convert(x,True,private_compat=True)
        self.assertEqual({e["code"] for e in r["findings"]},{"AMaidCheats"})
        _,r=m.convert(x,True,private_compat=True,private_maid=True)
        self.assertEqual([e["code"] for e in r["findings"]],["private-AMaidCheats","private-AMaidCheats","AMaidCheats"])
    def test_private_requires_separate_scope(self):
        text="void f(){auto a=AGetMainObject()->RefreshCountdown();auto z=AGetMainObject()->ZombieList();}"
        _,normal=m.convert(text,True)
        self.assertEqual({x["level"] for x in normal["findings"]},{"blocked"})
        converted,authorized=m.convert(text,True,private_compat=True)
        self.assertEqual(text,converted)
        self.assertEqual({x["code"] for x in authorized["findings"]},{"private-RefreshCountdown","private-ZombieList"})
        self.assertEqual({x["level"] for x in authorized["findings"]},{"review-required"})
    def test_cheat_and_replay_fail_explicitly(self):
        x="void f(){AMaidCheats::Dance();aReplay.StartPlay(); ABackToMain(false);}"
        y,r=m.convert(x,True)
        self.assertEqual(x,y)
        self.assertEqual({e["code"] for e in r["findings"]},{"AMaidCheats","aReplay","unsaved-return"})
    def test_version_is_not_forged(self):
        x="#if __AVZ_VERSION__ < 230501\n#error wrong sdk\n#endif\n"
        y,r=m.convert(x,True)
        self.assertIn("!defined(PVZ_NEXT_SOURCE_MAP_V1)",y)
        self.assertNotIn("__AVZ_VERSION__",y)
        self.assertEqual(r["status"],"requires-review")
        self.assertEqual(m.convert(x.replace("230501","240001"),True)[0],x.replace("230501","240001"))
    def test_spliced_source_rejected(self):
        with self.assertRaises(ValueError):m.convert("// comment\\\n"+ROUND)
    def test_signed_loop_preserves_index_type(self):
        x="for(int k=0;k<rows.size();++k){auto& value=rows[k];}"
        y,r=m.convert(x)
        self.assertEqual(y,"for(int k=0;AvZNext::LegacyIndexLessThanSize(k, rows.size());++k){auto& value=rows[k];}")
        self.assertEqual(r["status"],"mapped")
        self.assertEqual(len(r["edits"]),1)
    def test_unknown_cannon_function_unchanged(self):
        src="int GetCobRecoverTime(APlant* p){return p->State();}"
        self.assertEqual(m.convert(src,True)[0],src)
    def test_legacy_cannon_route_not_mapped_to_avz2(self):
        for name,args in (("resetPaoList","{{1,3}}"),("autoGetPaoList",""),
                          ("pao","2,8.75"),("recoverPao","5,8.8"),
                          ("roofPao","2,9"),("fixLatestPao","")):
            src=f"void AScript(){{pao_operator.{name}({args});}}"
            out,report=m.convert(src)
            self.assertEqual(out,src)
            self.assertEqual(report["status"],"blocked")
            self.assertEqual(report["findings"][0]["code"],"legacy-cannon-runtime")
        with tempfile.TemporaryDirectory() as t:
            src=Path(t)/"input.cpp";dst=Path(t)/"out";src.write_text("pao_operator.pao(2,8.75);")
            run=subprocess.run([sys.executable,str(SDK/"source_map.py"),str(src),"--out",str(dst)],capture_output=True)
            self.assertEqual(run.returncode,2)
            self.assertFalse(dst.exists())

    def test_direct_cannon_api_carries_native_contract(self):
        for src in ("aCobManager.Fire(2,8.75);","aCobManager.RecoverFire(5,8.8);",
                    "ACobManager::RawRoofFire(1,3,2,9);","AGetCobRecoverTime(p);"):
            out,report=m.convert(src)
            self.assertEqual(out,src)
            self.assertEqual(report["status"],"requires-review")
            self.assertIn(report["findings"][0]["code"],{"native-cannon-contract","native-cannon-recovery-profile"})
        src='#include <dsl/shorthand.h>\nvoid AScript(){P(25,8.8f);PP(8.8f);}'
        out,report=m.convert(src)
        self.assertEqual(out,src)
        self.assertEqual([f["code"] for f in report["findings"]],["native-dsl-cannon-timing"]*2)
        self.assertEqual(m.convert('P(25,8.8f);')[1]["status"],"mapped")
        src="AAsm::RoofFire(1,2,3);"
        self.assertEqual(m.convert(src)[1]["status"],"blocked")
        self.assertEqual(m.convert('// pao_operator.pao(2,9);\nconst char* s="aCobManager.Fire(2,9)";')[1]["status"],"mapped")

    def test_cannon_contract_second_pass_context(self):
        # Known types/names only; unrelated methods with identical spelling
        # are left untouched, even in nested or qualified expressions.
        cases=[
            ("ACobManager mgr; mgr.RoofFire(2,9);","native-cannon-contract","requires-review"),
            ("struct Unit{ ACobManager manager; void go(){manager.RoofFire(2,9);} };","native-cannon-contract","requires-review"),
            ("AvZ::PaoOperator legacy; legacy.roofPao(2,9);","legacy-cannon-runtime","blocked"),
            ("::AvZ::PaoOperator legacy;","legacy-cannon-runtime","blocked"),
            ("using namespace AvZ; PaoOperator legacy;","legacy-cannon-runtime","blocked"),
            ("AvZNext::ScheduleRawFire(ATime(2,20),1,3,2,9);","native-cannon-schedule","requires-review"),
            ("if (aCobManager /* */ . Fire(2,9)>=0){}","native-cannon-contract","requires-review"),
            ("#define FIRE() aCobManager.Fire(2,9)\n","native-cannon-contract","requires-review"),
            ("\ufeff/* prefix */ #include /* opaque */ <dsl/shorthand.h>\nP(25,9);","native-dsl-cannon-timing","requires-review"),
            ("/* prefix */ %:include \"dsl/shorthand.h\"\nP(25,9);","native-dsl-cannon-timing","requires-review"),
        ]
        for text,code,status in cases:
            with self.subTest(text=text):
                out,report=m.convert(text,True)
                self.assertEqual(text,out)
                self.assertEqual(report["status"],status)
                self.assertIn(code,{x["code"] for x in report["findings"]})
                if code=="native-cannon-schedule":
                    self.assertIn("not fixed plant identity",report["findings"][0]["message"])
                self.assertEqual(m.convert(text,True),(out,report))
        for text in (
            "struct Other { void RoofFire(int,int); }; Other obj; obj.RoofFire(2,9);",
            "widget.pao_operator.pao(2,9);","widget.aCobManager.Fire(2,9);",
            "Other::PaoOperator unrelated;","Other::ACobManager unrelated;",
            "class PaoOperator {}; PaoOperator custom;",
            "widget.AGetCobRecoverTime(1);",
            '#include "other.h"\nP(2,9);',
            'const char* s=R"(#include <dsl/shorthand.h>)"; P(2,9);',
        ):
            out,report=m.convert(text)
            self.assertEqual((out,report["status"]),(text,"mapped"),text)

    def test_cli_partial_and_original_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            src=root/"script.cpp";src.write_text(ROUND+"; aReplay.StartPlay();")
            before=src.read_bytes()
            # A source directory must not contain a new output directory.
            nested=root/"out"
            self.assertNotEqual(subprocess.run([sys.executable,str(SDK/"source_map.py"),str(src),"--out",str(nested)],capture_output=True).returncode,0)
            d=root/"input";d.mkdir();s=d/"in.cpp";s.write_bytes(before)
            dest=root/"converted"
            c=[sys.executable,str(SDK/"source_map.py"),str(d),"--out",str(dest),"--adapt-observations"]
            self.assertEqual(subprocess.run(c,capture_output=True).returncode,2)
            self.assertFalse(dest.exists())
            self.assertEqual(subprocess.run(c+["--write-partial"],capture_output=True).returncode,2)
            self.assertEqual(s.read_bytes(),before)
            self.assertIn("SurvivalRound()", (dest/"in.cpp").read_text())
            self.assertNotEqual(subprocess.run(c+["--write-partial"],capture_output=True).returncode,0)

    def test_private_motion_requires_pinned_complete_group(self):
        text="void f(){p.MRef<int>(0xb4);zombies.MRef<int>(0xcc);}"
        self.assertFalse(m.verify_private_motion_context({"h2o__pe_3c8p.cpp":text}))
        out,report=m.convert(text,True,True,private_motion_context=frozenset([m.DIGEST(text)]))
        self.assertEqual(out,text)
        self.assertEqual(report["status"],"blocked")
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/"h2o__pe_3c8p.cpp").write_text(text)
            cmd=[sys.executable,str(SDK/"source_map.py"),str(root),"--adapt-observations","--private-compat-observations","--private-motion-estimate"]
            r=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(r.returncode,2)
            self.assertIn("digest mismatch",r.stderr)

    def test_private_reisen_requires_pinned_complete_group(self):
        text='#include "mod/mod.h"\nvoid f(){EnableModsScoped(SaveDataReadOnly,RemoveFog,DisableItemDrop);}'
        self.assertFalse(m.verify_private_reisen_context({"reisen__fe_24.cpp":text}))
        out,report=m.convert(text,True,True,private_reisen_context=frozenset([m.DIGEST(text)]))
        self.assertEqual(out,text)
        self.assertEqual(report["status"],"blocked")
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/"reisen__fe_24.cpp").write_text(text)
            cmd=[sys.executable,str(SDK/"source_map.py"),str(root),"--adapt-observations","--private-compat-observations","--private-reisen-scenario"]
            r=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(r.returncode,2)
            self.assertIn("digest mismatch",r.stderr)

    def test_mapped_cpp_native_wire(self):
        # This authored program verifies new mappings with actual SDK parsing.
        # It is not an original third-party script or real game execution.
        fixture=f'''#include <avz.h>
#include <cassert>
#include <iostream>
static bool exited=false;
static_assert(AvZNext::LegacyIndexLessThanSize(1,std::size_t(3)));
static_assert(!AvZNext::LegacyIndexLessThanSize(-1,std::size_t(3)));
static_assert(AvZNext::LegacyIndexLessThanSize(-1,3));
static_assert(!AvZNext::LegacyIndexLessThanSize(3,3));
AOnExitFight({{
    assert({EXIT});
    exited=true;
    std::cerr<<"EXIT-MAPPED\\n";
}});
void AScript(){{
    bool denied=false;
    try{{(void)AvZNext::RequireObservedFightExitReason();}}catch(const std::logic_error&){{denied=true;}}
    assert(denied);
    ASetGameSpeed(2.0f);
    assert({PACE}==2.0);
    AConnect([]{{return true;}},[]{{
        assert({ROUND}==99);
        assert({PACE}==2.0);
        std::cerr<<"ROUND-PACE-MAPPED\\n";
    }});
}}
'''
        converted,r=m.convert(fixture,True)
        self.assertEqual(len(r["edits"]),4)
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);cpp=p/"source.cpp";cpp.write_text(converted);exe=p/"source"
            import shutil
            if os.name == "nt" and not shutil.which("g++") and shutil.which("cl"):
                exe = p / "source.exe"
                cmd = ["cl", "/nologo", "/std:c++23preview", "/permissive-", "/Zc:__cplusplus",
                       "/Zc:preprocessor", "/EHsc", "/utf-8", "/I"+str(SDK/"include"),
                       str(SDK/"entry.cpp"), str(cpp), "/Fe:"+str(exe)]
            else:
                cmd = ["g++","-std=c++23","-pedantic-errors","-Wall","-Wextra","-Werror",
                       "-I"+str(SDK/"include"),str(SDK/"entry.cpp"),str(cpp),"-o",str(exe)]
            subprocess.run(cmd, check=True, cwd=p)
            env=os.environ.copy();env.update(PVZ_AVZ2_FIGHT_HOOKS="1",PVZ_AVZ2_SURVIVAL_ROUND="1",PVZ_AVZ2_SCRIPT_PACE="1")
            wire="FRAME 1 100 0 -1 -1 100 5 0 0 0 0 0 0\nSURVROUND 99\nEND\nEXIT lost 0\nEND\n"
            result=subprocess.run([str(exe)],input=wire,text=True,capture_output=True,env=env,timeout=10)
            self.assertEqual(result.returncode,0,result.stderr+"\n"+result.stdout)
            self.assertIn("ROUND-PACE-MAPPED",result.stderr)
            self.assertIn("EXIT-MAPPED",result.stderr)

if __name__=="__main__":unittest.main()
