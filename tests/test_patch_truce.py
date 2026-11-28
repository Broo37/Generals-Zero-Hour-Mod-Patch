import unittest

from tests.ini_blocks import blocks, chaos_ini_text, fields
from tests.paths import CHAOS_GIB, HAVE_CHAOS, HAVE_CHAOS_INI
from tests.test_mapwrite import values
from tests.reach import charged_shots, early_fire, early_scripts, script_times
from tests.test_patch_money import HUMANS, money_actions, target_of
from tools import bigfile, mapfile

ENEMIES = {"GC_ChemGeneral": ["SkirmishGLA"], "GC_NukeGeneral": ["AIOpponent"],
           "GC_DemolitionGeneral": ["AIOpponent", "AIOpponentNorth"], "GC_TankGeneral": ["AIOpponent"],
           "GC_Stealth": ["AIOpponent", "AIOpponent2"], "GC_LaserGeneral": ["PlyrAmericaLaserGeneral"],
           "GC_SuperWeaponsGeneral": ["AIOpponent"], "GC_ChinaBoss": ["PlyrBossGeneral"],
           "GC_AirGeneral": ["AirGen_Grainger"]}


# Power/ability actions that may still run before 20:00, each with why that is harmless.
ALLOW_EARLY = {
    "GC_NukeGeneral": dict({n: "intro cinematic (fires only when the intro tanks are attacked by the AI)"
                            for n in ("SP1.6_Drop the Bomb!", "SP1.6_Drop the Bomb!_China", "SP1.6_Drop the Bomb!_USA")},
                           **{"Nuke Generals Power_Repair Fire": "repairs his own command center"}),
    "GC_TankGeneral": {"TankGen_Emergency Repair_Fire": "repairs his own units"},
    "GC_Stealth": {"GPS-Scrambler - BASE 1": "hides his own base", "GPS-Scrambler - BASE 2": "hides his own base"},
    "GC_LaserGeneral": {"INTRO - Particle Cannon Fire": "intro cinematic"},
    "GC_SuperWeaponsGeneral": dict(
        {"IntroParticleCannon_Fire1": "intro cinematic"},
        **{n: "only after you capture his first cannon, and cannons 2-3 stay uncharged until their startup script "
              "(held delay timer)"
           for n in ("SUPW ParticleCannon_Fire_Particle 2", "SUPW ParticleCannon_Fire_Particle 3",
                     "ParticleCannon_Fire_Particle 2", "ParticleCannon_Fire_Particle 3",
                     "ParticleCannon_Fire_Particle 2 (Particle 1 Capture)",
                     "ParticleCannon_Fire_Particle 3 (Particle 1 Capture)")}),
    "GC_ChinaBoss": {"CINE - nuke fire": "intro cinematic", "CINE - particle cannon fire": "intro cinematic",
                     "CINE - scud fire": "intro cinematic", "Spy Scans": "only reveals the map",
                     "EMP Bomb": "needs rank 5, earned only in combat (no starting rank on this map)",
                     "Shockwave Bombs": "needs rank 5, earned only in combat (no starting rank on this map)"},
    "GC_AirGeneral": {"Guard Close": "guard order for his A-10"},
}


# Powers that charge during the truce must wait one full charge (Chaos's ReloadTime) after 20:00 before the AI fires
# them. Shots that may come sooner, each with why the power is not charged at 20:00 anyway:
_STOPPED = "its countdown is stopped from the start and only switched back on after 20:00"
ALLOW_CHARGED = {
    "GC_TankGeneral": {n: "nuke silo: " + _STOPPED + " ('Enable Countdown')" for n in ("Fire Nuke", "Fire Nuke Escalation")},
    "GC_Stealth": {"Fire - SCUD STORM": "Scud Storm: " + _STOPPED + " ('Enable - SCUD STORM', 'Enable (Discovered)')"},
    "GC_SuperWeaponsGeneral": {"ParticleCannon_Fire_Particle 1 - Grandma":
                               "particle cannon: " + _STOPPED + "; its startup also sets a 30-minute countdown"},
    "GC_LaserGeneral": {n: "his cannons are switched off from the start until 20:45-22:15 (PC_Cannon timers), so they "
                           "charge only after the truce; his first scripted shot is about 12 minutes after it"
                        for n in [f"PC_{i}" for i in range(10)] + [f"BPC_{i}" for i in range(10)]
                        + [f"BPC_{i} C" for i in range(10)]},
}
# (map, named object, power) whose countdown a script stops at the very start, as the reasons above say
STOPPED_AT_START = [("GC_TankGeneral", "Nuke Missile", "SuperweaponNeutronMissile"),
                    ("GC_Stealth", "GLA_BASE_2 - ScudStorm", "SuperweaponScudStorm"),
                    ("GC_SuperWeaponsGeneral", "ParticleCannon1", "SuperweaponAdvParticleUplinkCannon")]


def calls(s, name):
    return [values(a) for a in s.actions if a.name == name]


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class PatchTruceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import patch_money, patch_truce
        cls.pt = patch_truce
        cls.money, cls.out = {}, {}
        for path in patch_money.MAPS:
            cls.money[path] = patch_money.patch_map(path, mapfile.decompress_map(bigfile.read_file(CHAOS_GIB, path)))
            cls.out[path] = patch_truce.patch_truce(path, cls.money[path])

    def test_covers_all_maps(self):
        self.assertEqual(sorted(p.split("\\")[1] for p in self.pt.ENEMIES), sorted(ENEMIES))
        self.assertEqual(self.pt.TRUCE_SECONDS, 1200)

    def test_static_hostile_sides(self):
        self.assertEqual(self.pt.STATIC["maps\\GC_ChinaBoss\\GC_ChinaBoss.map"], ["PlyrLedgeArtillery"])
        townes = mapfile.side_names(self.money["maps\\GC_LaserGeneral\\GC_LaserGeneral.map"])
        self.assertEqual(sorted(self.pt.STATIC["maps\\GC_LaserGeneral\\GC_LaserGeneral.map"]),
                         sorted(s for s in townes if s.startswith("Turrets")))

    def test_truce_scripts_first(self):
        for path, buf in self.out.items():
            start, keep, end = mapfile.iter_scripts(buf)[:3]
            with self.subTest(map=path):
                self.assertEqual([s.name for s in (start, keep, end)],
                                 ["PRIV Truce Start", "PRIV Truce Keep", "PRIV Truce End"])
                self.assertEqual([(s.oneshot, s.delay) for s in (start, keep, end)], [(1, 0), (0, 0), (1, 0)])
                self.assertEqual([[c.name for c in cl] for cl in start.conditions], [["CONDITION_TRUE"]])
                self.assertEqual([[c.name for c in cl] for cl in keep.conditions], [["CONDITION_TRUE"]])
                self.assertEqual([[(c.name, values(c)) for c in cl] for cl in end.conditions],
                                 [[("TIMER_EXPIRED", ["PRIV Truce"])]])
                self.assertEqual(calls(start, "SET_MILLISECOND_TIMER"), [["PRIV Truce", 1200.0]])
                self.assertEqual([(a.name, values(a)) for a in end.actions[:2]],
                                 [("DISABLE_SCRIPT", ["PRIV Truce Keep"]), ("DISABLE_SCRIPT", ["PRIV Truce Keep Late"])])

    def test_keep_late_runs_after_every_enabler(self):
        # Inside one frame the engine runs every side's scripts, then lets the AI order units. An enemy script that
        # switches production back on after Keep would open that frame to the AI, and a unit ordered then is
        # finished whatever happens later (factories only check when the order is placed). Keep Late re-blocks
        # production after every script that can switch it on.
        for path, buf in self.out.items():
            scripts = mapfile.iter_scripts(buf)
            order = mapfile.execution_order(scripts)
            late = [s for s in order if s.name == "PRIV Truce Keep Late"]
            keep = scripts[1]
            with self.subTest(map=path):
                self.assertEqual(len(late), 1)
                self.assertIs(order[-1], late[0])  # the last script the engine runs each frame
                self.assertEqual((late[0].oneshot, late[0].delay), (0, 0))
                self.assertEqual([(a.name, values(a)) for a in late[0].actions],
                                 [(a.name, values(a)) for a in keep.actions])
                enemies = [[e] for e in self.pt.ENEMIES[path]]
                after = [s.name for s in order[order.index(late[0]) + 1:]
                         if any(v in enemies for v in calls(s, "PLAYER_ENABLE_UNIT_CONSTRUCTION")
                                + [values(a) for a in s.else_actions if a.name == "PLAYER_ENABLE_UNIT_CONSTRUCTION"])]
                self.assertEqual(after, [])

    def test_enemies_neutral_then_enemy(self):
        for path, buf in self.out.items():
            start, keep, end = mapfile.iter_scripts(buf)[:3]
            enemies = ENEMIES[path.split("\\")[1]]
            hostile = enemies + self.pt.STATIC.get(path, [])
            me = "<Local Player>" if "LaserGeneral" in path else "ThePlayer"
            both = lambda rel: sorted([[e, me, rel] for e in hostile] + [[me, e, rel] for e in hostile])
            with self.subTest(map=path):
                self.assertEqual(sorted(calls(start, "PLAYER_RELATES_PLAYER")), both(1))
                self.assertEqual(sorted(calls(keep, "PLAYER_RELATES_PLAYER")), both(1))
                self.assertEqual(sorted(calls(end, "PLAYER_RELATES_PLAYER")), both(0))
                self.assertEqual(sorted(calls(keep, "PLAYER_DISABLE_UNIT_CONSTRUCTION")), [[e] for e in sorted(enemies)])
                if not any(k in path for k in ("ChinaBoss", "DemolitionGeneral")):
                    self.assertEqual(sorted(calls(end, "PLAYER_ENABLE_UNIT_CONSTRUCTION")), [[e] for e in sorted(enemies)])

    def test_held_scripts_off_and_reenabled(self):
        for path, buf in self.out.items():
            before = {(s.side, s.name): s for s in mapfile.iter_scripts(self.money[path])}
            after = mapfile.iter_scripts(buf)
            end = after[2]
            releases = [s for s in after if s.name.startswith("PRIV Truce Recharge")]
            enabled = [n for n in (v[0] for s in [end] + releases for v in calls(s, "ENABLE_SCRIPT"))
                       if not n.startswith("PRIV ")]
            held = self.pt.HOLD[path]
            with self.subTest(map=path):
                self.assertTrue(held)
                self.assertEqual(sorted(enabled), sorted(n for _side, n in held))
                for side, name in held:
                    self.assertEqual(before[(side, name)].active, 1, name)
                    self.assertEqual([s.active for s in after if (s.side, s.name) == (side, name)], [0], name)
                changed = {(s.side, s.name) for s in after[3:]
                           if not s.name.startswith("PRIV ") and s.active != before[(s.side, s.name)].active}
                self.assertEqual(changed, set(held))

    def test_no_leak(self):
        # No script that can run before the truce ends may switch a held script back on.
        for path, buf in self.out.items():
            held = {n for _side, n in self.pt.HOLD[path]}
            for s in early_scripts(buf):
                if s.name.startswith("PRIV Truce"):
                    continue
                for a in s.actions + s.else_actions:
                    if a.name == "ENABLE_SCRIPT":
                        with self.subTest(map=path, script=s.name):
                            self.assertNotIn(values(a)[0], held)

    def test_no_early_fire(self):
        for path, buf in self.out.items():
            allow = ALLOW_EARLY.get(path.split("\\")[1], {})
            left = sorted({(side, name, act) for side, name, act in early_fire(buf) if name not in allow})
            self.assertEqual(left, [], path)

    def test_held_names_unique(self):
        # ENABLE_SCRIPT finds a script by name only, so a held name must exist once in the whole map
        for path, buf in self.money.items():
            names = [s.name for s in mapfile.iter_scripts(buf)]
            for _side, name in self.pt.HOLD[path]:
                self.assertEqual(names.count(name), 1, f"{path}: {name}")

    def test_shifted_timers(self):
        for path, ops in self.pt.SHIFT.items():
            before = {(s.side, s.name): s for s in mapfile.iter_scripts(self.money[path])}
            after = {(s.side, s.name): s for s in mapfile.iter_scripts(self.out[path])}
            for side, name, idx in ops:
                b, a = before[(side, name)].actions[idx], after[(side, name)].actions[idx]
                reals_b = [p.real_value for p in b.params if p.ptype == 1]
                reals_a = [p.real_value for p in a.params if p.ptype == 1]
                self.assertTrue(reals_b, name)
                self.assertEqual(reals_a, [r + 1200.0 for r in reals_b], name)

    def test_start_safety_not_held(self):
        # Alexander's 'Arty01' protects the start of the map; it is not an attack clock
        held = {n for _s, n in self.pt.HOLD["maps\\GC_SuperWeaponsGeneral\\GC_SuperWeaponsGeneral.map"]}
        self.assertNotIn("Arty01", held)

    def test_production_left_to_map(self):
        # Only Juhziz switches production back on with his own (held, so shifted) clock; End does it elsewhere.
        # Leang's own switch ('T 50 - START PRODUCTION') is a once-script that can fire during the truce, and
        # the engine lets an AI build units by default, so End has to switch his production back on.
        for path, buf in self.out.items():
            end = mapfile.iter_scripts(buf)[2]
            got = bool(calls(end, "PLAYER_ENABLE_UNIT_CONSTRUCTION"))
            self.assertEqual(got, "DemolitionGeneral" not in path, path)

    def test_production_restart_is_late(self):
        # Where End leaves production to the map, an enabling script that runs during the truce would be undone by
        # Keep and never run again, so every enabler must be unable to run before 20:00, and one must exist.
        for path in self.pt.PRODUCTION_BY_MAP:
            buf = self.out[path]
            early = {(s.side, s.name) for s in early_scripts(buf)}
            for enemy in self.pt.ENEMIES[path]:
                enablers = [s for s in mapfile.iter_scripts(buf)[3:]
                            if [enemy] in calls(s, "PLAYER_ENABLE_UNIT_CONSTRUCTION")]
                with self.subTest(map=path, enemy=enemy):
                    self.assertTrue(enablers)
                    self.assertEqual([s.name for s in enablers if (s.side, s.name) in early], [])

    def test_leang_tech_center_shortcut_held(self):
        # On Hard, owning a Strategy Center/Propaganda Center/Palace jumps Leang to his production phase
        held = {n for _s, n in self.pt.HOLD["maps\\GC_ChinaBoss\\GC_ChinaBoss.map"]}
        self.assertIn("T 50 - START PRODUCTION (H)", held)

    def test_no_early_superweapon_countdown(self):
        # Kwai's nuke silo starts charging when you own a superweapon or park $15k near his base; during the truce
        # that charge would let 'Fire Nuke Escalation' hit you before 20:00.
        for path, buf in self.out.items():
            starts = [(s.name, values(a)) for s in early_scripts(buf) for a in s.actions + s.else_actions
                      if a.name == "NAMED_START_SPECIAL_POWER_COUNTDOWN"]
            self.assertEqual(starts, [], path)

    def test_allow_list_entries_are_early(self):
        # Keeps ALLOW_EARLY honest: an entry whose script can no longer fire early must be removed.
        for path, buf in self.out.items():
            fired = {name for _side, name, _act in early_fire(buf)}
            for name in ALLOW_EARLY.get(path.split("\\")[1], {}):
                with self.subTest(map=path, script=name):
                    self.assertIn(name, fired)

    def test_counters_need_a_setter(self):
        # A COUNTER clause that is false at 0 only counts once a script that can run early changes that counter.
        leang = {s.name for s in early_scripts(self.out["maps\\GC_ChinaBoss\\GC_ChinaBoss.map"])}
        self.assertNotIn("T 50 - START PRODUCTION (E)", leang)  # 'Interest ticker' only moves after held setup
        granger = {s.name for s in early_scripts(self.out["maps\\GC_AirGeneral\\GC_AirGeneral.map"])}
        self.assertNotIn("GEN - A10 Timer", granger)  # waits for the held 'Escalation' counter

    def test_no_lost_build_orders(self):
        # BUILD_TEAM while the owner's production is off is dropped, not queued (AIPlayer::buildSpecificAITeam), so a
        # once-script that orders an enemy team during the truce loses that team for the whole game.
        for path, buf in self.out.items():
            owners = mapfile.team_owners(buf)
            enemies = set(self.pt.ENEMIES[path])
            lost = sorted({s.name for s in early_scripts(buf) if s.oneshot
                           for a in s.actions + s.else_actions
                           if a.name == "BUILD_TEAM" and owners.get(values(a)[0]) in enemies})
            self.assertEqual(lost, [], path)

    def test_townes_cannons_off_during_truce(self):
        # Chaos powers Townes's three particle cannons down at the start and up after its PC_Cannon timers; the
        # startup scripts stay live (cannons uncharged during the truce) and only their timers move 20 minutes.
        path = "maps\\GC_LaserGeneral\\GC_LaserGeneral.map"
        held = {n for _s, n in self.pt.HOLD[path]}
        shifted = {(n, i) for _s, n, i in self.pt.SHIFT[path]}
        for name in ("Start_Cannons_Timer", "Start_Cannons_Timer C"):
            self.assertNotIn(name, held)
            self.assertEqual({i for n, i in shifted if n == name}, {6, 7, 8}, name)

    def test_juhziz_build_clock_follows_intro(self):
        path = "maps\\GC_DemolitionGeneral\\GC_DemolitionGeneral.map"
        name = "IF INTRO_DONE is TRUE set TIMER to activate AIOpponent"
        self.assertNotIn(name, {n for _s, n in self.pt.HOLD[path]})
        s = next(s for s in mapfile.iter_scripts(self.out[path]) if s.name == name)
        self.assertEqual((s.active, s.actions[0].name, values(s.actions[0])),
                         (1, "SET_MILLISECOND_TIMER", ["AI Set to Build", 1290.0]))

    def test_timers_of_20_minutes_cannot_expire_early(self):
        # A timer that every early setter starts at >= 20 minutes cannot expire before the truce ends
        townes = {s.name for s in early_scripts(self.out["maps\\GC_LaserGeneral\\GC_LaserGeneral.map"])}
        self.assertIn("Start_Cannons_Timer", townes)
        self.assertNotIn("Set Cannon Fire 2", townes)
        juhziz = {s.name for s in early_scripts(self.out["maps\\GC_DemolitionGeneral\\GC_DemolitionGeneral.map"])}
        self.assertNotIn("Set AI to Build structures and units", juhziz)

    def test_fire_actions_cover_command_buttons(self):
        # Superweapons fired through a command button aimed at the nearest object of a type, or at a named object
        from tests import reach
        for name in ("TEAM_ALL_USE_COMMANDBUTTON_ON_NEAREST_OBJECTTYPE", "TEAM_USE_COMMANDBUTTON_ABILITY_ON_NAMED",
                     "NAMED_USE_COMMANDBUTTON_ABILITY_ON_NAMED", "SKIRMISH_FIRE_SPECIAL_POWER_AT_MOST_COST"):
            self.assertTrue(any(k in name for k in reach.FIRE), name)

    @unittest.skipUnless(HAVE_CHAOS_INI, "Chaos INI archive not installed")
    def test_powers_wait_a_full_charge_after_truce(self):
        for path, buf, s, power, at, reload in self._charged_shots():
            allow = ALLOW_CHARGED.get(path.split("\\")[1], {})
            if s.name not in allow:
                with self.subTest(map=path, script=s.name, power=power):
                    self.assertGreaterEqual(at, 1200 + reload, f"fires {at - 1200:.0f}s after the truce")

    @unittest.skipUnless(HAVE_CHAOS_INI, "Chaos INI archive not installed")
    def test_allow_charged_entries_are_needed(self):
        # Keeps ALLOW_CHARGED honest: every entry must name a shot that would otherwise come too soon.
        early = {(path.split("\\")[1], s.name) for path, _buf, s, _p, at, reload in self._charged_shots()
                 if at < 1200 + reload}
        for short, names in ALLOW_CHARGED.items():
            for name in names:
                self.assertIn((short, name), early)

    def _charged_shots(self):
        """(path, buf, script, power, earliest second, reload seconds) for every charge-gated shot from 20:00 on."""
        ini = chaos_ini_text()
        buttons = {n: dict(fields(b)).get("SpecialPower") for n, b in blocks(ini, "CommandButton").items()}
        reloads = {n: float(dict(fields(b)).get("ReloadTime", "0")) / 1000 for n, b in blocks(ini, "SpecialPower").items()}
        out = []
        for path, buf in self.out.items():
            scripts, times = script_times(buf)
            for i, at in times.items():
                if at >= 1200:
                    for _action, power in charged_shots(scripts[i], {b: p for b, p in buttons.items() if p}):
                        out.append((path, buf, scripts[i], power, at, reloads[power]))
        return out

    def test_countdowns_stopped_at_start(self):
        # The ALLOW_CHARGED reasons rely on these countdowns being stopped by a script that runs at the very start;
        # test_no_early_superweapon_countdown keeps them from being started again before 20:00.
        for short, obj, power in STOPPED_AT_START:
            path = f"maps\\{short}\\{short}.map"
            scripts, times = script_times(self.out[path])
            stops = [i for i, t in times.items() if t == 0 and any(
                a.name == "NAMED_STOP_SPECIAL_POWER_COUNTDOWN" and values(a) == [obj, power] for a in scripts[i].actions)]
            self.assertTrue(stops, f"{short}: {obj}")

    def test_recharge_scripts(self):
        # A delayed script is switched on by 'PRIV Truce Recharge <s>' (off at the start, fires once when the timer
        # that End starts runs out) instead of by End itself.
        for path, buf in self.out.items():
            scripts = mapfile.iter_scripts(buf)
            end = scripts[2]
            delays = {}
            for side, name, seconds in self.pt.RECHARGE.get(path, []):
                self.assertIn((side, name), self.pt.HOLD[path])
                delays.setdefault(seconds, []).append(name)
            with self.subTest(map=path):
                enabled = [v[0] for v in calls(end, "ENABLE_SCRIPT")]
                timers = {v[0]: v[1] for v in calls(end, "SET_MILLISECOND_TIMER")}
                releases = {s.name: s for s in scripts if s.name.startswith("PRIV Truce Recharge")}
                self.assertEqual(sorted(releases), sorted(f"PRIV Truce Recharge {d}" for d in delays))
                for seconds, names in delays.items():
                    r = releases[f"PRIV Truce Recharge {seconds}"]
                    self.assertEqual(timers[r.name], float(seconds))
                    self.assertIn(r.name, enabled)
                    self.assertEqual((r.active, r.oneshot, r.subroutine), (0, 1, 0))
                    self.assertEqual([[(c.name, values(c)) for c in cl] for cl in r.conditions],
                                     [[("TIMER_EXPIRED", [r.name])]])
                    self.assertEqual(sorted(v[0] for v in calls(r, "ENABLE_SCRIPT")), sorted(names))
                    for name in names:
                        self.assertNotIn(name, enabled)

    def test_recharge_times(self):
        # one Chaos charge time for fire-when-ready scripts; Juhziz's Karl Gerat adds 60s to its own 241s+10s wait
        for short, side, name, seconds in [
                ("GC_ChemGeneral", "SkirmishGLA", "GLA Fire SCUD Storm AI (E)", 300),
                ("GC_ChemGeneral", "SkirmishGLA", "GLA Fire SCUD Storm AI (NH)", 300),
                ("GC_DemolitionGeneral", "AIOpponent", "GLA Fire SCUD Storm AI (E)", 300),
                ("GC_DemolitionGeneral", "AIOpponent", "Karl - Timer INIT", 60),
                ("GC_TankGeneral", "AIOpponent", "TankGen_Carpet Bomb_AI", 180),
                ("GC_TankGeneral", "AIOpponent", "TankGen_EMP Pulse_AI", 360),
                ("GC_SuperWeaponsGeneral", "AIOpponent", "A10-Attack_1_Initialize", 240),
                ("GC_ChinaBoss", "PlyrBossGeneral", "Artillery Barrage", 300),
                ("GC_AirGeneral", "AirGen_Grainger", "USA Particle Cannon AI", 240)]:
            self.assertIn((side, name, seconds), self.pt.RECHARGE[f"maps\\{short}\\{short}.map"])

    def test_keep_every_frame(self):
        for path, buf in self.out.items():
            self.assertEqual(mapfile.iter_scripts(buf)[1].delay, 0, path)

    def test_money_kept(self):
        for path, buf in self.out.items():
            before = sorted((s.name, target_of(self.money[path], a), a.name, a.params[1].int_value)
                            for s, a in money_actions(self.money[path]))
            after = sorted((s.name, target_of(buf, a), a.name, a.params[1].int_value) for s, a in money_actions(buf))
            self.assertEqual(after, before, path)
            self.assertTrue(any(t in HUMANS for _n, t, _a, _v in after))

    def test_rejects_already_patched(self):
        for path, buf in self.out.items():
            with self.subTest(map=path), self.assertRaises(self.pt.TruceMismatch):
                self.pt.patch_truce(path, buf)


if __name__ == "__main__":
    unittest.main()
