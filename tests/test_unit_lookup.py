"""Unit Lookup page (docs/superpowers/specs/2026-12-03-unit-lookup-page-design.md)."""
import base64
import functools
import io
import json
import os
import re
import unittest
import zlib

from PIL import Image

from tests.paths import CHAOS_GIB, GAME_DIR, HAVE_CHAOS
from tests.test_cameo_names import DAMAGE_INI, FLAME_INI, _fake_units
from tools import cameo_names as cn
from tools import unit_lookup as ul

CHAOS_DIR = os.path.dirname(CHAOS_GIB)


@functools.lru_cache(maxsize=None)
def _real_chaos():
    """Chaos v49 read once for every real-Chaos test class here (it takes a while)."""
    return cn.Chaos(CHAOS_DIR, GAME_DIR)


def _fake(ini, strings):
    chaos = cn.Chaos.__new__(cn.Chaos)          # real Chaos methods on a tiny INI instead of the archives
    chaos.ini, chaos.strings = cn.parse_ini([ini]), strings
    # no picture sheets here: each texture name paints its own plain color; a Badge* texture is a 24x22 lobby badge
    chaos.picture = lambda md, alpha=False: Image.new(
        "RGBA" if alpha else "RGB", (24, 22) if md["Texture"].lower().startswith("badge") else (120, 96),
        tuple(zlib.crc32(md["Texture"].encode()).to_bytes(4)[:3]))
    return chaos


def _template(name, side, display, start="", units=()):
    return (f"PlayerTemplate {name}\n  Side = {side}\n  PlayableSide = {'Yes' if start else 'No'}\n"
            f"  DisplayName = {display}\n" + (f"  StartingBuilding = {start}\n" if start else "")
            + "".join(f"  StartingUnit{i} = {u}\n" for i, u in enumerate(units)) + "End\n")


def _button(name, obj, label=None, command="UNIT_BUILD"):
    return (f"CommandButton {name}\n  Command = {command}\n  Object = {obj}\n"
            f"  TextLabel = {label or 'CONTROLBAR:' + obj}\n  ButtonImage = Pic\nEnd\n")


def _set(name, *buttons):
    return f"CommandSet {name}\n" + "".join(f"  {i + 1} = {b}\n" for i, b in enumerate(buttons)) + "End\n"


def _object(name, body="", kind="VEHICLE"):
    return f"Object {name}\n  KindOf = {kind}\n{body}End\n"


WALK_INI = (
    _template("FactionChinaTankGeneral", "ChinaTankGeneral", "GUI:TankGen", "TankCC", ["TankDozer"])
    + _template("FactionGLA", "GLA", "GUI:GLAGen", "GLACC", ["GLAWorker"])
    + _template("FactionCivilian", "Civilian", "GUI:Civ")
    + "MappedImage Pic\n  Texture = Pic.tga\nEnd\n"
    + "Science SCIENCE_X\n  DisplayName = SCIENCE:X\nEnd\n"
    + _button("Build_TankFactory", "TankFactory", command="DOZER_CONSTRUCT")
    + _button("Build_TankA", "TankA") + _button("Build_SharedTruck", "SharedTruck")
    + _button("Build_StubObj", "StubObj") + _button("Build_Hidden", "HiddenThing")
    + _button("Build_GLABarracks", "GLABarracks", command="DOZER_CONSTRUCT") + _button("Build_Drone", "Drone")
    + _set("TankDozerSet", "Build_TankFactory")
    + _set("TankFactorySet", "Build_TankA", "Build_SharedTruck", "Build_StubObj", "Build_Hidden")
    + _set("GLAWorkerSet", "Build_GLABarracks") + _set("GLABarracksSet", "Build_SharedTruck")
    + _set("TankAUpgradedSet", "Build_Drone")
    + _object("TankCC", kind="STRUCTURE") + _object("GLACC", kind="STRUCTURE")
    + _object("TankDozer", "  CommandSet = TankDozerSet\n")
    + _object("TankFactory", "  DisplayName = OBJECT:TankFactory\n  CommandSet = TankFactorySet\n", "STRUCTURE")
    + _object("OtherFactory", "  DisplayName = OBJECT:OtherFactory\n", "STRUCTURE")
    + _object("TankA", "  Prerequisites\n    Object = TankFactory OtherFactory\n    Science = SCIENCE_X\n  End\n"
                       "  Behavior = CommandSetUpgrade ModuleTag_Up\n    CommandSet = TankAUpgradedSet\n  End\n")
    + _object("SharedTruck") + _object("StubObj", "  BuildVariations = TankA\n") + _object("HiddenThing")
    + _object("Drone") + _object("GLAWorker", "  CommandSet = GLAWorkerSet\n")
    + _object("GLABarracks", "  CommandSet = GLABarracksSet\n", "STRUCTURE"))
WALK_STRINGS = {"gui:tankgen": "China Matryoshka-Tank General", "gui:glagen": "GLA GLA General", "gui:civ": "Civilian",
                "science:x": "Science X", "object:tankfactory": "Tank Factory", "object:otherfactory": "Other Factory",
                **{f"controlbar:{o.lower()}": o for o in ("TankFactory", "TankA", "SharedTruck", "StubObj",
                                                           "GLABarracks", "Drone")}}


class GeneralsTests(unittest.TestCase):
    """The playable generals and what each can build (the walk from its command center and dozer)."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake(WALK_INI, WALK_STRINGS)

    def test_generals(self):
        self.assertEqual([(g.side, g.label, g.short) for g in ul.generals(self.chaos)],
                         [("ChinaTankGeneral", "China Matryoshka-Tank (Tank)", "Tank"), ("GLA", "GLA GLA (GLA)", "GLA")])

    def test_short_name(self):
        for side, want in (("America", "USA"), ("China", "China"), ("GLA", "GLA"), ("ChinaTankGeneral", "Tank"),
                           ("AmericaSuperWeaponGeneral", "Super Weapon"), ("AmericaAirForceGeneral", "Air Force"),
                           ("ChinaSpecialWeaponsGeneral", "Special Weapons"), ("GLAToxinGeneral", "Toxin")):
            self.assertEqual(ul.short_name(side), want, side)

    def test_faction(self):                    # the side family a card's "USA vehicle" line names
        for side, want in (("America", "USA"), ("AmericaSuperWeaponGeneral", "USA"), ("China", "China"),
                           ("ChinaTankGeneral", "China"), ("GLA", "GLA"), ("GLAToxinGeneral", "GLA")):
            self.assertEqual(ul.faction(side), want, side)
        with self.assertRaisesRegex(ValueError, "Civilian"):
            ul.faction("Civilian")

    def test_walk(self):
        tank, gla = ul.generals(self.chaos)
        self.assertEqual(sorted(ul.buildable(self.chaos, tank)),
                         ["Drone", "SharedTruck", "StubObj", "TankA", "TankFactory"])   # no hidden button, no dozer
        self.assertEqual(sorted(ul.buildable(self.chaos, gla)), ["GLABarracks", "SharedTruck"])
        self.assertEqual(ul.buildable(self.chaos, gla)["SharedTruck"],
                         [ul.Build("SharedTruck", "Build_SharedTruck", "GLABarracks")])
        self.assertEqual([b.builder for b in ul.buildable(self.chaos, tank)["Drone"]], ["TankA"])   # upgrade's set

    def test_needs(self):                              # each requirement apart, its alternatives apart: one pill each
        self.assertEqual(ul.needs(self.chaos, "TankA"), [["Tank Factory", "Other Factory"], ["Science X"]])
        self.assertEqual(ul.needs(self.chaos, "SharedTruck"), [])

    def test_missing_start_raises(self):
        chaos = _fake(_template("FactionBroken", "GLA", "GUI:GLAGen", "Placeholder").replace(
            "  StartingBuilding = Placeholder\n", ""), {})
        with self.assertRaisesRegex(ValueError, "FactionBroken"):
            ul.buildable(chaos, ul.General("FactionBroken", "GLA", "x", "GLA"))

    def test_missing_object_raises(self):
        chaos = _fake(WALK_INI + _button("Build_Nope", "NoSuchThing") + _set("TankDozerSet", "Build_Nope"),
                      {**WALK_STRINGS, "controlbar:nosuchthing": "Nope"})
        with self.assertRaisesRegex(ValueError, "Build_Nope"):
            ul.buildable(chaos, ul.generals(chaos)[0])


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class ChaosGeneralsTests(unittest.TestCase):
    """The walk on the real Chaos v49."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _real_chaos()
        cls.generals = ul.generals(cls.chaos)

    def test_fifteen_generals(self):
        self.assertEqual(len(self.generals), 15)

    def test_disgruntled_civilian_only_salvage(self):
        by = {g.side: ul.buildable(self.chaos, g) for g in self.generals}
        builders = {side: [b.builder for b in made["Salv_GLAInfantryAngryMan"]]
                    for side, made in by.items() if "Salv_GLAInfantryAngryMan" in made}
        self.assertEqual(builders, {"GLASalvageGeneral": ["Salv_GLABarracks"]})
        self.assertEqual(ul.needs(self.chaos, "Salv_GLAInfantryAngryMan"), [["Palace", "Command Truck"]])   # either


def _armored(name, armor, kind="INFANTRY", extra=""):
    return (f"Object {name}\n  KindOf = {kind}\n{extra}  ArmorSet\n    Conditions = None\n    Armor = {armor}\n"
            f"  End\nEnd\n")


ARMOR_INI = (
    "Armor Tough\n  Armor = DEFAULT 50%\n  Armor = SNIPER 170%\nEnd\n"
    + "Armor Soft\n  Armor = FLAME 200%\nEnd\n"
    + _armored("ToughGuy", "Tough") + _armored("SoftGuy", "Soft") + _armored("JetGuy", "Soft", "AIRCRAFT")
    + "Object Naked\n  KindOf = INFANTRY\nEnd\n"
    + "Object UpgradedGuy\n  KindOf = INFANTRY\n  ArmorSet\n    Conditions = PLAYER_UPGRADE\n    Armor = Tough\n  End\n"
      "  ArmorSet\n    Armor = Soft\n  End\nEnd\n"                      # no Conditions line: the set as built
    + "ObjectReskin ReskinGuy ToughGuy\nEnd\n"
    + "Object StubGuy\n  KindOf = INFANTRY\n  BuildVariations = SoftGuy\nEnd\n"
    + "Object Squishy\n  KindOf = INFANTRY\n  CrushableLevel = 0\nEnd\n"
    + "Armor Invulnerable\n  Armor = DEFAULT 0%\nEnd\n"
    + _armored("MobNexus", "Invulnerable", "INFANTRY UNATTACKABLE",              # the Angry Mob's unseen holder
               "  Behavior = SpawnBehavior ModuleTag_05\n    SpawnTemplateName = SoftGuy\n"
               "    SpawnTemplateName = ToughGuy\n  End\n")
    + _armored("ChemMobNexus", "Invulnerable", "INFANTRY MOB_NEXUS",            # Chaos's Toxin copy: no UNATTACKABLE
               "  Behavior = SpawnBehavior ModuleTag_05\n    SpawnTemplateName = ToughGuy\n  End\n"))


class ArmorRankTests(unittest.TestCase):
    """Armor tables, the armor lines and the Your best / Hit and run ranking (2026-12-03 design, Ranking)."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake_units(DAMAGE_INI + FLAME_INI + ARMOR_INI)
        a = lambda obj: ul.attacker(cls.chaos, obj, obj[1:])
        cls.cannon, cls.flamer, cls.jet, cls.airgun = (a(o) for o in ("UCannon", "UFlamer", "UJet", "UAirBurst"))

    def test_armor_table_and_coefficient(self):
        t = ul.armor_table(self.chaos, "ToughGuy")
        self.assertEqual((ul.coefficient(t, "SNIPER"), ul.coefficient(t, "FLAME")), (1.7, 0.5))
        self.assertEqual(ul.armor_table(self.chaos, "Naked"), {})
        self.assertEqual(ul.coefficient(ul.armor_table(self.chaos, "Naked"), "FLAME"), 1.0)

    def test_armor_set_as_built_parent_and_stub(self):
        self.assertEqual(ul.armor_table(self.chaos, "UpgradedGuy"), {"FLAME": 2.0})     # not the upgrade's set
        self.assertEqual(ul.armor_table(self.chaos, "ReskinGuy"), ul.armor_table(self.chaos, "ToughGuy"))
        self.assertEqual(ul.armor_table(self.chaos, "StubGuy"), {"FLAME": 2.0})         # its first variation's

    def test_target_class(self):
        self.assertEqual((ul.target_class(self.chaos, "JetGuy"), ul.target_class(self.chaos, "SoftGuy")),
                         (cn.HIT_AIR, cn.HIT_GROUND))

    def test_attacker_hits(self):
        self.assertEqual(self.flamer.hits, {cn.HIT_GROUND: [cn.Hit(20.0, 40, None, "FLAME", 1)], cn.HIT_AIR: []})

    def test_rank_orders_by_armor(self):       # a flamer beats a bigger cannon on Soft armor (80/s vs 30/s)
        main, trip = ul.rank([self.cannon, self.flamer, self.jet], ul.armor_table(self.chaos, "SoftGuy"), cn.HIT_GROUND)
        self.assertEqual([(p.obj, p.value) for p in main], [("UFlamer", 80), ("UCannon", 30)])
        self.assertEqual([(p.obj, p.value) for p in trip], [("UJet", 400)])     # a jet that flies home: per trip

    def test_air_target_needs_air_hits(self):
        main, _ = ul.rank([self.cannon, self.airgun], {}, cn.HIT_AIR)
        self.assertEqual([p.obj for p in main], ["UAirBurst"])

    def test_tie_cheaper_first(self):
        dear, cheap = self.cannon._replace(cost=900), ul.attacker(self.chaos, "UCommented", "Commented")._replace(cost=500)
        main, _ = ul.rank([dear, cheap], {}, cn.HIT_GROUND)                     # both 60 every 2 s: 30/s
        self.assertEqual([(p.obj, p.cost) for p in main], [("UCommented", 500), ("UCannon", 900)])

    def test_nothing_can_hit(self):
        self.assertEqual(ul.rank([self.cannon], {}, cn.HIT_AIR), ([], []))

    def test_same_name_two_cards(self):        # Review Focus: two objects shown alike stay two picks
        twins = [ul.attacker(self.chaos, "UCannon", "Twin"), ul.attacker(self.chaos, "UCommented", "Twin")]
        main, _ = ul.rank(twins, {}, cn.HIT_GROUND)
        self.assertEqual(sorted((p.obj, p.name) for p in main), [("UCannon", "Twin"), ("UCommented", "Twin")])

    def test_armor_lines(self):
        self.assertEqual(ul.armor_lines(ul.armor_table(self.chaos, "ToughGuy"), {"SNIPER", "FLAME", "GATTLING"}, False),
                         ([("Sniper", 170)], [("Flame", 50), ("Gattling", 50)]))
        self.assertEqual(ul.armor_lines({}, {"FLAME"}, False), ([], []))
        self.assertEqual(ul.armor_lines({"CRUSH": 2.0}, {"FLAME"}, True), ([("Crush", 200)], []))
        self.assertEqual(ul.armor_lines({"CRUSH": 2.0}, {"FLAME"}, False), ([], []))

    def test_armor_lines_keep_three(self):
        table = {k: 2.0 + i / 10 for i, k in enumerate(("FLAME", "SNIPER", "LASER", "POISON"))}
        self.assertEqual(ul.armor_lines(table, set(table), False)[0],
                         [("Poison", 230), ("Laser", 220), ("Sniper", 210)])

    def test_armor_lines_common_types_first(self):   # equal percents: types more units deal win the 3 places
        table = {"DEFAULT": 0.0}
        dealt = {"MELEE": 1, "LAND_MINE": 5, "MICROWAVE": 4, "SNIPER": 50, "POISON": 40}
        self.assertEqual(ul.armor_lines(table, dealt, False)[1], [("Sniper", 0), ("Poison", 0), ("Mine", 0)])
        self.assertEqual(ul.armor_lines({"FLAME": 2.0, "SNIPER": 2.0}, {"FLAME": 9, "SNIPER": 3}, False)[0],
                         [("Flame", 200), ("Sniper", 200)])

    def test_unknown_damage_type_raises(self):
        with self.assertRaisesRegex(ValueError, "WEIRD_NEW"):
            ul.armor_lines({}, {"WEIRD_NEW"}, False)

    def test_shot_at(self):                    # an unattackable spawner is fought through what it spawns
        self.assertEqual(ul.shot_at(self.chaos, "MobNexus"), "SoftGuy")
        self.assertEqual(ul.shot_at(self.chaos, "ChemMobNexus"), "ToughGuy")
        self.assertEqual(ul.shot_at(self.chaos, "SoftGuy"), "SoftGuy")
        self.assertEqual(ul.shot_at(self.chaos, "StubGuy"), "StubGuy")         # armor_table follows the stub itself

    def test_crushable(self):
        self.assertTrue(ul.crushable(self.chaos, "Squishy", 1))
        self.assertFalse(ul.crushable(self.chaos, "Squishy", 0))
        self.assertFalse(ul.crushable(self.chaos, "ToughGuy", 200))           # engine default 255: never


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class ChaosRankTests(unittest.TestCase):
    """Armor lines and rankings on the real Chaos v49."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = ch = _real_chaos()
        cls.made = {g.side: ul.buildable(ch, g) for g in ul.generals(ch)}
        objs = sorted({o for m in cls.made.values() for o in m})
        cls.attackers = {o: ul.attacker(ch, o, o) for o in objs}
        cls.dealt = {h.kind for a in cls.attackers.values() for hs in a.hits.values() for h in hs}
        cls.objs = objs

    def test_disgruntled_civilian_armor(self):
        extra, shrugs = ul.armor_lines(ul.armor_table(self.chaos, "Salv_GLAInfantryAngryMan"), self.dealt, False)
        self.assertIn(("Sniper", 170), extra)
        self.assertLessEqual(shrugs[0][1], 10)

    def test_rankings_hold_together(self):
        sample = self.objs[::len(self.objs) // 20][:20]
        for side, made in self.made.items():
            units = [self.attackers[o] for o in made if self.chaos.kind(o) != "Building"]
            for target in sample:
                t = ul.target_class(self.chaos, target)
                for picks in ul.rank(units, ul.armor_table(self.chaos, target), t):
                    self.assertTrue(all(p.obj in made for p in picks), (side, target))
                    self.assertEqual([p.value for p in picks], sorted((p.value for p in picks), reverse=True))
                    if t == cn.HIT_AIR:
                        self.assertTrue(all(self.attackers[p.obj].hits[cn.HIT_AIR] for p in picks), (side, target))


class ChaosSaysTests(unittest.TestCase):
    """Chaos's own Strong vs / Weak vs lines of a tooltip, as written."""

    def test_chaos_says(self):
        text = (r"Hyper-Sonic Bomber.\n Armed with a precision bomb.\n \n Strong vs. Structures \n"
                r" Weak vs. Fighters, Anti-Air Units")
        self.assertEqual(ul.chaos_says(text), ["Strong vs. Structures", "Weak vs. Fighters, Anti-Air Units"])
        self.assertEqual(ul.chaos_says("Just a unit."), [])

    def test_any_case_dot_or_not(self):
        self.assertEqual(ul.chaos_says(r"Tank.\nstrong vs Infantry\nWEAK VS. Aircraft"),
                         ["strong vs Infantry", "WEAK VS. Aircraft"])


class StatsTests(unittest.TestCase):
    """The tooltip's numbers lines (cn.numbers_lines) split into the card's boxes, the values as the tooltip shows
    them."""

    def test_unit(self):
        self.assertEqual(ul.stats(["HP 500 \xb7 Speed 40 \xb7 Build 10s", "Ground: Range 150 \xb7 Dmg 60 [30/s]"]),
                         {"top": [["HP", "500"], ["Speed", "40"], ["Build", "10s"]],
                          "guns": [["Ground", "150", [["60", "30", ""]]]], "inside": ""})

    def test_building_squad_and_crew(self):
        got = ul.stats(["HP 1200 \xb7 Power -1 \xb7 Build 20s", "Ground + Air: Range 225 \xb7 Dmg 40 [32/s] \xd73",
                        "Air: Range 400", "Inside: Missile Defender \xd72"])
        self.assertEqual(got["top"], [["HP", "1200"], ["Power", "-1"], ["Build", "20s"]])
        self.assertEqual(got["guns"], [["Ground + Air", "225", [["40", "32", "3"]]], ["Air", "400", []]])
        self.assertEqual(got["inside"], "Missile Defender \xd72")

    def test_mixed_crew_and_long_line(self):   # the Angry Mob's two guns, no range; a Dmg pushed onto its own line
        self.assertEqual(ul.stats(["Ground: Dmg 10 [16/s] \xd78 + 25 [14/s] \xd712"])["guns"],
                         [["Ground", "", [["10", "16", "8"], ["25", "14", "12"]]]])
        self.assertEqual(ul.stats(["Ground: Range 200", "Dmg 25 [20/s] \xd74 + 30 \xd72"])["guns"],
                         [["Ground", "200", [["25", "20", "4"], ["30", "", "2"]]]])

    def test_nothing_to_show(self):
        self.assertEqual(ul.stats([]), {"top": [], "guns": [], "inside": ""})

    def test_other_shape_raises(self):         # Cameo Names changed its lines: the page must not guess
        for lines in (["Armor 50"], ["HP 500 \xb7 Mass 3"], ["Ground: Range 150 \xb7 Splash 20"], ["Dmg 20"],
                      ["Ground: Range 150 \xb7 Dmg lots"]):
            with self.assertRaises(ValueError, msg=lines):
                ul.stats(lines)


class PageTests(unittest.TestCase):
    """The page writer: one file, the data inside as JSON that no text can break out of."""

    def test_data_is_text_safe(self):          # Review Focus: a name with < & " survives as data
        html = ul.page_html({"generals": [], "lists": [], "cards": [{"name": '<b>"x"&</script>'}]})
        self.assertNotIn('</script>"', html)
        block = re.search(r'id="data">(.*?)</script>', html, re.S).group(1)
        self.assertEqual(json.loads(block)["cards"][0]["name"], '<b>"x"&</script>')

    def test_marker_filled_and_text_only(self):
        html = ul.page_html({"generals": [], "lists": [], "cards": []})
        self.assertNotIn("/*DATA*/", html)
        self.assertNotIn("innerHTML", html)        # every text goes in through textContent

    def test_font_inside_the_page(self):       # Rajdhani for names and numbers, offline: the Latin subset as WOFF
        html = ul.page_html({"generals": [], "lists": [], "cards": []})
        self.assertNotIn("/*FONT*/", html)
        found = re.findall(r"url\(data:font/woff;base64,([A-Za-z0-9+/=]+)\)", html)
        self.assertEqual(len(found), 1)
        font = base64.b64decode(found[0])
        self.assertEqual(font[:4], b"wOFF")
        self.assertLess(len(font), 60_000)          # not the 400 KB TTF with its Devanagari

    def test_no_flag_emoji(self):              # Windows shows flag emoji as "US", "CN": sides carry the game's badges
        html = ul.page_html({"generals": [], "lists": [], "cards": []})
        self.assertIsNone(re.search("[\U0001F1E6-\U0001F1FF]", html))   # no flag emoji (regional indicator letters)
        self.assertNotIn("\U0001F7E9", html)                             # nor the green square that stood in for GLA


class BuildDataTests(unittest.TestCase):
    """The page's data from the walk fixture."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake(WALK_INI, WALK_STRINGS)
        cls.data = ul.build_data(cls.chaos, tooltips={}, guard=2.2)

    def card(self, obj):
        return next(c for c in self.data["cards"] if c["id"] == obj)

    def test_every_card_has_a_unique_id_and_a_name(self):
        ids = [c["id"] for c in self.data["cards"]]
        self.assertEqual(sorted(ids), ["Drone", "GLABarracks", "SharedTruck", "StubObj", "TankA", "TankFactory"])
        self.assertTrue(all(c["name"] for c in self.data["cards"]))
        self.assertEqual((self.card("TankFactory")["name"], self.card("TankFactory")["alias"]),
                         ("Tank Factory", "TankFactory"))          # its own name first, the button's as alias
        self.assertEqual((self.card("TankA")["name"], self.card("TankA")["alias"]), ("TankA", ""))   # no own name
        self.assertEqual(self.data["counts"], {"generals": 2, "cards": 6, "hidden": 1})            # Build_Hidden

    def test_builders_and_needs(self):
        shared = self.card("SharedTruck")
        self.assertEqual([self.data["generals"][g]["short"] for g, _at in shared["by"]], ["Tank", "GLA"])
        self.assertEqual(self.card("TankA")["needs"], [["Tank Factory", "Other Factory"], ["Science X"]])
        self.assertEqual(self.card("TankA")["by"], [[0, ["Tank Factory"]]])    # each building apart: one pill each

    def test_picks_use_the_build_button_name(self):    # a pick is found on your build bar, so its button's name
        chaos = _fake(WALK_INI.replace("  CommandSet = TankFactorySet\n", "  CommandSet = TankFactorySet\n"
                                       "  WeaponSet\n    Conditions = None\n    Weapon = PRIMARY Flamer\n  End\n")
                      + FLAME_INI, WALK_STRINGS)
        names = {p[0] for lst in ul.build_data(chaos, tooltips={}, guard=2.2)["lists"] for p in lst}
        self.assertEqual(names, {"TankFactory"})                   # the button's name, not its own "Tank Factory"

    def test_identical_pick_rows_shown_once(self):     # two objects alike in name, damage and cost: one row
        gun = "  WeaponSet\n    Conditions = None\n    Weapon = PRIMARY Flamer\n  End\n"
        ini = (WALK_INI.replace("Object TankA\n  KindOf = VEHICLE\n", "Object TankA\n  KindOf = VEHICLE\n" + gun)
               .replace("Object SharedTruck\n  KindOf = VEHICLE\n", "Object SharedTruck\n  KindOf = VEHICLE\n" + gun))
        data = ul.build_data(_fake(ini + FLAME_INI, {**WALK_STRINGS, "controlbar:sharedtruck": "TankA"}), tooltips={}, guard=2.2)
        self.assertIn(["TankA", 40, 0], [p[:3] for lst in data["lists"] for p in lst])
        self.assertTrue(all(len(lst) == len({tuple(p[:3]) for p in lst}) for lst in data["lists"]), data["lists"])

    def test_pick_rows_open_their_card(self):  # a kill row opens that unit's own card (its picture comes from there)
        gun = "  WeaponSet\n    Conditions = None\n    Weapon = PRIMARY Flamer\n  End\n"
        ini = WALK_INI.replace("Object TankA\n  KindOf = VEHICLE\n", "Object TankA\n  KindOf = VEHICLE\n" + gun)
        data = ul.build_data(_fake(ini + FLAME_INI, WALK_STRINGS), tooltips={}, guard=2.2)
        rows = [p for lst in data["lists"] for p in lst]
        self.assertTrue(rows)
        self.assertEqual({(p[0], data["cards"][p[3]]["id"]) for p in rows},
                         {("TankA", "TankA"), ("StubObj", "StubObj")})     # the stub is built as TankA, guns too

    def test_pictures_once_each_as_webp(self):  # the build button's picture; cards showing the same one share it
        ini = (WALK_INI.replace("  Object = TankA\n  TextLabel = CONTROLBAR:TankA\n  ButtonImage = Pic\n",
                                "  Object = TankA\n  TextLabel = CONTROLBAR:TankA\n  ButtonImage = PicA\n")
               + "MappedImage PicA\n  Texture = PicA.tga\nEnd\n")
        data = ul.build_data(_fake(ini, WALK_STRINGS), tooltips={}, guard=2.2)
        self.assertEqual(len(data["pics"]), 2)
        pic = {c["id"]: c["pic"] for c in data["cards"]}
        self.assertNotEqual(pic["TankA"], pic["SharedTruck"])
        self.assertEqual(len({pic[o] for o in pic if o != "TankA"}), 1)
        for uri in data["pics"]:
            head, b64 = uri.split(",", 1)
            self.assertEqual(head, "data:image/webp;base64")
            self.assertEqual(Image.open(io.BytesIO(base64.b64decode(b64))).size, (120, 96))

    def test_general_badges(self):     # each general's lobby badge (its SideIconImage); a side's is its base general's
        ini = (WALK_INI.replace("PlayerTemplate FactionChinaTankGeneral\n",
                                "PlayerTemplate FactionChinaTankGeneral\n  SideIconImage = BadgeTank\n")
               .replace("PlayerTemplate FactionGLA\n", "PlayerTemplate FactionGLA\n  SideIconImage = BadgeGLA\n")
               + "MappedImage BadgeTank\n  Texture = BadgeTank.tga\nEnd\n"
               + "MappedImage BadgeGLA\n  Texture = BadgeGLA.tga\nEnd\n")
        data = ul.build_data(_fake(ini, WALK_STRINGS), tooltips={}, guard=2.2)
        tank, gla = (g["badge"] for g in data["generals"])
        self.assertNotEqual(tank, gla)
        self.assertEqual(data["sides"], {"GLA": gla})     # no crests here: the base general's badge; no base China
        for i in (tank, gla):
            head, b64 = data["pics"][i].split(",", 1)
            self.assertEqual(head, "data:image/webp;base64")
            self.assertEqual(Image.open(io.BytesIO(base64.b64decode(b64))).size, (96, 88))   # HD, shown 1.25em tall

    def test_side_crest(self):     # a side's pill carries the side's crest when the game has it
        ini = (WALK_INI.replace("PlayerTemplate FactionGLA\n", "PlayerTemplate FactionGLA\n  SideIconImage = BadgeGLA\n")
               + "MappedImage BadgeGLA\n  Texture = BadgeGLA.tga\nEnd\n"
               + "MappedImage SUFactionLogoLg_GLA\n  Texture = CrestGLA.tga\nEnd\n")
        data = ul.build_data(_fake(ini, WALK_STRINGS), tooltips={}, guard=2.2)
        crest = data["sides"]["GLA"]
        self.assertNotEqual(crest, data["generals"][1]["badge"])
        img = Image.open(io.BytesIO(base64.b64decode(data["pics"][crest].split(",", 1)[1])))
        self.assertEqual(img.height, 96)

    def test_general_without_badge(self):     # no SideIconImage, or no such picture: no badge, and the page shows none
        self.assertEqual([g["badge"] for g in self.data["generals"]], [None, None])
        self.assertEqual(self.data["sides"], {})
        chaos = _fake(WALK_INI.replace("PlayerTemplate FactionGLA\n",
                                       "PlayerTemplate FactionGLA\n  SideIconImage = NoSuchPicture\n"), WALK_STRINGS)
        self.assertEqual([g["badge"] for g in ul.build_data(chaos, tooltips={}, guard=2.2)["generals"]], [None, None])

    def test_card_numbers_and_side_family(self):
        self.assertEqual(self.card("TankA")["stats"], {"top": [], "guns": [], "inside": ""})   # the fixture has none
        self.assertNotIn("lines", self.card("TankA"))
        self.assertEqual([(g["short"], g["faction"]) for g in self.data["generals"]], [("Tank", "China"), ("GLA", "GLA")])

    def test_every_card_has_a_wiki(self):      # Unit Wiki (2026-12-09): the Full details part of each card
        for c in self.data["cards"]:
            w = c["wiki"]
            self.assertEqual(set(w), {"r", "n", "w", "a", "p", "b"}, c["id"])
            self.assertIsInstance(self.data["armors"][w["a"]], list)
        self.assertEqual(self.data["guard"], 2.2)
        self.assertEqual(set(self.data["ranges"]), {"range", "sight", "reveal"})

    def test_wiki_production_links_cards(self):    # built at, needs and builds name cards by index, others by name
        ids = [c["id"] for c in self.data["cards"]]
        tank, factory = self.card("TankA")["wiki"]["p"], self.card("TankFactory")["wiki"]["p"]
        self.assertEqual(tank["at"], [ids.index("TankFactory")])
        self.assertEqual(tank["nd"], [[ids.index("TankFactory"), "Other Factory"], ["Science X"]])
        self.assertEqual(sorted(ids[i] for i in factory["bd"]), ["SharedTruck", "StubObj", "TankA"])
        self.assertEqual(self.card("SharedTruck")["wiki"]["p"]["at"], [ids.index("TankFactory"),
                                                                       ids.index("GLABarracks")])

    def test_one_ranking_entry_per_general(self):
        for c in self.data["cards"]:
            self.assertEqual(len(c["best"]), len(self.data["generals"]), c["id"])
            for main, trip, defense in c["best"]:
                for i in (main, trip, defense):
                    self.assertIsInstance(self.data["lists"][i], list)


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class ChaosPageTests(unittest.TestCase):
    """The data and the page on the real Chaos v49."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _real_chaos()
        cls.data = ul.build_data(cls.chaos)
        cls.html = ul.page_html(cls.data)

    def test_fifteen_generals_and_unique_cards(self):
        self.assertEqual(len(self.data["generals"]), 15)
        ids = [c["id"] for c in self.data["cards"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreater(len(ids), 700)

    def test_disgruntled_civilian_card(self):
        c = next(c for c in self.data["cards"] if c["id"] == "Salv_GLAInfantryAngryMan")
        self.assertEqual(c["name"], "Disgruntled Civilian")       # the name on the unit, as seen on an enemy
        self.assertEqual(c["alias"], "Angry Man")                  # its build button's name
        self.assertEqual([self.data["generals"][g]["side"] for g, _at in c["by"]], ["GLASalvageGeneral"])
        self.assertEqual(c["cost"], 2500)
        self.assertEqual(c["stats"], ul.stats(cn.numbers_lines(self.chaos, "Salv_GLAInfantryAngryMan")))
        self.assertEqual(c["stats"]["top"][0][0], "HP")

    def test_upgrades_and_abilities_show_their_button_pictures(self):   # the mini picture beside each name
        pics = self.data["pics"]
        entries = [(x[0], x[-1]) for c in self.data["cards"] for x in c["wiki"]["p"]["up"] + c["wiki"]["p"]["ab"]]
        self.assertGreater(len(entries), 500)
        self.assertTrue(all(i is None or 0 <= i < len(pics) for _n, i in entries))
        shown = [i for _n, i in entries if i is not None]
        self.assertGreater(len(shown) / len(entries), 0.9)
        tomahawk = next(c for c in self.data["cards"] if c["id"] == "AmericaVehicleTomahawk")["wiki"]["p"]
        self.assertEqual([x[0] for x in tomahawk["ab"]], ["Ground Attack"])
        self.assertIsNotNone(tomahawk["ab"][0][1])
        self.assertIsNotNone(tomahawk["up"][0][2])                 # Battle Drone Package

    def test_executioner_needs_two_buildings(self):      # "Strategy Center + Particle Cannon": a pill each
        c = next(c for c in self.data["cards"] if c["id"] == "Mech_Executioner")
        self.assertEqual(c["needs"], [["Strategy Center"], ["Particle Cannon"]])

    def test_ranger_built_at_two_places(self):          # one pill each on the card, not "Command Truck or Barracks"
        c = next(c for c in self.data["cards"] if c["id"] == "AmericaInfantryRanger")
        self.assertIn(["Command Truck", "Barracks"], [at for _g, at in c["by"]])

    def test_angry_mob_ranked_by_its_members(self):   # the nexus itself is immortal; players shoot the mob
        for obj in ("GLAInfantryAngryMobNexus", "Chem_GLAInfantryAngryMobNexus", "Demo_GLAInfantryAngryMobNexus"):
            c = next(c for c in self.data["cards"] if c["id"] == obj)
            self.assertTrue(all(self.data["lists"][main] for main, _trip, _defense in c["best"]), obj)   # all generals
            self.assertNotIn(["AP", 0], c["shrugs"], obj)          # not the holder's 0% everything

    def test_angry_mob_numbers_are_its_members(self):  # not the holder's HP 99999, now the card's biggest number
        for obj in ("GLAInfantryAngryMobNexus", "Chem_GLAInfantryAngryMobNexus", "Demo_GLAInfantryAngryMobNexus"):
            c = next(c for c in self.data["cards"] if c["id"] == obj)
            self.assertEqual(c["stats"]["top"], [["HP each", "50"], ["Speed", "20"], ["Build", "15s"]], obj)
            self.assertEqual(c["stats"]["guns"], ul.stats(cn.numbers_lines(self.chaos, obj))["guns"], obj)  # the mob

    def test_shrugs_off_names_common_types(self):    # was "Melee 0% · Microwave 0% · Mine 0%" on most cards
        c = next(c for c in self.data["cards"] if c["id"] == "AmericaVehicleCommandTruck")
        self.assertIn(["Sniper", 0], c["shrugs"])
        self.assertLess(sum(1 for c in self.data["cards"] if c["shrugs"][:1] == [["Melee", 0]]), 100)

    def test_every_card_has_its_picture(self):
        self.assertTrue(all(0 <= c["pic"] < len(self.data["pics"]) for c in self.data["cards"]))
        self.assertEqual(len(set(self.data["pics"])), len(self.data["pics"]))    # shared pictures go in once
        self.assertLess(len({c["pic"] for c in self.data["cards"]}), len(self.data["cards"]))

    def test_every_general_has_its_badge(self):     # Chaos's lobby badges: each general its own, one per side
        badges = [g["badge"] for g in self.data["generals"]]
        self.assertNotIn(None, badges)
        self.assertEqual(len(set(badges)), len(badges))           # the Laser General's is not the Air Force's
        self.assertEqual(set(self.data["sides"]), {"USA", "China", "GLA"})

        def size(i):
            return Image.open(io.BytesIO(base64.b64decode(self.data["pics"][i].split(",", 1)[1]))).size
        self.assertEqual({size(i) for i in badges}, {(96, 88)})                # HD badges
        for side, i in self.data["sides"].items():                             # the sides' crests
            self.assertNotIn(i, badges, side)
            self.assertEqual(size(i)[1], 96, side)
            self.assertGreaterEqual(size(i)[0], 60, side)

    def test_wiki_on_real_cards(self):        # Unit Wiki: Tomahawk's ranges and its notes on the card
        c = next(c for c in self.data["cards"] if c["id"] == "AmericaVehicleTomahawk")
        self.assertEqual((c["wiki"]["r"]["s"], c["wiki"]["r"]["v"]), (180, 200))
        self.assertEqual(c["wiki"]["w"][0][2], 500)
        self.assertTrue(any(n.startswith("Shoots farther than it reveals (500 vs 200)") for n in c["wiki"]["n"]))
        self.assertTrue(all("wiki" in c for c in self.data["cards"]))
        self.assertEqual(self.data["guard"], 2.2)

    def test_page_is_offline_and_small(self):
        self.assertNotRegex(self.html, r"(?i)(https?:)?//[a-z0-9.-]+\.[a-z]{2,}/")   # no external address
        self.assertNotRegex(self.html, r"(?i)<(link|img|iframe)\b")
        self.assertLess(len(self.html.encode("utf-8")), 3_000_000)     # pictures and wiki (design: under about 3 MB)


if __name__ == "__main__":
    unittest.main()
