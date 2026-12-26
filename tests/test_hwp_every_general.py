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
from tools import dozer_tidy
from tools import heavy_weapons_plant as hwp
from tools import hwp_missile
from tools import hwp_parked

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
    # plain China and Tao: page 1 slot 12 of their tidied dozer menus (tools/dozer_tidy.py, 2026-12-20)
    "China": ("ChinaWarFactory", "ChinaDozerCommandSet", 12, None, "ChinaPropagandaCenter"),
    "Infa": ("Infa_ChinaWarFactory", "Infa_ChinaDozerCommandSet", 12, None, "Infa_ChinaPropagandaCenter"),
    "Nuke": ("Nuke_ChinaWarFactory", "Nuke_ChinaDozerCommandSet", 12, None, "Nuke_ChinaPropagandaCenter"),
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


_BUILT = []


def _built():
    """(Chaos reader, build_files) made once for every class here."""
    if not _BUILT:
        chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)
        _BUILT.append((chaos, hwp.build_files(chaos)))
    return _BUILT[0]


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


def _w3d_textures(data):
    """Lower-case texture file names in a W3D file's TEXTURE_NAME chunks (id 0x32); a chunk whose size has the high
    bit set holds chunks (WW3D2 chunkio)."""
    out, stack = set(), [(0, len(data))]
    while stack:
        off, end = stack.pop()
        while off + 8 <= end:
            cid = int.from_bytes(data[off:off + 4], "little")
            size = int.from_bytes(data[off + 4:off + 8], "little")
            sub, size = size & 0x80000000, size & 0x7FFFFFFF
            if cid == 0x32:
                out.add(data[off + 8:off + 8 + size].split(b"\0")[0].decode("latin-1").lower())
            if sub:
                stack.append((off + 8, off + 8 + size))
            off += 8 + size
    return out


@unittest.skipUnless(HAVE_CHAOS_INI and HAVE_CRAZY, "Chaos v49 or Crazy Mod sources not found")
class EveryPlantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chaos, cls.files = _built()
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

        self.assertEqual(kwai.units, ("V4", "LeadBeam", "Gattlinglord"))
        self.assertEqual([hwp.unit(k).button for k in kwai.units], ["PRIV_Command_ConstructV4Launcher",
                         "PRIV_Command_ConstructLeadBeam", "PRIV_Command_ConstructGattlinglord"])

    def test_dozer_slots(self):
        chaos_sets = self.chaos.ini["CommandSet"]
        for p in hwp.PLANTS:
            # Tao's and plain China's first pages are the tidied ones (dozer_tidy.LAYOUTS); the others Chaos's own
            theirs = dozer_tidy.LAYOUTS.get(p.dozer_set) or _slots(chaos_sets[p.dozer_set.lower()])
            self.assertEqual(_slots(self.ours["CommandSet"][p.dozer_set.lower()]), {**theirs, p.slot: p.button}, p.key)
            if p.replaces:
                self.assertEqual(theirs[p.slot], p.replaces)
            else:
                self.assertNotIn(p.slot, theirs, p.key)
        self.assertEqual({p.key for p in hwp.PLANTS if p.dozer_set in dozer_tidy.LAYOUTS}, {"China", "Nuke"})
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
        with self.assertRaises(hwp.PlantMismatch):                       # Chaos's own slot 12 holds Command Center
            hwp.dozer_slot(text, nuke._replace(replaces="Nuke_Command_ConstructChinaNukeSite"))
        with self.assertRaises(hwp.PlantMismatch):                       # a taken slot without `replaces`
            hwp.dozer_slot(text, nuke)
        tidied = dozer_tidy.tidy(text)                                   # the tidy frees it (2026-12-20)
        self.assertIn(nuke.button, hwp.dozer_slot(tidied, nuke))
        with self.assertRaises(hwp.PlantMismatch):                       # `replaces` naming a button not there
            hwp.dozer_slot(tidied, nuke._replace(replaces="Nuke_Command_ConstructChinaCommandCenter"))

    def test_command_set_diff(self):
        # against Chaos's file with Tao's and plain China's dozer lists tidied (dozer_tidy): only the plants' lines
        old = dozer_tidy.tidy(_chaos_text(self.chaos, hwp.COMMAND_SET_INI)).splitlines()
        new = _text(self.files, hwp.COMMAND_SET_INI).splitlines()
        cut = new.index(hwp.COMMENT)
        diff = [d for d in difflib.ndiff(old, new[:cut - 1]) if d[:1] in "+-"]
        plus = sorted(re.match(r"^\+\s*(\d+)\s*=\s*(\S+)\s*$", d).groups() for d in diff if d[0] == "+")
        minus = [d for d in diff if d[0] == "-"]
        self.assertEqual(plus, sorted((str(p.slot), p.button) for p in hwp.PLANTS))
        self.assertEqual(minus, [])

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
        # a page-2 list folds into page one: the twins keep no page button, so a page-2 twin could never open
        self.assertEqual(hwp.twin_set(self.by_key["USA"], "Crazy_AmericaWarFactoryCommandSet_Down"),
                         "PRIV_USA_HeavyWeaponsPlantCommandSet")
        self.assertEqual([s for s in self.ours["CommandSet"] if s.startswith("priv_") and s.endswith("_down")], [])
        self.assertEqual(hwp.twin_set(self.by_key["China"], "ChinaWarFactoryCommandSetUpgrade_BMProduction"),
                         "PRIV_China_HeavyWeaponsPlantCommandSetUpgrade_BMProduction")
        self.assertEqual(hwp.twin_set(hwp.KWAI, "Tank_ChinaWarFactoryCommandSetUpgrade"), hwp.PLANT_SET_UPGRADE)
        with self.assertRaises(hwp.PlantMismatch):
            hwp.twin_set(hwp.KWAI, "Tank_ChinaBarracksCommandSet")

    def test_plant_objects(self):
        cut = []
        for p in hwp.PLANTS:
            gla = p.side == "GLA"
            old = _chaos_text(self.chaos, p.factory_ini)
            if p.key in hwp.PARKED_PLANTS:      # the parked vehicle's changes to the factory's Draw modules (the
                parked = hwp_parked.PARKED[p.side]                  # crane left out, the barricade hidden) are
                old = hwp_parked.hide_in_body(parked, hwp_parked.drop_draw(parked, old))     # in test_hwp_parked
            old = old.splitlines()
            # only the Object block: a block after it (Chaos's GLA file ends with ObjectReskin GLAHoleArmsDealer)
            # is left out with the comments and blank lines before it (LoadOrderTests)
            at = next((i for i, line in enumerate(old) for m in [_OBJECT_HEADER.match(line)]
                       if m and m.group(1).lower() != "object"), None)
            if at is not None:
                cut.append(p.key)
                old = old[:at]
                while old and not re.split(r";|//", old[-1])[0].strip():
                    old.pop()
            new = _text(self.files, hwp.plant_ini(p))
            # the China plants' missile Draw module is checked in tests/test_hwp_missile (2026-12-21), the USA / GLA
            # plants' parked vehicle in tests/test_hwp_parked (2026-12-22)
            for eol in ("\r\n", "\n"):
                new = new.replace(hwp_missile.draw_block(eol), "")
                for parked in hwp_parked.PARKED.values():
                    new = new.replace(hwp_parked.draw_block(parked, eol), "")
            new = new.splitlines()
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
        self.assertEqual(cut, ["GLA"])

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
        twins = sorted({hwp.twin_set(p, s) for p in hwp.PLANTS for s in TWINS[p.key]})    # USA's page 2 folds in
        trims = [ours for ours, _drop in hwp.LIST_TRIMS.values()]
        ours = {"Object": [p.object for p in hwp.PLANTS], "CommandSet": twins + trims,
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


# ---------------------------------------------------------------- the Crazy units (plan Task 4)
UNITS_PER_PLANT = {
    "Tank": ("V4", "LeadBeam", "Gattlinglord"),
    **{k: ("Battletank", "BuzzsawPaladin", "FanTruck", "TyphoonTruck") for k in ("USA", "AirF", "SupW", "Lazr", "Armor")},
    "China": ("LeadBeam", "NunchakuTank"),
    "Infa": ("MRLS", "PropagandaTruck"),
    "Nuke": ("GattlingNukeCannon", "MajorNuker"),
    "GLA": ("CFO", "QuadCookie", "CookieCrawler", "Jordan"),
    "Demo": ("Terromahawk",),
    "Slth": ("CombatCycleSquad", "AngryMob"),
}
_USA_FACTORIES = ("AmericaWarFactory AirF_AmericaWarFactory SupW_AmericaWarFactory Lazr_AmericaWarFactory "
                  "Armor_AmericaWarFactory")
REQUIREMENTS = {
    "LeadBeam": ["Tank_ChinaWarFactory ChinaWarFactory", "Tank_ChinaPropagandaCenter ChinaPropagandaCenter"],
    "Gattlinglord": ["Tank_ChinaWarFactory", "Tank_ChinaPropagandaCenter"],
    "Battletank": [_USA_FACTORIES], "BuzzsawPaladin": [_USA_FACTORIES], "FanTruck": [_USA_FACTORIES],
    "TyphoonTruck": [_USA_FACTORIES],
    "NunchakuTank": ["ChinaWarFactory"],
    "MRLS": ["Infa_ChinaWarFactory"], "PropagandaTruck": ["Infa_ChinaWarFactory", "Infa_ChinaPropagandaCenter"],
    "GattlingNukeCannon": ["Nuke_ChinaWarFactory", "Nuke_ChinaPropagandaCenter"], "MajorNuker": ["Nuke_ChinaBarracks"],
    "Terromahawk": [],
    "CombatCycleSquad": ["Slth_GLAArmsDealer"], "AngryMob": ["Slth_GLABarracks", "Slth_GLAPalace"],
    "CFO": ["GLAArmsDealer"], "QuadCookie": ["GLAArmsDealer"], "CookieCrawler": ["GLAArmsDealer", "GLAPalace"],
    "Jordan": ["GLAPalace"],
}
DOZER_WORD = {"USA": "AmericaDozer", "China": "ChinaDozer", "GLA": "GLAWorker"}
UPGRADE_FIELDS = ("TriggeredBy", "ConflictsWith", "UpgradeToGrant", "RemovesUpgrades",
                  "UpgradeCameo1", "UpgradeCameo2", "UpgradeCameo3", "UpgradeCameo4", "UpgradeCameo5",
                  "UpgradeRequired", "UpgradeToRemove")
# fields whose value is one upgrade name and then something else: UpgradeDie's "UpgradeToRemove = <upgrade> <module tag>"
UPGRADE_FIRST_WORD = ("UpgradeToRemove",)
BASELINE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dist", "backup",
                        "2026-12-19-hwp-baseline", "!!ChaosHeavyWeaponsPlant.gib")


def _code(line):
    return line.split(";", 1)[0].split("//", 1)[0]


def _object_block(text, name):
    return re.search(r"(?ms)^Object\s+" + re.escape(name) + r"\b.*?^End\b", text).group(0)


def _requirement_lines(body):
    m = re.search(r"(?ms)^\s*Prerequisites\s*$(.*?)^\s*End\b", body)
    if not m:
        return []
    return [" ".join(v.split()) for line in m.group(1).splitlines()
            for v in re.findall(r"^\s*Object\s*=\s*(.+)$", _code(line))]


def _blocks(text):
    """{(kind lower, name lower): block text} of an Object file (crazy_mod's split)."""
    from tools import crazy_mod
    return {(b.kind.lower(), b.name.lower()): b.text for b in crazy_mod.split_blocks(text)}


@unittest.skipUnless(HAVE_CHAOS_INI and HAVE_CRAZY, "Chaos v49 or Crazy Mod sources not found")
class CrazyUnitsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import crazy_mod
        cls.chaos, cls.files = _built()
        cls.text = _text(cls.files, crazy_mod.OBJECT_INI)
        cls.ini = cn.parse_ini([cls.text])
        texts = {k: bigfile.read_file(a, n).decode("latin-1") for k, (a, n) in cls.chaos.ini_files.items()}
        texts.update({p.lower(): _text(cls.files, p) for p in cls.files if p.lower().endswith(".ini")})
        cls.merged = cn.parse_ini(texts[k] for k in sorted(texts))

    def test_units_per_plant(self):
        self.assertEqual({p.key: p.units for p in hwp.PLANTS}, UNITS_PER_PLANT)
        self.assertEqual([u.key for u in hwp.CRAZY_UNITS][:2], ["LeadBeam", "Gattlinglord"])
        self.assertEqual(len(hwp.CRAZY_UNITS), 18)            # 17 of Crazy's + the Typhoon Truck (DERIVED)
        for u in hwp.CRAZY_UNITS:
            self.assertEqual(u.button, f"PRIV_Command_Construct{u.key}")
            self.assertEqual([p.key for p in hwp.plants_of(u.key)],
                             [k for k, units in UNITS_PER_PLANT.items() if u.key in units])

    def test_requirements(self):
        got = {u.key: _requirement_lines(_object_block(self.text, u.object)) for u in hwp.CRAZY_UNITS}
        self.assertEqual(got, REQUIREMENTS)
        for u in hwp.CRAZY_UNITS:
            body = _object_block(self.text, u.object)
            self.assertEqual([l for l in body.splitlines() if re.match(r"^\s*Science\s*=", _code(l))], [], u.key)

    def test_unit_requirements_refuse_unknown_buildings(self):
        from tools import crazy_mod
        crazy = hwp._crazy()
        u = hwp.unit("MajorNuker")
        self.assertEqual(hwp.unit_requirements(self.chaos, crazy, u), {"nuke_chinabarracks": "Nuke_ChinaBarracks"})
        fake = crazy_mod.Crazy.__new__(crazy_mod.Crazy)
        fake.__dict__.update(crazy.__dict__)
        key = ("object", u.object.lower())
        fake.blocks = dict(crazy.blocks)
        fake.blocks[key] = crazy.blocks[key]._replace(text=crazy.blocks[key].text.replace(
            "Object = Nuke_ChinaBarracks", "Object = Nuke_ChinaNoSuchBuildingXYZ"))
        with self.assertRaises(hwp.PlantMismatch):
            hwp.unit_requirements(self.chaos, fake, u)

    def test_requirements_buildable_by_each_general(self):
        # Review Focus 2: a requirement no dozer of that general builds greys the unit's button all game
        buttons = self.merged["CommandButton"]
        for p in hwp.PLANTS:
            start = (p.prefix + DOZER_WORD[p.side]).lower()
            buildable = set()
            for name, block in self.merged["CommandSet"].items():
                if not name.startswith(start):
                    continue
                for _slot, b in cn._fields(block["lines"]):
                    d = dict(cn._fields(buttons[b.lower()]["lines"])) if b.lower() in buttons else {}
                    if d.get("Command") == "DOZER_CONSTRUCT":
                        buildable.add(d.get("Object", "").lower())
            for key in p.units:
                u = hwp.unit(key)
                if key == "V4":
                    continue                        # Chaos's own unit, needs only the plant
                for line in _requirement_lines(_object_block(self.text, u.object)):
                    self.assertTrue({n.lower() for n in line.split()} & buildable, (p.key, key, line))

    def test_object_file(self):
        objects = self.ini["Object"]
        for u in hwp.CRAZY_UNITS:
            self.assertIn(u.object.lower(), objects, u.key)
        self.assertEqual({"nukecannonstrike", "mrlsgroundattack"} - set(self.ini["SpecialPower"]), set())
        first_object = re.search(r"(?m)^Object\s", self.text).start()
        for power in ("NukeCannonStrike", "MRLSGroundAttack"):
            self.assertLess(re.search(r"(?m)^SpecialPower\s+" + power + r"\b", self.text).start(), first_object)
        for gone in ("Cook_GLAPalace", "Cook_GLAArmsDealer", "Cook_GLAInfantryWorker", "Cook_GLACommandCenter"):
            self.assertNotIn(gone.lower(), objects, gone)
        self.assertTrue(self.text.startswith("; Crazy Mod units for the Heavy Weapons Plants"))

    def test_no_limit_no_hero(self):
        objects = self.ini["Object"]
        for u in hwp.CRAZY_UNITS:
            self.assertIsNone(cn._first(objects, u.object, "MaxSimultaneousOfType"), u.key)
            self.assertNotIn("HERO", (cn._first(objects, u.object, "KindOf") or "").split(), u.key)

    def test_every_upgrade_name_exists(self):
        # Review Focus 3: Module.cpp throws on an upgrade name it doesn't know
        known = set(self.chaos.ini["Upgrade"])
        for line in self.text.splitlines():
            m = re.match(r"^\s*(\w+)\s*=\s*(.*)$", _code(line))
            if m and m.group(1) in UPGRADE_FIELDS:
                words = m.group(2).split()
                for n in words[:1] if m.group(1) in UPGRADE_FIRST_WORD else words:
                    if n.upper() != "NONE":
                        self.assertIn(n.lower(), known, line)

    def test_cookie_crawler_built_in(self):
        body = _object_block(self.text, "Cook_GLAVehicleBattleBus")
        locos = [" ".join(_code(l).split("=", 1)[1].split()) for l in body.splitlines()
                 if re.match(r"^\s*Locomotor\s*=", _code(l))]
        self.assertEqual(locos, ["SET_NORMAL CookieCrawlerLocomotorPlus25"])
        self.assertIn("cookiecrawlerlocomotorplus25", self.ini["Locomotor"])
        self.assertIn("art\\w3d\\uvbttlbuscku.w3d", {k.lower() for k in self.files})

    def test_every_model_texture_shipped(self):
        # 2026-12-20: the C.F.O. showed a magenta disc in game (the engine's missing texture, missingtexture.cpp): its
        # model names "Cookie Texture.tga" (a space in it) and the build never shipped it. Every texture a shipped
        # model names (read from its TEXTURE_NAME chunks, not by our own scanner) is ours or the game's
        from tools import crazy_mod
        have = {p.rsplit("\\", 1)[-1] for p in crazy_mod.game_paths(self.chaos)}
        ours = {p.rsplit("\\", 1)[-1].lower() for p in self.files}
        gone = set()
        for p in self.files:
            if p.lower().endswith(".w3d"):
                for t in _w3d_textures(self.files[p]):
                    stem = t.rsplit(".", 1)[0]
                    if not {t, stem + ".tga", stem + ".dds"} & (have | ours):
                        gone.add((p.rsplit("\\", 1)[-1], t))
        self.assertEqual(sorted(gone), [])
        self.assertIn("art\\textures\\cookie texture.tga", {k.lower() for k in self.files})

    def test_fan_truck_boosted(self):
        # the user, 2026-12-22: 3x push, range 300, only enemies fly (spec 2026-12-22-fan-truck-boost-design.md)
        weapons, objects = self.ini["Weapon"], self.ini["Object"]
        self.assertEqual(cn._first(weapons, "FanTruckGun", "ShockWaveAmount"), "30.0")
        self.assertEqual(cn._first(weapons, "FanTruckGun", "AttackRange"), "300.0")
        self.assertEqual(cn._first(weapons, "FanTruckGun", "RadiusDamageAffects").split(), ["ENEMIES", "NEUTRALS"])
        self.assertEqual(cn._first(weapons, "FanTruckMissileAmbientDamage", "ShockWaveAmount"), "30.0")
        self.assertEqual(cn._first(weapons, "FanTruckMissileAmbientDamage", "AttackRange"), "15.0")
        self.assertEqual(cn._first(weapons, "FanTruckMissileAmbientDamage", "RadiusDamageAffects").split(),
                         ["ENEMIES", "NEUTRALS"])
        self.assertEqual(cn._first(objects, "AmericaVehicleFanTruck", "VisionRange"), "300")

    def test_typhoon_truck(self):
        # the user, 2026-12-24: a copy of the Fan Truck that throws in an arc, the old one kept
        # (spec 2026-12-24-fan-truck-arc-copy-design.md)
        from tools import crazy_mod
        weapons, objects = self.ini["Weapon"], self.ini["Object"]
        gun, truck = crazy_mod.TYPHOON_GUN, crazy_mod.TYPHOON
        self.assertIsNone(cn._first(weapons, gun, "ProjectileObject"))
        self.assertEqual(cn._first(weapons, "FanTruckGun", "ProjectileObject"), "FanTruckMissile")
        self.assertEqual(cn._first(weapons, gun, "PrimaryDamageRadius"), "15.0")
        self.assertEqual(cn._first(weapons, gun, "ShockWaveTaperOff"), "1.0")
        self.assertEqual(cn._first(weapons, gun, "ShockWaveAmount"), "60.0")       # 2x, at half the shots
        self.assertEqual(cn._first(weapons, gun, "DelayBetweenShots"), "60")
        self.assertEqual((cn._first(weapons, gun, "DamageType"), cn._first(weapons, gun, "DamageStatusType")),
                         ("STATUS", "IS_BRAKING"))                                  # takes the victim's brake off
        self.assertEqual(cn._first(weapons, "FanTruckGun", "DelayBetweenShots"), "1")
        self.assertEqual(cn._first(weapons, gun, "AttackRange"), "300.0")
        self.assertEqual(cn._first(weapons, gun, "RadiusDamageAffects").split(), ["ENEMIES", "NEUTRALS"])
        self.assertEqual(cn._first(objects, truck, "Weapon"), "PRIMARY " + gun)
        self.assertEqual(cn._first(objects, "AmericaVehicleFanTruck", "Weapon"), "PRIMARY FanTruckGun")
        self.assertEqual(cn._first(objects, truck, "DisplayName"), "OBJECT:PRIVTyphoonTruck")
        # 2026-12-27 the Camo Netting upgrade: its own button list = the Fan Truck's + Chaos's Camo Netting button
        ours, theirs = crazy_mod.TYPHOON_SET[2], crazy_mod.TYPHOON_SET[1]
        self.assertEqual(ours, "PRIV_HWP_TyphoonTruckCommandSet")
        self.assertEqual(cn._first(objects, truck, "CommandSet"), ours)
        self.assertEqual(cn._first(objects, crazy_mod.FAN_TRUCK, "CommandSet"), theirs)
        sets = self.merged["CommandSet"]
        fan = dict(cn._fields(sets[theirs.lower()]["lines"]))
        self.assertEqual(dict(cn._fields(sets[ours.lower()]["lines"])),
                         {**fan, "2": crazy_mod.CAMO_BUTTON, "3": hwp.ARC_BUTTON, "4": hwp.LIFT_BUTTON})
        self.assertEqual(sorted(fan), ["1", "11", "13", "14"])
        # its two attack modes: the buttons as Chaos's Dragon Tank has its two, on our own pictures and texts
        buttons = self.merged["CommandButton"]
        dragon = dict(cn._fields(self.chaos.ini["CommandButton"]["command_dragontankswitchtoflameballweapon"]["lines"]))
        for name, slot, picture, words in ((hwp.ARC_BUTTON, "PRIMARY", "PRIVHWP_TyphoonArc", ("Blow Away", "arc")),
                                           (hwp.LIFT_BUTTON, "SECONDARY", "PRIVHWP_TyphoonLift", ("Blow Up", "straight up"))):
            got = dict(cn._fields(buttons[name.lower()]["lines"]))
            self.assertEqual(list(got), list(dragon), name)
            self.assertEqual({k: v for k, v in got.items() if k in ("Command", "Options", "ButtonBorderType")},
                             {k: v for k, v in dragon.items() if k in ("Command", "Options", "ButtonBorderType")})
            self.assertEqual((got["WeaponSlot"], got["ButtonImage"]), (slot, picture))
            labels_ = hwp.labels(self.chaos.strings)
            self.assertEqual(labels_[got["TextLabel"]], words[0])
            self.assertIn(words[1], labels_[got["DescriptLabel"]])
            image = dict(cn._fields(self.merged["MappedImage"][picture.lower()]["lines"]))
            self.assertEqual((image["Texture"], image["Coords"]), (picture + ".tga", "Left:0 Top:0 Right:120 Bottom:96"))
            self.assertIn("Art\\Textures\\" + picture + ".tga", self.files)
        self.assertEqual(cn._first(self.ini["Object"], truck, "Weapon"), "PRIMARY " + gun)
        self.assertNotIn(crazy_mod.CAMO_BUTTON, fan.values())
        button = self.chaos.ini["CommandButton"][crazy_mod.CAMO_BUTTON.lower()]
        self.assertEqual(cn._first({"b": button}, "b", "Upgrade"), crazy_mod.CAMO_UPGRADE)
        self.assertEqual(cn._first({"b": button}, "b", "Command"), "OBJECT_UPGRADE")
        self.assertEqual(cn._first(objects, truck, "ButtonImage"), "PRIVHWP_TyphoonTruck")
        self.assertEqual(cn._first(objects, truck, "SelectPortrait"), "PRIVHWP_TyphoonTruck_L")
        self.assertEqual(cn._first(objects, "AmericaVehicleFanTruck", "ButtonImage"), "PRIVHWP_FanTruck")
        self.assertLess(self.text.index("Weapon " + gun), self.text.index("Object " + truck))   # ORDER
        # the copy differs from the built Fan Truck in its name, DisplayName, gun, the two pictures, its button list
        # and the Camo Netting modules at its end (2026-12-27): nothing else
        old = _object_block(self.text, "AmericaVehicleFanTruck").splitlines()
        new = _object_block(self.text, truck).splitlines()
        camo = list(crazy_mod.TYPHOON_CAMO)
        self.assertEqual(new[-len(camo) - 1:-1], camo)
        new = new[:-len(camo) - 1] + new[-1:]
        lift = list(crazy_mod.TYPHOON_LIFT)            # + the second gun's two lines under the first (2026-12-27)
        at = new.index("    Weapon = PRIMARY " + gun)
        self.assertEqual(new[at + 1:at + 1 + len(lift)], lift)
        del new[at + 1:at + 1 + len(lift)]
        self.assertEqual(len(old), len(new))
        self.assertEqual(len([1 for a, b in zip(old, new) if a != b]), 6)
        self.assertIsNone(cn._first(objects, "AmericaVehicleFanTruck", "StealthDelay"))
        labels = hwp.labels(self.chaos.strings)
        self.assertEqual(labels["OBJECT:PRIVTyphoonTruck"], "Typhoon Truck")
        self.assertEqual(labels["CONTROLBAR:PRIVConstructTyphoonTruck"], "Typhoon Truck")
        self.assertTrue(labels["CONTROLBAR:PRIVToolTipTyphoonTruck"].startswith("A Fan Truck with its fan aimed low"))
        self.assertTrue(labels["CONTROLBAR:PRIVToolTipTyphoonTruck"].endswith(
            "\\n \\n Strong vs. tanks, light vehicles, infantry \\n Weak vs. buildings, aircraft"))
        buttons = cn.parse_ini([_text(self.files, hwp.COMMAND_BUTTON_INI)])["CommandButton"]
        b = dict(cn._fields(buttons["priv_command_constructtyphoontruck"]["lines"]))
        self.assertEqual((b["Object"], b["TextLabel"], b["DescriptLabel"], b["ButtonImage"]),
                         (truck, "CONTROLBAR:PRIVConstructTyphoonTruck", "CONTROLBAR:PRIVToolTipTyphoonTruck",
                          "PRIVHWP_TyphoonTruck"))

    def test_tanks_own_pictures(self):
        # the user, 2026-12-27: "generate new icon for buzzsaw paladin and battle tank bro, it still use paladin icon"
        for obj, picture, source in (("AmericaTankSuper", "PRIVHWP_Battletank", "super_tank.png"),
                                     ("AmericaTankPaladinBuzzSaw", "PRIVHWP_BuzzsawPaladin", "buzzsaw_paladin.png")):
            self.assertEqual((cn._first(self.ini["Object"], obj, "ButtonImage"),
                              cn._first(self.ini["Object"], obj, "SelectPortrait")), (picture, picture + "_L"))
            for name in (picture, picture + "_L"):
                image = dict(cn._fields(self.merged["MappedImage"][name.lower()]["lines"]))
                self.assertEqual((image["Texture"], image["Coords"]), (picture + ".tga", "Left:0 Top:0 Right:120 Bottom:96"))
            self.assertIn("Art\\Textures\\" + picture + ".tga", self.files)
            self.assertEqual(os.path.basename(hwp.PICTURE_SOURCES[hwp.OWN_UNIT_PICTURES[picture]]), source)
        paladin = dict(cn._fields(self.chaos.ini["MappedImage"]["sapaladin"]["lines"]))["Texture"]
        self.assertNotIn(paladin, [dict(cn._fields(b["lines"])).get("Texture") for k, b in self.merged["MappedImage"].items()
                                   if k.startswith("privhwp_b")])

    def test_kwai_tanks(self):
        objects = self.ini["Object"]
        for name in ("ChinaTankUberGattling", "Tank_ChinaTankUberGattling"):
            self.assertEqual(cn._first(objects, name, "VisionRange"), "290", name)
            body = _object_block(self.text, name)
            weapons = {w for w in re.findall(r"(?m)^\s*Weapon\s*=\s*\S+\s+(\S+)", body) if w.upper() != "NONE"}
            ours = [w for w in weapons if w.lower() in self.ini["Weapon"]]
            self.assertTrue(ours, name)
            for w in ours:
                self.assertEqual(cn._first(self.ini["Weapon"], w, "AttackRange"), "290.0", w)
        if not os.path.exists(BASELINE):
            self.skipTest("baseline build not found")
        from tools import crazy_mod
        old = _blocks(bigfile.read_file(BASELINE, crazy_mod.OBJECT_INI).decode("latin-1"))
        # the baseline is Kwai's plant alone, from before the Fan Truck came (so its boost, 2026-12-22, is not here)
        self.assertNotIn(("object", crazy_mod.FAN_TRUCK.lower()), old)
        new = _blocks(self.text)
        for key, text in old.items():
            self.assertIn(key, new, key)
            if key == ("object", "chinatankubergattling"):
                diff = [(a, b) for a, b in zip(text.splitlines(), new[key].splitlines()) if a != b]
                self.assertEqual(len(text.splitlines()), len(new[key].splitlines()))
                self.assertEqual([(a.split("=")[1].split(), b.split("=")[1].split()) for a, b in diff],
                                 [(["Tank_ChinaWarFactory"], ["Tank_ChinaWarFactory", "ChinaWarFactory"]),
                                  (["Tank_ChinaPropagandaCenter"], ["Tank_ChinaPropagandaCenter", "ChinaPropagandaCenter"])])
            else:
                self.assertEqual(new[key], text, key)


# ---------------------------------------------------------------- the units on the panels (plan Task 5)
CRAZY_LISTS = ["ChinaTankLeadBeamCommandSet", "Tank_ChinaTankUberGattDefaultCommandSet",
               "AmericaVehicleFanTruckCommandSet", "Infa_ChinaVehicleMRLSCommandSet",
               "Infa_ChinaPropagandaTruckCommandSet", "ChinaVehicleGattNukeCannonCommandSet", "MajorNukerCommandSet",
               "Cook_GLAVehicleCFOCommandSet", "Cook_GLAVehicleQuadCannon", "Cook_GLAVehicleBattleBusCommandSet",
               "Cook_GLAInfantryJordanCommandSet"]
CRAZY_BUTTONS = ["Infa_Command_ChinaMRLSGroundAttack", "Infa_Command_ActivateSpeakers",
                 "Command_MajorNukerFireNuclearStrikeBeacon"]
TIP_LIMIT_DROPPED = ("Battletank", "GattlingNukeCannon", "LeadBeam", "Gattlinglord")


@unittest.skipUnless(HAVE_CHAOS_INI and HAVE_CRAZY, "Chaos v49 or Crazy Mod sources not found")
class PanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import crazy_mod
        cls.chaos, cls.files = _built()
        cls.crazy = hwp._crazy()
        cls.labels = hwp.labels(cls.chaos.strings)
        cls.ini = [p for p in sorted(cls.files) if p.lower().endswith(".ini")]
        cls.ours = cn.parse_ini(_text(cls.files, p) for p in cls.ini)
        texts = {k: bigfile.read_file(a, n).decode("latin-1") for k, (a, n) in cls.chaos.ini_files.items()}
        texts.update({p.lower(): _text(cls.files, p) for p in cls.ini})
        cls.merged = cn.parse_ini(texts[k] for k in sorted(texts))
        cls.object_text = _text(cls.files, crazy_mod.OBJECT_INI)

    def test_each_plant_panel(self):
        for p in hwp.PLANTS:
            want = {i + 1: hwp.unit(k).button for i, k in enumerate(p.units)}
            for s in hwp.factory_sets(_chaos_text(self.chaos, p.factory_ini)):
                slots = _slots(self.ours["CommandSet"][hwp.twin_set(p, s).lower()])
                self.assertEqual({k: v for k, v in slots.items() if k <= 12}, want, (p.key, s))
        self.assertEqual([hwp.unit(k).button for k in hwp.KWAI.units], ["PRIV_Command_ConstructV4Launcher",
                         "PRIV_Command_ConstructLeadBeam", "PRIV_Command_ConstructGattlinglord"])

    def test_unit_buttons(self):
        for u in hwp.CRAZY_UNITS:
            self.assertEqual(cn._fields(self.ours["CommandButton"][u.button.lower()]["lines"]),
                             [("Command", "UNIT_BUILD"), ("UnitSpecificSound", "MoneyWithdraw"), ("Object", u.object),
                              ("TextLabel", u.text_label), ("ButtonImage", u.picture), ("ButtonBorderType", "BUILD"),
                              ("DescriptLabel", u.tip_label)], u.key)

    def test_unit_lists_copied(self):
        text = _text(self.files, hwp.COMMAND_SET_INI)
        for name in CRAZY_LISTS:
            self.assertEqual(len(re.findall(r"(?im)^\s*CommandSet\s+" + re.escape(name) + r"\s*$", text)), 1, name)
        crawler = _slots(self.ours["CommandSet"]["cook_glavehiclebattlebuscommandset"])
        theirs = {int(k): v for k, v in hwp._crazy_fields(self.crazy.blocks[("commandset",
                                                                            "cook_glavehiclebattlebuscommandset")])}
        self.assertEqual(theirs[9], "Cook_Command_UpgradeGLADoughballWheels")
        self.assertEqual(crawler, {k: v for k, v in theirs.items() if k != 9})
        buttons = cn.parse_ini([_text(self.files, hwp.COMMAND_BUTTON_INI)])["CommandButton"]
        for b in CRAZY_BUTTONS:
            self.assertIn(b.lower(), buttons, b)

    def test_copied_lists_buy_each_upgrade_once(self):
        # Chaos points its Scout / Hellfire Drone buttons at the Battle Drone upgrade (it removed those drones): on
        # Crazy's Fan Truck list they would read "Scout Drone" / "Hellfire Drone" and buy a Battle Drone
        buttons = self.merged["CommandButton"]
        for s in CRAZY_LISTS:
            bought = [cn._first(buttons, b, "Upgrade") for _slot, b in cn._fields(self.ours["CommandSet"][s.lower()]["lines"])
                      if (cn._first(buttons, b, "Command") or "") == "OBJECT_UPGRADE"]
            self.assertEqual(len(bought), len(set(bought)), (s, bought))
        fan = _slots(self.ours["CommandSet"]["americavehiclefantruckcommandset"])
        self.assertEqual(fan, {1: "Command_ConstructAmericaVehicleBattleDrone", 11: "Command_AttackMove",
                               13: "Command_Guard", 14: "Command_Stop"})

    def test_special_power_buttons_resolve(self):
        # the buttons we add (Chaos's own are Chaos's: one of them lists 3 GPS Scrambler powers on one line)
        powers = set(self.chaos.ini["SpecialPower"]) | set(cn.parse_ini([self.object_text])["SpecialPower"])
        text = _text(self.files, hwp.COMMAND_BUTTON_INI)
        buttons = cn.parse_ini([text[text.index(hwp.COMMENT):]])["CommandButton"]
        self.assertTrue({b.lower() for b in CRAZY_BUTTONS} <= set(buttons))
        fired = 0
        for name, block in buttons.items():
            power = dict(cn._fields(block["lines"])).get("SpecialPower")
            if power:
                fired += 1
                self.assertIn(power.lower(), powers, name)
        self.assertEqual(fired, 2)                    # the M.R.L.S.'s Ground Attack, the Major Nuker's beacon

    def test_unit_special_powers_usable(self):
        # a SPECIAL_POWER button on a unit's list fires a power one of its modules has: Chaos's Paladin list
        # (the Battletank's and Buzzsaw Paladin's in Crazy) carries Chaos's IR Smoke, which neither tank has
        M = self.merged
        dead = []
        for u in hwp.CRAZY_UNITS:
            body = "\n".join(M["Object"][u.object.lower()]["lines"])
            powers = {p.lower() for p in re.findall(r"SpecialPowerTemplate\s*=\s*(\S+)", body)}
            for s in re.findall(r"(?m)^\s*CommandSet\s*=\s*([^\s;]+)", body):
                for slot, b in cn._fields(M["CommandSet"][s.lower()]["lines"]):
                    d = dict(cn._fields(M["CommandButton"][b.lower()]["lines"]))
                    if int(slot) <= 14 and d.get("Command", "").startswith("SPECIAL_POWER") and \
                            d.get("SpecialPower", "").lower() not in powers:
                        dead.append(f"{u.key}: {s} {slot} {b} ({d.get('SpecialPower')})")
        self.assertEqual(dead, [])
        for k in ("Battletank", "BuzzsawPaladin"):        # Chaos's list without its IR Smoke, Battle Drone kept
            obj = hwp.unit(k).object
            s = cn._first(M["Object"], obj, "CommandSet")
            self.assertEqual(_slots(M["CommandSet"][s.lower()]),
                             {1: "Command_ConstructAmericaVehicleBattleDrone", 11: "Command_AttackMove",
                              13: "Command_Guard", 14: "Command_Stop"}, k)
            self.assertEqual(s, "PRIV_HWP_AmericaTankPaladinCommandSet", k)

    def test_every_object_name_has_text(self):
        # every DisplayName in the Crazy Object file shows a text (the strike beacons' had none, not even in Crazy)
        strings = {**self.chaos.strings, **{k.lower(): v for k, v in self.labels.items()}}
        from tools import crazy_mod
        names = re.findall(r"(?m)^\s*DisplayName\s*=\s*([^\s;]+)", _text(self.files, crazy_mod.OBJECT_INI))
        self.assertEqual(sorted({n for n in names if n.lower() not in strings}), [])
        self.assertEqual(self.labels["OBJECT:NuclearStrikeBeacon"], "Nuclear Strike Beacon")

    def test_unit_labels(self):
        want = set(hwp.OUR_TEXTS)
        for u in hwp.CRAZY_UNITS:
            name = re.search(r"(?m)^\s*DisplayName\s*=\s*(\S+)", hwp._crazy_object(self.crazy, u.object).text)   # a DERIVED unit: its Crazy unit's
            want |= {label for label, src in ((name.group(1), "="), (u.text_label, u.text_from),
                                              (u.tip_label, u.tip_from))
                     if label.lower() not in self.chaos.strings and (src or label in hwp.OUR_TEXTS)}
        for b in CRAZY_BUTTONS:
            d = dict(hwp._crazy_fields(self.crazy.blocks[("commandbutton", b.lower())]))
            want |= {d["TextLabel"], d["DescriptLabel"]}
        plant_own = {hwp.NAME_LABEL, hwp.BUTTON_LABEL, hwp.TIP_LABEL, hwp.BUTTON_LABEL_Y, hwp.TIP_POWER_LABEL,
                     hwp.TIP_NO_POWER_LABEL, "CONTROLBAR:PRIVTooltipV4Launcher"}
        self.assertEqual(set(self.labels) - plant_own, want)
        for k, v in hwp.OUR_TEXTS.items():
            self.assertEqual(self.labels[k], v)
        self.assertEqual([k for k in self.labels if k.lower() in self.chaos.strings], [])
        for u in hwp.CRAZY_UNITS:
            self.assertNotIn("Build Limit", self.labels[u.tip_label], u.key)
            src = self.crazy.strings.get((u.tip_from or "").lower(), "")
            self.assertEqual(hwp.CRAZY_TIP_DROP in src, u.key in TIP_LIMIT_DROPPED, u.key)
        for b in CRAZY_BUTTONS:                       # Crazy's own words
            d = dict(hwp._crazy_fields(self.crazy.blocks[("commandbutton", b.lower())]))
            self.assertEqual(self.labels[d["TextLabel"]], self.crazy.strings[d["TextLabel"].lower()])

    def test_unit_pictures(self):
        mine = self.ours["MappedImage"]
        chaos_images = self.chaos.ini["MappedImage"]
        objects = self.merged["Object"]
        users = {}
        for o in objects.values():
            d = dict(cn._fields(o["lines"]))
            for f in ("ButtonImage", "SelectPortrait"):
                if d.get(f):
                    users.setdefault(d[f].lower(), set()).add(o["name"].lower())
        shipped = {k.rsplit("\\", 1)[-1].lower() for k in self.files}
        for u in hwp.CRAZY_UNITS:
            portrait = u.picture + "_L" if u.picture_from or u.picture in hwp.OWN_UNIT_PICTURES else u.picture
            self.assertEqual((cn._first(objects, u.object, "ButtonImage"), cn._first(objects, u.object, "SelectPortrait")),
                             (u.picture, portrait), u.key)
            body = _object_block(self.object_text, u.object)
            spawned = {n.lower() for n in re.findall(r"(?mi)^\s*SpawnTemplateName\s*=\s*(\S+)", body)}
            for pic in {u.picture, portrait}:
                self.assertIn(pic.lower(), mine, (u.key, pic))
                # one object per picture (Cameo Names' redraw rule); only a squad's own members (Crazy's Combat
                # Cycles) share the squad's picture, as Crazy drew it: that portrait then stays unnamed
                self.assertIn(u.object.lower(), users.get(pic.lower(), set()), (u.key, pic))
                self.assertEqual(users[pic.lower()] - {u.object.lower()} - spawned, set(), (u.key, pic))
            if u.picture_from:
                for end in ("", "_L"):
                    self.assertEqual(cn._fields(mine[(u.picture + end).lower()]["lines"]),
                                     cn._fields(chaos_images[(u.picture_from + end).lower()]["lines"]), (u.key, end))
            else:
                tex = dict(cn._fields(mine[u.picture.lower()]["lines"]))["Texture"].lower()
                stem = tex.rsplit(".", 1)[0]
                self.assertTrue({tex, stem + ".tga", stem + ".dds"} & shipped, (u.key, tex))
        for b in CRAZY_BUTTONS:
            pic = dict(cn._fields(self.ours["CommandButton"][b.lower()]["lines"]))["ButtonImage"]
            self.assertTrue(pic.lower() in mine or pic.lower() in chaos_images, (b, pic))
        for sheet in ("sngattnuke.tga", "snmlrs.tga", "cfo.tga", "snmlrsgroundattack.tga", "majornuker.tga"):
            self.assertIn(sheet, shipped, sheet)

    def test_hotkeys_every_plant_panel(self):
        # Review Focus 5: two buttons on one panel with one hotkey: the second never fires
        strings = {**self.chaos.strings, **{k.lower(): v for k, v in self.labels.items()}}
        M = self.merged
        plain = {cn._first(M["CommandMap"], m, "Key").lower()[4:] for m in M["CommandMap"]
                 if (cn._first(M["CommandMap"], m, "Modifiers") or "NONE").upper() == "NONE"
                 and (cn._first(M["CommandMap"], m, "Key") or "").upper().startswith("KEY_")}
        for p in hwp.PLANTS:
            for s in hwp.factory_sets(_chaos_text(self.chaos, p.factory_ini)):
                keys = [_hotkey(strings.get((cn._first(M["CommandButton"], b, "TextLabel") or "").lower()))
                        for slot, b in cn._fields(M["CommandSet"][hwp.twin_set(p, s).lower()]["lines"])
                        if int(slot) <= 14]
                keys = [k for k in keys if k]
                self.assertEqual(len(keys), len(set(keys)), (p.key, s, keys))
        for label in list(hwp.OUR_TEXTS) + [hwp.BUTTON_LABEL, hwp.BUTTON_LABEL_Y]:
            key = _hotkey(self.labels[label])
            if key:
                self.assertNotIn(key, plain, label)


@unittest.skipUnless(HAVE_CHAOS_INI and HAVE_CRAZY, "Chaos v49 or Crazy Mod sources not found")
class PictureTests(unittest.TestCase):
    """The USA and GLA plants' own pictures (Codex drawings, the user's picks USA A / GLA A, 2026-12-19), on their own
    sheets like Kwai's."""
    SHEETS = {"PlantUSA": ("PRIVHWP_PlantUSA.tga", "heavy_weapons_plant_usa.png"),
              "PlantGLA": ("PRIVHWP_PlantGLA.tga", "heavy_weapons_plant_gla.png"),
              "TyphoonTruck": ("PRIVHWP_TyphoonTruck.tga", "typhoon_truck.png")}   # the unit's (Codex, 2026-12-24)

    @classmethod
    def setUpClass(cls):
        cls.chaos, cls.files = _built()

    def test_usa_gla_textures(self):
        from PIL import Image
        import io
        for name, (sheet_name, master) in self.SHEETS.items():
            path = "Art\\Textures\\" + sheet_name
            self.assertEqual(hwp.TEXTURE_PATHS[name], path)
            self.assertEqual(os.path.basename(hwp.PICTURE_SOURCES[name]), master)
            data = self.files[path]
            self.assertEqual((data[2], data[16], data[17]), (2, 24, 0), name)   # uncompressed, 24-bit, bottom-left
            with Image.open(hwp.PICTURE_SOURCES[name]) as src:
                self.assertEqual(src.size, (600, 480), name)                    # 5:4, like the 120 x 96 cell
                want = src.convert("RGB").resize(cn.CELL, Image.LANCZOS)
            with Image.open(io.BytesIO(data)) as tga:
                self.assertEqual(tga.size, (128, 128), name)
                sheet = tga.convert("RGB")
            rest = Image.new("RGB", (128, 128))
            rest.paste(want, (0, 0))
            self.assertEqual(sheet.tobytes(), rest.tobytes(), name)            # the picture, black around it
            self.assertEqual(hwp.plant_picture(name).tobytes(), want.tobytes(), name)
        self.assertEqual(hwp.plant_picture().tobytes(), hwp.plant_picture("Plant").tobytes())   # Kwai's by default
        self.assertEqual(hwp.texture(), self.files[hwp.TEXTURE_PATH])

    def test_plant_pictures_use_our_sheets(self):
        images = cn.parse_ini([_text(self.files, hwp.IMAGES_INI)])["MappedImage"]
        for name, (sheet_name, _master) in self.SHEETS.items():
            for pic in ("PRIVHWP_" + name, "PRIVHWP_" + name + "_L"):
                self.assertEqual(dict(cn._fields(images[pic.lower()]["lines"])),
                                 {"Texture": sheet_name, "TextureWidth": "128", "TextureHeight": "128",
                                  "Coords": "Left:0 Top:0 Right:120 Bottom:96", "Status": "NONE"}, pic)
        self.assertEqual({p.key: p.picture for p in hwp.PLANTS if p.side != "China"},
                         {k: "PRIVHWP_Plant" + ("GLA" if k in GLA_KEYS else "USA")
                          for k in ROWS if k not in ("Tank", "China", "Infa", "Nuke")})

    def test_refuses_a_texture_name_chaos_has(self):
        import copy
        from PIL import Image
        for name, (sheet_name, _master) in self.SHEETS.items():
            fake = copy.copy(self.chaos)
            fake._sheets = {**self.chaos._sheets, sheet_name.lower(): Image.new("RGBA", (4, 4))}
            with self.assertRaises(hwp.PlantMismatch) as cm:
                hwp.build_files(fake)
            self.assertIn(sheet_name, str(cm.exception))

# a top-level Object / ObjectReskin / ChildObject header (Prerequisites' "Object = X" has "=", never one word after it)
_OBJECT_HEADER = re.compile(r"^\s*(Object|ObjectReskin|ChildObject)\s+([^\s=;]+)(?:\s+([^\s=;]+))?\s*(?:;.*)?$", re.I)


@unittest.skipUnless(HAVE_CHAOS_INI and HAVE_CRAZY, "Chaos v49 or Crazy Mod sources not found")
class LoadOrderTests(unittest.TestCase):
    """What the engine looks up while it reads the INI files (final review, 2026-12-19): a name read before its block
    is loaded throws (an ObjectReskin) or stays empty for good (a weapon an OCL names)."""

    @classmethod
    def setUpClass(cls):
        cls.chaos, cls.files = _built()

    def test_plant_files_hold_one_object(self):
        # each plant file is the factory's one Object block: Chaos's GLA ArmsDealer.ini also holds the
        # ObjectReskin GLAHoleArmsDealer, whose copy would load before GLAHole exists and stop the game
        for p in hwp.PLANTS:
            heads = [m.groups() for line in _text(self.files, hwp.plant_ini(p)).splitlines()
                     for m in [_OBJECT_HEADER.match(line)] if m]
            self.assertEqual(heads, [("Object", p.object, None)], p.key)

    def test_reskins_load_after_their_source(self):
        # EA INI::loadDirectory: Data\INI\Default\Object, then Data\INI\Object's own files (sorted), then its
        # subfolders' files; ThingFactory::parseObjectDefinition throws INI_INVALID_DATA for an ObjectReskin or
        # ChildObject whose source is not loaded yet (the game does not start)
        paths = {k: (a, n) for k, (a, n) in self.chaos.ini_files.items() if k.startswith("data\\ini\\")}
        texts = {k: bigfile.read_file(a, n).decode("latin-1") for k, (a, n) in paths.items()}
        texts.update({p.lower(): _text(self.files, p) for p in self.files if p.lower().endswith(".ini")})

        def order(folder):
            names = sorted(k for k in texts if k.startswith(folder))
            return ([k for k in names if "\\" not in k[len(folder):]] +
                    [k for k in names if "\\" in k[len(folder):]])
        seen, early = set(), []
        for path in order("data\\ini\\default\\object\\") + order("data\\ini\\object\\"):
            for line in texts[path].splitlines():
                m = _OBJECT_HEADER.match(line)
                if not m:
                    continue
                kind, name, source = m.group(1).lower(), m.group(2).lower(), (m.group(3) or "").lower()
                if kind != "object" and source not in seen:
                    early.append(f"{path}: {m.group(1)} {m.group(2)} {m.group(3)}")
                seen.add(name)
        self.assertEqual(early, [])

    def test_names_read_while_loading_come_first(self):
        # in PRIVCrazyTanks.ini every name the engine looks up while reading a block (INI::parseWeaponTemplate,
        # parseFXList, parseObjectCreationList...: "could be null!", never looked up again) must be defined above it.
        # Allowed later: an Object (looked up by name in the match) and a weapon's FireOCL / ProjectileDetonationOCL
        # (names: WeaponStore::postProcessLoad finds them after every file is loaded)
        from tools import crazy_mod
        blocks = crazy_mod.split_blocks(_text(self.files, crazy_mod.OBJECT_INI))
        at = {b.name.lower(): (i, b.kind.lower()) for i, b in enumerate(blocks)}
        later = []
        for i, b in enumerate(blocks):
            for t in set(crazy_mod._tokens(b.text)) - {b.name.lower()}:
                j, kind = at.get(t, (-1, None))
                if j > i and kind != "object" and not (b.kind.lower() == "weapon" and kind == "objectcreationlist"):
                    later.append(f"{b.kind} {b.name} names {kind} {blocks[j].name}, defined below it")
        self.assertEqual(sorted(later), [])