"""Real-model renderer (2026-12-21 Cameo Names real-model art): W3D reader, rasterizer, units and command."""
import contextlib
import io
import os
import struct
import tempfile
import unittest

import numpy as np
from PIL import Image

import render_unit
from tests.paths import CHAOS_GIB, GAME_DIR, HAVE_CHAOS
from tools import cameo_names as cn
from tools import w3d_render as wr

CHAOS_DIR = os.path.dirname(CHAOS_GIB)


class ChunkTests(unittest.TestCase):
    def test_chunk_past_parent(self):
        with self.assertRaises(wr.W3DMismatch):
            list(wr.chunks(struct.pack("<II", 0x20, 40) + bytes(8)))


def chunk(cid, body, holds=False):
    return struct.pack("<II", cid, len(body) | (0x80000000 if holds else 0)) + body


def name32(s):
    return s.encode().ljust(32, b"\0")


def hlod_file(*keys):
    """A W3D file whose HLOD (no hierarchy) lists sub-objects `keys`, all on bone 0."""
    subs = b"".join(chunk(wr.HLOD_SUB_OBJECT, struct.pack("<I", 0) + name32(k)) for k in keys)
    header = struct.pack("<II", 1, 1) + b"X".ljust(16, b"\0") + bytes(16)
    return chunk(wr.HLOD, chunk(wr.HLOD_HEADER, header) + chunk(wr.HLOD_LOD_ARRAY, subs, True), True)


class FakeFiles(wr.ArtFiles):
    def __init__(self, files):
        super().__init__([])
        self.files = {k.lower(): v for k, v in files.items()}

    def read(self, path):
        return self.files.get(path.lower())


class SubObjectTests(unittest.TestCase):
    """What the game draws of a model: HideSubObject / ShowSubObject (W3DModelDraw.cpp doHideShowSubObjs: a name
    matches the full CONTAINER.MESH name or the part after the dot, any case; hiding a part also hides every part on a
    bone below its bone, doHideShowBoneSubObjs) and sub-objects that are not meshes."""
    # bones: 0 root, 1 turret (parent 0), 2 barrel (parent 1), 3 wheel (parent 0)
    PARENTS = [None, 0, 1, 0]
    SUBS = [(0, "X.BODY"), (1, "X.TURRET"), (1, "X.TURRETLAMP"), (2, "X.BARREL"), (3, "X.WHEEL"), (0, "X.FLAG")]
    HIDDEN0 = [False, False, False, False, False, True]          # X.FLAG has the HIDDEN attribute

    def shown(self, hide_show):
        vis = wr.visible_subs(self.SUBS, self.HIDDEN0, self.PARENTS, hide_show)
        return {key for (_b, key), v in zip(self.SUBS, vis) if v}

    def test_hide_takes_child_bones(self):       # the barrel sits on a bone below the turret's; the lamp on the same bone
        self.assertEqual(self.shown([("turret", True)]), {"X.BODY", "X.TURRETLAMP", "X.WHEEL"})

    def test_show_unhides_hidden_attribute(self):
        self.assertIn("X.FLAG", self.shown([("flag", False)]))

    def test_full_name_and_unknown_names(self):  # a bone name that is no sub-object changes nothing, raises nothing
        self.assertEqual(self.shown([("x.wheel", True), ("flagbone01", True)]), {"X.BODY", "X.TURRET", "X.TURRETLAMP",
                                                                                  "X.BARREL"})

    def test_hide_show_lines(self):              # in order; a later line for the same name wins; None clears
        self.assertEqual(wr.hide_show_entries(["HideSubObject = TURRET Flag", "ShowSubObject = flag"]),
                         [("turret", True), ("flag", False)])
        self.assertEqual(wr.hide_show_entries(["HideSubObject = TURRET", "HideSubObject = None", "ShowSubObject = A"]),
                         [("a", False)])

    def test_unknown_sub_object_raises(self):   # defined by a chunk this reader does not draw: it would be lost
        other = chunk(0x9999, name32("X.THING"))
        with self.assertRaises(wr.W3DMismatch):
            wr.load_model(FakeFiles({"Art\\W3D\\X.W3D": other + hlod_file("X.THING")}), "X")

    def test_undefined_sub_object_skipped(self):  # named only by the HLOD (and a bone): the game makes nothing either
        self.assertEqual(wr.load_model(FakeFiles({"Art\\W3D\\X.W3D": hlod_file("X.TURRETEL")}), "X"), [])

    def test_box_sub_object_skipped(self):
        box = chunk(wr.BOX, struct.pack("<II", 0, 0) + name32("X.PICKBOX") + bytes(28))
        self.assertEqual(wr.load_model(FakeFiles({"Art\\W3D\\X.W3D": box + hlod_file("X.PICKBOX")}), "X"), [])

    def test_mesh_without_vertices_raises(self):
        header = bytes(8) + b"BODY".ljust(16, b"\0") + b"X".ljust(16, b"\0") + bytes(76)
        mesh = chunk(wr.MESH, chunk(wr.MESH_HEADER3, header), True)
        with self.assertRaises(wr.W3DMismatch):
            wr.load_model(FakeFiles({"Art\\W3D\\X.W3D": mesh + hlod_file("X.BODY")}), "X")


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = wr.ArtFiles.for_game(CHAOS_DIR, GAME_DIR)

    def _bbox(self, parts):
        v = np.concatenate([p.verts for p in parts])
        return v.min(0), v.max(0)

    def test_command_tank_parts(self):
        parts = wr.load_model(self.files, "NVBtMstrBl")
        self.assertEqual({p.mesh.key for p in parts},       # smoke, tread and flag meshes are hidden (0x1000)
                         {"NVBTMSTRBL.LIGHT", "NVBTMSTRBL.HOUSECOLOR01", "NVBTMSTRBL.HOUSECOLOR02",
                          "NVBTMSTRBL.CHASSIS"})
        lo, hi = self._bbox(parts)
        self.assertAlmostEqual(lo[2], 0.1, places=1)
        self.assertAlmostEqual(hi[2], 14.24, places=1)

    def test_bones_place_parts(self):                       # the gun model's meshes sit forward on their bones
        lo, hi = self._bbox(wr.load_model(self.files, "NVBtMstrBlB1"))
        self.assertAlmostEqual(lo[0], 6.07, places=1)
        self.assertAlmostEqual(hi[0], 33.53, places=1)

    def test_skin_uses_separate_hierarchy(self):            # skeleton in UISMSD_SKL.W3D; skins placed by bones
        parts = wr.load_model(self.files, "UISmsd_SKN")
        self.assertEqual({p.mesh.key for p in parts}, {"UISMSD_SKN.STINGER", "UISMSD_SKN.UITUNF_SKN"})
        lo, hi = self._bbox(parts)
        self.assertAlmostEqual(lo[2], 0.0, places=1)
        self.assertAlmostEqual(hi[2], 15.04, places=1)

    def test_missing_model(self):
        with self.assertRaises(wr.W3DMismatch):
            wr.load_model(self.files, "NoSuchModel")


def quad(key, z, rgb, shader=bytes(16), half=10.0):
    """A flat square at height z, untextured, coloured by its vertex material."""
    verts = np.array([[-half, -half, z], [half, -half, z], [half, half, z], [-half, half, z]], dtype=np.float64)
    m = wr.Mesh(key=key, attr=0, verts=verts, tris=np.array([[0, 1, 2], [0, 2, 3]]), shaders=[shader],
                diffuse=[np.array(rgb, dtype=np.float64)])
    return wr.Part(m, verts)


def face(key, corners, rgb):
    """One untextured square from 4 corners (two triangles)."""
    verts = np.array(corners, dtype=np.float64)
    m = wr.Mesh(key=key, attr=0, verts=verts, tris=np.array([[0, 1, 2], [0, 2, 3]]), shaders=[bytes(16)],
                diffuse=[np.array(rgb, dtype=np.float64)])
    return wr.Part(m, verts)


def box():
    """A closed box x, y in [-10, 10], z in [0, 20], one colour per side: +X (the unit's front) red, -X blue,
    +Y (its left) green, -Y magenta, top white."""
    return [face("FRONT", [[10, -10, 0], [10, 10, 0], [10, 10, 20], [10, -10, 20]], (1, 0, 0)),
            face("BACK", [[-10, -10, 0], [-10, 10, 0], [-10, 10, 20], [-10, -10, 20]], (0, 0, 1)),
            face("LEFT", [[-10, 10, 0], [10, 10, 0], [10, 10, 20], [-10, 10, 20]], (0, 1, 0)),
            face("RIGHT", [[-10, -10, 0], [10, -10, 0], [10, -10, 20], [-10, -10, 20]], (1, 0, 1)),
            face("TOP", [[-10, -10, 20], [10, -10, 20], [10, 10, 20], [-10, 10, 20]], (1, 1, 1))]


class ViewTests(unittest.TestCase):
    """The 6-view sheet (render_unit.py --views): each label must name the side the camera really sees."""
    files = wr.ArtFiles([])

    def test_view_table(self):
        self.assertEqual(wr.VIEWS, [("front-left", 35, 45), ("back-left", 125, 45), ("back-right", 215, 45),
                                    ("front-right", 305, 45), ("left side, low", 90, 15), ("top", 35, 89)])

    def check_label(self, label, a):
        """`a` (RGB array) shows box() as `label` says: the named sides seen, their opposites hidden; "top" mostly
        the white top face. White is > 230 so BACKGROUND (up to 217) does not count."""
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        n = {"red": int(((r > 100) & (g < 40) & (b < 40)).sum()),
             "blue": int(((b > 100) & (r < 40) & (g < 40)).sum()),
             "green": int(((g > 100) & (r < 40) & (b < 40)).sum()),
             "magenta": int(((r > 100) & (b > 100) & (g < 40)).sum()),
             "white": int(((r > 230) & (g > 230) & (b > 230)).sum())}
        with self.subTest(label=label, counts=n):
            for word, seen, hidden in (("front", "red", "blue"), ("back", "blue", "red"),
                                       ("left", "green", "magenta"), ("right", "magenta", "green")):
                if word in label:
                    self.assertGreater(n[seen], 2000)
                    self.assertLess(n[hidden], 50)
            if label == "top":
                self.assertGreater(n["white"], 10 * max(n["red"], n["blue"], n["green"], n["magenta"]))

    def test_view_labels_follow_camera(self):
        for label, az, el in wr.VIEWS:
            self.check_label(label, np.asarray(wr.render(box(), (200, 200, 200), self.files, azimuth=az,
                                                         elevation=el)).astype(int))

    def test_views_sheet(self):                # each label sits over its own view
        sheet = wr.views_sheet(box(), (200, 200, 200), self.files)
        self.assertEqual((sheet.size, sheet.mode), ((1800, 1040), "RGB"))
        a = np.asarray(sheet).astype(int)
        for i, (label, _az, _el) in enumerate(wr.VIEWS):
            c, r = i % 3, i // 3
            self.check_label(label, a[40 + 520 * r:520 * (r + 1), 600 * c:600 * (c + 1)])

    def test_views_sheet_names_failed_view(self):
        with self.assertRaisesRegex(wr.W3DMismatch, "front-left"):
            wr.views_sheet([], (200, 200, 200), self.files)


class RenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = wr.ArtFiles([])

    def _centre(self, im):
        return im.getpixel((im.width // 2, im.height // 2))

    def test_nearer_wins(self):                              # the camera looks down: z = 5 is nearer than z = 0
        im = wr.render([quad("A.RED", 0.0, (1, 0, 0)), quad("A.BLUE", 5.0, (0, 0, 1))], (200, 200, 200), self.files)
        r, _g, b = self._centre(im)
        self.assertGreater(b, r)

    def test_additive_skipped(self):                         # DestBlend ONE (glows): nothing drawn
        glow = bytes([0, 0, 0, 1]) + bytes(12)
        with self.assertRaises(wr.W3DMismatch):
            wr.render([quad("A.GLOW", 0.0, (1, 1, 1), shader=glow)], (200, 200, 200), self.files)

    def test_house_colour(self):
        im = wr.render([quad("A.HOUSECOLOR01", 0.0, (1, 1, 1))], (220, 30, 30), self.files)
        r, g, _b = self._centre(im)
        self.assertGreater(r, 150)
        self.assertLess(g, 80)

    def test_centred(self):
        im = wr.render([quad("A.BODY", 0.0, (0.5, 0.5, 0.5))], (200, 200, 200), self.files)
        self.assertEqual((im.size, im.mode), ((600, 480), "RGB"))
        for corner in ((0, 0), (599, 0), (0, 479), (599, 479)):
            self.assertEqual(im.getpixel(corner), wr.BACKGROUND)
        a = np.asarray(im).astype(int)
        ys, xs = np.nonzero(np.abs(a - np.array(wr.BACKGROUND)).sum(-1) > 0)
        self.assertLessEqual(abs((xs.min() + xs.max()) / 2 - 299.5), 3)
        self.assertLessEqual(abs((ys.min() + ys.max()) / 2 - 239.5), 3)
        w, h = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
        self.assertTrue(abs(w - 540) <= 3 or abs(h - 422) <= 3, (w, h))


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class ChaosRenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = wr.ArtFiles.for_game(CHAOS_DIR, GAME_DIR)

    def test_texture_tga_name_finds_dds(self):              # W3D names .tga; the game reads NVBtmstr.dds instead
        t = wr.texture(self.files, "nvbtmstr.tga")
        self.assertEqual(t.shape[2], 4)
        self.assertGreaterEqual(t.shape[1], 128)

    def test_missing_texture(self):
        with self.assertRaises(wr.W3DMismatch):
            wr.texture(self.files, "nosuch.tga")

    def test_command_tank_render(self):
        parts = wr.load_model(self.files, "NVBtMstrBl") + wr.load_model(self.files, "NVBtMstrBlB1")
        im = wr.render(parts, (220, 30, 30), self.files)
        self.assertEqual((im.size, im.mode), ((600, 480), "RGB"))
        a = np.asarray(im).astype(int)
        drawn = (np.abs(a - np.array(wr.BACKGROUND)).sum(-1) > 0).mean()
        self.assertGreater(drawn, 0.25)


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class UnitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ch = cn.Chaos(CHAOS_DIR, GAME_DIR)

    def test_object_models(self):            # each Draw module's default model; AmericaAirControl's 2nd is all None
        self.assertEqual(wr.object_models(self.ch, "ChinaTankCommandTank"), ["NVBtMstrBl", "NVBtMstrBlB1"])
        self.assertEqual(wr.object_models(self.ch, "Spec_ChinaVehicleWalkingStuka"), ["UVCamel", "UVCamelS1", "UVCamelW"])
        self.assertEqual(wr.object_models(self.ch, "AmericaAirControl"), ["CBNUKEC_G"])

    def test_object_unknown(self):
        with self.assertRaises(wr.W3DMismatch):
            wr.object_models(self.ch, "NoSuchObject")

    def test_team_colour(self):
        self.assertEqual(wr.team_colour(self.ch, "ChinaTankCommandTank"), (220, 30, 30))
        self.assertEqual(wr.team_colour(self.ch, "AmericaAirControl"), (40, 90, 230))
        self.assertEqual(wr.team_colour(self.ch, "Salv_GLAInfantryAngryMan"), (40, 170, 40))
        self.assertEqual(wr.team_colour(self.ch, "Spec_ChinaVehicleWalkingStuka"), (220, 30, 30))

    def test_own_art_objects(self):          # Fire Drill is a power button: no Object, not rendered
        objs = render_unit.own_art_objects(self.ch)
        self.assertEqual(len(objs), 17)
        self.assertNotIn("OwnArt_FireDrill", objs)
        self.assertEqual(objs["OwnArt_CommandTank"], "ChinaTankCommandTank")
        self.assertEqual(objs["OwnArt_AirSupportCenter"], "AmericaAirControl")

    def keys(self, obj):
        return {p.mesh.key for p in wr.object_parts(self.ch, obj, wr.ArtFiles.for_chaos(self.ch))}

    def test_scud_position_hidden_parts(self):    # the game hides the mortar pit and the rail; the truck is spawned
        self.assertEqual(self.keys("GLAScudPosition"), {"UBSA2.SAND", "UBSA2.SANDBAGS", "UBSA2.SHELLS"})
        self.assertEqual(wr.spawn_templates(self.ch, "GLAScudPosition"), ["GLAVehicleScudPositionLauncher"])

    def test_frog_hides_raised_turrets(self):
        keys = self.keys("Slth_GLAVehicleScudLauncher")
        self.assertIn("UVLATRUN.TURRET", keys)
        self.assertFalse({k for k in keys if k.split(".")[1] in ("TURRETUP01", "TURRETUP02")})

    def test_karl_gerat_no_nets(self):
        keys = self.keys("GLAKarlGeratSuperweapon")
        self.assertTrue(keys)
        self.assertFalse({k for k in keys if k.split(".")[1] in ("POLES", "CAMONETS", "FORTIFICATION")})

    def test_main_notes_spawned_units(self):
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(out):
            self.assertEqual(render_unit.main(["GLAScudPosition", "--out", tmp]), 0)
        self.assertIn("GLAVehicleScudPositionLauncher", out.getvalue())

    def test_main_writes_views(self):          # the button picture plus the 6-view sheet
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(render_unit.main(["AmericaAirControl", "--views", "--out", tmp]), 0)
            for name, size in (("AmericaAirControl.png", (600, 480)), ("AmericaAirControl_views.png", (1800, 1040))):
                with Image.open(os.path.join(tmp, name)) as im:
                    self.assertEqual((im.size, im.mode), (size, "RGB"))

    def test_main_writes_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(render_unit.main(["AmericaAirControl", "--out", tmp]), 0)
            with Image.open(os.path.join(tmp, "AmericaAirControl.png")) as im:
                self.assertEqual((im.size, im.mode), ((600, 480), "RGB"))


if __name__ == "__main__":
    unittest.main()
