"""The game's logos in HD (tools/game_logos.py): Chaos.picture with transparency, the redrawn general badges, the
sides' crests and the PNG export. Fixtures paint their own pictures; no Chaos or EA picture is stored here."""
import io
import os
import random
import re
import tempfile
import unittest

from PIL import Image, ImageDraw

import build_game_logos
from tests.paths import GAME_DIR, HAVE_CHAOS
from tests.test_unit_lookup import _real_chaos
from tools import bigfile
from tools import cameo_names as cn
from tools import game_logos as gl
from tools import unit_lookup as ul


def _tga(img):
    buf = io.BytesIO()
    img.save(buf, "TGA")
    return buf.getvalue()


def _symbol_badge(full_row=None):
    """A 24x22 lobby badge as the game draws them: a blue fade (inner rows 1-20), a bevel (light top and left, dark
    right and bottom) and a near-black square symbol; `full_row` blacks out one whole inner row as well."""
    img = Image.new("RGB", (24, 22))
    for y in range(1, 21):
        f = (y - 1) / 19
        img.paste((0, round(120 - 60 * f), round(185 - 85 * f)), (1, y, 23, y + 1))
    img.paste((250, 250, 250), (0, 0, 24, 1))
    img.paste((250, 250, 250), (0, 0, 1, 22))
    img.paste((75, 75, 75), (23, 1, 24, 22))
    img.paste((75, 75, 75), (1, 21, 24, 22))
    img.paste((10, 10, 10), (8, 7, 16, 15))
    if full_row is not None:
        img.paste((10, 10, 10), (1, full_row, 23, full_row + 1))
    return img


def _noisy_badge():
    """A badge that is not a tile with a symbol: every pixel a random bright colour."""
    r = random.Random(1)
    img = Image.new("RGB", (24, 22))
    img.putdata([tuple(r.randint(90, 255) for _ in range(3)) for _ in range(24 * 22)])
    return img


def _crest():
    """A crest as the game has them: transparent around, here a red disc on a 100x99 (not square) picture."""
    img = Image.new("RGBA", (100, 99), (0, 0, 0, 0))
    ImageDraw.Draw(img).ellipse((10, 10, 89, 89), fill=(220, 20, 20, 255))
    return img


def _median(colours):
    return tuple(sorted(c[n] for c in colours)[len(colours) // 2] for n in range(3))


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


class ImageTests(unittest.TestCase):
    """The HD badge from a 24x22 one: a symbol badge redrawn, a crest badge on a redrawn tile, anything else crisp."""

    def test_row_without_tile_colour_uses_neighbours(self):
        rows = gl.tile_rows(_symbol_badge(full_row=10))
        want = tuple((a + b) / 2 for a, b in zip(rows[8], rows[10]))
        self.assertLess(sum(abs(a - b) for a, b in zip(rows[9], want)), 30)
        self.assertGreater(max(rows[9]), 60)                                        # not the black row

    def test_crest_colours_are_not_tile(self):     # a crest badge's tile is the blue fade, not the crest's white/red
        src = _symbol_badge()
        fade =[src.getpixel((1, y)) for y in range(1, 21)]
        src.paste((240, 240, 240), (1, 8, 23, 13))         # white wings across the whole tile, rows 8-12
        src.paste((220, 20, 20), (6, 4, 18, 17))           # a red crest over the middle, rows 4-16
        for i, colour in enumerate(gl.tile_rows(src)):
            self.assertLess(sum(abs(a - b) for a, b in zip(colour, fade[i])), 40, f"inner row {i + 1}: {colour}")

    def test_dim_row_does_not_stripe_the_tile(self):     # Salvage's mortar rows: dim tile between the bricks
        src = _symbol_badge()
        fade = [src.getpixel((1, y)) for y in range(1, 21)]
        dim = tuple(round(c * 0.65) for c in fade[8])
        src.paste(dim, (3, 9, 20, 10))
        self.assertLess(sum(abs(a - b) for a, b in zip(gl.tile_rows(src)[8], fade[8])), 25)

    def test_crest_on_tile(self):
        src = _noisy_badge()
        out = gl.tile_with_crest(src, _crest())
        self.assertEqual(out.size, (192, 176))
        r, g, _b, _a = out.getpixel((96, 88))
        self.assertGreater(r, 150)
        self.assertLess(g, 80)
        self.assertEqual(out.getpixel((96, 3))[:3], _median([src.getpixel((x, 0)) for x in range(24)]))   # top bevel
        red = [(x, y) for y in range(176) for x in range(192)
               if out.getpixel((x, y))[0] > 150 and out.getpixel((x, y))[1] < 80]
        width = max(x for x, _ in red) - min(x for x, _ in red)
        height = max(y for _, y in red) - min(y for _, y in red)
        self.assertLessEqual(abs(width - height), 3)                                # not stretched


LOGO_INI = """PlayerTemplate FactionGLA
  Side = GLA
  SideIconImage = GameInfoGLA
End
PlayerTemplate FactionGLAToxinGeneral
  Side = GLAToxinGeneral
  SideIconImage = BadgeToxin
End
MappedImage GameInfoGLA
  Texture = Sym.tga
End
MappedImage BadgeToxin
  Texture = Sym.tga
End
MappedImage SUFactionLogoLg_GLA
  Texture = Crest.tga
End
"""
GLA = ul.General("FactionGLA", "GLA", "GLA (GLA)", "GLA")
TOXIN = ul.General("FactionGLAToxinGeneral", "GLAToxinGeneral", "Toxin (Toxin)", "Toxin")


def _logo_chaos(ini=LOGO_INI):
    """Real Chaos readers on a tiny INI; each texture name paints a fixture picture, Gone.tga is a missing sheet."""
    chaos = cn.Chaos.__new__(cn.Chaos)
    chaos.ini, chaos.strings = cn.parse_ini([ini]), {}
    pictures = {"sym.tga": _symbol_badge, "crest.tga": _crest, "noise.tga": _noisy_badge}

    def picture(md, alpha=False):
        key = md["Texture"].lower()
        if key not in pictures:
            raise KeyError(f"picture sheet {md['Texture']} not found")
        img = pictures[key]()
        return img.convert("RGBA" if alpha else "RGB")
    chaos.picture = picture
    return chaos


class ChaosLogoTests(unittest.TestCase):
    """Each general's HD badge and each side's crest, read from Chaos."""

    def test_side_logo(self):
        crest = gl.side_logo(_logo_chaos(), "GLA")
        self.assertEqual((crest.mode, crest.size), ("RGBA", (100, 99)))
        self.assertIsNone(gl.side_logo(_logo_chaos(), "USA"))                       # no such picture
        gone = LOGO_INI.replace("Texture = Crest.tga", "Texture = Gone.tga")
        self.assertIsNone(gl.side_logo(_logo_chaos(gone), "GLA"))                   # its sheet is missing

    def test_hd_badge(self):
        chaos = _logo_chaos()
        self.assertEqual(gl.hd_badge(chaos, GLA).size, (192, 176))
        self.assertEqual(gl.hd_badge(chaos, TOXIN).size, (192, 176))
        gone = LOGO_INI.replace("MappedImage BadgeToxin\n  Texture = Sym.tga", "MappedImage BadgeToxin\n  Texture = Gone.tga")
        self.assertIsNone(gl.hd_badge(_logo_chaos(gone), TOXIN))
        none = LOGO_INI.replace("  SideIconImage = BadgeToxin\n", "")
        self.assertIsNone(gl.hd_badge(_logo_chaos(none), TOXIN))

    def test_unknown_image_on_known_specialist_keeps_its_pixels(self):
        expected = _symbol_badge().convert("RGBA").resize((96, 88), Image.NEAREST)
        self.assertEqual(gl.hd_badge(_logo_chaos(), TOXIN, k=4).tobytes(), expected.tobytes())

    def test_named_symbol_keeps_tile_colours_and_bevel(self):
        chaos = _logo_chaos(LOGO_INI.replace("BadgeToxin", "GameInfoToxins"))
        src = _symbol_badge()
        out = gl.hd_badge(chaos, TOXIN)
        self.assertEqual((out.mode, out.size), ("RGBA", (192, 176)))
        for y in (3, 9, 17):
            colour = out.getpixel((10, 8 * y + 4))[:3]
            self.assertLess(sum(abs(a - b) for a, b in zip(colour, src.getpixel((1, y)))), 8)
        self.assertEqual(out.getpixel((3, 3))[:3], src.getpixel((0, 0)))

    def test_stealth_rings_stay_closed_at_phone_size(self):
        from math import cos, radians, sin

        chaos = _logo_chaos(LOGO_INI.replace("BadgeToxin", "GameInfoStealth"))
        badge = gl.hd_badge(chaos, TOXIN).resize((96, 88), Image.LANCZOS)
        for r in (14.5, 24, 33.25):
            for degrees in range(0, 360, 5):
                angle = radians(degrees)
                xy = (round(47.5 + r * cos(angle)), round(43.5 + r * sin(angle)))
                self.assertLess(max(badge.getpixel(xy)[:3]), 75, (r, degrees))

    def test_unknown_image_on_base_side_keeps_its_pixels(self):
        chaos = _logo_chaos(LOGO_INI.replace("GameInfoGLA", "NewCrest"))
        self.assertEqual(gl.hd_badge(chaos, GLA).tobytes(), gl.crisp(_symbol_badge()).tobytes())

    def test_base_badge_gets_crest(self):      # a base general's badge is the side's crest on the tile
        chaos = _logo_chaos(LOGO_INI.replace("Texture = Sym.tga", "Texture = Noise.tga"))
        r, g, _b, _a = gl.hd_badge(chaos, GLA).getpixel((96, 88))
        self.assertGreater(r, 150)
        self.assertLess(g, 80)
        self.assertEqual(gl.hd_badge(chaos, TOXIN).convert("RGB").tobytes(),       # not a base side: crisp
                         _noisy_badge().resize((192, 176), Image.NEAREST).tobytes())

    def test_base_badge_without_crest_stays_crisp(self):
        ini = LOGO_INI.replace("Texture = Sym.tga", "Texture = Noise.tga").replace("SUFactionLogoLg_GLA", "Other")
        self.assertEqual(gl.hd_badge(_logo_chaos(ini), GLA).convert("RGB").tobytes(),
                         _noisy_badge().resize((192, 176), Image.NEAREST).tobytes())


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class ChaosRealLogoTests(unittest.TestCase):
    """On the real Chaos v49: 12 symbol badges redrawn, the 3 base generals' badges on their side's crest."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _real_chaos()
        cls.gens = ul.generals(cls.chaos)

    def source(self, g):
        md = dict(cn._fields(self.chaos.ini["MappedImage"][gl.badge_image(self.chaos, g)]["lines"]))
        return self.chaos.picture(md)

    def test_every_general_has_an_hd_badge(self):
        self.assertEqual(len(self.gens), 15)
        for g in self.gens:
            self.assertEqual(gl.hd_badge(self.chaos, g).size, (192, 176), g.side)

    def test_symbol_badges_and_crest_badges(self):
        symbols = set()
        for general in self.gens:
            with self.subTest(side=general.side):
                src = self.source(general)
                out = gl.hd_badge(self.chaos, general)
                if general.side in gl.BASE_SIDES:
                    crest = gl.side_logo(self.chaos, gl.BASE_SIDES[general.side])
                    self.assertEqual(out.tobytes(), gl.tile_with_crest(src, crest).tobytes())
                else:
                    name = gl.badge_image(self.chaos, general)
                    self.assertIn(name, gl.SYMBOLS)
                    symbols.add(gl.SYMBOLS[name])
                    self.assertNotEqual(out.tobytes(), gl.crisp(src).tobytes())
        self.assertEqual(len(symbols), 12)

    def test_three_crests(self):
        for family in ("USA", "China", "GLA"):
            crest = gl.side_logo(self.chaos, family)
            self.assertEqual(crest.mode, "RGBA", family)
            self.assertGreaterEqual(crest.height, 380, family)
            self.assertEqual(crest.getpixel((0, 0))[3], 0, family)                 # transparent around


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class PictureSourceTests(unittest.TestCase):
    """Zero Hour's EnglishZH.big wins over the original Generals' Textures.big for the shell sheets, as in the game:
    the crests and the Air Superiority button (OfficersClub) come from it. Generals' copies of these sheets hold other
    pictures at the same places (its USA slot holds the GLA emblem; OfficersClub was all black, the picture Cameo
    Names painted before 2026-12-05)."""

    def test_english_sheets_win(self):
        chaos = _real_chaos()
        english = os.path.join(GAME_DIR, "EnglishZH.big")
        entries = {e[0].lower(): e[0] for e in bigfile.read_entries(english)}
        for image in ("OfficersClub", "SAFactionLogoLg_US", "SNFactionLogoLg_China", "SUFactionLogoLg_GLA"):
            md = dict(cn._fields(chaos.ini["MappedImage"][image.lower()]["lines"]))
            stem = os.path.splitext(md["Texture"].lower())[0]
            data = bigfile.read_file(english, entries["data\\english\\art\\textures\\" + stem + ".tga"])
            sheet = Image.open(io.BytesIO(data)).convert("RGBA")
            c = {k: int(v) for k, v in re.findall(r"(\w+):\s*(-?\d+)", md["Coords"])}
            sx, sy = sheet.width / int(md["TextureWidth"]), sheet.height / int(md["TextureHeight"])
            want = sheet.crop((round(c["Left"] * sx), round(c["Top"] * sy), round(c["Right"] * sx),
                               round(c["Bottom"] * sy)))
            self.assertEqual(chaos.picture(md, alpha=True).tobytes(), want.tobytes(), image)
        office = chaos.picture(dict(cn._fields(chaos.ini["MappedImage"]["officersclub"]["lines"])))
        self.assertGreater(max(high for _low, high in office.getextrema()), 100)   # not the all-black crop


class ExportTests(unittest.TestCase):
    """build_game_logos.py: the HD set as PNG files."""

    INI = LOGO_INI.replace("  SideIconImage", "  PlayableSide = Yes\n  SideIconImage")

    def test_write_logos_fake(self):
        with tempfile.TemporaryDirectory() as out:
            names = build_game_logos.write_logos(_logo_chaos(self.INI), out)
            self.assertEqual(names, ["badge-GLA.png", "badge-GLAToxinGeneral.png", "crest-GLA.png"])
            for name in names:
                with Image.open(os.path.join(out, name)) as img:
                    self.assertEqual(img.format, "PNG")
                    if name.startswith("badge-"):
                        self.assertEqual(img.size, (192, 176))

    def test_missing_badge_is_skipped(self):
        ini = self.INI.replace("MappedImage BadgeToxin\n  Texture = Sym.tga", "MappedImage BadgeToxin\n  Texture = Gone.tga")
        with tempfile.TemporaryDirectory() as out:
            self.assertEqual(build_game_logos.write_logos(_logo_chaos(ini), out), ["badge-GLA.png", "crest-GLA.png"])

    @unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
    def test_write_logos_real(self):
        with tempfile.TemporaryDirectory() as out:
            names = build_game_logos.write_logos(_real_chaos(), out)
            self.assertEqual(len(names), 18)
            self.assertEqual(sum(n.startswith("crest-") for n in names), 3)


if __name__ == "__main__":
    unittest.main()
