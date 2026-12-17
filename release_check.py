"""Run before every release: python release_check.py
Fails when official_dates.json was not re-checked against Salesforce Help in the last 14 days, or when the
shipped rules disagree with it. Do not publish a release if this fails."""
import datetime
import json
import subprocess
import sys
from pathlib import Path

here = Path(__file__).parent
ref = json.loads((here / "tests" / "official_dates.json").read_text(encoding="utf-8"))
age = (datetime.date.today() - datetime.date.fromisoformat(ref["checked"])).days
if age > 14:
    sys.exit("official_dates.json was checked %d days ago: re-read %s and update it" % (age, ref["source"]))
sys.exit(subprocess.call([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=here))
