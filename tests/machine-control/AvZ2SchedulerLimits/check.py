"""Exercise actual observed-frame SDK process: no native game or external strategy."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
SDK = Path(os.environ.get("PVZ_LIMITS_SDK", str(HERE.parents[2]/"tools/avz-next/v2rt")))

def frame(t, *, epoch=2, acks=()):
    header = f"FRAME {epoch} {t} 1 10 -1 50 6 2 0 0 0 0 {len(acks)}\n"
    return header + "".join(f"R {i} {r} {when}\n" for i,r,when in acks) + "END\n"

class SchedulerLimits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="avz-limits-")
        cls.exe = Path(cls.temp.name)/"limits"
        subprocess.run([os.environ.get("CXX","g++"), "-std=c++23", "-pedantic-errors", "-Wall", "-Wextra", "-Werror",
                        "-I"+str(SDK/"include"), str(SDK/"entry.cpp"), str(HERE/"limits.cpp"), "-o",str(cls.exe)],check=True)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def run_wire(self, mode, wire=None):
        env = {k:v for k,v in os.environ.items() if not k.startswith("PVZ_AVZ2_")}
        env.update(PVZ_AVZ2_FIGHT_HOOKS="1",TEST_LIMITS_MODE=mode)
        return subprocess.run([str(self.exe)],input=wire if wire is not None else "".join(frame(t) for t in (10,10,11,11,12)),
                              stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=10,env=env)

    def test_finished_after_tick_not_counted_next_frame(self):
        p=self.run_wire("complete")
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(p.stdout,"READY 1\nHOOKS 1\n"+"END\n"*4+"DONE\n")

    def test_stopped_runner_after_tick_not_counted_next_frame(self):
        p=self.run_wire("cancel")
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(p.stdout,"READY 1\nHOOKS 1\n"+"END\n"*4+"DONE\n")

    def test_active_limit_retained(self):
        p=self.run_wire("active")
        self.assertEqual(p.returncode,2,p.stderr)
        self.assertIn("coroutine limit or stopping",p.stderr)
        self.assertNotIn("DONE",p.stdout)

    def test_same_phase_limit_retained(self):
        p=self.run_wire("same-phase")
        self.assertEqual(p.returncode,2,p.stderr)
        self.assertIn("coroutine limit or stopping",p.stderr)
        self.assertNotIn("DONE",p.stdout)

    def test_request_stop_waits_for_terminal_receipt(self):
        p=self.run_wire("stop-drain", frame(10)+frame(11)+frame(12,acks=[(1,"planted",11)]))
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(p.stdout,"READY 1\nHOOKS 1\nOP 1 card 0 1 1\nEND\nEND\nDONE\n")

    def test_malformed_or_missing_receipt_never_done(self):
        bad = [
            (frame(11,acks=[(1,"pending",10)]),"unexpected or nonterminal acknowledgement"),
            (frame(11,acks=[(1,"queued",10)]),"unexpected or nonterminal acknowledgement"),
            (frame(11,acks=[(1,"planted",-1)]),"unexpected or nonterminal acknowledgement"),
            (frame(11,acks=[(2,"planted",10)]),"unexpected or nonterminal acknowledgement"),
            (frame(11,acks=[(1,"planted",10),(1,"planted",10)]),"unexpected or nonterminal acknowledgement"),
            (frame(11,acks=[(1,"planted",12)]),"frame value out of range or duplicate"),
            (frame(11,epoch=3),"epoch changed or tick regressed"),
            (frame(10)+frame(11),"host disconnected before real operation acknowledgements"),
        ]
        for wire, message in bad:
            with self.subTest(message=message,wire=wire):
                p=self.run_wire("stop-drain",frame(10)+wire)
                self.assertEqual(p.returncode,2,p.stderr)
                self.assertIn(message,p.stderr)
                self.assertNotIn("DONE",p.stdout)

    def test_frame_operation_bound_retained(self):
        p=self.run_wire("op-budget",frame(10))
        self.assertEqual(p.returncode,2,p.stderr)
        self.assertIn("frame operation/pending limit",p.stderr)
        self.assertEqual(sum(line.startswith("OP ") for line in p.stdout.splitlines()),16)
        self.assertNotIn("END", p.stdout)

    def test_pending_operation_bound_retained(self):
        # Direct worker contract: native host imposes a tighter 64-request ceiling.
        p=self.run_wire("pending-budget","".join(frame(t) for t in range(10,27)))
        self.assertEqual(p.returncode,2,p.stderr)
        self.assertIn("frame operation/pending limit",p.stderr)
        self.assertEqual(sum(line.startswith("OP ") for line in p.stdout.splitlines()),256)
        self.assertEqual(p.stdout.count("END\n"),16)
        self.assertNotIn("DONE",p.stdout)

if __name__=="__main__":unittest.main(verbosity=2)
