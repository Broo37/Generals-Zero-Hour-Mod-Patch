"""Unit Wiki: the Full details part of the Unit Lookup cards, Ranges explained and the Excel sheet
(docs/superpowers/specs/2026-12-09-unit-wiki-design.md)."""
import functools
import os
import tempfile
import unittest

from tests.paths import CHAOS_GIB, GAME_DIR, HAVE_CHAOS
from tools import cameo_names as cn
from tools import unit_lookup as ul
from tools import unit_wiki as uw

CHAOS_DIR = os.path.dirname(CHAOS_GIB)


@functools.lru_cache(maxsize=None)
def _real_chaos():
    return cn.Chaos(CHAOS_DIR, GAME_DIR)


def _fake(ini, strings=None):
    chaos = cn.Chaos.__new__(cn.Chaos)          # real Chaos methods on a tiny INI instead of the archives
    chaos.ini, chaos.strings = cn.parse_ini([ini]), strings or {}
    return chaos


def _weapon(name, *fields):
    return f"Weapon {name}\n" + "".join(f"  {f}\n" for f in fields) + "End\n"


def _set(*weapons, cond="None"):
    return (f"  WeaponSet\n    Conditions = {cond}\n"
            + "".join(f"    Weapon = {slot} {w}\n" for slot, w in weapons) + "  End\n")


def _obj(name, body="", kind="VEHICLE", parent=None):
    head = f"ObjectReskin {name} {parent}" if parent else f"Object {name}"
    return f"{head}\n  KindOf = {kind}\n{body}End\n"


RANGE_INI = (
    _weapon("Missile", "AttackRange = 500.0", "PrimaryDamage = 100", "PrimaryDamageRadius = 25",
            "DelayBetweenShots = 2000", "DamageType = EXPLOSION")
    + _weapon("Mortar", "AttackRange = 300", "MinimumAttackRange = 100", "PrimaryDamage = 50",
              "DelayBetweenShots = 1000", "DamageType = EXPLOSION")
    + _weapon("Tagger", "AttackRange = 150", "PrimaryDamage = 1", "DamageType = STATUS")
    + _weapon("Zapper", "AttackRange = 150", "PrimaryDamage = 30", "DelayBetweenShots = 1000",
              "DamageType = NEW_THING")
    + _weapon("Stand", "AttackRange = 200", "PrimaryDamage = 1", "DamageType = EXPLOSION")
    + _weapon("Caller", "AttackRange = 999999", "PrimaryDamage = 10", "DelayBetweenShots = 1000")
    + _weapon("AirGun", "AttackRange = 320", "PrimaryDamage = 20", "DelayBetweenShots = 500", "DamageType = GATTLING",
              "AntiAirborneVehicle = Yes", "AntiGround = No")
    + _weapon("PDL", "AttackRange = 90", "PrimaryDamage = 100", "DamageType = EXPLOSION")
    + _weapon("Empty")                                  # Chaos's DummyWeapon: an empty block, nothing to fire
    + _weapon("ZeroGun", "AttackRange = 250", "PrimaryDamage = 0.0")          # Chaos's E100DummyWeapon
    + _weapon("Harmless", "AttackRange = 100", "PrimaryDamage = 0.001", "DamageType = UNRESISTABLE",
              "ProjectileObject = NONE")               # the Angry Mob holder's GLAAngryMobNexusHarmlessWeapon
    + _weapon("Shell", "AttackRange = 400", "PrimaryDamage = 0", "ProjectileObject = BigShell")   # its shell hits
    + _weapon("HoldFire", "AttackRange = 250", "PrimaryDamage = 200", "AntiGround = No", "AntiAirborneVehicle = No")
    + _weapon("Rock", "AttackRange = 100", "PrimaryDamage = 25", "DelayBetweenShots = 1000")
    + _obj("Launcher", "  VisionRange = 180\n  ShroudClearingRange = 200\n"
           + _set(("PRIMARY", "Missile"), ("SECONDARY", "AirGun")))
    + _obj("LauncherSkin", parent="Launcher")
    + _obj("Bare")
    + _obj("Arty", "  VisionRange = 250.0\n  ShroudClearingRange = 260\n  ShroudRevealToAllRange = 40\n"
           + _set(("PRIMARY", "Mortar")))
    + _obj("Tagged", _set(("PRIMARY", "Tagger")))
    + _obj("Odd", _set(("PRIMARY", "Zapper")))
    + _obj("StandIn", _set(("PRIMARY", "Stand")))
    + _obj("Call", _set(("PRIMARY", "Caller")))
    + _obj("Stub", "  BuildVariations = Launcher LauncherSkin\n")
    + _obj("RandomStub", "  BuildVariations = Launcher Arty\n")     # Chaos's Black Market Tank: one of many tanks
    + _obj("Seer", "  VisionRange = 220\n")
    + _obj("Decoy", _set(("PRIMARY", "Empty"), ("SECONDARY", "Missile"), ("TERTIARY", "ZeroGun")))
    + _obj("Lobber", _set(("PRIMARY", "Shell")))
    + _obj("Holder", _set(("PRIMARY", "Mortar"), ("TERTIARY", "HoldFire")))
    + _obj("AATurret", "  VisionRange = 100\n" + _set(("PRIMARY", "AirGun")))
    + _obj("AATank", _set(("PRIMARY", "Mortar"))
           + "  Behavior = OverlordContain ModuleTag_T\n    Slots = 1\n    PayloadTemplateName = AATurret\n  End\n")
    + _obj("Trooper", "  DisplayName = OBJECT:Trooper\n" + _set(("PRIMARY", "Missile"), ("SECONDARY", "AirGun")),
           kind="INFANTRY")
    + _obj("Site", "  Behavior = SpawnBehavior ModuleTag_S\n    SpawnNumber = 3\n    SpawnTemplateName = Trooper\n"
           "  End\n", kind="STRUCTURE SPAWNS_ARE_THE_WEAPONS")
    + _obj("Bulb", "  DisplayName = OBJECT:Trap\n" + _set(("TERTIARY", "Tagger")))    # Chaos's Gazer power dummy
    + _obj("Spotter", "  Behavior = SpawnBehavior ModuleTag_S\n    SpawnNumber = 1\n    SpawnTemplateName = Bulb\n"
           "  End\n", kind="STRUCTURE")
    + _obj("Rioter1", "  DisplayName = OBJECT:Rioter\n  CrushableLevel = 0\n  VisionRange = 150\n"
           "  ShroudClearingRange = 150\n" + _set(("PRIMARY", "Rock")), kind="INFANTRY")
    + _obj("Rioter2", "  DisplayName = OBJECT:Rioter\n" + _set(("PRIMARY", "Rock")), kind="INFANTRY")
    + _obj("Mob", "  VisionRange = 150\n  ShroudClearingRange = 0\n" + _set(("PRIMARY", "Harmless"))
           + "  Behavior = SpawnBehavior ModuleTag_S\n    SpawnNumber = 5\n    SpawnTemplateName = Rioter1\n"
           "    SpawnTemplateName = Rioter2\n  End\n", kind="INFANTRY MOB_NEXUS UNATTACKABLE")
    + _obj("Eye", "  VisionRange = 300\n"
           "  Behavior = StealthDetectorUpdate ModuleTag_D\n    DetectionRate = 500\n  End\n")
    + _obj("BigEye", "  VisionRange = 300\n"
           "  Behavior = StealthDetectorUpdate ModuleTag_D\n    DetectionRange = 450\n    InitiallyDisabled = Yes\n"
           "  End\n")
    + _obj("Sweeper", "  VisionRange = 300\n"
           "  Behavior = StealthDetectorUpdate ModuleTag_D\n    DetectionRange = 200\n"
           "    ExtraRequiredKindOf = MINE\n  End\n")
    + _obj("Medic", "  Behavior = AutoHealBehavior ModuleTag_H\n    StartsActive = Yes\n    HealingAmount = 10\n"
           "    HealingDelay = 1000\n    Radius = 120\n    KindOf = INFANTRY\n  End\n"
           "  Behavior = AutoHealBehavior ModuleTag_Self\n    StartsActive = Yes\n    HealingAmount = 5\n"
           "    HealingDelay = 1000\n  End\n")
    + _obj("LaterMedic", "  Behavior = AutoHealBehavior ModuleTag_H\n    HealingAmount = 3\n    HealingDelay = 500\n"
           "    Radius = 80\n    KindOf = VEHICLE\n    ForbiddenKindOf = AIRCRAFT\n  End\n")
    + _obj("FastMedic", "  Behavior = AutoHealBehavior ModuleTag_H\n    StartsActive = Yes\n    HealingAmount = 5\n"
           "    HealingDelay = 33\n    Radius = 36\n  End\n")      # 33 ms is one logic frame: 5 HP 30 times a second
    + _obj("OddMedic", "  Behavior = AutoHealBehavior ModuleTag_H\n    StartsActive = Yes\n    HealingAmount = 5\n"
           "    HealingDelay = 1000\n    Radius = 36\n    KindOf = NEW_KIND\n  End\n")
    + _obj("Speaker", "  Behavior = PropagandaTowerBehavior ModuleTag_P\n    Radius = 150\n"
           "    HealPercentEachSecond = 2%\n  End\n", kind="STRUCTURE")
    + _obj("Shield", "  Behavior = PointDefenseLaserUpdate ModuleTag_L\n    WeaponTemplate = PDL\n"
           "    PrimaryTargetTypes = BALLISTIC_MISSILE SMALL_MISSILE\n    ScanRange = 200\n  End\n")
    + _obj("SkyGun", "  Behavior = PointDefenseLaserUpdate ModuleTag_L\n    WeaponTemplate = PDL\n"
           "    PrimaryTargetTypes = AIRCRAFT\n    SecondaryTargetTypes = BOAT\n    ScanRange = 200\n  End\n")
)


# review fixes (2026-12-09): a rider unit that starts with one of three riders at random (Chaos's Fundamentalist,
# its varriator's header indented like Chaos's), an outer splash ring, a minimum range on one weapon of two, units
# that don't attack on their own when idle, and bad data that must stop the build
REVIEW_INI = (
    _weapon("Bomb1", "AttackRange = 120", "PrimaryDamage = 25", "PrimaryDamageRadius = 5", "DelayBetweenShots = 1000")
    + _weapon("Bomb2", "AttackRange = 120", "PrimaryDamage = 4", "DelayBetweenShots = 1000")
    + _weapon("Bomb3", "AttackRange = 120", "PrimaryDamage = 8", "DelayBetweenShots = 1000")
    + _weapon("Cluster", "AttackRange = 500", "PrimaryDamage = 150", "PrimaryDamageRadius = 10", "SecondaryDamage = 50",
              "SecondaryDamageRadius = 25", "DelayBetweenShots = 1000")
    + _weapon("Narrow", "AttackRange = 100", "PrimaryDamage = 20", "PrimaryDamageRadius = 20", "SecondaryDamage = 5",
              "SecondaryDamageRadius = 20", "DelayBetweenShots = 1000")
    + _weapon("Javelin", "AttackRange = 300", "MinimumAttackRange = 20", "PrimaryDamage = 40",
              "DelayBetweenShots = 1000", "AntiAirborneVehicle = Yes")
    + _weapon("MG", "AttackRange = 200", "PrimaryDamage = 10", "DelayBetweenShots = 1000", "DamageType = SMALL_ARMS")
    + _obj("Zealot", _set(("PRIMARY", "Bomb1"), cond="WEAPON_RIDER1") + _set(("PRIMARY", "Bomb2"), cond="WEAPON_RIDER2")
           + _set(("PRIMARY", "Bomb3"), cond="WEAPON_RIDER3")
           + "  Behavior = RiderChangeContain ModuleTag_R\n"
           + "".join(f"    Rider{i} = Pick{i} RIDER{i} WEAPON_RIDER{i} STATUS_RIDER{i} GenericCommandSet SET_NORMAL\n"
                     for i in (1, 2, 3))
           + "    InitialPayload = PickAny 1\n  End\n", kind="INFANTRY")
    + " Object PickAny\n  BuildVariations = Pick1 Pick2 Pick3\n End\n"
    + "".join(_obj(f"Pick{i}", kind="INFANTRY") for i in (1, 2, 3))
    + _obj("Twin", _set(("PRIMARY", "Bomb1"), cond="WEAPON_RIDER1") + _set(("PRIMARY", "Bomb1"), cond="WEAPON_RIDER2")
           + "  Behavior = RiderChangeContain ModuleTag_R\n"
           + "".join(f"    Rider{i} = Pick{i} RIDER{i} WEAPON_RIDER{i} STATUS_RIDER{i} GenericCommandSet SET_NORMAL\n"
                     for i in (1, 2))
           + "    InitialPayload = PickTwo 1\n  End\n", kind="INFANTRY")
    + _obj("PickTwo", "  BuildVariations = Pick1 Pick2\n")
    + _obj("Bomber", _set(("PRIMARY", "Cluster"), ("SECONDARY", "Narrow")))
    + _obj("Tower", _set(("PRIMARY", "MG"), ("SECONDARY", "Javelin")), kind="STRUCTURE")
    + _obj("Sloppy", _set(("PRIMARY", "MisspelledGun")))
    + _obj("NoneGun", _set(("PRIMARY", "NONE"), ("SECONDARY", "MG")))
    + _weapon("Typo", "AttackRange = 175.0.", "PrimaryDamage = 10", "DelayBetweenShots = 1000")   # Chaos's ranger
    + _obj("Typed", _set(("PRIMARY", "Typo")))
    + _obj("Blind", "  VisionRange = far\n")
    + _obj("Foggy", "  VisionRange = 100\n  ShroudClearingRange = lots\n")
    + _obj("BadAura", "  Behavior = PointDefenseLaserUpdate ModuleTag_L\n    WeaponTemplate = NoSuchLaser\n"
           "    PrimaryTargetTypes = AIRCRAFT\n  End\n")
    + _obj("Lazy", "  VisionRange = 180\n  Behavior = AIUpdateInterface ModuleTag_AI\n"
           "    Turret\n      TurretTurnRate = 60\n    End\n"         # a nested block before the field
           "    AutoAcquireEnemiesWhenIdle = No NotWhileAttacking\n  End\n" + _set(("PRIMARY", "Cluster")))
    + _obj("LazySkin", parent="Lazy")
    + _obj("Keen", "  Behavior = AIUpdateInterface ModuleTag_AI\n    AutoAcquireEnemiesWhenIdle = Yes\n  End\n"
           + _set(("PRIMARY", "MG")))
    + _obj("Sneak", "  Behavior = JetAIUpdate ModuleTag_AI\n    AutoAcquireEnemiesWhenIdle = NotWhileAttacking Yes"
           " Stealthed\n  End\n")
    + _obj("Hider", "  Behavior = AIUpdateInterface ModuleTag_AI\n    AutoAcquireEnemiesWhenIdle = Yes\n  End\n"
           "  Behavior = StealthUpdate ModuleTag_S\n    InnateStealth = Yes\n  End\n" + _set(("PRIMARY", "MG")))
    + _obj("Quiet", "  Behavior = AIUpdateInterface ModuleTag_AI\n  End\n")      # field absent: engine default 0
    + _obj("Odd2", "  Behavior = AIUpdateInterface ModuleTag_AI\n    AutoAcquireEnemiesWhenIdle = Sometimes\n  End\n")
)
RANGE_INI += REVIEW_INI

RANGE_STRINGS = {"object:trooper": "Trooper", "object:rioter": "Rioter", "object:trap": "Tank Trap"}


class RangesTests(unittest.TestCase):
    """Sight, reveal, shown to all, stealth detection and auras, from the fields the engine reads."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake(RANGE_INI, RANGE_STRINGS)

    def test_sight_and_reveal(self):
        self.assertEqual(uw.ranges(self.chaos, "Launcher"), {"sight": 180, "reveal": 200})

    def test_inherited_from_parent(self):              # an ObjectReskin keeps its parent's fields
        self.assertEqual(uw.ranges(self.chaos, "LauncherSkin"), {"sight": 180, "reveal": 200})

    def test_engine_defaults(self):                    # no VisionRange: 0; no ShroudClearingRange (-1): its sight
        self.assertEqual(uw.ranges(self.chaos, "Bare"), {"sight": 0, "reveal": 0})
        self.assertEqual(uw.ranges(self.chaos, "Seer"), {"sight": 220, "reveal": 220})   # Object.cpp: -1 = VisionRange

    def test_shown_to_all(self):
        self.assertEqual(uw.ranges(self.chaos, "Arty"), {"sight": 250, "reveal": 260, "all": 40})

    def test_build_stub_uses_its_first_variation(self):
        self.assertEqual(uw.ranges(self.chaos, "Stub"), {"sight": 180, "reveal": 200})

    def test_random_build_stub_keeps_only_what_its_variations_share(self):   # the factory picks one at random
        self.assertEqual(uw.ranges(self.chaos, "RandomStub"), {"vary": 2})

    def test_detector_without_range_uses_sight(self):  # StealthDetectorUpdate.cpp: DetectionRange, else VisionRange
        self.assertEqual(uw.ranges(self.chaos, "Eye")["detect"], 300)
        self.assertNotIn("detect_later", uw.ranges(self.chaos, "Eye"))

    def test_detector_range_and_later(self):
        r = uw.ranges(self.chaos, "BigEye")
        self.assertEqual((r["detect"], r["detect_later"]), (450, True))

    def test_mine_detector_is_not_a_stealth_detector(self):
        self.assertNotIn("detect", uw.ranges(self.chaos, "Sweeper"))

    def test_heal_aura_only_with_a_radius(self):       # Radius 0 heals only itself (AutoHealBehavior.cpp)
        # [heal, radius, HP a second, later, who]: only its KindOf and none of its ForbiddenKindOf (AutoHealBehavior.cpp)
        self.assertEqual(uw.ranges(self.chaos, "Medic")["auras"], [["heal", 120, 10, False, "infantry"]])
        self.assertEqual(uw.ranges(self.chaos, "LaterMedic")["auras"], [["heal", 80, 6, True, "vehicles, not aircraft"]])

    def test_heal_aura_every_frame(self):              # HealingDelay 33 ms = 1 frame: 5 HP x 30 a second
        self.assertEqual(uw.ranges(self.chaos, "FastMedic")["auras"], [["heal", 36, 150, False, "units"]])

    def test_heal_aura_unknown_kind_stops_the_build(self):
        with self.assertRaisesRegex(uw.WikiMismatch, "NEW_KIND"):
            uw.ranges(self.chaos, "OddMedic")

    def test_propaganda_aura(self):
        self.assertEqual(uw.ranges(self.chaos, "Speaker")["auras"], [["propaganda", 150, 2.0]])

    def test_point_defense_uses_its_weapon_range(self):   # ScanRange is only how far it looks; it fires at 90
        self.assertEqual(uw.ranges(self.chaos, "Shield")["auras"], [["pointdefense", 90, "missiles"]])

    def test_point_defense_at_aircraft(self):          # PrimaryTargetTypes / SecondaryTargetTypes decide (Gazer)
        self.assertEqual(uw.ranges(self.chaos, "SkyGun")["auras"], [["pointdefense", 90, "aircraft, boats"]])

    def test_missing_object(self):
        self.assertEqual(uw.ranges(self.chaos, "Nothing"), {})


class WeaponsTests(unittest.TestCase):
    """Every weapon of the starting set: [slot, tag, range, min, damage, per second, type, splash, on order]."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake(RANGE_INI, RANGE_STRINGS)

    def test_attack_weapons(self):
        self.assertEqual(uw.weapons(self.chaos, "Launcher"),
                         [["Primary", "Ground", 500, 0, "100", "50", "Explosive", 25, False, ""],
                          ["Secondary", "Air", 320, 0, "20", "40", "Gattling", 0, False, ""]])

    def test_minimum_range(self):
        self.assertEqual(uw.weapons(self.chaos, "Arty"), [["Primary", "Ground", 300, 100, "50", "50", "Explosive",
                                                           0, False, ""]])

    def test_weapon_that_does_no_harm(self):           # a status tagger: its type, no damage, no target tag
        self.assertEqual(uw.weapons(self.chaos, "Tagged"), [["Primary", "", 150, 0, "", "", "Status", 0, False, ""]])

    def test_dummy_weapons_are_left_out(self):         # no damage and nothing carried: an empty block, a 0-damage gun
        self.assertEqual([r[0] for r in uw.weapons(self.chaos, "Decoy")], ["Secondary"])

    def test_weapon_that_aims_at_nothing_is_left_out(self):   # Chaos's hold-fire button dummies: every Anti... No
        self.assertEqual([r[0] for r in uw.weapons(self.chaos, "Holder")], ["Primary"])

    def test_zero_damage_shell_counts(self):           # its shell does the damage
        self.assertEqual(uw.weapons(self.chaos, "Lobber")[0][:3], ["Primary", "Ground", 400])

    def test_built_in_turret(self):                    # Chaos's Avenger / E-100: the turret fires its own guns
        self.assertEqual(uw.weapons(self.chaos, "AATank"),
                         [["Primary", "Ground", 300, 100, "50", "50", "Explosive", 0, False, ""],
                          ["Primary", "Air", 320, 0, "20", "40", "Gattling", 0, False, "Turret"]])

    def test_spawned_crew(self):                       # Stinger Site: the soldiers it keeps replacing are its weapons
        self.assertEqual([r[:3] + r[9:] for r in uw.weapons(self.chaos, "Site")],
                         [["Primary", "Ground", 500, "Trooper ×3"], ["Secondary", "Air", 320, "Trooper ×3"]])

    def test_mob_fights_with_its_members(self):        # the holder's harmless weapon is left out; same-named members
        self.assertEqual(uw.weapons(self.chaos, "Mob"),      # with the same guns are one line
                         [["Primary", "Ground", 100, 0, "25", "25", "Explosive", 0, False, "Rioter ×5"]])

    def test_crew_without_a_real_gun_is_left_out(self):   # the Gazer's power dummy (named Tank Trap) is no crew
        self.assertEqual(uw.weapons(self.chaos, "Spotter"), [])

    def test_random_build_stub_shows_no_weapons(self):   # Launcher or Arty: which guns is up to chance
        self.assertEqual(uw.weapons(self.chaos, "RandomStub"), [])
        self.assertEqual(len(uw.weapons(self.chaos, "Stub")), 2)

    def test_stand_in_shows_no_damage(self):           # damage 1: what it fires does the work (the card's numbers)
        self.assertEqual(uw.weapons(self.chaos, "StandIn")[0][4:6], ["", ""])

    def test_anywhere(self):                           # a call-in reaches anywhere: range -1
        self.assertEqual(uw.weapons(self.chaos, "Call")[0][2], -1)

    def test_unknown_damage_type_stops_the_build(self):
        with self.assertRaisesRegex(uw.WikiMismatch, "NEW_THING"):
            uw.weapons(self.chaos, "Odd")

    def test_no_weapons(self):
        self.assertEqual(uw.weapons(self.chaos, "Bare"), [])


class RandomRiderTests(unittest.TestCase):
    """Review fix 1: a rider unit whose InitialPayload is a random build stub (Chaos's Fundamentalist) starts with one
    of its riders' weapon sets at random (ThingFactory::newObject, RiderChangeContain)."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake(RANGE_INI, RANGE_STRINGS)

    def test_random_starting_rider_shows_every_weapon(self):
        self.assertEqual(uw.weapons(self.chaos, "Zealot"),
                         [["Primary", "Ground", 120, 0, "25", "25", "Explosive", 5, False, "", [1, 3]],
                          ["Primary", "Ground", 120, 0, "4", "4", "Explosive", 0, False, "", [2, 3]],
                          ["Primary", "Ground", 120, 0, "8", "8", "Explosive", 0, False, "", [3, 3]]])

    def test_random_riders_with_the_same_gun_are_one_set(self):
        self.assertEqual(uw.weapons(self.chaos, "Twin"),
                         [["Primary", "Ground", 120, 0, "25", "25", "Explosive", 5, False, ""]])


class IdleAttackTests(unittest.TestCase):
    """Review fix 2: AutoAcquireEnemiesWhenIdle, read like INI::parseBitString32; a unit without YES never picks a
    target on its own when idle (AIUpdate.cpp getNextMoodTarget)."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake(RANGE_INI, RANGE_STRINGS)

    def test_idle_attack_flags(self):
        idle = lambda o: uw.idle_attack(self.chaos, o)
        self.assertEqual(idle("Lazy"), {"idle": False, "stealthed": False})
        self.assertEqual(idle("LazySkin"), {"idle": False, "stealthed": False})     # from its parent
        self.assertEqual(idle("Keen"), {"idle": True, "stealthed": False})
        self.assertEqual(idle("Sneak"), {"idle": True, "stealthed": True})          # any AIUpdate module
        self.assertEqual(idle("Quiet"), {"idle": False, "stealthed": False})        # absent: 0 (AIUpdate.cpp)
        self.assertIsNone(idle("Bare"))                                             # no AI at all
        with self.assertRaisesRegex(uw.WikiMismatch, "SOMETIMES"):
            idle("Odd2")

    def test_unit_that_waits_for_orders(self):
        rows = uw.weapons(self.chaos, "Lazy")
        notes = uw.range_notes({"sight": 180, "reveal": 200}, rows, 2.2, idle=False)
        self.assertIn(WAITS, notes)
        self.assertFalse([n for n in notes if "×" in n])
        self.assertIn(WAITS, uw.card_wiki(self.chaos, "Lazy", {}, [], 0, 2.2, 3)["n"])

    def test_stealthed_unit_without_the_stealthed_flag_waits_while_hidden(self):
        self.assertIn(HIDDEN_WAITS, uw.card_wiki(self.chaos, "Hider", {}, [], 0, 2.2, 3)["n"])
        self.assertNotIn(HIDDEN_WAITS, uw.card_wiki(self.chaos, "Keen", {}, [], 0, 2.2, 3)["n"])


WAITS = "Doesn't attack on its own, even when an enemy is in range: it waits for your orders."
HIDDEN_WAITS = "While stealthed it doesn't attack on its own."


class MinimumRangeTests(unittest.TestCase):
    """Review fix 3: a minimum range names its weapon; "safe closer than N" only when every weapon that could hit
    that target has it."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake(RANGE_INI, RANGE_STRINGS)

    def test_minimum_range_of_one_weapon_names_it(self):  # the machine gun still hits ground units up close
        rows = uw.weapons(self.chaos, "Tower")
        self.assertEqual(uw.range_notes({"sight": 300, "reveal": 300}, rows, 2.2),
                         ["Its Secondary weapon can't hit closer than 20: air units that close are safe from it; "
                          "ground units are not (its other weapons hit them)."])

    def test_minimum_range_of_every_weapon_is_unit_wide(self):
        rows = [["Primary", "Ground", 300, 100, "50", "50", "Explosive", 0, False, ""],
                ["Secondary", "Ground", 250, 60, "50", "50", "Explosive", 0, False, ""]]
        self.assertIn("Can't hit anything closer than 60: an enemy that gets that close is safe from it.",
                      uw.range_notes({"sight": 300, "reveal": 300}, rows, 2.2))


class BadDataTests(unittest.TestCase):
    """Review fix 5: something the wiki relies on in an unexpected form stops the build (WikiMismatch); an absent
    field takes the engine default."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake(RANGE_INI, RANGE_STRINGS)

    def test_misspelled_weapon_stops_the_build(self):
        with self.assertRaisesRegex(uw.WikiMismatch, "MisspelledGun"):
            uw.weapons(self.chaos, "Sloppy")
        self.assertEqual([r[0] for r in uw.weapons(self.chaos, "NoneGun")], ["Secondary"])   # NONE is no weapon

    def test_point_defense_without_its_weapon_stops_the_build(self):
        with self.assertRaisesRegex(uw.WikiMismatch, "NoSuchLaser"):
            uw.ranges(self.chaos, "BadAura")

    def test_number_with_a_tail_reads_like_the_engine(self):   # INI::scanReal is sscanf "%f": 175.0. is 175
        self.assertEqual(uw.weapons(self.chaos, "Typed")[0][2], 175)

    def test_bad_range_numbers_stop_the_build(self):
        with self.assertRaisesRegex(uw.WikiMismatch, "VisionRange"):
            uw.ranges(self.chaos, "Blind")
        with self.assertRaisesRegex(uw.WikiMismatch, "ShroudClearingRange"):
            uw.ranges(self.chaos, "Foggy")


class OuterSplashTests(unittest.TestCase):
    """Review fix 6: a SecondaryDamageRadius wider than the primary one is an outer ring that deals SecondaryDamage
    (Weapon.cpp dealDamageInternal)."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake(RANGE_INI, RANGE_STRINGS)

    def test_outer_splash(self):
        rows = uw.weapons(self.chaos, "Bomber")
        self.assertEqual(rows[0][7], [10, 25, "50"])
        self.assertEqual(rows[1][7], 20)                 # a secondary ring no wider than the primary adds nothing


class MobCardTests(unittest.TestCase):
    """A mob holder's card: sight, reveal and body are its members' (the holder is never hit nor run over)."""

    def test_body_is_the_members(self):
        chaos = _fake(RANGE_INI, RANGE_STRINGS)
        w = uw.card_wiki(chaos, "Mob", {}, [], 0, 2.2, 3, "Rioter1")
        self.assertEqual((w["r"]["s"], w["r"]["v"]), (150, 150))
        self.assertEqual((w["b"]["cb"], w["b"]["cd"]), (0, True))


class RangeNotesTests(unittest.TestCase):
    """Plain lines made from the numbers."""

    def test_shoots_past_its_reveal_and_its_sight(self):
        rng = {"sight": 180, "reveal": 200}
        notes = uw.range_notes(rng, [["Primary", "Ground", 500, 0, "100", "50", "Explosive", 25, False]], 2.2)
        self.assertEqual(notes, [
            "Shoots farther than it reveals (500 vs 200): to target an enemy unit past 200, another unit or a scan "
            "must reveal it. You can still order it to fire at a spot on the ground out to 500.",
            "On its own it picks targets out to about 396 (sight 180 × 2.2); order it to attack farther ones."])

    def test_minimum_range_detector_and_shown_to_all(self):
        rng = {"sight": 250, "reveal": 260, "all": 40, "detect": 300, "detect_later": True}
        notes = uw.range_notes(rng, [["Primary", "Ground", 250, 100, "50", "50", "Explosive", 0, False]], 2.2)
        self.assertEqual(notes, ["Can't hit anything closer than 100: an enemy that gets that close is safe from it.",
                                 "Detects stealth units within 300 (after an upgrade).",
                                 "Enemies see the area within 40 around it."])

    def test_weapons_fired_only_on_order_do_not_count(self):   # the Patriot's assist weapon (AutoChooseSources NONE)
        rows = [["Primary", "Ground", 225, 0, "35", "50", "Explosive", 5, False],
                ["Secondary", "Ground + Air", 450, 50, "35", "78", "Explosive", 5, True]]
        self.assertEqual(uw.range_notes({"sight": 360, "reveal": 360}, rows, 2.2),
                         ["Reveals farther than it shoots (360 vs 225): it can spot for longer-range units."])

    def test_air_gun_fires_at_no_ground_spot(self):   # a spot on the ground is a Ground target (WeaponSet.cpp)
        notes = uw.range_notes({"sight": 100, "reveal": 100}, [["Primary", "Air", 320, 0, "20", "40", "Gattling", 0,
                                                                False]], 2.2)
        self.assertEqual(notes[0], "Shoots farther than it reveals (320 vs 100): to target an enemy unit past 100, "
                                   "another unit or a scan must reveal it.")

    def test_spotter(self):                            # reveals well past its guns
        notes = uw.range_notes({"sight": 300, "reveal": 400}, [["Primary", "Ground", 150, 0, "5", "", "Guns", 0,
                                                                False]], 2.2)
        self.assertEqual(notes, ["Reveals farther than it shoots (400 vs 150): it can spot for longer-range units."])

    def test_no_reveal_at_all(self):
        notes = uw.range_notes({"sight": 0, "reveal": 0}, [["Primary", "Ground", 100, 0, "5", "", "Guns", 0, False]],
                               2.2)
        self.assertEqual(notes[0], "Reveals nothing itself: to target an enemy unit, another unit or a scan must "
                                   "reveal it. You can still order it to fire at a spot on the ground out to 100.")
        self.assertEqual(notes[1], "Never picks targets on its own (sight 0): order it to attack.")

    def test_crew_and_turret_guns_are_not_its_own(self):   # they pick targets with their own sight
        rows = [["Primary", "Air", 400, 0, "30", "24", "Explosive", 10, False, "Stinger Soldier ×3"]]
        self.assertEqual(uw.range_notes({"sight": 100, "reveal": 100}, rows, 2.2), [])

    def test_harmless_and_anywhere_weapons_are_not_its_range(self):
        rows = [["Primary", "", 900, 0, "", "", "Status", 0, False], ["Secondary", "Ground", -1, 0, "10", "", "Explosive",
                                                                      0, False]]
        self.assertEqual(uw.range_notes({"sight": 100, "reveal": 100}, rows, 2.2), [])


class GuardFactorTests(unittest.TestCase):
    """AIData as the game reads it: Data\\INI\\Default\\AIData.ini then Data\\INI\\AIData.ini (the later one wins),
    each path from the first archive that has it, Chaos's before the game's (Chaos ships its own Default AIData.ini in
    !Shw_scripts.gib, not in !Shw_ini.gib)."""

    def _chaos(self, chaos_files, game_files):
        from tools import bigfile
        d = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, d)
        chaos_dir, game_dir = os.path.join(d, "chaos"), os.path.join(d, "game")
        os.makedirs(chaos_dir)
        os.makedirs(game_dir)
        for folder, files in ((chaos_dir, chaos_files), (game_dir, game_files)):
            for arc, entries in files.items():
                bigfile.write_big(os.path.join(folder, arc), {k: v.encode("latin-1") for k, v in entries.items()})
        chaos = cn.Chaos.__new__(cn.Chaos)
        chaos._dirs, chaos.chaos_dir, chaos.ini_files = (chaos_dir, game_dir), chaos_dir, {}
        return chaos

    DEFAULT, PLAIN = "Data\\INI\\Default\\AIData.ini", "Data\\INI\\AIData.ini"

    def test_chaos_default_file_beats_the_games(self):
        chaos = self._chaos({"!Shw_scripts.gib": {self.DEFAULT: "AIData\n  GuardOuterModifierHuman = 3.0 ;2.2\nEnd\n"}},
                            {"INIZH.big": {self.DEFAULT: "AIData\n  GuardOuterModifierHuman = 2.2\nEnd\n",
                                           self.PLAIN: "; nothing\n"}})
        self.assertEqual(uw.guard_factor(chaos), 3.0)

    def test_plain_file_beats_the_default(self):
        chaos = self._chaos({"!Shw_scripts.gib": {self.DEFAULT: "AIData\n  GuardOuterModifierHuman = 3.0\nEnd\n"}},
                            {"INIZH.big": {self.PLAIN: "AIData\n  GuardOuterModifierHuman = 1.5\nEnd\n"}})
        self.assertEqual(uw.guard_factor(chaos), 1.5)

    def test_missing_stops_the_build(self):
        with self.assertRaises(uw.WikiMismatch):
            uw.guard_factor(self._chaos({}, {"INIZH.big": {self.PLAIN: "; nothing\n"}}))


class ExamplesTests(unittest.TestCase):
    def test_highest_one_per_name_map_wide_left_out(self):
        def card(name, reach, sight):
            return {"name": name, "wiki": {"w": [["Primary", "Ground", reach, 0, "1", "", "Guns", 0, False]],
                                           "r": {"s": sight, "v": sight}}}
        cards = [card("A", 500, 100), card("A", 500, 100), card("B", 99999, 50), card("C", 300, 400), card("D", 200, 0)]
        self.assertEqual(uw.examples(cards, 2), {"range": [[0, 500], [3, 300]], "sight": [[3, 400], [0, 100]],
                                                 "reveal": [[3, 400], [0, 100]]})


ARMOR_INI = ("Armor TankArmor\n  Armor = DEFAULT 100%\n  Armor = SMALL_ARMS 25%\nEnd\n"
             "Armor TruckArmor\n  Armor = DEFAULT 100%\nEnd\n"
             + _obj("Tank1", "  ArmorSet\n    Conditions = None\n    Armor = TankArmor\n  End\n")
             + _obj("Tank2", "  ArmorSet\n    Conditions = None\n    Armor = TankArmor\n  End\n")
             + _obj("Truck", "  ArmorSet\n    Conditions = None\n    Armor = TruckArmor\n  End\n")
             + _obj("SameStub", "  BuildVariations = Tank1 Tank2\n")
             + _obj("MixedStub", "  BuildVariations = Tank1 Truck\n"))


class ArmorVariesTests(unittest.TestCase):
    """A random build stub whose variations wear different armor has no one armor table to show."""

    def test_armor_varies(self):
        chaos = _fake(ARMOR_INI)
        self.assertEqual([uw.armor_varies(chaos, o) for o in ("Tank1", "SameStub", "MixedStub")],
                         [False, False, True])


class ArmorRowsTests(unittest.TestCase):
    def test_every_dealt_type_highest_first(self):
        table = {"FLAME": 1.5, "SMALL_ARMS": 0.25, "DEFAULT": 1.0}
        self.assertEqual(uw.armor_rows(table, {"FLAME", "SMALL_ARMS", "EXPLOSION", "CRUSH"}, crushable=False),
                         [["Flame", 150], ["Explosive", 100], ["Guns", 25]])
        self.assertIn(["Crush", 100], uw.armor_rows(table, {"FLAME"}, crushable=True))


BUTTONS_INI = (
    "CommandButton Build_Tank\n  Command = UNIT_BUILD\n  Object = Tank\n  TextLabel = CONTROLBAR:Tank\n"
    "  ButtonImage = Pic\nEnd\n"
    "CommandButton Build_Hidden\n  Command = UNIT_BUILD\n  Object = Tank\n  TextLabel = CONTROLBAR:None\nEnd\n"
    "CommandButton Up_Armor\n  Command = PLAYER_UPGRADE\n  Upgrade = Upgrade_Armor\n  TextLabel = UP:Armor\n"
    "  ButtonImage = ArmorPic\nEnd\n"
    "CommandButton Up_Gun\n  Command = OBJECT_UPGRADE\n  Upgrade = Upgrade_Gun\n  TextLabel = UP:Gun\nEnd\n"
    "CommandButton Power_Drop\n  Command = SPECIAL_POWER\n  SpecialPower = SuperDrop\n  TextLabel = P:Drop\n"
    "  ButtonImage = DropPic\nEnd\n"
    "CommandButton Fire_Now\n  Command = FIRE_WEAPON\n  TextLabel = P:Fire\nEnd\n"
    "CommandButton Command_Stop\n  Command = STOP\n  TextLabel = P:Stop\nEnd\n"
    "CommandButton Command_Sell\n  Command = SELL\n  TextLabel = P:Sell\nEnd\n"
    "CommandSet FactorySet\n  1 = Build_Tank\n  2 = Build_Hidden\n  3 = Up_Armor\n  4 = Up_Gun\n  5 = Power_Drop\n"
    "  6 = Fire_Now\n  7 = Command_Stop\n  8 = Command_Sell\n  9 = Up_Armor\n  10 = Up_Scroll\nEnd\n"
    "MappedImage Pic\n  Texture = Pic.tga\nEnd\n"
    "Upgrade Upgrade_Armor\n  BuildCost = 800\nEnd\nUpgrade Upgrade_Gun\n  BuildCost = 0\n  BuildTime = 5\nEnd\n"
    "Upgrade Upgrade_Scroll\n  BuildCost = 0\n  BuildTime = 0\nEnd\n"
    "CommandButton Up_Scroll\n  Command = OBJECT_UPGRADE\n  Upgrade = Upgrade_Scroll\n  TextLabel = UP:Scroll\nEnd\n"
    "Locomotor TankLoco\n  Speed = 45\nEnd\n"
    + _obj("Factory", "  CommandSet = FactorySet\n", kind="STRUCTURE")
    + "CommandSet SmallSet\n  1 = Up_Armor\n  2 = Power_Drop\nEnd\n"
    + _obj("CarA", "  CommandSet = FactorySet\n") + _obj("CarB", "  CommandSet = SmallSet\n")
    + _obj("AnyCar", "  BuildVariations = CarA CarB\n")
    + _obj("Tank", "  CrusherLevel = 2\n  CrushableLevel = 1\n  Locomotor = SET_NORMAL TankLoco\n"
           "  Behavior = StealthUpdate ModuleTag_S\n    InnateStealth = Yes\n  End\n"
           "  Behavior = TransportContain ModuleTag_T\n    Slots = 5\n  End\n")
    + _obj("Soldier", "", kind="INFANTRY"))
BUTTONS_STRINGS = {"controlbar:tank": "Tank", "up:armor": "Composite Armor", "up:gun": "Gun", "p:drop": "Drop",
                   "p:fire": "Fire!", "p:stop": "Stop", "p:sell": "Sell", "up:scroll": "Scroll down"}


class ButtonsAndBodyTests(unittest.TestCase):
    """Production (what its buttons build, upgrade and do) and body (speed, crush, stealth, seats)."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake(BUTTONS_INI, BUTTONS_STRINGS)

    def test_buttons(self):
        self.assertEqual(uw.buttons(self.chaos, "Factory"),
                         {"builds": ["Tank"], "upgrades": [["Composite Armor", 800, "ArmorPic"], ["Gun", 0, ""]],
                          "abilities": [["Drop", "DropPic"], ["Fire!", ""]]})   # shown once each; no Stop, Sell,
        # hidden button, nor a free upgrade with no research time: Chaos's build-list scroll and taunt buttons are
        # such tricks. Each with its button's ButtonImage ("" when it has none), for its picture on the page

    def test_card_wiki_gives_each_upgrade_and_ability_its_picture(self):   # pic: ButtonImage -> picture index
        p = uw.card_wiki(self.chaos, "Factory", {}, [], 0, 2.2, 3, pic={"ArmorPic": 7, "DropPic": 9}.get)["p"]
        self.assertEqual(p["up"], [["Composite Armor", 800, 7], ["Gun", 0, None]])
        self.assertEqual(p["ab"], [["Drop", 9], ["Fire!", None]])

    def test_random_build_stub_keeps_the_buttons_all_share(self):   # Black Market Tank: any of 43 tanks
        self.assertEqual(uw.buttons(self.chaos, "AnyCar"),
                         {"builds": [], "upgrades": [["Composite Armor", 800, "ArmorPic"]],
                          "abilities": [["Drop", "DropPic"]]})

    def test_no_buttons(self):
        self.assertEqual(uw.buttons(self.chaos, "Soldier"), {"builds": [], "upgrades": [], "abilities": []})

    def test_body(self):
        self.assertEqual(uw.body(self.chaos, "Tank", top_crusher=3),
                         {"speed": 45, "crusher": 2, "crushable": 1, "crushed": True, "stealth": ["off", "now"],
                          "seats": {"Seats": "5"}})

    def test_body_engine_defaults(self):               # CrusherLevel 0, CrushableLevel 255 (ThingTemplate.cpp)
        self.assertEqual(uw.body(self.chaos, "Soldier", top_crusher=3),
                         {"speed": None, "crusher": 0, "crushable": 255, "crushed": False, "stealth": None,
                          "seats": {}})


def _sheet_data():
    wiki = {"r": {"s": 180, "v": 200, "d": 250}, "n": [], "a": 0, "b": {"sp": 60},
            "w": [["Primary", "Ground + Air", 500, 100, "150", "20", "Explosive", 10, False, ""],
                  ["Tertiary", "Air", 400, 0, "5.5", "", "Guns", 0, False, ""],
                  ["Primary", "Air", 370, 0, "13", "75", "Gattling", 1, False, "Turret"],
                  ["Secondary", "", 300, 0, "", "", "Status", 0, True, "Trooper ×3"]],
            "p": {"t": 20.0, "pw": -2, "at": [], "nd": [], "bd": [], "up": [], "ab": []}}
    plain = {"r": {}, "n": [], "a": 1, "b": {"sp": None}, "w": [],
             "p": {"t": 7.5, "pw": 0, "at": [], "nd": [], "bd": [], "up": [], "ab": []}}
    return {"generals": [{"short": "USA", "faction": "USA"}, {"short": "Laser", "faction": "USA"}],
            "armors": [[["Explosive", 50], ["Guns", 100]], [["Guns", 25], ["Explosive", 100]]],
            "cards": [{"name": "Tomahawk", "alias": "", "kind": "Vehicle", "by": [[0, []], [1, []]], "cost": 1200,
                       "stats": {"top": [["HP", "240"], ["Speed", "60"]], "guns": [], "inside": ""}, "wiki": wiki},
                      {"name": "Fence", "alias": "Wall", "kind": "Building", "by": [[1, []]], "cost": 0,
                       "stats": {"top": [["HP each", "50"]], "guns": [], "inside": ""}, "wiki": plain}]}


class SheetTests(unittest.TestCase):
    """The Excel sheet of every card: one row each, frozen header, filters on."""

    def test_rows_and_columns(self):
        import openpyxl
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "unit-wiki.xlsx")
            self.assertEqual(uw.write_xlsx(_sheet_data(), path), 2)
            ws = openpyxl.load_workbook(path).active
            rows = [[c.value for c in r] for r in ws.iter_rows()]
        head = rows[0]
        self.assertEqual(head[:13], ["Name", "Build button", "Side", "Generals", "Kind", "Cost", "Build time (s)",
                                     "Power", "HP", "Speed", "Sight", "Reveals", "Detects stealth"])
        self.assertEqual(head[13:19], ["Primary range", "Primary min range", "Primary damage", "Primary per second",
                                       "Primary type", "Primary ground/air"])
        self.assertEqual(head[-2:], ["Armor Explosive %", "Armor Guns %"])
        self.assertEqual(ws.freeze_panes, "B2")
        self.assertEqual(ws.auto_filter.ref, f"A1:{openpyxl.utils.get_column_letter(len(head))}3")
        tom = dict(zip(head, rows[1]))
        self.assertEqual([tom[k] for k in ("Name", "Side", "Generals", "Cost", "Build time (s)", "Power", "HP", "Speed",
                                           "Sight", "Reveals", "Detects stealth")],
                         ["Tomahawk", "USA", "USA, Laser", 1200, 20, -2, 240, 60, 180, 200, 250])
        self.assertEqual([tom[f"Primary {k}"] for k in ("range", "min range", "damage", "per second", "type",
                                                        "ground/air")],
                         [500, 100, 150, 20, "Explosive", "Ground + Air"])
        self.assertEqual((tom["Secondary range"], tom["Tertiary damage"], tom["Tertiary per second"]), (None, 5.5, None))
        self.assertEqual((tom["Armor Explosive %"], tom["Armor Guns %"]), (50, 100))
        self.assertEqual((tom["Primary splash"], tom["Primary outer splash"]), (10, None))
        self.assertEqual(tom["Other weapons"], "Turret Primary: Air, range 370, damage 13, 75/s, Gattling, splash 1; "
                                               "Trooper ×3 Secondary: range 300, Status, on order only")
        fence = dict(zip(head, rows[2]))
        self.assertEqual((fence["Build button"], fence["HP"], fence["Speed"], fence["Build time (s)"], fence["Sight"]),
                         ("Wall", 50, None, 7.5, 0))      # sight 0 (engine default), sorts as a number
        self.assertIsNone(fence["Other weapons"])


class OuterSplashSheetTests(unittest.TestCase):
    """Review fix 6 in the sheet: splash and the outer ring per slot."""

    def test_outer_splash_columns(self):
        data = _sheet_data()
        data["cards"][0]["wiki"]["w"][0][7] = [10, 25, "50"]
        data["cards"][0]["wiki"]["w"][2][7] = [0, 30, "5.5"]
        head, rows = uw.sheet_rows(data)
        tom = dict(zip(head, rows[0]))
        self.assertEqual((tom["Primary splash"], tom["Primary outer splash"]), (10, "25: 50 dmg"))
        self.assertIn("Turret Primary: Air, range 370, damage 13, 75/s, Gattling, outer splash 30: 5.5 dmg;",
                      tom["Other weapons"])


class RandomRiderSheetTests(unittest.TestCase):
    """Review fix 1 in the sheet: a random rider unit's slot columns keep what its picks share, each pick is text."""

    def test_random_rider_weapons(self):
        data = _sheet_data()
        data["cards"][1]["wiki"]["w"] = [["Primary", "Ground", 120, 0, "25", "31", "Molotov", 5, False, "", [1, 2]],
                                         ["Primary", "Ground", 120, 0, "4", "60", "Molotov", 0, False, "", [2, 2]]]
        head, rows = uw.sheet_rows(data)
        fence = dict(zip(head, rows[1]))
        self.assertEqual([fence[f"Primary {k}"] for k in ("range", "min range", "damage", "per second", "type",
                                                          "ground/air")],
                         [120, None, None, None, "Molotov", "Ground"])
        self.assertEqual(fence["Other weapons"], "Random pick 1 of 2 Primary: Ground, range 120, damage 25, 31/s, "
                                                 "Molotov, splash 5; Random pick 2 of 2 Primary: Ground, range 120, damage 4, "
                                                 "60/s, Molotov")


class PageTemplateTests(unittest.TestCase):
    """The page's new parts are in the template (the browser check in docs/unit-lookup.md covers how they work)."""

    @classmethod
    def setUpClass(cls):
        cls.html = ul.page_html({"generals": [], "lists": [], "cards": [], "armors": [], "guard": 2.2,
                                 "ranges": {"range": [], "sight": [], "reveal": []}})

    def test_parts(self):
        for text in ("Full details", "Ranges explained", "Browse", 'id="browse-btn"', 'id="ranges-btn"',
                     'id="view"'):
            self.assertIn(text, self.html)

    def test_history_counts_its_own_steps(self):    # Back never leaves the page: it knows how deep it went
        self.assertIn("history.pushState", self.html)
        self.assertNotIn("innerHTML", self.html)

    def test_range_words_match_the_engine(self):     # the help screen states the engine's rules, not guesses
        for text in ("GuardOuterModifierHuman", "ShroudClearingRange", "VisionRange", "DetectionRange",
                     "MinimumAttackRange", "PrimaryDamageRadius", "not verified"):
            self.assertIn(text, self.html)

    def test_aura_words_follow_the_data(self):        # _auras' shapes: heal [.., HP a second, later, who], point
        for text in ("HP a second", "Heals friendly \" + a[4]", "shoots at enemy \" + a[2]", "not buildings"):
            self.assertIn(text, self.html)          # defense [.., range, what]; a Gazer shoots aircraft, not shells
        self.assertNotIn("missiles and shells", self.html)

    def test_turret_and_crew_rows_are_named(self):  # row[9]: who fires it
        self.assertIn('x[9] ? x[9] + " · " + x[0]', self.html)

    def test_outer_splash_words(self):                # review fix 6: row[7] = [radius, outer radius, outer damage]
        self.assertIn("SecondaryDamageRadius", self.html)
        self.assertIn('"Outer splash", x[7][1] + ": " + x[7][2] + " dmg"', self.html)

    def test_reveal_is_no_firing_limit(self):         # review fix 4: a spot on the ground can be fired at anyway
        self.assertNotIn("only fires as far as it reveals", self.html)
        self.assertIn("can still be ordered to fire at a spot", self.html)

    def test_idle_words(self):                       # review fix 2: units set not to attack on their own
        self.assertIn("AutoAcquireEnemiesWhenIdle", self.html)
        self.assertIn("waits for your orders", self.html)

    def test_random_rider_picks(self):                # review fix 1: row[10] = [pick, picks]
        self.assertIn("one of these PICKS weapon sets at random", self.html)
        self.assertIn('" · random " + x[10][0] + " of " + x[10][1]', self.html)

    def test_random_variations_note(self):
        self.assertIn("variations at random", self.html)
        self.assertIn("box.removeChild(bo)", self.html)      # an empty Body part goes

    def test_same_aura_twice_is_one_line(self):
        self.assertIn('" (×" + seen[text] + ")."', self.html)


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class ChaosRangesTests(unittest.TestCase):
    """The real Chaos v49 numbers (read 2026-12-09)."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _real_chaos()

    def test_tomahawk(self):
        r = uw.ranges(self.chaos, "AmericaVehicleTomahawk")
        self.assertEqual((r["sight"], r["reveal"]), (180, 200))
        self.assertEqual(uw.weapons(self.chaos, "AmericaVehicleTomahawk")[0][:3], ["Primary", "Ground + Air", 500])   # Chaos: it hits aircraft too

    def test_overlord(self):
        r = uw.ranges(self.chaos, "ChinaTankOverlord")
        self.assertEqual((r["sight"], r["reveal"]), (150, 200))
        self.assertEqual(uw.weapons(self.chaos, "ChinaTankOverlord")[0][2], 175)

    def test_patriot(self):
        r = uw.ranges(self.chaos, "AmericaPatriotBattery")
        self.assertEqual((r["sight"], r["reveal"]), (360, 360))
        self.assertEqual(uw.weapons(self.chaos, "AmericaPatriotBattery")[0][2], 225)

    def test_war_factory_builds_vehicles(self):
        builds = uw.buttons(self.chaos, "AmericaWarFactory")["builds"]
        self.assertIn("AmericaVehicleTomahawk", builds)
        self.assertNotIn("AmericaInfantryRanger", builds)

    def test_overlord_body(self):
        b = uw.body(self.chaos, "ChinaTankOverlord", top_crusher=3)
        self.assertGreater(b["crusher"], 0)
        self.assertGreater(b["speed"], 0)

    def test_guard_factor(self):                       # AIData.ini GuardOuterModifierHuman (Zero Hour: 2.2)
        self.assertEqual(uw.guard_factor(self.chaos), 2.2)


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class ChaosAuditTests(unittest.TestCase):
    """Cards the 2026-12-09 audit found wrong, read from the real Chaos v49."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _real_chaos()

    def test_e100_dummy_gun_left_out_and_flak_platform_shown(self):   # E100DummyWeapon: 0 damage at 250
        rows = uw.weapons(self.chaos, "GLATankE100")
        self.assertEqual(uw.longest(rows), 370)                           # the flak platform's air gun, not 250
        self.assertNotIn(250, [r[2] for r in rows])
        self.assertIn(["Secondary", "Air", 370, "Turret"], [r[:3] + r[9:] for r in rows])

    def test_avenger_anti_air_is_its_turret(self):
        self.assertTrue(any(r[1] == "Air" and r[9] == "Turret" and r[4] for r in uw.weapons(self.chaos,
                                                                                           "AmericaTankAvenger")))

    def test_stinger_site_fights_with_its_soldiers(self):
        rows = uw.weapons(self.chaos, "GLAStingerSite")
        self.assertEqual([(r[1], r[2], r[9]) for r in rows],
                         [("Ground", 225, "Stinger Soldier \u00d73"), ("Air", 400, "Stinger Soldier \u00d73")])

    def test_angry_mob_members(self):                  # members' guns, and they can be run over (Crush in armor)
        rows = uw.weapons(self.chaos, "GLAInfantryAngryMobNexus")
        self.assertTrue(rows and all(r[9].startswith("Angry Mob") and r[4] for r in rows))
        member = ul.shot_at(self.chaos, "GLAInfantryAngryMobNexus")
        w = uw.card_wiki(self.chaos, "GLAInfantryAngryMobNexus", {}, [], 0, 2.2, 3, member)
        self.assertTrue(w["b"]["cd"])

    def test_black_market_tank_is_a_random_tank(self):   # no Crusader numbers on it
        self.assertEqual(uw.weapons(self.chaos, "GLAVehicleBlackMarketTank"), [])
        self.assertTrue(uw.armor_varies(self.chaos, "GLAVehicleBlackMarketTank"))
        self.assertEqual(uw.buttons(self.chaos, "GLAVehicleBlackMarketTank")["abilities"], [])
        w = uw.card_wiki(self.chaos, "GLAVehicleBlackMarketTank", {}, [], 0, 2.2, 3)
        self.assertGreater(w["r"]["x"], 2)

    def test_gazer_point_defense_shoots_aircraft(self):
        self.assertIn(["pointdefense", 370, "aircraft, boats"],
                      uw.ranges(self.chaos, "Armor_AmericaGazerTurret").get("auras", []))

    def test_fundamentalist_one_of_three_bombs(self):   # review fix 1: FundamentalistDummyVarriator picks a rider
        rows = uw.weapons(self.chaos, "Slth_GLAInfantryFundamentalist")
        self.assertEqual([(r[4], r[7], r[10]) for r in rows], [("25", 5, [1, 3]), ("4", 0, [2, 3]), ("8.8", 0, [3, 3])])

    def test_tomahawk_outer_splash(self):           # review fix 6: TomaveeMissileWeapon 10 / 25 (50 damage)
        self.assertEqual(uw.weapons(self.chaos, "AmericaVehicleTomahawk")[0][7], [10, 25, "50"])

    def test_tomahawk_waits_for_orders(self):   # review fix 2: AutoAcquireEnemiesWhenIdle = No NotWhileAttacking
        self.assertEqual(uw.idle_attack(self.chaos, "AmericaVehicleTomahawk"), {"idle": False, "stealthed": False})
        notes = uw.card_wiki(self.chaos, "AmericaVehicleTomahawk", {}, [], 0, 2.2, 3)["n"]
        self.assertIn(WAITS, notes)
        self.assertFalse([n for n in notes if "396" in n or "×" in n])

    def test_minimum_range_names_the_weapon(self):   # review fix 3: the Trump Tower's gun hits ground units close
        tower = uw.card_wiki(self.chaos, "TrumpTower", {}, [], 0, 2.2, 3)["n"]
        self.assertFalse([n for n in tower if "an enemy that gets that close is safe" in n])
        self.assertIn("Its Secondary weapon can't hit closer than 20: ground units that close are still hit by its "
                      "other weapons.", tower)
        self.assertIn("Its Tertiary weapon can't hit closer than 20: air units that close are safe from it.", tower)
        biplane = uw.card_wiki(self.chaos, "GLAVehicleBiplane", {}, [], 0, 2.2, 3)["n"]
        self.assertIn("Its Secondary weapon can't hit closer than 110: air units that close are safe from it.", biplane)

    def test_field_gun_dummy_left_out(self):           # DummyWeapon (an empty block) is no "Ground" gun
        self.assertEqual([r[0] for r in uw.weapons(self.chaos, "AmericaFieldGun")], ["Secondary"])

    def test_guard_factor_from_chaos_scripts_archive(self):   # !Shw_scripts.gib Data\\INI\\Default\\AIData.ini
        self.assertEqual(uw.guard_factor(self.chaos), 2.2)
        self.assertIn("!shw_scripts.gib", [os.path.basename(a).lower() for a, e in self.chaos._game_archives
                                           if "data\\ini\\default\\aidata.ini" in e][:1])


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class ChaosBuildTests(unittest.TestCase):
    """build_unit_lookup.py writes the page and the sheet from the installed Chaos."""

    def test_page_and_sheet(self):
        import openpyxl
        import build_unit_lookup
        with tempfile.TemporaryDirectory() as d:
            page, sheet = os.path.join(d, "unit-lookup.html"), os.path.join(d, "unit-wiki.xlsx")
            counts = build_unit_lookup.build(CHAOS_DIR, GAME_DIR, page, sheet)
            self.assertEqual(counts["rows"], counts["cards"])
            self.assertLess(counts["bytes"], 3_000_000)
            wb = openpyxl.load_workbook(sheet, read_only=True)
            rows = [list(r) for r in wb.active.iter_rows(values_only=True)]
            wb.close()                                  # read-only keeps the file open (Windows can't delete it)
        head = rows[0]
        self.assertEqual(len(rows) - 1, counts["cards"])
        tom = [dict(zip(head, r)) for r in rows[1:] if r[0] == "Hummahawk"]   # Chaos names the Tomahawk so
        self.assertTrue(tom)
        self.assertEqual((tom[0]["Sight"], tom[0]["Reveals"], tom[0]["Primary range"]), (180, 200, 500))
        self.assertEqual((tom[0]["Primary splash"], tom[0]["Primary outer splash"]), (10, "25: 50 dmg"))


if __name__ == "__main__":
    unittest.main()
