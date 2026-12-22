"""Install the USA07 win fix (tools/truck_win.py) into the USA07 folders already in the user's Maps: udr's own "USA07
Chaos Laser - Unlocked" and the play-as copies made from it. Only map.ini changes, by three lines at its end.

udr's folder is changed in place, unlike our other mission fixes, because a save reads map.ini from the folder it was
started in: a copy would not help a game already under way. Every map.ini it changes is first copied to
<BACKUP> next to Maps; to undo, copy those back.

usage: python -I build_usa07_win.py [--maps <Maps folder>]
"""
import argparse
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import mapcopy, play_as, truck_win  # noqa: E402

BACKUP = "Maps_backup_2026-12-22_usa07_map_ini"
FOLDERS = ("USA07 Chaos Laser - Unlocked", "USA07 Chaos Air Force", "USA07 Chaos Super Weapon", "USA07 Chaos Armor")


def install(maps, backup=BACKUP):
    """Add the block to every folder of FOLDERS in maps; returns the names changed (none on a second run)."""
    keep = os.path.join(os.path.dirname(os.path.normpath(os.path.abspath(maps))), backup)
    plan = []
    for name in FOLDERS:   # everything is read and checked before anything is written
        folder = os.path.join(maps, name)
        if os.path.isdir(folder):
            text = mapcopy.read_map_ini(folder)
            new = truck_win.add(text)
            if new != text:
                plan.append((name, folder, new))
    for name, folder, new in plan:
        path = mapcopy.map_ini_path(folder)
        if path:
            os.makedirs(os.path.join(keep, name), exist_ok=True)
            saved = os.path.join(keep, name, os.path.basename(path))
            if not os.path.exists(saved):
                shutil.copyfile(path, saved)
        with open(path or os.path.join(folder, "map.ini"), "w", encoding="latin-1", newline="") as f:
            f.write(new)
    return [name for name, _folder, _new in plan]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--maps", default=play_as.MAPS_DIR)
    args = ap.parse_args(argv)
    done = install(args.maps)
    for name in done:
        print("fixed", name)
    print(f"{len(done)} changed in {args.maps}" + (f"; the old map.ini files are in {BACKUP} next to it" if done else ""))


if __name__ == "__main__":
    main()
