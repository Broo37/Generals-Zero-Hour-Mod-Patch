"""Build the Chaos Cameo Names add-on: button pictures with their name and an icon (build kind, General's Power,
superweapon, paid upgrade). Three looks, one add-on each (turn on only one in GenLauncher):
  --style modern   -> dist\\!!ChaosCameoNames.gib          (Arial Narrow Bold names on a dark strip)
  --style classic  -> dist\\!!ChaosCameoNamesClassic.gib   (Tiny5 pixel capitals on a dark band, old C&C style)
  --style tactical -> dist\\!!ChaosCameoNamesTactical.gib  (Rajdhani Bold names on a dark strip, long names wrap)

usage: python -I build_cameo_names.py [--style modern|classic|tactical] [--out <file>]
                                      [--chaos <Chaos v49 folder>] [--game <ZH folder>]
Each look also carries Chaos's Data\\Generals.str: Tooltip Marks' marked copy plus one text per build, power,
upgrade and weapon button with that button's own lines (a build button's numbers, a power's Cooldown, an upgrade's
Research time, a weapon button's Range and Dmg), so with Tooltip Marks also on, this copy wins (marks included).
Chaos's and the game's archives are only read, never written. Rebuild after a Chaos update.
"""
import argparse
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import bigfile  # noqa: E402
from tools.cameo_names import Chaos, build_files, cell_key, str_entries  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
GAME_DIR = r"C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
CHAOS_DIR = os.path.join(GAME_DIR, "GLM", "Shockwave Chaos Mod", "49")
# "!!" sorts before Chaos's "!Shw_ini.gib", so our CommandButton.ini is the copy the game keeps
DEFAULT_OUT = os.path.join(HERE, "dist", "!!ChaosCameoNames.gib")
CLASSIC_OUT = os.path.join(HERE, "dist", "!!ChaosCameoNamesClassic.gib")   # same internal files: never both on
TACTICAL_OUT = os.path.join(HERE, "dist", "!!ChaosCameoNamesTactical.gib")
OUTS = {"modern": DEFAULT_OUT, "classic": CLASSIC_OUT, "tactical": TACTICAL_OUT}


def build(chaos_dir, game_dir, out_path, style="modern"):
    """Write the add-on archive in the given look; returns (entries, skipped, redraws, left). Raises before writing if
    anything is missing."""
    files, entries, skipped, redraws, left = build_files(Chaos(chaos_dir, game_dir), style)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    bigfile.write_big(out_path, files)
    return entries, skipped, redraws, left


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--style", choices=sorted(OUTS), default="modern")
    ap.add_argument("--out", help="default: dist\\!!ChaosCameoNames.gib (modern) / !!ChaosCameoNamesClassic.gib / "
                                  "!!ChaosCameoNamesTactical.gib")
    ap.add_argument("--chaos", default=CHAOS_DIR)
    ap.add_argument("--game", default=GAME_DIR)
    args = ap.parse_args()
    args.out = args.out or OUTS[args.style]
    entries, skipped, redraws, left = build(args.chaos, args.game, args.out, args.style)
    pictures = {cell_key(e) for e in entries}
    kinds = collections.Counter(k or "no icon" for _p, _n, k, _h in pictures)
    sheets = sum(1 for e in bigfile.read_entries(args.out) if e[0].startswith("Art\\"))
    print(f"  {len(entries)} buttons -> {len(pictures)} named pictures on {sheets} sheets; "
          f"{sum(1 for k in pictures if k[3])} with a can-hit badge")
    print("  " + ", ".join(f"{k} {n}" for k, n in sorted(kinds.items())))
    where = collections.Counter(w for r in redraws for w in r.where)
    new = {cell_key(r) for r in redraws} - pictures
    print(f"  {len(redraws)} Chaos pictures named in place (portraits {where['portrait']}, unit pictures "
          f"{where['unit']}, upgrades {where['upgrade']}; {len(new)} new); {len(left)} shared left as is")
    tips = str_entries(bigfile.read_file(args.out, "Data\\Generals.str").decode("latin-1"))
    print(f"  {sum(1 for k in tips if k.startswith('ccn_tip:'))} tooltips with numbers or times")
    for e in skipped:
        print(f"  skipped (no name or picture in Chaos): {e.button}")
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
