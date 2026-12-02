#!/usr/bin/env python3
"""Fail the build if OurNook is shipping Locket's icon.

The two apps once had byte-identical icon files, so a customer who installed
both had two different programs wearing the same heart. Nothing in the build
would have caught it: the icon was valid, it was just the wrong one.

This compares the icon files against the hashes of Locket's heart and fails
the build if either has been copied over.

Usage: check-own-icon.py <repo root>
"""

import hashlib
import pathlib
import sys

# Locket's heart, as it is in TheSolai/Locket at the time of writing.
LOCKET_ICNS = "cdb93b6032ae8e4f177fb9407ad8662ba03ef2f10f465b036ffddbddbb28b3a8"
LOCKET_ICO = "9708f5118f075305425880f30f090980d5f8263df52ad5adc170d0a222418d19"

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
checks = (
    ("icons/icon.icns", LOCKET_ICNS),
    ("icons/icon.ico", LOCKET_ICO),
)

failed = False
for name, forbidden in checks:
    path = root / name
    if not path.exists():
        print(f"  {name}: missing — the build will use the default icon")
        continue
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest == forbidden:
        print(f"  {name}: this is Locket's icon. OurNook needs its own.")
        failed = True
    else:
        print(f"  {name}: {digest[:16]}… — ours")

if failed:
    raise SystemExit(1)
print("the icon is OurNook's own")
