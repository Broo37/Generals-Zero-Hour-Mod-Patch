"""Scout Report (docs/superpowers/specs/2026-12-04-scout-report-design.md): reading a mission, grouping the enemy,
grid cells and directions, the note, the picture; real-map checks run when udr's China Chaos Tank maps and Chaos v49
are installed."""
import collections
import functools
import os
import re
import tempfile
import unittest

from tools import mapcopy
from tools import scout_report as sr
from tools.scout_mission import (Route, Side, Spawn, Team, Thing, Waypoint, enemy_sides, from_build_list, player_side,
                                 route)

GAME_DIR = r"C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
CHAOS_DIR = os.path.join(GAME_DIR, "GLM", "Shockwave Chaos Mod", "49")
MAPS_DIR = os.path.join(os.path.expanduser("~"), "Documents", "Command and Conquer Generals Zero Hour Data", "Maps")
CHINA06 = os.path.join(mapcopy.source_folder(MAPS_DIR, "China06 Chaos Tank"), "China06 Chaos Tank.map")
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
             Side("CINE_IntroChina", "FactionChina", False, [], []),
             Side("Player", "FactionChinaTankGeneral", True, [], ["BadGuys", "TargetableCivilian"]),
             Side("BadGuys", "FactionGLA", False, ["Helpers"], ["Player"]),
             Side("Helpers", "FactionGLA", False, [], ["Player"]),
             Side("TargetableCivilian", "FactionCivilian", True, [], ["Player"]),
             Side("Bystanders", "FactionGLA", False, [], [])]

    def test_player_is_the_tank_general_human_side(self):
        self.assertEqual(player_side(self.SIDES, []).name, "Player")

    def test_player_is_the_first_human_side_like_the_engine(self):
        # PlayerList::newGame: with no network game the first side marked human becomes the local player, even when
        # a later human side owns more placed objects (GLA01: "Player" before "EastSideForces" and its 8 Technicals)
        sides = [Side("(neutral)", "", False, [], []),
                 Side("Player", "FactionGLAStealthGeneral", True, [], ["Chinese"]),
                 Side("Chinese", "FactionChina", False, [], ["Player"]),
                 Side("EastSideForces", "FactionGLA", True, [], ["Chinese"])]
        things = [thing("GLAVehicleTechnical", 10 * i, 10, side="EastSideForces") for i in range(8)]
        self.assertEqual(player_side(sides, things).name, "Player")

    def test_no_side_is_skipped_by_its_name_or_faction(self):
        # the engine looks only at the human mark: a film or civilian side marked human first would be the player
        # (no real map does this; all 54 have the player as their first human side)
        sides = [Side("(neutral)", "", False, [], []),
                 Side("CINE_Intro", "FactionCivilian", True, [], []),
                 Side("Player", "FactionGLAStealthGeneral", True, [], [])]
        self.assertEqual(player_side(sides, []).name, "CINE_Intro")

    def test_without_a_human_side_the_first_named_side_plays(self):
        # PlayerList::newGame: "Map has no human player... picking first nonneutral player for control"
        sides = [Side("(neutral)", "", False, [], []), Side("Alpha", "FactionChina", False, [], []),
                 Side("Beta", "FactionGLA", False, [], [])]
        self.assertEqual(player_side(sides, []).name, "Alpha")
        self.assertRaises(ValueError, player_side, [Side("(neutral)", "", False, [], [])], [])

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

    def test_things_past_the_edge_and_crates_are_never_the_start(self):
        # GLA12 Stealth: the player owns only an off-map Command Center and Black Market and a loose crate; the
        # starting army comes by script, so the start is a guess from a start waypoint, not the hidden base, and not
        # one named for a single difficulty (EASY_Starting_Bonus_Team is where Easy's extra team appears)
        hidden = [thing("GLACommandCenter", 300 + i, -400, side="Me") for i in range(3)]
        m = FakeMission(hidden + [thing("SalvageCrate", 50, 950, side="Me")],
                        waypoints={1: Waypoint(1, "EASY_Starting_Bonus_Team", 150, 160, ()),
                                   2: Waypoint(2, "Spawn_Starting_CombatBike", 70, 60, ())})
        self.assertEqual(sr.start_point(m), (70, 60, True))
        m = FakeMission([], waypoints={1: Waypoint(1, "HARD_Start", 150, 160, ())})
        self.assertEqual(sr.start_point(m), (150, 160, True))     # only difficulty-named ones: the first of them
        m = FakeMission(hidden + [thing("Slth_GLABarracks", 600, 600, side="Me")])
        self.assertEqual(sr.start_point(m), (600, 600, False))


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

    def test_off_map_leaves_out_a_building_a_script_that_can_run_deletes_by_name(self):
        # China 04 Artillery: INTRO_done deletes the off-map Internet Cafe and Power Plant on every difficulty, so
        # they do not keep you alive; a delete in a script that never runs does not count
        cat = FakeCatalog({"ic": info("Internet Cafe", "building"), "pp": info("Coal Power Plant", "building"),
                           "cc": info("Command Center", "building")})
        things = [thing("ic", -100, 950, side="Me", name="ChinaInternetCenter"),
                  thing("pp", -120, 950, side="Me", name="ChinaPwrPlnt"),
                  thing("cc", -140, 950, side="Me", name="Kept")]
        done = script("INTRO_done", side="(neutral)", do=[("NAMED_DELETE", "ChinaInternetCenter"),
                                                          ("NAMED_DELETE", "ChinaPwrPlnt")])
        never = script("never", side="(neutral)", active=0, do=[("NAMED_DELETE", "Kept")])
        m = ArtMission(things, scripts=[done, never])
        self.assertEqual(sr.off_map(m, cat), [("Command Center", "A1", 1)])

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

    def test_the_check_list_asks_only_about_what_the_note_shows(self):
        # GLA10: "No reinforcement teams in the script." and then a box asking to check the pink R spots
        cat = FakeCatalog({"site": info("Stinger Site", "defense", 225, 400, hp=1000), "trap": info("Demo Trap", "trap")})
        m = FakeMission([thing("site", 500, 900), thing("site", 520, 900), thing("site", 540, 900)])
        groups, loose = sr.enemy_groups(m, cat, (100, 100))
        scout = {"catalog": cat, "start": (100, 100, False), "groups": groups, "loose": loose, "traps": [],
                 "spawns": [], "routes": [], "spots": [], "removed": [], "ini_changes": {}, "units": [],
                 "counters": {}, "top_kinds": []}
        text = sr.note_markdown("China99", m, scout, "China99 scout map.png", "December 4, 2026")
        self.assertIn("No reinforcement teams in the script.", text)
        self.assertIn("- [ ] North on the picture is north on the minimap", text)
        self.assertNotIn("pink R spots", text)
        self.assertNotIn("Hidden traps are where", text)
        scout["traps"] = sr.traps(FakeMission([thing("trap", 100, 900)]), cat)
        scout["spawns"] = [sr.SpawnPoint("R1", 300, 300, "B7", "north", 2, {"site": 1}, "")]
        text = sr.note_markdown("China99", m, scout, "China99 scout map.png", "December 4, 2026")
        self.assertIn("- [ ] Hidden traps are where the note says", text)
        self.assertIn("- [ ] Reinforcements arrive at the pink R spots", text)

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
                                                            "versions": {}, "beat": []})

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
                if not os.path.isdir(mapcopy.source_folder(MAPS_DIR, name)):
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
        self.assertEqual(sorted(scout_notes.GLANCE), sorted([f"China{n:02d}" for n in range(1, 13)]
                                                            + [f"China {n:02d} Artillery" for n in range(1, 13)]
                                                            + [f"GLA{n:02d} Stealth" for n in range(1, 13)]))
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


# ---------------------------------------------------------------- China Chaos Artillery: Why It's Hard, Versions

def _p(v):
    from tools.mapfile import Param
    if isinstance(v, str):
        return Param(21, 0, -1, 0.0, v)
    if isinstance(v, float):
        return Param(1, 0, -1, v, "")
    return Param(0, v, -1, 0.0, "")


def act(name, *params):
    from tools.mapfile import Action
    return Action(name, [_p(v) for v in params])


def script(name, side="GLA", ifs=((("CONDITION_TRUE",),),), do=(), active=1, oneshot=1, sub=0, diff=(1, 1, 1),
           delay=0):
    """A synthetic script: ifs is a list of OR-branches, each a list of (condition name, *params)."""
    from tools.mapfile import Script
    s = Script(name, -1, active, side=side, subroutine=sub, oneshot=oneshot, delay=delay, difficulties=tuple(diff))
    s.conditions = [[act(*c) for c in branch] for branch in ifs]
    s.actions = [act(*a) for a in do]
    return s


class ArtMission(FakeMission):
    """FakeMission with teams, scripts and named waypoints, as scout_hard reads them; the player is "Me", an
    Artillery General."""

    def __init__(self, things=(), scripts=(), teams=(), waypoints=(), size=(1000.0, 1000.0)):
        super().__init__(list(things), size=size, scripts=scripts,
                         waypoints={i: Waypoint(i, n, x, y, ()) for i, (n, x, y) in enumerate(waypoints)})
        self.player = Side("Me", "FactionChinaSpecialWeaponsGeneral", True, [], ["GLA"])
        self.teams = {t.name: t for t in teams}

    def waypoint(self, name):
        return next(((w.x, w.y) for w in self.waypoints.values() if w.name == name), None)


class WhyItsHard(unittest.TestCase):
    def test_enemy_money_says_once_or_non_stop_and_skips_scripts_that_never_run(self):
        from tools import scout_hard as sh
        m = ArtMission(scripts=[
            script("gift", do=[("PLAYER_GIVE_MONEY", "GLA", 75000)]),
            script("drip", do=[("PLAYER_GIVE_MONEY", "GLA", 500)], oneshot=0, delay=30),
            script("dead", do=[("PLAYER_GIVE_MONEY", "GLA", 9999)], active=0),       # nothing switches it on
            script("hard cash", side="(neutral)", do=[("PLAYER_SET_MONEY", "Me", 7500)], diff=(0, 0, 1))])
        lines = sh.money_lines(m)
        self.assertEqual(lines[0], "💰 **Enemy money:** GLA gets $75,000 (every difficulty, once; script gift); GLA "
                                   "gets $500 (every difficulty, again every 30 seconds; script drip).")
        self.assertEqual(lines[1], "💵 **Your money:** $7,500 set on Hard only (script hard cash).")

    def test_a_switched_off_script_runs_when_another_switches_it_on_or_calls_it(self):
        from tools import scout_hard as sh
        on = script("starter", do=[("ENABLE_SCRIPT", "later"), ("CALL_SUBROUTINE", "called")])
        later, called = script("later", active=0), script("called", sub=1)
        never, lonely_sub = script("never", active=0), script("lonely", sub=1)
        m = ArtMission(scripts=[on, later, called, never, lonely_sub])
        self.assertEqual([sh.ever_runs(s, m) for s in (on, later, called, never, lonely_sub)],
                         [True, True, True, False, False])

    def test_a_called_subroutine_runs_only_while_its_own_switch_is_on(self):
        # ScriptEngine::callSubroutine -> executeScript, which returns at once for a script that is not active
        # (GLA03's switched-off "Comanche Warning" is called by "Comanches to Hunt" and never shows)
        from tools import scout_hard as sh
        caller = script("caller", do=[("CALL_SUBROUTINE", "off sub"), ("CALL_SUBROUTINE", "woken sub")])
        waker = script("waker", do=[("ENABLE_SCRIPT", "woken sub")], diff=(0, 1, 1))
        off_sub, woken_sub = script("off sub", active=0, sub=1), script("woken sub", active=0, sub=1)
        m = ArtMission(scripts=[caller, waker, off_sub, woken_sub])
        self.assertEqual([sh.reach(s, m) for s in (off_sub, woken_sub)],
                         [(False, False, False), (False, True, True)])

    def test_sciences_and_upgrades_get_readable_names_without_chaos(self):
        from tools import scout_hard as sh
        m = ArtMission(things=[thing("GLABlackMarket", 1, 1, name="bm")], scripts=[script("power ups", do=[
            ("PLAYER_GRANT_SCIENCE", "GLA", "SCIENCE_Rank10"), ("PLAYER_GRANT_SCIENCE", "GLA", "SCIENCE_MarauderTank"),
            ("PLAYER_GRANT_SCIENCE", "Me", "SCIENCE_Rank3"),                               # the player's: not listed
            ("NAMED_USE_COMMANDBUTTON_ABILITY", "bm", "Command_UpgradeGLAAPBullets"),
            ("NAMED_USE_COMMANDBUTTON_ABILITY", "bm", "Command_GLAUpgradeKVSKRifle")])])
        names = sh.Names(None)
        self.assertEqual(sh.science_lines(m, names),
                         ["🎓 **Sciences for GLA:** Rank 10, Marauder Tank (every difficulty; script power ups)."])
        self.assertEqual(sh.upgrade_lines(m, names), ["🔧 **Upgrades bought for GLA:** UpgradeGLAAPBullets, "
                                                      "GLAUpgradeKVSKRifle (every difficulty; script power ups)."])

    def test_a_strike_needing_a_mark_only_a_one_shot_script_turns_back_on_comes_at_most_once(self):
        # China 12's choke zones: each strike needs OKAY_ToLaunch_Leaflets and turns it off; only the one-shot
        # ENEMYUSA_Start_Leaflets_Timer2Expired turns it on, and nothing switches that one on again
        from tools import scout_hard as sh
        strike = script("Attack_ChokeZone01_Spectre_NOW", side="ENEMY_USA", oneshot=0,
                        ifs=[[("FLAG", "OKAY_ToLaunch_Leaflets", 1), ("FLAG", "PLAYER_Has_Units_CHOKEZONE01", 1)]],
                        do=[("SET_FLAG", "OKAY_ToLaunch_Leaflets", 0),
                            ("NAMED_FIRE_SPECIAL_POWER_AT_WAYPOINT", "US_CC", "SuperweaponSpectreGunship", "spot"),
                            ("ENABLE_SCRIPT", "ENEMYUSA_Start_Leaflets_TimerExpired")])
        timer = script("ENEMYUSA_Start_Leaflets_TimerExpired", side="ENEMY_USA",
                       ifs=[[("TIMER_EXPIRED", "t1")]], do=[("SET_MILLISECOND_TIMER", "t2", 45)])
        arm = script("ENEMYUSA_Start_Leaflets_Timer2Expired", side="ENEMY_USA",
                     ifs=[[("TIMER_EXPIRED", "t2")]], do=[("SET_FLAG", "OKAY_ToLaunch_Leaflets", 1)])
        m = ArtMission(scripts=[strike, timer, arm])
        self.assertEqual(sh._repeat_text(strike, m),
                         "at most once in all, shared by every script that needs the script's mark "
                         "“OKAY_ToLaunch_Leaflets”: each one turns it off, and only "
                         "ENEMYUSA_Start_Leaflets_Timer2Expired, which runs once, turns it back on")
        # a script that can run and switches the arming script on again: the strike can repeat
        again = script("re-arm", side="ENEMY_USA", oneshot=0, ifs=[[("TIMER_EXPIRED", "t3")]],
                       do=[("ENABLE_SCRIPT", "ENEMYUSA_Start_Leaflets_Timer2Expired")])
        self.assertEqual(sh._repeat_text(strike, ArtMission(scripts=[strike, timer, arm, again])),
                         "each time its check is true (it can repeat)")
        # the arming script repeats by itself (not one-shot): it can repeat too
        loop = script("ENEMYUSA_Start_Leaflets_Timer2Expired", side="ENEMY_USA", oneshot=0,
                      ifs=[[("TIMER_EXPIRED", "t2")]], do=[("SET_FLAG", "OKAY_ToLaunch_Leaflets", 1)])
        self.assertEqual(sh._repeat_text(strike, ArtMission(scripts=[strike, timer, loop])),
                         "each time its check is true (it can repeat)")

    def test_an_upgrade_button_the_objects_command_set_lacks_is_not_listed(self):
        # China 12's shape: the script presses Buggy Ammo on an Arms Dealer whose command set has no such button
        # (the game skips it); a map.ini CommandSet block and a team's unit kinds count too
        from types import SimpleNamespace
        from tools import scout_hard as sh
        chaos = SimpleNamespace(strings={}, ini={
            "Object": {"glaarmsdealer": {"name": "GLAArmsDealer", "parent": None,
                                         "lines": ["CommandSet = GLAArmsDealerCommandSet"]},
                       "glablackmarket": {"name": "GLABlackMarket", "parent": None,
                                          "lines": ["CommandSet = GLABlackMarketCommandSet"]},
                       "glavehiclebombtruck": {"name": "GLAVehicleBombTruck", "parent": None,
                                               "lines": ["CommandSet = BombTruckSet"]}},
            "CommandSet": {"glaarmsdealercommandset": {"name": "GLAArmsDealerCommandSet", "parent": None,
                                                       "lines": ["1 = Command_ConstructGLATechnical"]},
                           "glablackmarketcommandset": {"name": "GLABlackMarketCommandSet", "parent": None,
                                                        "lines": ["1 = Command_UpgradeGLAAPBullets"]},
                           "bombtruckset": {"name": "BombTruckSet", "parent": None, "lines": ["1 = Command_Stop"]}},
            "CommandButton": {}})
        catalog = FakeCatalog({})
        catalog.chaos = chaos
        names = sh.Names(catalog)
        trucks = Team("BOMBTRUCKS", "GLA", [("GLAVehicleBombTruck", 2)])
        m = ArtMission(things=[thing("GLAArmsDealer", 1, 1, name="ad"), thing("GLABlackMarket", 2, 2, name="bm")],
                       teams=[trucks], scripts=[script("buy", do=[
                           ("NAMED_USE_COMMANDBUTTON_ABILITY", "ad", "Command_UpgradeGLABuggyAmmo"),
                           ("NAMED_USE_COMMANDBUTTON_ABILITY", "bm", "Command_UpgradeGLAAPBullets"),
                           ("TEAM_USE_COMMANDBUTTON_ABILITY", "BOMBTRUCKS", "Command_UpgradeGLABombTruckHE")])])
        self.assertEqual(sh.upgrade_lines(m, names), ["🔧 **Upgrades bought for GLA:** UpgradeGLAAPBullets (every "
                                                      "difficulty; script buy)."])
        # TEAM_PARTIAL_USE_COMMANDBUTTON is (percentage, team, button): China 03-08 hide their Stinger Sites with
        # Camo Netting at 100%; unrelated placements with a blank team (no button) must not decide it
        chaos.ini["Object"]["glastingersite"] = {"name": "GLAStingerSite", "parent": None,
                                                 "lines": ["CommandSet = StingerSet"]}
        chaos.ini["CommandSet"]["stingerset"] = {"name": "StingerSet", "parent": None,
                                                 "lines": ["1 = Command_UpgradeGLACamoNetting"]}
        camo = ArtMission(things=[thing("GLAStingerSite", 1, 1, team="teamGLA"),
                                  thing("GLAArmsDealer", 5, 5, team=""), thing("GLABlackMarket", 6, 6, team="")],
                          teams=[Team("teamGLA", "GLA", [])], scripts=[script("hide", do=[
                              ("TEAM_PARTIAL_USE_COMMANDBUTTON", 100.0, "teamGLA", "Command_UpgradeGLACamoNetting")])])
        self.assertEqual(sh.upgrade_lines(camo, names), ["🔧 **Upgrades bought for GLA:** UpgradeGLACamoNetting "
                                                         "(every difficulty; script hide)."])
        ini = "Object GLAArmsDealer\n  CommandSet = UdrDealerSet\nEnd\nCommandSet UdrDealerSet\n  1 = Command_UpgradeGLABuggyAmmo\nEnd\n"
        self.assertEqual(sh.upgrade_lines(m, names, ini), ["🔧 **Upgrades bought for GLA:** UpgradeGLABuggyAmmo, "
                                                           "UpgradeGLAAPBullets (every difficulty; script buy)."])

    def test_born_veteran_reads_udrs_column_0_modules_and_skips_comments(self):
        from tools import scout_hard as sh
        text = ("Object GLAVehicleScudLauncher\n\nAddModule ModuleTag_23cc\n"
                "Behavior = VeterancyGainCreate ModuleTag_23cc\n"
                "   StartingLevel = HEROIC\n    ScienceRequired = SCIENCE_TechnicalTraining\n  End\nEnd\n\n"
                ";AddModule ModuleTag_x\n;Behavior = VeterancyGainCreate ModuleTag_x\n;  StartingLevel = ELITE\n;End\n"
                "Object GLATankMarauder\nAddModule M\nBehavior = VeterancyGainCreate M\nStartingLevel = HEROIC\n"
                "ScienceRequired = SCIENCE_TechnicalTraining ; udr\nEnd\nEnd\n"
                "WaterTransparency\n  TransparentWaterDepth = 3\nEnd\n")
        self.assertEqual(dict(sh.born_veteran(text)),
                         {("HEROIC", "SCIENCE_TechnicalTraining"): ["GLAVehicleScudLauncher", "GLATankMarauder"]})
        m = ArtMission(scripts=[script("power ups", do=[("PLAYER_GRANT_SCIENCE", "GLA", "SCIENCE_TechnicalTraining")])])
        line = sh.veteran_lines(m, text, sh.Names(None))[0]
        self.assertIn("2 kinds (GLAVehicleScudLauncher, GLATankMarauder) are born Heroic when their owner has "
                      "Technical Training (SCIENCE_TechnicalTraining, map.ini). GLA gets it (every difficulty; script "
                      "power ups)", line)
        self.assertIn("No script gives it", sh.veteran_lines(ArtMission(), text, sh.Names(None))[0])

    def test_ai_teams_by_build_check_flag_what_the_player_builds_and_missing_or_off_checks(self):
        from tools import scout_hard as sh
        m = ArtMission(teams=[
            Team("!tank team", "GLA", [("GLAVehicleScudLauncher", 1)], "!player built ", 20, 1, "!hunt"),
            Team("!inf team", "GLA", [("GLAInfantryRebel", 3)], "!player built ", 20, 1, "!hunt"),
            Team("ghost", "GLA", [("GLAInfantryRebel", 1)], "!player built", 5, 1),     # no end space: no such check
            Team("easy off", "GLA", [("GLAInfantryRebel", 1)], "wave", 5, 1),
            Team("mine", "Me", [("Spec_ChinaTankDragon", 1)], "!player built ", 5, 1)],    # the player's own team
            scripts=[script("!player built ", ifs=[[("BUILT_BY_PLAYER", "Spec_ChinaNuclearMissileLauncher", "Me")]],
                            do=[("NO_OP",)], active=0, sub=1, delay=45),           # the switch does not matter here
                     script("wave", ifs=[[("TIMER_EXPIRED", "w1")]], diff=(0, 1, 1)),
                     script("!hunt", do=[("TEAM_HUNT", "<This Team>")], sub=1)])
        lines = sh.team_lines(m, sh.Names(None))
        self.assertEqual(lines[0], "🏭 **GLA builds** !tank team (GLAVehicleScudLauncher); !inf team (GLAInfantryRebel "
                                   "×3), at most 1 alive each when: you built Spec_ChinaNuclearMissileLauncher, "
                                   "checked every 45 s (script !player built). ⚠️ **What you build sets it off.** "
                                   "Once built they hunt you (script !hunt).")
        self.assertIn("never builds** ghost (GLAInfantryRebel): its build check “!player built” is not in the map",
                      lines[1])
        self.assertIn("when: the timer “w1” runs out; never on Easy (script wave)", lines[2])
        self.assertEqual(len(lines), 3)

    def test_every_hunting_create_script_is_named_in_a_fixed_order(self):
        from tools import scout_hard as sh
        m = ArtMission(teams=[Team("a", "GLA", [("GLAInfantryRebel", 1)], "wave", 5, 1, "z hunt"),
                              Team("b", "GLA", [("GLAInfantryRebel", 1)], "wave", 5, 1, "a hunt"),
                              Team("c", "GLA", [("GLAInfantryRebel", 1)], "wave", 5, 1, "m hunt")],
                       scripts=[script("wave", ifs=[[("TIMER_EXPIRED", "w1")]]),
                                *[script(n, do=[("TEAM_HUNT", "<This Team>")], sub=1)
                                  for n in ("z hunt", "a hunt", "m hunt")]])
        self.assertIn("Once built they hunt you (scripts a hunt, m hunt, z hunt).",
                      sh.team_lines(m, sh.Names(None))[0])

    def test_plain_china_names_are_flagged_and_credits_read_the_games_way_round(self):
        from tools import scout_hard as sh
        m = ArtMission()
        cond = act("PLAYER_HAS_OBJECT_COMPARISON", "Me", 1, 0, "ChinaTankBattleMaster")
        self.assertEqual(sh.condition_text(cond, m, sh.Names(None)), "you have at most 0 ChinaTankBattleMaster, the "
                                                                      "plain China kind, most likely never yours")
        # the game checks "7250 < the player's money"
        self.assertEqual(sh.condition_text(act("PLAYER_HAS_CREDITS", 7250, 0, "Me"), m, sh.Names(None)),
                         "you have more than $7,250")

    def test_revenge_names_the_spot_cell_and_distance_from_the_command_center(self):
        from tools import scout_hard as sh
        m = ArtMission(things=[thing("NuclearBunker", 800, 800, name="BigNuke"),
                               thing("Spec_ChinaCommandCenter", 100, 100, side="Me")],
                       waypoints=[("near you", 100, 185)],
                       scripts=[script("big red button", ifs=[[("NAMED_ATTACKED_BY_PLAYER", "BigNuke", "Me")]], do=[
                           ("NAMED_USE_COMMANDBUTTON_ABILITY_AT_WAYPOINT", "cc", "Command_AnthraxBomb", "near you"),
                           ("PLAYER_HUNT", "GLA")])])
        spot, words = sh.home(m)
        self.assertEqual((spot, words), ((100, 100), "your Command Center"))
        self.assertEqual(sh.revenge_lines(m, sh.Names(None), spot, words),
                         ["💥 **Revenge:** when you attack “BigNuke”, the game fires GLA's AnthraxBomb at A7, "
                          "about 85 from your Command Center and sends every unit of GLA to hunt you (every "
                          "difficulty, once; script big red button)."])

    def test_one_power_at_many_spots_is_one_phrase_with_the_nearest_distance(self):
        from tools import scout_hard as sh
        m = ArtMission(things=[thing("Spec_ChinaCommandCenter", 100, 100, side="Me")],
                       waypoints=[("s1", 900, 900), ("s2", 950, 950), ("s3", 100, 400)],
                       scripts=[script("scud", side="GLA", ifs=[[("TIMER_EXPIRED", "w4")]], do=[
                           ("NAMED_USE_COMMANDBUTTON_ABILITY_AT_WAYPOINT", "ss", "Command_ScudStorm", w)
                           for w in ("s1", "s2", "s3")])])
        spot, words = sh.home(m)
        self.assertIn("the game fires GLA's ScudStorm at H1 (×2), A5, the nearest about 300 from your Command Center (",
                      sh.revenge_lines(m, sh.Names(None), spot, words)[0])

    def test_a_one_shot_strike_a_reset_chain_switches_back_on_repeats(self):
        # China 07: "Use Scud Storm" (one-shot) switches on "Pause for Scud Reset", whose timer script switches
        # "Use Scud Storm" back on
        from tools import scout_hard as sh
        m = ArtMission(things=[thing("Spec_ChinaCommandCenter", 100, 100, side="Me")], scripts=[
            script("Use Scud Storm", side="GLA",
                   ifs=[[("SKIRMISH_SPECIAL_POWER_READY", "GLA", "SuperweaponScudStorm")]],
                   do=[("SKIRMISH_FIRE_SPECIAL_POWER_AT_MOST_COST", "GLA", "SuperweaponScudStorm"),
                       ("ENABLE_SCRIPT", "Pause for Scud Reset")]),
            script("Pause for Scud Reset", side="GLA", do=[("SET_TIMER", "Scud Reset", 300)], active=0),
            script("Scud Reset", side="GLA", ifs=[[("TIMER_EXPIRED", "Scud Reset")]],
                   do=[("ENABLE_SCRIPT", "Use Scud Storm")])])
        spot, words = sh.home(m)
        line = sh.revenge_lines(m, sh.Names(None), spot, words)[0]
        self.assertIn("(every difficulty, once, then again each time another script switches it back on; script "
                      "Use Scud Storm)", line)
        lone = ArtMission(scripts=[script("one go", side="GLA", do=[("PLAYER_GIVE_MONEY", "GLA", 100)])])
        self.assertIn("once; script one go", sh.money_lines(lone)[0])

    def test_casts_count_by_their_caster_not_the_side_the_script_is_filed_under(self):
        # China 09 files BG1's Scud Storm under side Player; construction buttons are not strikes
        from tools import scout_hard as sh
        m = ArtMission(things=[thing("Spec_ChinaCommandCenter", 100, 100, side="Me"),
                               thing("GLACommandCenter", 800, 800, name="gcc")],
                       waypoints=[("w", 100, 185)], scripts=[
            script("fire", side="Me", do=[("SKIRMISH_FIRE_SPECIAL_POWER_AT_MOST_COST", "GLA", "SuperweaponScudStorm")]),
            script("mine", side="Me", do=[("SKIRMISH_FIRE_SPECIAL_POWER_AT_MOST_COST", "Me", "SuperweaponNuke")]),
            script("build", side="GLA", do=[("NAMED_USE_COMMANDBUTTON_ABILITY_AT_WAYPOINT", "gcc",
                                             "Command_ConstructGLABarracks", "w")])])
        spot, words = sh.home(m)
        lines = sh.revenge_lines(m, sh.Names(None), spot, words)
        self.assertEqual(len(lines), 1)
        self.assertIn("the game fires GLA's SuperweaponScudStorm at your costliest spot", lines[0])
        self.assertTrue(lines[0].endswith("script fire)."))

    def test_a_switched_off_script_runs_only_where_its_enabler_runs_and_spot_twins_make_one_line(self):
        # China 10: the Easy enabler switches on only B1, the Normal one B1-B3
        from tools import scout_hard as sh
        fire = [("NAMED_FIRE_SPECIAL_POWER_AT_WAYPOINT", "gcc", "SuperweaponRebelAmbush", w) for w in ("a", "b", "c")]
        m = ArtMission(things=[thing("Spec_ChinaCommandCenter", 100, 100, side="Me"),
                               thing("GLACommandCenter", 800, 800, name="gcc")],
                       waypoints=[("a", 100, 400), ("b", 400, 100), ("c", 900, 900)], scripts=[
            script("EASY-A", side="GLA", do=[("ENABLE_SCRIPT", "B1")], diff=(1, 0, 0)),
            script("NORM-A", side="GLA", do=[("ENABLE_SCRIPT", n) for n in ("B1", "B2", "B3")], diff=(0, 1, 0)),
            script("B1", side="GLA", ifs=[[("COUNTER", "RANDOM", 2, 1)]], do=[fire[0]], active=0, diff=(1, 1, 0)),
            script("B2", side="GLA", ifs=[[("COUNTER", "RANDOM", 2, 2)]], do=[fire[1]], active=0, diff=(1, 1, 0)),
            script("B3", side="GLA", ifs=[[("COUNTER", "RANDOM", 2, 3)]], do=[fire[2]], active=0, diff=(1, 1, 0))])
        self.assertEqual([sh.reach(s, m) for s in m.scripts[2:]],
                         [(True, True, False), (False, True, False), (False, True, False)])
        spot, words = sh.home(m)
        lines = sh.revenge_lines(m, sh.Names(None), spot, words)
        self.assertEqual(len(lines), 2)
        self.assertIn("(Easy + Normal only, once each time another script switches it on; script B1)", lines[0])
        # one roll picks one spot: each number keeps its own spot
        self.assertIn("when the count “RANDOM” is exactly N, the game, by N: 2 → fires GLA's SuperweaponRebelAmbush "
                      "at D8; 3 → fires GLA's SuperweaponRebelAmbush at H1 (only one each time, as N is one number at "
                      "a time; the nearest about 300 from your Command Center; Normal only, once each time another "
                      "script switches it on; scripts B2, B3).", lines[1])

    def test_a_team_callback_starts_a_script(self):
        # China 03: the placed team GLAStrong_PlayerAttacker dies -> its callback PlayerAttackers_OnDie (an active
        # subroutine nothing calls) switches on "GLAStrong_Basic IQ", which sends the Stronghold to hunt
        from tools import scout_hard as sh
        teams = [Team("GLAStrong_PlayerAttacker", "GLA", [("GLATankScorpion", 3)],
                      callbacks=(("teamOnDestroyedScript", "PlayerAttackers_OnDie"),)),
                 Team("never made", "GLA", [("GLATankScorpion", 1)],
                      callbacks=(("teamOnDestroyedScript", "orphan"),)),
                 Team("made on Hard", "GLA", [("GLATankScorpion", 1)],
                      callbacks=(("teamOnCreateScript", "hard hello"),))]
        m = ArtMission(things=[thing("GLATankScorpion", 500, 500, team="GLAStrong_PlayerAttacker")], teams=teams,
                       scripts=[
            script("PlayerAttackers_OnDie", do=[("ENABLE_SCRIPT", "GLAStrong_Basic IQ")], sub=1),
            script("GLAStrong_Basic IQ", ifs=[[("TEAM_ATTACKED_BY_PLAYER", "GLAStrong_BridgeAtkers 1", "Me")]],
                   do=[("PLAYER_HUNT", "GLA")], active=0),
            script("orphan", sub=1),
            script("spawn", do=[("CREATE_REINFORCEMENT_TEAM", "made on Hard", "w")], diff=(0, 0, 1)),
            script("hard hello", sub=1)])
        self.assertEqual([sh.reach(s, m) for s in m.scripts],
                         [(True, True, True), (True, True, True), (False, False, False), (False, False, True),
                          (False, False, True)])
        self.assertIn("sends every unit of GLA to hunt you (every difficulty, once each time another script switches "
                      "it on; script GLAStrong_Basic IQ)", sh.revenge_lines(m, sh.Names(None), (0, 0))[0])

    def test_a_team_callback_runs_only_a_subroutine_whose_switch_is_on(self):
        # Team.cpp -> ScriptEngine::runScript: only a subroutine, and executeScript skips it while it is off
        from tools import scout_hard as sh
        teams = [Team("placed", "GLA", [("GLATankScorpion", 1)],
                      callbacks=(("teamOnDestroyedScript", "off sub"), ("teamOnCreateScript", "plain off"),
                                 ("teamOnIdleScript", "woken sub")))]
        m = ArtMission(things=[thing("GLATankScorpion", 500, 500, team="placed")], teams=teams, scripts=[
            script("off sub", active=0, sub=1),
            script("plain off", active=0),
            script("woken sub", active=0, sub=1),
            script("waker", do=[("ENABLE_SCRIPT", "woken sub")], diff=(1, 0, 0))])
        self.assertEqual([sh.reach(s, m) for s in m.scripts[:3]],
                         [(False, False, False), (False, False, False), (True, False, False)])

    def test_a_script_an_easy_setup_switches_off_at_the_start_never_runs_on_easy(self):
        # GLA10: "Set EASY" (Easy only) switches on the group "EASY-Initialization", whose "EASY-Disable Advanced
        # Behaviors" switches off SUB-Hunt-Tanks-02, the callback of the placed TEAM-Tanks-02; the engine runs team
        # callbacks after all scripts of the frame (ScriptEngine::update -> updateTeamStates)
        from tools import scout_hard as sh
        teams = [Team("TEAM-Tanks-02", "GLA", [("GLATankScorpion", 1)],
                      callbacks=(("teamOnEnemySightedScript", "SUB-Hunt-Tanks-02"),))]
        set_easy = script("Set EASY", do=[("ENABLE_SCRIPT", "EASY-Initialization")], diff=(1, 0, 0))
        disabler = script("EASY-Disable Advanced Behaviors", do=[("DISABLE_SCRIPT", "SUB-Hunt-Tanks-02"),
                                                                 ("DISABLE_SCRIPT", "Watch"),
                                                                 ("DISABLE_SCRIPT", "Watch again")])
        disabler.group, disabler.group_active = "EASY-Initialization", 0
        hunt = script("SUB-Hunt-Tanks-02", sub=1)
        watch = script("Watch", ifs=[[("TEAM_DESTROYED", "x")]], oneshot=0)
        watch_again = script("Watch again", ifs=[[("TEAM_DESTROYED", "y")]], oneshot=0)
        later = script("Later", ifs=[[("TEAM_DESTROYED", "z")]], do=[("ENABLE_SCRIPT", "Watch again")])
        m = ArtMission(things=[thing("GLATankScorpion", 500, 500, team="TEAM-Tanks-02")], teams=teams,
                       scripts=[set_easy, disabler, hunt, watch, watch_again, later])
        self.assertEqual([sh.reach(s, m) for s in (disabler, hunt, watch, watch_again)],
                         [(True, False, False), (False, True, True), (False, True, True), (True, True, True)])

    def test_money_taken_reads_as_a_loss(self):
        from tools import scout_hard as sh
        m = ArtMission(scripts=[script("tax", do=[("PLAYER_GIVE_MONEY", "GLA", -500)])])
        self.assertEqual(sh.money_lines(m), ["💰 **Enemy money:** GLA loses $500 (every difficulty, once; script tax)."])

    def test_nothing_found_leaves_the_section_out(self):
        from tools import scout_hard as sh
        m = ArtMission(things=[thing("Spec_ChinaCommandCenter", 100, 100, side="Me")],
                       scripts=[script("your cash", side="(neutral)", do=[("PLAYER_SET_MONEY", "Me", 5000)])])
        self.assertEqual(sh.why_hard(m, "", None), [])


class Versions(unittest.TestCase):
    def test_version_diff_lists_scripts_money_teams_enemy_counts_map_ini_and_tech_locks(self):
        from tools import scout_hard as sh
        main = ArtMission(
            things=[thing("GLAMegaMarauder", 1, 1), thing("GLAMegaMarauder", 2, 2)],
            teams=[Team("!tank team", "GLA", [("GLAVehicleScudLauncher", 1), ("GLATankMarauder", 2)], "c", 20, 1)],
            scripts=[script("gifts", do=[("PLAYER_GIVE_MONEY", "GLA", 50000)]),
                     script("big red button"), script("old only"),
                     script("TechSetup", side="(neutral)", active=0,
                            do=[("TECHTREE_MODIFY_BUILDABILITY_OBJECT", "Spec_ChinaHowitzer", 2)]),
                     script("easy cash", diff=(1, 0, 0), do=[("PLAYER_SET_MONEY", "Me", 15000)])])
        other = ArtMission(
            things=[thing("GLAMegaMarauder", 1, 1)],
            teams=[Team("!tank team", "GLA", [("GLATankMarauder", 2)], "c", 20, 1)],
            scripts=[script("gifts"), script("big red button", active=0), script("new only"),
                     script("TechSetup", side="(neutral)", active=1,
                            do=[("TECHTREE_MODIFY_BUILDABILITY_OBJECT", "Spec_ChinaHowitzer", 2)]),
                     script("easy cash", diff=(1, 1, 0), do=[("PLAYER_SET_MONEY", "Me", 95000)])])
        ini_main = "Object GLATankMarauder\nAddModule M\nBehavior = VeterancyGainCreate M\nEnd\nEnd\n"
        got = sh.version_diff(main, ini_main, other, "", None, "Hard", "this version")
        self.assertEqual(got[0], "➕ **Scripts only in this version:** new only.")
        self.assertEqual(got[1], "➖ **Scripts only in Hard:** old only.")
        self.assertIn("gifts (actions: 1 gone)", got[2])
        self.assertIn("big red button (switched off at the start)", got[2])
        self.assertIn("TechSetup (switched on at the start)", got[2])
        self.assertIn("easy cash (runs on Easy + Normal (was Easy), actions: 1 gone, 1 new)", got[2])
        self.assertEqual(got[3], "💰 **Money:** GLA gets nothing instead of $50,000 (script gifts); Me is set to "
                                 "$95,000 instead of $15,000 (script easy cash).")
        self.assertEqual(got[4], "🏭 **Enemy teams changed:** !tank team: GLAVehicleScudLauncher −1.")
        self.assertEqual(got[5], "🧱 **Enemy at the start:** GLAMegaMarauder −1 (against Hard).")
        self.assertEqual(got[6], "📄 **map.ini:** this version has none (1 unit changes of Hard gone).")
        self.assertEqual(got[7], "🔒 **Tech locks:** TechSetup (1 locks): on at the start here, off in Hard.")

    def test_the_same_map_reads_the_same(self):
        from tools import scout_hard as sh
        m = ArtMission(scripts=[script("a")])
        self.assertEqual(sh.version_diff(m, "", m, "", None), [])


class ArtilleryCollection(unittest.TestCase):
    def test_titles_numbers_and_the_command_line(self):
        import build_scout_report as bsr
        self.assertEqual(bsr.artillery_title(5), "China 05 Artillery")
        self.assertEqual(bsr.note_name(bsr.artillery_title(5)), "China 05 Artillery - Scout Report")
        self.assertEqual(bsr.picture_name(bsr.artillery_title(5)), "China 05 Artillery scout map.png")
        self.assertEqual([bsr.artillery_number(n) for n in ("China 05 Artillery", "China 01 Chaos Artility General - "
                          "Fully Unlocked", "China05 Chaos Tank", "GC_ChemGeneral")], [5, 1, None, None])
        self.assertEqual(bsr.pick([], ["artillery"]), ([], [], None, []))
        self.assertEqual(bsr.pick([]), (list(bsr.DEFAULT_MISSIONS), None, None, None))
        self.assertEqual(bsr.pick(["China 12 Artillery", "China08 Chaos Tank", "GC_ChemGeneral"]),
                         (["China08 Chaos Tank"], ["GC_ChemGeneral"], [12], []))

    def test_a_maps_folder_without_the_artillery_pack(self):
        import build_scout_report as bsr
        with tempfile.TemporaryDirectory() as maps, tempfile.TemporaryDirectory() as tmp:
            china, gc, art, slth, note = bsr.plan(maps, [], None)          # the plain build: skip it, say so
            self.assertEqual((china, gc, art, slth), (list(bsr.DEFAULT_MISSIONS), None, [], []))
            self.assertIn("China Chaos Artillery skipped", note)
            self.assertIn("GLA Chaos Stealth skipped", note)
            self.assertEqual(bsr.plan(maps, [], ["artillery"]), ([], [], None, [], ""))      # asked for: no skipping
            self.assertEqual(bsr.plan(maps, ["China 03 Artillery"], None), ([], [], [3], [], ""))
            # a main map without its version map: the version is reported missing
            main, soft = bsr.artillery_maps(1)[:2]
            os.makedirs(os.path.join(maps, main))
            open(os.path.join(maps, main, main + ".map"), "wb").close()
            self.assertEqual(bsr.missing_maps(maps, artillery=[1]), [os.path.join(maps, soft, soft + ".map")])
            # asked for anyway: it fails before anything is written
            out = os.path.join(tmp, "out")
            with self.assertRaises(FileNotFoundError):
                bsr.build(maps, [], out, CHAOS_DIR, GAME_DIR, challenges=[], artillery=None)
            self.assertFalse(os.path.exists(out))

    def test_challenge_maps_are_checked_against_the_archive_index_before_writing(self):
        import build_scout_report as bsr
        from tools import bigfile
        have, lost = bsr.CHALLENGE[0][0], bsr.CHALLENGE[1][0]
        with tempfile.TemporaryDirectory() as chaos, tempfile.TemporaryDirectory() as tmp:
            archive = os.path.join(chaos, bsr.CHALLENGE_ARCHIVE)
            self.assertEqual(bsr.missing_challenges(chaos, [have]), [archive])               # no archive at all
            bigfile.write_big(archive, {bsr.challenge_path(have): b"map"})
            self.assertEqual(bsr.missing_challenges(chaos, [have]), [])
            self.assertEqual(bsr.missing_challenges(chaos, [have, lost, "GC_Nobody"]),
                             ["GC_Nobody: not a Generals Challenge map", f"{archive}: {bsr.challenge_path(lost)}"])
            out = os.path.join(tmp, "out")
            with self.assertRaises(FileNotFoundError) as e:
                bsr.build(tmp, [], out, chaos, GAME_DIR, challenges=[have, lost], artillery=[])
            self.assertIn(bsr.challenge_path(lost), str(e.exception))
            self.assertFalse(os.path.exists(out))

    @unittest.skipUnless(HAVE_CHALLENGE, "needs Chaos v49 with its Generals Challenge maps")
    def test_chaos_holds_every_challenge_map(self):
        import build_scout_report as bsr
        self.assertEqual(bsr.missing_challenges(CHAOS_DIR, [f for f, _t, _w in bsr.CHALLENGE]), [])

    @unittest.skipUnless(HAVE_REAL, "needs Chaos v49 and udr's China06 Chaos Tank map")
    def test_the_tank_collection_builds_without_the_artillery_pack(self):
        import shutil
        import build_scout_report as bsr
        with tempfile.TemporaryDirectory() as maps, tempfile.TemporaryDirectory() as out:
            shutil.copytree(os.path.dirname(CHINA06), os.path.join(maps, "China06 Chaos Tank"))
            china, gc, art, slth, note = bsr.plan(maps, ["China06 Chaos Tank"], None)
            entries = bsr.build(maps, china, out, CHAOS_DIR, GAME_DIR, challenges=gc, artillery=art, stealth=slth)
            self.assertEqual([e["note"] for e in entries], ["China06 - Scout Report"])
            self.assertFalse(os.path.exists(os.path.join(out, bsr.ARTILLERY_SET[0])))

    def test_twelve_missions_nine_with_a_version_and_hand_notes_for_each(self):
        import build_scout_report as bsr
        from tools import scout_notes
        self.assertEqual([a[0] for a in bsr.ARTILLERY], list(range(1, 13)))
        self.assertEqual(sum(1 for a in bsr.ARTILLERY if a[3]), 9)
        for n, _main, _label, versions in bsr.ARTILLERY:
            notes = scout_notes.for_mission(bsr.artillery_title(n))
            self.assertTrue(6 <= len(notes["lines"]) <= 10, n)
            self.assertIsNotNone(notes["glance"], n)
            self.assertEqual(set(notes["versions"]), {label for label, _f in versions}, n)
            for line in notes["lines"] + [x for v in notes["versions"].values() for x in v]:
                self.assertRegex(line, r"\)\.?$", n)                     # every line names its source
                self.assertNotRegex(line.lower(), r"(flag|boolean|subroutine)s?", n)

    def test_the_note_has_why_its_hard_versions_and_its_own_general(self):
        cat = FakeCatalog({"site": info("Stinger Site", "defense", 225, 400, hp=1000)})
        m = FakeMission([thing("site", 500, 500), thing("x", 100, 100, side="Me")])
        groups, loose = sr.enemy_groups(m, cat, (100, 100))
        scout = {"catalog": cat, "start": (100, 100, False), "groups": groups, "loose": loose, "traps": [],
                 "spawns": [], "routes": [], "spots": [], "removed": [], "ini_changes": {}, "units": [],
                 "counters": {}, "top_kinds": []}
        plain = sr.note_markdown("T", m, scout, "p.png", "December 5, 2026")
        scout.update(general="Artillery General", hard=["💰 **Enemy money:** GLA gets $1 (script s)."],
                     counters={"site": [("Howitzer", 10.0)]}, top_kinds=["site"],
                     versions=[("Easy", "China 07 ... - Easy", ["🎁 Hand line (script a)."], ["➕ Auto line."]),
                               ("Same", "X", [], [])])
        text = sr.note_markdown("China 07 Artillery", m, scout, "p.png", "December 5, 2026")
        self.assertIn("## 🔥 Why It's Hard\n\n*Read automatically", text)
        self.assertIn("- 💰 **Enemy money:** GLA gets $1 (script s).", text)
        self.assertIn("## 📦 Versions", text)
        self.assertIn("### Easy\n\n**Map:** China 07 ... - Easy\n\n- 🎁 Hand line (script a).\n\n**What the map file "
                      "changes** (automatic, against the main map):\n\n- ➕ Auto line.", text)
        self.assertIn("### Same\n\n**Map:** X\n\n- The two maps read the same.", text)
        self.assertIn("everything the Artillery General builds", text)
        self.assertLess(text.index("## 🔥 Why It's Hard"), text.index("## 📦 Versions"))
        self.assertLess(text.index("## 📦 Versions"), text.index("## 📋 Enemy at the Start"))
        self.assertNotIn("Why It's Hard", plain)
        self.assertNotIn("Versions", plain)

    def test_every_artillery_mission_has_a_beat_plan_and_the_other_notes_none(self):
        import build_scout_report as bsr
        from tools import scout_notes
        for n, _key in [(a[0], bsr.artillery_title(a[0])) for a in bsr.ARTILLERY] + [("China10", "China10")]:
            steps = scout_notes.for_mission(_key)["beat"]
            self.assertTrue(5 <= len(steps) <= 9, n)
            for step in steps:
                self.assertRegex(step, r"\)\.?$", (n, step))                # every step names its sources
                self.assertTrue(_beat_sources(step), (n, step))
                self.assertNotRegex(step.lower(), r"(flag|boolean|subroutine)s?", (n, step))
                self.assertNotIn("|", step, n)
                self.assertNotIn(" ... ", step, n)                       # no "X ... Y" ranges
                self.assertLessEqual(step.count("**"), 6, (n, step))     # three bold words at most
        for name in [m for m in bsr.DEFAULT_MISSIONS if bsr.short(m) != "China10"] + [f for f, _t, _w in bsr.CHALLENGE]:
            self.assertEqual(scout_notes.for_mission(bsr.short(name) if "Chaos Tank" in name else name)["beat"], [],
                             name)

    def test_the_beat_part_sits_between_why_its_hard_and_versions(self):
        cat = FakeCatalog({"site": info("Stinger Site", "defense", 225, 400, hp=1000)})
        m = FakeMission([thing("site", 500, 500), thing("x", 100, 100, side="Me")])
        groups, loose = sr.enemy_groups(m, cat, (100, 100))
        scout = {"catalog": cat, "start": (100, 100, False), "groups": groups, "loose": loose, "traps": [],
                 "spawns": [], "routes": [], "spots": [], "removed": [], "ini_changes": {}, "units": [],
                 "counters": {}, "top_kinds": [], "hard": ["💰 **Enemy money:** GLA gets $1 (script s)."],
                 "versions": [("Easy", "X - Easy", ["🎁 Hand line (script a)."], [])]}
        without = sr.note_markdown("China 07 Artillery", m, scout, "p.png", "December 6, 2026")
        self.assertNotIn("How to Beat It", without)
        scout.update(beat=["Build a **Barracks** first (script a).", "Then win (script w; group 1 at B2)."],
                     beat_label="Hard & Locked")
        text = sr.note_markdown("China 07 Artillery", m, scout, "p.png", "December 6, 2026")
        self.assertIn("## 🏆 How to Beat It\n\n*A plan for the main map (Hard & Locked), worked out from the map file "
                      "and Chaos v49's numbers by Claude; not tested in a real match yet.*\n\n1. Build a **Barracks** "
                      "first (script a).\n2. Then win (script w; group 1 at B2).\n\n---", text)
        self.assertLess(text.index("## 🔥 Why It's Hard"), text.index("## 🏆 How to Beat It"))
        self.assertLess(text.index("## 🏆 How to Beat It"), text.index("## 📦 Versions"))
        self.assertEqual(text.replace(text[text.index("---\n\n## 🏆"):text.index("---\n\n## 📦")], ""), without)

    def test_the_beat_label_is_the_main_maps_label_or_its_name(self):
        import build_scout_report as bsr
        m = FakeMission([])
        m.name = "China 05 Chaos Artillery General"
        self.assertEqual(bsr.beat_label(bsr.Job("T", m, "", None, "T", "", "", "own", main_label="Hard & Locked")),
                         "Hard & Locked")
        self.assertEqual(bsr.beat_label(bsr.Job("T", m, "", None, "T", "", "", "own", main_label="the main map")),
                         "China 05 Chaos Artillery General")
        self.assertEqual(bsr.beat_label(bsr.Job("T", m, "", None, "T", "", "", "own",
                                                main_label="Fully Unlocked (udr's)")), "Fully Unlocked, udr's")

    def test_a_one_map_mission_gets_a_plan_for_this_map(self):
        import build_scout_report as bsr
        m = FakeMission([])
        m.name = "China10 Chaos Tank"
        tank = bsr.Job("China10", m, "", None, "China10", "", "", "own")
        self.assertEqual((bsr.beat_map(tank), bsr.beat_label(tank)), ("this map", "China10 Chaos Tank"))
        self.assertEqual(bsr.beat_map(tank._replace(main_label="Hard & Locked")), "the main map")
        cat = FakeCatalog({"site": info("Stinger Site", "defense", 225, 400, hp=1000)})
        mission = FakeMission([thing("site", 500, 500), thing("x", 100, 100, side="Me")])
        groups, loose = sr.enemy_groups(mission, cat, (100, 100))
        scout = {"catalog": cat, "start": (100, 100, False), "groups": groups, "loose": loose, "traps": [],
                 "spawns": [], "routes": [], "spots": [], "removed": [], "ini_changes": {}, "units": [],
                 "counters": {}, "top_kinds": [], "beat": ["Win (script w)."], "beat_map": "this map",
                 "beat_label": "China10 Chaos Tank"}
        text = sr.note_markdown("China10", mission, scout, "p.png", "December 6, 2026")
        self.assertIn("*A plan for this map (China10 Chaos Tank), worked out from the map file", text)

    def test_every_tank_note_links_the_one_campaign_page(self):
        import build_scout_report as bsr
        url = "https://www.moddb.com/mods/cc-shockwave/addons/shockwave-chaos-tank-commander-china-originalzh-campaigns-ver1"
        self.assertEqual(bsr.tank_page(), url)
        self.assertIn(f"]({url}) on ModDB, udr's upload (one download for the whole China Chaos Tank campaign)",
                      bsr.tank_download())

    def test_the_download_line_follows_the_mission_line(self):
        cat = FakeCatalog({"site": info("Stinger Site", "defense", 225, 400, hp=1000)})
        m = FakeMission([thing("site", 500, 500), thing("x", 100, 100, side="Me")])
        groups, loose = sr.enemy_groups(m, cat, (100, 100))
        scout = {"catalog": cat, "start": (100, 100, False), "groups": groups, "loose": loose, "traps": [],
                 "spawns": [], "routes": [], "spots": [], "removed": [], "ini_changes": {}, "units": [],
                 "counters": {}, "top_kinds": []}
        text = sr.note_markdown("China 07 Artillery", m, scout, "p.png", "December 6, 2026",
                                download="[Page](https://example.org/p) on ModDB")
        mission_line = next(line for line in text.splitlines() if line.startswith("**Mission:**"))
        self.assertIn(mission_line + "\n**Download:** [Page](https://example.org/p) on ModDB\n", text)
        self.assertNotIn("**Download:**", sr.note_markdown("T", m, scout, "p.png", "December 6, 2026"))

    def test_every_artillery_mission_has_its_moddb_page(self):
        import build_scout_report as bsr
        self.assertEqual(sorted(bsr.ARTILLERY_PAGES), [a[0] for a in bsr.ARTILLERY])
        for n in bsr.ARTILLERY_PAGES:
            url = bsr.artillery_page(n)
            self.assertRegex(url, r"^https://www\.moddb\.com/mods/cc-shockwave/addons/china-[0-9a-z-]+$", n)
            self.assertIn(f"]({url}) on ModDB", bsr.artillery_download(n))
        self.assertEqual({bsr.artillery_page(n) for n in (10, 11, 12)},
                         {"https://www.moddb.com/mods/cc-shockwave/addons/china-101112-chaos-artillery-general"})
        self.assertIn("one download for China 10, 11 and 12", bsr.artillery_download(11))
        self.assertNotIn("one download", bsr.artillery_download(9))

    def test_the_index_has_a_moddb_column_only_when_the_notes_have_pages(self):
        import build_scout_report as bsr
        e = {"note": "China 07 Artillery - Scout Report", "enemy": 9, "defenses": 2, "traps": 0, "supers": "",
             "who": "", "moddb": "https://www.moddb.com/mods/cc-shockwave/addons/china-07-chaos-artillery-general"}
        text = bsr.index_markdown("China Chaos Artillery - Scout Reports", "udr's", [e], "December 6, 2026")
        self.assertIn("| Mission | Enemy objects | Defenses | Hidden traps | Superweapon | ModDB |", text)
        self.assertIn("| [[China 07 Artillery - Scout Report]] | 9 | 2 | 0 | — | "
                      "[page](https://www.moddb.com/mods/cc-shockwave/addons/china-07-chaos-artillery-general) |", text)
        tank = bsr.index_markdown("China Chaos Tank - Scout Reports", "udr's", [dict(e, moddb="")], "December 6, 2026")
        self.assertNotIn("ModDB", tank)

    def test_the_start_leaves_out_film_units(self):
        m = FakeMission([thing("CINE_Parade", 100 + i, 100, side="Me") for i in range(20)]
                        + [thing("Spec_ChinaBarracks", 800, 800, side="Me"),
                           thing("Spec_ChinaPowerPlant", 820, 800, side="Me")])
        self.assertEqual(sr.start_point(m)[:2], (810.0, 800.0))


class StealthCollection(unittest.TestCase):
    def test_titles_numbers_folders_and_the_command_line(self):
        import build_scout_report as bsr
        self.assertEqual(bsr.stealth_title(6), "GLA06 Stealth")
        self.assertEqual(bsr.note_name(bsr.stealth_title(6)), "GLA06 Stealth - Scout Report")
        self.assertEqual(bsr.picture_name(bsr.stealth_title(6)), "GLA06 Stealth scout map.png")
        self.assertEqual(bsr.stealth_folder(12), "GLA12 Chaos Stealth Ver2")
        self.assertEqual([bsr.stealth_number(n) for n in ("GLA06 Stealth", "GLA12 Chaos Stealth Ver2", "MD_GLA06",
                                                          "China 05 Artillery", "China05 Chaos Tank")],
                         [6, 12, None, None, None])
        self.assertEqual(bsr.pick([], ["stealth"]), ([], [], [], None))
        self.assertEqual(bsr.pick(["GLA03 Stealth", "China 12 Artillery", "China08 Chaos Tank"]),
                         (["China08 Chaos Tank"], [], [12], [3]))
        self.assertEqual(bsr.STEALTH_SET[0], "GLA Chaos Stealth")
        self.assertEqual(bsr.STEALTH_SET[1], "GLA Chaos Stealth - Scout Reports")
        # every picture shares one folder: no Stealth title may clash with another collection's
        titles = ([bsr.short(m) for m in bsr.DEFAULT_MISSIONS] + [t for _f, t, _w in bsr.CHALLENGE]
                  + [bsr.artillery_title(a[0]) for a in bsr.ARTILLERY])
        self.assertFalse({bsr.stealth_title(n) for n in bsr.STEALTH} & set(titles))

    def test_every_mission_has_hand_notes_a_glance_and_a_beat_plan(self):
        import build_scout_report as bsr
        from tools import scout_notes
        for n in bsr.STEALTH:
            notes = scout_notes.for_mission(bsr.stealth_title(n))
            self.assertTrue(6 <= len(notes["lines"]) <= 10, n)
            self.assertIsNotNone(notes["glance"], n)
            self.assertTrue(1 <= len(notes["glance"].tips) <= 3, n)
            self.assertNotIn("|", notes["glance"].win + "".join(notes["glance"].tips), n)
            self.assertEqual(notes["versions"], {}, n)
            for line in notes["lines"]:
                self.assertRegex(line, r"\)\.?$", (n, line))                # every line names its source
                self.assertNotRegex(line.lower(), r"(flag|boolean|subroutine)s?", (n, line))
                self.assertNotIn("|", line, n)
            steps = notes["beat"]
            self.assertTrue(5 <= len(steps) <= 9, n)
            for step in steps:
                self.assertTrue(_beat_sources(step), (n, step))
                self.assertNotRegex(step.lower(), r"(flag|boolean|subroutine)s?", (n, step))
                self.assertNotIn("|", step, n)
                self.assertNotIn(" ... ", step, n)
                self.assertLessEqual(step.count("**"), 6, (n, step))

    def test_a_maps_folder_without_the_stealth_pack(self):
        import build_scout_report as bsr
        with tempfile.TemporaryDirectory() as maps, tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(bsr.plan(maps, [], ["stealth"]), ([], [], [], None, ""))      # asked for: no skipping
            self.assertEqual(bsr.plan(maps, ["GLA02 Stealth"], None), ([], [], [], [2], ""))
            self.assertEqual(bsr.missing_maps(maps, stealth=[2]),
                             [os.path.join(maps, "GLA02 Chaos Stealth Ver2", "GLA02 Chaos Stealth Ver2.map")])
            out = os.path.join(tmp, "out")
            with self.assertRaises(FileNotFoundError):
                bsr.build(maps, [], out, CHAOS_DIR, GAME_DIR, challenges=[], stealth=None)
            self.assertFalse(os.path.exists(out))

    def test_every_note_links_the_one_campaign_page(self):
        import build_scout_report as bsr
        url = ("https://www.moddb.com/mods/cc-shockwave/addons/"
               "shockwave-chaos-stealth-commander-gla-originalzh-campaigns-ver2-harder-and-bet")
        self.assertEqual(bsr.stealth_page(), url)
        self.assertIn(f"]({url}) on ModDB, udr's upload (one download for the whole GLA Chaos Stealth campaign)",
                      bsr.stealth_download())

    def test_your_answers_name_the_players_side_by_faction(self):
        import build_scout_report as bsr
        self.assertEqual(bsr.general_name("FactionGLAStealthGeneral"), "Stealth General")
        self.assertEqual(bsr.general_name("FactionGLA"), "plain GLA (no general)")
        self.assertEqual(bsr.general_name("FactionChinaSpecialWeaponsGeneral"), "Artillery General")
        self.assertEqual(bsr.general_name("FactionChinaTankGeneral"), "Tank General")

    def test_plain_gla_checks_about_the_stealth_player_count_only_the_plain_ones(self):
        from tools import scout_hard as sh
        m = ArtMission(things=[thing("GLACommandCenter", 100, 100, side="Me")])
        m.player = Side("Me", "FactionGLAStealthGeneral", True, [], ["GLA"])
        names = sh.Names(None)
        text = lambda *c: sh.condition_text(act(*c), m, names)
        self.assertEqual(text("PLAYER_HAS_OBJECT_COMPARISON", "Me", 0, 1, "GLACommandCenter"),
                         "you have fewer than 1 GLACommandCenter, the plain GLA kind: only the 1 the map gives you "
                         "counts, not the ones your Stealth General builds")
        self.assertEqual(text("BUILT_BY_PLAYER", "GLAPalace", "Me"),
                         "you built GLAPalace, the plain GLA kind: your Stealth General never builds it, so this "
                         "never counts yours")
        # about an enemy side, or the player's own kind: no note
        self.assertEqual(text("PLAYER_HAS_OBJECT_COMPARISON", "GLA", 0, 1, "GLAPalace"), "GLA has fewer than 1 GLAPalace")
        self.assertEqual(text("BUILT_BY_PLAYER", "Slth_GLAPalace", "Me"), "you built Slth_GLAPalace")
        # plain GLA (GLA01) builds the plain kinds itself
        m.player = Side("Me", "FactionGLA", True, [], ["GLA"])
        self.assertEqual(text("BUILT_BY_PLAYER", "GLAPalace", "Me"), "you built GLAPalace")

    @unittest.skipUnless(os.path.exists(os.path.join(CHAOS_DIR, "!Shw_ini.gib")), "needs Chaos v49")
    def test_a_plain_kind_the_stealth_general_builds_gets_no_note(self):
        from tools import scout_hard as sh
        m = ArtMission()
        m.player = Side("Me", "FactionGLAStealthGeneral", True, [], ["GLA"])
        text = sh.condition_text(act("BUILT_BY_PLAYER", "GLAPowerPlant", "Me"), m, sh.Names(_art_catalog()))
        self.assertTrue(text.startswith("you built Power Plant (GLAPowerPlant)"), text)
        self.assertNotIn("plain GLA", text)


HAVE_ARTILLERY = os.path.exists(os.path.join(CHAOS_DIR, "!Shw_ini.gib")) and os.path.exists(
    os.path.join(MAPS_DIR, "China 01 Chaos Artility General - Fully Unlocked"))


@functools.lru_cache(maxsize=None)
def _art_catalog():
    from tools import cameo_names as cn
    return sr.Catalog(cn.Chaos(CHAOS_DIR, GAME_DIR))


def _beat_sources(step):
    """The text inside a beat step's last parentheses (its sources), or "" when it does not end with one."""
    s = step.rstrip().removesuffix(".")
    if not s.endswith(")"):
        return ""
    depth = 0
    for i in range(len(s) - 1, -1, -1):
        depth += {")": 1, "(": -1}.get(s[i], 0)
        if depth == 0:
            return s[i + 1:-1]
    return ""


def _cited_scripts(sources, known):
    """([script name], [text that is no known script name]) of the sources' "script X" / "scripts X, Y and Z" parts
    (split at ";"); names are matched against the map's own (known), longest first, so a name may hold commas."""
    names, misses = [], []
    for part in sources.split(";"):
        rest = part.strip()
        if not re.match(r"scripts? ", rest):
            continue
        rest = rest.split(" ", 1)[1]
        while rest:
            hits = [k for k in known if rest.startswith(k) and re.match(r"(, and |, | and |$)", rest[len(k):])]
            if not hits:
                misses.append(rest)
                break
            hit = max(hits, key=len)
            names.append(hit)
            rest = re.sub(r"^(, and |, | and )", "", rest[len(hit):])
    return names, misses


@functools.lru_cache(maxsize=None)
def _chaos_names():
    """{display name: {Object template}} of every object Chaos names (4 letters or more)."""
    from tools import cameo_names as cn
    chaos = _art_catalog().chaos
    out = collections.defaultdict(set)
    for b in chaos.ini["Object"].values():
        name = cn._object_name(chaos, b["name"])
        if name and len(name.strip()) >= 4:
            out[name.strip()].add(b["name"])
    return dict(out)


def _power_drops(chaos, buttons):
    """The objects the special powers of these command buttons drop in (Lend Lease Artillery: V4 Launchers): button
    -> SpecialPower -> the OCL / UpgradeOCL of each OCLSpecialPower module using it -> that list's ObjectNames and
    Payload."""
    from tools import cameo_names as cn
    powers = set()
    for b in buttons:
        cb = chaos.ini["CommandButton"].get(b.lower())
        if cb:
            powers |= {v.split()[0].lower() for k, v in cn._fields(cb["lines"]) if k == "SpecialPower" and v.split()}
    ocls = set()
    for ob in chaos.ini["Object"].values():
        module = None
        for line in ob["lines"]:
            s = line.split(";")[0].strip()
            if re.match(r"(?i)(Behavior|Body|Draw|ClientUpdate)\s*=", s):
                module = {"power": None, "ocls": set()} if re.search(r"(?i)=\s*OCLSpecialPower\b", s) else None
                continue
            if module is None:
                continue
            m = re.match(r"(?i)SpecialPowerTemplate\s*=\s*(\S+)", s)
            if m:
                module["power"] = m.group(1).lower()
            m = re.match(r"(?i)(UpgradeOCL|OCL)\s*=\s*(.+)", s)
            if m:
                module["ocls"].add(m.group(2).split()[-1].lower())
            if module["power"] in powers:
                ocls |= module["ocls"]
    out = set()
    for name in ocls:
        body = chaos.ini["ObjectCreationList"].get(name)
        for line in (body or {}).get("lines", []):
            s = line.split(";")[0].strip()
            m = re.match(r"(?i)(ObjectNames|Payload)\s*=\s*(.+)", s)
            if m:
                out |= {w for w in m.group(2).split() if not w.isdigit()}
    return out


def _side_names(mission):
    """The display names of everything on the player's side or the enemy's in this mission: what the player's general
    builds, what each enemy side's faction builds (when it is a playable one), every object placed on the map, every
    team unit and every object a script names, and the names of the command buttons a script uses (a power the enemy
    fires, "Anthrax Bomb") and of the player's general powers."""
    from tools import cameo_names as cn
    from tools import unit_lookup as ul
    cat = _art_catalog()
    chaos = cat.chaos
    factions = {mission.player.faction} | {s.faction for s in mission.sides if s.name in mission.enemies}
    templates, buttons = set(), set()
    for g in ul.generals(chaos):
        if g.template in factions:
            templates |= set(ul.buildable(chaos, g))
            fields = dict(cn._fields(chaos.ini["PlayerTemplate"][g.template.lower()]["lines"]))
            for key in ("PurchaseScienceCommandSetRank1", "PurchaseScienceCommandSetRank3",
                        "PurchaseScienceCommandSetRank8", "SpecialPowerShortcutCommandSet"):
                cs = chaos.ini["CommandSet"].get((fields.get(key) or "").split()[0].lower()) if fields.get(key) else None
                buttons |= {b.split()[0] for _slot, b in cn._fields(cs["lines"]) if b.split()} if cs else set()
    templates |= {t.template for t in mission.things}
    templates |= {u for team in mission.teams.values() for u, _n in team.units}
    for s in mission.scripts:
        for a in [c for ors in s.conditions for c in ors] + list(s.actions) + list(s.else_actions):
            templates |= {p.str_value for p in a.params if p.str_value}
    buttons |= templates
    OB, CB = chaos.ini["Object"], chaos.ini["CommandButton"]
    templates |= _power_drops(chaos, buttons)
    names = set()
    for t in templates:
        if t.lower() in OB:
            names |= {cat.get(t).name.strip(), (cn._object_name(chaos, t) or "").strip()}
    for b in buttons:
        if b.lower() in CB:
            names.add(cn._clean(chaos.strings.get(cn._label(chaos, dict(cn._fields(CB[b.lower()]["lines"]))).lower(),
                                                  "")).strip())
    return names - {""}


def _names_in(text, names):
    """The names (longest first, whole words, plurals too: "Rocket Buggies", each place of the text used once) that
    appear in the text."""
    found, taken = [], []
    for name in sorted(names, key=len, reverse=True):
        forms = re.escape(name) + r"(?:s|es)?" + (f"|{re.escape(name[:-1])}ies" if name.endswith("y") else "")
        for m in re.finditer(r"(?<![\w-])(?:" + forms + r")(?![\w-])", text):
            if not any(a < m.end() and m.start() < b for a, b in taken):
                taken.append((m.start(), m.end()))
                found.append(name)
    return found


def _check_beat_citations(test, n, m, steps, known_names, object_names=()):
    """Every beat step of mission m cites scripts that exist in its map, cells inside the grid and unit names the
    player's side or an enemy side can have. object_names: the map's own object names the steps may use (GLA03's
    "Airport Terminal", GLA04's "Blackthorne's Bridge"); they are no unit names."""
    scripts = {s.name.strip() for s in m.scripts}
    sides = _side_names(m)
    test.assertTrue(steps, n)
    for step in steps:
        cited, misses = _cited_scripts(_beat_sources(step), scripts)
        test.assertEqual(misses, [], (n, step))
        plain = step                     # the map's own names (scripts, teams, waypoints) are no unit names
        for name in sorted(list(cited) + list(object_names), key=len, reverse=True):
            plain = plain.replace(name, "")
        for part in _beat_sources(step).split(";"):
            if re.match(r"\s*(teams?|waypoints?) ", part):
                plain = plain.replace(part.strip(), "")
        units = _names_in(plain, known_names)
        cells = plain
        for name in sorted(units, key=len, reverse=True):    # "V4 Launcher" holds no cell
            cells = cells.replace(name, "")
        for letter, row in re.findall(r"(?<![\w-])([A-Z])(\d+)(?![\w-])", cells):
            test.assertIn(letter, "ABCDEFGH"[:sr.GRID], (n, step))
            test.assertTrue(1 <= int(row) <= sr.GRID, (n, step))
        test.assertEqual([x for x in units if x not in sides], [], (n, step))



def _check_group_cells(test, key, job):
    """Every "group N at C4" in a mission's hand lines and beat steps names a group the note numbers N and puts at C4
    (the numbers follow the distance from the start, so moving the start renumbers them)."""
    from tools import scout_notes
    notes = scout_notes.for_mission(key)
    scout = sr.build_scout(_art_catalog(), job.mission, job.ini, notes, answers=job.answers)
    cells = {str(g.number): g.cell for g in scout["groups"]}
    text = " ".join(notes["lines"] + notes["beat"])
    wrong = sorted({(g, c, cells.get(g)) for g, c in re.findall(r"group (\d+) at ([A-H][1-8])", text)
                    if cells.get(g) != c})
    test.assertEqual(wrong, [], key)

@unittest.skipUnless(HAVE_ARTILLERY, "needs Chaos v49 and udr's China Chaos Artillery maps")
class RealArtillery(unittest.TestCase):
    def test_all_22_maps_load_as_the_artillery_general(self):
        import build_scout_report as bsr
        folders = [f for _n, main, _l, versions in bsr.ARTILLERY for f in [main] + [v for _l2, v in versions]]
        self.assertEqual(len(folders), 21)                         # 12 main maps and 9 versions
        for f in folders:
            m, _ini, preview = bsr.load_map(MAPS_DIR, f)
            self.assertEqual(m.player.faction, "FactionChinaSpecialWeaponsGeneral", f)
            self.assertTrue(m.enemies, f)
            self.assertTrue(preview, f)

    def test_china_01_why_its_hard_and_the_soft_version(self):
        import build_scout_report as bsr
        from tools import scout_hard as sh
        job = bsr.artillery_job(MAPS_DIR, 1)
        self.assertIn("(https://www.moddb.com/mods/cc-shockwave/addons/china-01-chaos-artility-general-fully-unlocked)",
                      job.download)
        tank = bsr.china_job(MAPS_DIR, "China10 Chaos Tank")
        self.assertEqual((tank.download, tank.moddb), (bsr.tank_download(), bsr.tank_page()))
        lines = sh.why_hard(job.mission, job.ini, _art_catalog())
        text = "\n".join(lines)
        self.assertIn("GLA_1 gets $75,000 (every difficulty, once; script add power ups)", text)
        self.assertIn("Rank 10", text)
        self.assertIn("are born Heroic when their owner has", text)
        self.assertIn("about 85 from your Command Center", text)
        self.assertIn("(script !player built shit trigger). ⚠️ **What you build sets it off.**", text)
        (label, soft, soft_ini), = job.versions
        self.assertEqual(label, "Soft (our copy)")
        diff = sh.version_diff(job.mission, job.ini, soft, soft_ini, _art_catalog())
        self.assertIn("big red button (switched off at the start); build up (switched off at the start); !player "
                      "built shit trigger (runs on no difficulty (was Easy + Normal + Hard))", diff[0])
        self.assertIn("!tank team: SCUD Launcher −1", diff[1])

    def test_china_12_hard_money_is_the_gift_minus_the_upgrades_the_script_buys(self):
        # EXPO_GivePlayerRadar C (first frame, every difficulty) gives $3,600 and orders three upgrades; the game
        # charges each one that lands (ProductionUpdate::queueUpgrade), so Hard starts with 10,000 + 3,600 - costs
        import build_scout_report as bsr
        from tools import cameo_names as cn
        from tools import scout_hard as sh
        from tools import scout_notes
        chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)
        m, ini, _p = bsr.load_map(MAPS_DIR, next(main for n, main, _l, _v in bsr.ARTILLERY if n == 12))
        s = next(x for x in m.scripts if x.name == "EXPO_GivePlayerRadar C")
        gift, landed = 0, {}
        for a in s.actions:
            if a.name == "PLAYER_GIVE_MONEY":
                gift += a.params[1].int_value
            elif a.name in sh.BUTTON_WHO:
                button = a.params[sh.BUTTON_WHO[a.name] + 1].str_value
                if sh.button_lands(a, button, m, ini, chaos):
                    upgrade = dict(cn._fields(chaos.ini["CommandButton"][button.lower()]["lines"]))["Upgrade"]
                    landed[button] = int(float(cn._first(chaos.ini["Upgrade"], upgrade, "BuildCost")))
        self.assertEqual(gift, 3600)
        self.assertEqual(landed, {"Command_UpgradeChinaRadar": 500, "Command_UpgradeChinaRedguardCaptureBuilding": 1000})
        hard = 10000 + gift - sum(landed.values())
        notes = scout_notes.for_mission(bsr.artillery_title(12))
        self.assertIn(f"${hard:,}", notes["beat"][0])
        self.assertIn(f"${hard:,}", " ".join(notes["lines"]))

    def test_every_beat_step_cites_real_scripts_cells_and_names(self):
        import build_scout_report as bsr
        from tools import scout_notes
        known_names = _chaos_names()
        plans = [(n, main, bsr.artillery_title(n)) for n, main, _l, _v in bsr.ARTILLERY]
        plans.append(("China10 Tank", "China10 Chaos Tank", "China10"))
        for n, main, key in plans:
            m, _ini, _p = bsr.load_map(MAPS_DIR, main)
            _check_beat_citations(self, n, m, scout_notes.for_mission(key)["beat"], known_names)

    def test_every_group_the_notes_name_is_where_the_note_puts_it(self):
        import build_scout_report as bsr
        for n, _main, _l, _v in bsr.ARTILLERY:
            _check_group_cells(self, bsr.artillery_title(n), bsr.artillery_job(MAPS_DIR, n))
        _check_group_cells(self, "China10", bsr.china_job(MAPS_DIR, "China10 Chaos Tank"))

    def test_every_hand_note_area_and_target_is_on_its_map(self):
        import build_scout_report as bsr
        from tools import mapfile, scout_notes
        for n, main, _l, _v in bsr.ARTILLERY:
            m, _ini, _p = bsr.load_map(MAPS_DIR, main)
            notes = scout_notes.for_mission(bsr.artillery_title(n))
            polys = mapfile.polygons(m.buf)
            names = {t.name for t in m.things if t.name}
            self.assertEqual([a.polygon for a in notes["areas"] if a.polygon not in polys], [], n)
            self.assertEqual([t.name for t in notes["targets"] if t.name not in names], [], n)


HAVE_STEALTH = os.path.exists(os.path.join(CHAOS_DIR, "!Shw_ini.gib")) and os.path.exists(
    os.path.join(MAPS_DIR, "GLA01 Chaos Stealth Ver2"))


@unittest.skipUnless(HAVE_STEALTH, "needs Chaos v49 and udr's GLA Chaos Stealth maps")
class RealStealth(unittest.TestCase):
    def test_all_12_maps_load_with_their_players_faction(self):
        import build_scout_report as bsr
        for n in bsr.STEALTH:
            m, _ini, preview = bsr.load_map(MAPS_DIR, bsr.stealth_folder(n))
            self.assertEqual(m.player.faction, "FactionGLAStealthGeneral", n)
            self.assertTrue(m.enemies, n)
            self.assertTrue(preview, n)

    def test_every_beat_step_cites_real_scripts_cells_and_names(self):
        import build_scout_report as bsr
        from tools import scout_notes
        known_names = _chaos_names()
        for n in bsr.STEALTH:
            m, _ini, _p = bsr.load_map(MAPS_DIR, bsr.stealth_folder(n))
            notes = scout_notes.for_mission(bsr.stealth_title(n))
            named = [t.name for t in m.things if t.name] + [t.name for t in notes["targets"]]
            _check_beat_citations(self, n, m, notes["beat"], known_names, named)

    def test_every_group_the_notes_name_is_where_the_note_puts_it(self):
        import build_scout_report as bsr
        for n in bsr.STEALTH:
            _check_group_cells(self, bsr.stealth_title(n), bsr.stealth_job(MAPS_DIR, n))

    def test_every_hand_note_area_and_target_is_on_its_map(self):
        import build_scout_report as bsr
        from tools import mapfile, scout_notes
        for n in bsr.STEALTH:
            m, _ini, _p = bsr.load_map(MAPS_DIR, bsr.stealth_folder(n))
            notes = scout_notes.for_mission(bsr.stealth_title(n))
            polys = mapfile.polygons(m.buf)
            names = {t.name for t in m.things if t.name}
            self.assertEqual([a.polygon for a in notes["areas"] if a.polygon not in polys], [], n)
            self.assertEqual([t.name for t in notes["targets"] if t.name not in names], [], n)


if __name__ == "__main__":
    unittest.main()
