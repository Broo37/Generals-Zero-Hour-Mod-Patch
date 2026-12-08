"""Chaos Heavy Weapons Plant: the Tank General (Kwai) gets a "Heavy Weapons Plant", a renamed copy of his War Factory
($2000, 30 s, needs the Industrial Plant, one per player) that builds Chaos's V4 Launcher ($900, 15 s, range 800), so
he has an answer to the 550-range SCUD Launchers. More units later = one more Unit line in UNITS.

The game refuses a second CommandSet with an existing name (ControlBar.cpp parseCommandSetDefinition: INI_INVALID_DATA,
no start), so Kwai's dozer is a copy of Chaos's Dozer.ini pointing at our own copy of its button list plus the plant's
button. Everything else is new names in new files under Data\\INI\\CommandSet, CommandButton, Object and MappedImages,
which the engine loads next to Chaos's files (INI::loadFileDirectory). The plant's text labels go into Cameo Names'
and Tooltip Marks' Generals.str (only one Generals.str wins). Design:
docs/superpowers/specs/2026-12-08-heavy-weapons-plant-design.md
"""
import re

DOZER_INI = "Data\\INI\\Object\\China\\Tank\\Vehicles\\Dozer.ini"
WAR_FACTORY_INI = "Data\\INI\\Object\\China\\Tank\\Buildings\\WarFactory.ini"
PLANT_INI = "Data\\INI\\Object\\PRIVHeavyWeaponsPlant.ini"
SETS_INI = "Data\\INI\\CommandSet\\PRIVHeavyWeaponsPlant.ini"
BUTTONS_INI = "Data\\INI\\CommandButton\\PRIVHeavyWeaponsPlant.ini"
IMAGES_INI = "Data\\INI\\MappedImages\\TextureSize_512\\PRIVHeavyWeaponsPlant.ini"

CHAOS_DOZER_SET = "Tank_ChinaDozerCommandSet"
DOZER_SET = "PRIV_Tank_ChinaDozerCommandSet"
CHAOS_FACTORY = "Tank_ChinaWarFactory"
PLANT = "PRIV_Tank_ChinaHeavyWeaponsPlant"
PLANT_SET = "PRIV_Tank_HeavyWeaponsPlantCommandSet"
PLANT_SET_UPGRADE = "PRIV_Tank_HeavyWeaponsPlantCommandSetUpgrade"
PLANT_BUTTON = "PRIV_Command_ConstructHeavyWeaponsPlant"
PIC_PLANT = "PRIVHWP_Plant"
PIC_PLANT_PORTRAIT = "PRIVHWP_Plant_L"

NAME_LABEL, NAME_TEXT = "OBJECT:PRIVHeavyWeaponsPlant", "Heavy Weapons Plant"
BUTTON_LABEL, BUTTON_TEXT = "CONTROLBAR:PRIVConstructHeavyWeaponsPlant", "&Heavy Weapons Plant"
TIP_LABEL = "CONTROLBAR:PRIVTooltipHeavyWeaponsPlant"
TIP_TEXT = "Builds heavy long-range weapons. \\n \\n Power Required: 1"   # \n as the 2 characters, Chaos's format

COST = 2000
BUILD_TIME = 30.0
MAX_PLANTS = 1
REQUIRES = "Tank_ChinaIndustrialPlant"
DOZER_SLOT = 12


class PlantMismatch(ValueError):
    """Chaos is not as this add-on expects (a Chaos update changed it): nothing is written."""


def _code(line):
    """The line without its comment (';' or '//') and line end."""
    return re.split(r";|//", line.rstrip("\r\n"), maxsplit=1)[0]


def _swap(lines, field, old, new, count=1):
    """Lines whose code part is `<field> = <old>` get `new` as their value (spacing, comment and line end kept);
    PlantMismatch unless exactly `count` lines match. Changes `lines` in place."""
    pattern = re.compile(r"^(\s*" + re.escape(field) + r"\s*=\s*)" + re.escape(old) + r"(?=\s|;|//|$)")
    hits = [i for i, line in enumerate(lines) if pattern.match(_code(line)) and _code(line).split("=", 1)[1].strip() == old]
    if len(hits) != count:
        raise PlantMismatch(f"{field} = {old}: found {len(hits)} time(s), expected {count}")
    for i in hits:
        m = pattern.match(lines[i])
        lines[i] = m.group(1) + new + lines[i][m.end():]


def dozer_ini(text):
    """Chaos's Dozer.ini text with both `CommandSet = Tank_ChinaDozerCommandSet` values (the dozer's own and the
    "back from base defenses" CommandSetUpgrade's) pointing at DOZER_SET; every other byte unchanged."""
    lines = text.splitlines(keepends=True)
    _swap(lines, "CommandSet", CHAOS_DOZER_SET, DOZER_SET, count=2)
    return "".join(lines)


_HEADER = re.compile(r"^(Object)(\s+)(\S+)(\s*)$")


def plant_object(text):
    """Chaos's WarFactory.ini text (one Object, Tank_ChinaWarFactory) turned into the plant: name, DisplayName,
    BuildCost, BuildTime, Prerequisites, both CommandSets and both pictures, plus MaxSimultaneousOfType after the
    BuildTime line. PlantMismatch when any expected value is missing or doubled."""
    lines = text.splitlines(keepends=True)
    heads = [i for i, line in enumerate(lines) if _HEADER.match(_code(line))]
    if len(heads) != 1 or _HEADER.match(_code(lines[heads[0]])).group(3) != CHAOS_FACTORY:
        raise PlantMismatch(f"Object header: expected one 'Object {CHAOS_FACTORY}', found "
                            f"{[_code(lines[i]).strip() for i in heads]}")
    if any(re.match(r"^\s*MaxSimultaneousOfType\s*=", _code(line)) for line in lines):
        raise PlantMismatch(f"{CHAOS_FACTORY} already has a MaxSimultaneousOfType line")
    i = heads[0]
    m = _HEADER.match(lines[i])
    lines[i] = m.group(1) + m.group(2) + PLANT + lines[i][m.end(3):]
    for field, old, new in (("DisplayName", "OBJECT:WarFactory", NAME_LABEL),
                            ("BuildCost", "2000", str(COST)),
                            ("BuildTime", "15.0", f"{BUILD_TIME:.1f}"),
                            ("Object", "Tank_ChinaSupplyCenter", REQUIRES),
                            ("CommandSet", "Tank_ChinaWarFactoryCommandSet", PLANT_SET),
                            ("CommandSet", "Tank_ChinaWarFactoryCommandSetUpgrade", PLANT_SET_UPGRADE),
                            ("SelectPortrait", "SNWarFact_L", PIC_PLANT_PORTRAIT),
                            ("ButtonImage", "SNWarFact", PIC_PLANT)):
        _swap(lines, field, old, new)
    at = next(j for j, line in enumerate(lines) if re.match(r"^\s*BuildTime\s*=", _code(line)))
    eol = lines[at][len(lines[at].rstrip("\r\n")):] or "\r\n"
    lines.insert(at + 1, f"  MaxSimultaneousOfType = {MAX_PLANTS}" + eol)
    return "".join(lines)
