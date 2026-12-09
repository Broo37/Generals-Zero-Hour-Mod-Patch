"""Copies of udr's China Chaos Tank missions played as Tao, the Nuke General (build_play_as_tao.py)."""
import collections
import copy
import os
import re
import unittest

import build_lend_lease_fix as lend_lease
import build_play_as_tao as tao
from tests.paths import HAVE_CHAOS_INI
from tools import mapfile, mapswap

# per map, how many strings the swap changes, by kind (pinned from the first green run, 2026-12-09)
EXPECTED_CHANGES = {
    "China01 Chaos Tank": {"faction": 1, "object": 47, "param": 6},
    "China02 Chaos Tank": {"faction": 1, "object": 13, "team_unit": 4, "param": 7, "science": 4},
    "China03 Chaos Tank": {"faction": 1, "object": 18, "team_unit": 24, "param": 6, "science": 1},
    "China04 Chaos Tank": {"faction": 1, "object": 7, "team_unit": 8, "param": 9, "science": 3},
    "China05 Chaos Tank": {"faction": 1, "object": 26, "param": 6, "science": 2},
    "China06 Chaos Tank": {"faction": 1, "object": 14, "param": 2, "science": 9},
    "China07 Chaos Tank": {"faction": 1, "object": 29, "param": 2},
    "China08 Chaos Tank": {"faction": 1, "object": 12, "param": 6, "science": 5},
    "China09 Chaos Tank": {"faction": 1, "object": 102, "team_unit": 3, "param": 5, "science": 3},
    "China10 Chaos Tank": {"faction": 1, "object": 24, "param": 6, "science": 7},
    "China11 Chaos Tank": {"faction": 1, "object": 32, "team_unit": 4, "param": 6, "science": 1},
    "China12 Chaos Tank": {"faction": 1, "object": 41},
}


def map_path(name):
    return os.path.join(tao.MAPS_DIR, name, name + ".map")


def load(name):
    with open(map_path(name), "rb") as f:
        return mapfile.decompress_map(f.read())


HAVE_MAPS = HAVE_CHAOS_INI and os.path.exists(map_path("China01 Chaos Tank"))
SKIP = "Chaos or udr's China Chaos Tank maps not installed"
_CHAOS = []


def chaos():
    if not _CHAOS:
        _CHAOS.append(lend_lease.load_chaos())
    return _CHAOS[0]


def team_dicts(buf):
    """{team name: its dict's string entries}."""
    m = mapfile.MapFile(buf)
    for name, ver, ds, _de in m.chunks(m.body, len(buf)):
        if name != "SidesList":
            continue
        r = mapfile.Reader(buf, ds)
        for _ in range(r.i32()):
            m.read_dict(r)
            for _ in range(r.i32()):
                r.astr()
                r.astr()
                r.p += 16 + 1 + 4
                if ver >= 3:
                    r.astr()
                    r.p += 4 + 3
        out = {}
        for _ in range(r.i32() if ver >= 2 else 0):
            d = m.read_dict(r)
            out[d.get("teamName", "")] = d
        return out
    return {}


def factions(buf):
    return [(r.owner, r.value) for r in mapswap.string_refs(buf) if r.kind == "faction"]


def script_shape(buf):
    return [(s.side, s.name, s.group, s.active, s.oneshot, s.subroutine, s.delay, s.difficulties,
             [[(c.name, len(c.params)) for c in cl] for cl in s.conditions],
             [(a.name, len(a.params)) for a in s.actions], [(a.name, len(a.params)) for a in s.else_actions])
            for s in mapfile.iter_scripts(buf)]


def calls(buf):
    """(side, action, [param strings], [param ints]) of every condition and action."""
    return [(s.side, a.name, [p.str_value for p in a.params], [p.int_value for p in a.params])
            for s in mapfile.iter_scripts(buf)
            for a in [c for cl in s.conditions for c in cl] + s.actions + s.else_actions]


@unittest.skipUnless(HAVE_MAPS, SKIP)
class TaoNameTest(unittest.TestCase):
    def test_twin(self):
        self.assertEqual(tao.tao_name(chaos(), "Tank_ChinaTankDragon"), "Nuke_ChinaTankDragon")

    def test_stand_ins(self):
        for kwai, stand_in in tao.STAND_INS.items():
            with self.subTest(kwai):
                self.assertEqual(tao.tao_name(chaos(), kwai), stand_in)

    def test_chaos_spelling_wins(self):  # Review Focus 1
        self.assertEqual(tao.tao_name(chaos(), "tank_chinatankdragon"), "Nuke_ChinaTankDragon")

    def test_whitespace_is_kept(self):  # Review Focus 2
        self.assertEqual(tao.tao_name(chaos(), "Tank_ChinaPowerPlant\r"), "Nuke_ChinaPowerPlant\r")
        self.assertEqual(tao.tao_name(chaos(), " Tank_ChinaSentryTower "), " Nuke_ChinaGattlingCannon ")

    def test_leftover(self):
        self.assertIsNone(tao.tao_name(chaos(), "Tank_ChinaIndustrialPlant"))

    def test_unknown_name_stops_the_build(self):  # Review Focus 4
        with self.assertRaisesRegex(tao.TaoMismatch, "Tank_NoSuchThing"):
            tao.tao_name(chaos(), "Tank_NoSuchThing")

    def test_canonical(self):
        self.assertEqual(tao.canonical(chaos(), "nuke_science_artillerybarrage2"), "Nuke_SCIENCE_ArtilleryBarrage2")
        self.assertIsNone(tao.canonical(chaos(), "Nuke_NoSuchThing"))


@unittest.skipUnless(HAVE_MAPS, SKIP)
class CheckNamesTest(unittest.TestCase):
    def fake(self):
        ch = copy.copy(chaos())
        ch.ini = {k: dict(v) for k, v in chaos().ini.items()}
        return ch

    def test_installed_chaos_passes(self):
        tao.check_names(chaos())

    def test_a_missing_stand_in_stops_the_build(self):
        ch = self.fake()
        del ch.ini["Object"]["nuke_chinatankdevastator"]
        with self.assertRaisesRegex(tao.TaoMismatch, "Nuke_ChinaTankDevastator"):
            tao.check_names(ch)

    def test_a_missing_science_stops_the_build(self):
        ch = self.fake()
        del ch.ini["Science"]["science_nuke_artillerytraining"]
        with self.assertRaises(tao.TaoMismatch):
            tao.check_names(ch)

    def test_a_used_power_plant_slot_stops_the_build(self):
        ch = self.fake()
        key = "nuke_chinapowerplantcommandset"
        block = dict(ch.ini["CommandSet"][key])
        block["lines"] = list(block["lines"]) + ["  9 = Command_Sell"]
        ch.ini["CommandSet"][key] = block
        with self.assertRaisesRegex(tao.TaoMismatch, "9"):
            tao.check_names(ch)


@unittest.skipUnless(HAVE_MAPS, SKIP)
class PlayerSideTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.buf = load("China01 Chaos Tank")
        cls.refs = [r for r in mapswap.string_refs(cls.buf) if r.kind == "faction"]

    def test_finds_the_kwai_side(self):
        self.assertEqual(tao.player_side(self.buf), "Player")

    def test_refuses_a_map_without_kwai(self):
        kwai = next(r for r in self.refs if r.value == tao.KWAI)
        with self.assertRaisesRegex(tao.TaoMismatch, "none"):
            tao.player_side(mapswap.replace_strings(self.buf, {kwai.offset: "FactionChinaInfantryGeneral"}))

    def test_refuses_two_kwai_sides(self):
        other = next(r for r in self.refs if r.value and r.value != tao.KWAI)
        with self.assertRaises(tao.TaoMismatch):
            tao.player_side(mapswap.replace_strings(self.buf, {other.offset: tao.KWAI}))


@unittest.skipUnless(HAVE_MAPS, SKIP)
class SwapTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ch = chaos()
        cls.maps = {}
        for src in tao.SOURCES:
            before = load(src)
            after, changes = tao.play_as_tao(cls.ch, before)
            cls.maps[src] = (before, after, changes)

    def each(self):
        return [(src,) + triple for src, triple in self.maps.items()]

    def test_player_is_tao(self):
        for src, before, after, _changes in self.each():
            with self.subTest(map=src):
                player = tao.player_side(before)
                self.assertEqual([o for o, f in factions(after) if f == tao.TAO], [player])
                self.assertNotIn(tao.KWAI, [f for _o, f in factions(after)])

    def test_no_kwai_left(self):
        for src, _before, after, _changes in self.each():
            with self.subTest(map=src):
                left = [r.value for r in mapswap.string_refs(after) if r.value.strip().lower().startswith("tank_")]
                self.assertEqual(left, ["Tank_ChinaIndustrialPlant"] if src == "China06 Chaos Tank" else [])

    def test_kwai_bytes_left_are_only_labels(self):
        # WorldBuilder's object labels (uniqueID "Tank_ChinaTankDragon 2632", a few names) keep udr's text: no
        # script names them, and the game never reads a type from them
        for src, _before, after, _changes in self.each():
            with self.subTest(map=src):
                m = mapfile.MapFile(after)
                labels = set()
                for name, _v, ds, de in m.chunks(m.body, len(after)):
                    if name == "ObjectsList":
                        for _n, _ov, ods, _oe in m.chunks(ds, de):
                            r = mapfile.Reader(after, ods + 20)
                            r.astr()
                            for key, value, off in mapswap._dict_strings(m, r):
                                if key in ("uniqueID", "objectName", "waypointName"):
                                    labels.update(range(off + 2, off + 2 + len(value)))
                # inside a changeable string is fine too ("INTRO_tank_01"): test_no_kwai_left checks those
                refs = {i for r in mapswap.string_refs(after) for i in range(r.offset + 2, r.offset + 2 + len(r.value))}
                stray = [mm.start() for mm in re.finditer(rb"(?i)tank_", after) if mm.start() not in labels | refs]
                self.assertEqual(stray, [])
                label_values = [p.name for p in mapfile.placed(after) if p.name.lower().startswith("tank_")]
                names_in_scripts = {s for _side, _a, strs, _ints in calls(after) for s in strs}
                self.assertFalse(set(label_values) & names_in_scripts)

    def test_new_names_are_chaos_names(self):
        for src, _before, _after, changes in self.each():
            with self.subTest(map=src):
                for kind, _old, new in changes:
                    if kind != "faction":
                        self.assertEqual(tao.canonical(self.ch, new.strip()), new.strip())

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
                self.assertEqual(differ, sorted(("param" if k == "science" else k, o, n) for k, o, n in changes))

    def test_other_sides_sciences_untouched(self):  # Review Focus 3
        before, after, _changes = self.maps["China05 Chaos Tank"]
        others = {"GLA_NE", "GLA_SO", "GLA_WE", "PlyrGLA"}
        pick = lambda buf: [c for c in calls(buf) if c[1] in tao.SCIENCE_ACTIONS and c[2] and c[2][0] in others]
        self.assertTrue(pick(before))
        self.assertEqual(pick(after), pick(before))

    def test_player_sciences_use_tao_names(self):
        before, after, _changes = self.maps["China02 Chaos Tank"]
        player = tao.player_side(before)
        lines = [c for c in calls(after) if c[1] in tao.SCIENCE_ACTIONS and c[2] and c[2][0] == player]
        named = {s for c in lines for s in c[2][1:]}
        self.assertFalse(named & set(tao.SCIENCES))
        self.assertIn("Nuke_SCIENCE_ArtilleryBarrage2", named)

    def test_handed_over_units_are_tao(self):
        on_team = lambda buf, team: sorted({p.template for p in mapfile.placed(buf) if p.team == team})
        self.assertEqual(on_team(self.maps["China01 Chaos Tank"][1], "ExtraTanks2"),
                         ["Nuke_ChinaTankDevastator", "Nuke_ChinaTankDragon"])
        self.assertEqual(on_team(self.maps["China03 Chaos Tank"][1], "Team Extra Dozer B"), ["Nuke_ChinaVehicleDozer"])
        china09 = self.maps["China09 Chaos Tank"][1]
        self.assertEqual(on_team(china09, "Moe Riders"), ["Nuke_ChinaInfantryTankHunter"])
        self.assertEqual(team_dicts(china09)["Mel Riders"]["teamUnitType1"], "Nuke_ChinaVehicleDozer")

    def test_upgrade_buttons(self):
        lines = [(strs, ints[2]) for _s, a, strs, ints in calls(self.maps["China01 Chaos Tank"][1])
                 if a == "COMMANDBAR_ADD_BUTTON_OBJECTTYPE_SLOT"]
        self.assertIn((["Command_UpgradeChinaWGUraniumShells", "Nuke_ChinaPowerPlant", ""], 7), lines)
        self.assertIn((["Command_UpgradeChinaFusionReactors", "Nuke_ChinaPowerPlant", ""], 9), lines)

    def test_refuses_its_own_output(self):
        for src, _before, after, _changes in self.each():
            with self.subTest(map=src):
                with self.assertRaises(tao.TaoMismatch):
                    tao.play_as_tao(self.ch, after)

    def test_change_counts_are_pinned(self):
        for src, _before, _after, changes in self.each():
            with self.subTest(map=src):
                self.assertEqual(dict(collections.Counter(kind for kind, _o, _n in changes)), EXPECTED_CHANGES.get(src))


if __name__ == "__main__":
    unittest.main()
