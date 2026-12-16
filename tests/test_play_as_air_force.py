"""Copies of udr's USA Chaos Laser missions played as General Granger, the Air Force General
(build_play_as_air_force.py)."""
import os
import unittest

import build_lend_lease_fix as lend_lease
from build_play_as_air_force import (ACCEPTED_CLASHES, AIR_FORCE, AIR_FORCE_FACTION, COPIES, IDLE_SIDES, LEFTOVERS,
                                     SCIENCES, STAND_INS, TOWNES_MAPS)
from tests.paths import HAVE_CHAOS_INI
from tools import mapcopy, mapfile, play_as

USA = tuple(f"USA{n:02d} Chaos Laser - Unlocked" for n in range(1, 13) if n != 10)
U12 = USA[10]
TOWNES = "FactionAmericaLaserGeneral"
# Granger's HALO Drop has the GLA Rebel Ambush's type: a captured GLA Command Center
HALO = ("SuperweaponHALOdrop", "GLACommandCenter", "SuperweaponRebelAmbush")


def usa_path(name):
    return os.path.join(play_as.MAPS_DIR, name, name + ".map")


def load_usa(name):
    with open(usa_path(name), "rb") as f:
        return mapfile.decompress_map(f.read())


def usa_ini(name):
    return mapcopy.read_map_ini(os.path.join(play_as.MAPS_DIR, name))


def idle_of(src):
    return AIR_FORCE.idle_sides.get(src, frozenset())


HAVE_USA = HAVE_CHAOS_INI and all(os.path.exists(usa_path(s)) for s in USA)
SKIP_USA = "Chaos or udr's USA Chaos Laser maps not installed"
_CHAOS = []


def chaos():
    if not _CHAOS:
        _CHAOS.append(lend_lease.load_chaos())
    return _CHAOS[0]


class TableTest(unittest.TestCase):
    def test_table(self):
        g = AIR_FORCE
        self.assertEqual((g.label, g.map_word, g.faction, g.prefix, g.own_cc, g.side_bar, g.script_prefix),
                         ("Air Force", "Air Force", "FactionAmericaAirForceGeneral", "AirF_",
                          "AirF_AmericaCommandCenter", "AirF_SpecialPowerShortcutUSA", "PlayAsAirForce_"))
        self.assertEqual(AIR_FORCE_FACTION, g.faction)
        self.assertIs(g.source, play_as.TOWNES_SOURCE)
        self.assertEqual(TOWNES_MAPS, USA)
        self.assertIsNone(g.power_plant)
        self.assertEqual(g.copies[0], ("USA01 Chaos Laser - Unlocked", "USA01 Chaos Air Force"))
        self.assertEqual(g.copies[-1], ("USA12 Chaos Laser - Unlocked", "USA12 Chaos Air Force"))
        self.assertEqual(len(g.copies), 11)
        self.assertFalse([c for c in g.copies if "USA10" in c[0] or "USA10" in c[1]])
        self.assertEqual(COPIES, g.copies)
        self.assertEqual((g.twins, g.twin_lines, g.kept_sides), ({}, {}, {}))
        self.assertEqual((g.cc_tags, g.expected_clashes, g.own_clashes, g.map_cc_tags), ({}, [], [], {}))
        self.assertEqual(g.no_fix, frozenset(USA))

    def test_granger_names(self):
        self.assertEqual(STAND_INS, {"Lazr_AmericaTankCrusader": "AirForce_AmericaTankCrusader",
                                     "Lazr_AmericaTankPaladin": "AmericaTankPaladin",
                                     "Lazr_SCIENCE_Paradrop1": "SCIENCE_HALOdrop1",
                                     "Lazr_SCIENCE_Paradrop2": "SCIENCE_HALOdrop2",
                                     "Lazr_SCIENCE_Paradrop3": "SCIENCE_HALOdrop3"})
        self.assertIs(AIR_FORCE.stand_ins, STAND_INS)
        self.assertEqual(LEFTOVERS, {"Lazr_AmericaParticleBombLauncher", "Lazr_AmericaTankBigLaserTank",
                                     "Lazr_AmericaVehicleIxDrone", "Lazr_AmericaVehicleBattleDrone",
                                     "Lazr_AmericaPDLTower", "Lazr_AmericaPDLTowerReal", "Lazr_CelebrusTurret"})
        self.assertIs(AIR_FORCE.leftovers, LEFTOVERS)
        self.assertEqual(SCIENCES, {"SCIENCE_SpectreGunshipSolo": "SCIENCE_SpectreGunship1",
                                    "SCIENCE_SpectreGunshipSolo2": "SCIENCE_SpectreGunship2",
                                    "SCIENCE_SpectreGunshipSolo3": "SCIENCE_SpectreGunship3",
                                    "SCIENCE_EmergencyRepair1": "Early_SCIENCE_EmergencyRepair1",
                                    "SCIENCE_EmergencyRepair2": "Early_SCIENCE_EmergencyRepair2",
                                    "SCIENCE_EmergencyRepair3": "Early_SCIENCE_EmergencyRepair3"})
        self.assertIs(AIR_FORCE.sciences, SCIENCES)
        self.assertEqual(IDLE_SIDES, {U12: frozenset({"PlyrAmericaAirForceGeneral"})})
        self.assertIs(AIR_FORCE.idle_sides, IDLE_SIDES)

    def test_accepted_clashes(self):
        toxin_cc = ("SuperweaponHALOdrop", "Chem_GLACommandCenter", "Chem_SuperweaponRebelAmbush")
        self.assertEqual(ACCEPTED_CLASHES, {**{USA[i]: [HALO] for i in (0, 1, 3, 5, 7, 8, 9)},
                                            U12: [toxin_cc, HALO]})
        self.assertIs(AIR_FORCE.accepted_clashes, ACCEPTED_CLASHES)


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos not installed")
class NamesTest(unittest.TestCase):
    def name(self, raw):
        return play_as.new_name(chaos(), AIR_FORCE, raw)

    def test_twin(self):
        self.assertEqual(self.name("Lazr_AmericaCommandCenter"), "AirF_AmericaCommandCenter")
        self.assertEqual(self.name("Lazr_AmericaWarFactory"), "AirF_AmericaWarFactory")

    def test_stand_ins(self):
        for townes, stand_in in STAND_INS.items():
            with self.subTest(townes):
                self.assertEqual(self.name(townes), stand_in)

    def test_leftovers(self):
        for name in LEFTOVERS:
            with self.subTest(name):
                self.assertIsNone(self.name(name))

    def test_unknown_name_stops_the_build(self):
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "Lazr_NoSuchThing"):
            self.name("Lazr_NoSuchThing")

    def test_installed_chaos_passes(self):
        play_as.check_names(chaos(), AIR_FORCE)
        play_as.check_chaos(chaos(), AIR_FORCE)

    def test_no_side_bar_clash(self):
        self.assertEqual(lend_lease.side_bar_clashes(chaos(), ["AmericaCommandCenter", "AirF_AmericaCommandCenter"],
                                                     side_bar="AirF_SpecialPowerShortcutUSA"), [])

    def test_idle_sides_must_be_source_maps(self):
        import dataclasses
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "USA10"):
            play_as.check_chaos(chaos(), dataclasses.replace(
                AIR_FORCE, idle_sides={"USA10 Chaos Laser - Unlocked": frozenset({"PlyrAmericaAirForceGeneral"})}))


@unittest.skipUnless(HAVE_USA, SKIP_USA)
class IdleSideTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.buf = load_usa(U12)

    def test_player_side_skips_the_idle_side(self):
        self.assertEqual(play_as.player_side(AIR_FORCE, self.buf, idle=IDLE_SIDES[U12]), "player0001")
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "already swapped"):
            play_as.player_side(AIR_FORCE, self.buf)

    def test_idle_side_must_have_his_faction(self):   # Review Focus 1
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "player0001"):
            play_as.player_side(AIR_FORCE, self.buf, idle={"PlyrAmericaAirForceGeneral", "player0001"})

    def test_a_busy_idle_side_stops_the_build(self):   # Review Focus 1
        swapped = play_as.play_as(chaos(), AIR_FORCE, self.buf, idle=IDLE_SIDES[U12])[0]
        play_as.check_idle(AIR_FORCE, swapped, IDLE_SIDES[U12])
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "player0001"):
            play_as.check_idle(AIR_FORCE, swapped, {"player0001"})
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "not on the map"):
            play_as.check_idle(AIR_FORCE, self.buf, {"NoSuchSide"})


if __name__ == "__main__":
    unittest.main()
