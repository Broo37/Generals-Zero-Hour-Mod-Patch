"""Copies of udr's China Chaos Tank missions where the player is Tao, the Nuke General, instead of Kwai (Tank General).

Each copy "China0N Chaos Tank - Tao" in the user's Maps folder gets:
- the player's side switched to FactionChinaNukeGeneral (Tao's rank tree, side bar and general powers);
- every Kwai thing on the map turned into Tao's, whoever owns it: placed objects, team unit lists and script
  parameters. Tank_X becomes Nuke_X, or a stand-in where Tao has no twin;
- the rank-power names in the player's science locks and grants switched to Tao's;
- (build part) a map.ini block that makes Tao's side-bar powers work, and on China10 the opinion drain switched off.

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
KIND_ORDER = ("faction", "object", "team_unit", "param", "science", "unlock")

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


def swap_edits(chaos, buf):
    """({string offset: new value}, [(kind, old, new)]) for every Kwai string in the map. A science name in the
    player's science lines is listed with kind "science", a lock set to Available with kind "unlock"."""
    player = player_side(buf)
    unlocks = _unlocks(chaos, buf, player)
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
        if new is not None and new != r.value:
            edits[r.offset] = new
            changes.append((kind, r.value, new))
    return edits, changes


def play_as_tao(chaos, buf):
    """(the map with Kwai swapped for Tao, [(kind, old, new)])."""
    edits, changes = swap_edits(chaos, buf)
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


def fix_map_ini(text):
    """map.ini text (None: the map has none) with the side-bar block added at the end, keeping the file's line
    endings. Raises ValueError when a ChinaCommandCenter block already names one of the tags (already fixed, or
    changed so a RemoveModule would not find the tag and the map would fail to load), and TaoMismatch when the text
    names a Kwai thing outside a comment."""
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
    nl = "\n" if "\n" in text and "\r\n" not in text else "\r\n"
    block = nl.join(FIX) + nl
    if not text:
        return block
    return text + ("" if text.endswith("\n") else nl) + nl + block


def check_chaos(chaos):
    """Raise TaoMismatch unless the installed Chaos still looks the way this build was written for: the names exist,
    the plain Command Center holds the three powers at the three tags, and those are Tao's only side-bar clashes."""
    check_names(chaos)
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


def build(maps, src_name, out_name, chaos):
    """Write Maps\\<out_name>\\ from Maps\\<src_name>\\ and return its path."""
    src = os.path.join(maps, src_name)
    with open(os.path.join(src, src_name + ".map"), "rb") as f:
        buf = mapfile.decompress_map(f.read())
    lines = []
    if src_name in DRAIN:
        buf, drained = no_drain.stop_drain(buf)
        lines.append(f"opinion drain off: {len(drained)} scripts")
    new, changes = play_as_tao(chaos, buf)
    ini = fix_map_ini(mapcopy.read_map_ini(src))
    dst = mapcopy.write_copy(maps, src_name, out_name, new, ini)   # uncompressed CkMp; the game reads both kinds
    counts = collections.Counter(kind for kind, _old, _new in changes)
    lines.append(", ".join(f"{counts[k]} {k}" for k in KIND_ORDER if counts[k]) + " strings swapped")
    lines.append(f"map.ini: {CC} without {', '.join(CC_TAGS)}")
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
