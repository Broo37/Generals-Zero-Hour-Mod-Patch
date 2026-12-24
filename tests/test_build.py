import io
import os
import re
import tempfile
import unittest

from tests.paths import CHAOS_GIB, HAVE_CHAOS, INI_NAME, MAP_NAME
from tools import bigfile, defense_data, mapfile
from tools.defense_scripts import counters_used
from tools.patch_money import MAPS, PatchMismatch

TOWNES_INI = "maps\\GC_LaserGeneral\\map.ini"
TAO_INI = "maps\\GC_NukeGeneral\\map.ini"
MARKER_INI = "Data\\INI\\Object\\PRIVStrikeMarkers.ini"
RING_TGA = "Art\\Textures\\PRIV_StrikeRing.tga"
SPOT_TGA = "Art\\Textures\\PRIV_StrikeSpot.tga"
GATE_TGA = "Art\\Textures\\PRIV_GateRing.tga"
CHEM_MAP = "maps\\GC_ChemGeneral\\GC_ChemGeneral.map"


def map_str(path):
    return path.rsplit("\\", 1)[0] + "\\map.str"


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class BuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import build_private
        cls.bp = build_private
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = os.path.join(cls.tmp.name, "!!!ChaosPrivateTweaks.gib")
        build_private.build(CHAOS_GIB, cls.out)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_entries(self):
        names = sorted(e[0] for e in bigfile.read_entries(self.out))
        tao = [TAO_INI] if self.bp.TAO_RANGE else []  # Tao's siege-range change can be switched off
        strs = [map_str(p) for p in MAPS]
        gate = [GATE_TGA] if self.bp.DEFENSE_PLAN else []
        self.assertEqual(names, sorted(list(MAPS) + [INI_NAME, TOWNES_INI] + tao + strs
                                       + [MARKER_INI, RING_TGA, SPOT_TGA] + gate))

    def test_maps_are_patched(self):
        for path in MAPS:
            buf = bigfile.read_file(self.out, path)
            players = [a.params[1].int_value for s in mapfile.iter_scripts(buf) if s.active
                       for a in s.actions if a.name == "PLAYER_SET_MONEY" and a.params[1].int_value in (50000,)]
            self.assertTrue(players, path)
        thrax = mapfile.find_scripts(bigfile.read_file(self.out, MAP_NAME))
        self.assertEqual(thrax["DOSH"].active, 0)

    def test_maps_have_strike_rules(self):
        for path in MAPS:
            names = {s.name for s in mapfile.iter_scripts(bigfile.read_file(self.out, path))}
            self.assertIn("PRIV Clocks On", names, path)
            self.assertNotIn("PRIV Shields List", names, path)

    def test_strings_cover_every_label(self):
        for path in MAPS:
            with self.subTest(map=path):
                text = bigfile.read_file(self.out, map_str(path)).decode("ascii")
                have = dict(re.findall(r'^(\S+)\n"(.*)"\nEND$', text, re.M))
                used = set()
                for s in mapfile.iter_scripts(bigfile.read_file(self.out, path)):
                    for a in s.actions:
                        if a.name == "SHOW_MILITARY_CAPTION":
                            used.add(a.params[0].str_value)
                        elif a.name in ("DISPLAY_COUNTDOWN_TIMER", "DISPLAY_COUNTER"):
                            used.add(a.params[1].str_value)
                used = {u for u in used if u.startswith("PRIV:")}
                self.assertTrue(used)
                self.assertEqual(used - set(have), set())
                self.assertTrue(all(v.strip() for v in have.values()))

    def test_marker_types_exist(self):
        ini = bigfile.read_file(self.out, MARKER_INI).decode("ascii")
        defined = set(re.findall(r"^Object (\S+)$", ini, re.M))
        for path in MAPS:
            spawned = {a.params[1].str_value for s in mapfile.iter_scripts(bigfile.read_file(self.out, path))
                       for a in s.actions if a.name in ("UNIT_SPAWN_NAMED_LOCATION_ORIENTATION",
                                                        "CREATE_NAMED_ON_TEAM_AT_WAYPOINT")
                       and a.params[0].str_value.startswith(("PRIV Mark ", "PRIV Spot ", "PRIV DP Ring "))}
            with self.subTest(map=path):
                self.assertTrue(spawned)
                self.assertEqual(spawned - defined, set())

    def test_gate_types_exist(self):
        ini = bigfile.read_file(self.out, MARKER_INI).decode("ascii")
        defined = set(re.findall(r"^Object (\S+)$", ini, re.M))
        rings = {a.params[1].str_value for s in mapfile.iter_scripts(bigfile.read_file(self.out, CHEM_MAP))
                 for a in s.actions if a.name == "UNIT_SPAWN_NAMED_LOCATION_ORIENTATION"
                 and a.params[0].str_value.startswith("PRIV DP Ring ")}
        self.assertTrue(rings)
        self.assertEqual(rings - defined, set())

    def test_ring_texture_shipped(self):
        from PIL import Image
        for name in (RING_TGA, SPOT_TGA, GATE_TGA):
            img = Image.open(io.BytesIO(bigfile.read_file(self.out, name)))
            self.assertEqual((img.size, img.mode), ((512, 512), "RGBA"), name)
        ini = bigfile.read_file(self.out, MARKER_INI).decode("ascii")
        self.assertIn("Object PRIVStrikeSpot\n", ini)

    def test_no_map_str_in_chaos(self):
        # Chaos ships no map.str for the challenge maps, so ours never hides one of its own
        names = {e[0].lower() for e in bigfile.read_entries(CHAOS_GIB)}
        for path in MAPS:
            self.assertNotIn(map_str(path).lower(), names)

    def test_maps_have_truce(self):
        for path in MAPS:
            names = [s.name for s in mapfile.iter_scripts(bigfile.read_file(self.out, path))]
            if path in defense_data.PLANS:
                # the defense plan's loose scripts go in front (they must fire before the map's captions); only those
                # leading ones are skipped, the truce block right behind them must stay contiguous
                lead = 0
                while lead < len(names) and names[lead].startswith("PRIV DP"):
                    lead += 1
                self.assertGreater(lead, 0)
                names = names[lead:]
            self.assertEqual(names[:3], ["PRIV Truce Start", "PRIV Truce Keep", "PRIV Truce End"], path)

    def test_inis(self):
        ini = bigfile.read_file(self.out, INI_NAME)
        self.assertTrue(ini.startswith(bigfile.read_file(CHAOS_GIB, INI_NAME)))
        self.assertIn(b"PrivAntiMissileLaser", ini)
        townes = bigfile.read_file(self.out, TOWNES_INI)
        self.assertTrue(townes.startswith(bigfile.read_file(CHAOS_GIB, TOWNES_INI)))
        self.assertIn(b"Weapon PrivLazr_ArtillaryRailgun_Building", townes)
        self.assertIn(b"Object Lazr_AmericaVehicleTomahawk", townes)
        self.assertIn(b"Object Chem_GLAVehicleScudLauncher", ini)
        if self.bp.TAO_RANGE:
            tao = bigfile.read_file(self.out, TAO_INI)
            self.assertTrue(tao.startswith(bigfile.read_file(CHAOS_GIB, TAO_INI)))
            self.assertIn(b"Weapon PrivSiegeCannonGunAuto", tao)
            self.assertIn(b"Object Nuke_ChinaVehicleNukeLauncher", tao)

    def test_default_output_name(self):
        self.assertEqual(os.path.basename(self.bp.DEFAULT_OUT), "!!!ChaosPrivateTweaks.gib")

    def test_counter_budget(self):
        for path in MAPS:
            with self.subTest(map=path):
                self.assertLess(len(counters_used(bigfile.read_file(self.out, path))), 256)

    def test_defense_on_chem(self):
        for path in MAPS:
            names = [s.name for s in mapfile.iter_scripts(bigfile.read_file(self.out, path))]
            with self.subTest(map=path):
                if path in defense_data.PLANS:           # Dr. Thrax's and General Tao's maps
                    self.assertIn("PRIV DP Start", names)
                    self.assertEqual(len([n for n in names if n.startswith("PRIV DP Find ")]), 36)  # 12 x 3
                else:
                    self.assertEqual([n for n in names if n.startswith("PRIV DP")], [])

    def test_switch_off(self):
        out = os.path.join(self.tmp.name, "off.gib")
        self.bp.DEFENSE_PLAN = False
        try:
            self.bp.build(CHAOS_GIB, out)
        finally:
            self.bp.DEFENSE_PLAN = True
        self.assertNotIn(GATE_TGA, {e[0] for e in bigfile.read_entries(out)})
        names = [s.name for s in mapfile.iter_scripts(bigfile.read_file(out, CHEM_MAP))]
        self.assertEqual([n for n in names if n.startswith("PRIV DP")], [])
        self.assertNotIn("PRIV:DP_", bigfile.read_file(out, map_str(CHEM_MAP)).decode("ascii"))
        self.assertNotIn("PRIVGateRing", bigfile.read_file(out, MARKER_INI).decode("ascii"))

    def test_mismatch_writes_nothing(self):
        out = os.path.join(self.tmp.name, "second.gib")
        with self.assertRaises(PatchMismatch):
            self.bp.build(self.out, out)  # already-patched maps as input
        self.assertFalse(os.path.exists(out))


if __name__ == "__main__":
    unittest.main()
