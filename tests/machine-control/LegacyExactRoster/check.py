"""Offline exact-roster host/CLI contract; does not start the game."""
from pathlib import Path
import hashlib
import importlib.util
import subprocess
import sys
import tempfile
import unittest

HOST = Path(__file__).resolve().parents[3] / 'tools/avz-next/v2rt/host.py'
spec = importlib.util.spec_from_file_location('exact_roster_host', HOST)
host = importlib.util.module_from_spec(spec)
spec.loader.exec_module(host)


class LegacyRoster(unittest.TestCase):
    def test_average_and_flag_slots(self):
        plan = host._legacy_roster_plan('LEGACYEXACT 1 0 4 0 2 3 20 0')
        want = [([0, 2, 3] * 334)[off:off + 50] for off in range(0, 1000, 50)]
        for i in (9, 19):
            want[i][:5] = [1, 20, 20, 20, 20]
        self.assertEqual(plan['rows'], want)
        self.assertEqual(plan['sha256'], hashlib.sha256(bytes(i + 1 for w in want for i in w)).hexdigest())

    def test_undeclared_and_refusals(self):
        self.assertIsNone(host._legacy_roster_plan('LEGACYEXACT 0'))
        for wire in ('LEGACYEXACT 1 0 1 19 0', 'LEGACYEXACT 1 0 1 10 0',
                     'LEGACYEXACT 1 0 1 0 2 1 1 2 1 1 3', 'LEGACYEXACT 1 0 1 0 0 7'):
            with self.subTest(wire=wire), self.assertRaises(ValueError):
                host._legacy_roster_plan(wire)

    def test_cli_rejects_before_launch(self):
        with tempfile.TemporaryDirectory() as existing_saves:
            args = [sys.executable, str(HOST), '--game', 'nonexistent-game',
                    '--trusted-script', 'nonexistent-worker', '--saves', existing_saves,
                    '--legacy-exact-roster']
            for flags, expected in [([], 'single explicit roster-only background survival round'),
                                    (['--exact-sync', '--background', '--preview-roster', '--select-cards',
                                      '--fight-hooks'], 'fresh isolated --saves storage')]:
                r = subprocess.run(args+flags, capture_output=True, text=True, timeout=10)
                self.assertEqual(r.returncode, 2)
                self.assertIn(expected, r.stderr)


if __name__ == '__main__':
    unittest.main()
