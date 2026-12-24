"""Build the Chaos Heavy Weapons Plant add-on: a "Heavy Weapons Plant" (a renamed copy of the general's own War
Factory / Arms Dealer, one per player) on the dozer or worker of every general but Thrax, Leang and the Salvage
General: Kwai's builds V4 Launchers and Crazy Mod's Lead Beam and Gattlinglord, the others Crazy Mod units of their
side (2026-12-19)  ->  dist\\!!ChaosHeavyWeaponsPlant.gib

usage: python -I build_heavy_weapons_plant.py [--chaos <Chaos v49 folder>] [--game <Zero Hour folder>] [--out <file>]
                                              [--crazy <Crazy Mod folder>] [--preview <png>]
The add-on carries copies of Chaos's CommandSet.ini (each plant's button on its general's dozer list, Tao's and plain
China's dozer lists tidied into Kwai's two pages (tools\\dozer_tidy.py), the plants' and units' lists at the end) and
CommandButton.ini (the plants' and units' buttons at the end), because the game's exe reads only those single files,
plus one INI file per plant, the pictures' INI, the plant pictures (from tools\\pictures\\), the Crazy units (one
Object INI, their models, textures and sounds, read from Crazy Mod's archives: private use) and the China plants' roof
missile (Art\\W3D\\PRIVHWMSL.w3d, a renamed 2.3x copy of the V4's missile standing nose-up in the War Factory's hall
roof, and its Draw module on those 4 plants: tools\\hwp_missile.py, 2026-12-21) and the USA / GLA plants' parked
vehicles (Art\\W3D\\PRIVHWFANT.w3d, Crazy's Fan Truck 1.4x on the War Factory's crane pad; Art\\W3D\\PRIVHWSCUD.w3d,
the SCUD Launcher under the Arms Dealer's shed; and their Draw module: tools\\hwp_parked.py, 2026-12-22). The Fan
Truck unit pushes 3x harder, reaches and sees 300 and spares the player's own units (crazy_mod.boost_fan_truck,
2026-12-22); the USA plants also build the Typhoon Truck, a copy of it that throws enemies away from it in an arc
(crazy_mod.typhoon_truck, 2026-12-24). Cameo Names ships its own CommandButton.ini, which wins and carries the same buttons; its text lives in
Cameo Names' and Tooltip Marks'
Generals.str: rebuild and reinstall those with it, always together (an older Cameo Names lacks the buttons, and a list
naming a missing button stops the game). While the plant is on, every button list is frozen at Chaos v49. Chaos's
archives are only read, never written. Rebuild after a Chaos update; the build stops, writing nothing, when Chaos is
not as it expects (heavy_weapons_plant.PlantMismatch / dozer_tidy.TidyMismatch / crazy_mod.CrazyMismatch /
hwp_missile.MissileMismatch / hwp_parked.ParkedMismatch).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import bigfile  # noqa: E402
from tools import cameo_names as cn  # noqa: E402
from tools import crazy_mod  # noqa: E402
from tools import heavy_weapons_plant as hwp  # noqa: E402
from tools import hwp_missile  # noqa: E402
from tools import hwp_parked  # noqa: E402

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
COLUMNS = 10                  # buttons a row; one block of rows per look


def preview_buttons(chaos, crazy=None):
    """The buttons the preview shows: every plant's dozer button, every unit's build button, Crazy's copied buttons."""
    return ([p.button for p in hwp.PLANTS] + [u.button for u in hwp.UNITS + hwp.CRAZY_UNITS] +
            [b.name for b in hwp.crazy_unit_sets(chaos, hwp._crazy(crazy))[1]])


def preview(chaos_dir, game_dir, png_path, crazy_dir=None):
    """A PNG of the add-on's buttons as Cameo Names paints them: for each look, rows of COLUMNS buttons, each with
    its button name above it. It shows Crazy Mod art: keep it in dist\\, never commit it."""
    from PIL import Image, ImageDraw, ImageFont
    chaos = cn.Chaos(chaos_dir, game_dir)
    crazy = crazy_mod.Crazy(crazy_dir) if crazy_dir else None
    buttons = preview_buttons(chaos, crazy)          # before the overlay: after it, Crazy's buttons look like Chaos's
    chaos.add_overlay(*hwp.overlay(chaos, crazy))
    by_button = {e.button: e for e in cn.collect(chaos)[0]}
    own = [by_button[b] for b in buttons]
    w, h = cn.CELL[0] * SCALE, cn.CELL[1] * SCALE
    left, top, gap, caption = 110, 12, 12, 26
    rows = -(-len(own) // COLUMNS)
    block = rows * (caption + h + gap)
    img = Image.new("RGB", (left + COLUMNS * (w + gap) + gap, top + len(LOOKS) * (block + gap)), (24, 24, 24))
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(cn.FONT, 16)
    for n, look in enumerate(LOOKS):
        y0 = top + n * (block + gap)
        draw.text((gap, y0 + block // 2 - 10), look.capitalize(), font=font, fill=(220, 220, 220))
        for i, e in enumerate(own):
            x, y = left + (i % COLUMNS) * (w + gap), y0 + (i // COLUMNS) * (caption + h + gap)
            label = e.button.replace("PRIV_Command_Construct", "").replace("_Command_ConstructHeavyWeaponsPlant", "")
            draw.text((x, y), label.replace("PRIV_", "Plant ")[:26], font=font, fill=(220, 220, 220))
            cell = cn.PAINTERS[look](chaos.picture(e.md), e.name, e.kind, e.hit, e.stealth, e.power)
            img.paste(cell.resize((w, h), Image.NEAREST), (x, y + caption))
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
        preview(args.chaos, args.game, args.preview, args.crazy)
        print(f"Wrote {args.preview}")
        return 0
    sources = {hwp.COMMAND_SET_INI: "Chaos's CommandSet.ini + each plant's button on its general's dozer list + the "
                                    "plants' and units' lists",
               hwp.COMMAND_BUTTON_INI: "Chaos's CommandButton.ini + the plants' and units' buttons",
               **{hwp.plant_ini(p): "from Chaos's " + p.factory_ini for p in hwp.PLANTS},
               hwp.IMAGES_INI: "the plants' and units' pictures",
               **{hwp.TEXTURE_PATHS[n]: f"{who} picture, from tools\\pictures\\{os.path.basename(hwp.PICTURE_SOURCES[n])}"
                  for n, who in (("Plant", "the plant's"), ("PlantUSA", "the USA plants'"),
                                 ("PlantGLA", "the GLA plants'"))},
               crazy_mod.OBJECT_INI: "Crazy Mod units' blocks, from Crazy Mod",
               hwp_missile.MODEL_PATH: f"the China plants' roof missile, from Chaos's {hwp_missile.SOURCE} "
                                       f"(renamed, {hwp_missile.SCALE}x, nose-up)",
               **{p.path: f"the {p.side} plants' parked vehicle, from "
                          f"{'Crazy Mod' if p.from_crazy else 'the game'}'s {p.source} (renamed, {p.scale}x, turned "
                          f"{p.turn:+.0f})" for p in hwp_parked.PARKED.values()}}
    for path, data in build(args.chaos, args.game, args.out, args.crazy).items():
        source = sources.get(path, "from Crazy Mod" if not path.lower().endswith(".ini") else "new")
        print(f"  {path} ({len(data)} bytes, {source})")
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
