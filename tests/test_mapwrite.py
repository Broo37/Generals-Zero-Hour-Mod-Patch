import struct
import unittest

from tests.paths import CHAOS_GIB, HAVE_CHAOS
from tools import bigfile, mapfile

MAPS = ["maps\\GC_ChemGeneral\\GC_ChemGeneral.map", "maps\\GC_NukeGeneral\\GC_NukeGeneral.map",
        "maps\\GC_DemolitionGeneral\\GC_DemolitionGeneral.map", "maps\\GC_TankGeneral\\GC_TankGeneral.map",
        "maps\\GC_Stealth\\GC_Stealth.map", "maps\\GC_LaserGeneral\\GC_LaserGeneral.map",
        "maps\\GC_SuperWeaponsGeneral\\GC_SuperWeaponsGeneral.map", "maps\\GC_ChinaBoss\\GC_ChinaBoss.map",
        "maps\\GC_AirGeneral\\GC_AirGeneral.map"]

ACTIONS = [
    ("PLAYER_RELATES_PLAYER", ["ThePlayer", "PlyrCivilian", 1]),
    ("PLAYER_DISABLE_UNIT_CONSTRUCTION", ["PlyrCivilian"]),
    ("PLAYER_ENABLE_UNIT_CONSTRUCTION", ["PlyrCivilian"]),
    ("SET_MILLISECOND_TIMER", ["PRIV Test Timer", 1200.0]),
    ("ENABLE_SCRIPT", ["PRIV Test"]),
    ("DISABLE_SCRIPT", ["PRIV Test"]),
]


def values(a):
    out = []
    for p in a.params:
        out.append(p.str_value if p.str_value else (p.real_value if p.ptype == 1 else p.int_value))
    return out


def summary(s):
    return (s.side, s.name, s.active, [[c.name for c in cl] for cl in s.conditions],
            [(a.name, values(a)) for a in s.actions])


def polygon_records(buf):
    """Every PolygonTriggers entry, all fields: (name, layer, id, water, river, river start, [(x, y, z), ...])."""
    m = mapfile.MapFile(buf)
    (ds, de), = [(d, e) for n, _v, d, e in m.chunks(m.body, len(buf)) if n == "PolygonTriggers"]
    r, out = mapfile.Reader(buf, ds), []
    for _ in range(r.i32()):
        head = (r.astr(), r.astr(), r.i32(), r.u8(), r.u8(), r.i32())
        out.append(head + ([(r.i32(), r.i32(), r.i32()) for _ in range(r.i32())],))
    assert r.p == de, "PolygonTriggers size does not match its polygons"
    return out


OCTAGON = [(100, 0), (200, 0), (300, 100), (300, 200), (200, 300), (100, 300), (0, 200), (0, 100)]


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class MapWriteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import mapwrite
        cls.mw = mapwrite
        cls.orig = {p: mapfile.decompress_map(bigfile.read_file(CHAOS_GIB, p)) for p in MAPS}

    def insert(self, buf):
        names = [n for n, _ in ACTIONS] + ["CONDITION_TRUE", "TIMER_EXPIRED"]
        buf, m = self.mw.ensure_names(buf, names)
        a = self.mw.encode_script(m, "PRIV Test", [("TIMER_EXPIRED", ["PRIV Test Timer"])], ACTIONS,
                                  oneshot=True, delay=0)
        b = self.mw.encode_script(m, "PRIV Test 2", [("CONDITION_TRUE", [])], ACTIONS[:1], oneshot=False, delay=1)
        return self.mw.insert_scripts(buf, [a, b])

    def test_spec_matches_maps(self):
        for path, buf in self.orig.items():
            for s in mapfile.iter_scripts(buf):
                for a in s.actions + [c for cl in s.conditions for c in cl]:
                    if a.name in self.mw.SPEC:
                        with self.subTest(map=path, name=a.name):
                            self.assertEqual((a.type_value, [p.ptype for p in a.params]), self.mw.SPEC[a.name])

    def test_insert_round_trip(self):
        for path, buf in self.orig.items():
            with self.subTest(map=path):
                out = self.insert(buf)
                before, after = mapfile.iter_scripts(buf), mapfile.iter_scripts(out)
                self.assertEqual([summary(s) for s in after[2:]], [summary(s) for s in before])
                first, second = after[0], after[1]
                self.assertEqual(first.side, before[0].side)
                self.assertEqual((first.name, first.active, first.oneshot, first.delay, first.subroutine),
                                 ("PRIV Test", 1, 1, 0, 0))
                self.assertEqual([[(c.name, values(c)) for c in cl] for cl in first.conditions],
                                 [[("TIMER_EXPIRED", ["PRIV Test Timer"])]])
                self.assertEqual([(a.name, values(a)) for a in first.actions], [(n, v) for n, v in ACTIONS])
                self.assertEqual((second.name, second.oneshot, second.delay), ("PRIV Test 2", 0, 1))
                for s in (first, second):  # active on every difficulty
                    self.assertEqual(out[s.active_offset + 2:s.active_offset + 5], b"\x01\x01\x01")
                m = mapfile.MapFile(out)
                last_end = None
                for _n, _v, _ds, de in m.chunks(m.body, len(out)):
                    last_end = de
                self.assertEqual(last_end, len(out))

    def test_group_inserted_last_runs_last(self):
        # Loose scripts run before groups, so only a group appended to the last side's list runs after everything
        for path, buf in self.orig.items():
            with self.subTest(map=path):
                buf2, m = self.mw.ensure_names(buf, ["CONDITION_TRUE", "PLAYER_RELATES_PLAYER", "ScriptGroup"])
                late = self.mw.encode_script(m, "PRIV Late", [("CONDITION_TRUE", [])], ACTIONS[:1],
                                             oneshot=False, delay=0)
                out = self.mw.insert_scripts(buf2, [self.mw.encode_group(m, "PRIV Late Group", [late])], last=True)
                before, after = mapfile.iter_scripts(buf), mapfile.iter_scripts(out)
                self.assertEqual([summary(s) for s in after if s.name != "PRIV Late"], [summary(s) for s in before])
                order = mapfile.execution_order(after)
                self.assertEqual((order[-1].name, order[-1].group, order[-1].group_active), ("PRIV Late", "PRIV Late Group", 1))
                m2 = mapfile.MapFile(out)
                self.assertEqual(list(m2.chunks(m2.body, len(out)))[-1][3], len(out))

    def test_inactive_script(self):
        # a script that starts switched off, for another script to ENABLE_SCRIPT later
        buf = self.orig[MAPS[0]]
        buf, m = self.mw.ensure_names(buf, ["CONDITION_TRUE"] + [n for n, _ in ACTIONS])
        off = self.mw.encode_script(m, "PRIV Off", [("CONDITION_TRUE", [])], ACTIONS[:1], oneshot=True, delay=0,
                                    active=False)
        s = mapfile.iter_scripts(self.mw.insert_scripts(buf, [off]))[0]
        self.assertEqual((s.name, s.active, s.oneshot, s.subroutine), ("PRIV Off", 0, 1, 0))

    def test_or_clauses_and_difficulty(self):
        buf, m = self.mw.ensure_names(self.orig[MAPS[0]], ["CONDITION_TRUE", "TIMER_EXPIRED"] + [n for n, _ in ACTIONS])
        s = self.mw.encode_script(m, "PRIV Or", [[("CONDITION_TRUE", [])], [("TIMER_EXPIRED", ["t"])]], ACTIONS[:1],
                                  oneshot=True, delay=0, difficulties=(1, 0, 0))
        out = self.mw.insert_scripts(buf, [s])
        got = mapfile.iter_scripts(out)[0]
        self.assertEqual([[c.name for c in cl] for cl in got.conditions], [["CONDITION_TRUE"], ["TIMER_EXPIRED"]])
        self.assertEqual(out[got.active_offset + 2:got.active_offset + 5], b"\x01\x00\x00")

    def test_rewrite_script(self):
        # one condition added to every clause and one action swapped; everything else in the map stays the same
        for path in MAPS:
            with self.subTest(map=path):
                buf, m = self.mw.ensure_names(self.orig[path], ["COUNTER", "DISABLE_SCRIPT"])
                before = mapfile.iter_scripts(buf)
                idx = max(i for i, s in enumerate(before) if s.actions and len(s.conditions) >= 1)
                target = before[idx]
                cond = self.mw.encode_call(m, "Condition", "COUNTER", ["PRIV Retired", 2, 1])
                act = self.mw.encode_call(m, "ScriptAction", "DISABLE_SCRIPT", ["PRIV Nothing"])
                out = self.mw.rewrite_script(buf, target, add_condition=cond, replace={0: [act]})
                after = mapfile.iter_scripts(out)
                self.assertEqual([summary(s) for k, s in enumerate(after) if k != idx],
                                 [summary(s) for k, s in enumerate(before) if k != idx])
                new = after[idx]
                self.assertEqual((new.name, new.active, new.oneshot), (target.name, target.active, target.oneshot))
                for old_cl, new_cl in zip(target.conditions, new.conditions):
                    self.assertEqual([c.name for c in new_cl], [c.name for c in old_cl] + ["COUNTER"])
                self.assertEqual([(a.name, values(a)) for a in new.actions],
                                 [("DISABLE_SCRIPT", ["PRIV Nothing"])] + [(a.name, values(a)) for a in target.actions[1:]])
                m2 = mapfile.MapFile(out)
                self.assertEqual(list(m2.chunks(m2.body, len(out)))[-1][3], len(out))

    def test_rewrite_can_drop_an_action(self):
        buf = self.orig[MAPS[0]]
        target = next(s for s in mapfile.iter_scripts(buf) if len(s.actions) >= 2)
        out = self.mw.rewrite_script(buf, target, replace={1: []})
        new = next(s for s in mapfile.iter_scripts(out) if s.name == target.name and s.side == target.side)
        self.assertEqual([a.name for a in new.actions], [a.name for k, a in enumerate(target.actions) if k != 1])

    def test_rejects_wrong_value_kind(self):
        buf, m = self.mw.ensure_names(self.orig[MAPS[0]], ["SET_MILLISECOND_TIMER"])
        with self.assertRaises(ValueError):  # an int for a REAL param would encode as 0.0 seconds
            self.mw.encode_script(m, "x", [], [("SET_MILLISECOND_TIMER", ["t", 1200])], oneshot=True, delay=0)

    def test_new_calls_match_other_chaos_maps(self):
        # strike warnings (2026-11-27): these calls are not all in the challenge maps; check them where Chaos uses them
        where = {"maps\\GLA04\\GLA04.map": ["DISPLAY_COUNTDOWN_TIMER", "HIDE_COUNTDOWN_TIMER"],
                 "maps\\CHI03\\CHI03.map": ["NAMED_DELETE"],
                 "maps\\MD_GLAMINI\\MD_GLAMINI.map": ["OBJECT_CREATE_RADAR_EVENT"]}
        names = {e[0].lower(): e[0] for e in bigfile.read_entries(CHAOS_GIB)}
        for path, want in where.items():
            real = names.get(path.lower())
            if real is None:
                self.skipTest(f"{path} not in Chaos's archive")
            seen = set()
            for s in mapfile.iter_scripts(mapfile.decompress_map(bigfile.read_file(CHAOS_GIB, real))):
                for a in s.actions + s.else_actions:
                    if a.name in want:
                        seen.add(a.name)
                        self.assertEqual((a.type_value, [p.ptype for p in a.params]), self.mw.SPEC[a.name], a.name)
            self.assertEqual(seen, set(want), path)

    def test_enable_countdown_display_number(self):
        # not used by any Chaos map: the engine enum lists ENABLE_COUNTDOWN_TIMER_DISPLAY right before
        # DISABLE_COUNTDOWN_TIMER_DISPLAY, which the challenge maps use
        found = {a.type_value for buf in self.orig.values() for s in mapfile.iter_scripts(buf) for a in s.actions
                 if a.name == "DISABLE_COUNTDOWN_TIMER_DISPLAY"}
        self.assertEqual(found, {163})
        self.assertEqual(self.mw.SPEC["ENABLE_COUNTDOWN_TIMER_DISPLAY"], (162, []))

    def test_coord_and_angle_round_trip(self):
        buf, m = self.mw.ensure_names(self.orig[MAPS[0]], ["CONDITION_TRUE", "UNIT_SPAWN_NAMED_LOCATION_ORIENTATION"])
        spawn = ("UNIT_SPAWN_NAMED_LOCATION_ORIENTATION",
                 ["PRIV Mark", "PRIVStrikeMarker250", "team", (100.0, 200.0, 0.0), 0.5])
        s = self.mw.encode_script(m, "PRIV Spawn", [("CONDITION_TRUE", [])], [spawn], oneshot=True, delay=0)
        got = mapfile.iter_scripts(self.mw.insert_scripts(buf, [s]))[0]
        a = got.actions[0]
        self.assertEqual((a.name, [p.ptype for p in a.params]), (spawn[0], [14, 15, 3, 16, 17]))
        self.assertEqual([p.str_value for p in a.params[:3]], ["PRIV Mark", "PRIVStrikeMarker250", "team"])
        self.assertEqual(a.params[3].coord, (100.0, 200.0, 0.0))
        self.assertEqual(a.params[4].real_value, 0.5)

    def test_new_calls_encode(self):
        calls = [("CREATE_NAMED_ON_TEAM_AT_WAYPOINT", ["PRIV Mark", "PRIVStrikeMarker250", "team", "Waypoint 6"]),
                 ("NAMED_FIRE_SPECIAL_POWER_AT_NAMED", ["karl", "SuperweaponKarlGerat", "PRIV Mark"]),
                 ("TEAM_USE_COMMANDBUTTON_ABILITY_ON_NAMED", ["teamAIOpponent", "Command_ArtilleryBarrage", "PRIV Mark"]),
                 ("SHOW_MILITARY_CAPTION", ["PRIV:Test", 8000]),
                 ("DISPLAY_COUNTDOWN_TIMER", ["PRIV Launch", "PRIV:Clock"]),
                 ("HIDE_COUNTDOWN_TIMER", ["PRIV Launch"]),
                 ("ENABLE_COUNTDOWN_TIMER_DISPLAY", []),
                 ("PLAY_SOUND_EFFECT", ["AirRaidSiren"]),
                 ("OBJECT_CREATE_RADAR_EVENT", ["PRIV Mark", 3]),
                 ("NAMED_DELETE", ["PRIV Mark"])]
        buf, m = self.mw.ensure_names(self.orig[MAPS[0]], ["CONDITION_TRUE"] + [n for n, _ in calls])
        s = self.mw.encode_script(m, "PRIV Calls", [("CONDITION_TRUE", [])], calls, oneshot=True, delay=0)
        got = mapfile.iter_scripts(self.mw.insert_scripts(buf, [s]))[0]
        self.assertEqual([(a.name, values(a)) for a in got.actions], calls)
        for a in got.actions:
            self.assertEqual((a.type_value, [p.ptype for p in a.params]), self.mw.SPEC[a.name])

    def test_new_calls_round_trip(self):
        # Defense Checklist (2026-12-02): counter lines in the corner and live unit counts in a trigger area
        condition = ("PLAYER_HAS_COMPARISON_UNIT_TYPE_IN_TRIGGER_AREA",
                     ["ThePlayer", 2, 1, "Chem_GLAStingerSite", "PlayerArea"])
        actions = [("DISPLAY_COUNTER", ["PRIV 1 DP 01", "PRIV:x"]),
                   ("HIDE_COUNTER", ["PRIV 1 DP 01"]),
                   ("DECREMENT_COUNTER", [1, "PRIV DP Free"])]
        buf, m = self.mw.ensure_names(self.orig[MAPS[0]], [condition[0]] + [n for n, _ in actions])
        s = self.mw.encode_script(m, "PRIV DP Calls", [condition], actions, oneshot=False, delay=1)
        got = mapfile.iter_scripts(self.mw.insert_scripts(buf, [s]))[0]
        (clause,) = got.conditions
        calls = clause + got.actions
        self.assertEqual([(a.name, values(a)) for a in calls], [condition] + actions)
        for a in calls:
            self.assertEqual((a.type_value, [p.ptype for p in a.params]), self.mw.SPEC[a.name], a.name)

    def test_inactive_group(self):
        buf, m = self.mw.ensure_names(self.orig[MAPS[0]], ["CONDITION_TRUE", "ScriptGroup"] + [n for n, _ in ACTIONS])
        s = self.mw.encode_script(m, "PRIV DP Asleep", [("CONDITION_TRUE", [])], ACTIONS[:1], oneshot=True, delay=0)
        out = self.mw.insert_scripts(buf, [self.mw.encode_group(m, "G", [s], active=False)])
        got = next(x for x in mapfile.iter_scripts(out) if x.name == "PRIV DP Asleep")
        self.assertEqual((got.group, got.group_active, got.group_subroutine, got.active), ("G", 0, 0, 1))

    def test_add_polygons_round_trip(self):
        buf = self.orig[MAPS[0]]
        south = [(0, 0), (50, 0), (50, 50)]
        out = self.mw.add_polygons(buf, [("PRIV DP North gate", OCTAGON), ("PRIV DP South gate", south)])
        self.assertEqual(mapfile.polygons(out),
                         {**mapfile.polygons(buf), "PRIV DP North gate": OCTAGON, "PRIV DP South gate": south})
        before, after = polygon_records(buf), polygon_records(out)
        self.assertEqual(after[:len(before)], before)
        top = max(rec[2] for rec in before)
        self.assertEqual(after[len(before):],
                         [("PRIV DP North gate", "", top + 1, 0, 0, 0, [(x, y, 0) for x, y in OCTAGON]),
                          ("PRIV DP South gate", "", top + 2, 0, 0, 0, [(x, y, 0) for x, y in south])])
        ids = [rec[2] for rec in after]
        self.assertEqual(len(ids), len(set(ids)))
        # nothing else in the map moved: the other chunks are byte for byte the same
        m, m2 = mapfile.MapFile(buf), mapfile.MapFile(out)
        old = [(n, v, buf[d:e]) for n, v, d, e in m.chunks(m.body, len(buf)) if n != "PolygonTriggers"]
        new = [(n, v, out[d:e]) for n, v, d, e in m2.chunks(m2.body, len(out)) if n != "PolygonTriggers"]
        self.assertEqual(new, old)
        self.assertEqual(list(m2.chunks(m2.body, len(out)))[-1][3], len(out))

    def test_add_polygons_rejects_existing(self):
        buf = self.orig[MAPS[0]]
        with self.assertRaises(ValueError):
            self.mw.add_polygons(buf, [("PlayerArea", OCTAGON)])
        with self.assertRaises(ValueError):  # the second one would repeat the first
            self.mw.add_polygons(buf, [("PRIV DP Gate", OCTAGON), ("PRIV DP Gate", OCTAGON)])

    def test_missing_name_added(self):
        buf = self.orig["maps\\GC_ChemGeneral\\GC_ChemGeneral.map"]
        self.assertNotIn("PLAYER_DISABLE_UNIT_CONSTRUCTION", mapfile.MapFile(buf).names.values())
        out, m = self.mw.ensure_names(buf, ["PLAYER_DISABLE_UNIT_CONSTRUCTION", "ENABLE_SCRIPT"])
        names = list(m.names.values())
        self.assertEqual(names.count("PLAYER_DISABLE_UNIT_CONSTRUCTION"), 1)
        self.assertEqual(len(m.names), len(mapfile.MapFile(buf).names) + 1)
        self.assertEqual(len(mapfile.iter_scripts(out)), len(mapfile.iter_scripts(buf)))


if __name__ == "__main__":
    unittest.main()
