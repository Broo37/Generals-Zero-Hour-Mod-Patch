"""Build the Chaos Avenger Reach add-on: every Avenger's two anti-missile lasers reach 180 instead of 100, and the
circle under the Avenger is drawn 360 wide instead of 196  ->  dist\\!!ChaosAvengerReach.gib

usage: python -I build_avenger_reach.py [--chaos <Chaos v49 folder>] [--out <file>]
The add-on carries full copies of Chaos's Data\\INI\\Weapon.ini and Data\\INI\\Object\\System.ini with only those four
numbers changed. Chaos's archives are only read, never written. Rebuild after a Chaos update (an old copy hides
Chaos's new or changed weapons and system objects). The build stops, writing nothing, if a number is not where and
what it expects, or if an Avenger does not look for missiles further than 180.
"""
import argparse
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import avenger_reach  # noqa: E402
from tools import bigfile  # noqa: E402
from tools import tooltip_marks  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
GAME_DIR = r"C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
CHAOS_DIR = os.path.join(GAME_DIR, "GLM", "Shockwave Chaos Mod", "49")
# "!!" sorts before every Chaos archive ("!0Shwpatch.gib", "!Shw_ini.gib"), so our two files are the copies the game keeps
DEFAULT_OUT = os.path.join(HERE, "dist", "!!ChaosAvengerReach.gib")


def object_texts(chaos_dir):
    """Every Data\\INI\\Object\\...ini text the game reads from Chaos: per path, the first archive in load order."""
    seen, out = set(), []
    for path in sorted(glob.glob(os.path.join(chaos_dir, "*.gib")), key=lambda p: os.path.basename(p).lower()):
        for name, _off, _size in bigfile.read_entries(path):
            key = name.lower().replace("/", "\\")
            if key.startswith("data\\ini\\object\\") and key.endswith(".ini") and key not in seen:
                seen.add(key)
                out.append(bigfile.read_file(path, name).decode("latin-1"))
    return out


def build(chaos_dir, out_path):
    """Write the add-on archive; returns {file: source archive name}. Raises before writing anything when a change
    cannot be made or an Avenger's scan range is not above the new reach."""
    paths = sorted({change[0] for change in avenger_reach.CHANGES})
    sources = {p: tooltip_marks.source_archive(chaos_dir, p) for p in paths}
    files = avenger_reach.patch_files({p: bigfile.read_file(sources[p], p) for p in paths})
    problems = avenger_reach.scan_problems(object_texts(chaos_dir))
    if problems:
        raise ValueError("Avenger lasers would reach past what the Avenger scans:\n  " + "\n  ".join(problems))
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    bigfile.write_big(out_path, files)
    return {p: os.path.basename(s) for p, s in sources.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chaos", default=CHAOS_DIR)
    ap.add_argument("--out", default=DEFAULT_OUT)
    args = ap.parse_args()
    for path, source in build(args.chaos, args.out).items():
        print(f"  {path} from {source}")
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
