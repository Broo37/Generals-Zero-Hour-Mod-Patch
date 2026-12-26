"""The soft copies of USA11 (build_usa11_soft.py): udr's Chaos Laser map and our three play-as copies of it. Every check
runs on each real map that is installed."""
import os
import shutil
import struct
import tempfile
import unittest

import build_udr_diff
import build_usa11_soft as soft
from tools import mapcopy, mapfile, mapswap

LASER = "USA11 Chaos Laser - Unlocked"


def src_path(name):
    return os.path.join(mapcopy.source_folder(soft.MAPS_DIRS[0], name), name + ".map")


def load(name):
    with open(src_path(name), "rb") as f:
        return mapfile.decompress_map(f.read())


def scripts(buf):
    return {s.name: s for s in mapfile.iter_scripts(buf)}


def timer(s, name):
    return [a.params[1].real_value for a in s.actions if a.name == "SET_MILLISECOND_TIMER"
            and a.params[0].str_value == name]


def dump(s):
    return (s.active, s.oneshot, s.subroutine, s.difficulties, s.delay,
            [[(c.name, [(p.int_value, p.real_value, p.str_value, p.coord) for p in c.params]) for c in o]
             for o in s.conditions],
            [(a.name, [(p.int_value, p.real_value, p.str_value, p.coord) for p in a.params])
             for a in s.actions + s.else_actions])


class CopyList(unittest.TestCase):
    def test_every_usa_general_with_a_usa11_map_gets_a_soft_copy(self):
        self.assertEqual(soft.COPIES, (
            ("USA11 Chaos Laser - Unlocked", "USA11 Chaos Laser - Soft"),
            ("USA11 Chaos Air Force", "USA11 Chaos Air Force - Soft"),
            ("USA11 Chaos Super Weapon", "USA11 Chaos Super Weapon - Soft"),
            ("USA11 Chaos Armor", "USA11 Chaos Armor - Soft")))

    def test_the_diff_tool_knows_them_as_ours(self):
        for _src, out in soft.COPIES:
            self.assertTrue(build_udr_diff.is_ours(out), out)


class SoftCopy:
    """The checks for one map; the classes below name it."""
    src = out = None

    @classmethod
    def setUpClass(cls):
        if not os.path.isfile(src_path(cls.src)):
            raise unittest.SkipTest(f"{cls.src} is not installed")
        cls.before = load(cls.src)
        cls.after, cls.changes = soft.soften(cls.before)
        cls.old, cls.new = scripts(cls.before), scripts(cls.after)

    def test_same_size_and_still_readable(self):
        self.assertEqual(len(self.after), len(self.before))
        mapswap.check_chunks(self.after)

    def test_ambush_and_udr_trip_wires_run_on_no_difficulty(self):
        # ScriptEngine::executeScript returns early when the script is not flagged for the current difficulty
        self.assertEqual(len(soft.SWITCHED_OFF), 11)
        for name in soft.SWITCHED_OFF:
            self.assertEqual(self.old[name].difficulties, (1, 1, 1), name)
            self.assertEqual(self.new[name].difficulties, (0, 0, 0), name)
        for name in ("karl on  !", "ALL OUT !", "Use Rebel Ambush01"):
            self.assertIn(name, soft.SWITCHED_OFF)

    def test_karl_countdown_is_stopped_at_the_start_and_nothing_else_starts_it(self):
        starts = [s.name for s in self.new.values() if s.difficulties != (0, 0, 0) for a in s.actions
                  if a.name == "NAMED_START_SPECIAL_POWER_COUNTDOWN" and a.params[0].str_value == "karl"]
        self.assertEqual(starts, [])
        stops = [s.name for s in self.new.values() for a in s.actions
                 if a.name == "NAMED_STOP_SPECIAL_POWER_COUNTDOWN" and a.params[0].str_value == "karl"]
        self.assertEqual(stops, ["!gla upgrade"])

    def test_hunt_and_city_clocks_are_ten_minutes_whatever_the_order(self):
        for name in ("Set_Hunt_Timer_Easy", "Set_Hunt_Timer_Normal", "Set_Hunt_Timer_Hard"):
            self.assertEqual(timer(self.new[name], "ALLOW_HuntTeams_TIMER"), [600.0], name)
            self.assertEqual(timer(self.new[name], "01_City_Setup_Starting_Variables_TIMER"), [600.0], name)
        self.assertEqual(timer(self.old["Set_Hunt_Timer_Hard"], "ALLOW_HuntTeams_TIMER"), [300.0])

    def test_vehicle_clocks_all_hold_the_medium_values(self):
        s = self.new["GLA_Phase01_StartAttacking"]
        for t in ("GLA_HARD_StartAttacking_VehiclesTeam01_TIMER", "GLA_MED_StartAttacking_VehiclesTeam01_TIMER",
                  "GLA_EASY_StartAttacking_VehiclesTeam01_TIMER"):
            self.assertEqual(timer(s, t), [360.0], t)
        for name in ("GLA_EASY_Vehicles_Timer", "GLA_MED_Vehicles_Timer", "GLA_HARD_Vehicles_Timer"):
            self.assertEqual(timer(self.new[name], "GLA_StartPhase02_Vehicles_Timer"), [300.0], name)

    def test_scud_storm_starts_on_the_twenty_minute_clock_only(self):
        s = self.new["GLA_EnableScud_Timers"]
        self.assertEqual(timer(s, "GLA_StartBuildingScud_MED"), [1200.0])
        self.assertEqual(timer(s, "GLA_StartBuildingScud_HARD"), [1200.0])
        names = {p.objectName for p in soft.objects(self.after)}
        for name in ("GLA_StartBuildingScud_MED", "GLA_StartBuildingScud_HARD"):
            seen = [c.params[0].str_value for o in self.new[name].conditions for c in o if c.name == "NAMED_DISCOVERED"]
            self.assertEqual(seen, [soft.NO_OBJECT], name)
            clock = [c.name for o in self.new[name].conditions for c in o]
            self.assertEqual(clock, ["TIMER_EXPIRED", "NAMED_DISCOVERED"], name)
        self.assertNotIn(soft.NO_OBJECT, names)                 # ScriptConditions: an object not found is "not seen"
        self.assertIn("GLA_ScudStorm", names)

    def test_home_derricks_are_not_booby_trapped_the_other_18_still_are(self):
        teams = set(mapfile.teams(self.after))
        hit = [a.params[1].str_value for a in self.new["Set_BoobyTraps_Hard"].actions]
        self.assertEqual(len(hit), 20)
        self.assertEqual(sorted(set(hit) - teams), sorted(soft.NO_TEAM.values()))
        for home in soft.HOME_DERRICKS:
            self.assertIn(home, teams)
            for s in self.new.values():
                self.assertNotIn(home, [a.params[1].str_value for a in s.actions if a.name == "TEAM_SET_BOOBYTRAPPED"])

    def test_three_demo_traps_by_the_home_derricks_are_gone(self):
        old = [(int(o.x), int(o.y)) for o in soft.objects(self.before) if o.template == "GLADemoTrap"]
        new = [(int(o.x), int(o.y)) for o in soft.objects(self.after) if o.template == "GLADemoTrap"]
        self.assertEqual(len(old), 58)
        self.assertEqual(sorted(set(old) - set(new)), sorted(soft.DEMO_TRAPS))
        self.assertEqual(len(new), 55)
        gone = [o for o in soft.objects(self.after) if o.template == soft.NO_TEMPLATE]
        self.assertEqual(len(gone), 3)

    def test_centre_and_lower_bridges_are_no_bridges_the_north_one_stays(self):
        flags = {(int(o.x), int(o.y)): o.flags for o in soft.objects(self.after)
                 if o.template == "EuropeanBridgeWide"}
        self.assertEqual(flags, {(1905, 1888): 0x10, (2112, 1547): 0x20,
                                 (1243, 1116): 0, (1520, 969): 0, (1104, 484): 0, (1386, 451): 0})

    def test_bridge_ends_follow_each_other_in_the_map(self):
        # W3DBridgeBuffer::loadBridges pairs a BRIDGE_POINT1 object with the next object in the list
        objs = soft.objects(self.before)
        for i, o in enumerate(objs):
            if o.flags & 0x10:
                self.assertEqual(objs[i + 1].flags & 0x20, 0x20)
                self.assertEqual(objs[i + 1].template, o.template)

    def test_airship_slot_is_empty_in_its_two_attack_teams(self):
        old, new = soft.team_units(self.before), soft.team_units(self.after)
        changed = {t for t in old if old[t] != new[t]}
        self.assertEqual(changed, set(soft.AIRSHIP_TEAMS))
        for t in soft.AIRSHIP_TEAMS:
            gone = [u for u in new[t] if u.template == "GLAVehicleAirship"]
            self.assertEqual([(u.low, u.high) for u in gone], [(0, 0)], t)      # Team.cpp: a slot needs max > 0
            kept = [(u.template, u.low, u.high) for u in new[t] if u.template != "GLAVehicleAirship"]
            self.assertEqual(kept, [(u.template, u.low, u.high) for u in old[t] if u.template != "GLAVehicleAirship"])

    def test_nothing_else_in_the_scripts_changed(self):
        touched = set(soft.SWITCHED_OFF) | {s for s, _t, _o, _n in soft.CLOCKS} | set(soft.SCUD_SEEN) | {
            "Set_BoobyTraps_Easy", "Set_BoobyTraps_Normal", "Set_BoobyTraps_Hard"}
        self.assertEqual(len(self.old), len(self.new))
        differ = {n for n in self.old if dump(self.old[n]) != dump(self.new[n])}
        self.assertEqual(differ, touched)

    def test_every_other_placed_object_is_as_before(self):
        old, new = soft.objects(self.before), soft.objects(self.after)
        self.assertEqual(len(old), len(new))
        differ = [(a.template, int(a.x), int(a.y)) for a, b in zip(old, new)
                  if (a.template, a.x, a.y, a.flags, a.objectName) != (b.template, b.x, b.y, b.flags, b.objectName)]
        want = [("GLADemoTrap", x, y) for x, y in soft.DEMO_TRAPS] + [("EuropeanBridgeWide", x, y)
                                                                     for x, y in soft.BRIDGE_ENDS]
        self.assertEqual(sorted(differ), sorted(want))

    def test_changed_bytes_are_few(self):
        n = sum(1 for a, b in zip(self.before, self.after) if a != b)
        self.assertLess(n, 400)
        self.assertGreater(n, 60)

    def test_a_copy_is_refused(self):
        with self.assertRaises(ValueError):
            soft.soften(self.after)

    def test_map_ini_caps_four_units_and_keeps_udr_lines(self):
        ini = mapcopy.read_map_ini(os.path.dirname(src_path(self.src)))
        new = soft.cap_map_ini(ini)
        self.assertTrue(new.startswith(ini))
        for unit in ("GLAFlyingScudLauncher", "GLAVehicleScudLauncher", "GLAVehicleDragonfly", "GLAVehicleBalloon"):
            self.assertEqual(new.count(f"Object {unit}\r\n  MaxSimultaneousOfType = 3\r\nEnd\r\n"), 1, unit)
        self.assertNotIn("GLAFlyingTank", new[len(ini):])
        self.assertNotIn("GLAVehicleAirship", new[len(ini):])
        with self.assertRaises(ValueError):
            soft.cap_map_ini(new)

    def test_build_writes_the_folder_and_leaves_the_source_alone(self):
        folder = os.path.dirname(src_path(self.src))
        with open(src_path(self.src), "rb") as f:
            raw = f.read()
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, self.src)
            shutil.copytree(folder, src)
            dst = soft.build(tmp, self.src, self.out)
            self.assertEqual(os.path.basename(dst), self.out)
            self.assertEqual(sorted(os.listdir(dst)), [self.out + ".map", self.out + ".tga", "map.ini"])
            with open(os.path.join(dst, self.out + ".map"), "rb") as f:
                self.assertEqual(f.read(), self.after)
            with open(os.path.join(src, self.src + ".map"), "rb") as f:
                self.assertEqual(f.read(), raw)
            self.assertEqual(struct.unpack_from("<4s", self.after)[0], b"CkMp")


class PlayAsCopy(SoftCopy):
    """The same changes as on udr's Laser map: the two soft copies differ only where their sources do."""

    def test_same_change_list_as_the_laser_copy(self):
        self.assertEqual(self.changes, soft.soften(load(LASER))[1])

    def test_differs_from_the_laser_copy_only_where_the_sources_differ(self):
        laser = load(LASER)
        laser_soft = soft.soften(laser)[0]
        a, b = scripts(laser), scripts(laser_soft)
        sources = {n for n in a if dump(a[n]) != dump(self.old[n])}
        copies = {n for n in b if dump(b[n]) != dump(self.new[n])}
        self.assertEqual(copies, sources)
        self.assertEqual(len(sources), 15)

        def placed(x, y):
            return [(p.template, q.template) for p, q in zip(soft.objects(x), soft.objects(y)) if p[:5] != q[:5]]
        self.assertEqual(placed(laser_soft, self.after), placed(laser, self.before))

    def test_the_player_is_still_this_general(self):
        self.assertGreater(self.before.count(self.faction), 0)
        self.assertEqual(self.after.count(self.faction), self.before.count(self.faction))


class Laser(SoftCopy, unittest.TestCase):
    src, out = LASER, "USA11 Chaos Laser - Soft"


class AirForce(PlayAsCopy, unittest.TestCase):
    src, out = "USA11 Chaos Air Force", "USA11 Chaos Air Force - Soft"
    faction = b"FactionAmericaAirForceGeneral"


class SuperWeapon(PlayAsCopy, unittest.TestCase):
    src, out = "USA11 Chaos Super Weapon", "USA11 Chaos Super Weapon - Soft"
    faction = b"FactionAmericaSuperWeaponGeneral"


class Armor(PlayAsCopy, unittest.TestCase):
    src, out = "USA11 Chaos Armor", "USA11 Chaos Armor - Soft"
    faction = b"FactionAmericaArmorGeneral"


if __name__ == "__main__":
    unittest.main()
