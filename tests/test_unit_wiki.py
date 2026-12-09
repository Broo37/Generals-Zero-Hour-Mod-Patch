"""Unit Wiki: the Full details part of the Unit Lookup cards, Ranges explained and the Excel sheet
(docs/superpowers/specs/2026-12-09-unit-wiki-design.md)."""
import functools
import os
import tempfile
import unittest

from tests.paths import CHAOS_GIB, GAME_DIR, HAVE_CHAOS
from tools import cameo_names as cn
from tools import unit_lookup as ul
from tools import unit_wiki as uw

CHAOS_DIR = os.path.dirname(CHAOS_GIB)


@functools.lru_cache(maxsize=None)
def _real_chaos():
    return cn.Chaos(CHAOS_DIR, GAME_DIR)


def _fake(ini, strings=None):
    chaos = cn.Chaos.__new__(cn.Chaos)          # real Chaos methods on a tiny INI instead of the archives
    chaos.ini, chaos.strings = cn.parse_ini([ini]), strings or {}
    return chaos


def _weapon(name, *fields):
    return f"Weapon {name}\n" + "".join(f"  {f}\n" for f in fields) + "End\n"


def _set(*weapons, cond="None"):
    return (f"  WeaponSet\n    Conditions = {cond}\n"
            + "".join(f"    Weapon = {slot} {w}\n" for slot, w in weapons) + "  End\n")


def _obj(name, body="", kind="VEHICLE", parent=None):
    head = f"ObjectReskin {name} {parent}" if parent else f"Object {name}"
    return f"{head}\n  KindOf = {kind}\n{body}End\n"


RANGE_INI = (
    _weapon("Missile", "AttackRange = 500.0", "PrimaryDamage = 100", "PrimaryDamageRadius = 25",
            "DelayBetweenShots = 2000", "DamageType = EXPLOSION")
    + _weapon("Mortar", "AttackRange = 300", "MinimumAttackRange = 100", "PrimaryDamage = 50",
              "DelayBetweenShots = 1000", "DamageType = EXPLOSION")
    + _weapon("Tagger", "AttackRange = 150", "PrimaryDamage = 1", "DamageType = STATUS")
    + _weapon("Zapper", "AttackRange = 150", "PrimaryDamage = 30", "DelayBetweenShots = 1000",
              "DamageType = NEW_THING")
    + _weapon("Stand", "AttackRange = 200", "PrimaryDamage = 1", "DamageType = EXPLOSION")
    + _weapon("Caller", "AttackRange = 999999", "PrimaryDamage = 10", "DelayBetweenShots = 1000")
    + _weapon("AirGun", "AttackRange = 320", "PrimaryDamage = 20", "DelayBetweenShots = 500", "DamageType = GATTLING",
              "AntiAirborneVehicle = Yes", "AntiGround = No")
    + _weapon("PDL", "AttackRange = 90", "PrimaryDamage = 100", "DamageType = EXPLOSION")
    + _obj("Launcher", "  VisionRange = 180\n  ShroudClearingRange = 200\n"
           + _set(("PRIMARY", "Missile"), ("SECONDARY", "AirGun")))
    + _obj("LauncherSkin", parent="Launcher")
    + _obj("Bare")
    + _obj("Arty", "  VisionRange = 250.0\n  ShroudClearingRange = 260\n  ShroudRevealToAllRange = 40\n"
           + _set(("PRIMARY", "Mortar")))
    + _obj("Tagged", _set(("PRIMARY", "Tagger")))
    + _obj("Odd", _set(("PRIMARY", "Zapper")))
    + _obj("StandIn", _set(("PRIMARY", "Stand")))
    + _obj("Call", _set(("PRIMARY", "Caller")))
    + _obj("Stub", "  BuildVariations = Launcher Arty\n")
    + _obj("Eye", "  VisionRange = 300\n"
           "  Behavior = StealthDetectorUpdate ModuleTag_D\n    DetectionRate = 500\n  End\n")
    + _obj("BigEye", "  VisionRange = 300\n"
           "  Behavior = StealthDetectorUpdate ModuleTag_D\n    DetectionRange = 450\n    InitiallyDisabled = Yes\n"
           "  End\n")
    + _obj("Sweeper", "  VisionRange = 300\n"
           "  Behavior = StealthDetectorUpdate ModuleTag_D\n    DetectionRange = 200\n"
           "    ExtraRequiredKindOf = MINE\n  End\n")
    + _obj("Medic", "  Behavior = AutoHealBehavior ModuleTag_H\n    StartsActive = Yes\n    HealingAmount = 10\n"
           "    HealingDelay = 1000\n    Radius = 120\n  End\n"
           "  Behavior = AutoHealBehavior ModuleTag_Self\n    StartsActive = Yes\n    HealingAmount = 5\n"
           "    HealingDelay = 1000\n  End\n")
    + _obj("LaterMedic", "  Behavior = AutoHealBehavior ModuleTag_H\n    HealingAmount = 3\n    HealingDelay = 500\n"
           "    Radius = 80\n  End\n")
    + _obj("Speaker", "  Behavior = PropagandaTowerBehavior ModuleTag_P\n    Radius = 150\n"
           "    HealPercentEachSecond = 2%\n  End\n", kind="STRUCTURE")
    + _obj("Shield", "  Behavior = PointDefenseLaserUpdate ModuleTag_L\n    WeaponTemplate = PDL\n"
           "    ScanRange = 200\n  End\n")
)


class RangesTests(unittest.TestCase):
    """Sight, reveal, shown to all, stealth detection and auras, from the fields the engine reads."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake(RANGE_INI)

    def test_sight_and_reveal(self):
        self.assertEqual(uw.ranges(self.chaos, "Launcher"), {"sight": 180, "reveal": 200})

    def test_inherited_from_parent(self):              # an ObjectReskin keeps its parent's fields
        self.assertEqual(uw.ranges(self.chaos, "LauncherSkin"), {"sight": 180, "reveal": 200})

    def test_engine_defaults(self):                    # no VisionRange: 0; no ShroudClearingRange (-1): reveals none
        self.assertEqual(uw.ranges(self.chaos, "Bare"), {"sight": 0, "reveal": 0})

    def test_shown_to_all(self):
        self.assertEqual(uw.ranges(self.chaos, "Arty"), {"sight": 250, "reveal": 260, "all": 40})

    def test_build_stub_uses_its_first_variation(self):
        self.assertEqual(uw.ranges(self.chaos, "Stub"), {"sight": 180, "reveal": 200})

    def test_detector_without_range_uses_sight(self):  # StealthDetectorUpdate.cpp: DetectionRange, else VisionRange
        self.assertEqual(uw.ranges(self.chaos, "Eye")["detect"], 300)
        self.assertNotIn("detect_later", uw.ranges(self.chaos, "Eye"))

    def test_detector_range_and_later(self):
        r = uw.ranges(self.chaos, "BigEye")
        self.assertEqual((r["detect"], r["detect_later"]), (450, True))

    def test_mine_detector_is_not_a_stealth_detector(self):
        self.assertNotIn("detect", uw.ranges(self.chaos, "Sweeper"))

    def test_heal_aura_only_with_a_radius(self):       # Radius 0 heals only itself (AutoHealBehavior.cpp)
        self.assertEqual(uw.ranges(self.chaos, "Medic")["auras"], [["heal", 120, 10, 1.0, False]])
        self.assertEqual(uw.ranges(self.chaos, "LaterMedic")["auras"], [["heal", 80, 3, 0.5, True]])

    def test_propaganda_aura(self):
        self.assertEqual(uw.ranges(self.chaos, "Speaker")["auras"], [["propaganda", 150, 2.0]])

    def test_point_defense_uses_its_weapon_range(self):   # ScanRange is only how far it looks; it fires at 90
        self.assertEqual(uw.ranges(self.chaos, "Shield")["auras"], [["pointdefense", 90]])

    def test_missing_object(self):
        self.assertEqual(uw.ranges(self.chaos, "Nothing"), {})


class WeaponsTests(unittest.TestCase):
    """Every weapon of the starting set: [slot, tag, range, min, damage, per second, type, splash, on order]."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake(RANGE_INI)

    def test_attack_weapons(self):
        self.assertEqual(uw.weapons(self.chaos, "Launcher"),
                         [["Primary", "Ground", 500, 0, "100", "50", "Explosive", 25, False],
                          ["Secondary", "Air", 320, 0, "20", "40", "Gattling", 0, False]])

    def test_minimum_range(self):
        self.assertEqual(uw.weapons(self.chaos, "Arty"), [["Primary", "Ground", 300, 100, "50", "50", "Explosive",
                                                           0, False]])

    def test_weapon_that_does_no_harm(self):           # a status tagger: its type, no damage, no target tag
        self.assertEqual(uw.weapons(self.chaos, "Tagged"), [["Primary", "", 150, 0, "", "", "Status", 0, False]])

    def test_stand_in_shows_no_damage(self):           # damage 1: what it fires does the work (the card's numbers)
        self.assertEqual(uw.weapons(self.chaos, "StandIn")[0][4:6], ["", ""])

    def test_anywhere(self):                           # a call-in reaches anywhere: range -1
        self.assertEqual(uw.weapons(self.chaos, "Call")[0][2], -1)

    def test_unknown_damage_type_stops_the_build(self):
        with self.assertRaisesRegex(uw.WikiMismatch, "NEW_THING"):
            uw.weapons(self.chaos, "Odd")

    def test_no_weapons(self):
        self.assertEqual(uw.weapons(self.chaos, "Bare"), [])


class RangeNotesTests(unittest.TestCase):
    """Plain lines made from the numbers."""

    def test_shoots_past_its_reveal_and_its_sight(self):
        rng = {"sight": 180, "reveal": 200}
        notes = uw.range_notes(rng, [["Primary", "Ground", 500, 0, "100", "50", "Explosive", 25, False]], 2.2)
        self.assertEqual(notes, [
            "Shoots farther than it reveals (500 vs 200): past 200 it needs another unit or a scan to show the "
            "target.",
            "On its own it picks targets out to about 396 (sight 180 × 2.2); order it to attack farther ones."])

    def test_minimum_range_detector_and_shown_to_all(self):
        rng = {"sight": 250, "reveal": 260, "all": 40, "detect": 300, "detect_later": True}
        notes = uw.range_notes(rng, [["Primary", "Ground", 250, 100, "50", "50", "Explosive", 0, False]], 2.2)
        self.assertEqual(notes, ["Can't hit anything closer than 100: an enemy that gets that close is safe from it.",
                                 "Detects stealth units within 300 (after an upgrade).",
                                 "Enemies see the area within 40 around it."])

    def test_weapons_fired_only_on_order_do_not_count(self):   # the Patriot's assist weapon (AutoChooseSources NONE)
        rows = [["Primary", "Ground", 225, 0, "35", "50", "Explosive", 5, False],
                ["Secondary", "Ground + Air", 450, 50, "35", "78", "Explosive", 5, True]]
        self.assertEqual(uw.range_notes({"sight": 360, "reveal": 360}, rows, 2.2),
                         ["Reveals farther than it shoots (360 vs 225): it can spot for longer-range units."])

    def test_spotter(self):                            # reveals well past its guns
        notes = uw.range_notes({"sight": 300, "reveal": 400}, [["Primary", "Ground", 150, 0, "5", "", "Guns", 0,
                                                                False]], 2.2)
        self.assertEqual(notes, ["Reveals farther than it shoots (400 vs 150): it can spot for longer-range units."])

    def test_no_reveal_at_all(self):
        notes = uw.range_notes({"sight": 0, "reveal": 0}, [["Primary", "Ground", 100, 0, "5", "", "Guns", 0, False]],
                               2.2)
        self.assertEqual(notes[0], "Reveals nothing itself: it needs another unit or a scan to show its targets.")
        self.assertEqual(notes[1], "Never picks targets on its own (sight 0): order it to attack.")

    def test_harmless_and_anywhere_weapons_are_not_its_range(self):
        rows = [["Primary", "", 900, 0, "", "", "Status", 0, False], ["Secondary", "Ground", -1, 0, "10", "", "Explosive",
                                                                      0, False]]
        self.assertEqual(uw.range_notes({"sight": 100, "reveal": 100}, rows, 2.2), [])


class ExamplesTests(unittest.TestCase):
    def test_highest_one_per_name_map_wide_left_out(self):
        def card(name, reach, sight):
            return {"name": name, "wiki": {"w": [["Primary", "Ground", reach, 0, "1", "", "Guns", 0, False]],
                                           "r": {"s": sight, "v": sight}}}
        cards = [card("A", 500, 100), card("A", 500, 100), card("B", 99999, 50), card("C", 300, 400), card("D", 200, 0)]
        self.assertEqual(uw.examples(cards, 2), {"range": [[0, 500], [3, 300]], "sight": [[3, 400], [0, 100]],
                                                 "reveal": [[3, 400], [0, 100]]})


class ArmorRowsTests(unittest.TestCase):
    def test_every_dealt_type_highest_first(self):
        table = {"FLAME": 1.5, "SMALL_ARMS": 0.25, "DEFAULT": 1.0}
        self.assertEqual(uw.armor_rows(table, {"FLAME", "SMALL_ARMS", "EXPLOSION", "CRUSH"}, crushable=False),
                         [["Flame", 150], ["Explosive", 100], ["Guns", 25]])
        self.assertIn(["Crush", 100], uw.armor_rows(table, {"FLAME"}, crushable=True))


BUTTONS_INI = (
    "CommandButton Build_Tank\n  Command = UNIT_BUILD\n  Object = Tank\n  TextLabel = CONTROLBAR:Tank\n"
    "  ButtonImage = Pic\nEnd\n"
    "CommandButton Build_Hidden\n  Command = UNIT_BUILD\n  Object = Tank\n  TextLabel = CONTROLBAR:None\nEnd\n"
    "CommandButton Up_Armor\n  Command = PLAYER_UPGRADE\n  Upgrade = Upgrade_Armor\n  TextLabel = UP:Armor\nEnd\n"
    "CommandButton Up_Gun\n  Command = OBJECT_UPGRADE\n  Upgrade = Upgrade_Gun\n  TextLabel = UP:Gun\nEnd\n"
    "CommandButton Power_Drop\n  Command = SPECIAL_POWER\n  SpecialPower = SuperDrop\n  TextLabel = P:Drop\nEnd\n"
    "CommandButton Fire_Now\n  Command = FIRE_WEAPON\n  TextLabel = P:Fire\nEnd\n"
    "CommandButton Command_Stop\n  Command = STOP\n  TextLabel = P:Stop\nEnd\n"
    "CommandButton Command_Sell\n  Command = SELL\n  TextLabel = P:Sell\nEnd\n"
    "CommandSet FactorySet\n  1 = Build_Tank\n  2 = Build_Hidden\n  3 = Up_Armor\n  4 = Up_Gun\n  5 = Power_Drop\n"
    "  6 = Fire_Now\n  7 = Command_Stop\n  8 = Command_Sell\n  9 = Up_Armor\n  10 = Up_Scroll\nEnd\n"
    "MappedImage Pic\n  Texture = Pic.tga\nEnd\n"
    "Upgrade Upgrade_Armor\n  BuildCost = 800\nEnd\nUpgrade Upgrade_Gun\n  BuildCost = 0\n  BuildTime = 5\nEnd\n"
    "Upgrade Upgrade_Scroll\n  BuildCost = 0\n  BuildTime = 0\nEnd\n"
    "CommandButton Up_Scroll\n  Command = OBJECT_UPGRADE\n  Upgrade = Upgrade_Scroll\n  TextLabel = UP:Scroll\nEnd\n"
    "Locomotor TankLoco\n  Speed = 45\nEnd\n"
    + _obj("Factory", "  CommandSet = FactorySet\n", kind="STRUCTURE")
    + _obj("Tank", "  CrusherLevel = 2\n  CrushableLevel = 1\n  Locomotor = SET_NORMAL TankLoco\n"
           "  Behavior = StealthUpdate ModuleTag_S\n    InnateStealth = Yes\n  End\n"
           "  Behavior = TransportContain ModuleTag_T\n    Slots = 5\n  End\n")
    + _obj("Soldier", "", kind="INFANTRY"))
BUTTONS_STRINGS = {"controlbar:tank": "Tank", "up:armor": "Composite Armor", "up:gun": "Gun", "p:drop": "Drop",
                   "p:fire": "Fire!", "p:stop": "Stop", "p:sell": "Sell", "up:scroll": "Scroll down"}


class ButtonsAndBodyTests(unittest.TestCase):
    """Production (what its buttons build, upgrade and do) and body (speed, crush, stealth, seats)."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake(BUTTONS_INI, BUTTONS_STRINGS)

    def test_buttons(self):
        self.assertEqual(uw.buttons(self.chaos, "Factory"),
                         {"builds": ["Tank"], "upgrades": [["Composite Armor", 800], ["Gun", 0]],
                          "abilities": ["Drop", "Fire!"]})        # shown once each; no Stop, Sell, hidden button
        # nor a free upgrade with no research time: Chaos's build-list scroll and taunt buttons are such tricks

    def test_no_buttons(self):
        self.assertEqual(uw.buttons(self.chaos, "Soldier"), {"builds": [], "upgrades": [], "abilities": []})

    def test_body(self):
        self.assertEqual(uw.body(self.chaos, "Tank", top_crusher=3),
                         {"speed": 45, "crusher": 2, "crushable": 1, "crushed": True, "stealth": ["off", "now"],
                          "seats": {"Seats": "5"}})

    def test_body_engine_defaults(self):               # CrusherLevel 0, CrushableLevel 255 (ThingTemplate.cpp)
        self.assertEqual(uw.body(self.chaos, "Soldier", top_crusher=3),
                         {"speed": None, "crusher": 0, "crushable": 255, "crushed": False, "stealth": None,
                          "seats": {}})


def _sheet_data():
    wiki = {"r": {"s": 180, "v": 200, "d": 250}, "n": [], "a": 0, "b": {"sp": 60},
            "w": [["Primary", "Ground + Air", 500, 100, "150", "20", "Explosive", 10, False],
                  ["Tertiary", "Air", 400, 0, "5.5", "", "Guns", 0, False]],
            "p": {"t": 20.0, "pw": -2, "at": [], "nd": [], "bd": [], "up": [], "ab": []}}
    plain = {"r": {}, "n": [], "a": 1, "b": {"sp": None}, "w": [],
             "p": {"t": 7.5, "pw": 0, "at": [], "nd": [], "bd": [], "up": [], "ab": []}}
    return {"generals": [{"short": "USA", "faction": "USA"}, {"short": "Laser", "faction": "USA"}],
            "armors": [[["Explosive", 50], ["Guns", 100]], [["Guns", 25], ["Explosive", 100]]],
            "cards": [{"name": "Tomahawk", "alias": "", "kind": "Vehicle", "by": [[0, []], [1, []]], "cost": 1200,
                       "stats": {"top": [["HP", "240"], ["Speed", "60"]], "guns": [], "inside": ""}, "wiki": wiki},
                      {"name": "Fence", "alias": "Wall", "kind": "Building", "by": [[1, []]], "cost": 0,
                       "stats": {"top": [["HP each", "50"]], "guns": [], "inside": ""}, "wiki": plain}]}


class SheetTests(unittest.TestCase):
    """The Excel sheet of every card: one row each, frozen header, filters on."""

    def test_rows_and_columns(self):
        import openpyxl
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "unit-wiki.xlsx")
            self.assertEqual(uw.write_xlsx(_sheet_data(), path), 2)
            ws = openpyxl.load_workbook(path).active
            rows = [[c.value for c in r] for r in ws.iter_rows()]
        head = rows[0]
        self.assertEqual(head[:13], ["Name", "Build button", "Side", "Generals", "Kind", "Cost", "Build time (s)",
                                     "Power", "HP", "Speed", "Sight", "Reveals", "Detects stealth"])
        self.assertEqual(head[13:19], ["Primary range", "Primary min range", "Primary damage", "Primary per second",
                                       "Primary type", "Primary ground/air"])
        self.assertEqual(head[-2:], ["Armor Explosive %", "Armor Guns %"])
        self.assertEqual(ws.freeze_panes, "B2")
        self.assertEqual(ws.auto_filter.ref, f"A1:{openpyxl.utils.get_column_letter(len(head))}3")
        tom = dict(zip(head, rows[1]))
        self.assertEqual([tom[k] for k in ("Name", "Side", "Generals", "Cost", "Build time (s)", "Power", "HP", "Speed",
                                           "Sight", "Reveals", "Detects stealth")],
                         ["Tomahawk", "USA", "USA, Laser", 1200, 20, -2, 240, 60, 180, 200, 250])
        self.assertEqual([tom[f"Primary {k}"] for k in ("range", "min range", "damage", "per second", "type",
                                                        "ground/air")],
                         [500, 100, 150, 20, "Explosive", "Ground + Air"])
        self.assertEqual((tom["Secondary range"], tom["Tertiary damage"], tom["Tertiary per second"]), (None, 5.5, None))
        self.assertEqual((tom["Armor Explosive %"], tom["Armor Guns %"]), (50, 100))
        fence = dict(zip(head, rows[2]))
        self.assertEqual((fence["Build button"], fence["HP"], fence["Speed"], fence["Build time (s)"], fence["Sight"]),
                         ("Wall", 50, None, 7.5, 0))      # sight 0 (engine default), sorts as a number


class PageTemplateTests(unittest.TestCase):
    """The page's new parts are in the template (the browser check in docs/unit-lookup.md covers how they work)."""

    @classmethod
    def setUpClass(cls):
        cls.html = ul.page_html({"generals": [], "lists": [], "cards": [], "armors": [], "guard": 2.2,
                                 "ranges": {"range": [], "sight": [], "reveal": []}})

    def test_parts(self):
        for text in ("Full details", "Ranges explained", "Browse", 'id="browse-btn"', 'id="ranges-btn"',
                     'id="view"'):
            self.assertIn(text, self.html)

    def test_history_counts_its_own_steps(self):    # Back never leaves the page: it knows how deep it went
        self.assertIn("history.pushState", self.html)
        self.assertNotIn("innerHTML", self.html)

    def test_range_words_match_the_engine(self):     # the help screen states the engine's rules, not guesses
        for text in ("GuardOuterModifierHuman", "ShroudClearingRange", "VisionRange", "DetectionRange",
                     "MinimumAttackRange", "PrimaryDamageRadius", "not verified"):
            self.assertIn(text, self.html)


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class ChaosRangesTests(unittest.TestCase):
    """The real Chaos v49 numbers (read 2026-12-09)."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _real_chaos()

    def test_tomahawk(self):
        r = uw.ranges(self.chaos, "AmericaVehicleTomahawk")
        self.assertEqual((r["sight"], r["reveal"]), (180, 200))
        self.assertEqual(uw.weapons(self.chaos, "AmericaVehicleTomahawk")[0][:3], ["Primary", "Ground + Air", 500])   # Chaos: it hits aircraft too

    def test_overlord(self):
        r = uw.ranges(self.chaos, "ChinaTankOverlord")
        self.assertEqual((r["sight"], r["reveal"]), (150, 200))
        self.assertEqual(uw.weapons(self.chaos, "ChinaTankOverlord")[0][2], 175)

    def test_patriot(self):
        r = uw.ranges(self.chaos, "AmericaPatriotBattery")
        self.assertEqual((r["sight"], r["reveal"]), (360, 360))
        self.assertEqual(uw.weapons(self.chaos, "AmericaPatriotBattery")[0][2], 225)

    def test_war_factory_builds_vehicles(self):
        builds = uw.buttons(self.chaos, "AmericaWarFactory")["builds"]
        self.assertIn("AmericaVehicleTomahawk", builds)
        self.assertNotIn("AmericaInfantryRanger", builds)

    def test_overlord_body(self):
        b = uw.body(self.chaos, "ChinaTankOverlord", top_crusher=3)
        self.assertGreater(b["crusher"], 0)
        self.assertGreater(b["speed"], 0)

    def test_guard_factor(self):                       # AIData.ini GuardOuterModifierHuman (Zero Hour: 2.2)
        self.assertEqual(uw.guard_factor(self.chaos), 2.2)


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class ChaosBuildTests(unittest.TestCase):
    """build_unit_lookup.py writes the page and the sheet from the installed Chaos."""

    def test_page_and_sheet(self):
        import openpyxl
        import build_unit_lookup
        with tempfile.TemporaryDirectory() as d:
            page, sheet = os.path.join(d, "unit-lookup.html"), os.path.join(d, "unit-wiki.xlsx")
            counts = build_unit_lookup.build(CHAOS_DIR, GAME_DIR, page, sheet)
            self.assertEqual(counts["rows"], counts["cards"])
            self.assertLess(counts["bytes"], 3_000_000)
            wb = openpyxl.load_workbook(sheet, read_only=True)
            rows = [list(r) for r in wb.active.iter_rows(values_only=True)]
            wb.close()                                  # read-only keeps the file open (Windows can't delete it)
        head = rows[0]
        self.assertEqual(len(rows) - 1, counts["cards"])
        tom = [dict(zip(head, r)) for r in rows[1:] if r[0] == "Hummahawk"]   # Chaos names the Tomahawk so
        self.assertTrue(tom)
        self.assertEqual((tom[0]["Sight"], tom[0]["Reveals"], tom[0]["Primary range"]), (180, 200, 500))


if __name__ == "__main__":
    unittest.main()
