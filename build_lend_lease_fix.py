"""Copies of udr's China Chaos Tank missions where Lend Lease Artillery works from the side bar (the user's call,
2026-12-08: "fixed the copies bro", after "lend lease artillery ... has no cooldown animation and can be clicked but
cant deploy").

Why the side-bar button is dead in the originals: Zero Hour's side bar picks the building that fires a power by the
power's type, not by the power itself (Player::findMostReadyShortcutSpecialPowerOfType). Chaos gives Lend Lease
Artillery (SuperweaponV4Paradrop) the type SPECIAL_CLUSTER_MINES, and each of these maps gives the player a plain
China Command Center (hidden off the map edge; on China12 a visible one) whose Cluster Mines (ModuleTag_18,
SuperweaponClusterMines) has that type too. When the side bar picks that building it finds no Lend Lease in it, so the
button shows no clock (ControlBar::getCommandAvailability) and the target click is refused
(ActionManager::canDoSpecialPowerAtLocation).

The copy's map.ini removes ModuleTag_18 from ChinaCommandCenter on that map only, so the side bar can only pick the
Tank Command Center. Nobody loses a power they could use: on these maps every plain China Command Center is the
player's (and the Tank General cannot buy Cluster Mines; where a script grants it, the building is off the map) or
China03's intro prop that blows up. Chaos itself is not touched, so AI Kwai still drops V4s at his own base entrances
everywhere else.

China04, 06 and 08 hide the Lend Lease science, so they get no copy. China10's fix rides on its "No Opinion Drain"
copy (build_china10_no_drain.py), the copy the user plays.

China01's copy also gets the Tao copy's spare intro nuke truck (play_as.truck_fallback, docs/play-as-tao.md "China01's
nuke truck"): on Vanguard udr's truck dies before its blast area and the intro stops on its last shot (the user,
2026-12-22: "on kwai map lend lease fix mission 1 it stuck too, please fix like tao map"). That copy's map is written
uncompressed with 4 more scripts; every other copy keeps udr's map byte for byte.

usage: python -I build_lend_lease_fix.py [--maps <Maps folder>]
For each (source, copy) in COPIES: reads udr's folder (only read) and writes Maps\\<copy>\\ (map, preview, wave file,
map.ini), which the game lists under the folder's name after its next start. The copies have udr's own names since
2026-12-23 (the user: "rename the kwai map no lend lease fix bro"; before, "<name> - Lend Lease Fix"), so udr's folders
must be in the backup next to Maps (mapcopy.BACKUPS); one still in Maps stops the build (mapcopy.SourceInTheWay).
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import cameo_names, mapcopy, mapfile  # noqa: E402

MAPS_DIR = os.path.join(os.path.expanduser("~"), "Documents", "Command and Conquer Generals Zero Hour Data", "Maps")
GAME_DIR = r"C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
CHAOS_DIR = os.path.join(GAME_DIR, "GLM", "Shockwave Chaos Mod", "49")

COPIES = tuple((src, src) for src in (f"China{n:02d} Chaos Tank" for n in (1, 2, 3, 5, 7, 9, 11, 12)))

CC, TANK_CC, TAG = "ChinaCommandCenter", "Tank_ChinaCommandCenter", "ModuleTag_18"
LEND_LEASE, CLUSTER_MINES = "SuperweaponV4Paradrop", "SuperweaponClusterMines"
SIDE_BAR = "Tank_SpecialPowerShortcutChina"           # FactionChinaTankGeneral's SpecialPowerShortcutCommandSet
FIX = ("; Lend Lease Artillery side-bar fix (build_lend_lease_fix.py): the plain China Command Center loses Cluster "
       "Mines, which shares Lend Lease's power type",
       f"Object {CC}",
       f"  RemoveModule {TAG}",
       "End")
TRUCK_PREFIX = "LendLeaseFix_"   # China01's spare-truck scripts, flag, timer and truck (play_as.TruckNames)

# top-level INI blocks that end an Object block in a map.ini (module lines like "RemoveModule X" are not headers)
_TOP = {"object", "objectreskin", "childobject", "commandset", "commandbutton", "science", "specialpower", "weapon",
        "upgrade", "watertransparency", "weather", "objectcreationlist", "fxlist", "locomotor", "armor", "playertemplate",
        "mappedimage", "audioevent", "particlesystem", "rank", "cratedata", "gamedata", "aidata", "multiplayersettings"}
_BEHAVIOR = re.compile(r"^\s*Behavior\s*=\s*(\S+)\s+(\S+)", re.I)
_SP_TEMPLATE = re.compile(r"^\s*SpecialPowerTemplate\s*=\s*(\S+)", re.I)


class ChaosMismatch(Exception):
    """The installed Chaos no longer looks the way this fix was written for."""


def load_chaos(chaos_dir=CHAOS_DIR, game_dir=GAME_DIR):
    return cameo_names.Chaos(chaos_dir, game_dir)


def _code(line):
    return re.split(r";|//", line, maxsplit=1)[0].rstrip()


def _object_blocks(text):
    """(object name, code lines) for every top-level Object block of a map.ini, comments cut off."""
    name, lines = None, []
    for raw in (text or "").splitlines():
        code = _code(raw)
        words = code.split()
        if words and words[0].lower() in _TOP and "=" not in code:
            if name:
                yield name, lines
            name, lines = (words[1] if words[0].lower() == "object" and len(words) > 1 else None), []
        elif name and code.strip():
            lines.append(code)
    if name:
        yield name, lines


def map_ini_powers(text):
    """{object lower-case: [(module tag, power)]} of the power modules a map.ini adds (AddModule/ReplaceModule)."""
    out = {}
    for name, lines in _object_blocks(text):
        tag = None
        for line in lines:
            m = _BEHAVIOR.match(line)
            if m:
                tag = m.group(2)
                continue
            m = _SP_TEMPLATE.match(line)
            if m:
                out.setdefault(name.lower(), []).append((tag, m.group(1)))
    return out


def fix_map_ini(text):
    """map.ini text (None: the map has none) with the fix block added at the end, keeping the file's line endings.
    Raises ValueError when a ChinaCommandCenter block already names ModuleTag_18 (already fixed, or changed so that
    a RemoveModule would no longer find the tag and the map would fail to load)."""
    text = text or ""
    for name, lines in _object_blocks(text):
        if name.lower() == CC.lower() and any(TAG.lower() in line.lower() for line in lines):
            raise ValueError(f"map.ini already changes {CC} {TAG}")
    nl = "\n" if "\n" in text and "\r\n" not in text else "\r\n"
    block = nl.join(FIX) + nl
    if not text:
        return block
    return text + ("" if text.endswith("\n") else nl) + nl + block


def power_type(chaos, power):
    return cameo_names._first(chaos.ini["SpecialPower"], power, "Enum")


def power_modules(chaos, obj, removed=None, extra=None, depth=0):
    """[(module tag, power)] of an object's special power modules in module order, the order the side bar searches
    them (Object::findSpecialPowerModuleInterface takes the first of a type). removed: {object: {tags}} a map.ini
    takes away; extra: map_ini_powers() of the map, added at the end like AddModule does."""
    b = chaos.ini["Object"].get(obj.lower())
    if not b:
        return []
    out = power_modules(chaos, b["parent"], removed, extra, depth + 1) if b["parent"] and depth < 5 else []
    tag = None
    for line in b["lines"]:
        m = _BEHAVIOR.match(line)
        if m:
            # SpecialPowerModules are OCLSpecialPower, CashHackSpecialPower, FireWeaponPower, ... and SpecialAbility;
            # SpecialAbilityUpdate or SpecialPowerCompletionDie also name a power but are not one
            module, tag = m.group(1), m.group(2)
            tag = tag if module.endswith("Power") or module == "SpecialAbility" else None
            continue
        m = _SP_TEMPLATE.match(line)
        if m and tag:
            out.append((tag, m.group(1)))
    out += (extra or {}).get(obj.lower(), [])
    gone = {t.lower() for k, tags in (removed or {}).items() if k.lower() == obj.lower() for t in tags}
    return [(t, p) for t, p in out if (t or "").lower() not in gone]


def side_bar_powers(chaos, side_bar=SIDE_BAR):
    """The powers on a general's side bar (the Tank General's by default), in button order."""
    cs = chaos.ini["CommandSet"][side_bar.lower()]
    buttons = [v.split()[0] for _k, v in cameo_names._fields(cs["lines"]) if v]
    return [p for p in (cameo_names._first(chaos.ini["CommandButton"], b, "SpecialPower") for b in buttons) if p]


def side_bar_clashes(chaos, objects, removed=None, extra=None, side_bar=SIDE_BAR):
    """[(side-bar power, object, the other power it would fire)] for each object the side bar could pick for a power
    (it owns a power of that type) whose first power of that type is a different one."""
    out = []
    for p in side_bar_powers(chaos, side_bar):
        t = power_type(chaos, p)
        for obj in sorted(objects):
            first = next((q for _tag, q in power_modules(chaos, obj, removed, extra) if power_type(chaos, q) == t), None)
            if first and first.lower() != p.lower():
                out.append((p, obj, first))
    return out


def check_chaos(chaos):
    """Raise ChaosMismatch unless the installed Chaos still has the clash this fix removes, and only that one."""
    tags = [t for t, _p in power_modules(chaos, CC) if t.lower() == TAG.lower()]
    if dict(power_modules(chaos, CC)).get(TAG) != CLUSTER_MINES or len(tags) != 1:
        raise ChaosMismatch(f"{CC} {TAG} is not {CLUSTER_MINES} any more: RemoveModule would take the wrong module")
    if power_type(chaos, LEND_LEASE) != power_type(chaos, CLUSTER_MINES):
        raise ChaosMismatch(f"{LEND_LEASE} no longer shares {CLUSTER_MINES}'s type: the fix is not needed")
    both = [CC, TANK_CC]
    if side_bar_clashes(chaos, both) != [(LEND_LEASE, CC, CLUSTER_MINES)]:
        raise ChaosMismatch(f"side-bar clashes changed: {side_bar_clashes(chaos, both)}")
    left = side_bar_clashes(chaos, both, removed={CC: {TAG}})
    if left:
        raise ChaosMismatch(f"side-bar clashes left after the fix: {left}")


def truck_names():
    """play_as.TruckNames for TRUCK_PREFIX. play_as imports this module, so it is imported here, not at the top."""
    from tools import play_as
    return play_as.TruckNames(TRUCK_PREFIX)


def build(maps, src_name, out_name):
    from tools import play_as   # (see truck_names)
    src = mapcopy.source_folder(maps, src_name)
    new_map = None
    if src_name in play_as.TRUCK_MAPS:
        with open(os.path.join(src, src_name + ".map"), "rb") as f:
            new_map = play_as.truck_fallback(truck_names(), mapfile.decompress_map(f.read()))
    dst = mapcopy.write_copy(maps, src_name, out_name, new_map, fix_map_ini(mapcopy.read_map_ini(src)))
    if new_map is not None:
        print(f" - intro: spare nuke truck ({len(truck_names().truck_scripts)} scripts)")
    print(f" - map.ini: {CC} without {TAG} (Cluster Mines)")
    print("wrote", dst)
    return dst


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--maps", default=MAPS_DIR)
    args = ap.parse_args(argv)
    check_chaos(load_chaos())
    for src_name, out_name in COPIES:
        build(args.maps, src_name, out_name)


if __name__ == "__main__":
    main()
