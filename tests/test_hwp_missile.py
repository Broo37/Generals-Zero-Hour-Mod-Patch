"""Heavy Weapons Plant missile look (docs/superpowers/specs/2026-12-21-heavy-weapons-plant-missile-design.md, plan
docs/superpowers/plans/2026-12-21-heavy-weapons-plant-missile.md): the V4's missile, renamed, 2.3x, nose-up in the
China War Factory's hall roof, read against the installed Chaos v49."""
import os
import re
import struct
import unittest

import numpy as np

from tests.paths import CHAOS_INI_GIB, GAME_DIR, HAVE_CHAOS_INI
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


if __name__ == "__main__":
    unittest.main()
