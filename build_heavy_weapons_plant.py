"""Build the Chaos Heavy Weapons Plant add-on: Kwai's dozer gets a "Heavy Weapons Plant" (a renamed War Factory,
$2000, 30 s, needs the Industrial Plant, one per player) that builds V4 Launchers  ->  dist\\!!ChaosHeavyWeaponsPlant.gib

usage: python -I build_heavy_weapons_plant.py [--chaos <Chaos v49 folder>] [--game <Zero Hour folder>] [--out <file>]
The add-on carries copies of Chaos's CommandSet.ini (one line added to Kwai's dozer list, Tao's and plain China's
dozer lists tidied into Kwai's two pages (tools\\dozer_tidy.py), the plant's 2 lists at the end) and CommandButton.ini (the plant's 2 buttons at the end), because the game's exe reads only those single files,
plus two new INI files (the plant, its pictures) and the plant's picture sheet (Art\\Textures\\PRIVHWP_Plant.tga, from
tools\\pictures\\heavy_weapons_plant.png). Cameo Names ships its own CommandButton.ini, which wins and carries
the same 2 buttons; its text lives in Cameo Names' and Tooltip Marks' Generals.str: rebuild and reinstall those with
it, always together (an older Cameo Names lacks the 2 buttons, and a list naming a missing button stops the game).
While the plant is on, every button list is frozen at Chaos v49. Chaos's archives are only read, never written. Rebuild after
a Chaos update; the build stops, writing nothing, when Chaos is not as it expects (heavy_weapons_plant.PlantMismatch).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import bigfile  # noqa: E402
from tools import cameo_names as cn  # noqa: E402
from tools import crazy_mod  # noqa: E402
from tools import heavy_weapons_plant as hwp  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
GAME_DIR = r"C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
CHAOS_DIR = os.path.join(GAME_DIR, "GLM", "Shockwave Chaos Mod", "49")
# "!!" sorts before every Chaos archive ("!0Shwpatch.gib", "!Shw_ini.gib"), so our CommandSet.ini is the one the game
# keeps; Cameo Names ("!!ChaosCameoNames...") sorts before us, so its CommandButton.ini wins over ours
DEFAULT_OUT = os.path.join(HERE, "dist", "!!ChaosHeavyWeaponsPlant.gib")


def build(chaos_dir, game_dir, out_path, crazy_dir=hwp.CRAZY_DIR):
    """Write the add-on archive; returns its {archive path: bytes}. Raises PlantMismatch / CrazyMismatch before
    writing anything."""
    files = hwp.build_files(cn.Chaos(chaos_dir, game_dir), crazy=crazy_mod.Crazy(crazy_dir))
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    bigfile.write_big(out_path, files)
    return files


LOOKS = ("modern", "classic", "tactical")
SCALE = 2                     # the preview shows each 120 x 96 cell twice as big


def preview(chaos_dir, game_dir, png_path):
    """A PNG of the plant's own buttons (dozer's Heavy Weapons Plant, the plant's units) as Cameo Names paints them:
    one row per look, one column per button."""
    from PIL import Image, ImageDraw, ImageFont
    chaos = cn.Chaos(chaos_dir, game_dir)
    chaos.add_overlay(*hwp.overlay(chaos))
    by_button = {e.button: e for e in cn.collect(chaos)[0]}
    own = [by_button[b] for b in [hwp.PLANT_BUTTON] + [u.button for u in hwp.UNITS + hwp.CRAZY_UNITS]]
    w, h = cn.CELL[0] * SCALE, cn.CELL[1] * SCALE
    left, top, gap = 110, 34, 12
    img = Image.new("RGB", (left + len(own) * (w + gap) + gap, top + len(LOOKS) * (h + gap) + gap), (24, 24, 24))
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(cn.FONT, 18)
    for col, e in enumerate(own):
        draw.text((left + col * (w + gap), 8), e.button.replace("PRIV_Command_Construct", ""), font=font,
                  fill=(220, 220, 220))
    for row, look in enumerate(LOOKS):
        y = top + row * (h + gap)
        draw.text((gap, y + h // 2 - 10), look.capitalize(), font=font, fill=(220, 220, 220))
        for col, e in enumerate(own):
            cell = cn.PAINTERS[look](chaos.picture(e.md), e.name, e.kind, e.hit, e.stealth, e.power)
            img.paste(cell.resize((w, h), Image.NEAREST), (left + col * (w + gap), y))
    os.makedirs(os.path.dirname(os.path.abspath(png_path)), exist_ok=True)
    img.save(png_path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chaos", default=CHAOS_DIR)
    ap.add_argument("--game", default=GAME_DIR)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--crazy", default=hwp.CRAZY_DIR, help="folder with Crazy Mod's two archives (private source)")
    ap.add_argument("--preview", help="write only this PNG of the plant's buttons in the 3 Cameo Names looks")
    args = ap.parse_args()
    if args.preview:
        preview(args.chaos, args.game, args.preview)
        print(f"Wrote {args.preview}")
        return 0
    for path, data in build(args.chaos, args.game, args.out, args.crazy).items():
        source = {hwp.COMMAND_SET_INI: "Chaos's CommandSet.ini + slot 12 on Kwai's dozer + the plant's and tanks' lists",
                  hwp.COMMAND_BUTTON_INI: "Chaos's CommandButton.ini + the plant's buttons",
                  hwp.PLANT_INI: "from Chaos's " + hwp.WAR_FACTORY_INI,
                  hwp.TEXTURE_PATH: "the plant's picture, from tools\\pictures\\heavy_weapons_plant.png",
                  crazy_mod.OBJECT_INI: "the Crazy tanks' blocks, from Crazy Mod"}.get(
                      path, "from Crazy Mod" if not path.lower().endswith(".ini") else "new")
        print(f"  {path} ({len(data)} bytes, {source})")
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
