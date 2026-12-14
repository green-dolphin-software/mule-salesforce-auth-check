"""Command line: python -m mule_sf_auth_check <folder> [--json]. By Green Dolphin Software."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .scanner import scan


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="mule-sf-auth-check",
                                 description="List Salesforce logins in Mule 4 apps that will stop working.")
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
        for f in findings:
            print("[%s] %s  %s:%d  <%s>" % (f.severity.upper(), f.rule, f.file, f.line, f.element))
            print("    %s" % f.title)
            print("    deadline: %s" % f.deadline)
            print("    fix: %s" % f.fix)
            for s in f.sources:
                print("    source: %s" % s)
        brk = sum(1 for f in findings if f.severity == "break")
        print("\n%d finding(s), %d will break. Credential values are never read into this report."
              % (len(findings), brk))
    return 1 if any(f.severity == "break" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
