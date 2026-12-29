"""PvZ NEXT stdio-v1. No third-party libraries. Examples: see README.md."""
import io
import json
from pathlib import Path
import queue
import subprocess
import threading
import time


class Client:
    def __init__(self, argv, cwd=None, *, version=1):
        if version not in (1,2): raise ValueError("unsupported control protocol")
        self._prefix = f"PVZCTL{version} ".encode("ascii")
        self.process = subprocess.Popen(argv, cwd=cwd, stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, bufsize=0)
        self.process.stdout = io.BufferedReader(self.process.stdout, buffer_size=65536)
        self._answers = queue.SimpleQueue()
        self._lock = threading.Lock()
        self._closed = False
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        try:
            for line in self.process.stdout:
                if line.startswith(self._prefix):
                    self._answers.put(json.loads(line[8:]))
        finally:
            self._answers.put(None)

    def ask(self, *fields, timeout=60):
        msg = " ".join(map(str, fields))
        if not msg.isascii() or not msg.isprintable() or len(msg) > 256:
            raise ValueError("not a valid protocol line")
        with self._lock:
            if self._closed:
                raise RuntimeError("control channel closed")
            self.process.stdin.write((msg + "\n").encode("ascii"))
            try:
                answer = self._answers.get(timeout=timeout)
            except queue.Empty as e:
                self.close()  # never mistake a late reply for the next request
                raise TimeoutError("no reply: is the game focused and running?") from e
            if answer is None:
                raise EOFError(f"game exited ({self.process.poll()})")
            return answer

    def close(self):
        self._closed = True
        self.process.stdin.close()

    def at(self, state, tick, *action):
        return self.ask("at", state["epoch"], tick, *action)


def demo(game, saves):
    game = Path(game).resolve()
    client = Client([str(game), "-machine-control=stdio-v1",
                     "-storage=" + str(Path(saves).resolve())], cwd=game.parent)
    try:
        print("Enter Adventure 1-1 using the regular menus; keep the game focused.", flush=True)
        while True:
            s = client.ask("state")
            board = s["state"]
            if (s["active"] and board.get("level") == 1 and board.get("rows") == 5
                    and not board["plants"] and board["seeds"] and board["seeds"][0]["ready"]):
                break
            time.sleep(.15)
        target = s["tick"] + 40
        ids = [client.at(s, target, "seed", 1), client.at(s, target, "cell", 3, 2)]
        print("Queued:", ids)
        time.sleep(1)
        for entry in ids:
            if entry["ok"]:
                print("Result:", client.ask("result", entry["id"]))
        print("Plants:", client.ask("state")["state"].get("plants"))
    finally:
        client.close()
    client.process.wait()  # user can keep playing; drain output until the game exits


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="Plant one legal Peashooter in 1-1")
    p.add_argument("game", help="Lawn.exe or ./Lawn from this branch")
    p.add_argument("saves", help="disposable test save directory")
    a = p.parse_args()
    demo(a.game, a.saves)
