"""Cameo Names upgrade Affects line (docs/superpowers/specs/2026-12-17-cameo-names-affects-line-design.md)."""
import os
import unittest

from tests.paths import CHAOS_GIB, GAME_DIR, HAVE_CHAOS
from tests.test_unit_lookup import _fake, _object, _set, _template
from tools import affects
from tools import cameo_names as cn

CHAOS_DIR = os.path.dirname(CHAOS_GIB)


def _upgrade_button(name, upgrade, command="PLAYER_UPGRADE", tip=None):
    return (f"CommandButton {name}\n  Command = {command}\n  Upgrade = {upgrade}\n  TextLabel = CONTROLBAR:{name}\n"
            + (f"  DescriptLabel = {tip}\n" if tip else "") + "  ButtonImage = Pic\nEnd\n")


def _build(name, obj):
    return (f"CommandButton {name}\n  Command = DOZER_CONSTRUCT\n  Object = {obj}\n  TextLabel = CONTROLBAR:{obj}\n"
            "  ButtonImage = Pic\nEnd\n")


def _module(kind, upgrade, tag):
    return f"  Behavior = {kind} ModuleTag_{tag}\n    TriggeredBy = {upgrade}\n  End\n"


def _named(name, body="", kind="VEHICLE"):
    return _object(name, f"  DisplayName = OBJECT:{name}\n" + body, kind)


# 2 generals; GenA's command center shows 4 upgrade buttons, GenB's only Up_Armor (a shared button)
REACH_INI = (
    _template("GenA", "SideA", "GUI:A", "CCA", ["DozerA"]) + _template("GenB", "SideB", "GUI:B", "CCB", ["DozerB"])
    + "MappedImage Pic\n  Texture = Pic.tga\nEnd\n"
    + _upgrade_button("Up_Armor", "Upgrade_Armor", tip="TIP:Armor")
    + _upgrade_button("Up_Panel", "Upgrade_Panel", tip="TIP:Panel")
    + _upgrade_button("Up_Menu", "Upgrade_Menu", tip="TIP:Menu")
    + _upgrade_button("Up_Drone", "Upgrade_Drone", command="OBJECT_UPGRADE")
    + "Upgrade Upgrade_Armor\n  BuildTime = 20.0\nEnd\n" + "Upgrade Upgrade_Panel\nEnd\n"
    + "Upgrade Upgrade_Menu\nEnd\n" + "Upgrade Upgrade_Drone\n  Type = OBJECT\nEnd\n"
    + "".join(_build(f"Build_{o}", o) for o in ("Tank", "Jet", "Soldier", "Stub", "Skin", "Bike"))
    + _set("SetCCA", "Up_Armor", "Up_Panel", "Up_Menu", "Up_Drone") + _set("SetCCB", "Up_Armor")
    + _set("SetDozerA", "Build_Tank", "Build_Jet", "Build_Soldier", "Build_Stub", "Build_Skin")
    + _set("SetDozerB", "Build_Bike")
    # CCA only hands out sciences for Up_Armor and Up_Panel (2026-12-17 final review, user: "Leave them out"): a carrier,
    # not a unit the upgrade improves, so it never counts, and Up_Panel still falls back to the panel icon
    + _named("CCA", "  CommandSet = SetCCA\n" + _module("GrantScienceUpgrade", "Upgrade_Armor", 1)
             + _module("GrantScienceUpgrade", "Upgrade_Panel", 2), "STRUCTURE")
    + _object("CCB", "  CommandSet = SetCCB\n", "STRUCTURE")
    + _object("DozerA", "  CommandSet = SetDozerA\n") + _object("DozerB", "  CommandSet = SetDozerB\n")
    + _named("Tank", _module("ArmorUpgrade", "Upgrade_Armor", 1))
    + _named("Jet", _module("ModelConditionUpgrade", "Upgrade_Armor", 1) + "  UpgradeCameo1 = Upgrade_Armor\n",
             "AIRCRAFT")
    + _named("Soldier", _module("CommandSetUpgrade", "Upgrade_Menu", 1) + "  UpgradeCameo2 = Upgrade_Panel\n",
             "INFANTRY")
    + _named("Stub", "  BuildVariations = VarA VarB\n")
    + _object("VarA") + _object("VarB", _module("WeaponBonusUpgrade", "Upgrade_Armor", 1))
    + "ObjectReskin Skin Tank\n  DisplayName = OBJECT:Skin\nEnd\n"
    + _named("Bike", _module("MaxHealthUpgrade", "Upgrade_Other Upgrade_Armor", 1))
    + _named("Shell", _module("ArmorUpgrade", "Upgrade_Armor", 1)))
REACH_STRINGS = {"gui:a": "General A", "gui:b": "General B", "object:tank": "Tank", "object:jet": "Jet",
                 "object:soldier": "Soldier", "object:stub": "Stub Tank", "object:skin": "Tank Skin",
                 "object:bike": "Bike", "object:shell": "Shell", "object:cca": "Command Center",
                 **{f"controlbar:{b.lower()}": b for b in ("Up_Armor", "Up_Panel", "Up_Menu", "Up_Drone", "Tank",
                                                          "Jet", "Soldier", "Stub", "Skin", "Bike")}}


class AffectsLineTests(unittest.TestCase):
    """The line: names A to Z when the whole line fits (cn.TIP_LINE_MAX, 58), else counts by kind (user pick B)."""

    def test_empty(self):
        self.assertEqual(affects.affects_line({}), "")

    def test_names_a_to_z(self):
        self.assertEqual(affects.affects_line({"Supply Center": "building", "Oil Derrick": "building"}),
                         "Affects: Oil Derrick, Supply Center")

    def test_boundary(self):                      # "Affects: " is 9 characters
        # 55 = cn.TIP_LINE_MAX less 3: Tactical's icon + space and the tooltip's 1-space indent must still fit the
        # box in Contra's wider font (test_contra test_build_tactical measured a 58-character line at 678 px > 672)
        self.assertEqual(affects.LINE_MAX, cn.TIP_LINE_MAX - 3)
        self.assertEqual(affects.affects_line({"x" * 46: "vehicle"}), "Affects: " + "x" * 46)     # 55: names
        self.assertEqual(affects.affects_line({"x" * 47: "vehicle"}), "Affects: 1 vehicle")       # 56: count

    def test_counts(self):
        names = {"Alpha Tank Destroyer": "vehicle", "Bravo Heavy Tank": "vehicle", "Charlie Gunship": "aircraft",
                 "Delta Rifleman": "soldier", "Echo Gun Tower": "building"}
        self.assertEqual(affects.affects_line(names), "Affects: 2 vehicles, 1 aircraft, 1 soldier, 1 building")

    def test_plurals(self):
        names = {f"Plane Number {i:02d}": "aircraft" for i in range(3)}
        names.update({f"Thing Number {i:02d}": "other" for i in range(2)})
        self.assertEqual(affects.affects_line(names), "Affects: 3 aircraft, 2 others")


class UpgradeReachTests(unittest.TestCase):
    """Which units an upgrade button reaches: TriggeredBy in a module that is not looks-only or a menu swap, else the
    unit panel's UpgradeCameoN; over every general that shows the button."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake(REACH_INI, REACH_STRINGS)

    def test_reach(self):
        r = affects.upgrade_reach(self.chaos)
        self.assertEqual(r["up_armor"], {"Tank": "vehicle", "Tank Skin": "vehicle", "Stub Tank": "vehicle",
                                         "Bike": "vehicle"})      # GenB's Bike joins; Jet (looks only), Shell, CCA do not
        self.assertEqual(r["up_panel"], {"Soldier": "soldier"})   # no trigger but CCA's science: the panel icon counts
        self.assertEqual(r["up_menu"], {})                        # a menu swap only
        self.assertNotIn("up_drone", r)                           # per-unit upgrade


class TooltipTests(unittest.TestCase):
    """The line goes under the upgrade's Research line, or alone when there is no research time."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake(REACH_INI, REACH_STRINGS)

    def test_tooltips(self):
        e = lambda b: cn.Entry(b, b, "Upgrade", "Pic", {}, "")
        marked = {"tip:armor": "Armor.", "tip:panel": "Panel.", "tip:menu": "Menu."}
        tips = cn.tooltip_texts(self.chaos, [e("Up_Armor"), e("Up_Panel"), e("Up_Menu")], marked)
        self.assertEqual(tips["Up_Armor"][1], "Armor.\\nResearch 20s\\nAffects: Bike, Stub Tank, Tank, Tank Skin")
        self.assertEqual(tips["Up_Panel"][1], "Panel.\\nAffects: Soldier")     # no research time: the line alone
        self.assertNotIn("Up_Menu", tips)                                       # nothing to add


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class UpgradeReachChaosTests(unittest.TestCase):
    """The real Chaos v49 (survey 2026-12-17: 111 PLAYER upgrade buttons, 1 with nothing found)."""

    @classmethod
    def setUpClass(cls):
        cls.reach = affects.upgrade_reach(cn.Chaos(CHAOS_DIR, GAME_DIR))

    def test_chaos(self):
        r, line = self.reach, lambda b: affects.affects_line(self.reach[b.lower()])
        self.assertEqual(len(r), 111)
        self.assertEqual(sum(1 for v in r.values() if not v), 2)     # + Neutron Bomb (its Command Center only carries it)
        self.assertEqual(line("Command_UpgradeAmericaSupplyLines"), "Affects: Oil Derrick, Supply Center")   # panel
        self.assertEqual(line("Command_UpgradeAmericaCompositeArmor"), "Affects: 7 vehicles")
        self.assertEqual(line("Command_UpgradeChinaChainGuns"),
                         "Affects: 6 vehicles, 1 aircraft, 1 soldier, 3 buildings")
        self.assertEqual(line("Command_UpgradeChinaNationalism"), "Affects: 26 vehicles, 9 soldiers")
        self.assertEqual(r["command_upgradeamericadronepointdefence"], {})
        # 2026-12-17 final review: buildings that only hand out the upgrade's science (GrantScienceUpgrade) are left out
        self.assertEqual(r["command_upgradechinaneutronbomb"], {})
        self.assertEqual(line("Command_UpgradeAmericaMOAB"), "Affects: 2 vehicles, 1 building")
        self.assertEqual(line("Command_UpgradeGLAAnthraxBeta"), "Affects: Bomb Truck, Leech, Toxin Tractor")
        self.assertNotIn("command_constructamericavehiclebattledrone", r)            # OBJECT_UPGRADE


if __name__ == "__main__":
    unittest.main()
