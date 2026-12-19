"""Chaos Heavy Weapons Plant: the Tank General (Kwai) gets a "Heavy Weapons Plant", a renamed copy of his War Factory
($2000, 30 s, needs the Industrial Plant, one per player) that builds Chaos's V4 Launcher ($900, 15 s, range 800), so
he has an answer to the 550-range SCUD Launchers. More units later = one more Unit line in UNITS.

The exe the user runs (GenLauncher's modded.exe, retail 1.04 code) reads button lists and buttons only from the single
files Data\\INI\\CommandSet.ini and Data\\INI\\CommandButton.ini (EA ControlBar.cpp ControlBar::init; the folder loading
is TheSuperHackers' engine only; 2026-12-08 final review). So the add-on carries copies of both: Chaos's CommandSet.ini
with the plant on slot 12 of Kwai's dozer list plus the plant's two lists, and Chaos's CommandButton.ini plus the
plant's two buttons. That CommandSet.ini also carries Tao's and plain China's dozer menus tidied into Kwai's two pages
(tools/dozer_tidy.py, 2026-12-19); with the add-on off, Chaos's order comes back. Cameo Names ships CommandButton.ini too and sorts first, so every Cameo Names look always carries
the same two buttons (a set naming a missing button stops the game: INI_INVALID_DATA). The plant object and its
pictures are new files in folders the exe loads whole (Data\\INI\\Object, MappedImages\\TextureSize_512). The plant's
picture is its own sheet, Art\\Textures\\PRIVHWP_Plant.tga, drawn from tools\\pictures\\heavy_weapons_plant.png
(Codex's drawing, the user's pick, 2026-12-08). The text labels go into Cameo Names' and Tooltip Marks' Generals.str
(only one Generals.str wins). Design: docs/superpowers/specs/2026-12-08-heavy-weapons-plant-design.md
"""
import collections
import os
import re

from PIL import Image

from tools import bigfile
from tools import cameo_names as cn
from tools import crazy_mod
from tools import dozer_tidy
from tools import tooltip_marks

COMMAND_SET_INI = "Data\\INI\\CommandSet.ini"
COMMAND_BUTTON_INI = "Data\\INI\\CommandButton.ini"
WAR_FACTORY_INI = "Data\\INI\\Object\\China\\Tank\\Buildings\\WarFactory.ini"
PLANT_INI = "Data\\INI\\Object\\PRIVHeavyWeaponsPlant.ini"
IMAGES_INI = "Data\\INI\\MappedImages\\TextureSize_512\\PRIVHeavyWeaponsPlant.ini"

CHAOS_DOZER_SET = "Tank_ChinaDozerCommandSet"
CHAOS_FACTORY = "Tank_ChinaWarFactory"
PLANT = "PRIV_Tank_ChinaHeavyWeaponsPlant"
PLANT_SET = "PRIV_Tank_HeavyWeaponsPlantCommandSet"
PLANT_SET_UPGRADE = "PRIV_Tank_HeavyWeaponsPlantCommandSetUpgrade"
PLANT_BUTTON = "PRIV_Command_ConstructHeavyWeaponsPlant"
PIC_PLANT = "PRIVHWP_Plant"
PIC_PLANT_PORTRAIT = "PRIVHWP_Plant_L"

NAME_LABEL, NAME_TEXT = "OBJECT:PRIVHeavyWeaponsPlant", "Heavy Weapons Plant"
# hotkey V (the user's pick, 2026-12-08): H is the game's "jump to Command Center" key (Chaos's CommandMap.ini)
BUTTON_LABEL, BUTTON_TEXT = "CONTROLBAR:PRIVConstructHeavyWeaponsPlant", "Hea&vy Weapons Plant"
TIP_LABEL = "CONTROLBAR:PRIVTooltipHeavyWeaponsPlant"
TIP_TEXT = "Builds heavy long-range weapons. \\n \\n Power Required: 1"   # \n as the 2 characters, Chaos's format

COST = 2000
BUILD_TIME = 30.0
MAX_PLANTS = 1
REQUIRES = "Tank_ChinaIndustrialPlant"
DOZER_SLOT = 12

# One line per unit the plant builds: its slot on the plant's panel (1-12), our build button, the unit, the button's
# name label (Chaos's), the Chaos tooltip label whose text we copy, our tooltip label, our picture name and the Chaos
# picture it copies. A future unit = one more line here (and a rebuild of this add-on, Cameo Names and Tooltip Marks).
Unit = collections.namedtuple("Unit", "slot button object text_label tip_from tip_label picture picture_from")
UNITS = (
    Unit(1, "PRIV_Command_ConstructV4Launcher", "Spec_ChinaVehicleV4Launcher", "CONTROLBAR:ConstructChinaVehicleV4",
         "CONTROLBAR:TooltipChinaBuildV4", "CONTROLBAR:PRIVTooltipV4Launcher", "PRIVHWP_V4", "SACTomahawk"),
)

# Crazy super tanks (2026-12-18, docs/superpowers/specs/2026-12-18-crazy-super-tanks-design.md): two units from Crazy
# Mod, read from its archives in the git-ignored sources folder (private use only). The unit, its button's text and
# tooltip labels and its picture are Crazy's own names; tools/crazy_mod.py copies the blocks and files they need.
CRAZY_DIR = r"D:\PROJECTFILE\Project_AI\cnc-generals\sources\crazy-mod"
# picture_from: the Chaos/Zero Hour picture ours copies (like the V4's), or None when the picture is Crazy's own
CrazyUnit = collections.namedtuple("CrazyUnit", "slot button object text_label tip_label picture picture_from")
CRAZY_UNITS = (
    CrazyUnit(2, "PRIV_Command_ConstructLeadBeam", "ChinaTankUberGattling", "CONTROLBAR:ConstructChinaTankLeadBeam",
              "CONTROLBAR:ToolTipChinaBuildLeadBeam", "LeadBeam", None),
    CrazyUnit(3, "PRIV_Command_ConstructGattlinglord", "Tank_ChinaTankUberGattling",
              "CONTROLBAR:ConstructChinaTankGattlinglord", "CONTROLBAR:ToolTipChinaBuildGattlinglord",
              "PRIVHWP_Gattlinglord", "SNEmpTank"),      # Crazy used SNEmpTank; a name of our own keeps Chaos's cells
)
_CRAZY = []


def _crazy(crazy=None):
    """The given Crazy reader, else one for CRAZY_DIR (read once); CrazyMismatch when its archives are missing."""
    if crazy is not None:
        return crazy
    if not _CRAZY:
        _CRAZY.append(crazy_mod.Crazy(CRAZY_DIR))
    return _CRAZY[0]


def _crazy_fields(block):
    """[(field, value)] of a Crazy block's own lines (between its header and its End)."""
    out = []
    for line in block.text.splitlines()[1:-1]:
        code = _code(line)
        if "=" in code:
            k, v = code.split("=", 1)
            out.append((k.strip(), v.strip()))
    return out


def _crazy_sets(chaos, crazy):
    """Crazy's own button lists the two tanks name (CommandSet fields of their objects) that Chaos lacks."""
    out = []
    for u in CRAZY_UNITS:
        text = crazy.blocks[("object", u.object.lower())].text
        for name in re.findall(r"^\s*CommandSet\s*=\s*(\S+)", text, re.M):
            key = ("commandset", name.lower())
            if name.lower() not in chaos.ini["CommandSet"] and key in crazy.blocks and crazy.blocks[key] not in out:
                out.append(crazy.blocks[key])
    for b in out:
        for _slot, button in _crazy_fields(b):
            if button.lower() not in chaos.ini["CommandButton"]:
                raise PlantMismatch(f"Crazy's {b.name} names {button}, which Chaos lacks")
    return out


def _crazy_pictures(chaos, crazy):
    """Crazy's MappedImage blocks of the tanks' pictures that Chaos lacks."""
    out = []
    for u in CRAZY_UNITS:
        if u.picture_from:
            continue
        b = crazy.blocks.get(("mappedimage", u.picture.lower()))
        if b is None:
            raise PlantMismatch(f"picture {u.picture} is in neither Chaos nor Crazy Mod")
        out.append(b)
    return out


FACTORY_BUTTON = "Tank_Command_ConstructChinaWarFactory"   # the plant's dozer button copies this one's fields
# (Chaos's War Factory set, our plant set, the slots both must have): the plant keeps the factory's Mines and Sell
FACTORY_SETS = (("Tank_ChinaWarFactoryCommandSet", PLANT_SET, {13: "Command_UpgradeChinaMines", 14: "Command_Sell"}),
                ("Tank_ChinaWarFactoryCommandSetUpgrade", PLANT_SET_UPGRADE,
                 {13: "Command_UpgradeEMPMines", 14: "Command_Sell"}))
# the plant's button and portrait both show its own picture: a 120 x 96 cut (Cameo Names' cell size) at the top left
# of a 128 x 128 sheet (power-of-two, like every game texture), drawn from a 5:4 master in the repo
PICTURE_SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pictures", "heavy_weapons_plant.png")
TEXTURE = "PRIVHWP_Plant.tga"
TEXTURE_PATH = "Art\\Textures\\" + TEXTURE
TEXTURE_SIZE = 128
COMMENT = "; Chaos Heavy Weapons Plant: generated by build_heavy_weapons_plant.py from Chaos v49 (do not edit)"
EOL = "\r\n"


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


_SLOT = re.compile(r"^(\s*)(\d+)(\s*=\s*)\S+")


def dozer_slot(text):
    """Chaos's CommandSet.ini text with `12 = PRIV_Command_ConstructHeavyWeaponsPlant` added to Kwai's dozer list
    (before its first higher slot, else before its End, spaced like its neighbour); every other byte unchanged.
    PlantMismatch unless that list is there once and slot 12 is empty."""
    lines = text.splitlines(keepends=True)
    heads = [i for i, line in enumerate(lines)
             if _code(line).split() == ["CommandSet", CHAOS_DOZER_SET]]
    if len(heads) != 1:
        raise PlantMismatch(f"CommandSet {CHAOS_DOZER_SET}: found {len(heads)} time(s), expected 1")
    end = next((j for j in range(heads[0] + 1, len(lines)) if _code(lines[j]).strip().lower() == "end"), None)
    if end is None:
        raise PlantMismatch(f"CommandSet {CHAOS_DOZER_SET} has no End")
    slots = {j: _SLOT.match(_code(lines[j])) for j in range(heads[0] + 1, end)}
    slots = {j: m for j, m in slots.items() if m}
    if any(int(m.group(2)) == DOZER_SLOT for m in slots.values()):
        raise PlantMismatch(f"{CHAOS_DOZER_SET} slot {DOZER_SLOT} is taken")
    at = next((j for j, m in slots.items() if int(m.group(2)) > DOZER_SLOT), end)
    near = slots.get(at) or (slots[max(slots)] if slots else None)
    pad, sep = (near.group(1), near.group(3)) if near else ("  ", " = ")
    width = len(near.group(2)) if near else 0
    eol = lines[at][len(lines[at].rstrip("\r\n")):] or EOL
    lines.insert(at, f"{pad}{str(DOZER_SLOT).rjust(width)}{sep}{PLANT_BUTTON}{eol}")
    return "".join(lines)


def append_blocks(text, blocks):
    """A Chaos INI text with our blocks after it: a line end first when it ends without one, then a blank line."""
    if not text.endswith("\n"):
        text += EOL
    return text + EOL + blocks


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


# ---------------------------------------------------------------- the new files, from the installed Chaos

def _block(chaos, kind, name):
    b = chaos.ini[kind].get(name.lower())
    if not b:
        raise PlantMismatch(f"{kind} {name} not found in Chaos")
    return b


def _slots(chaos, name):
    return {int(k): v for k, v in cn._fields(_block(chaos, "CommandSet", name)["lines"])}


def _file(blocks):
    """A generated INI file: our comment line, then each (kind, name, [(field, value)]) block; CRLF."""
    out = [COMMENT, ""]
    for kind, name, fields in blocks:
        out += [f"{kind} {name}"] + [f"  {k} = {v}" for k, v in fields] + ["End", ""]
    return EOL.join(out)


def plant_sets(chaos):
    """Our comment and the plant's two button lists (units + the War Factory's Mines and Sell)."""
    blocks = []
    every = UNITS + CRAZY_UNITS
    units = {u.slot: u.button for u in every}
    if len(units) != len(every) or not all(1 <= s <= 12 for s in units):
        raise PlantMismatch(f"unit slots must be distinct and 1-12: {[u.slot for u in every]}")
    for chaos_set, ours, kept in FACTORY_SETS:
        theirs = _slots(chaos, chaos_set)
        if {s: theirs.get(s) for s in kept} != kept:
            raise PlantMismatch(f"{chaos_set} slots {sorted(kept)}: expected {kept}, found "
                                f"{ {s: theirs.get(s) for s in kept} }")
        blocks.append(("CommandSet", ours, sorted({**units, **kept}.items())))
    return _file(blocks)


def command_set_ini(chaos, crazy=None):
    """Chaos's CommandSet.ini with Tao's and plain China's dozer lists tidied like Kwai's (dozer_tidy; this file is
    the only CommandSet.ini the exe reads, so the tidy rides here), the plant on slot 12 of Kwai's dozer list, then the
    plant's two lists and the Crazy tanks' own lists (Crazy's blocks as written)."""
    dozer_tidy.check_chaos(chaos)
    extra = "".join(EOL + b.text for b in _crazy_sets(chaos, _crazy(crazy)))
    return append_blocks(dozer_slot(dozer_tidy.tidy(_raw(chaos, COMMAND_SET_INI))), plant_sets(chaos) + extra)


def command_buttons(chaos):
    """The dozer's plant button (Chaos's War Factory button with our object, text and picture) and one build button
    per unit."""
    fields = cn._fields(_block(chaos, "CommandButton", FACTORY_BUTTON)["lines"])
    if dict(fields).get("Command") != "DOZER_CONSTRUCT":
        raise PlantMismatch(f"{FACTORY_BUTTON}: Command is {dict(fields).get('Command')}, expected DOZER_CONSTRUCT")
    ours = {"Object": PLANT, "TextLabel": BUTTON_LABEL, "DescriptLabel": TIP_LABEL, "ButtonImage": PIC_PLANT}
    if set(ours) - set(dict(fields)):
        raise PlantMismatch(f"{FACTORY_BUTTON} lacks {sorted(set(ours) - set(dict(fields)))}")
    blocks = [("CommandButton", PLANT_BUTTON, [(k, ours.get(k, v)) for k, v in fields])]
    for u in UNITS:
        blocks.append(("CommandButton", u.button, [
            ("Command", "UNIT_BUILD"), ("UnitSpecificSound", "MoneyWithdraw"), ("Object", u.object),
            ("TextLabel", u.text_label), ("ButtonImage", u.picture), ("ButtonBorderType", "BUILD"),
            ("DescriptLabel", u.tip_label)]))
    for u in CRAZY_UNITS:
        blocks.append(("CommandButton", u.button, [
            ("Command", "UNIT_BUILD"), ("UnitSpecificSound", "MoneyWithdraw"), ("Object", u.object),
            ("TextLabel", u.text_label), ("ButtonImage", u.picture), ("ButtonBorderType", "BUILD"),
            ("DescriptLabel", u.tip_label)]))
    return _file(blocks)


def command_button_ini(chaos):
    """Chaos's CommandButton.ini, then the plant's two buttons (the game's copy while no Cameo Names look is on)."""
    return append_blocks(_raw(chaos, COMMAND_BUTTON_INI), command_buttons(chaos))


# (our picture, the Chaos/Zero Hour picture it copies): the Gattlinglord's portrait (crazy_mod.PICTURE_FIELDS)
CRAZY_PORTRAITS = (("PRIVHWP_Gattlinglord_L", "SNEmpTank_L"),)


def _pictures():
    return [PIC_PLANT, PIC_PLANT_PORTRAIT] + [u.picture for u in UNITS + CRAZY_UNITS] + [p for p, _ in CRAZY_PORTRAITS]


def mapped_images(chaos, crazy=None):
    """Our picture names: the plant's two on our own sheet, each unit's a plain copy of a Chaos picture (Cameo Names
    redraws them all with names)."""
    w, h = cn.CELL
    ours = [("Texture", TEXTURE), ("TextureWidth", str(TEXTURE_SIZE)), ("TextureHeight", str(TEXTURE_SIZE)),
            ("Coords", f"Left:0 Top:0 Right:{w} Bottom:{h}"), ("Status", "NONE")]
    return _file([("MappedImage", p, ours) for p in (PIC_PLANT, PIC_PLANT_PORTRAIT)] +
                 [("MappedImage", u.picture, cn._fields(_block(chaos, "MappedImage", u.picture_from)["lines"]))
                  for u in UNITS + tuple(u for u in CRAZY_UNITS if u.picture_from)] +
                 [("MappedImage", p, cn._fields(_block(chaos, "MappedImage", src)["lines"])) for p, src in CRAZY_PORTRAITS] +
                 [("MappedImage", b.name, _crazy_fields(b)) for b in _crazy_pictures(chaos, _crazy(crazy))])


def plant_picture():
    """The plant's picture at the 120 x 96 cell size, RGB."""
    with Image.open(PICTURE_SOURCE) as im:
        return im.convert("RGB").resize(cn.CELL, Image.LANCZOS)


def texture():
    """The plant's picture sheet: TEXTURE_SIZE square, the picture at the top left, black around it; a TGA like
    Chaos's sheets."""
    sheet = Image.new("RGB", (TEXTURE_SIZE, TEXTURE_SIZE))
    sheet.paste(plant_picture(), (0, 0))
    return cn.tga_bytes(sheet)


# the tanks have no build limit (user, 2026-12-18; crazy_mod.unlimit): this line of both Crazy tooltips goes
CRAZY_TIP_DROP = " Build Limit: 1 \\n"


def labels(strings, crazy=None):
    """{label as written: text}: the plant's 3 texts and, per unit, Chaos's tooltip text under our tooltip label
    (Chaos's words kept). `strings`: {label lower-case: text} of a Generals.str."""
    out = {NAME_LABEL: NAME_TEXT, BUTTON_LABEL: BUTTON_TEXT, TIP_LABEL: TIP_TEXT}
    for u in UNITS:
        if u.tip_from.lower() not in strings:
            raise PlantMismatch(f"Generals.str has no {u.tip_from}")
        out[u.tip_label] = strings[u.tip_from.lower()]
    crazy = _crazy(crazy)
    for u in CRAZY_UNITS:
        name = re.search(r"^\s*DisplayName\s*=\s*(\S+)", crazy.blocks[("object", u.object.lower())].text, re.M)
        for label in ([name.group(1)] if name else []) + [u.text_label, u.tip_label]:
            if label.lower() not in crazy.strings:
                raise PlantMismatch(f"Crazy Mod's Generals.str has no {label}")
            text = crazy.strings[label.lower()]
            if label == u.tip_label:
                if text.count(CRAZY_TIP_DROP) != 1:
                    raise PlantMismatch(f"Crazy Mod's {label} has no single '{CRAZY_TIP_DROP}'")
                text = text.replace(CRAZY_TIP_DROP, "")
            out[label] = text
    return out


def append_labels(text, crazy=None):
    """A Generals.str text with our labels appended (texts read from that same text, so Tooltip Marks' marks stay)."""
    entries = cn.str_entries(text)
    ours = labels(entries, crazy)
    there = [label for label in ours if label.lower() in entries]
    if there:
        raise PlantMismatch(f"Generals.str already has {there}")
    return cn.append_tips(text, ours)


def _check_names(chaos, crazy):
    ours = {"Object": [PLANT] + [u.object for u in CRAZY_UNITS], "CommandSet": [PLANT_SET, PLANT_SET_UPGRADE],
            "CommandButton": [PLANT_BUTTON] + [u.button for u in UNITS + CRAZY_UNITS],
            "MappedImage": _pictures()}
    taken = [f"{kind} {n}" for kind, names in ours.items() for n in names if n.lower() in chaos.ini[kind]]
    taken += [label for label in labels(chaos.strings, crazy) if label.lower() in chaos.strings]
    taken += [p for p in (PLANT_INI, IMAGES_INI, crazy_mod.OBJECT_INI) if p.lower() in chaos.ini_files]
    try:                                    # a sheet of that name in Chaos or the game: the picture reader finds it
        chaos.picture({"Texture": TEXTURE})
        taken.append(TEXTURE_PATH)
    except KeyError:
        pass
    if taken:
        raise PlantMismatch(f"already in Chaos or Zero Hour: {taken}")
    for obj in [REQUIRES] + [u.object for u in UNITS]:
        _block(chaos, "Object", obj)
    missing = [u.text_label for u in UNITS if u.text_label.lower() not in chaos.strings]
    if missing:
        raise PlantMismatch(f"Generals.str has no {missing}")


def _raw(chaos, path):
    if path.lower() not in chaos.ini_files:
        raise PlantMismatch(f"{path} not found in Chaos")
    return bigfile.read_file(*chaos.ini_files[path.lower()]).decode("latin-1")


def build_files(chaos, crazy=None):
    """{archive path: bytes}: the button lists and buttons (Chaos's files + ours), the plant object and its pictures
    (INI in Latin-1), the plant's picture sheet, and the Crazy tanks (their INI file, models, textures, sounds)."""
    crazy = _crazy(crazy)
    _check_names(chaos, crazy)
    texts = {COMMAND_SET_INI: command_set_ini(chaos, crazy),
             COMMAND_BUTTON_INI: command_button_ini(chaos),
             PLANT_INI: COMMENT + EOL + plant_object(_raw(chaos, WAR_FACTORY_INI)),
             IMAGES_INI: mapped_images(chaos, crazy)}
    blocks = crazy_mod.unhero(crazy_mod.unlimit(crazy_mod.for_kwai(crazy_mod.repicture(crazy_mod.toughen(
        crazy_mod.closure(crazy, chaos))))))
    art = crazy_mod.assets(crazy, blocks, crazy_mod.game_paths(chaos), pictures=_crazy_pictures(chaos, crazy))
    return {**{p: t.encode("latin-1") for p, t in texts.items()}, TEXTURE_PATH: texture(),
            crazy_mod.OBJECT_INI: crazy_mod.object_ini(blocks), **art}


def overlay(chaos, crazy=None):
    """(files, labels) for Cameo Names' reader (Chaos.add_overlay): the plant's INI files and text labels, the texts
    copied from Tooltip Marks' marked Generals.str (Chaos's V4 tooltip has Strong/Weak lines), as its own copy has."""
    str_files, _counts = tooltip_marks.build_files(chaos.generals_str(),
                                                   inline_ok=getattr(chaos, "INLINE_STRONG_WEAK_OK", False))
    return build_files(chaos, crazy), labels(cn.str_entries(str_files[tooltip_marks.STR_NAME].decode("latin-1")), crazy)
