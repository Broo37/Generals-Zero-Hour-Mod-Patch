"""Build the Chaos Cameo Names add-on: button pictures with their name and an icon (build kind, General's Power,
superweapon, paid upgrade). Three looks, one add-on each (turn on only one in GenLauncher):
  --style modern   -> dist\\!!ChaosCameoNames.gib          (Arial Narrow Bold names on a dark strip)
  --style classic  -> dist\\!!ChaosCameoNamesClassic.gib   (Tiny5 pixel capitals on a dark band, old C&C style)
  --style tactical -> dist\\!!ChaosCameoNamesTactical.gib  (Rajdhani Bold names on a dark strip, long names wrap)
  --style live     -> dist\\!!ChaosCameoNamesLive.gib      (our Generals Vanguard build only: the game draws the
                      names and badges itself from Data\\GXButtonNames.txt; no name sheets; Tactical's tooltips)

usage: python -I build_cameo_names.py [--style modern|classic|tactical|live] [--out <file>]
                                      [--chaos <Chaos v49 folder>] [--game <ZH folder>]
Each look also carries Chaos's Data\\Generals.str: Tooltip Marks' marked copy plus one text per build, power,
upgrade and weapon button with that button's own lines (a build button's numbers, a power's Cooldown, an upgrade's
Research time, a weapon button's Range and Dmg), so with Tooltip Marks also on, this copy wins (marks included).
Tactical also writes, next to its archive, its tooltip font (2026-12-03): CCNTipMono.otf (install it for the user)
and !!!!!!ChaosTipFont.gib, Chaos's Ctrl Bar Pro tooltip box naming that font (it goes in the Tactical add-on folder);
its Generals.str puts the font's icons before our own words.
Every look always carries the Chaos Heavy Weapons Plant add-on's text and its two buttons' named pictures (2026-12-08;
unused while that add-on is off), so rebuild it together with that add-on.
Every look also carries a copy of Chaos's TankCrew.ini whose two picture lines point the GLA Vehicle Crew at its own
named copies of the Fundamentalist's pictures (2026-12-19, cameo_names.OWN_PICTURES).
36 build buttons that shared a picture with a differently named unit are drawn from their own (2026-12-20,
cameo_names.OWN_BUTTON_PICTURES: 18 pictures from tools\\pictures, read by the build only, plus 2 Chaos pictures).
Chaos's and the game's archives are only read, never written. Rebuild after a Chaos update.
"""
import argparse
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import bigfile, heavy_weapons_plant, tip_font  # noqa: E402
from tools.cameo_names import (HD_INI, Chaos, build_files, cell_key, own_button_pictures, own_pictures,  # noqa: E402
                               str_entries)

HERE = os.path.dirname(os.path.abspath(__file__))
GAME_DIR = r"C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
CHAOS_DIR = os.path.join(GAME_DIR, "GLM", "Shockwave Chaos Mod", "49")


def ctrl_bar_pro_path(chaos_dir):
    """Chaos's Ctrl Bar Pro add-on archive (on for the user: the tooltip box the game shows, which Tactical's copy
    replaces), in the Addons folder next to the Chaos version folder chaos_dir."""
    return os.path.join(os.path.dirname(os.path.normpath(chaos_dir)), "Addons", "Ctrl Bar Pro", "1",
                        "!!!!!ControlBarPro SHW.gib")


CTRL_BAR_PRO = ctrl_bar_pro_path(CHAOS_DIR)
# "!!" sorts before Chaos's "!Shw_ini.gib", so our CommandButton.ini is the copy the game keeps
DEFAULT_OUT = os.path.join(HERE, "dist", "!!ChaosCameoNames.gib")
CLASSIC_OUT = os.path.join(HERE, "dist", "!!ChaosCameoNamesClassic.gib")   # same internal files: never both on
TACTICAL_OUT = os.path.join(HERE, "dist", "!!ChaosCameoNamesTactical.gib")
LIVE_OUT = os.path.join(HERE, "dist", "!!ChaosCameoNamesLive.gib")
# Vanguard's HD button pictures, in our own Vanguard build's game folder (Live only; skipped when not there)
HD_CAMEOS = r"C:\dev\GeneralsX-run\GeneralsXPatch\!!GXCameoHD.big"
OUTS = {"modern": DEFAULT_OUT, "classic": CLASSIC_OUT, "tactical": TACTICAL_OUT, "live": LIVE_OUT}


def build(chaos_dir, game_dir, out_path, style="modern", ctrl_bar_pro=None, hd_cameos=HD_CAMEOS):
    """Write the add-on archive in the given look; returns (entries, skipped, redraws, left). Tactical also writes
    its tooltip box archive (tip_font.ARCHIVE, from Ctrl Bar Pro's copy: ctrl_bar_pro, default the one next to
    chaos_dir) and font (tip_font.FONT_FILE) in the same folder. Raises before writing if anything is missing
    (FileNotFoundError without Ctrl Bar Pro's archive)."""
    chaos = Chaos(chaos_dir, game_dir)
    plant_files, plant_labels = heavy_weapons_plant.overlay(chaos)  # always in: unused labels and pictures cost nothing
    # 2026-12-19 vehicle crew: its own picture, our file copy. Not in Live: the game names a unit by what it is, so
    # a picture two units share needs no copy
    own_files, own_images = own_pictures(chaos) if style != "live" else ({}, {})
    art_files, buttons = own_button_pictures(chaos)        # 2026-12-20 own button art: read here, never shipped
    paths = [{p.lower() for p in f} for f in (plant_files, own_files, art_files)]
    clash = (paths[0] & paths[1]) | (paths[0] & paths[2]) | (paths[1] & paths[2])
    if clash:
        raise ValueError(f"two overlays ship {sorted(clash)}")
    chaos.add_overlay({**plant_files, **own_files, **art_files}, plant_labels, own_images, buttons)
    # Live: Chaos's unchanged plain-game pictures point at Vanguard's HD ones (hd_cameos: its archive, None for none)
    hd = hd_cameos if style == "live" and hd_cameos and os.path.exists(hd_cameos) else None
    files, entries, skipped, redraws, left = build_files(chaos, style, hd)
    files.update(own_files)
    extras = {}
    if style in ("tactical", "live"):
        box = bigfile.read_file(ctrl_bar_pro or ctrl_bar_pro_path(chaos_dir), tip_font.WND_NAME).decode("latin-1")
        extras = {tip_font.ARCHIVE: {tip_font.WND_NAME: tip_font.popup_wnd(box).encode("latin-1")},
                  tip_font.FONT_FILE: tip_font.build_font()}
    folder = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(folder, exist_ok=True)
    bigfile.write_big(out_path, files)
    for name, data in extras.items():
        if isinstance(data, dict):
            bigfile.write_big(os.path.join(folder, name), data)
        else:
            with open(os.path.join(folder, name), "wb") as f:
                f.write(data)
    return entries, skipped, redraws, left


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--style", choices=sorted(OUTS), default="modern")
    ap.add_argument("--out", help="default: dist\\!!ChaosCameoNames.gib (modern) / !!ChaosCameoNamesClassic.gib / "
                                  "!!ChaosCameoNamesTactical.gib / !!ChaosCameoNamesLive.gib")
    ap.add_argument("--chaos", default=CHAOS_DIR)
    ap.add_argument("--game", default=GAME_DIR)
    args = ap.parse_args()
    args.out = args.out or OUTS[args.style]
    entries, skipped, redraws, left = build(args.chaos, args.game, args.out, args.style)
    if args.style == "live":
        rows = [line.split("\t") for line in bigfile.read_file(args.out, "Data\\GXButtonNames.txt").decode("utf-8")
                .splitlines() if line and not line.startswith("#")]
        count = collections.Counter(r[0] for r in rows)
        print(f"  {len(entries)} buttons; list: {count['B']} buttons ({len(skipped)} without a name), "
              f"{count['T']} units and buildings, {count['U']} upgrades")
        try:
            print("  HD pictures" + bigfile.read_file(args.out, HD_INI).decode("latin-1").splitlines()[1][1:])
        except KeyError:
            print(f"  no HD pictures: {HD_CAMEOS} not found")
        print(f"  {os.path.getsize(args.out) / 1e6:.1f} MB")
        print(f"Wrote {args.out}")
        folder = os.path.dirname(os.path.abspath(args.out))
        print(f"Wrote {os.path.join(folder, tip_font.ARCHIVE)} (tooltip box: Live add-on folder)")
        return 0
    pictures = {cell_key(e) for e in entries}
    kinds = collections.Counter(k or "no icon" for _p, _n, k, _h, _s, _w in pictures)
    sheets = sum(1 for e in bigfile.read_entries(args.out) if e[0].startswith("Art\\"))
    print(f"  {len(entries)} buttons -> {len(pictures)} named pictures on {sheets} sheets; "
          f"{sum(1 for k in pictures if k[3])} with a can-hit badge, "
          f"{sum(1 for k in pictures if k[4])} with a stealth badge, "
          f"{sum(1 for k in pictures if k[5] is True and k[2])} with a low-power badge")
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
    if args.style == "tactical":
        folder = os.path.dirname(os.path.abspath(args.out))
        print(f"Wrote {os.path.join(folder, tip_font.ARCHIVE)} (tooltip box: Tactical add-on folder)")
        print(f"Wrote {os.path.join(folder, tip_font.FONT_FILE)} (install for your user)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
