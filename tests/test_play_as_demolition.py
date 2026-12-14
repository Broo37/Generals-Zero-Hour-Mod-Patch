"""Copies of udr's GLA Chaos Stealth missions played as Juhziz, the Demolition General (build_play_as_demolition.py)."""
import collections
import copy
import dataclasses
import os
import shutil
import tempfile
import unittest

import build_lend_lease_fix as lend_lease
import build_play_as_demolition as demo
from build_play_as_demolition import ACCEPTED_CLASHES, COPIES, DEMO, DEMOLITION, NO_FIX, SCIENCES
from tests.paths import HAVE_CHAOS_INI
from tests.test_play_as_tao import calls, factions, script_shape
from tools import mapcopy, mapfile, mapswap, play_as

COMMENT = ("; Play as Demolition (build_play_as_demolition.py): the plain GLA Command Center loses the power that "
           "shares a type with Juhziz's side-bar Terrorist Ambush")
GLA = tuple(f"GLA{n:02d} Chaos Stealth Ver2" for n in range(1, 13))
KASSAD = "FactionGLAStealthGeneral"
# per map, how many strings the swap changes, by kind (pinned from the first green run, 2026-12-14)
EXPECTED_CHANGES = {
    "GLA01 Chaos Stealth Ver2": {"faction": 1, "object": 31, "param": 3, "science": 3, "unlock": 1},
    "GLA02 Chaos Stealth Ver2": {"faction": 1, "object": 25, "team_unit": 1, "param": 3, "science": 2},
    "GLA03 Chaos Stealth Ver2": {"faction": 1, "object": 8, "param": 9, "science": 3, "unlock": 1},
    "GLA04 Chaos Stealth Ver2": {"faction": 1, "object": 17, "param": 3, "science": 2},
    "GLA05 Chaos Stealth Ver2": {"faction": 1, "object": 23, "param": 95, "science": 2},
    "GLA06 Chaos Stealth Ver2": {"faction": 1, "object": 67, "param": 43},
    "GLA07 Chaos Stealth Ver2": {"faction": 1, "object": 30},
    "GLA08 Chaos Stealth Ver2": {"faction": 2, "object": 19, "param": 4, "science": 3},
    "GLA09 Chaos Stealth Ver2": {"faction": 1, "object": 11, "science": 4},
    "GLA10 Chaos Stealth Ver2": {"faction": 1, "object": 48, "param": 44, "science": 6},
    "GLA11 Chaos Stealth Ver2": {"faction": 3, "object": 24, "science": 3, "unlock": 2},
    "GLA12 Chaos Stealth Ver2": {"faction": 1, "object": 11, "team_unit": 15, "param": 62},
}
# the human side of each map (the engine's rule), which is also its first Kassad side
PLAYERS = dict(zip(GLA, ["Player", "Player", "PlyrGLAChooseAGeneral", "PLAYER", "Player", "Player", "PLAYER", "PlyrGLA",
                         "ThePlayer", "ThePlayer", "PlyrGLA", "ThePlayer"]))
# udr's player locks the copies open (option 2): {map: sciences set to Available}
OPENED = {GLA[0]: {"SCIENCE_MarauderTank"}, GLA[2]: {"SCIENCE_MarauderTank"},
          GLA[10]: {"SCIENCE_MarauderTank", "SCIENCE_BlackMarketNuke"}}


def gla_path(name):
    return os.path.join(play_as.MAPS_DIR, name, name + ".map")


def load_gla(name):
    with open(gla_path(name), "rb") as f:
        return mapfile.decompress_map(f.read())


def gla_ini(name):
    return mapcopy.read_map_ini(os.path.join(play_as.MAPS_DIR, name))


def kept_of(src):
    return DEMOLITION.kept_sides.get(src, frozenset())


HAVE_GLA = HAVE_CHAOS_INI and os.path.exists(gla_path(GLA[0]))
SKIP_GLA = "Chaos or udr's GLA Chaos Stealth Ver2 maps not installed"
_CHAOS = []


def chaos():
    if not _CHAOS:
        _CHAOS.append(lend_lease.load_chaos())
    return _CHAOS[0]


def fake_chaos():
    """A copy of the installed Chaos whose INI tables can be changed."""
    ch = copy.copy(chaos())
    ch.ini = {k: dict(v) for k, v in chaos().ini.items()}
    return ch


class TableTest(unittest.TestCase):
    def test_table(self):
        g = DEMOLITION
        self.assertEqual((g.label, g.faction, g.prefix, g.own_cc, g.side_bar, g.script_prefix),
                         ("Demolition", "FactionGLADemolitionGeneral", "Demo_", "Demo_GLACommandCenter",
                          "Demo_SpecialPowerShortcutGLA", "PlayAsDemolition_"))
        self.assertIs(g.source, play_as.KASSAD_SOURCE)
        self.assertIsNone(g.power_plant)
        self.assertEqual(g.copies[0], ("GLA01 Chaos Stealth Ver2", "GLA01 Chaos Stealth Ver2 - Demolition"))
        self.assertEqual(len(g.copies), 12)
        self.assertEqual(COPIES, g.copies)
        self.assertEqual(g.fix_comment, COMMENT)

    def test_juhziz_names(self):
        self.assertEqual(demo.STAND_INS, {"Slth_GLAInfantryHijacker": "GLAInfantryHijacker",
                                          "Slth_GLAInfantryRocketSniper": "Demo_GLAInfantryTunnelDefender",
                                          "Slth_GLAInfantryFundamentalist": "Demo_GLAInfantryFanatic"})
        self.assertEqual(DEMOLITION.leftovers, {"Slth_GLAVehicleUnderminer", "Slth_Command_ConstructGLATankUnderminer",
                                                "Slth_GLAMachineGunSite", "Slth_GLAVehicleAdvancedBiplane"})
        self.assertEqual(SCIENCES, {f"SCIENCE_RebelAmbush{n}": f"SCIENCE_TerroristAmbush{n}" for n in (1, 2, 3)})
        self.assertEqual(DEMOLITION.kept_sides,
                         {"GLA09 Chaos Stealth Ver2": {"TheEnemy", "TheEnemySub1", "TheEnemySub2", "example"}})
        self.assertEqual(DEMOLITION.no_fix, {"GLA06 Chaos Stealth Ver2"})

    def test_karl_gerat_table(self):
        self.assertEqual(DEMOLITION.twins, {
            "Demo_GLAScudStorm": "Demo_GLAKarlGeratSuperweapon",
            "Demo_Command_ConstructGLAScudStorm": "Demo_Command_ConstructGLAKarlGeratSuperweapon"})
        self.assertEqual(DEMOLITION.twin_builder, "Demo_GLAInfantryWorker")
        lines = {n: 1 for n in GLA[:6]} | {GLA[7]: 2, GLA[8]: 2, GLA[9]: 1}
        self.assertEqual(DEMOLITION.twin_lines, lines)
        self.assertEqual(sum(lines.values()), 11)

    def test_side_bar_table(self):
        g = DEMOLITION
        self.assertEqual(g.cc_tags, {"ModuleTag_11": "SuperweaponRebelAmbush"})
        self.assertEqual(g.expected_clashes,
                         [("Demo_SuperweaponRebelAmbush", "GLACommandCenter", "SuperweaponRebelAmbush")])
        us_cc = [("SuperweaponGLADemoParaBombing", "AmericaCommandCenter", "SuperweaponCarrierAirstrike")]
        self.assertEqual(g.accepted_clashes, {
            GLA[5]: [("Demo_SuperweaponRebelAmbush", "GLACommandCenter", "SuperweaponRebelAmbush")],
            GLA[7]: us_cc, GLA[9]: us_cc, GLA[11]: us_cc,
            GLA[8]: [("Demo_SuperweaponRebelAmbush", "Slth_GLACommandCenter", "SuperweaponRebelAmbush")]})

    def test_map_ini_block(self):
        self.assertEqual(play_as.fix_map_ini(DEMOLITION, None),
                         COMMENT + "\r\nObject GLACommandCenter\r\n  RemoveModule ModuleTag_11\r\nEnd\r\n")


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos not installed")
class NamesTest(unittest.TestCase):
    def name(self, raw):
        return play_as.new_name(chaos(), DEMOLITION, raw)

    def test_twin(self):
        self.assertEqual(self.name("Slth_GLABarracks"), "Demo_GLABarracks")

    def test_stand_ins(self):
        for kassad, stand_in in demo.STAND_INS.items():
            with self.subTest(kassad):
                self.assertEqual(self.name(kassad), stand_in)

    def test_whitespace_is_kept(self):
        self.assertEqual(self.name(" Slth_GLAInfantryHijacker\r"), " GLAInfantryHijacker\r")

    def test_leftovers(self):
        for name in DEMOLITION.leftovers:
            with self.subTest(name):
                self.assertIsNone(self.name(name))

    def test_unknown_name_stops_the_build(self):
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "Slth_NoSuchThing"):
            self.name("Slth_NoSuchThing")

    def test_a_kwai_name_is_not_kassads(self):
        with self.assertRaises(ValueError):
            self.name("Tank_ChinaTankDragon")

    def test_installed_chaos_passes(self):
        play_as.check_names(chaos(), DEMOLITION)
        play_as.check_chaos(chaos(), DEMOLITION)

    def test_ambush_2_comes_in_as_a_prerequisite(self):
        kassad = "FactionGLAStealthGeneral"
        self.assertNotIn("SCIENCE_RebelAmbush2", play_as.promotion_sciences(chaos(), kassad))
        self.assertIn("SCIENCE_RebelAmbush2", play_as.renamable_sciences(chaos(), kassad))
        self.assertLessEqual({f"SCIENCE_TerroristAmbush{n}" for n in (1, 2, 3)},
                             play_as.promotion_sciences(chaos(), DEMO))

    def test_a_rename_from_neither_stops_the_build(self):
        gen = dataclasses.replace(DEMOLITION, sciences={**SCIENCES,
                                                        "SCIENCE_ArtilleryTraining": "SCIENCE_TerroristAmbush1"})
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "SCIENCE_ArtilleryTraining"):
            play_as.check_names(chaos(), gen)

    def test_a_lost_karl_gerat_button_stops_the_build(self):
        ch = fake_chaos()
        key = "demo_glaworkercommandset"
        block = dict(ch.ini["CommandSet"][key])
        block["lines"] = [line for line in block["lines"]
                          if "Demo_Command_ConstructGLAKarlGeratSuperweapon" not in line]
        self.assertLess(len(block["lines"]), len(ch.ini["CommandSet"][key]["lines"]))
        ch.ini["CommandSet"][key] = block
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "Demo_Command_ConstructGLAKarlGeratSuperweapon"):
            play_as.check_twins(ch, DEMOLITION)

    def test_a_button_that_builds_something_else_stops_the_build(self):
        gen = dataclasses.replace(DEMOLITION, twins={**DEMOLITION.twins,
                                                     "Demo_GLAScudStorm": "Demo_GLABuildingAirpad"})
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "Demo_Command_ConstructGLAKarlGeratSuperweapon"):
            play_as.check_twins(chaos(), gen)

    def test_a_misspelt_twin_stops_the_build(self):
        gen = dataclasses.replace(DEMOLITION, twins={**DEMOLITION.twins,
                                                     "Demo_GLAScudStorm": "demo_glakarlgeratsuperweapon"})
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "demo_glakarlgeratsuperweapon"):
            play_as.check_twins(chaos(), gen)


def is_kassad(value):
    return value.strip().lower().startswith("slth_")


@unittest.skipUnless(HAVE_GLA, SKIP_GLA)
class SwapTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ch = chaos()
        cls.maps = {}
        for src in GLA:
            before = load_gla(src)
            after, changes = play_as.play_as(cls.ch, DEMOLITION, before, kept=kept_of(src))
            cls.maps[src] = (before, after, changes)

    def each(self):
        return [(src,) + triple for src, triple in self.maps.items()]

    def test_player_side_is_the_human_side(self):
        for src, before, _after, _changes in self.each():
            with self.subTest(map=src):
                self.assertEqual(play_as.player_side(DEMOLITION, before, kept_of(src)), PLAYERS[src])

    def test_refuses_a_missing_kept_side(self):
        before = self.maps[GLA[8]][0]
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "NoSuchSide"):
            play_as.player_side(DEMOLITION, before, kept_of(GLA[8]) | {"NoSuchSide"})

    def test_refuses_a_player_that_is_not_human(self):
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "human"):
            play_as.player_side(DEMOLITION, self.maps[GLA[7]][0], frozenset({"PlyrGLA"}))

    def test_refuses_its_own_output(self):
        for src, _before, after, _changes in self.each():
            with self.subTest(map=src), self.assertRaisesRegex(play_as.PlayAsMismatch, "already swapped"):
                play_as.player_side(DEMOLITION, after, kept_of(src))

    def test_kept_rule(self):
        k = kept_of(GLA[8])
        self.assertTrue(play_as.is_kept(frozenset({"TheEnemy"}), k))
        self.assertFalse(play_as.is_kept(frozenset({"ThePlayer"}), k))
        with self.assertRaises(play_as.PlayAsMismatch):
            play_as.is_kept(frozenset({"TheEnemy", "ThePlayer"}), k)

    def test_change_counts_are_pinned(self):
        counts = {src: dict(collections.Counter(kind for kind, _o, _n in changes))
                  for src, _b, _a, changes in self.each()}
        total = collections.Counter()
        for c in counts.values():
            total.update(c)
        self.assertEqual(total["faction"], 15)
        self.assertEqual(total["object"] + total["team_unit"] + total["param"], 596)
        self.assertEqual({src: c["unlock"] for src, c in counts.items() if "unlock" in c},
                         {GLA[0]: 1, GLA[2]: 1, GLA[10]: 2})
        self.assertEqual(counts, EXPECTED_CHANGES)

    def test_sides_that_become_yours(self):
        extra = {GLA[7]: ["GLABase"], GLA[10]: ["POWs", "Late_Reinforcements"]}
        for src, _before, after, _changes in self.each():
            with self.subTest(map=src):
                mine = [o for o, f in factions(after) if f.strip() == DEMO]
                self.assertEqual(sorted(mine), sorted([PLAYERS[src]] + extra.get(src, [])))
        enemy = [o for o, f in factions(self.maps[GLA[8]][1]) if f.strip() == KASSAD]
        self.assertEqual(sorted(enemy), ["TheEnemy", "TheEnemySub1", "TheEnemySub2"])

    def test_gla09_enemy_untouched(self):   # Review Focus 1
        before, after, _changes = self.maps[GLA[8]]
        kept, owners = kept_of(GLA[8]), play_as.string_owners(before)
        old, new = mapswap.string_refs(before), mapswap.string_refs(after)
        mine = [(a, b) for a, b in zip(old, new) if owners[a.offset] and owners[a.offset] <= kept]
        self.assertEqual([b.value for _a, b in mine], [a.value for a, _b in mine])
        self.assertEqual(sum(1 for a, _b in mine if is_kassad(a.value)), 318)
        self.assertEqual(sum(1 for a, _b in mine if a.kind == "faction" and a.value.strip() == KASSAD), 3)
        locks = [a.params[0].str_value for s in mapfile.iter_scripts(after)
                 if s.side == "ThePlayer" and s.name in ("Byebye scuddy", "grant sneak attack (H)")
                 for a in s.actions + s.else_actions if a.name == "TECHTREE_MODIFY_BUILDABILITY_OBJECT"]
        self.assertEqual(len(locks), 5)
        self.assertTrue(all(is_kassad(v) for v in locks), locks)

    def test_no_kassad_left(self):
        leftovers = {n.lower() for n in DEMOLITION.leftovers}
        for src, _before, after, _changes in self.each():
            with self.subTest(map=src):
                kept, owners = kept_of(src), play_as.string_owners(after)
                left = [r for r in mapswap.string_refs(after) if is_kassad(r.value)
                        and r.value.strip().lower() not in leftovers
                        and not (kept and owners[r.offset] <= kept)
                        and not (kept and r.kind == "param" and r.action in play_as.GLOBAL_ACTIONS)]
                self.assertEqual(left, [])

    def test_only_planned_strings_change(self):
        for src, before, after, changes in self.each():
            with self.subTest(map=src):
                strip = lambda ps: [p._replace(template="") for p in ps]
                self.assertEqual(strip(mapfile.placed(after)), strip(mapfile.placed(before)))
                self.assertEqual(mapfile.team_owners(after), mapfile.team_owners(before))
                self.assertEqual(mapfile.waypoints(after), mapfile.waypoints(before))
                self.assertEqual(mapfile.polygons(after), mapfile.polygons(before))
                self.assertEqual(script_shape(after), script_shape(before))
                old, new = mapswap.string_refs(before), mapswap.string_refs(after)
                self.assertEqual([r.kind for r in new], [r.kind for r in old])
                differ = sorted((a.kind, a.value, b.value) for a, b in zip(old, new) if a.value != b.value)
                as_ref = {"science": "param", "unlock": "param"}
                self.assertEqual(differ, sorted((as_ref.get(k, k), o, n) for k, o, n in changes))

    def science_lines(self, src, sides, action="PLAYER_SCIENCE_AVAILABILITY"):
        """[(before call, after call)] of the lines of one science action whose first param is one of sides."""
        before, after, _changes = self.maps[src]
        return [(b, a) for b, a in zip(calls(before), calls(after)) if b[1] == action and b[2] and b[2][0] in sides]

    def test_rank_powers(self):
        opened = set()
        for src in GLA:
            with self.subTest(map=src):
                for b, a in self.science_lines(src, {PLAYERS[src]}):
                    old, new = [v.strip() for v in b[2][1:3]], [v.strip() for v in a[2][1:3]]
                    if old[0] in SCIENCES:
                        self.assertEqual(new, [SCIENCES[old[0]], old[1]])
                    elif old[0] in OPENED.get(src, ()):
                        self.assertEqual(new, [old[0], "Available"])
                        self.assertNotEqual(old[1], "Available")
                        opened.add((src, old[0]))
                    else:
                        self.assertEqual(new, old)
                    self.assertNotIn(new[0], SCIENCES)
        self.assertEqual(opened, {(src, s) for src, names in OPENED.items() for s in names})

    def test_grants_are_renamed_too(self):
        for src in GLA:
            for action in ("PLAYER_GRANT_SCIENCE", "PLAYER_ACQUIRED_SCIENCE"):
                for b, a in self.science_lines(src, {PLAYERS[src]}, action):
                    with self.subTest(map=src, line=b):
                        old = b[2][1].strip()
                        self.assertEqual(a[2][1].strip(), SCIENCES.get(old, old))

    def test_other_sides_sciences_untouched(self):
        kept = kept_of(GLA[8])
        for action in play_as.SCIENCE_ACTIONS:
            lines = self.science_lines(GLA[8], kept, action)
            self.assertEqual([a for _b, a in lines], [b for b, _a in lines])

    def test_stand_ins_where_udr_counts_them(self):
        _before, after, _changes = self.maps[GLA[9]]
        owners = mapfile.team_owners(after)
        mine = collections.Counter(p.template for p in mapfile.placed(after)
                                   if owners.get(p.team, p.team) == PLAYERS[GLA[9]])
        self.assertEqual((mine["GLAInfantryHijacker"], mine["Slth_GLAInfantryHijacker"]), (3, 0))
        before, after, _changes = self.maps[GLA[4]]
        named = [(b, a) for b, a in zip(calls(before), calls(after))
                 if any(v.strip() == "Slth_GLAInfantryFundamentalist" for v in b[2])]
        self.assertTrue(named)
        for b, a in named:
            self.assertEqual([v.strip() for v in a[2]],
                             ["Demo_GLAInfantryFanatic" if v.strip() == "Slth_GLAInfantryFundamentalist" else v.strip()
                              for v in b[2]])


def stripped(value):
    return (value or "").strip()


@unittest.skipUnless(HAVE_GLA, SKIP_GLA)
class TwinTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ch = chaos()
        cls.maps = {}
        for src in GLA:
            swapped, _changes = play_as.play_as(cls.ch, DEMOLITION, load_gla(src), kept=kept_of(src))
            out, twins = play_as.add_twins(cls.ch, DEMOLITION, swapped, kept_of(src))
            cls.maps[src] = (swapped, out, twins)

    def test_karl_twins_per_map(self):
        counts = {src: sum(1 for kind, _o, _n in twins if kind == "twin") for src, (_s, _o, twins) in self.maps.items()}
        self.assertEqual(counts, {src: DEMOLITION.twin_lines.get(src, 0) for src in GLA})
        self.assertEqual(sum(counts.values()), 11)

    def test_twins_sit_after_their_lines(self):   # Review Focus 2
        karl = {v: k for k, v in DEMOLITION.twins.items()}
        for src, (_swapped, out, _twins) in self.maps.items():
            with self.subTest(map=src):
                mapswap.check_chunks(out)
                found = 0
                for s in mapfile.iter_scripts(out):
                    for line in (s.actions, s.else_actions):
                        for n, a in enumerate(line):
                            at = play_as.TWIN_ACTIONS.get(a.name)
                            if at is None or stripped(a.params[at].str_value) not in karl:
                                continue
                            found += 1
                            prev = line[n - 1]
                            self.assertGreater(n, 0)
                            self.assertEqual(prev.name, a.name)
                            self.assertEqual(stripped(prev.params[at].str_value),
                                             karl[stripped(a.params[at].str_value)])
                            self.assertEqual([(p.ptype, p.int_value, p.str_value) for k, p in enumerate(a.params) if k != at],
                                             [(p.ptype, p.int_value, p.str_value) for k, p in enumerate(prev.params) if k != at])
                self.assertEqual(found, DEMOLITION.twin_lines.get(src, 0))

    def test_gla09_lock_twins(self):
        swapped, out, twins = self.maps[GLA[8]]
        locks = sorted((stripped(o), stripped(n)) for kind, o, n in twins if kind == "lock")
        self.assertEqual(locks, [("Slth_GLABuildingAirpad", "Demo_GLABuildingAirpad"),
                                 ("Slth_GLAScudStorm", "Demo_GLAScudStorm"), ("Slth_GLAScudStorm", "Demo_GLAScudStorm")])
        after = []
        for s in mapfile.iter_scripts(out):
            for line in (s.actions, s.else_actions):
                for n, a in enumerate(line):
                    if a.name != "TECHTREE_MODIFY_BUILDABILITY_OBJECT" or n == 0:
                        continue
                    prev = line[n - 1]
                    if (prev.name == a.name and stripped(prev.params[0].str_value).startswith("Slth_")
                            and stripped(a.params[0].str_value).startswith("Demo_")):
                        self.assertEqual(stripped(a.params[0].str_value),
                                         "Demo_" + stripped(prev.params[0].str_value)[len("Slth_"):])
                        self.assertEqual(a.params[1].int_value, prev.params[1].int_value)
                        after.append((stripped(a.params[0].str_value), a.params[1].int_value))
        self.assertEqual(sorted(after), [("Demo_GLABuildingAirpad", 2), ("Demo_GLAScudStorm", 0),
                                         ("Demo_GLAScudStorm", 2)])
        names = [stripped(a.params[0].str_value) for s in mapfile.iter_scripts(out) for a in s.actions + s.else_actions
                 if a.name == "TECHTREE_MODIFY_BUILDABILITY_OBJECT"]
        before = [stripped(a.params[0].str_value) for s in mapfile.iter_scripts(swapped)
                  for a in s.actions + s.else_actions if a.name == "TECHTREE_MODIFY_BUILDABILITY_OBJECT"]
        self.assertEqual(len(names), len(before) + 5)
        self.assertEqual(names.count("Slth_GLAVehicleUnderminer"), before.count("Slth_GLAVehicleUnderminer"))
        self.assertFalse([n for n in names if "underminer" in n.lower() and not n.startswith("Slth_")])

    def test_a_stray_scud_storm_line_stops_the_build(self):
        # a lock or button line naming the Scud Storm where add_twins does not twin it: here the worker whose bar
        # loses the button
        swapped = self.maps[GLA[0]][0]
        a = next(a for s in mapfile.iter_scripts(swapped) for a in s.actions + s.else_actions
                 if a.name == "COMMANDBAR_REMOVE_BUTTON_OBJECTTYPE")
        stray = mapswap.replace_strings(swapped, {a.params[1].int_offset + 8: "Demo_GLAScudStorm"})
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "Demo_GLAScudStorm"):
            play_as.add_twins(self.ch, DEMOLITION, stray)

    def test_gla12_lists_get_no_karl(self):
        # udr's GLA12 object lists and "player built a superweapon" check name Kassad's Scud Storm: they name Juhziz's
        # after the swap, and the Karl Gerat (buildable there) stays out of udr's mission logic
        swapped, out, twins = self.maps[GLA[11]]
        self.assertEqual(twins, [])
        self.assertEqual(out, swapped)
        lines = [(a.name, stripped(a.params[1].str_value)) for s in mapfile.iter_scripts(out)
                 for a in [c for cl in s.conditions for c in cl] + s.actions
                 if any(stripped(p.str_value) == "Demo_GLAScudStorm" for p in a.params)]
        self.assertEqual(sorted(lines), [("BUILT_BY_PLAYER", "ThePlayer")] + [("OBJECTLIST_ADDOBJECTTYPE",
                                                                               "Demo_GLAScudStorm")] * 3)

    def test_china_maps_get_no_twins(self):
        import build_play_as_infantry as infantry
        from tests.test_play_as_tao import load
        swapped, _changes = play_as.play_as(self.ch, infantry.INFANTRY, load("China01 Chaos Tank"))
        self.assertEqual(play_as.add_twins(self.ch, infantry.INFANTRY, swapped), (swapped, []))


def templates_of(buf, side):
    """Templates of the objects placed on a side's teams."""
    owners = mapfile.team_owners(buf)
    return {o.template for o in mapfile.placed(buf) if owners.get(o.team, o.team) == side}


@unittest.skipUnless(HAVE_GLA, SKIP_GLA)
class MayOwnTest(unittest.TestCase):
    def test_sides_handed_over_whole(self):   # Review Focus 4
        ch = chaos()
        buf, ini = load_gla(GLA[7]), gla_ini(GLA[7])
        base = templates_of(buf, "GLABase")
        nobody = play_as.may_own(ch, buf, ini, "PlyrNobody")
        self.assertTrue(base - nobody)
        self.assertLessEqual(base, play_as.may_own(ch, buf, ini, "PlyrGLA"))
        buf, ini = load_gla(GLA[0]), gla_ini(GLA[0])
        east = templates_of(buf, "EastSideForces")
        self.assertEqual(east, {"GLAVehicleTechnicalChassisTwo", "GLAVehicleTechnicalChassisThree"})
        self.assertLessEqual(east, play_as.may_own(ch, buf, ini, "Player"))
        self.assertFalse(east & play_as.may_own(ch, buf, ini, "PlyrNobody"))


class FixMapIniTest(unittest.TestCase):
    def test_refuses_a_map_ini_that_already_changes_the_tag(self):
        with self.assertRaises(ValueError):
            play_as.fix_map_ini(DEMOLITION, "Object GLACommandCenter\r\n  RemoveModule ModuleTag_11\r\nEnd\r\n")

    def test_refuses_a_map_ini_naming_kassad_things(self):
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "Slth_GLABarracks"):
            play_as.fix_map_ini(DEMOLITION, "; Slth_GLAPalace in a comment is fine\r\nObject Slth_GLABarracks\r\nEnd\r\n")

    def test_without_the_block(self):
        text = "Object GLAInfantryRebel\r\n  VisionRange = 300 ; Slth_ in a comment\r\nEnd\r\n"
        self.assertEqual(play_as.fix_map_ini(DEMOLITION, text, add_block=False), text)
        self.assertIsNone(play_as.fix_map_ini(DEMOLITION, None, add_block=False))
        with self.assertRaises(ValueError):
            play_as.fix_map_ini(DEMOLITION, "Object GLACommandCenter\r\n  RemoveModule ModuleTag_11\r\nEnd\r\n",
                                add_block=False)


@unittest.skipUnless(HAVE_GLA, SKIP_GLA)
class SideBarTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ch = chaos()
        cls.maps = {}
        for src in GLA:
            before, ini = load_gla(src), gla_ini(src)
            swapped, _changes = play_as.play_as(cls.ch, DEMOLITION, before, kept=kept_of(src))
            after = play_as.add_twins(cls.ch, DEMOLITION, swapped, kept_of(src))[0]
            cls.maps[src] = (before, ini, after)

    def clashes(self, src, add_block):
        before, ini, after = self.maps[src]
        fixed = play_as.fix_map_ini(DEMOLITION, ini, add_block=add_block)
        return play_as.new_clashes(self.ch, DEMOLITION, before, ini, after, fixed, kept_of(src))

    def test_new_clashes_are_exactly_the_accepted_ones(self):
        for src in GLA:
            with self.subTest(map=src):
                self.assertEqual(self.clashes(src, src not in NO_FIX), ACCEPTED_CLASHES.get(src, []))
        self.assertEqual(sorted(ACCEPTED_CLASHES), [GLA[5], GLA[7], GLA[8], GLA[9], GLA[11]])

    def test_gla06_clash_is_only_the_missing_block(self):   # Review Focus 5
        self.assertEqual(self.clashes(GLA[5], True), [])


BUILT = [GLA[0], GLA[5], GLA[7], GLA[8], GLA[11]]
SCRATCH = BUILT + [GLA[6]]


@unittest.skipUnless(HAVE_GLA and all(os.path.exists(gla_path(s)) for s in SCRATCH), SKIP_GLA)
class BuildTest(unittest.TestCase):
    """Builds five copies into a scratch Maps folder holding copies of udr's folders: GLA01 a whole side handed over
    and a Karl Gerat line, GLA06 no side-bar block, GLA08 and GLA12 accepted US Command Center clashes, GLA09 the kept
    enemy and its lock twins."""

    @classmethod
    def setUpClass(cls):
        cls.ch = chaos()
        cls.maps = tempfile.mkdtemp()
        cls.dst = {}
        for src in SCRATCH:
            shutil.copytree(os.path.join(play_as.MAPS_DIR, src), os.path.join(cls.maps, src))
        for src in BUILT:
            cls.dst[src] = play_as.build(DEMOLITION, cls.maps, src, src + DEMOLITION.suffix, cls.ch)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.maps)

    def read(self, folder, fn):
        with open(os.path.join(folder, fn), "rb") as f:
            return f.read()

    def test_the_copy_holds_the_sources_files_renamed(self):
        for src in BUILT:
            with self.subTest(map=src):
                out = src + DEMOLITION.suffix
                self.assertEqual(self.dst[src], os.path.join(self.maps, out))
                mine = [f for f in os.listdir(os.path.join(self.maps, src)) if os.path.splitext(f)[0].lower() == src.lower()]
                want = sorted([out + os.path.splitext(f)[1].lower() for f in mine] + ["map.ini"])
                self.assertEqual(sorted(os.listdir(self.dst[src])), want)
                for f in mine:
                    ext = os.path.splitext(f)[1].lower()
                    if ext in (".tga", ".wak"):
                        self.assertEqual(self.read(self.dst[src], out + ext), self.read(os.path.join(self.maps, src), f))

    def test_the_copy_is_the_swapped_map(self):
        for src in BUILT:
            with self.subTest(map=src):
                got = mapfile.decompress_map(self.read(self.dst[src], src + DEMOLITION.suffix + ".map"))
                swapped = play_as.play_as(self.ch, DEMOLITION, load_gla(src), kept=kept_of(src))[0]
                self.assertEqual(got, play_as.add_twins(self.ch, DEMOLITION, swapped, kept_of(src))[0])

    def test_map_ini(self):
        for src in BUILT:
            if src in NO_FIX:
                continue
            with self.subTest(map=src):
                text = mapcopy.read_map_ini(os.path.join(self.maps, src))
                self.assertEqual(self.read(self.dst[src], "map.ini").decode("latin-1"),
                                 play_as.fix_map_ini(DEMOLITION, text))

    def test_gla06_keeps_udrs_map_ini(self):   # Review Focus 5
        src = GLA[5]
        with open(mapcopy.map_ini_path(os.path.join(self.maps, src)), "rb") as f:
            self.assertEqual(self.read(self.dst[src], "map.ini"), f.read())

    def test_a_wrong_twin_count_stops_the_build(self):
        src = GLA[0]
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "twin"):
            play_as.build(dataclasses.replace(DEMOLITION, twin_lines={}), self.maps, src, src + " - X", self.ch)
        self.assertFalse(os.path.exists(os.path.join(self.maps, src + " - X")))

    def test_an_unaccepted_clash_stops_the_build(self):
        src = GLA[7]
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "AmericaCommandCenter"):
            play_as.build(dataclasses.replace(DEMOLITION, accepted_clashes={}), self.maps, src, src + " - X", self.ch)
        self.assertFalse(os.path.exists(os.path.join(self.maps, src + " - X")))

    def test_an_accepted_clash_that_stops_happening_stops_the_build(self):
        src = GLA[6]
        accepted = {src: list(ACCEPTED_CLASHES[GLA[7]])}
        with self.assertRaises(play_as.PlayAsMismatch):
            play_as.build(dataclasses.replace(DEMOLITION, accepted_clashes=accepted), self.maps, src, src + " - X",
                          self.ch)
        self.assertFalse(os.path.exists(os.path.join(self.maps, src + " - X")))

    def test_rebuilding_gives_the_same_files(self):
        src = GLA[8]
        first = {f: self.read(self.dst[src], f) for f in os.listdir(self.dst[src])}
        play_as.build(DEMOLITION, self.maps, src, src + DEMOLITION.suffix, self.ch)
        self.assertEqual({f: self.read(self.dst[src], f) for f in os.listdir(self.dst[src])}, first)


if __name__ == "__main__":
    unittest.main()
