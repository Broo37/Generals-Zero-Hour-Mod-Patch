"""Copies of udr's GLA Chaos Stealth missions played as the Salvage General (build_play_as_salvage.py)."""
import collections
import dataclasses
import os
import shutil
import tempfile
import types
import unittest

import build_lend_lease_fix as lend_lease
from build_play_as_salvage import (ACCEPTED_CLASHES, CC_TAGS, COMMENT, COPIES, EXPECTED_CLASHES, HIS_SIDES,
                                   KEPT_SIDES, LEFTOVERS, SALVAGE, SALVAGE_FACTION, SCIENCES, STAND_INS, TWIN_BUILDER,
                                   TWIN_LINES, TWINS)
from tests.paths import HAVE_CHAOS_INI
from tests.test_play_as_tao import calls, factions, script_shape
from tools import cameo_names, mapcopy, mapfile, mapswap, play_as, unit_lookup

GLA = tuple(f"GLA{n:02d} Chaos Stealth Ver2" for n in range(1, 13))
KASSAD = "FactionGLAStealthGeneral"
V1 = ("SuperweaponV1Strike", "ChinaCommandCenter", "SuperweaponNapalmStrike")
PHOS = ("SuperweaponGlaPhosphorBombingRun", "AmericaCommandCenter", "SuperweaponCarrierAirstrike")
SCAV = ("SuperweaponGlaSalvageScavenging", "AmericaCommandCenter", "SuperweaponSuperSpectreGunship")
# per map, how many strings the swap changes, by kind (the 2026-12-17 dry run): the Toxin copies' counts without their
# Rebel Ambush renames and unlocks, and one string fewer on GLA12 (the Flak Emplacement in an object list is a leftover);
# GLA03 and GLA11 hide Recon Vehicle Training, which becomes his Armored Vehicle Training (final review)
EXPECTED_CHANGES = {
    GLA[0]: {"faction": 1, "object": 31, "param": 3},
    GLA[1]: {"faction": 1, "object": 25, "team_unit": 1, "param": 3},
    GLA[2]: {"faction": 1, "object": 8, "param": 9, "science": 1},
    GLA[3]: {"faction": 1, "object": 17, "param": 3},
    GLA[4]: {"faction": 1, "object": 23, "param": 95},
    GLA[5]: {"faction": 1, "object": 67, "param": 43},
    GLA[6]: {"faction": 1, "object": 30},
    GLA[7]: {"faction": 2, "object": 19, "param": 4},
    GLA[8]: {"faction": 1, "object": 11},
    GLA[9]: {"faction": 1, "object": 48, "param": 44},
    GLA[10]: {"faction": 3, "object": 24, "science": 1},
    GLA[11]: {"faction": 1, "object": 11, "team_unit": 15, "param": 61},
}
# the human side of each map (the engine's rule), which is also its first Kassad side
PLAYERS = dict(zip(GLA, ["Player", "Player", "PlyrGLAChooseAGeneral", "PLAYER", "Player", "Player", "PLAYER", "PlyrGLA",
                         "ThePlayer", "ThePlayer", "PlyrGLA", "ThePlayer"]))


def gla_path(name):
    return os.path.join(play_as.MAPS_DIR, name, name + ".map")


def load_gla(name):
    with open(gla_path(name), "rb") as f:
        return mapfile.decompress_map(f.read())


def gla_ini(name):
    return mapcopy.read_map_ini(os.path.join(play_as.MAPS_DIR, name))


def kept_of(src):
    return SALVAGE.kept_sides.get(src, frozenset())


def his_of(src):
    return SALVAGE.his_sides.get(src, frozenset())


def swap(ch, src, buf=None):
    return play_as.play_as(ch, SALVAGE, load_gla(src) if buf is None else buf, kept=kept_of(src), his=his_of(src))


HAVE_GLA = HAVE_CHAOS_INI and all(os.path.exists(gla_path(s)) for s in GLA)
SKIP_GLA = "Chaos or udr's GLA Chaos Stealth Ver2 maps not installed"
_CHAOS = []


def chaos():
    if not _CHAOS:
        _CHAOS.append(lend_lease.load_chaos())
    return _CHAOS[0]


def stripped(value):
    return (value or "").strip()


def is_kassad(value):
    return value.strip().lower().startswith("slth_")


def templates_of(buf, side_or_team):
    """Counter of the templates placed on a side's teams, or on one team."""
    owners = mapfile.team_owners(buf)
    return collections.Counter(o.template for o in mapfile.placed(buf)
                               if side_or_team in (o.team, owners.get(o.team, o.team)))


class TableTest(unittest.TestCase):
    def test_table(self):
        g = SALVAGE
        self.assertEqual((g.label, g.map_word, g.faction, g.prefix, g.own_cc, g.side_bar, g.script_prefix),
                         ("Salvage", "Salvage", "FactionGLASalvageGeneral", "Salv_", "Salv_GLACommandCenter",
                          "Salv_SpecialPowerShortcutGLA", "PlayAsSalvage_"))
        self.assertEqual(SALVAGE_FACTION, g.faction)
        self.assertIs(g.source, play_as.KASSAD_SOURCE)
        self.assertIsNone(g.power_plant)
        self.assertEqual(g.copies[0], ("GLA01 Chaos Stealth Ver2", "GLA01 Chaos Salvage"))
        self.assertEqual(g.copies[11], ("GLA12 Chaos Stealth Ver2", "GLA12 Chaos Salvage"))
        self.assertEqual(len(g.copies), 12)
        self.assertEqual(COPIES, g.copies)
        self.assertEqual((g.no_fix, g.map_cc_tags, g.idle_sides, g.own_clashes), (frozenset(), {}, {}, []))

    def test_salvage_names(self):
        self.assertEqual(STAND_INS, {
            "Slth_GLATankScorpion": "Salv_GLATankMarauder",
            "Slth_GLAVehicleQuadCannon": "Salv_GLAVehicleQuadTank",
            "Slth_GLAVehicleRocketBuggy": "Salv_GLAVehicleWarTruck",
            "Slth_GLAVehicleBombTruck": "Salv_GLAVehicleScrapCar",
            "Slth_GLAVehicleBattleBus": "Salv_GLAVehicleCommandTruck",
            "Slth_GLAInfantryRocketSniper": "Salv_GLAInfantryTunnelDefender",
            "Slth_GLAInfantryFundamentalist": "Salv_GLAInfantryShotgunner",
            "Slth_GLAScudStorm": "Salv_GLABaikonurMissile",
            "Slth_GLAInfantryHijacker": "GLAInfantryHijacker",
            "Slth_GLAVehicleBiplane": "GLAVehicleBiplane"})
        self.assertIs(SALVAGE.stand_ins, STAND_INS)
        self.assertEqual(LEFTOVERS, {"Slth_GLAVehicleUnderminer", "Slth_Command_ConstructGLATankUnderminer",
                                     "Slth_GLAMachineGunSite", "Slth_GLAVehicleAdvancedBiplane",
                                     "Slth_GLAMissileStation"})
        self.assertIs(SALVAGE.leftovers, LEFTOVERS)
        self.assertEqual(SCIENCES, {"SCIENCE_TechnicalTraining": "SCIENCE_GLAArmoredVehicleTraining"})
        self.assertIs(SALVAGE.sciences, SCIENCES)
        self.assertEqual(KEPT_SIDES, {GLA[8]: {"TheEnemy", "TheEnemySub1", "TheEnemySub2", "example"}})
        self.assertIs(SALVAGE.kept_sides, KEPT_SIDES)
        self.assertEqual(HIS_SIDES, {GLA[1]: frozenset({"FauxPlayer", "FTWSTH"})})
        self.assertIs(SALVAGE.his_sides, HIS_SIDES)

    def test_karl_gerat_table(self):
        self.assertEqual(TWINS, {"Salv_GLABaikonurMissile": "Salv_GLAKarlGeratSuperweapon",
                                 "Salv_Command_ConstructGLAScudStorm": "Salv_Command_ConstructGLAKarlGeratSuperweapon"})
        self.assertIs(SALVAGE.twins, TWINS)
        self.assertEqual(TWIN_BUILDER, "Salv_GLAInfantryWorker")
        self.assertEqual(SALVAGE.twin_builder, TWIN_BUILDER)
        lines = {n: 1 for n in GLA[:6]} | {GLA[7]: 2, GLA[8]: 2, GLA[9]: 1}
        self.assertEqual(TWIN_LINES, lines)
        self.assertIs(SALVAGE.twin_lines, TWIN_LINES)
        self.assertEqual(sum(lines.values()), 11)

    def test_side_bar_table(self):
        g = SALVAGE
        self.assertEqual(CC_TAGS, {"ModuleTag_MineTrap01": "SuperweaponMineTrap"})
        self.assertIs(g.cc_tags, CC_TAGS)
        self.assertEqual(EXPECTED_CLASHES, [("SuperweaponGlaSalvageScavenging", "GLACommandCenter",
                                             "SuperweaponMineTrap")])
        self.assertIs(g.expected_clashes, EXPECTED_CLASHES)
        self.assertEqual(ACCEPTED_CLASHES, {GLA[0]: [V1], GLA[7]: [PHOS, SCAV], GLA[9]: [PHOS, SCAV],
                                            GLA[11]: [PHOS, SCAV, V1]})
        self.assertIs(g.accepted_clashes, ACCEPTED_CLASHES)
        self.assertEqual(g.fix_comment, COMMENT)


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos not installed")
class NamesTest(unittest.TestCase):
    def name(self, raw):
        return play_as.new_name(chaos(), SALVAGE, raw)

    def test_twin(self):
        self.assertEqual(self.name("Slth_GLABarracks"), "Salv_GLABarracks")
        self.assertEqual(self.name("Slth_Command_ConstructGLAScudStorm"), "Salv_Command_ConstructGLAScudStorm")
        self.assertEqual(self.name("Slth_GLAVehicleScudLauncher"), "Salv_GLAVehicleScudLauncher")

    def test_stand_ins(self):
        for kassad, stand_in in STAND_INS.items():
            with self.subTest(kassad):
                self.assertEqual(self.name(kassad), stand_in)
        # a stand-in beats a twin: Chaos has a Salv_ Quad Cannon name, but no button builds it
        self.assertIsNotNone(play_as.canonical(chaos(), "Salv_GLAVehicleQuadCannon"))
        build = {k.lower() for k in unit_lookup.buildable(chaos(), types.SimpleNamespace(template=SALVAGE_FACTION))}
        self.assertNotIn("salv_glavehiclequadcannon", build)

    def test_leftovers(self):
        for name in LEFTOVERS:
            with self.subTest(name):
                self.assertIsNone(self.name(name))

    def test_unknown_name_stops_the_build(self):
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "Slth_NoSuchThing"):
            self.name("Slth_NoSuchThing")

    def test_installed_chaos_passes(self):
        play_as.check_names(chaos(), SALVAGE)
        play_as.check_chaos(chaos(), SALVAGE)

    def test_scud_storm_button_builds_the_soyuz(self):
        buttons = chaos().ini["CommandButton"]
        self.assertEqual(cameo_names._first(buttons, "Salv_Command_ConstructGLAScudStorm", "Object"),
                         "Salv_GLABaikonurMissile")
        self.assertEqual(cameo_names._first(buttons, "Salv_Command_ConstructGLAKarlGeratSuperweapon", "Object"),
                         "Salv_GLAKarlGeratSuperweapon")

    def test_no_own_clash(self):   # Review Focus 2
        both = ["GLACommandCenter", "Salv_GLACommandCenter"]
        self.assertEqual(lend_lease.side_bar_clashes(chaos(), both, removed={"GLACommandCenter": set(CC_TAGS)},
                                                     side_bar="Salv_SpecialPowerShortcutGLA"), [])

    def test_his_sides_must_be_source_maps(self):
        bad = dataclasses.replace(SALVAGE, his_sides={"GLA13 Chaos Stealth Ver2": frozenset({"FauxPlayer"})})
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "his_sides"):
            play_as.check_chaos(chaos(), bad)


@unittest.skipUnless(HAVE_GLA, SKIP_GLA)
class HisSidesTest(unittest.TestCase):
    """GLA02: udr gave the side holding the intro base (FTWSTH) and the one sending the Quad reinforcements
    (FauxPlayer) the Salvage faction already (Review Focus 1)."""

    @classmethod
    def setUpClass(cls):
        cls.buf = load_gla(GLA[1])
        cls.his = HIS_SIDES[GLA[1]]

    def test_without_his_sides_gla02_stops(self):
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "already swapped"):
            play_as.player_side(SALVAGE, self.buf)

    def test_player_side_skips_his_sides(self):
        self.assertEqual(play_as.player_side(SALVAGE, self.buf, his=self.his), "Player")

    def test_a_named_side_must_have_his_faction(self):
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "PlyrGLA"):
            play_as.player_side(SALVAGE, self.buf, his=self.his | {"PlyrGLA"})

    def test_a_named_side_must_be_on_the_map(self):
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "NoSuchSide"):
            play_as.player_side(SALVAGE, self.buf, his=self.his | {"NoSuchSide"})

    def test_his_sides_stay_his(self):
        after = swap(chaos(), GLA[1], self.buf)[0]
        got = dict(factions(after))
        self.assertEqual({s: got[s].strip() for s in ("Player", "FauxPlayer", "FTWSTH")},
                         {s: SALVAGE_FACTION for s in ("Player", "FauxPlayer", "FTWSTH")})
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "already swapped"):
            play_as.player_side(SALVAGE, after, his=self.his)

    def test_the_intro_base_becomes_his(self):
        after = swap(chaos(), GLA[1], self.buf)[0]
        self.assertEqual(templates_of(after, "teamFTWSTH"), collections.Counter({
            "Salv_GLAInfantryRebel": 6, "Salv_GLAInfantryWorker": 2, "Salv_GLAVehicleTechnical": 2,
            "FakeGLACommandCenter": 1, "Salv_GLACommandCenter": 1, "Salv_GLABarracks": 1, "Salv_GLASupplyStash": 1}))
        quads = [stripped(r.value) for r in mapswap.string_refs(after)
                 if r.kind == "team_unit" and r.owner == "FauxPlayer" and stripped(r.value)]
        self.assertEqual(quads, ["Salv_GLAVehicleQuadTank"])


@unittest.skipUnless(HAVE_GLA, SKIP_GLA)
class SwapTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ch = chaos()
        cls.maps = {}
        for src in GLA:
            before = load_gla(src)
            after, changes = swap(cls.ch, src, before)
            cls.maps[src] = (before, after, changes)

    def each(self):
        return [(src,) + triple for src, triple in self.maps.items()]

    def test_player_side_is_the_human_side(self):
        for src, before, _after, _changes in self.each():
            with self.subTest(map=src):
                self.assertEqual(play_as.player_side(SALVAGE, before, kept_of(src), his=his_of(src)), PLAYERS[src])

    def test_refuses_its_own_output(self):
        for src, _before, after, _changes in self.each():
            with self.subTest(map=src), self.assertRaisesRegex(play_as.PlayAsMismatch, "already swapped"):
                play_as.player_side(SALVAGE, after, kept_of(src), his=his_of(src))

    def test_change_counts_are_pinned(self):
        counts = {src: dict(collections.Counter(kind for kind, _o, _n in changes))
                  for src, _b, _a, changes in self.each()}
        total = collections.Counter()
        for c in counts.values():
            total.update(c)
        self.assertEqual(total["faction"], 15)
        self.assertEqual(total["object"] + total["team_unit"] + total["param"], 595)
        self.assertEqual((total["science"], total["unlock"]), (2, 0))
        self.assertEqual(counts, EXPECTED_CHANGES)

    def test_sides_that_become_yours(self):
        extra = {GLA[1]: ["FauxPlayer", "FTWSTH"], GLA[7]: ["GLABase"], GLA[10]: ["POWs", "Late_Reinforcements"]}
        for src, _before, after, _changes in self.each():
            with self.subTest(map=src):
                mine = [o for o, f in factions(after) if f.strip() == SALVAGE_FACTION]
                self.assertEqual(sorted(mine), sorted([PLAYERS[src]] + extra.get(src, [])))
        enemy = [o for o, f in factions(self.maps[GLA[8]][1]) if f.strip() == KASSAD]
        self.assertEqual(sorted(enemy), ["TheEnemy", "TheEnemySub1", "TheEnemySub2"])

    def test_gla09_enemy_untouched(self):
        before, after, _changes = self.maps[GLA[8]]
        kept, owners = kept_of(GLA[8]), play_as.string_owners(before)
        old, new = mapswap.string_refs(before), mapswap.string_refs(after)
        mine = [(a, b) for a, b in zip(old, new) if owners[a.offset] and owners[a.offset] <= kept]
        self.assertEqual([b.value for _a, b in mine], [a.value for a, _b in mine])
        self.assertEqual(sum(1 for a, _b in mine if is_kassad(a.value)), 318)
        self.assertEqual(sum(1 for a, _b in mine if a.kind == "faction" and a.value.strip() == KASSAD), 3)

    def test_no_kassad_left(self):
        leftovers = {n.lower() for n in LEFTOVERS}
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

    def science_lines(self, src, action):
        """[(before call, after call)] of the player's lines of one science action."""
        before, after, _changes = self.maps[src]
        return [(b, a) for b, a in zip(calls(before), calls(after))
                if b[1] == action and b[2] and b[2][0] == PLAYERS[src]]

    def test_rank_powers(self):
        # Recon Vehicle Training (Kassad's rank-1 vehicle training) becomes his Armored Vehicle Training, the same slot
        # on his screen, so udr's GLA03 and GLA11 locks hold for him; no lock opens, every other line stays udr's
        seen, renamed = 0, []
        for src in GLA:
            for action in play_as.SCIENCE_ACTIONS:
                for b, a in self.science_lines(src, action):
                    with self.subTest(map=src, line=b):
                        if b[2][1].strip() == "SCIENCE_TechnicalTraining":
                            self.assertEqual((a[0], a[1], a[2][0], a[2][1].strip(), a[2][2:]),
                                             (b[0], b[1], b[2][0], "SCIENCE_GLAArmoredVehicleTraining", b[2][2:]))
                            renamed.append((src, action, b[2][2:]))
                        else:
                            self.assertEqual(a, b)
                        seen += 1
        self.assertGreater(seen, 100)
        self.assertEqual(renamed, [(GLA[2], "PLAYER_SCIENCE_AVAILABILITY", ["Hidden"]),
                                   (GLA[10], "PLAYER_SCIENCE_AVAILABILITY", ["Hidden"])])

    def test_no_kassad_science_left_where_he_has_his_own(self):
        # a power on Kassad's promotion screen that isn't on his stays in the player's lines only when he has nothing
        # like it: Rebel Ambush (he has no ambush)
        kassad = {s.lower() for s in play_as.renamable_sciences(self.ch, KASSAD)}
        his = {s.lower() for s in play_as.renamable_sciences(self.ch, SALVAGE_FACTION)}
        left = set()
        for src in GLA:
            for action in play_as.SCIENCE_ACTIONS:
                for _b, a in self.science_lines(src, action):
                    name = a[2][1].strip()
                    if name.lower() in kassad and name.lower() not in his:
                        left.add(name)
        self.assertEqual(left, {"SCIENCE_RebelAmbush1", "SCIENCE_RebelAmbush2", "SCIENCE_RebelAmbush3"})

    def test_stand_ins_where_udr_counts_them(self):
        def mine(src):
            return templates_of(self.maps[src][1], PLAYERS[src])

        self.assertEqual((mine(GLA[9])["GLAInfantryHijacker"], mine(GLA[9])["Slth_GLAInfantryHijacker"]), (3, 0))
        self.assertEqual({src: mine(src)["Salv_GLATankMarauder"] for src in (GLA[1], GLA[4], GLA[5])},
                         {GLA[1]: 4, GLA[4]: 2, GLA[5]: 6})
        self.assertEqual((mine(GLA[0])["Salv_GLAVehicleScrapCar"], mine(GLA[0])["Slth_GLAVehicleBombTruck"]), (3, 0))
        before, after, _changes = self.maps[GLA[4]]
        named = [(b, a) for b, a in zip(calls(before), calls(after))
                 if any(v.strip() == "Slth_GLAInfantryFundamentalist" for v in b[2])]
        self.assertEqual(len(named), 7)
        for b, a in named:
            self.assertEqual([v.strip() for v in a[2]],
                             ["Salv_GLAInfantryShotgunner" if v.strip() == "Slth_GLAInfantryFundamentalist"
                              else v.strip() for v in b[2]])

    def test_every_salvage_name_is_his_to_build(self):   # Review Focus 4
        objects = self.ch.ini["Object"]
        written = {new.strip() for _s, _b, _a, changes in self.each() for kind, _old, new in changes
                   if kind in ("object", "team_unit", "param") and new.strip().lower() in objects}
        his = {n for n in written if n.lower().startswith("salv_")}
        build = {k.lower() for k in unit_lookup.buildable(self.ch, types.SimpleNamespace(template=SALVAGE_FACTION))}
        self.assertEqual(sorted(t for t in his if t.lower() not in build), [])
        self.assertEqual(len(his), 31)   # 24 twins and 7 stand-ins of his
        for src, _before, after, _changes in self.each():
            with self.subTest(map=src):
                self.assertEqual([r for r in mapswap.string_refs(after)
                                  if stripped(r.value).lower() == "salv_glavehiclequadcannon"], [])


@unittest.skipUnless(HAVE_GLA, SKIP_GLA)
class TwinTest(unittest.TestCase):   # Review Focus 3
    @classmethod
    def setUpClass(cls):
        cls.ch = chaos()
        cls.maps = {}
        for src in GLA:
            swapped, _changes = swap(cls.ch, src)
            out, twins = play_as.add_twins(cls.ch, SALVAGE, swapped, kept_of(src))
            cls.maps[src] = (swapped, out, twins)

    def test_karl_twins_per_map(self):
        counts = {src: sum(1 for kind, _o, _n in twins if kind == "twin") for src, (_s, _o, twins) in self.maps.items()}
        self.assertEqual(counts, {src: TWIN_LINES.get(src, 0) for src in GLA})

    def test_twins_sit_after_their_lines(self):
        karl = {v: k for k, v in TWINS.items()}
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
                            self.assertEqual(stripped(prev.params[at].str_value), karl[stripped(a.params[at].str_value)])
                            self.assertEqual([(p.ptype, p.int_value, p.str_value) for k, p in enumerate(a.params) if k != at],
                                             [(p.ptype, p.int_value, p.str_value) for k, p in enumerate(prev.params) if k != at])
                self.assertEqual(found, TWIN_LINES.get(src, 0))

    def test_gla09_lock_twins(self):
        swapped, out, twins = self.maps[GLA[8]]
        locks = sorted((stripped(o), stripped(n)) for kind, o, n in twins if kind == "lock")
        self.assertEqual(locks, [("Slth_GLABuildingAirpad", "Salv_GLABuildingAirpad"),
                                 ("Slth_GLAScudStorm", "Salv_GLABaikonurMissile"),
                                 ("Slth_GLAScudStorm", "Salv_GLABaikonurMissile")])
        names = [stripped(a.params[0].str_value) for s in mapfile.iter_scripts(out) for a in s.actions + s.else_actions
                 if a.name == "TECHTREE_MODIFY_BUILDABILITY_OBJECT"]
        before = [stripped(a.params[0].str_value) for s in mapfile.iter_scripts(swapped)
                  for a in s.actions + s.else_actions if a.name == "TECHTREE_MODIFY_BUILDABILITY_OBJECT"]
        self.assertEqual(len(names), len(before) + 5)   # 3 lock copies, 2 Karl Gerat twins
        self.assertEqual(names.count("Salv_GLAKarlGeratSuperweapon"), 2)
        self.assertEqual(names.count("Slth_GLAVehicleUnderminer"), before.count("Slth_GLAVehicleUnderminer"))

    def test_gla12_lists_get_no_karl(self):
        swapped, out, twins = self.maps[GLA[11]]
        self.assertEqual((twins, out), ([], swapped))
        lines = [(a.name, stripped(a.params[1].str_value)) for s in mapfile.iter_scripts(out)
                 for a in [c for cl in s.conditions for c in cl] + s.actions
                 if any(stripped(p.str_value) == "Salv_GLABaikonurMissile" for p in a.params)]
        self.assertEqual(sorted(lines), [("BUILT_BY_PLAYER", "ThePlayer")]
                         + [("OBJECTLIST_ADDOBJECTTYPE", "Salv_GLABaikonurMissile")] * 3)


class FixMapIniTest(unittest.TestCase):
    def test_block(self):
        self.assertEqual(play_as.fix_map_ini(SALVAGE, None),
                         COMMENT + "\r\nObject GLACommandCenter\r\n  RemoveModule ModuleTag_MineTrap01\r\nEnd\r\n")
        for src in GLA:
            self.assertEqual(SALVAGE.tags_for(src), CC_TAGS)


@unittest.skipUnless(HAVE_GLA, SKIP_GLA)
class SideBarTest(unittest.TestCase):   # Review Focus 2
    @classmethod
    def setUpClass(cls):
        cls.ch = chaos()
        cls.maps = {}
        for src in GLA:
            before, ini = load_gla(src), gla_ini(src)
            swapped, _changes = swap(cls.ch, src, before)
            after = play_as.add_twins(cls.ch, SALVAGE, swapped, kept_of(src))[0]
            cls.maps[src] = (before, ini, after)

    def test_new_clashes_are_exactly_the_accepted_ones(self):
        for src in GLA:
            with self.subTest(map=src):
                before, ini, after = self.maps[src]
                fixed = play_as.fix_map_ini(SALVAGE, ini, tags=SALVAGE.tags_for(src))
                self.assertEqual(play_as.new_clashes(self.ch, SALVAGE, before, ini, after, fixed, kept_of(src),
                                                     his=his_of(src)),
                                 ACCEPTED_CLASHES.get(src, []))


BUILT = [GLA[0], GLA[1], GLA[7]]


@unittest.skipUnless(HAVE_GLA, SKIP_GLA)
class BuildTest(unittest.TestCase):
    """Builds three copies into a scratch Maps folder holding copies of udr's folders: GLA01 an accepted China clash
    and twin, GLA02 udr's Salvage sides, GLA08 a side handed over, two twins and the US clashes."""

    @classmethod
    def setUpClass(cls):
        cls.ch = chaos()
        cls.maps = tempfile.mkdtemp()
        cls.dst = {}
        for src in BUILT:
            shutil.copytree(os.path.join(play_as.MAPS_DIR, src), os.path.join(cls.maps, src))
            cls.dst[src] = play_as.build(SALVAGE, cls.maps, src, SALVAGE.copy_name(src), cls.ch)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.maps)

    def read(self, folder, fn):
        with open(os.path.join(folder, fn), "rb") as f:
            return f.read()

    def test_the_copy_holds_the_sources_files_renamed(self):
        for src in BUILT:
            with self.subTest(map=src):
                out = SALVAGE.copy_name(src)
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
                got = mapfile.decompress_map(self.read(self.dst[src], SALVAGE.copy_name(src) + ".map"))
                swapped = swap(self.ch, src)[0]
                self.assertEqual(got, play_as.add_twins(self.ch, SALVAGE, swapped, kept_of(src))[0])

    def test_map_ini(self):
        for src in BUILT:
            with self.subTest(map=src):
                text = mapcopy.read_map_ini(os.path.join(self.maps, src))
                got = self.read(self.dst[src], "map.ini").decode("latin-1")
                self.assertEqual(got, play_as.fix_map_ini(SALVAGE, text))
                self.assertIn("RemoveModule ModuleTag_MineTrap01", got)

    def test_a_wrong_twin_count_stops_the_build(self):
        src = GLA[0]
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "twin lines"):
            play_as.build(dataclasses.replace(SALVAGE, twin_lines={}), self.maps, src, src + " - X", self.ch)
        self.assertFalse(os.path.exists(os.path.join(self.maps, src + " - X")))

    def test_an_unaccepted_clash_stops_the_build(self):
        src = GLA[7]
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "AmericaCommandCenter"):
            play_as.build(dataclasses.replace(SALVAGE, accepted_clashes={}), self.maps, src, src + " - X", self.ch)
        self.assertFalse(os.path.exists(os.path.join(self.maps, src + " - X")))

    def test_an_accepted_clash_that_stops_happening_stops_the_build(self):
        src = GLA[1]
        with self.assertRaises(play_as.PlayAsMismatch):
            play_as.build(dataclasses.replace(SALVAGE, accepted_clashes={src: [V1]}), self.maps, src, src + " - X",
                          self.ch)
        self.assertFalse(os.path.exists(os.path.join(self.maps, src + " - X")))

    def test_rebuilding_gives_the_same_files(self):
        src = GLA[7]
        first = {f: self.read(self.dst[src], f) for f in os.listdir(self.dst[src])}
        play_as.build(SALVAGE, self.maps, src, SALVAGE.copy_name(src), self.ch)
        self.assertEqual({f: self.read(self.dst[src], f) for f in os.listdir(self.dst[src])}, first)


if __name__ == "__main__":
    unittest.main()
