"""Defense Checklist map scripts (tools/defense_scripts.py), checked on the Chem map and run in tests/script_sim.py."""
import math
import re
import unittest
from unittest import mock

from tests.paths import CHAOS_GIB, HAVE_CHAOS, MAP_NAME
from tests.script_sim import Sim
from tests.test_mapwrite import values
from tools import defense_data as dd
from tools import defense_generals as dg
from tools import bigfile, mapfile, markers, warn

NORTH = dd.Gate("N", "North gate", (500, 1150), 200)
EAST = dd.Gate("E", "East gate", (900, 450), 300, "PlayerOuterPerimeter")


def plan(count):
    tasks = (dd.Task("N", "anti_tank", count, 120, "tanks"), dd.Task("N", "anti_air", count, 240, "air"),
             dd.Task("E", "anti_infantry", 1, 300, "infantry"), dd.Task("E", "anti_air", count, 420, "air"))
    return dd.Plan("Dr. Thrax", (NORTH, EAST), tasks, (dd.Attack("Tank", "N", 60), dd.Attack("Air", "E", 120)))


PLANS = {MAP_NAME: {"Normal": plan(2), "Hard": plan(3)}}
GEN = {g.key: g for g in dg.GENERALS}
AIRF, DEMO = GEN["AirF"], GEN["Demo"]  # four tasks each, different buildings per role
FIXTURE = (AIRF, DEMO)
OTHER_MAP = "maps\\GC_NukeGeneral\\GC_NukeGeneral.map"
RE_TASK = re.compile(r"PRIV 1 DP \d\d")


def inside(poly, x, y):
    """Crossing-number test: is (x, y) inside the polygon (a list of corners)?"""
    n, hit = len(poly), False
    for k in range(n):
        (x1, y1), (x2, y2) = poly[k], poly[(k + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def build(path):
    from tools import patch_money, patch_strikes, patch_truce
    raw = mapfile.decompress_map(bigfile.read_file(CHAOS_GIB, path))
    return patch_strikes.patch_strikes(path, patch_truce.patch_truce(path, patch_money.patch_map(path, raw)))


class Counts:
    """The test's world: how many of a type stand in an area."""

    def __init__(self):
        self.n = {}

    def __call__(self, kind, area):
        return self.n.get((kind, area), 0)


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class DefenseScriptsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import defense_scripts
        cls.ds = defense_scripts
        cls.base = build(MAP_NAME)
        cls.out = defense_scripts.patch_defense(MAP_NAME, cls.base, plans=PLANS)
        cls.scripts = mapfile.iter_scripts(cls.out)
        cls.strings = defense_scripts.defense_strings(MAP_NAME, plans=PLANS)

    def new_scripts(self):
        old = {s.name for s in mapfile.iter_scripts(self.base)}
        return [s for s in self.scripts if s.name not in old]

    def lab(self, d, gen, task, kind):
        return self.ds.label(MAP_NAME, d, gen, task, kind)

    def tasks(self, general, d="Normal"):
        return dd.resolve(PLANS[MAP_NAME][d], general)

    def lines(self, general, d="Normal"):
        out = []
        for i, r in enumerate(self.tasks(general, d), 1):
            out.append(self.lab(d, general.key, f"T{i:02d}", "Line"))
            if len(dd.window_lines(i, r)) == 2:
                out.append(self.lab(d, general.key, f"T{i:02d}", "Line2"))
        return out

    # ---------------------------------------------------------------- static

    def test_names(self):
        new = self.new_scripts()
        self.assertTrue(new)
        for s in new:
            self.assertTrue(s.name.startswith("PRIV DP"), s.name)
            if s.group:
                self.assertTrue(s.group.startswith("PRIV DP"), s.group)
        areas = set(mapfile.polygons(self.out)) - set(mapfile.polygons(self.base))
        self.assertEqual(areas, {"PRIV DP North gate"})
        named = {self.ds.GENERAL, self.ds.NEXT, self.ds.FREE, self.ds.SAY, self.ds.EVENT, self.ds.PEND_TRUCE,
                 self.ds.PEND_ATTACK, self.ds.STAGE, self.ds.CLOCK, self.ds.gate_counter(1), self.ds.gate_counter(2)}
        for c in self.ds.counters_used(self.out) - self.ds.counters_used(self.base):
            self.assertTrue(c in named or RE_TASK.fullmatch(c), c)
        for s in new:
            for a in s.actions:
                if a.name in ("UNIT_SPAWN_NAMED_LOCATION_ORIENTATION", "NAMED_DELETE"):
                    self.assertTrue(values(a)[0].startswith("PRIV DP"), a)
            for clause in s.conditions:
                for c in clause:
                    if c.name.startswith("PLAYER_HAS"):
                        self.assertEqual(values(c)[0], "ThePlayer")

    def test_find_scripts_first(self):
        first = [s for s in self.scripts if s.side == self.scripts[0].side and not s.group]
        ours = [s.name for s in self.new_scripts() if not s.group]
        self.assertEqual([s.name for s in first[:len(ours)]], ours)
        names = [s.name for s in first]
        self.assertLess(len(ours) - 1, names.index("PRIV Truce Start"))
        self.assertEqual(ours[0], "PRIV DP Start")

    def test_difficulty_flags(self):
        for s in self.new_scripts():
            with self.subTest(script=s.name):
                if s.name in ("PRIV DP Start",) or s.name.startswith("PRIV DP Ring Off"):
                    self.assertEqual(s.difficulties, (1, 1, 1))
                    continue
                d = s.group.split()[-1] if s.group else s.name.split()[-1]
                self.assertEqual(s.difficulties, dd.FLAGS[{"E": "Easy", "N": "Normal", "H": "Hard"}[d]])
                if s.group:
                    self.assertEqual(s.group_active, 0)
        self.assertFalse(any(s.name.endswith(" E") for s in self.new_scripts()))  # no Easy plan, no Easy scripts

    def test_counting_scripts_per_task(self):
        by_name = {s.name: s for s in self.scripts}
        for d in PLANS[MAP_NAME]:
            for g in dg.GENERALS:
                for i, r in enumerate(self.tasks(g, d), 1):
                    with self.subTest(general=g.key, d=d, task=i):
                        prefix = f"{self.ds.group_name(g, d)} T{i:02d}"
                        left = [s for s in self.scripts if s.name.startswith(prefix + " Left ")]
                        self.assertEqual(len(left), r.count)
                        done = by_name[prefix + " Done"]
                        self.assertTrue(all(s.delay == 1 and not s.active for s in left + [done]))
                        self.assertTrue(all(not s.oneshot for s in left) and done.oneshot)

    def test_enable_targets_exist(self):
        targets = {s.name for s in self.scripts} | {s.group for s in self.scripts if s.group}
        for s in self.new_scripts():
            for a in s.actions:
                if a.name in ("ENABLE_SCRIPT", "DISABLE_SCRIPT"):
                    self.assertIn(values(a)[0], targets, s.name)

    def test_corner_order(self):
        n = max(len(self.tasks(g, d)) for g in dg.GENERALS for d in PLANS[MAP_NAME])
        order = [self.ds.CLOCK] + [self.ds.task_counter(i) for i in range(1, n + 1)]
        self.assertEqual(order, sorted(order, key=lambda s: s.encode()))
        strike = {values(a)[0] for s in self.scripts if not s.name.startswith("PRIV DP") for a in s.actions
                  if a.name == "DISPLAY_COUNTDOWN_TIMER"}
        self.assertTrue(strike)
        for name in strike:
            self.assertLess(order[-1].encode(), name.encode(), name)

    def test_strings_cover_labels(self):
        used = set()
        for s in self.new_scripts():
            for a in s.actions:
                if a.name in ("SHOW_MILITARY_CAPTION", "DISPLAY_COUNTER", "DISPLAY_COUNTDOWN_TIMER"):
                    lab = values(a)[0] if a.name == "SHOW_MILITARY_CAPTION" else values(a)[1]
                    if lab.startswith("PRIV:DP_"):
                        used.add(lab)
        self.assertTrue(used)
        self.assertEqual(used - set(self.strings), set())
        for lab, text in self.strings.items():
            self.assertTrue(lab.startswith("PRIV:DP_ChemGeneral_"), lab)
            self.assertTrue(text.isascii() and len(text) <= 60, text)

    def test_labels(self):
        self.assertEqual(self.lab("Normal", None, "Plan", "Head"), "PRIV:DP_ChemGeneral_N_All_Plan_Head")
        self.assertEqual(self.lab(None, None, "Truce", "Now"), "PRIV:DP_ChemGeneral_All_All_Truce_Now")
        self.assertEqual(self.lab("Hard", "AirF", "T01", "Left"), "PRIV:DP_ChemGeneral_H_AirF_T01_Left")
        self.assertEqual(self.strings[self.lab("Normal", None, "A2", "Clock")], "Air attack in:")
        self.assertEqual(self.strings[self.lab(None, None, "Plan", "See")], dd.SEE_TEXT)

    def test_new_area_and_diameters(self):
        points = mapfile.polygons(self.out)["PRIV DP North gate"]
        self.assertEqual(len(points), 16)
        # flat sides 200 (half the ring picture) from the centre, so the corners sit at 200 / cos(pi / 16)
        for x, y in points:
            self.assertAlmostEqual(math.hypot(x - 500, y - 1150), 200 / math.cos(math.pi / 16), delta=1)
        self.assertEqual(self.ds.gate_diameters(MAP_NAME, plans=PLANS),
                         {markers.ring_diameter(200), markers.ring_diameter(300)})

    def test_gate_ring_matches_counting_area(self):
        sim, _ = self.sim()
        sim.frame()
        for j, gate in ((1, NORTH), (2, EAST)):
            kind, (x, y, z) = sim.objects[self.ds.ring_name(j)]
            self.assertEqual(kind, markers.gate_type(markers.ring_diameter(gate.radius)))
            self.assertEqual((x, y), gate.centre)
            self.assertIsInstance(z, float)
        half = markers.ring_diameter(NORTH.radius) / 2
        points = mapfile.polygons(self.out)["PRIV DP North gate"]
        for deg in range(360):  # the drawn ring's outer edge is inside the counting area
            a = math.radians(deg)
            r = half * markers.EDGE
            self.assertTrue(inside(points, 500 + r * math.cos(a), 1150 + r * math.sin(a)), deg)
        for x, y in points:
            self.assertLessEqual(math.hypot(x - 500, y - 1150), half / math.cos(math.pi / 16) + 1)

    def test_thrax_gate_areas(self):
        out = self.ds.patch_defense(MAP_NAME, self.base)  # the real plans
        areas = mapfile.polygons(out)
        gates = [g for g in dd.PLANS[MAP_NAME]["Normal"].gates]
        polys = [areas[self.ds.area_name(g)] for g in gates]
        self.assertEqual([g.key for g in gates], ["N", "NW", "E"])
        self.assertTrue(inside(areas["PRIV DP North gate"], 1060, 930))
        for a in range(3):
            for b in range(a + 1, 3):
                box = [(max(min(p[i] for p in polys[k]) for k in (a, b)),
                        min(max(p[i] for p in polys[k]) for k in (a, b))) for i in (0, 1)]
                for gx in range(int(box[0][0] * 2), int(box[0][1] * 2) + 1):
                    for gy in range(int(box[1][0] * 2), int(box[1][1] * 2) + 1):
                        x, y = gx / 2, gy / 2
                        self.assertFalse(inside(polys[a], x, y) and inside(polys[b], x, y),
                                         f"{gates[a].key} and {gates[b].key} share ({x}, {y})")

    def test_overlapping_gate_areas_refused(self):
        near = dd.Gate("E", "East gate", (600, 1150), 200)  # 100 from North: the two areas overlap
        bad = {MAP_NAME: {"Normal": plan(2)._replace(gates=(NORTH, near))}}
        before = bytes(self.base)
        with self.assertRaises(self.ds.DefenseMismatch) as e:
            self.ds.patch_defense(MAP_NAME, self.base, plans=bad)
        self.assertIn("overlap", str(e.exception))
        self.assertIn("North gate", str(e.exception))
        self.assertIn("East gate", str(e.exception))
        self.assertEqual(self.base, before)
        far = near._replace(centre=(1000, 1150))  # 500 apart: clear of each other
        ok = {MAP_NAME: {"Normal": plan(2)._replace(gates=(NORTH, far))}}
        self.ds.patch_defense(MAP_NAME, self.base, plans=ok)

    def test_budget(self):
        self.assertLess(len(self.ds.counters_used(self.out)), 256)
        with self.assertRaises(self.ds.DefenseMismatch):
            self.ds.patch_defense(MAP_NAME, self.out, plans=PLANS)
        missing = dd.Gate("E", "East gate", (900, 450), 300, "No Such Area")
        bad = {MAP_NAME: {"Normal": plan(2)._replace(gates=(NORTH, missing))}}
        before = bytes(self.base)
        with self.assertRaises(self.ds.DefenseMismatch) as e:
            self.ds.patch_defense(MAP_NAME, self.base, plans=bad)
        self.assertIn("No Such Area", str(e.exception))
        self.assertEqual(self.base, before)

    def test_no_plan_no_change(self):
        buf = build(OTHER_MAP)
        self.assertIs(self.ds.patch_defense(OTHER_MAP, buf, plans=PLANS), buf)
        self.assertEqual(self.ds.defense_strings(OTHER_MAP, plans=PLANS), {})
        self.assertEqual(self.ds.gate_diameters(OTHER_MAP, plans=PLANS), set())

    def test_two_template_building_uses_list(self):
        two = dg.Building("AirF_AmericaFireBase", "Fire Base", ("AirF_AmericaFireBase", "AirF_AmericaFireBase2"))
        airf = AIRF._replace(roles={**AIRF.roles, "anti_tank": two})
        with mock.patch.object(dg, "GENERALS", (airf,) + dg.GENERALS[1:]):
            out = self.ds.patch_defense(MAP_NAME, self.base, plans=PLANS)
        scripts = {s.name: s for s in mapfile.iter_scripts(out)}
        adds = [values(a) for a in scripts["PRIV DP Start"].actions if a.name == "OBJECTLIST_ADDOBJECTTYPE"]
        self.assertEqual(adds, [[self.ds.list_name(two), t] for t in two.templates])
        cond = scripts["PRIV DP AirF N T01 Done"].conditions[0][0]
        self.assertEqual(values(cond)[3], self.ds.list_name(two))

    # ---------------------------------------------------------------- simulated

    def sim(self, general=AIRF, d="Normal", by="cc"):
        counts = Counts()
        mine = general.cc if by == "cc" else general.dozer
        return Sim(self.out, d, lambda t: 1 if t == mine else 0, counts), counts

    def at(self, general, i, d="Normal"):
        r = self.tasks(general, d)[i - 1]
        return r.building.templates[0], self.ds.area_name(r.gate)

    def finish(self, counts, general, i, d="Normal"):
        counts.n[self.at(general, i, d)] = self.tasks(general, d)[i - 1].count

    def test_start_shows_plan(self):
        for g in FIXTURE:
            with self.subTest(general=g.key):
                sim, _ = self.sim(g)
                sim.frame()
                head, see = self.lab("Normal", None, "Plan", "Head"), self.lab(None, None, "Plan", "See")
                self.assertEqual(sim.window, [head] + self.lines(g) + [see])
                self.assertEqual(sim.screen, see)
                tc = self.ds.task_counter
                self.assertEqual(sim.corner, {self.ds.CLOCK: self.lab(None, None, "Truce", "Clock"),
                                              **{tc(i): self.lab("Normal", g.key, f"T{i:02d}", "Left")
                                                 for i in (1, 2, 3)}})
                for i in (1, 2, 3):
                    self.assertEqual(sim.counters[tc(i)], self.tasks(g)[i - 1].count)
                self.assertEqual(set(sim.objects), {self.ds.ring_name(1), self.ds.ring_name(2)})
                self.assertEqual(sim.counters[self.ds.GENERAL], g.index)

    def test_count_and_cancel(self):
        sim, counts = self.sim()
        sim.frame()
        n = self.tasks(AIRF)[0].count
        counts.n[self.at(AIRF, 1)] = 1
        for _ in range(31):
            sim.frame()
        self.assertEqual(sim.counters[self.ds.task_counter(1)], n - 1)
        counts.n[self.at(AIRF, 1)] = 0
        for _ in range(31):
            sim.frame()
        self.assertEqual(sim.counters[self.ds.task_counter(1)], n)

    def test_done_activates_next(self):
        sim, counts = self.sim()
        sim.frame()
        self.finish(counts, AIRF, 1)
        for _ in range(31):
            sim.frame()
        tc = self.ds.task_counter
        self.assertEqual(list(sim.corner), [self.ds.CLOCK, tc(2), tc(3), tc(4)])
        self.assertEqual(sim.counters[self.ds.gate_counter(1)], 1)
        self.assertEqual(sim.counters[self.ds.gate_counter(2)], 2)

    def test_prebuilt_tasks_finish_and_slots_stay_in_range(self):
        sim, counts = self.sim()
        for i in range(1, 5):
            self.finish(counts, AIRF, i)
        for _ in range(300):
            sim.frame()
            self.assertTrue(0 <= sim.counters.get(self.ds.FREE, 0) <= 3)
            self.assertLessEqual(sum(1 for k in sim.corner if RE_TASK.fullmatch(k)), 3)
        self.assertTrue(all(sim.counters[self.ds.task_counter(i)] < 0 for i in range(1, 5)))  # done
        self.assertEqual(list(sim.corner), [self.ds.CLOCK])
        sim.run(20)  # the Done captions go out 6 s apart
        self.assertEqual([sim.counters[self.ds.task_counter(i)] for i in range(1, 5)], [-2] * 4)

    def done_frame(self, sim, i):
        lab = self.lab("Normal", AIRF.key, f"T{i:02d}", "Done")
        return next(f for f, s in sim.screens if s == lab)

    def test_done_captions_queue(self):
        sim, counts = self.sim()
        sim.frame()
        self.finish(counts, AIRF, 1)
        self.finish(counts, AIRF, 2)
        sim.run(20)
        self.assertGreaterEqual(self.done_frame(sim, 2) - self.done_frame(sim, 1), 180)

    def test_done_waits_for_strike_caption(self):
        sim, counts = self.sim()
        sim.frame()
        sim.set_timer(warn.BUSY, 8)
        start = sim.frame_no
        self.finish(counts, AIRF, 1)
        sim.run(20)
        self.assertGreaterEqual(self.done_frame(sim, 1) - start, 240)
        self.assertEqual(sim.counters[self.ds.task_counter(1)], -2)

    def test_load_resends_plan(self):
        done = [self.lab("Normal", AIRF.key, f"T{i:02d}", "Done") for i in (1, 2)]
        head, see = self.lab("Normal", None, "Plan", "Head"), self.lab(None, None, "Plan", "See")
        for keep in (False, True):  # the game may or may not save the Objectives list
            with self.subTest(keep_objectives=keep):
                sim, counts = self.sim()
                sim.frame()
                self.finish(counts, AIRF, 1)
                sim.run(3)
                before = list(sim.window)
                sim.load(keep_objectives=keep)
                self.assertEqual(sim.window, before if keep else [])
                self.finish(counts, AIRF, 2)
                sim.run(10)
                kept = [see] if keep else []  # the see-line stays only if the window kept the history
                self.assertEqual(sim.window, [head] + self.lines(AIRF) + kept + done)
                self.assertEqual(len(set(sim.window)), len(sim.window))
                self.assertEqual(sim.screen, done[1])

    def test_clock_runs_through_attacks(self):
        sim, _ = self.sim()
        sim.frame()
        sim.set_timer("PRIV Truce", 10)
        sim.run(10.5)
        clock = self.ds.CLOCK
        self.assertEqual(sim.screen, self.lab(None, None, "Truce", "Now"))
        self.assertEqual(sim.corner[clock], self.lab("Normal", None, "A1", "Clock"))
        sim.run(60)
        self.assertEqual(sim.screen, self.lab("Normal", None, "A1", "Now"))
        self.assertEqual(sim.corner[clock], self.lab("Normal", None, "A2", "Clock"))
        sim.run(60)
        self.assertEqual(sim.screen, self.lab("Normal", None, "A2", "Now"))
        self.assertNotIn(clock, sim.corner)

    def test_ring_goes_when_gate_done(self):
        sim, counts = self.sim()
        sim.frame()
        east = [i for i, r in enumerate(self.tasks(AIRF), 1) if r.gate.key == "E"]
        self.assertEqual(east, [3, 4])
        self.finish(counts, AIRF, 3)
        sim.run(2)
        self.assertIn(self.ds.ring_name(2), sim.objects)
        self.finish(counts, AIRF, 4)
        sim.run(2)
        self.assertNotIn(self.ds.ring_name(2), sim.objects)
        self.assertIn(self.ds.ring_name(1), sim.objects)

    def test_found_by_dozer(self):
        sim, _ = self.sim(by="dozer")
        sim.frame()
        self.assertEqual(sim.counters[self.ds.GENERAL], AIRF.index)
        self.assertEqual(sim.window[0], self.lab("Normal", None, "Plan", "Head"))
        self.assertEqual(len([k for k in sim.corner if RE_TASK.fullmatch(k)]), 3)

    def test_other_difficulty_silent(self):
        sim, counts = self.sim(d="Hard")
        for i in range(1, 5):
            self.finish(counts, AIRF, i, "Hard")
        sim.set_timer("PRIV Truce", 1)
        sim.run(30)
        self.assertTrue(sim.ran)
        self.assertFalse([n for _f, n in sim.ran if "N" in n.split()])
        self.assertEqual(sim.window[:1 + len(self.lines(AIRF, "Hard"))],
                         [self.lab("Hard", None, "Plan", "Head")] + self.lines(AIRF, "Hard"))
        self.assertFalse([w for w in sim.window if "_N_" in w])


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class NukeMapTests(unittest.TestCase):
    """General Tao's map: the real plan goes into the real map."""
    PATH = "maps\\GC_NukeGeneral\\GC_NukeGeneral.map"

    @classmethod
    def setUpClass(cls):
        from tools import defense_scripts
        cls.ds = defense_scripts
        cls.base = build(cls.PATH)
        cls.out = defense_scripts.patch_defense(cls.PATH, cls.base)
        cls.strings = defense_scripts.defense_strings(cls.PATH)

    def test_budget(self):
        self.assertLess(len(self.ds.counters_used(self.out)), 256)

    def test_two_gate_areas_and_the_maps_own_kept(self):
        before, after = mapfile.polygons(self.base), mapfile.polygons(self.out)
        self.assertEqual(sorted(set(after) - set(before)), ["PRIV DP East gate", "PRIV DP North gate"])
        for name, points in before.items():
            self.assertEqual(after[name], points, name)

    def test_the_maps_own_scripts_are_kept(self):
        old = [s.name for s in mapfile.iter_scripts(self.base)]
        new = [s.name for s in mapfile.iter_scripts(self.out)]
        self.assertEqual([n for n in new if not n.startswith("PRIV DP")], old)
        self.assertGreater(len(new), len(old))

    def test_attack_captions_name_no_gate(self):
        now = {k: v for k, v in self.strings.items() if k.endswith("_Now") and "_Truce_" not in k}
        self.assertTrue(now)
        for label, text in now.items():
            self.assertRegex(text, r"^[A-Za-z ]+ attack now$", label)
        self.assertIn("Nuke Cannon attack in:", self.strings.values())
