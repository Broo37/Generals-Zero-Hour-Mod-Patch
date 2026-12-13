"""Copies of udr's China Chaos Tank missions played as the Infantry General (build_play_as_infantry.py)."""
import collections
import unittest

import build_play_as_infantry as infantry
from build_play_as_infantry import INFANTRY
from tests.paths import HAVE_CHAOS_INI
from tests.test_play_as_tao import HAVE_MAPS, SKIP, calls, chaos, factions, ini_of, load, script_shape
from tools import mapfile, mapswap, play_as

INFA = "FactionChinaInfantryGeneral"
STAND_INS = {
    "Tank_ChinaTankBattleMaster": "ChinaTankBattleMaster",
    "Tank_ChinaTankOriginalEmperor": "Infa_ChinaTankOverlord_PlayerVersion",
    "Tank_ChinaTankEmperor": "Infa_ChinaTankOverlord_PlayerVersion",
    "Tank_ChinaTankWarMaster": "Infa_ChinaTankOverlord_PlayerVersion",
    "Tank_ChinaSentryTower": "Infa_ChinaGattlingCannon",
    "Tank_Command_ConstructChinaVehicleHackerVan": "Ifna_Command_ConstructChinaVehicleHackerVan",
    "Tank_Command_UpgradeChinaNuclearTanks": "Command_UpgradeChinaChainGuns",
    "Tank_Command_UpgradeChinaUraniumShells": "Command_UpgradeChinaBlackNapalm",
}
COMMENT = ("; Play as Infantry (build_play_as_infantry.py): the plain China Command Center loses the power that shares "
           "a type with the Infantry General's side-bar Cash Hack")


class TableTest(unittest.TestCase):
    def test_table(self):
        self.assertEqual((INFANTRY.label, INFANTRY.faction, INFANTRY.prefix, infantry.INFA),
                         ("Infantry", INFA, "Infa_", INFA))
        self.assertEqual(INFANTRY.copies[0], ("China01 Chaos Tank", "China01 Chaos Tank - Infantry"))
        self.assertEqual(len(INFANTRY.copies), 12)
        self.assertEqual(infantry.COPIES, INFANTRY.copies)
        self.assertEqual(INFANTRY.truck_scripts[0], "PlayAsInfantry_TruckArrived")
        self.assertEqual((INFANTRY.own_cc, INFANTRY.side_bar, INFANTRY.power_plant),
                         ("Infa_ChinaCommandCenter", "Infa_SpecialPowerShortcutChina", "Infa_ChinaPowerPlant"))

    def test_map_ini_block(self):
        self.assertEqual(play_as.fix_map_ini(INFANTRY, None),
                         COMMENT + "\r\nObject ChinaCommandCenter\r\n  RemoveModule ModuleTag_20\r\nEnd\r\n")

    def test_refuses_a_map_ini_that_already_changes_tag_20(self):
        with self.assertRaises(ValueError):
            play_as.fix_map_ini(INFANTRY, "Object ChinaCommandCenter\r\n  RemoveModule ModuleTag_20\r\nEnd\r\n")
        out = play_as.fix_map_ini(INFANTRY, "Object ChinaCommandCenter\r\n  RemoveModule ModuleTag_17\r\nEnd\r\n")
        self.assertTrue(out.endswith("  RemoveModule ModuleTag_20\r\nEnd\r\n"))


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos not installed")
class NamesTest(unittest.TestCase):
    def test_twins(self):
        self.assertEqual(play_as.new_name(chaos(), INFANTRY, "Tank_ChinaTankDragon"), "Infa_ChinaTankDragon")
        self.assertEqual(play_as.new_name(chaos(), INFANTRY, "Tank_ChinaInfantryRedguard"), "Infa_ChinaInfantryRedguard")

    def test_stand_ins(self):
        self.assertEqual(INFANTRY.stand_ins, STAND_INS)
        for kwai, his in STAND_INS.items():
            with self.subTest(kwai=kwai):
                self.assertEqual(play_as.new_name(chaos(), INFANTRY, kwai), his)

    def test_chaos_spelling_and_whitespace(self):   # Review Focus 4
        self.assertEqual(play_as.new_name(chaos(), INFANTRY, "tank_chinatankbattlemaster"), "ChinaTankBattleMaster")
        self.assertEqual(play_as.new_name(chaos(), INFANTRY, " Tank_Command_ConstructChinaVehicleHackerVan\r"),
                         " Ifna_Command_ConstructChinaVehicleHackerVan\r")

    def test_leftover(self):
        self.assertIsNone(play_as.new_name(chaos(), INFANTRY, "Tank_ChinaIndustrialPlant"))

    def test_installed_chaos_passes(self):
        play_as.check_names(chaos(), INFANTRY)
        play_as.check_chaos(chaos(), INFANTRY)

    def test_renames_go_from_kwais_screen_to_his(self):
        kwai = play_as.promotion_sciences(chaos(), play_as.KWAI)
        his = play_as.promotion_sciences(chaos(), INFA)
        self.assertEqual(INFANTRY.sciences, {
            "SCIENCE_ChinaCarpetBomb": "Early_SCIENCE_ChinaCarpetBomb",
            "SCIENCE_Frenzy1": "Early_SCIENCE_Frenzy1", "SCIENCE_Frenzy2": "Early_SCIENCE_Frenzy2",
            "SCIENCE_Frenzy3": "Early_SCIENCE_Frenzy3",
            "SCIENCE_TankParadrop1": "Infa_SCIENCE_InfantryParadrop1",
            "SCIENCE_TankParadrop2": "Infa_SCIENCE_InfantryParadrop2",
            "SCIENCE_TankParadrop3": "Infa_SCIENCE_InfantryParadrop3"})
        for old, new in INFANTRY.sciences.items():
            with self.subTest(old=old):
                self.assertIn(old, kwai)
                self.assertIn(new, his)


# per map, how many strings the swap changes, by kind (the 2026-12-13 dry run; China09's two spy-post locks keep
# udr's value, so it has no unlock)
EXPECTED_CHANGES = {
    "China01 Chaos Tank": {"faction": 1, "object": 47, "param": 6},
    "China02 Chaos Tank": {"faction": 1, "object": 13, "team_unit": 4, "param": 7, "science": 2, "unlock": 3},
    "China03 Chaos Tank": {"faction": 1, "object": 18, "team_unit": 24, "param": 6, "science": 1, "unlock": 2},
    "China04 Chaos Tank": {"faction": 1, "object": 7, "team_unit": 8, "param": 9, "unlock": 4},
    "China05 Chaos Tank": {"faction": 1, "object": 26, "param": 6, "unlock": 1},
    "China06 Chaos Tank": {"faction": 1, "object": 14, "param": 2, "science": 4, "unlock": 4},
    "China07 Chaos Tank": {"faction": 1, "object": 29, "param": 2},
    "China08 Chaos Tank": {"faction": 1, "object": 12, "param": 6, "science": 7},
    "China09 Chaos Tank": {"faction": 1, "object": 102, "team_unit": 3, "param": 5, "science": 5, "gift": 6},
    "China10 Chaos Tank": {"faction": 1, "object": 24, "param": 6, "science": 3, "unlock": 4},
    "China11 Chaos Tank": {"faction": 1, "object": 32, "team_unit": 4, "param": 6, "unlock": 2},
    "China12 Chaos Tank": {"faction": 1, "object": 41},
}


@unittest.skipUnless(HAVE_MAPS, SKIP)
class SwapTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ch = chaos()
        cls.maps = {}
        for src in play_as.SOURCES:
            before = load(src)
            gifts = play_as.map_gifts(ini_of(src))
            after, changes = play_as.play_as(cls.ch, INFANTRY, before, gifts)
            cls.maps[src] = (before, after, changes, gifts)

    def each(self):
        return [(src,) + quad for src, quad in self.maps.items()]

    def player_lines(self, src, action):
        """[(before call, after call)] of the player's lines of one science action, in file order."""
        before, after, _changes, _gifts = self.maps[src]
        player = play_as.player_side(INFANTRY, before)
        return [(b, a) for b, a in zip(calls(before), calls(after)) if b[1] == action and b[2] and b[2][0] == player]

    def locks(self, src):
        return [a[2][1:] for _b, a in self.player_lines(src, "PLAYER_SCIENCE_AVAILABILITY")]

    def test_change_counts_are_pinned(self):
        for src, _before, _after, changes, _gifts in self.each():
            with self.subTest(map=src):
                self.assertEqual(dict(collections.Counter(kind for kind, _o, _n in changes)), EXPECTED_CHANGES[src])

    def test_player_is_the_infantry_general(self):
        for src, before, after, _changes, _gifts in self.each():
            with self.subTest(map=src):
                player = play_as.player_side(INFANTRY, before)
                self.assertEqual([o for o, f in factions(after) if f == INFA], [player])
                self.assertEqual([(o, f) for o, f in factions(after) if o != player],
                                 [(o, f) for o, f in factions(before) if o != player])

    def test_no_kwai_left(self):
        for src, _before, after, _changes, _gifts in self.each():
            with self.subTest(map=src):
                left = [r.value for r in mapswap.string_refs(after) if r.value.strip().lower().startswith("tank_")]
                self.assertEqual(left, ["Tank_ChinaIndustrialPlant"] if src == "China06 Chaos Tank" else [])

    def test_new_names_are_chaos_names(self):
        for src, _before, _after, changes, _gifts in self.each():
            with self.subTest(map=src):
                for kind, _old, new in changes:
                    if kind not in ("faction", "unlock"):
                        self.assertEqual(play_as.canonical(self.ch, new.strip()), new.strip())

    def test_only_planned_strings_change(self):
        for src, before, after, changes, _gifts in self.each():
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

    def test_battlemasters_and_emperors(self):
        before, after, _changes, _gifts = self.maps["China07 Chaos Tank"]
        player, owners = play_as.player_side(INFANTRY, before), mapfile.team_owners(after)
        mine = collections.Counter(p.template for p in mapfile.placed(after) if owners.get(p.team, p.team) == player)
        self.assertEqual((mine["ChinaTankBattleMaster"], mine["Infa_ChinaTankOverlord_PlayerVersion"]), (4, 6))

    def test_upgrade_buttons(self):
        maps = 0
        for src, before, after, _changes, _gifts in self.each():
            had = [c for c in calls(before) if c[1] == "COMMANDBAR_ADD_BUTTON_OBJECTTYPE_SLOT"
                   and c[2][1] == "Tank_ChinaPowerPlant"]
            if not had:
                continue
            maps += 1
            with self.subTest(map=src):   # each button keeps udr's slot (7 or 9, the order differs by map)
                swap = {"Tank_Command_UpgradeChinaNuclearTanks": "Command_UpgradeChinaChainGuns",
                        "Tank_Command_UpgradeChinaUraniumShells": "Command_UpgradeChinaBlackNapalm"}
                lines = sorted((c[2], c[3][2]) for c in calls(after) if c[1] == "COMMANDBAR_ADD_BUTTON_OBJECTTYPE_SLOT"
                               and c[2][1] == "Infa_ChinaPowerPlant")
                self.assertEqual(lines, sorted(([swap[c[2][0]], "Infa_ChinaPowerPlant", ""], c[3][2]) for c in had))
                self.assertEqual(sorted(slot for _s, slot in lines), [7, 9])
        self.assertEqual(maps, 9)

    def test_hack_van_button(self):
        after = self.maps["China06 Chaos Tank"][1]
        removes = [c[2][:2] for c in calls(after) if c[1] == "COMMANDBAR_REMOVE_BUTTON_OBJECTTYPE" and "HackerVan" in c[2][0]]
        self.assertEqual(removes, [["Ifna_Command_ConstructChinaVehicleHackerVan", "Infa_ChinaPropagandaCenter"]])

    def test_kwai_locks_carry_over(self):
        china06 = self.locks("China06 Chaos Tank")
        for science in ("Infa_SCIENCE_InfantryParadrop1", "Infa_SCIENCE_InfantryParadrop2",
                        "Infa_SCIENCE_InfantryParadrop3", "Early_SCIENCE_ChinaCarpetBomb"):
            with self.subTest(science=science):
                self.assertIn([science, "Hidden"], china06)
                self.assertNotIn([science, "Available"], china06)
        china08 = self.locks("China08 Chaos Tank")
        for science in ("Early_SCIENCE_Frenzy2", "Early_SCIENCE_Frenzy3"):
            self.assertEqual({av for s, av in china08 if s == science}, {"Hidden"})

    def test_locks_kwai_never_felt_open(self):
        # the user's option 2 (2026-12-09): a lock on a power Kwai can't buy did nothing in udr's missions, so it does
        # nothing for him either; a lock on a science the gift move renames keeps udr's value (China09)
        kwai = {s.lower() for s in play_as.promotion_sciences(self.ch, play_as.KWAI)}
        own = {s.lower() for s in play_as.promotion_sciences(self.ch, INFA)}
        for src in play_as.SOURCES:
            gift_names = {k.lower() for g in self.maps[src][3] for k in play_as.GIFTS[g][1]}
            with self.subTest(map=src):
                for b, a in self.player_lines(src, "PLAYER_SCIENCE_AVAILABILITY"):
                    old = b[2][1].lower()
                    if old not in kwai and old in own and old not in gift_names:
                        self.assertEqual(a[2][2], "Available", b)
                    else:
                        self.assertEqual(a[2][2], b[2][2], b)
        self.assertEqual({av for s, av in self.locks("China04 Chaos Tank") if s == "SCIENCE_NapalmStrike"}, {"Available"})
        # Review Focus 2: China02's map.ini has no gift, so its lock on his own Carpet Bomb opens
        self.assertEqual({av for s, av in self.locks("China02 Chaos Tank") if s == "Early_SCIENCE_ChinaCarpetBomb"},
                         {"Available"})

    def test_spy_post_gift_keeps_udrs_lock(self):
        before, after, _changes, _gifts = self.maps["China09 Chaos Tank"]
        player = play_as.player_side(INFANTRY, before)
        gift = sorted((a, strs) for _s, a, strs, _i in calls(after)
                      if a in ("PLAYER_SCIENCE_AVAILABILITY", "PLAYER_GRANT_SCIENCE", "COMMANDBAR_ADD_BUTTON_OBJECTTYPE_SLOT")
                      and any("ChinaCarpetBomb" in s for s in strs))
        self.assertEqual(gift, sorted(
            [("PLAYER_SCIENCE_AVAILABILITY", [player, "SCIENCE_ChinaCarpetBomb", "Hidden"])] * 2
            + [("PLAYER_GRANT_SCIENCE", [player, "SCIENCE_ChinaCarpetBomb"])] * 2
            + [("COMMANDBAR_ADD_BUTTON_OBJECTTYPE_SLOT", ["Command_ChinaCarpetBomb", "ChineeseSpyPost", ""])] * 2))
        acquired = [strs for _s, a, strs, _i in calls(after) if a == "PLAYER_ACQUIRED_SCIENCE" and "CarpetBomb" in strs[1]]
        self.assertEqual(acquired, [[player, "Early_SCIENCE_ChinaCarpetBomb"]])

    def test_other_sides_sciences_untouched(self):
        before, after, _changes, _gifts = self.maps["China05 Chaos Tank"]
        others = {"GLA_NE", "GLA_SO", "GLA_WE", "PlyrGLA"}
        pick = lambda buf: [c for c in calls(buf) if c[1] in play_as.SCIENCE_ACTIONS and c[2] and c[2][0] in others]
        self.assertTrue(pick(before))
        self.assertEqual(pick(after), pick(before))


@unittest.skipUnless(HAVE_MAPS, SKIP)
class OwnOutputTest(unittest.TestCase):
    def test_refuses_its_own_output(self):
        src = "China01 Chaos Tank"
        out = play_as.play_as(chaos(), INFANTRY, load(src), play_as.map_gifts(ini_of(src)))[0]
        with self.assertRaises(play_as.PlayAsMismatch):
            play_as.player_side(INFANTRY, out)


if __name__ == "__main__":
    unittest.main()
