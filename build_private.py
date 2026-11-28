"""Build the private Chaos add-on archive from Chaos's own files.

Contents: money rules, a 20-minute truce, the superweapon rule (2 strikes on your base, then far spots, ~30 min apart)
and a 30-second warning with a red ring before every superweapon strike and general's power, on all 9 Generals
Challenge maps (map scripts, map.str captions, the ring marker object and picture), plus the Thrax (Scourge, missile lasers),
Townes (Rail Artillery range) and, when TAO_RANGE is on, Tao (siege gun range) map.ini additions.

usage: python -I build_private.py [--out dist\\!!!ChaosPrivateTweaks.gib] [--chaos <path to !Shw_Challenge.gib>]
Chaos's archive is only read, never written.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import bigfile, mapfile, markers  # noqa: E402
from tools.mapini import merge_map_ini  # noqa: E402
from tools.patch_money import MAPS, PatchMismatch, patch_map  # noqa: E402
from tools.patch_strikes import StrikesMismatch, marker_diameters, patch_strikes, strike_strings  # noqa: E402
from tools.patch_truce import TRUCE_SECONDS, TruceMismatch, patch_truce  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
GAME_DIR = r"C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
CHAOS_GIB = os.path.join(GAME_DIR, "GLM", "Shockwave Chaos Mod", "49", "!Shw_Challenge.gib")
DEFAULT_OUT = os.path.join(HERE, "dist", "!!!ChaosPrivateTweaks.gib")
MARKER_INI = "Data\\INI\\Object\\PRIVStrikeMarkers.ini"  # the strike warnings' red-ring markers
RING_TGA = "Art\\Textures\\" + markers.RING_TEXTURE + ".tga"
SPOT_TGA = "Art\\Textures\\" + markers.SPOT_TEXTURE + ".tga"  # the amber marks on every strike spot

# (archive path of Chaos's map.ini, our additions file)
INI_MERGES = [
    ("maps\\GC_ChemGeneral\\map.ini", os.path.join(HERE, "mods", "thrax-private", "map_additions.ini")),
    ("maps\\GC_LaserGeneral\\map.ini", os.path.join(HERE, "mods", "townes-private", "map_additions.ini")),
]
# Tao's siege-range change (range 350) is on hold: on 2026-11-20 the user chose to play Tao with the truce only first.
# True adds it back; mods/tao-private/map_additions.ini and tests/test_tao_ini.py stay ready either way.
TAO_RANGE = False
if TAO_RANGE:
    INI_MERGES.append(("maps\\GC_NukeGeneral\\map.ini", os.path.join(HERE, "mods", "tao-private", "map_additions.ini")))


def build(chaos_gib, out_path):
    """Patch every map, merge each mission's map.ini, and write them all. Raises before writing on any mismatch."""
    files, diameters = {}, set()
    for path in MAPS:
        money = patch_map(path, mapfile.decompress_map(bigfile.read_file(chaos_gib, path)))
        # after money (the inserts move byte offsets); strikes last, it relies on the truce timer
        truce = patch_truce(path, money)
        files[path] = patch_strikes(path, truce)
        # the warnings' captions and clocks, read by the engine from the map's folder
        files[path.rsplit("\\", 1)[0] + "\\map.str"] = markers.map_str(strike_strings(path, truce)).encode("ascii")
        diameters |= marker_diameters(path, truce)
    files[MARKER_INI] = (markers.marker_ini(diameters) + "\n" + markers.spot_ini()).encode("ascii")
    files[RING_TGA] = markers.ring_tga()
    files[SPOT_TGA] = markers.spot_tga()
    for name, additions in INI_MERGES:
        files[name] = merge_map_ini(bigfile.read_file(chaos_gib, name), open(additions, "rb").read())
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    bigfile.write_big(out_path, files)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--chaos", default=CHAOS_GIB)
    args = ap.parse_args()
    try:
        build(args.chaos, args.out)
    except (PatchMismatch, TruceMismatch, StrikesMismatch) as e:
        print(f"ERROR: {e}\nNothing was written.")
        return 1
    for path, ops in MAPS.items():
        print(f"  {path.split(chr(92))[1]:<24} {len(ops)} money edits, truce")
    print(f"  truce: {TRUCE_SECONDS // 60} minutes")
    print("  map.ini additions: " + ", ".join(n.split("\\")[1] for n, _ in INI_MERGES))
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
