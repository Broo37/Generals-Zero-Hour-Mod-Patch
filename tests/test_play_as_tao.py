"""Copies of udr's China Chaos Tank missions played as Tao, the Nuke General (build_play_as_tao.py)."""
import collections
import copy
import os
import re
import shutil
import tempfile
import unittest
from unittest import mock

import build_china10_no_drain as no_drain
import build_lend_lease_fix as lend_lease
import build_play_as_tao as tao
from tests.paths import HAVE_CHAOS_INI
from tools import mapcopy, mapfile, mapswap

# per map, how many strings the swap changes, by kind (pinned from the first green run, 2026-12-09)
EXPECTED_CHANGES = {
    "China01 Chaos Tank": {"faction": 1, "object": 47, "param": 6},
    "China02 Chaos Tank": {"faction": 1, "object": 13, "team_unit": 4, "param": 7, "science": 3, "unlock": 7},
    "China03 Chaos Tank": {"faction": 1, "object": 18, "team_unit": 24, "param": 6, "science": 1, "unlock": 5},
    "China04 Chaos Tank": {"faction": 1, "object": 7, "team_unit": 8, "param": 9, "science": 2, "unlock": 6},
    "China05 Chaos Tank": {"faction": 1, "object": 26, "param": 6, "science": 1},
    "China06 Chaos Tank": {"faction": 1, "object": 14, "param": 2, "science": 7, "unlock": 16},
    "China07 Chaos Tank": {"faction": 1, "object": 29, "param": 2},
    "China08 Chaos Tank": {"faction": 1, "object": 12, "param": 6, "science": 5, "unlock": 10},
    "China09 Chaos Tank": {"faction": 1, "object": 102, "team_unit": 3, "param": 5, "science": 3, "unlock": 8},
    "China10 Chaos Tank": {"faction": 1, "object": 24, "param": 6, "science": 5, "unlock": 6},
    "China11 Chaos Tank": {"faction": 1, "object": 32, "team_unit": 4, "param": 6, "unlock": 4},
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


def screen(faction):
    """Lower-case names of the sciences on a general's promotion screen."""
    return {s.lower() for s in tao.promotion_sciences(chaos(), faction)}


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
        del ch.ini["Science"]["nuke_science_chinacarpetbomb"]
        with self.assertRaises(tao.TaoMismatch):
            tao.check_names(ch)

    def test_renames_only_carry_kwais_own_locks(self):
        kwai, own = screen(tao.KWAI), screen(tao.TAO)
        for old, new in tao.SCIENCES.items():
            with self.subTest(old):
                self.assertIn(old.lower(), kwai)
                self.assertIn(new.lower(), own)

    def test_a_rename_kwai_never_had_stops_the_build(self):
        # Kwai can't buy Artillery Training, so udr's locks on it did nothing; renaming them would make them bite Tao
        with mock.patch.dict(tao.SCIENCES, {"SCIENCE_ArtilleryTraining": "SCIENCE_Nuke_ArtilleryTraining"}):
            with self.assertRaisesRegex(tao.TaoMismatch, "SCIENCE_ArtilleryTraining"):
                tao.check_names(chaos())


    def test_a_used_power_plant_slot_stops_the_build(self):
        ch = self.fake()
        key = "nuke_chinapowerplantcommandset"
        block = dict(ch.ini["CommandSet"][key])
        block["lines"] = list(block["lines"]) + ["  9 = Command_Sell"]
        ch.ini["CommandSet"][key] = block
        with self.assertRaisesRegex(tao.TaoMismatch, "9"):
            tao.check_names(ch)


@unittest.skipUnless(HAVE_MAPS, SKIP)
class PromotionScreenTest(unittest.TestCase):
    def test_kwai(self):
        kwai = screen(tao.KWAI)
        self.assertTrue({"science_artillerybarrage1", "science_v4artillerydrop"} <= kwai)
        self.assertFalse({"science_cashhack1", "science_artillerytraining", "science_clustermines"} & kwai)

    def test_tao(self):
        own = screen(tao.TAO)
        self.assertTrue({"science_cashhack1", "science_nukestrike", "nuke_science_artillerybarrage1"} <= own)
        self.assertNotIn("science_artillerybarrage1", own)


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
                    if kind not in ("faction", "unlock"):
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
                as_ref = {"science": "param", "unlock": "param"}
                self.assertEqual(differ, sorted((as_ref.get(k, k), o, n) for k, o, n in changes))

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

    def player_lines(self, src, action):
        """[(before call, after call)] of the player's lines of one science action, in file order."""
        before, after, _changes = self.maps[src]
        player = tao.player_side(before)
        return [(b, a) for b, a in zip(calls(before), calls(after)) if b[1] == action and b[2] and b[2][0] == player]

    def test_locks_kwai_never_felt_stay_off(self):
        # the user's pick (2026-12-09, option 2): a lock on a power Kwai can't buy did nothing in udr's missions, so
        # it does nothing for Tao either; locks on Kwai's own powers carry over
        kwai, own = screen(tao.KWAI), screen(tao.TAO)
        for src in tao.SOURCES:
            with self.subTest(map=src):
                for b, a in self.player_lines(src, "PLAYER_SCIENCE_AVAILABILITY"):
                    self.assertIn(b[2][2], ("Available", "Disabled", "Hidden"))
                    if b[2][1].lower() not in kwai and a[2][1].lower() in own:
                        self.assertEqual(a[2][2], "Available", b)
                    else:
                        self.assertEqual(a[2][2], b[2][2], b)

    def test_kwai_locks_carry_over(self):
        lines = self.player_lines("China06 Chaos Tank", "PLAYER_SCIENCE_AVAILABILITY")
        was = [b[2][1:] for b, _a in lines if b[2][1] == "SCIENCE_ArtilleryBarrage1"]
        now = [a[2][1:] for _b, a in lines if a[2][1] == "Nuke_SCIENCE_ArtilleryBarrage1"]
        self.assertTrue(was)
        self.assertEqual(now, [["Nuke_SCIENCE_ArtilleryBarrage1", av] for _s, av in was])

    def test_artillery_training_lock_stays_dead(self):
        for src in tao.SOURCES:
            with self.subTest(map=src):
                for b, a in self.player_lines(src, "PLAYER_SCIENCE_AVAILABILITY"):
                    self.assertNotEqual(a[2][1], "SCIENCE_Nuke_ArtilleryTraining")
                    if b[2][1] == "SCIENCE_ArtilleryTraining":
                        self.assertEqual(a, b)

    def test_grants_are_kept(self):  # udr's gifts: China10's and China11 Easy's Cluster Mines
        for src in ("China10 Chaos Tank", "China11 Chaos Tank"):
            with self.subTest(map=src):
                lines = self.player_lines(src, "PLAYER_GRANT_SCIENCE")
                self.assertIn("SCIENCE_ClusterMines", [a[2][1] for _b, a in lines])
                self.assertEqual([a for _b, a in lines], [b for b, _a in lines])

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


BLOCK_LINES = ["Object ChinaCommandCenter", "  RemoveModule ModuleTag_17", "  RemoveModule ModuleTag_22",
               "  RemoveModule ModuleTag_28", "End"]


class FixMapIniTest(unittest.TestCase):
    def test_appends_the_block_after_the_untouched_original(self):
        text = "Object GLAScudStorm\r\n  Buildable = No\r\nEnd"          # China02/03/07 end without a newline
        out = tao.fix_map_ini(text)
        self.assertTrue(out.startswith(text + "\r\n"))
        self.assertTrue(out.endswith("\r\n".join(BLOCK_LINES) + "\r\n"))
        self.assertEqual(out.count("RemoveModule"), 3)

    def test_keeps_lf_files_lf(self):
        out = tao.fix_map_ini("Object X\n  Buildable = No\nEnd\n")
        self.assertNotIn("\r", out)
        self.assertTrue(out.endswith("\n".join(BLOCK_LINES) + "\n"))

    def test_a_map_without_map_ini_gets_only_the_block(self):   # China11 has none
        out = tao.fix_map_ini(None)
        self.assertEqual([line for line in out.splitlines() if line and not line.startswith(";")], BLOCK_LINES)
        self.assertIn("build_play_as_tao.py", out.splitlines()[0])

    def test_refuses_a_map_ini_that_already_changes_a_tag(self):
        for tag in ("ModuleTag_17", "ModuleTag_22", "ModuleTag_28"):
            with self.subTest(tag), self.assertRaises(ValueError):
                tao.fix_map_ini(f"Object ChinaCommandCenter\r\n  RemoveModule {tag}\r\nEnd\r\n")
        with self.assertRaises(ValueError):
            tao.fix_map_ini(tao.fix_map_ini(None))

    def test_the_same_tag_on_another_object_is_fine(self):
        text = ("Object ChinaCommandCenter\r\n  BuildTime = 25.0\r\nEnd\r\n"         # China03's own block
                "Object ChinaBarracks\r\n  RemoveModule ModuleTag_17\r\nEnd\r\n"
                "; Object ChinaCommandCenter RemoveModule ModuleTag_28\r\n")
        self.assertTrue(tao.fix_map_ini(text).startswith(text))

    def test_a_map_ini_naming_kwai_stops_the_build(self):
        with self.assertRaisesRegex(tao.TaoMismatch, "Tank_ChinaWarFactory"):
            tao.fix_map_ini("Object Tank_ChinaWarFactory\nEnd\n")
        tao.fix_map_ini("; Tank_ChinaWarFactory\n")


@unittest.skipUnless(HAVE_MAPS, SKIP)
class ChaosTest(unittest.TestCase):
    def test_installed_chaos_passes(self):
        tao.check_chaos(chaos())

    def test_the_plain_command_centers_tags(self):
        mods = lend_lease.power_modules(chaos(), tao.CC)
        for tag, power in tao.CC_TAGS.items():
            self.assertEqual([p for t, p in mods if t == tag], [power])

    def test_a_moved_module_stops_the_build(self):
        fake = copy.copy(chaos())
        fake.ini = {k: dict(v) for k, v in chaos().ini.items()}
        cc = dict(fake.ini["Object"][tao.CC.lower()])
        lines, seen = [], None
        for line in cc["lines"]:
            if "ModuleTag_17" in line:
                seen = True
            elif seen and "SpecialPowerTemplate" in line:
                line, seen = line.replace("SuperweaponArtilleryBarrage", "SuperweaponClusterMines"), False
            lines.append(line)
        self.assertNotEqual(lines, cc["lines"])
        cc["lines"] = lines
        fake.ini["Object"][tao.CC.lower()] = cc
        with self.assertRaises(tao.TaoMismatch):
            tao.check_chaos(fake)


@unittest.skipUnless(HAVE_MAPS, SKIP)
class SideBarTest(unittest.TestCase):
    """Every power on Tao's side bar fires from a building that has it, on every copy."""

    def test_no_clash_left_on_any_copy(self):
        ch = chaos()
        for src in tao.SOURCES:
            with self.subTest(map=src):
                before = load(src)
                after, _changes = tao.play_as_tao(ch, before)
                ini = tao.fix_map_ini(mapcopy.read_map_ini(os.path.join(tao.MAPS_DIR, src)))
                player = tao.player_side(before)
                owners = mapfile.team_owners(after)
                mine = {o.template for o in mapfile.placed(after) if owners.get(o.team, o.team) == player} | {tao.TAO_CC}
                self.assertIn(tao.CC, mine)
                extra = lend_lease.map_ini_powers(ini)
                self.assertTrue(lend_lease.side_bar_clashes(ch, mine, extra=extra, side_bar=tao.SIDE_BAR))
                self.assertEqual(lend_lease.side_bar_clashes(ch, mine, removed={tao.CC: set(tao.CC_TAGS)}, extra=extra,
                                                             side_bar=tao.SIDE_BAR), [])


BUILT = ["China01 Chaos Tank", "China10 Chaos Tank", "China11 Chaos Tank", "China12 Chaos Tank"]


@unittest.skipUnless(HAVE_MAPS and all(os.path.exists(map_path(s)) for s in BUILT), SKIP)
class BuildTest(unittest.TestCase):
    """Builds four copies into a scratch Maps folder holding copies of the real source folders: China11 has no
    map.ini, China12 has "Map.ini" and udr's stray "China12 Chaos Tanka.map"."""

    @classmethod
    def setUpClass(cls):
        cls.ch = chaos()
        cls.maps = tempfile.mkdtemp()
        cls.dst = {}
        for src in BUILT:
            shutil.copytree(os.path.join(tao.MAPS_DIR, src), os.path.join(cls.maps, src))
            cls.dst[src] = tao.build(cls.maps, src, src + tao.SUFFIX, cls.ch)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.maps)

    def read(self, folder, fn):
        with open(os.path.join(folder, fn), "rb") as f:
            return f.read()

    def test_the_copy_holds_the_sources_files_renamed(self):
        for src in BUILT:
            with self.subTest(map=src):
                out = src + tao.SUFFIX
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
                source = load(src)
                if src in tao.DRAIN:
                    source = no_drain.stop_drain(source)[0]
                got = mapfile.decompress_map(self.read(self.dst[src], src + tao.SUFFIX + ".map"))
                self.assertEqual(got, tao.play_as_tao(self.ch, source)[0])
                with self.assertRaises(tao.TaoMismatch):
                    tao.player_side(got)

    def test_china10_drain_is_off(self):
        got = mapfile.decompress_map(self.read(self.dst["China10 Chaos Tank"], "China10 Chaos Tank - Tao.map"))
        drain = [s.difficulties for s in mapfile.iter_scripts(got) if s.name.startswith("Score Degradation-")]
        self.assertEqual(drain, [(0, 0, 0)] * 10)

    def test_map_ini(self):
        for src in BUILT:
            with self.subTest(map=src):
                text = mapcopy.read_map_ini(os.path.join(self.maps, src))
                self.assertEqual(self.read(self.dst[src], "map.ini").decode("latin-1"), tao.fix_map_ini(text))
        self.assertIsNone(mapcopy.read_map_ini(os.path.join(self.maps, "China11 Chaos Tank")))

    def test_rebuilding_gives_the_same_files(self):  # Review Focus 5
        src = "China01 Chaos Tank"
        first = {f: self.read(self.dst[src], f) for f in os.listdir(self.dst[src])}
        tao.build(self.maps, src, src + tao.SUFFIX, self.ch)
        self.assertEqual({f: self.read(self.dst[src], f) for f in os.listdir(self.dst[src])}, first)


class CopiesTest(unittest.TestCase):
    def test_all_twelve_missions(self):
        self.assertEqual(tao.COPIES[0], ("China01 Chaos Tank", "China01 Chaos Tank - Tao"))
        self.assertEqual(len(tao.COPIES), 12)
        self.assertEqual(tao.DRAIN, {"China10 Chaos Tank"})


if __name__ == "__main__":
    unittest.main()
