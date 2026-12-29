"""Independent live daytime pool fixture, actual seed/coffee use and observations."""
import os
import sys
import tempfile
import time
from pathlib import Path

here=Path(__file__).resolve()
sys.path.insert(0,str(here.parents[1]/"PoolSmoke"))
sys.path.insert(0,str(here.parents[3]/"tools/machine-control"))
from client import Client
from check import setup_pool

def wait(client, rule, timeout=95):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        s=client.ask("snapshot")
        if rule(s):return s
        time.sleep(.05)
    raise RuntimeError(f"condition timeout: {s}")

def now(client,*op):
    s=client.ask("snapshot")
    r=client.ask("nowop",s["epoch"],s["tick"],100,*op)
    assert r["ok"],r
    end=time.monotonic()+12
    while time.monotonic()<end:
        ack=client.ask("ack",r["id"])
        if ack.get("result")!="pending":return ack
        time.sleep(.03)
    raise RuntimeError(f"ack timeout {r!r}")

def ice_grid(s):
    return {(p["row"],p["col"]):p for p in s["state"].get("plants",[]) if p["type"]=="Iceshroom"}

def card(s,k):
    return next(p for p in s["state"]["seeds"] if p["type"]==k)

def run(client):
    # Coffee first, so official chooser does not warn that sleeping fungi lack coffee.
    setup_pool(client,deck=[1,16,34,47,35,14,62,0,3])
    s=wait(client,lambda s:s["active"] and s["state"].get("sun",0)>=1500)
    original_sun=s["state"]["sun"]
    print("fixture active:",s["tick"],"sun",original_sun)
    a,b=(1,1),(2,1)
    assert now(client,"ice",*a,*b)["result"] in ("configured","ice-started")
    s=wait(client,lambda s: all(v in ice_grid(s) for v in (a,b)),100)
    assert s["state"]["sun"]==original_sun-150,s
    grid=ice_grid(s)
    assert all(grid[v].get("asleep",True) for v in (a,b)),grid
    assert not card(s,"Iceshroom")["ready"] and not card(s,"Imitater")["ready"],s
    print("filled actual original + imitator, both ice plants:",s["tick"],"sun",s["state"]["sun"],grid)
    r=now(client,"coffee")
    assert r["result"]=="planted",r
    after=wait(client,lambda v:v["state"]["sun"]==original_sun-225)
    assert not card(after,"InstantCoffee")["ready"],after
    second=now(client,"coffee")
    assert second["result"]=="coffee-not-ready",second
    # The actual delayed game explosion should consume only the reverse-priority ice.
    final=wait(client,lambda v:a in ice_grid(v) and b not in ice_grid(v),15)
    assert a in ice_grid(final) and b not in ice_grid(final),final
    print("PASS live ice fill, reverse coffee order and natural cooldown:",
          "coffee tick",r["observedTick"],"reverse ice consumed by",final["tick"],"sun",final["state"]["sun"])

def main():
    game,driver,dotnet=sys.argv[1:]
    game=Path(game).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        client=Client([dotnet,"exec","--runtimeconfig",str(game/"Lawn.runtimeconfig.json"),
            "--depsfile",str(game/"Lawn.deps.json"),str(Path(driver).resolve()),str(Path(tmp)/"saves"),
            "--isolated-pool-fixture"],cwd=game,version=2)
        try:run(client)
        finally:
            client.close()
            client.process.terminate()
            client.process.wait(timeout=10)
if __name__=="__main__":main()
