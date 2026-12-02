"""Marker object, ring picture, strike names and map strings for strike warnings (tools/markers.py)."""
import hashlib
import io
import math
import os
import re
import unittest

from tools import markers

ENGINE = r"C:\Users\admin\AppData\Local\Temp\claude\88c88bbb1a10cc66\7a06c0a3-c1b0-4708-86eb-2e04aacb1871\scratchpad\src\ghc"
KINDOF_CPP = os.path.join(ENGINE, "GeneralsMD", "Code", "GameEngine", "Source", "Common", "System", "KindOf.cpp")
# ring_tga() as it was before it shared its drawing with the gate ring (the bytes also depend on Pillow's resize)
RING_SHA256 = "fd53de6e59190a10039d54700d43966aabac3f1d0d56cc843e45c8cc3a58de86"


def parse_str(text):
    """{label: text} from a Generals .str file."""
    return dict(re.findall(r'^(\S+)\n"(.*)"\nEND$', text, re.M))


class MarkerTests(unittest.TestCase):
    def test_marker_ini_fields(self):
        text = markers.marker_ini([200, 350])
        names = re.findall(r"^Object (\S+)$", text, re.M)
        self.assertEqual(names, [markers.marker_type(200), markers.marker_type(350)])
        self.assertEqual(names, ["PRIVStrikeMarker200", "PRIVStrikeMarker350"])
        for d, block in zip((200, 350), re.split(r"^Object ", text, flags=re.M)[1:]):
            kindof = re.search(r"^\s*KindOf\s*=\s*(.*)$", block, re.M).group(1).split()
            self.assertIn("FS_FAKE", kindof)
            self.assertIn("UNATTACKABLE", kindof)
            self.assertNotIn("SELECTABLE", kindof)
            self.assertRegex(block, r"Body\s*=\s*ImmortalBody")
            self.assertRegex(block, rf"ShadowTexture\s*=\s*{markers.RING_TEXTURE}\b")
            self.assertRegex(block, rf"ShadowSizeX\s*=\s*{d}\b")
            self.assertRegex(block, rf"ShadowSizeY\s*=\s*{d}\b")
            self.assertRegex(block, r"Model\s*=\s*NVMBuggy_m")  # a real model: decals need a render object
            self.assertRegex(block, r"VisionRange\s*=\s*0")
            self.assertRegex(block, r"ShroudClearingRange\s*=\s*0")
        self.assertEqual(text.count("\nEnd\n") + text.startswith("End\n"), 2)

    @unittest.skipUnless(os.path.exists(KINDOF_CPP), "engine source not available")
    def test_kindof_names_exist(self):
        known = set(re.findall(r'^\s*"([A-Z_0-9]+)",', open(KINDOF_CPP, encoding="latin-1").read(), re.M))
        kindof = re.search(r"^\s*KindOf\s*=\s*(.*)$", markers.marker_ini([200]), re.M).group(1).split()
        self.assertTrue(kindof)
        for k in kindof:
            self.assertIn(k, known)

    def test_ring_tga(self):
        from PIL import Image
        img = Image.open(io.BytesIO(markers.ring_tga()))
        self.assertEqual((img.size, img.mode), ((512, 512), "RGBA"))
        self.assertEqual(img.getpixel((256, 256))[3], 0)  # centre transparent
        edge = round(256 - 256 * 250 / 256)  # the ring's left edge on the middle row
        r, g, b, a = max((img.getpixel((x, 256)) for x in range(edge - 4, edge + 8)), key=lambda p: p[3])
        self.assertGreater(a, 150)
        self.assertGreater(r, 200)
        self.assertLess(g, 100)

    def test_gate_ring_picture(self):
        from PIL import Image
        self.assertEqual(markers.GATE_COLOR, (70, 230, 110, 150))
        img = Image.open(io.BytesIO(markers.gate_tga()))
        self.assertEqual((img.size, img.mode), ((512, 512), "RGBA"))
        self.assertEqual(img.getpixel((256, 256))[3], 0)  # centre transparent
        middle = round(256 - 256 * 250 / 256 + 9 / 2)  # middle of the ring's width, left side of the middle row
        for got, want in zip(img.getpixel((middle, 256)), markers.GATE_COLOR):
            self.assertAlmostEqual(got, want, delta=3)  # smoothing may round by a step or two
        self.assertEqual(img.getpixel((middle + 12, 256))[3], 0)  # a ring, not a disc
        self.assertEqual(hashlib.sha256(markers.ring_tga()).hexdigest(), RING_SHA256)

    def test_gate_ini(self):
        self.assertEqual(markers.GATE_TEXTURE, "PRIV_GateRing")
        text = markers.gate_ini([600, 600, 650])
        names = re.findall(r"^Object (\S+)$", text, re.M)
        self.assertEqual(names, ["PRIVGateRing600", "PRIVGateRing650"])
        self.assertEqual(names, [markers.gate_type(600), markers.gate_type(650)])
        self.assertNotIn("ParticleSysBone", text)
        for d, block in zip((600, 650), re.split(r"^Object ", text, flags=re.M)[1:]):
            self.assertIn(f"; Chaos Private Tweaks defense plan: green ring of {d} at a gate with open tasks\n", block)
            kindof = re.search(r"^\s*KindOf\s*=\s*(.*)$", block, re.M).group(1).split()
            for k in ("FS_FAKE", "INERT", "UNATTACKABLE", "NO_COLLIDE"):
                self.assertIn(k, kindof)
            self.assertNotIn("SELECTABLE", kindof)
            self.assertRegex(block, r"ShadowTexture\s*=\s*PRIV_GateRing\b")
            self.assertRegex(block, rf"ShadowSizeX\s*=\s*{d}\b")
            self.assertRegex(block, rf"ShadowSizeY\s*=\s*{d}\b")
            self.assertRegex(block, r"Model\s*=\s*NVMBuggy_m")
            self.assertRegex(block, r"Body\s*=\s*ImmortalBody")

    def test_map_str_format(self):
        entries = {"PRIV:SWScudBase": "ENEMY SCUD STORM INCOMING - GET OUT OF THE RED RING", "PRIV:SWScudClock": "Scud Storm launch: "}
        text = markers.map_str(entries)
        self.assertEqual(parse_str(text), entries)
        self.assertTrue(all(ord(ch) < 128 for ch in text))

    def test_ring_diameter(self):
        self.assertEqual(markers.ring_diameter(80.0), 175)
        self.assertEqual(markers.ring_diameter(30.0), 100)
        self.assertEqual(markers.ring_diameter(150.0), 300)

    def test_spot_ini_fields(self):
        text = markers.spot_ini()
        self.assertEqual(re.findall(r"^Object (\S+)$", text, re.M), [markers.SPOT_TYPE])
        self.assertEqual(markers.SPOT_TYPE, "PRIVStrikeSpot")
        kindof = re.search(r"^\s*KindOf\s*=\s*(.*)$", text, re.M).group(1).split()
        for k in ("FS_FAKE", "INERT", "UNATTACKABLE", "NO_COLLIDE"):  # INERT: buildings can go on top (BuildAssistant)
            self.assertIn(k, kindof)
        self.assertNotIn("SELECTABLE", kindof)
        self.assertNotIn("ParticleSysBone", text)
        self.assertRegex(text, rf"ShadowTexture\s*=\s*{markers.SPOT_TEXTURE}\b")
        self.assertRegex(text, r"ShadowSizeX\s*=\s*150\b")
        self.assertRegex(text, r"ShadowSizeY\s*=\s*150\b")
        self.assertRegex(text, r"Model\s*=\s*NVMBuggy_m")
        self.assertRegex(text, r"Body\s*=\s*ImmortalBody")

    def test_spot_tga(self):
        from PIL import Image
        img = Image.open(io.BytesIO(markers.spot_tga()))
        self.assertEqual((img.size, img.mode), ((512, 512), "RGBA"))
        r, g, b, a = img.getpixel((256, 256))  # centre dot
        self.assertGreater(a, 150)
        self.assertGreater(r, 200)
        self.assertGreater(g, 120)
        self.assertLess(b, 120)
        radius = 256 * 250 / 256 - 6
        ring = [img.getpixel((round(256 + radius * math.cos(math.radians(t))), round(256 + radius * math.sin(math.radians(t)))))
                for t in range(0, 360, 2)]
        self.assertTrue(any(p[3] > 150 for p in ring))  # dashes
        self.assertTrue(any(p[3] < 30 for p in ring))  # gaps
        self.assertEqual(img.getpixel((256, 150))[3], 0)  # between dot and ring: clear

    def test_labels_and_texts(self):
        self.assertEqual(markers.caption_label("SW Scud", "base"), "PRIV:SWScudBase")
        self.assertEqual(markers.caption_label("PW 3", "far"), "PRIV:PW3Far")
        self.assertEqual(markers.clock_label("SW Scud"), "PRIV:SWScudClock")
        self.assertEqual(markers.long_clock_label("SW Scud"), "PRIV:SWScudLong")
        self.assertEqual(markers.caption_text("SuperweaponScudStorm", "base"),
                         "ENEMY SCUD STORM INCOMING - GET OUT OF THE RED RING")
        self.assertEqual(markers.caption_text("SuperweaponScudStorm", "far"),
                         "ENEMY SCUD STORM INCOMING - LANDS AWAY FROM YOUR BASE")
        self.assertEqual(markers.clock_text("SuperweaponScudStorm"), "Scud Storm launch: ")
        self.assertEqual(markers.long_clock_text("SuperweaponScudStorm"), "Scud Storm: ")


if __name__ == "__main__":
    unittest.main()
