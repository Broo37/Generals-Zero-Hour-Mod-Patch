"""Unit Lookup page (docs/superpowers/specs/2026-12-03-unit-lookup-page-design.md)."""
import functools
import os
import unittest

from tests.paths import CHAOS_GIB, GAME_DIR, HAVE_CHAOS
from tools import cameo_names as cn
from tools import unit_lookup as ul

CHAOS_DIR = os.path.dirname(CHAOS_GIB)


@functools.lru_cache(maxsize=None)
def _real_chaos():
    """Chaos v49 read once for every real-Chaos test class here (it takes a while)."""
    return cn.Chaos(CHAOS_DIR, GAME_DIR)


def _fake(ini, strings):
    chaos = cn.Chaos.__new__(cn.Chaos)          # real Chaos methods on a tiny INI instead of the archives
    chaos.ini, chaos.strings = cn.parse_ini([ini]), strings
    return chaos


def _template(name, side, display, start="", units=()):
    return (f"PlayerTemplate {name}\n  Side = {side}\n  PlayableSide = {'Yes' if start else 'No'}\n"
            f"  DisplayName = {display}\n" + (f"  StartingBuilding = {start}\n" if start else "")
            + "".join(f"  StartingUnit{i} = {u}\n" for i, u in enumerate(units)) + "End\n")


def _button(name, obj, label=None, command="UNIT_BUILD"):
    return (f"CommandButton {name}\n  Command = {command}\n  Object = {obj}\n"
            f"  TextLabel = {label or 'CONTROLBAR:' + obj}\n  ButtonImage = Pic\nEnd\n")


def _set(name, *buttons):
    return f"CommandSet {name}\n" + "".join(f"  {i + 1} = {b}\n" for i, b in enumerate(buttons)) + "End\n"


def _object(name, body="", kind="VEHICLE"):
    return f"Object {name}\n  KindOf = {kind}\n{body}End\n"


WALK_INI = (
    _template("FactionChinaTankGeneral", "ChinaTankGeneral", "GUI:TankGen", "TankCC", ["TankDozer"])
    + _template("FactionGLA", "GLA", "GUI:GLAGen", "GLACC", ["GLAWorker"])
    + _template("FactionCivilian", "Civilian", "GUI:Civ")
    + "MappedImage Pic\n  Texture = Pic.tga\nEnd\n"
    + "Science SCIENCE_X\n  DisplayName = SCIENCE:X\nEnd\n"
    + _button("Build_TankFactory", "TankFactory", command="DOZER_CONSTRUCT")
    + _button("Build_TankA", "TankA") + _button("Build_SharedTruck", "SharedTruck")
    + _button("Build_StubObj", "StubObj") + _button("Build_Hidden", "HiddenThing")
    + _button("Build_GLABarracks", "GLABarracks", command="DOZER_CONSTRUCT") + _button("Build_Drone", "Drone")
    + _set("TankDozerSet", "Build_TankFactory")
    + _set("TankFactorySet", "Build_TankA", "Build_SharedTruck", "Build_StubObj", "Build_Hidden")
    + _set("GLAWorkerSet", "Build_GLABarracks") + _set("GLABarracksSet", "Build_SharedTruck")
    + _set("TankAUpgradedSet", "Build_Drone")
    + _object("TankCC", kind="STRUCTURE") + _object("GLACC", kind="STRUCTURE")
    + _object("TankDozer", "  CommandSet = TankDozerSet\n")
    + _object("TankFactory", "  DisplayName = OBJECT:TankFactory\n  CommandSet = TankFactorySet\n", "STRUCTURE")
    + _object("OtherFactory", "  DisplayName = OBJECT:OtherFactory\n", "STRUCTURE")
    + _object("TankA", "  Prerequisites\n    Object = TankFactory OtherFactory\n    Science = SCIENCE_X\n  End\n"
                       "  Behavior = CommandSetUpgrade ModuleTag_Up\n    CommandSet = TankAUpgradedSet\n  End\n")
    + _object("SharedTruck") + _object("StubObj", "  BuildVariations = TankA\n") + _object("HiddenThing")
    + _object("Drone") + _object("GLAWorker", "  CommandSet = GLAWorkerSet\n")
    + _object("GLABarracks", "  CommandSet = GLABarracksSet\n", "STRUCTURE"))
WALK_STRINGS = {"gui:tankgen": "China Matryoshka-Tank General", "gui:glagen": "GLA GLA General", "gui:civ": "Civilian",
                "science:x": "Science X", "object:tankfactory": "Tank Factory", "object:otherfactory": "Other Factory",
                **{f"controlbar:{o.lower()}": o for o in ("TankFactory", "TankA", "SharedTruck", "StubObj",
                                                           "GLABarracks", "Drone")}}


class GeneralsTests(unittest.TestCase):
    """The playable generals and what each can build (the walk from its command center and dozer)."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake(WALK_INI, WALK_STRINGS)

    def test_generals(self):
        self.assertEqual([(g.side, g.label, g.short) for g in ul.generals(self.chaos)],
                         [("ChinaTankGeneral", "China Matryoshka-Tank (Tank)", "Tank"), ("GLA", "GLA GLA (GLA)", "GLA")])

    def test_short_name(self):
        for side, want in (("America", "USA"), ("China", "China"), ("GLA", "GLA"), ("ChinaTankGeneral", "Tank"),
                           ("AmericaSuperWeaponGeneral", "Super Weapon"), ("AmericaAirForceGeneral", "Air Force"),
                           ("ChinaSpecialWeaponsGeneral", "Special Weapons"), ("GLAToxinGeneral", "Toxin")):
            self.assertEqual(ul.short_name(side), want, side)

    def test_walk(self):
        tank, gla = ul.generals(self.chaos)
        self.assertEqual(sorted(ul.buildable(self.chaos, tank)),
                         ["Drone", "SharedTruck", "StubObj", "TankA", "TankFactory"])   # no hidden button, no dozer
        self.assertEqual(sorted(ul.buildable(self.chaos, gla)), ["GLABarracks", "SharedTruck"])
        self.assertEqual(ul.buildable(self.chaos, gla)["SharedTruck"],
                         [ul.Build("SharedTruck", "Build_SharedTruck", "GLABarracks")])
        self.assertEqual([b.builder for b in ul.buildable(self.chaos, tank)["Drone"]], ["TankA"])   # upgrade's set

    def test_needs(self):
        self.assertEqual(ul.needs_text(self.chaos, "TankA"), "Tank Factory or Other Factory + Science X")
        self.assertIsNone(ul.needs_text(self.chaos, "SharedTruck"))

    def test_missing_start_raises(self):
        chaos = _fake(_template("FactionBroken", "GLA", "GUI:GLAGen", "Placeholder").replace(
            "  StartingBuilding = Placeholder\n", ""), {})
        with self.assertRaisesRegex(ValueError, "FactionBroken"):
            ul.buildable(chaos, ul.General("FactionBroken", "GLA", "x", "GLA"))

    def test_missing_object_raises(self):
        chaos = _fake(WALK_INI + _button("Build_Nope", "NoSuchThing") + _set("TankDozerSet", "Build_Nope"),
                      {**WALK_STRINGS, "controlbar:nosuchthing": "Nope"})
        with self.assertRaisesRegex(ValueError, "Build_Nope"):
            ul.buildable(chaos, ul.generals(chaos)[0])


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class ChaosGeneralsTests(unittest.TestCase):
    """The walk on the real Chaos v49."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _real_chaos()
        cls.generals = ul.generals(cls.chaos)

    def test_fifteen_generals(self):
        self.assertEqual(len(self.generals), 15)

    def test_disgruntled_civilian_only_salvage(self):
        by = {g.side: ul.buildable(self.chaos, g) for g in self.generals}
        builders = {side: [b.builder for b in made["Salv_GLAInfantryAngryMan"]]
                    for side, made in by.items() if "Salv_GLAInfantryAngryMan" in made}
        self.assertEqual(builders, {"GLASalvageGeneral": ["Salv_GLABarracks"]})
        self.assertIn("Palace", ul.needs_text(self.chaos, "Salv_GLAInfantryAngryMan"))


if __name__ == "__main__":
    unittest.main()
