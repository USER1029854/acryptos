#!/usr/bin/env python3
"""Verify every path referenced in manifest.json exists and is non-empty."""
import json, os, sys

root = os.path.dirname(os.path.abspath(__file__))
man = json.load(open(os.path.join(root, "manifest.json")))
missing, empty, ok = [], [], 0

def check(p):
    global ok
    fp = os.path.join(root, p)
    if not os.path.exists(fp):
        missing.append(p); return
    # directory: ok if it contains at least one non-empty file
    if os.path.isdir(fp):
        files = []
        for dp, _, fs in os.walk(fp):
            for f in fs: files.append(os.path.join(dp, f))
        if not files or all(os.path.getsize(f) == 0 for f in files):
            empty.append(p); return
        ok += 1; return
    if os.path.getsize(fp) == 0:
        empty.append(p); return
    ok += 1

for cid, c in man["claims"].items():
    for p in c.get("evidence", []):
        check(p)

print(f"manifest claims: {len(man['claims'])}")
print(f"evidence paths OK (exist & non-empty): {ok}")
if missing:
    print(f"MISSING ({len(missing)}):")
    for p in missing: print("  ", p)
if empty:
    print(f"EMPTY ({len(empty)}):")
    for p in empty: print("  ", p)
if missing or empty:
    print("RESULT: FAIL"); sys.exit(1)
print("RESULT: PASS — every manifest-referenced path exists and is non-empty.")
