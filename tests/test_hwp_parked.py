"""Heavy Weapons Plant parked vehicles (docs/superpowers/specs/2026-12-22-heavy-weapons-plant-parked-design.md, plan
docs/superpowers/plans/2026-12-22-heavy-weapons-plant-parked.md): the USA plants' Fan Truck (Crazy Mod's, 1.4x, on the
War Factory's crane pad) and the GLA plants' SCUD Launcher (the game's, under the Arms Dealer's shed), read against the
installed Chaos v49 and Crazy Mod."""
import math
import os
import re
import unittest

import numpy as np

from tests.paths import HAVE_CHAOS_INI, HAVE_CRAZY
from tests.test_hwp_missile import (CONSTRUCTION, DRONES_ADDED, TYPHOON_ADDED, TYPHOON_SHEETS, _best, _chaos,
                                    _chaos_text, _cstr, _fan_boosted, _first_draw, _without_drone_package, _without_tank_pictures, TANK_PICTURES,
                                    _without_typhoon,
                                    _mesh_headers, _pivots, _Reader, _states, _walk)
from tools import cameo_names as cn
from tools import crazy_mod
from tools import w3d_render as wr

# the factory's lot (its model's ground plan) and the lane new units take out of the door (UnitCreatePoint ->
# NaturalRallyPoint, about 10 to each side): the parked vehicle stays on the lot and off the lane
LOT = {"USA": ((-47.0, 66.0), (-64.0, 58.0)), "GLA": ((-40.0, 40.0), (-54.0, 57.0))}
LANE_Y = {"USA": -30.0, "GLA": -15.0}
LANE_HALF = 10.0


def _names(data, old):
    """[name field text] of every name field (NAME_FIELDS) holding `old`, any case."""
    from tools import hwp_parked
    out = []
    for cid, body, _size in _walk(data):
        for fid, off, n in hwp_parked.NAME_FIELDS:
            if cid == fid and re.search(b"(?i)" + old.encode(), data[body + off:body + off + n]):
                out.append(_cstr(data[body + off:body + off + n]))
    return out


def _without_textures(data):
    """`data` with every texture chunk (0x30, names included) blanked out."""
    out = bytearray(data)
    for cid, body, size in _walk(data):
        if cid == 0x30:
            out[body:body + size] = bytes(size)
    return bytes(out)


def _textures(data):
    return {_cstr(data[b:b + s]).lower() for c, b, s in _walk(data) if c == 0x32}


def _z_turn(deg):
    a = math.radians(deg)
    return np.array([[math.cos(a), -math.sin(a), 0.0], [math.sin(a), math.cos(a), 0.0], [0.0, 0.0, 1.0]])


def _surface_z(parts, x, y):
    """The heights at which the parts' triangles cross the vertical line through (x, y)."""
    out = []
    for q in parts:
        a, b, c = (q.verts[q.mesh.tris[:, i]] for i in range(3))
        d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
        ok = np.abs(d) > 1e-9
        d = np.where(ok, d, 1.0)
        l1 = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / d
        l2 = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / d
        l3 = 1 - l1 - l2
        hit = ok & (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
        out += list((l1 * a[:, 2] + l2 * b[:, 2] + l3 * c[:, 2])[hit])
    return out


def _spans(text):
    """[(first, last)] line indexes of each Draw = W3DModelDraw module, found by indentation (its End is the first later
    line with the Draw line's own indentation): a second way of finding them, beside the build's."""
    lines = text.splitlines()
    out = []
    for i, line in enumerate(lines):
        m = re.match(r"(\s*)Draw\s*=\s*W3DModelDraw\b", line)
        if m:
            end = next(j for j in range(i + 1, len(lines)) if lines[j].rstrip() == m.group(1) + "End")
            out.append((i, end))
    return out


@unittest.skipUnless(HAVE_CHAOS_INI and HAVE_CRAZY, "Chaos v49 or Crazy Mod sources not found")
class ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import heavy_weapons_plant as hwp
        from tools import hwp_parked
        cls.m = hwp_parked
        crazy = hwp._crazy()
        cls.src = {side: hwp_parked.source(p, _chaos(), crazy) for side, p in hwp_parked.PARKED.items()}
        cls.out = {side: hwp_parked.parked_model(p, cls.src[side]) for side, p in hwp_parked.PARKED.items()}

    def _each(self):
        for side, p in self.m.PARKED.items():
            with self.subTest(side):
                yield side, p, self.src[side], self.out[side]

    def test_the_users_picks(self):
        # option B and E of previews/heavy-weapons-plant-usa-gla-final.png (2026-12-22)
        fan, scud = self.m.PARKED["USA"], self.m.PARKED["GLA"]
        self.assertEqual((fan.source, fan.model, fan.path, fan.scale, fan.turn, fan.spot, fan.bottom, fan.body),
                         ("Art\\W3D\\AVFanTruck.w3d", "PRIVHWFANT", "Art\\W3D\\PRIVHWFANT.w3d", 1.4, -90.0, (36.0, 24.2),
                          0.8, "ABWarFact"))
        # the SCUD's bottom: the Arms Dealer's floor (0.63) + a hair, since the final review (2026-12-22)
        self.assertEqual((scud.source, scud.model, scud.path, scud.scale, scud.turn, scud.spot, scud.bottom,
                          scud.body),
                         ("Art\\W3D\\UVScudLchr.w3d", "PRIVHWSCUD", "Art\\W3D\\PRIVHWSCUD.w3d", 1.0, 90.0, (29.6, 27.2),
                          0.65, "UBArmDeal"))
        self.assertTrue(fan.from_crazy)
        self.assertFalse(scud.from_crazy)

    def test_source_layout(self):
        for _side, p, src, _out in self._each():
            self.assertEqual(len(src), p.source_size)
            self.assertEqual(len(_pivots(src)), p.pivots)
            self.assertEqual(len(_mesh_headers(src)), p.meshes)
            self.assertEqual([c for c, *_ in wr.chunks(src)].count(0x200), p.animations)
            self.assertEqual(len(_names(src, p.old_name)), p.name_count)
        self.assertEqual([(p.source_size, p.pivots, p.meshes, p.animations, p.name_count)
                          for p in self.m.PARKED.values()], [(49937, 18, 12, 1, 27), (137220, 49, 26, 0, 55)])

    def test_names(self):
        for _side, p, _src, out in self._each():
            self.assertEqual(re.findall(b"(?i)" + p.old_name.encode(), _without_textures(out)), [])
            hier = [_cstr(out[b + 4:b + 20]) for c, b, _s in _walk(out) if c == 0x101]
            hlod = [(_cstr(out[b + 8:b + 24]), _cstr(out[b + 24:b + 40])) for c, b, _s in _walk(out) if c == 0x701]
            subs = [_cstr(out[b + 4:b + 36]) for c, b, _s in _walk(out) if c == 0x704]
            self.assertEqual(hier, [p.model])
            self.assertEqual(hlod, [(p.model, p.model)])
            self.assertEqual({h[0] for h in _mesh_headers(out).values()}, {p.model})
            self.assertEqual(len(subs), p.meshes)
            self.assertTrue(all(s.startswith(p.model + ".") for s in subs), subs)
            self.assertEqual(len(_names(out, p.model)), p.name_count)

    def test_textures_kept(self):
        # the SCUD's skin is named after the model: a blind rename would leave it pink
        for _side, _p, src, out in self._each():
            self.assertEqual(_textures(out), _textures(src))
        self.assertIn("uvscudlchr.tga", _textures(self.out["GLA"]))

    def test_no_animation(self):
        for _side, _p, src, out in self._each():
            self.assertNotIn(0x200, [c for c, *_ in wr.chunks(out)])
            anim = sum(s + 8 for c, _b, s, _h in wr.chunks(src) if c == 0x200)
            self.assertEqual(len(out), len(src) - anim)
        self.assertGreater(len(self.src["USA"]) - len(self.out["USA"]), 0)         # the Fan Truck's fan spin

    def test_spot(self):
        for _side, p, _src, out in self._each():
            parts = self.m.shown_parts(p, out)
            self.assertFalse([q.mesh.key for q in parts if "HEADLIGHT" in q.mesh.key])
            v = np.vstack([q.verts for q in parts])
            lo, hi = v.min(0), v.max(0)
            self.assertAlmostEqual((lo[0] + hi[0]) / 2, p.spot[0], delta=0.05)
            self.assertAlmostEqual((lo[1] + hi[1]) / 2, p.spot[1], delta=0.05)
            self.assertAlmostEqual(lo[2], p.bottom, delta=0.05)

    def test_same_shape_turned(self):
        # every vertex = the source's x scale, turned about the up axis, moved by one offset
        for _side, p, src, out in self._each():
            old = wr.load_model(_Reader(p.source.rsplit("\\", 1)[1][:-4], src), p.source.rsplit("\\", 1)[1][:-4])
            new = wr.load_model(_Reader(p.model, out), p.model)
            self.assertEqual([q.mesh.key.split(".")[1] for q in old], [q.mesh.key.split(".")[1] for q in new])
            moved = [(q.verts * p.scale) @ _z_turn(p.turn).T for q in old]
            offset = new[0].verts[0] - moved[0][0]
            for a, b in zip(moved, new):
                np.testing.assert_allclose(b.verts, a + offset, atol=1e-3, err_msg=b.mesh.key)

    def test_root_pivot_untouched(self):
        # the engine ignores pivot 0's own transform (htree.cpp HTreeClass::Base_Update): no turn or move there
        for _side, _p, src, out in self._each():
            self.assertEqual(_pivots(out)[0], _pivots(src)[0])
            self.assertEqual(_pivots(out)[0][:2], ("ROOTTRANSFORM", -1))

    def test_mesh_bounds_scaled(self):
        for _side, p, src, out in self._each():
            old, new = _mesh_headers(src), _mesh_headers(out)
            self.assertEqual(sorted(old), sorted(new))
            for mesh in old:
                for a, b in zip(old[mesh][1:4], new[mesh][1:4]):
                    np.testing.assert_allclose(b, np.array(a) * p.scale, atol=1e-4, err_msg=mesh)
                self.assertAlmostEqual(new[mesh][4], old[mesh][4] * p.scale, places=4, msg=mesh)

    def test_on_the_lot_off_the_exit_path(self):
        for side, p, _src, out in self._each():
            v = np.vstack([q.verts for q in self.m.shown_parts(p, out)])
            (x0, x1), (y0, y1) = LOT[side]
            self.assertTrue(x0 <= v[:, 0].min() and v[:, 0].max() <= x1, (v[:, 0].min(), v[:, 0].max()))
            self.assertTrue(y0 <= v[:, 1].min() and v[:, 1].max() <= y1, (v[:, 1].min(), v[:, 1].max()))
            self.assertGreater(v[:, 1].min(), LANE_Y[side] + LANE_HALF)        # both sit on the lane's +Y side

    def test_wheels_on_the_floor(self):
        # final review 2026-12-22: the SCUD's wheels were sunk 0.63 into the Arms Dealer's floor. Every tire's lowest
        # point sits on the factory body's highest surface under it (roofs left out), or at most 0.15 above it (not
        # visible: the Fan Truck's tire over the bare crane pad is 0.1 up)
        files = wr.ArtFiles.for_chaos(_chaos())
        for _side, p, _src, out in self._each():
            body = wr.load_model(files, p.body)
            tires = [q for q in self.m.shown_parts(p, out) if q.mesh.key.split(".")[1].startswith("TIRE")]
            self.assertGreaterEqual(len(tires), 6)
            for q in tires:
                low = q.verts[:, 2].min()
                x, y = q.verts[q.verts[:, 2] < low + 0.3][:, :2].mean(0)
                under = [z for z in _surface_z(body, x, y) if z <= low + 2.0]
                self.assertTrue(under, q.mesh.key)
                self.assertGreaterEqual(low - max(under), -0.005, (q.mesh.key, low, max(under)))
                self.assertLessEqual(low - max(under), 0.15, (q.mesh.key, low, max(under)))

    def test_refuses_other_sources(self):
        for _side, p, src, out in self._each():
            one = src.replace(p.old_name.encode() + b".CHASSIS", p.old_name[:-1].encode() + b"X.CHASSIS", 1)
            self.assertNotEqual(one, src)
            for bad in (src + b"\0", out, one):
                with self.assertRaises(self.m.ParkedMismatch):
                    self.m.parked_model(p, bad)


# ---------------------------------------------------------------- on the USA and GLA plants (plan Task 2)
BEFORE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dist", "backup",
                      "2026-12-22-hwp-before-parked", "!!ChaosHeavyWeaponsPlant.gib")
HIDDEN = CONSTRUCTION | {"SOLD", "RUBBLE", "POST_COLLAPSE"}


def _plant(key):
    from tools import heavy_weapons_plant as hwp
    return next(p for p in hwp.PLANTS if p.key == key)


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos v49 not found")
class DrawTextTests(unittest.TestCase):
    def setUp(self):
        from tools import hwp_parked
        self.m = hwp_parked

    def test_draw_block_text(self):
        self.assertEqual(self.m.MODULE_TAG, "ModuleTag_PRIVHWPParked")
        head = ["  Draw = W3DModelDraw ModuleTag_PRIVHWPParked", "    OkToChangeModelColor = Yes",
                "    DefaultConditionState"]
        tail = ["    ConditionState = AWAITING_CONSTRUCTION PARTIALLY_CONSTRUCTED ACTIVELY_BEING_CONSTRUCTED",
                "      Model = NONE", "    End",
                "    ConditionState = SOLD", "      Model = NONE", "    End",
                "    ConditionState = RUBBLE", "      Model = NONE", "    End",
                "    ConditionState = POST_COLLAPSE", "      Model = NONE", "    End",
                "  End"]
        self.assertEqual(self.m.draw_block(self.m.FAN, "\n").splitlines(),
                         head + ["      Model = PRIVHWFANT", "    End"] + tail)
        self.assertEqual(self.m.draw_block(self.m.SCUD, "\n").splitlines(),
                         head + ["      Model = PRIVHWSCUD", "      ShowSubObject = TURRET",
                                 "      HideSubObject = TURRETUP01 TURRETUP02", "    End"] + tail)
        self.assertEqual(self.m.draw_block(self.m.FAN, "\r\n"), "\r\n".join(head + ["      Model = PRIVHWFANT",
                                                                                    "    End"] + tail) + "\r\n")

    def test_show_hide_is_chaos(self):
        # the SCUD Launcher's own default state (Chaos's GLAVehicleScudLauncher, first Draw): only its plain missile
        # shows; a Chaos update changing those lines must show up here
        state, out = None, []
        for line in _first_draw(_chaos().ini["Object"]["glavehiclescudlauncher"]["lines"]).splitlines():
            s = line.split(";", 1)[0].strip()
            if s == "DefaultConditionState":
                state = "default"
            elif re.match(r"(ConditionState|End)\b", s):
                state = None
            elif state and re.match(r"(Show|Hide)SubObject\s*=", s):
                out.append(" ".join(s.split()))
        self.assertEqual(out, list(self.m.SCUD.show_hide))

    def test_one_missile_shows(self):
        # the module's hide lines on our renamed model: TURRETUP01 / 02 still match by the name after the dot
        src = self.m.source(self.m.SCUD, _chaos(), None)
        out = self.m.parked_model(self.m.SCUD, src)
        shown = {p.mesh.key.split(".")[1] for p in self.m.shown_parts(self.m.SCUD, out)}
        everything = {p.mesh.key.split(".")[1] for p in wr.load_model(_Reader("PRIVHWSCUD", out), "PRIVHWSCUD")}
        self.assertIn("WEAPONA01", shown)
        self.assertFalse(shown & {"WEAPONB01", "WEAPONC01", "TURRETUP01", "TURRETUP02"}, shown)
        self.assertTrue({"WEAPONB01", "WEAPONC01"} <= everything)          # without the lines: three missiles

    def test_add_draw(self):
        text = "Object X\r\n  KindOf = STRUCTURE\r\nEnd\r\n"
        for p in self.m.PARKED.values():
            self.assertEqual(self.m.add_draw(p, text),
                             "Object X\r\n  KindOf = STRUCTURE\r\n" + self.m.draw_block(p, "\r\n") + "End\r\n")
            self.assertEqual(self.m.add_draw(p, text.replace("\r\n", "\n")),
                             "Object X\n  KindOf = STRUCTURE\n" + self.m.draw_block(p, "\n") + "End\n")
            for bad in ("Object X\r\n  KindOf = STRUCTURE\r\n", self.m.add_draw(p, text)):
                with self.assertRaises(self.m.ParkedMismatch):
                    self.m.add_draw(p, bad)

    def test_check_body(self):
        # spot and bottom were measured on one body per side: another body must stop the build
        usa, gla = _chaos_text(_plant("USA").factory_ini), _chaos_text(_plant("GLA").factory_ini)
        self.assertIsNone(self.m.check_body(self.m.FAN, usa))              # DefaultConditionState: ABWarFact
        self.assertIsNone(self.m.check_body(self.m.SCUD, gla))             # ConditionState = NONE: UBArmDeal
        first = re.search(r"(?m)^[ \t]*DefaultConditionState", usa)
        damaged_first = usa[:first.start()] + "    ConditionState = DAMAGED" + usa[first.end():]
        for p, bad in ((self.m.FAN, gla), (self.m.SCUD, usa), (self.m.FAN, damaged_first),
                       (self.m.FAN, re.sub(r"(?m)^(\s*Model\s*=\s*)ABWarFact\b", r"\1ABOther", usa, count=1)),
                       (self.m.SCUD, re.sub(r"(?m)^(\s*Model\s*=\s*)UBArmDeal\b", r"\1UBOther", gla, count=1)),
                       (self.m.FAN, "Object X\r\n  KindOf = STRUCTURE\r\nEnd\r\n")):
            with self.assertRaises(self.m.ParkedMismatch):
                self.m.check_body(p, bad)

    def test_body_changes(self):
        # final review 2026-12-22: the War Factory's crane swings out through the Fan Truck while a unit is built (it
        # stands on the crane's pad), so the USA plants leave the crane's Draw out; Fortified Structure's spike
        # barricade runs through the SCUD's tail, so the GLA plants hide it in the fortified looks
        self.assertEqual((self.m.FAN.drop_draw, self.m.FAN.body_hide), ("ABWarFact_A1", None))
        self.assertEqual((self.m.SCUD.drop_draw, self.m.SCUD.body_hide), (None, ("UBArmDlEG", "1BARICADEX01")))

    def test_drop_draw(self):
        usa, gla = _chaos_text(_plant("USA").factory_ini), _chaos_text(_plant("GLA").factory_ini)
        crane = [(a, b) for a, b in _spans(usa)
                 if re.search(r"(?im)^\s*Model\s*=\s*ABWarFact_A1\s*$", "\n".join(usa.splitlines()[a:b]))]
        self.assertEqual(len(crane), 1)
        a, b = crane[0]
        lines = usa.splitlines(keepends=True)
        out = self.m.drop_draw(self.m.FAN, usa)
        self.assertEqual(out, "".join(lines[:a] + lines[b + 1:]))
        self.assertNotRegex(out, r"(?i)ABWarFact_A[13]\b")
        self.assertEqual(len(_spans(out)), len(_spans(usa)) - 1)
        self.assertEqual(self.m.drop_draw(self.m.SCUD, gla), gla)                # nothing to drop on the GLA side
        for bad in (gla, "".join(lines[:b + 1] + lines[a:b + 1] + lines[b + 1:])):  # none, or two
            with self.assertRaises(self.m.ParkedMismatch):
                self.m.drop_draw(self.m.FAN, bad)

    def test_hide_in_body(self):
        usa, gla = _chaos_text(_plant("USA").factory_ini), _chaos_text(_plant("GLA").factory_ini)
        out = self.m.hide_in_body(self.m.SCUD, gla)
        old, new = gla.splitlines(keepends=True), out.splitlines(keepends=True)
        added = [i for i, line in enumerate(new) if line.strip() == "HideSubObject = 1BARICADEX01"]
        self.assertEqual(len(added), 12)                     # the 12 fortified looks (damage x snow x night)
        for i in added:
            model = re.match(r"(\s*)Model\s*=\s*(\S+)", new[i - 1])
            self.assertTrue(model and model.group(2).lower().startswith("ubarmdleg"), new[i - 1])
            self.assertEqual(new[i], model.group(1) + "HideSubObject = 1BARICADEX01\r\n")
        self.assertEqual([line for i, line in enumerate(new) if i not in added], old)
        first = _spans(out)[0]
        self.assertTrue(all(first[0] < i < first[1] for i in added))            # in the body's own Draw
        self.assertEqual(self.m.hide_in_body(self.m.FAN, usa), usa)              # nothing to hide on the USA side
        state = re.search(r"(?m)^(\s*)Model\s*=\s*UBArmDlEG_D\s*\r\n", gla)
        busy = gla[:state.end()] + state.group(1) + "HideSubObject = LIGHT01\r\n" + gla[state.end():]
        for bad in (usa, busy):                              # no fortified look; one already hides something
            with self.assertRaises(self.m.ParkedMismatch):
                self.m.hide_in_body(self.m.SCUD, bad)

    def test_on_plant(self):
        for p, text in ((self.m.FAN, _chaos_text(_plant("USA").factory_ini)),
                        (self.m.SCUD, _chaos_text(_plant("GLA").factory_ini))):
            self.assertEqual(self.m.on_plant(p, text),
                             self.m.add_draw(p, self.m.hide_in_body(p, self.m.drop_draw(p, text))))
        with self.assertRaises(self.m.ParkedMismatch):                           # the body check comes first
            self.m.on_plant(self.m.FAN, _chaos_text(_plant("GLA").factory_ini))

    def test_best_match_states(self):
        # EA SparseMatchFinder: no build-up, sold, rubble or post-collapse state shows the vehicle; damaged, snow and
        # night ones do
        for p, factory in ((self.m.FAN, "americawarfactory"), (self.m.SCUD, "glaarmsdealer")):
            module = _states(self.m.draw_block(p, "\n"))
            sets = {flags for flags, _model in _states(_first_draw(_chaos().ini["Object"][factory]["lines"]))}
            self.assertGreater(len(sets), 5, factory)
            sets |= {frozenset({"SOLD"}), frozenset({"SOLD", "SNOW"}), frozenset({"RUBBLE", "NIGHT"}),
                     frozenset({"PARTIALLY_CONSTRUCTED", "ACTIVELY_BEING_CONSTRUCTED"}),
                     frozenset({"POST_COLLAPSE"}), frozenset({"POST_COLLAPSE", "REALLYDAMAGED", "SNOW"}),
                     frozenset({"DAMAGED"}), frozenset({"REALLYDAMAGED", "NIGHT"}), frozenset()}
            for bits in sets:
                self.assertEqual(_best(module, bits), "NONE" if bits & HIDDEN else p.model, (p.side, sorted(bits)))


@unittest.skipUnless(HAVE_CHAOS_INI and HAVE_CRAZY, "Chaos v49 or Crazy Mod sources not found")
class PlantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import heavy_weapons_plant as hwp
        from tools import hwp_parked
        cls.hwp, cls.m = hwp, hwp_parked
        cls.chaos = _chaos()
        cls.files = hwp.build_files(cls.chaos)

    def _text(self, path):
        return self.files[path].decode("latin-1")

    def test_parked_plants(self):
        self.assertEqual(self.hwp.PARKED_PLANTS, tuple(p.key for p in self.hwp.PLANTS if p.side in ("USA", "GLA")))
        self.assertEqual(self.hwp.PARKED_PLANTS, ("USA", "AirF", "SupW", "Lazr", "Armor", "GLA", "Demo", "Slth"))

    def test_plants_carry_their_module(self):
        for plant in self.hwp.PLANTS:
            text = self._text(self.hwp.plant_ini(plant))
            for side, p in self.m.PARKED.items():
                n = text.count(self.m.draw_block(p, "\r\n")) + text.count(self.m.draw_block(p, "\n"))
                self.assertEqual(n, 1 if plant.side == side else 0, (plant.key, side))
            self.assertEqual(text.count(self.m.MODULE_TAG), 1 if plant.key in self.hwp.PARKED_PLANTS else 0, plant.key)

            def draws(lines):
                return [ln for ln in lines if re.match(r"\s*Draw\s*=\s*W3DModelDraw\b", ln)]
            ours = draws(cn.parse_ini([text])["Object"][plant.object.lower()]["lines"])
            chaos = draws(self.chaos.ini["Object"][plant.factory.lower()]["lines"])
            crane = 1 if plant.side == "USA" else 0                             # the USA plants leave the crane out
            self.assertEqual(len(ours), len(chaos) + 1 - crane, plant.key)       # + the missile or the vehicle

    def test_usa_plants_without_crane(self):
        for plant in self.hwp.PLANTS:
            text = self._text(self.hwp.plant_ini(plant))
            if plant.side == "USA":
                self.assertRegex(_chaos_text(plant.factory_ini), r"(?i)\bABWarFact_A1\b")
                self.assertNotRegex(text, r"(?i)\bABWarFact_A[13]\b", plant.key)

    def test_fortified_barricade_hidden(self):
        # every fortified look of every GLA plant hides the spike barricade that crosses the SCUD's tail
        files = wr.ArtFiles.for_chaos(self.chaos)
        p = self.m.SCUD
        v = np.vstack([q.verts for q in self.m.shown_parts(p, self.files[p.path])])
        lo, hi = v.min(0), v.max(0)
        for plant in self.hwp.PLANTS:
            if plant.side != "GLA":
                continue
            body = _first_draw(cn.parse_ini([self._text(self.hwp.plant_ini(plant))])["Object"][plant.object.lower()]
                               ["lines"])
            states, cur = [], None
            for line in body.splitlines():
                s = line.split(";", 1)[0].strip()
                if re.match(r"(?i)ConditionState\s*=", s):
                    cur = [None, []]
                    states.append(cur)
                elif cur and re.match(r"(?i)Model\s*=", s) and cur[0] is None:
                    cur[0] = s.split("=", 1)[1].strip()
                elif cur and re.match(r"(?i)(Hide|Show)SubObject\s*=", s):
                    cur[1].append(s)
            fortified = [st for st in states if st[0] and st[0].lower().startswith("ubarmdleg")]
            self.assertEqual(len(fortified), 12, plant.key)
            for model, hide_show in fortified:
                with self.subTest(plant.key, model=model):
                    self.assertEqual(hide_show, ["HideSubObject = 1BARICADEX01"])
                    full = {q.mesh.key.split(".")[1]: q for q in wr.load_model(files, model)}
                    bar = full["1BARICADEX01"].verts
                    self.assertTrue(np.all((bar >= lo) & (bar <= hi), axis=1).any())    # it does cross the SCUD
                    shown = wr.load_model(files, model, wr.hide_show_entries(hide_show))
                    self.assertNotIn("1BARICADEX01", {q.mesh.key.split(".")[1] for q in shown})
                    self.assertEqual(len(shown), len(full) - 1)

    def test_other_body_stops(self):
        for key, body in (("USA", "ABWarFact"), ("AirF", "ABWarFact"), ("GLA", "UBArmDeal"), ("Slth", "UBArmDeal")):
            plant = _plant(key)
            text = re.sub(r"(?m)^(\s*Model\s*=\s*)" + body + r"\b", r"\1Other", _chaos_text(plant.factory_ini),
                          count=1)
            self.assertIn("Other", text)
            with self.assertRaises(self.m.ParkedMismatch, msg=key):
                self.hwp.plant_object(text, plant)

    def test_models_shipped(self):
        crazy = self.hwp._crazy()
        for p in self.m.PARKED.values():
            self.assertEqual(self.files[p.path], self.m.parked_model(p, self.m.source(p, self.chaos, crazy)))
        lower = {k.lower(): k for k in self.files}
        # the Fan Truck unit keeps Crazy's own model; the SCUD Launcher's stays the game's (not shipped)
        self.assertEqual(self.files[lower["art\\w3d\\avfantruck.w3d"]], crazy.read("Art\\W3D\\AVFanTruck.w3d"))
        self.assertNotIn("art\\w3d\\uvscudlchr.w3d", lower)

    def test_against_the_build_before(self):
        if not os.path.exists(BEFORE):
            self.skipTest("the build before the parked vehicles not found")
        from tools import bigfile
        old = {name: bigfile.read_file(BEFORE, name) for name, _o, _s in bigfile.read_entries(BEFORE)}
        # + the Typhoon Truck since 2026-12-24 (its picture sheet; _without_typhoon takes its lines out below)
        self.assertEqual(set(self.files), set(old) | {p.path for p in self.m.PARKED.values()} | TYPHOON_SHEETS)
        self.assertEqual({p: _without_typhoon(p, self._text(p))[1] for p in TYPHOON_ADDED}, TYPHOON_ADDED)
        changed = {self.hwp.plant_ini(p): self.m.PARKED[p.side] for p in self.hwp.PLANTS
                   if p.key in self.hwp.PARKED_PLANTS}
        self.assertEqual(len(changed), 8)
        for path, data in old.items():
            if path in changed:
                # only the vehicle's changes (on_plant: tests above) on the installed plant's text
                self.assertEqual(self._text(path), self.m.on_plant(changed[path], data.decode("latin-1")), path)
                self.assertNotEqual(self.files[path], data, path)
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
