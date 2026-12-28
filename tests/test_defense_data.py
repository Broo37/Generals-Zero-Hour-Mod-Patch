import collections
import unittest

from tools import defense_data as dd
from tools import defense_generals as dg

GATTLING = dg.Building("A_Gattling", "Gattling Cannon", ("A_Gattling",))
BUNKER = dg.Building("A_Bunker", "Bunker", ("A_Bunker",))
PATRIOT = dg.Building("B_Patriot", "Patriot", ("B_Patriot",))
FIRE_BASE = dg.Building("B_FireBase", "Fire Base", ("B_FireBase",))
LASER = dg.Building("B_Laser", "Laser Tower", ("B_Laser",))


def general(key, **roles):
    return dg.General(1, key, "Faction" + key, key + "_CC", key + "_Dozer", {**dict.fromkeys(dg.ROLES), **roles})


# One building for both anti_tank and anti_air, and nothing against missiles.
ALPHA = general("A", anti_air=GATTLING, anti_tank=GATTLING, anti_infantry=BUNKER, detector=GATTLING)
# A different building per role.
BRAVO = general("B", anti_air=PATRIOT, anti_tank=FIRE_BASE, anti_infantry=FIRE_BASE, detector=PATRIOT,
                anti_missile=LASER)
GENERALS = (ALPHA, BRAVO)

NORTH = dd.Gate("N", "North gate", (1000, 2000), 300)
EAST = dd.Gate("E", "East gate", (3000, 1000), 300, "East Door")


def plan(*tasks, gates=(NORTH, EAST), attacks=(), enemy="Dr. Thrax"):
    return dd.Plan(enemy, gates, tasks, attacks)


TANKS = dd.Task("N", "anti_tank", 2, 120, "tanks")
AIR = dd.Task("N", "anti_air", 3, 300, "air")
EASY_ARMY = dd.Task("E", "anti_infantry", 1, 420, "infantry")
NURGLE = dd.Task("N", "anti_missile", 1, 60, "Nurgle", "hunt Nurgle")
AIR_ATTACK = dd.Attack("Air", "N", 240)
TANK_ATTACK = dd.Attack("Tank", "E", 480)


class ResolveTests(unittest.TestCase):
    def test_merge_same_building(self):
        tanks = TANKS._replace(deadline=420)
        air = AIR._replace(deadline=120)
        self.assertEqual(dd.resolve(plan(tanks, air), ALPHA),
                         [dd.Resolved(NORTH, GATTLING, 5, 120, ("tanks", "air"))])

    def test_merge_keeps_first_position_and_no_repeated_reason(self):
        more_tanks = dd.Task("N", "detector", 1, 500, "tanks")
        out = dd.resolve(plan(TANKS, EASY_ARMY, more_tanks), ALPHA)
        self.assertEqual(out, [dd.Resolved(NORTH, GATTLING, 3, 120, ("tanks",)),
                               dd.Resolved(EAST, BUNKER, 1, 420, ("infantry",))])

    def test_same_building_at_two_gates_stays_apart(self):
        out = dd.resolve(plan(TANKS, AIR._replace(gate="E")), ALPHA)
        self.assertEqual([(r.gate.key, r.count) for r in out], [("N", 2), ("E", 3)])

    def test_tasks_count_only_their_building(self):
        self.assertEqual(dd.resolve(plan(TANKS, AIR), BRAVO),
                         [dd.Resolved(NORTH, FIRE_BASE, 2, 120, ("tanks",)),
                          dd.Resolved(NORTH, PATRIOT, 3, 300, ("air",))])

    def test_fallback_note_joins_gate_task(self):
        p = plan(NURGLE, TANKS, AIR, EASY_ARMY)
        self.assertEqual(dd.resolve(p, ALPHA),
                         [dd.Resolved(NORTH, GATTLING, 5, 120, ("tanks", "air", "hunt Nurgle")),
                          dd.Resolved(EAST, BUNKER, 1, 420, ("infantry",))])
        # A general who can build it gets the task and no note.
        self.assertEqual(dd.resolve(p, BRAVO)[0], dd.Resolved(NORTH, LASER, 1, 60, ("Nurgle",)))
        self.assertNotIn("hunt Nurgle", [w for r in dd.resolve(p, BRAVO) for w in r.reasons])

    def test_fallback_note_goes_to_first_task_of_the_gate(self):
        out = dd.resolve(plan(EASY_ARMY, TANKS, NURGLE, NURGLE), ALPHA)
        self.assertEqual([r.reasons for r in out], [("infantry",), ("tanks", "hunt Nurgle")])

    def test_dropped_task_without_fallback_adds_nothing(self):
        out = dd.resolve(plan(NURGLE._replace(fallback=""), TANKS), ALPHA)
        self.assertEqual([r.reasons for r in out], [("tanks",)])


class TextTests(unittest.TestCase):
    R = dd.Resolved(NORTH, GATTLING, 5, 120, ("tanks", "air"))

    def test_difficulties(self):
        self.assertEqual(dd.DIFFICULTIES, ("Easy", "Normal", "Hard"))
        self.assertEqual([dd.FLAGS[d] for d in dd.DIFFICULTIES], [(1, 0, 0), (0, 1, 0), (0, 0, 1)])

    def test_deadline_text(self):
        self.assertEqual(dd.deadline_text(0), "by truce end")
        self.assertEqual(dd.deadline_text(-30), "by truce end")
        self.assertEqual(dd.deadline_text(125), "truce + 2:05")

    def test_plan_lines(self):
        p = plan(TANKS, attacks=(AIR_ATTACK,))
        self.assertEqual(dd.head_text(p, "Normal"), "Defense plan (Dr. Thrax, Normal)")
        self.assertEqual(dd.SEE_TEXT, "Defense plan: see Objectives (button by the minimap)")
        self.assertEqual(dd.left_text(self.R), "North gate, Gattling Cannon left:")
        self.assertEqual(dd.done_text(self.R), "Done: North gate, 5 x Gattling Cannon")

    def test_clock_lines(self):
        p = plan(TANKS, attacks=(TANK_ATTACK,))
        self.assertEqual(dd.TRUCE_CLOCK, "Truce ends:")
        self.assertEqual(dd.TRUCE_NOW, "Truce over")
        self.assertEqual(dd.clock_text(TANK_ATTACK), "Tank attack in:")
        self.assertEqual(dd.now_text(TANK_ATTACK, p), "Tank attack now: East gate")

    def test_short_line_is_one(self):
        self.assertEqual(dd.window_lines(2, self.R._replace(building=BUNKER)),
                         ["2. North gate: 5 x Bunker (tanks + air, truce + 2:00)"])

    def test_line_of_exactly_60_stays_one(self):
        name = "x" * 13
        lines = dd.window_lines(1, self.R._replace(building=dg.Building("X", name, ("X",))))
        self.assertEqual([len(line) for line in lines], [60])

    def test_long_line_splits(self):
        name = "n" * 30
        r = self.R._replace(building=dg.Building("X", name, ("X",)))
        lines = dd.window_lines(1, r)
        self.assertEqual(lines, [f"1. North gate: 5 x {name}", "   (tanks + air, truce + 2:00)"])
        self.assertTrue(all(len(line) <= 60 for line in lines))
        with self.assertRaises(ValueError):
            dd.window_lines(1, r._replace(building=dg.Building("X", "n" * 60, ("X",))))

    def test_long_reasons_raise(self):
        with self.assertRaises(ValueError):
            dd.window_lines(1, self.R._replace(reasons=("r" * 50,)))


class CheckPlanTests(unittest.TestCase):
    GOOD = plan(TANKS, AIR, EASY_ARMY, attacks=(AIR_ATTACK, TANK_ATTACK))

    def check(self, p, generals=GENERALS):
        return dd.check_plan(p, generals)

    def one(self, p, *words, generals=GENERALS):
        problems = self.check(p, generals)
        self.assertEqual(len(problems), 1, problems)
        for word in words:
            self.assertIn(word, problems[0])

    def test_good_plan(self):
        self.assertEqual(self.check(self.GOOD), [])

    def test_check_plan_catches(self):
        self.one(plan(TANKS._replace(count=0), EASY_ARMY), "count 0")
        self.one(plan(TANKS._replace(count=5), EASY_ARMY), "count 5")
        self.one(plan(TANKS._replace(role="anti_ship"), EASY_ARMY), "anti_ship")
        self.one(plan(TANKS._replace(deadline=300), EASY_ARMY._replace(deadline=120)), "deadline")
        self.one(plan(TANKS._replace(reason="é"), EASY_ARMY), "ASCII")

    def test_unknown_gate(self):
        self.one(plan(TANKS, EASY_ARMY, AIR._replace(gate="W", deadline=500)), "gate 'W'")
        self.one(plan(TANKS, EASY_ARMY, attacks=(dd.Attack("Air", "W", 60),)), "gate 'W'")

    def test_attacks_out_of_order(self):
        self.one(plan(TANKS, EASY_ARMY, attacks=(TANK_ATTACK, AIR_ATTACK)), "attack")

    def test_every_gate_keeps_a_task(self):
        p = plan(TANKS, NURGLE._replace(gate="E", deadline=500))
        self.one(p, "A:", "East gate", "no task")

    def test_same_building_twice_at_a_gate(self):
        # Two different buildings that read the same on screen do not merge.
        twin = general("C", anti_tank=GATTLING, anti_air=dg.Building("C_Other", "Gattling Cannon", ("C_Other",)),
                       anti_infantry=BUNKER)
        self.one(self.GOOD, "C:", "Gattling Cannon", "twice", generals=(twin,))

    def test_resolved_line_too_long(self):
        wordy = general("L", anti_tank=dg.Building("L_Gun", "n" * 60, ("L_Gun",)), anti_infantry=BUNKER)
        problems = self.check(plan(TANKS, EASY_ARMY), (wordy,))
        self.assertTrue(problems)
        self.assertTrue(all(p.startswith("L:") and "60" in p for p in problems), problems)

    def test_done_caption_too_long(self):
        # The window line can split; a caption cannot.
        name = "n" * 41
        wordy = general("L", anti_tank=dg.Building("L_Gun", name, ("L_Gun",)), anti_infantry=BUNKER)
        self.one(plan(TANKS, EASY_ARMY), "L:", f"Done: North gate, 2 x {name}", generals=(wordy,))

    def test_resolved_line_not_ascii(self):
        accent = general("U", anti_tank=dg.Building("U_Gun", "Canoné", ("U_Gun",)), anti_infantry=BUNKER)
        problems = self.check(plan(TANKS, EASY_ARMY), (accent,))
        self.assertTrue(problems)
        self.assertTrue(all(p.startswith("U:") and "ASCII" in p for p in problems), problems)

    def test_header_too_long(self):
        self.one(plan(TANKS, EASY_ARMY, enemy="E" * 40), "Defense plan (")

    def test_default_is_the_real_generals(self):
        # An empty East gate is reported once for each of the 12 generals.
        problems = dd.check_plan(plan(TANKS))
        self.assertEqual([p.split(":")[0] for p in problems], [g.key for g in dg.GENERALS])

    def test_real_plans_clean(self):
        for path, by_difficulty in dd.PLANS.items():
            for difficulty, p in by_difficulty.items():
                self.assertEqual(dd.check_plan(p), [], f"{path} {difficulty}")


class ChemPlanTests(unittest.TestCase):
    PATH = "maps\\GC_ChemGeneral\\GC_ChemGeneral.map"

    def test_chem_plan_shape(self):
        plans = dd.PLANS[self.PATH]
        self.assertEqual(tuple(plans), dd.DIFFICULTIES)
        counts = []
        for difficulty, p in plans.items():
            with self.subTest(difficulty=difficulty):
                # The user's three gates, in the order the attacks come.
                self.assertEqual(tuple(g.key for g in p.gates), ("N", "NW", "E"))
                self.assertEqual(p.tasks[0].gate, "N")
                for n, t in enumerate(p.tasks):
                    if t.gate == "NW":
                        self.assertTrue(any(u.gate == "NW" and u.role == "anti_air" for u in p.tasks[:n + 1]),
                                        f"NW task {t} comes before the NW anti_air")
                self.assertEqual(dd.check_plan(p), [])
            counts.append(collections.Counter({(t.gate, t.role): t.count for t in p.tasks}))
        for easier, harder in zip(counts, counts[1:]):
            for at in easier | harder:
                self.assertLessEqual(easier[at], harder[at], at)

    def test_kirov_line_names_its_trigger(self):
        # the Kirov has no clock: the window must say what brings it (spec: attacks without a clock)
        for difficulty, p in dd.PLANS[self.PATH].items():
            kirov = [t for t in p.tasks if t.gate == "NW"]
            self.assertEqual(len(kirov), 1, difficulty)
            self.assertIn("superweapon", kirov[0].reason, difficulty)
            self.assertEqual(kirov[0].deadline, 180, difficulty)
            for g in dg.GENERALS:
                for i, r in enumerate(dd.resolve(p, g), 1):
                    if r.gate.key == "NW":
                        text = " ".join(dd.window_lines(i, r))
                        self.assertIn("superweapon", text, (difficulty, g.key))
                        self.assertIn("truce + 3:00", text, (difficulty, g.key))


if __name__ == "__main__":
    unittest.main()


class NukePlanTests(unittest.TestCase):
    PATH = "maps\\GC_NukeGeneral\\GC_NukeGeneral.map"

    def test_nuke_plan_shape(self):
        plans = dd.PLANS[self.PATH]
        self.assertEqual(tuple(plans), dd.DIFFICULTIES)
        for difficulty, p in plans.items():
            with self.subTest(difficulty=difficulty):
                self.assertEqual(tuple(g.key for g in p.gates), ("N", "E"))
                self.assertEqual(dd.check_plan(p), [])
                # every attack takes a random road: both gates get the same tasks, and no attack names a gate
                north = [t._replace(gate="E") for t in p.tasks if t.gate == "N"]
                self.assertEqual(north, [t for t in p.tasks if t.gate == "E"])
                self.assertTrue(all(a.gate is None for a in p.attacks))
        roles = {d: {t.role for t in p.tasks} for d, p in plans.items()}
        self.assertEqual(roles["Easy"], {"anti_infantry", "anti_tank"})        # his air starts on Normal
        self.assertEqual(roles["Normal"], roles["Easy"] | {"anti_air"})
        self.assertEqual(roles["Hard"], roles["Normal"] | {"detector"})        # the stealthed convoy trucks
        kinds = {d: [a.kind for a in p.attacks] for d, p in plans.items()}
        self.assertEqual(kinds["Easy"], ["Infantry", "Tank"])
        self.assertIn("Nuke Cannon", kinds["Normal"])                           # outranges defenses: a clock, no task

    def test_attack_without_a_gate(self):
        p = dd.PLANS[self.PATH]["Normal"]
        self.assertEqual(dd.now_text(p.attacks[0], p), "Infantry attack now")
        self.assertEqual(dd.now_text(dd.Attack("Tank", "E", 10), p), "Tank attack now: East gate")
        self.assertEqual(dd.clock_text(p.attacks[-1]), "Nuke Cannon attack in:")
