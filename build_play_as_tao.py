"""Copies of udr's China Chaos Tank missions where the player is Tao, the Nuke General, instead of Kwai (Tank General).

Each copy "China0N Chaos Tank - Tao" in the user's Maps folder gets:
- the player's side switched to FactionChinaNukeGeneral (Tao's rank tree, side bar and general powers);
- every Kwai thing on the map turned into Tao's, whoever owns it: placed objects, team unit lists and script
  parameters. Tank_X becomes Nuke_X, or a stand-in where Tao has no twin;
- the rank-power names in the player's science locks and grants switched to Tao's;
- (build part) a map.ini block that makes Tao's side-bar powers work, and on China10 the opinion drain switched off;
- on China09, udr's spy-post carpet bomb moved to Kwai's carpet bomb, so it does not take over Tao's side-bar button.
The build stops when a copy would give the player a side-bar clash Kwai did not have (new_clashes).

udr's own folders are only read. See docs/play-as-tao.md.

usage: python -I build_play_as_tao.py [--maps <Maps folder>]
For each (source, copy) in COPIES: reads Maps\\<source>\\ and writes Maps\\<copy>\\ (map, preview, wave file,
map.ini), which the game lists under the folder's name after its next start.
"""
import argparse
import collections
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import build_china10_no_drain as no_drain  # noqa: E402
import build_lend_lease_fix as lend_lease  # noqa: E402
from tools import cameo_names, mapcopy, mapfile, mapswap  # noqa: E402

MAPS_DIR = lend_lease.MAPS_DIR
SOURCES = tuple(f"China{n:02d} Chaos Tank" for n in range(1, 13))
SUFFIX = " - Tao"
COPIES = tuple((src, src + SUFFIX) for src in SOURCES)

KWAI = "FactionChinaTankGeneral"
TAO = "FactionChinaNukeGeneral"

# Kwai things Tao has no Nuke_ twin of (docs/superpowers/specs/2026-12-09-play-as-tao-design.md)
STAND_INS = {
    "Tank_ChinaTankOriginalEmperor": "Nuke_ChinaTankOverlord",       # Emperor Overlord
    "Tank_ChinaTankEmperor": "Nuke_ChinaTankOverlord",               # Object 279
    "Tank_ChinaTankWarMaster": "Nuke_ChinaTankDevastator",           # War Master
    "Tank_ChinaSentryTower": "Nuke_ChinaGattlingCannon",             # Ramjet Turret
    "Tank_Command_UpgradeChinaNuclearTanks": "Command_UpgradeChinaFusionReactors",
    "Tank_Command_UpgradeChinaUraniumShells": "Command_UpgradeChinaWGUraniumShells",
}
LEFTOVERS = {"Tank_ChinaIndustrialPlant"}  # a civilian building in China06; Tao has none
# Kwai's rank powers whose Tao version has another name; only in the player's science lines. Each must be on
# Kwai's promotion screen: udr's locks on a power Kwai can't buy (like SCIENCE_ArtilleryTraining) did nothing in his
# missions, and the user's call (2026-12-09, "picked 2 bro") is that they do nothing for Tao either.
SCIENCES = {
    "SCIENCE_ArtilleryBarrage1": "Nuke_SCIENCE_ArtilleryBarrage1",
    "SCIENCE_ArtilleryBarrage2": "Nuke_SCIENCE_ArtilleryBarrage2",
    "SCIENCE_ArtilleryBarrage3": "Nuke_SCIENCE_ArtilleryBarrage3",
    "SCIENCE_ChinaCarpetBomb": "Nuke_SCIENCE_ChinaCarpetBomb",
}
SCIENCE_ACTIONS = {"PLAYER_SCIENCE_AVAILABILITY", "PLAYER_GRANT_SCIENCE", "PLAYER_ACQUIRED_SCIENCE"}
# For the same reason, a player lock on a power Kwai can't buy but Tao can (Cash Hack, Emergency Repair, Cluster
# Mines, Neutron Mines) is set to this availability. Grants stay: they are udr's gifts.
UNLOCKED = "Available"
NAME_KINDS = ("Object", "CommandButton", "Science", "Upgrade", "CommandSet")
# udr's scripts put the two upgrade buttons on the power plant at these slots
POWER_PLANT = "Nuke_ChinaPowerPlant"
UPGRADE_SLOTS = (7, 9)

# The side bar picks the building that fires a power by the power's type (docs/lend-lease-fix.md). Each map gives the
# player a plain China Command Center whose powers at these tags share a type with Tao's side-bar powers, so the
# copy's map.ini removes them from it.
CC = "ChinaCommandCenter"
TAO_CC = "Nuke_ChinaCommandCenter"
SIDE_BAR = "Nuke_SpecialPowerShortcutChina"  # FactionChinaNukeGeneral's SpecialPowerShortcutCommandSet
CC_TAGS = {"ModuleTag_17": "SuperweaponArtilleryBarrage",
           "ModuleTag_22": "Early_SuperweaponChinaCarpetBomb",
           "ModuleTag_28": "SuperweaponNapalmStrike"}
EXPECTED_CLASHES = [("Nuke_SuperweaponArtilleryBarrage", CC, "SuperweaponArtilleryBarrage"),
                    ("Nuke_SuperweaponChinaCarpetBomb", CC, "Early_SuperweaponChinaCarpetBomb"),
                    ("SuperweaponNukeStrike", CC, "SuperweaponNapalmStrike")]
FIX = ("; Play as Tao (build_play_as_tao.py): the plain China Command Center loses the powers that share a type with "
       "Tao's side-bar Artillery Barrage, Carpet Bomb and Nuke Strike",
       f"Object {CC}",
       *(f"  RemoveModule {tag}" for tag in CC_TAGS),
       "End")
DRAIN = {"China10 Chaos Tank"}  # copies that also get the opinion drain switched off (the user's 2026-12-07 call)
# udr's map.ini can give a building a power of its own, and his scripts can hand that building to the player (China09:
# the spy posts' carpet bomb). A power whose type a Tao side-bar power of another name has makes that button pick the
# building and go dead (docs/lend-lease-fix.md), so the copy moves the gift to Kwai's power of the same kind, a type no
# button on Tao's side bar has: the gift works as it did for Kwai, apart from Tao's own power.
# {udr's power: (Kwai's power, {udr's science and button names: Kwai's})}; the names change in the player's script
# lines and in lines that start with the name (COMMANDBAR_ADD_BUTTON_OBJECTTYPE_SLOT).
GIFTS = {"Early_SuperweaponChinaCarpetBomb": ("SuperweaponChinaCarpetBomb",
                                              {"Early_SCIENCE_ChinaCarpetBomb": "SCIENCE_ChinaCarpetBomb",
                                               "Early_Command_ChinaCarpetBomb": "Command_ChinaCarpetBomb"})}
# script actions that hand a team or a named object to a player: (action, its params: what, to whom)
HAND_OVERS = {"TEAM_TRANSFER_TO_PLAYER": "team", "NAMED_TRANSFER_OWNERSHIP_PLAYER": "name"}
KIND_ORDER = ("faction", "object", "team_unit", "param", "science", "unlock", "gift")

_STAND_INS = {k.lower(): v for k, v in STAND_INS.items()}
_LEFTOVERS = {k.lower() for k in LEFTOVERS}
_SCIENCES = {k.lower(): v for k, v in SCIENCES.items()}


class TaoMismatch(Exception):
    """The map or the installed Chaos is not what this build was written for."""


def canonical(chaos, name):
    """Chaos's exact spelling of name (any case) as an Object, CommandButton, Science, Upgrade or CommandSet."""
    low = name.lower()
    for kind in NAME_KINDS:
        block = chaos.ini.get(kind, {}).get(low)
        if block:
            return block["name"]
    return None


def _respace(raw, name):
    """name with raw's leading and trailing whitespace around it."""
    core = raw.strip()
    start = raw.index(core) if core else 0
    return raw[:start] + name + raw[start + len(core):]


def tao_name(chaos, raw):
    """Tao's name for a Kwai string (Tank_...), whitespace kept; None for a leftover Tao has no version of."""
    core = raw.strip()
    if not core.lower().startswith("tank_"):
        raise ValueError(f"not a Kwai name: {raw!r}")
    name = canonical(chaos, core)
    if name is None:
        raise TaoMismatch(f"{core!r} is not a name in the installed Chaos")
    if name.lower() in _LEFTOVERS:
        return None
    target = _STAND_INS.get(name.lower()) or canonical(chaos, "Nuke_" + name[len("Tank_"):])
    if target is None:
        raise TaoMismatch(f"{name} has no Nuke_ twin and no stand-in")
    return _respace(raw, target)


def player_side(buf):
    """The name of the one side whose faction is Kwai's."""
    refs = [r for r in mapswap.string_refs(buf) if r.kind == "faction"]
    if any(r.value.strip().lower() == TAO.lower() for r in refs):
        raise TaoMismatch(f"the map already has a {TAO} side: already swapped")
    kwai = [r.owner for r in refs if r.value.strip().lower() == KWAI.lower()]
    if len(kwai) != 1:
        raise TaoMismatch(f"expected one {KWAI} side, found {len(kwai) or 'none'}: {kwai}")
    return kwai[0]


def promotion_sciences(chaos, faction):
    """The sciences on a general's promotion screen: every button of its PurchaseScienceCommandSetRank1/3/8."""
    pt = chaos.ini["PlayerTemplate"].get(faction.lower())
    if not pt:
        raise TaoMismatch(f"no PlayerTemplate {faction} in the installed Chaos")
    out = set()
    for key, cs_name in cameo_names._fields(pt["lines"]):
        if not key.startswith("PurchaseScienceCommandSet"):
            continue
        cs = chaos.ini["CommandSet"].get(cs_name.lower())
        if not cs:
            raise TaoMismatch(f"{faction}'s {key} {cs_name} is not in the installed Chaos")
        for _slot, button in cameo_names._fields(cs["lines"]):
            if button:
                out.update((cameo_names._first(chaos.ini["CommandButton"], button.split()[0], "Science") or "").split())
    return out


def _unlocks(chaos, buf, player):
    """{string offset: "Available"} for the player's locks on a power Kwai can't buy but Tao can."""
    kwai = {s.lower() for s in promotion_sciences(chaos, KWAI)}
    own = {s.lower() for s in promotion_sciences(chaos, TAO)}
    out = {}
    for s in mapfile.iter_scripts(buf):
        for a in s.actions + s.else_actions:
            if a.name != "PLAYER_SCIENCE_AVAILABILITY" or len(a.params) < 3 or a.params[0].str_value != player:
                continue
            science, avail = a.params[1].str_value.strip().lower(), a.params[2]
            if science not in kwai and science in own and avail.str_value.strip().lower() != UNLOCKED.lower():
                out[avail.int_offset + 8] = _respace(avail.str_value, UNLOCKED)
    return out


def map_gifts(text):
    """The GIFTS powers a map.ini (None: none) gives a building, in GIFTS order."""
    given = {p.lower() for mods in lend_lease.map_ini_powers(text).values() for _tag, p in mods}
    return [g for g in GIFTS if g.lower() in given]


def swap_edits(chaos, buf, gifts=()):
    """({string offset: new value}, [(kind, old, new)]) for every Kwai string in the map. A science name in the
    player's science lines is listed with kind "science", a lock set to Available with kind "unlock", and a name of
    one of `gifts` (map_gifts of the map.ini) with kind "gift"."""
    player = player_side(buf)
    unlocks = _unlocks(chaos, buf, player)
    names = {k.lower(): v for g in gifts for k, v in GIFTS[g][1].items()}
    edits, changes = {}, []
    for r in mapswap.string_refs(buf):
        core, kind, new = r.value.strip(), r.kind, None
        if r.offset in unlocks:
            kind, new = "unlock", unlocks[r.offset]
        elif r.kind == "faction":
            if r.owner == player:
                new = _respace(r.value, TAO)
        elif core.lower().startswith("tank_"):
            new = tao_name(chaos, r.value)
        elif r.kind == "param" and r.action in SCIENCE_ACTIONS and r.first == player and core.lower() in _SCIENCES:
            kind, new = "science", _respace(r.value, _SCIENCES[core.lower()])
        elif r.kind == "param" and core.lower() in names and r.first.strip() in (player, core):
            kind, new = "gift", _respace(r.value, names[core.lower()])
        if new is not None and new != r.value:
            edits[r.offset] = new
            changes.append((kind, r.value, new))
    return edits, changes


def play_as_tao(chaos, buf, gifts=()):
    """(the map with Kwai swapped for Tao, [(kind, old, new)]); gifts: map_gifts of the map's map.ini."""
    edits, changes = swap_edits(chaos, buf, gifts)
    out = mapswap.replace_strings(buf, edits)
    mapswap.check_chunks(out)
    return out, changes


def check_names(chaos):
    """Raise TaoMismatch unless every stand-in and Tao science is a Chaos name spelled exactly, and the slots udr's
    scripts put the upgrade buttons in are free on Tao's power plant."""
    for name in list(STAND_INS.values()) + list(SCIENCES.values()):
        if canonical(chaos, name) != name:
            raise TaoMismatch(f"{name} is not in the installed Chaos (found {canonical(chaos, name)!r})")
    kwai = {s.lower() for s in promotion_sciences(chaos, KWAI)}
    own = {s.lower() for s in promotion_sciences(chaos, TAO)}
    for old, new in SCIENCES.items():
        if old.lower() not in kwai or new.lower() not in own:
            raise TaoMismatch(f"{old} -> {new}: renames are only for a power on Kwai's promotion screen whose Tao "
                              f"version is on Tao's")
    cs_name = cameo_names._first(chaos.ini["Object"], POWER_PLANT, "CommandSet")
    cs = chaos.ini["CommandSet"].get((cs_name or "").lower())
    if not cs:
        raise TaoMismatch(f"{POWER_PLANT} has no CommandSet ({cs_name!r})")
    used = {k.strip() for k, v in cameo_names._fields(cs["lines"]) if v}
    taken = [s for s in UPGRADE_SLOTS if str(s) in used]
    if taken:
        raise TaoMismatch(f"{cs_name} slots {taken} are taken: udr's upgrade buttons go there")


def _move_gifts(text):
    """text with each map_gifts power line pointing at Kwai's power instead, a comment naming udr's at its end."""
    for gift in map_gifts(text):
        kwai = GIFTS[gift][0]
        text = re.sub(rf"(?im)^([ \t]*SpecialPowerTemplate[ \t]*=[ \t]*)({re.escape(gift)})(?!\w)([^\r\n]*)",
                      lambda m: f"{m.group(1)}{kwai}{m.group(3).rstrip()} ; Play as Tao: was {m.group(2)}", text)
        if gift in map_gifts(text):
            raise ValueError(f"map.ini gives {gift} in a line this build cannot move")
    return text


def fix_map_ini(text):
    """map.ini text (None: the map has none) with the side-bar block added at the end and udr's gifts moved to Kwai's
    powers (GIFTS), keeping the file's line endings. Raises ValueError when a ChinaCommandCenter block already names
    one of the tags (already fixed, or changed so a RemoveModule would not find the tag and the map would fail to
    load), and TaoMismatch when the text names a Kwai thing outside a comment."""
    text = text or ""
    for name, lines in lend_lease._object_blocks(text):
        if name.lower() == CC.lower():
            named = sorted({t for t in CC_TAGS for line in lines if re.search(rf"\b{t}\b", line, re.I)})
            if named:
                raise ValueError(f"map.ini already changes {CC} {named}")
    kwai = sorted({m.group(0) for line in text.splitlines()
                   for m in re.finditer(r"\bTank_\w+", lend_lease._code(line), re.I)})
    if kwai:
        raise TaoMismatch(f"map.ini names Kwai things: {kwai}")
    text = _move_gifts(text)
    nl = "\n" if "\n" in text and "\r\n" not in text else "\r\n"
    block = nl.join(FIX) + nl
    if not text:
        return block
    return text + ("" if text.endswith("\n") else nl) + nl + block


def check_gifts(chaos):
    """Raise TaoMismatch unless every GIFTS move is still needed and right: udr's power shares a type with a power on
    Tao's side bar, Kwai's power has a type none there has, and the names move udr's science and buttons to Kwai's."""
    bar = {lend_lease.power_type(chaos, p) for p in lend_lease.side_bar_powers(chaos, SIDE_BAR)}
    sp, cb = chaos.ini["SpecialPower"], chaos.ini["CommandButton"]
    for old, (new, names) in GIFTS.items():
        if lend_lease.power_type(chaos, old) not in bar:
            raise TaoMismatch(f"{old} no longer shares a type with a power on Tao's side bar: the move is not needed")
        if sp.get(new.lower(), {}).get("name") != new or lend_lease.power_type(chaos, new) in bar:
            raise TaoMismatch(f"{old} -> {new}: Kwai's power must be a Chaos power whose type no Tao side-bar power has")
        science = cameo_names._first(sp, old, "RequiredScience")
        if names.get(science) != cameo_names._first(sp, new, "RequiredScience"):
            raise TaoMismatch(f"{old} -> {new}: the names must move its science {science} to {new}'s")
        buttons = {k: v for k, v in names.items() if k != science}
        if not buttons or any(cameo_names._first(cb, k, "SpecialPower") != old
                              or cameo_names._first(cb, v, "SpecialPower") != new for k, v in buttons.items()):
            raise TaoMismatch(f"{old} -> {new}: the other names must be buttons of the two powers: {buttons}")
        for name in names.values():
            if canonical(chaos, name) != name:
                raise TaoMismatch(f"{name} is not in the installed Chaos (found {canonical(chaos, name)!r})")


def check_chaos(chaos):
    """Raise TaoMismatch unless the installed Chaos still looks the way this build was written for: the names exist,
    the plain Command Center holds the three powers at the three tags, those are Tao's only side-bar clashes, and the
    GIFTS moves are right."""
    check_names(chaos)
    check_gifts(chaos)
    mods = lend_lease.power_modules(chaos, CC)
    for tag, power in CC_TAGS.items():
        held = [p for t, p in mods if (t or "").lower() == tag.lower()]
        if held != [power]:
            raise TaoMismatch(f"{CC} {tag} holds {held}, not [{power}]: RemoveModule would take the wrong module")
    both = [CC, TAO_CC]
    clashes = lend_lease.side_bar_clashes(chaos, both, side_bar=SIDE_BAR)
    if clashes != EXPECTED_CLASHES:
        raise TaoMismatch(f"Tao's side-bar clashes changed: {clashes}")
    left = lend_lease.side_bar_clashes(chaos, both, removed={CC: set(CC_TAGS)}, side_bar=SIDE_BAR)
    if left:
        raise TaoMismatch(f"side-bar clashes left after the fix: {left}")


def _ini_lines(text, key):
    """[(object, words after "key")] of a map.ini's Object blocks (comments cut off); key is matched in any case."""
    out = []
    for name, lines in lend_lease._object_blocks(text):
        for line in lines:
            k, eq, value = line.partition("=")
            words = (value if eq else line).split()
            if eq and k.strip().lower() == key.lower():
                out.append((name, words))
            elif not eq and words and words[0].lower() == key.lower():
                out.append((name, words[1:]))
    return out


def _capturable(chaos, obj, ini_kinds):
    """Whether obj has KindOf CAPTURABLE after a map.ini's KindOf lines for it (a "+X"/"-X" line changes Chaos's
    flags, any other line replaces them)."""
    words = set((cameo_names._first(chaos.ini["Object"], obj, "KindOf") or "").upper().split())
    for name, line in ini_kinds:
        if name.lower() != obj.lower():
            continue
        if line and line[0][0] not in "+-":
            words = set()
        for w in line:
            (words.discard if w.startswith("-") else words.add)(w.lstrip("+-").upper())
    return "CAPTURABLE" in words


def may_own(chaos, buf, ini, side):
    """Templates of what a side can come to own on a map besides its own builds: objects placed on its teams, objects
    and team units a script hands to it (HAND_OVERS), and placed objects it can capture (KindOf CAPTURABLE, with the
    map.ini's changes)."""
    given = {"team": set(), "name": set()}
    for s in mapfile.iter_scripts(buf):
        for a in s.actions + s.else_actions:
            if a.name in HAND_OVERS and len(a.params) > 1 and a.params[1].str_value == side:
                given[HAND_OVERS[a.name]].add(a.params[0].str_value)
    owners, kinds = mapfile.team_owners(buf), _ini_lines(ini, "KindOf")
    placed = mapfile.placed(buf)
    out = {o.template for o in placed
           if owners.get(o.team, o.team) == side or o.team in given["team"] or o.name in given["name"]}
    out |= {t for t in {o.template for o in placed} - out if _capturable(chaos, t, kinds)}
    teams = mapfile.teams(buf)
    for team in given["team"]:
        out |= {v.strip() for k, v in teams.get(team, {}).items() if k in mapswap.TEAM_UNITS and v.strip()}
    return out


def new_clashes(chaos, before, before_ini, after, after_ini):
    """[(Tao's side-bar power, object, the other power it would fire)] for each side-bar clash the copy gives the player
    that udr's map did not give Kwai (the same object with a power of the same type), over everything the player can
    come to own (may_own) and its own Command Center."""
    player = player_side(before)

    def clashes(buf, ini, cc, side_bar):
        removed = {}
        for name, words in _ini_lines(ini, "RemoveModule"):
            removed.setdefault(name, set()).update(words[:1])
        return lend_lease.side_bar_clashes(chaos, may_own(chaos, buf, ini, player) | {cc}, removed,
                                           lend_lease.map_ini_powers(ini), side_bar)

    had = {(obj.lower(), lend_lease.power_type(chaos, other))
           for _p, obj, other in clashes(before, before_ini, lend_lease.TANK_CC, lend_lease.SIDE_BAR)}
    return [c for c in clashes(after, after_ini, TAO_CC, SIDE_BAR)
            if (c[1].lower(), lend_lease.power_type(chaos, c[2])) not in had]


def build(maps, src_name, out_name, chaos):
    """Write Maps\\<out_name>\\ from Maps\\<src_name>\\ and return its path."""
    src = os.path.join(maps, src_name)
    with open(os.path.join(src, src_name + ".map"), "rb") as f:
        buf = mapfile.decompress_map(f.read())
    lines = []
    if src_name in DRAIN:
        buf, drained = no_drain.stop_drain(buf)
        lines.append(f"opinion drain off: {len(drained)} scripts")
    src_ini = mapcopy.read_map_ini(src)
    gifts = map_gifts(src_ini)
    new, changes = play_as_tao(chaos, buf, gifts)
    ini = fix_map_ini(src_ini)
    clashes = new_clashes(chaos, buf, src_ini, new, ini)
    if clashes:
        raise TaoMismatch(f"{src_name}: the copy gives the player side-bar clashes Kwai did not have: {clashes}")
    dst = mapcopy.write_copy(maps, src_name, out_name, new, ini)   # uncompressed CkMp; the game reads both kinds
    counts = collections.Counter(kind for kind, _old, _new in changes)
    lines.append(", ".join(f"{counts[k]} {k}" for k in KIND_ORDER if counts[k]) + " strings swapped")
    lines.append(f"map.ini: {CC} without {', '.join(CC_TAGS)}")
    lines += [f"map.ini: {g} moved to {GIFTS[g][0]}" for g in gifts]
    for line in lines:
        print(" -", line)
    print("wrote", dst)
    return dst


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--maps", default=MAPS_DIR)
    args = ap.parse_args(argv)
    missing = [s for s, _o in COPIES if not os.path.exists(os.path.join(args.maps, s, s + ".map"))]
    if missing:
        raise SystemExit(f"source maps not found in {args.maps}: {missing}")
    chaos = lend_lease.load_chaos()
    check_chaos(chaos)
    for src_name, out_name in COPIES:
        build(args.maps, src_name, out_name, chaos)


if __name__ == "__main__":
    main()
