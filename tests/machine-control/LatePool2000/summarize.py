"""Produce anonymized run evidence from this test's own stdout, omitting saves, private paths and binary payloads."""
import ast, hashlib, json, re, sys
from pathlib import Path
def capture(prefix):
    output={}
    for kind in ("slow","variable","fast","top"):
        create,play=[Path(f"{prefix}-{p}-{kind}.log") for p in ("create","play")]
        g=create.read_text();s=play.read_text()
        def line(st,begin):
            matches=[l for l in st.splitlines() if l.startswith(begin)]
            assert len(matches)==1,(kind,begin,len(matches))
            return matches[0]
        def fields(st):return dict(re.findall(r'([A-Za-z]+)=([^ ]+)',st))
        init=fields(line(g,"LATEQA CREATED ")); loaded=fields(line(s,"LATEQA RELOADED "))
        wave=fields(line(s,"LATEQA WAVE 20 "));term=fields(line(s,"LATEQA TERMINAL "))
        assert init["seed"]==loaded["seed"] and init["roster"]==loaded["roster"]
        assert init["ready"]=="12" and init["stage"]=="99" and init["current"]=="19"
        assert init["flags"]==loaded["flags"]=="199" and loaded["slots"]=="10"
        receipts=[]
        for l in s.splitlines():
            if not l.startswith("ACK "):continue
            label,d=l[4:].split(" {",1);d=ast.literal_eval("{"+d)
            if label=="list":
                assert d["result"]=="configured";continue
            offset,verb,row,col=ast.literal_eval(label)
            assert d["observedTick"]==int(wave["tick"])+offset
            receipts.append(dict(offset=offset,op=verb,target=[row,col],result=d["result"],tick=d["observedTick"]))
        assert len(receipts)==7 and "unresolved []" in line(s,"END-RECEIPTS ")
        assert int(term["flights"])==sum(r["result"]=="fired" for r in receipts)
        assert int(term["disposed"])==int(term["flights"])
        def as_list(st):return {k:int(v) for k,v in (part.split(":") for part in st.split(","))}
        roster={int(k):v for k,v in (part.split(":") for part in init["roster"].split(","))}
        output[kind]=dict(selectedBoardSeed=int(init["seed"]),allowedRoster=roster,initialSun=int(init["sun"]),
            spawnTick=int(wave["tick"]),firstObservedEnemies=as_list(wave["actual"]),firstObservedAlive=int(wave["alive"]),
            receipts=receipts,flights=int(term["flights"]),disposed=int(term["disposed"]),nativeOutcome=term["outcome"],
            remainingCannons=int(term["cobs"]),endTick=int(term["tick"]),endFlags=int(term["flags"]),peakAlive=int(term["peak"]),
            elapsedWallSeconds=float(term["elapsed"]),nativeSaveSHA256=line(g,"SOURCE ").split()[-1],
            copyGameStdoutSHA256=hashlib.sha256(play.read_bytes()).hexdigest())
    return output
if __name__=="__main__":print(json.dumps(capture(sys.argv[1]),indent=2,ensure_ascii=False))
