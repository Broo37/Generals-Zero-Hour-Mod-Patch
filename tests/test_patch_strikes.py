"""Superweapon rule and general's powers aimed at shield buildings (tools/patch_strikes.py), on the maps as built."""
import math
import re
import unittest

from tests.paths import CHAOS_GIB, HAVE_CHAOS, HAVE_CHAOS_INI
from tests.reach import FIRE as FIRE_KINDS, script_times
from tests.test_mapwrite import summary, values
from tools import bigfile, mapfile
from tools.base_spots import enemy_points

LT, EQ, GE = 0, 2, 3
FIRE = ("SKIRMISH_FIRE_SPECIAL_POWER_AT_MOST_COST", "NAMED_FIRE_SPECIAL_POWER_AT_WAYPOINT",
        "TEAM_ALL_USE_COMMANDBUTTON_ON_NEAREST_OBJECTTYPE", "NAMED_USE_COMMANDBUTTON_ABILITY_AT_WAYPOINT")


def conds(s):
    return [[(c.name, values(c)) for c in cl] for cl in s.conditions]


def calls(s):
    return [(a.name, values(a)) for a in s.actions]


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class PatchStrikesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import patch_money, patch_strikes, patch_truce
        from tools import markers, warn
        cls.ps, cls.pt, cls.w, cls.mk = patch_strikes, patch_truce, warn, markers
        cls.truce, cls.out = {}, {}
        for path in patch_money.MAPS:
            money = patch_money.patch_map(path, mapfile.decompress_map(bigfile.read_file(CHAOS_GIB, path)))
            cls.truce[path] = patch_truce.patch_truce(path, money)
            cls.out[path] = patch_strikes.patch_strikes(path, cls.truce[path])
        cls._scripts, cls._entries = {}, {}  # parsed once: the built maps never change after this

    def scripts(self, path):
        """The built map's scripts (read-only: every test shares them)."""
        if path not in self._scripts:
            self._scripts[path] = mapfile.iter_scripts(self.out[path])
        return self._scripts[path]

    def find(self, path, side, name):
        found = [s for s in self.scripts(path) if (s.side, s.name) == (side, name)]
        self.assertEqual(len(found), 1, f"{path}: {side} / {name}")
        return found[0]

    def by_name(self, path):
        return {s.name: s for s in self.scripts(path) if s.name.startswith("PRIV ")}

    # ---------------------------------------------------------------- superweapons

    def test_every_superweapon_map_has_groups(self):
        self.assertEqual(sorted(p.split("\\")[1] for p in self.ps.GROUPS),
                         sorted(["GC_ChemGeneral", "GC_NukeGeneral", "GC_DemolitionGeneral", "GC_TankGeneral",
                                 "GC_Stealth", "GC_LaserGeneral", "GC_SuperWeaponsGeneral", "GC_ChinaBoss",
                                 "GC_AirGeneral"]))

    def test_retired_scripts_can_never_run(self):
        for path, groups in self.ps.GROUPS.items():
            scripts, times = script_times(self.out[path])
            for g in groups:
                for name in g.retire:
                    with self.subTest(map=path, script=name):
                        s = self.find(path, g.side, name)
                        # a never-true condition runs the ELSE branch: only passing on within the retired set
                        # (Townes's cannon chain) or a timer reset is allowed there
                        for a in s.else_actions:
                            self.assertTrue(a.name in ("SET_MILLISECOND_TIMER", "SET_TIMER") or
                                            (a.name == "CALL_SUBROUTINE" and values(a)[0] in g.retire), a.name)
                        for cl in conds(s):
                            self.assertIn(("COUNTER", [self.ps.RETIRED, EQ, 1]), cl)
                        idx = [i for i, x in enumerate(scripts) if (x.side, x.name) == (g.side, name)][0]
                        self.assertNotIn(idx, times)

    def owned(self, g):
        return [self.w.owned(src, g.side) for src in g.sources]

    def test_wait_scripts(self):
        for path, groups in self.ps.GROUPS.items():
            by = self.by_name(path)
            for g in groups:
                key = self.ps.sw_key(g)
                for name, flags, (lo, hi) in self.ps.wait_scripts(g):
                    with self.subTest(map=path, script=name):
                        w = by[name]
                        self.assertEqual((w.active, w.oneshot, w.subroutine), (1, 1, 0))
                        self.assertEqual(tuple(self.out[path][w.active_offset + 2:w.active_offset + 5]), flags)
                        self.assertEqual(conds(w), [[("TIMER_EXPIRED", [self.pt.TIMER])] + o for o in self.owned(g)])
                        acts = calls(w)
                        self.assertEqual(acts[0], ("SET_RANDOM_MSEC_TIMER", [self.ps.delay(g), lo, hi]))
                        self.assertEqual(acts[1], ("DISPLAY_COUNTDOWN_TIMER", [self.ps.delay(g),
                                                                               self.mk.long_clock_label(key)]))
                        self.assertEqual(sorted(acts[2:]), sorted(("ENABLE_SCRIPT", [n]) for n in
                                                                  self.ps.warn_scripts(g) + [self.ps.lost_script(g)]))
                        self.assertGreaterEqual(lo, 1650.0)

    def test_lost_group_hides_long_clock(self):
        # final review 2026-11-27: with every building of a group gone, the long clock ran to 0:00 and flashed there
        # (no warning can run without a building); now it goes away and the group waits for a rebuild
        for path, groups in self.ps.GROUPS.items():
            by = self.by_name(path)
            for g in groups:
                with self.subTest(map=path, group=g.key):
                    types = self.ps.group_templates(path, self.out[path], g)
                    self.assertTrue(types)
                    s = by[self.ps.lost_script(g)]
                    self.assertEqual((s.active, s.oneshot), (0, 1))
                    n = self.w.names(self.ps.sw_key(g))
                    self.assertEqual(conds(s), [[("COUNTER", [n["pending"], EQ, 0])]
                                                + [("PLAYER_HAS_OBJECT_COMPARISON", [g.side, LT, 1, t]) for t in types]])
                    acts = calls(s)
                    self.assertIn(("HIDE_COUNTDOWN_TIMER", [self.ps.delay(g)]), acts)
                    for w, _f, _r in self.ps.wait_scripts(g):
                        self.assertIn(("ENABLE_SCRIPT", [w]), acts)
                    for w in self.ps.warn_scripts(g):
                        self.assertIn(("DISABLE_SCRIPT", [w]), acts)

    def test_warn_base_rotates_base_spots(self):
        for path, groups in self.ps.GROUPS.items():
            by = self.by_name(path)
            spots = self.ps.base_spots(path, self.out[path])
            for g in groups:
                key = self.ps.sw_key(g)
                n = self.w.names(key)
                for k in range(4):
                    with self.subTest(map=path, group=g.key, spot=k):
                        s = by[self.w.warn_name(key, f"Base {k}")]
                        self.assertEqual((s.active, s.oneshot), (0, 1))
                        head = [("SKIRMISH_SPECIAL_POWER_READY", [g.side, g.power]), ("TIMER_EXPIRED", [self.ps.delay(g)]),
                                ("COUNTER", [n["pending"], EQ, 0]), ("COUNTER", [self.ps.strikes(g), LT, 2]),
                                ("COUNTER", [self.ps.BASE_TURN, EQ, k])]
                        self.assertEqual(conds(s), [head + o for o in self.owned(g)])
                        acts = calls(s)
                        self.assertEqual(acts[0], ("HIDE_COUNTDOWN_TIMER", [self.ps.delay(g)]))
                        spawn = acts[1]
                        self.assertEqual(spawn[0], "UNIT_SPAWN_NAMED_LOCATION_ORIENTATION")
                        self.assertEqual(spawn[1][:3], [n["marker"], self.mk.marker_type(self.ps.sw_diameter(g)), "team"])
                        x, y, z = s.actions[1].params[3].coord
                        self.assertAlmostEqual(x, spots[k][0], places=1)
                        self.assertAlmostEqual(y, spots[k][1], places=1)
                        self.assertAlmostEqual(z, mapfile.heightmap(self.out[path]).height_at(x, y), places=2)
                        self.assertIn(("SET_COUNTER", [self.ps.BASE_TURN, (k + 1) % 4]), acts)
                        self.assertIn(("SET_COUNTER", [n["pending"], 1]), acts)
                        self.assertIn(("SHOW_MILITARY_CAPTION", [self.mk.caption_label(key, "base"), 8000]), acts)
                        enabled = {v[0] for a, v in acts if a == "ENABLE_SCRIPT"}
                        self.assertEqual(enabled, set(self.ps.fire_names(g, "Base")) | {n["cancel_script"]})

    def test_warn_far_rotates_far_spots(self):
        for path, groups in self.ps.GROUPS.items():
            by = self.by_name(path)
            for g in groups:
                key = self.ps.sw_key(g)
                n = self.w.names(key)
                for k, spot in enumerate(g.spots):
                    with self.subTest(map=path, group=g.key, spot=spot):
                        s = by[self.w.warn_name(key, f"Far {k}")]
                        head = [("SKIRMISH_SPECIAL_POWER_READY", [g.side, g.power]), ("TIMER_EXPIRED", [self.ps.delay(g)]),
                                ("COUNTER", [n["pending"], EQ, 0]), ("COUNTER", [self.ps.strikes(g), GE, 2]),
                                ("COUNTER", [self.ps.turn(g), EQ, k])]
                        self.assertEqual(conds(s), [head + o for o in self.owned(g)])
                        acts = calls(s)
                        self.assertEqual(acts[1], ("CREATE_NAMED_ON_TEAM_AT_WAYPOINT",
                                                   [n["marker"], self.mk.marker_type(self.ps.sw_diameter(g)), "team", spot]))
                        self.assertIn(("SET_COUNTER", [self.ps.turn(g), (k + 1) % len(g.spots)]), acts)
                        self.assertIn(("SET_COUNTER", [n["pending"], 2]), acts)
                        self.assertIn(("SHOW_MILITARY_CAPTION", [self.mk.caption_label(key, "far"), 8000]), acts)

    def test_fire_at_marker_per_source(self):
        for path, groups in self.ps.GROUPS.items():
            by = self.by_name(path)
            for g in groups:
                key = self.ps.sw_key(g)
                n = self.w.names(key)
                waits = [("ENABLE_SCRIPT", [w]) for w, _f, _r in self.ps.wait_scripts(g)]
                for variant, value in (("Base", 1), ("Far", 2)):
                    names = self.ps.fire_names(g, variant)
                    self.assertEqual(len(names), len(g.sources))
                    for name, src in zip(names, g.sources):
                        with self.subTest(map=path, script=name):
                            s = by[name]
                            self.assertEqual(conds(s), [[("TIMER_EXPIRED", [n["launch"]]),
                                                         ("COUNTER", [n["pending"], EQ, value])] + self.w.owned(src, g.side)])
                            acts = calls(s)
                            if src.kind == "named":
                                self.assertEqual(acts[0], ("NAMED_FIRE_SPECIAL_POWER_AT_NAMED", [src.name, g.power, n["marker"]]))
                            else:
                                self.assertEqual(acts[0], ("TEAM_USE_COMMANDBUTTON_ABILITY_ON_NAMED",
                                                           [src.team, g.button, n["marker"]]))
                            self.assertEqual(sorted(acts[-len(waits):]), sorted(waits))
                            self.assertEqual(("INCREMENT_COUNTER", [1, self.ps.strikes(g)]) in acts, variant == "Base")

    def test_strikes_wait_after_truce(self):
        for path, groups in self.ps.GROUPS.items():
            scripts, times = script_times(self.out[path])
            index = {s.name: i for i, s in enumerate(scripts)}
            for g in groups:
                first = 1200 + min(lo for _n, _f, (lo, _hi) in self.ps.wait_scripts(g)) + 30
                for name in self.ps.fire_names(g, "Base") + self.ps.fire_names(g, "Far"):
                    with self.subTest(map=path, script=name):
                        self.assertGreaterEqual(times[index[name]], first)
                        self.assertGreaterEqual(times[index[name]], 1200 + 1680)

    def test_fire_30s_after_warn(self):
        for path, groups in self.ps.GROUPS.items():
            scripts, times = script_times(self.out[path])
            index = {s.name: i for i, s in enumerate(scripts)}
            for g in groups:
                warned = min(times[index[w]] for w in self.ps.warn_scripts(g))
                for name in self.ps.fire_names(g, "Base") + self.ps.fire_names(g, "Far"):
                    with self.subTest(map=path, script=name):
                        self.assertGreaterEqual(times[index[name]], warned + 30)

    def test_clear_and_cancel(self):
        for path, groups in self.ps.GROUPS.items():
            by = self.by_name(path)
            for g in groups:
                n = self.w.names(self.ps.sw_key(g))
                with self.subTest(map=path, group=g.key):
                    self.assertEqual(calls(by[n["clear_script"]]), [("NAMED_DELETE", [n["marker"]])])
                    cancel = calls(by[n["cancel_script"]])
                    self.assertEqual(cancel[0], ("NAMED_DELETE", [n["marker"]]))
                    for w, _f, _r in self.ps.wait_scripts(g):
                        self.assertIn(("ENABLE_SCRIPT", [w]), cancel)

    def test_unique_names_per_strike(self):
        # Review Focus 1: two strikes pending at once keep their own marker, timers and clock
        for path in self.out:
            with self.subTest(map=path):
                keys = [self.ps.sw_key(g) for g in self.ps.GROUPS.get(path, [])]
                self.assertEqual(len(keys), len(set(keys)))
                spawned = {values(a)[0] for s in self.scripts(path) for a in s.actions
                           if a.name in ("UNIT_SPAWN_NAMED_LOCATION_ORIENTATION", "CREATE_NAMED_ON_TEAM_AT_WAYPOINT")}
                for k in keys:
                    self.assertIn(self.w.names(k)["marker"], spawned)
                names = [s.name for s in self.scripts(path) if s.name.startswith("PRIV ")]
                self.assertEqual(len(names), len(set(names)))

    def test_spot_marks_at_map_start(self):
        # addendum 2026-11-27: every spot a warned strike can hit is marked all game, from the start
        for path in self.out:
            with self.subTest(map=path):
                marks = self.ps.spot_marks(path, self.out[path])
                base = self.ps.base_spots(path, self.out[path])
                far = list(dict.fromkeys(wp for g in self.ps.GROUPS.get(path, []) for wp in g.spots))
                self.assertEqual([n for n, _s in marks], [f"PRIV Spot Base {k}" for k in range(4)] +
                                 [f"PRIV Spot Far {k}" for k in range(len(far))])
                s = self.by_name(path)[self.ps.SPOTS_SCRIPT]
                self.assertEqual((s.active, s.oneshot), (1, 1))
                self.assertEqual(conds(s), [[("CONDITION_TRUE", [])]])
                self.assertEqual(len(s.actions), len(marks))
                hm = mapfile.heightmap(self.out[path])
                for k, (x, y) in enumerate(base):
                    a = s.actions[k]
                    self.assertEqual((a.name, values(a)[:3]), ("UNIT_SPAWN_NAMED_LOCATION_ORIENTATION",
                                                              [f"PRIV Spot Base {k}", self.mk.SPOT_TYPE, "team"]))
                    self.assertAlmostEqual(a.params[3].coord[0], x, places=2)  # the map stores 32-bit floats
                    self.assertAlmostEqual(a.params[3].coord[1], y, places=2)
                    self.assertAlmostEqual(a.params[3].coord[2], hm.height_at(x, y), places=2)
                for k, wp in enumerate(far):
                    self.assertEqual(calls(s)[4 + k], ("CREATE_NAMED_ON_TEAM_AT_WAYPOINT",
                                                      [f"PRIV Spot Far {k}", self.mk.SPOT_TYPE, "team", wp]))

    def test_clocks_switched_on(self):
        for path in self.out:
            s = self.by_name(path)[self.ps.CLOCKS_SCRIPT]
            with self.subTest(map=path):
                self.assertEqual((s.active, s.oneshot), (1, 1))
                self.assertEqual(calls(s), [("ENABLE_COUNTDOWN_TIMER_DISPLAY", [])])

    def test_granger_cannon_group(self):
        path = "maps\\GC_AirGeneral\\GC_AirGeneral.map"
        g, = self.ps.GROUPS[path]
        self.assertEqual((g.side, g.power, g.button), ("AirGen_Grainger", "SuperweaponParticleUplinkCannon",
                                                       "Command_FireParticleUplinkCannon"))
        self.assertEqual(g.sources, (self.w.Source("type", "AirF_AmericaParticleCannonUplink", "teamAirGen_Grainger"),))
        self.assertEqual(set(g.retire), {"USA Fire Particle Cannon", "USA Particle Cannon AI"})
        self.assertEqual(mapfile.team_owners(self.out[path])["teamAirGen_Grainger"], "AirGen_Grainger")

    @unittest.skipUnless(HAVE_CHAOS_INI, "Chaos INI archive not installed")
    def test_ring_size_from_ini(self):
        from tests.ini_blocks import blocks, chaos_ini_text, fields
        sp = blocks(chaos_ini_text(), "SpecialPower")
        for power, radius in self.ps.RADIUS.items():
            with self.subTest(power=power):
                self.assertEqual(float(dict(fields(sp[power]))["RadiusCursorRadius"]), radius)

    @unittest.skipUnless(HAVE_CHAOS_INI, "Chaos INI archive not installed")
    def test_superweapon_rings_cover_the_damage(self):
        # final review 2026-11-27: a ring the size of the targeting circle left most of a superweapon's splash
        # outside it; the ring must cover everywhere the payload can do damage
        from tests.ini_blocks import blocks, chaos_ini_text, fields
        text = chaos_ini_text()
        W, O = blocks(text, "Weapon"), blocks(text, "Object")

        def f(block, key):
            return float(dict(fields(block))[key].split()[0])

        def lines(b):
            return b if isinstance(b, list) else b.splitlines()

        def scud(weapon, missile):
            pts = [tuple(float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", ln.split("=", 1)[1]))
                   for ln in lines(W[weapon]) if ln.strip().startswith("ScatterTarget ")]
            spread = max(math.hypot(x, y) for x, y in pts) * f(W[weapon], "ScatterTargetScalar")
            deaths = [ln.split("=", 1)[1].split()[0] for ln in lines(O[missile]) if ln.strip().startswith("DeathWeapon")]
            return spread + max(max(f(W[d], k) for k in ("PrimaryDamageRadius", "SecondaryDamageRadius")
                                    if k in dict(fields(W[d]))) for d in deaths)

        need = {
            "SuperweaponScudStorm": max(scud("Chem_ScudStormWeapon", "Chem_ScudStormMissile"),
                                        scud("Demo_ScudStormWeapon", "Demo_ScudStormMissile"),
                                        scud("ScudStormWeapon", "ScudStormMissile")),
            "SuperweaponKarlGerat": max(f(W[g], "ScatterRadius") + f(W[s], "SecondaryDamageRadius")
                                        for g, s in (("KarlGeratSuperweaponGun", "KarlGeratShellExplosionWeapon"),
                                                     ("Chem_KarlGeratSuperweaponGun", "Chem_KarlGeratShellExplosionWeapon"))),
            "SuperweaponNeutronMissile": f(W["NeutronMissileWeapon"], "PrimaryDamageRadius"),
            "SuperweaponEarthshaker": f(W["TempleOfGaiaEarthShakerEarthQuakeShakeWeapon"], "PrimaryDamageRadius"),
            # script-fired beams sweep 100 each way along the aim line and 50 sideways (ParticleUplinkCannonUpdate);
            # the beam burns up to 13 x 4.5 around its point
            "SuperweaponLaserUplinkCannon": math.hypot(100, 50) + 13 * 4.5,
            "SuperweaponAdvParticleUplinkCannon": math.hypot(100, 50) + 13 * 4.5,
            "SuperweaponParticleUplinkCannon": math.hypot(100, 50) + 13 * 4.5,
        }
        self.assertGreater(need["SuperweaponScudStorm"], 300)
        for groups in self.ps.GROUPS.values():
            for g in groups:
                with self.subTest(power=g.power):
                    self.assertGreaterEqual(self.ps.sw_diameter(g) / 2, need[g.power])
        # superweapons fired through the power path (Alexander's cannons 2-3 at a captured cannon 1)
        for path in self.ps.POWERS:
            for e in self.entries(path):
                if e.power in need:
                    with self.subTest(map=path, script=e.script):
                        self.assertGreaterEqual(self.ps.power_diameter(e) / 2, need[e.power])

    def test_named_sources_belong_to_the_side(self):
        for path, groups in self.ps.GROUPS.items():
            owners = mapfile.team_owners(self.out[path])
            have = {(e.name, e.side) for e in mapfile.build_lists(self.out[path])}
            have |= {(o.name, owners.get(o.team)) for o in mapfile.placed(self.out[path]) if o.name}
            for g in groups:
                for src in g.sources:
                    if src.kind == "named":
                        self.assertIn((src.name, g.side), have, f"{path}: {src.name}")

    def test_far_spots_away_from_both_bases(self):
        for path, groups in self.ps.GROUPS.items():
            buf = self.out[path]
            wps = mapfile.waypoints(buf)
            start = wps["Player_1_Start"][0]
            enemy = enemy_points(path, buf)
            for g in groups:
                for spot in g.spots:
                    with self.subTest(map=path, spot=spot):
                        self.assertEqual(len(wps.get(spot, [])), 1)  # the engine fires at the first of that name
                        p = wps[spot][0]
                        self.assertGreaterEqual(math.dist(p, start), 900)
                        self.assertGreaterEqual(min(math.dist(p, q) for q in enemy), 200)

    # ---------------------------------------------------------------- general's powers

    def entries(self, path):
        if path not in self._entries:
            self._entries[path] = self.ps.power_entries(path, self.truce[path])
        return self._entries[path]

    def rewritten(self, path, e):
        found = [s for s in self.scripts(path) if (s.side, s.name) == (e.side, e.script)
                 and any(c.name == "COUNTER" and values(c)[0] == self.w.names(e.key)["pending"] for cl in s.conditions for c in cl)]
        self.assertEqual(len(found), 1, f"{path}: {e.side} / {e.script}")
        return found[0]

    def test_no_shield_rule_left(self):
        for path in self.out:
            for s in self.scripts(path):
                for a in s.actions + [c for cl in s.conditions for c in cl]:
                    self.assertNotIn("PRIV Shields", values(a), f"{path}: {s.name}")

    def test_power_scripts_guarded(self):
        # Review Focus 3: a Chaos script looping on a still-ready power can't warn twice, and while one script's warning
        # for a power is pending, no other script firing that power from the same source can start another (the power
        # stays ready during the 30 s; Kassad has 8 sneak-attack scripts on one team)
        for path in self.ps.POWERS:
            entries = self.entries(path)
            for e in entries:
                siblings = [x for x in entries if x.power == e.power and x.sources == e.sources]
                with self.subTest(map=path, script=e.script):
                    s = self.rewritten(path, e)
                    for cl in conds(s):
                        for x in siblings:
                            self.assertIn(("COUNTER", [self.w.names(x.key)["pending"], EQ, 0]), cl)
        kassad = [x for x in self.entries("maps\\GC_Stealth\\GC_Stealth.map") if x.power == "SuperweaponSneakAttack"
                  and x.sources == (self.w.Source("team", "teamAIOpponent", None),)]
        self.assertGreaterEqual(len(kassad), 10)

    def test_power_fire_replaced_by_warning(self):
        for path in self.ps.POWERS:
            for e in self.entries(path):
                with self.subTest(map=path, script=e.script):
                    acts = calls(self.rewritten(path, e))
                    self.assertFalse([n for n, _v in acts if any(k in n for k in FIRE_KINDS)], acts)
                    i = acts.index(("SET_COUNTER", [self.w.names(e.key)["pending"], 1]))
                    warns = self.ps.power_warn_scripts(e)
                    self.assertEqual(acts[i + 1:i + 1 + len(warns)], [("ENABLE_SCRIPT", [w]) for w in warns])

    def test_power_warn_base_rotation(self):
        for path in self.ps.POWERS:
            by = self.by_name(path)
            spots = self.ps.base_spots(path, self.out[path])
            for e in self.entries(path):
                if e.spot is not None:
                    continue
                n = self.w.names(e.key)
                for k in range(4):
                    with self.subTest(map=path, script=e.script, spot=k):
                        s = by[self.w.warn_name(e.key, f"Base {k}")]
                        self.assertEqual((s.active, s.oneshot), (0, 1))
                        self.assertEqual(conds(s), [[("COUNTER", [self.ps.BASE_TURN, EQ, k])]])
                        acts = calls(s)
                        self.assertEqual(acts[0][0], "UNIT_SPAWN_NAMED_LOCATION_ORIENTATION")
                        self.assertEqual(acts[0][1][:3], [n["marker"], self.mk.marker_type(self.ps.power_diameter(e)), "team"])
                        x, y, _z = s.actions[0].params[3].coord
                        self.assertAlmostEqual(x, spots[k][0], places=1)
                        self.assertAlmostEqual(y, spots[k][1], places=1)
                        self.assertIn(("SHOW_MILITARY_CAPTION", [self.mk.caption_label(e.key, "base"), 8000]), acts)
                        self.assertIn(("SET_COUNTER", [self.ps.BASE_TURN, (k + 1) % 4]), acts)
                        others = {w for w in self.ps.power_warn_scripts(e)} - {s.name}
                        self.assertEqual({v[0] for a, v in acts if a == "DISABLE_SCRIPT"}, others)

    def test_fixed_spot_powers(self):
        path = "maps\\GC_SuperWeaponsGeneral\\GC_SuperWeaponsGeneral.map"
        cannon = [o for o in mapfile.placed(self.out[path]) if o.name == "ParticleCannon1"][0]
        fixed = [e for e in self.entries(path) if e.spot is not None]
        self.assertEqual(sorted(e.script for e in fixed), ["ParticleCannon_Fire_Particle 2 (Particle 1 Capture)",
                                                           "ParticleCannon_Fire_Particle 3 (Particle 1 Capture)"])
        by = self.by_name(path)
        for e in fixed:
            s = by[self.w.warn_name(e.key, "Fixed")]
            acts = calls(s)
            x, y, _z = s.actions[0].params[3].coord
            self.assertAlmostEqual(x, cannon.x, places=1)
            self.assertAlmostEqual(y, cannon.y, places=1)
            self.assertIn(("SHOW_MILITARY_CAPTION", [self.mk.caption_label(e.key, "fixed"), 8000]), acts)

    def test_power_fire_at_marker(self):
        for path in self.ps.POWERS:
            by = self.by_name(path)
            for e in self.entries(path):
                n = self.w.names(e.key)
                names = self.ps.power_fire_names(e)
                self.assertEqual(len(names), len(e.sources))
                for name, src in zip(names, e.sources):
                    with self.subTest(map=path, script=name):
                        s = by[name]
                        self.assertEqual(conds(s), [[("TIMER_EXPIRED", [n["launch"]]), ("COUNTER", [n["pending"], GE, 1])]
                                                    + self.w.owned(src, e.side)])
                        acts = calls(s)
                        if src.kind == "named":
                            self.assertEqual(acts[0], ("NAMED_FIRE_SPECIAL_POWER_AT_NAMED", [src.name, e.power, n["marker"]]))
                        else:
                            self.assertEqual(acts[0], ("TEAM_USE_COMMANDBUTTON_ABILITY_ON_NAMED", [src.name, e.button, n["marker"]]))
                        self.assertIn(("SET_MILLISECOND_TIMER", [n["clear"], 60.0]), acts)

    def test_power_teams_and_sources_exist(self):
        for path in self.ps.POWERS:
            owners = mapfile.team_owners(self.out[path])
            named = {o.name for o in mapfile.placed(self.out[path]) if o.name} | \
                    {e.name for e in mapfile.build_lists(self.out[path]) if e.name}
            for e in self.entries(path):
                for src in e.sources:
                    with self.subTest(map=path, script=e.script, source=src.name):
                        if src.kind == "named":
                            self.assertIn(src.name, named)
                        else:
                            self.assertIn(src.name, owners)

    def test_leang_powers_from_named_command_centers(self):
        path = "maps\\GC_ChinaBoss\\GC_ChinaBoss.map"
        got = {e.script: e for e in self.entries(path)}
        self.assertEqual(sorted(got), ["Artillery Barrage", "Badger Strike", "EMP Bomb", "Grinder Mines Fire",
                                       "Shockwave Bombs"])
        for e in got.values():
            self.assertEqual(e.sources, tuple(self.w.Source("named", n, None)
                                              for n in ("ChinaCC1", "ChinaCC2", "ChinaCC3", "commandTank")))

    @unittest.skipUnless(HAVE_CHAOS_INI, "Chaos INI archive not installed")
    def test_dead_powers_have_no_carrier(self):
        # fails if a Chaos update gives one of these powers to something on the map: then it needs a warning
        from tests.ini_blocks import blocks, chaos_ini_text
        objs = blocks(chaos_ini_text(), "Object")

        def powers(t):
            b = objs.get(t)
            text = b if isinstance(b, str) else "\n".join(b or [])
            return set(re.findall(r"SpecialPowerTemplate\s*=\s*(\S+)", text))

        for path, dead in self.ps.DEAD_POWERS.items():
            buf = self.out[path]
            owners = mapfile.team_owners(buf)
            scripts = {(s.side, s.name): s for s in mapfile.iter_scripts(buf)}
            for (side, name), (power, owner, _reason) in dead.items():
                with self.subTest(map=path, script=name):
                    s = scripts[(side, name)]
                    self.assertIn(power, [v[1] for n, v in calls(s) if "FIRE_SPECIAL_POWER" in n])
                    templates = {e.template for e in mapfile.build_lists(buf) if e.side == owner}
                    templates |= {o.template for o in mapfile.placed(buf) if owners.get(o.team) == owner}
                    templates |= {u for t, units in self.team_units(buf).items() if owners.get(t) == owner for u in units}
                    self.assertFalse([t for t in templates if power in powers(t)])

    def team_units(self, buf):
        m = mapfile.MapFile(buf)
        out = {}
        for name, ver, ds, _de in m.chunks(m.body, len(buf)):
            if name != "SidesList":
                continue
            r = mapfile.Reader(buf, ds)
            for _ in range(r.i32()):
                m.read_dict(r)
                for _ in range(r.i32()):
                    r.astr()
                    r.astr()
                    r.p += 21
                    if ver >= 3:
                        r.astr()
                        r.p += 7
            for _ in range(r.i32() if ver >= 2 else 0):
                d = m.read_dict(r)
                out[d.get("teamName", "")] = [v for k, v in d.items() if k.startswith("teamUnitType")]
        return out

    @unittest.skipUnless(HAVE_CHAOS_INI, "Chaos INI archive not installed")
    def test_every_damaging_fire_is_warned(self):
        from tests.ini_blocks import blocks, chaos_ini_text, fields
        cbs = blocks(chaos_ini_text(), "CommandButton")
        button_power = {n: dict(fields(b)).get("SpecialPower") for n, b in cbs.items()}
        for path in self.out:
            scripts, times = script_times(self.out[path])
            allowed = set(self.ps.DEAD_POWERS.get(path, {})) | set(self.ps.CINEMATIC.get(path, {}))
            for i, s in enumerate(scripts):
                if i not in times:
                    continue
                for a in s.actions + s.else_actions:
                    if not any(k in a.name for k in FIRE_KINDS):
                        continue
                    v = values(a)
                    power = (next((button_power.get(x) for x in v if isinstance(x, str) and button_power.get(x)), None)
                             if "COMMANDBUTTON" in a.name else v[1])
                    if not power or power in self.ps.HARMLESS:
                        continue
                    with self.subTest(map=path, script=s.name, power=power):
                        if s.name.startswith("PRIV "):
                            self.assertTrue(" Fire " in s.name and v[-1].startswith("PRIV Mark "), (s.name, v))
                        else:
                            self.assertIn((s.side, s.name), allowed)

    @unittest.skipUnless(HAVE_CHAOS_INI, "Chaos INI archive not installed")
    def test_power_buttons_match_powers(self):
        from tests.ini_blocks import blocks, chaos_ini_text, fields
        buttons = blocks(chaos_ini_text(), "CommandButton")
        for power, button in self.ps.POWER_BUTTONS.items():
            self.assertEqual(dict(fields(buttons[button])).get("SpecialPower"), power, button)
        for path in self.ps.POWERS:
            for e in self.entries(path):
                if any(src.kind != "named" for src in e.sources):
                    self.assertEqual(dict(fields(buttons[e.button])).get("SpecialPower"), e.power, e.script)

    def test_everything_else_unchanged(self):
        for path in self.out:
            touched = {(g.side, n) for g in self.ps.GROUPS.get(path, []) for n in g.retire}
            touched |= {(e.side, e.script) for e in self.entries(path)} if path in self.ps.POWERS else set()
            before = [summary(s) for s in mapfile.iter_scripts(self.truce[path]) if (s.side, s.name) not in touched]
            after = [summary(s) for s in self.scripts(path)
                     if (s.side, s.name) not in touched and not (s.name.startswith("PRIV ") and
                                                                  not s.name.startswith("PRIV Truce"))]
            self.assertEqual(after, before, path)

    def test_rejects_already_patched(self):
        path = next(iter(self.ps.GROUPS))
        with self.assertRaises(self.ps.StrikesMismatch):
            self.ps.patch_strikes(path, self.out[path])


if __name__ == "__main__":
    unittest.main()
