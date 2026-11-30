"""Build the Overlord crash fix as a Miles add-on -> dist\\OverlordFix.asi (tools/overlord_asi.py).

usage: python -I build_overlord_asi.py [--exe <modded.exe>] [--out <file>]
The game's modded.exe (or modded.exe.orig, patched or not) is only read, to take the exact bytes the add-on checks.
Install: copy the .asi into the game's MSS folder. Undo: delete it. Steps: docs/exe-patch-install.md
"""
import argparse
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import overlord_asi  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
GAME_DIR = r"C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
DEFAULT_EXE = os.path.join(GAME_DIR, "modded.exe")
DEFAULT_OUT = os.path.join(HERE, "dist", overlord_asi.DLL_NAME)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exe", default=DEFAULT_EXE)
    ap.add_argument("--out", default=DEFAULT_OUT)
    args = ap.parse_args()
    entries = overlord_asi.overlord_entries(open(args.exe, "rb").read())
    dll = overlord_asi.build(entries)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "wb") as f:
        f.write(dll)
    print(f"  checks {len(entries)} places, writes {sum(1 for e in entries if e.new)} edits")
    print(f"  sha256: {hashlib.sha256(dll).hexdigest().upper()}")
    print(f"Wrote {args.out} ({len(dll)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
