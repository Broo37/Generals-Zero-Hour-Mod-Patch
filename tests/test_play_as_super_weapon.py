"""Copies of udr's USA Chaos Laser missions played as General Alexander, the Super Weapon General
(build_play_as_super_weapon.py)."""
import collections
import dataclasses
import os
import shutil
import tempfile
import types
import unittest

import build_lend_lease_fix as lend_lease
from build_play_as_super_weapon import (ACCEPTED_CLASHES, CC_TAGS, COPIES, EXPECTED_CLASHES, LEFTOVERS, OWN_CLASHES,
                                        SCIENCES, STAND_INS, SUPER_WEAPON, SUPER_WEAPON_FACTION, TOWNES_MAPS)
from tests.paths import HAVE_CHAOS_INI
from tests.test_play_as_tao import calls, factions, script_shape
from tools import mapcopy, mapfile, mapswap, play_as, unit_lookup

USA = tuple(f"USA{n:02d} Chaos Laser - Unlocked" for n in range(1, 13) if n != 10)
TOWNES = "FactionAmericaLaserGeneral"
# his Hypersonic Cruise Missile has the plain USA Command Center's Carrier Airstrike type: a captured plain one
CRUISE = ("SuperweaponHyperSonicCruiseMissile", "AmericaCommandCenter", "SuperweaponCarrierAirstrike")
# his own Command Center holds the Carpet Bomb and the Cruise Missile, one type: Chaos's own, every Super Weapon game
OWN = ("SuperweaponHyperSonicCruiseMissile", "SupW_AmericaCommandCenter", "SuperweaponCarpetBomb")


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
        g = SUPER_WEAPON
        self.assertEqual((g.label, g.map_word, g.faction, g.prefix, g.own_cc, g.side_bar, g.script_prefix),
                         ("Super Weapon", "Super Weapon", "FactionAmericaSuperWeaponGeneral", "SupW_",
                          "SupW_AmericaCommandCenter", "SupW_SpecialPowerShortcutUSA", "PlayAsSuperWeapon_"))
        self.assertEqual(SUPER_WEAPON_FACTION, g.faction)
        self.assertIs(g.source, play_as.TOWNES_SOURCE)
        self.assertEqual(TOWNES_MAPS, USA)
        self.assertIsNone(g.power_plant)
        self.assertEqual(g.copies[0], ("USA01 Chaos Laser - Unlocked", "USA01 Chaos Super Weapon"))
        self.assertEqual(g.copies[-1], ("USA12 Chaos Laser - Unlocked", "USA12 Chaos Super Weapon"))
        self.assertEqual(len(g.copies), 11)
        self.assertFalse([c for c in g.copies if "USA10" in c[0] or "USA10" in c[1]])
        self.assertEqual(COPIES, g.copies)
        self.assertEqual((g.twins, g.twin_lines, g.kept_sides, g.idle_sides, g.map_cc_tags), ({}, {}, {}, {}, {}))
        self.assertEqual(g.no_fix, frozenset(USA))

    def test_alexander_names(self):
        self.assertEqual(STAND_INS, {"Lazr_AmericaTankPaladin": "AmericaTankPaladin",
                                     "Lazr_SCIENCE_Paradrop1": "SCIENCE_TurretParadrop1",
                                     "Lazr_SCIENCE_Paradrop2": "SCIENCE_TurretParadrop2",
                                     "Lazr_SCIENCE_Paradrop3": "SCIENCE_TurretParadrop3"})
        self.assertIs(SUPER_WEAPON.stand_ins, STAND_INS)
        self.assertEqual(LEFTOVERS, {"Lazr_AmericaParticleBombLauncher", "Lazr_AmericaTankBigLaserTank",
                                     "Lazr_AmericaVehicleIxDrone", "Lazr_AmericaVehicleBattleDrone",
                                     "Lazr_AmericaPDLTower", "Lazr_AmericaPDLTowerReal", "Lazr_CelebrusTurret"})
        self.assertIs(SUPER_WEAPON.leftovers, LEFTOVERS)
        self.assertEqual(SCIENCES, {"SCIENCE_SpectreGunshipSolo": "SCIENCE_SpectreGunship1",
                                    "SCIENCE_SpectreGunshipSolo2": "SCIENCE_SpectreGunship2",
                                    "SCIENCE_SpectreGunshipSolo3": "SCIENCE_SpectreGunship3",
                                    "SCIENCE_LeafletDrop": "Early_SCIENCE_LeafletDrop"})
        self.assertIs(SUPER_WEAPON.sciences, SCIENCES)

    def test_side_bar_table(self):
        self.assertEqual(CC_TAGS, {"ModuleTag_22": "SuperweaponParadropAmerica",
                                   "ModuleTag_26": "SuperweaponA10ThunderboltMissileStrike",
                                   "ModuleTag_Hornet01": "SuperweaponCarrierAirstrike"})
        self.assertIs(SUPER_WEAPON.cc_tags, CC_TAGS)
        self.assertEqual(EXPECTED_CLASHES, [
            ("SuperweaponTurretParadrop", "AmericaCommandCenter", "SuperweaponParadropAmerica"),
            ("SupW_SuperweaponA10ThunderboltMissileStrike", "AmericaCommandCenter",
             "SuperweaponA10ThunderboltMissileStrike"),
            CRUISE, OWN])
        self.assertIs(SUPER_WEAPON.expected_clashes, EXPECTED_CLASHES)
        self.assertEqual(OWN_CLASHES, [OWN])
        self.assertIs(SUPER_WEAPON.own_clashes, OWN_CLASHES)
        self.assertEqual(ACCEPTED_CLASHES, {USA[7]: [CRUISE], USA[8]: [CRUISE]})
        self.assertIs(SUPER_WEAPON.accepted_clashes, ACCEPTED_CLASHES)


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos not installed")
class NamesTest(unittest.TestCase):
    def name(self, raw):
        return play_as.new_name(chaos(), SUPER_WEAPON, raw)

    def test_twin(self):
        self.assertEqual(self.name("Lazr_AmericaCommandCenter"), "SupW_AmericaCommandCenter")
        self.assertEqual(self.name("Lazr_AmericaInfantryCIAOfficer"), "Supw_AmericaInfantryCIAOfficer")
        self.assertEqual(self.name("Lazr_AmericaTankCrusader"), "SupW_AmericaTankCrusader")

    def test_stand_ins(self):
        for townes, stand_in in STAND_INS.items():
            with self.subTest(townes):
                self.assertEqual(self.name(townes), stand_in)

    def test_leftovers(self):
        for name in LEFTOVERS:
            with self.subTest(name):
                self.assertIsNone(self.name(name))

    def test_unknown_name_stops_the_build(self):
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "Lazr_NoSuchThing"):
            self.name("Lazr_NoSuchThing")

    def test_installed_chaos_passes(self):   # Review Focus 1
        play_as.check_names(chaos(), SUPER_WEAPON)
        play_as.check_chaos(chaos(), SUPER_WEAPON)
        both = ["AmericaCommandCenter", "SupW_AmericaCommandCenter"]
        self.assertEqual(lend_lease.side_bar_clashes(chaos(), both, removed={"AmericaCommandCenter": set(CC_TAGS)},
                                                     side_bar="SupW_SpecialPowerShortcutUSA"), [OWN])

    def test_own_clash_clock_follows_the_carpet_bomb(self):
        # the side bar takes a power's readiness from the building's first module of its type: on his Command Center
        # that is the Carpet Bomb he can't buy, so the side-bar Cruise Missile's clock may show it (the doc's
        # checklist says so)
        mods = [p for _t, p in lend_lease.power_modules(chaos(), "SupW_AmericaCommandCenter")
                if lend_lease.power_type(chaos(), p) == "SPECIAL_CARPET_BOMB"]
        self.assertEqual(mods, ["SuperweaponCarpetBomb", "SuperweaponHyperSonicCruiseMissile"])


# per map, how many strings the swap changes, by kind (the 2026-12-16 dry run)
EXPECTED_CHANGES = {
    USA[0]: {"faction": 1, "object": 72, "param": 33, "science": 4},
    USA[1]: {"faction": 1, "object": 44},
    USA[2]: {"faction": 1, "object": 38, "param": 3},
    USA[3]: {"faction": 1, "object": 43, "team_unit": 45, "param": 34, "science": 3},
    USA[4]: {"faction": 1, "object": 56, "team_unit": 14, "param": 40},
    USA[5]: {"faction": 1, "object": 58, "team_unit": 3, "param": 19, "science": 1},
    USA[6]: {"faction": 1, "object": 39, "param": 58},
    USA[7]: {"faction": 1, "object": 33, "team_unit": 5, "param": 4},
    USA[8]: {"faction": 1, "object": 12, "team_unit": 22, "param": 5},
    USA[9]: {"faction": 1, "object": 9, "team_unit": 42, "param": 67},
    USA[10]: {"faction": 1, "object": 12, "param": 43},
}
# the human side of each map (the engine's rule), which is also its only Townes side
PLAYERS = dict(zip(USA, ["Player", "Player", "Player", "ThePlayer", "PlyrAmericaAirForce", "ThePlayer", "Player",
                         "The_Player", "ThePlayer", "PlyrPLAYER", "player0001"]))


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
            after, changes = play_as.play_as(cls.ch, SUPER_WEAPON, before)
            cls.maps[src] = (before, after, changes)

    def each(self):
        return [(src,) + triple for src, triple in self.maps.items()]

    def test_player_side_is_the_human_side(self):
        for src, before, _after, _changes in self.each():
            with self.subTest(map=src):
                self.assertEqual(play_as.player_side(SUPER_WEAPON, before), PLAYERS[src])

    def test_refuses_its_own_output(self):
        for src, _before, after, _changes in self.each():
            with self.subTest(map=src), self.assertRaisesRegex(play_as.PlayAsMismatch, "already swapped"):
                play_as.player_side(SUPER_WEAPON, after)

    def test_change_counts_are_pinned(self):
        counts = {src: dict(collections.Counter(kind for kind, _o, _n in changes))
                  for src, _b, _a, changes in self.each()}
        total = collections.Counter()
        for c in counts.values():
            total.update(c)
        self.assertEqual(total["faction"], 11)
        self.assertEqual(total["object"] + total["team_unit"] + total["param"], 853)
        self.assertEqual((total["science"], total["unlock"]), (8, 0))
        self.assertEqual(counts, EXPECTED_CHANGES)

    def test_sides_that_become_yours(self):
        for src, _before, after, _changes in self.each():
            with self.subTest(map=src):
                self.assertEqual([o for o, f in factions(after) if f.strip() == SUPER_WEAPON_FACTION], [PLAYERS[src]])
                self.assertEqual([o for o, f in factions(after) if f.strip() == TOWNES], [])

    def test_every_twin_is_his_to_build(self):
        objects = chaos().ini["Object"]
        twins = {new.strip() for _s, _b, _a, changes in self.each() for kind, _old, new in changes
                 if kind in ("object", "team_unit", "param") and new.strip().lower().startswith("supw_")
                 and new.strip().lower() in objects}
        build = {k.lower() for k in unit_lookup.buildable(self.ch, types.SimpleNamespace(template=SUPER_WEAPON_FACTION))}
        self.assertEqual(len(twins), 36)
        self.assertEqual(sorted(t for t in twins if t.lower() not in build), [])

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
                self.assertEqual(differ, sorted(({"science": "param"}.get(k, k), o, n) for k, o, n in changes))

    def science_lines(self, src, action="PLAYER_SCIENCE_AVAILABILITY"):
        """[(before call, after call)] of the player's lines of one science action."""
        before, after, _changes = self.maps[src]
        return [(b, a) for b, a in zip(calls(before), calls(after))
                if b[1] == action and b[2] and b[2][0] == PLAYERS[src]]

    def test_rank_powers(self):
        renamed = collections.Counter()
        for src in USA:
            with self.subTest(map=src):
                for b, a in self.science_lines(src):
                    old, new = [v.strip() for v in b[2][1:3]], [v.strip() for v in a[2][1:3]]
                    if old[0] in SCIENCES:
                        want = SCIENCES[old[0]]
                    elif is_townes(old[0]):
                        want = play_as.new_name(self.ch, SUPER_WEAPON, old[0])
                    else:
                        want = old[0]
                    self.assertEqual(new, [want, old[1]])
                    renamed[want != old[0]] += 1
        self.assertEqual(renamed[True], 14)   # 8 science renames, 3 Paradrop stand-ins, 3 A-10 twins (USA01)

    def test_no_townes_science_left_where_he_has_his_own(self):
        # a power on Townes's promotion screen that isn't on Alexander's stays in the player's lines only when
        # Alexander has nothing like it (the final review found Leaflet Drop: Townes's SCIENCE_LeafletDrop is his
        # Early_SCIENCE_LeafletDrop)
        townes = {s.lower() for s in play_as.renamable_sciences(self.ch, TOWNES)}
        his = {s.lower() for s in play_as.renamable_sciences(self.ch, SUPER_WEAPON_FACTION)}
        left = set()
        for src in USA:
            for action in play_as.SCIENCE_ACTIONS:
                for _b, a in self.science_lines(src, action):
                    name = a[2][1].strip()
                    if name.lower() in townes and name.lower() not in his:
                        left.add(name)
        self.assertEqual(left, {"SCIENCE_AmericaMechAmbush", "SCIENCE_USALaserArtillary"})

    def test_grants_are_renamed_too(self):
        for src in USA:
            for action in ("PLAYER_GRANT_SCIENCE", "PLAYER_ACQUIRED_SCIENCE"):
                for b, a in self.science_lines(src, action):
                    with self.subTest(map=src, line=b):
                        old = b[2][1].strip()
                        want = (play_as.new_name(self.ch, SUPER_WEAPON, old) if is_townes(old)
                                else SCIENCES.get(old, old))
                        self.assertEqual(a[2][1].strip(), want)

    def test_superweapon_triggers(self):
        # udr's lines that wake the enemy when the player builds a superweapon: those with a clause that counts the
        # Particle Cannon without the ICBM still fire for Alexander; the others look only for the ICBM he has no
        # version of (docs/play-as-super-weapon.md, "udr's ICBM triggers")
        icbm, cannon = "Lazr_AmericaParticleBombLauncher", "SupW_AmericaParticleCannonUplink"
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

    def test_no_added_lines(self):
        for src, _before, after, _changes in self.each():
            with self.subTest(map=src):
                self.assertEqual(play_as.add_twins(self.ch, SUPER_WEAPON, after), (after, []))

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
        tanks = {"Lazr_AmericaTankPaladin": "AmericaTankPaladin", "Lazr_AmericaTankCrusader": "SupW_AmericaTankCrusader"}
        seen = collections.Counter()
        for src, before, after, _changes in self.each():
            for a, b in zip(mapswap.string_refs(before), mapswap.string_refs(after)):
                if a.value.strip() in tanks:
                    self.assertEqual(b.value.strip(), tanks[a.value.strip()], (src, a))
                    seen[(a.value.strip(), a.kind)] += 1
        for townes in tanks:
            self.assertGreater(seen[(townes, "object")], 0, townes)
        self.assertGreater(sum(n for (name, kind), n in seen.items() if kind != "object"), 0)


class MapIniTest(unittest.TestCase):
    def rename(self, text):
        return play_as.rename_ini_objects(chaos(), SUPER_WEAPON, text)

    @unittest.skipUnless(HAVE_USA, SKIP_USA)
    def test_usa09_headers_move(self):   # Review Focus 3
        text = usa_ini(USA[8])
        new, moved = self.rename(text)
        self.assertEqual(moved, [("Lazr_AmericaCommandCenter", "SupW_AmericaCommandCenter"),
                                 ("Lazr_AmericaWarFactory", "SupW_AmericaWarFactory")])
        self.assertEqual(new, text.replace("Object Lazr_AmericaCommandCenter", "Object SupW_AmericaCommandCenter")
                         .replace("Object Lazr_AmericaWarFactory", "Object SupW_AmericaWarFactory"))
        self.assertEqual(play_as.fix_map_ini(SUPER_WEAPON, new, add_block=False), new)
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "Townes things"):
            play_as.fix_map_ini(SUPER_WEAPON, text, add_block=False)

    @unittest.skipUnless(HAVE_USA, SKIP_USA)
    def test_other_maps_have_nothing_to_move(self):
        for src in USA:
            if src != USA[8]:
                with self.subTest(map=src):
                    text = usa_ini(src)
                    self.assertEqual(self.rename(text), (text, []))

    @unittest.skipUnless(HAVE_CHAOS_INI, "Chaos not installed")
    def test_a_leftover_header_stops_the_build(self):
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "Lazr_CelebrusTurret"):
            self.rename("Object Lazr_CelebrusTurret\r\nEnd\r\n")

    @unittest.skipUnless(HAVE_CHAOS_INI, "Chaos not installed")
    def test_a_stand_in_header_stops_the_build(self):
        # the plain Paladin is every side's: moving the block would change the enemy's Paladins too
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "Lazr_AmericaTankPaladin"):
            self.rename("Object Lazr_AmericaTankPaladin\r\nEnd\r\n")

    @unittest.skipUnless(HAVE_CHAOS_INI, "Chaos not installed")
    def test_a_second_block_stops_the_build(self):
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "SupW_AmericaWarFactory"):
            self.rename("Object Lazr_AmericaWarFactory\r\nEnd\r\n\r\nObject SupW_AmericaWarFactory\r\nEnd\r\n")

    def test_no_map_ini(self):
        self.assertEqual(self.rename(None), (None, []))


@unittest.skipUnless(HAVE_USA, SKIP_USA)
class SideBarTest(unittest.TestCase):
    def test_new_clashes_are_exactly_the_accepted_ones(self):   # Review Focus 1
        ch = chaos()
        for src in USA:
            with self.subTest(map=src):
                before, ini = load_usa(src), usa_ini(src)
                after = play_as.play_as(ch, SUPER_WEAPON, before)[0]
                fixed = play_as.fix_map_ini(SUPER_WEAPON, play_as.rename_ini_objects(ch, SUPER_WEAPON, ini)[0],
                                            add_block=False)
                self.assertEqual(play_as.new_clashes(ch, SUPER_WEAPON, before, ini, after, fixed),
                                 ACCEPTED_CLASHES.get(src, []))


BUILT = [USA[0], USA[7], USA[8]]
SCRATCH = BUILT + [USA[2]]


@unittest.skipUnless(HAVE_USA, SKIP_USA)
class BuildTest(unittest.TestCase):
    """Builds three copies into a scratch Maps folder holding copies of udr's folders: USA01 (map.ini kept as udr's),
    USA08 (the accepted Cruise Missile clash; its plain Command Centers keep every power), USA09 (map.ini blocks moved
    to Alexander's buildings, the accepted clash)."""

    @classmethod
    def setUpClass(cls):
        cls.ch = chaos()
        cls.maps = tempfile.mkdtemp()
        cls.dst = {}
        for src in SCRATCH:
            shutil.copytree(os.path.join(play_as.MAPS_DIR, src), os.path.join(cls.maps, src))
        for src in BUILT:
            cls.dst[src] = play_as.build(SUPER_WEAPON, cls.maps, src, SUPER_WEAPON.copy_name(src), cls.ch)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.maps)

    def read(self, folder, fn):
        with open(os.path.join(folder, fn), "rb") as f:
            return f.read()

    def test_the_copy_holds_the_sources_files_renamed(self):
        for src in BUILT:
            with self.subTest(map=src):
                out, folder = SUPER_WEAPON.copy_name(src), os.path.join(self.maps, src)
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
                got = mapfile.decompress_map(self.read(self.dst[src], SUPER_WEAPON.copy_name(src) + ".map"))
                self.assertEqual(got, play_as.play_as(self.ch, SUPER_WEAPON, load_usa(src))[0])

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
            self.ch, SUPER_WEAPON, mapcopy.read_map_ini(os.path.join(self.maps, USA[8])))[0])
        self.assertNotIn("lazr_", got.lower())
        self.assertIn("Object SupW_AmericaWarFactory", got)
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
                    self.assertNotIn(SUPER_WEAPON.fix_comment, copy)

    def test_an_unaccepted_clash_stops_the_build(self):
        src = USA[7]
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "AmericaCommandCenter"):
            play_as.build(dataclasses.replace(SUPER_WEAPON, accepted_clashes={}), self.maps, src, src + " - X",
                          self.ch)
        self.assertFalse(os.path.exists(os.path.join(self.maps, src + " - X")))

    def test_an_accepted_clash_that_stops_happening_stops_the_build(self):
        src = USA[2]
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "no longer happen"):
            play_as.build(dataclasses.replace(SUPER_WEAPON, accepted_clashes={src: [CRUISE]}), self.maps, src,
                          src + " - X", self.ch)
        self.assertFalse(os.path.exists(os.path.join(self.maps, src + " - X")))

    def test_rebuilding_gives_the_same_files(self):
        src = USA[7]
        first = {f: self.read(self.dst[src], f) for f in os.listdir(self.dst[src])}
        play_as.build(SUPER_WEAPON, self.maps, src, SUPER_WEAPON.copy_name(src), self.ch)
        self.assertEqual({f: self.read(self.dst[src], f) for f in os.listdir(self.dst[src])}, first)


if __name__ == "__main__":
    unittest.main()
