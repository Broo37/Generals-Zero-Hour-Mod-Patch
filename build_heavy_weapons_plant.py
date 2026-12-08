"""Build the Chaos Heavy Weapons Plant add-on: Kwai's dozer gets a "Heavy Weapons Plant" (a renamed War Factory,
$2000, 30 s, needs the Industrial Plant, one per player) that builds V4 Launchers  ->  dist\\!!ChaosHeavyWeaponsPlant.gib

usage: python -I build_heavy_weapons_plant.py [--chaos <Chaos v49 folder>] [--game <Zero Hour folder>] [--out <file>]
The add-on carries a copy of Chaos's Kwai Dozer.ini (only its button list's name changed) and four new INI files
(the plant, its button lists, its buttons, its pictures). Its text lives in Cameo Names' and Tooltip Marks'
Generals.str: rebuild and reinstall those with it. Chaos's archives are only read, never written. Rebuild after a
Chaos update; the build stops, writing nothing, when Chaos is not as it expects (heavy_weapons_plant.PlantMismatch).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import bigfile  # noqa: E402
from tools import cameo_names as cn  # noqa: E402
from tools import heavy_weapons_plant as hwp  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
GAME_DIR = r"C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
CHAOS_DIR = os.path.join(GAME_DIR, "GLM", "Shockwave Chaos Mod", "49")
# "!!" sorts before every Chaos archive ("!0Shwpatch.gib", "!Shw_ini.gib"), so our Dozer.ini is the copy the game keeps
DEFAULT_OUT = os.path.join(HERE, "dist", "!!ChaosHeavyWeaponsPlant.gib")


def build(chaos_dir, game_dir, out_path):
    """Write the add-on archive; returns its {archive path: bytes}. Raises PlantMismatch before writing anything."""
    files = hwp.build_files(cn.Chaos(chaos_dir, game_dir))
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    bigfile.write_big(out_path, files)
    return files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chaos", default=CHAOS_DIR)
    ap.add_argument("--game", default=GAME_DIR)
    ap.add_argument("--out", default=DEFAULT_OUT)
    args = ap.parse_args()
    for path, data in build(args.chaos, args.game, args.out).items():
        source = {hwp.DOZER_INI: "copy of Chaos's, CommandSet renamed",
                  hwp.PLANT_INI: "from Chaos's " + hwp.WAR_FACTORY_INI}.get(path, "new")
        print(f"  {path} ({len(data)} bytes, {source})")
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
