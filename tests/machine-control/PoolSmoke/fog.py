"""True night/fog board regression, deliberately not an FE third-party strategy.
Only the disposable player unlocks are prepared by the driver. The board itself
is the native, ordinary survival endless setup: no extra sun, plants, or enemies.
"""
import json
from pathlib import Path
import sys
import tempfile
import time
from check import Client, wait

NIGHT_DECK=[8,9,14,16,27,10,25,30,3]

class FogClient(Client):
    def __init__(self,*args,**kwargs):
        self.qa=[]
        super().__init__(*args,**kwargs)
    def _read(self):
        try:
            for line in self.process.stdout:
                if line.startswith(self._prefix):
                    self._answers.put(json.loads(line[8:]))
                elif line.startswith(b"FOGQA "):
                    q=line.decode().strip().split()
                    self.qa.append(q)
                    print(" ".join(q),flush=True)
        finally:
            self._answers.put(None)

def main(game_dir,driver,dotnet):
    d=Path(game_dir).resolve()
    with tempfile.TemporaryDirectory(prefix="controller-fog-qa-") as tmp:
        c=FogClient([dotnet,"exec","--runtimeconfig",str(d/"Lawn.runtimeconfig.json"),"--depsfile",str(d/"Lawn.deps.json"),
            str(Path(driver).resolve()),str(Path(tmp)/"saves"),"--isolated-fog-fixture"],cwd=d,version=2)
        try:
            ready=lambda:wait(lambda:c.ask("deckstate"),lambda s:s.get("ok") and s.get("ready"))
            first=ready()
            assert first["slots"]==len(NIGHT_DECK) and not first["selected"],first
            for i,seed in enumerate(NIGHT_DECK):
                r=c.ask("deckpick",seed)
                assert r.get("ok") and r["slot"]==i+1,(seed,r)
                s=ready()
                assert [p["seed"] for p in s["selected"]]==NIGHT_DECK[:i+1],s
            start=c.ask("deckstart")
            assert start.get("result")=="deck-started",start
            s=wait(lambda:c.ask("snapshot"),lambda s:s.get("active") and s["state"].get("mode")=="SurvivalEndlessStage4")
            assert s["state"]["rows"]==6 and s["state"]["enemiesHidden"] and not s["state"]["zombies"],s
            assert not s["state"]["plants"],s
            assert s["state"]["seeds"][0]["type"]=="Puffshroom" and s["state"]["seeds"][0]["ready"],s
            initial_sun=s["state"]["sun"]
            r=c.ask("waveop",s["epoch"],1,-599,"card",8,1,1)
            ice=c.ask("waveop",s["epoch"],1,-500,"ice",1,2)
            assert r.get("ok") and ice.get("ok"),(r,ice)
            with_dual=[]
            until=time.monotonic()+100
            while time.monotonic()<until:
                b=c.ask("snapshot")
                assert b["state"]["enemiesHidden"] and b["state"]["zombies"]==[],b
                if b["wave"]>=1 and any(x[1]=="spawn" for x in c.qa):
                    break
                time.sleep(.10)
            else:
                raise RuntimeError("did not witness natural first wave")
            a,z=(c.ask("ack",q["id"]) for q in (r,ice))
            assert a["result"]=="planted" and z["result"]=="ice-storage-unavailable",(a,z)
            events=c.ask("events",s["eventSequence"])
            wave_tick=next(e["tick"] for e in events["events"] if e["kind"]=="wave" and e["wave"]==1)
            assert a["observedTick"]==wave_tick-599 and z["observedTick"]==wave_tick-500,(a,z,wave_tick)
            planted=next(p for p in b["state"]["plants"] if (p["type"],p["row"],p["col"])==("Puffshroom",1,1))
            assert planted["asleep"] is False,planted
            assert b["state"]["sun"]==initial_sun and not any((p["row"],p["col"])==(1,2) for p in b["state"]["plants"]),b
            baseline=next(q for q in c.qa if q[1]=="initial")
            actual=next(q for q in c.qa if q[1]=="spawn")
            assert int(baseline[3])==initial_sun and int(baseline[4])==0,baseline
            assert int(actual[3])>0,actual
            print("PASS native night fog: tick",wave_tick,"puff",a,"ice storage refused",z,
                  "native zombies present",int(actual[3]),"public enemies",b["state"]["zombies"],
                  "night puff awake",not planted["asleep"],"sun unchanged",initial_sun,flush=True)
        finally:
            c.close();c.process.terminate();c.process.wait(15)
if __name__=="__main__":
    main(*sys.argv[1:])
