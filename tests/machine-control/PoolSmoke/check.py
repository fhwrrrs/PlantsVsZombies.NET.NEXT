"""True software-GL game fixture. No product game-state instrumentation.
Import setup_pool(client) for cob/ice tests; caller controls process lifetime.
"""
from pathlib import Path
import sys
import tempfile
import time
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools/avz-next"))
from host import Client

# The order is intentionally not numeric and includes both native and copied Ice-shroom.
DECK = [1, 16, 34, 47, 35, 14, 62, 0, 3]  # Coffee bean before daytime mushrooms avoids native warning

def wait(fn, predicate, timeout=100):
    until = time.monotonic() + timeout
    s = None
    while time.monotonic() < until:
        s = fn()
        if predicate(s): return s
        time.sleep(.08)
    raise RuntimeError(f"pool fixture timeout, last reply: {s}")

def setup_pool(client, deck=DECK, prestart=None):
    """Choose via native game UI callbacks. prestart(client) may arm stage before Start."""
    state = lambda: client.ask("deckstate")
    ready = lambda: wait(state, lambda s: s.get("ok") and s.get("ready"))
    first = ready()
    assert first["slots"] == len(deck) and not first["selected"], first
    assert {14, 35, 47, 62} <= set(first["available"])
    assert 43 not in first["available"], "unpurchased Cattail unexpectedly available"
    assert client.ask("deckstart") == {"ok": False, "error": "deck-incomplete"}
    bad = client.ask("deckpick", 43)
    assert not bad["ok"], bad
    ready()
    for i, seed in enumerate(deck):
        r = client.ask("deckpick", seed)
        assert r["ok"] and r["result"] == "card-picked" and r["slot"] == i+1, (seed, r)
        s = ready()
        assert [x["seed"] for x in s["selected"]] == deck[:i+1], s
        assert all(x["settled"] for x in s["selected"]), s
        if i == 0:
            assert client.ask("deckpick", seed)["error"] == "card-already-selected"
            assert client.ask("deckremove", 1)["ok"]
            assert not ready()["selected"]
            assert client.ask("deckpick", seed)["ok"]
            ready()
    assert client.ask("deckpick", 27)["error"] == "deck-full"
    if prestart:
        prestart(client)
    r = client.ask("deckstart")
    assert r.get("result") == "deck-started", r
    s = wait(lambda: client.ask("snapshot"),
        lambda s: s.get("active") and s.get("state",{}).get("rows") == 6 and
        len([p for p in s["state"]["plants"] if p["type"] == "Cobcannon"]) == 2)
    names = {1:"Sunflower",16:"Lilypad",34:"Kernelpult",47:"Cobcannon",35:"InstantCoffee",
             14:"Iceshroom",62:"Imitater",0:"Peashooter",3:"Wallnut"}
    if all(code in names for code in deck):
        assert [c["type"] for c in s["state"]["seeds"]] == [names[i] for i in deck], s
    if 62 in deck:
        assert s["state"]["seeds"][deck.index(62)]["imitates"] == "Iceshroom", s
    assert not client.ask("deckpick", 5)["ok"], "deck controls must stop outside chooser"
    print("PASS real pool deck: ordered, 9 cards, locked upgrade rejected, duplicate rejected, removed/reselected, imitater preserved, start legal and ordinary", flush=True)
    return s

def main(game_dir, driver, dotnet):
    d = Path(game_dir).resolve()
    with tempfile.TemporaryDirectory(prefix="controller-pool-qa-") as tmp:
        c = Client([dotnet,"exec","--runtimeconfig",str(d/"Lawn.runtimeconfig.json"),"--depsfile",str(d/"Lawn.deps.json"),
            str(Path(driver).resolve()), str(Path(tmp)/"saves"), "--isolated-pool-fixture"], cwd=d, version=2)
        try:
            ids=[]
            entries=[(1,-599,"card",1,6,1), (1,10,"card",16,3,2), (2,-95,"card",3,1,1)]
            def prearm(client):
                assert client.ask("stage","begin")["ok"]
                for i,entry in enumerate(entries,1):
                    r=client.ask("stage","add",*entry)
                    assert r["ok"] and r["count"]==i,r
                r=client.ask("stage","arm")
                assert r["result"]=="armed",r
                ids.extend(r["ids"])
                assert len(ids)==len(entries)
                assert all(client.ask("ack",id)["result"]=="pending" for id in ids)
            # Earlier slots for the three timed cards; native selection still determines
            # all packet positions. A prior trial hit an ordinary slot-8/target
            # occlusion, so avoid that unrelated lower-bank layout in this clock test.
            s=setup_pool(c,deck=[1,16,3,34,47,35,14,62,0],prestart=prearm)
            ev_start=s["eventSequence"]
            observed=wait(lambda: c.ask("snapshot"),
                lambda s: s["wave"]>=2,timeout=120)
            events=c.ask("events",ev_start)
            assert events["ok"],events
            wave_ticks={e["wave"]:e["tick"] for e in events["events"] if e["kind"]=="wave"}
            receipts=[c.ask("ack",i) for i in ids]
            print("STAGED WAVE CLOCK",wave_ticks,receipts,flush=True)
            for receipt,(wave,offset,*_) in zip(receipts,entries):
                assert receipt["result"]=="planted",receipt
                assert receipt["observedTick"]==wave_ticks[wave]+offset, (receipt,wave_ticks)
            positions={(p["type"],p["row"],p["col"]) for p in observed["state"]["plants"]}
            assert {("Sunflower",6,1),("Lilypad",3,2),("Wallnut",1,1)}<=positions,positions
            print("PASS prearmed legitimate seed chooser: exact first-wave -599/+10 and second-wave -95 on real spawn clock",wave_ticks,[c.ask("ack",i) for i in ids],flush=True)
        finally:
            c.close()
            c.process.terminate()
            c.process.wait(15)
if __name__ == "__main__":
    main(*sys.argv[1:])
