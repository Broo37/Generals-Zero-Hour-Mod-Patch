"""Copies of udr's China Chaos Tank missions where the player is Tao, the Nuke General, instead of Kwai (Tank General).

Each copy "China0N Chaos Tank - Tao" in the user's Maps folder gets:
- the player's side switched to FactionChinaNukeGeneral (Tao's rank tree, side bar and general powers);
- every Kwai thing on the map turned into Tao's, whoever owns it: placed objects, team unit lists and script
  parameters. Tank_X becomes Nuke_X, or a stand-in where Tao has no twin;
- the rank-power names in the player's science locks and grants switched to Tao's;
- (build part) a map.ini block that makes Tao's side-bar powers work, and on China10 the opinion drain switched off.

udr's own folders are only read. See docs/play-as-tao.md."""
import build_lend_lease_fix as lend_lease
from tools import cameo_names, mapswap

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
# Kwai's rank powers whose Tao version has another name; only in the player's science lines
SCIENCES = {
    "SCIENCE_ArtilleryBarrage1": "Nuke_SCIENCE_ArtilleryBarrage1",
    "SCIENCE_ArtilleryBarrage2": "Nuke_SCIENCE_ArtilleryBarrage2",
    "SCIENCE_ArtilleryBarrage3": "Nuke_SCIENCE_ArtilleryBarrage3",
    "SCIENCE_ChinaCarpetBomb": "Nuke_SCIENCE_ChinaCarpetBomb",
    "SCIENCE_ArtilleryTraining": "SCIENCE_Nuke_ArtilleryTraining",
}
SCIENCE_ACTIONS = {"PLAYER_SCIENCE_AVAILABILITY", "PLAYER_GRANT_SCIENCE", "PLAYER_ACQUIRED_SCIENCE"}
NAME_KINDS = ("Object", "CommandButton", "Science", "Upgrade", "CommandSet")
# udr's scripts put the two upgrade buttons on the power plant at these slots
POWER_PLANT = "Nuke_ChinaPowerPlant"
UPGRADE_SLOTS = (7, 9)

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


def swap_edits(chaos, buf):
    """({string offset: new value}, [(kind, old, new)]) for every Kwai string in the map. A science name in the
    player's science lines is listed with kind "science"."""
    player = player_side(buf)
    edits, changes = {}, []
    for r in mapswap.string_refs(buf):
        core, kind, new = r.value.strip(), r.kind, None
        if r.kind == "faction":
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
    cs_name = cameo_names._first(chaos.ini["Object"], POWER_PLANT, "CommandSet")
    cs = chaos.ini["CommandSet"].get((cs_name or "").lower())
    if not cs:
        raise TaoMismatch(f"{POWER_PLANT} has no CommandSet ({cs_name!r})")
    used = {k.strip() for k, v in cameo_names._fields(cs["lines"]) if v}
    taken = [s for s in UPGRADE_SLOTS if str(s) in used]
    if taken:
        raise TaoMismatch(f"{cs_name} slots {taken} are taken: udr's upgrade buttons go there")
