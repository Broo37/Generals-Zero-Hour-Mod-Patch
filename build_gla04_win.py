"""Install the GLA04 win fix (tools/sentry_win.py) into the GLA04 folders already in the user's Maps: udr's own "GLA04
Chaos Stealth Ver2" and the play-as copies made from it. Only map.ini changes, by three lines at its end.

udr's folder is changed in place, unlike our other mission fixes, because a save reads map.ini from the folder it was
started in: a copy would not help a game already under way. Every map.ini it changes is first copied to
<BACKUP> next to Maps; to undo, copy those back.

--tag also keeps udr's map as it was under "GLA04 Chaos Stealth Ver2 (PROBLEM)" in that Maps folder, so the mission
list shows which one never ends.

usage: python -I build_gla04_win.py [--maps <Maps folder>] [--tag]
"""
import argparse
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import mapcopy, play_as, sentry_win  # noqa: E402

BACKUP = "Maps_backup_2026-12-26_gla04_map_ini"
UDR = "GLA04 Chaos Stealth Ver2"
FOLDERS = (UDR, "GLA04 Chaos Demolition", "GLA04 Chaos Toxin", "GLA04 Chaos Salvage")
TAG = " (PROBLEM)"


def install(maps, backup=BACKUP):
    """Add the block to every folder of FOLDERS in maps; returns the names changed (none on a second run)."""
    keep = os.path.join(os.path.dirname(os.path.normpath(os.path.abspath(maps))), backup)
    plan = []
    for name in FOLDERS:   # everything is read and checked before anything is written
        folder = os.path.join(maps, name)
        if os.path.isdir(folder):
            text = mapcopy.read_map_ini(folder)
            new = sentry_win.add(text)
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


def tag(maps):
    """Write udr's map, without our block, as "<UDR> (PROBLEM)" in maps; returns the folder, or None when it is there."""
    src, dst = os.path.join(maps, UDR), os.path.join(maps, UDR + TAG)
    if os.path.exists(dst):
        return None
    os.makedirs(dst)
    for fn in sorted(os.listdir(src)):
        stem, ext = os.path.splitext(fn)
        out = os.path.join(dst, (UDR + TAG + ext) if stem.lower() == UDR.lower() else fn)
        if fn.lower() == "map.ini":
            text = mapcopy.read_map_ini(src)
            with open(out, "w", encoding="latin-1", newline="") as f:
                f.write(text.replace(sentry_win.block(text), ""))
        else:
            shutil.copyfile(os.path.join(src, fn), out)
    return dst


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--maps", default=play_as.MAPS_DIR)
    ap.add_argument("--tag", action="store_true")
    args = ap.parse_args(argv)
    if args.tag:
        print("tagged" if tag(args.maps) else "already tagged", UDR + TAG)
    done = install(args.maps)
    for name in done:
        print("fixed", name)
    print(f"{len(done)} changed in {args.maps}" + (f"; the old map.ini files are in {BACKUP} next to it" if done else ""))


if __name__ == "__main__":
    main()
