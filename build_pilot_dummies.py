"""Install the per-map fix for the heroic helicopters' hidden pilot blockers (tools/pilot_dummies.py) into the maps
already in Generals Vanguard's Maps folder. The user's call 2026-12-30: "per map bro ... we skip genlauncher bro and
make only vanguard now".

Every map folder whose .map names one of the five helicopter kinds (placed, in a team or in a script) gets the block at
the end of its map.ini, or a new map.ini when it has none. Folders are changed in place, as for the GLA04 win fix: the
game reads map.ini from the folder a match was started in. Each map.ini it changes is first copied to <BACKUP> next to
Maps (a map that had none gets a note there instead); to undo, copy those back, and delete the map.ini of a map that
had none.

Run it again after a play-as set or a soft copy is rebuilt: a rebuild writes that map's map.ini anew.

usage: python -I build_pilot_dummies.py [--maps <Maps folder>] [--only <folder name> ...] [--list | --undo]
"""
import argparse
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import mapcopy, mapfile, pilot_dummies  # noqa: E402

MAPS = os.path.join(os.path.expanduser("~"), "Documents", "GeneralsX", "GeneralsZH", "Maps")   # Generals Vanguard
BACKUP = "Maps_backup_2026-12-30_pilot_dummies_map_ini"
NO_INI = "had no map.ini.txt"
KEEP_OUT = ("GLA04 Chaos Stealth Ver2 (PROBLEM)",)      # kept as udr's untouched map on purpose


def named_in_file(path):
    with open(path, "rb") as f:
        return pilot_dummies.named(mapfile.decompress_map(f.read()))


def install(maps, backup=BACKUP, only=None, named=named_in_file):
    """Add the block to every map folder in maps that names a helicopter kind (only: just these folder names).
    Returns (names changed, [(name, why it was left alone)]); everything is read and checked before anything is
    written."""
    keep = os.path.join(os.path.dirname(os.path.normpath(os.path.abspath(maps))), backup)
    plan, skipped = [], []
    for name in sorted(only if only is not None else os.listdir(maps)):
        folder = os.path.join(maps, name)
        path = os.path.join(folder, name + ".map")
        if name in KEEP_OUT or not os.path.isfile(path):
            continue
        try:
            if not named(path):
                continue
            text = mapcopy.read_map_ini(folder)
            new = pilot_dummies.add(text)
        except Exception as e:                                  # a map we cannot read, or a map.ini with its own change
            skipped.append((name, f"{type(e).__name__}: {e}"))
            continue
        if new != text:
            plan.append((name, folder, new))
    for name, folder, new in plan:
        old = mapcopy.map_ini_path(folder)
        os.makedirs(os.path.join(keep, name), exist_ok=True)
        if old:
            saved = os.path.join(keep, name, os.path.basename(old))
            if not os.path.exists(saved):
                shutil.copyfile(old, saved)
        else:
            with open(os.path.join(keep, name, NO_INI), "w") as f:
                f.write("This map had no map.ini before build_pilot_dummies.py: to undo, delete its map.ini.\n")
        with open(old or os.path.join(folder, "map.ini"), "w", encoding="latin-1", newline="") as f:
            f.write(new)
    return [name for name, _folder, _new in plan], skipped


def undo(maps, backup=BACKUP):
    """Put back what install kept: the old map.ini, or no map.ini for a map that had none. A map.ini that changed
    after the install is left alone. Returns (names put back, [(name, why it was left alone)])."""
    keep = os.path.join(os.path.dirname(os.path.normpath(os.path.abspath(maps))), backup)
    done, left = [], []
    for name in sorted(os.listdir(keep)) if os.path.isdir(keep) else []:
        folder = os.path.join(maps, name)
        now = mapcopy.map_ini_path(folder) if os.path.isdir(folder) else None
        saved = [f for f in os.listdir(os.path.join(keep, name)) if f != NO_INI]
        if saved:
            with open(os.path.join(keep, name, saved[0]), encoding="latin-1", newline="") as f:
                before = f.read()
        else:
            before = ""
        if not now or mapcopy.read_map_ini(folder) != pilot_dummies.add(before):
            left.append((name, "its map.ini is not the one this fix wrote"))
        elif saved:
            shutil.copyfile(os.path.join(keep, name, saved[0]), now)
            done.append(name)
        else:
            os.remove(now)
            done.append(name)
    return done, left


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--maps", default=MAPS)
    ap.add_argument("--only", nargs="+")
    ap.add_argument("--list", action="store_true", help="only print the maps that name a helicopter kind")
    ap.add_argument("--undo", action="store_true", help="put the old map.ini files back")
    args = ap.parse_args(argv)
    if args.undo:
        done, left = undo(args.maps)
        for name, why in left:
            print("LEFT ALONE", name, "|", why)
        print(f"{len(done)} put back, {len(left)} left alone in {args.maps}")
        return
    if args.list:
        for name in sorted(args.only or os.listdir(args.maps)):
            path = os.path.join(args.maps, name, name + ".map")
            if os.path.isfile(path):
                try:
                    kinds = named_in_file(path)
                except Exception as e:
                    kinds = {f"cannot read: {e}"}
                if kinds:
                    print(name, "|", ", ".join(sorted(kinds)))
        return
    done, skipped = install(args.maps, only=args.only)
    for name in done:
        print("fixed", name)
    for name, why in skipped:
        print("LEFT ALONE", name, "|", why)
    print(f"{len(done)} changed, {len(skipped)} left alone in {args.maps}"
          + (f"; the old map.ini files are in {BACKUP} next to it" if done else ""))


if __name__ == "__main__":
    main()
