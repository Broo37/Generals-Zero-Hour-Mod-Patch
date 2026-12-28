import re
import tempfile
import unittest

from tests.paths import CRAZY_DIR, HAVE_CRAZY
from tools import crazy_mod as cm

NEED = "Crazy Mod sources not found"


def code_lines(text):
    return [l for l in (re.split(r";|//", x, maxsplit=1)[0].strip() for x in text.splitlines()) if l]


class CrazyReaderTest(unittest.TestCase):
    def test_missing_archive(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(cm.CrazyMismatch) as e:
                cm.Crazy(d)
        self.assertIn("00CrazyMod55.big", str(e.exception))


@unittest.skipUnless(HAVE_CRAZY, NEED)
class CrazyArchiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.crazy = cm.Crazy(CRAZY_DIR)

    def test_patch_wins(self):
        self.assertTrue(self.crazy.files["data\\ini\\weapon.ini"][0].endswith("00CrazyMod55.big"))

    def test_blocks_of_the_two_tanks(self):
        for name in ("chinatankubergattling", "tank_chinatankubergattling"):
            b = self.crazy.blocks[("object", name)]
            self.assertTrue(b.text.startswith("Object "), b.text[:40])
            self.assertEqual(code_lines(b.text)[-1].lower(), "end")

    def test_nested_blocks_stay_inside(self):
        kinds = {k for k, _ in self.crazy.blocks}
        self.assertFalse(kinds & {"draw", "behavior", "weaponset", "body", "conditionstate"}, kinds)
        text = self.crazy.blocks[("weapon", "ubergattlingtankgun")].text
        self.assertRegex(text, r"AttackRange\s*=\s*200")

    def test_strings(self):
        self.assertEqual(self.crazy.strings["object:leadbeam"], "Lead Beam")

    def test_read(self):
        self.assertTrue(self.crazy.read("Art\\W3D\\NVLeadBeam.w3d")[:4])


if __name__ == "__main__":
    unittest.main()


_CHAOS = []


def chaos():
    """One Chaos reader for the whole module (it takes a while to read)."""
    if not _CHAOS:
        import os
        from tests.paths import CHAOS_INI_GIB, GAME_DIR
        from tools import cameo_names as cn
        _CHAOS.append(cn.Chaos(os.path.dirname(CHAOS_INI_GIB), GAME_DIR))
    return _CHAOS[0]


class FakeCrazy:
    """A Crazy stand-in built from INI text."""

    def __init__(self, text):
        self.blocks = {(b.kind.lower(), b.name.lower()): b for b in cm.split_blocks(text)}


@unittest.skipUnless(HAVE_CRAZY, NEED)
class ClosureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.crazy = cm.Crazy(CRAZY_DIR)
        cls.chaos = chaos()
        cls.blocks = cm.closure(cls.crazy, cls.chaos)
        cls.names = {b.name.lower() for b in cls.blocks}

    def test_roots_and_their_weapons(self):
        for n in ("chinatankubergattling", "tank_chinatankubergattling", "ubergattlingtankgun",
                  "tank_ubergattlingtankgun", "leadbeamlocomotor", "weaponfx_leadbeamgun", "ocl_chinaleadbeamfire",
                  "leadbeamfireloop"):
            self.assertIn(n, self.names)

    def test_chaos_names_not_copied(self):
        have = cm.chaos_names(self.chaos)
        self.assertEqual([b.name for b in self.blocks if b.name.lower() in have.get(b.kind.lower(), ())], [])

    def test_order(self):
        idx = [cm.ORDER.index(b.kind.lower()) for b in self.blocks]
        self.assertEqual(idx, sorted(idx))

    def test_closure_is_closed(self):
        self.assertEqual(cm.missing_refs(self.crazy, self.chaos, self.blocks), [])
        again = cm.closure(self.crazy, self.chaos, [b.name for b in self.blocks if b.kind.lower() == "object"])
        self.assertEqual({b.name.lower() for b in again} - self.names, set())

    def test_unknown_reference_stops(self):
        fake = FakeCrazy("Object PrivFakeTank\r\n  WeaponSet\r\n    Weapon = PRIMARY NoSuchGun\r\n  End\r\nEnd\r\n")
        self.assertIn("weapon nosuchgun (from PrivFakeTank)", cm.missing_refs(fake, self.chaos, list(fake.blocks.values())))
        with self.assertRaises(cm.CrazyMismatch) as e:
            cm.closure(fake, self.chaos, ["PrivFakeTank"])
        self.assertIn("nosuchgun", str(e.exception))


@unittest.skipUnless(HAVE_CRAZY, NEED)
class ToughenTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = cm.closure(cm.Crazy(CRAZY_DIR), chaos())
        cls.new = cm.toughen(cls.old)
        cls.by = {b.name.lower(): b for b in cls.new}

    def root_weapons(self, root):
        return {w.lower() for w in re.findall(r"^\s*Weapon\s*=\s*\S+\s+(\S+)", self.by[root.lower()].text, re.M)
                if w.upper() != "NONE"}

    def test_ranges_290(self):
        for root in cm.ROOTS:
            ws = self.root_weapons(root)
            self.assertTrue(ws)
            for w in ws:
                if w in self.by:
                    self.assertRegex(self.by[w].text, r"(?m)^\s*AttackRange\s*=\s*290\.0\b")

    def test_vision_290(self):
        for root in cm.ROOTS:
            self.assertRegex(self.by[root.lower()].text, r"(?m)^\s*VisionRange\s*=\s*290\b")

    def test_nothing_else_changes(self):
        for a, b in zip(self.old, self.new):
            changed = [(x, y) for x, y in zip(a.text.splitlines(), b.text.splitlines()) if x != y]
            self.assertEqual(len(a.text.splitlines()), len(b.text.splitlines()))
            for x, y in changed:
                self.assertRegex(x, r"^\s*(AttackRange|VisionRange)\s*=")
                self.assertRegex(y, r"^\s*(AttackRange\s*=\s*290\.0|VisionRange\s*=\s*290)\b")

    def test_wrong_old_value_stops(self):
        blocks = [b._replace(text=b.text.replace("200.0", "210.0")) if b.name.lower() == "ubergattlingtankgun"
                  else b for b in self.old]
        with self.assertRaises(cm.CrazyMismatch):
            cm.toughen(blocks)

    def test_object_ini_parses(self):
        from tools import cameo_names as cn
        text = cm.object_ini(self.new).decode("latin-1")
        ini = cn.parse_ini([text])
        self.assertIn("chinatankubergattling", ini["Object"])
        self.assertIn("tank_chinatankubergattling", ini["Object"])
        self.assertIn("ubergattlingtankgun", ini["Weapon"])
        self.assertLess(text.index("Weapon UberGattlingTankGun"), text.index("Object ChinaTankUberGattling"))
        self.assertTrue(text.startswith("; Crazy Mod units for the Heavy Weapons Plants"))


@unittest.skipUnless(HAVE_CRAZY, NEED)
class UnlimitTest(unittest.TestCase):
    """The user, 2026-12-18: "make the gattling lord and lead beam has no max" (Crazy: MaxSimultaneousOfType = 1)."""

    @classmethod
    def setUpClass(cls):
        cls.old = cm.closure(cm.Crazy(CRAZY_DIR), chaos())
        cls.new = cm.unlimit(cls.old)
        cls.by = {b.name.lower(): b for b in cls.new}

    def test_no_limit_left(self):
        for root in cm.ROOTS:
            text = self.by[root.lower()].text
            self.assertNotIn("maxsimultaneousoftype", " ".join(code_lines(text)).lower(), root)
            self.assertRegex(text, r"(?m)^; \(Crazy super tanks: no build limit\) +MaxSimultaneousOfType = 1\b", root)

    def test_only_the_limit_lines_change(self):
        changed = []
        for a, b in zip(self.old, self.new):
            self.assertEqual(len(a.text.splitlines()), len(b.text.splitlines()))
            changed += [x for x, y in zip(a.text.splitlines(), b.text.splitlines()) if x != y]
        self.assertEqual(len(changed), len(cm.ROOTS))
        for x in changed:
            self.assertRegex(x, r"^\s*MaxSimultaneousOfType\s*=\s*1\b")

    def test_wrong_old_value_stops(self):
        for old, new in (("MaxSimultaneousOfType = 1", "MaxSimultaneousOfType = 2"),   # Crazy changed its limit
                         ("MaxSimultaneousOfType = 1", "; gone")):                     # or dropped it
            blocks = [b._replace(text=b.text.replace(old, new)) if b.name.lower() == "chinatankubergattling" else b
                      for b in self.old]
            with self.assertRaises(cm.CrazyMismatch):
                cm.unlimit(blocks)


@unittest.skipUnless(HAVE_CRAZY, NEED)
class UnheroTest(unittest.TestCase):
    """The user, 2026-12-18: "remove the hero tag and keep no limit": KindOf HERO draws a minimap crosshair on every
    one of the player's heroes (W3DRadar::drawIcons), with no limit that would be one per tank."""

    @classmethod
    def setUpClass(cls):
        cls.old = cm.closure(cm.Crazy(CRAZY_DIR), chaos())
        cls.new = cm.unhero(cls.old)
        cls.by = {b.name.lower(): b for b in cls.new}

    def kindof(self, block):
        lines = [l for l in code_lines(block.text) if re.match(r"(?i)KindOf\s*=", l)]
        self.assertEqual(len(lines), 1, block.name)
        return lines[0].split("=", 1)[1].split()

    def test_no_hero_tag(self):
        for root in cm.ROOTS:
            kinds = self.kindof(self.by[root.lower()])
            self.assertNotIn("HERO", kinds, root)
            self.assertIn("VEHICLE", kinds, root)

    def test_only_hero_leaves(self):
        changed = []
        for a, b in zip(self.old, self.new):
            self.assertEqual(len(a.text.splitlines()), len(b.text.splitlines()))
            changed += [(x, y) for x, y in zip(a.text.splitlines(), b.text.splitlines()) if x != y]
        self.assertEqual(len(changed), len(cm.ROOTS))
        for x, y in changed:
            self.assertEqual(x.split(), y.split() + ["HERO"])        # HERO was the last tag; nothing else moves

    def test_missing_or_double_hero_stops(self):
        for new in ("MP_COUNT_FOR_VICTORY", "MP_COUNT_FOR_VICTORY HERO HERO"):
            blocks = [b._replace(text=b.text.replace("MP_COUNT_FOR_VICTORY HERO", new))
                      if b.name.lower() == "chinatankubergattling" else b for b in self.old]
            with self.assertRaises(cm.CrazyMismatch):
                cm.unhero(blocks)


@unittest.skipUnless(HAVE_CRAZY, NEED)
class FanTruckBoostTest(unittest.TestCase):
    """The user, 2026-12-22: "B bro and add more range bro", then "push range to 300 bro": the Fan Truck's push 3x
    (ShockWaveAmount 10 -> 30), range and vision 300, and its wind no longer throws the player's own units
    (docs/superpowers/specs/2026-12-22-fan-truck-boost-design.md)."""

    @classmethod
    def setUpClass(cls):
        cls.old = cm.closure(cm.Crazy(CRAZY_DIR), chaos(), roots=(cm.FAN_TRUCK,))
        cls.new = cm.boost_fan_truck(cls.old)
        cls.by = {(b.kind.lower(), b.name.lower()): b for b in cls.new}

    def values(self, kind, name, field):
        text = self.by[(kind, name.lower())].text
        return [cm._code(l).split("=", 1)[1].split() for l in text.splitlines()
                if re.match(r"^\s*" + field + r"\s*=", cm._code(l), re.I)]

    def test_push_30(self):
        for w in cm.FAN_WEAPONS:
            self.assertEqual(self.values("weapon", w, "ShockWaveAmount"), [["30.0"]], w)

    def test_range_and_vision_300(self):
        self.assertEqual(self.values("weapon", "FanTruckGun", "AttackRange"), [["300.0"]])
        self.assertEqual(self.values("weapon", "FanTruckMissileAmbientDamage", "AttackRange"), [["15.0"]])
        self.assertEqual(self.values("object", cm.FAN_TRUCK, "VisionRange"), [["300"]])

    def test_only_enemies_and_neutrals(self):
        for w in cm.FAN_WEAPONS:
            self.assertEqual(self.values("weapon", w, "RadiusDamageAffects"), [["ENEMIES", "NEUTRALS"]], w)

    def test_nothing_else_changes(self):
        self.assertEqual([b.name for b in self.old], [b.name for b in self.new])
        changed = []
        for a, b in zip(self.old, self.new):
            self.assertEqual(len(a.text.splitlines()), len(b.text.splitlines()), a.name)
            changed += [(x, y) for x, y in zip(a.text.splitlines(), b.text.splitlines()) if x != y]
        self.assertEqual(len(changed), 6)
        for x, _y in changed:
            self.assertRegex(x, r"^\s*(ShockWaveAmount|AttackRange|VisionRange|RadiusDamageAffects)\s*=")
        pushes = [y for _x, y in changed if "ShockWaveAmount" in y]
        self.assertEqual(len(pushes), 2)
        for y in pushes:
            self.assertIn("; represents the shockwave amount", y)

    def test_wrong_old_value_stops(self):
        def swap(kind, name, old, new):
            out = [b._replace(text=b.text.replace(old, new, 1))
                   if (b.kind.lower(), b.name.lower()) == (kind, name.lower()) else b for b in self.old]
            self.assertNotEqual(out, self.old, (name, old))
            return out
        cases = {
            "push": swap("weapon", "FanTruckGun", "ShockWaveAmount = 10.0", "ShockWaveAmount = 12.0"),
            "vision": swap("object", cm.FAN_TRUCK, "VisionRange          = 150", "VisionRange          = 160"),
            "affects": swap("weapon", "FanTruckMissileAmbientDamage", "ENEMIES NEUTRALS ALLIES", "ENEMIES NEUTRALS"),
            "second push": swap("weapon", "FanTruckGun", "ShockWaveAmount = 10.0",
                                "ShockWaveAmount = 10.0\r\n  ShockWaveAmount = 10.0"),
            "truck left out": [b for b in self.old if b.name.lower() != cm.FAN_TRUCK.lower()],
        }
        for label, blocks in cases.items():
            with self.assertRaises(cm.CrazyMismatch, msg=label):
                cm.boost_fan_truck(blocks)


@unittest.skipUnless(HAVE_CRAZY, NEED)
class TyphoonTruckTest(unittest.TestCase):
    """The user, 2026-12-24: "can we make it flying like parabole so it fly opposite from fan truck?", then "go with 1
    bro, can you make copied unit so the old fan truck still there": a copy of the boosted Fan Truck whose gun has no
    projectile, so the push comes from the truck (docs/superpowers/specs/2026-12-24-fan-truck-arc-copy-design.md)."""

    @classmethod
    def setUpClass(cls):
        cls.old = cm.boost_fan_truck(cm.closure(cm.Crazy(CRAZY_DIR), chaos(), roots=(cm.FAN_TRUCK,)))
        cls.new = cm.typhoon_truck(cls.old)
        cls.names = [(b.kind.lower(), b.name.lower()) for b in cls.new]
        cls.by = {(b.kind.lower(), b.name.lower()): b for b in cls.new}

    def lines(self, kind, name):
        return self.by[(kind, name.lower())].text.splitlines()

    def values(self, kind, name, field):
        return [cm._code(l).split("=", 1)[1].split() for l in self.lines(kind, name)
                if re.match(r"^\s*" + field + r"\s*=", cm._code(l), re.I)]

    def test_old_blocks_untouched(self):
        kept = [b for b in self.new if b.name not in (cm.TYPHOON, cm.TYPHOON_GUN)]
        self.assertEqual(kept, list(self.old))
        self.assertEqual(len(self.new), len(self.old) + 2)

    def test_gun(self):
        g = ("weapon", cm.TYPHOON_GUN)
        self.assertEqual(self.values(*g, "ProjectileObject"), [])
        self.assertEqual(self.values(*g, "PrimaryDamageRadius"), [["15.0"]])
        self.assertEqual(self.values(*g, "ShockWaveTaperOff"), [["1.0"]])
        self.assertEqual(self.values(*g, "AttackRange"), [["300.0"]])
        self.assertEqual(self.values(*g, "RadiusDamageAffects"), [["ENEMIES", "NEUTRALS"]])
        # the brake comes off: STATUS damage that sets IS_BRAKING for a frame, then clears it; shots every 2nd
        # frame so it is off between hits, the push doubled to keep the push per second
        self.assertEqual(self.values(*g, "DamageType"), [["STATUS"]])
        self.assertEqual(self.values(*g, "DamageStatusType"), [["IS_BRAKING"]])
        self.assertEqual(self.values(*g, "DelayBetweenShots"), [["60"]])
        self.assertEqual(self.values(*g, "ShockWaveAmount"), [["60.0"]])
        self.assertEqual(self.values("weapon", "FanTruckGun", "DamageType"), [["SMALL_ARMS"]])
        old, new = self.lines("weapon", "FanTruckGun"), self.lines(*g)
        self.assertEqual(new[0], "Weapon " + cm.TYPHOON_GUN)
        self.assertEqual(len(new), len(old))              # the projectile line went, the status line came
        gone = [l for l in old if l not in new]
        self.assertEqual(len(gone), 7, gone)              # header, radius, taper, projectile, type, delay, push
        at = [i for i, l in enumerate(new) if re.match(r"\s*DamageType\s*=", l)]
        self.assertEqual(len(at), 1)
        self.assertEqual(new[at[0] + 1].strip(), cm.TYPHOON_STATUS)     # right under DamageType, same indent
        self.assertEqual(new[at[0] + 1].index("D"), new[at[0]].index("D"))
        self.assertIn("; 0.33 means", [l for l in new if "ShockWaveTaperOff" in l][0])   # Crazy's comment kept

    def test_truck(self):
        t = ("object", cm.TYPHOON)
        old, new = self.lines("object", cm.FAN_TRUCK), self.lines(*t)
        camo = [l + "" for l in cm.TYPHOON_CAMO]
        self.assertEqual(new[-len(camo) - 1:-1], camo)                 # the camouflage modules, last in the block
        self.assertEqual(new[-1].strip().lower(), "end")
        new = new[:-len(camo) - 1] + new[-1:]
        lift = list(cm.TYPHOON_LIFT)                                    # the second gun, right under the first
        at = [i for i, l in enumerate(new) if l.split() == ["Weapon", "=", "PRIMARY", cm.TYPHOON_GUN]]
        self.assertEqual(len(at), 1)
        self.assertEqual(new[at[0] + 1:at[0] + 1 + len(lift)], lift)
        self.assertEqual(new[at[0]].index("W"), lift[0].index("W"))
        del new[at[0] + 1:at[0] + 1 + len(lift)]
        self.assertEqual(len(old), len(new))
        changed = [(a, b) for a, b in zip(old, new) if a != b]
        self.assertEqual(len(changed), 4, changed)                     # header, name, gun, button list
        self.assertEqual(self.values(*t, "CommandSet"), [[cm.TYPHOON_SET[2]]])
        self.assertEqual(self.values("object", cm.FAN_TRUCK, "CommandSet"), [[cm.TYPHOON_SET[1]]])
        self.assertEqual(new[0], "Object " + cm.TYPHOON)
        self.assertEqual(self.values(*t, "DisplayName"), [[cm.TYPHOON_NAME]])
        self.assertEqual(self.values(*t, "Weapon")[0], ["PRIMARY", cm.TYPHOON_GUN])
        self.assertEqual(self.values(*t, "VisionRange"), [["300"]])

    def test_two_modes(self):
        # the user, 2026-12-27: "go with typhoon truck gets both modes": the arc gun stays the first weapon, the Fan
        # Truck's own gun (straight up) is the second, fired only when its button picks it (Chaos's Dragon Tank
        # pattern: AutoChooseSources = SECONDARY NONE)
        t = ("object", cm.TYPHOON)
        self.assertEqual(self.values(*t, "Weapon"), [["PRIMARY", cm.TYPHOON_GUN], ["SECONDARY", cm.FAN_WEAPONS[0]]])
        self.assertEqual(self.values(*t, "AutoChooseSources"), [["SECONDARY", "NONE"]])
        self.assertEqual(self.values("object", cm.FAN_TRUCK, "Weapon"), [["PRIMARY", cm.FAN_WEAPONS[0]]])
        self.assertEqual(self.values("object", cm.FAN_TRUCK, "AutoChooseSources"), [])
        self.assertEqual(len([l for l in self.lines(*t) if l.split() == ["WeaponSet"]]), 1)
        dragon = chaos().ini["Object"]["spec_chinatankdragon"]["lines"]
        self.assertIn("AutoChooseSources = SECONDARY NONE", [l.strip() for l in dragon])

    def test_camouflage(self):
        # the user, 2026-12-27: "on typhoon truck can you add update camouflage skill?" Chaos's own per-unit Camo
        # Netting (the Radar Van's): hidden once bought, shown when it is hit, hidden again 2.5 s later. The user,
        # same day: "can we also make typhoon truck attack without losing it abilities on stealth? so it can
        # attack and stealth too": firing does not show it (no ATTACKING), exactly the Radar Van's conditions
        t = ("object", cm.TYPHOON)
        self.assertEqual(self.values(*t, "Behavior"), self.values("object", cm.FAN_TRUCK, "Behavior") +
                         [["StealthUpdate", "ModuleTag_PRIVCamo01"], ["StealthUpgrade", "ModuleTag_PRIVCamo02"]])
        self.assertEqual(self.values(*t, "StealthDelay"), [["2500"]])
        self.assertEqual(self.values(*t, "StealthForbiddenConditions"), [["TAKING_DAMAGE"]])
        van = chaos().ini["Object"]["glavehicleradarvan"]["lines"]
        self.assertEqual([l.split("=")[1].split() for l in van if "StealthForbiddenConditions" in l], [["TAKING_DAMAGE"]])
        self.assertEqual(self.values(*t, "InnateStealth"), [["No"]])
        self.assertEqual(self.values(*t, "TriggeredBy")[-1], [cm.CAMO_UPGRADE])
        self.assertEqual(cm.CAMO_UPGRADE, "Upgrade_GLACamoNetting")
        up = chaos().ini["Upgrade"][cm.CAMO_UPGRADE.lower()]["lines"]
        self.assertEqual([l.split("=")[1].strip() for l in up if l.split("=")[0].strip() == "Type"], ["OBJECT"])
        self.assertFalse([l for l in self.lines("object", cm.FAN_TRUCK) if "Stealth" in l])
        tags = [v[1] for v in self.values(*t, "Behavior")]
        self.assertEqual(len(tags), len(set(tags)))

    def test_order(self):
        at = self.names.index
        self.assertEqual(at(("weapon", cm.TYPHOON_GUN.lower())), at(("weapon", "fantruckgun")) + 1)
        self.assertEqual(at(("object", cm.TYPHOON.lower())), at(("object", cm.FAN_TRUCK.lower())) + 1)
        self.assertLess(at(("weapon", cm.TYPHOON_GUN.lower())), at(("object", cm.TYPHOON.lower())))

    def test_wrong_source_stops(self):
        def swapped(name, old, new):
            return [b._replace(text=b.text.replace(old, new)) if b.name == name else b for b in self.old]
        gun = self.by[("weapon", "fantruckgun")].text
        self.assertIn("PrimaryDamageRadius = 5.0", gun)
        self.assertIn("ShockWaveTaperOff = 0.33", gun)
        self.assertIn("ProjectileObject = FanTruckMissile", gun)
        for bad in (swapped("FanTruckGun", "PrimaryDamageRadius = 5.0", "PrimaryDamageRadius = 6.0"),
                    swapped("FanTruckGun", "ShockWaveTaperOff = 0.33", "ShockWaveTaperOff = 0.5"),
                    swapped("FanTruckGun", "ProjectileObject = FanTruckMissile", "; no projectile"),
                    swapped(cm.FAN_TRUCK, "Weapon = PRIMARY FanTruckGun",
                            "Weapon = PRIMARY FanTruckGun\r\n    Weapon = PRIMARY FanTruckGun"),
                    [b for b in self.old if b.name != cm.FAN_TRUCK],
                    list(self.new)):                                    # run twice: the copy is already there
            with self.assertRaises(cm.CrazyMismatch):
                cm.typhoon_truck(bad)


@unittest.skipUnless(HAVE_CRAZY, NEED)
class AssetsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.crazy = cm.Crazy(CRAZY_DIR)
        cls.have = cm.game_paths(chaos())
        cls.blocks = cm.closure(cls.crazy, chaos())
        cls.files = cm.assets(cls.crazy, cls.blocks, cls.have,
                              pictures=[cls.crazy.blocks[("mappedimage", "leadbeam")]])
        cls.lower = {p.lower() for p in cls.files}

    def test_models_shipped(self):
        for m in ("nvleadbeam", "nvleadbeam_d", "nvgattlrd", "nvgattlrd_d"):
            self.assertIn(f"art\\w3d\\{m}.w3d", self.lower)

    def test_assets_follow_models_inside_w3d(self):
        have_base = {p.rsplit("\\", 1)[-1] for p in self.have}
        ours = {p.rsplit("\\", 1)[-1] for p in self.lower}
        for p in self.lower:
            if not p.endswith(".w3d"):
                continue
            for name in cm.w3d_names(self.files[next(k for k in self.files if k.lower() == p)]):
                stem = name.split(".")[0]
                if name.endswith((".tga", ".dds")):
                    alts = {name, stem + ".tga", stem + ".dds"}
                    self.assertTrue(alts & (have_base | ours), f"{p} needs {name}")
                elif stem + ".w3d" in {k.rsplit('\\', 1)[-1] for k in self.crazy.files}:
                    self.assertTrue({stem + ".w3d"} & (have_base | ours), f"{p} needs {stem}.w3d")

    def test_sounds_shipped(self):
        for n in (1, 2, 3):          # LeadBeamFireLoop plays leadbeam1-3 (Crazy's leadbeamfireloop.wav is unused)
            self.assertIn(f"data\\audio\\sounds\\leadbeam{n}.wav", self.lower)

    def test_game_files_not_shipped(self):
        have_base = {p.rsplit("\\", 1)[-1] for p in self.have}
        self.assertEqual([p for p in self.lower if p.rsplit("\\", 1)[-1] in have_base], [])

    def test_cameo_sheet(self):
        self.assertIn("art\\textures\\leadbeam.tga", self.lower)

    def test_missing_file_stops(self):
        fake = cm.Block("Object", "PrivFake", "Object PrivFake\r\n  Model = NoSuchModelXYZ\r\nEnd\r\n")
        self.assertEqual(cm.assets(self.crazy, [fake], self.have), {})   # not a Crazy name: not ours to ship
        bad = cm.Block("AudioEvent", "PrivSnd", "AudioEvent PrivSnd\r\n  Sounds = nosuchwavxyz\r\nEnd\r\n")
        with self.assertRaises(cm.CrazyMismatch):
            cm.assets(self.crazy, [bad], self.have)


# ---------------------------------------------------------------- every general's units (2026-12-19)
# docs/superpowers/plans/2026-12-19-heavy-weapons-plant-every-general.md, Task 3: general block fixes

_READER = []


def crazy():
    """One Crazy reader for these classes."""
    if not _READER:
        _READER.append(cm.Crazy(CRAZY_DIR))
    return _READER[0]


def _obj(blocks, name):
    return next(b for b in blocks if b.kind.lower() == "object" and b.name.lower() == name.lower())


def _prereq_names(block):
    m = re.search(r"(?ms)^\s*Prerequisites\s*$(.*?)^\s*End\b", block.text)
    return [n for line in m.group(1).splitlines() for v in re.findall(r"^\s*Object\s*=\s*(.+)$", cm._code(line))
            for n in v.split()] if m else []


def _cook_fix(root):
    """A closure fix that points the root's Cookie General buildings at plain GLA's (as the plant build does)."""
    def fix(b):
        if b.kind.lower() != "object" or b.name.lower() != root.lower():
            return b
        swap = {"cook_glaairfield": "GLAArmsDealer"}
        return cm.swap_prerequisites(b, {n.lower(): swap.get(n.lower(), n.replace("Cook_", "")) for n in _prereq_names(b)})
    return fix


@unittest.skipUnless(HAVE_CRAZY, NEED)
class ClosureFixTest(unittest.TestCase):
    def test_fix_runs_before_tokens(self):
        root = "Cook_GLAInfantryJarmenKell"
        plain = cm.closure(crazy(), chaos(), roots=(root,))
        self.assertIn("cook_glapalace", {b.name.lower() for b in plain})     # Crazy's whole Cookie base follows
        fixed = cm.closure(crazy(), chaos(), roots=(root,), fix=_cook_fix(root))
        objects = [b.name for b in fixed if b.kind.lower() == "object"]
        self.assertEqual([n for n in objects if n.lower().startswith("cook_gla")], [root])
        self.assertEqual(_prereq_names(_obj(fixed, root)), ["GLAPalace"])


@unittest.skipUnless(HAVE_CRAZY, NEED)
class SpecialPowerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.blocks = cm.closure(crazy(), chaos(), roots=("Nuke_ChinaInfantryMajorNuker", "Infa_ChinaVehicleMRLS"),
                                powers=("NukeCannonStrike", "MRLSGroundAttack"))

    def test_kind(self):
        self.assertEqual(cm._value_kind("SpecialPowerTemplate"), "specialpower")
        self.assertLess(cm.ORDER.index("specialpower"), cm.ORDER.index("object"))

    def test_powers_join_before_objects(self):
        kinds = [b.kind.lower() for b in self.blocks]
        powers = [b.name for b in self.blocks if b.kind.lower() == "specialpower"]
        self.assertEqual(sorted(powers), ["MRLSGroundAttack", "NukeCannonStrike"])
        self.assertLess(max(i for i, k in enumerate(kinds) if k == "specialpower"), kinds.index("object"))

    def test_objects_do_not_name_their_powers(self):
        # 2026-12-19 recon: only their buttons name the powers (Command_MajorNukerFireNuclearStrikeBeacon,
        # Infa_Command_ChinaMRLSGroundAttack), so the plant build passes them as `powers`
        alone = cm.closure(crazy(), chaos(), roots=("Nuke_ChinaInfantryMajorNuker", "Infa_ChinaVehicleMRLS"))
        self.assertEqual([b.name for b in alone if b.kind.lower() == "specialpower"], [])

    def test_object_file_parses(self):
        from tools import cameo_names as cn
        ini = cn.parse_ini([cm.object_ini(self.blocks).decode("latin-1")])
        self.assertEqual(set(ini["SpecialPower"]), {"nukecannonstrike", "mrlsgroundattack"})

    def test_unknown_power_stops(self):
        with self.assertRaises(cm.CrazyMismatch):
            cm.closure(crazy(), chaos(), roots=("Infa_ChinaVehicleMRLS",), powers=("NoSuchPowerXYZ",))


@unittest.skipUnless(HAVE_CRAZY, NEED)
class DropValuesTest(unittest.TestCase):
    ROOTS = ("Nuke_ChinaInfantryMajorNuker", "Infa_ChinaVehiclePropagandaTruck", "AmericaTankSuper",
             "Cook_GLAVehicleCFO", "Cook_GLAVehicleQuadCannon", "Cook_GLAVehicleBattleBus")

    def test_closures_pass_without_placeholder_sounds(self):
        for root in self.ROOTS:
            with self.subTest(root=root):
                blocks = cm.closure(crazy(), chaos(), roots=(root,), fix=_cook_fix(root))
                for b in blocks:
                    for line in b.text.splitlines():
                        code = cm._code(line)
                        if "=" in code and cm._value_kind(code.split("=", 1)[0].strip()) == "audio":
                            self.assertNotIn(code.split("=", 1)[1].strip().lower(), ("nosound", "majornukervoicefear"),
                                             (root, b.name, line))

    def test_other_fields_keep_nosound(self):
        # TurretMoveStart / TurretMoveLoop / Deploy / Undeploy are not walked (no reference check): left as Crazy has them
        name = "Infa_ChinaVehiclePropagandaTruck"
        truck = _obj(cm.closure(crazy(), chaos(), roots=(name,)), name).text.splitlines()
        raw = crazy().blocks[("object", name.lower())].text
        kept = [l for l in raw.splitlines() if re.match(r"^\s*TurretMove(Start|Loop)\s*=\s*NoSound\s*$", cm._code(l))]
        self.assertTrue(kept)
        for line in kept:
            self.assertIn(line, truck)
        self.assertTrue([l for l in truck if l.startswith(cm.DROPPED) and "VoiceCrush" in l])     # a sound field: dropped

    def test_dropped_line_marked(self):
        blocks = cm.closure(crazy(), chaos(), roots=("Nuke_ChinaInfantryMajorNuker",))
        text = _obj(blocks, "Nuke_ChinaInfantryMajorNuker").text
        self.assertRegex(text, r"; \(Crazy super tanks: dropped, defined nowhere\) \w+\s*=\s*MajorNukerVoiceFear")


@unittest.skipUnless(HAVE_CRAZY, NEED)
class OclSwapTest(unittest.TestCase):
    def test_fan_truck_death_effect(self):
        blocks = cm.closure(crazy(), chaos(), roots=("AmericaVehicleFanTruck",))
        truck = _obj(blocks, "AmericaVehicleFanTruck")
        ocl = [cm._code(l).split("=", 1)[1].split() for l in truck.text.splitlines()
               if re.match(r"^\s*OCL\s*=", cm._code(l))]
        self.assertEqual(ocl, [["FINAL", "OCL_AmericaSupplyTruckDeathEffect"]])
        self.assertIn("ocl_americasupplytruckdeatheffect", chaos().ini["ObjectCreationList"])


@unittest.skipUnless(HAVE_CRAZY, NEED)
class SwapPrerequisitesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.buzz = crazy().blocks[("object", "americatankpaladinbuzzsaw")]

    def test_buzzsaw(self):
        got = cm.swap_prerequisites(self.buzz, {"americawarfactory": "AmericaWarFactory AirF_AmericaWarFactory"})
        old, new = self.buzz.text.splitlines(), got.text.splitlines()
        self.assertEqual(len(new), len(old))
        changed = [(a, b) for a, b in zip(old, new) if a != b]
        self.assertEqual(changed, [("    Object = AmericaWarFactory", "    Object = AmericaWarFactory AirF_AmericaWarFactory"),
                                   ("    Science = SCIENCE_PaladinTank",
                                    "; (Heavy Weapons Plant: no promotion needed) Science = SCIENCE_PaladinTank")])

    def test_dedupe_and_unmapped(self):
        got = cm.swap_prerequisites(self.buzz, {"americawarfactory": "A B A"})
        self.assertIn("    Object = A B", got.text.splitlines())
        with self.assertRaises(cm.CrazyMismatch):
            cm.swap_prerequisites(self.buzz, {})

    def test_identity_is_byte_equal(self):
        lord = crazy().blocks[("object", "tank_chinatankubergattling")]
        same = {n.lower(): n for n in _prereq_names(lord)}
        self.assertEqual(sorted(same.values()), ["Tank_ChinaPropagandaCenter", "Tank_ChinaWarFactory"])
        self.assertEqual(cm.swap_prerequisites(lord, same), lord)


@unittest.skipUnless(HAVE_CRAZY, NEED)
class DropUnknownUpgradesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.known = set(chaos().ini["Upgrade"])
        cls.tank = crazy().blocks[("object", "americatanksuper")]
        cls.got = cm.drop_unknown_upgrades(cls.tank, cls.known)

    def test_drone_modules(self):
        t = self.got.text
        self.assertNotIn("ModuleTag_09", t)
        self.assertNotIn("ModuleTag_19", t)
        m08 = re.search(r"(?ms)^\s*Behavior\s*=\s*ObjectCreationUpgrade\s+ModuleTag_08\b.*?^\s*End\b", t).group(0)
        self.assertNotIn("ConflictsWith", m08)
        self.assertRegex(m08, r"TriggeredBy\s*=\s*Upgrade_AmericaBattleDrone")
        self.assertEqual(re.findall(r"(?m)^\s*(UpgradeCameo\d)\s*=", t), ["UpgradeCameo1", "UpgradeCameo3", "UpgradeCameo4"])

    def test_only_deletions(self):
        import difflib
        diff = [d for d in difflib.ndiff(self.tank.text.splitlines(), self.got.text.splitlines()) if d[:1] in "+-"]
        self.assertTrue(diff)
        self.assertEqual([d for d in diff if d[0] == "+"], [])

    def test_upgrade_tokens_known(self):
        for line in self.got.text.splitlines():
            code = cm._code(line).strip()
            if code.split()[:1] and code.split()[0].lower() == "end":
                continue
            for t in re.split(r"[\s=]+", code):
                if t.lower().startswith("upgrade_"):
                    self.assertIn(t.lower(), self.known, line)

    def test_conflicts_trimmed_not_dropped(self):
        b = cm.Block("Object", "PrivX", "Object PrivX\r\n  Behavior = ObjectCreationUpgrade ModuleTag_1\r\n"
                     "    TriggeredBy = Upgrade_A\r\n    ConflictsWith = Upgrade_Gone Upgrade_B\r\n  End\r\nEnd\r\n")
        got = cm.drop_unknown_upgrades(b, {"upgrade_a", "upgrade_b"})
        self.assertIn("    ConflictsWith = Upgrade_B\r\n", got.text)

    def test_known_only_is_byte_equal(self):
        lord = crazy().blocks[("object", "tank_chinatankubergattling")]
        self.assertEqual(cm.drop_unknown_upgrades(lord, self.known), lord)


def _drone_modules(text):
    """[(what it makes, what triggers it, its ConflictsWith names)] of a unit's ObjectCreationUpgrade modules."""
    out = []
    for m in re.finditer(r"(?ms)^\s*Behavior\s*=\s*ObjectCreationUpgrade\s+\S+.*?^\s*End\b", text):
        f = {k.lower(): v for k, v in re.findall(r"(?m)^\s*(\w+)\s*=\s*([^;\r\n]*)", m.group(0)) if k != "Behavior"}
        out.append((f.get("upgradeobject", "").strip(), f.get("triggeredby", "").strip(),
                    f.get("conflictswith", "").strip()))
    return out


@unittest.skipUnless(HAVE_CRAZY, NEED)
class DronePackageTest(unittest.TestCase):
    """Chaos sells one Drone Package (Battle + Scout + Hellfire Drone at Upgrade_AmericaBattleDrone); Crazy's units
    sell the three one at a time. Without this the Scout and Hellfire modules name upgrades Chaos lacks and go."""

    def test_three_drones_at_the_one_upgrade(self):
        for name in ("americatanksuper", "americatankpaladinbuzzsaw", "americavehiclefantruck"):
            got = cm.drone_package(crazy().blocks[("object", name)])
            drones = [d for d in _drone_modules(got.text) if "Drone" in d[0]]
            self.assertEqual(drones, [("OCL_AmericanBattleDrone", "Upgrade_AmericaBattleDrone", ""),
                                      ("OCL_AmericanScoutDrone", "Upgrade_AmericaBattleDrone", ""),
                                      ("OCL_AmericanHellfireDrone", "Upgrade_AmericaBattleDrone", "")], name)

    def test_survives_the_upgrade_drop(self):
        known = set(chaos().ini["Upgrade"])
        tank = crazy().blocks[("object", "americatanksuper")]
        got = cm.drop_unknown_upgrades(cm.drone_package(tank), known)
        self.assertEqual([d[0] for d in _drone_modules(got.text) if "Drone" in d[0]],
                         ["OCL_AmericanBattleDrone", "OCL_AmericanScoutDrone", "OCL_AmericanHellfireDrone"])

    def test_only_those_lines_change(self):
        import difflib
        tank = crazy().blocks[("object", "americatanksuper")]
        got = cm.drone_package(tank)
        diff = [d for d in difflib.ndiff(tank.text.splitlines(), got.text.splitlines()) if d[:1] in "+-"]
        self.assertEqual(sorted(d[2:].split()[0] for d in diff),
                         ["ConflictsWith"] * 3 + ["TriggeredBy"] * 4)       # 2 lines rewritten = 2 gone + 2 new

    def test_other_units_come_back_unchanged(self):
        lord = crazy().blocks[("object", "tank_chinatankubergattling")]
        self.assertEqual(cm.drone_package(lord), lord)

    def test_half_a_package_stops(self):
        tank = crazy().blocks[("object", "americatanksuper")]
        broken = tank._replace(text=tank.text.replace("OCL_AmericanHellfireDrone", "OCL_SomethingElse"))
        with self.assertRaises(cm.CrazyMismatch):
            cm.drone_package(broken)


@unittest.skipUnless(HAVE_CRAZY, NEED)
class DoughballTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bus = crazy().blocks[("object", "cook_glavehiclebattlebus")]
        cls.got = cm.doughball_built_in(cls.bus)

    def test_locomotor(self):
        locos = [cm._code(l).split("=", 1)[1].split() for l in self.got.text.splitlines()
                 if re.match(r"^\s*Locomotor\s*=", cm._code(l))]
        self.assertEqual(locos, [["SET_NORMAL", "CookieCrawlerLocomotorPlus25"]])

    def test_ball_wheel_models(self):
        first = self.got.text.split("Draw = W3DTruckDraw ModuleTag_02")[0]
        self.assertEqual(set(re.findall(r"(?m)^\s*Model\s*=\s*(\S+)", first)),
                         {"UVBttlBusCKU", "UVBttlBusCKU_D", "UVBttlBusCKU_D1", "NONE"})

    def test_upgrade_gone(self):
        self.assertNotIn("cook_upgrade_gladoughballwheels", set(cm._tokens(self.got.text)))
        self.assertNotRegex(self.got.text, r"(?m)^\s*Behavior\s*=\s*(LocomotorSetUpgrade|ModelConditionUpgrade)\b")

    def test_refuses_other_units(self):
        with self.assertRaises(cm.CrazyMismatch):
            cm.doughball_built_in(crazy().blocks[("object", "cook_glavehiclecfo")])


@unittest.skipUnless(HAVE_CRAZY, NEED)
class SetPicturesTest(unittest.TestCase):
    def test_fan_truck(self):
        truck = crazy().blocks[("object", "americavehiclefantruck")]
        got = cm.set_pictures(truck, "PRIVHWP_FanTruck", "PRIVHWP_FanTruck_L").text.splitlines()
        self.assertIn("  SelectPortrait         = PRIVHWP_FanTruck_L", got)
        self.assertIn("  ButtonImage            = PRIVHWP_FanTruck", got)
        doubled = truck._replace(text=truck.text.replace("  ButtonImage", "  ButtonImage = X\r\n  ButtonImage", 1))
        with self.assertRaises(cm.CrazyMismatch):
            cm.set_pictures(doubled, "A", "A_L")


@unittest.skipUnless(HAVE_CRAZY, NEED)
class UnlimitObjectsTest(unittest.TestCase):
    def test_objects_param(self):
        name = "Nuke_ChinaVehicleGattlingNukeLauncher"
        blocks = cm.closure(crazy(), chaos(), roots=(name,))
        gnc = _obj(cm.unlimit(blocks, objects=(name,)), name)
        self.assertEqual([l for l in code_lines(gnc.text) if l.startswith("MaxSimultaneousOfType")], [])
        self.assertIn("; (Crazy super tanks: no build limit) MaxSimultaneousOfType = 1", gnc.text)
        with self.assertRaises(cm.CrazyMismatch):            # it has no HERO tag to remove
            cm.unhero(blocks, objects=(name,))


def _chunk(cid, body, holds=False):
    """One W3D chunk: id, size (high bit = holds chunks), body."""
    return cid.to_bytes(4, "little") + (len(body) | (0x80000000 if holds else 0)).to_bytes(4, "little") + body


class W3dNamesTest(unittest.TestCase):
    def test_texture_name_with_space(self):
        # the C.F.O.'s top disc names "Cookie Texture.tga": a scan that splits at spaces read "texture.tga" instead
        name = _chunk(0x32, b"Cookie Texture.tga\0")
        mesh = _chunk(0x00, _chunk(0x30, _chunk(0x31, name, holds=True), holds=True), holds=True)
        got = cm.w3d_names(mesh + _chunk(0x101, b"\0\0\0\0UVCFO\0"))
        self.assertIn("cookie texture.tga", got)
        self.assertNotIn("texture.tga", got)
        self.assertIn("uvcfo", got)                                    # names outside texture chunks still found

    def test_chunk_past_its_parent_stops(self):
        bad = _chunk(0x00, _chunk(0x32, b"a.tga\0"), holds=True)[:-2]
        with self.assertRaises(cm.CrazyMismatch):
            cm.w3d_names(bad)


@unittest.skipUnless(HAVE_CRAZY, NEED)
class CfoTextureTest(unittest.TestCase):
    def test_cfo_assets(self):
        root = "Cook_GLAVehicleCFO"
        blocks = cm.closure(crazy(), chaos(), roots=(root,), fix=_cook_fix(root))
        have = cm.game_paths(chaos())
        files = cm.assets(crazy(), blocks, have)                       # its model names Cookie Texture.tga
        self.assertIn("art\\textures\\cookie texture.tga", {p.lower() for p in files})
        self.assertFalse(hasattr(cm, "ALLOWED_MISSING"))               # no file may be missing any more
        sheet = cm.Block("MappedImage", "PrivPic", "MappedImage PrivPic\r\n  Texture = NoSuchSheetXYZ.tga\r\nEnd\r\n")
        with self.assertRaises(cm.CrazyMismatch) as e:
            cm.assets(crazy(), blocks, have, pictures=[sheet])
        self.assertIn("nosuchsheetxyz.tga", str(e.exception))
