"""Crazy Mod (2008-2010, by Jordan; v0.5 + 0.55 patch) as a build source for the Crazy super tanks: Lead Beam and
Gattlinglord on Kwai's Heavy Weapons Plant (design: docs/superpowers/specs/2026-12-18-crazy-super-tanks-design.md).

Private use only (Crazy Mod's readme): its archives sit in the git-ignored sources\\crazy-mod folder and nothing read
from them is ever committed. The reader keeps every top-level INI block as raw text, so copied blocks stay byte-equal
to Crazy's except for the lines this add-on changes.
"""
import collections
import os
import re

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

ORDER = ("audioevent", "particlesystem", "fxlist", "objectcreationlist", "locomotor", "weapon", "armor", "damagefx",
         "object")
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


def _drop_lines(block):
    lines = block.text.splitlines(keepends=True)
    for i, line in enumerate(lines):
        code = _code(line)
        if "=" in code and any(code.split("=", 1)[0].strip().lower() == f.lower() and
                               code.split("=", 1)[1].strip().lower() == v.lower() for f, v in DROP_LINES):
            lines[i] = "; (Crazy super tanks: dropped, defined nowhere) " + line.lstrip()
    return block._replace(text="".join(lines))


def closure(crazy, chaos, roots=ROOTS):
    """The Crazy-only blocks the roots need (roots included), ordered by ORDER then first seen: every token of a kept
    block that names a Crazy block of an ORDER kind which Chaos lacks joins. CrazyMismatch when a root is missing or a
    known field names something defined nowhere."""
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
    while queue:
        key = queue.pop(0)
        if key in seen:
            continue
        seen.add(key)
        block = _drop_lines(crazy.blocks[key])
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
COMMENT = ("; Crazy super tanks (Lead Beam, Gattlinglord) from Crazy Mod 0.55, private use: generated by "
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


# (object, field, Crazy's value, ours): the Gattlinglord named Chaos's Original Emperor's pictures (Cameo Names then
# drops its labelled redraw of them: two units on one picture); the Lead Beam's portrait LeadBeam_L exists nowhere
PICTURE_FIELDS = (("ChinaTankUberGattling", "SelectPortrait", "LeadBeam_L", "LeadBeam"),
                  ("Tank_ChinaTankUberGattling", "SelectPortrait", "SNEmpTank_L", "PRIVHWP_Gattlinglord_L"),
                  ("Tank_ChinaTankUberGattling", "ButtonImage", "SNEmpTank", "PRIVHWP_Gattlinglord"))


# (object, Crazy's building, Kwai's): the Lead Beam needed generic China buildings, which a Kwai player never has
PREREQUISITES = (("ChinaTankUberGattling", "ChinaWarFactory", "Tank_ChinaWarFactory"),
                 ("ChinaTankUberGattling", "ChinaPropagandaCenter", "Tank_ChinaPropagandaCenter"))


def for_kwai(blocks):
    """PREREQUISITES on the tanks' Object blocks (old values checked, CrazyMismatch)."""
    by = {b.name.lower(): i for i, b in enumerate(blocks)}
    out = list(blocks)
    for obj, old, new in PREREQUISITES:
        i = by.get(obj.lower())
        if i is None:
            raise CrazyMismatch(f"{obj} is not among the copied blocks")
        out[i] = _set_value(out[i], "Object", old, new)
    return out


def repicture(blocks):
    """PICTURE_FIELDS on the two tanks' Object blocks; old values checked (CrazyMismatch)."""
    by = {b.name.lower(): i for i, b in enumerate(blocks)}
    out = list(blocks)
    for obj, field, old, new in PICTURE_FIELDS:
        i = by.get(obj.lower())
        if i is None:
            raise CrazyMismatch(f"{obj} is not among the copied blocks")
        out[i] = _set_field(out[i], field, old, new)
    return out


# the user, 2026-12-18: "make the gattling lord and lead beam has no max": Crazy's one `MaxSimultaneousOfType = 1`
# line on each tank becomes a comment (no line = the engine's default 0, no limit)
UNLIMIT = ("MaxSimultaneousOfType", "1")


def unlimit(blocks):
    """Both tanks' MaxSimultaneousOfType line turned into a comment; CrazyMismatch unless each tank has exactly one
    such line and it holds 1."""
    field, old = UNLIMIT
    pat = re.compile(r"^\s*" + re.escape(field) + r"\s*=\s*(\S+)", re.I)
    by = {b.name.lower(): i for i, b in enumerate(blocks)}
    out = list(blocks)
    for root in ROOTS:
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


def unhero(blocks):
    """Both tanks' KindOf without HERO (spacing and comment kept); CrazyMismatch unless each tank has exactly one
    KindOf line and HERO is in it once."""
    pat = re.compile(r"^\s*KindOf\s*=", re.I)
    by = {b.name.lower(): i for i, b in enumerate(blocks)}
    out = list(blocks)
    for root in ROOTS:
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


def object_ini(blocks):
    """Our INI file for Data\\INI\\Object: the comment, then every block (blank line between), CRLF, Latin-1."""
    return (COMMENT + EOL + EOL + EOL.join(b.text for b in blocks)).encode("latin-1")


# ---------------------------------------------------------------- art and sound files

ART_EXTS = (".w3d", ".tga", ".dds", ".wav")


def game_paths(chaos):
    """Lower-case paths of every file in Chaos's, Zero Hour's and Generals' archives (what the game already has)."""
    return {p for _arc, entries in cn._archives(chaos._dirs) for p in entries}


def _base(path):
    return path.rsplit("\\", 1)[-1].lower()


def w3d_names(data):
    """Lower-case names inside a W3D file that may be other files: texture file names and model/skeleton names."""
    return {s.decode("latin-1").lower() for s in re.findall(rb"[A-Za-z0-9_\-]{2,}(?:\.[A-Za-z0-9_\-]{1,12})?", data)}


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
