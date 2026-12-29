"""The soft copy of USA12 (build_usa12_soft.py), checked on udr's real map. `Clocks` plays the map's own scripts second by
second for a player who trips every wire at second 0, so "nothing before minute 20" is shown on the worst case."""
import os
import shutil
import struct
import tempfile
import unittest

import build_udr_diff
import build_usa12_soft as soft
from tools import mapcopy, mapfile, mapswap

SRC, OUT = "USA12 Chaos Laser - Unlocked", "USA12 Chaos Laser - Soft"
# udr's map and our three play-as copies of it: every one gets the same soft copy
PAIRS = ((SRC, OUT),) + tuple((n, n + " - Soft") for n in ("USA12 Chaos Air Force", "USA12 Chaos Super Weapon",
                                                            "USA12 Chaos Armor"))
EASY, MEDIUM, HARD = 0, 1, 2
MINUTE = 60
RELOAD = 300                                    # ReloadTime of SuperweaponScudStorm and SuperweaponKarlGerat (Chaos v49)
COMPARE = {0: lambda a, b: a < b, 1: lambda a, b: a <= b, 2: lambda a, b: a == b, 3: lambda a, b: a >= b,
           4: lambda a, b: a > b, 5: lambda a, b: a != b}
# What lets the GLA come at the player
ATTACKS = ("PLAYER_ENABLE_UNIT_CONSTRUCTION", "PLAYER_ENABLE_BASE_CONSTRUCTION", "PLAYER_HUNT",
           "SKIRMISH_FIRE_SPECIAL_POWER_AT_MOST_COST", "NAMED_START_SPECIAL_POWER_COUNTDOWN")
SITES = ("Toxin Missile Site 1", "Toxin Missile Site 2", "Toxin Vat 1", "Toxin Vat 2")


def src_path(src=SRC):
    return os.path.join(mapcopy.source_folder(soft.MAPS_DIRS[0], src), src + ".map")


def load(src=SRC):
    with open(src_path(src), "rb") as f:
        return mapfile.decompress_map(f.read())


def dump(s):
    return (s.side, s.group, s.active, s.oneshot, s.subroutine, s.difficulties, s.delay,
            [[(c.name, [(p.int_value, p.real_value, p.str_value, p.coord) for p in c.params]) for c in o]
             for o in s.conditions],
            [(a.name, [(p.int_value, p.real_value, p.str_value, p.coord) for p in a.params])
             for a in s.actions + s.else_actions])


class Clocks:
    """The map's scripts from the end of the intro, one step a second. The player has every building and superweapon the
    map asks about, attacks and destroys every named GLA object, and stands in the GLA base, all from second 0. The GLA
    has its general's powers ready at once; a Scud Storm or the Karl gun only after its countdown has run."""
    ALWAYS = {"CONDITION_TRUE", "BUILT_BY_PLAYER", "NAMED_ATTACKED_BY_PLAYER", "NAMED_DESTROYED", "NAMED_NOT_DESTROYED",
              "TEAM_ENTERED_AREA_PARTIALLY", "TEAM_INSIDE_AREA_PARTIALLY", "SKIRMISH_PLAYER_HAS_UNITS_IN_AREA"}

    def __init__(self, buf, level, captured=()):
        self.level, self.captured = level, set(captured)
        self.scripts = [s for s in mapfile.execution_order(mapfile.iter_scripts(buf))
                        if not s.group.startswith(("INTRO", "ENDING", "USA Music"))]
        self.on = {id(s): bool(s.active) for s in self.scripts}
        self.timers, self.flags, self.counters = {}, {"INTRO_Done": 1}, {}
        self.charging = {}                      # superweapon -> second its countdown started
        self.second, self.log = 0, []

    def ready(self, power):
        if power in ("SuperweaponScudStorm", "SuperweaponKarlGerat"):
            return power in self.charging and self.second >= self.charging[power] + RELOAD
        return True

    def holds(self, c):
        v = [p.str_value or p.int_value for p in c.params]
        if c.name == "TIMER_EXPIRED":
            return self.timers.get(v[0], 1) <= 0
        if c.name == "FLAG":
            return self.flags.get(v[0], 0) == c.params[1].int_value
        if c.name == "COUNTER":
            now = self.timers.get(v[0], self.counters.get(v[0], 0))     # a timer is a counter that counts down
            return COMPARE[c.params[1].int_value](now, c.params[2].int_value)
        if c.name == "PLAYER_HAS_OBJECT_COMPARISON":
            return c.params[1].int_value >= 3   # "at least N": the player has them all; "none left": no
        if c.name == "SKIRMISH_SPECIAL_POWER_READY":
            return self.ready(v[1])
        if c.name == "NAMED_OWNED_BY_PLAYER":
            return v[0] in self.captured
        return c.name in self.ALWAYS

    def run(self, seconds):
        for _ in range(seconds):
            for s in self.scripts:
                if (self.on[id(s)] and not s.subroutine and s.difficulties[self.level]
                        and (not s.delay or self.second % s.delay == 0)
                        and any(all(self.holds(c) for c in clause) for clause in s.conditions)):
                    if s.oneshot:
                        self.on[id(s)] = False
                    for a in s.actions:
                        self.act(s, a)
            self.second += 1
            self.timers = {k: n - 1 for k, n in self.timers.items()}
        return self

    def act(self, s, a):
        v = [p.str_value or p.int_value for p in a.params]
        self.log.append((self.second, s.name, a.name, v))
        if a.name in ("SET_MILLISECOND_TIMER", "SET_RANDOM_MSEC_TIMER"):
            self.timers[v[0]] = a.params[1].real_value
        elif a.name == "SET_FLAG":
            self.flags[v[0]] = a.params[1].int_value
        elif a.name == "INCREMENT_COUNTER":
            self.counters[v[1]] = self.counters.get(v[1], 0) + a.params[0].int_value
        elif a.name in ("ENABLE_SCRIPT", "DISABLE_SCRIPT"):
            for t in self.scripts:
                if v[0] in (t.name, t.group):
                    self.on[id(t)] = a.name == "ENABLE_SCRIPT"
        elif a.name == "PLAYER_ENABLE_BASE_CONSTRUCTION" and v[0] == "Toxin_GLA":
            self.charging.setdefault("SuperweaponScudStorm", self.second)       # the GLA builds its Scud Storm
        elif a.name == "NAMED_START_SPECIAL_POWER_COUNTDOWN":
            self.charging.setdefault(v[1], self.second)
        elif a.name == "SKIRMISH_FIRE_SPECIAL_POWER_AT_MOST_COST" and v[1] in self.charging:
            self.charging[v[1]] = self.second   # fired: it reloads

    def times(self, *names):
        return [t for t, _s, a, _v in self.log if a in names]

    def fires(self, power):
        return [t for t, _s, a, v in self.log if a == "SKIRMISH_FIRE_SPECIAL_POWER_AT_MOST_COST" and v[1] == power]

    def first_fire(self, power):
        return min((t for t, _s, a, v in self.log if a == "SKIRMISH_FIRE_SPECIAL_POWER_AT_MOST_COST" and v[1] == power),
                   default=None)


class Checks:
    """Every check, for one (source, copy) pair; the test classes are made from PAIRS at the end of the file."""
    SRC, OUT = SRC, OUT

    @classmethod
    def setUpClass(cls):
        cls.before = load(cls.SRC)
        cls.after, cls.changes = soft.soften(cls.before)

    def test_names(self):
        self.assertEqual(soft.COPIES, PAIRS)
        self.assertTrue(build_udr_diff.is_ours(self.OUT))

    def test_the_model_sees_udr_attack_early(self):
        for level in (EASY, MEDIUM, HARD):
            run = Clocks(self.before, level).run(20 * MINUTE)
            self.assertLessEqual(min(run.times("PLAYER_ENABLE_UNIT_CONSTRUCTION")), 31)
            self.assertEqual(run.first_fire("SuperweaponScudStorm"), RELOAD)
            self.assertLess(run.first_fire("SuperweaponKarlGerat"), RELOAD + 15)
            self.assertEqual(run.first_fire("SuperweaponRebelAmbush"), 0)

    def test_nothing_of_the_gla_starts_in_the_first_twenty_minutes(self):
        for level in (EASY, MEDIUM, HARD):
            run = Clocks(self.after, level).run(20 * MINUTE)
            self.assertEqual([e for e in run.log if e[2] in ATTACKS], [], f"difficulty {level}")

    def test_after_the_hold_the_gla_does_come(self):
        run = Clocks(self.after, MEDIUM).run(40 * MINUTE)
        self.assertEqual(min(run.times("PLAYER_ENABLE_UNIT_CONSTRUCTION")), 20 * MINUTE)
        self.assertEqual(run.times("PLAYER_DISABLE_UNIT_CONSTRUCTION"), [])
        self.assertGreaterEqual(run.first_fire("SuperweaponScudStorm"), 25 * MINUTE)
        self.assertGreaterEqual(run.first_fire("SuperweaponKarlGerat"), 25 * MINUTE)
        for power in ("SuperweaponRebelAmbush", "SuperweaponAnthraxBomb", "SuperweaponSneakAttack"):
            self.assertGreaterEqual(run.first_fire(power), 20 * MINUTE, power)

    def test_scud_storm_and_karl_gun_shots_are_twenty_minutes_apart(self):
        for power in ("SuperweaponScudStorm", "SuperweaponKarlGerat"):
            old = Clocks(self.before, MEDIUM).run(30 * MINUTE).fires(power)
            self.assertLess(old[1] - old[0], RELOAD + 30, power)            # udr: as soon as it has reloaded
            for level in (EASY, MEDIUM, HARD):
                new = Clocks(self.after, level).run(110 * MINUTE).fires(power)
                self.assertGreaterEqual(len(new), 4, power)                 # it still fires
                self.assertLess(new[0], 26 * MINUTE, power)                 # the first shot is not later than before
                gaps = [b - a for a, b in zip(new, new[1:])]
                self.assertGreaterEqual(min(gaps), 20 * MINUTE, power)
                self.assertLess(max(gaps), 21 * MINUTE, power)

    def test_fire_karl_only_gained_the_cooldown(self):
        old = {s.name: dump(s) for s in mapfile.iter_scripts(self.before)}[soft.KARL_SCRIPT]
        new = {s.name: dump(s) for s in mapfile.iter_scripts(self.after)}[soft.KARL_SCRIPT]
        self.assertEqual(new[:7], old[:7])
        self.assertEqual([c[:-1] for c in new[7]], old[7])
        self.assertEqual([c[-1] for c in new[7]], [("COUNTER", [(0, 0.0, soft.KARL_TIMER, None), (1, 0.0, "", None),
                                                               (0, 0.0, "", None)])])
        self.assertEqual(new[8], old[8] + [("SET_MILLISECOND_TIMER", [(0, 0.0, soft.KARL_TIMER, None),
                                                                      (0, soft.COOLDOWN, "", None)])])
        self.assertNotIn(soft.KARL_TIMER, str(old) + str([dump(s) for s in mapfile.iter_scripts(self.before)]))

    def test_the_second_wave_types_keep_their_ten_minutes_after_the_first(self):
        run = Clocks(self.after, MEDIUM).run(40 * MINUTE)
        self.assertEqual([t for t, s, _a, _v in run.log if s == "Start timer for scud attacks"], [20 * MINUTE])
        self.assertEqual({t for t, s, _a, _v in run.log if s == "!build shitty stuff "}, {30 * MINUTE})

    def test_hard_keeps_its_ten_minutes_of_units_then_its_short_bursts(self):
        run = Clocks(self.after, HARD).run(31 * MINUTE)
        off = [t for t in run.times("PLAYER_DISABLE_UNIT_CONSTRUCTION") if t]
        self.assertEqual(min(off), 30 * MINUTE + 30)

    def test_the_toxin_missile_never_counts_down_and_never_loses_the_game(self):
        old = Clocks(self.before, MEDIUM).run(65 * MINUTE)
        self.assertEqual(old.times("DISPLAY_COUNTDOWN_TIMER"), [30 * MINUTE])
        self.assertEqual(old.times("DEFEAT"), [60 * MINUTE + 15])
        new = Clocks(self.after, MEDIUM).run(120 * MINUTE)
        self.assertEqual(new.times("DISPLAY_COUNTDOWN_TIMER", "DEFEAT", "TEAM_USE_COMMANDBUTTON_ABILITY"), [])
        self.assertNotIn("Cin_MissileLaunchAlarm", str(new.log))

    def test_the_four_silos_still_show_on_the_map_when_they_did(self):
        reveal = [(t, v[0]) for t, s, a, v in Clocks(self.after, MEDIUM).run(31 * MINUTE).log
                  if a == "MAP_REVEAL_PERMANENTLY_AT_WAYPOINT" and v[0].startswith("Missile Silo")]
        self.assertEqual(reveal, [(30 * MINUTE, f"Missile Silo {n}") for n in (1, 2, 3, 4)])

    def test_capturing_the_four_sites_still_wins(self):
        run = Clocks(self.after, MEDIUM, captured=SITES).run(MINUTE)
        self.assertEqual(run.flags.get("JDG_StartEnd"), 1)
        run = Clocks(self.after, MEDIUM, captured=SITES[:3]).run(MINUTE)
        self.assertNotIn("JDG_StartEnd", run.flags)

    def test_one_clock_ends_the_hold(self):
        sets = [(s.name, a.params[1].real_value) for s in mapfile.iter_scripts(self.after) for a in s.actions
                if a.name in ("SET_MILLISECOND_TIMER", "SET_TIMER", "SET_RANDOM_MSEC_TIMER", "STOP_TIMER")
                and a.params[0].str_value == soft.HOLD_TIMER]
        self.assertEqual(sets, [("Set Production Timer", 1200.0)])

    def test_nothing_else_in_the_scripts_changed(self):
        old, new = list(mapfile.iter_scripts(self.before)), list(mapfile.iter_scripts(self.after))
        self.assertEqual([s.name for s in old], [s.name for s in new])
        differ = {a.name for a, b in zip(old, new) if dump(a) != dump(b)}
        self.assertEqual(differ, set(soft.HELD) | {c[0] for c in soft.CLOCKS} | {soft.MISSILE_SCRIPT,
                                                                                 soft.KARL_SCRIPT})

    def test_held_scripts_only_gained_the_hold(self):
        old = {s.name: dump(s) for s in mapfile.iter_scripts(self.before)}
        new = {s.name: dump(s) for s in mapfile.iter_scripts(self.after)}
        for name in soft.HELD:
            self.assertEqual(new[name][:7] + new[name][8:], old[name][:7] + old[name][8:], name)
            self.assertEqual([c[:-1] for c in new[name][7]], old[name][7], name)
            self.assertEqual({str(c[-1]) for c in new[name][7]},
                             {str(("TIMER_EXPIRED", [(0, 0.0, soft.HOLD_TIMER, None)]))}, name)

    def test_everything_outside_the_scripts_is_byte_for_byte_udr(self):
        def around(buf):
            m = mapfile.MapFile(buf)
            ds, de = next((ds, de) for n, _v, ds, de in m.chunks(m.body, len(buf)) if n == "SidesList")
            return buf[:ds - 4], buf[de:]       # the four bytes before ds are the chunk's size
        self.assertEqual(around(self.before), around(self.after))
        self.assertEqual(mapfile.build_lists(self.before), mapfile.build_lists(self.after))
        self.assertEqual(mapfile.teams(self.before), mapfile.teams(self.after))
        mapswap.check_chunks(self.after)

    def test_a_copy_is_refused(self):
        with self.assertRaises(ValueError):
            soft.soften(self.after)

    def test_build_writes_the_folder_and_leaves_the_source_alone(self):
        SRC, OUT = self.SRC, self.OUT
        with open(src_path(SRC), "rb") as f:
            raw = f.read()
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(os.path.dirname(src_path(SRC)), os.path.join(tmp, SRC))
            dst = soft.build(tmp, SRC, OUT)
            carried = [n for n in ("map.ini",) if os.path.isfile(os.path.join(tmp, SRC, n))]    # the source's own, if any
            self.assertEqual(sorted(os.listdir(dst)), [OUT + ".map", OUT + ".tga", OUT + ".wak"] + carried)
            with open(os.path.join(dst, OUT + ".map"), "rb") as f:
                self.assertEqual(f.read(), self.after)
            with open(os.path.join(tmp, SRC, SRC + ".map"), "rb") as f:
                self.assertEqual(f.read(), raw)
        self.assertEqual(struct.unpack_from("<4s", self.after)[0], b"CkMp")


for _src, _out in PAIRS:
    _name = "SoftCopy" + "".join(w for w in _src.split()[2:] if w.isalpha() and w != "Unlocked")
    globals()[_name] = unittest.skipUnless(os.path.isfile(src_path(_src)), f"{_src} is not installed")(
        type(_name, (Checks, unittest.TestCase), {"SRC": _src, "OUT": _out}))


if __name__ == "__main__":
    unittest.main()
