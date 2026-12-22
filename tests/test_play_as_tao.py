"""Copies of udr's China Chaos Tank missions played as Tao, the Nuke General (build_play_as_tao.py)."""
import collections
import copy
import os
import re
import shutil
import struct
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
    "China06 Chaos Tank": {"faction": 1, "object": 15, "param": 2, "science": 7, "unlock": 16},   # + the plant
    "China07 Chaos Tank": {"faction": 1, "object": 29, "param": 2},
    "China08 Chaos Tank": {"faction": 1, "object": 12, "param": 6, "science": 5, "unlock": 10},
    "China09 Chaos Tank": {"faction": 1, "object": 102, "team_unit": 3, "param": 5, "science": 3, "unlock": 8,
                           "gift": 6},
    "China10 Chaos Tank": {"faction": 1, "object": 24, "param": 6, "science": 5, "unlock": 6},
    "China11 Chaos Tank": {"faction": 1, "object": 32, "team_unit": 4, "param": 6, "unlock": 4},
    "China12 Chaos Tank": {"faction": 1, "object": 41},
}


def map_path(name):
    return os.path.join(mapcopy.source_folder(tao.MAPS_DIR, name), name + ".map")


def load(name):
    with open(map_path(name), "rb") as f:
        return mapfile.decompress_map(f.read())


def ini_of(name):
    return mapcopy.read_map_ini(mapcopy.source_folder(tao.MAPS_DIR, name))


HAVE_MAPS = HAVE_CHAOS_INI and os.path.exists(map_path("China01 Chaos Tank"))
SKIP = "Chaos or udr's China Chaos Tank maps not installed"
_CHAOS = []


def chaos():
    if not _CHAOS:
        _CHAOS.append(lend_lease.load_chaos())
    return _CHAOS[0]


def team_dicts(buf):
    """{team name: its dict's string entries}."""
    return mapfile.teams(buf)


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

    def test_industrial_plant_becomes_his_research_plant(self):
        # the user, 2026-12-20: "i played as tao but in the map still kwai's industrial plant" (China06's civilian
        # base); his tech building of the same kind (needs the War Factory, sells upgrades, capturable)
        self.assertEqual(tao.tao_name(chaos(), "Tank_ChinaIndustrialPlant"), "Nuke_ChinaNuclearResearchPlant")
        self.assertEqual(tao.TAO_GENERAL.leftovers, frozenset())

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
            after, changes = tao.play_as_tao(cls.ch, before, tao.map_gifts(ini_of(src)))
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
                self.assertEqual(left, [])

    def test_china06_civilian_base_is_his(self):
        # udr's civilian Power Plant, Propaganda Center and Industrial Plant in China06's corner: all three Tao's
        before, after, _changes = self.maps["China06 Chaos Tank"]
        near = lambda buf: sorted((p.template, p.team, round(p.x), round(p.y)) for p in mapfile.placed(buf)
                                  if abs(p.x - 2300) < 150 and abs(p.y - 150) < 150 and p.team == "teamPlyrCivilian"
                                  and "China" in p.template)
        self.assertEqual([t for t, *_ in near(before)],
                         ["Tank_ChinaIndustrialPlant", "Tank_ChinaPowerPlant", "Tank_ChinaPropagandaCenter"])
        self.assertEqual(near(after), [("Nuke_ChinaNuclearResearchPlant", "teamPlyrCivilian", 2292, 98),
                                       ("Nuke_ChinaPowerPlant", "teamPlyrCivilian", 2371, 213),
                                       ("Nuke_ChinaPropagandaCenter", "teamPlyrCivilian", 2249, 158)])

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
                as_ref = {"science": "param", "unlock": "param", "gift": "param"}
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

    def test_spy_posts_keep_their_own_carpet_bomb(self):
        # China09's map.ini gives udr's spy posts the plain China carpet bomb, whose type Tao's side-bar Carpet Bomb
        # shares (a dead side-bar button once the player owns one). The copy moves the gift to Kwai's carpet bomb,
        # a type no button on Tao's side bar has: granted and hidden as udr wrote it, Tao's own Carpet Bomb apart
        before, after, _changes = self.maps["China09 Chaos Tank"]
        player = tao.player_side(before)
        gift = sorted((a, strs) for _s, a, strs, _i in calls(after)
                      if a in ("PLAYER_SCIENCE_AVAILABILITY", "PLAYER_GRANT_SCIENCE", "COMMANDBAR_ADD_BUTTON_OBJECTTYPE_SLOT")
                      and any("ChinaCarpetBomb" in s for s in strs))
        self.assertEqual(gift, sorted(
            [("PLAYER_SCIENCE_AVAILABILITY", [player, "SCIENCE_ChinaCarpetBomb", "Hidden"])] * 2
            + [("PLAYER_GRANT_SCIENCE", [player, "SCIENCE_ChinaCarpetBomb"])] * 2
            + [("COMMANDBAR_ADD_BUTTON_OBJECTTYPE_SLOT", ["Command_ChinaCarpetBomb", "ChineeseSpyPost", ""])] * 2))
        early = [r.value for r in mapswap.string_refs(after) if re.match(r"(?i)early_\w*carpetbomb", r.value.strip())]
        self.assertEqual(early, [])
        acquired = [strs for _s, a, strs, _i in calls(after) if a == "PLAYER_ACQUIRED_SCIENCE" and "CarpetBomb" in strs[1]]
        self.assertEqual(acquired, [[player, "Nuke_SCIENCE_ChinaCarpetBomb"]])   # udr's "has a carpet bomb" flag

    def test_gift_names_change_only_where_a_map_ini_gives_the_gift(self):
        for src in tao.SOURCES:
            if src == "China09 Chaos Tank":
                continue
            with self.subTest(map=src):
                before, after, _changes = self.maps[src]
                pick = lambda buf: [c for c in calls(buf) if any(s.lower().startswith("early_") for s in c[2])]
                self.assertEqual(pick(after), pick(before))
        self.assertTrue([c for c in calls(self.maps["China02 Chaos Tank"][1]) if "Early_SCIENCE_ChinaCarpetBomb" in c[2]])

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


def shape_of(a):
    """(name, type number, [(param type, int, real, string)]) of a condition or action."""
    return (a.name, a.type_value, [(p.ptype, p.int_value, round(p.real_value, 4), p.str_value) for p in a.params])


def inside(point, poly):
    """Whether (x, y) lies inside the polygon (even-odd rule)."""
    x, y = point
    hit = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


class TruckSim:
    """A frame model of the spare-truck scripts and udr's INTRODetonation, the way ScriptEngine::update runs them:
    timers count down one per frame first, then the scripts run in file order (the neutral side's loose scripts, then
    its INTRO group); a once-only script stops after it fires. The truck is driving, entered (this frame only), dead,
    or deleted (gone from the next frame). Only the conditions and actions these scripts use are modelled."""

    FPS = 30

    def __init__(self, buf):
        self.scripts = [s for s in mapfile.iter_scripts(buf) if s.name in tao.TRUCK_SCRIPTS + (tao.DETONATION,)]
        self.done, self.timers, self.flags, self.fired = set(), {}, {}, []
        self.frame, self.truck, self.entering, self.gone_at = 0, "driving", False, None

    def start_timer(self, name, seconds):   # what udr's camera script does with the last-shot timer
        self.timers[name] = round(seconds * self.FPS)

    def _gone(self):
        return self.truck == "dead" or (self.gone_at is not None and self.frame > self.gone_at)

    def _holds(self, c):
        v = [p.str_value or p.int_value for p in c.params]
        if c.name == "NAMED_ENTERED_AREA":
            return v == [tao.TRUCK, tao.BLAST] and self.entering
        if c.name == "NAMED_DESTROYED":
            return v == [tao.TRUCK] and self._gone()
        if c.name == "FLAG":
            return self.flags.get(v[0], 0) == c.params[1].int_value
        if c.name == "TIMER_EXPIRED":
            return v[0] in self.timers and self.timers[v[0]] < 1
        raise NotImplementedError(c.name)

    def _do(self, a):
        if a.name == "SET_FLAG":
            self.flags[a.params[0].str_value] = a.params[1].int_value
        elif a.name == "SET_MILLISECOND_TIMER":
            self.start_timer(a.params[0].str_value, a.params[1].real_value)
        elif a.name == "NAMED_DELETE" and a.params[0].str_value == tao.TRUCK and self.truck == "driving":
            self.gone_at = self.frame

    def step(self):
        self.frame += 1
        self.timers = {k: v - 1 if v >= 0 else v for k, v in self.timers.items()}
        for s in self.scripts:
            if s.name in self.done or not all(self._holds(c) for c in s.conditions[0]):
                continue
            self.fired.append((self.frame, s.name))
            self.done.add(s.name)
            for a in s.actions:
                self._do(a)
        self.entering = False

    def run(self, seconds):
        for _ in range(round(seconds * self.FPS)):
            self.step()

    def when(self, name):
        return [f for f, n in self.fired if n == name]


@unittest.skipUnless(HAVE_MAPS, SKIP)
class TruckFallbackTest(unittest.TestCase):
    """China01's intro waits for the GLA nuke truck to drive into its blast area; on Vanguard the Tao copy's truck dies
    on the way, and the intro stops on its last shot (docs/play-as-tao.md, "China01's nuke truck")."""

    @classmethod
    def setUpClass(cls):
        src = "China01 Chaos Tank"
        cls.udr = load(src)
        cls.before = tao.play_as_tao(chaos(), cls.udr, tao.map_gifts(ini_of(src)))[0]
        cls.after = tao.truck_fallback(cls.before)
        cls.scripts = {s.name: s for s in mapfile.iter_scripts(cls.after)}

    def test_only_china01(self):
        self.assertEqual(tao.TRUCK_MAPS, {"China01 Chaos Tank"})

    def test_four_once_only_scripts_first_on_the_neutral_side(self):
        new = list(mapfile.iter_scripts(self.after))[:4]
        self.assertEqual(tuple(s.name for s in new), tao.TRUCK_SCRIPTS)
        for s in new:
            with self.subTest(script=s.name):
                self.assertEqual((s.side, s.group, s.active, s.oneshot, s.subroutine, s.delay, s.difficulties),
                                 ("(neutral)", "", 1, 1, 0, 0, (1, 1, 1)))
                self.assertEqual((len(s.conditions), s.else_actions), (1, []))

    def test_nothing_else_changes(self):
        self.assertEqual(script_shape(self.after)[4:], script_shape(self.before))
        self.assertEqual(calls(self.after)[-len(calls(self.before)):], calls(self.before))
        self.assertEqual(mapfile.placed(self.after), mapfile.placed(self.before))
        self.assertEqual(mapfile.teams(self.after), mapfile.teams(self.before))
        self.assertEqual(mapfile.waypoints(self.after), mapfile.waypoints(self.before))
        self.assertEqual(mapfile.polygons(self.after), mapfile.polygons(self.before))
        mapswap.check_chunks(self.after)

    def test_arrival_uses_udrs_own_trigger(self):
        det = self.scripts[tao.DETONATION]
        got = self.scripts[tao.TRUCK_SCRIPTS[0]]
        self.assertEqual([shape_of(c) for c in got.conditions[0]], [shape_of(c) for c in det.conditions[0]])
        self.assertEqual([shape_of(a) for a in got.actions], [("SET_FLAG", 1, [(5, 0, 0.0, tao.ARRIVED), (8, 1, 0.0, "")])])

    def test_late_clock_and_late_delete(self):
        clock, late = self.scripts[tao.TRUCK_SCRIPTS[1]], self.scripts[tao.TRUCK_SCRIPTS[2]]
        self.assertEqual([shape_of(c) for c in clock.conditions[0]], [("TIMER_EXPIRED", 4, [(4, 0, 0.0, tao.LAST_SHOT)])])
        self.assertEqual([shape_of(a) for a in clock.actions],
                         [("SET_MILLISECOND_TIMER", 20, [(4, 0, 0.0, tao.LATE), (1, 0, 20.0, "")])])
        self.assertEqual([shape_of(c) for c in late.conditions[0]],
                         [("TIMER_EXPIRED", 4, [(4, 0, 0.0, tao.LATE)]), ("FLAG", 2, [(5, 0, 0.0, tao.ARRIVED), (8, 0, 0.0, "")])])
        self.assertEqual([shape_of(a) for a in late.actions], [("NAMED_DELETE", 71, [(14, 0, 0.0, tao.TRUCK)])])

    def test_spare_truck_replays_udrs_detonation(self):
        spare, det = self.scripts[tao.TRUCK_SCRIPTS[3]], self.scripts[tao.DETONATION]
        go = self.scripts["INTROSpawningRunningCivillians"]
        self.assertEqual([shape_of(c) for c in spare.conditions[0]],
                         [("NAMED_DESTROYED", 15, [(14, 0, 0.0, tao.TRUCK)]),
                          ("FLAG", 2, [(5, 0, 0.0, tao.ARRIVED), (8, 0, 0.0, "")]),
                          ("TIMER_EXPIRED", 4, [(4, 0, 0.0, tao.LAST_SHOT)])])
        relations = [a for a in go.actions if a.name == "TEAM_SET_OVERRIDE_RELATION_TO_PLAYER"]
        self.assertEqual([a.params[1].str_value for a in relations], ["Player", "PlyrCivilian"])
        attack = ("NAMED_ATTACK_AREA", 47, [(14, 0, 0.0, tao.SPARE), (9, 0, 0.0, tao.BLAST)])
        self.assertEqual(shape_of(det.actions[0])[2][1:], attack[2][1:])
        want = ([("CREATE_NAMED_ON_TEAM_AT_WAYPOINT", 40, [(14, 0, 0.0, tao.SPARE), (15, 0, 0.0, "CINE_ConvoyNuke"),
                                                          (3, 0, 0.0, "INTROGLANukeTruck"),
                                                          (7, 0, 0.0, "INTROGLANukeTruckPathEnd")])]
                + [shape_of(a) for a in relations] + [attack] + [shape_of(a) for a in det.actions[1:]])
        self.assertEqual([shape_of(a) for a in spare.actions], want)
        self.assertEqual([a.params[0].str_value for a in det.actions[2:4]], ["INTROGoToWhite", "INTROKillAllDelay"])
        # udr's lines are copied byte for byte, name keys included
        raw = lambda buf, a: buf[a.type_offset - 10:a.type_offset + struct.unpack_from("<i", buf, a.type_offset - 4)[0]]
        self.assertEqual([raw(self.after, a) for a in spare.actions[1:3] + spare.actions[4:]],
                         [raw(self.after, a) for a in relations + det.actions[1:]])

    def test_the_names_are_the_maps(self):
        placed = {p.name: p for p in mapfile.placed(self.after) if p.name}
        truck = placed[tao.TRUCK]
        self.assertEqual((truck.template, truck.team), ("CINE_ConvoyNuke", "INTROGLANukeTruck"))
        self.assertEqual(tao.canonical(chaos(), "CINE_ConvoyNuke"), "CINE_ConvoyNuke")
        self.assertNotIn(tao.SPARE, placed)
        self.assertNotIn(tao.SPARE, {v for _side, _a, strs, _ints in calls(self.before) for v in strs})
        spot = mapfile.waypoints(self.after)["INTROGLANukeTruckPathEnd"]
        area = [p for p in mapfile._polygon_triggers(self.after) if p.name == tao.BLAST]
        self.assertEqual(len(spot), 1)
        self.assertEqual(len(area), 1)
        self.assertTrue(inside(spot[0][:2], [pt[:2] for pt in area[0].points]))
        setters = [s.name for s in mapfile.iter_scripts(self.before) for a in s.actions
                   if a.name.startswith("SET_") and a.name.endswith("TIMER") and a.params[0].str_value == tao.LAST_SHOT]
        self.assertEqual(setters, ["INTROCameraMove10"])

    def test_refuses_its_own_output_and_other_maps(self):
        with self.assertRaisesRegex(tao.TaoMismatch, "already"):
            tao.truck_fallback(self.after)
        with self.assertRaises(tao.TaoMismatch):
            tao.truck_fallback(load("China02 Chaos Tank"))

    def test_refuses_a_changed_detonation(self):
        det = [s for s in mapfile.iter_scripts(self.before) if s.name == tao.DETONATION][0]
        timer = det.actions[2].params[0]   # INTROGoToWhite -> INTROGoToBlack, same length
        changed = mapswap.replace_strings(self.before, {timer.int_offset + 8: "INTROGoToBlack"})
        with self.assertRaisesRegex(tao.TaoMismatch, tao.DETONATION):
            tao.truck_fallback(changed)

    # the frame model: udr's last camera move starts at t=0 (the last-shot timer runs 8 s from there)
    def sim(self):
        s = TruckSim(self.after)
        s.start_timer(tao.LAST_SHOT, 8.0)
        return s

    def test_truck_arrives_udr_runs_the_scene(self):
        s = self.sim()
        s.run(6)
        s.entering = True
        s.step()
        s.truck = "dead"   # its own nuke
        s.run(60)
        self.assertEqual(s.when(tao.DETONATION), [6 * 30 + 1])
        self.assertEqual(s.when(tao.TRUCK_SCRIPTS[0]), [6 * 30 + 1])
        self.assertEqual(s.when(tao.TRUCK_SCRIPTS[2]) + s.when(tao.TRUCK_SCRIPTS[3]), [])

    def test_truck_dies_early_spare_waits_for_the_last_shot(self):
        s = self.sim()
        s.truck = "dead"
        s.run(30)
        self.assertEqual(s.when(tao.TRUCK_SCRIPTS[3]), [8 * 30])   # the frame the last-shot timer runs out
        self.assertEqual(s.when(tao.DETONATION), [])   # (the late delete still fires 20 s on: on a gone truck, a no-op)

    def test_truck_dies_late_spare_comes_at_once(self):
        s = self.sim()
        s.run(12)
        s.truck = "dead"
        s.run(30)
        self.assertEqual(s.when(tao.TRUCK_SCRIPTS[3]), [12 * 30 + 1])

    def test_truck_stuck_is_removed_and_replaced(self):
        s = self.sim()
        s.run(60)
        late = s.when(tao.TRUCK_SCRIPTS[2])
        self.assertEqual(late, [(8 + 20) * 30])
        self.assertEqual(s.when(tao.TRUCK_SCRIPTS[3]), [late[0] + 1])   # a deleted truck is gone from the next frame
        self.assertEqual(s.when(tao.DETONATION), [])


BLOCK_LINES = ["Object ChinaCommandCenter", "  RemoveModule ModuleTag_17", "  RemoveModule ModuleTag_22",
               "  RemoveModule ModuleTag_28", "End"]
# China09's map.ini, cut down to the spy post's power
SPY_POST = ("Object ChineeseSpyPost\r\n  KindOf = +CAPTURABLE \r\n AddModule\r\n"
            "  Behavior           = OCLSpecialPower ModuleTag_Bombers\r\n"
            "    SpecialPowerTemplate = Early_SuperweaponChinaCarpetBomb\r\n"
            "    OCL                  = SUPERWEAPON_ChinaCarpetBomb\r\n  End \r\n End\r\nEND\r\n")
MOVED = "    SpecialPowerTemplate = SuperweaponChinaCarpetBomb ; Play as Tao: was Early_SuperweaponChinaCarpetBomb\r\n"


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

    def test_map_gifts(self):
        self.assertEqual(tao.map_gifts(SPY_POST), ["Early_SuperweaponChinaCarpetBomb"])
        self.assertEqual(tao.map_gifts(SPY_POST.replace("Early_Superweapon", "EARLY_SUPERWEAPON")),
                         ["Early_SuperweaponChinaCarpetBomb"])
        self.assertEqual(tao.map_gifts(SPY_POST.replace("    SpecialPowerTemplate", "  ; SpecialPowerTemplate")), [])
        self.assertEqual(tao.map_gifts("Object ChinaAirfield\n  SpecialPowerTemplate = SuperweaponCarpetBomb\nEnd\n"),
                         [])   # China05's airfield: the US carpet bomb, a type not on Tao's side bar
        self.assertEqual(tao.map_gifts(None), [])

    def test_moves_a_gift_to_kwais_power(self):
        out = tao.fix_map_ini(SPY_POST)
        want = SPY_POST.replace("    SpecialPowerTemplate = Early_SuperweaponChinaCarpetBomb\r\n", MOVED)
        self.assertNotEqual(want, SPY_POST)
        self.assertTrue(out.startswith(want + "\r\n"))
        self.assertTrue(out.endswith("\r\n".join(BLOCK_LINES) + "\r\n"))
        self.assertEqual(tao.map_gifts(out), [])
        lf = tao.fix_map_ini(SPY_POST.replace("\r\n", "\n"))
        self.assertTrue(lf.startswith(want.replace("\r\n", "\n")))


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

    def test_a_gift_moved_onto_tao_side_bar_type_stops_the_build(self):
        old = "Early_SuperweaponChinaCarpetBomb"
        names = tao.GIFTS[old][1]
        with mock.patch.dict(tao.GIFTS, {old: ("Nuke_SuperweaponChinaCarpetBomb", names)}):
            with self.assertRaisesRegex(tao.TaoMismatch, "Nuke_SuperweaponChinaCarpetBomb"):
                tao.check_chaos(chaos())

    def test_gift_names_must_belong_to_the_two_powers(self):
        old, (new, names) = "Early_SuperweaponChinaCarpetBomb", tao.GIFTS["Early_SuperweaponChinaCarpetBomb"]
        for wrong in ({**names, "Early_SCIENCE_ChinaCarpetBomb": "SCIENCE_ArtilleryTraining"},
                      {**names, "Early_Command_ChinaCarpetBomb": "Command_ChinaArtilleryBarrage"},
                      {"Early_SCIENCE_ChinaCarpetBomb": "SCIENCE_ChinaCarpetBomb"}):
            with self.subTest(wrong=wrong), mock.patch.dict(tao.GIFTS, {old: (new, wrong)}):
                with self.assertRaises(tao.TaoMismatch):
                    tao.check_chaos(chaos())


@unittest.skipUnless(HAVE_MAPS, SKIP)
class MayOwnTest(unittest.TestCase):
    """What the player can come to own on a map besides its own builds: the side-bar check looks at all of it."""

    @classmethod
    def setUpClass(cls):
        cls.ch = chaos()
        cls.buf = load("China09 Chaos Tank")
        cls.player = tao.player_side(cls.buf)
        cls.ini = ini_of("China09 Chaos Tank")
        owners = mapfile.team_owners(cls.buf)
        cls.start = {o.template for o in mapfile.placed(cls.buf) if owners.get(o.team, o.team) == cls.player}

    def test_what_the_player_starts_with(self):
        self.assertLessEqual(self.start, tao.may_own(self.ch, self.buf, None, self.player))
        self.assertIn(tao.CC, self.start)

    def test_buildings_a_script_hands_over(self):   # udr's spy posts: TEAM_TRANSFER_TO_PLAYER
        self.assertNotIn("ChineeseSpyPost", self.start)
        self.assertIn("ChineeseSpyPost", tao.may_own(self.ch, self.buf, None, self.player))
        self.assertNotIn("ChineeseSpyPost", tao.may_own(self.ch, self.buf, None, "PlyrNobody"))

    def test_units_of_teams_a_script_hands_over(self):   # the spy posts' defenders
        units = {"ChinaInfantryTankHunter", "ChinaInfantryRedguard"}
        self.assertFalse(units & self.start)
        self.assertLessEqual(units, tao.may_own(self.ch, self.buf, None, self.player))
        self.assertFalse(units & tao.may_own(self.ch, self.buf, None, "PlyrNobody"))

    def test_map_ini_can_make_a_building_capturable(self):   # China09's map.ini: NuclearBunker +CAPTURABLE
        self.assertNotIn("NuclearBunker", tao.may_own(self.ch, self.buf, None, "PlyrNobody"))
        self.assertIn("NuclearBunker", tao.may_own(self.ch, self.buf, self.ini, "PlyrNobody"))
        self.assertNotIn("NuclearBunker", tao.may_own(self.ch, self.buf, self.ini.replace("+CAPTURABLE", "-CAPTURABLE"),
                                                      "PlyrNobody"))

    def test_named_buildings_a_script_hands_over(self):   # China06 hands its stadium to TargetableCivilian
        buf = load("China06 Chaos Tank")
        self.assertIn("SoccerStadiumSideBleachers", tao.may_own(self.ch, buf, None, "TargetableCivilian"))
        self.assertNotIn("SoccerStadiumSideBleachers", tao.may_own(self.ch, buf, None, "PlyrNobody"))


@unittest.skipUnless(HAVE_MAPS, SKIP)
class SideBarTest(unittest.TestCase):
    """Every power on Tao's side bar fires from a building that has it, on every copy."""

    def copy_of(self, src):
        """(udr's map, his map.ini, the copy's map, its map.ini), made the way build() makes them."""
        before, ini0 = load(src), ini_of(src)
        return before, ini0, tao.play_as_tao(chaos(), before, tao.map_gifts(ini0))[0], tao.fix_map_ini(ini0)

    def test_no_clash_kwai_did_not_have(self):
        # over everything the player can come to own: its start, what scripts hand it, what it can capture
        for src in tao.SOURCES:
            with self.subTest(map=src):
                self.assertEqual(tao.new_clashes(chaos(), *self.copy_of(src)), [])

    def test_new_clashes_sees_the_spy_posts(self):   # what China09 gave Tao before the gift was moved
        with mock.patch.dict(tao.GIFTS, clear=True):
            got = tao.new_clashes(chaos(), *self.copy_of("China09 Chaos Tank"))
        self.assertEqual(got, [("Nuke_SuperweaponChinaCarpetBomb", "ChineeseSpyPost", "Early_SuperweaponChinaCarpetBomb")])

    def test_no_clash_left_on_any_copy(self):
        ch = chaos()
        for src in tao.SOURCES:
            with self.subTest(map=src):
                before, _ini0, after, ini = self.copy_of(src)
                player = tao.player_side(before)
                owners = mapfile.team_owners(after)
                mine = {o.template for o in mapfile.placed(after) if owners.get(o.team, o.team) == player} | {tao.TAO_CC}
                self.assertIn(tao.CC, mine)
                extra = lend_lease.map_ini_powers(ini)
                self.assertTrue(lend_lease.side_bar_clashes(ch, mine, extra=extra, side_bar=tao.SIDE_BAR))
                self.assertEqual(lend_lease.side_bar_clashes(ch, mine, removed={tao.CC: set(tao.CC_TAGS)}, extra=extra,
                                                             side_bar=tao.SIDE_BAR), [])


BUILT = ["China01 Chaos Tank", "China09 Chaos Tank", "China10 Chaos Tank", "China11 Chaos Tank", "China12 Chaos Tank"]


@unittest.skipUnless(HAVE_MAPS and all(os.path.exists(map_path(s)) for s in BUILT), SKIP)
class BuildTest(unittest.TestCase):
    """Builds five copies into a scratch Maps folder holding copies of the real source folders: China09 has the spy
    posts' gift, China11 has no map.ini, China12 has "Map.ini" and udr's stray "China12 Chaos Tanka.map"."""

    @classmethod
    def setUpClass(cls):
        cls.ch = chaos()
        cls.maps = tempfile.mkdtemp()
        cls.dst = {}
        for src in BUILT:
            shutil.copytree(mapcopy.source_folder(tao.MAPS_DIR, src), os.path.join(cls.maps, src))
            cls.dst[src] = tao.build(cls.maps, src, tao.TAO_GENERAL.copy_name(src), cls.ch)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.maps)

    def read(self, folder, fn):
        with open(os.path.join(folder, fn), "rb") as f:
            return f.read()

    def test_the_copy_holds_the_sources_files_renamed(self):
        for src in BUILT:
            with self.subTest(map=src):
                out = tao.TAO_GENERAL.copy_name(src)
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
                got = mapfile.decompress_map(self.read(self.dst[src], tao.TAO_GENERAL.copy_name(src) + ".map"))
                gifts = tao.map_gifts(mapcopy.read_map_ini(os.path.join(self.maps, src)))
                want = tao.play_as_tao(self.ch, source, gifts)[0]
                if src in tao.TRUCK_MAPS:
                    want = tao.truck_fallback(want)
                self.assertEqual(got, want)
                self.assertEqual(tao.TRUCK_SCRIPTS[0] in {s.name for s in mapfile.iter_scripts(got)},
                                 src == "China01 Chaos Tank")
                with self.assertRaises(tao.TaoMismatch):
                    tao.player_side(got)

    def test_china10_drain_is_off(self):
        got = mapfile.decompress_map(self.read(self.dst["China10 Chaos Tank"], "China10 Chaos Nuke.map"))
        drain = [s.difficulties for s in mapfile.iter_scripts(got) if s.name.startswith("Score Degradation-")]
        self.assertEqual(drain, [(0, 0, 0)] * 10)

    def test_map_ini(self):
        for src in BUILT:
            with self.subTest(map=src):
                text = mapcopy.read_map_ini(os.path.join(self.maps, src))
                self.assertEqual(self.read(self.dst[src], "map.ini").decode("latin-1"), tao.fix_map_ini(text))
        self.assertIsNone(mapcopy.read_map_ini(os.path.join(self.maps, "China11 Chaos Tank")))
        spy = self.read(self.dst["China09 Chaos Tank"], "map.ini").decode("latin-1")
        self.assertIn("SpecialPowerTemplate = SuperweaponChinaCarpetBomb ; Play as Tao: was Early_", spy)

    def test_a_new_side_bar_clash_stops_the_build_before_it_writes(self):
        src = "China09 Chaos Tank"
        with mock.patch.dict(tao.GIFTS, clear=True), self.assertRaisesRegex(tao.TaoMismatch, "ChineeseSpyPost"):
            tao.build(self.maps, src, src + " - Clash", self.ch)
        self.assertFalse(os.path.exists(os.path.join(self.maps, src + " - Clash")))

    def test_rebuilding_gives_the_same_files(self):  # Review Focus 5
        src = "China01 Chaos Tank"
        first = {f: self.read(self.dst[src], f) for f in os.listdir(self.dst[src])}
        tao.build(self.maps, src, tao.TAO_GENERAL.copy_name(src), self.ch)
        self.assertEqual({f: self.read(self.dst[src], f) for f in os.listdir(self.dst[src])}, first)


class CopiesTest(unittest.TestCase):
    def test_all_twelve_missions(self):
        self.assertEqual(tao.COPIES[0], ("China01 Chaos Tank", "China01 Chaos Nuke"))
        self.assertEqual(len(tao.COPIES), 12)
        self.assertEqual(tao.DRAIN, {"China10 Chaos Tank"})


if __name__ == "__main__":
    unittest.main()
