import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from mule_sf_auth_check.scanner import scan  # noqa: E402

S = Path(__file__).parent / "samples"


def rules(name):
    return sorted((f.rule, f.line) for f in scan(S / name))


class T(unittest.TestCase):
    def test_jwt_only_check(self):
        self.assertEqual([r for r, _ in rules("ok-jwt")], ["SF-JWT-NAMED-USER-TOKEN"])

    def test_basic(self):
        got = rules("legacy-basic")
        self.assertIn(("SF-BASIC-LOGIN", 5), got)          # line 4 is a comment: not flagged
        self.assertEqual([r for r, _ in got if r == "SF-BASIC-LOGIN"], ["SF-BASIC-LOGIN"])
        self.assertIn("SF-HARDCODED-SECRET", [r for r, _ in got])  # literal password
        self.assertEqual(sum(r == "SF-HARDCODED-SECRET" for r, _ in got), 1)  # token placeholder is fine

    def test_basic_deadlines_cover_dec_jan_and_summer27(self):
        f = [x for x in scan(S / "legacy-basic") if x.rule == "SF-BASIC-LOGIN"][0]
        for needle in ("Dec 1 2026", "Dec 15 2026", "Jan 31 2027", "Summer '27", "security token", "Use Any API Auth"):
            self.assertIn(needle, f.deadline + " " + f.fix)
        self.assertTrue(any("005132110" in u for u in f.sources))

    def test_userpass_v12(self):
        self.assertEqual([r for r, _ in rules("userpass-v12")], ["SF-UP-REMOVED-V12", "SF-UP-RETIRED"])

    def test_ok_connections(self):
        self.assertEqual([r for r, _ in rules("ok-other")], ["SF-OK"] * 3)
        p = subprocess.run([sys.executable, "-m", "mule_sf_auth_check", str(S / "ok-other")], cwd=ROOT,
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0)
        self.assertIn("No action needed:", p.stdout)
        self.assertIn("0 finding(s), 0 will break, 3 connection(s) need no action", p.stdout)

    def test_cli_exit_and_no_secret_output(self):
        p = subprocess.run([sys.executable, "-m", "mule_sf_auth_check", str(S)], cwd=ROOT,
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 1)
        for bad in ("TEST-SECRET-NOT-REAL", "TEST-USER-NOT-REAL", "commented-out"):
            self.assertNotIn(bad, p.stdout + p.stderr)
        j = subprocess.run([sys.executable, "-m", "mule_sf_auth_check", str(S), "--json"], cwd=ROOT,
                           capture_output=True, text=True)
        self.assertNotIn("TEST-SECRET-NOT-REAL", j.stdout)
        self.assertTrue(json.loads(j.stdout))

    def test_clean_folder_exit_zero(self):
        p = subprocess.run([sys.executable, "-m", "mule_sf_auth_check", str(S / "ok-jwt")], cwd=ROOT,
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0)


if __name__ == "__main__":
    unittest.main()
