"""What udr changed on each of his maps, compared with the MD_ map it is built on (the udr diff, 2026-12-15).

    python -I build_udr_diff.py                      # every udr map -> dist\\udr-diff\\<map>.md + index.md
    python -I build_udr_diff.py --a <base> --b <map>  # any two map folders (e.g. one of our copies vs its udr source)

udr's per-general maps (China Chaos Tank, China Chaos Artillery, GLA Chaos Stealth Ver2, USA Chaos Laser) are each
built on a map of the older MD_ pack (the original EA campaign for Chaos, plain factions): same terrain and waypoints,
every base script kept. Only reads maps. The reports list udr's map content, so they stay in git-ignored dist\\.
Folders are looked up in the backup with udr's China Chaos Tank originals (Maps has our copies under those names), then
in Maps, then in the two backups the user moved the MD_ maps to (docs/udr-diff.md).
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import map_diff, mapcopy, mapfile  # noqa: E402

DATA = os.path.join(os.path.expanduser("~"), "Documents", "Command and Conquer Generals Zero Hour Data")
SEARCH = mapcopy.BACKUPS + ("Maps",) + ("Maps_backup_2026-12-15_md_pack", "Maps_backup_2026-11-25_old_udr_USA01-07")
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dist", "udr-diff")
MIN_OVERLAP = 0.9  # waypoint names two maps of the same mission share (udr's: 98-100% of his base's)

_UDR = re.compile(r"^(China|GLA|USA) ?(\d\d) Chaos ")
_BASE = {"China": "MD_CHI", "GLA": "MD_GLA", "USA": "MD_USA"}
_OURS = re.compile(r" Chaos (Nuke|Infantry|Demolition|Toxin|Air Force|Super Weapon|Armor|Salvage)$"
                   r"| - (Tao|Infantry|Demolition|Lend Lease Fix|No Opinion Drain|Soft|Warned)$")


class UdrDiffMismatch(Exception):
    """A map or base folder is missing, or two maps are not the same mission."""


def base_name(udr):
    """The MD_ folder udr's map is built on: "China 04 Chaos Artillery General - ..." -> "MD_CHI04"."""
    m = _UDR.match(udr)
    if not m:
        raise UdrDiffMismatch(f"{udr!r} is not named like udr's maps")
    return _BASE[m.group(1)] + m.group(2)


def is_ours(name):
    """One of our changed copies (play-as sets, Lend Lease Fix, No Opinion Drain, Soft, Warned), not udr's map."""
    return bool(_OURS.search(name))


def pairs(maps_dir):
    """[(udr map, its MD_ base)] for every udr map folder in maps_dir or in a backup next to it the user moved udr's
    originals to (mapcopy.BACKUPS), sorted by name."""
    top = os.path.dirname(os.path.normpath(os.path.abspath(maps_dir)))
    roots = [maps_dir] + [os.path.join(top, b) for b in mapcopy.BACKUPS]
    names = {n for r in roots if os.path.isdir(r) for n in os.listdir(r) if os.path.isdir(os.path.join(r, n))}
    return sorted(((n, base_name(n)) for n in names if _UDR.match(n) and not is_ours(n)), key=lambda p: p[0].lower())


def find_folder(name):
    """The first SEARCH folder (under DATA) that holds a map folder `name`."""
    for top in SEARCH:
        path = os.path.join(DATA, top, name)
        if os.path.isdir(path):
            return path
    raise UdrDiffMismatch(f"no map folder {name!r} in {', '.join(SEARCH)} under {DATA}")


def load(folder):
    """(decompressed map, map.ini text or None): the .map named after the folder, else its only .map."""
    name = os.path.basename(folder)
    maps = [f for f in os.listdir(folder) if f.lower().endswith(".map")]
    own = [f for f in maps if f[:-4].lower() == name.lower()]
    if not own and len(maps) != 1:
        raise UdrDiffMismatch(f"{folder}: no {name}.map and {len(maps)} other .map files")
    with open(os.path.join(folder, (own or maps)[0]), "rb") as f:
        buf = mapfile.decompress_map(f.read())
    return buf, mapcopy.read_map_ini(folder)


def diff_pair(udr, base):
    """{section: Changes} from map folder `base` to map folder `udr`; refuses two maps of different missions."""
    (ubuf, uini), (bbuf, bini) = load(find_folder(udr)), load(find_folder(base))
    uw, bw = set(mapfile.waypoints(ubuf)), set(mapfile.waypoints(bbuf))
    overlap = len(uw & bw) / max(1, len(uw | bw))
    if overlap < MIN_OVERLAP:
        raise UdrDiffMismatch(f"{udr} and {base} share {overlap:.0%} of their waypoint names: not the same mission")
    return map_diff.compare(map_diff.dump(bbuf, bini), map_diff.dump(ubuf, uini))


def index_line(udr, base, changes):
    s, o = changes["scripts"], changes["objects"]
    return (f"{udr} vs {base}: scripts +{len(s.added)} -{len(s.removed)} ~{len(s.changed)}; "
            f"sides ~{len(changes['sides'].changed)}; objects +{len(o.added)} -{len(o.removed)} ~{len(o.changed)}")


def write_reports(out_dir, names=None):
    """Write <udr map>.md for each udr map (all of them when names is None) and index.md; return the index lines."""
    todo = [(n, base_name(n)) for n in names] if names is not None else pairs(os.path.join(DATA, "Maps"))
    os.makedirs(out_dir, exist_ok=True)
    lines = []
    for udr, base in todo:
        changes = diff_pair(udr, base)
        with open(os.path.join(out_dir, udr + ".md"), "w", encoding="utf-8") as f:
            f.write(map_diff.report(changes, base, udr) + "\n")
        lines.append(index_line(udr, base, changes))
    with open(os.path.join(out_dir, "index.md"), "w", encoding="utf-8") as f:
        f.write("# udr's maps vs their MD_ bases\n\n" + "".join(f"- {ln}\n" for ln in lines))
    return lines


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--a", help="the base map folder name")
    ap.add_argument("--b", help="the newer map folder name")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(errors="replace")  # the Windows console cannot show every byte of udr's names
    if args.a or args.b:
        if not (args.a and args.b):
            ap.error("--a and --b go together")
        print(map_diff.report(diff_pair(args.b, args.a), args.a, args.b))
        return 0
    for ln in write_reports(OUT_DIR):
        print(ln)
    print(f"wrote {OUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
