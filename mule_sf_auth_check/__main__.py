"""Command line: python -m mule_sf_auth_check <folder> [--json]. By Green Dolphin Software."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .scanner import scan


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="mule-sf-auth-check",
                                 description="Green Dolphin Login Check: list Salesforce logins in Mule 4 apps that will stop working. Compatible with MuleSoft.")
    ap.add_argument("folder", help="folder holding one or more Mule 4 projects")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    a = ap.parse_args(argv)
    root = Path(a.folder)
    if not root.is_dir():
        print("not a folder: %s" % a.folder, file=sys.stderr)
        return 2
    findings = scan(root)
    if a.json:
        print(json.dumps([f.to_dict() for f in findings], indent=2))
    else:
        for f in (x for x in findings if x.severity != "ok"):
            print("[%s] %s  %s:%d  <%s>" % (f.severity.upper(), f.rule, f.file, f.line, f.element))
            print("    %s" % f.title)
            print("    deadline: %s" % f.deadline)
            print("    fix: %s" % f.fix)
            for s in f.sources:
                print("    source: %s" % s)
        oks = [f for f in findings if f.severity == "ok"]
        todo = [f for f in findings if f.severity != "ok"]
        brk = sum(1 for f in todo if f.severity == "break")
        if oks:
            print("No action needed:")
            for f in oks:
                print("  %s:%d  <%s>  %s" % (f.file, f.line, f.element, f.title.split(":")[0]))
        print("\n%d finding(s), %d will break, %d connection(s) need no action. "
              "Credential values are never read into this report." % (len(todo), brk, len(oks)))
    return 1 if any(f.severity == "break" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
