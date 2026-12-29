"""Read-only original-style FE chooser preflight; never execute external scripts or Play."""
from pathlib import Path
import hashlib,json,os,sys,tempfile,time
from check import Trace,wait,hashfile
from formation_codec import decode,from_fe_board
HERE=Path(__file__).resolve().parent
KNOWN=(0,2,3,4,5,6,7,8,11,12,14,15,16,17,18,20,21,22,23,32)
OMITTED=(1,10,13,19)
def run(game,driver,dotnet,output):
    game,driver=map(lambda p:Path(p).resolve(strict=True),(game,driver));output=Path(output).resolve()
    output.mkdir(exist_ok=False)
    for k in list(os.environ):
        if k.startswith(("PVZ_AVZ","PVZ_FE_","PVZ_DSL","PVZ_REPLAY")):os.environ.pop(k)
    os.environ.update(SDL_VIDEODRIVER="offscreen",SDL_AUDIODRIVER="dummy",ALSOFT_DRIVERS="null",
        LIBGL_ALWAYS_SOFTWARE="1",DOTNET_PROCESSOR_COUNT="2",LP_NUM_THREADS="2",PVZ_FE_ORIGINAL_PREFLIGHT_QA="1")
    with tempfile.TemporaryDirectory(prefix="pvz-fogcobless2000-original-preflight-") as tmp,(output/"trace.log").open("x") as log:
        root=Path(tmp)/"isolated"
        assert not root.exists()
        c=Trace([dotnet,"exec","--runtimeconfig",str(game/"Lawn.runtimeconfig.json"),"--depsfile",str(game/"Lawn.deps.json"),
            str(driver),"run-original-preflight","slow",str(root)],cwd=game,version=2,log=log)
        calls=[];armed=False
        def query(*args):
            # Only read-only calls and the explicitly authorized visual mask2
            # lease are allowed. No deckpick/deckstart or ordinary game input.
            assert args[0] in ("capabilities","deckstate","deckroster","roundstate","avz-debug-mods-info","avz-debug-roster-current","avz-debug-startup-sun","sync","avz-debug-mods")
            if args[0]=="sync":assert args[1] in ("arm","end","status")
            if args[0]=="avz-debug-mods":assert len(args)==4 and args[3]==2
            r=c.ask(*args);calls.append({"args":args,"response":r});c.write("PREFLIGHT_QUERY",{"args":args,"response":r});return r
        try:
            pre=wait(lambda:c.qa["PREFLIGHT_READY"][-1] if c.qa["PREFLIGHT_READY"] else None,timeout=120)
            plan=c.qa["PREFLIGHT_PLAN"][-1]
            assert plan["beforePreview"] is True and plan["previewCountBefore"]==0 and plan["previewCountAfter"]>0
            assert pre["kind"]=="slow" and pre["stage"]==99 and pre["seed"]==3 and pre["flags"]==198
            assert pre["wave"]==pre["spawned"]==pre["selected"]==0 and pre["sun"]==5000 and pre["slots"]==10
            assert pre["nativePreview"] and pre["noExplicitRngSeed"] and pre["privateScenarioAuthorized"] and pre["readOnlyBeforePlay"]
            assert len(pre["plants"])==64 and len(pre["ladders"])==4 and pre["cobs"]==0
            assert pre["plants"]==plan["plants"] and pre["ladders"]==plan["ladders"]
            pinned=decode((HERE/"fe-toolkit.txt").read_text().strip())
            assert from_fe_board(pre).encode()==pinned.encode()
            a=pre["allowed"];assert len(a)==33 and set(a)<=set("01") and a[0]==a[23]==a[32]=="1"
            rows=pre["rows"];assert len(rows)==20 and all(len(r)==50 for r in rows)
            for row in rows:
                ended=False
                for z in row:
                    assert type(z) is int and -1<=z<=32 and (not ended or z==-1)
                    ended|=z==-1
            digest=hashlib.sha256(bytes(i+1 for row in rows for i in row)).hexdigest();assert digest==pre["sha256"]
            nativePreview=pre["preview"];assert len(nativePreview)==plan["previewCountAfter"] and nativePreview and all(z["visible"] is True for z in nativePreview)
            state=["?"]*33
            for k in KNOWN:state[k]="0"
            types={z["type"] for z in nativePreview}
            # Genuine street representatives; flags/Yeti/bobsled omitted,
            # synthetic ducky is not authoritative spawn evidence.
            assert set(types)-set(OMITTED)<={i for i,v in enumerate(a) if v=="1"}
            for k in types-set(OMITTED):state[k]="1"
            expected="".join(state)
            assert all(expected[i]==a[i] for i in KNOWN), (expected,a)
            cap=query("capabilities");assert {"deck.roster-preview","deck.roster-select"}<=set(cap["capabilities"])
            initial=query("roundstate");assert initial["ok"] and initial["phase"]=="chooser" and initial["active"] is False and initial["round"]==99 and initial["wave"]==0
            deck=query("deckstate");assert deck["ready"] and deck["slots"]==10 and deck["selected"]==[]
            roster=query("deckroster");assert roster["ok"] and roster["source"]=="native-street-preview" and roster["types"]==expected
            native=query("avz-debug-roster-current");assert native["ok"] and native["configured"] is False and native["poisoned"] is False
            assert native["round"]==99 and native["allowed"]==a and native["rows"]==rows and native["sha256"]==digest
            startup=query("avz-debug-startup-sun",initial["boardSession"],initial["epoch"],initial["tick"])
            assert startup["ok"] and startup["profile"]=="private-avz-startup-sun-v1" and startup["sun"]==5000 and startup["round"]==99
            info=query("avz-debug-mods-info");assert info["ok"] and "remove-fog-visual" in info["mods"] and info["isolatedOnly"] is True
            sync=query("sync","arm");assert sync["ok"] and sync["result"]=="armed";armed=True
            now=query("roundstate");assert (now["boardSession"],now["round"],now["wave"],now["phase"])==(initial["boardSession"],99,0,"chooser")
            mask=query("avz-debug-mods",now["epoch"],now["tick"],2);assert mask["ok"] and mask["mask"]==2
            # Verify same board and untouched deck after real native mask2 lease.
            # No action to choose cards, no script worker, no Play.
            again=query("deckroster");assert again["ok"] and again["types"]==expected
            finalDeck=query("deckstate");assert finalDeck["ready"] and finalDeck["selected"]==[] and finalDeck["slots"]==10
            finalRound=query("roundstate");assert (finalRound["boardSession"],finalRound["round"],finalRound["wave"],finalRound["phase"],finalRound["active"])==(initial["boardSession"],99,0,"chooser",False)
            finalSun=query("avz-debug-startup-sun",finalRound["boardSession"],finalRound["epoch"],finalRound["tick"])
            assert finalSun["ok"] and finalSun["sun"]==5000
            finalNative=query("avz-debug-roster-current");assert finalNative["rows"]==rows and finalNative["sha256"]==digest and not finalNative["configured"]
            end=query("sync","end");assert end["ok"] and end["result"]=="ended";armed=False
            result=dict(nativePreflight=pre,plan=plan,initialRound=initial,finalRound=finalRound,ordinaryDeck=deck,finalDeck=finalDeck,
                nativePreview=roster,actualRoster=native,actualStartupSun=startup,privateMask=mask,finalStartupSun=finalSun,
                allCalls=calls,gameSha=hashfile(game/"Lawn.dll"),driverSha=hashfile(driver),selectedCards=0,playCalls=0,combatFrames=0,privateMaskEnded=True,
                exactFormation=True,naturalNativeRoster=True,thirdPartyExecuted=False,seedScope="board seed3 fixes native slow allowed roster; actual wave RNG/trajectory not compared with the older manual run-full")
            (output/"result.json").write_text(json.dumps(result,ensure_ascii=False,indent=2))
            print("ORIGINAL PREFLIGHT PASS stage",pre["stage"],"seed",pre["seed"],"sun",pre["sun"],"roster",roster["types"],"waveSHA",digest,"selected=0 Play=0",flush=True)
        finally:
            if armed:
                try:query("sync","end")
                except Exception:pass
            if c.process.poll() is None:c.process.terminate();c.process.wait(15)
            c.finished.wait(3)
            try:c.close()
            except BrokenPipeError:pass
if __name__=="__main__":run(*sys.argv[1:])
