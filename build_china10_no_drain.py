"""Copies of udr's China10 Chaos Tank and China 10 Chaos Artillery General missions where the International Opinion
meter no longer drains (the user's call, 2026-12-07: "on china10 can you stop the opinion meter?", then "do the
artillery china 10 too"). Both maps run the same opinion scripts.

In the original the meter starts at 40 and loses 1 point every 3-60 s (faster when it is high), and at 0 you lose.
The only thing that ever lowers it is the ten "Score Degradation-N" scripts (each calls SUB-Score-1 every N seconds;
the "Set Degradation Rate" scripts switch one of them on by the meter's value). In the copy those ten are flagged for
no difficulty, and ScriptEngine::executeScript skips a script not flagged for the current difficulty, so the meter
stays where it is. Statues still push it up; it shows on screen as before; the lose-at-0 check stays but can no longer
be reached. Everything else (Rebel Ambush, squads, alarm zones, the 5-minute last stand) stays as udr made it.

Every change is a same-size byte flip; each one checks the old value first, so a map that is not the expected one
(or is already changed) is refused.

usage: python -I build_china10_no_drain.py [--maps <Maps folder>]
For each (source, copy) in COPIES: reads Maps\\<source>\\ (only read) and writes Maps\\<copy>\\ (map, map.ini,
preview), which the game lists under the folder's name after its next start.
"""
import argparse
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import mapfile  # noqa: E402

MAPS_DIR = os.path.join(os.path.expanduser("~"), "Documents", "Command and Conquer Generals Zero Hour Data", "Maps")
SUFFIX = " - No Opinion Drain"
COPIES = tuple((src, src + SUFFIX) for src in ("China10 Chaos Tank", "China 10 Chaos Artillery General"))
DRAIN_PREFIX = "Score Degradation-"
DRAIN_COUNT = 10


def stop_drain(buf):
    """Return (copy of the decompressed map with the opinion drain off, list of change lines). Raises ValueError on a
    map that does not look like udr's original."""
    out = bytearray(buf)
    changes = []
    drain = [s for s in mapfile.iter_scripts(buf) if s.name.startswith(DRAIN_PREFIX)]
    if len(drain) != DRAIN_COUNT:
        raise ValueError(f"expected {DRAIN_COUNT} {DRAIN_PREFIX}N scripts, found {len(drain)}")
    for s in drain:
        if tuple(s.difficulties) != (1, 1, 1):
            raise ValueError(f"script {s.name!r} flags are {tuple(s.difficulties)}, not Easy+Normal+Hard")
        if [(a.name, [p.str_value for p in a.params]) for a in s.actions] != [("CALL_SUBROUTINE", ["SUB-Score-1"])]:
            raise ValueError(f"script {s.name!r} does not just call SUB-Score-1")
        out[s.active_offset + 2:s.active_offset + 5] = b"\0\0\0"
        changes.append(f"script {s.name!r} flagged for no difficulty")
    return bytes(out), changes


def build(maps, src_name, out_name):
    src = os.path.join(maps, src_name)
    dst = os.path.join(maps, out_name)
    with open(os.path.join(src, src_name + ".map"), "rb") as f:
        buf = mapfile.decompress_map(f.read())
    new, changes = stop_drain(buf)
    os.makedirs(dst, exist_ok=True)
    with open(os.path.join(dst, out_name + ".map"), "wb") as f:
        f.write(new)                                      # uncompressed CkMp; the game reads both kinds
    shutil.copyfile(os.path.join(src, "map.ini"), os.path.join(dst, "map.ini"))
    shutil.copyfile(os.path.join(src, src_name + ".tga"), os.path.join(dst, out_name + ".tga"))
    for line in changes:
        print(" -", line)
    print("wrote", dst)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--maps", default=MAPS_DIR)
    args = ap.parse_args(argv)
    for src_name, out_name in COPIES:
        build(args.maps, src_name, out_name)


if __name__ == "__main__":
    main()
