"""Copies of udr's GLA Chaos Stealth missions played as Juhziz, the Demolition General (build_play_as_demolition.py)."""
import copy
import dataclasses
import os
import unittest

import build_lend_lease_fix as lend_lease
import build_play_as_demolition as demo
from build_play_as_demolition import COPIES, DEMO, DEMOLITION, SCIENCES
from tests.paths import HAVE_CHAOS_INI
from tools import mapcopy, mapfile, play_as

COMMENT = ("; Play as Demolition (build_play_as_demolition.py): the plain GLA Command Center loses the power that "
           "shares a type with Juhziz's side-bar Terrorist Ambush")
GLA = tuple(f"GLA{n:02d} Chaos Stealth Ver2" for n in range(1, 13))


def gla_path(name):
    return os.path.join(play_as.MAPS_DIR, name, name + ".map")


def load_gla(name):
    with open(gla_path(name), "rb") as f:
        return mapfile.decompress_map(f.read())


def gla_ini(name):
    return mapcopy.read_map_ini(os.path.join(play_as.MAPS_DIR, name))


def kept_of(src):
    return DEMOLITION.kept_sides.get(src, frozenset())


HAVE_GLA = HAVE_CHAOS_INI and os.path.exists(gla_path(GLA[0]))
SKIP_GLA = "Chaos or udr's GLA Chaos Stealth Ver2 maps not installed"
_CHAOS = []


def chaos():
    if not _CHAOS:
        _CHAOS.append(lend_lease.load_chaos())
    return _CHAOS[0]


def fake_chaos():
    """A copy of the installed Chaos whose INI tables can be changed."""
    ch = copy.copy(chaos())
    ch.ini = {k: dict(v) for k, v in chaos().ini.items()}
    return ch


class TableTest(unittest.TestCase):
    def test_table(self):
        g = DEMOLITION
        self.assertEqual((g.label, g.faction, g.prefix, g.own_cc, g.side_bar, g.script_prefix),
                         ("Demolition", "FactionGLADemolitionGeneral", "Demo_", "Demo_GLACommandCenter",
                          "Demo_SpecialPowerShortcutGLA", "PlayAsDemolition_"))
        self.assertIs(g.source, play_as.KASSAD_SOURCE)
        self.assertIsNone(g.power_plant)
        self.assertEqual(g.copies[0], ("GLA01 Chaos Stealth Ver2", "GLA01 Chaos Stealth Ver2 - Demolition"))
        self.assertEqual(len(g.copies), 12)
        self.assertEqual(COPIES, g.copies)
        self.assertEqual(g.fix_comment, COMMENT)

    def test_juhziz_names(self):
        self.assertEqual(demo.STAND_INS, {"Slth_GLAInfantryHijacker": "GLAInfantryHijacker",
                                          "Slth_GLAInfantryRocketSniper": "Demo_GLAInfantryTunnelDefender",
                                          "Slth_GLAInfantryFundamentalist": "Demo_GLAInfantryFanatic"})
        self.assertEqual(DEMOLITION.leftovers, {"Slth_GLAVehicleUnderminer", "Slth_Command_ConstructGLATankUnderminer",
                                                "Slth_GLAMachineGunSite", "Slth_GLAVehicleAdvancedBiplane"})
        self.assertEqual(SCIENCES, {f"SCIENCE_RebelAmbush{n}": f"SCIENCE_TerroristAmbush{n}" for n in (1, 2, 3)})
        self.assertEqual(DEMOLITION.kept_sides,
                         {"GLA09 Chaos Stealth Ver2": {"TheEnemy", "TheEnemySub1", "TheEnemySub2", "example"}})
        self.assertEqual(DEMOLITION.no_fix, {"GLA06 Chaos Stealth Ver2"})

    def test_karl_gerat_table(self):
        self.assertEqual(DEMOLITION.twins, {
            "Demo_GLAScudStorm": "Demo_GLAKarlGeratSuperweapon",
            "Demo_Command_ConstructGLAScudStorm": "Demo_Command_ConstructGLAKarlGeratSuperweapon"})
        self.assertEqual(DEMOLITION.twin_builder, "Demo_GLAInfantryWorker")
        lines = {n: 1 for n in GLA[:6]} | {GLA[7]: 2, GLA[8]: 2, GLA[9]: 1}
        self.assertEqual(DEMOLITION.twin_lines, lines)
        self.assertEqual(sum(lines.values()), 11)

    def test_side_bar_table(self):
        g = DEMOLITION
        self.assertEqual(g.cc_tags, {"ModuleTag_11": "SuperweaponRebelAmbush"})
        self.assertEqual(g.expected_clashes,
                         [("Demo_SuperweaponRebelAmbush", "GLACommandCenter", "SuperweaponRebelAmbush")])
        us_cc = [("SuperweaponGLADemoParaBombing", "AmericaCommandCenter", "SuperweaponCarrierAirstrike")]
        self.assertEqual(g.accepted_clashes, {
            GLA[5]: [("Demo_SuperweaponRebelAmbush", "GLACommandCenter", "SuperweaponRebelAmbush")],
            GLA[7]: us_cc, GLA[9]: us_cc, GLA[11]: us_cc,
            GLA[8]: [("Demo_SuperweaponRebelAmbush", "Slth_GLACommandCenter", "SuperweaponRebelAmbush")]})

    def test_map_ini_block(self):
        self.assertEqual(play_as.fix_map_ini(DEMOLITION, None),
                         COMMENT + "\r\nObject GLACommandCenter\r\n  RemoveModule ModuleTag_11\r\nEnd\r\n")


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos not installed")
class NamesTest(unittest.TestCase):
    def name(self, raw):
        return play_as.new_name(chaos(), DEMOLITION, raw)

    def test_twin(self):
        self.assertEqual(self.name("Slth_GLABarracks"), "Demo_GLABarracks")

    def test_stand_ins(self):
        for kassad, stand_in in demo.STAND_INS.items():
            with self.subTest(kassad):
                self.assertEqual(self.name(kassad), stand_in)

    def test_whitespace_is_kept(self):
        self.assertEqual(self.name(" Slth_GLAInfantryHijacker\r"), " GLAInfantryHijacker\r")

    def test_leftovers(self):
        for name in DEMOLITION.leftovers:
            with self.subTest(name):
                self.assertIsNone(self.name(name))

    def test_unknown_name_stops_the_build(self):
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "Slth_NoSuchThing"):
            self.name("Slth_NoSuchThing")

    def test_a_kwai_name_is_not_kassads(self):
        with self.assertRaises(ValueError):
            self.name("Tank_ChinaTankDragon")

    def test_installed_chaos_passes(self):
        play_as.check_names(chaos(), DEMOLITION)
        play_as.check_chaos(chaos(), DEMOLITION)

    def test_ambush_2_comes_in_as_a_prerequisite(self):
        kassad = "FactionGLAStealthGeneral"
        self.assertNotIn("SCIENCE_RebelAmbush2", play_as.promotion_sciences(chaos(), kassad))
        self.assertIn("SCIENCE_RebelAmbush2", play_as.renamable_sciences(chaos(), kassad))
        self.assertLessEqual({f"SCIENCE_TerroristAmbush{n}" for n in (1, 2, 3)},
                             play_as.promotion_sciences(chaos(), DEMO))

    def test_a_rename_from_neither_stops_the_build(self):
        gen = dataclasses.replace(DEMOLITION, sciences={**SCIENCES,
                                                        "SCIENCE_ArtilleryTraining": "SCIENCE_TerroristAmbush1"})
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "SCIENCE_ArtilleryTraining"):
            play_as.check_names(chaos(), gen)

    def test_a_lost_karl_gerat_button_stops_the_build(self):
        ch = fake_chaos()
        key = "demo_glaworkercommandset"
        block = dict(ch.ini["CommandSet"][key])
        block["lines"] = [line for line in block["lines"]
                          if "Demo_Command_ConstructGLAKarlGeratSuperweapon" not in line]
        self.assertLess(len(block["lines"]), len(ch.ini["CommandSet"][key]["lines"]))
        ch.ini["CommandSet"][key] = block
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "Demo_Command_ConstructGLAKarlGeratSuperweapon"):
            play_as.check_twins(ch, DEMOLITION)

    def test_a_button_that_builds_something_else_stops_the_build(self):
        gen = dataclasses.replace(DEMOLITION, twins={**DEMOLITION.twins,
                                                     "Demo_GLAScudStorm": "Demo_GLABuildingAirpad"})
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "Demo_Command_ConstructGLAKarlGeratSuperweapon"):
            play_as.check_twins(chaos(), gen)

    def test_a_misspelt_twin_stops_the_build(self):
        gen = dataclasses.replace(DEMOLITION, twins={**DEMOLITION.twins,
                                                     "Demo_GLAScudStorm": "demo_glakarlgeratsuperweapon"})
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "demo_glakarlgeratsuperweapon"):
            play_as.check_twins(chaos(), gen)


if __name__ == "__main__":
    unittest.main()
