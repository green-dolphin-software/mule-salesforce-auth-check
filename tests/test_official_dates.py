"""Every date on the official list must appear in the rule the tool ships. Update official_dates.json
(and its "checked" date) from Salesforce Help whenever Salesforce changes a deadline; this test then fails
until scanner.py agrees."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from mule_sf_auth_check.scanner import RULES  # noqa: E402


class T(unittest.TestCase):
    def test_every_official_date_is_in_the_shipped_rules(self):
        ref = json.loads((Path(__file__).parent / "official_dates.json").read_text(encoding="utf-8"))
        for rule, needles in ref["rules"].items():
            self.assertIn(rule, RULES)
            r = RULES[rule]
            text = " ".join([r["title"], r["deadline"], r["fix"]])
            for n in needles:
                self.assertIn(n, text, "%s misses %s" % (rule, n))
