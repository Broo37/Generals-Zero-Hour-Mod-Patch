"""Build the Contra Cameo Names add-on: Cameo Names on Contra X (10.0.2 Beta 2 Patch 1), drawn on the pictures of
Contra's HD Cameos add-on. Three looks, one add-on each (turn on only one in GenLauncher):
  --style modern   -> dist\\!!ContraCameoNames.gib          (Arial Narrow Bold names on a dark strip)
  --style classic  -> dist\\!!ContraCameoNamesClassic.gib   (Tiny5 pixel capitals on a dark band, old C&C style)
  --style tactical -> dist\\!!ContraCameoNamesTactical.gib  (Rajdhani Bold names on a dark strip, long names wrap)

usage: python -I build_contra_cameo_names.py [--style modern|classic|tactical] [--out <file>]
                                             [--contra <Contra folder>] [--hd <HD Cameos gib>] [--game <ZH folder>]
Each look carries Contra's Data\\Generals.str with the Strong/Weak marks, one text per build, power, upgrade and
select-all button with that button's own lines, and Contra's own "Countdown Timer" / "Power Required" lines set to the
real numbers (docs/superpowers/specs/2026-12-03-contra-cameo-names-design.md).
Contra's and the game's archives are only read, never written. Rebuild after a Contra update.
"""
import argparse
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import bigfile  # noqa: E402
from tools.cameo_names import build_files, cell_key, str_entries  # noqa: E402
from tools.contra import Contra  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
GAME_DIR = r"C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
CONTRA_DIR = os.path.join(GAME_DIR, "GLM", "Contra", "10.0.2 Beta 2 Patch 1")
HD_CAMEOS_GIB = os.path.join(GAME_DIR, "GLM", "Contra", "Addons", "HD Cameos", "10.0.2 Beta 2 Patch 1",
                             "!!ContraXBeta2_CameosHD.gib")
# "!!ContraC..." sorts before Contra's "!!ContraXBeta2_Patch1.gib", so our CommandButton.ini is the copy the game keeps
OUTS = {"modern": os.path.join(HERE, "dist", "!!ContraCameoNames.gib"),
        "classic": os.path.join(HERE, "dist", "!!ContraCameoNamesClassic.gib"),     # same internal files: never both on
        "tactical": os.path.join(HERE, "dist", "!!ContraCameoNamesTactical.gib")}


def build(contra_dir, hd_gib, game_dir, out_path, style="modern"):
    """Write the add-on archive in the given look; returns (entries, skipped, redraws, left, corrections). Raises
    before writing if anything is missing."""
    contra = Contra(contra_dir, hd_gib, game_dir)
    files, entries, skipped, redraws, left = build_files(contra, style)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    bigfile.write_big(out_path, files)
    return entries, skipped, redraws, left, contra.corrections


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--style", choices=sorted(OUTS), default="modern")
    ap.add_argument("--out", help="default: dist\\!!ContraCameoNames.gib (modern) / !!ContraCameoNamesClassic.gib / "
                                  "!!ContraCameoNamesTactical.gib")
    ap.add_argument("--contra", default=CONTRA_DIR)
    ap.add_argument("--hd", default=HD_CAMEOS_GIB, help="HD Cameos add-on gib (pictures); '' for Contra's own")
    ap.add_argument("--game", default=GAME_DIR)
    args = ap.parse_args()
    args.out = args.out or OUTS[args.style]
    entries, skipped, redraws, left, corrections = build(args.contra, args.hd or None, args.game, args.out, args.style)
    pictures = {cell_key(e) for e in entries}
    kinds = collections.Counter(k or "no icon" for _p, _n, k, _h in pictures)
    sheets = sum(1 for e in bigfile.read_entries(args.out) if e[0].startswith("Art\\"))
    print(f"  {len(entries)} buttons -> {len(pictures)} named pictures on {sheets} sheets; "
          f"{sum(1 for k in pictures if k[3])} with a can-hit badge")
    print("  " + ", ".join(f"{k} {n}" for k, n in sorted(kinds.items())))
    print(f"  {len(redraws)} Contra pictures named in place; {len(left)} shared left as is")
    tips = str_entries(bigfile.read_file(args.out, "Data\\Generals.str").decode("latin-1"))
    print(f"  {sum(1 for k in tips if k.startswith('ccn_tip:'))} tooltips with numbers, times or corrected lines")
    print(f"  {sum(corrections.values())} Contra lines corrected ({corrections['Countdown Timer']} Countdown Timer, "
          f"{corrections['Power']} Power)")
    for e in skipped:
        print(f"  skipped (no name or picture in Contra): {e.button}")
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
