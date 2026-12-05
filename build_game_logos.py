"""Build the game's logos in HD as PNG files: each general's lobby badge redrawn at 8x (192x176) and the three sides'
crests at the game's 388 px, for notes and other tools. See tools/game_logos.py and docs/game-logos.md.

usage: python -I build_game_logos.py [--out <folder>] [--chaos <Chaos v49 folder>] [--game <ZH folder>]
Writes dist\\logos\\badge-<Side>.png (badge-AmericaLaserGeneral.png, badge-America.png, ...) and crest-USA.png,
crest-China.png, crest-GLA.png. The pictures are Chaos's and EA's art, made from your install, so they are never
committed (dist\\ is git-ignored). Chaos's and the game's archives are only read. Rebuild after a Chaos update.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from build_cameo_names import CHAOS_DIR, GAME_DIR  # noqa: E402
from tools import game_logos as gl  # noqa: E402
from tools.cameo_names import Chaos  # noqa: E402
from tools.unit_lookup import generals  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(HERE, "dist", "logos")


def write_logos(chaos, out_dir):
    """Write every general's HD badge and every side's crest as PNG into out_dir; returns the file names, sorted. A
    general without a badge, or a side without a crest, is skipped."""
    os.makedirs(out_dir, exist_ok=True)
    pictures = {f"badge-{g.side}.png": gl.hd_badge(chaos, g) for g in generals(chaos)}
    pictures.update({f"crest-{family}.png": gl.side_logo(chaos, family) for family in gl.CRESTS})
    written = []
    for name, img in pictures.items():
        if img is not None:
            img.save(os.path.join(out_dir, name), "PNG")
            written.append(name)
    return sorted(written)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--chaos", default=CHAOS_DIR)
    ap.add_argument("--game", default=GAME_DIR)
    args = ap.parse_args()
    names = write_logos(Chaos(args.chaos, args.game), args.out)
    print(f"{len(names)} logos -> {os.path.abspath(args.out)}")


if __name__ == "__main__":
    main()
