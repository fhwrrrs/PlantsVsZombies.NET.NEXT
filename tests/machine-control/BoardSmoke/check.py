"""dotnet exec test driver with the real game's runtime config and dependencies."""
import os, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools/machine-control"))
from client import Client

def check(game_dir, driver, dotnet):
    d = Path(game_dir).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        c = Client([dotnet, "exec", "--runtimeconfig", str(d/"Lawn.runtimeconfig.json"),
                    "--depsfile", str(d/"Lawn.deps.json"), str(Path(driver).resolve()), str(Path(tmp)/"saves")],
                   cwd=d)
        try:
            end = time.monotonic()+150
            while time.monotonic() < end:
                s = c.ask("state", timeout=30)
                if s["active"] and s["state"]["seeds"] and s["state"]["seeds"][0]["ready"]: break
                time.sleep(.25)
            else: raise RuntimeError("board never active: " + str(s))
            start = s["state"]["sun"]
            print("BEFORE",s,flush=True)
            tick = s["tick"]+40
            orders = [c.at(s,tick,"seed",1), c.at(s,tick,"cell",3,2)]
            assert all(o["ok"] for o in orders), orders
            for _ in range(100):
                time.sleep(.05)
                s = c.ask("state")
                if s["tick"] > tick+2: break
            results = [c.ask("result",o["id"]) for o in orders]
            print("AFTER", s, results,flush=True)
            assert all(r.get("result")=="dispatched" and r["observedTick"]==tick for r in results)
            assert any(p["type"]=="Peashooter" and (p["row"],p["col"])==(3,2) for p in s["state"]["plants"])
            assert s["state"]["sun"]==start-100 and not s["state"]["seeds"][0]["ready"]
            # Reject a locked shovel and a cooling/unaffordable packet. Neither may alter the board.
            blocked = [c.at(s,s["tick"]+35, *a) for a in [("shovel",), ("seed",1)]]
            assert all(r["ok"] for r in blocked)
            for _ in range(100):
                time.sleep(.05)
                rs = [c.ask("result",r["id"]) for r in blocked]
                if not any(r.get("result")=="pending" for r in rs): break
            assert [r.get("result") for r in rs] == ["shovel-unavailable", "seed-not-ready"], rs
            s = c.ask("state")["state"]
            assert len(s["plants"]) == 1 and s["sun"] == start-100
            # Wait for a real visible sky drop, let it fall below the HUD, then click by generation id.
            deadline = time.monotonic()+35
            while time.monotonic() < deadline:
                seen = c.ask("state")
                coin = next((v for v in seen["state"]["coins"] if v["type"]=="Sun" and v["y"]>110), None)
                if coin: break
                time.sleep(.1)
            else: raise RuntimeError("no visible sky sun arrived")
            collect = c.at(seen,seen["tick"]+25,"collect",coin["id"])
            assert collect["ok"], collect
            deadline = time.monotonic()+10
            while time.monotonic() < deadline:
                r = c.ask("result",collect["id"])
                s = c.ask("state")["state"]
                if s["sun"] == start-100+25: break
                time.sleep(.1)
            assert r.get("result") == "dispatched" and s["sun"] == start-100+25, (r,s)
            print("PASS: target tile, 100 sun charged, cooldown, locked shovel and illegal reuse rejected, sky sun collected (+25)",flush=True)
        finally:
            c.close()
            c.process.terminate()
            c.process.wait(timeout=10)
if __name__=="__main__": check(*sys.argv[1:])
