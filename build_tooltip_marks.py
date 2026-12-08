"""Build the Chaos Tooltip Marks add-on: Chaos's Generals.str with every "Strong vs" / "Weak vs" tooltip line
started by "+ STRONG vs." / "- WEAK vs."  ->  dist\\!!ChaosTooltipMarks.gib

usage: python -I build_tooltip_marks.py [--chaos <Chaos v49 folder>] [--out <file>]
Chaos's archives are only read, never written. Rebuild after a Chaos update (the add-on carries a full copy of
Chaos's text, so an old copy hides Chaos's new or changed text).
It always ends with the Chaos Heavy Weapons Plant add-on's 4 text labels (2026-12-08; unused while that add-on is
off), so rebuild it together with that add-on.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import bigfile  # noqa: E402
from tools import heavy_weapons_plant  # noqa: E402
from tools import tooltip_marks  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
GAME_DIR = r"C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
CHAOS_DIR = os.path.join(GAME_DIR, "GLM", "Shockwave Chaos Mod", "49")
# "!!" sorts before every Chaos archive ("!0Shwpatch.gib", "!Shw_ini.gib"), so our Generals.str is the copy the game keeps
DEFAULT_OUT = os.path.join(HERE, "dist", "!!ChaosTooltipMarks.gib")


def build(chaos_dir, out_path):
    """Write the add-on archive; returns (source archive path, Counter of marked lines). Raises before writing
    anything if a line would stay unmarked or nothing was marked."""
    source = tooltip_marks.source_archive(chaos_dir)
    files, counts = tooltip_marks.build_files(bigfile.read_file(source, tooltip_marks.STR_NAME))
    name = tooltip_marks.STR_NAME
    files[name] = heavy_weapons_plant.append_labels(files[name].decode("latin-1")).encode("latin-1")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    bigfile.write_big(out_path, files)
    return source, counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chaos", default=CHAOS_DIR)
    ap.add_argument("--out", default=DEFAULT_OUT)
    args = ap.parse_args()
    source, counts = build(args.chaos, args.out)
    print(f"  source: {os.path.basename(source)}")
    print(f"  {counts['Strong']} Strong vs, {counts['Weak']} Weak vs lines marked")
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
