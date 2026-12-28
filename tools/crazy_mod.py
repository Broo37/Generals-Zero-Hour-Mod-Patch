"""Crazy Mod (2008-2010, by Jordan; v0.5 + 0.55 patch) as a build source for the Crazy super tanks: Lead Beam and
Gattlinglord on Kwai's Heavy Weapons Plant (design: docs/superpowers/specs/2026-12-18-crazy-super-tanks-design.md).

Private use only (Crazy Mod's readme): its archives sit in the git-ignored sources\\crazy-mod folder and nothing read
from them is ever committed. The reader keeps every top-level INI block as raw text, so copied blocks stay byte-equal
to Crazy's except for the lines this add-on changes. Since 2026-12-19 it serves the units of every general's plant;
boost_fan_truck (2026-12-22) makes the Fan Truck push 3x harder, reach and see 300 and spare the player's own units.
"""
import collections
import os
import re
import struct

from tools import bigfile
from tools import cameo_names as cn

ARCHIVES = ("00CrazyMod55.big", "CrazyMod.big")     # the patch sorts first in the game, so it wins
EOL = "\r\n"


class CrazyMismatch(ValueError):
    """Crazy Mod's files are missing or not as this add-on expects: nothing is written."""


Block = collections.namedtuple("Block", "kind name text")

# top-level block kinds (EA INI.cpp theTypeTable) this mod's files use
KINDS = ("Object", "ChildObject", "Weapon", "Locomotor", "FXList", "ObjectCreationList", "ParticleSystem",
         "AudioEvent", "Armor", "DamageFX", "CommandSet", "CommandButton", "MappedImage", "Upgrade", "SpecialPower",
         "Science", "MusicTrack", "DialogEvent")
_HEAD = re.compile(r"^(" + "|".join(KINDS) + r")[ \t]+(\S+)", re.I)


def _code(line):
    return re.split(r";|//", line.rstrip("\r\n"), maxsplit=1)[0]


def split_blocks(text):
    """[Block] of an INI text: a header at column 0 starts a block, which runs to the last End before the next header
    (sub-blocks stay inside). ChildObject is stored as kind 'Object'."""
    lines = text.splitlines()
    heads = [i for i, line in enumerate(lines) if _HEAD.match(_code(line))]
    out = []
    for n, i in enumerate(heads):
        stop = heads[n + 1] if n + 1 < len(heads) else len(lines)
        ends = [j for j in range(i + 1, stop) if _code(lines[j]).strip().lower() == "end"]
        if not ends:
            continue
        m = _HEAD.match(_code(lines[i]))
        kind = "Object" if m.group(1).lower() == "childobject" else m.group(1)
        out.append(Block(kind, m.group(2), EOL.join(lines[i:ends[-1] + 1]) + EOL))
    return out


class Crazy:
    """Read-only view of Crazy Mod's two archives: files (first archive wins per path), top-level INI blocks and
    Generals.str labels."""

    def __init__(self, folder):
        paths = [os.path.join(folder, a) for a in ARCHIVES]
        missing = [a for a, p in zip(ARCHIVES, paths) if not os.path.isfile(p)]
        if missing:
            raise CrazyMismatch(f"Crazy Mod sources not found in {folder}: {missing}")
        self.folder = folder
        self.files = {}
        for p in paths:
            for name, _off, _size in bigfile.read_entries(p):
                self.files.setdefault(name.lower(), (p, name))
        self.blocks = {}
        for key in sorted(k for k in self.files if k.startswith("data\\ini\\") and k.endswith(".ini")):
            for b in split_blocks(self.read(key).decode("latin-1")):
                self.blocks.setdefault((b.kind.lower(), b.name.lower()), b)
        self.strings = cn.str_entries(self.read("data\\generals.str").decode("latin-1"))

    def read(self, path):
        hit = self.files.get(path.lower())
        if hit is None:
            raise CrazyMismatch(f"Crazy Mod has no {path}")
        return bigfile.read_file(*hit)


# ---------------------------------------------------------------- what the two tanks need

# SpecialPower blocks ride in the Object file ahead of the objects: GameEngine.cpp creates TheSpecialPowerStore before
# TheThingFactory (2026-12-18 recon), so the Object folder's SpecialPower blocks parse into it
# the order our blocks are written in: a name the engine looks up while reading a block (INI::parseWeaponTemplate,
# parseFXList, parseObjectCreationList... store nothing if it is not loaded yet, for good) must come above it. Weapons
# before OCLs (an OCL's VisiblePayloadWeaponTemplate / Weapon look weapons up; final review 2026-12-19): a weapon's
# FireOCL / ProjectileDetonationOCL are only names, found after every file is loaded (WeaponStore::postProcessLoad)
ORDER = ("audioevent", "particlesystem", "fxlist", "locomotor", "weapon", "objectcreationlist", "armor", "damagefx",
         "specialpower", "object")
ROOTS = ("ChinaTankUberGattling", "Tank_ChinaTankUberGattling")
AUDIO_KINDS = ("audioevent", "dialogevent", "musictrack")


def chaos_names(chaos):
    """{kind lower: set of lower names} that Chaos (over Zero Hour) defines."""
    return {k.lower(): set(v) for k, v in chaos.ini.items()}


def _tokens(text):
    for line in text.splitlines():
        for t in re.split(r"[\s=:]+", _code(line)):
            if t:
                yield t.lower()


def _value_kind(key):
    """The block kind a field's value names, by the field's name, or None."""
    k = key.lower()
    if k == "specialpowertemplate":
        return "specialpower"
    if k == "weapon":
        return "weapon"
    if k == "locomotor":
        return "locomotor"
    if k == "armor":
        return "armor"
    if k == "damagefx":
        return "damagefx"
    if k.endswith("fx") or k.endswith("fxlist"):
        return "fxlist"
    if k == "ocl" or k.endswith("ocl") or k.endswith("creationlist"):
        return "objectcreationlist"
    if k in ("particlesystem", "particlesysbone"):
        return "particlesystem"
    if k in ("projectileobject", "projectiletemplate"):
        return "object"
    if k.startswith("sound") or k.endswith("sound") or k.endswith("soundloop") or k.startswith("voice"):
        return "audio"
    return None


def _field_refs(block):
    """(kind, name) pairs a block names through known fields (value names, never module tags)."""
    for line in block.text.splitlines():
        code = _code(line)
        if "=" not in code:
            continue
        key, value = code.split("=", 1)
        kind = _value_kind(key.strip())
        if block.kind.lower() == "audioevent" and key.strip().lower() == "sounds":
            kind = None                          # sound file names (Data\Audio\Sounds\*.wav), not events
        words = value.split()
        if not kind or not words or ":" in value:
            continue
        if kind == "weapon":
            names = words[1:2]
        elif kind == "locomotor":
            names = words[1:]
        elif kind in ("fxlist", "particlesystem", "objectcreationlist"):
            names = words[-1:]
        else:
            names = words[:1]
        for n in names:
            if n.upper() != "NONE":
                yield kind, n.lower()


def missing_refs(crazy, chaos, blocks):
    """'<kind> <name> (from <block>)' for each name a block's known fields name that neither Chaos nor `blocks`
    define."""
    have = chaos_names(chaos)
    ours = {(b.kind.lower(), b.name.lower()) for b in blocks}
    out = []
    for b in blocks:
        for kind, name in _field_refs(b):
            kinds = AUDIO_KINDS if kind == "audio" else (kind,)
            if not any(name in have.get(k, ()) or (k, name) in ours for k in kinds):
                out.append(f"{kinds[0]} {name} (from {b.name})")
    return sorted(set(out))


# Crazy's own bugs fixed on the copies: (field, value) lines turned into comments. MassiveTankMovingLoop is defined
# nowhere (not in Crazy, Chaos or Zero Hour): both tanks drove silently in Crazy too (2026-12-18 ruling)
DROP_LINES = (("SoundMoveLoop", "MassiveTankMovingLoop"),)
# sound values defined nowhere (2026-12-19 recon): Crazy's empty placeholder NoSound (in about 35 sound fields) and the
# Major Nuker's MajorNukerVoiceFear. A sound field (_value_kind "audio") holding one of them is dropped the same way;
# other fields that hold NoSound (TurretMoveStart, Deploy...) are not walked and stay as Crazy has them (silent)
DROP_VALUES = ("NoSound", "MajorNukerVoiceFear")
# (object, Crazy's OCL, Chaos's): the Fan Truck's death effect went with Chaos's POW truck; the supply truck's is closest
OCL_SWAPS = (("AmericaVehicleFanTruck", "OCL_AmericanPOWTruckDeathEffect", "OCL_AmericaSupplyTruckDeathEffect"),)
DROPPED = "; (Crazy super tanks: dropped, defined nowhere) "


def _drop_lines(block):
    lines = block.text.splitlines(keepends=True)
    drop_values = {v.lower() for v in DROP_VALUES}
    for i, line in enumerate(lines):
        code = _code(line)
        if "=" not in code:
            continue
        field, value = (s.strip() for s in code.split("=", 1))
        if (any(field.lower() == f.lower() and value.lower() == v.lower() for f, v in DROP_LINES) or
                (_value_kind(field) == "audio" and value.lower() in drop_values)):
            lines[i] = DROPPED + line.lstrip()
    for obj, old, new in OCL_SWAPS:
        if block.kind.lower() == "object" and block.name.lower() == obj.lower():
            hits = [i for i, line in enumerate(lines) if "=" in _code(line)
                    and _value_kind(_code(line).split("=", 1)[0].strip()) == "objectcreationlist"
                    and _code(line).split()[-1:] == [old]]
            if not hits:
                raise CrazyMismatch(f"{obj} no longer names {old}")
            for i in hits:
                lines[i] = re.sub(r"\b" + re.escape(old) + r"\b", new, lines[i], count=1)
    return block._replace(text="".join(lines))


def closure(crazy, chaos, roots=ROOTS, fix=None, powers=()):
    """The Crazy-only blocks the roots need (roots included), ordered by ORDER then first seen: every token of a kept
    block that names a Crazy block of an ORDER kind which Chaos lacks joins. `fix(block) -> block` runs on every block
    after the drop rules and before its tokens are read (a requirement swapped there is never followed). `powers`:
    SpecialPower names that join as roots unless Chaos has them (units' buttons name them, not the units). CrazyMismatch
    when a root or power is missing or a known field names something defined nowhere."""
    have = chaos_names(chaos)
    by_name = collections.defaultdict(list)
    for (kind, name) in crazy.blocks:
        if kind in ORDER and name not in have.get(kind, ()):
            by_name[name].append(kind)
    queue, seen, out = [], set(), []
    for r in roots:
        if ("object", r.lower()) not in crazy.blocks:
            raise CrazyMismatch(f"Crazy Mod has no Object {r}")
        queue.append(("object", r.lower()))
    for p in powers:
        if p.lower() in have.get("specialpower", ()):
            continue
        if ("specialpower", p.lower()) not in crazy.blocks:
            raise CrazyMismatch(f"SpecialPower {p} is in neither Chaos nor Crazy Mod")
        queue.append(("specialpower", p.lower()))
    while queue:
        key = queue.pop(0)
        if key in seen:
            continue
        seen.add(key)
        block = _drop_lines(crazy.blocks[key])
        if fix is not None:
            block = fix(block)
        out.append(block)
        for t in _tokens(block.text):
            for kind in by_name.get(t, ()):
                if (kind, t) not in seen:
                    queue.append((kind, t))
    out.sort(key=lambda b: ORDER.index(b.kind.lower()))      # stable: first seen kept within a kind
    missing = missing_refs(crazy, chaos, out)
    if missing:
        raise CrazyMismatch(f"Crazy blocks name things defined nowhere: {missing}")
    return out


# ---------------------------------------------------------------- toughening and the Object file

RANGE, VISION = "290.0", "290"
OLD_RANGES = {"ChinaTankUberGattling": "200.0", "Tank_ChinaTankUberGattling": "225.0"}
OLD_VISION = "150"
OBJECT_INI = "Data\\INI\\Object\\PRIVCrazyTanks.ini"
COMMENT = ("; Crazy Mod units for the Heavy Weapons Plants, from Crazy Mod 0.55, private use: generated by "
           "build_heavy_weapons_plant.py (do not edit)")


def _set_field(block, field, old, new):
    """The block with its one `field = old` line changed to `new` (spacing, comment, line end kept); CrazyMismatch
    unless exactly one `field = ...` line exists and it holds `old`."""
    lines = block.text.splitlines(keepends=True)
    pat = re.compile(r"^(\s*" + re.escape(field) + r"\s*=\s*)(\S+)", re.I)
    hits = [i for i, line in enumerate(lines) if pat.match(_code(line))]
    if len(hits) != 1:
        raise CrazyMismatch(f"{block.name}: {field} found {len(hits)} time(s), expected 1")
    m = pat.match(lines[hits[0]])
    if m.group(2) != old:
        raise CrazyMismatch(f"{block.name}: {field} = {m.group(2)}, expected {old}")
    lines[hits[0]] = m.group(1) + new + lines[hits[0]][m.end(2):]
    return block._replace(text="".join(lines))


def _set_value(block, field, old, new):
    """The block with its one `field = old` line changed to `new` (other `field =` lines may exist: Prerequisites has
    one Object line per building); CrazyMismatch unless exactly one line holds `old`."""
    lines = block.text.splitlines(keepends=True)
    pat = re.compile(r"^(\s*" + re.escape(field) + r"\s*=\s*)" + re.escape(old) + r"(?=\s|;|//|$)", re.I)
    hits = [i for i, line in enumerate(lines)
            if pat.match(_code(line)) and _code(line).split("=", 1)[1].strip().lower() == old.lower()]
    if len(hits) != 1:
        raise CrazyMismatch(f"{block.name}: {field} = {old} found {len(hits)} time(s), expected 1")
    m = pat.match(lines[hits[0]])
    lines[hits[0]] = m.group(1) + new + lines[hits[0]][m.end():]
    return block._replace(text="".join(lines))


def _set_any(block, field, new):
    """The block with its one `field = ...` line holding `new` (spacing, comment, line end kept); CrazyMismatch unless
    exactly one such line exists."""
    lines = block.text.splitlines(keepends=True)
    pat = re.compile(r"^(\s*" + re.escape(field) + r"\s*=\s*)(\S+)", re.I)
    hits = [i for i, line in enumerate(lines) if pat.match(_code(line))]
    if len(hits) != 1:
        raise CrazyMismatch(f"{block.name}: {field} found {len(hits)} time(s), expected 1")
    m = pat.match(lines[hits[0]])
    lines[hits[0]] = m.group(1) + new + lines[hits[0]][m.end(2):]
    return block._replace(text="".join(lines))


def set_pictures(block, picture, portrait):
    """The unit's one ButtonImage and one SelectPortrait line set to ours (whatever Crazy had)."""
    return _set_any(_set_any(block, "ButtonImage", picture), "SelectPortrait", portrait)


def _is_end(line):
    return [w.lower() for w in _code(line).split()[:1]] == ["end"]


_MODULE = re.compile(r"^\s*(Behavior|Draw|Body|ClientUpdate|ClientBehavior)\s*=", re.I)


def _module_spans(lines):
    """(header, first End after it) line indexes of each module (an upgrade module has no nested blocks)."""
    for i, line in enumerate(lines):
        if _MODULE.match(_code(line)):
            j = next((k for k in range(i + 1, len(lines)) if _is_end(lines[k])), None)
            if j is not None:
                yield i, j


def _value_words(line, field):
    m = re.match(r"^\s*" + re.escape(field) + r"\s*=\s*(.*)$", _code(line), re.I)
    return m.group(1).split() if m else []


SCIENCE_DROPPED = "; (Heavy Weapons Plant: no promotion needed) "


def swap_prerequisites(block, mapping):
    """The block with each name on each Prerequisites `Object =` line replaced by mapping[name.lower()] (several names
    = any one of them; the result de-duplicated in order) and each `Science =` line there commented out (the plant is
    the gate). A line whose names don't change stays byte-equal. CrazyMismatch for a name the mapping lacks."""
    lines = block.text.splitlines(keepends=True)
    start = next((i for i, line in enumerate(lines) if _code(line).strip().lower() == "prerequisites"), None)
    if start is None:
        return block
    end = next((j for j in range(start + 1, len(lines)) if _is_end(lines[j])), None)
    if end is None:
        raise CrazyMismatch(f"{block.name}: Prerequisites without End")
    for i in range(start + 1, end):
        code = _code(lines[i])
        m = re.match(r"^(\s*Object\s*=\s*)(.*?)\s*$", code, re.I)
        if m:
            old, new = m.group(2).split(), []
            for name in old:
                if name.lower() not in mapping:
                    raise CrazyMismatch(f"{block.name}: no building given for its requirement {name}")
                for w in mapping[name.lower()].split():
                    if w not in new:
                        new.append(w)
            if new != old:
                lines[i] = m.group(1) + " ".join(new) + lines[i][len(m.group(1)) + len(m.group(2)):]
        elif re.match(r"^\s*Science\s*=", code, re.I):
            lines[i] = SCIENCE_DROPPED + lines[i].lstrip()
    return block._replace(text="".join(lines))


def drop_unknown_upgrades(block, known):
    """The block without what names upgrades Chaos lacks (`known`: Chaos's upgrade names): modules whose TriggeredBy
    names only unknown upgrades (header to first End, trailing text on it included), unknown names in ConflictsWith
    (the line goes when none is left) and UpgradeCameoN lines naming one. Module.cpp getUpgradeActivationMasks throws
    on an unknown name, and Upgrade blocks can't ride in the Object file (TheUpgradeCenter comes after
    TheThingFactory). No unknown name: the block comes back unchanged."""
    known = {k.lower() for k in known}
    lines = block.text.splitlines(keepends=True)
    drop = set()
    for i, j in _module_spans(lines):
        trig = [n for k in range(i + 1, j) for n in _value_words(lines[k], "TriggeredBy")]
        if trig and all(n.lower() not in known for n in trig):
            drop.update(range(i, j + 1))
    for k, line in enumerate(lines):
        if k in drop:
            continue
        code = _code(line)
        m = re.match(r"^(\s*ConflictsWith\s*=\s*)(.*?)\s*$", code, re.I)
        if m:
            names = m.group(2).split()
            keep = [n for n in names if n.lower() in known]
            if not keep:
                drop.add(k)
            elif keep != names:
                lines[k] = m.group(1) + " ".join(keep) + line[len(m.group(1)) + len(m.group(2)):]
        m = re.match(r"^\s*UpgradeCameo\d\s*=\s*(\S+)", code, re.I)
        if m and m.group(1).upper() != "NONE" and m.group(1).lower() not in known:
            drop.add(k)
    return block._replace(text="".join(line for k, line in enumerate(lines) if k not in drop))


# Chaos sells ONE Drone Package: its vehicles make a Battle, a Scout and a Hellfire Drone at Upgrade_AmericaBattleDrone
# (Crusader.ini), and the button's text says so. Crazy's units sell the three one at a time, each module shutting out
# the other two; Chaos has no Scout / Hellfire upgrade, so the upgrade drop left Crazy's units one drone (the user,
# 2026-12-24: "only 1 drone appear?").
DRONE_PACKAGE = ("OCL_AmericanBattleDrone", "OCL_AmericanScoutDrone", "OCL_AmericanHellfireDrone")
DRONE_UPGRADE = "Upgrade_AmericaBattleDrone"


def drone_package(block):
    """The block with its three drone modules all triggered by the Battle Drone upgrade and none shutting out another
    (their ConflictsWith lines go), as Chaos's own vehicles have them. A block that makes none of the three comes back
    unchanged; one that makes some of them, or one twice, raises CrazyMismatch. Run it before drop_unknown_upgrades."""
    lines = block.text.splitlines(keepends=True)
    found = {}
    for i, j in _module_spans(lines):
        if not re.match(r"^\s*Behavior\s*=\s*ObjectCreationUpgrade\b", _code(lines[i]), re.I):
            continue
        made = [n for k in range(i + 1, j) for n in _value_words(lines[k], "UpgradeObject")]
        for name in DRONE_PACKAGE:
            if name in made:
                if name in found:
                    raise CrazyMismatch(f"{block.name} makes {name} in two modules")
                found[name] = (i, j)
    if not found:
        return block
    if len(found) != len(DRONE_PACKAGE):
        raise CrazyMismatch(f"{block.name} makes only {sorted(found)} of the drone package")
    drop = set()
    for i, j in found.values():
        triggers = [k for k in range(i + 1, j) if _value_words(lines[k], "TriggeredBy")]
        if len(triggers) != 1:
            raise CrazyMismatch(f"{block.name}: a drone module with {len(triggers)} TriggeredBy lines")
        k = triggers[0]
        m = re.match(r"^(\s*TriggeredBy\s*=\s*)(\S+)", lines[k], re.I)
        if m.group(2) != DRONE_UPGRADE:
            lines[k] = m.group(1) + DRONE_UPGRADE + lines[k][m.end():]
        drop.update(k for k in range(i + 1, j) if re.match(r"^\s*ConflictsWith\s*=", _code(lines[k]), re.I))
    return block._replace(text="".join(line for k, line in enumerate(lines) if k not in drop))


# the Cookie Crawler's Doughball Wheels come built in (the user, 2026-12-19: "built in bro, keep $1000"): its faster
# locomotor and ball-wheel models from the start, without the upgrade (Upgrade blocks can't be shipped)
CRAWLER = "Cook_GLAVehicleBattleBus"
DOUGHBALL = "Cook_Upgrade_GLADoughballWheels"
BALL_MODELS = {"UVBttlBusCK": "UVBttlBusCKU", "UVBttlBusCK_D": "UVBttlBusCKU_D", "UVBttlBusCK_D1": "UVBttlBusCKU_D1"}


def doughball_built_in(block):
    """The Crawler with SET_NORMAL CookieCrawlerLocomotorPlus25 (no SET_NORMAL_UPGRADED line), the ball-wheel models in
    its first draw module and no LocomotorSetUpgrade / ModelConditionUpgrade module for the upgrade. CrazyMismatch on
    another block or when any old line is not there as expected."""
    if block.kind.lower() != "object" or block.name.lower() != CRAWLER.lower():
        raise CrazyMismatch(f"doughball_built_in is for {CRAWLER}, not {block.name}")
    block = _set_value(block, "Locomotor", "SET_NORMAL CookieCrawlerLocomotor", "SET_NORMAL CookieCrawlerLocomotorPlus25")
    lines = block.text.splitlines(keepends=True)
    upgraded = [i for i, line in enumerate(lines) if re.match(r"^\s*Locomotor\s*=\s*SET_NORMAL_UPGRADED\b", _code(line),
                                                              re.I)]
    if len(upgraded) != 1:
        raise CrazyMismatch(f"{CRAWLER}: SET_NORMAL_UPGRADED found {len(upgraded)} time(s), expected 1")
    draws = [i for i, line in enumerate(lines) if re.match(r"^\s*Draw\s*=", _code(line), re.I)]
    if len(draws) < 2:
        raise CrazyMismatch(f"{CRAWLER}: {len(draws)} draw module(s), expected 2")
    seen = set()
    for i in range(draws[0] + 1, draws[1]):
        m = re.match(r"^(\s*Model\s*=\s*)(\S+)", _code(lines[i]), re.I)
        if m and m.group(2) in BALL_MODELS:
            seen.add(m.group(2))
            lines[i] = m.group(1) + BALL_MODELS[m.group(2)] + lines[i][m.end(2):]
    if seen != set(BALL_MODELS):
        raise CrazyMismatch(f"{CRAWLER}: first draw module has models {sorted(seen)}, expected {sorted(BALL_MODELS)}")
    drop, gone = {upgraded[0]}, 0
    for i, j in _module_spans(lines):
        if (re.match(r"^\s*Behavior\s*=\s*(LocomotorSetUpgrade|ModelConditionUpgrade)\b", _code(lines[i]), re.I)
                and any(DOUGHBALL.lower() in _code(lines[k]).lower() for k in range(i + 1, j))):
            drop.update(range(i, j + 1))
            gone += 1
    if gone != 2:
        raise CrazyMismatch(f"{CRAWLER}: {gone} Doughball upgrade module(s), expected 2")
    return block._replace(text="".join(line for k, line in enumerate(lines) if k not in drop))


def toughen(blocks):
    """Range 290 on every copied weapon a tank's WeaponSets name, VisionRange 290 on both tanks; old values checked."""
    by = {b.name.lower(): i for i, b in enumerate(blocks)}
    out = list(blocks)
    for root, old in OLD_RANGES.items():
        i = by.get(root.lower())
        if i is None:
            raise CrazyMismatch(f"{root} is not among the copied blocks")
        out[i] = _set_field(out[i], "VisionRange", OLD_VISION, VISION)
        for w in re.findall(r"^\s*Weapon\s*=\s*\S+\s+(\S+)", out[i].text, re.M):
            j = by.get(w.lower())
            if j is not None and out[j].kind.lower() == "weapon":
                out[j] = _set_field(out[j], "AttackRange", old, RANGE)
    return out


# the user, 2026-12-18: "make the gattling lord and lead beam has no max": Crazy's one `MaxSimultaneousOfType = 1`
# line on each tank becomes a comment (no line = the engine's default 0, no limit)
UNLIMIT = ("MaxSimultaneousOfType", "1")


def unlimit(blocks, objects=ROOTS):
    """The given objects' MaxSimultaneousOfType line turned into a comment; CrazyMismatch unless each has exactly one
    such line and it holds 1."""
    field, old = UNLIMIT
    pat = re.compile(r"^\s*" + re.escape(field) + r"\s*=\s*(\S+)", re.I)
    by = {b.name.lower(): i for i, b in enumerate(blocks)}
    out = list(blocks)
    for root in objects:
        i = by.get(root.lower())
        if i is None:
            raise CrazyMismatch(f"{root} is not among the copied blocks")
        lines = out[i].text.splitlines(keepends=True)
        hits = [k for k, line in enumerate(lines) if pat.match(_code(line))]
        if len(hits) != 1:
            raise CrazyMismatch(f"{root}: {field} found {len(hits)} time(s), expected 1")
        value = pat.match(_code(lines[hits[0]])).group(1)
        if value != old:
            raise CrazyMismatch(f"{root}: {field} = {value}, expected {old}")
        lines[hits[0]] = "; (Crazy super tanks: no build limit) " + lines[hits[0]].lstrip()
        out[i] = out[i]._replace(text="".join(lines))
    return out


# the user, 2026-12-18: "remove the hero tag and keep no limit": KindOf HERO draws a minimap crosshair on each of the
# player's heroes (W3DRadar::drawIcons, no option) and lets the select-hero key pick them; nothing in Chaos's INI
# filters on it (its other HERO words are the heroic-veterancy weapon sets and bonuses)
HERO_TAG = "HERO"


def unhero(blocks, objects=ROOTS):
    """The given objects' KindOf without HERO (spacing and comment kept); CrazyMismatch unless each has exactly one
    KindOf line and HERO is in it once."""
    pat = re.compile(r"^\s*KindOf\s*=", re.I)
    by = {b.name.lower(): i for i, b in enumerate(blocks)}
    out = list(blocks)
    for root in objects:
        i = by.get(root.lower())
        if i is None:
            raise CrazyMismatch(f"{root} is not among the copied blocks")
        lines = out[i].text.splitlines(keepends=True)
        hits = [k for k, line in enumerate(lines) if pat.match(_code(line))]
        if len(hits) != 1:
            raise CrazyMismatch(f"{root}: KindOf found {len(hits)} time(s), expected 1")
        line = lines[hits[0]]
        code = _code(line)
        if code.split("=", 1)[1].split().count(HERO_TAG) != 1:
            raise CrazyMismatch(f"{root}: KindOf holds {HERO_TAG} not exactly once: {code.strip()}")
        lines[hits[0]] = re.sub(r"[ \t]+" + HERO_TAG + r"(?=[ \t]|$)", "", code, count=1) + line[len(code):]
        out[i] = out[i]._replace(text="".join(lines))
    return out


# the user, 2026-12-22: "B bro and add more range bro", then "push range to 300 bro": the Fan Truck pushes 3x harder,
# reaches and sees 300, and its wind skips the player's own units (Object::attemptDamage pushes whatever a radius hit
# reaches, damage or not; Weapon.cpp skips allies without ALLIES. Both the gun's hit and the missile's wind are fired
# at a position, so there is no direct target, which would ignore the list: final review 2026-12-22). The missile's
# own AttackRange (15) is unused (FireWeaponUpdate fires it at the missile's own spot, range ignored) and stays as
# Crazy wrote it. Spec: docs/superpowers/specs/2026-12-22-fan-truck-boost-design.md
FAN_TRUCK = "AmericaVehicleFanTruck"
FAN_WEAPONS = ("FanTruckGun", "FanTruckMissileAmbientDamage")
FAN_PUSH = ("ShockWaveAmount", "10.0", "30.0")
FAN_RANGE = ("AttackRange", "140.0", "300.0")                  # FanTruckGun only
FAN_VISION = ("VisionRange", "150", "300")
FAN_AFFECTS = ("RadiusDamageAffects", {"ALLIES", "ENEMIES", "NEUTRALS"}, "ENEMIES NEUTRALS")


def _set_words(block, field, old_words, new):
    """The block with its one `field = ...` line holding `new` (prefix spacing, comment, line end kept); CrazyMismatch
    unless exactly one such line exists and its words, in any order, are old_words."""
    lines = block.text.splitlines(keepends=True)
    pat = re.compile(r"^(\s*" + re.escape(field) + r"\s*=\s*)(.*?)\s*$", re.I)
    hits = [i for i, line in enumerate(lines) if pat.match(_code(line))]
    if len(hits) != 1:
        raise CrazyMismatch(f"{block.name}: {field} found {len(hits)} time(s), expected 1")
    line = lines[hits[0]]
    m = pat.match(_code(line))
    words = m.group(2).split()
    if len(words) != len(old_words) or {w.upper() for w in words} != old_words:
        raise CrazyMismatch(f"{block.name}: {field} = {m.group(2)}, expected {' '.join(sorted(old_words))}")
    lines[hits[0]] = m.group(1) + new + line[m.end(2):]
    return block._replace(text="".join(lines))


def boost_fan_truck(blocks):
    """The Fan Truck's two weapons with ShockWaveAmount 30 and RadiusDamageAffects ENEMIES NEUTRALS, its gun's
    AttackRange 300 and the truck's VisionRange 300 (old values checked); CrazyMismatch if a block is missing."""
    by = {(b.kind.lower(), b.name.lower()): i for i, b in enumerate(blocks)}
    out = list(blocks)

    def at(kind, name):
        i = by.get((kind, name.lower()))
        if i is None:
            raise CrazyMismatch(f"{kind} {name} is not among the copied blocks")
        return i

    for w in FAN_WEAPONS:
        i = at("weapon", w)
        out[i] = _set_words(_set_field(out[i], *FAN_PUSH), *FAN_AFFECTS)
    i = at("weapon", FAN_WEAPONS[0])
    out[i] = _set_field(out[i], *FAN_RANGE)
    i = at("object", FAN_TRUCK)
    out[i] = _set_field(out[i], *FAN_VISION)
    return out


# The Typhoon Truck (2026-12-24, the user: "can we make it flying like parabole so it fly opposite from fan truck?",
# then "can you make copied unit so the old fan truck still there"): a copy of the boosted Fan Truck whose gun has no
# projectile. Weapon.cpp dealDamageInternal takes the push direction from the damage's source object to the victim:
# the Fan Truck's hit is its missile's detonation, so the source sits on the victim and Object::attemptDamage, which
# puts an up push equal to the sideways one on top, throws straight up. Without a projectile the source is the truck:
# the throw is truck -> victim plus the same push up, an arc away from the truck. The taper is measured over that
# same vector (now the truck-victim distance) against ShockWaveRadius, so it goes to 1.0 (no taper), and the circle
# round the target grows to what the missile's wind covered. A direct target ignores RadiusDamageAffects: a
# force-fire at an own unit throws that one. Spec: docs/superpowers/specs/2026-12-24-fan-truck-arc-copy-design.md
# The brake (final review 2026-12-24): a vehicle that drove to a spot and stopped keeps OBJECT_STATUS_BRAKING
# (Locomotor.cpp sets it on arrival; only its next drive clears it), and PhysicsBehavior::update moves a braking
# object up and down only: it would still go straight up. So the gun's damage is of type STATUS with status
# IS_BRAKING: ActiveBody::attemptDamage hands that to the victim's StatusDamageHelper, which sets the status for the
# damage amount in msec (next to nothing: 1 frame) and then CLEARS it. The shots come every 2 frames instead of every
# frame, so the status is off between two hits, and the push doubles to keep the same push per second.
TYPHOON = "PRIV_AmericaVehicleTyphoonTruck"
TYPHOON_GUN = "PRIVTyphoonTruckGun"
TYPHOON_NAME = "OBJECT:PRIVTyphoonTruck"
TYPHOON_PROJECTILE = ("ProjectileObject", "FanTruckMissile")      # the line that goes
TYPHOON_RADIUS = ("PrimaryDamageRadius", "5.0", "15.0")
TYPHOON_TAPER = ("ShockWaveTaperOff", "0.33", "1.0")
TYPHOON_WEAPON = ("Weapon", "PRIMARY FanTruckGun", "PRIMARY " + TYPHOON_GUN)
TYPHOON_DAMAGE = ("DamageType", "SMALL_ARMS", "STATUS")
TYPHOON_STATUS = "DamageStatusType = IS_BRAKING"                  # the line added under DamageType
TYPHOON_DELAY = ("DelayBetweenShots", "1", "60")                  # msec: every 2nd frame
TYPHOON_PUSH = ("ShockWaveAmount", "30.0", "60.0")
# Camouflage (the user, 2026-12-27: "on typhoon truck can you add update camouflage skill?"): Chaos's own per-unit
# Camo Netting, as its Radar Van has it (Upgrade_GLACamoNetting is Type OBJECT: bought on the truck itself, $500, by
# any side; a new Upgrade can't be shipped). Hidden once bought, also while driving and while firing (the user, same
# day: "can we also make typhoon truck attack without losing it abilities on stealth?": no ATTACKING, which is the
# IS_FIRING_WEAPON status in StealthUpdate.cpp); shown when it is hit and hidden again StealthDelay msec later: the
# Radar Van's conditions exactly. The button is
# Chaos's too, on a button list of the truck's own (the Fan Truck's list + slot 2: heavy_weapons_plant.OWN_LISTS).
# Two modes (the user, 2026-12-27: "go with typhoon truck gets both modes"): the Fan Truck's own gun (straight up) is
# the truck's second weapon, as Chaos's Dragon Tank carries its two: fired only while its SWITCH_WEAPON button has
# picked it (AutoChooseSources = SECONDARY NONE); the arc gun is the first, so a new truck throws in an arc. The two
# buttons are ours (heavy_weapons_plant.OWN_BUTTONS).
TYPHOON_LIFT = ("    Weapon = SECONDARY FanTruckGun",
                "    AutoChooseSources = SECONDARY NONE")
TYPHOON_SET = ("CommandSet", "AmericaVehicleFanTruckCommandSet", "PRIV_HWP_TyphoonTruckCommandSet")
CAMO_UPGRADE = "Upgrade_GLACamoNetting"
CAMO_BUTTON = "Command_UpgradeGLACamoNetting"
CAMO_SLOT = 2
TYPHOON_CAMO = ("  Behavior = StealthUpdate ModuleTag_PRIVCamo01",
                "    StealthDelay = 2500",
                "    StealthForbiddenConditions = TAKING_DAMAGE",
                "    InnateStealth = No",
                "    OrderIdleEnemiesToAttackMeUponReveal = Yes",
                "  End",
                "  Behavior = StealthUpgrade ModuleTag_PRIVCamo02",
                "    TriggeredBy = " + CAMO_UPGRADE,
                "  End")


def _renamed(block, name):
    """The block under another name (its header line; the kind and the rest kept)."""
    head, rest = block.text.split("\n", 1)
    m = _HEAD.match(head)
    return block._replace(name=name, text=head[:m.start(2)] + name + head[m.end(2):] + "\n" + rest)


def _drop_field(block, field, old):
    """The block without its one `field = old` line; CrazyMismatch unless exactly one `field = ...` line exists and
    it holds `old`."""
    lines = block.text.splitlines(keepends=True)
    pat = re.compile(r"^\s*" + re.escape(field) + r"\s*=\s*(\S+)", re.I)
    hits = [i for i, line in enumerate(lines) if pat.match(_code(line))]
    if len(hits) != 1:
        raise CrazyMismatch(f"{block.name}: {field} found {len(hits)} time(s), expected 1")
    if pat.match(_code(lines[hits[0]])).group(1) != old:
        raise CrazyMismatch(f"{block.name}: {field} = {pat.match(_code(lines[hits[0]])).group(1)}, expected {old}")
    del lines[hits[0]]
    return block._replace(text="".join(lines))


def typhoon_truck(blocks):
    """The blocks plus the Typhoon Truck's two, made from the boosted Fan Truck's: its gun (no projectile, circle 15,
    no taper) right after FanTruckGun and the truck (our name, DisplayName, gun, button list and the Camo Netting
    modules: TYPHOON_CAMO) right after the Fan Truck, so the
    weapon stays above the object (ORDER); the gun also takes the brake off its victims (STATUS damage, see above). The Fan Truck's own blocks are not touched. CrazyMismatch if a block is
    missing, a value is not the expected one or the copy is already there."""
    by = {(b.kind.lower(), b.name.lower()): i for i, b in enumerate(blocks)}
    for kind, name in (("weapon", TYPHOON_GUN), ("object", TYPHOON)):
        if (kind, name.lower()) in by:
            raise CrazyMismatch(f"{kind} {name} is already among the blocks")
    for kind, name in (("weapon", FAN_WEAPONS[0]), ("object", FAN_TRUCK)):
        if (kind, name.lower()) not in by:
            raise CrazyMismatch(f"{kind} {name} is not among the copied blocks")
    gun = _renamed(blocks[by[("weapon", FAN_WEAPONS[0].lower())]], TYPHOON_GUN)
    gun = _set_field(_set_field(_drop_field(gun, *TYPHOON_PROJECTILE), *TYPHOON_RADIUS), *TYPHOON_TAPER)
    gun = _set_field(_set_field(_set_field(gun, *TYPHOON_DAMAGE), *TYPHOON_DELAY), *TYPHOON_PUSH)
    lines = gun.text.splitlines(keepends=True)
    at = next(i for i, line in enumerate(lines) if re.match(r"^\s*DamageType\s*=", _code(line)))
    indent = re.match(r"^\s*", lines[at]).group(0)
    lines.insert(at + 1, indent + TYPHOON_STATUS + EOL)
    gun = gun._replace(text="".join(lines))
    truck = _renamed(blocks[by[("object", FAN_TRUCK.lower())]], TYPHOON)
    truck = _set_any(_set_value(truck, *TYPHOON_WEAPON), "DisplayName", TYPHOON_NAME)
    truck = _set_field(truck, *TYPHOON_SET)
    lines = truck.text.splitlines(keepends=True)
    eol = "\r\n" if lines[0].endswith("\r\n") else "\n"
    sets = [i for i, line in enumerate(lines) if _code(line).split() == ["WeaponSet"]]
    guns = [i for i, line in enumerate(lines) if re.match(r"^\s*Weapon\s*=", _code(line))]
    if len(sets) != 1 or len(guns) != 1 or _code(lines[guns[0]]).split() != ["Weapon", "=", "PRIMARY", TYPHOON_GUN] \
            or any(re.match(r"^\s*AutoChooseSources\s*=", _code(line)) for line in lines):
        raise CrazyMismatch(f"{FAN_TRUCK}: expected one WeaponSet with one gun and no AutoChooseSources")
    if not lines[guns[0]].startswith(TYPHOON_LIFT[0][:4] + "W"):
        raise CrazyMismatch(f"{FAN_TRUCK}: its Weapon line is not indented 4 spaces")
    lines[guns[0] + 1:guns[0] + 1] = [line + eol for line in TYPHOON_LIFT]
    if any(re.match(r"^\s*Behavior\s*=\s*Stealth", _code(line), re.I) for line in lines):
        raise CrazyMismatch(f"{FAN_TRUCK} already has a stealth module")
    if not _is_end(lines[-1]):
        raise CrazyMismatch(f"{FAN_TRUCK} does not end with End")
    lines[-1:-1] = [line + eol for line in TYPHOON_CAMO]
    truck = truck._replace(text="".join(lines))
    out = []
    for b in blocks:
        out.append(b)
        if (b.kind.lower(), b.name.lower()) == ("weapon", FAN_WEAPONS[0].lower()):
            out.append(gun)
        elif (b.kind.lower(), b.name.lower()) == ("object", FAN_TRUCK.lower()):
            out.append(truck)
    return out


def object_ini(blocks):
    """Our INI file for Data\\INI\\Object: the comment, then every block (blank line between), CRLF, Latin-1."""
    return (COMMENT + EOL + EOL + EOL.join(b.text for b in blocks)).encode("latin-1")


# ---------------------------------------------------------------- art and sound files

ART_EXTS = (".w3d", ".tga", ".dds", ".wav")
# a W3D chunk: id, size (the high bit set = its body holds chunks), body (WW3D2 chunkio); TEXTURE_NAME holds one texture
# file name, spaces allowed (the C.F.O.'s, Quad Cookie's and Cookie Crawler's "Cookie Texture.tga")
W3D_TEXTURE_NAME = 0x32


def game_paths(chaos):
    """Lower-case paths of every file in Chaos's, Zero Hour's and Generals' archives (what the game already has)."""
    return {p for _arc, entries in cn._archives(chaos._dirs) for p in entries}


def _base(path):
    return path.rsplit("\\", 1)[-1].lower()


def _w3d_chunks(data, off=0, end=None):
    """(id, body start, body size) of every chunk in a W3D file, parents before their chunks; CrazyMismatch when a
    chunk runs past its parent or the file."""
    end = len(data) if end is None else end
    while off + 8 <= end:
        cid, size = struct.unpack_from("<II", data, off)
        holds, size = size & 0x80000000, size & 0x7FFFFFFF
        body = off + 8
        if body + size > end:
            raise CrazyMismatch(f"W3D chunk 0x{cid:X} at {off} runs past its parent ({body + size} > {end})")
        yield cid, body, size
        if holds:
            yield from _w3d_chunks(data, body, body + size)
        off = body + size


def w3d_names(data):
    """Lower-case names inside a W3D file that may be other files: the exact texture file names of its TEXTURE_NAME
    chunks (spaces kept), then model/skeleton names scanned from the rest of the file."""
    textures, rest = set(), bytearray(data)
    for cid, body, size in _w3d_chunks(data):
        if cid == W3D_TEXTURE_NAME:
            textures.add(data[body:body + size].split(b"\0")[0].decode("latin-1").lower())
            rest[body:body + size] = bytes(size)
    words = re.findall(rb"[A-Za-z0-9_\-]{2,}(?:\.[A-Za-z0-9_\-]{1,12})?", bytes(rest))
    return textures | {s.decode("latin-1").lower() for s in words}


def assets(crazy, blocks, have, pictures=()):
    """{Crazy's real path: bytes} of the art and sound files the blocks and pictures need that the game lacks: W3D models
    a token names (and those named inside them), their textures, the wav files of AudioEvent 'Sounds =' and the
    pictures' sheets. A file the game has (same file name) is never shipped; a needed file found nowhere stops."""
    mine = {}
    for low, (_arc, real) in crazy.files.items():
        if low.endswith(ART_EXTS):
            mine.setdefault(_base(low), real)
    have_base = {_base(p) for p in have}
    out, missing = {}, []

    def need(name, required):
        """Ship Crazy's file of this base name unless the game has it; True when it is somewhere."""
        name = name.lower()
        stem, ext = os.path.splitext(name)
        alts = [name] + ([stem + ".tga", stem + ".dds"] if ext in (".tga", ".dds") else [])
        if any(a in have_base for a in alts):
            return True
        hit = next((mine[a] for a in alts if a in mine), None)
        if hit is None:
            if required:
                missing.append(name)
            return False
        if hit not in out:
            out[hit] = crazy.read(hit)
            if hit.lower().endswith(".w3d"):
                for n in w3d_names(out[hit]):
                    if n.endswith((".tga", ".dds")):
                        need(n, True)
                    elif n.split(".")[0] + ".w3d" in mine:
                        need(n.split(".")[0] + ".w3d", False)
        return True

    for b in blocks:
        for t in _tokens(b.text):
            for part in {t, *t.split(".")}:
                if part + ".w3d" in mine:
                    need(part + ".w3d", False)
            if t.endswith((".tga", ".dds")):
                need(t, False)
        if b.kind.lower() == "audioevent":
            for line in b.text.splitlines():
                code = _code(line)
                if "=" in code and code.split("=", 1)[0].strip().lower() == "sounds":
                    for s in code.split("=", 1)[1].split():
                        need(s + ".wav", True)
    for p in pictures:
        m = re.search(r"^\s*Texture\s*=\s*(\S+)", p.text, re.M | re.I)
        if m:
            need(m.group(1), True)
    if missing:
        raise CrazyMismatch(f"files needed but found nowhere: {sorted(set(missing))}")
    return out
