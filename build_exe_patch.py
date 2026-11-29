"""Build the Engine Fix: GenLauncher's modded.exe with the Overlord-draw crash fixed and 4 GB memory allowed
->  dist\\modded.exe   (design: docs/superpowers/specs/2026-11-29-exe-patch-design.md)

usage: python -I build_exe_patch.py [--exe <modded.exe>] [--out <file>] [--only overlord|4gb ...]
The game's modded.exe is only read. If it already carries the patches, the build starts again from the original bytes.
Install steps and undo: docs/exe-patch-install.md
"""
import argparse
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import patch_exe  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
GAME_DIR = r"C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
DEFAULT_EXE = os.path.join(GAME_DIR, "modded.exe")
DEFAULT_OUT = os.path.join(HERE, "dist", "modded.exe")


def build(exe_path, out_path, names):
    """Write the patched exe; returns (patches already in the input, sha256 of the output). Raises PatchError, before
    writing anything, if the input is not GenLauncher's modded.exe."""
    data = open(exe_path, "rb").read()
    before = patch_exe.applied(data)
    out = patch_exe.apply(data, names)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(out)
    return before, hashlib.sha256(out).hexdigest().upper()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exe", default=DEFAULT_EXE)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--only", nargs="+", choices=list(patch_exe.PATCHES), default=list(patch_exe.PATCHES))
    args = ap.parse_args()
    before, sha = build(args.exe, args.out, args.only)
    print(f"  input: {args.exe} (patches already in it: {', '.join(before) or 'none'})")
    print(f"  applied: {', '.join(n for n in patch_exe.PATCHES if n in args.only)}")
    print(f"  sha256: {sha}")
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
