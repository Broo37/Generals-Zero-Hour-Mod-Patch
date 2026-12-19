"""Tidy dozer menus: Tao's (Nuke_) and plain China's dozers get Kwai's two-page menu, buildings on page 1 and base
defenses on page 2, flipped with Kwai's "Chinese Base Defenses" / "Chinese Structures" buttons. Chaos v49 still
gives these two its older "Scroll down" list, which mixes three defenses into page 1 and repeats six buildings on page 2
(the user, 2026-12-19: "for me its not good ordered and mix with defenses").

The exe reads one Data\\INI\\CommandSet.ini, and the Heavy Weapons Plant add-on already ships it, so the tidy rides in
that add-on's copy (heavy_weapons_plant.command_set_ini runs tidy() on Chaos's text before its own edits); with the
add-on off, Chaos's order comes back. Kwai's switch buttons grant the same two upgrades both dozers already swap their
lists on, so no object, button or string changes. Page 1 slots 15-18 are never shown: they are the computer's list
(BuildAssistant::isPossibleToMakeUnit scans the current list's 18 slots and the computer never flips pages), so every
defense the computer builds stays there. Design: docs/superpowers/specs/2026-12-19-dozer-menu-tidy-design.md
"""
import re

from tools import cameo_names as cn


class TidyMismatch(ValueError):
    """Chaos is not as the tidy expects (a Chaos update changed these lists or buttons): nothing is written."""


# (dozer object, page 1, page 2)
PAGES = (("Nuke_ChinaVehicleDozer", "Nuke_ChinaDozerCommandSet", "Nuke_ChinaDozerCommandSet_Down"),
         ("ChinaVehicleDozer", "ChinaDozerCommandSet", "ChinaDozerCommandSet_Down"))

_N = "Nuke_Command_ConstructChina"
_C = "Command_ConstructChina"
DISARM = "Command_DisarmMinesAtPosition"
TO_DEFENSES = "Command_ChinaSwitchToBaseDefenses"
TO_STRUCTURES = "Command_ChinaSwitchToStructures"

# Chaos v49's four lists, slot by slot (the build stops when Chaos's differ)
CHAOS_BEFORE = {
    "Nuke_ChinaDozerCommandSet": {
        1: _N + "PowerPlant", 2: _N + "InternetCenter", 3: _N + "Barracks", 4: _N + "Airfield",
        5: _N + "SupplyCenter", 6: _N + "PropagandaCenter", 7: _N + "Bunker", 8: _N + "SpeakerTower",
        9: _N + "GattlingCannon", 10: _N + "NuclearMissileLauncher", 11: _N + "WarFactory", 12: _N + "CommandCenter",
        13: "Command_ChinaButtonCommandSetOneDown", 14: DISARM, 15: _N + "NuclearResearchPlant",
        16: _N + "NuclearWarBunker", 17: _N + "GunBattery", 18: _N + "NukeSite"},
    "Nuke_ChinaDozerCommandSet_Down": {
        1: _N + "InternetCenter", 2: _N + "NuclearWarBunker", 3: _N + "Airfield", 4: _N + "NuclearResearchPlant",
        5: _N + "PropagandaCenter", 6: _C + "ListeningPostTower", 7: _N + "SpeakerTower", 8: _N + "GunBattery",
        9: _N + "NuclearMissileLauncher", 10: "Tank_" + _C + "Bunker", 11: _N + "CommandCenter", 12: _N + "NukeSite",
        13: "Command_ChinaButtonCommandSetOneUp", 14: DISARM},
    "ChinaDozerCommandSet": {
        1: _C + "PowerPlant", 2: _C + "InternetCenter", 3: _C + "Barracks", 4: _C + "Airfield",
        5: _C + "SupplyCenter", 6: _C + "PropagandaCenter", 7: _C + "Bunker", 8: _C + "SpeakerTower",
        9: _C + "GattlingCannon", 10: _C + "NuclearMissileLauncher", 11: _C + "WarFactory", 12: _C + "CommandCenter",
        13: "Command_ChinaButtonCommandSetOneDown", 14: DISARM, 15: _C + "FlameTowerScriptedOnly",
        16: _C + "ListeningPostTower"},
    "ChinaDozerCommandSet_Down": {
        1: _C + "InternetCenter", 2: _C + "FlameTower", 3: _C + "Airfield", 4: _C + "ListeningPostTower",
        5: _C + "PropagandaCenter", 6: _C + "MineDispenser", 7: _C + "SpeakerTower", 8: _C + "GunBattery",
        9: _C + "NuclearMissileLauncher", 10: "Tank_" + _C + "Bunker", 11: _C + "CommandCenter",
        13: "Command_ChinaButtonCommandSetOneUp", 14: DISARM},
}

# the spec's approved layout (empty slots left out). Page 1: Kwai's slots for every building the two share; slot 12
# stays empty for the Heavy Weapons Plant; 15-18 hidden, the computer's defenses. Page 2: Kwai's / Infantry's slots
LAYOUTS = {
    "Nuke_ChinaDozerCommandSet": {
        1: _N + "PowerPlant", 2: _N + "InternetCenter", 3: _N + "Barracks", 4: _N + "Airfield",
        5: _N + "SupplyCenter", 6: _N + "PropagandaCenter", 7: _N + "WarFactory", 8: _N + "NuclearResearchPlant",
        9: _N + "CommandCenter", 10: _N + "NuclearMissileLauncher", 11: _N + "NuclearWarBunker",
        13: TO_DEFENSES, 14: DISARM,
        15: _N + "Bunker", 16: _N + "SpeakerTower", 17: _N + "GattlingCannon", 18: _N + "GunBattery"},
    "Nuke_ChinaDozerCommandSet_Down": {
        1: _N + "Bunker", 2: _N + "GattlingCannon", 3: _N + "SpeakerTower", 4: "Tank_" + _C + "Bunker",
        5: _N + "NukeSite", 6: _C + "ListeningPostTower", 7: _N + "GunBattery",
        13: TO_STRUCTURES, 14: DISARM},
    "ChinaDozerCommandSet": {
        1: _C + "PowerPlant", 2: _C + "InternetCenter", 3: _C + "Barracks", 4: _C + "Airfield",
        5: _C + "SupplyCenter", 6: _C + "PropagandaCenter", 7: _C + "WarFactory",
        9: _C + "CommandCenter", 10: _C + "NuclearMissileLauncher", 11: _C + "ListeningPostTower",
        13: TO_DEFENSES, 14: DISARM,
        15: _C + "Bunker", 16: _C + "SpeakerTower", 17: _C + "GattlingCannon", 18: _C + "FlameTowerScriptedOnly"},
    "ChinaDozerCommandSet_Down": {
        1: _C + "Bunker", 2: _C + "GattlingCannon", 3: _C + "SpeakerTower", 4: "Tank_" + _C + "Bunker",
        5: _C + "FlameTower", 6: _C + "ListeningPostTower", 7: _C + "GunBattery", 8: _C + "MineDispenser",
        13: TO_STRUCTURES, 14: DISARM},
}

# Tao's own scroll buttons give way to Kwai's switch buttons, which grant the upgrades both dozers swap lists on
SWAPS = {"Command_ChinaButtonCommandSetOneDown": TO_DEFENSES, "Command_ChinaButtonCommandSetOneUp": TO_STRUCTURES}
UPGRADES = {TO_DEFENSES: "Upgrade_GLAWorkerFakeCommandSet", TO_STRUCTURES: "Upgrade_GLAWorkerRealCommandSet"}
# what the computer can no longer build after the tidy (lower-case objects): Tao's Nuke Site, used by no script or map
DROPPED_REACH = {"Nuke_ChinaDozerCommandSet": {"nuke_chinanukesite"}}

_SLOT_LINE = re.compile(r"^\s*(\d+)\s*=\s*(\S+)\s*$")


def _code(line):
    """The line without its line end, and None when it holds a comment marker (';' or '//')."""
    body = line.rstrip("\r\n")
    return None if re.search(r";|//", body) else body


def tidy(text):
    """Chaos's CommandSet.ini text with the slot lines of the four lists replaced by LAYOUTS, written
    `f"{slot:>3}  = {button}"` with the line end of the list's first old slot line; header, End and every other byte
    unchanged. TidyMismatch when a list is missing, doubled or has no End, holds a line that is not a plain slot line
    (comment, blank) or holds other slots than CHAOS_BEFORE."""
    lines = text.splitlines(keepends=True)
    for name in LAYOUTS:
        heads = [i for i, line in enumerate(lines)
                 if re.split(r";|//", line.rstrip("\r\n"), maxsplit=1)[0].split() == ["CommandSet", name]]
        if len(heads) != 1:
            raise TidyMismatch(f"CommandSet {name}: found {len(heads)} time(s), expected 1")
        head = heads[0]
        end = next((j for j in range(head + 1, len(lines)) if lines[j].strip().lower() == "end"), None)
        if end is None:
            raise TidyMismatch(f"CommandSet {name} has no End")
        slots = {}
        for j in range(head + 1, end):
            code = _code(lines[j])
            m = _SLOT_LINE.match(code) if code is not None else None
            if not m:
                raise TidyMismatch(f"CommandSet {name}: not a plain slot line: {lines[j].rstrip()!r}")
            slots[int(m.group(1))] = m.group(2)
        if slots != CHAOS_BEFORE[name]:
            raise TidyMismatch(f"CommandSet {name}: expected Chaos v49's slots {CHAOS_BEFORE[name]}, found {slots}")
        first = lines[head + 1]
        eol = first[len(first.rstrip("\r\n")):]
        lines[head + 1:end] = [f"{slot:>3}  = {button}{eol}" for slot, button in sorted(LAYOUTS[name].items())]
    return "".join(lines)


def _button(chaos, name):
    block = chaos.ini["CommandButton"].get(name.lower())
    return dict(cn._fields(block["lines"])) if block else None


def reach(chaos, slots):
    """Lower-case objects the DOZER_CONSTRUCT buttons in `slots` (1-18) build: what a computer dozer can build."""
    out = set()
    for slot, name in slots.items():
        fields = _button(chaos, name)
        if 1 <= slot <= 18 and fields and fields.get("Command") == "DOZER_CONSTRUCT" and fields.get("Object"):
            out.add(fields["Object"].lower())
    return out


def _set_upgrades(chaos, obj):
    """[(TriggeredBy, CommandSet)] of the object's CommandSetUpgrade modules, in order."""
    block = chaos.ini["Object"].get(obj.lower())
    if not block:
        raise TidyMismatch(f"Object {obj} not found in Chaos")
    out, module = [], None
    for line in block["lines"]:
        code = line.strip()
        if re.match(r"^Behavior\s*=\s*CommandSetUpgrade\b", code):
            module = {}
        elif module is not None and code.lower() == "end":
            out.append((module.get("TriggeredBy"), module.get("CommandSet")))
            module = None
        elif module is not None and "=" in code:
            k, v = code.split("=", 1)
            module[k.strip()] = v.strip()
    return out


def check_chaos(chaos):
    """TidyMismatch unless Chaos still works the way the tidy relies on: Kwai's switch buttons grant the two upgrades,
    both dozers swap to page 2 on the first and back to page 1 on the second, every LAYOUTS button exists, what page
    1's hidden slots 15-18 build is on page 2 for the player, and the computer's reach (page 1's buildable objects) is
    Chaos's minus DROPPED_REACH only."""
    for button, upgrade in UPGRADES.items():
        fields = _button(chaos, button)
        if not fields or fields.get("Upgrade") != upgrade:
            raise TidyMismatch(f"{button} should grant {upgrade}, found {fields and fields.get('Upgrade')}")
    fake, real = UPGRADES[TO_DEFENSES], UPGRADES[TO_STRUCTURES]
    for dozer, page1, page2 in PAGES:
        swaps = _set_upgrades(chaos, dozer)
        for pair in ((fake, page2), (real, page1)):
            if pair not in swaps:
                raise TidyMismatch(f"{dozer}: no CommandSetUpgrade {pair[0]} -> {pair[1]} (found {swaps})")
    missing = sorted({b for slots in LAYOUTS.values() for b in slots.values() if _button(chaos, b) is None})
    if missing:
        raise TidyMismatch(f"buttons not found in Chaos: {missing}")
    for _dozer, page1, page2 in PAGES:
        hidden = reach(chaos, {s: b for s, b in LAYOUTS[page1].items() if s > 14})
        if not hidden <= reach(chaos, LAYOUTS[page2]):
            raise TidyMismatch(f"{page1}: hidden slots 15-18 build {sorted(hidden - reach(chaos, LAYOUTS[page2]))}, "
                               f"which {page2} does not offer the player")
        before, after = reach(chaos, CHAOS_BEFORE[page1]), reach(chaos, LAYOUTS[page1])
        dropped = DROPPED_REACH.get(page1, set())
        if after != before - dropped or not dropped <= before:
            raise TidyMismatch(f"{page1}: the computer could build {sorted(before)}, after the tidy "
                               f"{sorted(after)}; only {sorted(dropped)} may go")
