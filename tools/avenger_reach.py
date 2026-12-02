"""Chaos Avenger Reach: every Avenger's two anti-missile lasers reach 180 instead of 100, and the circle drawn under
the Avenger grows from 196 to 360 wide (Chaos's own "2x weapon range" rule, as on its Point Defense Laser tower).

Outside a map's map.ini the game refuses a second definition of an existing Weapon (Weapon.cpp
parseWeaponTemplateDefinition), so the add-on carries full copies of Chaos's two files with only these four numbers
changed. Design: docs/superpowers/specs/2026-12-01-avenger-reach-design.md
"""
import re

WEAPON_INI = "Data\\INI\\Weapon.ini"
SYSTEM_INI = "Data\\INI\\Object\\System.ini"
REACH = 180.0
LASERS = ("AvengerPointDefenseLaserOne", "AvengerPointDefenseLaserTwo")

# (file, block kind, block name, field, Chaos's value, our value)
CHANGES = (
    (WEAPON_INI, "Weapon", LASERS[0], "AttackRange", "100.0", "180.0"),
    (WEAPON_INI, "Weapon", LASERS[1], "AttackRange", "100.0", "180.0"),
    (SYSTEM_INI, "Object", "AvengerPointDefenseLaserDecal", "ShadowSizeX", "196", "360"),
    (SYSTEM_INI, "Object", "AvengerPointDefenseLaserDecal", "ShadowSizeY", "196", "360"),
)

_TOP = {"object", "objectreskin", "childobject", "weapon"}     # the top-level blocks these two files hold


def _code(line):
    """The line without its comment (';' or '//') and line end."""
    return re.split(r";|//", line.rstrip("\r\n"), maxsplit=1)[0]


def _header(line):
    """(kind, name) when the line starts a top-level block, else None."""
    code = _code(line)
    words = code.split()
    if "=" not in code and len(words) in (2, 3) and words[0].lower() in _TOP:
        return words[0], words[1]
    return None


def _number(text):
    try:
        return float(text)
    except ValueError:
        return None


def set_field(text, kind, name, field, old, new):
    """The text with `field`'s value in block `<kind> <name>` changed from `old` to `new`. The block runs from its
    header line to the next top-level header; it must appear once and hold exactly one such line whose value is
    `old` (compared as a number). Only the value is replaced: spacing, comment and line end stay. Raises ValueError."""
    lines = text.splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines)
              if (h := _header(line)) and h[0].lower() == kind.lower() and h[1].lower() == name.lower()]
    if len(starts) != 1:
        raise ValueError(f"{kind} {name}: block found {len(starts)} times, expected once")
    end = next((j for j in range(starts[0] + 1, len(lines)) if _header(lines[j])), len(lines))
    pattern = re.compile(r"^(\s*" + re.escape(field) + r"\s*=\s*)(\S+)", re.I)
    hits = [(j, m) for j in range(starts[0] + 1, end) if (m := pattern.match(_code(lines[j])))]
    if len(hits) != 1:
        raise ValueError(f"{kind} {name}: {field} line found {len(hits)} times, expected once")
    j, m = hits[0]
    if _number(m.group(2)) != _number(old):
        raise ValueError(f"{kind} {name}: {field} is {m.group(2)}, expected {old} (has Chaos changed it?)")
    lines[j] = lines[j][:m.start(2)] + new + lines[j][m.end(2):]
    return "".join(lines)


def patch_files(raw):
    """{path: bytes} of Chaos's Weapon.ini and System.ini -> the same files with the four changes (latin-1)."""
    texts = {}
    for path, kind, name, field, old, new in CHANGES:
        texts[path] = set_field(texts.get(path) or raw[path].decode("latin-1"), kind, name, field, old, new)
    return {path: text.encode("latin-1") for path, text in texts.items()}


_MODULE = re.compile(r"^\s*Behavior\s*=\s*PointDefenseLaserUpdate\b", re.I)


def laser_modules(texts):
    """[(object name, ScanRange or None)] of every PointDefenseLaserUpdate module that fires one of the two lasers."""
    lasers = {w.lower() for w in LASERS}
    out = []
    for text in texts:
        obj, module = None, None
        for line in text.splitlines():
            h = _header(line)
            if h:
                obj, module = h[1], None
                continue
            code = _code(line)
            if module is None:
                if _MODULE.match(code):
                    module = {}
            elif code.strip().lower() == "end":
                if module.get("weapontemplate", "").lower() in lasers:
                    out.append((obj, _number(module.get("scanrange", ""))))
                module = None
            elif "=" in code:
                k, v = code.split("=", 1)
                module[k.strip().lower()] = (v.split() or [""])[0]
    return out


def scan_problems(texts):
    """Objects whose Avenger-laser module does not scan further than REACH (the engine wants ScanRange above the
    laser's reach); ["no object uses the Avenger lasers"] when none is found. [] means all is well."""
    modules = laser_modules(texts)
    if not modules:
        return ["no object uses the Avenger lasers"]
    return [f"{obj}: ScanRange {'missing' if scan is None else scan}, must be above {REACH}"
            for obj, scan in modules if scan is None or scan <= REACH]
