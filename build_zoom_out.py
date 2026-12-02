"""Build the Chaos Zoom Out add-on: the camera may rise to 450 instead of Chaos's 390  ->  dist\\!!ChaosZoomOut.gib

usage: python -I build_zoom_out.py [--height <above 390, at most 450>] [--chaos <Chaos v49 folder>] [--out <file>]
The add-on carries a full copy of Chaos's Data\\INI\\GameData.ini with only MaxCameraHeight changed. Chaos's archives
are only read, never written. Rebuild after a Chaos update (an old copy hides Chaos's new or changed game settings).
The build stops, writing nothing, if the number is not where and what it expects.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import bigfile  # noqa: E402
from tools import tooltip_marks  # noqa: E402
from tools import zoom_out  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
GAME_DIR = r"C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
CHAOS_DIR = os.path.join(GAME_DIR, "GLM", "Shockwave Chaos Mod", "49")
# "!!" sorts before every Chaos archive ("!0Shwpatch.gib", "!Shw_ini.gib"), so our GameData.ini is the copy the game keeps
DEFAULT_OUT = os.path.join(HERE, "dist", "!!ChaosZoomOut.gib")


def build(chaos_dir, out_path, height=zoom_out.HEIGHT):
    """Write the add-on archive; returns the name of the Chaos archive the GameData.ini copy came from. Raises before
    writing anything when the change cannot be made."""
    source = tooltip_marks.source_archive(chaos_dir, zoom_out.GAMEDATA_INI)
    data = zoom_out.patch(bigfile.read_file(source, zoom_out.GAMEDATA_INI), height)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    bigfile.write_big(out_path, {zoom_out.GAMEDATA_INI: data})
    return os.path.basename(source)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--height", type=float, default=zoom_out.HEIGHT)
    ap.add_argument("--chaos", default=CHAOS_DIR)
    ap.add_argument("--out", default=DEFAULT_OUT)
    args = ap.parse_args()
    source = build(args.chaos, args.out, args.height)
    print(f"  {zoom_out.GAMEDATA_INI} from {source}, {zoom_out.FIELD} {zoom_out.CHAOS_HEIGHT:g} -> {args.height:g}")
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
