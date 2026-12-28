import copy
import difflib
import glob
import io
import os
import re
import tempfile
import unittest

from tests.paths import CHAOS_INI_GIB, GAME_DIR, HAVE_CHAOS_INI
from tools import bigfile
from tools import cameo_names as cn
from tools import crazy_mod
from tools import dozer_tidy
from tools import heavy_weapons_plant as hwp
from tools import hwp_missile

CHAOS_DIR = os.path.dirname(CHAOS_INI_GIB)
ADDONS_DIR = os.path.join(GAME_DIR, "GLM", "Shockwave Chaos Mod", "Addons")
MODDED_EXE = os.path.join(GAME_DIR, "modded.exe")      # the exe GenLauncher starts (ModdedExe: true): retail 1.04 code

CRAZY_SETS = ["CommandSet ChinaTankLeadBeamCommandSet", "CommandSet Tank_ChinaTankUberGattDefaultCommandSet"]
CRAZY_LABELS = ("OBJECT:LeadBeam", "OBJECT:Gattlinglord", "CONTROLBAR:ConstructChinaTankLeadBeam",
                "CONTROLBAR:ToolTipChinaBuildLeadBeam", "CONTROLBAR:ConstructChinaTankGattlinglord",
                "CONTROLBAR:ToolTipChinaBuildGattlinglord")
SOUNDS_FOLDER = "data\\audio\\sounds"


def _unit_label_keys():
    """Every label the Crazy units bring (names, build buttons, tooltips, our texts): checked one by one in
    tests/test_hwp_every_general.py."""
    crazy = hwp._crazy()
    keys = set(hwp.OUR_TEXTS)
    for u in hwp.CRAZY_UNITS:
        name = re.search(r"(?m)^\s*DisplayName\s*=\s*(\S+)", hwp._crazy_object(crazy, u.object).text)
        keys |= {name.group(1), u.text_label, u.tip_label}
    for b in hwp._crazy_unit_buttons(crazy):             # the copied Crazy buttons' texts (M.R.L.S., Major Nuker...)
        keys |= {v for k, v in hwp._crazy_fields(b) if k in ("TextLabel", "DescriptLabel")}
    return keys

SETS = ("CommandSet Tank_ChinaBarracksCommandSet\r\n"
        "  1  = Tank_Command_ConstructChinaInfantryRedguard\r\n"
        "End\r\n"
        "\r\n"
        "CommandSet Tank_ChinaDozerCommandSet\r\n"
        "  1  = Tank_Command_ConstructChinaPowerPlant\r\n"
        " 11  = Spec_Command_ConstructChinaRadarJammingHeadquarters ; jammer\r\n"
        " 13  = Command_ChinaSwitchToBaseDefenses\r\n"
        " 17  = Tank_Command_ConstructChinaSpeakerTower\r\n"
        "END\r\n"
        "\r\n"
        "CommandSet Tank_ChinaDozerBaseDefenseCommandSet\r\n"
        "  1  = Tank_Command_ConstructChinaBunker\r\n"
        "End")                                   # Chaos's files may end without a line end

FACTORY = ("Object Tank_ChinaWarFactory\r\n"
           "  SelectPortrait         = SNWarFact_L\r\n"
           "  ButtonImage            = SNWarFact\r\n"
           "  DisplayName      = OBJECT:WarFactory\r\n"
           "  Prerequisites\r\n"
           "    Object = Tank_ChinaSupplyCenter\r\n"
           "  End\r\n"
           "  BuildCost        = 2000\r\n"
           "  BuildTime        = 15.0           ; in seconds\r\n"
           "  CommandSet       = Tank_ChinaWarFactoryCommandSet\r\n"
           "  Behavior = CommandSetUpgrade ModuleTag_25\r\n"
           "    CommandSet = Tank_ChinaWarFactoryCommandSetUpgrade\r\n"
           "    TriggeredBy = Upgrade_ChinaMines\r\n"
           "  End\r\n"
           "  Draw                = W3DModelDraw ModuleTag_01\r\n"     # the body the roof missile was placed on
           "    DefaultConditionState\r\n"
           "      Model           = NBWarFact  \r\n"
           "    End\r\n"
           "  End\r\n"
           "End\r\n")

# (field shown in the error, the line as in FACTORY) for the 9 values plant_object expects
PLANT_LINES = (("Object", "Object Tank_ChinaWarFactory\r\n"),
               ("DisplayName", "  DisplayName      = OBJECT:WarFactory\r\n"),
               ("BuildCost", "  BuildCost        = 2000\r\n"),
               ("BuildTime", "  BuildTime        = 15.0           ; in seconds\r\n"),
               ("Object", "    Object = Tank_ChinaSupplyCenter\r\n"),
               ("CommandSet", "  CommandSet       = Tank_ChinaWarFactoryCommandSet\r\n"),
               ("CommandSet", "    CommandSet = Tank_ChinaWarFactoryCommandSetUpgrade\r\n"),
               ("SelectPortrait", "  SelectPortrait         = SNWarFact_L\r\n"),
               ("ButtonImage", "  ButtonImage            = SNWarFact\r\n"))


class TextChangeTests(unittest.TestCase):
    def test_dozer_slot_inserted_before_13(self):
        got = hwp.dozer_slot(SETS)
        self.assertEqual(got, SETS.replace(" 13  = Command_ChinaSwitchToBaseDefenses\r\n",
                                           " 12  = PRIV_Command_ConstructHeavyWeaponsPlant\r\n"
                                           " 13  = Command_ChinaSwitchToBaseDefenses\r\n"))

    def test_dozer_slot_before_end_when_no_higher_slot(self):
        text = SETS.replace(" 13  = Command_ChinaSwitchToBaseDefenses\r\n", "").replace(
            " 17  = Tank_Command_ConstructChinaSpeakerTower\r\n", "")
        got = hwp.dozer_slot(text)
        self.assertIn(" 11  = Spec_Command_ConstructChinaRadarJammingHeadquarters ; jammer\r\n"
                      " 12  = PRIV_Command_ConstructHeavyWeaponsPlant\r\nEND\r\n", got)
        self.assertEqual(len(got.splitlines()), len(text.splitlines()) + 1)

    def test_dozer_slot_refuses(self):
        taken = SETS.replace(" 13  =", " 12  = Command_Sell\r\n 13  =")
        doubled = SETS + "\r\n\r\nCommandSet Tank_ChinaDozerCommandSet\r\n  1 = X\r\nEnd\r\n"
        missing = SETS.replace("CommandSet Tank_ChinaDozerCommandSet", "CommandSet Tank_ChinaOtherCommandSet")
        for text in (taken, doubled, missing):
            with self.assertRaises(hwp.PlantMismatch):
                hwp.dozer_slot(text)

    def test_append_blocks_adds_a_line_end_first(self):
        got = hwp.append_blocks(SETS, "; ours\r\n\r\nCommandSet X\r\n  1 = Y\r\nEnd\r\n")
        self.assertEqual(got, SETS + "\r\n\r\n; ours\r\n\r\nCommandSet X\r\n  1 = Y\r\nEnd\r\n")
        self.assertEqual(hwp.append_blocks(SETS + "\r\n", "Z\r\n"), SETS + "\r\n\r\nZ\r\n")

    def test_plant_fields(self):
        got = hwp.plant_object(FACTORY)
        lines = got.split("\r\n")
        self.assertEqual(lines[0], "Object PRIV_Tank_ChinaHeavyWeaponsPlant")
        for line in ("  DisplayName      = OBJECT:PRIVHeavyWeaponsPlant",
                     "  BuildCost        = 2000",
                     "  BuildTime        = 30.0           ; in seconds",
                     "    Object = Tank_ChinaIndustrialPlant",
                     "  CommandSet       = PRIV_Tank_HeavyWeaponsPlantCommandSet",
                     "    CommandSet = PRIV_Tank_HeavyWeaponsPlantCommandSetUpgrade",
                     "  SelectPortrait         = PRIVHWP_Plant_L",
                     "  ButtonImage            = PRIVHWP_Plant"):
            self.assertIn(line, lines)
        at = lines.index("  BuildTime        = 30.0           ; in seconds")
        self.assertEqual(lines[at + 1], "  MaxSimultaneousOfType = 1")
        # + the missile's Draw module before the final End (Kwai's is a China plant, 2026-12-21)
        self.assertEqual(len(got.split("\r\n")), len(FACTORY.split("\r\n")) + 1 + len(hwp_missile.DRAW_LINES))
        self.assertTrue(got.endswith(hwp_missile.draw_block("\r\n") + "End\r\n"))

    def test_plant_every_command_set_line(self):
        # 2026-12-19 (every general): each CommandSet / CommandSetAlt line goes to its twin, however many there are
        # (plain China's War Factory names 4 lists on 5 lines, 2 of them CommandSetAlt)
        extra = "    CommandSetAlt = Tank_ChinaWarFactoryCommandSetUpgrade_BMProduction\r\n"
        text = FACTORY.replace("    TriggeredBy", extra + extra + "    TriggeredBy")
        got = hwp.plant_object(text).split("\r\n")
        self.assertEqual(got.count("    CommandSetAlt = PRIV_Tank_HeavyWeaponsPlantCommandSetUpgrade_BMProduction"), 2)
        self.assertNotIn("Tank_ChinaWarFactory", "".join(got[1:]))

    def test_plant_refuses(self):
        for field, line in PLANT_LINES:
            if field == "CommandSet":      # every CommandSet line goes to its twin: see the test above and below
                continue
            for text in (FACTORY.replace(line, ""), FACTORY.replace(line, line + line)):
                with self.subTest(field=field, line=line, doubled=len(text) > len(FACTORY)):
                    with self.assertRaises(hwp.PlantMismatch) as cm:
                        hwp.plant_object(text)
                    self.assertIn(field, str(cm.exception))
        with self.assertRaises(hwp.PlantMismatch) as cm:
            hwp.plant_object(FACTORY.replace("  BuildCost", "  MaxSimultaneousOfType = 3\r\n  BuildCost"))
        self.assertIn("MaxSimultaneousOfType", str(cm.exception))
        with self.assertRaises(hwp.PlantMismatch):
            hwp.plant_object(FACTORY + "Object Tank_ChinaOther\r\nEnd\r\n")
        no_sets = FACTORY.replace(PLANT_LINES[5][1], "").replace(PLANT_LINES[6][1], "")
        with self.assertRaises(hwp.PlantMismatch) as cm:
            hwp.plant_object(no_sets)
        self.assertIn("CommandSet", str(cm.exception))
        with self.assertRaises(hwp.PlantMismatch) as cm:          # not the side's factory look (a Chaos change)
            hwp.plant_object(FACTORY.replace("SNWarFact_L", "SNOther_L"))
        self.assertIn("SelectPortrait", str(cm.exception))

    def test_mismatch_is_value_error(self):
        self.assertTrue(issubclass(hwp.PlantMismatch, ValueError))


def _text(files, path):
    return files[path].decode("latin-1")


def _chaos_text(chaos, path):
    return bigfile.read_file(*chaos.ini_files[path.lower()]).decode("latin-1")


def _slots(block):
    return {int(k): v for k, v in cn._fields(block["lines"])}


def _with_ini(chaos, kind, name, block):
    """A shallow copy of the reader whose INI has `block` as <kind> <name> (None: removed)."""
    fake = copy.copy(chaos)
    fake.ini = dict(chaos.ini)
    fake.ini[kind] = dict(chaos.ini[kind])
    if block is None:
        del fake.ini[kind][name.lower()]
    else:
        fake.ini[kind][name.lower()] = block
    return fake


def _hotkey(text):
    m = re.search(r"&(\w)", text or "")
    return m.group(1).lower() if m else None


def _tail(files, path, chaos_text):
    """Our text after Chaos's copy of the file (the appended plant blocks)."""
    ours = _text(files, path)
    return ours[len(chaos_text):]


def retail_reads(exe_path):
    """Lower-case Data\\INI paths named in the retail exe: single files (.ini) and folders it loads whole; plus
    art\\textures and art\\w3d, the folders it finds pictures and models in by file name (written "Art/Textures/")."""
    with open(exe_path, "rb") as f:
        data = f.read()
    reads = {m.group(0).decode("latin-1").lower().replace("%d", "512")
             for m in re.finditer(rb"Data\\INI\\[A-Za-z0-9_\\.%]+", data)}
    if re.search(rb"Art[\\/]Textures[\\/]", data):
        reads.add("art\\textures")
    if re.search(rb"Art[\\/]W3D[\\/]", data):            # models, found by file name (Crazy super tanks)
        reads.add("art\\w3d")
    return reads


def retail_parse(texts):
    """cn.parse_ini of End-closed blocks (CommandSet, CommandButton) read like the game reads them: a header line may
    start with spaces (cn.parse_ini wants it in column 0)."""
    return cn.parse_ini("\n".join(line.lstrip() for line in t.splitlines()) for t in texts)


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos v49 not installed")
class ChaosPlantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)
        cls.files = hwp.build_files(cls.chaos)
        cls.labels = hwp.labels(cls.chaos.strings)
        cls.chaos_sets = _chaos_text(cls.chaos, hwp.COMMAND_SET_INI)
        cls.chaos_buttons = cls.chaos.command_button_ini().decode("latin-1")
        cls.ini = [p for p in sorted(cls.files) if p.lower().endswith(".ini")]
        cls.ours = cn.parse_ini(_text(cls.files, p) for p in cls.ini)
        texts = {k: bigfile.read_file(a, n).decode("latin-1") for k, (a, n) in cls.chaos.ini_files.items()}
        texts.update({p.lower(): _text(cls.files, p) for p in cls.ini})
        cls.merged = cn.parse_ini(texts[k] for k in sorted(texts))

    def test_paths(self):
        plant = [hwp.COMMAND_SET_INI, hwp.COMMAND_BUTTON_INI, hwp.IMAGES_INI, *hwp.TEXTURE_PATHS.values(),
                 crazy_mod.OBJECT_INI] + [hwp.plant_ini(p) for p in hwp.PLANTS]     # 12 plants (2026-12-19)
        self.assertIn(hwp.PLANT_INI, plant)
        self.assertEqual(sorted(set(self.files) - set(plant)),
                         sorted(p for p in self.files if p.lower().startswith(("art\\w3d\\", "art\\textures\\",
                                                                              "data\\audio\\sounds\\"))
                                and p not in plant))
        self.assertTrue(set(plant) <= set(self.files))
        self.assertEqual(hwp.TEXTURE_PATH, "Art\\Textures\\PRIVHWP_Plant.tga")

    @unittest.skipUnless(os.path.exists(MODDED_EXE), "modded.exe not found")
    def test_paths_are_read_by_the_retail_exe(self):
        # 2026-12-08 final review: modded.exe (retail 1.04 code) reads Data\INI\CommandSet.ini and CommandButton.ini as
        # single files, never Data\INI\CommandSet\ or CommandButton\ folders (only TheSuperHackers' engine does)
        reads = retail_reads(MODDED_EXE)
        self.assertIn("data\\ini\\commandset.ini", reads)
        self.assertNotIn("data\\ini\\commandset", reads)
        folders = {r for r in reads if not r.endswith(".ini")}
        folders.add(SOUNDS_FOLDER)          # AudioSettings.ini: AudioRoot Data\Audio + SoundsFolder Sounds
        for path in self.files:
            p = path.lower()
            self.assertTrue(p in reads or any(p.startswith(f + "\\") for f in folders), path)

    def test_generated_format(self):
        # our own files and the blocks we append are CRLF only; the Chaos copies keep Chaos's mixed CRLF / LF lines
        for path in (hwp.PLANT_INI, hwp.IMAGES_INI):
            text = _text(self.files, path)
            self.assertNotIn("\n", text.replace("\r\n", ""), path)
            first = text.split("\r\n")[0]
            self.assertTrue(first.startswith("; ") and "build_heavy_weapons_plant.py" in first and "v49" in first, path)
        for path in (hwp.COMMAND_SET_INI, hwp.COMMAND_BUTTON_INI):      # Chaos's file, then our comment and blocks
            text = _text(self.files, path)
            self.assertEqual(text.count(hwp.COMMENT), 1, path)
            tail = text[text.index(hwp.COMMENT):]
            self.assertNotIn("\n", tail.replace("\r\n", ""), path)
            self.assertTrue(text[:text.index(hwp.COMMENT)].endswith("\r\n\r\n"), path)   # a blank line before it

    def test_command_set_diff(self):
        # Chaos's file with Tao's and plain China's dozer lists tidied (dozer_tidy), then the plant's own line
        old = dozer_tidy.tidy(self.chaos_sets).splitlines()
        new = _text(self.files, hwp.COMMAND_SET_INI).splitlines()
        cut = new.index(hwp.COMMENT)
        self.assertEqual(new[cut - 1], "")                                # our blank separator line
        diff = [d for d in difflib.ndiff(old, new[:cut - 1]) if d[:1] in "+-"]
        # Kwai's line, exactly as before; the other plants' lines: tests/test_hwp_every_general.py
        self.assertIn("+  12  = PRIV_Command_ConstructHeavyWeaponsPlant", diff)
        sets = [line.strip() for line in new[cut:] if line.startswith("CommandSet")]
        self.assertEqual(sets[:2], ["CommandSet " + hwp.PLANT_SET, "CommandSet " + hwp.PLANT_SET_UPGRADE])
        # then the Crazy units' own lists (Kwai's two first; every general's units since 2026-12-19)
        tail = sets[sets.index(CRAZY_SETS[0]):]
        self.assertEqual(tail[:2], CRAZY_SETS)
        self.assertEqual(tail, ["CommandSet " + b.name for b in hwp.crazy_unit_sets(self.chaos, hwp._crazy())[0]])

    def test_command_button_file_is_chaos_plus_buttons(self):
        tail = _tail(self.files, hwp.COMMAND_BUTTON_INI, self.chaos_buttons)
        self.assertTrue(_text(self.files, hwp.COMMAND_BUTTON_INI).startswith(self.chaos_buttons))
        self.assertEqual(sorted(cn.parse_ini([tail])["CommandButton"]),
                         sorted(b.lower() for b in [p.button for p in hwp.PLANTS] +
                                [u.button for u in hwp.UNITS + hwp.CRAZY_UNITS] + [b[0] for b in hwp.OWN_BUTTONS] +
                                [b.name for b in hwp.crazy_unit_sets(self.chaos, hwp._crazy())[1]]))

    def test_plant_diff(self):
        old = _chaos_text(self.chaos, hwp.WAR_FACTORY_INI).splitlines()
        new = _text(self.files, hwp.PLANT_INI)
        self.assertEqual(new.count(hwp_missile.MODULE_TAG), 1)            # the missile's Draw: tests/test_hwp_missile
        for eol in ("\r\n", "\n"):
            new = new.replace(hwp_missile.draw_block(eol), "")
        new = new.splitlines()[1:]                                         # the comment line aside
        diff = [d for d in difflib.ndiff(old, new) if d[:1] in "+-"]
        removed = sorted(d[2:].split("=")[-1].split(";")[0].split()[-1] for d in diff if d[0] == "-")
        added = [d[2:] for d in diff if d[0] == "+"]
        # BuildCost is checked (2000) but stays 2000, so 8 lines change and 1 is added
        self.assertEqual(removed, sorted(["Tank_ChinaWarFactory", "OBJECT:WarFactory", "15.0", "Tank_ChinaSupplyCenter",
                                          "Tank_ChinaWarFactoryCommandSet", "Tank_ChinaWarFactoryCommandSetUpgrade",
                                          "SNWarFact_L", "SNWarFact"]))
        self.assertEqual(len(added), 9)
        self.assertIn("  MaxSimultaneousOfType = 1", added)
        self.assertIn("Object PRIV_Tank_ChinaHeavyWeaponsPlant", added)
        self.assertEqual(cn._first(self.ours["Object"], hwp.PLANT, "BuildCost"), "2000")

    def test_dozer_set(self):
        chaos_set = _slots(self.chaos.ini["CommandSet"][hwp.CHAOS_DOZER_SET.lower()])
        self.assertEqual(_slots(self.ours["CommandSet"][hwp.CHAOS_DOZER_SET.lower()]),
                         {**chaos_set, 12: hwp.PLANT_BUTTON})
        self.assertNotIn(12, chaos_set)

    def test_other_sets_unchanged(self):
        chaos = cn.parse_ini([self.chaos_sets])["CommandSet"]
        ours = self.ours["CommandSet"]
        twins = {hwp.twin_set(p, s).lower() for p in hwp.PLANTS
                 for s in hwp.factory_sets(_chaos_text(self.chaos, p.factory_ini))}
        self.assertTrue({hwp.PLANT_SET.lower(), hwp.PLANT_SET_UPGRADE.lower()} <= twins)
        crazy_sets = {b.name.lower() for b in hwp.crazy_unit_sets(self.chaos, hwp._crazy())[0]}
        self.assertTrue({"chinatankleadbeamcommandset", "tank_chinatankubergattdefaultcommandset"} <= crazy_sets)
        trims = {o.lower() for o, _drop in hwp.LIST_TRIMS.values()}     # Chaos lists minus a dead button (2026-12-19)
        own = {o.lower() for o in hwp.OWN_LISTS}          # the Typhoon Truck's: the Fan Truck's + Camo Netting (2026-12-27)
        self.assertEqual(own, {"priv_hwp_typhoontruckcommandset"})
        self.assertEqual(set(ours) - set(chaos), twins | crazy_sets | trims | own)
        dozers = {p.dozer_set.lower() for p in hwp.PLANTS}           # the 12 dozer lists (2026-12-19)
        self.assertEqual(len(dozers), 12)
        changed = dozers | {n.lower() for n in dozer_tidy.LAYOUTS}    # + the tidied pages (2026-12-20)
        self.assertEqual(len(changed), 14)
        for name, block in chaos.items():
            if name not in changed:
                self.assertEqual(ours[name]["lines"], block["lines"], name)

    def test_build_runs_the_tidy_checks(self):
        # final review: the plant build is the only guard after a Chaos update; a flip button granting another upgrade
        # must stop it (dozer_tidy.check_chaos), not ship a menu whose flip goes nowhere
        fake = _with_ini(self.chaos, "CommandButton", "Command_ChinaSwitchToBaseDefenses",
                         {"name": "Command_ChinaSwitchToBaseDefenses", "parent": None,
                          "lines": ["  Command = OBJECT_UPGRADE", "  Upgrade = Upgrade_GLAWorkerRealCommandSet"]})
        with self.assertRaises(dozer_tidy.TidyMismatch):
            hwp.build_files(fake)

    def test_tidied_sets(self):
        # Tao's and plain China's dozer menus: Kwai's two pages (docs/superpowers/specs/2026-12-19-dozer-menu-tidy-design.md)
        # plus each plant whose row names a tidied list (plain China's and Tao's, page 1 slot 12, 2026-12-20)
        plants = {p.dozer_set: {p.slot: p.button} for p in hwp.PLANTS if p.dozer_set in dozer_tidy.LAYOUTS}
        self.assertEqual(plants, {"ChinaDozerCommandSet": {12: "PRIV_China_Command_ConstructHeavyWeaponsPlant"},
                                  "Nuke_ChinaDozerCommandSet": {12: "PRIV_Nuke_Command_ConstructHeavyWeaponsPlant"}})
        for name, slots in dozer_tidy.LAYOUTS.items():
            self.assertEqual(_slots(self.ours["CommandSet"][name.lower()]), {**slots, **plants.get(name, {})}, name)

    def test_plant_sets(self):
        self.assertEqual(_slots(self.ours["CommandSet"][hwp.PLANT_SET.lower()]),
                         {1: "PRIV_Command_ConstructV4Launcher", 2: "PRIV_Command_ConstructLeadBeam",
                          3: "PRIV_Command_ConstructGattlinglord", 13: "Command_UpgradeChinaMines", 14: "Command_Sell"})
        self.assertEqual(_slots(self.ours["CommandSet"][hwp.PLANT_SET_UPGRADE.lower()]),
                         {1: "PRIV_Command_ConstructV4Launcher", 2: "PRIV_Command_ConstructLeadBeam",
                          3: "PRIV_Command_ConstructGattlinglord", 13: "Command_UpgradeEMPMines", 14: "Command_Sell"})

    def test_buttons(self):
        CB = cn.parse_ini([_tail(self.files, hwp.COMMAND_BUTTON_INI, self.chaos_buttons)])["CommandButton"]
        plant = dict(cn._fields(CB[hwp.PLANT_BUTTON.lower()]["lines"]))
        self.assertEqual(plant, {"Command": "DOZER_CONSTRUCT", "UnitSpecificSound": "MoneyWithdraw",
                                 "Object": hwp.PLANT, "TextLabel": hwp.BUTTON_LABEL, "ButtonImage": hwp.PIC_PLANT,
                                 "ButtonBorderType": "BUILD", "DescriptLabel": hwp.TIP_LABEL})
        v4 = dict(cn._fields(CB["priv_command_constructv4launcher"]["lines"]))
        self.assertEqual(v4, {"Command": "UNIT_BUILD", "UnitSpecificSound": "MoneyWithdraw",
                              "Object": "Spec_ChinaVehicleV4Launcher", "TextLabel": "CONTROLBAR:ConstructChinaVehicleV4",
                              "ButtonImage": "PRIVHWP_V4", "ButtonBorderType": "BUILD",
                              "DescriptLabel": "CONTROLBAR:PRIVTooltipV4Launcher"})

    def test_v4_picture_copies_chaos(self):
        MI, OURS = self.chaos.ini["MappedImage"], self.ours["MappedImage"]
        self.assertEqual(cn._fields(OURS["privhwp_v4"]["lines"]), cn._fields(MI["sactomahawk"]["lines"]))

    def test_plant_pictures_use_our_texture(self):
        # the plant's own picture (Codex's drawing, the user's pick C, 2026-12-08), button and portrait alike
        for pic in (hwp.PIC_PLANT, hwp.PIC_PLANT_PORTRAIT):
            self.assertEqual(cn._fields(self.ours["MappedImage"][pic.lower()]["lines"]),
                             [("Texture", "PRIVHWP_Plant.tga"), ("TextureWidth", "128"), ("TextureHeight", "128"),
                              ("Coords", "Left:0 Top:0 Right:120 Bottom:96"), ("Status", "NONE")], pic)

    def test_texture(self):
        from PIL import Image
        data = self.files[hwp.TEXTURE_PATH]
        self.assertEqual((data[2], data[16], data[17]), (2, 24, 0))     # uncompressed, 24-bit, bottom-left origin
        with Image.open(hwp.PICTURE_SOURCE) as src:
            self.assertEqual(src.size, (600, 480))                     # 5:4, like the 120 x 96 cell
            want = src.convert("RGB").resize(cn.CELL, Image.LANCZOS)
        with Image.open(io.BytesIO(data)) as tga:
            self.assertEqual(tga.size, (128, 128))
            sheet = tga.convert("RGB")
        self.assertEqual(sheet.crop((0, 0) + cn.CELL).tobytes(), want.tobytes())
        rest = Image.new("RGB", (128, 128))
        rest.paste(want, (0, 0))
        self.assertEqual(sheet.tobytes(), rest.tobytes())             # black around the picture
        self.assertEqual(hwp.plant_picture().tobytes(), want.tobytes())

    def test_refuses_a_texture_name_chaos_has(self):
        from PIL import Image
        fake = copy.copy(self.chaos)
        fake._sheets = {**self.chaos._sheets, hwp.TEXTURE.lower(): Image.new("RGBA", (4, 4))}
        with self.assertRaises(hwp.PlantMismatch) as cm:
            hwp.build_files(fake)
        self.assertIn("PRIVHWP_Plant.tga", str(cm.exception))

    def test_every_set_button_exists_the_retail_way(self):
        # retail: buttons come from Data\INI\Default\CommandButton.ini + Data\INI\CommandButton.ini only, and a set
        # naming a missing button stops the game (ControlBar.cpp parseCommandSetDefinition: INI_INVALID_DATA)
        # The game splits lines into words, so " CommandButton X" (Chaos has some) is a header too: read it that way.
        default = self.chaos.ini_files.get("data\\ini\\default\\commandbutton.ini")
        texts = ([bigfile.read_file(*default).decode("latin-1")] if default else []) + [
            _text(self.files, hwp.COMMAND_BUTTON_INI)]
        buttons = retail_parse(texts)["CommandButton"]
        sets = retail_parse([_text(self.files, hwp.COMMAND_SET_INI)])["CommandSet"]
        self.assertIn(hwp.CHAOS_DOZER_SET.lower(), sets)
        for name, s in sets.items():
            for _slot, b in cn._fields(s["lines"]):
                self.assertIn(b.lower(), buttons, (name, b))

    def test_everything_resolves(self):
        M = self.merged
        for o in (hwp.PLANT, "Tank_ChinaVehicleDozer"):
            for k, v in cn._fields(M["Object"][o.lower()]["lines"]):
                if k == "CommandSet":
                    self.assertIn(v.lower(), M["CommandSet"], (o, v))
                if k in ("ButtonImage", "SelectPortrait"):
                    self.assertIn(v.lower(), M["MappedImage"], (o, v))
        self.assertIn(hwp.REQUIRES.lower(), M["Object"])
        strings = {**self.chaos.strings, **{k.lower(): v for k, v in self.labels.items()}}
        for b in [hwp.PLANT_BUTTON] + [u.button for u in hwp.UNITS]:
            d = dict(cn._fields(M["CommandButton"][b.lower()]["lines"]))
            self.assertIn(d["Object"].lower(), M["Object"])
            self.assertIn(d["ButtonImage"].lower(), M["MappedImage"])
            for f in ("TextLabel", "DescriptLabel"):
                self.assertIn(d[f].lower(), strings, (b, f))
        self.assertIn(cn._first(M["Object"], hwp.PLANT, "DisplayName").lower(), strings)

    def test_names_unique(self):
        ours = {"Object": [hwp.PLANT], "CommandSet": [hwp.PLANT_SET, hwp.PLANT_SET_UPGRADE],
                "CommandButton": [hwp.PLANT_BUTTON] + [u.button for u in hwp.UNITS],
                "MappedImage": [hwp.PIC_PLANT, hwp.PIC_PLANT_PORTRAIT] + [u.picture for u in hwp.UNITS]}
        for kind, names in ours.items():
            for name in names:
                self.assertNotIn(name.lower(), self.chaos.ini[kind], name)
                count = sum(1 for p in self.ini for line in _text(self.files, p).splitlines()
                            if re.match(r"^" + kind + r"\s+" + re.escape(name) + r"\s*$", line))
                self.assertEqual(count, 1, name)
        for label in self.labels:
            self.assertNotIn(label.lower(), self.chaos.strings)

    def test_blocks_closed(self):
        for text in (_text(self.files, hwp.COMMAND_SET_INI).split(hwp.COMMENT)[1],
                     _tail(self.files, hwp.COMMAND_BUTTON_INI, self.chaos_buttons), _text(self.files, hwp.IMAGES_INI)):
            lines = [cn._strip(line) for line in text.splitlines()]
            heads = [line for line in lines if cn._is_header(line)]
            ends = [line for line in lines if line.strip() == "End"]
            self.assertEqual(len(heads), len(ends))
            self.assertTrue(heads)

    def test_hotkeys_distinct(self):
        strings = {**self.chaos.strings, **{k.lower(): v for k, v in self.labels.items()}}
        M = self.merged

        def keys(set_name):
            return {b: _hotkey(strings.get((cn._first(M["CommandButton"], b, "TextLabel") or "").lower()))
                    for _slot, b in cn._fields(M["CommandSet"][set_name.lower()]["lines"])}
        for s in (hwp.PLANT_SET, hwp.PLANT_SET_UPGRADE):
            got = [k for k in keys(s).values() if k]
            self.assertEqual(len(got), len(set(got)), (s, got))
        dozer = keys(hwp.CHAOS_DOZER_SET)
        self.assertEqual(dozer.pop(hwp.PLANT_BUTTON), "v")      # the user's pick, 2026-12-08 ("Hea&vy")
        self.assertNotIn("v", dozer.values())        # Chaos's own repeats there (N, J) are Chaos's
        # a plain key the game's key map binds fires first (H = jump to the Command Center, CommandMap.ini)
        plain = {cn._first(M["CommandMap"], m, "Key").lower()[4:] for m in M["CommandMap"]
                 if (cn._first(M["CommandMap"], m, "Modifiers") or "NONE").upper() == "NONE"
                 and (cn._first(M["CommandMap"], m, "Key") or "").upper().startswith("KEY_")}
        self.assertIn("h", plain)
        ours = {_hotkey(strings[label.lower()]) for label in [hwp.BUTTON_LABEL] + [u.text_label for u in hwp.UNITS]}
        self.assertFalse(ours & plain, ours & plain)

    def test_labels(self):
        self.assertEqual(self.labels, {
            "OBJECT:PRIVHeavyWeaponsPlant": "Heavy Weapons Plant",
            "CONTROLBAR:PRIVConstructHeavyWeaponsPlant": "Hea&vy Weapons Plant",
            "CONTROLBAR:PRIVTooltipHeavyWeaponsPlant": "Builds heavy long-range weapons. \\n \\n Power Required: 1",
            "CONTROLBAR:PRIVTooltipV4Launcher": self.chaos.strings["controlbar:tooltipchinabuildv4"],
            **{k: v for k, v in self.labels.items() if k in _unit_label_keys()},
            # the other plants' button and tooltips (2026-12-19; tests/test_hwp_every_general.py)
            "CONTROLBAR:PRIVConstructHeavyWeaponsPlantY": "Heav&y Weapons Plant",
            "CONTROLBAR:PRIVTooltipHeavyWeaponsPlantPower": "Builds heavy weapons. \\n \\n Power Required: 1",
            "CONTROLBAR:PRIVTooltipHeavyWeaponsPlantNoPower": "Builds heavy weapons."})
        self.assertEqual(set(self.labels) & set(CRAZY_LABELS), set(CRAZY_LABELS))
        text = self.chaos.generals_str().decode("latin-1")
        before, after = cn.str_entries(text), cn.str_entries(hwp.append_labels(text))
        self.assertEqual({k: v for k, v in after.items() if k not in before},
                         {k.lower(): v for k, v in self.labels.items()})
        self.assertEqual({k: after[k] for k in before}, before)

    def test_overlay_labels_are_marked(self):
        # Chaos's V4 tooltip ends in "Strong vs. ... Weak vs." lines, which Tooltip Marks marks: the overlay (Cameo
        # Names) carries the marked text, as Tooltip Marks' own copy does
        files, labels = hwp.overlay(self.chaos)
        self.assertEqual(files, self.files)
        v4 = labels["CONTROLBAR:PRIVTooltipV4Launcher"]
        self.assertIn("+ STRONG vs. Structures", v4)
        self.assertIn("- WEAK vs. Aircraft, Infantry", v4)
        self.assertEqual({k: v for k, v in labels.items() if k != "CONTROLBAR:PRIVTooltipV4Launcher"},
                         {k: v for k, v in self.labels.items() if k != "CONTROLBAR:PRIVTooltipV4Launcher"})

    def test_append_labels_refuses_twice(self):
        once = hwp.append_labels(self.chaos.generals_str().decode("latin-1"))
        with self.assertRaises(hwp.PlantMismatch):
            hwp.append_labels(once)

    def test_refuses_other_factory_buttons(self):
        # the twin keeps the factory's slot 14 (Sell) and, on China plants, slot 13 (a Mines upgrade); the exact
        # buttons are pinned against Chaos in tests/test_hwp_every_general.py (test_twin_sets)
        for old, new in (("Command_UpgradeEMPMines", "Command_UpgradeChinaRadar"),
                         ("Command_Sell", "Command_UpgradeEMPMines")):
            block = copy.deepcopy(self.chaos.ini["CommandSet"]["tank_chinawarfactorycommandsetupgrade"])
            block["lines"] = [line.replace(old, new) for line in block["lines"]]
            with self.subTest(old=old), self.assertRaises(hwp.PlantMismatch):
                hwp.build_files(_with_ini(self.chaos, "CommandSet", "Tank_ChinaWarFactoryCommandSetUpgrade", block))

    def test_refuses_existing_name_or_missing_prerequisite(self):
        taken = _with_ini(self.chaos, "CommandButton", hwp.PLANT_BUTTON, {"name": hwp.PLANT_BUTTON, "lines": [],
                                                                           "parent": None})
        with self.assertRaises(hwp.PlantMismatch):
            hwp.build_files(taken)
        with self.assertRaises(hwp.PlantMismatch):
            hwp.build_files(_with_ini(self.chaos, "Object", hwp.REQUIRES, None))
        fake = copy.copy(self.chaos)
        fake.strings = {**self.chaos.strings, hwp.TIP_LABEL.lower(): "x"}
        with self.assertRaises(hwp.PlantMismatch):
            hwp.build_files(fake)

    def test_v4_as_planned(self):
        OB, WE = self.chaos.ini["Object"], self.chaos.ini["Weapon"]
        v4 = "Spec_ChinaVehicleV4Launcher"
        self.assertEqual((cn._first(OB, v4, "BuildCost"), cn._first(OB, v4, "BuildTime")), ("900", "15.0"))
        normal = next(s for s in cn.weapon_sets(self.chaos, v4) if not s.conditions)
        self.assertEqual(normal.weapons["PRIMARY"], "V4MissileWeapon")
        self.assertEqual(cn._first(WE, "V4MissileWeapon", "AttackRange"), "800.0")
        with self.assertRaises(hwp.PlantMismatch):
            hwp.build_files(_with_ini(self.chaos, "Object", v4, None))

    def test_shared_paths_with_installed_addons(self):
        # only CommandButton.ini, only with Cameo Names, whose archive sorts first so its copy (which carries the
        # plant's buttons too) is the one the game keeps; nobody else ships CommandSet.ini
        ours = {p.lower() for p in self.files}
        archives = [p for p in glob.glob(os.path.join(ADDONS_DIR, "*", "*", "*.gib"))
                    if os.path.basename(os.path.dirname(os.path.dirname(p))) != "Chaos Heavy Weapons Plant"]
        self.assertTrue(archives)
        for p in archives:
            shared = ours & {n.lower() for n, _o, _s in bigfile.read_entries(p)}
            if shared:
                self.assertEqual(shared, {hwp.COMMAND_BUTTON_INI.lower()}, p)
                self.assertTrue(os.path.basename(p).lower().startswith("!!chaoscameonames"), p)
                self.assertLess(os.path.basename(p).lower(), "!!chaosheavyweaponsplant.gib")

    def test_preview_writes_png(self):
        from PIL import Image
        import build_heavy_weapons_plant as build
        with tempfile.TemporaryDirectory() as tmp:
            png = os.path.join(tmp, "p.png")
            build.preview(CHAOS_DIR, GAME_DIR, png)
            with Image.open(png) as img:
                w, h = img.size
                self.assertEqual(img.format, "PNG")
        # every plant's dozer button, every unit's build button, Crazy's copied buttons; 10 a row, a block per look
        buttons = build.preview_buttons(self.chaos)
        self.assertEqual(buttons, [p.button for p in hwp.PLANTS] + [u.button for u in hwp.UNITS + hwp.CRAZY_UNITS] +
                         [b.name for b in hwp.crazy_unit_sets(self.chaos, hwp._crazy())[1]])
        cell_w, cell_h = 2 * cn.CELL[0], 2 * cn.CELL[1]
        rows = -(-len(buttons) // build.COLUMNS)
        self.assertEqual(build.COLUMNS, 10)
        self.assertGreaterEqual(w, 10 * cell_w)
        self.assertLess(w, 12 * cell_w)                             # 10 a row (+ the looks' labels), not 33
        self.assertGreaterEqual(h, 3 * rows * cell_h)

    def test_archive(self):
        import build_heavy_weapons_plant as build
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "!!ChaosHeavyWeaponsPlant.gib")
            files = build.build(CHAOS_DIR, GAME_DIR, out)
            self.assertEqual(files, self.files)
            self.assertEqual(sorted(n for n, _o, _s in bigfile.read_entries(out)), sorted(self.files))
            for p, data in self.files.items():
                self.assertEqual(bigfile.read_file(out, p), data)
        self.assertEqual(os.path.basename(build.DEFAULT_OUT), "!!ChaosHeavyWeaponsPlant.gib")

    def test_main_lists_each_file(self):
        import contextlib
        import io
        import sys
        import build_heavy_weapons_plant as build
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "!!ChaosHeavyWeaponsPlant.gib")
            argv, sys.argv = sys.argv, ["build_heavy_weapons_plant.py", "--chaos", CHAOS_DIR, "--game", GAME_DIR,
                                        "--out", out]
            try:
                with contextlib.redirect_stdout(io.StringIO()) as printed:
                    self.assertEqual(build.main(), 0)
            finally:
                sys.argv = argv
        text = printed.getvalue()
        for path in self.files:
            self.assertIn(path, text)
        lines = text.splitlines()
        self.assertIn("Chaos's CommandSet.ini + each plant's button on its general's dozer list + the plants' and "
                      "units' lists", text)
        self.assertIn("Chaos's CommandButton.ini + the plants' and units' buttons", text)
        for p in hwp.PLANTS:                                    # every general's plant (2026-12-19)
            line = next(l for l in lines if l.strip().startswith(hwp.plant_ini(p) + " ("))
            self.assertIn("from Chaos's " + p.factory_ini, line, p.key)
        line = next(l for l in lines if l.strip().startswith("Data\\INI\\Object\\PRIVCrazyTanks.ini ("))
        self.assertIn("Crazy Mod units' blocks", line)
        self.assertIn("the plant's picture, from tools\\pictures\\heavy_weapons_plant.png", text)
        self.assertIn("Art\\Textures\\PRIVHWP_PlantUSA.tga (", text)
        self.assertIn("the USA plants' picture, from tools\\pictures\\heavy_weapons_plant_usa.png", text)
        self.assertIn("the GLA plants' picture, from tools\\pictures\\heavy_weapons_plant_gla.png", text)


if __name__ == "__main__":
    unittest.main()


from tests.paths import CRAZY_DIR, HAVE_CRAZY  # noqa: E402
from tools import crazy_mod  # noqa: E402


@unittest.skipUnless(HAVE_CHAOS_INI and HAVE_CRAZY, "Chaos v49 or Crazy Mod sources not found")
class CrazyTanksPlantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)
        cls.crazy = crazy_mod.Crazy(CRAZY_DIR)
        cls.files = hwp.build_files(cls.chaos, crazy=cls.crazy)
        cls.sets = retail_parse([_text(cls.files, hwp.COMMAND_SET_INI)])["CommandSet"]
        default = cls.chaos.ini_files.get("data\\ini\\default\\commandbutton.ini")
        cls.buttons = retail_parse(([bigfile.read_file(*default).decode("latin-1")] if default else []) +
                                   [_text(cls.files, hwp.COMMAND_BUTTON_INI)])["CommandButton"]

    def test_usa_units_get_the_whole_drone_package(self):
        # the user, 2026-12-24: the plant's USA units showed one drone where Chaos's vehicles get three
        def drones(text):
            out = []
            for m in re.finditer(r"(?ms)^\s*Behavior\s*=\s*ObjectCreationUpgrade\s+\S+.*?^\s*End\b", text):
                f = dict(re.findall(r"(?m)^\s*(UpgradeObject|TriggeredBy|ConflictsWith)\s*=\s*([^;\r\n]*)", m.group(0)))
                if "Drone" in f.get("UpgradeObject", ""):
                    out.append((f["UpgradeObject"].strip(), f["TriggeredBy"].strip(), "ConflictsWith" in f))
            return sorted(out)
        crusader = self.chaos.ini["Object"]["americatankcrusader"]
        want = drones("\n".join(crusader["lines"]))
        self.assertEqual(len(want), 3)
        blocks = {b.name: b for b in hwp.crazy_blocks(self.chaos, self.crazy) if b.kind.lower() == "object"}
        for name in ("AmericaTankSuper", "AmericaTankPaladinBuzzSaw", crazy_mod.FAN_TRUCK, crazy_mod.TYPHOON):
            self.assertEqual(drones(blocks[name].text), want, name)
        for name in hwp.KWAI_TANKS:
            self.assertEqual(drones(blocks[name].text), [], name)

    def test_both_plant_lists_have_the_tanks(self):
        for name, mines in ((hwp.PLANT_SET, "Command_UpgradeChinaMines"),
                            (hwp.PLANT_SET_UPGRADE, "Command_UpgradeEMPMines")):
            slots = {int(k): v for k, v in cn._fields(self.sets[name.lower()]["lines"])}
            self.assertEqual(slots, {1: "PRIV_Command_ConstructV4Launcher", 2: "PRIV_Command_ConstructLeadBeam",
                                     3: "PRIV_Command_ConstructGattlinglord", 13: mines, 14: "Command_Sell"})

    def test_tank_buttons(self):
        for u in hwp.CRAZY_UNITS:
            d = dict(cn._fields(self.buttons[u.button.lower()]["lines"]))
            self.assertEqual((d["Command"], d["Object"], d["TextLabel"], d["DescriptLabel"], d["ButtonImage"]),
                             ("UNIT_BUILD", u.object, u.text_label, u.tip_label, u.picture))

    def test_unit_lists_copied(self):
        text = _text(self.files, hwp.COMMAND_SET_INI)
        for name in ("ChinaTankLeadBeamCommandSet", "Tank_ChinaTankUberGattDefaultCommandSet"):
            self.assertEqual(len(re.findall(r"(?im)^\s*CommandSet\s+" + name + r"\s*$", text)), 1, name)
        for s in self.sets.values():
            for _slot, b in cn._fields(s["lines"]):
                self.assertIn(b.lower(), self.buttons, f"{s['name']} names missing button {b}")

    def test_labels(self):
        labels = hwp.labels(self.chaos.strings, crazy=self.crazy)
        self.assertEqual(labels["OBJECT:LeadBeam"], "Lead Beam")
        self.assertEqual(labels["CONTROLBAR:ConstructChinaTankGattlinglord"], "Gattlinglord")
        for u in hwp.CRAZY_UNITS[:2]:   # no build limit (user, 2026-12-18): Crazy's "Build Limit: 1" line is gone
            self.assertNotIn("Build Limit", labels[u.tip_label])
            self.assertIn("\\n \\n Strong vs.", labels[u.tip_label])

    def test_tip_without_build_limit_stops(self):
        fake = copy.copy(self.crazy)
        fake.strings = dict(self.crazy.strings)
        tip = hwp.CRAZY_UNITS[0].tip_label.lower()
        fake.strings[tip] = fake.strings[tip].replace(hwp.CRAZY_TIP_DROP, "")
        with self.assertRaises(hwp.PlantMismatch):
            hwp.labels(self.chaos.strings, crazy=fake)

    def test_check_names_refuses_a_name_chaos_has(self):
        taken = _with_ini(self.chaos, "Object", "ChinaTankUberGattling", {"name": "ChinaTankUberGattling",
                                                                         "lines": [], "parent": None})
        with self.assertRaises(hwp.PlantMismatch):
            hwp.build_files(taken, crazy=self.crazy)

    def test_archive_has_object_file_and_models(self):
        keys = {k.lower() for k in self.files}
        self.assertIn(crazy_mod.OBJECT_INI.lower(), keys)
        self.assertIn("art\\w3d\\nvleadbeam.w3d", keys)
        self.assertIn("art\\textures\\leadbeam.tga", keys)
        objs = cn.parse_ini([_text(self.files, crazy_mod.OBJECT_INI)])["Object"]
        for name in ("ChinaTankUberGattling", "Tank_ChinaTankUberGattling"):   # no build limit (user, 2026-12-18)
            self.assertIsNone(cn._first(objs, name, "MaxSimultaneousOfType"), name)
            self.assertNotIn("HERO", cn._first(objs, name, "KindOf").split(), name)   # no minimap hero crosshair

    def test_lead_beam_picture(self):
        images = cn.parse_ini([_text(self.files, hwp.IMAGES_INI)])["MappedImage"]
        self.assertEqual(dict(cn._fields(images["leadbeam"]["lines"]))["Texture"], "LeadBeam.tga")
        # the Gattlinglord's picture is our own name on Zero Hour's Emperor picture (like PRIVHWP_V4): a shared name
        # would make Cameo Names rename Chaos's Original Emperor cell (CCN_SNEmpTank_2)
        self.assertEqual(cn._fields(images["privhwp_gattlinglord"]["lines"]),
                         cn._fields(self.chaos.ini["MappedImage"]["snemptank"]["lines"]))

    def test_tank_objects_name_our_pictures(self):
        # final-run fix: the Gattlinglord's Object named SNEmpTank / SNEmpTank_L (Chaos's Original Emperor's), so Cameo
        # Names saw two units on one picture and dropped its labelled redraw of the Emperor's; the Lead Beam's portrait
        # LeadBeam_L exists nowhere (Crazy's bug: a blank portrait), so it shows its button picture, like the plant
        objects = cn.parse_ini([_text(self.files, crazy_mod.OBJECT_INI)])["Object"]
        images = cn.parse_ini([_text(self.files, hwp.IMAGES_INI)])["MappedImage"]
        lead, lord = (dict(cn._fields(objects[n]["lines"])) for n in ("chinatankubergattling",
                                                                         "tank_chinatankubergattling"))
        self.assertEqual((lead["SelectPortrait"], lead["ButtonImage"]), ("LeadBeam", "LeadBeam"))
        self.assertEqual((lord["SelectPortrait"], lord["ButtonImage"]), ("PRIVHWP_Gattlinglord_L", "PRIVHWP_Gattlinglord"))
        self.assertEqual(cn._fields(images["privhwp_gattlinglord_l"]["lines"]),
                         cn._fields(self.chaos.ini["MappedImage"]["snemptank_l"]["lines"]))

    def test_tanks_need_kwai_or_plain_china_buildings(self):
        # final review (Critical): Crazy's Lead Beam needed ChinaWarFactory + ChinaPropagandaCenter, generic China
        # buildings a Kwai player never has, so its button stayed greyed all game. Since 2026-12-19 the Lead Beam is
        # on plain China's plant too: each requirement line names Kwai's building OR plain China's (one copy of the
        # unit for both); the Gattlinglord stays Kwai's only. Every name exists in Chaos
        text = _text(self.files, crazy_mod.OBJECT_INI)
        chaos_objects = self.chaos.ini["Object"]
        want = {"ChinaTankUberGattling": ["ChinaPropagandaCenter", "ChinaWarFactory", "Tank_ChinaPropagandaCenter",
                                          "Tank_ChinaWarFactory"],
                "Tank_ChinaTankUberGattling": ["Tank_ChinaPropagandaCenter", "Tank_ChinaWarFactory"]}
        for name, names_wanted in want.items():
            body = re.search(r"(?ms)^Object\s+" + name + r"\b.*?^End\b", text).group(0)
            pre = re.search(r"(?ms)^\s*Prerequisites\s*$(.*?)^\s*End\b", body).group(1)
            needs = [w for line in pre.splitlines() for w in re.findall(r"^\s*Object\s*=\s*([^;]+)", line)]
            names = [n for group in needs for n in group.split()]
            self.assertEqual(sorted(names), names_wanted, name)
            for n in names:
                self.assertIn(n.lower(), chaos_objects, name)

    def test_missing_sources_stop_the_build(self):
        import build_heavy_weapons_plant as build
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "x.gib")
            with self.assertRaises(crazy_mod.CrazyMismatch):
                build.build(CHAOS_DIR, GAME_DIR, out, crazy_dir=d)
            self.assertFalse(os.path.exists(out))
