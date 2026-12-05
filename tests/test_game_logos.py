"""The game's logos in HD (tools/game_logos.py): Chaos.picture with transparency, the redrawn general badges, the
sides' crests and the PNG export. Fixtures paint their own pictures; no Chaos or EA picture is stored here."""
import io
import os
import tempfile
import unittest

from PIL import Image

from tools import bigfile
from tools import cameo_names as cn


def _tga(img):
    buf = io.BytesIO()
    img.save(buf, "TGA")
    return buf.getvalue()


class PictureTests(unittest.TestCase):
    """Chaos.picture keeps transparency when asked and finds Zero Hour's english textures (the 388 px crests live in
    EnglishZH.big under Data\\English\\Art\\Textures)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        sheet = Image.new("RGBA", (4, 4), (0, 0, 0, 0))
        for y in range(4):
            for x in range(2):
                sheet.putpixel((x, y), (255, 0, 0, 255))
        bigfile.write_big(os.path.join(cls.tmp.name, "Logos.big"),
                          {"Data\\English\\Art\\Textures\\LogoSheet.tga": _tga(sheet)})

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def chaos(self):
        chaos = cn.Chaos.__new__(cn.Chaos)
        chaos._dirs, chaos._arch, chaos._sheets = (self.tmp.name,), None, {}
        return chaos

    def test_reads_english_textures_with_alpha(self):
        img = self.chaos().picture({"Texture": "LogoSheet.tga"}, alpha=True)
        self.assertEqual((img.mode, img.size), ("RGBA", (4, 4)))
        self.assertEqual(img.getpixel((0, 0)), (255, 0, 0, 255))
        self.assertEqual(img.getpixel((3, 0))[3], 0)

    def test_rgb_by_default(self):
        img = self.chaos().picture({"Texture": "LogoSheet.tga"})
        self.assertEqual(img.mode, "RGB")
        self.assertEqual(img.getpixel((0, 0)), (255, 0, 0))

    def test_coords_crop_with_alpha(self):
        md = {"Texture": "LogoSheet.tga", "TextureWidth": "4", "TextureHeight": "4",
              "Coords": "Left:2 Top:0 Right:4 Bottom:2"}
        img = self.chaos().picture(md, alpha=True)
        self.assertEqual(img.size, (2, 2))
        self.assertEqual({img.getpixel((x, y))[3] for x in range(2) for y in range(2)}, {0})


if __name__ == "__main__":
    unittest.main()
