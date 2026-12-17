"""Copies of udr's GLA Chaos Stealth missions played as Dr. Thrax, the Toxin General (build_play_as_toxin.py)."""
import collections
import copy
import dataclasses
import os
import shutil
import tempfile
import unittest

import build_lend_lease_fix as lend_lease
from build_play_as_toxin import (ACCEPTED_CLASHES, CC_TAGS, COMMENT, COPIES, SCIENCES, STAND_INS, TOXIN,
                                 TOXIN_FACTION)
from tests.paths import HAVE_CHAOS_INI
from tests.test_play_as_tao import calls, factions, script_shape
from tools import mapcopy, mapfile, mapswap, play_as

GLA = tuple(f"GLA{n:02d} Chaos Stealth Ver2" for n in range(1, 13))
KASSAD = "FactionGLAStealthGeneral"
# per map, how many strings the swap changes, by kind: the Demolition copies' counts (the same Kassad names and Ambush
# lines get renamed) apart from GLA11, where Thrax opens only the Marauder lock (he has no Black Market Nuke)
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
    "GLA11 Chaos Stealth Ver2": {"faction": 3, "object": 24, "science": 3, "unlock": 1},
    "GLA12 Chaos Stealth Ver2": {"faction": 1, "object": 11, "team_unit": 15, "param": 62},
}
# the human side of each map (the engine's rule), which is also its first Kassad side
PLAYERS = dict(zip(GLA, ["Player", "Player", "PlyrGLAChooseAGeneral", "PLAYER", "Player", "Player", "PLAYER", "PlyrGLA",
                         "ThePlayer", "ThePlayer", "PlyrGLA", "ThePlayer"]))
# udr's player locks the copies open (option 2): {map: sciences set to Available}
OPENED = {GLA[0]: {"SCIENCE_MarauderTank"}, GLA[2]: {"SCIENCE_MarauderTank"}, GLA[10]: {"SCIENCE_MarauderTank"}}


def gla_path(name):
    return os.path.join(play_as.MAPS_DIR, name, name + ".map")


def load_gla(name):
    with open(gla_path(name), "rb") as f:
        return mapfile.decompress_map(f.read())


def gla_ini(name):
    return mapcopy.read_map_ini(os.path.join(play_as.MAPS_DIR, name))


def kept_of(src):
    return TOXIN.kept_sides.get(src, frozenset())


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
        g = TOXIN
        self.assertEqual((g.label, g.map_word, g.faction, g.prefix, g.own_cc, g.side_bar, g.script_prefix),
                         ("Toxin", "Toxin", "FactionGLAToxinGeneral", "Chem_", "Chem_GLACommandCenter",
                          "Chem_SpecialPowerShortcutGLA", "PlayAsToxin_"))
        self.assertEqual(TOXIN_FACTION, g.faction)
        self.assertIs(g.source, play_as.KASSAD_SOURCE)
        self.assertIsNone(g.power_plant)
        self.assertEqual(g.copies[0], ("GLA01 Chaos Stealth Ver2", "GLA01 Chaos Toxin"))
        self.assertEqual(len(g.copies), 12)
        self.assertEqual(COPIES, g.copies)
        self.assertEqual((g.twins, g.twin_lines, g.no_fix), ({}, {}, frozenset()))

    def test_thrax_names(self):
        self.assertEqual(STAND_INS, {"Slth_GLAInfantryHijacker": "GLAInfantryHijacker",
                                     "Slth_GLAInfantryRocketSniper": "Chem_GLAInfantryTunnelDefender",
                                     "Slth_GLAInfantryFundamentalist": "Chem_GLAInfantryToxinGrenadier"})
        self.assertIs(TOXIN.stand_ins, STAND_INS)
        self.assertEqual(TOXIN.leftovers, {"Slth_GLAVehicleUnderminer", "Slth_Command_ConstructGLATankUnderminer",
                                           "Slth_GLAMachineGunSite", "Slth_GLAVehicleAdvancedBiplane"})
        self.assertEqual(SCIENCES, {f"SCIENCE_RebelAmbush{n}": f"Chem_SCIENCE_RebelAmbush{n}" for n in (1, 2, 3)})
        self.assertIs(TOXIN.sciences, SCIENCES)
        self.assertEqual(TOXIN.kept_sides,
                         {"GLA09 Chaos Stealth Ver2": {"TheEnemy", "TheEnemySub1", "TheEnemySub2", "example"}})

    def test_side_bar_table(self):
        g = TOXIN
        self.assertEqual(g.cc_tags, {"ModuleTag_11": "SuperweaponRebelAmbush",
                                     "ModuleTag_12": "SuperweaponGLASturmtiger"})
        self.assertEqual(g.expected_clashes, [
            ("Chem_SuperweaponRebelAmbush", "GLACommandCenter", "SuperweaponRebelAmbush"),
            ("SuperweaponCropDustah", "Chem_GLACommandCenter", "SuperweaponGLASturmtiger"),
            ("SuperweaponCropDustah", "GLACommandCenter", "SuperweaponGLASturmtiger")])
        self.assertEqual(g.own_clashes,
                         [("SuperweaponCropDustah", "Chem_GLACommandCenter", "SuperweaponGLASturmtiger")])
        self.assertEqual(g.map_cc_tags, {GLA[5]: {"ModuleTag_12": "SuperweaponGLASturmtiger"}})
        self.assertIs(g.accepted_clashes, ACCEPTED_CLASHES)
        self.assertEqual(g.accepted_clashes, {
            GLA[5]: [("Chem_SuperweaponRebelAmbush", "GLACommandCenter", "SuperweaponRebelAmbush")],
            GLA[8]: [("Chem_SuperweaponRebelAmbush", "Slth_GLACommandCenter", "SuperweaponRebelAmbush"),
                     ("SuperweaponCropDustah", "Slth_GLACommandCenter", "SuperweaponGLASturmtiger")]})


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos not installed")
class NamesTest(unittest.TestCase):
    def name(self, raw):
        return play_as.new_name(chaos(), TOXIN, raw)

    def test_twin(self):
        self.assertEqual(self.name("Slth_GLABarracks"), "Chem_GLABarracks")
        self.assertEqual(self.name("Slth_GLAScudStorm"), "Chem_GLAScudStorm")

    def test_stand_ins(self):
        for kassad, stand_in in STAND_INS.items():
            with self.subTest(kassad):
                self.assertEqual(self.name(kassad), stand_in)

    def test_leftovers(self):
        for name in TOXIN.leftovers:
            with self.subTest(name):
                self.assertIsNone(self.name(name))

    def test_unknown_name_stops_the_build(self):
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "Slth_NoSuchThing"):
            self.name("Slth_NoSuchThing")

    def test_installed_chaos_passes(self):
        play_as.check_names(chaos(), TOXIN)
        play_as.check_chaos(chaos(), TOXIN)

    def test_ambush_2_is_a_step_on_both_sides(self):
        self.assertNotIn("Chem_SCIENCE_RebelAmbush2", play_as.promotion_sciences(chaos(), TOXIN_FACTION))
        self.assertIn("Chem_SCIENCE_RebelAmbush2", play_as.renamable_sciences(chaos(), TOXIN_FACTION))
        self.assertLessEqual({"Chem_SCIENCE_RebelAmbush1", "Chem_SCIENCE_RebelAmbush3"},
                             play_as.promotion_sciences(chaos(), TOXIN_FACTION))

    def test_a_rename_to_neither_stops_the_build(self):   # Review Focus 3
        gen = dataclasses.replace(TOXIN, sciences={**SCIENCES, "SCIENCE_RebelAmbush1": "SCIENCE_ArtilleryTraining"})
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "SCIENCE_ArtilleryTraining"):
            play_as.check_names(chaos(), gen)

    def test_without_own_clashes_the_check_stops(self):
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "left after the fix"):
            play_as.check_chaos(chaos(), dataclasses.replace(TOXIN, own_clashes=[]))

    def test_map_tags_must_be_checked_tags(self):   # Review Focus 2
        for bad in ({GLA[5]: {"ModuleTag_99": "SuperweaponGLASturmtiger"}},
                    {GLA[5]: {"ModuleTag_12": "SuperweaponRebelAmbush"}},
                    {GLA[5]: {}},
                    {"GLA13 Chaos Stealth Ver2": {"ModuleTag_12": "SuperweaponGLASturmtiger"}}):
            with self.subTest(bad=bad), self.assertRaises(play_as.PlayAsMismatch):
                play_as.check_chaos(chaos(), dataclasses.replace(TOXIN, map_cc_tags=bad))
        with self.assertRaises(play_as.PlayAsMismatch):
            play_as.check_chaos(chaos(), dataclasses.replace(TOXIN, no_fix=frozenset({GLA[5]})))


def is_kassad(value):
    return value.strip().lower().startswith("slth_")


def stripped(value):
    return (value or "").strip()


@unittest.skipUnless(HAVE_GLA, SKIP_GLA)
class SwapTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ch = chaos()
        cls.maps = {}
        for src in GLA:
            before = load_gla(src)
            after, changes = play_as.play_as(cls.ch, TOXIN, before, kept=kept_of(src))
            cls.maps[src] = (before, after, changes)

    def each(self):
        return [(src,) + triple for src, triple in self.maps.items()]

    def test_player_side_is_the_human_side(self):
        for src, before, _after, _changes in self.each():
            with self.subTest(map=src):
                self.assertEqual(play_as.player_side(TOXIN, before, kept_of(src)), PLAYERS[src])

    def test_refuses_its_own_output(self):
        for src, _before, after, _changes in self.each():
            with self.subTest(map=src), self.assertRaisesRegex(play_as.PlayAsMismatch, "already swapped"):
                play_as.player_side(TOXIN, after, kept_of(src))

    def test_change_counts_are_pinned(self):
        counts = {src: dict(collections.Counter(kind for kind, _o, _n in changes))
                  for src, _b, _a, changes in self.each()}
        total = collections.Counter()
        for c in counts.values():
            total.update(c)
        self.assertEqual(total["faction"], 15)
        self.assertEqual(total["object"] + total["team_unit"] + total["param"], 596)
        self.assertEqual({src: c["unlock"] for src, c in counts.items() if "unlock" in c},
                         {GLA[0]: 1, GLA[2]: 1, GLA[10]: 1})
        self.assertEqual(counts, EXPECTED_CHANGES)

    def test_sides_that_become_yours(self):
        extra = {GLA[7]: ["GLABase"], GLA[10]: ["POWs", "Late_Reinforcements"]}
        for src, _before, after, _changes in self.each():
            with self.subTest(map=src):
                mine = [o for o, f in factions(after) if f.strip() == TOXIN_FACTION]
                self.assertEqual(sorted(mine), sorted([PLAYERS[src]] + extra.get(src, [])))
        enemy = [o for o, f in factions(self.maps[GLA[8]][1]) if f.strip() == KASSAD]
        self.assertEqual(sorted(enemy), ["TheEnemy", "TheEnemySub1", "TheEnemySub2"])

    def test_gla09_enemy_untouched(self):   # Review Focus 4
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
        leftovers = {n.lower() for n in TOXIN.leftovers}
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
                             ["Chem_GLAInfantryToxinGrenadier" if v.strip() == "Slth_GLAInfantryFundamentalist"
                              else v.strip() for v in b[2]])

    def test_gla09_lock_lines(self):   # Review Focus 4
        for src, _before, after, _changes in self.each():
            with self.subTest(map=src):
                out, added = play_as.add_twins(self.ch, TOXIN, after, kept_of(src))
                got = [(kind, stripped(new)) for kind, _old, new in added]
                if src == GLA[8]:
                    self.assertEqual(got, [("lock", "Chem_GLAScudStorm"), ("lock", "Chem_GLABuildingAirpad"),
                                           ("lock", "Chem_GLAScudStorm")])
                else:
                    self.assertEqual((got, out), ([], after))


class FixMapIniTest(unittest.TestCase):
    def test_block(self):
        self.assertEqual(play_as.fix_map_ini(TOXIN, None),
                         COMMENT + "\r\nObject GLACommandCenter\r\n  RemoveModule ModuleTag_11\r\n"
                                   "  RemoveModule ModuleTag_12\r\nEnd\r\n")
        self.assertEqual(TOXIN.tags_for(GLA[0]), CC_TAGS)
        self.assertEqual(TOXIN.fix_for(GLA[0]), TOXIN.fix)

    def test_gla06_block(self):
        tags = TOXIN.tags_for(GLA[5])
        self.assertEqual(tags, {"ModuleTag_12": "SuperweaponGLASturmtiger"})
        self.assertEqual(play_as.fix_map_ini(TOXIN, None, tags=tags),
                         COMMENT + "\r\nObject GLACommandCenter\r\n  RemoveModule ModuleTag_12\r\nEnd\r\n")
        self.assertEqual(TOXIN.fix_for(GLA[5]),
                         (COMMENT, "Object GLACommandCenter", "  RemoveModule ModuleTag_12", "End"))

    def test_the_already_changed_check_uses_the_maps_tags(self):
        with self.assertRaises(ValueError):
            play_as.fix_map_ini(TOXIN, "Object GLACommandCenter\r\n  RemoveModule ModuleTag_12\r\nEnd\r\n",
                                tags=TOXIN.tags_for(GLA[5]))
        text = "Object GLACommandCenter\r\n  RemoveModule ModuleTag_11\r\nEnd\r\n"
        with self.assertRaises(ValueError):
            play_as.fix_map_ini(TOXIN, text)
        self.assertTrue(play_as.fix_map_ini(TOXIN, text, tags=TOXIN.tags_for(GLA[5])).startswith(text))


@unittest.skipUnless(HAVE_GLA, SKIP_GLA)
class SideBarTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ch = chaos()
        cls.maps = {}
        for src in GLA:
            before, ini = load_gla(src), gla_ini(src)
            swapped, _changes = play_as.play_as(cls.ch, TOXIN, before, kept=kept_of(src))
            after = play_as.add_twins(cls.ch, TOXIN, swapped, kept_of(src))[0]
            cls.maps[src] = (before, ini, after)

    def clashes(self, src, tags):
        before, ini, after = self.maps[src]
        fixed = play_as.fix_map_ini(TOXIN, ini, tags=tags)
        return play_as.new_clashes(self.ch, TOXIN, before, ini, after, fixed, kept_of(src))

    def test_new_clashes_are_exactly_the_accepted_ones(self):
        for src in GLA:
            with self.subTest(map=src):
                self.assertEqual(self.clashes(src, TOXIN.tags_for(src)), ACCEPTED_CLASHES.get(src, []))

    def test_gla06_clash_is_only_the_kept_ambush(self):   # Review Focus 1
        self.assertEqual(self.clashes(GLA[5], CC_TAGS), [])


BUILT = [GLA[0], GLA[5], GLA[8]]
SCRATCH = BUILT + [GLA[6]]


@unittest.skipUnless(HAVE_GLA and all(os.path.exists(gla_path(s)) for s in SCRATCH), SKIP_GLA)
class BuildTest(unittest.TestCase):
    """Builds three copies into a scratch Maps folder holding copies of udr's folders: GLA01 a whole side handed over,
    GLA06 the Sturmtiger-only block, GLA09 the kept enemy, its lock lines and accepted clashes."""

    @classmethod
    def setUpClass(cls):
        cls.ch = chaos()
        cls.maps = tempfile.mkdtemp()
        cls.dst = {}
        for src in SCRATCH:
            shutil.copytree(os.path.join(play_as.MAPS_DIR, src), os.path.join(cls.maps, src))
        for src in BUILT:
            cls.dst[src] = play_as.build(TOXIN, cls.maps, src, TOXIN.copy_name(src), cls.ch)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.maps)

    def read(self, folder, fn):
        with open(os.path.join(folder, fn), "rb") as f:
            return f.read()

    def test_the_copy_holds_the_sources_files_renamed(self):
        for src in BUILT:
            with self.subTest(map=src):
                out = TOXIN.copy_name(src)
                self.assertEqual(self.dst[src], os.path.join(self.maps, out))
                mine = [f for f in os.listdir(os.path.join(self.maps, src))
                        if os.path.splitext(f)[0].lower() == src.lower()]
                want = sorted([out + os.path.splitext(f)[1].lower() for f in mine] + ["map.ini"])
                self.assertEqual(sorted(os.listdir(self.dst[src])), want)
                for f in mine:
                    ext = os.path.splitext(f)[1].lower()
                    if ext in (".tga", ".wak"):
                        self.assertEqual(self.read(self.dst[src], out + ext),
                                         self.read(os.path.join(self.maps, src), f))

    def test_the_copy_is_the_swapped_map(self):
        for src in BUILT:
            with self.subTest(map=src):
                got = mapfile.decompress_map(self.read(self.dst[src], TOXIN.copy_name(src) + ".map"))
                swapped = play_as.play_as(self.ch, TOXIN, load_gla(src), kept=kept_of(src))[0]
                self.assertEqual(got, play_as.add_twins(self.ch, TOXIN, swapped, kept_of(src))[0])

    def test_map_ini(self):
        for src in (GLA[0], GLA[8]):
            with self.subTest(map=src):
                text = mapcopy.read_map_ini(os.path.join(self.maps, src))
                self.assertEqual(self.read(self.dst[src], "map.ini").decode("latin-1"),
                                 play_as.fix_map_ini(TOXIN, text))

    def test_gla06_block_removes_only_the_sturmtiger(self):   # Review Focus 1
        src = GLA[5]
        with open(mapcopy.map_ini_path(os.path.join(self.maps, src)), "rb") as f:
            udr = f.read().decode("latin-1")
        got = self.read(self.dst[src], "map.ini").decode("latin-1")
        nl = "\r\n" if "\r\n" in udr else "\n"
        self.assertTrue(got.startswith(udr))
        self.assertTrue(got.endswith(nl.join(TOXIN.fix_for(src)) + nl))
        self.assertNotIn("ModuleTag_11", got[len(udr):])
        self.assertEqual(got, play_as.fix_map_ini(TOXIN, mapcopy.read_map_ini(os.path.join(self.maps, src)),
                                                  tags=TOXIN.tags_for(src)))

    def test_an_unaccepted_clash_stops_the_build(self):
        src = GLA[8]
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "Slth_GLACommandCenter"):
            play_as.build(dataclasses.replace(TOXIN, accepted_clashes={}), self.maps, src, src + " - X", self.ch)
        self.assertFalse(os.path.exists(os.path.join(self.maps, src + " - X")))

    def test_an_accepted_clash_that_stops_happening_stops_the_build(self):
        src = GLA[6]
        accepted = {src: list(ACCEPTED_CLASHES[GLA[8]])}
        with self.assertRaises(play_as.PlayAsMismatch):
            play_as.build(dataclasses.replace(TOXIN, accepted_clashes=accepted), self.maps, src, src + " - X",
                          self.ch)
        self.assertFalse(os.path.exists(os.path.join(self.maps, src + " - X")))

    def test_rebuilding_gives_the_same_files(self):
        src = GLA[8]
        first = {f: self.read(self.dst[src], f) for f in os.listdir(self.dst[src])}
        play_as.build(TOXIN, self.maps, src, TOXIN.copy_name(src), self.ch)
        self.assertEqual({f: self.read(self.dst[src], f) for f in os.listdir(self.dst[src])}, first)


if __name__ == "__main__":
    unittest.main()
