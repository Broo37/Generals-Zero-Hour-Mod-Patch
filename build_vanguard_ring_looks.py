"""Writes the range ring looks of our Vanguard build into the game's user folder: the pictures (Textures\\GXRing_*.tga)
and the layer list (GXRingLooks.txt). The game picks a look by GXRings.ini: Look = Classic / Lite / Busy.

    python -I build_vanguard_ring_looks.py                 into Documents\\GeneralsX\\GeneralsZH
    python -I build_vanguard_ring_looks.py --to <folder>   into another folder (a test, a preview)
    python -I build_vanguard_ring_looks.py --preview <png> also a picture of all six looks, drawn by the game's sums
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import vanguard_ring_looks as looks      # noqa: E402

USER_DIR = os.path.join(os.path.expanduser("~"), "Documents", "GeneralsX", "GeneralsZH")


def preview_sheet(made, path):
    from PIL import Image, ImageDraw
    tones = {"usa": (84, 100, 70), "china": (112, 98, 70), "gla": (150, 130, 88)}
    tiles = []
    for look in looks.LOOKS:
        for side in looks.SIDES:
            tile = looks.preview(made, side, look, 250, 360, px_per_unit=1.15, tone=tones[side])
            ImageDraw.Draw(tile).text((10, 8), f"{side} {look}  (ground reach 250, air reach 360)", fill=(255, 255, 255))
            tiles.append(tile)
    w, h = tiles[0].size
    sheet = Image.new("RGB", (w * 3 + 16, h * 2 + 8), (14, 16, 20))
    for i, tile in enumerate(tiles):
        sheet.paste(tile, ((i % 3) * (w + 8), (i // 3) * (h + 8)))
    sheet.save(path)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--to", default=USER_DIR, help="the game's user folder")
    parser.add_argument("--preview", help="also save a picture of the six looks here")
    args = parser.parse_args(argv)
    if not os.path.isdir(args.to):
        raise SystemExit(f"No such folder: {args.to}")
    made = looks.pieces()
    written = looks.write(args.to, made)
    print(f"{len(written) - 1} pictures and GXRingLooks.txt written to {args.to}")
    if args.preview:
        preview_sheet(made, args.preview)
        print(f"preview: {args.preview}")


if __name__ == "__main__":
    main()
