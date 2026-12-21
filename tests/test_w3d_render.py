"""Real-model renderer (2026-12-21 Cameo Names real-model art): W3D reader, rasterizer, units and command."""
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

    def test_main_writes_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(render_unit.main(["AmericaAirControl", "--out", tmp]), 0)
            with Image.open(os.path.join(tmp, "AmericaAirControl.png")) as im:
                self.assertEqual((im.size, im.mode), ((600, 480), "RGB"))


if __name__ == "__main__":
    unittest.main()
