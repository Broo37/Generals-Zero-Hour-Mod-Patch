"""Heavy Weapons Plant missile look (docs/superpowers/specs/2026-12-21-heavy-weapons-plant-missile-design.md, plan
docs/superpowers/plans/2026-12-21-heavy-weapons-plant-missile.md): the V4's missile, renamed, 2.3x, nose-up in the
China War Factory's hall roof, read against the installed Chaos v49."""
import os
import re
import struct
import unittest

import numpy as np

from tests.paths import CHAOS_INI_GIB, GAME_DIR, HAVE_CHAOS_INI, HAVE_CRAZY
from tools import cameo_names as cn
from tools import crazy_mod
from tools import w3d_render as wr

CHAOS_DIR = os.path.dirname(CHAOS_INI_GIB)
SUBS = ("BOX04", "BOX03", "BOX02", "BOX01", "HOUSECOLOR04", "WEAPONA01")
_CHAOS = []


def _chaos():
    if not _CHAOS:
        _CHAOS.append(cn.Chaos(CHAOS_DIR, GAME_DIR))
    return _CHAOS[0]


class _Reader:
    """w3d_render's file reader over one model: `data` for Art\\W3D\\<name>.w3d (case-blind)."""

    def __init__(self, name, data):
        self.key, self.data = f"art\\w3d\\{name.lower()}.w3d", data

    def read(self, path):
        return self.data if path.lower() == self.key else None


def _parts(data, name="PRIVHWMSL"):
    return wr.load_model(_Reader(name, data), name)


def _cstr(raw):
    return raw.split(b"\0")[0].decode("latin-1")


def _walk(data, off=0, end=None):
    """(id, body, size) of every chunk, depth first."""
    for cid, body, size, holds in wr.chunks(data, off, end):
        yield cid, body, size
        if holds:
            yield from _walk(data, body, body + size)


def _pivots(data):
    """[(name, parent, translation, quaternion)] of the model's hierarchy."""
    out = []
    for cid, body, size in _walk(data):
        if cid == 0x102:
            for p in range(body, body + size - size % 60, 60):
                name, parent = _cstr(data[p:p + 16]), struct.unpack_from("<i", data, p + 16)[0]
                out.append((name, parent, struct.unpack_from("<3f", data, p + 20),
                            struct.unpack_from("<4f", data, p + 44)))
    return out


def _mesh_headers(data):
    """{mesh name: (container, min, max, sphere centre, sphere radius)}."""
    out = {}
    for cid, body, size in _walk(data):
        if cid == 0x1F:
            out[_cstr(data[body + 8:body + 24])] = (
                _cstr(data[body + 24:body + 40]), struct.unpack_from("<3f", data, body + 76),
                struct.unpack_from("<3f", data, body + 88), struct.unpack_from("<3f", data, body + 100),
                struct.unpack_from("<f", data, body + 112)[0])
    return out


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos v49 not found")
class ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import hwp_missile
        cls.m = hwp_missile
        cls.chaos = _chaos()
        cls.src = hwp_missile.chaos_source(cls.chaos)
        cls.out = hwp_missile.missile_model(cls.src)

    def test_source_layout(self):
        # Chaos's V4 missile as the build expects it: 15 names + 2 in the animation chunk
        self.assertEqual(len(self.src), 18091)
        self.assertEqual(len(re.findall(rb"(?i)avtmhwk_m", self.src)), 17)
        self.assertEqual(len(_pivots(self.src)), 7)
        self.assertEqual(sorted(_mesh_headers(self.src)), sorted(SUBS))

    def test_names(self):
        self.assertEqual(re.findall(rb"(?i)avtmhwk", self.out), [])
        self.assertEqual(len(re.findall(rb"PRIVHWMSL", self.out)), 15)
        hier = [_cstr(self.out[b + 4:b + 20]) for c, b, _s in _walk(self.out) if c == 0x101]
        hlod = [(_cstr(self.out[b + 8:b + 24]), _cstr(self.out[b + 24:b + 40]))
                for c, b, _s in _walk(self.out) if c == 0x701]
        subs = [_cstr(self.out[b + 4:b + 36]) for c, b, _s in _walk(self.out) if c == 0x704]
        self.assertEqual(hier, ["PRIVHWMSL"])
        self.assertEqual(hlod, [("PRIVHWMSL", "PRIVHWMSL")])
        self.assertEqual({h[0] for h in _mesh_headers(self.out).values()}, {"PRIVHWMSL"})
        self.assertEqual(subs, ["PRIVHWMSL." + s for s in SUBS])

    def test_no_animation(self):
        self.assertNotIn(0x200, [c for c, *_ in wr.chunks(self.out)])
        self.assertEqual(len(self.out), 18091 - 2060)

    def test_stands_in_the_bay(self):
        v = np.vstack([p.verts for p in _parts(self.out)])
        lo, hi = v.min(0), v.max(0)
        self.assertAlmostEqual((lo[0] + hi[0]) / 2, -4.0, delta=0.05)
        self.assertAlmostEqual((lo[1] + hi[1]) / 2, -27.0, delta=0.05)
        self.assertAlmostEqual(lo[2], 28.0, delta=0.05)
        self.assertAlmostEqual(hi[2], 28.0 + 2.3 * 27.68, delta=0.1)        # nose up: the long axis is z
        self.assertLess(max(hi[0] - lo[0], hi[1] - lo[1]), 2.3 * 4.4 + 0.1)

    def test_same_shape_turned(self):
        # every drawn vertex = the V4 missile's, x 2.3, turned nose-up (+X -> +Z), then moved by one offset: a
        # wrong quaternion order would bend the fins (the BOX pivots are turned about Z)
        turn = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float)
        old, new = _parts(self.src, "AVTmhwk_M"), _parts(self.out)
        self.assertEqual([p.mesh.key.split(".")[1] for p in old], [p.mesh.key.split(".")[1] for p in new])
        moved = [(p.verts * 2.3) @ turn.T for p in old]
        offset = new[0].verts[0] - moved[0][0]
        for a, b in zip(moved, new):
            np.testing.assert_allclose(b.verts, a + offset, atol=1e-3, err_msg=b.mesh.key)

    def test_root_pivot_untouched(self):
        # the engine ignores pivot 0's own transform (htree.cpp HTreeClass::Base_Update: Pivot[0].Transform = root),
        # so the turn and the move must not be put there
        name, parent, t, q = _pivots(self.out)[0]
        self.assertEqual((name, parent), ("ROOTTRANSFORM", -1))
        self.assertEqual(tuple(round(x, 6) for x in t), (0.0, 0.0, 0.0))
        self.assertEqual(tuple(round(abs(x), 6) for x in q), (0.0, 0.0, 0.0, 1.0))

    def test_mesh_bounds_scaled(self):
        old, new = _mesh_headers(self.src), _mesh_headers(self.out)
        self.assertEqual(sorted(old), sorted(new))
        for mesh in old:
            for a, b in zip(old[mesh][1:4], new[mesh][1:4]):
                np.testing.assert_allclose(b, np.array(a) * 2.3, atol=1e-4, err_msg=mesh)
            self.assertAlmostEqual(new[mesh][4], old[mesh][4] * 2.3, places=4, msg=mesh)

    def test_texture_is_the_games(self):
        names = {_cstr(self.out[b:b + s]).lower() for c, b, s in _walk(self.out) if c == 0x32}
        # the missile's skin and the team colour stripe's texture (its HOUSECOLOR04 mesh), both the game's own
        self.assertEqual(names, {"avtomahawk_m.tga", "housecolor2.tga"})
        have = {p.rsplit("\\", 1)[-1] for p in crazy_mod.game_paths(self.chaos)}
        for name in names:
            stem = name.rsplit(".", 1)[0]
            self.assertTrue({stem + ".tga", stem + ".dds"} & have, name)

    def test_refuses_other_sources(self):
        for bad in (self.src + b"\0", self.out, self.src.replace(b"AVTMHWK_M.BOX04", b"AVTMHWK_X.BOX04", 1)):
            with self.assertRaises(self.m.MissileMismatch):
                self.m.missile_model(bad)


# ---------------------------------------------------------------- the missile on the China plants (plan Task 2)
def _without_typhoon(path, text):
    """(the built file's text without the Typhoon Truck's additions, how many were taken out): its 2 blocks in the
    Object file, slot 4 on the 5 USA plant lists, its button, its 2 picture names (2026-12-24; what they hold:
    tests/test_hwp_every_general test_typhoon_truck, tests/test_crazy_mod TyphoonTruckTest). Other files: (text, 0)."""
    from tools import heavy_weapons_plant as hwp
    block = r"\r\n%s[ \t]+%s\r\n(?:[ \t]+[^\r\n]*\r\n)*End\r\n"             # with the blank line above it
    if path == crazy_mod.OBJECT_INI:
        n = 0
        for b in crazy_mod.split_blocks(text):
            if b.name in (crazy_mod.TYPHOON, crazy_mod.TYPHOON_GUN):
                assert text.count("\r\n" + b.text) == 1, b.name
                text, n = text.replace("\r\n" + b.text, ""), n + 1
        return text, n
    pattern = {hwp.COMMAND_SET_INI: r"[ \t]+4 = PRIV_Command_ConstructTyphoonTruck\r\n|"      # + its own button list
                                    + block % ("CommandSet", "PRIV_HWP_TyphoonTruckCommandSet"),
               hwp.COMMAND_BUTTON_INI: block % ("CommandButton",                 # + its two mode buttons (2026-12-27)
                                                 "PRIV_Command_(?:ConstructTyphoonTruck|Typhoon(?:Arc|Lift)Mode)"),
               hwp.IMAGES_INI: block % ("MappedImage", "PRIVHWP_Typhoon(?:Truck(?:_L)?|Arc|Lift)")}.get(path)
    return re.subn(pattern, "", text) if pattern else (text, 0)


# + the Super Tank's and the Buzzsaw Paladin's own pictures (2026-12-27; they showed Chaos's Paladin picture before)
TYPHOON_SHEETS = {"Art\\Textures\\PRIVHWP_%s.tga" % n for n in ("TyphoonTruck", "TyphoonArc", "TyphoonLift",
                                                                  "Battletank", "BuzzsawPaladin")}
TYPHOON_ADDED = {"Data\\INI\\Object\\PRIVCrazyTanks.ini": 2, "Data\\INI\\CommandSet.ini": 6,
                 "Data\\INI\\CommandButton.ini": 3,
                 "Data\\INI\\MappedImages\\TextureSize_512\\PRIVHeavyWeaponsPlant.ini": 4}


TANK_PICTURES = 4         # the Super Tank's and the Buzzsaw Paladin's picture and portrait names


def _without_tank_pictures(text):
    """(a picture-names file's text without the Super Tank's and Buzzsaw Paladin's 4 names, how many went): copies
    of Chaos's Paladin picture in the builds before, drawings of ours on their own sheets since 2026-12-27 (what
    they hold: tests/test_hwp_every_general)."""
    return re.subn(r"\r\nMappedImage[ \t]+PRIVHWP_(?:Battletank|BuzzsawPaladin)(?:_L)?\r\n(?:[ \t]+[^\r\n]*\r\n)*End\r\n",
                   "", text)


DRONES_ADDED = 6          # a Scout and a Hellfire Drone module on the Super Tank, Buzzsaw Paladin and Fan Truck


def _without_drone_package(text):
    """(the built Object file's text without the Scout and Hellfire Drone modules the Drone Package brought back,
    how many were taken out): since 2026-12-24 crazy_mod.drone_package keeps them, triggered by the Battle Drone
    upgrade; the builds before had dropped them with their unknown upgrades (what the three modules hold:
    tests/test_crazy_mod, tests/test_heavy_weapons_plant). Only a module of exactly these three lines goes."""
    module = (r"[ \t]+Behavior[ \t]*=[ \t]*ObjectCreationUpgrade[ \t]+\S+\r\n"
              r"[ \t]+UpgradeObject[ \t]*=[ \t]*OCL_American(?:Scout|Hellfire)Drone\r\n"
              r"[ \t]+TriggeredBy[ \t]*=[ \t]*%s\r\n"
              r"[ \t]+End[^\r\n]*\r\n" % re.escape(crazy_mod.DRONE_UPGRADE))
    return re.subn(module, "", text)


def _fan_boosted(text):
    """An installed build's Object file text with each block crazy_mod.boost_fan_truck changes swapped for its boosted
    text (the Fan Truck boost, 2026-12-22)."""
    old = crazy_mod.split_blocks(text)
    for a, b in zip(old, crazy_mod.boost_fan_truck(old)):
        if a.text != b.text:
            assert text.count(a.text) == 1, a.name
            text = text.replace(a.text, b.text)
    return text


BEFORE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dist", "backup",
                      "2026-12-21-hwp-before-missile", "!!ChaosHeavyWeaponsPlant.gib")
CONSTRUCTION = {"AWAITING_CONSTRUCTION", "PARTIALLY_CONSTRUCTED", "ACTIVELY_BEING_CONSTRUCTED"}


def _states(text):
    """[(flags, model)] of the Draw module(s) in `text`, in order: DefaultConditionState has no flags."""
    out, flags = [], None
    for line in text.splitlines():
        s = line.split(";", 1)[0].strip()
        if s == "DefaultConditionState":
            flags = frozenset()
        elif re.match(r"ConditionState\s*=", s):
            flags = frozenset(s.split("=", 1)[1].split())
        elif re.match(r"Model\s*=", s) and flags is not None:
            out.append((flags, s.split("=", 1)[1].split()[0]))
            flags = None
    return out


def _best(states, bits):
    """The model EA's SparseMatchFinder::findBestInfoSlow picks for condition flags `bits`: the most matching flags,
    then the fewest flags the state has that `bits` hasn't."""
    best, yes_best, extra_best = None, 0, 999
    for flags, model in states:
        yes, extra = len(bits & flags), len(flags - bits)
        if yes > yes_best or (yes >= yes_best and extra < extra_best):
            best, yes_best, extra_best = model, yes, extra
    return best


def _chaos_text(path):
    from tools import bigfile
    return bigfile.read_file(*_chaos().ini_files[path.lower()]).decode("latin-1")


def _first_draw(block_lines):
    """The text of an Object's first Draw module (to its End at the module's depth)."""
    out, on = [], False
    for line in block_lines:
        s = line.split(";", 1)[0].strip()
        if re.match(r"Draw\s*=", s):
            if on:
                break
            on = True
        elif on and re.match(r"(Body|Behavior|ClientUpdate)\s*=", s):
            break
        if on:
            out.append(line)
    return "\n".join(out)


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos v49 not found")
class DrawTextTests(unittest.TestCase):
    def setUp(self):
        from tools import hwp_missile
        self.m = hwp_missile

    def test_add_draw_goes_before_the_final_end(self):
        text = "Object X\r\n  KindOf = STRUCTURE\r\nEnd\r\n"
        self.assertEqual(self.m.add_draw(text),
                         "Object X\r\n  KindOf = STRUCTURE\r\n" + self.m.draw_block("\r\n") + "End\r\n")
        self.assertEqual(self.m.add_draw(text.replace("\r\n", "\n")),
                         "Object X\n  KindOf = STRUCTURE\n" + self.m.draw_block("\n") + "End\n")

    def test_add_draw_refuses(self):
        for bad in ("Object X\r\n  KindOf = STRUCTURE\r\n",
                    self.m.add_draw("Object X\r\nEnd\r\n")):
            with self.assertRaises(self.m.MissileMismatch):
                self.m.add_draw(bad)

    def test_check_body(self):
        # final review 2026-12-21: SPOT and BOTTOM were measured on NBWarFact; a Chaos update giving a China factory
        # another body must stop the build, not float the missile
        text = _chaos_text("Data\\INI\\Object\\China\\Tank\\Buildings\\WarFactory.ini")
        self.assertEqual(self.m.BODY_MODEL, "NBWarFact")
        self.assertIsNone(self.m.check_body(text))
        first = re.search(r"(?m)^\s*Model\s*=\s*NBWarFact\s*$", text)
        other = text[:first.start()] + text[first.start():first.end()].replace("NBWarFact", "NBOther") + \
            text[first.end():]
        for bad in (other, "Object X\r\n  KindOf = STRUCTURE\r\nEnd\r\n"):
            with self.assertRaises(self.m.MissileMismatch):
                self.m.check_body(bad)

    def test_draw_block_text(self):
        self.assertEqual(self.m.MODULE_TAG, "ModuleTag_PRIVHWPMissile")
        self.assertEqual(self.m.draw_block("\n").splitlines(), [
            "  Draw = W3DModelDraw ModuleTag_PRIVHWPMissile",
            "    OkToChangeModelColor = Yes",
            "    DefaultConditionState",
            "      Model = PRIVHWMSL",
            "    End",
            "    ConditionState = AWAITING_CONSTRUCTION PARTIALLY_CONSTRUCTED ACTIVELY_BEING_CONSTRUCTED",
            "      Model = NONE",
            "    End",
            "    ConditionState = SOLD",
            "      Model = NONE",
            "    End",
            "    ConditionState = RUBBLE",
            "      Model = NONE",
            "    End",
            "    ConditionState = POST_COLLAPSE",
            "      Model = NONE",
            "    End",
            "  End"])

    def test_best_match_states(self):
        # no build-up, sold or rubble state shows the missile; damaged, snow and night ones do (Review Focus 1-2)
        missile = _states(self.m.draw_block("\n"))
        factory = _first_draw(_chaos().ini["Object"]["tank_chinawarfactory"]["lines"])
        sets = {flags for flags, _model in _states(factory)}
        self.assertGreater(len(sets), 15)                                   # Chaos's 16 + 3 build-up states
        # final review 2026-12-21: when the collapse ends, StructureCollapseUpdate clears RUBBLE and sets POST_COLLAPSE
        # for the few frames before the object goes: the missile flashed back at full height then
        sets |= {frozenset({"SOLD"}), frozenset({"SOLD", "SNOW"}), frozenset({"RUBBLE", "NIGHT"}),
                 frozenset({"PARTIALLY_CONSTRUCTED", "ACTIVELY_BEING_CONSTRUCTED"}),       # selling: it sinks
                 frozenset({"POST_COLLAPSE"}), frozenset({"POST_COLLAPSE", "REALLYDAMAGED", "SNOW"}),
                 frozenset({"DAMAGED"}), frozenset({"REALLYDAMAGED"}), frozenset()}
        for bits in sets:
            hidden = bool(bits & (CONSTRUCTION | {"SOLD", "RUBBLE", "POST_COLLAPSE"}))
            self.assertEqual(_best(missile, bits), "NONE" if hidden else "PRIVHWMSL", sorted(bits))


@unittest.skipUnless(HAVE_CHAOS_INI and HAVE_CRAZY, "Chaos v49 or Crazy Mod sources not found")
class PlantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import heavy_weapons_plant as hwp
        from tools import hwp_missile
        cls.hwp, cls.m = hwp, hwp_missile
        cls.chaos = _chaos()
        cls.files = hwp.build_files(cls.chaos)

    def _text(self, path):
        return self.files[path].decode("latin-1")

    def test_missile_plants_are_the_china_ones(self):
        self.assertEqual(self.hwp.MISSILE_PLANTS, tuple(p.key for p in self.hwp.PLANTS if p.side == "China"))
        self.assertEqual(self.hwp.MISSILE_PLANTS, ("Tank", "China", "Infa", "Nuke"))

    def test_china_plants_carry_the_module(self):
        for p in self.hwp.PLANTS:
            text = self._text(self.hwp.plant_ini(p))
            n = text.count(self.m.draw_block("\r\n")) + text.count(self.m.draw_block("\n"))
            self.assertEqual(n, 1 if p.key in self.hwp.MISSILE_PLANTS else 0, p.key)
            self.assertEqual(text.count(self.m.MODULE_TAG), n, p.key)
            def draws(lines):
                return [ln for ln in lines if re.match(r"\s*Draw\s*=\s*W3DModelDraw\b", ln)]
            ours = draws(cn.parse_ini([text])["Object"][p.object.lower()]["lines"])
            chaos = draws(self.chaos.ini["Object"][p.factory.lower()]["lines"])      # Chaos's factory has several
            # + the missile on the China plants, + the parked vehicle on the USA / GLA ones, - the crane on the USA
            # ones (tests/test_hwp_parked)
            self.assertEqual(len(ours), len(chaos) + (1 if p.key in self.hwp.MISSILE_PLANTS else 0) +
                             (1 if p.key in self.hwp.PARKED_PLANTS else 0) - (1 if p.side == "USA" else 0), p.key)

    def test_china_plant_with_another_body_stops(self):
        text = re.sub(r"(?m)^(\s*Model\s*=\s*)NBWarFact(?=[ \t]*\r?$)", r"\1NBOther",
                      _chaos_text(self.hwp.WAR_FACTORY_INI), count=1)
        self.assertIn("NBOther", text)
        with self.assertRaises(self.m.MissileMismatch):
            self.hwp.plant_object(text, self.hwp.KWAI)

    def test_model_shipped_flying_missile_not(self):
        self.assertEqual(self.files[self.m.MODEL_PATH], self.m.missile_model(self.m.chaos_source(self.chaos)))
        self.assertFalse([k for k in self.files if k.lower().endswith("avtmhwk_m.w3d")])

    def test_against_the_build_before(self):
        if not os.path.exists(BEFORE):
            self.skipTest("the build before the missile not found")
        from tools import bigfile
        from tools import hwp_parked
        old = {name: bigfile.read_file(BEFORE, name) for name, _o, _s in bigfile.read_entries(BEFORE)}
        # + the USA / GLA plants' parked vehicles since 2026-12-22 (their models and modules: tests/test_hwp_parked)
        parked = {p.path for p in hwp_parked.PARKED.values()}
        # + the Typhoon Truck since 2026-12-24 (its picture sheet; _without_typhoon takes its lines out below)
        self.assertEqual(set(self.files), set(old) | {self.m.MODEL_PATH} | parked | TYPHOON_SHEETS)
        self.assertEqual({p: _without_typhoon(p, self._text(p))[1] for p in TYPHOON_ADDED}, TYPHOON_ADDED)
        china = {self.hwp.plant_ini(p) for p in self.hwp.PLANTS if p.key in self.hwp.MISSILE_PLANTS}
        others = {self.hwp.plant_ini(p): hwp_parked.PARKED[p.side] for p in self.hwp.PLANTS
                  if p.key in self.hwp.PARKED_PLANTS}
        self.assertEqual(len(china), 4)
        for path, data in old.items():
            if path in china:
                new = self._text(path)
                for eol in ("\r\n", "\n"):
                    new = new.replace(self.m.draw_block(eol), "")
                self.assertEqual(new, data.decode("latin-1"), path)
                self.assertNotEqual(self.files[path], data, path)
            elif path in others:
                self.assertEqual(self._text(path), hwp_parked.on_plant(others[path], data.decode("latin-1")), path)
            elif path == crazy_mod.OBJECT_INI:
                # + the Fan Truck boost since 2026-12-22 (tests/test_crazy_mod FanTruckBoostTest)
                # + the Drone Package since 2026-12-24 (the Typhoon Truck's two go with its block)
                new, drones = _without_drone_package(_without_typhoon(path, self._text(path))[0])
                self.assertEqual(drones, DRONES_ADDED)
                self.assertEqual(new, _fan_boosted(data.decode("latin-1")), path)
                self.assertNotEqual(self.files[path], data, path)
            elif path == self.hwp.IMAGES_INI:
                new, old_text = (_without_tank_pictures(t) for t in (_without_typhoon(path, self._text(path))[0],
                                                                     data.decode("latin-1")))
                self.assertEqual((new[1], old_text[1]), (TANK_PICTURES, TANK_PICTURES))
                self.assertEqual(new[0], old_text[0], path)
            elif path in TYPHOON_ADDED:
                self.assertEqual(_without_typhoon(path, self._text(path))[0], data.decode("latin-1"), path)
            else:
                self.assertEqual(self.files[path], data, path)


if __name__ == "__main__":
    unittest.main()
