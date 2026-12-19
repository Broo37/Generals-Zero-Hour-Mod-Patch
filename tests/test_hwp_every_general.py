"""A Heavy Weapons Plant for every general (docs/superpowers/specs/2026-12-18-heavy-weapons-plant-every-general-design.md,
plan docs/superpowers/plans/2026-12-19-heavy-weapons-plant-every-general.md): 11 more plants next to Kwai's, read
against the installed Chaos v49 and the Crazy Mod archives (private source, git-ignored)."""
import difflib
import os
import re
import unittest

from tests.paths import CHAOS_INI_GIB, GAME_DIR, HAVE_CHAOS_INI, HAVE_CRAZY
from tools import bigfile
from tools import cameo_names as cn
from tools import heavy_weapons_plant as hwp

CHAOS_DIR = os.path.dirname(CHAOS_INI_GIB)

SELL, SELL_GLA = "Command_Sell", "Command_SellGLA"
MINES, EMP, NEUTRON = "Command_UpgradeChinaMines", "Command_UpgradeEMPMines", "Command_UpgradeNeutronMines"

# key: (factory, dozer list, slot, the button it replaces, requirement) -- the plan's table, Chaos v49 2026-12-19
ROWS = {
    "Tank": ("Tank_ChinaWarFactory", "Tank_ChinaDozerCommandSet", 12, None, "Tank_ChinaIndustrialPlant"),
    "USA": ("AmericaWarFactory", "AmericaDozerCommandSet", 12, None, "AmericaStrategyCenter"),
    "AirF": ("AirF_AmericaWarFactory", "AirF_AmericaDozerCommandSet", 12, None, "AirF_AmericaStrategyCenter"),
    "SupW": ("SupW_AmericaWarFactory", "SupW_AmericaDozerCommandSet", 12, None, "SupW_AmericaStrategyCenter"),
    "Lazr": ("Lazr_AmericaWarFactory", "Lazr_AmericaDozerCommandSet", 12, None, "Lazr_AmericaStrategyCenter"),
    "Armor": ("Armor_AmericaWarFactory", "Armor_AmericaDozerCommandSet", 12, None, "Armor_AmericaStrategyCenter"),
    "China": ("ChinaWarFactory", "ChinaDozerCommandSet_Down", 12, None, "ChinaPropagandaCenter"),
    "Infa": ("Infa_ChinaWarFactory", "Infa_ChinaDozerCommandSet", 12, None, "Infa_ChinaPropagandaCenter"),
    "Nuke": ("Nuke_ChinaWarFactory", "Nuke_ChinaDozerCommandSet_Down", 11, "Nuke_Command_ConstructChinaCommandCenter",
             "Nuke_ChinaPropagandaCenter"),
    "GLA": ("GLAArmsDealer", "GLAWorkerCommandSet", 11, None, "GLAPalace"),
    "Demo": ("Demo_GLAArmsDealer", "Demo_GLAWorkerCommandSet", 11, None, "Demo_GLAPalace"),
    "Slth": ("Slth_GLAArmsDealer", "Slth_GLAWorkerCommandSet", 10, None, "Slth_GLAPalace"),
}
GLA_KEYS = ("GLA", "Demo", "Slth")

# key: {Chaos's factory list: the slots its twin keeps} (Sell always; Mines on the China plants)
TWINS = {
    "Tank": {"Tank_ChinaWarFactoryCommandSet": {13: MINES, 14: SELL},
             "Tank_ChinaWarFactoryCommandSetUpgrade": {13: EMP, 14: SELL}},
    "USA": {"Crazy_AmericaWarFactoryCommandSet": {14: SELL}, "Crazy_AmericaWarFactoryCommandSet_Down": {14: SELL}},
    "AirF": {"AirF_AmericaWarFactoryCommandSet": {14: SELL}},
    "SupW": {"SupW_AmericaWarFactoryCommandSet": {14: SELL}},
    "Lazr": {"Lazr_AmericaWarFactoryCommandSet": {14: SELL}},
    "Armor": {"Armor_AmericaWarFactoryCommandSet": {14: SELL}},
    "China": {"ChinaWarFactoryCommandSet": {13: MINES, 14: SELL},
              "ChinaWarFactoryCommandSetUpgrade": {13: EMP, 14: SELL},
              "ChinaWarFactoryCommandSetUpgrade_BMProduction": {13: EMP, 14: SELL},
              "ChinaWarFactoryCommandSet_BMProduction": {13: MINES, 14: SELL}},
    "Infa": {"Infa_ChinaWarFactoryCommandSet": {13: MINES, 14: SELL},
             "Infa_ChinaWarFactoryCommandSetUpgrade": {13: EMP, 14: SELL}},
    "Nuke": {"Nuke_ChinaWarFactoryCommandSet": {13: MINES, 14: SELL},
             "Nuke_ChinaWarFactoryCommandSetUpgrade": {13: NEUTRON, 14: SELL}},
    "GLA": {"GLAArmsDealerCommandSet": {14: SELL_GLA}},
    "Demo": {"Demo_GLAArmsDealerCommandSet": {14: SELL_GLA}},
    "Slth": {"Slth_GLAArmsDealerCommandSet": {14: SELL_GLA}},
}

POWER_TIP = "Builds heavy weapons. \\n \\n Power Required: 1"
NO_POWER_TIP = "Builds heavy weapons."


def _text(files, path):
    return files[path].decode("latin-1")


def _chaos_text(chaos, path):
    return bigfile.read_file(*chaos.ini_files[path.lower()]).decode("latin-1")


def _slots(block):
    return {int(k): v for k, v in cn._fields(block["lines"])}


def _hotkey(text):
    m = re.search(r"&(\w)", text or "")
    return m.group(1).lower() if m else None


def _side_word(p):
    return {"USA": "America", "China": "China", "GLA": "GLA"}[p.side]


@unittest.skipUnless(HAVE_CHAOS_INI and HAVE_CRAZY, "Chaos v49 or Crazy Mod sources not found")
class EveryPlantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)
        cls.files = hwp.build_files(cls.chaos)
        cls.labels = hwp.labels(cls.chaos.strings)
        cls.ini = [p for p in sorted(cls.files) if p.lower().endswith(".ini")]
        cls.ours = cn.parse_ini(_text(cls.files, p) for p in cls.ini)
        texts = {k: bigfile.read_file(a, n).decode("latin-1") for k, (a, n) in cls.chaos.ini_files.items()}
        texts.update({p.lower(): _text(cls.files, p) for p in cls.ini})
        cls.merged = cn.parse_ini(texts[k] for k in sorted(texts))
        cls.by_key = {p.key: p for p in hwp.PLANTS}

    def test_rows(self):
        self.assertEqual([p.key for p in hwp.PLANTS], list(ROWS))
        self.assertEqual({p.key: (p.factory, p.dozer_set, p.slot, p.replaces, p.requires) for p in hwp.PLANTS}, ROWS)
        self.assertIs(hwp.KWAI, hwp.PLANTS[0])
        kwai = hwp.KWAI
        self.assertEqual((kwai.object, kwai.button, hwp.plant_ini(kwai)),
                         ("PRIV_Tank_ChinaHeavyWeaponsPlant", "PRIV_Command_ConstructHeavyWeaponsPlant", hwp.PLANT_INI))
        for p in hwp.PLANTS[1:]:
            self.assertEqual((p.object, p.button, hwp.plant_ini(p)),
                             (f"PRIV_{p.key}_HeavyWeaponsPlant", f"PRIV_{p.key}_Command_ConstructHeavyWeaponsPlant",
                              f"Data\\INI\\Object\\PRIVHeavyWeaponsPlant_{p.key}.ini"))
            self.assertEqual(p.units, ())       # the plan's Task 4 gives the other plants their units
        self.assertEqual(kwai.units, ("V4", "LeadBeam", "Gattlinglord"))
        self.assertEqual([hwp.unit(k).button for k in kwai.units], ["PRIV_Command_ConstructV4Launcher",
                         "PRIV_Command_ConstructLeadBeam", "PRIV_Command_ConstructGattlinglord"])

    def test_dozer_slots(self):
        chaos_sets = self.chaos.ini["CommandSet"]
        for p in hwp.PLANTS:
            theirs = _slots(chaos_sets[p.dozer_set.lower()])
            self.assertEqual(_slots(self.ours["CommandSet"][p.dozer_set.lower()]), {**theirs, p.slot: p.button}, p.key)
            if p.replaces:
                self.assertEqual(theirs[p.slot], p.replaces)
            else:
                self.assertNotIn(p.slot, theirs, p.key)
        # Tao's Command Center stays on his first dozer page (the user's pick, 2026-12-19)
        self.assertIn("Nuke_Command_ConstructChinaCommandCenter",
                      _slots(self.ours["CommandSet"]["nuke_chinadozercommandset"]).values())

    def test_only_visible_slots(self):
        # Chaos's ControlBar.wnd has ButtonCommand01-14 only: a plant button on 15-18 would never show
        text = _chaos_text(self.chaos, hwp.COMMAND_SET_INI)
        for p in hwp.PLANTS:
            self.assertLessEqual(p.slot, 14, p.key)
            with self.assertRaises(hwp.PlantMismatch):
                hwp.dozer_slot(text, p._replace(slot=15, replaces=None))

    def test_dozer_slot_refuses_a_changed_replaced_button(self):
        text = _chaos_text(self.chaos, hwp.COMMAND_SET_INI)
        nuke = self.by_key["Nuke"]
        with self.assertRaises(hwp.PlantMismatch):
            hwp.dozer_slot(text, nuke._replace(replaces="Nuke_Command_ConstructChinaNukeSite"))
        with self.assertRaises(hwp.PlantMismatch):                       # a taken slot without `replaces`
            hwp.dozer_slot(text, nuke._replace(replaces=None))

    def test_command_set_diff(self):
        old = _chaos_text(self.chaos, hwp.COMMAND_SET_INI).splitlines()
        new = _text(self.files, hwp.COMMAND_SET_INI).splitlines()
        cut = new.index(hwp.COMMENT)
        diff = [d for d in difflib.ndiff(old, new[:cut - 1]) if d[:1] in "+-"]
        plus = sorted(re.match(r"^\+\s*(\d+)\s*=\s*(\S+)\s*$", d).groups() for d in diff if d[0] == "+")
        minus = [d for d in diff if d[0] == "-"]
        self.assertEqual(plus, sorted((str(p.slot), p.button) for p in hwp.PLANTS))
        self.assertEqual(len(minus), 1)
        self.assertEqual(minus[0].split("=")[1].strip(), "Nuke_Command_ConstructChinaCommandCenter")

    def test_twin_sets(self):
        self.assertEqual(set(TWINS), set(ROWS))
        for p in hwp.PLANTS:
            for chaos_set, kept in TWINS[p.key].items():
                twin = hwp.twin_set(p, chaos_set)
                got = _slots(self.ours["CommandSet"][twin.lower()])
                units = {i + 1: hwp.unit(k).button for i, k in enumerate(p.units)}
                self.assertEqual(got, {**units, **kept}, (p.key, twin))
            object_sets = {v for k, v in cn._fields(self.ours["Object"][p.object.lower()]["lines"])
                           if k in ("CommandSet", "CommandSetAlt")}
            self.assertEqual(object_sets, {hwp.twin_set(p, s) for s in TWINS[p.key]}, p.key)
        self.assertEqual(hwp.twin_set(self.by_key["USA"], "Crazy_AmericaWarFactoryCommandSet_Down"),
                         "PRIV_USA_HeavyWeaponsPlantCommandSet_Down")
        self.assertEqual(hwp.twin_set(self.by_key["China"], "ChinaWarFactoryCommandSetUpgrade_BMProduction"),
                         "PRIV_China_HeavyWeaponsPlantCommandSetUpgrade_BMProduction")
        self.assertEqual(hwp.twin_set(hwp.KWAI, "Tank_ChinaWarFactoryCommandSetUpgrade"), hwp.PLANT_SET_UPGRADE)
        with self.assertRaises(hwp.PlantMismatch):
            hwp.twin_set(hwp.KWAI, "Tank_ChinaBarracksCommandSet")

    def test_plant_objects(self):
        for p in hwp.PLANTS:
            gla = p.side == "GLA"
            old = _chaos_text(self.chaos, p.factory_ini).splitlines()
            new = _text(self.files, hwp.plant_ini(p)).splitlines()
            self.assertEqual(new[0], hwp.COMMENT)
            diff = [d for d in difflib.ndiff(old, new[1:]) if d[:1] in "+-"]
            removed = sorted(re.split(r";|//", d[2:])[0].split()[-1] for d in diff if d[0] == "-")
            added = [d[2:] for d in diff if d[0] == "+"]
            stash = "GLASupplyStash" if gla else _side_word(p) + "SupplyCenter"
            pics = ("SUArmsDealer", "SUArmsDealer_L") if gla else (
                ("SACWeaponsfact", "SACWeaponsfact_L") if p.side == "USA" else ("SNWarFact", "SNWarFact_L"))
            sets = [v for line in old for m in [re.match(r"^\s*CommandSet(?:Alt)?\s*=\s*(\S+)", line)] if m
                    for v in [m.group(1)]]
            want = [p.factory, "OBJECT:ArmsDealer" if gla else "OBJECT:WarFactory", "15.0", p.prefix + stash,
                    *pics, *sets] + (["2500"] if gla else [])
            self.assertEqual(removed, sorted(want), p.key)
            self.assertEqual(len(added), len(want) + 1, p.key)
            self.assertIn("  MaxSimultaneousOfType = 1", added, p.key)
            self.assertIn("Object " + p.object, added, p.key)
            fields = dict(cn._fields(self.ours["Object"][p.object.lower()]["lines"]))
            self.assertEqual((fields["DisplayName"], fields["BuildCost"], fields["BuildTime"], fields["ButtonImage"],
                              fields["SelectPortrait"]),
                             ("OBJECT:PRIVHeavyWeaponsPlant", "2000", "30.0", p.picture, p.picture + "_L"), p.key)
            pre = [v for k, v in cn._fields(self.ours["Object"][p.object.lower()]["lines"]) if k == "Object"]
            self.assertEqual(pre, [p.requires], p.key)

    def test_plant_buttons(self):
        CB = self.ours["CommandButton"]
        for p in hwp.PLANTS:
            factory = hwp.factory_button(self.chaos, p)
            want = dict(cn._fields(self.chaos.ini["CommandButton"][factory.lower()]["lines"]))
            self.assertEqual(want["Object"], p.factory)
            want.update({"Object": p.object, "TextLabel": p.label, "DescriptLabel": p.tip, "ButtonImage": p.picture})
            self.assertEqual(dict(cn._fields(CB[p.button.lower()]["lines"])), want, p.key)
        self.assertEqual(hwp.factory_button(self.chaos, hwp.KWAI), "Tank_Command_ConstructChinaWarFactory")

    def test_hotkeys_every_dozer_page(self):
        strings = {**self.chaos.strings, **{k.lower(): v for k, v in self.labels.items()}}
        M = self.merged
        plain = {cn._first(M["CommandMap"], m, "Key").lower()[4:] for m in M["CommandMap"]
                 if (cn._first(M["CommandMap"], m, "Modifiers") or "NONE").upper() == "NONE"
                 and (cn._first(M["CommandMap"], m, "Key") or "").upper().startswith("KEY_")}
        for p in hwp.PLANTS:
            keys = {b: _hotkey(strings.get((cn._first(M["CommandButton"], b, "TextLabel") or "").lower()))
                    for slot, b in cn._fields(M["CommandSet"][p.dozer_set.lower()]["lines"]) if int(slot) <= 14}
            mine = keys.pop(p.button)
            self.assertEqual(mine, "y" if p.key in GLA_KEYS else "v", p.key)
            self.assertNotIn(mine, keys.values(), p.key)
            self.assertNotIn(mine, plain, p.key)

    def test_plant_labels(self):
        want = {"OBJECT:PRIVHeavyWeaponsPlant": "Heavy Weapons Plant",
                "CONTROLBAR:PRIVConstructHeavyWeaponsPlant": "Hea&vy Weapons Plant",
                "CONTROLBAR:PRIVConstructHeavyWeaponsPlantY": "Heav&y Weapons Plant",
                "CONTROLBAR:PRIVTooltipHeavyWeaponsPlant": "Builds heavy long-range weapons. \\n \\n Power Required: 1",
                "CONTROLBAR:PRIVTooltipHeavyWeaponsPlantPower": POWER_TIP,
                "CONTROLBAR:PRIVTooltipHeavyWeaponsPlantNoPower": NO_POWER_TIP}
        self.assertEqual({k: self.labels[k] for k in want}, want)
        self.assertEqual({p.label for p in hwp.PLANTS},
                         {"CONTROLBAR:PRIVConstructHeavyWeaponsPlant", "CONTROLBAR:PRIVConstructHeavyWeaponsPlantY"})

    def test_tip_power_matches_factory(self):
        OB = self.chaos.ini["Object"]
        for p in hwp.PLANTS:
            energy = cn._first(OB, p.factory, "EnergyProduction")
            self.assertEqual(energy, "0" if p.side == "GLA" else "-1", p.key)
            self.assertEqual("Power Required: 1" in self.labels[p.tip], energy == "-1", p.key)

    def test_names_unique(self):
        twins = [hwp.twin_set(p, s) for p in hwp.PLANTS for s in TWINS[p.key]]
        ours = {"Object": [p.object for p in hwp.PLANTS], "CommandSet": twins,
                "CommandButton": [p.button for p in hwp.PLANTS],
                "MappedImage": sorted({n for p in hwp.PLANTS for n in (p.picture, p.picture + "_L")})}
        for kind, names in ours.items():
            self.assertEqual(len(names), len(set(n.lower() for n in names)), kind)
            for name in names:
                self.assertNotIn(name.lower(), self.chaos.ini[kind], name)
                count = sum(1 for p in self.ini for line in _text(self.files, p).splitlines()
                            if re.match(r"^" + kind + r"\s+" + re.escape(name) + r"\s*$", line))
                self.assertEqual(count, 1, name)
        for p in hwp.PLANTS:
            self.assertNotIn(hwp.plant_ini(p).lower(), self.chaos.ini_files)
        for label in self.labels:
            self.assertNotIn(label.lower(), self.chaos.strings, label)


if __name__ == "__main__":
    unittest.main()
