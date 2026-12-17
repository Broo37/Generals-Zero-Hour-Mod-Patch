"""Copies of udr's USA Chaos Laser missions played as the Armor General (build_play_as_armor.py)."""
import collections
import dataclasses
import os
import shutil
import tempfile
import types
import unittest

import build_lend_lease_fix as lend_lease
from build_play_as_armor import (ACCEPTED_CLASHES, ARMOR, ARMOR_FACTION, CC_TAGS, COPIES, EXPECTED_CLASHES, LEFTOVERS,
                                 SCIENCES, STAND_INS, TOWNES_MAPS)
from tests.paths import HAVE_CHAOS_INI
from tests.test_play_as_tao import calls, factions, script_shape
from tools import cameo_names, mapcopy, mapfile, mapswap, play_as, unit_lookup

USA = tuple(f"USA{n:02d} Chaos Laser - Unlocked" for n in range(1, 13) if n != 10)
TOWNES = "FactionAmericaLaserGeneral"
# his B-52 Cruise Missile Strike has the plain USA Command Center's Carrier Airstrike type: a captured plain one
B52 = ("SuperweaponB52CruisMissileStrike", "AmericaCommandCenter", "SuperweaponCarrierAirstrike")
# his Artillery Barrage has the type of GLA's Skydiver Bomb and China's Artillery Barrage: a captured Command Center
ARTY_GLA = ("SuperweaponUSAArtilleryBarrage", "GLACommandCenter", "SuperweaponSkydiverBomb")
ARTY_CHINA = ("SuperweaponUSAArtilleryBarrage", "ChinaCommandCenter", "SuperweaponArtilleryBarrage")
ARTY_CHEM = ("SuperweaponUSAArtilleryBarrage", "Chem_GLACommandCenter", "SuperweaponSkydiverBomb")
# twins Chaos has that he can't build: a stand-in takes their place
UNBUILDABLE = {"Armor_AmericaVehicleTomahawk", "Armor_AmericaVehicleDualM198"}


def usa_path(name):
    return os.path.join(play_as.MAPS_DIR, name, name + ".map")


def load_usa(name):
    with open(usa_path(name), "rb") as f:
        return mapfile.decompress_map(f.read())


def usa_ini(name):
    return mapcopy.read_map_ini(os.path.join(play_as.MAPS_DIR, name))


HAVE_USA = HAVE_CHAOS_INI and all(os.path.exists(usa_path(s)) for s in USA)
SKIP_USA = "Chaos or udr's USA Chaos Laser maps not installed"
_CHAOS = []


def chaos():
    if not _CHAOS:
        _CHAOS.append(lend_lease.load_chaos())
    return _CHAOS[0]


class TableTest(unittest.TestCase):
    def test_table(self):
        g = ARMOR
        self.assertEqual((g.label, g.map_word, g.faction, g.prefix, g.own_cc, g.side_bar, g.script_prefix),
                         ("Armor", "Armor", "FactionAmericaArmorGeneral", "Armor_", "Armor_AmericaCommandCenter",
                          "Armor_SpecialPowerShortcutUSA", "PlayAsArmor_"))
        self.assertEqual(ARMOR_FACTION, g.faction)
        self.assertIs(g.source, play_as.TOWNES_SOURCE)
        self.assertEqual(TOWNES_MAPS, USA)
        self.assertIsNone(g.power_plant)
        self.assertEqual(g.copies[0], ("USA01 Chaos Laser - Unlocked", "USA01 Chaos Armor"))
        self.assertEqual(g.copies[-1], ("USA12 Chaos Laser - Unlocked", "USA12 Chaos Armor"))
        self.assertEqual(len(g.copies), 11)
        self.assertFalse([c for c in g.copies if "USA10" in c[0] or "USA10" in c[1]])
        self.assertEqual(COPIES, g.copies)
        self.assertEqual((g.twins, g.twin_lines, g.kept_sides, g.idle_sides, g.map_cc_tags), ({}, {}, {}, {}, {}))
        self.assertEqual(g.no_fix, frozenset(USA))
        self.assertEqual(g.own_clashes, [])

    def test_armor_names(self):
        self.assertEqual(STAND_INS, {
            "Lazr_AmericaVehicleTomahawk": "Armor_ArmericaVehicleHowitzer",
            "Lazr_AmericaVehicleComanche": "Armor_AmericaVehicleLittleBird",
            "Lazr_AmericaFireBase": "AmericaFireBase",
            "Lazr_AmericaInfantryChronoSoldier": "AmericaInfantryChronoSoldier",
            "Lazr_AmericaInfantryPathfinder": "AmericaInfantryPathfinder",
            "Lazr_SCIENCE_Paradrop1": "SCIENCE_CrusaderParadrop1",
            "Lazr_SCIENCE_Paradrop2": "SCIENCE_CrusaderParadrop2",
            "Lazr_SCIENCE_Paradrop3": "SCIENCE_CrusaderParadrop3",
            "Lazr_SCIENCE_A10ThunderboltMissileStrike1": "SCIENCE_A10ThunderboltMissileStrike1",
            "Lazr_SCIENCE_A10ThunderboltMissileStrike2": "SCIENCE_A10ThunderboltMissileStrike2",
            "Lazr_SCIENCE_A10ThunderboltMissileStrike3": "SCIENCE_A10ThunderboltMissileStrike3"})
        self.assertIs(ARMOR.stand_ins, STAND_INS)
        self.assertEqual(LEFTOVERS, {"Lazr_AmericaParticleBombLauncher", "Lazr_AmericaTankBigLaserTank",
                                     "Lazr_AmericaVehicleIxDrone", "Lazr_AmericaVehicleBattleDrone",
                                     "Lazr_AmericaPDLTower", "Lazr_AmericaPDLTowerReal", "Lazr_CelebrusTurret",
                                     "Lazr_AmericaVehicleDualM198", "Lazr_AmericaJetStealthFighter"})
        self.assertIs(ARMOR.leftovers, LEFTOVERS)
        self.assertEqual(SCIENCES, {"SCIENCE_USALaserArtillary": "SCIENCE_Howitzer"})
        self.assertIs(ARMOR.sciences, SCIENCES)

    def test_side_bar_table(self):
        self.assertEqual(CC_TAGS, {"ModuleTag_Hornet01": "SuperweaponCarrierAirstrike"})
        self.assertIs(ARMOR.cc_tags, CC_TAGS)
        self.assertEqual(EXPECTED_CLASHES, [B52])
        self.assertIs(ARMOR.expected_clashes, EXPECTED_CLASHES)
        self.assertEqual(ACCEPTED_CLASHES, {
            USA[0]: [ARTY_GLA], USA[1]: [ARTY_GLA], USA[3]: [ARTY_GLA], USA[5]: [ARTY_CHINA, ARTY_GLA],
            USA[6]: [ARTY_CHINA], USA[7]: [ARTY_GLA, B52], USA[8]: [ARTY_GLA, B52], USA[9]: [ARTY_GLA],
            USA[10]: [ARTY_CHEM, ARTY_GLA]})
        self.assertIs(ARMOR.accepted_clashes, ACCEPTED_CLASHES)


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos not installed")
class NamesTest(unittest.TestCase):
    def name(self, raw):
        return play_as.new_name(chaos(), ARMOR, raw)

    def test_twin(self):
        self.assertEqual(self.name("Lazr_AmericaCommandCenter"), "Armor_AmericaCommandCenter")
        self.assertEqual(self.name("Lazr_AmericaTankCrusader"), "Armor_AmericaTankCrusader")
        self.assertEqual(self.name("Lazr_AmericaTankPaladin"), "Armor_AmericaTankPaladin")

    def test_stand_ins(self):
        for townes, stand_in in STAND_INS.items():
            with self.subTest(townes):
                self.assertEqual(self.name(townes), stand_in)
        # the stand-in beats the twin Chaos has but no command set builds
        self.assertIn("armor_americavehicletomahawk", chaos().ini["Object"])

    def test_leftovers(self):
        for name in LEFTOVERS:
            with self.subTest(name):
                self.assertIsNone(self.name(name))

    def test_unknown_name_stops_the_build(self):
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "Lazr_NoSuchThing"):
            self.name("Lazr_NoSuchThing")

    def test_installed_chaos_passes(self):   # Review Focus 1
        play_as.check_names(chaos(), ARMOR)
        play_as.check_chaos(chaos(), ARMOR)

    def test_railgun_science_follows_the_stand_in(self):
        # the Railgun Artillery needs Townes's SCIENCE_USALaserArtillary; its stand-in, the Mammoth Mattress, needs his
        # SCIENCE_Howitzer, so a lock on the one becomes a lock on the other (the final review)
        objects = chaos().ini["Object"]
        science = lambda obj: (cameo_names._first(objects, obj, "Science") or "").strip()
        self.assertEqual(science("Lazr_AmericaVehicleTomahawk"), "SCIENCE_USALaserArtillary")
        self.assertEqual(science(STAND_INS["Lazr_AmericaVehicleTomahawk"]), "SCIENCE_Howitzer")
        self.assertEqual(SCIENCES[science("Lazr_AmericaVehicleTomahawk")],
                         science(STAND_INS["Lazr_AmericaVehicleTomahawk"]))

    def test_no_own_clash(self):   # Review Focus 1
        both = ["AmericaCommandCenter", "Armor_AmericaCommandCenter"]
        self.assertEqual(lend_lease.side_bar_clashes(chaos(), both, removed={"AmericaCommandCenter": set(CC_TAGS)},
                                                     side_bar="Armor_SpecialPowerShortcutUSA"), [])


# per map, how many strings the swap changes, by kind (the 2026-12-17 dry run)
EXPECTED_CHANGES = {
    USA[0]: {"faction": 1, "object": 72, "param": 32, "science": 1, "unlock": 2},
    USA[1]: {"faction": 1, "object": 44},
    USA[2]: {"faction": 1, "object": 38, "param": 3},
    USA[3]: {"faction": 1, "object": 43, "team_unit": 45, "param": 34, "unlock": 2},
    USA[4]: {"faction": 1, "object": 56, "team_unit": 14, "param": 40, "unlock": 1},
    USA[5]: {"faction": 1, "object": 58, "team_unit": 3, "param": 19},
    USA[6]: {"faction": 1, "object": 39, "param": 56},
    USA[7]: {"faction": 1, "object": 33, "team_unit": 5, "param": 4},
    USA[8]: {"faction": 1, "object": 12, "team_unit": 22, "param": 5},
    USA[9]: {"faction": 1, "object": 9, "team_unit": 42, "param": 66},
    USA[10]: {"faction": 1, "object": 12, "param": 42},
}
# the human side of each map (the engine's rule), which is also its only Townes side
PLAYERS = dict(zip(USA, ["Player", "Player", "Player", "ThePlayer", "PlyrAmericaAirForce", "ThePlayer", "Player",
                         "The_Player", "ThePlayer", "PlyrPLAYER", "player0001"]))
# udr's hidden plain A-10 levels: on his promotion screen, not Townes's, so the copy opens them (the Tao-set rule);
# every one sits in a script udr switched off
UNLOCKS = sorted([("USA01", "Limit Player Rank", "SCIENCE_A10ThunderboltMissileStrike2"),
                  ("USA01", "Limit Player Rank", "SCIENCE_A10ThunderboltMissileStrike3"),
                  ("USA04", "TechTree_Setup", "SCIENCE_A10ThunderboltMissileStrike2"),
                  ("USA04", "TechTree_Setup", "SCIENCE_A10ThunderboltMissileStrike3"),
                  ("USA05", "Setup_CommandBar", "SCIENCE_A10ThunderboltMissileStrike3")])


def is_townes(value):
    return (value or "").strip().lower().startswith("lazr_")


@unittest.skipUnless(HAVE_USA, SKIP_USA)
class SwapTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ch = chaos()
        cls.maps = {}
        for src in USA:
            before = load_usa(src)
            after, changes = play_as.play_as(cls.ch, ARMOR, before)
            cls.maps[src] = (before, after, changes)

    def each(self):
        return [(src,) + triple for src, triple in self.maps.items()]

    def test_player_side_is_the_human_side(self):
        for src, before, _after, _changes in self.each():
            with self.subTest(map=src):
                self.assertEqual(play_as.player_side(ARMOR, before), PLAYERS[src])

    def test_refuses_its_own_output(self):
        for src, _before, after, _changes in self.each():
            with self.subTest(map=src), self.assertRaisesRegex(play_as.PlayAsMismatch, "already swapped"):
                play_as.player_side(ARMOR, after)

    def test_change_counts_are_pinned(self):
        counts = {src: dict(collections.Counter(kind for kind, _o, _n in changes))
                  for src, _b, _a, changes in self.each()}
        total = collections.Counter()
        for c in counts.values():
            total.update(c)
        self.assertEqual(total["faction"], 11)
        self.assertEqual(total["object"] + total["team_unit"] + total["param"], 848)
        self.assertEqual((total["science"], total["unlock"]), (1, 5))
        self.assertEqual(counts, EXPECTED_CHANGES)

    def test_sides_that_become_yours(self):
        for src, _before, after, _changes in self.each():
            with self.subTest(map=src):
                self.assertEqual([o for o, f in factions(after) if f.strip() == ARMOR_FACTION], [PLAYERS[src]])
                self.assertEqual([o for o, f in factions(after) if f.strip() == TOWNES], [])

    def written_objects(self):
        objects = chaos().ini["Object"]
        return {new.strip() for _s, _b, _a, changes in self.each() for kind, _old, new in changes
                if kind in ("object", "team_unit", "param") and new.strip().lower() in objects}

    def test_every_armor_name_is_his_to_build(self):   # Review Focus 3
        his = {n for n in self.written_objects() if n.lower().startswith("armor_")}
        build = {k.lower() for k in unit_lookup.buildable(self.ch, types.SimpleNamespace(template=ARMOR_FACTION))}
        self.assertEqual(len(his), 32)   # 30 twins, the Mammoth Mattress and the Missile Bird
        self.assertEqual(sorted(t for t in his if t.lower() not in build), [])

    def test_no_unbuildable_twin(self):   # Review Focus 3
        bad = {n.lower() for n in UNBUILDABLE}
        for src, _before, after, _changes in self.each():
            with self.subTest(map=src):
                self.assertEqual([r for r in mapswap.string_refs(after) if r.value.strip().lower() in bad], [])

    def test_no_laser_left(self):
        leftovers = {n.lower() for n in LEFTOVERS}
        for src, _before, after, _changes in self.each():
            with self.subTest(map=src):
                left = [r for r in mapswap.string_refs(after)
                        if is_townes(r.value) and r.value.strip().lower() not in leftovers]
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

    def science_lines(self, src, action="PLAYER_SCIENCE_AVAILABILITY"):
        """[(before call, after call)] of the player's lines of one science action."""
        before, after, _changes = self.maps[src]
        return [(b, a) for b, a in zip(calls(before), calls(after))
                if b[1] == action and b[2] and b[2][0] == PLAYERS[src]]

    def test_rank_powers(self):
        renamed, opened = collections.Counter(), collections.Counter()
        for src in USA:
            with self.subTest(map=src):
                for b, a in self.science_lines(src):
                    old, new = [v.strip() for v in b[2][1:3]], [v.strip() for v in a[2][1:3]]
                    want = play_as.new_name(self.ch, ARMOR, old[0]) if is_townes(old[0]) else SCIENCES.get(old[0], old[0])
                    self.assertEqual(new[0], want)
                    if new[1] != old[1]:
                        self.assertEqual(new[1], play_as.UNLOCKED)
                        opened[src[:5]] += 1
                    renamed[want != old[0]] += 1
        self.assertEqual(renamed[True], 7)   # 3 Crusader Paradrop + 3 A-10 stand-ins + the Railgun science (USA01)
        self.assertEqual(opened, {"USA01": 2, "USA04": 2, "USA05": 1})

    def test_unlocks_are_the_plain_a10_in_switched_off_scripts(self):
        found = []
        for src, before, after, _changes in self.each():
            scripts = list(mapfile.iter_scripts(before))
            switched_on = {a.params[0].str_value.strip() for s in scripts for a in s.actions + s.else_actions
                           if a.name == "ENABLE_SCRIPT" and a.params}
            for s, t in zip(scripts, mapfile.iter_scripts(after)):
                for a, b in zip(s.actions + s.else_actions, t.actions + t.else_actions):
                    if a.name == "PLAYER_SCIENCE_AVAILABILITY" and a.params[2].str_value != b.params[2].str_value:
                        found.append((src[:5], s.name, a.params[1].str_value.strip()))
                        self.assertEqual((s.active, s.name in switched_on), (0, False), (src, s.name))
        self.assertEqual(sorted(found), UNLOCKS)

    def test_no_townes_science_left_where_he_has_his_own(self):
        # a power on Townes's promotion screen that isn't on his stays in the player's lines only when he has nothing
        # like it (the Super Weapon set's final review found Leaflet Drop under another name; this set's found the
        # Railgun Artillery science, whose stand-in needs his SCIENCE_Howitzer)
        townes = {s.lower() for s in play_as.renamable_sciences(self.ch, TOWNES)}
        his = {s.lower() for s in play_as.renamable_sciences(self.ch, ARMOR_FACTION)}
        left = set()
        for src in USA:
            for action in play_as.SCIENCE_ACTIONS:
                for _b, a in self.science_lines(src, action):
                    name = a[2][1].strip()
                    if name.lower() in townes and name.lower() not in his:
                        left.add(name)
        self.assertEqual(left, {"SCIENCE_AmericaMechAmbush", "SCIENCE_Pathfinder", "SCIENCE_SpectreGunshipSolo",
                                "SCIENCE_SpectreGunshipSolo2", "SCIENCE_SpectreGunshipSolo3"})

    def test_grants_are_renamed_too(self):
        for src in USA:
            for action in ("PLAYER_GRANT_SCIENCE", "PLAYER_ACQUIRED_SCIENCE"):
                for b, a in self.science_lines(src, action):
                    with self.subTest(map=src, line=b):
                        old = b[2][1].strip()
                        want = play_as.new_name(self.ch, ARMOR, old) if is_townes(old) else SCIENCES.get(old, old)
                        self.assertEqual(a[2][1].strip(), want)

    def test_superweapon_triggers(self):
        # udr's lines that wake the enemy when the player builds a superweapon: those with a clause that counts the
        # Particle Cannon without the ICBM still fire for him; the others look only for the ICBM he has no version of
        icbm, cannon = "Lazr_AmericaParticleBombLauncher", "Armor_AmericaParticleCannonUplink"
        fires, never = set(), set()
        for src, _before, after, _changes in self.each():
            for s in mapfile.iter_scripts(after):
                clauses = [{(p.str_value or "").strip() for c in cl for p in c.params} for cl in s.conditions]
                if any(icbm in cl for cl in clauses):
                    (fires if any(cannon in cl and icbm not in cl for cl in clauses) else never).add((src[:5], s.name))
        self.assertEqual(fires, {("USA04", "Script 8398"), ("USA05", "Super weapon Condition"), ("USA06", "If_Has_PC"),
                                 *{("USA06", f"pca{n}") for n in range(1, 7)}, ("USA07", "Script 5564"),
                                 ("USA09", "Turn On"), ("USA11", "karl on  !")})
        self.assertEqual(never, {("USA06", "!Activate scuds"), ("USA06", "!kill em boi!"), ("USA07", "Script 1249"),
                                 ("USA11", "ALL OUT !"), ("USA12", "turn on karl"), ("USA12", "turn on Scud 2")})

    def test_usa11_ambush_keeps_its_patriot_route(self):
        # GLA's Rebel Ambush fires on War Factory + Barracks + (Fire Base or Patriot): he can't build the plain Fire
        # Base, so only the Patriot branch can fire for him
        _before, after, _changes = self.maps[USA[9]]
        ambush = [s for s in mapfile.iter_scripts(after) if s.name.startswith("Use Rebel Ambush")]
        self.assertEqual(sorted(s.name for s in ambush), ["Use Rebel Ambush01", "Use Rebel Ambush02",
                                                          "Use Rebel Ambush03"])
        for s in ambush:
            with self.subTest(script=s.name):
                clauses = [{(p.str_value or "").strip() for c in cl for p in c.params} for cl in s.conditions]
                self.assertEqual(len(clauses), 2)
                for cl in clauses:
                    self.assertLessEqual({"Armor_AmericaWarFactory", "Armor_AmericaBarracks"}, cl)
                self.assertEqual(sorted(("AmericaFireBase" in cl, "Armor_AmericaPatriotBattery" in cl)
                                        for cl in clauses), [(False, True), (True, False)])

    def test_usa11_pathfinder_reinforcements_count_plain_pathfinders(self):
        # udr's USA11 sends the Pathfinder team by C-130 while the player has 2 or fewer Pathfinders: the copy counts the
        # plain Pathfinder, which he can't build, so he always counts as lacking them (the final review; doc note)
        _before, after, _changes = self.maps[USA[9]]
        conds = {s.name: [(c.name, [(p.str_value or "").strip() or p.int_value for p in c.params])
                          for cl in s.conditions for c in cl] for s in mapfile.iter_scripts(after)
                 if s.name in ("PLAYER_Monitor_Pathfinders_Lacking", "PLAYER_Monitor_Pathfinders_Sufficient")}
        self.assertEqual(sorted(conds), ["PLAYER_Monitor_Pathfinders_Lacking", "PLAYER_Monitor_Pathfinders_Sufficient"])
        for name, cs in conds.items():
            with self.subTest(script=name):
                self.assertEqual([(c, p[-1]) for c, p in cs],
                                 [("PLAYER_HAS_OBJECT_COMPARISON", "AmericaInfantryPathfinder")])
        build = {k.lower() for k in unit_lookup.buildable(self.ch, types.SimpleNamespace(template=ARMOR_FACTION))}
        self.assertNotIn("americainfantrypathfinder", build)

    def test_no_added_lines(self):
        for src, _before, after, _changes in self.each():
            with self.subTest(map=src):
                self.assertEqual(play_as.add_twins(self.ch, ARMOR, after), (after, []))

    def test_leftovers_are_never_placed_or_created(self):   # Review Focus 4
        leftovers = {n.lower() for n in LEFTOVERS}
        for src, before, after, _changes in self.each():
            for buf in (before, after):
                with self.subTest(map=src):
                    made = [(r.kind, r.action, r.value) for r in mapswap.string_refs(buf)
                            if r.value.strip().lower() in leftovers and (r.kind in ("object", "team_unit") or (
                                r.kind == "param" and r.action.startswith("CREATE_")))]
                    self.assertEqual(made, [])

    def test_stand_ins_where_udr_counts_them(self):
        swaps = {"Lazr_AmericaVehicleTomahawk": "Armor_ArmericaVehicleHowitzer",
                 "Lazr_AmericaVehicleComanche": "Armor_AmericaVehicleLittleBird",
                 "Lazr_AmericaFireBase": "AmericaFireBase",
                 "Lazr_AmericaInfantryChronoSoldier": "AmericaInfantryChronoSoldier",
                 "Lazr_AmericaInfantryPathfinder": "AmericaInfantryPathfinder",
                 "Lazr_AmericaTankPaladin": "Armor_AmericaTankPaladin",
                 "Lazr_AmericaTankCrusader": "Armor_AmericaTankCrusader"}
        seen = collections.Counter()
        for src, before, after, _changes in self.each():
            for a, b in zip(mapswap.string_refs(before), mapswap.string_refs(after)):
                if a.value.strip() in swaps:
                    self.assertEqual(b.value.strip(), swaps[a.value.strip()], (src, a))
                    seen[(src[:5], a.value.strip(), a.kind)] += 1
        for townes in swaps:
            self.assertGreater(sum(n for (_m, name, _k), n in seen.items() if name == townes), 0, townes)
        # USA04's HillBase AI counts the player's Comanches and Railguns: now his Missile Birds and Mammoth Mattresses
        self.assertGreater(seen[("USA04", "Lazr_AmericaVehicleComanche", "param")], 0)
        self.assertGreater(seen[("USA04", "Lazr_AmericaVehicleTomahawk", "param")], 0)


class MapIniTest(unittest.TestCase):
    def rename(self, text):
        return play_as.rename_ini_objects(chaos(), ARMOR, text)

    @unittest.skipUnless(HAVE_USA, SKIP_USA)
    def test_usa09_headers_move(self):
        text = usa_ini(USA[8])
        new, moved = self.rename(text)
        self.assertEqual(moved, [("Lazr_AmericaCommandCenter", "Armor_AmericaCommandCenter"),
                                 ("Lazr_AmericaWarFactory", "Armor_AmericaWarFactory")])
        self.assertEqual(new, text.replace("Object Lazr_AmericaCommandCenter", "Object Armor_AmericaCommandCenter")
                         .replace("Object Lazr_AmericaWarFactory", "Object Armor_AmericaWarFactory"))
        self.assertEqual(play_as.fix_map_ini(ARMOR, new, add_block=False), new)
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "Townes things"):
            play_as.fix_map_ini(ARMOR, text, add_block=False)

    @unittest.skipUnless(HAVE_USA, SKIP_USA)
    def test_other_maps_have_nothing_to_move(self):
        for src in USA:
            if src != USA[8]:
                with self.subTest(map=src):
                    text = usa_ini(src)
                    self.assertEqual(self.rename(text), (text, []))

    @unittest.skipUnless(HAVE_CHAOS_INI, "Chaos not installed")
    def test_a_leftover_header_stops_the_build(self):
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "Lazr_AmericaVehicleDualM198"):
            self.rename("Object Lazr_AmericaVehicleDualM198\r\nEnd\r\n")

    @unittest.skipUnless(HAVE_CHAOS_INI, "Chaos not installed")
    def test_a_stand_in_header_stops_the_build(self):
        # the plain Fire Base is every side's: moving the block would change the enemy's Fire Bases too
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "Lazr_AmericaFireBase"):
            self.rename("Object Lazr_AmericaFireBase\r\nEnd\r\n")

    @unittest.skipUnless(HAVE_CHAOS_INI, "Chaos not installed")
    def test_a_second_block_stops_the_build(self):
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "Armor_AmericaWarFactory"):
            self.rename("Object Lazr_AmericaWarFactory\r\nEnd\r\n\r\nObject Armor_AmericaWarFactory\r\nEnd\r\n")

    def test_no_map_ini(self):
        self.assertEqual(self.rename(None), (None, []))


@unittest.skipUnless(HAVE_USA, SKIP_USA)
class SideBarTest(unittest.TestCase):
    def test_new_clashes_are_exactly_the_accepted_ones(self):   # Review Focus 1
        ch = chaos()
        for src in USA:
            with self.subTest(map=src):
                before, ini = load_usa(src), usa_ini(src)
                after = play_as.play_as(ch, ARMOR, before)[0]
                fixed = play_as.fix_map_ini(ARMOR, play_as.rename_ini_objects(ch, ARMOR, ini)[0], add_block=False)
                self.assertEqual(play_as.new_clashes(ch, ARMOR, before, ini, after, fixed),
                                 ACCEPTED_CLASHES.get(src, []))


BUILT = [USA[0], USA[7], USA[8]]
SCRATCH = BUILT + [USA[2]]


@unittest.skipUnless(HAVE_USA, SKIP_USA)
class BuildTest(unittest.TestCase):
    """Builds three copies into a scratch Maps folder holding copies of udr's folders: USA01 (map.ini kept as udr's),
    USA08 (the accepted B-52 and Artillery Barrage clashes; its plain Command Centers keep every power), USA09 (map.ini
    blocks moved to his buildings, the accepted clashes)."""

    @classmethod
    def setUpClass(cls):
        cls.ch = chaos()
        cls.maps = tempfile.mkdtemp()
        cls.dst = {}
        for src in SCRATCH:
            shutil.copytree(os.path.join(play_as.MAPS_DIR, src), os.path.join(cls.maps, src))
        for src in BUILT:
            cls.dst[src] = play_as.build(ARMOR, cls.maps, src, ARMOR.copy_name(src), cls.ch)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.maps)

    def read(self, folder, fn):
        with open(os.path.join(folder, fn), "rb") as f:
            return f.read()

    def test_the_copy_holds_the_sources_files_renamed(self):
        for src in BUILT:
            with self.subTest(map=src):
                out, folder = ARMOR.copy_name(src), os.path.join(self.maps, src)
                self.assertEqual(self.dst[src], os.path.join(self.maps, out))
                mine = [f for f in os.listdir(folder) if os.path.splitext(f)[0].lower() == src.lower()]
                ini = ["map.ini"] if mapcopy.map_ini_path(folder) else []
                self.assertEqual(sorted(os.listdir(self.dst[src])),
                                 sorted([out + os.path.splitext(f)[1].lower() for f in mine] + ini))
                for f in mine:
                    ext = os.path.splitext(f)[1].lower()
                    if ext in (".tga", ".wak"):
                        self.assertEqual(self.read(self.dst[src], out + ext), self.read(folder, f))

    def test_the_copy_is_the_swapped_map(self):
        for src in BUILT:
            with self.subTest(map=src):
                got = mapfile.decompress_map(self.read(self.dst[src], ARMOR.copy_name(src) + ".map"))
                self.assertEqual(got, play_as.play_as(self.ch, ARMOR, load_usa(src))[0])

    def test_map_ini(self):   # Review Focus 2
        for src in (USA[0], USA[7]):
            with self.subTest(map=src):
                folder = os.path.join(self.maps, src)
                udr = mapcopy.map_ini_path(folder)
                if udr:
                    self.assertEqual(self.read(self.dst[src], "map.ini"), self.read(folder, os.path.basename(udr)))
                else:
                    self.assertNotIn("map.ini", os.listdir(self.dst[src]))
        got = self.read(self.dst[USA[8]], "map.ini").decode("latin-1")
        self.assertEqual(got, play_as.rename_ini_objects(
            self.ch, ARMOR, mapcopy.read_map_ini(os.path.join(self.maps, USA[8])))[0])
        self.assertNotIn("lazr_", got.lower())
        self.assertIn("Object Armor_AmericaWarFactory", got)
        # no side-bar block: a copy removes only the modules udr removed (USA09's Strategy Center spy tag), and none
        # from the plain Command Center
        for src in BUILT:
            if "map.ini" in os.listdir(self.dst[src]):
                with self.subTest(map=src):
                    copy = self.read(self.dst[src], "map.ini").decode("latin-1")
                    removed = play_as._ini_lines(copy, "RemoveModule")
                    self.assertEqual(removed, play_as._ini_lines(mapcopy.read_map_ini(
                        os.path.join(self.maps, src)), "RemoveModule"))
                    self.assertFalse([n for n, _w in removed if n.lower() == "americacommandcenter"])
                    self.assertNotIn(ARMOR.fix_comment, copy)

    def test_an_unaccepted_clash_stops_the_build(self):
        src = USA[7]
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "AmericaCommandCenter"):
            play_as.build(dataclasses.replace(ARMOR, accepted_clashes={}), self.maps, src, src + " - X", self.ch)
        self.assertFalse(os.path.exists(os.path.join(self.maps, src + " - X")))

    def test_an_accepted_clash_that_stops_happening_stops_the_build(self):
        src = USA[2]
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "no longer happen"):
            play_as.build(dataclasses.replace(ARMOR, accepted_clashes={src: [B52]}), self.maps, src, src + " - X",
                          self.ch)
        self.assertFalse(os.path.exists(os.path.join(self.maps, src + " - X")))

    def test_rebuilding_gives_the_same_files(self):
        src = USA[7]
        first = {f: self.read(self.dst[src], f) for f in os.listdir(self.dst[src])}
        play_as.build(ARMOR, self.maps, src, ARMOR.copy_name(src), self.ch)
        self.assertEqual({f: self.read(self.dst[src], f) for f in os.listdir(self.dst[src])}, first)


if __name__ == "__main__":
    unittest.main()
