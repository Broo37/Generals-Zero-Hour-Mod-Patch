"""Real-model renderer (2026-12-21 Cameo Names real-model art): W3D reader, rasterizer, units and command."""
import os
import struct
import unittest

import numpy as np

from tests.paths import CHAOS_GIB, GAME_DIR, HAVE_CHAOS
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
        cls.files = wr.ArtFiles([CHAOS_DIR, GAME_DIR])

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


if __name__ == "__main__":
    unittest.main()
