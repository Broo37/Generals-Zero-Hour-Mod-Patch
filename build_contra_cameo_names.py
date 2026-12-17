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
Tactical's tooltips draw in its own font with icons before our words (2026-12-04,
docs/superpowers/specs/2026-12-04-contra-tip-font-design.md): its archive also holds Contra's Control Bar Pro tooltip
box naming "CCN Tip Code", and the build writes CCNTipCode.ttf next to it (install it for the user).
Contra's and the game's archives are only read, never written. Rebuild after a Contra update.
"""
import argparse
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import bigfile, tip_font  # noqa: E402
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


def ctrl_bar_pro_path(contra_dir):
    """Contra's Control Bar Pro add-on archive for the Contra version folder contra_dir (on for the user: the tooltip
    box the game shows, which Tactical's copy replaces)."""
    folder = os.path.normpath(contra_dir)
    return os.path.join(os.path.dirname(folder), "Addons", "Control Bar Pro", os.path.basename(folder),
                        "!!ContraXBeta2_ControlBarPro.gib")


def build(contra_dir, hd_gib, game_dir, out_path, style="modern", ctrl_bar_pro=None):
    """Write the add-on archive in the given look; returns (entries, skipped, redraws, left, corrections). Tactical's
    archive also holds the tooltip box (from Control Bar Pro's copy: ctrl_bar_pro, default the one next to
    contra_dir) naming its font, and its font file (tip_font.CODE_FILE) goes in the same folder. "!!ContraC..." sorts
    before "!!ContraXBeta2_ControlBarPro", so our box is the copy the game keeps. Raises before writing if anything is
    missing (FileNotFoundError without Control Bar Pro's archive)."""
    box = None
    if style == "tactical":   # read first: a missing Control Bar Pro stops the build before the long part
        box = bigfile.read_file(ctrl_bar_pro or ctrl_bar_pro_path(contra_dir), tip_font.WND_NAME).decode("latin-1")
    contra = Contra(contra_dir, hd_gib, game_dir)
    files, entries, skipped, redraws, left = build_files(contra, style)
    font = None
    if box is not None:
        files[tip_font.WND_NAME] = tip_font.popup_wnd(box, tip_font.CODE_FAMILY).encode("latin-1")
        font = tip_font.build_font(tip_font.CODE_SOURCE, tip_font.CODE_FAMILY, tip_font.CODE_POSTSCRIPT, {},
                                   "Google Sans Code Nerd Font Propo")
    folder = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(folder, exist_ok=True)
    bigfile.write_big(out_path, files)
    if font is not None:
        with open(os.path.join(folder, tip_font.CODE_FILE), "wb") as f:
            f.write(font)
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
    kinds = collections.Counter(k or "no icon" for _p, _n, k, _h, _s, _w in pictures)
    sheets = sum(1 for e in bigfile.read_entries(args.out) if e[0].startswith("Art\\"))
    print(f"  {len(entries)} buttons -> {len(pictures)} named pictures on {sheets} sheets; "
          f"{sum(1 for k in pictures if k[3])} with a can-hit badge, "
          f"{sum(1 for k in pictures if k[4])} with a stealth badge, "
          f"{sum(1 for k in pictures if k[5] is True and k[2])} with a low-power badge")
    print("  " + ", ".join(f"{k} {n}" for k, n in sorted(kinds.items())))
    print(f"  {len(redraws)} Contra pictures named in place; {len(left)} shared left as is")
    tips = str_entries(bigfile.read_file(args.out, "Data\\Generals.str").decode("latin-1"))
    print(f"  {sum(1 for k in tips if k.startswith('ccn_tip:'))} tooltips with numbers, times or corrected lines")
    print(f"  {sum(corrections.values())} Contra lines corrected ({corrections['Countdown Timer']} Countdown Timer, "
          f"{corrections['Power']} Power)")
    for e in skipped:
        print(f"  skipped (no name or picture in Contra): {e.button}")
    print(f"Wrote {args.out}")
    if args.style == "tactical":
        print(f"Wrote {os.path.join(os.path.dirname(os.path.abspath(args.out)), tip_font.CODE_FILE)} "
              "(install for your user)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
