import struct
import unittest

from tests.paths import CHAOS_GIB, HAVE_CHAOS, MAP_NAME
from tools import bigfile


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class MapFileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import mapfile
        cls.mapfile = mapfile
        cls.buf = mapfile.decompress_map(bigfile.read_file(CHAOS_GIB, MAP_NAME))
        cls.scripts = mapfile.find_scripts(cls.buf)

    def assertParamAt(self, p, value):
        self.assertEqual(p.int_value, value)
        self.assertEqual(struct.unpack_from("<i", self.buf, p.int_offset)[0], value)

    def test_waypoints(self):
        wps = self.mapfile.waypoints(self.buf)
        (x, y), = wps["Player_1_Start"]
        self.assertAlmostEqual(x, 311.58, places=1)
        self.assertAlmostEqual(y, 338.63, places=1)
        self.assertEqual(len(wps["Waypoint 74"]), 2)  # Chaos reuses some names: every spot is kept

    def test_heightmap_chem(self):
        hm = self.mapfile.heightmap(self.buf)
        self.assertEqual((hm.width, hm.height, hm.border), (380, 440, 70))
        self.assertEqual(len(hm.data), 380 * 440)
        (x, y), = self.mapfile.waypoints(self.buf)["Player_1_Start"]
        h = hm.height_at(x, y)
        self.assertIsInstance(h, float)
        self.assertTrue(0.0 <= h <= 255 * 0.625)
        self.assertTrue(hm.playable(x, y))
        self.assertFalse(hm.playable(-50.0, -50.0))
        self.assertFalse(hm.playable((380 - 140) * 10 + 5.0, 100.0))
        with self.assertRaises(ValueError):
            hm.height_at(-5000.0, 0.0)

    def test_water_areas_are_polygons(self):
        from tests.test_mapwrite import MAPS
        for path in MAPS:
            with self.subTest(map=path):
                areas = self.mapfile.water_areas(self.mapfile.decompress_map(bigfile.read_file(CHAOS_GIB, path)))
                self.assertIsInstance(areas, list)
                for pts in areas:
                    self.assertGreaterEqual(len(pts), 3)

    def test_polygons(self):
        area = self.mapfile.polygons(self.buf)["PlayerOuterPerimeter"]
        xs, ys = [p[0] for p in area], [p[1] for p in area]
        self.assertEqual((min(xs), max(xs), min(ys), max(ys)), (23, 987, 3, 1013))

    def test_build_lists(self):
        entries = self.mapfile.build_lists(self.buf)
        karl = [e for e in entries if e.name == "karl"]
        self.assertEqual([(e.side, e.template) for e in karl], [("SkirmishGLA", "Chem_GLAKarlGeratSuperweapon")])
        self.assertTrue(all(isinstance(e.x, float) and isinstance(e.y, float) for e in entries))

    def test_placed_objects(self):
        scourges = [o for o in self.mapfile.placed(self.buf) if o.template == "Chem_GLAVehicleScudLauncher"]
        self.assertEqual([o.team for o in scourges], ["teamSkirmishGLA"] * 3)

    def test_difficulty_flags(self):
        from tools import mapwrite
        for s in self.mapfile.iter_scripts(self.buf):
            self.assertEqual(len(s.difficulties), 3, s.name)
            self.assertLessEqual(set(s.difficulties), {0, 1}, s.name)
        flags = [(1, 0, 0), (0, 1, 0), (0, 0, 1)]
        buf, m = mapwrite.ensure_names(self.buf, ["CONDITION_TRUE", "DISABLE_SCRIPT"])
        chunks = [mapwrite.encode_script(m, f"PRIV DP Level {k}", [("CONDITION_TRUE", [])],
                                         [("DISABLE_SCRIPT", ["PRIV DP Nothing"])], oneshot=True, delay=0,
                                         difficulties=f) for k, f in enumerate(flags)]
        got = self.mapfile.iter_scripts(mapwrite.insert_scripts(buf, chunks))[:3]
        self.assertEqual([s.difficulties for s in got], flags)

    def test_dosh(self):
        s = self.scripts["DOSH"]
        self.assertEqual(s.active, 1)
        self.assertEqual(self.buf[s.active_offset], 1)
        self.assertEqual(s.actions[0].name, "PLAYER_GIVE_MONEY")
        self.assertParamAt(s.actions[0].params[1], 50000)

    def test_starting_money(self):
        a = self.scripts["GLA - Give Starting Money"].actions[0]
        self.assertEqual(a.name, "PLAYER_GIVE_MONEY")
        self.assertParamAt(a.params[1], 500000)

    def test_player_money(self):
        for name, value in (("EASY", 16000), ("MEDIUM", 13000), ("HARD", 10000)):
            a = self.scripts[f"Give Money - {name}"].actions[0]
            self.assertEqual(a.name, "PLAYER_SET_MONEY")
            self.assertParamAt(a.params[1], value)

    def test_raw_map_passes_through(self):
        self.assertEqual(self.mapfile.decompress_map(self.buf), self.buf)

    def test_script_count(self):
        self.assertEqual(len(self.scripts), 381)

    def test_sides(self):
        self.assertEqual(self.scripts["DOSH"].side, "SkirmishGLA")
        self.assertEqual(self.scripts["Give Money - EASY"].side, "ThePlayer")
        boss = self.mapfile.decompress_map(bigfile.read_file(CHAOS_GIB, "maps\\GC_ChinaBoss\\GC_ChinaBoss.map"))
        sides = sorted(s.side for s in self.mapfile.iter_scripts(boss) if s.name == "Unlimited Cash")
        self.assertEqual(sides, ["PlyrBossGeneral", "PlyrLedgeArtillery"])

    def test_conditions_and_params(self):
        s = self.scripts["GC - EscalationTimer"]
        self.assertEqual([[c.name for c in clause] for clause in s.conditions], [["FLAG"]])
        self.assertEqual((s.delay, s.oneshot), (12, 0))
        self.assertEqual(s.actions[0].name, "INCREMENT_COUNTER")
        self.assertIn("_ESCALATION", [p.str_value for p in s.actions[0].params])
        t = self.scripts["SCI - Initial Delay H"].actions[0]
        self.assertEqual((t.name, t.params[0].str_value, t.params[1].real_value),
                         ("SET_MILLISECOND_TIMER", "_SCIENCE_DELAY_HARD", 1200.0))
        self.assertEqual(self.buf[s.chunk_start + 10:s.chunk_start + 12], struct.pack("<H", len(s.name)))
        self.assertEqual(struct.unpack_from("<i", self.buf, s.chunk_start + 6)[0], s.chunk_end - s.chunk_start - 10)

    def test_groups_and_execution_order(self):
        kassad = self.mapfile.decompress_map(bigfile.read_file(CHAOS_GIB, "maps\\GC_Stealth\\GC_Stealth.map"))
        scripts = self.mapfile.iter_scripts(kassad)
        timers = [s for s in scripts if s.name == "Set Sneak_Attack - Timer"]
        self.assertEqual(sorted((s.group, s.group_active) for s in timers),
                         [("Sneak Attack_GLABase 1", 0), ("Sneak Attack_GLABase 2", 0)])
        order = self.mapfile.execution_order(scripts)
        self.assertNotIn(timers[0], order)  # scripts in switched-off groups never run
        # per side: loose scripts first, then the scripts of active, non-subroutine groups
        for side in {s.side for s in order}:
            mine = [s for s in order if s.side == side]
            grouped = [bool(s.group) for s in mine]
            self.assertEqual(grouped, sorted(grouped), side)
        sides = [s.side for s in order]
        self.assertEqual(sides, sorted(sides, key=[s.side for s in scripts].index))

    def test_team_owners(self):
        townes = self.mapfile.decompress_map(bigfile.read_file(CHAOS_GIB, "maps\\GC_LaserGeneral\\GC_LaserGeneral.map"))
        owners = self.mapfile.team_owners(townes)
        self.assertEqual(owners["Commanche_Team_1"], "PlyrAmericaLaserGeneral")
        self.assertEqual(owners["teamTurretsA1"], "TurretsA1")

    def test_teams(self):
        townes = self.mapfile.decompress_map(bigfile.read_file(CHAOS_GIB, "maps\\GC_LaserGeneral\\GC_LaserGeneral.map"))
        teams = self.mapfile.teams(townes)
        self.assertEqual(teams["teamTurretsA1"]["teamName"], "teamTurretsA1")
        self.assertEqual({k: d.get("teamOwner", "") or "(neutral)" for k, d in teams.items()},
                         self.mapfile.team_owners(townes))

    def test_action_type_offsets(self):
        a = self.scripts["Give Money - EASY"].actions[0]
        self.assertEqual(struct.unpack_from("<ii", self.buf, a.type_offset), (a.type_value, a.key_value))
        g = self.scripts["DOSH"].actions[0]
        self.assertNotEqual((g.type_value, g.key_value), (a.type_value, a.key_value))


if __name__ == "__main__":
    unittest.main()
