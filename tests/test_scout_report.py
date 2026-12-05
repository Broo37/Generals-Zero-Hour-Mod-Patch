"""Scout Report (docs/superpowers/specs/2026-12-04-scout-report-design.md): reading a mission, grouping the enemy,
grid cells and directions, the note, the picture; real-map checks run when udr's China Chaos Tank maps and Chaos v49
are installed."""
import collections
import functools
import os
import tempfile
import unittest

from tools import scout_report as sr
from tools.scout_mission import (Route, Side, Spawn, Team, Thing, Waypoint, enemy_sides, from_build_list, player_side,
                                 route)

GAME_DIR = r"C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
CHAOS_DIR = os.path.join(GAME_DIR, "GLM", "Shockwave Chaos Mod", "49")
MAPS_DIR = os.path.join(os.path.expanduser("~"), "Documents", "Command and Conquer Generals Zero Hour Data", "Maps")
CHINA06 = os.path.join(MAPS_DIR, "China06 Chaos Tank", "China06 Chaos Tank.map")
HAVE_REAL = os.path.exists(os.path.join(CHAOS_DIR, "!Shw_ini.gib")) and os.path.exists(CHINA06)


def thing(template, x, y, side="GLA", name="", team="teamGLA"):
    return Thing(template, name, team, side, x, y)


def info(name, category="vehicle", ground=None, air=None, hidden=False, disguised=False, hp=100.0):
    return sr.Info(name, name, category, ground, air, hidden, disguised, hp)


class FakeCatalog:
    """Catalog stand-in: Info by template from a dict (unknown templates are "other")."""

    def __init__(self, infos):
        self.infos = infos
        self.chaos = None

    def get(self, template):
        return self.infos.get(template, sr.Info(template, template, "other", None, None, False, False, None))


class FakeMission:
    def __init__(self, things, size=(1000.0, 1000.0), enemies=("GLA",), player="Me", spawns=(), routes=(),
                 scripts=(), waypoints=None):
        self.things, self.size, self.enemies = things, size, list(enemies)
        self.player = Side(player, "FactionChinaTankGeneral", True, [], list(enemies))
        self._spawns, self._routes, self.scripts = list(spawns), list(routes), list(scripts)
        self.waypoints = waypoints or {}
        self.name = "Test Mission"

    def enemy_things(self):
        return [t for t in self.things if t.side in self.enemies]

    def player_things(self):
        return [t for t in self.things if t.side == self.player.name]

    def spawns(self):
        return self._spawns

    def routes(self):
        return self._routes


class GridAndDirection(unittest.TestCase):
    def test_cell_is_column_from_west_row_from_north(self):
        size = (800.0, 800.0)
        self.assertEqual(sr.cell(0, 799, size), "A1")         # north-west corner
        self.assertEqual(sr.cell(799, 0, size), "H8")         # south-east corner
        self.assertEqual(sr.cell(250, 650, size), "C2")

    def test_cell_clamps_the_far_edges(self):
        self.assertEqual(sr.cell(800, 800, (800.0, 800.0)), "H1")
        self.assertEqual(sr.cell(-5, -5, (800.0, 800.0)), "A8")

    def test_direction_eight_ways_and_near(self):
        s = (500, 500)
        self.assertEqual(sr.direction(s, (500, 1000)), "north")
        self.assertEqual(sr.direction(s, (1000, 1000)), "north-east")
        self.assertEqual(sr.direction(s, (0, 500)), "west")
        self.assertEqual(sr.direction(s, (600, 100)), "south")
        self.assertEqual(sr.direction(s, (600, 550)), "at your start")


class Grouping(unittest.TestCase):
    def test_clusters_link_chains_and_keeps_far_apart(self):
        ts = [thing("a", 0, 0), thing("a", 100, 0), thing("a", 200, 0), thing("a", 900, 900)]
        got = sr.clusters(ts, 150)
        self.assertEqual([len(g) for g in got], [3, 1])

    def test_split_cuts_a_wide_bunch_until_it_fits(self):
        ts = [thing("a", x, 0) for x in range(0, 1300, 100)]          # 13 in a row, 1200 wide
        parts = sr.split(ts, 300)
        self.assertGreater(len(parts), 1)
        self.assertEqual(sum(len(p) for p in parts), len(ts))
        for p in parts:
            c = sr.centroid(p)
            self.assertLessEqual(max(sr.distance(c, (t.x, t.y)) for t in p), 300)

    def test_groups_are_numbered_closest_first_and_traps_are_left_out(self):
        cat = FakeCatalog({"tank": info("Tank", ground=150, hp=400), "site": info("Site", "defense", 225, 400),
                           "trap": info("Trap", "trap")})
        far = [thing("tank", 900, 900), thing("tank", 920, 900), thing("tank", 940, 900)]
        near = [thing("site", 300, 300)]
        traps = [thing("trap", 310, 300), thing("trap", 600, 600)]
        m = FakeMission(far + near + traps + [thing("tank", 50, 50, side="Me")])
        groups, loose = sr.enemy_groups(m, cat, (0, 0))
        self.assertEqual([g.number for g in groups], [1, 2])
        self.assertEqual([t.template for t in groups[0].things], ["site"])
        self.assertEqual(len(groups[1].things), 3)
        self.assertEqual(loose, [])
        self.assertEqual(len(sr.traps(m, cat)), 2)

    def test_two_lone_tanks_are_loose_but_a_lone_defense_is_numbered(self):
        cat = FakeCatalog({"tank": info("Tank", ground=150), "site": info("Site", "defense", 225)})
        m = FakeMission([thing("tank", 100, 100), thing("tank", 120, 100), thing("site", 800, 800)])
        groups, loose = sr.enemy_groups(m, cat, (0, 0))
        self.assertEqual([g.things[0].template for g in groups], ["site"])
        self.assertEqual(len(loose), 2)

    def test_strength_dots_compare_groups_and_unarmed_is_zero(self):
        cat = FakeCatalog({"big": info("Big", "defense", ground=100, hp=1000),
                           "small": info("Small", "defense", ground=100, hp=100),
                           "shop": info("Shop", "building", hp=2000)})
        m = FakeMission([thing("big", 100, 100), thing("small", 600, 600), thing("shop", 900, 100)])
        groups, _loose = sr.enemy_groups(m, cat, (0, 0))
        by = {g.things[0].template: g.strength for g in groups}
        self.assertEqual(by["big"], sr.DOTS)
        self.assertEqual(by["small"], 1)
        self.assertEqual(by["shop"], 0)

    def test_rows_merge_what_the_player_sees_as_one_kind(self):
        cat = FakeCatalog({"car": info("Scrap Car"), "carboom": info("Scrap Car", ground=5),
                           "tech1": info("Technical", ground=150), "tech2": info("Technical", ground=150)})
        got = sr.rows([thing("car", 0, 0), thing("carboom", 0, 0), thing("tech1", 0, 0), thing("tech2", 0, 0),
                       thing("tech2", 0, 0)], cat)
        self.assertEqual([(i.name, n) for i, n in got], [("Technical", 3), ("Scrap Car", 2)])
        self.assertEqual(got[1][0].ground, 5)                  # the armed twin's range is kept

    def test_start_is_the_biggest_bunch_of_the_players_things(self):
        m = FakeMission([thing("x", 100, 100, side="Me"), thing("x", 150, 100, side="Me"),
                         thing("x", 120, 140, side="Me"), thing("x", 900, 900, side="Me")])
        x, y, guessed = sr.start_point(m)
        self.assertFalse(guessed)
        self.assertAlmostEqual(x, 123.3, places=1)

    def test_start_without_player_things_is_a_guess(self):
        m = FakeMission([], waypoints={1: Waypoint(1, "Camera Start", 40, 60, ())})
        self.assertEqual(sr.start_point(m), (40, 60, True))
        self.assertEqual(sr.start_point(FakeMission([])), (500.0, 500.0, True))


class Stealth(unittest.TestCase):
    def test_innate_stealth_defaults_to_on(self):
        self.assertEqual(sr._stealth(["Behavior = StealthUpdate ModuleTag_03", "StealthDelay = 0", "End"]), "hidden")

    def test_innate_no_means_only_after_an_upgrade(self):
        self.assertEqual(sr._stealth(["Behavior = StealthUpdate M", "InnateStealth = No", "End"]), "")

    def test_disguise_and_no_module(self):
        self.assertEqual(sr._stealth(["Behavior = StealthUpdate M", "DisguisesAsTeam = Yes", "InnateStealth = Yes",
                                      "End"]), "disguised")
        self.assertIsNone(sr._stealth(["Behavior = AIUpdateInterface M", "End"]))


class Sides(unittest.TestCase):
    SIDES = [Side("(neutral)", "", False, [], []),
             Side("CINE_IntroChina", "FactionChina", True, [], []),
             Side("Player", "FactionChinaTankGeneral", True, [], ["BadGuys", "TargetableCivilian"]),
             Side("BadGuys", "FactionGLA", False, ["Helpers"], ["Player"]),
             Side("Helpers", "FactionGLA", False, [], ["Player"]),
             Side("TargetableCivilian", "FactionCivilian", True, [], ["Player"]),
             Side("Bystanders", "FactionGLA", False, [], [])]

    def test_player_is_the_tank_general_human_side(self):
        self.assertEqual(player_side(self.SIDES, []).name, "Player")

    def test_enemies_are_stated_either_way_without_civilians_or_film_sides(self):
        self.assertEqual(enemy_sides(self.SIDES, self.SIDES[2]), ["BadGuys", "Helpers"])

    def test_allies_of_the_enemy_count_too_unless_also_the_players(self):
        # Townes's base turrets are sides of their own that name no enemy, only Townes as an ally
        sides = self.SIDES + [Side("Turrets", "FactionAmerica", False, ["BadGuys"], []),
                              Side("Friends", "FactionChina", False, ["Player", "BadGuys"], []),
                              Side("CINE_Pals", "FactionGLA", False, ["BadGuys"], [])]
        self.assertEqual(enemy_sides(sides, sides[2]), ["BadGuys", "Helpers", "Turrets"])


class BuildList(unittest.TestCase):
    def test_initially_built_entries_join_the_start_and_the_rest_come_later(self):
        # Generals Challenge bases (and some of udr's) are AI build lists, not placed objects
        from tools.mapfile import BuildEntry
        placed = [thing("GLABarracks", 100, 100)]
        entries = [BuildEntry("GLA", "b1", "GLABarracks", 105, 100, True),       # the placed one itself
                   BuildEntry("GLA", "", "GLAStingerSite", 300, 300, True),
                   BuildEntry("GLA", "", "GLAPalace", 500, 500, False),
                   BuildEntry("GLA", "", "glabarracks", 102, 98, False)]         # a rebuild of the placed one
        start, later = from_build_list(entries, placed)
        self.assertEqual([(t.template, t.side, t.x, t.y) for t in start], [("GLAStingerSite", "GLA", 300, 300)])
        self.assertEqual([t.template for t in later], ["GLAPalace"])

    def test_the_note_lists_what_the_ai_builds_later(self):
        cat = FakeCatalog({"site": info("Stinger Site", "defense", 225, 400, hp=1000),
                           "palace": info("Palace", "building")})
        m = FakeMission([thing("site", 500, 900)])
        scout = {"catalog": cat, "start": (100, 100, False), "groups": [], "loose": [], "traps": [], "spawns": [],
                 "routes": [], "spots": [], "removed": [], "ini_changes": {}, "units": [], "counters": {},
                 "top_kinds": [], "later": [thing("palace", 0, 0), thing("palace", 9, 9), thing("site", 5, 5)]}
        text = sr.note_markdown("X", m, scout, "p.png", "December 4, 2026")
        self.assertIn("**The AI builds later** (its build list, not on the picture): Stinger Site ×1, Palace ×2.",
                      text)                                           # same kind order as the rest of the note


class Start(unittest.TestCase):
    def test_the_player_1_start_waypoint_comes_first(self):
        # Generals Challenge maps place no player units (maybe an invisible marker); the game starts you here
        m = FakeMission([thing("marker", 900, 900, side="Me")],
                        waypoints={1: Waypoint(1, "Cine_Start", 500, 500, ()),
                                   2: Waypoint(2, "Player_1_Start", 100, 120, ())})
        self.assertEqual(sr.start_point(m), (100, 120, False))

    def test_then_placed_units_then_any_start_waypoint(self):
        wps = {1: Waypoint(1, "Cine_Start", 500, 500, ())}
        self.assertEqual(sr.start_point(FakeMission([thing("tank", 900, 900, side="Me")], waypoints=wps)),
                         (900, 900, False))
        self.assertEqual(sr.start_point(FakeMission([], waypoints=wps)), (500, 500, True))


class Routes(unittest.TestCase):
    WPS = {1: Waypoint(1, "a", 0, 0, ("Loop",)), 2: Waypoint(2, "b", 100, 0, ("Loop",)),
           3: Waypoint(3, "c", 100, 100, ("Loop",)), 4: Waypoint(4, "d", 0, 500, ("Go",)),
           5: Waypoint(5, "e", 0, 900, ("Go",)), 6: Waypoint(6, "f", 50, 50, ())}

    def test_a_loop_is_found(self):
        r = route("Loop", self.WPS, [(1, 2), (2, 3), (3, 1)])
        self.assertTrue(r.loop)
        self.assertEqual(len(r.segments), 3)

    def test_a_one_way_route_and_links_off_the_label_are_dropped(self):
        r = route("Go", self.WPS, [(4, 5), (5, 6)])
        self.assertFalse(r.loop)
        self.assertEqual(r.segments, [((0, 500), (0, 900))])
        self.assertIsNone(route("Nope", self.WPS, [(4, 5)]))

    def test_route_info_ends_near_you(self):
        m = FakeMission([], routes=[Route("Go", [((900, 900), (500, 500)), ((500, 500), (100, 100))], False),
                                    Route("Ring", [((0, 0), (10, 0)), ((10, 0), (0, 0))], True)])
        got = sr.route_infos(m, (100, 120))
        self.assertEqual((got[0].start, got[0].end, got[0].near_you), ("H1", "A8", True))
        self.assertTrue(got[1].loop)
        self.assertFalse(got[1].near_you)


class Script(unittest.TestCase):
    def test_difficulty_text(self):
        self.assertEqual(sr.difficulty_text((1, 1, 1)), "")
        self.assertEqual(sr.difficulty_text((0, 1, 1)), "Normal + Hard")
        self.assertEqual(sr.difficulty_text((0, 0, 1)), "Hard")

    def test_spawns_add_up_by_cell_and_difficulty(self):
        sp = [Spawn("t1", "GLA", "WP1", 50, 950, [("Rebel", 4)], (1, 1, 1)),
              Spawn("t2", "GLA", "WP2", 60, 940, [("Rebel", 2), ("RPG", 1)], (1, 1, 1)),
              Spawn("t3", "GLA", "WP1", 50, 950, [("Tank", 3)], (0, 0, 1))]
        got = sr.spawn_points(FakeMission([], spawns=sp), (900, 100))
        self.assertEqual([(p.cell, p.times, dict(p.units), p.difficulties) for p in got],
                         [("A1", 2, {"Rebel": 6, "RPG": 1}, ""), ("A1", 1, {"Tank": 3}, "Hard")])
        self.assertEqual(got[0].direction, "north-west")

    def test_targets_are_found_by_script_name_on_any_side_or_by_a_template_the_player_owns(self):
        from tools.scout_notes import Target
        m = FakeMission([thing("OceanConventionCenter", 500, 500, side="Civ", name="Con"),
                         thing("ChinaCommandCenter", 100, 900, side="Me"),
                         thing("ChinaCommandCenter", 700, 700, side="Outpost")])      # not the player's: not it
        got = sr.target_spots(m, [Target("Con", "WIN: Convention Ctr", "win"), Target("Missing", "x", "win"),
                                  Target("ChinaCommandCenter", "KEEP: Command Ctr", "keep")])
        self.assertEqual(got, [("WIN: Convention Ctr", "win", 500, 500), ("KEEP: Command Ctr", "keep", 100, 900)])

    def test_off_map_lists_the_players_buildings_past_the_playable_edge(self):
        # every China Chaos Tank map hides a plain Command Center for the player just past the edge
        cat = FakeCatalog({"cc": info("Command Center", "building"), "pp": info("Power Plant", "building"),
                           "tank": info("Battle Master", "vehicle")})
        m = FakeMission([thing("cc", -184, 596, side="Me"), thing("cc", -50, 900, side="Me"),
                         thing("pp", 500, 500, side="Me"),                    # on the map: not listed
                         thing("tank", -100, 100, side="Me"),                 # a unit: it may drive in
                         thing("cc", -10, 10)])                               # the enemy's: not listed
        self.assertEqual(sr.off_map(m, cat), [("Command Center", "A4", 1), ("Command Center", "A1", 1)])

    def test_map_ini_changes_skip_buildable(self):
        text = "Object GLAStingerSite\n Buildable = No\nEnd\nObject GLATankScorpion\n MaxHealth = 9\nEnd\n"
        self.assertEqual(sr.map_ini_changes(text, {"GLAStingerSite", "GLATankScorpion", "Other"}),
                         {"GLATankScorpion": ["MaxHealth"]})
        self.assertEqual(sr.map_ini_changes("", {"X"}), {})

    def test_map_ini_changes_stop_at_a_nameless_block_list_module_changes_and_keep_the_given_order(self):
        # China12's map.ini: the Strategy Center only loses a module, then come the map's water and snow blocks,
        # which have no name; the same field twice is named once
        text = ("Object AmericaStrategyCenter\n  RemoveModule SpyTag_1 ; spy vision\nEnd\n\n"
                "WaterTransparency\n  TransparentWaterDepth = 3\nEnd\n"
                "Weather\n  SnowEnabled = Yes\nEnd\n"
                "Object AmericaParticleCannonUplink\n  ShroudRevealToAllRange = 300\n"
                "  ReplaceModule ModuleTag_31\n    Behavior = X ModuleTag_31_Override\n  End\n"
                "  CommandSet = A\n  CommandSet = B\nEnd\n")
        got = sr.map_ini_changes(text, ["AmericaParticleCannonUplink", "AmericaStrategyCenter"])
        self.assertEqual(list(got.items()),
                         [("AmericaParticleCannonUplink",
                           ["ShroudRevealToAllRange", "ReplaceModule ModuleTag_31", "Behavior", "CommandSet"]),
                          ("AmericaStrategyCenter", ["RemoveModule SpyTag_1"])])


class Note(unittest.TestCase):
    def test_note_has_the_vault_style_and_the_sections(self):
        cat = FakeCatalog({"site": info("Stinger Site", "defense", 225, 400, hp=1000),
                           "trap": info("Demo Trap", "trap"), "storm": info("SCUD Storm", "superweapon")})
        m = FakeMission([thing("site", 500, 900), thing("site", 520, 900), thing("trap", 100, 900),
                         thing("storm", 900, 900), thing("storm", 920, 900), thing("x", 100, 100, side="Me")])
        groups, loose = sr.enemy_groups(m, cat, (100, 100))
        scout = {"catalog": cat, "start": (100, 100, False), "groups": groups, "loose": loose,
                 "traps": sr.traps(m, cat), "spawns": [], "routes": [], "spots": [("Oil Derrick", "A8", 0, 0)] * 2,
                 "removed": [], "ini_changes": {}, "units": [("Nuke Cannon", 500.0)], "counters": {},
                 "top_kinds": []}
        text = sr.note_markdown("China99", m, scout, "China99 scout map.png", "December 4, 2026")
        self.assertTrue(text.startswith("# 🔭 China99 - Scout Report\n"))
        self.assertNotIn("\n---\n---", text)
        self.assertNotIn("**Off the map:**", text)
        scout["off_map"] = [("Command Center", "A7", 1), ("Power Plant", "A1", 2)]
        text = sr.note_markdown("China99", m, scout, "China99 scout map.png", "December 4, 2026")
        self.assertIn("**Off the map:** you also own Command Center (past the edge at A7), Power Plant ×2 (past the "
                      "edge at A1), most likely out of everyone's reach. A lose check that waits for all your "
                      "buildings to be gone most likely never fires while they stand.", text)
        for part in ("![[China99 scout map.png]]", "**Your start:** A8", "## 📋 Enemy at the Start",
                     "## 🎯 Groups, Closest First", "## 💣 Hidden Traps", "## 🚚 Enemy Moves",
                     "**⚠️ Superweapons:** SCUD Storm at H1 ×2", "Oil Derrick A8 ×2", "1 trap, invisible",
                     "**Shoots farther than its defenses (Stinger Site, 225):** Nuke Cannon (500)",
                     "- [ ] Hidden traps are where the note says"):
            self.assertIn(part, text)

    def test_without_answers_a_group_shows_its_reach_and_no_player_units(self):
        # Generals Challenge notes: analysis only, whatever general the player picks
        cat = FakeCatalog({"site": info("Stinger Site", "defense", 225, 400, hp=1000)})
        m = FakeMission([thing("site", 500, 900), thing("site", 520, 900), thing("site", 540, 900)])
        groups, loose = sr.enemy_groups(m, cat, (100, 100))
        scout = {"catalog": cat, "start": (100, 100, False), "groups": groups, "loose": loose, "traps": [],
                 "spawns": [], "routes": [], "spots": [], "removed": [], "ini_changes": {}, "units": [],
                 "counters": {}, "top_kinds": [], "answers": "every", "by_general": []}
        text = sr.note_markdown("GC Test", m, scout, "GC Test scout map.png", "December 4, 2026",
                                campaign="Shockwave Chaos v49 Generals Challenge",
                                opponent="Dr. Test (Toxin General)")
        self.assertIn("**Mission:** Test Mission (Shockwave Chaos v49 Generals Challenge)", text)
        self.assertIn("**Opponent:** Dr. Test (Toxin General)", text)
        self.assertIn("**Longest reach:** Stinger Site, 225 (stay outside it, or shoot from farther)", text)
        for gone in ("Nothing of yours", "Shoots farther", "## 🛠️ Your Answers"):
            self.assertNotIn(gone, text)

    def test_every_general_gets_a_folded_box_of_answers(self):
        # Generals Challenge: the player picks any general, so each one gets its own box, closed until clicked
        cat = FakeCatalog({"site": info("Stinger Site", "defense", 225, 400, hp=1000)})
        m = FakeMission([thing("site", 500, 900), thing("site", 520, 900), thing("site", 540, 900)])
        groups, loose = sr.enemy_groups(m, cat, (100, 100))
        tank = sr.GeneralAnswers("China Matryoshka-Tank (Tank)", [("Sharpshooter", 400.0), ("Object 279", 290.0)],
                                 {"site": [("Emperor Overlord", 93), ("Dragon Tank", 75)]})
        usa = sr.GeneralAnswers("USA Humvee (USA)", [("Humvee", 150.0)], {"site": []})
        scout = {"catalog": cat, "start": (100, 100, False), "groups": groups, "loose": loose, "traps": [],
                 "spawns": [], "routes": [], "spots": [], "removed": [], "ini_changes": {}, "units": [],
                 "counters": {}, "top_kinds": ["site"], "answers": "every", "by_general": [tank, usa]}
        text = sr.note_markdown("GC Test", m, scout, "p.png", "December 4, 2026")
        self.assertIn("## 🛠️ Your Answers (pick your general)", text)
        self.assertIn("**Longest reach:** Stinger Site, 225", text)          # groups stay general-free
        box = text[text.index("> [!tip]- China Matryoshka-Tank (Tank)"):]
        box = box[:box.index("\n\n")]                                         # one box ends at the first blank line
        for part in ("> | Enemy | Its range (ground / air) | Your best vs it (damage per second) |",
                     "> | Stinger Site | 225 / 400 | Emperor Overlord 93/s, Dragon Tank 75/s |",
                     "> **Longest ground reach:** Sharpshooter (400), Object 279 (290).",
                     "> **Shoots farther than the base's longest-reach defense (Stinger Site, 225):** "
                     "Sharpshooter (400), Object 279 (290)"):
            self.assertIn(part, box)
        self.assertNotIn("Humvee", box)
        self.assertIn("> [!tip]- USA Humvee (USA)", text)
        self.assertIn("> | Stinger Site | 225 / 400 | — |", text)
        self.assertIn("> **Nothing of this general's outranges the base's longest-reach defense (Stinger Site, "
                      "225).**", text)
        self.assertLess(text.index("China Matryoshka-Tank"), text.index("USA Humvee"))   # the given order

    def test_answers_must_be_own_or_every(self):
        with self.assertRaises(ValueError):
            sr.build_scout(None, None, answers=False)


@functools.lru_cache(maxsize=None)
def _real():
    from tools import cameo_names as cn
    from tools.scout_mission import Mission
    catalog = sr.Catalog(cn.Chaos(CHAOS_DIR, GAME_DIR))
    with open(CHINA06, "rb") as f:
        mission = Mission("China06 Chaos Tank", f.read())
    return catalog, mission


@unittest.skipUnless(HAVE_REAL, "needs Chaos v49 and udr's China06 Chaos Tank map")
class RealChina06(unittest.TestCase):
    def test_sides(self):
        _cat, m = _real()
        self.assertEqual(m.player.name, "PlyrChinaRedArmy")
        self.assertEqual(m.enemies, ["TheGLA", "SoccerMob"])

    def test_enemy_counts(self):
        cat, m = _real()
        kinds = collections.Counter(cat.get(t.template).category for t in m.enemy_things())
        self.assertEqual(kinds["trap"], 27)
        self.assertEqual(kinds["defense"], 22)
        names = collections.Counter(cat.get(t.template).name for t in m.enemy_things())
        self.assertEqual(names["Stinger Site"], 19)

    def test_chaos_numbers_for_the_stinger_site_and_hidden_kinds(self):
        cat, _m = _real()
        site = cat.get("GLAStingerSite")
        self.assertEqual((site.category, site.ground, site.air, site.hidden), ("defense", 225.0, 400.0, False))
        self.assertTrue(cat.get("GLADemoTrap").hidden)
        self.assertTrue(cat.get("Slth_GLAVehicleQuadCannon").hidden)
        self.assertTrue(cat.get("GLAVehicleBombTruck").disguised)
        self.assertEqual(cat.get("GLATankScorpion").ground, 150.0)          # a build stub reads its variation

    def test_a_shooting_building_is_a_defense_and_a_self_destruct_is_no_gun(self):
        cat, _m = _real()
        tech = cat.get("TechArtilleryPlatform")                       # TECH_BASE_DEFENSE, not FS_BASE_DEFENSE
        self.assertEqual((tech.category, tech.ground), ("defense", 400.0))
        bunker = cat.get("ChemicalBunker")                            # its only weapon: SuicideWeapon, range 1
        self.assertEqual((bunker.category, bunker.ground, bunker.air), ("building", None, None))
        self.assertEqual(cat.get("GLAVehicleBombTruck").ground, 1.0)  # a unit's short suicide attack stays

    def test_hand_written_notes_and_their_areas(self):
        from tools import scout_notes
        cat, m = _real()
        scout = sr.build_scout(cat, m, "", scout_notes.for_mission("China06"))
        self.assertEqual([(label, kind) for label, kind, _pts in scout["areas"]],
                         [("WIN: Black Lotus here", "win"), ("Alarm zone", "alarm")])
        win = scout["areas"][0][2]
        self.assertEqual(sr.cell(sum(x for x, _y in win) / len(win), sum(y for _x, y in win) / len(win), m.size),
                         "D1")
        text = sr.note_markdown("China06", m, scout, "p.png", "December 4, 2026")
        self.assertIn("## 🧭 How This Mission Plays", text)
        self.assertLess(text.index("## 🧭 How This Mission Plays"), text.index("## 📋 Enemy at the Start"))
        self.assertEqual(scout_notes.for_mission("China99"), {"lines": [], "areas": [], "targets": [], "glance": None,
                                                            "versions": {}})

    def test_start_and_picture(self):
        from tools import scout_picture
        cat, m = _real()
        scout = sr.build_scout(cat, m)
        self.assertEqual(sr.cell(scout["start"][0], scout["start"][1], m.size), "C8")
        self.assertEqual(scout["groups"][0].cell, "F7")
        self.assertEqual(scout["targets"], [])
        scout["targets"] = [("WIN: test", "win", 2000.0, 2000.0), ("", "keep", 1000.0, 1000.0),   # both rings draw
                            ("KEEP: off", "keep", -184.0, 596.0)]                                # China10's CC
        frame = scout_picture.Frame(m.size)
        x, y, off = scout_picture.on_map(frame, *frame.px(-184.0, 596.0))
        self.assertTrue(off)
        self.assertEqual(x, scout_picture.LEFT + scout_picture.EDGE)                  # pulled to the west edge
        self.assertEqual(scout_picture.on_map(frame, *frame.px(1000.0, 1000.0))[2], False)
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "pic.png")
            w, h = scout_picture.draw(m, scout, out, title="test")
            self.assertTrue(os.path.getsize(out) > 10000)
            self.assertEqual(w, scout_picture.LEFT + scout_picture.Frame(m.size).map_w + scout_picture.RIGHT)


CHALLENGE_GIB = os.path.join(CHAOS_DIR, "!Shw_Challenge.gib")
HAVE_CHALLENGE = os.path.exists(os.path.join(CHAOS_DIR, "!Shw_ini.gib")) and os.path.exists(CHALLENGE_GIB)


@functools.lru_cache(maxsize=None)
def _challenge(folder):
    import build_scout_report as bsr
    return bsr.challenge_job(CHALLENGE_GIB, folder)


@unittest.skipUnless(HAVE_CHALLENGE, "needs Chaos v49 with its Generals Challenge maps")
class RealChallenge(unittest.TestCase):
    def test_townes_turrets_are_enemies(self):
        m = _challenge("GC_LaserGeneral").mission
        self.assertEqual(m.player.name, "PlyrGLA")
        self.assertEqual(m.enemies[0], "PlyrAmericaLaserGeneral")
        self.assertIn("TurretsA1", m.enemies)
        self.assertIn("TurretsD2", m.enemies)

    def test_thrax_starts_you_at_player_1_start_and_answers_for_every_general(self):
        cat, _m = _real() if HAVE_REAL else (None, None)
        job = _challenge("GC_ChemGeneral")
        self.assertEqual((job.title, job.opponent, job.answers), ("GC Thrax", "Dr. Thrax (Toxin General)", "every"))
        self.assertTrue(job.ini)                      # map.ini comes out of the archive too
        if cat is None:
            return
        from tools import unit_lookup as ul
        scout = sr.build_scout(cat, job.mission, job.ini, answers=job.answers)
        self.assertEqual(sr.cell(scout["start"][0], scout["start"][1], job.mission.size), "B8")
        self.assertFalse(scout["start"][2])
        self.assertEqual((scout["units"], scout["counters"]), ([], {}))
        self.assertTrue(scout["groups"])
        self.assertEqual([a.label for a in scout["by_general"]], [g.label for g in ul.generals(cat.chaos)])
        self.assertEqual(len(scout["by_general"]), 15)
        tank = next(a for a in scout["by_general"] if a.label == "China Matryoshka-Tank (Tank)")
        self.assertEqual(tank.units[0], ("Sharpshooter", 400.0))
        self.assertEqual(set(tank.counters), set(scout["top_kinds"]))
        self.assertTrue(all(tank.counters[t] for t in scout["top_kinds"]))

    def test_every_hand_note_area_is_on_its_map(self):
        # a renamed trigger area would silently drop off the picture; China maps are checked when installed
        import build_scout_report as bsr
        from tools import mapfile, scout_notes
        for key, notes in scout_notes.NOTES.items():
            if key.startswith("GC_"):
                mission = _challenge(key).mission
            else:
                name = f"{key} Chaos Tank"
                if not os.path.isdir(os.path.join(MAPS_DIR, name)):
                    continue
                mission = bsr.china_job(MAPS_DIR, name).mission
            polys = mapfile.polygons(mission.buf)
            for a in notes["areas"]:
                self.assertIn(a.polygon, polys, f"{key}: {a.polygon}")
                self.assertIn(a.kind, ("win", "lose", "alarm"))
            targets = notes.get("targets", [])
            self.assertEqual(len(sr.target_spots(mission, targets)), len(targets), f"{key}: a target is not on the map")
            self.assertTrue(all(t.kind in ("win", "keep") for t in targets), key)
            self.assertTrue(notes["lines"], key)
        self.assertEqual({f for f, _t, _w in bsr.CHALLENGE} - set(scout_notes.NOTES), set())

    def test_all_nine_challenge_maps_load(self):
        import build_scout_report as bsr
        self.assertEqual(len(bsr.CHALLENGE), 9)
        for folder, _title, _who in bsr.CHALLENGE:
            m = _challenge(folder).mission
            self.assertTrue(m.enemies, folder)
            self.assertTrue(m.waypoint("Player_1_Start"), folder)


class Index(unittest.TestCase):
    def test_index_lists_notes_and_the_opponent_column_only_when_known(self):
        import build_scout_report as bsr
        e = {"note": "GC Thrax - Scout Report", "enemy": 9, "defenses": 2, "traps": 0, "supers": "SCUD Storm",
             "who": "Dr. Thrax (Toxin General)"}
        text = bsr.index_markdown("Generals Challenge - Scout Reports", "Shockwave Chaos v49 Generals Challenge",
                                  [e], "December 4, 2026")
        self.assertTrue(text.startswith("# 🔭 Generals Challenge - Scout Reports\n"))
        self.assertIn("| [[GC Thrax - Scout Report]] | Dr. Thrax (Toxin General) | 9 | 2 | 0 | SCUD Storm |", text)
        china = bsr.index_markdown("China Chaos Tank - Scout Reports", "udr's China Chaos Tank (Tank General)",
                                   [dict(e, note="China06 - Scout Report", who="", supers="")], "December 4, 2026")
        self.assertIn("| [[China06 - Scout Report]] | 9 | 2 | 0 | — |", china)
        self.assertNotIn("Opponent", china)
        self.assertNotIn("At a Glance", china)                 # only when the notes have one

    def test_at_a_glance_table_comes_first(self):
        import build_scout_report as bsr
        from tools import scout_notes
        e = {"note": "China06 - Scout Report", "title": "China06", "enemy": 9, "defenses": 2, "traps": 0,
             "supers": "", "who": "", "glance": scout_notes.Glance("Walk in", ("One.", "Two."))}
        text = bsr.index_markdown("China Chaos Tank - Scout Reports", "udr's China Chaos Tank (Tank General)",
                                  [e, dict(e, note="China07 - Scout Report", title="China07", glance=None)],
                                  "December 4, 2026")
        self.assertIn("| Mission | To win | Worth knowing |", text)
        self.assertIn("| [[China06 - Scout Report\\|China06]] | Walk in | • One.<br>• Two. |", text)
        self.assertNotIn("China07]] |", text)                  # a mission with no glance gets no row
        self.assertLess(text.index("## 🎯 At a Glance"), text.index("## 🗺️ Missions"))

    def test_every_china_mission_has_a_glance(self):
        from tools import scout_notes
        self.assertEqual(sorted(scout_notes.GLANCE), [f"China{n:02d}" for n in range(1, 13)])
        for key, g in scout_notes.GLANCE.items():
            self.assertTrue(g.win, key)
            self.assertTrue(1 <= len(g.tips) <= 3, key)
            for text in (g.win, *g.tips):
                self.assertNotIn("|", text, key)               # would break the table
                self.assertNotIn("\n", text, key)
            self.assertEqual(scout_notes.for_mission(key)["glance"], g)
        self.assertIsNone(scout_notes.for_mission("China99")["glance"])

    def test_pictures_share_one_folder(self):
        import build_scout_report as bsr
        self.assertEqual(bsr.picture_name("GC Thrax"), "GC Thrax scout map.png")
        self.assertEqual(bsr.note_name("China06"), "China06 - Scout Report")
        self.assertEqual(bsr.PICTURES, "Scout Maps")


if __name__ == "__main__":
    unittest.main()
