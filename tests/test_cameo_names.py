import collections
import hashlib
import io
import itertools
import os
import re
import tempfile
import unittest

from fontTools.ttLib import TTFont
from PIL import Image, ImageChops, ImageDraw, ImageFont

from tests.ini_blocks import blocks, fields
from tests.paths import CHAOS_GIB, CTRL_BAR_PRO_GIB, GAME_DIR, HAVE_CHAOS, HAVE_CTRL_BAR_PRO
from tools import bigfile
from tools import cameo_names as cn
from tools import tip_font

CHAOS_DIR = os.path.dirname(CHAOS_GIB)

INI = (b"; Chaos buttons\r\n"
       b"CommandButton Nuke_Build ;comment\r\n"
       b"  Command       = UNIT_BUILD\r\n"
       b"  ButtonImage   = SNNukeCan   ; keep me\r\n"
       b"  TextLabel     = CONTROLBAR:X\r\n"
       b"End\r\n"
       b"\r\n"
       b"CommandButton Other\r\n"
       b"  ButtonImage = SNNukeCan\r\n"
       b"End\r\n")


class PatchButtonsTests(unittest.TestCase):
    def test_patch_changes_only_value(self):
        out = cn.patch_buttons(INI, {"Nuke_Build": "CCN_New"})
        self.assertEqual(out, INI.replace(b"ButtonImage   = SNNukeCan   ; keep me",
                                          b"ButtonImage   = CCN_New   ; keep me"))

    def test_patch_both_copies(self):
        twice = INI + b"CommandButton Nuke_Build\r\n  ButtonImage = SNOld\r\nEnd\r\n"
        out = cn.patch_buttons(twice, {"Nuke_Build": "CCN_New"})
        self.assertEqual(out.count(b"CCN_New"), 2)
        self.assertIn(b"CommandButton Other\r\n  ButtonImage = SNNukeCan\r\n", out)

    def test_patch_keeps_comment_glued_to_value(self):
        # Chaos: "ButtonImage = SASpGunship; until Samm makes a new cameo for this..."
        ini = b"CommandButton G\r\n  ButtonImage       = SASpGunship; until Samm\r\nEnd\r\n"
        self.assertEqual(cn.patch_buttons(ini, {"G": "CCN_SASpGunship"}),
                         b"CommandButton G\r\n  ButtonImage       = CCN_SASpGunship; until Samm\r\nEnd\r\n")

    def test_patch_missing_raises(self):
        with self.assertRaises(KeyError):
            cn.patch_buttons(INI, {"Nope": "CCN_New"})

    def test_patch_other_field_every_copy(self):
        ini = (b"CommandButton B\r\n  DescriptLabel = CONTROLBAR:Old ; c\r\nEnd\r\n"
               b"CommandButton B\r\n  DescriptLabel   = CONTROLBAR:Old2\r\nEnd\r\n")
        out = cn.patch_buttons(ini, {"B": "CCN_TIP:B"}, "DescriptLabel")
        self.assertEqual(out, ini.replace(b"CONTROLBAR:Old2", b"CCN_TIP:B").replace(b"CONTROLBAR:Old ", b"CCN_TIP:B "))

    def test_patch_other_field_missing_raises(self):
        with self.assertRaises(KeyError):
            cn.patch_buttons(INI, {"Other": "CCN_TIP:Other"}, "DescriptLabel")

    def test_add_field_before_end(self):              # Nuke_Build has no DescriptLabel (Chaos's Summon the Balrog)
        out = cn.add_field(INI, {"Nuke_Build": "CCN_TIP:Nuke_Build"}, "DescriptLabel")
        self.assertEqual(out, INI.replace(b"CONTROLBAR:X\r\nEnd\r\n",
                                          b"CONTROLBAR:X\r\n  DescriptLabel = CCN_TIP:Nuke_Build\r\nEnd\r\n", 1))

    def test_add_field_before_a_last_end_without_line_end(self):     # Chaos's Balrog: the file's last button
        ini = b"CommandButton B\r\n  Command = UNIT_BUILD\r\nEnd"
        self.assertEqual(cn.add_field(ini, {"B": "x"}, "DescriptLabel"),
                         b"CommandButton B\r\n  Command = UNIT_BUILD\r\n  DescriptLabel = x\r\nEnd")

    def test_add_field_refuses_missing_or_present(self):
        with self.assertRaises(KeyError):
            cn.add_field(INI, {"Nope": "x"}, "DescriptLabel")
        with self.assertRaises(KeyError):
            cn.add_field(INI, {"Other": "x"}, "ButtonImage")


class LayoutTests(unittest.TestCase):
    def test_layout_inside_and_apart(self):
        pos = cn.layout(list(range(170)))
        self.assertEqual(sorted({s for s, _l, _t in pos.values()}), [0, 1, 2])  # 80 per sheet
        w, h = cn.CELL
        for s, group in itertools.groupby(sorted(pos.values()), key=lambda p: p[0]):
            rects = [(l, t, l + w, t + h) for _s, l, t in group]
            for r in rects:
                self.assertTrue(0 <= r[0] and 0 <= r[1] and r[2] <= cn.SHEET and r[3] <= cn.SHEET, r)
            for a, b in itertools.combinations(rects, 2):  # at least a 2 px gap: no bleeding when filtered
                self.assertTrue(a[2] + 2 <= b[0] or b[2] + 2 <= a[0] or a[3] + 2 <= b[1] or b[3] + 2 <= a[1], (a, b))

    def test_mapped_images_ini_parses(self):
        text = cn.mapped_images_ini([("CCN_SNNukeCan", 3, 2, 4)])
        self.assertEqual(fields(blocks(text, "MappedImage")["CCN_SNNukeCan"]),
                         [("Texture", "CCN_Cameos_03.tga"), ("TextureWidth", "1024"), ("TextureHeight", "1024"),
                          ("Coords", "Left:2 Top:4 Right:122 Bottom:100"), ("Status", "NONE")])


class PaintTests(unittest.TestCase):
    GRAY = (128, 128, 128)

    def test_paint_size_strip_icon(self):
        out = cn.paint(Image.new("RGB", (60, 48), self.GRAY), "Nuke Cannon", "Vehicle")
        self.assertEqual((out.mode, out.size), ("RGB", cn.CELL))
        w, h = out.size
        self.assertEqual(out.getpixel((2, 2)), self.GRAY)                    # top left untouched
        self.assertLess(out.getpixel((1, h - 2))[0], 100)                    # dark name strip at the bottom
        badge = [out.getpixel((x, y))[0] for x in range(w - 20, w) for y in range(0, 20)]
        self.assertGreater(max(badge), 240)                                  # white icon top right
        self.assertLess(min(badge), 100)                                     # on a dark badge

    def test_new_icons_drawn(self):
        for kind in ("General", "Superweapon", "Upgrade"):
            out = cn.paint(Image.new("RGB", (60, 48), self.GRAY), "X", kind)
            w, _h = out.size
            badge = [out.getpixel((x, y))[0] for x in range(w - 20, w) for y in range(0, 20)]
            self.assertGreater(max(badge), 240, kind)                            # white icon
            self.assertLess(min(badge), 100, kind)                               # on a dark badge

    def test_no_icon_for_other(self):
        out = cn.paint(Image.new("RGB", (60, 48), self.GRAY), "Balrog", "Other")
        w, _h = out.size
        self.assertEqual({out.getpixel((x, y)) for x in range(w - 20, w) for y in range(0, 20)}, {self.GRAY})

    def test_big_picture_scaled_to_cell(self):
        self.assertEqual(cn.paint(Image.new("RGB", (515, 424), self.GRAY), "Nuke Site", "Building").size, cn.CELL)

    def test_two_lines_only_when_needed(self):
        d = ImageDraw.Draw(Image.new("RGB", cn.CELL))
        target = round(cn.CELL[1] * cn.TEXT)
        self.assertEqual(len(cn.fit(d, "Nuke Cannon", cn.CELL[0] - 4, target)[1]), 1)
        self.assertEqual(cn.fit(d, "Turbo Nuke Cannon of Doom", cn.CELL[0] - 4, target)[1],
                         ["Turbo Nuke", "Cannon of Doom"])


class ClassicTests(unittest.TestCase):
    """Classic look: Tiny5 pixel capitals, 1 px right shadow, dark band (design 2026-11-27)."""
    GRAY = (128, 128, 128)

    def test_lines_wrap_and_break(self):
        self.assertEqual(cn.classic_lines("Battlemaster"), ["BATTLEMASTER"])
        self.assertEqual(cn.classic_lines("Mother Of All Bombs"), ["MOTHER OF", "ALL BOMBS"])
        self.assertEqual(cn.classic_lines("Spy Satellite"), ["SPY SATELLITE"])
        self.assertEqual(cn.classic_lines("Fortification"), ["FORTIFICATION"])        # fits: no stray hyphen
        self.assertEqual(cn.classic_lines("Countermeasures"), ["COUNTER-", "MEASURES"])
        self.assertEqual(cn.classic_lines("Deconstruction"), ["DE-", "CONSTRUCTION"])
        self.assertEqual(cn.classic_lines("Rider 2 Test | Anti-Infantry Gun"), ["RIDER 2 TEST |", "ANTI-INFANTRY", "GUN"])

    def test_hyphenated_word_that_fits_stays_whole(self):
        # final review 2026-11-27: greedy filling split "HUMM-" / "VEE" although HUMM-VEE fits on the next line
        self.assertEqual(cn.classic_lines("Alpha Humm-Vee"), ["ALPHA", "HUMM-VEE"])
        self.assertEqual(cn.classic_lines("Turbo Mini-Gunner"), ["TURBO", "MINI-GUNNER"])
        self.assertEqual(cn.classic_lines("Deploy Anti-Tank Mechs"), ["DEPLOY", "ANTI-TANK", "MECHS"])

    def test_width_counts_the_shadow(self):
        self.assertEqual(cn.classic_width("BATTLEMASTER"), 58)

    def test_paint_classic(self):
        out = cn.paint_classic(Image.new("RGB", (60, 48), self.GRAY), "Nuke Cannon", "Vehicle")
        self.assertEqual((out.mode, out.size), ("RGB", cn.CELL))
        w, h = out.size
        self.assertEqual(out.getpixel((2, 2)), self.GRAY)                    # top left untouched
        caption = [out.getpixel((x, y)) for x in range(w) for y in range(84, 94)]
        self.assertTrue(any(min(p) > 240 for p in caption))                  # white letters
        self.assertTrue(any(max(p) < 30 for p in caption))                   # black shadow
        self.assertLess(out.getpixel((0, h - 1))[0], 100)                    # dark band
        self.assertFalse(any(min(out.getpixel((x, y))) > 240 for x in (0, 1, w - 2, w - 1) for y in range(h)))
        badge = [out.getpixel((x, y))[0] for x in range(w - 20, w) for y in range(0, 20)]
        self.assertGreater(max(badge), 240)                                  # same icon badge as the modern look
        self.assertLess(min(badge), 100)


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class ClassicChaosNamesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        entries, _ = cn.collect(cn.Chaos(CHAOS_DIR, GAME_DIR))
        cls.names = sorted({e.name for e in entries})

    def test_every_character_has_a_letter(self):
        missing = cn.classic_pixels("")                                # Tiny5's "no such letter" box
        for ch in sorted({ch for n in self.names for ch in n.upper()} - {" "}):
            px = cn.classic_pixels(ch)
            self.assertTrue(px and px != missing, repr(ch))

    def test_every_name_fits(self):
        counts = collections.Counter()
        for name in self.names:
            lines = cn.classic_lines(name)
            counts[len(lines)] += 1
            for line in lines:
                self.assertLessEqual(cn.classic_width(line), cn.MAX_LINE, (name, line))
            self.assertGreaterEqual(cn.GRID[1] - cn.LINE_STEP * len(lines), 10, name)   # top row below the badge
        # 2026-11-29 tidy: the 3-line "Rider N Test | ..." names became 1-2 lines (was {1: 358, 2: 446, 3: 71, ...})
        self.assertEqual(dict(counts), {1: 359, 2: 449, 3: 67, 4: 7, 5: 1})


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class RedrawChaosNamesTests(unittest.TestCase):
    """Every name drawn on a redrawn Chaos picture fits in all three looks, as the button names do (final review:
    captured tech buildings' sentence-long names did not)."""

    @classmethod
    def setUpClass(cls):
        chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)
        _entries, skipped = cn.collect(chaos)
        cls.names = sorted({r.name for r in cn.collect_redraws(chaos, skipped)[0]})

    def test_every_name_fits(self):
        w, h = cn.CELL
        draw = ImageDraw.Draw(Image.new("RGB", cn.CELL))
        for name in self.names:
            font, lines = cn.fit(draw, name, w - 4, round(h * cn.TEXT))                      # Modern
            for line in lines:
                self.assertLessEqual(draw.textlength(line, font=font), w - 4, (name, line))
            lines = cn.classic_lines(name)                                                  # Classic
            for line in lines:
                self.assertLessEqual(cn.classic_width(line), cn.MAX_LINE, (name, line))
            self.assertGreaterEqual(cn.GRID[1] - cn.LINE_STEP * len(lines), 10, name)        # below the badge
            size, lines = cn.tactical_fit(name)                                             # Tactical
            font = ImageFont.truetype(cn.TACTICAL_FONT, size)
            for line in lines:
                self.assertLessEqual(font.getlength(line), w - 4, (name, line))

    def test_every_character_has_a_letter(self):
        missing = cn.classic_pixels("")
        for ch in sorted({ch for n in self.names for ch in n.upper()} - {" "}):
            px = cn.classic_pixels(ch)
            self.assertTrue(px and px != missing, repr(ch))


def _white_box(img):
    """Bounding box (x0, y0, x1, y1; x1 and y1 exclusive) of the pixels whose three channels are all over 200."""
    r, g, b = img.convert("RGB").split()
    return ImageChops.darker(ImageChops.darker(r, g), b).point(lambda v: 255 if v > 200 else 0).getbbox()


class TacticalTests(unittest.TestCase):
    """Tactical look: Rajdhani Bold, wrap before shrink, Modern's strip (design 2026-11-27)."""
    GRAY = (128, 128, 128)

    def test_wrap_before_shrink(self):
        self.assertEqual(cn.tactical_fit("Battlemaster"), (15, ["Battlemaster"]))
        self.assertEqual(cn.tactical_fit("Mother Of All Bombs"), (15, ["Mother Of", "All Bombs"]))
        self.assertEqual(cn.tactical_fit("Burton's Special Equipment"), (15, ["Burton's Special", "Equipment"]))
        self.assertEqual(cn.tactical_fit("Self Sustained Nuclear Reaction Warheads"),
                         (12, ["Self Sustained Nuclear", "Reaction Warheads"]))

    def test_one_long_word_shrinks_on_one_line(self):
        word = "Antidisestablishmentarianism"                          # 190 px at 15, 112 px at 9
        self.assertEqual(cn.tactical_fit(word), (9, [word]))
        out = cn.paint_tactical(Image.new("RGB", (60, 48), (128, 0, 128)), word, "")
        bb = _white_box(out)
        self.assertTrue(bb[0] >= 1 and bb[2] <= cn.CELL[0] - 1, bb)

    def test_paint_tactical(self):
        out = cn.paint_tactical(Image.new("RGB", (60, 48), self.GRAY), "Nuke Cannon", "Vehicle")
        self.assertEqual((out.mode, out.size), ("RGB", cn.CELL))
        w, h = out.size
        self.assertEqual(out.getpixel((2, 2)), self.GRAY)                    # top left untouched
        self.assertLess(out.getpixel((1, h - 2))[0], 100)                    # dark strip
        bb = _white_box(out.crop((0, 20, w, h)))                             # below the badge: white letters only
        self.assertTrue(bb and bb[1] + 20 >= h - 20 and bb[3] + 20 <= h - 1, bb)   # in the strip
        badge = [out.getpixel((x, y))[0] for x in range(w - 20, w) for y in range(0, 20)]
        self.assertGreater(max(badge), 240)                                  # same icon badge as the modern look
        self.assertLess(min(badge), 100)


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class TacticalChaosNamesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        entries, _ = cn.collect(cn.Chaos(CHAOS_DIR, GAME_DIR))
        cls.names = sorted({e.name for e in entries})

    def test_every_name_fits(self):
        lines_count, sizes = collections.Counter(), collections.Counter()
        for name in self.names:
            size, lines = cn.tactical_fit(name)
            lines_count[len(lines)] += 1
            sizes[size] += 1
            font = ImageFont.truetype(cn.TACTICAL_FONT, size)
            for line in lines:
                self.assertLessEqual(font.getlength(line), cn.CELL[0] - 4, (name, line))
        # 2026-11-29 tidy: Anti-Infantry Gun, Anti-Tank Cannon and Flak Cannon (rider labels dropped) fit on one line
        self.assertEqual(dict(lines_count), {1: 658, 2: 225})
        # 2026-11-29 tidy: "Rider 3 Test | Anti-Infantry Cannon" (13) and "Rider 5 Test | Heavy Machine Gun" (14) lost
        # their test labels and fit at full size (was {15: 876, 14: 3, 13: 2, 12: 1, 11: 1})
        self.assertEqual(dict(sizes), {15: 878, 14: 2, 13: 1, 12: 1, 11: 1})

    def test_no_letter_clipped(self):
        w, h = cn.CELL
        for name in self.names:
            bb = _white_box(cn.paint_tactical(Image.new("RGB", (60, 48), (128, 0, 128)), name, ""))
            self.assertTrue(bb, name)
            self.assertTrue(bb[0] >= 1 and bb[2] <= w - 1 and bb[3] <= h - 1, (name, bb))   # 1 px from the edges
            self.assertGreaterEqual(bb[1], h - 32, name)                     # inside a two-line strip, below the badge

    def test_every_character_has_a_letter(self):
        font = ImageFont.truetype(cn.TACTICAL_FONT, cn.TACTICAL_PX)

        def mask(ch):
            im = Image.new("L", (40, 40), 0)
            ImageDraw.Draw(im).text((10, 5), ch, font=font, fill=255)
            return im.tobytes()

        missing = mask("")                                         # Rajdhani's "no such letter" box
        for ch in sorted({ch for n in self.names for ch in n} - {" "}):
            m = mask(ch)
            self.assertTrue(any(m) and m != missing, repr(ch))


class AttackBadgeTests(unittest.TestCase):
    """Part 2: sky over ground, top left (user's pick F4, 2026-11-29)."""
    GRAY = (128, 128, 128, 255)

    def base(self):
        return Image.new("RGBA", cn.CELL, self.GRAY)

    def tile(self, img, row):               # row 0 = air tile, 1 = ground tile
        return [img.getpixel((x, y)) for x in range(3, 18) for y in range(3 + 16 * row, 18 + 16 * row)]

    def test_no_hit_no_change(self):
        self.assertEqual(cn.attack_badge(self.base(), None).tobytes(), self.base().tobytes())

    def test_stays_in_its_box(self):
        for hit in itertools.product(("now", "later", "off"), repeat=2):
            if hit != ("off", "off"):
                out = cn.attack_badge(self.base(), hit)
                bb = ImageChops.difference(out.convert("RGB"), self.base().convert("RGB")).getbbox()
                self.assertTrue(bb[0] >= 1 and bb[1] >= 1 and bb[2] <= 21 and bb[3] <= 37, (hit, bb))

    def test_now_tiles_filled_with_a_dark_silhouette(self):
        out = cn.attack_badge(self.base(), ("now", "now"))
        air, ground = self.tile(out, 0), self.tile(out, 1)
        self.assertGreater(sum(1 for r, g, b, _a in air if b > r + 60), 100)        # sky blue tile
        self.assertGreater(sum(1 for r, g, b, _a in ground if r > b + 100), 100)    # amber tile
        for t in (air, ground):
            self.assertGreater(sum(1 for p in t if max(p[:3]) < 40), 15)            # near-black jet (19) / tank (29)

    def test_later_tile_outlined(self):
        air = self.tile(cn.attack_badge(self.base(), ("later", "off")), 0)
        self.assertGreater(sum(1 for r, g, b, _a in air if b > r + 60), 20)         # outline + coloured jet
        self.assertEqual(sum(1 for p in air if max(p[:3]) < 40), 0)                 # not filled

    def test_off_tile_dim(self):
        ground = self.tile(cn.attack_badge(self.base(), ("now", "off")), 1)
        self.assertTrue(all(max(p[:3]) - min(p[:3]) <= 12 for p in ground))        # no colour
        self.assertTrue(any(p[0] >= 75 for p in ground))                            # dim tank on the dark box

    def test_painters_draw_it(self):
        img = Image.new("RGB", (60, 48), (128, 128, 128))
        for style, painter in cn.PAINTERS.items():
            bb = ImageChops.difference(painter(img, "Tank", "Vehicle"),
                                       painter(img, "Tank", "Vehicle", ("off", "now"))).getbbox()
            self.assertTrue(bb and bb[2] <= 21 and bb[3] <= 37, (style, bb))

    # stealth tiles beside the can-hit tiles (2026-12-06 stealth + seats design, user's pick "C: 2x2 block")
    FINGERPRINTS = {   # sha256(attack_badge(gray CELL, hit).tobytes())[:16], recorded 2026-12-06 before this round
        ("now", "now"): "8f9f1ebcaadc3db8", ("now", "later"): "cf068025bec13087", ("now", "off"): "d35a577a1099ab19",
        ("later", "now"): "6fb28f759207c684", ("later", "later"): "96120a870415544d",
        ("later", "off"): "61ca34d57c585aa9", ("off", "now"): "1887740ae38c12c9", ("off", "later"): "76784c007fcb4247"}

    def test_can_hit_badge_unchanged(self):
        for hit, digest in self.FINGERPRINTS.items():
            for stealth in ((), (None,)):
                out = cn.attack_badge(self.base(), hit, *stealth)
                self.assertEqual(hashlib.sha256(out.tobytes()).hexdigest()[:16], digest, (hit, stealth))

    def stile(self, img, col, row):     # 15 x 15 tile at x = 3 + 16 * col, y = 3 + 16 * row
        return [img.getpixel((x, y)) for x in range(3 + 16 * col, 18 + 16 * col)
                for y in range(3 + 16 * row, 18 + 16 * row)]

    def test_stealth_beside_can_hit(self):
        out = cn.attack_badge(self.base(), ("off", "now"), ("now", "now"))
        eye, ghost = self.stile(out, 1, 0), self.stile(out, 1, 1)
        self.assertGreater(sum(1 for r, g, b, _a in eye if g > r + 60 and g > b + 60), 100)      # green tile
        self.assertGreater(sum(1 for r, g, b, _a in ghost if b > g + 60 and r > g + 20), 100)    # violet tile
        for t in (eye, ghost):
            self.assertGreater(sum(1 for p in t if max(p[:3]) < 40), 10)                       # dark icon
        bb = ImageChops.difference(out.convert("RGB"), self.base().convert("RGB")).getbbox()
        self.assertTrue(bb[0] >= 1 and bb[1] >= 1 and bb[2] <= 37 and bb[3] <= 37, bb)

    def test_stealth_later_outlined_off_not_drawn(self):
        out = cn.attack_badge(self.base(), ("now", "now"), ("off", "later"))
        eye, ghost = self.stile(out, 1, 0), self.stile(out, 1, 1)
        self.assertEqual(sum(1 for r, g, b, _a in eye if g > r + 60), 0)                         # off: no eye
        self.assertGreater(sum(1 for r, g, b, _a in ghost if b > g + 60), 20)                    # outline + icon
        self.assertEqual(sum(1 for p in ghost if max(p[:3]) < 40), 0)                           # not filled

    def test_stealth_without_hit_narrow_block(self):
        out = cn.attack_badge(self.base(), None, ("now", "later"))
        self.assertGreater(sum(1 for r, g, b, _a in self.stile(out, 0, 0) if g > r + 60), 100)  # eye in column 1
        bb = ImageChops.difference(out.convert("RGB"), self.base().convert("RGB")).getbbox()
        self.assertTrue(bb[2] <= 21 and bb[3] <= 37, bb)

    def test_painters_draw_stealth(self):
        img = Image.new("RGB", (60, 48), (128, 128, 128))
        for style, painter in cn.PAINTERS.items():
            bb = ImageChops.difference(painter(img, "Tank", "Vehicle", ("off", "now")),
                                       painter(img, "Tank", "Vehicle", ("off", "now"), ("now", "off"))).getbbox()
            # right of the can-hit tiles (they end at x = 17); x 18-20 is the narrow box's rounded right edge,
            # which the wider block covers
            self.assertTrue(bb and bb[0] >= 18 and bb[2] <= 37 and bb[3] <= 37, (style, bb))


class LowPowerBadgeTests(unittest.TestCase):
    """The top-right icon badge turns yellow on what switches off when power runs low (2026-12-16 low-power design,
    user's idea "house icon on top-right give the color", user's pick "Yellow")."""
    GRAY = (128, 128, 128, 255)
    FINGERPRINTS = {   # sha256(_badge(gray CELL, kind).tobytes())[:16], recorded 2026-12-16 before this round
        "Building": "eb3020936c630e69", "Infantry": "d0d1940a1603cf2e", "Vehicle": "a4439c72d36fd3fc",
        "Aircraft": "f52e96bbdf874248", "Upgrade": "7e9a531da47cbf20", "General": "623c7346f3cdc8d5",
        "Superweapon": "c244fa0160f8a34e"}

    def base(self):
        return Image.new("RGBA", cn.CELL, self.GRAY)

    def corner(self, img):                  # inside the icon badge box, top right (18 px wide at CELL 120 x 96)
        w = cn.CELL[0]
        return [img.getpixel((x, y))[:3] for x in range(w - 18, w - 1) for y in range(2, 19)]

    @staticmethod
    def yellow(px):
        return sum(1 for r, g, b in px if r > 220 and g > 180 and b < 120)

    def test_unpowered_badges_unchanged(self):
        for kind, digest in self.FINGERPRINTS.items():
            for power in ((), (False,), (None,)):
                out = cn._badge(self.base(), kind, *power)
                self.assertEqual(hashlib.sha256(out.tobytes()).hexdigest()[:16], digest, (kind, power))

    def test_powered_badge_yellow_with_dark_icon(self):
        for kind in ("Building", "Infantry", "Vehicle", "Aircraft"):
            px = self.corner(cn._badge(self.base(), kind, True))
            self.assertGreater(self.yellow(px), 100, kind)                          # yellow box
            self.assertGreater(sum(1 for p in px if max(p) < 40), 15, kind)          # dark icon (tank: 24)
            self.assertEqual(self.yellow(self.corner(cn._badge(self.base(), kind))), 0, kind)

    def test_powered_badge_stays_in_its_box(self):
        out = cn._badge(self.base(), "Building", True)
        bb = ImageChops.difference(out.convert("RGB"), self.base().convert("RGB")).getbbox()
        self.assertTrue(bb[0] >= cn.CELL[0] - 20 and bb[1] >= 1 and bb[3] <= 20, bb)

    def test_no_icon_no_badge(self):
        self.assertEqual(cn._badge(self.base(), "", True).tobytes(), self.base().tobytes())

    def test_painters_colour_only_the_badge(self):
        img = Image.new("RGB", (60, 48), (128, 128, 128))
        for style, painter in cn.PAINTERS.items():
            plain = painter(img, "Gattling Cannon", "Building", ("now", "now"), ("now", "off"))
            powered = painter(img, "Gattling Cannon", "Building", ("now", "now"), ("now", "off"), True)
            bb = ImageChops.difference(plain, powered).getbbox()
            self.assertTrue(bb and bb[0] >= cn.CELL[0] - 20 and bb[3] <= 20, (style, bb))
            self.assertGreater(self.yellow(self.corner(powered)), 100, style)


class ParseIniTests(unittest.TestCase):
    def test_end_in_capitals_closes_block(self):
        # Chaos ends 60 command sets with END; the game stops there, so must we (else the next set is swallowed)
        ini = cn.parse_ini(["CommandSet A\n  1 = X\nEND\n\nCommandSet B\n  1 = Y\nEnd\n"])
        self.assertEqual([fields(ini["CommandSet"][k]["lines"]) for k in ("a", "b")], [[("1", "X")], [("1", "Y")]])

    def test_indented_object_and_weapon_headers(self):
        # the game reads a header after spaces (Chaos's " Object FundamentalistDummy1", " Weapon NapalmPuddleFireField",
        # " Object GoreExplosionBloodBits"); the object before must not swallow it
        ini = cn.parse_ini(["Object A\n  VisionRange = 1\nEnd\n Object B\n  BuildVariations = C\n End\n"
                            " Object C\n  VisionRange = 3\nEnd\n Weapon W\n  AttackRange = 5\n End\n"
                            "Object D\n  WeaponSet\n    Weapon = PRIMARY W\n  End\nEnd\n"])
        self.assertEqual(sorted(ini["Object"]), ["a", "b", "c", "d"])
        self.assertEqual(fields(ini["Object"]["a"]["lines"]), [("VisionRange", "1")])
        self.assertEqual(fields(ini["Object"]["c"]["lines"]), [("VisionRange", "3")])
        self.assertEqual(fields(ini["Weapon"]["w"]["lines"]), [("AttackRange", "5")])


FAKE_INI = """
Weapon TGun
  AttackRange = 100.0
End
Object Tank
  KindOf = VEHICLE SELECTABLE
  CommandSet = TankSet
  WeaponSet
    Conditions = None
    Weapon = PRIMARY TGun
  End
  Behavior = StealthDetectorUpdate ModuleTag_Detect
    DetectionRange = 200
  End
End

Object SWSite
  KindOf = STRUCTURE FS_SUPERWEAPON
  Behavior = OCLSpecialPower ModuleTag_Nuke
    SpecialPowerTemplate = SP_Nuke
  End
End

PlayerTemplate FactionX
  PurchaseScienceCommandSetRank1 = SciSet
  SpecialPowerShortcutCommandSet = ShortSet
End

CommandSet TankSet
  1 = Cmd_BuildTank
  2 = Cmd_Stop
  3 = Cmd_Power
  4 = Cmd_Nuke
  5 = Cmd_UpPaid
  6 = Cmd_UpFree
End
CommandSet UnusedSet
  1 = Cmd_Unused
End
CommandSet SciSet
  1 = Cmd_Sci
  2 = Cmd_SciNoName
End
CommandSet ShortSet
  1 = Cmd_Short
  2 = Cmd_Para
End

CommandButton Cmd_BuildTank
  Command = UNIT_BUILD
  Object = Tank
  TextLabel = CONTROLBAR:Tank
  ButtonImage = PicTank
End
CommandButton Cmd_Stop
  Command = STOP
  TextLabel = CONTROLBAR:Stop
  ButtonImage = PicStop
End
CommandButton Cmd_Power
  Command = SPECIAL_POWER
  TextLabel = CONTROLBAR:Power
  ButtonImage = PicPower
End
CommandButton Cmd_Unused
  Command = SPECIAL_POWER
  TextLabel = CONTROLBAR:Power
  ButtonImage = PicPower
End
CommandButton Cmd_Sci
  Command = PURCHASE_SCIENCE
  Science = SCIENCE_Foo
  TextLabel = CONTROLBAR:WrongName
  ButtonImage = PicSci
End
CommandButton Cmd_SciNoName
  Command = PURCHASE_SCIENCE
  Options = SCRIPT_ONLY
  Science = SCIENCE_NoName
  TextLabel = CONTROLBAR:Moab
  ButtonImage = PicSci
End
CommandButton Cmd_Short
  Command = SPECIAL_POWER_FROM_SHORTCUT
  TextLabel = CONTROLBAR:Power
  ButtonImage = PicPower
End
CommandButton Cmd_Nuke
  Command = SPECIAL_POWER
  SpecialPower = SP_Nuke
  TextLabel = CONTROLBAR:Power
  ButtonImage = PicPower
End
CommandButton Cmd_Para
  Command = SPECIAL_POWER_FROM_SHORTCUT
  SpecialPower = SP_Para
  TextLabel = CONTROLBAR:Power
  ButtonImage = PicPower
End
CommandButton Cmd_UpPaid
  Command = PLAYER_UPGRADE
  Upgrade = Up_Paid
  TextLabel = CONTROLBAR:Power
  ButtonImage = PicPower
End
CommandButton Cmd_UpFree
  Command = OBJECT_UPGRADE
  Upgrade = Up_Free
  TextLabel = CONTROLBAR:Power
  ButtonImage = PicPower
End

SpecialPower SP_Nuke
  ReloadTime = 1000
End
SpecialPower SP_Para
  RequiredScience = SCIENCE_Foo
End
Upgrade Up_Paid
  BuildCost = 500
End
Upgrade Up_Free
  BuildCost = 0
End

Science SCIENCE_Foo
  DisplayName = SCIENCE:Foo
End
Science SCIENCE_NoName
  IsGrantable = Yes
End
""" + "".join(f"MappedImage {p}\n  Texture = T.tga\nEnd\n" for p in ("PicTank", "PicStop", "PicPower", "PicSci"))

FAKE_STRINGS = {"controlbar:tank": "&Tank", "controlbar:stop": "STAHP", "controlbar:power": "Fuel Air Bomb",
                "controlbar:wrongname": "Wrong", "science:foo": "Foo Strike",
                "controlbar:moab": "Mother Of All &Bombs"}


class CollectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        chaos = cn.Chaos.__new__(cn.Chaos)          # real Chaos methods on a tiny INI instead of the archives
        chaos.ini, chaos.strings = cn.parse_ini([FAKE_INI]), FAKE_STRINGS
        entries, cls.skipped = cn.collect(chaos)
        cls.by_button = {e.button: (e.name, e.kind, e.picture) for e in entries}
        cls.hits = {e.button: e.hit for e in entries}
        cls.entries = {e.button: e for e in entries}

    def test_entry_carries_stealth(self):                  # 2026-12-06 stealth + seats design
        self.assertEqual(self.entries["Cmd_BuildTank"].stealth, ("now", "off"))      # the tank sees stealth
        self.assertIsNone(self.entries["Cmd_Stop"].stealth)                          # not a build button
        self.assertEqual(cn.cell_key(self.entries["Cmd_BuildTank"])[4], ("now", "off"))

    def test_entry_carries_power(self):                    # 2026-12-16 low-power design
        self.assertIs(self.entries["Cmd_BuildTank"].power, False)
        self.assertIsNone(self.entries["Cmd_Stop"].power)                            # not a build button
        chaos = cn.Chaos.__new__(cn.Chaos)
        chaos.ini = cn.parse_ini([FAKE_INI.replace("KindOf = VEHICLE SELECTABLE\n",
                                                   "KindOf = VEHICLE SELECTABLE POWERED\n", 1)])
        chaos.strings = FAKE_STRINGS
        tank = next(e for e in cn.collect(chaos)[0] if e.button == "Cmd_BuildTank")
        self.assertIs(tank.power, True)
        self.assertIs(cn.cell_key(tank)[5], True)

    def test_build_button_carries_what_it_can_hit(self):
        self.assertEqual(self.hits["Cmd_BuildTank"], ("off", "now"))
        self.assertEqual({b for b, h in self.hits.items() if h}, {"Cmd_BuildTank"})

    def test_every_button_of_used_sets(self):
        self.assertEqual(self.by_button["Cmd_BuildTank"], ("Tank", "Vehicle", "PicTank"))
        self.assertEqual(self.by_button["Cmd_Stop"], ("STAHP", "", "PicStop"))          # no kind icon
        self.assertEqual(self.by_button["Cmd_Power"], ("Fuel Air Bomb", "", "PicPower"))

    def test_general_powers_named_from_science(self):
        self.assertEqual(self.by_button["Cmd_Sci"], ("Foo Strike", "General", "PicSci"))

    def test_general_power_without_science_name_uses_its_label(self):
        # Chaos's hidden MOAB/Neutron/Anthrax Beta+Gamma buttons: their science has no DisplayName, but the strip
        # shows their picture once the science is granted (ControlBar.cpp copyImagesFrom), so they need a name too
        self.assertEqual(self.by_button["Cmd_SciNoName"], ("Mother Of All Bombs", "General", "PicSci"))

    def test_power_shortcut_strip_named(self):
        # the strip of power buttons at the screen edge (user, 2026-11-26: Laser General's ICBM, Laser Cannon and
        # Spy Satellite there had no name); Ctrl Bar Pro draws them at 86% of the command bar buttons' size
        self.assertEqual(self.by_button["Cmd_Short"], ("Fuel Air Bomb", "", "PicPower"))

    def test_icon_kinds(self):
        # star = General's Power, lightning = superweapon (power of an FS_SUPERWEAPON building), arrow = paid upgrade
        kinds = {b: v[1] for b, v in self.by_button.items()}
        self.assertEqual((kinds["Cmd_Nuke"], kinds["Cmd_Para"], kinds["Cmd_UpPaid"], kinds["Cmd_UpFree"]),
                         ("Superweapon", "General", "Upgrade", ""))

    def test_unused_buttons_left_out(self):
        self.assertEqual(sorted(self.by_button), ["Cmd_BuildTank", "Cmd_Nuke", "Cmd_Para", "Cmd_Power", "Cmd_Sci",
                                               "Cmd_SciNoName", "Cmd_Short", "Cmd_Stop", "Cmd_UpFree", "Cmd_UpPaid"])
        self.assertEqual(self.skipped, [])


SELECT_ALL_INI = """
PlayerTemplate FactionY
  SpecialPowerShortcutCommandSet = SelectSet
  StartingUnit0 = PowersHolder
  StartingUnit2 = Hero
End
Object PowersHolder
  KindOf = VEHICLE AIRCRAFT NO_SELECT UNATTACKABLE
End
Object Hero
  KindOf = INFANTRY SELECTABLE
End
CommandSet SelectSet
  1 = Cmd_SelectTanks
  2 = Cmd_SelectPowers
  3 = Cmd_SelectHero
End
CommandButton Cmd_SelectHero
  Command = SELECT_ALL_UNITS_OF_TYPE
  Object = Hero
  TextLabel = CONTROLBAR:Tank
  ButtonImage = PicTank
End
CommandButton Cmd_SelectTanks
  Command = SELECT_ALL_UNITS_OF_TYPE
  Object = Tank
  TextLabel = CONTROLBAR:Tank
  ButtonImage = PicTank
End
CommandButton Cmd_SelectPowers
  Command = SELECT_ALL_UNITS_OF_TYPE
  Object = PowersHolder
  TextLabel = CONTROLBAR:Powers
  ButtonImage = PicPower
End
"""


class SelectAllTests(unittest.TestCase):
    """Contra's side strip "select all <unit>" buttons count as that unit's build button for readers that ask
    (Contra: SELECT_ALL_AS_UNITS); the tilde Special Powers menu buttons select a hidden holder and stay name-only
    (2026-12-03 Contra design, user's pick "Like build buttons")."""

    def _reader(self, units):
        chaos = cn.Chaos.__new__(cn.Chaos)
        chaos.ini = cn.parse_ini([FAKE_INI + SELECT_ALL_INI])
        chaos.strings = dict(FAKE_STRINGS, **{"controlbar:powers": "Special Powers &`"})
        if units:
            chaos.SELECT_ALL_AS_UNITS = True
        return chaos

    def _entries(self, chaos):
        return {e.button: e for e in cn.collect(chaos)[0]}

    def _lines(self, chaos, button):
        return cn.button_lines(chaos, dict(cn._fields(chaos.ini["CommandButton"][button.lower()]["lines"])))

    def test_select_all_unit_like_build_button(self):
        chaos = self._reader(units=True)
        got = self._entries(chaos)
        self.assertEqual((got["Cmd_SelectTanks"].kind, got["Cmd_SelectTanks"].hit), ("Vehicle", ("off", "now")))
        self.assertTrue(self._lines(chaos, "Cmd_BuildTank"))
        self.assertEqual(self._lines(chaos, "Cmd_SelectTanks"), self._lines(chaos, "Cmd_BuildTank"))

    def test_select_all_holder_name_only(self):
        chaos = self._reader(units=True)
        e = self._entries(chaos)["Cmd_SelectPowers"]
        self.assertEqual((e.name, e.kind, e.hit), ("Special Powers", "", None))
        self.assertEqual(self._lines(chaos, "Cmd_SelectPowers"), [])

    def test_select_all_selectable_starting_unit(self):
        # Contra's Alshain is a starting unit, not built by a button; the Special Powers holders start too, but
        # cannot be selected (NO_SELECT), so their menu buttons stay name-only (2026-12-03 final review)
        got = self._entries(self._reader(units=True))
        self.assertEqual(got["Cmd_SelectHero"].kind, "Infantry")
        self.assertEqual((got["Cmd_SelectPowers"].kind, got["Cmd_SelectPowers"].hit), ("", None))

    def test_select_all_off_for_chaos(self):
        chaos = self._reader(units=False)
        e = self._entries(chaos)["Cmd_SelectTanks"]
        self.assertEqual((e.kind, e.hit), ("", None))
        self.assertEqual(self._lines(chaos, "Cmd_SelectTanks"), [])


class CleanTests(unittest.TestCase):
    def test_clean_drops_trailing_tilde_hotkey(self):
        # Contra's Special Powers menu button is "Special Powers &`" (hotkey: the tilde key); Chaos's "M.L.E.M&."
        # keeps its dot
        self.assertEqual(cn._clean("Special Powers &`"), "Special Powers")
        self.assertEqual(cn._clean("M.L.E.M&."), "M.L.E.M.")

    def test_line_break_code_becomes_a_space(self):
        # Chaos's CONTROLBAR:CrateDrop is "Crate \n Drop": the game breaks the line there, so the picture must not
        # show the two characters \n (seen on the built pictures, 2026-11-29)
        self.assertEqual(cn._clean("Crate \\n Drop"), "Crate Drop")

    def test_spacing_inside_a_joke_name_kept(self):
        # Chaos's own text stays as written (user, 2026-11-29: "if that the jokes, we adapt to jokes")
        self.assertEqual(cn._clean("M E G A  M A R A U D E R"), "M E G A  M A R A U D E R")

    def test_hotkey_mark_dropped(self):
        self.assertEqual(cn._clean(" Cold Fusion &Reactor "), "Cold Fusion Reactor")

    # Chaos's own slips in its button text are tidied, its spelling is not (user, 2026-11-29: "on chaos own mistake
    # just correct the stray dot or symbol")
    def test_stray_end_dot_dropped(self):
        self.assertEqual([cn._clean(n) for n in ("Scout &Car.", "Taunts.", "Exit taunt menu.")],
                         ["Scout Car", "Taunts", "Exit taunt menu"])

    def test_abbreviation_end_dot_kept(self):
        self.assertEqual([cn._clean(n) for n in ("B.L.T.", "Lockdown M.R.L.S.")], ["B.L.T.", "Lockdown M.R.L.S."])

    def test_space_before_colon_dropped(self):
        self.assertEqual(cn._clean("Military Doctrine : War Wolf"), "Military Doctrine: War Wolf")

    def test_test_label_before_bar_dropped(self):
        # Chaos's rider buttons say "Rider 2 Test | Anti-Infantry Gun": a leftover test label, then the real name
        self.assertEqual(cn._clean("Rider 2 Test | Anti-Infantry &Gun"), "Anti-Infantry Gun")

    def test_spelling_kept(self):
        self.assertEqual(cn._clean("&Camoflauge"), "Camoflauge")


FAKE_UNITS_INI = """
Weapon Gun
  AttackRange = 175.0
  DamageType = ARMOR_PIERCING
End
Weapon Flak
  AttackRange = 290.0
  PrimaryDamage = 0.0001
  DamageType = SMALL_ARMS
  AntiAirborneVehicle = Yes
  AntiGround = No
End
Weapon Marker
  AttackRange = 200.0
  DamageType = STATUS
End
Weapon Cleaner
  AttackRange = 100.0
  DamageType = HAZARD_CLEANUP
End
Weapon Emp
  AttackRange = 150.0
  DamageType = SUBDUAL_VEHICLE
  AntiAirborneVehicle = Yes
End
Weapon ParaGun
  AttackRange = 120.0
  AntiAirborneInfantry = Yes
  AntiGround = No
End
Weapon Boom
  AttackRange = 5.0
End
Weapon Spear
  AttackRange = 37.5
End
Locomotor TankLoco
  Speed = 20
End
Locomotor SwimLoco
  Speed = 99
End

Object Tank
  KindOf = VEHICLE SELECTABLE
  BuildTime = 20.0
  Locomotor = SET_WANDER SwimLoco
  Locomotor = SET_NORMAL TankLoco SwimLoco
  Body = ActiveBody ModuleTag_Body
    MaxHealth = 1100.0
    InitialHealth = 1100.0
  End
  WeaponSet
    Conditions = None
    Weapon = PRIMARY Gun
  End
  WeaponSet
    Conditions = PLAYER_UPGRADE
    Weapon = PRIMARY Gun
    Weapon = SECONDARY Flak
  End
  WeaponSet
    Conditions = CARBOMB
    Weapon = PRIMARY Boom
  End
End
Object Spotter
  KindOf = VEHICLE SELECTABLE
  BuildTime = 10.0
  Body = ActiveBody ModuleTag_Body
    MaxHealth = 300.0
  End
  WeaponSet
    Conditions = None
    Weapon = PRIMARY Marker
    Weapon = SECONDARY Flak
  End
  Behavior = OverlordContain ModuleTag_Turret
    Slots = 1
    AllowInsideKindOf = PORTABLE_STRUCTURE
    PassengersAllowedToFire = Yes
    PayloadTemplateName = SpotterTurret
  End
End
Object SpotterTurret
  KindOf = PORTABLE_STRUCTURE
  WeaponSet
    Conditions = None
    Weapon = PRIMARY Flak
  End
End
Object Medic
  KindOf = VEHICLE SELECTABLE
  WeaponSet
    Conditions = None
    Weapon = PRIMARY Cleaner
  End
End
Object Fake
  KindOf = STRUCTURE
  WeaponSet
    Conditions = None
    Weapon = PRIMARY Boom
    AutoChooseSources = PRIMARY NONE
  End
End
Object Truck
  KindOf = VEHICLE SELECTABLE
  WeaponSet
    Conditions = CARBOMB
    Weapon = PRIMARY Boom
  End
End
Object Bus
  KindOf = VEHICLE SELECTABLE
  Behavior = TransportContain ModuleTag_Bus
    Slots = 8
    PassengersAllowedToFire = Yes
  End
End
Object Soldier
  KindOf = INFANTRY SELECTABLE
  WeaponSet
    Conditions = None
    Weapon = PRIMARY Gun
  End
End
Object AASoldier
  KindOf = INFANTRY SELECTABLE
  WeaponSet
    Conditions = None
    Weapon = PRIMARY flak
  End
End
Object GunBus
  KindOf = VEHICLE SELECTABLE
  Behavior = TransportContain ModuleTag_Bus
    Slots = 8
    PassengersAllowedToFire = Yes
    InitialPayload = AASoldier 1
  End
End
Object Crawler
  KindOf = VEHICLE SELECTABLE
  Behavior = TransportContain ModuleTag_Bus
    Slots = 8
    InitialPayload = Soldier 2
  End
End
Object Bunker
  KindOf = STRUCTURE
  Behavior = GarrisonContain ModuleTag_Garrison
    ContainMax = 5
  End
End
Object Bike
  KindOf = VEHICLE SELECTABLE
  WeaponSet
    Conditions = None
  End
  WeaponSet
    Conditions = WEAPON_RIDER1
    Weapon = PRIMARY Gun
  End
  WeaponSet
    Conditions = WEAPON_RIDER2
    Weapon = PRIMARY Flak
  End
  Behavior = RiderChangeContain ModuleTag_Riders
    Rider1 = Soldier RIDER1 WEAPON_RIDER1 STATUS_RIDER1 BikeCommandSet SET_NORMAL
    Rider2 = AASoldier RIDER2 WEAPON_RIDER2 STATUS_RIDER2 BikeCommandSet SET_NORMAL
    InitialPayload = Soldier 1
  End
End
Object Para
  KindOf = INFANTRY SELECTABLE
  WeaponSet
    Conditions = None
    Weapon = PRIMARY ParaGun
  End
End
Object Jammer
  KindOf = VEHICLE SELECTABLE
  WeaponSet
    Conditions = None
    Weapon = PRIMARY Emp
  End
End
Object Spearman
  KindOf = INFANTRY SELECTABLE
  WeaponSet
    Conditions = None
    Weapon = PRIMARY Spear
  End
End
ObjectReskin TankB Tank
  BuildTime = 7.5
End
ObjectReskin TankC Tank
  WeaponSet
    Conditions = None
    Weapon = PRIMARY Flak
  End
End
ObjectReskin TankD TankB
Object Stub
  KindOf = VEHICLE SELECTABLE
  BuildTime = 12.0
  BuildVariations = Tank TankB
End
Object MixStub
  KindOf = VEHICLE SELECTABLE
  BuildTime = 12.0
  BuildVariations = Tank Spotter
End
Object GhostStub
  KindOf = VEHICLE SELECTABLE
  BuildVariations = Tank Missing
End
Object LostLoco
  KindOf = VEHICLE SELECTABLE
  BuildTime = 5
  Locomotor = SET_NORMAL NoSuchLoco
End
Object Plain
  KindOf = STRUCTURE
End
Object ShieldDozer
  KindOf = VEHICLE SELECTABLE
  Behavior = OverlordContain ModuleTag_Shield
    Slots = 1
    AllowInsideKindOf = PORTABLE_STRUCTURE
    PassengersAllowedToFire = Yes
  End
End
Object Odd
  KindOf = STRUCTURE
  BuildTime = 30
  Body = StructureBody ModuleTag_Body
    MaxHealth = lots
  End
End
"""


def _fake_units(extra=""):
    chaos = cn.Chaos.__new__(cn.Chaos)          # real Chaos methods on a tiny INI instead of the archives
    chaos.ini, chaos.strings = cn.parse_ini([FAKE_UNITS_INI + extra]), {}
    return chaos


class WeaponTests(unittest.TestCase):
    """Reading weapon sets, the real-attack rule and crews (2026-11-29 design, part 2)."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake_units()

    def sets(self, obj):
        return [(sorted(s.conditions), s.weapons) for s in cn.weapon_sets(self.chaos, obj)]

    def test_weapon_sets_in_order_car_bomb_dropped(self):
        self.assertEqual(self.sets("Tank"), [([], {"PRIMARY": "Gun"}),
                                             (["PLAYER_UPGRADE"], {"PRIMARY": "Gun", "SECONDARY": "Flak"})])
        self.assertEqual(self.sets("Truck"), [])          # only a car-bomb set: nothing left (plan-time finding 2)

    def test_never_auto_slot_dropped(self):
        self.assertEqual(self.sets("Fake"), [([], {})])   # Chaos's fake buildings: SuicideWeapon, AutoChoose NONE
        self.assertEqual(cn.weapon_sets(self.chaos, "Fake")[0].ordered, {"PRIMARY": "Boom"})   # kept apart

    def test_modules(self):
        self.assertEqual(cn.modules(self.chaos, "Bike", "RiderChangeContain")[0][-1], ("InitialPayload", "Soldier 1"))
        self.assertEqual(cn.modules(self.chaos, "TankD", "RiderChangeContain"), [])

    def test_reskin_chain_inherits_own_sets_replace(self):
        self.assertEqual(self.sets("TankD"), self.sets("Tank"))            # reskin of a reskin
        self.assertEqual(self.sets("TankC"), [([], {"PRIMARY": "Flak"})])  # own WeaponSet replaces all inherited

    def test_hits(self):
        self.assertEqual(cn.hits(self.chaos, "Gun"), (False, True))    # AntiGround unset: Yes (Weapon.cpp default)
        self.assertEqual(cn.hits(self.chaos, "Flak"), (True, False))   # tiny damage still counts
        self.assertEqual(cn.hits(self.chaos, "flak"), (True, False))   # names ignore case
        for w in ("Marker", "Cleaner", "Emp", "ParaGun", "NoSuchWeapon"):
            self.assertEqual(cn.hits(self.chaos, w), (False, False), w)

    def test_contains(self):
        mods = cn.contains(self.chaos, "GunBus")
        self.assertEqual([m for m, _f in mods], ["TransportContain"])
        self.assertEqual(mods[0][1]["InitialPayload"], "AASoldier 1")
        self.assertEqual([m for m, _f in cn.contains(self.chaos, "Bunker")], ["GarrisonContain"])
        self.assertEqual(cn.contains(self.chaos, "Tank"), [])

    def test_now_set(self):
        self.assertEqual(cn.now_set(self.chaos, "Tank").weapons, {"PRIMARY": "Gun"})
        self.assertEqual(cn.now_set(self.chaos, "Bike").weapons, {"PRIMARY": "Gun"})   # born with its Rider1
        self.assertIsNone(cn.now_set(self.chaos, "Truck"))


class NumbersTests(unittest.TestCase):
    """Part 1: the numbers line of a build button's object."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake_units()

    def lines(self, obj):
        return cn.numbers_lines(self.chaos, obj)

    def test_all_four_numbers(self):
        self.assertEqual(self.lines("Tank"), ["HP 1100 \xb7 Speed 20 \xb7 Build 20s", "Ground: Range 175"])   # SET_NORMAL's first

    def test_range_skips_a_weapon_that_does_no_harm(self):
        # Chaos's Avenger: its PRIMARY only marks targets, its SECONDARY anti-air stand-in has the range
        self.assertEqual(self.lines("Spotter"), ["HP 300 \xb7 Build 10s", "Air: Range 290"])

    def test_no_range_without_a_real_attack(self):
        for obj in ("Medic", "Truck", "Fake"):
            self.assertNotIn("Range", " ".join(self.lines(obj)), obj)

    def test_rider_vehicle_range_from_its_rider_set(self):
        self.assertEqual(cn.numbers(self.chaos, "Bike"), {"Ground Range": "175"})

    def test_build_keeps_one_decimal(self):
        self.assertEqual(self.lines("TankB"), ["HP 1100 \xb7 Speed 20 \xb7 Build 7.5s", "Ground: Range 175"])

    def test_whole_numbers_round_half_up(self):
        self.assertEqual(cn.numbers(self.chaos, "Spearman"), {"Ground Range": "38"})     # AttackRange 37.5

    def test_reskin_of_reskin(self):
        self.assertEqual(self.lines("TankD"), self.lines("TankB"))

    def test_stub_takes_numbers_its_variations_agree_on(self):
        self.assertEqual(self.lines("Stub"), ["HP 1100 \xb7 Speed 20 \xb7 Build 12s", "Ground: Range 175"])   # its own Build
        self.assertEqual(self.lines("MixStub"), ["Build 12s"])
        self.assertEqual(self.lines("GhostStub"), [])                                # a variation is missing

    def test_unreadable_or_missing_numbers_left_out(self):
        self.assertEqual(self.lines("Odd"), ["Build 30s"])                           # MaxHealth = lots
        self.assertEqual(self.lines("LostLoco"), ["Build 5s"])                       # SET_NORMAL names no Locomotor
        self.assertEqual(self.lines("Plain"), [])
        self.assertEqual(self.lines("NoSuchObject"), [])


POWER_INI = """
Object Reactor
  MaxHealth = 800
  BuildTime = 10.0
  EnergyProduction = 5
End
Object Uplink
  MaxHealth = 7000
  BuildTime = 60.0
  EnergyProduction = -10 ; uses ten
End
Object Shed
  MaxHealth = 100
  BuildTime = 5.0
  EnergyProduction = 0
End
ObjectReskin PoweredTank Tank
  EnergyProduction = -2
End
Object MixedStub
  BuildVariations = Reactor Uplink
  BuildTime = 12.0
End
Object TwinStub
  BuildVariations = Uplink Uplink
  BuildTime = 12.0
End
"""


class PowerTests(unittest.TestCase):
    """2026-12-02 design: Power in the top line, signed, wherever EnergyProduction is not 0 (units too)."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake_units(POWER_INI)

    def lines(self, obj):
        return cn.numbers_lines(self.chaos, obj)

    def test_numbers_lines_without_power(self):     # Contra: its own "Power Required: N" line says it (2026-12-03)
        self.assertIn("Power -2", self.lines("PoweredTank")[0])
        self.assertNotIn("Power", cn.numbers_lines(self.chaos, "PoweredTank", without=("Power",))[0])

    def test_power_signed_between_speed_and_build(self):
        self.assertEqual(self.lines("Reactor"), ["HP 800 \xb7 Power +5 \xb7 Build 10s"])
        self.assertEqual(self.lines("Uplink"), ["HP 7000 \xb7 Power -10 \xb7 Build 60s"])
        self.assertEqual(self.lines("PoweredTank"),
                         ["HP 1100 \xb7 Speed 20 \xb7 Power -2 \xb7 Build 20s", "Ground: Range 175"])

    def test_zero_power_left_out(self):
        self.assertEqual(self.lines("Shed"), ["HP 100 \xb7 Build 5s"])

    def test_stub_power_where_variations_agree(self):
        self.assertEqual(self.lines("MixedStub"), ["Build 12s"])
        self.assertEqual(self.lines("TwinStub"), ["HP 7000 \xb7 Power -10 \xb7 Build 12s"])


FAKE_TIP_BUTTONS = """
CommandButton Cmd_Tank
  Command = UNIT_BUILD
  Object = Tank
  DescriptLabel = CONTROLBAR:TipTank
End
CommandButton Cmd_TankB
  Command = UNIT_BUILD
  Object = TankB
  DescriptLabel = CONTROLBAR:TipTank
End
CommandButton Cmd_Plain
  Command = DOZER_CONSTRUCT
  Object = Plain
  DescriptLabel = CONTROLBAR:TipPlain
End
CommandButton Cmd_Ghost
  Command = UNIT_BUILD
  Object = NoSuchObject
  DescriptLabel = CONTROLBAR:TipTank
End
CommandButton Cmd_NoText
  Command = UNIT_BUILD
  Object = Tank
  DescriptLabel = CONTROLBAR:Missing
End
CommandButton Cmd_Stop
  Command = STOP
  DescriptLabel = CONTROLBAR:TipTank
End
"""


DAMAGE_WEAPONS = {    # name: fields (2026-12-01 tooltip damage design)
    "Cannon": "AttackRange = 150.0\nPrimaryDamage = 60.0\nDelayBetweenShots = 2000",
    "Burst": "PrimaryDamage = 80.0\nDelayBetweenShots = 300\nClipSize = 2\nClipReloadTime = 2000",
    "Rifle": "PrimaryDamage = 6.0\nDelayBetweenShots = 85\nClipSize = 4\nClipReloadTime = 700",
    "Mg": "PrimaryDamage = 5.0\nDelayBetweenShots = 110",
    "Fast": "PrimaryDamage = 30.0\nDelayBetweenShots = 100",
    "Small": "PrimaryDamage = 2.5\nDelayBetweenShots = 1000",
    "Spread": "PrimaryDamage = 10.0\nDelayBetweenShots = Min:100 Max:200",
    "NoDelay": "PrimaryDamage = 12.0",
    "Tick": "PrimaryDamage = 12.0\nDelayBetweenShots = 1",
    "Commented": "PrimaryDamage = 60 ; x\nDelayBetweenShots = 2000",
    "Jet": "PrimaryDamage = 100.0\nDelayBetweenShots = 75\nClipSize = 4\nClipReloadTime = 2000\n"
           "AutoReloadsClip = RETURN_TO_BASE",
    "Once": "PrimaryDamage = 40.0\nDelayBetweenShots = 500\nAutoReloadsClip = No",
    "Blast": "PrimaryDamage = 300.0\nClipSize = 1",
    "Kill": "PrimaryDamage = 20000.0\nDelayBetweenShots = 500",
    # final review 2026-12-01: Chaos's damage-1 placeholders, a per second that rounds to 0, pre-attack delays
    "One": "PrimaryDamage = 1.0\nDelayBetweenShots = 1000",
    "Slow": "PrimaryDamage = 2.0\nClipSize = 1\nClipReloadTime = 200000",
    "Aim": "PrimaryDamage = 60.0\nDelayBetweenShots = 1000\nPreAttackDelay = 1000",
    "AimClip": "PrimaryDamage = 60.0\nDelayBetweenShots = 500\nClipSize = 3\nClipReloadTime = 1000\n"
               "PreAttackDelay = 1000\nPreAttackType = PER_CLIP",
    "AimAttack": "PrimaryDamage = 60.0\nDelayBetweenShots = 1000\nPreAttackDelay = 3000\nPreAttackType = PER_ATTACK",
    "AimNoDelay": "PrimaryDamage = 50.0\nPreAttackDelay = 500",
    # 2026-12-02 in-game check: Chaos's Tank General Emperor Overlord, a damage-1 dummy before its real gun
    "AirBurst": "PrimaryDamage = 8.0\nDelayBetweenShots = 40\nAntiGround = No\nAntiAirborneVehicle = Yes",
    # 2026-12-02 second round: attackers that showed no Dmg
    "Dummy": "AttackRange = 100.0",
    "Shell": "PrimaryDamage = 1.0\nClipSize = 1\nClipReloadTime = 5500\nProjectileObject = ShellBody\n"
             "ProjectileDetonationWeapon = Shard",
    "Shard": "PrimaryDamage = 8.0",
    "Emitter": "PrimaryDamage = 10.0\nDelayBetweenShots = 250",
    "Clear1": "PrimaryDamage = 1.0\nDelayBetweenShots = 100\nDamageType = KILL_GARRISONED",
    "OneSlow": "PrimaryDamage = 1.0\nClipSize = 1\nClipReloadTime = 15500",
    "Twice": "PrimaryDamage = 30.0\nDelayBetweenShots = 500\nDelayBetweenShots = 100",
    # 2026-12-02 per-target design: a damage-1 gun whose shot creates objects (Chaos's Flak Trooper's air cannon)
    "OneOcl": "PrimaryDamage = 1.0\nDelayBetweenShots = 1000\nAntiGround = No\nAntiAirborneVehicle = Yes\n"
              "ProjectileDetonationOCL = OCL_Burst",
    "FireOneOcl": "PrimaryDamage = 1.0\nDelayBetweenShots = 1000\nFireOCL = OCL_X",
    "OneSlowBoth": "AttackRange = 500.0\nPrimaryDamage = 1.0\nClipSize = 1\nClipReloadTime = 15500\n"
                   "AntiAirborneVehicle = Yes",                                # Chaos's Hijacker Cannon
    "Both": "AttackRange = 175.0\nPrimaryDamage = 40.0\nDelayBetweenShots = 1000\nAntiAirborneVehicle = Yes",
    "BothGround": "AttackRange = 175.0\nPrimaryDamage = 40.0\nDelayBetweenShots = 1000",
    "BothAir": "AttackRange = 175.0\nPrimaryDamage = 40.0\nDelayBetweenShots = 1000\nAntiGround = No\n"
               "AntiAirborneVehicle = Yes",
    "Cannon61": "AttackRange = 150.0\nPrimaryDamage = 61.0\nDelayBetweenShots = 2000",
    "Cannon62": "AttackRange = 150.0\nPrimaryDamage = 62.0\nDelayBetweenShots = 2000",
}


def _armed(name, weapon, extra=""):
    return (f"Object {name}\n  KindOf = VEHICLE SELECTABLE\n{extra}  WeaponSet\n    Conditions = None\n"
            f"    Weapon = PRIMARY {weapon}\n  End\nEnd\n")


def _turret(name):
    return f"  Behavior = OverlordContain ModuleTag_Turret\n    Slots = 1\n    PayloadTemplateName = {name}\n  End\n"


def _two_guns(name, first, second, extra=""):
    return (f"Object {name}\n  KindOf = VEHICLE SELECTABLE\n{extra}  WeaponSet\n    Conditions = None\n"
            f"    Weapon = PRIMARY {first}\n    Weapon = SECONDARY {second}\n  End\nEnd\n")


def _module(kind, *fields):
    return f"  Behavior = {kind} ModuleTag_{kind}\n" + "".join(f"    {f}\n" for f in fields) + "  End\n"


def _plain(name, body):
    return f"Object {name}\n  KindOf = STRUCTURE\n{body}End\n"


_DEAD = "FireWeaponWhenDeadBehavior"
SECOND_ROUND_INI = (   # 2026-12-02 second in-game round: attackers that showed no Dmg
    "Object FieldGun\n  KindOf = STRUCTURE\n  WeaponSet\n    Conditions = None\n    Weapon = PRIMARY Dummy\n"
    "    Weapon = SECONDARY Cannon\n    AutoChooseSources = SECONDARY NONE\n  End\nEnd\n"
    + "Object ShellAndBombs\n  KindOf = AIRCRAFT\n  WeaponSet\n    Conditions = None\n    Weapon = PRIMARY Shell\n"
      "    Weapon = TERTIARY Cannon\n    AutoChooseSources = TERTIARY NONE\n  End\nEnd\n"
    + _plain("ShellBody", _module(_DEAD, "DeathWeapon = Shard", "StartsActive = Yes") * 2
             + _module(_DEAD, "DeathWeapon = Shard") + _module("FireWeaponUpdate", "Weapon = Shard"))
    + _armed("Microwave", "Clear1", _module("FireWeaponUpdate", "Weapon = Dummy")
             + _module("FireWeaponUpdate", "Weapon = Emitter"))
    + _two_guns("AirGunCarrier", "One", "AirBurst", _turret("CannonTurret"))
    + _armed("Squad", "Flak", _module("SpawnBehavior", "SpawnNumber = 5", "SpawnTemplateName = UCannon",
                                      "SpawnTemplateName = UCannon", "SpawnTemplateName = UMg"))
    + _armed("Mob", "Flak", "  Body = ActiveBody ModuleTag_Body\n    MaxHealth = 99999.0\n  End\n"
             + _module("SpawnBehavior", "SpawnNumber = 6", "SpawnTemplateName = UCannon", "SpawnTemplateName = UMg",
                       "SpawnTemplateName = USmall", "SpawnTemplateName = UBurst"))
    + _plain("Site", _module("SpawnBehavior", "SpawnNumber = 3", "SpawnTemplateName = UCannon"))
    + _plain("Pit", _module("SpawnBehavior", "SpawnNumber = 1", "SpawnTemplateName = UCannon"))
    + _plain("Depot", _module("SpawnBehavior", "SpawnNumber = 1", "SpawnTemplateName = UCannon", "OneShot = Yes"))
    + _plain("Nest", _module("SpawnBehavior", "SpawnNumber = 2", "SpawnTemplateName = Site"))
    + _plain("ArmedBus", "  Behavior = TransportContain ModuleTag_Bus\n    PassengersAllowedToFire = Yes\n"
                         "    InitialPayload = UCannon 4\n  End\n")
    + _armed("Bomber", "Kill", _module(_DEAD, "DeathWeapon = Blast", "StartsActive = Yes")
             + _module(_DEAD, "DeathWeapon = Blast", "StartsActive = No", "TriggeredBy = Upgrade_X")
             + _module(_DEAD, "DeathWeapon = Blast", "StartsActive = Yes", "RequiredStatus = IS_CARBOMB")
             + _module("SlowDeathBehavior", "Weapon = FINAL Small")
             + _module("SlowDeathBehavior", "Weapon = INITIAL Blast", "Weapon = FINAL Shard"))
    + "Object RiderBomb\n  KindOf = VEHICLE\n  WeaponSet\n    Conditions = WEAPON_RIDER1\n    Weapon = PRIMARY Kill\n"
      "  End\n  Behavior = RiderChangeContain ModuleTag_Riders\n"
      "    Rider1 = Soldier RIDER1 WEAPON_RIDER1 STATUS_RIDER1 Cs SET_NORMAL\n"
      "    Rider2 = AASoldier RIDER2 WEAPON_RIDER2 STATUS_RIDER2 Cs SET_NORMAL\n    InitialPayload = Soldier 1\n  End\n"
    + _module(_DEAD, "DeathWeapon = Blast", "StartsActive = Yes", "RequiredStatus = STATUS_RIDER1")
    + _module(_DEAD, "DeathWeapon = Shard", "StartsActive = Yes", "RequiredStatus = STATUS_RIDER2") + "End\n")
PER_TARGET_INI = (   # 2026-12-02 per-target design
    _two_guns("GroundAndAir", "Cannon", "AirBurst")                         # Chaos's Gattling Tank
    + _two_guns("ZeroAirGun", "Dummy", "AirBurst")                          # Chaos's ME262: a damage-0 ground dummy
    + _armed("AirTurret", "AirBurst") + _armed("AirCarrier", "Flak", _turret("AirTurret"))   # Chaos's Avenger
    + _armed("TurretAir", "Cannon", _turret("AirTurret"))                   # Chaos's E100 and its flak platform
    + _armed("OclCarrier", "FireOneOcl", _turret("CannonTurret"))
    + _plain("MixedSite", _module("SpawnBehavior", "SpawnNumber = 2", "SpawnTemplateName = UAirBurst",
                                  "SpawnTemplateName = UCannon"))
    + _armed("GroundGunBus", "Cannon", "  Behavior = TransportContain ModuleTag_Bus\n    PassengersAllowedToFire = Yes\n"
                                       "    InitialPayload = UAirBurst 2\n  End\n")                 # Chaos's Humvee
    + _two_guns("TwoMatching", "BothGround", "BothAir")                     # Chaos's Tunnel Defender's rockets
    + _two_guns("OtherAir", "Cannon", "BothAir")
    + "Object HalfStub\n  KindOf = VEHICLE SELECTABLE\n  BuildVariations = GroundAndAir OtherAir\nEnd\n"
    + _two_guns("RangeOnlyGround", "Dummy", "AirBurst")
    + _plain("LongSite", _module("SpawnBehavior", "SpawnNumber = 5", "SpawnTemplateName = UCannon",
                                 "SpawnTemplateName = UCannon61", "SpawnTemplateName = UCannon62")))


DAMAGE_INI = ("".join(f"Weapon {w}\n" + "".join(f"  {f}\n" for f in fs.split("\n")) + "End\n"
                      for w, fs in DAMAGE_WEAPONS.items())
              + "".join(_armed("U" + w, w) for w in DAMAGE_WEAPONS)
              + _armed("CannonTurret", "Cannon") + _armed("FlakTurret", "Flak")
              + _armed("Carrier", "Flak", _turret("CannonTurret")) + _armed("FlakCarrier", "Flak", _turret("FlakTurret"))
              + _armed("LoopA", "Flak", _turret("LoopB")) + _armed("LoopB", "Flak", _turret("LoopA"))
              + _armed("OneCarrier", "One", _turret("CannonTurret"))
              + _two_guns("DummyFirst", "One", "Burst") + _two_guns("DummyAirGun", "One", "AirBurst")
              + _two_guns("DummyFirstCarrier", "One", "Burst", _turret("CannonTurret"))
              + "Object DmgStub\n  KindOf = VEHICLE SELECTABLE\n  BuildVariations = UCannon UCommented\nEnd\n"
              + "Object DmgMix\n  KindOf = VEHICLE SELECTABLE\n  BuildVariations = UCannon UBurst\nEnd\n"
              + _armed("Full", "Cannon", "  BuildTime = 10\n  Locomotor = SET_NORMAL TankLoco\n"
                                         "  Body = ActiveBody ModuleTag_Body\n    MaxHealth = 400.0\n  End\n")
              + SECOND_ROUND_INI + PER_TARGET_INI)


class DamageTests(unittest.TestCase):
    """The Dmg field: per shot and per second of the Range weapon (2026-12-01 tooltip damage design)."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake_units(DAMAGE_INI)

    def dmg(self, obj, t=cn.HIT_GROUND):
        return cn.damage(self.chaos, obj, t)

    def test_per_shot_and_per_second(self):
        for obj, want in (("UCannon", "60 [30/s]"), ("UBurst", "80 [70/s]"), ("URifle", "6 [24/s]"),
                          ("UMg", "5 [38/s]"), ("USmall", "2.5 [3/s]"), ("UTick", "12 [360/s]")):
            self.assertEqual(self.dmg(obj), want, obj)

    def test_frames_like_the_engine(self):     # 100 ms is 3 frames in float32 (a double would give 4)
        self.assertEqual(self.dmg("UFast"), "30 [300/s]")

    def test_min_max_delay_uses_the_mean(self):  # 3 and 6 frames
        self.assertEqual(self.dmg("USpread"), "10 [67/s]")

    def test_comment_after_damage(self):
        self.assertEqual(self.dmg("UCommented"), "60 [30/s]")

    def test_per_shot_only(self):
        for obj, want in (("UJet", "100"), ("UOnce", "40"), ("UBlast", "300"), ("UNoDelay", "12")):
            self.assertEqual(self.dmg(obj), want, obj)

    def test_left_out(self):
        for obj in ("UKill", "Tank", "FlakCarrier", "LoopA", "Plain", "NoSuchObject"):
            self.assertIsNone(self.dmg(obj), obj)

    def test_stand_in_reads_the_turret(self):                          # Chaos's Avenger and its laser turret
        self.assertEqual(self.dmg("AirCarrier", cn.HIT_AIR), "8 [120/s]")
        self.assertIsNone(self.dmg("FlakCarrier", cn.HIT_AIR))              # a turret that is a stand-in too
        self.assertIsNone(self.dmg("AirCarrier"))                       # nothing of it hits ground

    def test_turret_covers_a_target_the_unit_does_not(self):          # Chaos's E100 and its flak platform
        self.assertEqual(self.dmg("TurretAir", cn.HIT_AIR), "8 [120/s]")
        self.assertEqual(self.dmg("TurretAir"), "60 [30/s]")
        self.assertEqual(self.dmg("Carrier"), "60 [30/s]")             # own gun air only, turret's ground
        self.assertIsNone(self.dmg("Carrier", cn.HIT_AIR))
        self.assertEqual(cn._target(self.chaos, "TurretAir", cn.HIT_AIR), (None, "8 [120/s]"))   # the turret's range

    def test_each_target_has_its_own_gun(self):                       # Chaos's Gattling Tank
        self.assertEqual(self.dmg("GroundAndAir"), "60 [30/s]")
        self.assertEqual(self.dmg("GroundAndAir", cn.HIT_AIR), "8 [120/s]")
        self.assertEqual(cn._target(self.chaos, "GroundAndAir", cn.HIT_GROUND), (150.0, "60 [30/s]"))
        self.assertEqual(cn._target(self.chaos, "GroundAndAir", cn.HIT_AIR), (None, "8 [120/s]"))   # no AttackRange
        self.assertEqual(self.dmg("UCannon", cn.HIT_AIR), None)

    def test_damage_one_that_creates_objects_is_not_itself(self):     # Chaos's Flak Trooper: random flak bursts
        self.assertIsNone(self.dmg("UOneOcl", cn.HIT_AIR))
        self.assertIsNone(self.dmg("UFireOneOcl"))
        self.assertEqual(self.dmg("OclCarrier"), "60 [30/s]")          # what replaces it still does
        self.assertEqual(self.dmg("UOne"), "1 [1/s]")

    def test_crew_per_target(self):
        self.assertEqual(self.dmg("MixedSite"), "60 [30/s]")
        self.assertEqual(self.dmg("MixedSite", cn.HIT_AIR), "8 [120/s]")
        self.assertEqual(cn._crew_target(self.chaos, "Site", cn.HIT_GROUND), (150.0, "60 [30/s] \xd73"))
        self.assertEqual(cn._crew_target(self.chaos, "Squad", cn.HIT_GROUND)[0], None)   # 150 and none: no Range
        self.assertEqual(cn._crew_target(self.chaos, "Site", cn.HIT_AIR), (None, None))

    def test_passengers_do_not_fill_a_target(self):                  # Chaos's Humvee and its Missile Defenders
        # user 2026-12-02: "i look at humvee not inside": the soldiers it comes with are named, not counted
        self.assertEqual(self.dmg("GroundGunBus"), "60 [30/s]")
        self.assertIsNone(self.dmg("GroundGunBus", cn.HIT_AIR))

    def test_blast_under_the_targets_its_weapon_hits(self):
        self.assertEqual(self.dmg("Bomber"), "608")
        self.assertIsNone(self.dmg("Bomber", cn.HIT_AIR))

    def test_damage_one_counts_only_when_nothing_replaces_it(self):
        self.assertEqual(self.dmg("OneCarrier"), "60 [30/s]")   # Chaos: "minimal damage becouse the officer cannot..."
        self.assertEqual(self.dmg("UOne"), "1 [1/s]")           # Chaos's Red Guard: a real 1-damage gun
        self.assertIsNone(self.dmg("UOneSlow"))                 # under 1 a second (Chaos's Hijacker Cannon)
        self.assertIsNone(self.dmg("UClear1"))                  # a garrison clearer (KILL_GARRISONED)

    def test_stand_in_reads_the_next_gun_for_the_same_targets(self):   # Chaos's Tank General Emperor Overlord
        self.assertEqual(self.dmg("DummyFirst"), "80 [70/s]")
        self.assertEqual(self.dmg("DummyFirstCarrier"), "80 [70/s]")   # its own gun before a turret's

    def test_stand_in_reads_a_gun_fired_only_on_order(self):           # Chaos's Field Gun
        self.assertEqual(self.dmg("FieldGun"), "60 [30/s]")

    def test_stand_in_reads_what_its_shot_carries(self):               # Chaos's Grinder Cannon, MiG bombers
        # detonation weapon 8 + two active death weapons 2 x 8 + a FireWeaponUpdate once 8; the inactive one left out;
        # the stand-in's own timing: one shot per 165 frames
        self.assertEqual(self.dmg("UShell"), "32 [6/s]")
        self.assertEqual(self.dmg("ShellAndBombs"), "32 [6/s]")   # before bombs on order (Chaos's Desert Fly)

    def test_stand_in_reads_an_aura(self):                             # Chaos's Microwave Tank
        self.assertEqual(self.dmg("Microwave"), "10 [38/s]")           # the harmless decal weapon is skipped

    def test_a_gun_for_another_target_does_not_stand_in(self):         # Chaos's ME262: ground dummy, air cannons
        self.assertIsNone(self.dmg("ZeroAirGun"))
        self.assertEqual(self.dmg("ZeroAirGun", cn.HIT_AIR), "8 [120/s]")
        self.assertEqual(self.dmg("DummyAirGun"), "1 [1/s]")           # a damage-1 gun nothing replaces: itself
        self.assertEqual(self.dmg("DummyAirGun", cn.HIT_AIR), "8 [120/s]")
        self.assertEqual(self.dmg("AirGunCarrier"), "60 [30/s]")       # its turret's (Chaos's Desert Fly)
        self.assertEqual(self.dmg("AirGunCarrier", cn.HIT_AIR), "8 [120/s]")

    def test_crew_from_a_spawner(self):
        self.assertEqual(self.dmg("Squad"), "60 [30/s] \xd74 + 5 [38/s] \xd71")   # names in turn: C C M C C
        self.assertEqual(self.dmg("Site"), "60 [30/s] \xd73")
        self.assertEqual(self.dmg("Pit"), "60 [30/s]")               # a lone member: no x1
        self.assertIsNone(self.dmg("Depot"))                         # a one-shot spawn is a unit of its own
        self.assertIsNone(self.dmg("Nest"))                          # one level only

    def test_starting_passengers_are_not_a_crew(self):               # Chaos's Battle Bus: whoever rides in it
        self.assertIsNone(self.dmg("ArmedBus"))
        self.assertIsNone(self.dmg("ArmedBus", cn.HIT_AIR))
        self.assertEqual(cn._crew(self.chaos, "ArmedBus"), {})
        self.assertEqual(cn._crew(self.chaos, "Site"), {"UCannon": 3})   # spawned soldiers still are

    def test_suicide_unit_shows_its_blast(self):
        # 300 from the active death weapon (not the upgrade's, not the car bomb's) + the bigger slow death 300 + 8
        self.assertEqual(self.dmg("Bomber"), "608")
        self.assertEqual(self.dmg("RiderBomb"), "300")               # its starting rider's status only

    def test_weapon_field_given_twice_last_wins(self):              # Chaos's Big Laser Tank, SEAL guns
        self.assertEqual(self.dmg("UTwice"), "30 [300/s]")

    def test_never_zero_per_second(self):
        self.assertEqual(self.dmg("USlow"), "2")

    def test_pre_attack_delay(self):              # Weapon.cpp getPreAttackDelay: per shot unless PER_CLIP / PER_ATTACK
        self.assertEqual(self.dmg("UAim"), "60 [30/s]")          # 30 + 30 frames a shot
        self.assertEqual(self.dmg("UAimClip"), "60 [60/s]")      # 2 x 15 + 30 reload + 30 once a clip
        self.assertEqual(self.dmg("UAimAttack"), "60 [60/s]")    # once per target: no effect on a long fight
        self.assertEqual(self.dmg("UAimNoDelay"), "50 [94/s]")   # 1 + 15 frames: the aim gives it a time per shot

    def lines(self, obj):
        return cn.numbers_lines(self.chaos, obj)

    def test_numbers_order_and_stubs(self):
        self.assertEqual(list(cn.numbers(self.chaos, "Full")), ["HP", "Speed", "Build", "Ground Range", "Ground Dmg"])
        self.assertEqual(cn.numbers(self.chaos, "Full")["Ground Dmg"], "60 [30/s]")
        self.assertEqual(cn.numbers(self.chaos, "DmgStub").get("Ground Dmg"), "60 [30/s]")
        self.assertNotIn("Ground Dmg", cn.numbers(self.chaos, "DmgMix"))
        self.assertNotIn("Ground Range", cn.numbers(self.chaos, "DmgMix"))       # 150 and none

    def test_unit_line_then_one_line_per_target(self):    # user's pick B (2026-12-02), Range before Dmg
        self.assertEqual(self.lines("Full"), ["HP 400 \xb7 Speed 20 \xb7 Build 10s", "Ground: Range 150 \xb7 Dmg 60 [30/s]"])
        self.assertEqual(self.lines("UCannon"), ["Ground: Range 150 \xb7 Dmg 60 [30/s]"])
        self.assertEqual(self.lines("GroundAndAir"), ["Ground: Range 150 \xb7 Dmg 60 [30/s]", "Air: Dmg 8 [120/s]"])

    def test_same_line_for_both_targets_merges(self):     # Chaos's Missile Defender; the Tunnel Defender's two guns
        self.assertEqual(self.lines("UBoth"), ["Ground + Air: Range 175 \xb7 Dmg 40 [40/s]"])
        self.assertEqual(self.lines("TwoMatching"), ["Ground + Air: Range 175 \xb7 Dmg 40 [40/s]"])

    def test_range_without_dmg_kept(self):                # Chaos's Hijacker Cannon
        self.assertEqual(self.lines("UOneSlowBoth"), ["Ground + Air: Range 500"])
        self.assertEqual(self.lines("RangeOnlyGround"), ["Ground: Range 100", "Air: Dmg 8 [120/s]"])   # no merge

    def test_stub_keeps_the_target_its_variations_agree_on(self):
        self.assertEqual(self.lines("HalfStub"), ["Ground: Range 150 \xb7 Dmg 60 [30/s]"])

    def test_long_line_splits_before_dmg(self):           # Chaos's Armor General Marine squad (on no button)
        self.assertEqual(self.lines("Mob"),                # kinds of member with other ranges: no Range
                         ["HP 99999", "Ground:", "Dmg 60 [30/s] \xd72 + 5 [38/s] \xd72 + 2.5 [3/s] \xd71 + 80 [70/s] \xd71",
                          "Air: Range 290"])
        self.assertEqual(self.lines("LongSite"),
                         ["Ground: Range 150", "Dmg 60 [30/s] \xd72 + 61 [31/s] \xd72 + 62 [31/s] \xd71"])
        self.assertEqual(self.lines("Site"), ["Ground: Range 150 \xb7 Dmg 60 [30/s] \xd73"])   # short: stays put


# 2026-12-03 Unit Lookup page: a weapon with its own damage type (the others take the engine default, EXPLOSION)
FLAME_INI = ("Weapon Flamer\n  PrimaryDamage = 20.0\n  DelayBetweenShots = 500\n  DamageType = FLAME\nEnd\n"
             + _armed("UFlamer", "Flamer"))


class TargetHitsTests(unittest.TestCase):
    """The per-target damage as data (2026-12-03 Unit Lookup design): the same numbers the tooltip prints, plus the
    damage type, the head count and the damage in one trip for weapons without a per second."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake_units(DAMAGE_INI + FLAME_INI)

    def hits(self, obj, t=cn.HIT_GROUND):
        return cn.target_hits(self.chaos, obj, t)[1]

    def test_gun(self):
        H = cn.Hit
        self.assertEqual(cn.target_hits(self.chaos, "UCannon", cn.HIT_GROUND), (150.0, [H(60.0, 30, None, "EXPLOSION", 1)]))
        self.assertEqual(self.hits("UFlamer"), [H(20.0, 40, None, "FLAME", 1)])

    def test_per_trip_when_no_per_second(self):
        H = cn.Hit
        self.assertEqual(self.hits("UJet"), [H(100.0, None, 400.0, "EXPLOSION", 1)])     # clip of 4, flies home
        self.assertEqual(self.hits("UOnce"), [H(40.0, None, 40.0, "EXPLOSION", 1)])      # no clip: one shot

    def test_blast(self):
        b = cn._blast(self.chaos, "Bomber")
        self.assertEqual(self.hits("Bomber"), [cn.Hit(b, None, b, "EXPLOSION", 1)])

    def test_crew_counts(self):
        H = cn.Hit
        self.assertEqual(self.hits("Site"), [H(60.0, 30, None, "EXPLOSION", 3)])
        self.assertEqual(self.hits("Squad"), [H(60.0, 30, None, "EXPLOSION", 4), H(5.0, 38, None, "EXPLOSION", 1)])

    def test_nothing(self):
        self.assertEqual(self.hits("UCannon", cn.HIT_AIR), [])

    def test_main_kind(self):
        self.assertEqual(cn._main_kind(self.chaos, [("Shard", 8.0), ("Flamer", 20.0)]), "FLAME")
        self.assertEqual(cn._main_kind(self.chaos, []), "EXPLOSION")

    def test_text_matches_damage(self):   # every fixture object, both targets: hits_text is today's Dmg text
        for name in self.chaos.ini["Object"]:
            for t in (cn.HIT_GROUND, cn.HIT_AIR):
                self.assertEqual(cn.hits_text(self.hits(name, t)), cn.damage(self.chaos, name, t), name)


def _bus(name, payload, extra="", fire=True):
    return (f"Object {name}\n  KindOf = VEHICLE SELECTABLE\n  BuildTime = 15\n{extra}"
            f"  Behavior = TransportContain ModuleTag_Bus\n{'    PassengersAllowedToFire = Yes' + chr(10) if fire else ''}"
            f"    InitialPayload = {payload}\n  End\nEnd\n")


INSIDE_INI = (   # 2026-12-02 in-game feedback: the soldiers a vehicle comes with are named, without their damage
    "Object Trooper\n  KindOf = INFANTRY SELECTABLE\n  DisplayName = OBJECT:Trooper\n  WeaponSet\n"
    "    Conditions = None\n    Weapon = PRIMARY Cannon\n  End\nEnd\n"
    "Object Envoy\n  KindOf = INFANTRY SELECTABLE\n  DisplayName = OBJECT:Envoy\nEnd\n"
    "Object Nameless\n  KindOf = INFANTRY SELECTABLE\nEnd\n"
    + _bus("TroopBus", "Trooper 4")                                                    # Chaos's Battle Bus
    + _bus("GunCar", "Trooper 2", "  WeaponSet\n    Conditions = None\n    Weapon = PRIMARY Cannon\n  End\n")   # Humvee
    + _bus("EnvoyCar", "Envoy 1", fire=False)                                          # Chaos's Anti-Air Car
    + _bus("ClosedBus", "Trooper 8", fire=False)                                       # Chaos's Troop Crawler
    + _bus("GhostBus", "Nameless 2")
    + "Object TwoKinds\n  KindOf = VEHICLE SELECTABLE\n  Behavior = TransportContain ModuleTag_A\n"
      "    InitialPayload = Trooper 2\n  End\n  Behavior = TransportContain ModuleTag_B\n"
      "    InitialPayload = Envoy 1\n  End\nEnd\n"
    + "Object BusStub\n  KindOf = VEHICLE SELECTABLE\n  BuildTime = 15\n  BuildVariations = TroopBus TroopBus\nEnd\n"
    + "Object OddStub\n  KindOf = VEHICLE SELECTABLE\n  BuildTime = 15\n  BuildVariations = TroopBus ClosedBus\nEnd\n")


class InsideTests(unittest.TestCase):
    """The soldiers a vehicle comes with: one "Inside:" line naming them, no damage (user, 2026-12-02: "i look at
    humvee not inside"; a Battle Bus does 40 a shot only while its starting soldiers ride in it)."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake_units(DAMAGE_INI + INSIDE_INI)
        cls.chaos.strings = {"object:trooper": "Trooper", "object:envoy": "&Envoy"}

    def lines(self, obj):
        return cn.numbers_lines(self.chaos, obj)

    def test_who_is_inside(self):
        self.assertEqual(cn._inside(self.chaos, "TroopBus"), {"Trooper": 4})
        self.assertEqual(cn._inside(self.chaos, "ClosedBus"), {"Trooper": 8})       # firing out or not
        self.assertEqual(cn._inside(self.chaos, "TwoKinds"), {"Trooper": 2, "Envoy": 1})
        self.assertEqual(cn._inside(self.chaos, "Bike"), {})                         # a rider drives it: its own gun
        self.assertEqual(cn._inside(self.chaos, "Bus"), {})                          # empty at the start
        self.assertEqual(cn._inside(self.chaos, "Site"), {})                         # spawned soldiers are its crew

    def test_passengers_named_not_counted(self):
        self.assertEqual(self.lines("TroopBus"), ["Build 15s", "Inside: Trooper \xd74"])
        self.assertEqual(self.lines("GunCar"),                                       # its own gun only, then who
                         ["Build 15s", "Ground: Range 150 \xb7 Dmg 60 [30/s]", "Inside: Trooper \xd72"])
        self.assertEqual(self.lines("ClosedBus"), ["Build 15s", "Inside: Trooper \xd78"])

    def test_one_passenger_without_count(self):
        self.assertEqual(self.lines("EnvoyCar"), ["Build 15s", "Inside: Envoy"])     # hotkey mark dropped, no x1

    def test_two_kinds(self):
        self.assertEqual(self.lines("TwoKinds"), ["Inside: Trooper \xd72 + Envoy"])

    def test_no_name_no_line(self):                                                  # never a code name
        self.assertEqual(self.lines("GhostBus"), ["Build 15s"])

    def test_stub_shows_it_where_variations_agree(self):
        self.assertEqual(self.lines("BusStub"), ["Build 15s", "Inside: Trooper \xd74"])
        self.assertEqual(self.lines("OddStub"), ["Build 15s"])


TIME_BUTTONS = """
CommandButton Cmd_Napalm
  Command = SPECIAL_POWER_FROM_SHORTCUT
  SpecialPower = NapalmPower
  DescriptLabel = CONTROLBAR:TipPower
End
CommandButton Cmd_Trap
  Command = SPECIAL_POWER
  SpecialPower = TrapPower
  DescriptLabel = CONTROLBAR:TipPower
End
CommandButton Cmd_Cleanup
  Command = SPECIAL_POWER
  SpecialPower = CleanupPower
  DescriptLabel = CONTROLBAR:TipPower
End
CommandButton Cmd_Scrambler
  Command = SPECIAL_POWER
  SpecialPower = NoSuchPower
  DescriptLabel = CONTROLBAR:TipPower
End
CommandButton Cmd_Gps
  Command = SPECIAL_POWER
  SpecialPower = NapalmPower NapalmPowerV2 NapalmPowerV3
  DescriptLabel = CONTROLBAR:TipPower
End
CommandButton Cmd_Busters
  Command = PLAYER_UPGRADE
  Upgrade = Upgrade_Busters
  DescriptLabel = CONTROLBAR:TipUpgrade
End
CommandButton Cmd_TauntMenu
  Command = OBJECT_UPGRADE
  Upgrade = Upgrade_Menu
  DescriptLabel = CONTROLBAR:TipUpgrade
End
SpecialPower NapalmPower
  ReloadTime = 180000 ; 3 min
End
SpecialPower TrapPower
  ReloadTime = 7500
End
SpecialPower CleanupPower
  ReloadTime = 0
End
Upgrade Upgrade_Busters
  BuildTime = 40.0
End
Upgrade Upgrade_Menu
  BuildTime = 0.0
End
"""


class TooltipTextTests(unittest.TestCase):
    """Part 1: one Generals.str text per build button (approach C); since 2026-12-02 also per power button (Cooldown)
    and upgrade button (Research)."""

    def test_cooldown_text(self):
        self.assertEqual([cn.cooldown_text(ms) for ms in (7500, 30000, 59000, 60000, 180000, 310000, 600000)],
                         ["Cooldown 7.5s", "Cooldown 30s", "Cooldown 59s", "Cooldown 1:00", "Cooldown 3:00",
                          "Cooldown 5:10", "Cooldown 10:00"])
        for ms in (None, 0, -5):
            self.assertIsNone(cn.cooldown_text(ms))

    def test_one_text_per_power_and_upgrade_button(self):
        # no wait (Cmd_Cleanup), a power that is not there (Cmd_Scrambler) or no time (a menu switch): no entry;
        # several powers named (Chaos's GPS Scrambler): the engine reads the first (INI::parseSpecialPowerTemplate)
        chaos = _fake_units(TIME_BUTTONS)
        entries = [cn.Entry(b, "N", "", "Pic", {}, "") for b in
                   ("Cmd_Napalm", "Cmd_Trap", "Cmd_Cleanup", "Cmd_Scrambler", "Cmd_Gps", "Cmd_Busters",
                    "Cmd_TauntMenu")]
        marked = {"controlbar:tippower": "Burns.", "controlbar:tipupgrade": "Pierces.\\n + STRONG vs. Bunkers"}
        self.assertEqual(cn.tooltip_texts(chaos, entries, marked), {
            "Cmd_Napalm": ("CCN_TIP:Cmd_Napalm", "Burns.\\nCooldown 3:00"),
            "Cmd_Trap": ("CCN_TIP:Cmd_Trap", "Burns.\\nCooldown 7.5s"),
            "Cmd_Gps": ("CCN_TIP:Cmd_Gps", "Burns.\\nCooldown 3:00"),
            "Cmd_Busters": ("CCN_TIP:Cmd_Busters", "Pierces.\\n + STRONG vs. Bunkers\\n Research 40s")})

    def test_button_without_text_gets_its_numbers_only(self):      # Chaos's Summon the Balrog has no DescriptLabel
        chaos = _fake_units(FAKE_TIP_BUTTONS + "CommandButton Cmd_Silent\n  Command = UNIT_BUILD\n  Object = Tank\nEnd\n")
        entries = [cn.Entry("Cmd_Silent", "N", "Vehicle", "Pic", {}, "")]
        self.assertEqual(cn.tooltip_texts(chaos, entries, {}),
                         {"Cmd_Silent": ("CCN_TIP:Cmd_Silent",
                                         "HP 1100 \xb7 Speed 20 \xb7 Build 20s\\nGround: Range 175")})

    def test_weapon_button_texts(self):
        # 2026-12-03 weapon-button design; the three buttons are in WEAPON_BUTTONS_INI (SetA, carried by Mrls)
        chaos = _fake_units(WEAPON_BUTTONS_INI)
        entries = [cn.Entry(b, "N", "", "Pic", {}, "") for b in ("Cmd_Emp", "Cmd_EmpNada", "Cmd_EmpBare")]
        line = "Ground: Range 350 \xb7 Dmg 35 \xbb 53 [35 \xbb 53/s]"
        self.assertEqual(cn.tooltip_texts(chaos, entries, {"controlbar:tipemp": "Rockets.", "nada": ""}), {
            "Cmd_Emp": ("CCN_TIP:Cmd_Emp", "Rockets.\\n" + line),
            "Cmd_EmpNada": ("CCN_TIP:Cmd_EmpNada", line),           # empty Chaos text: no blank first line
            "Cmd_EmpBare": ("CCN_TIP:Cmd_EmpBare", line)})

    def test_str_entries(self):
        text = 'A:One\n"First \\n line"\nEND\n\nB:Two\n"Second"\nEND'
        self.assertEqual(cn.str_entries(text), {"a:one": "First \\n line", "b:two": "Second"})

    def test_tip_text_indents_like_the_last_line(self):
        self.assertEqual(cn.tip_text("Tank.\\n\\n + STRONG vs. X\\n - WEAK vs. Y", ["HP 1", "Speed 2"]),
                         "Tank.\\n\\n + STRONG vs. X\\n - WEAK vs. Y\\n HP 1\\n Speed 2")
        self.assertEqual(cn.tip_text("Tank.\\nWeak vs. Y", ["HP 1"]), "Tank.\\nWeak vs. Y\\nHP 1")
        self.assertEqual(cn.tip_text("Tank.", ["HP 1", "Build 2s"]), "Tank.\\nHP 1\\nBuild 2s")

    def test_append_tips_in_the_files_own_format(self):
        lf = 'A:One\n"First"\nEND'                       # Chaos v49: LF, no final newline
        self.assertEqual(cn.append_tips(lf, {"CCN_TIP:B": "Two \xb7 2"}), lf + '\n\nCCN_TIP:B\n"Two \xb7 2"\nEND\n')
        crlf = 'A:One\r\n"First"\r\nEND\r\n'
        self.assertEqual(cn.append_tips(crlf, {"CCN_TIP:B": "Two"}), crlf + '\r\nCCN_TIP:B\r\n"Two"\r\nEND\r\n')

    def test_appended_entries_read_back(self):
        out = cn.append_tips('A:One\n"First"\nEND', {"CCN_TIP:B": "Two", "CCN_TIP:C": "Three"})
        self.assertEqual(cn.str_entries(out), {"a:one": "First", "ccn_tip:b": "Two", "ccn_tip:c": "Three"})

    def test_one_text_per_build_button(self):
        # Cmd_TankB shares Cmd_Tank's Chaos text but gets its own numbers (the Airfield / Air Force Airfield case);
        # no number (Cmd_Plain), a missing object (Cmd_Ghost), a missing text (Cmd_NoText) or a non-build button
        # (Cmd_Stop): no entry, the button keeps Chaos's label
        chaos = _fake_units(FAKE_TIP_BUTTONS)
        entries = [cn.Entry(b, "N", "Vehicle", "Pic", {}, "")
                   for b in ("Cmd_Tank", "Cmd_TankB", "Cmd_Plain", "Cmd_Ghost", "Cmd_NoText", "Cmd_Stop")]
        marked = {"controlbar:tiptank": "Tank.\\n - WEAK vs. Y", "controlbar:tipplain": "Plain."}
        self.assertEqual(cn.tooltip_texts(chaos, entries, marked), {
            "Cmd_Tank": ("CCN_TIP:Cmd_Tank",
                         "Tank.\\n - WEAK vs. Y\\n HP 1100 \xb7 Speed 20 \xb7 Build 20s\\n Ground: Range 175"),
            "Cmd_TankB": ("CCN_TIP:Cmd_TankB",
                          "Tank.\\n - WEAK vs. Y\\n HP 1100 \xb7 Speed 20 \xb7 Build 7.5s\\n Ground: Range 175")})

    def test_iconize_only_our_lines(self):
        # 2026-12-03 tactical tip font: the icons go on the button's own lines, never into Chaos's text
        chaos = _fake_units(FAKE_TIP_BUTTONS)
        marked = {"controlbar:tiptank": "Research ramjet-assisted shells.\\n - WEAK vs. Y"}
        self.assertEqual(cn.tooltip_texts(chaos, [cn.Entry("Cmd_Tank", "N", "Vehicle", "Pic", {}, "")], marked,
                                          iconize=tip_font.iconize),
                         {"Cmd_Tank": ("CCN_TIP:Cmd_Tank", "Research ramjet-assisted shells.\\n - WEAK vs. Y"
                                       "\\n \xac HP 1100 \xb7 \xaf Speed 20 \xb7 \xb4 Build 20s\\n Ground: \xb6 Range 175")})
        chaos = _fake_units(TIME_BUTTONS)
        entries = [cn.Entry(b, "N", "", "Pic", {}, "") for b in ("Cmd_Napalm", "Cmd_Busters")]
        self.assertEqual(cn.tooltip_texts(chaos, entries, {"controlbar:tippower": "Burns.",
                                                           "controlbar:tipupgrade": "Research it."},
                                          iconize=tip_font.iconize),
                         {"Cmd_Napalm": ("CCN_TIP:Cmd_Napalm", "Burns.\\n\xfe Cooldown 3:00"),
                          "Cmd_Busters": ("CCN_TIP:Cmd_Busters", "Research it.\\n\xde Research 40s")})


def _sets(*sets):
    """WeaponSet blocks: each (conditions, "SLOT Weapon", ...)."""
    return "".join(f"  WeaponSet\n    Conditions = {c}\n" + "".join(f"    Weapon = {w}\n" for w in ws if w) + "  End\n"
                   for c, *ws in sets)


# the module that gives a unit its PLAYER_UPGRADE weapon set (the engine's WeaponSetUpgrade)
WEAPON_UPGRADE = "  Behavior = WeaponSetUpgrade ModuleTag_WU\n    TriggeredBy = Upgrade_X\n  End\n"


WEAPON_BUTTONS_INI = """
CommandButton Cmd_Emp
  Command = SWITCH_WEAPON
  WeaponSlot = PRIMARY
  DescriptLabel = CONTROLBAR:TipEmp
End
CommandButton Cmd_EmpNada
  Command = SWITCH_WEAPON
  WeaponSlot = PRIMARY
  DescriptLabel = Nada
End
CommandButton Cmd_EmpBare
  Command = SWITCH_WEAPON
  WeaponSlot = PRIMARY
End
CommandButton Cmd_Snipe
  Command = SWITCH_WEAPON
  WeaponSlot = PRIMARY
End
CommandSet SetA
  1 = Cmd_Emp
  2 = Cmd_EmpNada
  3 = Cmd_EmpBare
End
CommandSet SetSnipe
  1 = Cmd_Snipe
End
CommandSet SetCycle
End
Object Mrls
  CommandSet = SetA
""" + _sets(("None", "PRIMARY EmpRocket"), ("PLAYER_UPGRADE", "PRIMARY EmpRocketUp"),
            ("HERO PLAYER_UPGRADE", "PRIMARY EmpRocketHero")) + WEAPON_UPGRADE + """End
Object CINE_Mrls
  CommandSet = SetA
""" + _sets(("None", "PRIMARY EmpRocket")) + """End
Object Mrls2
  Behavior = CommandSetUpgrade ModuleTag_X
    CommandSet = SetA
  End
End
Object Scud
  KindOf = VEHICLE SALVAGER WEAPON_SALVAGER
""" + _sets(("None", "PRIMARY Warhead"), ("CRATEUPGRADE_ONE", "PRIMARY WarheadPlus1"),
            ("CRATEUPGRADE_TWO", "PRIMARY WarheadPlus2")) + """End
Object Buggy
  KindOf = VEHICLE SALVAGER WEAPON_SALVAGER
""" + _sets(("None", "PRIMARY R1"), ("CRATEUPGRADE_TWO", "PRIMARY R2"),
            ("PLAYER_UPGRADE CRATEUPGRADE_ONE", "PRIMARY R3")) + WEAPON_UPGRADE + """End
Object Enforcer
""" + _sets(("None", "PRIMARY Plasma"), ("PLAYER_UPGRADE", "PRIMARY FuelAir")) + """End
Object ScudNoCrates
  KindOf = VEHICLE SALVAGER
""" + _sets(("None", "PRIMARY Warhead"), ("CRATEUPGRADE_TWO", "PRIMARY WarheadPlus2")) + """End
Object Jarmen
  CommandSet = SetSnipe
""" + _sets(("None", "PRIMARY EmpRocket"), ("PLAYER_UPGRADE", "PRIMARY EmpRocketUp")) + WEAPON_UPGRADE + """End
Object Cycle
  CommandSet = SetCycle
""" + _sets(("None", ""), ("WEAPON_RIDER1", "PRIMARY Minigun"), ("WEAPON_RIDER2", "PRIMARY EmpRocket"),
            ("WEAPON_RIDER2 PLAYER_UPGRADE", "PRIMARY EmpRocket")) + WEAPON_UPGRADE + """
  Behavior = RiderChangeContain ModuleTag_Riders
    Rider1 = Soldier RIDER1 WEAPON_RIDER1 STATUS_RIDER1 SetCycle SET_NORMAL
    Rider2 = Jarmen RIDER2 WEAPON_RIDER2 STATUS_RIDER2 SetSnipe SET_NORMAL
    InitialPayload = Soldier 1
  End
End
Object Ranger
""" + _sets(("None", "PRIMARY Rifle"), ("PLAYER_UPGRADE", "PRIMARY Rifle", "SECONDARY FlashBang")) + """End
Object Mortar
  WeaponSet
    Conditions = None
    Weapon = SECONDARY MineGun
    AutoChooseSources = SECONDARY NONE
  End
End
Object MineShell
  Behavior = CreateObjectDie ModuleTag_Mines
    CreationList = OCL_Mines
  End
End
Object FlashShell
  Behavior = DestroyDie ModuleTag_Die
  End
End
Object DummyShell
  Behavior = DestroyDie ModuleTag_Die
  End
End
""" + "".join(f"Weapon {w}\n" + "".join(f"  {f}\n" for f in fs.split("; ")) + "End\n" for w, fs in (
    ("EmpRocket", "AttackRange = 350.0 ;far; PrimaryDamage = 35.0; DelayBetweenShots = 1000"),   # a comment kept
    ("EmpRocketUp", "AttackRange = 350.0; PrimaryDamage = 53.0; DelayBetweenShots = 1000"),
    ("Minigun", "AttackRange = 225.0; PrimaryDamage = 10.0; DelayBetweenShots = 1000"),
    ("MinigunUp", "AttackRange = 300.0; PrimaryDamage = 13.0; DelayBetweenShots = 1000"),
    ("Tw1", "AttackRange = 500.0; PrimaryDamage = 150.0; DelayBetweenShots = 1000; AntiAirborneVehicle = Yes"),
    ("Tw2", "AttackRange = 500.0; PrimaryDamage = 150.0; DelayBetweenShots = 2000; AntiAirborneVehicle = Yes"),
    ("Plasma", "AttackRange = 500.0; PrimaryDamage = 200.0; DelayBetweenShots = 1000"),
    ("FuelAir", "AttackRange = 500.0; PrimaryDamage = 150.0; DelayBetweenShots = 3000"),
    ("Flame", "AttackRange = 175.0; PrimaryDamage = 12.0; DelayBetweenShots = 1000"),
    ("FlameAir", "AttackRange = 175.0; PrimaryDamage = 12.0; DelayBetweenShots = 1000; AntiGround = No; "
                 "AntiAirborneVehicle = Yes"),
    ("FlashBang", "AttackRange = 175.0; PrimaryDamage = 35.0; DamageType = SURRENDER; ProjectileObject = FlashShell"),
    ("HoldDummy", "AttackRange = 250.0; PrimaryDamage = 200.0; DamageType = ARMOR_PIERCING; AntiGround = No; "
                  "AntiAirborneVehicle = No; AntiAirborneInfantry = No; AntiSmallMissile = No"),
    ("SupportDummy", "AttackRange = 210.0; PrimaryDamage = 0.001; DamageType = STATUS; AntiAirborneVehicle = Yes; "
                     "DelayBetweenShots = 10000; ProjectileObject = DummyShell"),
    ("MineGun", "AttackRange = 360.0; PrimaryDamage = 0.0; ProjectileObject = MineShell"),
    ("Suicide", "AttackRange = 1.0; PrimaryDamage = 999999.0"),
    ("Launch", "AttackRange = 1000000.0; PrimaryDamage = 0.0; DamageType = DEPLOY; FireOCL = OCL_Planes"),
    ("Blade", "AttackRange = 0.0; PrimaryDamage = 400.0; DelayBetweenShots = 2000"),
    ("Big1", "AttackRange = 1225.0; PrimaryDamage = 1500.0; DelayBetweenShots = 1000; AntiAirborneVehicle = Yes"),
    ("Big2", "AttackRange = 1300.0; PrimaryDamage = 2200.0; DelayBetweenShots = 1000; AntiAirborneVehicle = Yes"),
    ("CallIn", "AttackRange = 999999.0; PrimaryDamage = 10.0; ProjectileDetonationOCL = OCL_Paras"),  # Tech Airport
)) + "".join(f"Object Gun_{n}\n" + _sets(("None", f"PRIMARY {a}"), *([("PLAYER_UPGRADE", f"PRIMARY {b}")] if b else []))
             + (WEAPON_UPGRADE if b else "") + "End\n" for n, a, b in (
    ("Emp", "EmpRocket", "EmpRocketUp"), ("Minigun", "Minigun", "MinigunUp"), ("Tw1", "Tw1", ""), ("Tw2", "Tw2", ""),
    ("Plasma", "Plasma", "FuelAir"), ("Flame", "Flame", "FlameAir"), ("FlashBang", "FlashBang", ""),
    ("HoldDummy", "HoldDummy", ""), ("SupportDummy", "SupportDummy", ""), ("MineGun", "MineGun", ""),
    ("Suicide", "Suicide", ""), ("Launch", "Launch", ""), ("Blade", "Blade", ""), ("Big", "Big1", "Big2"),
    ("CallIn", "CallIn", "")))


class WeaponButtonTests(unittest.TestCase):
    """2026-12-03 weapon-button design: the weapon a switch / fire button picks, per unit that carries it."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake_units(WEAPON_BUTTONS_INI)

    def test_button_users(self):
        # cutscene units left out; a CommandSet named in an upgrade module counts too
        self.assertEqual(cn.button_users(self.chaos)["cmd_emp"], [("Mrls", ""), ("Mrls2", "")])

    def test_rider_users(self):
        # final review 2026-12-03: a vehicle that gets the button through a rider (Jarmen Kell on a combat bike)
        # is a user too, with that rider's weapon set
        users = cn.button_users(self.chaos)["cmd_snipe"]
        self.assertEqual(users, [("Cycle", "WEAPON_RIDER2"), ("Jarmen", "")])
        self.assertEqual(cn.slot_weapons(self.chaos, "Cycle", "PRIMARY", "WEAPON_RIDER2"), ("EmpRocket", "EmpRocket"))
        self.assertEqual(cn.slot_weapons(self.chaos, "Cycle", "PRIMARY"), ("Minigun", "Minigun"))   # rider 1 built
        self.assertEqual(cn.slot_weapons(self.chaos, "Cycle", "PRIMARY", "WEAPON_RIDER3"), (None, None))
        # Jarmen 35 \xbb 53, on the bike 35 alone: only Range agrees
        self.assertEqual(self.line(users), ["Ground: Range 350"])

    def test_slot_weapons_reachable(self):
        # final review 2026-12-03: an upgrade set counts only when the unit can get it; PLAYER_UPGRADE needs a
        # WeaponSetUpgrade module (WeaponSetUpgrade.cpp), Salvage crates KindOf WEAPON_SALVAGER (SalvageCrateCollide)
        self.assertEqual(cn.slot_weapons(self.chaos, "Enforcer", "PRIMARY"), ("Plasma", "Plasma"))
        self.assertEqual(cn.slot_weapons(self.chaos, "ScudNoCrates", "PRIMARY"), ("Warhead", "Warhead"))

    def test_slot_weapons(self):
        self.assertEqual(cn.slot_weapons(self.chaos, "Mrls", "PRIMARY"), ("EmpRocket", "EmpRocketUp"))   # HERO never
        self.assertEqual(cn.slot_weapons(self.chaos, "Scud", "PRIMARY"), ("Warhead", "WarheadPlus2"))  # crate 2 > 1
        self.assertEqual(cn.slot_weapons(self.chaos, "Buggy", "PRIMARY"), ("R1", "R3"))          # most upgrade flags
        self.assertEqual(cn.slot_weapons(self.chaos, "Ranger", "SECONDARY"), ("FlashBang", "FlashBang"))  # needs upgrade
        self.assertEqual(cn.slot_weapons(self.chaos, "Mortar", "SECONDARY"), ("MineGun", "MineGun"))  # fired on order
        self.assertEqual(cn.slot_weapons(self.chaos, "Mrls", "TERTIARY"), (None, None))
        self.assertEqual(cn.slot_weapons(self.chaos, "NoSuchUnit", "PRIMARY"), (None, None))

    def line(self, users, command="SWITCH_WEAPON", options="", slot="PRIMARY"):
        d = {"Command": command, "WeaponSlot": slot, "Options": options}
        return cn.weapon_lines(self.chaos, d, [(u, "") if isinstance(u, str) else u for u in users])

    def test_arrow(self):
        self.assertEqual([cn.arrow(35, 53), cn.arrow(350, 350), cn.arrow(None, 5), cn.arrow(5, None),
                          cn.arrow(None, None)], ["35 \xbb 53", "350", None, "5", None])

    def test_weapon_lines_attack(self):
        self.assertEqual(self.line(["Gun_Emp"]), ["Ground: Range 350 \xb7 Dmg 35 \xbb 53 [35 \xbb 53/s]"])
        self.assertEqual(self.line(["Gun_Minigun"]), ["Ground: Range 225 \xbb 300 \xb7 Dmg 10 \xbb 13 [10 \xbb 13/s]"])
        self.assertEqual(self.line(["Gun_Blade"]), ["Ground: Dmg 400 [200/s]"])        # Range rounds to 0: left out

    def test_weapon_lines_upgrades(self):
        # a lower number shows as it is; a change of target shows the start alone
        self.assertEqual(self.line(["Gun_Plasma"]), ["Ground: Range 500 \xb7 Dmg 200 \xbb 150 [200 \xbb 50/s]"])
        self.assertEqual(self.line(["Gun_Flame"]), ["Ground: Range 175 \xb7 Dmg 12 [12/s]"])

    def test_weapon_lines_range_only(self):
        self.assertEqual(self.line(["Gun_FlashBang"]), ["Range 175"])                     # SWITCH_WEAPON aims
        self.assertEqual(self.line(["Gun_MineGun"], "FIRE_WEAPON", "NEED_TARGET_POS"), ["Range 360"])  # shell lands
        self.assertEqual(self.line(["Gun_MineGun"], "FIRE_WEAPON", "OK_FOR_MULTI_SELECT"), [])     # does not aim
        for w in ("HoldDummy", "SupportDummy", "Suicide", "Launch"):     # cannot aim / does nothing / suicide / anywhere
            self.assertEqual(self.line(["Gun_" + w], "FIRE_WEAPON", "NEED_TARGET_ENEMY_OBJECT"), [], w)

    def test_weapon_lines_anywhere(self):
        # final review 2026-12-03: a call-in that reaches anywhere (Tech Airport paratroopers, Dmg 10 on the stand-in
        # shot) gets no line, not "Ground: Dmg 10"
        self.assertEqual(self.line(["Gun_CallIn"], "FIRE_WEAPON", "NEED_TARGET_POS"), [])

    def test_weapon_lines_agree(self):
        self.assertEqual(self.line(["Gun_Tw1", "Gun_Tw2"]), ["Ground + Air: Range 500 \xb7 Dmg 150"])  # /s differs
        self.assertEqual(self.line(["Gun_Emp", "Gun_FlashBang"]), [])                    # kinds differ
        self.assertEqual(self.line(["Gun_Emp", "Gun_HoldDummy"]), [])                    # one unit gets no line
        self.assertEqual(self.line(["Gun_Emp", "Mrls"], slot="TERTIARY"), [])            # nobody has the slot
        self.assertEqual(self.line([]), [])

    def test_weapon_lines_long_line(self):
        self.assertEqual(self.line(["Gun_Big"]), ["Ground + Air: Range 1225 \xbb 1300",
                                                 "Dmg 1500 \xbb 2200 [1500 \xbb 2200/s]"])


SCIENCE_INI = """
Science SCIENCE_Rank3
End
Science SCIENCE_Strike1
  PrerequisiteSciences = SCIENCE_Rank3
  Description = CONTROLBAR:TipStrike
End
Science SCIENCE_Strike2
  PrerequisiteSciences = SCIENCE_Strike1 SCIENCE_Rank3
  Description = CONTROLBAR:TipStrike2
End
Science AirF_SCIENCE_Strike1
  Description = CONTROLBAR:TipStrike
End
Science SCIENCE_Bomb
  Description = CONTROLBAR:TipBomb
End
Science SCIENCE_Unlock
  Description = CONTROLBAR:TipUnlock
End
SpecialPower StrikePower
  RequiredScience = SCIENCE_Strike1
  ReloadTime = 240000
End
SpecialPower AirF_StrikePower
  RequiredScience = AirF_SCIENCE_Strike1
  ReloadTime = 240000
End
SpecialPower BombPower
  RequiredScience = SCIENCE_Bomb
  ReloadTime = 180000
End
SpecialPower AirF_BombPower
  RequiredScience = SCIENCE_Bomb
  ReloadTime = 240000
End
SpecialPower UnusedPower
  RequiredScience = SCIENCE_Unlock
  ReloadTime = 60000
End
Science SCIENCE_Jam
  Description = CONTROLBAR:TipJam
End
Science Slth_SCIENCE_JamV2
  Description = CONTROLBAR:TipJam
End
SpecialPower JamPower
  RequiredScience = SCIENCE_Jam
  ReloadTime = 240000
End
SpecialPower Slth_JamPowerV2
  RequiredScience = Slth_SCIENCE_JamV2
  ReloadTime = 180000
End
""" + "".join(f"CommandButton Cmd_{n}\n  Command = SPECIAL_POWER\n  SpecialPower = {p}\nEnd\n" for n, p in
              (("Strike", "StrikePower"), ("AirFStrike", "AirF_StrikePower"), ("Bomb", "BombPower"),
               ("AirFBomb", "AirF_BombPower"), ("Jam", "JamPower JamPowerV2 JamPowerV3"),
               ("SlthJam", "Slth_JamPowerV2"))) + "".join(
    f"CommandButton Cmd_Buy{n}\n  Command = PURCHASE_SCIENCE\n  Science = {s}\nEnd\n" for n, s in
    (("Strike1", "SCIENCE_Strike1"), ("Strike2", "SCIENCE_Strike2"), ("AirFStrike", "AirF_SCIENCE_Strike1"),
     ("Bomb", "SCIENCE_Bomb"), ("Unlock", "SCIENCE_Unlock"), ("Jam", "SCIENCE_Jam"))) + """
CommandSet SciSet
  1 = Cmd_Strike
  2 = Cmd_AirFStrike
  3 = Cmd_Bomb
  4 = Cmd_AirFBomb
  5 = Cmd_BuyStrike1
  6 = Cmd_BuyStrike2
  7 = Cmd_BuyAirFStrike
  8 = Cmd_BuyBomb
  9 = Cmd_BuyUnlock
  10 = Cmd_Jam
  11 = Cmd_SlthJam
  12 = Cmd_BuyJam
End
PlayerTemplate FactionSci
  PurchaseScienceCommandSet = SciSet
End
"""


class ScienceTests(unittest.TestCase):
    """2026-12-02 design: the promotion screen shows a science's text, shared by every general who has that power."""

    def test_science_cooldowns(self):
        # Strike: both generals 4:00, level 2 through its level 1; Bomb: 3:00 / 4:00, left out; Unlock: its power
        # is on no used button; Jam (Chaos's GPS Scrambler): its button names three powers, the engine takes the
        # first (4:00), and the shared text's other science leads to 3:00, so it is left out (final review)
        self.assertEqual(cn.science_cooldowns(_fake_units(SCIENCE_INI)),
                         {"controlbar:tipstrike": "Cooldown 4:00", "controlbar:tipstrike2": "Cooldown 4:00"})

    def test_edit_entries(self):
        text = 'A:One\n"First"\nEND\n\nB:Two\n"Second \\n line"\nEND\n\nB:Two\n"Second \\n line"\nEND'
        self.assertEqual(cn.edit_entries(text, {"b:two": "New"}),
                         'A:One\n"First"\nEND\n\nB:Two\n"New"\nEND\n\nB:Two\n"New"\nEND')    # every copy
        with self.assertRaises(KeyError):
            cn.edit_entries(text, {"c:three": "x"})


class CanHitTests(unittest.TestCase):
    """Part 2: what a unit can hit, now or later (2026-11-29 design + plan-time findings)."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake_units()

    def hit(self, obj):
        return cn.can_hit(self.chaos, obj)

    def test_now_and_later(self):
        self.assertEqual(self.hit("Tank"), ("later", "now"))       # air only after the upgrade; car bomb ignored

    def test_marker_ignored_turret_adds_no_ground(self):
        self.assertEqual(self.hit("Spotter"), ("now", "off"))      # Chaos's Avenger: air only

    def test_unarmed_get_no_badge(self):
        # ShieldDozer: a contain only an upgrade's object fits in (Chaos's Armor General Dozer, final review): no
        # infantry can get in, so no passengers fire out
        for obj in ("Medic", "Fake", "Truck", "Crawler", "Para", "Jammer", "Plain", "ShieldDozer", "NoSuchObject"):
            self.assertIsNone(self.hit(obj), obj)

    def test_passengers_that_fire_out(self):
        self.assertEqual(self.hit("Bus"), ("later", "later"))
        self.assertEqual(self.hit("Bunker"), ("later", "later"))   # garrison
        self.assertEqual(self.hit("GunBus"), ("now", "later"))     # comes with an anti-air soldier inside

    def test_rider_vehicle(self):
        self.assertEqual(self.hit("Bike"), ("later", "now"))       # its rider's gun now, another rider's flak later

    def test_reskins(self):
        self.assertEqual(self.hit("TankD"), ("later", "now"))
        self.assertEqual(self.hit("TankC"), ("now", "off"))

    def test_stubs(self):
        self.assertEqual(self.hit("Stub"), ("later", "now"))
        self.assertIsNone(self.hit("MixStub"))                     # variations disagree
        self.assertIsNone(self.hit("GhostStub"))                   # a variation is missing


# stealth badge rules (2026-12-06 stealth + seats design, "Rules")
STEALTH_INI = """
Object Radar
  KindOf = STRUCTURE SELECTABLE
  Behavior = StealthDetectorUpdate ModuleTag_Detect
    DetectionRange = 400
  End
End
Object Center
  KindOf = STRUCTURE SELECTABLE
  Behavior = StealthDetectorUpdate ModuleTag_Detect
    DetectionRange = 300
    InitiallyDisabled = Yes
  End
End
Object Ninja
  KindOf = INFANTRY SELECTABLE
  Behavior = StealthUpdate ModuleTag_Stealth
    StealthDelay = 2500
  End
End
Object Camo
  KindOf = INFANTRY SELECTABLE
  Behavior = StealthUpdate ModuleTag_Stealth
    InnateStealth = No
  End
  Behavior = StealthUpgrade ModuleTag_Camo
    TriggeredBy = Upgrade_Camo
  End
End
Object Plainclothes
  KindOf = INFANTRY SELECTABLE
  Behavior = StealthUpdate ModuleTag_Stealth
    InnateStealth = No
  End
End
Object Cloaked
  KindOf = VEHICLE SELECTABLE
  Behavior = StealthUpdate ModuleTag_Stealth
    InnateStealth = No
    GrantedBySpecialPower = Yes
  End
End
Object Disguiser
  KindOf = VEHICLE SELECTABLE
  Behavior = StealthUpdate ModuleTag_Stealth
    DisguisesAsTeam = Yes
  End
End
Object Spy
  KindOf = INFANTRY SELECTABLE
  Behavior = StealthDetectorUpdate ModuleTag_Detect
    DetectionRange = 200
  End
  Behavior = StealthUpdate ModuleTag_Stealth
    InnateStealth = yes
  End
End
Object NinjaBike
  KindOf = VEHICLE SELECTABLE
  Behavior = StealthUpdate ModuleTag_Stealth
    UseRiderStealth = Yes
  End
  Behavior = RiderChangeContain ModuleTag_Riders
    Rider1 = Ninja RIDER1 WEAPON_RIDER1 STATUS_RIDER1 BikeCommandSet SET_NORMAL
    InitialPayload = Ninja 1
  End
End
Object EmptyBike
  KindOf = VEHICLE SELECTABLE
  Behavior = StealthUpdate ModuleTag_Stealth
    UseRiderStealth = Yes
  End
End
ObjectReskin SpyReskin Spy
End
Object SpyStub
  BuildVariations = Spy SpyReskin
End
Object MixedStub
  BuildVariations = Spy Radar
End
Object Sweeper
  KindOf = VEHICLE SELECTABLE
  Behavior = StealthDetectorUpdate ModuleTag_Mines
    ExtraRequiredKindOf = MINE
  End
  Behavior = StealthDetectorUpdate ModuleTag_Traps
    ExtraRequiredKindOf = DEMOTRAP
  End
End
Object TrapEyes
  KindOf = INFANTRY SELECTABLE
  Behavior = StealthDetectorUpdate ModuleTag_Traps
    ExtraRequiredKindOf = MINE
    ExtraForbiddenKindOf = AIRCRAFT INFANTRY VEHICLE
  End
End
Object SkyWatch
  KindOf = VEHICLE SELECTABLE
  Behavior = StealthDetectorUpdate ModuleTag_Sky
    ExtraRequiredKindOf = AIRCRAFT
  End
End
Object GroundWatch
  KindOf = VEHICLE SELECTABLE
  Behavior = StealthDetectorUpdate ModuleTag_Ground
    ExtraForbiddenKindOf = AIRCRAFT MINE DEMOTRAP
  End
End
Object PlanEyes
  KindOf = STRUCTURE
  Behavior = StealthDetectorUpdate ModuleTag_Mines
    ExtraRequiredKindOf = MINE
  End
  Behavior = StealthDetectorUpdate ModuleTag_Plan
    InitiallyDisabled = Yes
  End
End
"""


class StealthLevelsTests(unittest.TestCase):
    """The eye (sees stealth) and ghost (hides) levels of an object: now, later or off."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake_units(STEALTH_INI)

    def test_rules(self):
        lv = lambda o: cn.stealth_levels(self.chaos, o)
        self.assertEqual(lv("Radar"), ("now", "off"))
        self.assertEqual(lv("Center"), ("later", "off"))        # switched on later (Chaos: battle plan)
        self.assertEqual(lv("Ninja"), ("off", "now"))           # InnateStealth defaults to Yes (StealthUpdate.cpp)
        self.assertEqual(lv("Camo"), ("off", "later"))
        self.assertIsNone(lv("Plainclothes"))
        self.assertEqual(lv("Cloaked"), ("off", "later"))       # only from a General's Power
        self.assertEqual(lv("Disguiser"), ("off", "now"))       # a detector reveals a disguise
        self.assertEqual(lv("Spy"), ("now", "now"))
        self.assertEqual(lv("NinjaBike"), ("off", "now"))       # its starting rider's ghost
        self.assertEqual(lv("EmptyBike"), ("off", "now"))       # no rider: its own rules (engine calcStealthOwner)
        self.assertEqual(lv("SpyReskin"), ("now", "now"))
        self.assertEqual(lv("SpyStub"), ("now", "now"))
        self.assertIsNone(lv("MixedStub"))                      # variations disagree
        self.assertIsNone(lv("NoSuchObject"))
        self.assertIsNone(lv("Tank"))                           # FAKE_UNITS_INI's tank: neither

    def test_eye_needs_a_detector_that_sees_units(self):    # final review 2026-12-06, user: "Keep eye"
        lv = lambda o: cn.stealth_levels(self.chaos, o)
        self.assertIsNone(lv("Sweeper"))                        # mines and demo traps only (every Dozer / Worker)
        self.assertIsNone(lv("TrapEyes"))                       # Contra's style: mines, units forbidden
        self.assertEqual(lv("SkyWatch"), ("now", "off"))        # stealthed aircraft only: still an eye
        self.assertEqual(lv("GroundWatch"), ("now", "off"))
        self.assertEqual(lv("PlanEyes"), ("later", "off"))      # the detector that counts decides, not the first


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class StealthChaosTests(unittest.TestCase):
    """Stealth levels on the real Chaos v49 objects (2026-12-06 survey, spec "Expected results")."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)

    def test_chaos_anchors(self):
        for obj, want in (("AirF_AmericaInfantryColonelBurton", ("off", "now")),    # his detector: mines + traps only
                          ("AmericaVehicleDozer", None), ("GLAInfantryWorker", None),
                          ("ChinaVehicleAAJeep", ("now", "off")),                   # stealthed aircraft only
                          ("Chem_GLAInfantryJarmenKell", ("off", "now")),
                          ("Slth_GLAInfantryJarmenKell", ("now", "now")),
                          ("GLAInfantryRebel", ("off", "later")), ("AmericaJetStealthFighter", ("off", "now")),
                          ("AmericaPatriotBattery", ("now", "off")), ("AmericaStrategyCenter", ("later", "off")),
                          ("GLAVehicleRadarVan", ("now", "later")), ("Demo_GLAVehicleRadarVan", ("now", "off")),
                          # a build stub: BuildVariations = GLAVehicleRadarVan, so the factory makes that van
                          ("Chem_GLAVehicleRadarVan", ("now", "later"))):
            self.assertEqual(cn.stealth_levels(self.chaos, obj), want, obj)


LOW_POWER_INI = """
Object Turret
  KindOf = STRUCTURE POWERED
End
Object Shack
  KindOf = STRUCTURE
End
ObjectReskin TurretSkin Turret
  DisplayName = OBJECT:Skin
End
Object TurretB
  KindOf = IMMOBILE STRUCTURE POWERED
End
Object TurretStub
  KindOf = STRUCTURE
  BuildVariations = Turret TurretB
End
Object MixedPowerStub
  KindOf = STRUCTURE POWERED
  BuildVariations = Turret Shack
End
Object GhostStub
  KindOf = STRUCTURE POWERED
  BuildVariations = Turret NoSuchTurret
End
"""


class LowPowerTests(unittest.TestCase):
    """KindOf POWERED = switches off when its player's power runs low: Player::onPowerBrownOutChange ->
    iterateObjects(doPowerDisable) sets DISABLED_UNDERPOWERED on every POWERED object (2026-12-16 low-power design)."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake_units(LOW_POWER_INI)

    def test_rules(self):
        lp = lambda o: cn.low_power(self.chaos, o)
        self.assertIs(lp("Turret"), True)
        self.assertIs(lp("Shack"), False)
        self.assertIs(lp("TurretSkin"), True)          # a reskin keeps its parent's KindOf
        self.assertIs(lp("TurretStub"), True)          # the factory builds a variation: both powered
        self.assertIsNone(lp("MixedPowerStub"))        # variations disagree (the stub's own KindOf does not count)
        self.assertIsNone(lp("GhostStub"))             # a variation is missing
        self.assertIsNone(lp("NoSuchObject"))
        self.assertIs(lp("Tank"), False)               # FAKE_UNITS_INI's tank


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class LowPowerChaosTests(unittest.TestCase):
    """Low power on the real Chaos v49 objects (2026-12-16 survey: 61 build buttons, 37 names)."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)

    def test_chaos_anchors(self):
        for obj, want in (("ChinaGattlingCannon", True), ("AmericaPatriotBattery", True),
                          ("AmericaParticleCannonUplink", True), ("AmericaInfantryChronoSoldier", True),
                          ("AirF_AmericaInfantryChronoSoldier", True),     # a build stub of the Chrono Soldier
                          ("AmericaFireBase", False), ("AmericaPowerPlant", False),
                          ("ChinaPropagandaCenter", False)):              # Contra's is powered, Chaos's is not
            self.assertIs(cn.low_power(self.chaos, obj), want, obj)


CAPACITY_INI = """
Locomotor BigLoco
  Speed = 120
End
Locomotor VanLoco
  Speed = 70
End
Object Hauler
  KindOf = VEHICLE SELECTABLE
  Behavior = TransportContain ModuleTag_Contain
    Slots = 8
  End
End
Object Chopper
  KindOf = AIRCRAFT SELECTABLE
  Behavior = HelixContain ModuleTag_Contain
    Slots = 5
  End
End
Object TurretJet
  KindOf = AIRCRAFT SELECTABLE
  Behavior = HelixContain ModuleTag_Contain
    Slots = 1
    AllowInsideKindOf = PORTABLE_STRUCTURE
  End
End
Object Cafe
  KindOf = STRUCTURE
  Behavior = InternetHackContain ModuleTag_Contain
    Slots = 8
    AllowInsideKindOf = MONEY_HACKER
  End
End
Object Fort
  KindOf = STRUCTURE
  MaxSimultaneousOfType = 1
  Behavior = GarrisonContain ModuleTag_Contain
    ContainMax = 10
  End
End
Object Hole
  KindOf = STRUCTURE
  Behavior = TunnelContain ModuleTag_Contain
    TimeForFullHeal = 5000
  End
End
Object Hospital
  KindOf = STRUCTURE
  Behavior = HealContain ModuleTag_Contain
    Slots = 10
  End
End
Object Hero
  KindOf = INFANTRY SELECTABLE
  MaxSimultaneousOfType = 1
End
Object Nuke
  KindOf = STRUCTURE
  MaxSimultaneousOfType = DeterminedBySuperweaponRestriction
End
Object Odd2
  KindOf = STRUCTURE
  Behavior = CaveContain ModuleTag_Contain
    CaveIndex = 1
  End
End
Object Big
  KindOf = STRUCTURE
  BuildTime = 22.5
  EnergyProduction = -10
  MaxSimultaneousOfType = 1
  Locomotor = SET_NORMAL BigLoco
  Body = ActiveBody ModuleTag_Body
    MaxHealth = 12345.0
  End
  Behavior = GarrisonContain ModuleTag_Contain
    ContainMax = 10
  End
End
Object Van
  KindOf = VEHICLE SELECTABLE
  BuildTime = 15
  Locomotor = SET_NORMAL VanLoco
  Body = ActiveBody ModuleTag_Body
    MaxHealth = 400.0
  End
  Behavior = TransportContain ModuleTag_Contain
    Slots = 10
  End
End
"""


class CapacityTests(unittest.TestCase):
    """Seats / Garrison / Max for the tooltip top line (2026-12-06 stealth + seats design)."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake_units(CAPACITY_INI)
        cls.chaos.game_data = lambda field: {"MaxTunnelCapacity": "10"}.get(field)

    def test_capacity(self):
        cap = lambda o: cn.capacity(self.chaos, o)
        self.assertEqual(cap("Hauler"), {"Seats": "8"})
        self.assertEqual(cap("Chopper"), {"Seats": "5"})
        self.assertEqual(cap("TurretJet"), {})                  # a turret slot, no passengers
        self.assertEqual(cap("Cafe"), {"Seats": "8"})                   # hackers (MONEY_HACKER) are passengers
        self.assertEqual(cap("Fort"), {"Garrison": "10", "Max": "1"})
        self.assertEqual(cap("Hole"), {"Seats": "10 shared"})
        self.assertEqual(cap("Hospital"), {})                   # healing, not carrying
        self.assertEqual(cap("Hero"), {"Max": "1"})
        self.assertEqual(cap("Nuke"), {})                       # depends on the superweapon setting
        for obj in ("Bike", "Spotter", "ShieldDozer", "Tank"):  # rider, Overlord-style slots, nothing
            self.assertEqual(cap(obj), {}, obj)

    def test_unknown_contain_kind_stops(self):
        with self.assertRaisesRegex(ValueError, "CaveContain"):
            cn.capacity(self.chaos, "Odd2")

    def test_default_lines_have_no_capacity(self):          # Unit Lookup reads these and refuses unknown words
        self.assertEqual(cn.numbers_lines(self.chaos, "Van"), ["HP 400 \xb7 Speed 70 \xb7 Build 15s"])

    def test_capacity_on_the_top_line(self):
        self.assertEqual(cn.numbers_lines(self.chaos, "Van", capacity=True),
                         ["HP 400 \xb7 Speed 70 \xb7 Build 15s \xb7 Seats 10"])

    def test_capacity_moves_to_its_own_line(self):
        self.assertEqual(cn.numbers_lines(self.chaos, "Big", capacity=True),
                         ["HP 12345 \xb7 Speed 120 \xb7 Power -10 \xb7 Build 22.5s", "Garrison 10 \xb7 Max 1"])

    def test_capacity_alone(self):                           # nothing else to show: capacity is the first line
        self.assertEqual(cn.numbers_lines(self.chaos, "Hero", capacity=True), ["Max 1"])


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class CapacityChaosTests(unittest.TestCase):
    """Seats / Garrison / Max on the real Chaos v49 objects (2026-12-06 survey, spec "Expected results")."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)

    def test_chaos_capacity(self):
        cap = lambda o: cn.capacity(self.chaos, o)
        for obj, want in (("ChinaVehicleHelix", {"Seats": "5"}), ("Tank_ChinaVehicleHelix", {"Seats": "10"}),
                          ("Armor_AmericaVehicleStarLifter", {"Seats": "12"}), ("ChinaBunker", {"Garrison": "5"}),
                          ("AmericaFireBase", {"Garrison": "4"}),
                          ("ChinaInternetCenter", {"Seats": "8", "Max": "1"}),     # MaxSimultaneousOfType = 1
                          ("GLAVehicleBattleBus", {"Seats": "10"}), ("Demo_GLAVehicleBattleBus", {"Seats": "6"}),
                          ("AmericaInfantryColonelBurton", {"Max": "1"}), ("GLATankE100", {"Max": "3"}),
                          ("MAUS", {"Max": "3"}), ("AmericaFieldGun", {"Max": "5"}),
                          ("AmericaParticleCannonUplink", {}), ("GLAVehicleCombatBike", {}), ("ChinaTankOverlord", {}),
                          ("AmericaBarracks", {}), ("AmericaVehicleComanche", {}), ("Lazr_AmericaJetRaptor", {})):
            self.assertEqual(cap(obj), want, obj)
        n = self.chaos.game_data("MaxTunnelCapacity")
        self.assertRegex(n, r"^\d+$")
        self.assertEqual(cap("GLATunnelNetwork"), {"Seats": f"{n} shared"})

    def test_tooltip_lines(self):
        CB = self.chaos.ini["CommandButton"]
        d = lambda b: dict(cn._fields(CB[b.lower()]["lines"]))
        self.assertEqual(cn.button_lines(self.chaos, d("Command_ConstructGLAVehicleBattleBus"))[0],
                         "HP 400 \xb7 Speed 70 \xb7 Build 15s \xb7 Seats 10")
        self.assertTrue(cn.button_lines(self.chaos, d("Command_ConstructAmericaInfantryColonelBurton"))[0]
                        .endswith(" \xb7 Max 1"))


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class ChaosUnitTests(unittest.TestCase):
    """Numbers and badges on the real Chaos v49 objects."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)

    def test_numbers_on_chaos(self):
        lines = lambda obj: cn.numbers_lines(self.chaos, obj)
        line = lambda obj: " ".join(lines(obj))
        # 2026-12-02 per-target design (user's pick B): the unit, then one line per target
        self.assertEqual(lines("ChinaTankGattling"), ["HP 300 \xb7 Speed 40 \xb7 Build 8s",
                                                      "Ground: Range 150 \xb7 Dmg 15 [38/s]",
                                                      "Air: Range 350 \xb7 Dmg 12 [30/s]"])
        self.assertEqual(lines("ChinaTankOverlord"), ["HP 1100 \xb7 Speed 20 \xb7 Build 20s",
                                                      "Ground: Range 175 \xb7 Dmg 80 [70/s]"])
        # 2026-12-02: Power in the top line, signed, units too (the game counts units in the power bar)
        self.assertEqual(lines("AmericaParticleCannonUplink"), ["HP 7000 \xb7 Power -10 \xb7 Build 60s"])
        self.assertEqual(lines("AmericaVehicleCommandTruck")[0], "HP 900 \xb7 Speed 30 \xb7 Power +5 \xb7 Build 20s")
        self.assertEqual(lines("AmericaInfantryChronoSoldier")[0], "HP 360 \xb7 Speed 25 \xb7 Power -2 \xb7 Build 30s")
        self.assertEqual(lines("AmericaTankAvenger"),                              # Dmg from its laser turret
                         ["HP 300 \xb7 Speed 40 \xb7 Build 10s", "Air: Range 290 \xb7 Dmg 30 [75/s]"])
        self.assertEqual(lines("AmericaAirfield"), ["HP 1500 \xb7 Power -1 \xb7 Build 30s"])
        self.assertEqual(lines("AirF_AmericaAirfield"), ["HP 2500 \xb7 Power -1 \xb7 Build 30s"])   # shares its text
        self.assertEqual(lines("AmericaVehicleMedic"), ["HP 240 \xb7 Speed 60 \xb7 Build 10s"])
        self.assertEqual(lines("ChinaGunBattery"), ["HP 3000 \xb7 Power -4 \xb7 Build 30s",          # Chaos: 4
                                                    "Air: Range 420 \xb7 Dmg 115 [54/s]"])
        self.assertEqual(lines("Tank_ChinaTankOriginalEmperor"),                  # a damage-1 dummy, then its gun
                         ["HP 1700 \xb7 Speed 20 \xb7 Build 30s", "Ground: Range 175 \xb7 Dmg 90 [93/s]"])
        self.assertEqual(lines("Salv_GLAJetME262Fighter"),                        # its ground dummy: no line
                         ["HP 400 \xb7 Speed 190 \xb7 Build 20s", "Air: Range 430 \xb7 Dmg 8 [120/s]"])
        for obj in ("AmericaInfantryMissileDefender", "GLAInfantryTunnelDefender"):   # one gun / two matching
            self.assertEqual(lines(obj), ["HP 100 \xb7 Speed 20 \xb7 Build 5s",
                                          "Ground + Air: Range 175 \xb7 Dmg 40 [40/s]"], obj)
        self.assertEqual(lines("GLAStingerSite"), ["HP 1000 \xb7 Build 15s",          # the crew's range per target
                                                   "Ground: Range 225 \xb7 Dmg 40 [32/s] \xd73",
                                                   "Air: Range 400 \xb7 Dmg 30 [24/s] \xd73"])
        # the soldiers a vehicle comes with: named, not counted (user 2026-12-02, "i look at humvee not inside")
        self.assertEqual(lines("GLAVehicleBattleBus"), ["HP 400 \xb7 Speed 70 \xb7 Build 15s",
                                                        "Inside: RPG Trooper \xd74"])   # Chaos's name, Tunnel Defender
        self.assertEqual(lines("Spec_ChinaVehicleListeningOutpost"),
                         ["HP 240 \xb7 Speed 40 \xb7 Build 15s", "Air: Range 220 \xb7 Dmg 5 [150/s]",
                          "Inside: Grenadier Tank Hunter \xd72"])
        self.assertEqual(lines("ChinaVehicleTroopCrawler"),                       # they cannot fire out
                         ["HP 240 \xb7 Speed 40 \xb7 Build 15s", "Inside: Red Guard \xd78"])
        self.assertEqual(lines("ChinaVehicleBullfrog")[-1], "Inside: Ambassador")   # one: no x1
        self.assertEqual(lines("AmericaVehicleSwatVan")[-1], "Inside: Officer \xd78")   # both variations agree
        self.assertEqual(lines("Demo_GLAInfantryAngryMobNexus"),                  # mixed kinds: no Range
                         ["HP 99999 \xb7 Speed 18 \xb7 Build 15s", "Ground: Dmg 10 [16/s] \xd78 + 25 [14/s] \xd712"])
        self.assertEqual(lines("Slth_GLAVehicleHijackerCannon"),                  # 1 every 15.5 s: Range only
                         ["HP 180 \xb7 Speed 120 \xb7 Build 35s", "Ground + Air: Range 500"])
        self.assertEqual(lines("GLAInfantryFlakTrooper"),                         # flak bursts it creates: no Dmg
                         ["HP 150 \xb7 Speed 20 \xb7 Build 7s", "Ground: Range 185 \xb7 Dmg 80 [53/s]", "Air: Range 400"])
        self.assertEqual(lines("AmericaVehicleHumvee"),                           # its own gun, then who is inside
                         ["HP 240 \xb7 Speed 60 \xb7 Build 10s", "Ground: Range 150 \xb7 Dmg 15 [56/s]",
                          "Inside: Missile Defender \xd72"])
        self.assertEqual(lines("GLATankE100")[2], "Air: Range 370 \xb7 Dmg 13 [75/s]")        # its flak platform
        self.assertEqual(lines("Spec_ChinaTankGattling")[2], "Air: Range 350 \xb7 Dmg 10 [25/s]")   # its turret
        self.assertEqual(lines("Armor_AmericaInfantryMarineSqadNexus"),           # three kinds, 50 characters
                         ["HP 99999 \xb7 Speed 20 \xb7 Build 15s",
                          "Ground: Dmg 4 [34/s] \xd76 + 65 [30/s] \xd75 + 10 [7/s] \xd71",
                          "Air: Range 250 \xb7 Dmg 40 [27/s]"])
        for obj, dmg in (("AmericaTankCrusader", "Dmg 60 [30/s]"), ("ChinaTankGattling", "Dmg 15 [38/s]"),
                         ("AmericaInfantryRanger", "Dmg 6 [24/s]"), ("GLAInfantryRebel", "Dmg 5 [38/s]"),
                         ("Chem_GLAVehicleHandOfNurgle", "Dmg 150 [10/s]"),
                         ("AmericaVehicleTomahawk", "Dmg 150 [20/s]"),     # its aim before firing, given twice: last
                         ("AmericaInfantrySEAL", "Dmg 25 [231/s]"),        # ClipSize given twice: the last, 8
                         ("AmericaJetRaptor", "Dmg 100"),                     # a jet flies home to rearm: per shot
                         # 2026-12-02 second in-game round: attackers that showed no Dmg
                         ("Spec_ChinaVehicleGrinderCannon", "Dmg 264 [48/s]"),   # 33 flechettes x 8 per shell
                         ("GLAPlaneDesertFly", "Dmg 60 [1800/s]"),       # bullets burst for 20 + 40, one a frame
                         ("AmericaFieldGun", "Dmg 380 [30/s]"),           # fired only on order
                         ("AmericaTankMicrowave", "Dmg 10 [38/s]"),       # its aura
                         ("Infa_ChinaInfantryRedguard", "Dmg 1 [5/s]"),   # a real 1-damage gun
                         ("GLAStingerSite", "Dmg 40 [32/s] \xd73"),       # spawned soldiers
                         ("AmericaInfantryMarineSqadNexus", "Dmg 5.5 [64/s] \xd76 + 40 [40/s] \xd74"),
                         ("GLAInfantryTerrorist", "Dmg 500"), ("GLAVehicleBombTruck", "Dmg 2000"),   # the blast once
                         ("Demo_GLAVehicleCombatBike", "Dmg 700")):       # its starting terrorist's bomb
            self.assertTrue(lines(obj)[1].endswith(" " + dmg), (obj, lines(obj)))   # the Ground line
        for obj in ("AmericaVehicleBattleDozer",                                   # a crush stand-in
                    "Nuke_ChinaVehicleConvoyNukeTruck",                            # its death weapon is missing
                    "Slth_GLAVehicleHijackerCannon",                               # 1 every 15.5 s: a stand-in
                    "Tank_ChinaSupplyCenter"):                                     # its one-shot truck is its own
            self.assertNotIn("Dmg", line(obj), obj)
        for obj in ("AmericaVehicleCommandTruck", "FakeGLACommandCenter", "ChinaVehicleSupplyTruck",
                    "Armor_AmericaVehicleSupplyTruck"):                            # the last: only a car-bomb set
            self.assertNotIn("Range", line(obj), obj)

    def test_science_cooldowns_on_chaos(self):
        out = cn.science_cooldowns(self.chaos)
        self.assertEqual(out["controlbar:tooltipusasciencea10strike"], "Cooldown 4:00")          # 6 sciences agree
        self.assertEqual(out["controlbar:spec_tooltipchinasciencenapalmstrike2and3"], "Cooldown 4:00")   # levels 2-3
        self.assertNotIn("controlbar:tooltipchinasciencecarpetbomb", out)                         # 3:00 / 4:00
        self.assertNotIn("controlbar:tooltipsciencegpsscrambler", out)       # 4:00 / 3:00 (final review)

    def test_weapon_lines_on_chaos(self):
        # 2026-12-03 weapon-button design, the spec's pins (scratch run before building)
        users = cn.button_users(self.chaos)
        CB = self.chaos.ini["CommandButton"]
        line = lambda b: cn.weapon_lines(self.chaos, dict(fields(CB[b]["lines"])), users.get(b, []))
        expect = {
            "command_americamrlsemprockets": ["Ground: Range 350 \xb7 Dmg 35 \xbb 53 [30 \xbb 45/s]"],
            "airf_command_americaswitchtomachinegun": ["Ground: Range 225 \xbb 300 \xb7 Dmg 10 \xbb 13 [150 \xbb 195/s]"],
            "chem_command_glaanthraxbetawarhead": ["Ground: Range 450 \xb7 Dmg 125 \xbb 200 [22 \xbb 36/s]"],  # crate 2
            # its upgrade swaps in the fuel-air missile: a lower number, shown as it is
            "command_americaplasmatomahawkgroundattack": ["Ground + Air: Range 500 \xb7 Dmg 200 \xbb 150 [24 \xbb 9/s]"],
            "command_americatomahawkgroundattack": ["Ground + Air: Range 500 \xb7 Dmg 150"],   # two generals agree
            "command_americarangerswitchtoflagbanggrenades": ["Range 175"],
            "command_chinasiegesoldierflareattack": ["Range 360"],                             # its shell lands
            "command_battledozerbuildingweapon": ["Ground: Dmg 400 [200/s]"],
            # no WeaponSlot line: PRIMARY, the engine's default (ControlBar.cpp, m_weaponSlot = PRIMARY_WEAPON)
            "command_katyushagroundattack": ["Ground: Range 500 \xb7 Dmg 40 \xbb 60 [29 \xbb 44/s]"],
            # final review: the Enforcer's PLAYER_UPGRADE set has no WeaponSetUpgrade module, never used: no arrow
            "command_plasmatankfirepulse": ["Ground: Range 220 \xb7 Dmg 120 [92/s]"],
        }
        for b in ("command_mbtheshells",              # MBT 300, Command Tank 500, E100 2020: nothing agrees
                  "command_setecmtanktoholdfiremode",  # hold-fire dummy
                  "command_cameleoncamoflauge",        # does not aim
                  "command_bombtruckdetonatenow",      # suicide
                  "command_chinatankecmdisablevehicle",  # Range 200 / 300 by general
                  "command_genericgroundattack", "command_aircraftcarrierfire",
                  # final review: call-ins that reach anywhere (Dmg 10 on the stand-in shot)
                  "command_techairportparatroopersuperweapon", "command_techairportairstrikesuperweapon",
                  # final review: riders count; Jarmen 300 \xbb 400, on a combat bike 300 alone (nothing agrees)
                  "command_glainfantryjarmenkellsnipevehicleattack",
                  # the Exo Ranger's five riders switch to five different guns
                  "command_americaexosuitswitchtochaingun"):
            expect[b] = []
        self.assertEqual({b: line(b) for b in expect}, expect)

    def test_can_hit_on_chaos(self):
        expect = {"AmericaTankAvenger": ("now", "off"), "AmericaInfantryRanger": ("off", "now"),
                  "AmericaInfantryMissileDefender": ("now", "now"), "ChinaGunBattery": ("now", "off"),
                  "ChinaTankOverlord": ("later", "now"), "ChinaBunker": ("later", "later"),
                  "GLAVehicleBattleBus": ("now", "now"), "AmericaVehicleHumvee": ("now", "now"),
                  "ChinaVehicleTroopCrawler": ("off", "later"), "AmericaTankPaladin": ("off", "now"),
                  "Armor_AmericaTankPaladin": ("off", "now"), "Armor_AmericaPatriotBattery": ("now", "off"),
                  "GLATankBunker": ("later", "later")}                      # garrison of attacking vehicles
        for obj, hit in expect.items():
            self.assertEqual(cn.can_hit(self.chaos, obj), hit, obj)
        for obj in ("AmericaVehicleMedic", "AmericaVehicleCommandTruck", "FakeGLACommandCenter",
                    "ChinaVehicleSupplyTruck", "Armor_AmericaVehicleSupplyTruck", "AmericaVehicleDozer",
                    "ChinaVehicleDozer", "GLAVehicleBlackMarketTank", "AmericaPowerPlant",
                    "Armor_AmericaVehicleDozer"):
            self.assertIsNone(cn.can_hit(self.chaos, obj), obj)

    def test_can_hit_counts(self):
        # pinned from the first build (Chaos v49, 2026-11-29), over the objects of every build button of a used
        # command set; the planning prototype gave these numbers
        CB, OB = self.chaos.ini["CommandButton"], self.chaos.ini["Object"]
        in_sets = cn._in_used_sets(self.chaos)
        objs = {d.get("Object", "").lower() for k, b in CB.items() if k in in_sets
                for d in [dict(fields(b["lines"]))] if d.get("Command") in cn.BUILD} & set(OB)
        counts = collections.Counter(("Building" if self.chaos.kind(o) == "Building" else "Unit",
                                      cn.can_hit(self.chaos, o)) for o in objs)
        # Final review fix: a contain only an upgrade's object fits in (AllowInsideKindOf without INFANTRY or VEHICLE)
        # adds no passengers; 10 objects changed: Armor General Dozer (no badge), Paladin, Patriot, Battery Cannon,
        # Guardian and Vulcan turrets; Laser General Aurora, Comanche, Celebrus turret; Spectre Gattling Cannon
        self.assertEqual(counts, {
            ("Unit", ("off", "now")): 255, ("Unit", ("now", "now")): 110, ("Unit", ("later", "now")): 29,
            ("Unit", ("later", "later")): 8, ("Unit", ("off", "later")): 9, ("Unit", ("now", "off")): 6,
            ("Unit", None): 81,
            ("Building", None): 176, ("Building", ("off", "now")): 24, ("Building", ("now", "off")): 16,
            ("Building", ("later", "later")): 14, ("Building", ("later", "now")): 6, ("Building", ("now", "now")): 10})


FAKE_REDRAW_INI = """
Weapon RGun
  AttackRange = 100.0
End
Object Tank
  KindOf = VEHICLE SELECTABLE
  DisplayName = OBJECT:Tank
  CommandSet = TankSet
  SelectPortrait = PicTank_L
  WeaponSet
    Conditions = None
    Weapon = PRIMARY RGun
  End
  Behavior = StealthDetectorUpdate ModuleTag_Detect
    DetectionRange = 200
  End
  ButtonImage = PicTank
  UpgradeCameo1 = Up_Armor
  UpgradeCameo2 = Up_Missing
  Draw = W3DTankDraw ModuleTag_Draw
    DefaultConditionState
      Model = PicTank
    End
  End
End
Object Jeep
  KindOf = VEHICLE
  DisplayName = OBJECT:Humvee
  CommandSet = JeepSet
  SelectPortrait = PicHummer_L
  UpgradeCameo1 = Up_Free
End
Object Jeep2
  KindOf = VEHICLE
  DisplayName = OBJECT:AdvHumvee
  CommandSet = JeepSet
  SelectPortrait = PicHummer_L
End
Object Twin1
  KindOf = INFANTRY
  DisplayName = OBJECT:Twin
  CommandSet = TwinSet
  SelectPortrait = PicTwin_L
  WeaponSet
    Conditions = None
    Weapon = PRIMARY RGun
  End
  Behavior = StealthDetectorUpdate ModuleTag_Detect
    DetectionRange = 200
  End
End
Object Twin2
  KindOf = INFANTRY
  DisplayName = OBJECT:Twin
  CommandSet = TwinSet
  SelectPortrait = PicTwin_L
End
Object Lonely
  KindOf = VEHICLE
  DisplayName = OBJECT:Lonely
  SelectPortrait = PicLonely_L
End
Object BaseCar
  KindOf = VEHICLE
  DisplayName = OBJECT:Car
  SelectPortrait = PicCar_L
End
ObjectReskin CarB BaseCar
  CommandSet = CarSet
End
Object Odd
  KindOf = STRUCTURE
  DisplayName = OBJECT:Odd
  CommandSet = OddSet
  ButtonImage = PicShared
End
Object Tank2
  KindOf = VEHICLE
  DisplayName = OBJECT:Tank
  CommandSet = TankSet
  SelectPortrait = PicShared
End
Object AnimUnit
  KindOf = VEHICLE
  DisplayName = OBJECT:Anim
  CommandSet = TankSet
  SelectPortrait = PicAnim
End
Object Ghost
  KindOf = VEHICLE
  DisplayName = OBJECT:Ghost
  CommandSet = TankSet
  SelectPortrait = PicGhost_L
End
Object StubCar
  KindOf = VEHICLE
  ButtonImage = PicStub
  BuildVariations = RealCar
End
Object RealCar
  KindOf = VEHICLE
  DisplayName = OBJECT:RealCar
  CommandSet = CarSet
  ButtonImage = PicStub
End
Object StubMix
  KindOf = VEHICLE
  ButtonImage = PicMix
  BuildVariations = RealCar Tank
End
Object Sturm
  KindOf = SELECTABLE VEHICLE
  DisplayName = OBJECT:Sturm
  SelectPortrait = PicEmplace_L
End
Object Emplace
  KindOf = STRUCTURE
  DisplayName = OBJECT:Emplace
  CommandSet = TankSet
  SelectPortrait = PicEmplace_L
End
Object DroneAir
  KindOf = SELECTABLE AIRCRAFT
  DisplayName = OBJECT:Drone
  SelectPortrait = PicDrone_L
End
Object DroneCar
  KindOf = SELECTABLE VEHICLE
  DisplayName = OBJECT:Drone
  SelectPortrait = PicDrone_L
End
Object Tankette
  KindOf = SELECTABLE VEHICLE
  DisplayName = OBJECT:Tankette
  SelectPortrait = PicTankette_L
End
Object TankAlso
  KindOf = SELECTABLE VEHICLE
  DisplayName = OBJECT:Tank
  SelectPortrait = PicTankette_L
End
Object ScudCar
  KindOf = SELECTABLE VEHICLE
  DisplayName = OBJECT:ScudCar
  SelectPortrait = PicScud_L
End
Object ScudPit
  KindOf = SELECTABLE STRUCTURE
  DisplayName = OBJECT:ScudPit
  SelectPortrait = PicScud_L
End
Object Shy
  KindOf = SELECTABLE NO_SELECT VEHICLE
  DisplayName = OBJECT:Shy
  SelectPortrait = PicTwin_L
End
Object SpySat
  KindOf = STRUCTURE
  DisplayName = OBJECT:SpySat
  CommandSet = TankSet
  SelectPortrait = PicSat_L
End
Object Bunker
  KindOf = STRUCTURE
  DisplayName = OBJECT:Bunker
  CommandSet = TankSet
  SelectPortrait = PicBunker_L
End

Animation A
  Image = PicAnim
End

CommandSet TankSet
  1 = Cmd_BuildTank
  2 = Cmd_BuyQueue
  3 = Cmd_BuildStub
  4 = Cmd_BuildMix
End
CommandButton Cmd_BuildStub
  Command = UNIT_BUILD
  Object = StubCar
End
CommandButton Cmd_BuildMix
  Command = UNIT_BUILD
  Object = StubMix
End
CommandButton Cmd_BuildTank
  Command = UNIT_BUILD
  Object = Tank
  TextLabel = CONTROLBAR:Tank
  ButtonImage = PicBtnTank
End
CommandButton Cmd_BuyQueue
  Command = PLAYER_UPGRADE
  Upgrade = Up_Queue
  TextLabel = CONTROLBAR:Queue
  ButtonImage = PicBtnQueue
End
CommandButton Cmd_BuildPicFree
  Command = UNIT_BUILD
  Object = PicFree
  CursorName = PicFree
End
ParticleSystem Smoke
  Shader = PicFree
End

Upgrade Up_Armor
  DisplayName = UPGRADE:Armor
  BuildCost = 2000
  ButtonImage = PicArmor
End
Upgrade Up_Free
  DisplayName = UPGRADE:Free
  BuildCost = 0
  ButtonImage = PicFree
End
Upgrade Up_Queue
  DisplayName = UPGRADE:Queue
  BuildCost = 500
  ButtonImage = PicQueue
End
""" + "".join(f"MappedImage {p}\n  Texture = T.tga\nEnd\n" for p in (
    "PicTank_L", "PicTank", "PicHummer_L", "PicTwin_L", "PicLonely_L", "PicCar_L", "PicShared", "PicAnim",
    "PicBtnTank", "PicBtnQueue", "PicArmor", "PicFree", "PicQueue", "PicStub", "PicMix", "PicEmplace_L", "PicSat_L",
    "PicBunker_L", "PicDrone_L", "PicTankette_L", "PicScud_L"))

FAKE_REDRAW_STRINGS = {"object:tank": "Tank", "object:humvee": "Humm-Vee", "object:advhumvee": "Advanced Humm-Vee",
                       "object:twin": "Twin", "object:lonely": "Lonely", "object:car": "Car", "object:odd": "Odd",
                       "object:anim": "Anim", "object:ghost": "Ghost", "object:realcar": "Real Car",
                       "object:sturm": "Sturmtiger", "object:emplace": "Sturmtiger Emplacement",
                       "object:shy": "Shy Prop", "object:drone": "Drone", "object:tankette": "Tankette",
                       "object:scudcar": "Scud Launcher", "object:scudpit": "Scud Position",
                       "object:spysat": "Spy Satellite -- Capture to reveal the entire map.",
                       "object:bunker": "Flak Bunker - Capture to shoot down aircraft",
                       "upgrade:armor": "&Composite Armor ",
                       "upgrade:free": "Free Fix", "upgrade:queue": "Queue Up", "controlbar:tank": "Tank",
                       "controlbar:queue": "Queue Up"}


class RedrawCollectTests(unittest.TestCase):
    """Pictures shown outside the command bar (unit panel portrait and upgrade pictures, build queue, passengers):
    each gets a name only if every use agrees on one name and one icon (2026-11-28 design)."""

    @classmethod
    def setUpClass(cls):
        chaos = cn.Chaos.__new__(cn.Chaos)          # real Chaos methods on a tiny INI instead of the archives
        chaos.ini, chaos.strings = cn.parse_ini([FAKE_REDRAW_INI]), FAKE_REDRAW_STRINGS
        redraws, cls.left = cn.collect_redraws(chaos)
        cls.by_pic = {r.picture: r for r in redraws}
        hidden = cn.Entry("Cmd_Hidden", "", "", "PicTank", {}, "")     # a skipped button still showing PicTank
        _r, cls.left_with_skipped = cn.collect_redraws(chaos, [hidden])

    def test_portrait_unit_and_upgrade_named(self):
        self.assertEqual(self.by_pic["PicTank_L"][1:3], ("Tank", "Vehicle"))
        self.assertEqual(self.by_pic["PicTank_L"].where, ("portrait",))
        self.assertEqual(self.by_pic["PicTank"].where, ("unit",))
        self.assertEqual(self.by_pic["PicArmor"][1:3], ("Composite Armor", "Upgrade"))   # & and spaces cleaned
        self.assertEqual(self.by_pic["PicArmor"].md, {"Texture": "T.tga"})

    def test_free_upgrade_has_no_icon(self):
        self.assertEqual(self.by_pic["PicFree"][1:3], ("Free Fix", ""))

    def test_queue_upgrade_from_button(self):
        self.assertEqual(self.by_pic["PicQueue"][1:5], ("Queue Up", "Upgrade", {"Texture": "T.tga"}, ("upgrade",)))

    def test_portrait_and_unit_picture_carry_what_it_can_hit(self):
        self.assertEqual(self.by_pic["PicTank_L"].hit, ("off", "now"))
        self.assertEqual(self.by_pic["PicTank"].hit, ("off", "now"))

    def test_badge_disagreement_keeps_name_and_icon(self):
        # the Ranger portrait case: one user armed, one not -> name and icon, no badge
        self.assertEqual(self.by_pic["PicTwin_L"][1:3], ("Twin", "Infantry"))
        self.assertIsNone(self.by_pic["PicTwin_L"].hit)

    def test_upgrade_pictures_have_no_badge(self):
        self.assertIsNone(self.by_pic["PicArmor"].hit)

    def test_redraw_stealth_needs_agreement(self):        # 2026-12-06 stealth + seats design
        self.assertEqual(self.by_pic["PicTank_L"].stealth, ("now", "off"))           # one user, a detector
        self.assertEqual(self.by_pic["PicTank"].stealth, ("now", "off"))
        self.assertEqual(self.by_pic["PicTwin_L"][1:3], ("Twin", "Infantry"))        # name and icon stay
        self.assertIsNone(self.by_pic["PicTwin_L"].stealth)                          # Twin1 sees, Twin2 not
        self.assertIsNone(self.by_pic["PicArmor"].stealth)                           # upgrade picture

    def test_redraw_power_needs_agreement(self):          # 2026-12-16 low-power design
        self.assertIs(self.by_pic["PicTank_L"].power, False)
        self.assertIsNone(self.by_pic["PicArmor"].power)                             # upgrade picture
        ini = (FAKE_REDRAW_INI
               .replace("KindOf = VEHICLE SELECTABLE\n  DisplayName = OBJECT:Tank\n",
                        "KindOf = VEHICLE SELECTABLE POWERED\n  DisplayName = OBJECT:Tank\n", 1)
               .replace("KindOf = INFANTRY\n  DisplayName = OBJECT:Twin\n",
                        "KindOf = INFANTRY POWERED\n  DisplayName = OBJECT:Twin\n", 1))
        chaos = cn.Chaos.__new__(cn.Chaos)
        chaos.ini, chaos.strings = cn.parse_ini([ini]), FAKE_REDRAW_STRINGS
        by_pic = {r.picture: r for r in cn.collect_redraws(chaos)[0]}
        self.assertIs(by_pic["PicTank_L"].power, True)
        self.assertIs(by_pic["PicTank"].power, True)
        self.assertIsNone(by_pic["PicTwin_L"].power)                                 # Twin1 powered, Twin2 not
        self.assertEqual(by_pic["PicTwin_L"][1:3], ("Twin", "Infantry"))             # name and icon stay

    def test_shared_with_different_names_left(self):
        self.assertIn("PicHummer_L", self.left)
        self.assertNotIn("PicHummer_L", self.by_pic)

    def test_shared_with_same_name_named_once(self):
        self.assertEqual(self.by_pic["PicTwin_L"][1:3], ("Twin", "Infantry"))

    def test_disagreeing_categories_left(self):
        # one unit's portrait is another unit's own picture, under another name: no name rather than a wrong one
        self.assertIn("PicShared", self.left)
        self.assertNotIn("PicShared", self.by_pic)

    def test_reskin_inherits(self):   # CarB has only a CommandSet: portrait and name come from BaseCar (not used itself)
        self.assertEqual(self.by_pic["PicCar_L"][1:3], ("Car", "Vehicle"))

    def test_unused_object_ignored(self):
        self.assertNotIn("PicLonely_L", self.by_pic)
        self.assertNotIn("PicLonely_L", self.left)

    def test_picture_used_elsewhere_left(self):
        self.assertIn("PicAnim", self.left)
        self.assertNotIn("PicAnim", self.by_pic)

    def test_skipped_button_picture_left(self):
        self.assertIn("PicTank", self.left_with_skipped)
        self.assertNotIn("PicTank", self.left)

    def test_missing_upgrade_and_picture_ignored(self):
        self.assertNotIn("PicGhost_L", self.by_pic)
        self.assertNotIn("PicGhost_L", self.left)

    def test_selectable_object_without_command_set_counts(self):
        # final review: the game shows the portrait of anything selectable. Chaos's Sturmtiger, dropped by a General's
        # Power, gets its command bar from a rider, not a CommandSet line; its portrait must not say "Emplacement".
        # 2026-12-19 shared pictures design (user: "please check sturmtiger unit bro"): it says the name both users
        # start with, "Sturmtiger", without an icon (vehicle and building disagree)
        self.assertEqual(self.by_pic["PicEmplace_L"][1:3], ("Sturmtiger", ""))
        self.assertNotIn("PicEmplace_L", self.left)

    def test_same_name_different_icons_named_without_icon(self):     # 2026-12-19 shared pictures design
        self.assertEqual(self.by_pic["PicDrone_L"][1:3], ("Drone", ""))

    def test_prefix_needs_a_whole_word(self):        # "Tank" does not start "Tankette": names differ, left
        self.assertIn("PicTankette_L", self.left)
        self.assertNotIn("PicTankette_L", self.by_pic)

    def test_leading_words_only_left(self):          # "Scud" alone would say too little (Chaos's SCUD Launcher/Position)
        self.assertIn("PicScud_L", self.left)
        self.assertNotIn("PicScud_L", self.by_pic)

    def test_no_select_object_does_not_count(self):
        self.assertEqual(self.by_pic["PicTwin_L"][1:3], ("Twin", "Infantry"))

    def test_tooltip_sentence_cut_to_the_name(self):
        # final review: captured tech buildings' DisplayName is a whole sentence after " -- " or " - "
        self.assertEqual(self.by_pic["PicSat_L"].name, "Spy Satellite")
        self.assertEqual(self.by_pic["PicBunker_L"].name, "Flak Bunker")

    def test_build_stub_takes_its_variations_name(self):
        # Chaos's SupW_AmericaVehicleChinook has no name, only BuildVariations = AmericaVehicleChinook: the factory
        # makes the named Chinook, so its queue picture shows that name (2026-11-28 ruling); variations that disagree
        # give no name
        self.assertEqual(self.by_pic["PicStub"][1:3], ("Real Car", "Vehicle"))
        self.assertIn("PicMix", self.left)

    def test_names_of_other_things_are_not_picture_uses(self):
        # Chaos's Humm-Vee picture AVBradvee is also its 3D model name, and a button builds the object "Warhog" whose
        # picture is Warhog: model, object, cursor and shader names are not pictures (2026-11-28 ruling)
        self.assertEqual(self.by_pic["PicTank"][1:3], ("Tank", "Vehicle"))
        self.assertEqual(self.by_pic["PicFree"][1:3], ("Free Fix", ""))

    def test_button_pictures_are_not_uses(self):
        # command buttons get their own named pictures; their Chaos picture is not redrawn for them
        self.assertNotIn("PicBtnTank", self.by_pic)
        self.assertNotIn("PicBtnTank", self.left)

    def test_sorted_output(self):
        self.assertEqual(list(self.by_pic), sorted(self.by_pic, key=str.lower))
        self.assertEqual(self.left, sorted(self.left, key=str.lower))


class PictureTests(unittest.TestCase):
    def test_picture_without_coords_is_whole_sheet(self):
        # Chaos's TWSweetTooth has no Coords line: the game then draws the whole texture
        chaos = cn.Chaos.__new__(cn.Chaos)
        sheet = Image.new("RGB", (122, 98), (1, 2, 3))
        sheet.putpixel((121, 97), (200, 0, 0))
        chaos._sheets = {"sweettooth.tga": sheet}
        pic = chaos.picture({"Texture": "SweetTooth.tga", "TextureWidth": "122", "TextureHeight": "98"})
        self.assertEqual((pic.size, pic.getpixel((121, 97))), ((122, 98), (200, 0, 0)))


class TgaTests(unittest.TestCase):
    def test_tga_header(self):
        img = Image.new("RGB", (4, 2), (10, 20, 30))
        img.putpixel((0, 0), (255, 0, 0))
        data = cn.tga_bytes(img)
        self.assertEqual((data[2], data[16], data[17] & 0x20), (2, 24, 0))   # uncompressed, 24-bit, bottom-left
        self.assertEqual((int.from_bytes(data[12:14], "little"), int.from_bytes(data[14:16], "little")), (4, 2))
        self.assertEqual(Image.open(io.BytesIO(data)).convert("RGB").tobytes(), img.tobytes())


def _no_icons(text):
    """Test-only: a Tactical Generals.str text with its icons taken out (tip_font.iconize and mark_icons backwards)."""
    words = "".join(ch for key, (ch, _cp) in tip_font.ICONS.items() if key not in ("arrow", "strong", "weak"))
    text = re.sub("[" + words + "] ", "", text)
    return (text.replace(" \xa4 ", " \xbb ").replace("\xa6 STRONG vs.", "+ STRONG vs.")
            .replace("\xa8 WEAK vs.", "- WEAK vs."))


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class OverlayTests(unittest.TestCase):
    """Chaos.add_overlay: the Heavy Weapons Plant's INI files and text layered over the reader (2026-12-08; final
    review fix: the plant ships copies of Chaos's CommandSet.ini and CommandButton.ini, the only ones the exe reads)."""

    @classmethod
    def setUpClass(cls):
        from tools import heavy_weapons_plant as hwp
        cls.hwp = hwp
        cls.plain = cn.Chaos(CHAOS_DIR, GAME_DIR)
        cls.chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)
        cls.built_before = cn.built_objects(cls.chaos)          # fills the reader's cache before the overlay
        cls.files, cls.labels = hwp.overlay(cls.chaos)
        cls.chaos.add_overlay(cls.files, cls.labels)
        cls.plain_entries = cn.collect(cls.plain)[0]
        cls.entries = cn.collect(cls.chaos)[0]
        cls.by_button = {e.button: e for e in cls.entries}

    def test_dozer_set_has_plant_slot(self):
        def slots(c):
            return dict(cn._fields(c.ini["CommandSet"]["tank_chinadozercommandset"]["lines"]))
        self.assertEqual(slots(self.chaos).get("12"), "PRIV_Command_ConstructHeavyWeaponsPlant")
        self.assertNotIn("12", slots(self.plain))
        self.assertEqual(cn._first(self.chaos.ini["Object"], "Tank_ChinaVehicleDozer", "CommandSet"),
                         "Tank_ChinaDozerCommandSet")

    def test_plant_buttons_collected(self):
        plant = self.by_button["PRIV_Command_ConstructHeavyWeaponsPlant"]
        self.assertEqual((plant.name, plant.kind, plant.picture), ("Heavy Weapons Plant", "Building", "PRIVHWP_Plant"))
        v4 = self.by_button["PRIV_Command_ConstructV4Launcher"]
        self.assertEqual((v4.name, v4.kind, v4.picture), ("V4 Launcher", "Vehicle", "PRIVHWP_V4"))
        self.assertEqual(v4.hit, ("off", "now"))                 # ground only

    def test_crazy_tanks_get_cameo_names(self):
        # Crazy super tanks (2026-12-18): both build buttons collected, named, with their pictures; Lead Beam's picture
        # is cut from Crazy's own sheet, which the overlay carries
        lead = self.by_button["PRIV_Command_ConstructLeadBeam"]
        lord = self.by_button["PRIV_Command_ConstructGattlinglord"]
        self.assertEqual((lead.name, lead.kind, lead.picture), ("Lead Beam", "Vehicle", "LeadBeam"))
        self.assertEqual((lord.name, lord.kind, lord.picture), ("Gattlinglord", "Vehicle", "PRIVHWP_Gattlinglord"))
        self.assertEqual(self.chaos.picture(lead.md).size, (60, 48))

    def test_overlay_files_and_strings(self):
        self.assertEqual(self.chaos.overlay_files, {p.lower(): d for p, d in self.files.items()})
        self.assertEqual(self.chaos.overlay_strings, self.labels)
        self.assertEqual(self.chaos.strings["object:privheavyweaponsplant"], "Heavy Weapons Plant")

    def test_command_button_ini_is_the_overlay_copy(self):
        # Cameo Names patches the CommandButton.ini the game would read: the plant's copy (Chaos's + its 2 buttons)
        ours = self.chaos.command_button_ini()
        self.assertEqual(ours, self.files[self.hwp.COMMAND_BUTTON_INI])
        self.assertTrue(ours.startswith(self.plain.command_button_ini()))
        self.assertEqual(self.plain.command_button_ini(),
                         bigfile.read_file(os.path.join(CHAOS_DIR, "!Shw_ini.gib"), "Data\\INI\\CommandButton.ini"))

    def test_plant_picture_from_overlay_texture(self):
        # the plant ships its own picture sheet (Art\Textures\PRIVHWP_Plant.tga, 2026-12-08): Cameo Names cuts the
        # plant's button and portrait from it, as the game does
        for pic in ("privhwp_plant", "privhwp_plant_l"):
            md = dict(cn._fields(self.chaos.ini["MappedImage"][pic]["lines"]))
            self.assertEqual(md["Texture"], "PRIVHWP_Plant.tga")
            got = self.chaos.picture(md)
            self.assertEqual((got.mode, got.size), ("RGB", cn.CELL), pic)
            self.assertEqual(got.tobytes(), self.hwp.plant_picture().tobytes(), pic)
        self.assertEqual(self.by_button["PRIV_Command_ConstructHeavyWeaponsPlant"].md["Texture"], "PRIVHWP_Plant.tga")
        with self.assertRaises(KeyError):
            self.plain.picture({"Texture": "PRIVHWP_Plant.tga"})

    def test_plain_reader_has_no_overlay(self):
        self.assertEqual((self.plain.overlay_strings, self.plain.overlay_files), ({}, {}))
        self.assertNotIn("object:privheavyweaponsplant", self.plain.strings)

    def test_other_entries_unchanged(self):
        new = PLANT_BUTTONS          # every plant, unit and copied Crazy button (2026-12-19)
        self.assertEqual([e for e in self.entries if e.button not in new], self.plain_entries)
        self.assertEqual(len(self.entries), len(self.plain_entries) + len(new))

    def test_caches_cleared(self):
        self.assertNotIn("priv_tank_chinaheavyweaponsplant", self.built_before)
        self.assertIn("priv_tank_chinaheavyweaponsplant", cn.built_objects(self.chaos))

    def test_ini_files_stay_chaos(self):
        self.assertEqual(self.chaos.ini_files, self.plain.ini_files)


# Everything the Heavy Weapons Plant adds, from its tables (every general's plant and units since 2026-12-19; Kwai's
# plant, V4 and two Crazy tanks before): {button: the picture Cameo Names cuts its cell from} for the plants' dozer
# buttons, the units' build buttons and Crazy's 3 copied buttons (M.R.L.S. Ground Attack, Propaganda Truck speakers,
# Major Nuker beacon)
from tools import heavy_weapons_plant as _hwp     # noqa: E402
CRAZY_COPIED = {"Infa_Command_ChinaMRLSGroundAttack": "SNMLRSGroundAttack",
                "Infa_Command_ActivateSpeakers": "SSNationalism",
                "Command_MajorNukerFireNuclearStrikeBeacon": "MajorNuker"}
PLANT_CELLS = {**{p.button: p.picture for p in _hwp.PLANTS},
               **{u.button: u.picture for u in _hwp.UNITS + _hwp.CRAZY_UNITS}, **CRAZY_COPIED,
               **{b[0]: b[4] for b in _hwp.OWN_BUTTONS}}     # + the Typhoon Truck's two mode buttons (2026-12-27)
PLANT_BUTTONS = frozenset(PLANT_CELLS)
# redrawn: the plants' pictures and portraits, each Crazy unit's picture and portrait. Crazy's Combat Cycle Squad
# picture, which its two members (named "Combat Cycle") share, says "Combat Cycle" with no icon since the shared
# pictures rule (merged 2026-12-19; before it, no name rather than a wrong one)
PLANT_PICTURES = tuple(sorted({_hwp.PIC_PLANT, _hwp.PIC_PLANT_PORTRAIT,
                               *(n for p in (_hwp.PIC_PLANT_USA, _hwp.PIC_PLANT_GLA) for n in (p, p + "_L")),
                               *(n for u in _hwp.CRAZY_UNITS for n in (u.picture, _hwp._portrait(u)))}))
# every one gets a CCN_TIP tooltip but the Propaganda Truck's Activate Speakers: its upgrade has no research time, so
# Cameo Names has no line to add and it keeps Crazy's own tooltip
# (2026-12-27) nor the Typhoon Truck's two mode buttons: its guns only push (STATUS damage), no numbers to list
PLANT_UNTIPPED = frozenset({"Infa_Command_ActivateSpeakers"} | {b[0] for b in _hwp.OWN_BUTTONS})
PLANT_TIPS = tuple((cn.TIP_PREFIX + b).lower() for b in sorted(PLANT_BUTTONS - PLANT_UNTIPPED))


def plant_set_buttons_missing(command_button_ini):
    """Buttons the Heavy Weapons Plant's CommandSet.ini names that neither a Cameo Names CommandButton.ini nor the
    game's Default\\CommandButton.ini defines, read the way the game reads them (a header may start with spaces). The
    exe reads one CommandButton.ini, and a list naming a missing button stops the game (2026-12-08 final review)."""
    from tools import heavy_weapons_plant as hwp

    def parse(texts):
        return cn.parse_ini("\n".join(line.lstrip() for line in t.splitlines()) for t in texts)
    chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)
    default = chaos.ini_files.get("data\\ini\\default\\commandbutton.ini")
    texts = ([bigfile.read_file(*default).decode("latin-1")] if default else []) + [command_button_ini.decode("latin-1")]
    buttons = parse(texts)["CommandButton"]
    sets = parse([hwp.command_set_ini(chaos)])["CommandSet"]
    return sorted({b for s in sets.values() for _slot, b in cn._fields(s["lines"]) if b.lower() not in buttons})


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class OwnPictureTests(unittest.TestCase):
    """2026-12-19 vehicle crew design (user: "bro vehicle crew from gla too bro"; pick "Crew only"): the GLA Vehicle
    Crew shares the Fundamentalist's pictures with two other names, so it gets its own copies through a copy of
    Chaos's TankCrew.ini with only its two picture lines changed."""

    CREW_INI = "Data\\INI\\Object\\GLA\\Vanilla\\Infantry\\TankCrew.ini"

    @classmethod
    def setUpClass(cls):
        cls.chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)
        cls.chaos_crew = bigfile.read_file(*cls.chaos.ini_files[cls.CREW_INI.lower()])
        cls.files, cls.images = cn.own_pictures(cls.chaos)
        cls.chaos.add_overlay(cls.files, {}, cls.images)
        _entries, skipped = cn.collect(cls.chaos)
        redraws, cls.left = cn.collect_redraws(cls.chaos, skipped)
        cls.by_pic = {r.picture.lower(): r for r in redraws}

    def test_copy_changes_only_the_two_picture_lines(self):
        self.assertEqual(list(self.files), [self.CREW_INI])
        old = self.chaos_crew.split(b"\r\n")
        new = self.files[self.CREW_INI].split(b"\r\n")
        self.assertEqual(len(old), len(new))                         # CRLF kept, nothing added or dropped
        changed = [(a, b) for a, b in zip(old, new) if a != b]
        self.assertEqual(changed, [(b"  SelectPortrait         = SUFundamentalists_L",
                                    b"  SelectPortrait         = CCN_GLAInfantryTankCrew_L"),
                                   (b"  ButtonImage            = SUFundamentalists",
                                    b"  ButtonImage            = CCN_GLAInfantryTankCrew")])

    def test_new_pictures_copy_the_fundamentalist(self):
        self.assertEqual(self.images, {"CCN_GLAInfantryTankCrew_L": "SUFundamentalists_L",
                                       "CCN_GLAInfantryTankCrew": "SUFundamentalists"})
        MI = self.chaos.ini["MappedImage"]
        for new, old in self.images.items():
            self.assertEqual(MI[new.lower()]["lines"], MI[old.lower()]["lines"])
            self.assertEqual(MI[new.lower()]["name"], new)

    def test_crew_pictures_named(self):
        for pic in ("ccn_glainfantrytankcrew_l", "ccn_glainfantrytankcrew"):
            r = self.by_pic[pic]
            self.assertEqual((r.name, r.kind, r.hit, r.stealth, r.power), ("Vehicle Crew", "Infantry", ("off", "now"),
                                                                           None, False))
        self.assertEqual(self.by_pic["ccn_glainfantrytankcrew_l"].where, ("portrait",))

    def test_fundamentalist_pictures_stay_plain(self):          # the Fundamentalist and the Worker still disagree
        left = {p.lower() for p in self.left}
        self.assertIn("sufundamentalists_l", left)
        self.assertIn("sufundamentalists", left)

    def test_mismatch_stops(self):
        with self.assertRaises(cn.OwnPictureMismatch):           # the crew is not in the Worker's file
            cn.own_pictures(self.chaos.without_overlay(),
                            {"GLAInfantryTankCrew": "Data\\INI\\Object\\GLA\\Vanilla\\Infantry\\Worker.ini"})
        with self.assertRaises(cn.OwnPictureMismatch):           # no such Chaos file
            cn.own_pictures(self.chaos.without_overlay(), {"GLAInfantryTankCrew": "Data\\INI\\Object\\NoSuch.ini"})


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class OwnButtonPictureTests(unittest.TestCase):
    """2026-12-20 own button art design (user: "is there any unit sharing same pic but different unit? ... generate
    with codex"; picks "Build menu only", "Chaos art first", Codex gpt-6.3-astra, the Kell keeps its meme picture):
    36 build buttons of 20 units that shared a picture with a differently named unit get their own picture."""

    ART_INI = "Data\\INI\\MappedImages\\TextureSize_512\\zz_CCN_OwnArt.ini"

    @classmethod
    def setUpClass(cls):
        cls.chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)
        cls.files, cls.buttons = cn.own_button_pictures(cls.chaos)
        cls.chaos.add_overlay(cls.files, {}, None, cls.buttons)
        cls.entries, _ = cn.collect(cls.chaos)

    def test_entries_use_the_new_pictures(self):
        by_button = {e.button.lower(): e for e in self.entries}
        for b, pic in self.buttons.items():
            self.assertEqual(by_button[b].picture.lower(), pic.lower(), b)

    def test_only_two_pictures_still_shared(self):  # Marker Cannon (one power) and the Kell's meme picture (user)
        names = collections.defaultdict(set)
        for e in self.entries:
            if e.kind not in ("Upgrade", "General", ""):
                names[e.picture.lower()].add(e.name)
        shared = {p for p, n in names.items() if len(n) > 1 and not cn._agreed_name(n)}
        self.assertEqual(shared, {"ssearthshaker", "suricardmenkellos_l"})

    def test_overlay_without_buttons_clears(self):
        c = cn.Chaos(CHAOS_DIR, GAME_DIR)
        c.add_overlay(self.files, {}, None, self.buttons)
        c.add_overlay({}, {})
        self.assertEqual(c.button_pictures, {})

    def test_table(self):
        self.assertEqual(len(cn.OWN_BUTTON_PICTURES), 36)
        self.assertEqual(len(cn.OWN_ART), 18)
        self.assertEqual(sorted({n for _s, n in cn.OWN_BUTTON_PICTURES.values()} - set(cn.OWN_ART)),
                         ["SRBrdm", "SUFanatic"])
        self.assertNotIn("demo_command_constructglainfantryjarmenkell", {b.lower() for b in cn.OWN_BUTTON_PICTURES})

    def test_pictures_in_repo(self):
        for name, file in cn.OWN_ART.items():
            with Image.open(os.path.join(cn.PICTURES_DIR, file)) as im:
                self.assertEqual((im.size, im.mode), ((600, 480), "RGB"), name)

    def test_overlay_files(self):
        self.assertEqual(len([p for p in self.files if p.lower().endswith(".tga")]), 18)
        ini = self.files[self.ART_INI].decode("latin-1")
        self.assertEqual(sorted(k.lower() for k in blocks(ini, "MappedImage")), sorted(n.lower() for n in cn.OWN_ART))

    def test_buttons(self):
        self.assertEqual(self.buttons["command_construct_chinavehiclewalkingstuka"], "OwnArt_WalkingStuka")
        self.assertEqual(self.buttons["command_crazy_demo_constructglainfantryfanatic"], "SUFanatic")
        self.assertEqual(len(self.buttons), 36)

    def test_mismatch_stops(self):
        for own in ({"Command_ConstructGLAInfantryFlakTrooper": ("SUCamel", "OwnArt_FlakTrooper")},    # wrong shared
                    {"No_Such_Button": ("SUStinger", "OwnArt_FlakTrooper")},                         # button gone
                    {"Command_ConstructGLAInfantryFlakTrooper": ("SUStinger", "NoSuchPicture")},      # no picture
                    {"Command_ConstructGLAInfantryFlakTrooper": ("SUStinger", "SUCamel")}):           # used elsewhere
            with self.assertRaises(cn.ButtonPictureMismatch, msg=str(own)):
                cn.own_button_pictures(self.chaos, own)


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class HeavyWeaponsPlantLookTests(unittest.TestCase):
    """build_files with the plant's overlay (2026-12-08 final review fix): the exe reads one CommandButton.ini, so ours
    is the plant's copy (Chaos's + its 2 buttons) patched like Chaos's own buttons: CCN_ pictures and CCN_TIP tooltips.
    Everything Chaos's is as without the plant."""

    BUTTONS = "Data\\INI\\CommandButton.ini"

    @classmethod
    def setUpClass(cls):
        from tools import heavy_weapons_plant as hwp
        from tools import tooltip_marks
        cls.hwp = hwp
        plain = cn.Chaos(CHAOS_DIR, GAME_DIR)
        cls.plain_files, *_ = cn.build_files(plain)
        cls.chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)
        str_files, _counts = tooltip_marks.build_files(cls.chaos.generals_str())
        cls.chaos_v4_text = cn.str_entries(str_files[tooltip_marks.STR_NAME].decode("latin-1"))[
            "controlbar:tooltipchinabuildv4"]                    # Tooltip Marks' marked text of Chaos's V4 tooltip
        cls.plant_files, cls.labels = hwp.overlay(cls.chaos)
        cls.chaos.add_overlay(cls.plant_files, cls.labels)
        cls.files, cls.entries, _skipped, cls.redraws, _left = cn.build_files(cls.chaos)
        cls.tips = cn.str_entries(cls.files["Data\\Generals.str"].decode("latin-1"))
        cls.plain_tips = cn.str_entries(cls.plain_files["Data\\Generals.str"].decode("latin-1"))
        cls.ours = cls.files[cls.BUTTONS].decode("latin-1")
        cls.plain_buttons = cls.plain_files[cls.BUTTONS].decode("latin-1")

    def test_command_button_ini_is_plain_plus_plant_buttons(self):
        self.assertTrue(self.ours.startswith(self.plain_buttons))
        tail = self.ours[len(self.plain_buttons):]
        self.assertTrue(tail.startswith("\r\n\r\n" + self.hwp.COMMENT + "\r\n"), tail[:200])
        CB = cn.parse_ini([tail])["CommandButton"]
        self.assertEqual(sorted(CB), sorted(b.lower() for b in PLANT_BUTTONS))
        for b, picture in PLANT_CELLS.items():
            d = dict(cn._fields(CB[b.lower()]["lines"]))
            self.assertRegex(d["ButtonImage"], r"^CCN_" + picture + r"(_\d+)?$", b)       # a shared picture: _2, _3...
            if b not in PLANT_UNTIPPED:
                self.assertEqual(d["DescriptLabel"], cn.TIP_PREFIX + b, b)

    def test_plant_buttons_only_picture_and_tooltip_changed(self):
        plant_copy = self.chaos.command_button_ini().decode("latin-1")    # the plant's copy, before Cameo Names
        theirs = plant_copy[plant_copy.index(self.hwp.COMMENT):].splitlines()
        ours = self.ours[self.ours.index(self.hwp.COMMENT):].splitlines()
        self.assertEqual(len(ours), len(theirs))
        changed = [(x.split("=")[0].strip(), y.split("=")[0].strip()) for x, y in zip(theirs, ours) if x != y]
        self.assertEqual(sorted(changed), [("ButtonImage", "ButtonImage")] * len(PLANT_BUTTONS) +
                         [("DescriptLabel", "DescriptLabel")] * len(PLANT_TIPS))

    def test_no_set_names_a_missing_button(self):
        self.assertEqual(plant_set_buttons_missing(self.files[self.BUTTONS]), [])
        # and the guard can fail: the Chaos-only CommandButton.ini (an older Cameo Names) lacks the plant's 2 buttons
        self.assertEqual(plant_set_buttons_missing(self.plain_files[self.BUTTONS]), sorted(PLANT_BUTTONS))

    def test_images_ini_adds_the_plant_cells(self):
        ours = {k.lower() for k in blocks(self.files[cn.IMAGES_INI].decode("latin-1"), "MappedImage")}
        plain = {k.lower() for k in blocks(self.plain_files[cn.IMAGES_INI].decode("latin-1"), "MappedImage")}
        CB = cn.parse_ini([self.ours])["CommandButton"]
        cells = {dict(cn._fields(CB[b.lower()]["lines"]))["ButtonImage"].lower() for b in PLANT_BUTTONS}
        self.assertEqual(ours - plain, cells - plain)
        self.assertTrue(all(c.startswith("ccn_") for c in cells))
        self.assertEqual(plain - ours, set())

    def test_redraw_defines_plant_pictures_once(self):
        text = self.files[cn.REDRAW_INI].decode("latin-1")
        sheets = {e.lower() for e in self.files if e.lower().startswith("art\\textures\\")}
        for p in PLANT_PICTURES:
            self.assertEqual(len(re.findall(r"^MappedImage\s+" + p + r"\s*$", text, re.M | re.I)), 1, p)
            got = dict(fields(cn.parse_ini([text])["MappedImage"][p.lower()]["lines"]))
            self.assertIn("art\\textures\\" + got["Texture"].lower(), sheets, p)
        ours = {k.lower() for k in blocks(text, "MappedImage")}
        plain = {k.lower() for k in blocks(self.plain_files[cn.REDRAW_INI].decode("latin-1"), "MappedImage")}
        self.assertEqual(ours - plain, {p.lower() for p in PLANT_PICTURES})
        self.assertEqual(plain - ours, set())

    def test_plant_tooltips(self):
        hwp = self.hwp
        tip = lambda label, n: [x.strip() for x in self.tips[label].split("\\n")[-n:]]   # last n lines
        self.assertIn("+ STRONG vs. Structures", self.chaos_v4_text)
        self.assertEqual(self.tips["controlbar:privtooltipv4launcher"], self.chaos_v4_text)
        self.assertEqual(self.tips["ccn_tip:priv_command_constructv4launcher"],
                         cn.tip_text(self.chaos_v4_text,
                                     cn.numbers_lines(self.chaos, "Spec_ChinaVehicleV4Launcher", capacity=True)))
        self.assertEqual(tip("ccn_tip:priv_command_constructv4launcher", 2),
                         ["HP 180 \xb7 Speed 30 \xb7 Build 15s", "Ground: Range 800 \xb7 Dmg 900 [43/s]"])
        self.assertEqual(self.tips["controlbar:privtooltipheavyweaponsplant"], hwp.TIP_TEXT)
        self.assertEqual(self.tips["ccn_tip:priv_command_constructheavyweaponsplant"],
                         cn.tip_text(hwp.TIP_TEXT, cn.numbers_lines(self.chaos, hwp.PLANT, capacity=True)))
        self.assertEqual(tip("ccn_tip:priv_command_constructheavyweaponsplant", 2),
                         ["Power Required: 1", "HP 2000 \xb7 Power -1 \xb7 Build 30s \xb7 Max 1"])
        self.assertEqual(self.tips["object:privheavyweaponsplant"], "Heavy Weapons Plant")
        self.assertEqual(self.tips["controlbar:privconstructheavyweaponsplant"], "Hea&vy Weapons Plant")

    def test_crazy_tanks_have_no_build_limit(self):
        # the user, 2026-12-18: "make the gattling lord and lead beam has no max": neither Crazy's "Build Limit: 1"
        # line nor a "Max" number in either tank's tooltip
        for b in ("PRIV_Command_ConstructLeadBeam", "PRIV_Command_ConstructGattlinglord"):
            text = self.tips[(cn.TIP_PREFIX + b).lower()]
            self.assertIn("HP 1750", text, b)
            self.assertNotIn("Build Limit", text, b)
            self.assertNotIn("Max", text, b)

    def test_other_tips_unchanged(self):
        self.assertEqual(set(self.tips) - set(self.plain_tips), {k.lower() for k in self.labels} | set(PLANT_TIPS))
        self.assertEqual({k: v for k, v in self.tips.items() if k in self.plain_tips}, self.plain_tips)

    def test_plant_buttons_collected(self):
        self.assertTrue(PLANT_BUTTONS <= {e.button for e in self.entries})


@unittest.skipUnless(HAVE_CHAOS and HAVE_CTRL_BAR_PRO, "Chaos archive or its Ctrl Bar Pro add-on not installed")
class CameoBuildTests(unittest.TestCase):
    BUTTONS = "Data\\INI\\CommandButton.ini"
    IMAGES = "Data\\INI\\MappedImages\\TextureSize_512\\CCN_CameoNames.ini"
    STR = "Data\\Generals.str"

    @classmethod
    def setUpClass(cls):
        import build_cameo_names
        cls.bcn = build_cameo_names
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = os.path.join(cls.tmp.name, "!!ChaosCameoNames.gib")
        cls.REDRAW = cn.REDRAW_INI
        cls.all_entries, cls.skipped, cls.redraws, cls.left = build_cameo_names.build(CHAOS_DIR, GAME_DIR, cls.out)
        # Chaos's own buttons, for the counts pinned from Chaos; the Heavy Weapons Plant's two (always in since
        # 2026-12-08, at the end of our CommandButton.ini) have their own tests (HeavyWeaponsPlantLookTests,
        # test_all_looks_carry_the_plant)
        cls.entries = [e for e in cls.all_entries if e.button not in PLANT_BUTTONS]
        cls.classic_out = os.path.join(cls.tmp.name, "!!ChaosCameoNamesClassic.gib")
        cls.classic_entries, *_ = build_cameo_names.build(CHAOS_DIR, GAME_DIR, cls.classic_out, style="classic")
        cls.before_tactical = sorted(os.listdir(cls.tmp.name))
        cls.tactical_out = os.path.join(cls.tmp.name, "!!ChaosCameoNamesTactical.gib")
        cls.tactical_entries, *_ = build_cameo_names.build(CHAOS_DIR, GAME_DIR, cls.tactical_out, style="tactical")
        cls.tactical_str = bigfile.read_file(cls.tactical_out, cls.STR).decode("latin-1")
        cls.tactical_tips = cn.str_entries(cls.tactical_str)
        cls.names = sorted(e[0] for e in bigfile.read_entries(cls.out))
        cls.ours = bigfile.read_file(cls.out, cls.BUTTONS)
        cls.chaos = bigfile.read_file(os.path.join(CHAOS_DIR, "!Shw_ini.gib"), cls.BUTTONS)
        cls.images = blocks(bigfile.read_file(cls.out, cls.IMAGES).decode("latin-1"), "MappedImage")
        cls.redraw = blocks(bigfile.read_file(cls.out, cls.REDRAW).decode("latin-1"), "MappedImage")
        cls.button_image = {}
        for b in cn.parse_ini([cls.ours.decode("latin-1")])["CommandButton"].values():
            cls.button_image[b["name"]] = dict(fields(b["lines"])).get("ButtonImage")
        cls.str_bytes = bigfile.read_file(cls.out, cls.STR)
        cls.tips = cn.str_entries(cls.str_bytes.decode("latin-1"))
        cls.descript = {b["name"]: dict(fields(b["lines"])).get("DescriptLabel")
                        for b in cn.parse_ini([cls.ours.decode("latin-1")])["CommandButton"].values()}
        cls.chaos_strings = cn.Chaos(CHAOS_DIR, GAME_DIR).strings

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_collect_matches_list(self):
        # the reviewed list (previews/cameo-names-list.xlsx) had 671 build buttons; 74 GLA worker buttons in command
        # sets ending in END were missing from it. Skipped: hidden or unused buttons without a name or picture.
        self.assertEqual(sum(1 for e in self.entries if e.kind in cn.BUILD_KINDS), 745)
        self.assertEqual(collections.Counter(e.kind for e in self.entries if e.kind and e.kind not in cn.BUILD_KINDS),
                         {"Superweapon": 26, "General": 299, "Upgrade": 147})
        self.assertEqual([e.button for e in self.skipped], [
            "Command_DetonateBaikonurRocketAtLocation", "Command_HiddenConstructAmericaJetAircraftCarrierRaptor",
            "Command_LaunchBaikonurRocket"])
        by_button = {e.button: (e.name, e.kind, e.picture) for e in self.entries}
        # hidden science buttons whose pictures the power strip borrows after the upgrade (2026-11-27)
        self.assertEqual(by_button["Command_FAKECOMMAND_PurchaseScienceMOAB"][:2], ("Mother Of All Bombs", "General"))
        self.assertEqual(by_button["Command_FAKECOMMAND_PurchaseScienceNeutronBomb"][:2], ("Neutron Bomb", "General"))
        self.assertEqual(by_button["Command_PurchaseScienceAnthraxBombGammaUpgrade"][:2], ("Anthrax Bomb", "General"))
        for b in ("Lazr_Command_CruiseMissile", "Command_FireLaserUplinkCannonFromShortcut"):
            self.assertEqual(by_button[b][1], "Superweapon", b)
        for b in ("Lazr_Command_ParadropFromShortcut", "Lazr_Command_PurchaseScienceParadrop1"):
            self.assertEqual(by_button[b][1], "General", b)
        self.assertEqual(by_button["Command_SpySatelliteScanFromShortcut"][1], "")
        self.assertEqual(by_button["Nuke_Command_ConstructChinaVehicleNukeLauncher"],
                         ("Nuke Cannon", "Vehicle", "SNNukeCan"))
        self.assertEqual(by_button["Chem_Command_ConstructGLABarracks"], ("Barracks", "Building", "SUBarracks"))  # END
        self.assertEqual(by_button["Command_Stop"], ("STAHP", "", "SSStop"))
        self.assertEqual(by_button["Airf_Command_PurchaseScienceB1Lancer"], ("Tornado", "General", "SAB1Lancer"))

    def test_archive_entries(self):
        sheets = sorted({dict(fields(b))["Texture"] for b in list(self.images.values()) + list(self.redraw.values())})
        self.assertEqual(sheets, [cn.sheet_name(i) for i in range(len(sheets))])
        crew = "Data\\INI\\Object\\GLA\\Vanilla\\Infantry\\TankCrew.ini"     # 2026-12-19 vehicle crew
        self.assertEqual(self.names, sorted([self.BUTTONS, self.IMAGES, self.REDRAW, self.STR, crew] +
                                            ["Art\\Textures\\" + s for s in sheets]))

    def test_buttons_file_only_images_and_tooltips_changed(self):
        # Chaos's part of our file (the Heavy Weapons Plant's buttons follow it: HeavyWeaponsPlantLookTests)
        from tools import heavy_weapons_plant as hwp
        cut = self.ours.index(b"\r\n\r\n" + hwp.COMMENT.encode("latin-1"))
        a, b = self.chaos.splitlines(keepends=True), self.ours[:cut].splitlines(keepends=True)
        # the lines we add: a DescriptLabel for the buttons Chaos left without one that get a tooltip, Summon the Balrog
        # (2026-12-02) and the Battle Dozer's building-weapon switch (2026-12-03)
        ours = {b"DescriptLabel = CCN_TIP:Command_SummonBalrog", b"DescriptLabel = CCN_TIP:Command_BattleDozerBuildingWeapon"}
        added = [i for i, y in enumerate(b) if y.strip() in ours]
        self.assertEqual(len(added), 2)
        for i in reversed(added):
            del b[i]
        self.assertEqual(len(a), len(b))
        for x, y in ((x, y) for x, y in zip(a, b) if x != y):
            for field, prefix in ((rb"ButtonImage", b"CCN_"), (rb"DescriptLabel", b"CCN_TIP:")):
                mx, my = (re.match(rb"^(\s*" + field + rb"\s*=\s*)(\S+)(.*)$", line, re.S) for line in (x, y))
                if mx and my:
                    self.assertEqual((mx.group(1), mx.group(3)), (my.group(1), my.group(3)))
                    self.assertTrue(my.group(2).startswith(prefix), y)
                    break
            else:
                self.fail((x, y))
        for e in self.entries:
            self.assertTrue(self.button_image[e.button].startswith("CCN_"), e.button)

    def test_every_build_tooltip_resolves(self):
        # no "MISSING" tooltip from us: every label Chaos could show, and every CCN_TIP label, is in our copy
        for button, label in self.descript.items():
            if label and (label.lower() in self.chaos_strings or label.startswith(cn.TIP_PREFIX)):
                self.assertIn(label.lower(), self.tips, button)

    def test_tooltip_numbers_are_the_buttons_own(self):
        tip = lambda b, n: [x.strip() for x in self.tips[self.descript[b].lower()].split("\\n")[-n:]]   # last n lines
        self.assertEqual(tip("Command_ConstructAmericaAirfield", 2),
                         ["Power Required: 1", "HP 1500 \xb7 Power -1 \xb7 Build 30s"])
        self.assertEqual(tip("AirF_Command_ConstructAmericaAirfield", 1), ["HP 2500 \xb7 Power -1 \xb7 Build 30s"])
        self.assertEqual(tip("Command_ConstructChinaTankOverlord", 2),
                         ["HP 1100 \xb7 Speed 20 \xb7 Build 20s", "Ground: Range 175 \xb7 Dmg 80 [70/s]"])
        self.assertEqual(tip("Command_ConstructAmericaVehicleAvenger", 2),
                         ["HP 300 \xb7 Speed 40 \xb7 Build 10s", "Air: Range 290 \xb7 Dmg 30 [75/s]"])
        self.assertEqual(tip("Command_ConstructChinaTankGattling", 3),     # 2026-12-02 per-target design
                         ["HP 300 \xb7 Speed 40 \xb7 Build 8s", "Ground: Range 150 \xb7 Dmg 15 [38/s]",
                          "Air: Range 350 \xb7 Dmg 12 [30/s]"])
        for button, last in (("Command_ShortcutNapalmStrike", "Cooldown 3:00"),     # 2026-12-02 cooldown design
                             ("Spec_Command_ShortcutNapalmStrike", "Cooldown 4:00"),   # same power, other general
                             ("Command_SpySatelliteScan", "Cooldown 1:00"),
                             ("Command_ChinaInfantryOfficerTrapAttack", "Cooldown 7.5s"),
                             ("Command_A10ThunderboltMissileStrike", "Cooldown 4:00"),
                             # names three powers; the engine takes the first, SuperweaponGPSScrambler (final review)
                             ("Command_GPSScrambler", "Cooldown 4:00"),
                             ("Command_GPSScramblerFromShortcut", "Cooldown 4:00"),
                             # 2026-12-03 weapon-button design
                             ("Command_AmericaMRLSEmpRockets", "Ground: Range 350 \xb7 Dmg 35 \xbb 53 [30 \xbb 45/s]"),
                             ("Command_AmericaRangerSwitchToFlagBangGrenades", "Range 175")):
            self.assertEqual(tip(button, 1), [last], button)
        # 2026-12-17 affects line: an upgrade's Research line is followed by the units it reaches
        self.assertEqual(tip("Command_UpgradeAmericaBunkerBusters", 2), ["Research 40s", "Affects: 3 aircraft"])
        self.assertEqual(tip("Command_UpgradeCobaltBomb", 2), ["Research 120s", "Affects: Newclear Missile"])
        self.assertEqual(tip("Command_UpgradeAmericaSupplyLines", 2),
                         ["Research 30s", "Affects: Oil Derrick, Supply Center"])
        # Chaos gave Summon the Balrog no text: its numbers alone (MaxHealth 5000, BalrogLocomotor 50, BuildTime 100;
        # sword 4500, range 45, 2 s reload + 1.3 s swing = 99 frames, so 1364/s); MordorBalrog's MaxSimultaneousOfType = 1
        # (2026-12-06 seats design)
        self.assertEqual(self.tips["ccn_tip:command_summonbalrog"],
                         "HP 5000 \xb7 Speed 50 \xb7 Build 100s \xb7 Max 1\\nGround: Range 45 \xb7 Dmg 4500 [1364/s]")

    def test_marks_kept_entries_only_appended(self):
        from tools import tooltip_marks as tm
        marked = tm.build_files(bigfile.read_file(tm.source_archive(CHAOS_DIR), tm.STR_NAME))[0][tm.STR_NAME]
        # (the file's own entries: test_plain_labels_unchanged, since the promotion-screen texts are edited in place)
        # each CCN_TIP text is the marked text of the button's Chaos label (marks included) plus 1 to 4 numbers lines
        # (the unit, ground, air, who is inside: the Support Crawler has all four; no line in the game splits before Dmg)
        texts = cn.str_entries(marked.decode("latin-1"))
        chaos_label = {b["name"]: dict(fields(b["lines"])).get("DescriptLabel")
                       for b in cn.parse_ini([self.chaos.decode("latin-1")])["CommandButton"].values()}
        tipped = [b for b, label in self.descript.items() if label and label.startswith(cn.TIP_PREFIX)
                  and b not in PLANT_BUTTONS]           # Chaos's (the plant's: HeavyWeaponsPlantLookTests)
        for button in tipped:
            tip = self.tips[self.descript[button].lower()]
            if not chaos_label[button] or not texts[chaos_label[button].lower()].strip():
                # Chaos gave it no text (Summon the Balrog) or an empty one (Nada, weapon buttons): its lines alone
                self.assertIn(tip.count("\\n") + 1, (1, 2, 3, 4), button)
                continue
            text = texts[chaos_label[button].lower()]
            self.assertTrue(tip.startswith(text + "\\n"), button)
            self.assertIn(tip[len(text):].count("\\n"), (1, 2, 3, 4), button)
        # pinned from the first build (Chaos v49, 2026-11-29): build tooltips that carry a STRONG mark
        chaos_command = {b["name"]: dict(fields(b["lines"])).get("Command")
                         for b in cn.parse_ini([self.chaos.decode("latin-1")])["CommandButton"].values()}
        self.assertEqual(sum(1 for b in tipped if chaos_command[b] in cn.BUILD
                             and tm.STRONG in self.tips[self.descript[b].lower()]), 488)

    def test_no_tip_line_too_long(self):
        # the lines we add (numbers, Cooldown, Research) fit one tooltip line at the user's 2560x1600 (2026-12-02)
        ours = re.compile(r"^(HP \d|Speed \d|Power [+-]\d|Build \d|Ground:|Ground \+ Air:|Air:|Inside:|Dmg \d"
                          r"|Cooldown \d|Research \d|Range \d"
                          r"|Affects: )")     # ours only, not Chaos's "Build concrete wall..."
        checked = affects = 0
        for label, text in self.tips.items():
            for line in text.split("\\n")[-5:]:
                if ours.match(line.strip()) and (label.startswith("ccn_tip:") or "Cooldown" in line):
                    checked += 1
                    affects += line.strip().startswith("Affects: ")
                    self.assertLessEqual(len(line.strip()), cn.TIP_LINE_MAX, (label, line))
        self.assertGreater(checked, 1300)
        # 2026-12-17 final review: the Affects line is checked too (its counts form has no cap of its own; Junk Repair's
        # "Affects: 39 vehicles, 8 aircraft, 1 soldier, 22 buildings" is 57 characters)
        self.assertEqual(affects, 109)       # 111 buttons less Laser Point Defense and Neutron Bomb (no units found)

    def test_plain_labels_unchanged(self):
        # every text except our CCN_TIP texts and the edited science texts is the marked text, byte for byte; an
        # edited science text is the marked text plus one "Cooldown" line; no button that keeps Chaos's label
        # (PURCHASE_SCIENCE buttons aside, whose label the game never shows) points at an edited text
        from tools import tooltip_marks as tm
        marked = cn.str_entries(tm.build_files(bigfile.read_file(tm.source_archive(CHAOS_DIR), tm.STR_NAME))[0]
                                [tm.STR_NAME].decode("latin-1"))
        edited = {k for k in marked if self.tips[k] != marked[k]}
        for k in edited:
            self.assertRegex(self.tips[k][len(marked[k]):], r"^\\n *Cooldown (\d+(\.\d)?s|\d+:\d\d)$", k)
            self.assertTrue(self.tips[k].startswith(marked[k]), k)
        # pinned from the first build (Chaos v49, 2026-12-02): 56 texts, which 113 of the 166 shown sciences use (the
        # recheck's 113; levels 1-3 of a power and several generals share one text); final review: 55 / 112, the GPS
        # Scrambler text left out (its power 4:00, the Stealth general's 3:00)
        self.assertEqual(len(edited), 55)
        self.assertNotIn("controlbar:tooltipsciencegpsscrambler", edited)
        commands = {b["name"]: dict(fields(b["lines"])).get("Command")
                    for b in cn.parse_ini([self.chaos.decode("latin-1")])["CommandButton"].values()}
        shown = {e.button for e in self.entries}
        for button, label in self.descript.items():
            if button in shown and label and not label.startswith(cn.TIP_PREFIX) \
                    and commands.get(button) != "PURCHASE_SCIENCE":
                self.assertNotIn(label.lower(), edited, button)

    def test_tip_labels_new_and_one_per_button(self):
        ours = sorted(k for k in self.tips if k.startswith("ccn_tip:"))
        self.assertFalse([k for k in self.chaos_strings if k.startswith("ccn_tip:")])
        self.assertEqual(ours, sorted(v.lower() for v in self.descript.values() if v and v.startswith(cn.TIP_PREFIX)))
        # pinned from the first build (Chaos v49, 2026-11-29): every build button but one, whose DescriptLabel has
        # no text in Chaos (the planning prototype gave 744 too); 2026-12-02 recheck: + 407 power buttons with a
        # cooldown (+ the 2 GPS Scrambler buttons, final review), + 143 upgrade buttons with a research time, + Summon
        # the Balrog (no text in Chaos, numbers only); 2026-12-03: + 135 weapon switch / fire buttons (the design's
        # scratch run said 133: it missed 7 buttons with no WeaponSlot line, which the engine reads as PRIMARY; the
        # final review took 5 off: 2 Tech Airport call-ins, Jarmen's vehicle snipe and 2 Exo Suit switches);
        # 2026-12-08: + the Heavy Weapons Plant's 2 build buttons (always in; 2026-12-18 + the Crazy tanks' 2); 2026-12-09: + the Dragon Tank's napalm
        # spray button, whose weapon (DragonTankNapalmPuddleWeapon, range 50) is an indented Weapon block in Chaos's
        # Weapon.ini: the shared reader now reads it, as the game does (built before and after: the only change)
        # 2026-12-19: the plant's are every plant / unit / copied Crazy button but Activate Speakers (PLANT_TIPS)
        self.assertTrue(set(PLANT_TIPS) <= set(ours))
        self.assertIn("ccn_tip:command_chinadragontankunignitednapalmspray", ours)
        self.assertEqual(len(ours), 744 + 409 + 143 + 1 + 135 + 1 + len(PLANT_TIPS))
        self.assertEqual(len(PLANT_TIPS), 33)        # 12 plants, the V4, 17 Crazy units, 2 of the 3 copied buttons,
        # the Typhoon Truck (2026-12-24)

    def test_load_order(self):
        # the game keeps the first copy in lower-case name order: ours over Tooltip Marks' and Chaos's Generals.str
        for out in self.bcn.OUTS.values():
            name = os.path.basename(out).lower()
            self.assertLess(name, "!!chaostooltipmarks.gib")
            self.assertLess(name, "!shw_ini.gib")
        # the Tactical tooltip box wins over Ctrl Bar Pro's copy (GenLauncher links .gib files as .big)
        self.assertLess(tip_font.ARCHIVE.lower().replace(".gib", ".big"), "!!!!!controlbarpro shw.big")

    def test_every_image_inside_its_sheet(self):
        used = {v for v in self.button_image.values() if v and v.startswith("CCN_")}
        self.assertEqual(used, set(self.images))
        for name, body in self.images.items():
            d = dict(fields(body))
            c = {k: int(v) for k, v in re.findall(r"(\w+):(\d+)", d["Coords"])}
            self.assertTrue(0 <= c["Left"] < c["Right"] <= 1024 and 0 <= c["Top"] < c["Bottom"] <= 1024, name)
            self.assertEqual((c["Right"] - c["Left"], c["Bottom"] - c["Top"]), cn.CELL, name)

    def test_shared_picture_gets_one_per_name_and_kind(self):
        # one Chaos picture used for different names (Stinger Site / Flak Trooper) or kinds (SCUD Launcher and the
        # flying SCUD Launcher: same name, vehicle vs aircraft icon) -> one new picture per (name, kind)
        by_pic = {}
        for e in self.entries:
            by_pic.setdefault(e.picture.lower(), {}).setdefault((e.name, e.kind, e.hit, e.stealth), set()).add(
                self.button_image[e.button])
        shared = {p: v for p, v in by_pic.items() if len(v) > 1}
        self.assertTrue(shared)
        self.assertIn("SCUD Launcher", {k[0] for k in by_pic["suscudlauncher"] if k[1] == "Aircraft"})
        for p, per_key in shared.items():
            self.assertTrue(all(len(s) == 1 for s in per_key.values()), p)
            images = [next(iter(s)) for s in per_key.values()]
            self.assertEqual(len(set(images)), len(images), p)

    def test_tao_nuke_cannon_picture(self):
        name = self.button_image["Nuke_Command_ConstructChinaVehicleNukeLauncher"]
        self.assertEqual(name, "CCN_SNNukeCan")
        d = dict(fields(self.images[name]))
        data = bigfile.read_file(self.out, "Art\\Textures\\" + d["Texture"])
        self.assertEqual((data[2], data[16], data[17] & 0x20), (2, 24, 0))
        c = {k: int(v) for k, v in re.findall(r"(\w+):(\d+)", d["Coords"])}
        pic = Image.open(io.BytesIO(data)).convert("RGB").crop((c["Left"], c["Top"], c["Right"], c["Bottom"]))
        w, h = pic.size
        self.assertLess(max(pic.getpixel((1, h - 2))), 110)                        # name strip
        self.assertGreater(max(max(pic.getpixel((x, y))) for x in range(w - 16, w) for y in range(16)), 240)  # icon

    def test_own_button_pictures(self):               # 2026-12-20 own button art design
        for button, (_shared, new) in cn.OWN_BUTTON_PICTURES.items():
            self.assertRegex(self.button_image[button], rf"(?i)^CCN_{re.escape(new)}(_\d+)?$", button)
        self.assertEqual([n for n in self.names if "ownart" in n.lower()], [])     # read by the build, not shipped
        e = next(e for e in self.entries if e.button == "Command_Construct_ChinaVehicleWalkingStuka")
        with Image.open(os.path.join(cn.PICTURES_DIR, "ccn_walking_stuka.png")) as im:
            want = cn.paint(im.convert("RGB"), e.name, e.kind, e.hit, e.stealth, e.power)
        self.assertIsNone(ImageChops.difference(self._cut(e.button), want).getbbox())

    def _cut(self, button, archive=None):
        return self._cut_block(self.images[self.button_image[button]], archive)

    def _cut_block(self, body, archive=None):
        d = dict(fields(body))
        data = bigfile.read_file(archive or self.out, "Art\\Textures\\" + d["Texture"])
        c = {k: int(v) for k, v in re.findall(r"(\w+):(\d+)", d["Coords"])}
        return Image.open(io.BytesIO(data)).convert("RGB").crop((c["Left"], c["Top"], c["Right"], c["Bottom"]))

    def test_redraw_blocks_point_into_our_sheets(self):
        # every field set, so a Chaos picture defined with Status = ROTATED_90_CLOCKWISE is not drawn rotated
        chaos_pics = set(cn.Chaos(CHAOS_DIR, GAME_DIR).ini["MappedImage"])
        self.assertEqual(sorted(self.redraw), sorted(r.picture for r in self.redraws))
        chaos_pics |= {p.lower() for p in PLANT_PICTURES}            # the Heavy Weapons Plant's (2026-12-08)
        own = {"CCN_GLAInfantryTankCrew_L", "CCN_GLAInfantryTankCrew"}  # the vehicle crew's own (2026-12-19)
        self.assertFalse({p.lower() for p in self.redraw} & {p.lower() for p in self.left})
        self.assertFalse({p.lower() for p in self.redraw} & {p.lower() for p in self.images})   # no name twice
        for name, body in self.redraw.items():
            d = dict(fields(body))
            self.assertEqual(sorted(d), ["Coords", "Status", "Texture", "TextureHeight", "TextureWidth"], name)
            self.assertEqual((d["TextureWidth"], d["TextureHeight"], d["Status"]), ("1024", "1024", "NONE"), name)
            self.assertRegex(d["Texture"], r"^CCN_Cameos_\d\d\.tga$")
            if name not in own:
                self.assertIn(name.lower(), chaos_pics)
                self.assertFalse(name.startswith("CCN_"), name)
            c = {k: int(v) for k, v in re.findall(r"(\w+):(\d+)", d["Coords"])}
            self.assertTrue(0 <= c["Left"] < c["Right"] <= 1024 and 0 <= c["Top"] < c["Bottom"] <= 1024, name)
            self.assertEqual((c["Right"] - c["Left"], c["Bottom"] - c["Top"]), cn.CELL, name)
        self.assertLessEqual(own, set(self.redraw))

    def test_redraw_reuses_button_cells(self):
        # the same picture + name + icon as a button: the very same cell, no second painting
        cells = {cn.cell_key(e): self.button_image[e.button] for e in self.entries}
        reused = 0
        for r in self.redraws:
            ccn = cells.get(cn.cell_key(r))
            if ccn:
                a, b = dict(fields(self.redraw[r.picture])), dict(fields(self.images[ccn]))
                self.assertEqual((a["Texture"], a["Coords"]), (b["Texture"], b["Coords"]), r.picture)
                reused += 1
        self.assertGreater(reused, 300)
        nuke = {r.picture: r for r in self.redraws}["SNNukeCan"]          # Nuke Cannon in a build queue / transport
        self.assertEqual(nuke[1:3] + (nuke.where,), ("Nuke Cannon", "Vehicle", ("unit",)))
        self.assertEqual(dict(fields(self.redraw["SNNukeCan"])), dict(fields(self.images["CCN_SNNukeCan"])))

    def test_shared_portrait_left(self):
        # Chaos uses SAHummer_L for both the Humm-Vee and the Advanced Humm-Vee: no name rather than a wrong one
        self.assertIn("SAHummer_L", self.left)
        self.assertNotIn("SAHummer_L", self.redraw)

    def test_nuke_cannon_portrait_painted(self):
        # the selected Nuke Cannon's big picture: a new cell with the dark name strip and the tank icon
        r = {r.picture: r for r in self.redraws}["SNNukeCan_L"]
        self.assertEqual(r[1:3] + (r.where,), ("Nuke Cannon", "Vehicle", ("portrait",)))
        self.assertNotEqual(dict(fields(self.redraw["SNNukeCan_L"]))["Coords"],
                            dict(fields(self.images["CCN_SNNukeCan"]))["Coords"])
        pic = self._cut_block(self.redraw["SNNukeCan_L"])
        w, h = pic.size
        self.assertLess(max(pic.getpixel((1, h - 2))), 110)                        # name strip
        self.assertGreater(max(max(pic.getpixel((x, y))) for x in range(w - 16, w) for y in range(16)), 240)  # icon

    def test_redraw_counts(self):
        # pinned from the first build (Chaos v49, 2026-11-28); a Chaos update shows up here. 2026-11-29 tidy: the
        # Ambulance Repair Crew upgrade picture now matches its button ("Ambulance Repair Crew." lost its dot) and
        # reuses that cell, so 540 new cells became 539. 2026-11-29 badge: 551. The badge joins the cell key, and 12
        # redraw pictures whose uses disagree on the badge keep name and icon without one, so they no longer match
        # their (badged) button cell: Listening Outpost, Exosuit, Ranger (shared with the unarmed engineer), MiG,
        # Tank Hunter, Spectre Gunship, Assault Airship, Combat Cycle, Hip, Technical, Rocket Buggy, War Truck. Final
        # review fix (upgrade-only contains add no passengers): 552; Spectre Gunship now agrees and reuses its button
        # cell, the Wraith and Overlord unit pictures now disagree with another user of the same picture.
        # 2026-12-06 stealth badge: 560. The stealth levels join the cell key the same way; 8 redraw pictures whose
        # users disagree on them (Skycrane, Strategy Center, Troop Crawler, Black Lotus, Rebel, Jarmen Kell portrait,
        # Tunnel Network, Spectre Gunship) keep name and icon without it and no longer match their button cell.
        # 2026-12-08 Heavy Weapons Plant (always in): 917 redraws, the plant's unit picture (sharing its dozer button's
        # cell) and its portrait (1 new cell)
        # 2026-12-16 low-power badge: 562. The low-power flag joins the cell key the same way; the Missile Silo unit
        # picture (SAClusterMissileSilo) has users that disagree on it, so it keeps name and icon without the yellow
        # and no longer matches the (yellow) Armor General's Missile Silo button cell
        # 2026-12-18 Crazy super tanks (always in with the plant): + 3 redraws (Lead Beam's picture, used as its button
        # and portrait; the Gattlinglord's unit picture and portrait), 1 new cell (the Gattlinglord's portrait; the
        # other two share their build buttons' cells)
        # 2026-12-19 shared pictures (user: "please check sturmtiger unit bro"): + 15 redraws, 15 new cells (no icon,
        # so no button cell matches): the 2 Sturmtiger pictures and 13 whose users share a name but not an icon
        # 2026-12-19 a plant for every general: + 27 redraws (the USA and GLA plant pictures and portraits, 9 copied
        # unit pictures and their portraits, 5 Crazy pictures used as button and portrait: M.R.L.S., Propaganda Truck,
        # Gattling Nuke Cannon, Major Nuker, C.F.O.), + 1 left (Crazy's Combat Cycle Squad picture: its members are
        # named "Combat Cycle"), 12 new cells (11 portraits; the Angry Mob's unit picture, whose object Chaos names
        # "<<ANGRY M0B>>" while its button says "Angry Mob")
        # Both merged (2026-12-19): the sum, except the plant's 1 left: shared pictures names the Combat Cycle Squad
        # picture "Combat Cycle" (every user's name starts with it; no icon), so + 1 redraw (portrait and unit),
        # + 1 new cell, - 1 left
        # 2026-12-19 vehicle crew (merged with the above 2026-12-20): + 2 redraws (the crew's own portrait and unit
        # picture), 2 new cells; the shared Fundamentalist pictures stay left (the Fundamentalist and the Worker)
        # 2026-12-20 own button art: 592 new cells. Crazy Demo's Fanatic button now shows the Fanatic's own picture
        # (SUFanatic), so the Fanatic unit picture's redraw cell is that button's cell, not a new one
        cells = {cn.cell_key(e) for e in self.all_entries}
        new = {cn.cell_key(r) for r in self.redraws} - cells
        where = collections.Counter(w for r in self.redraws for w in r.where)
        self.assertEqual((len(self.redraws), len(self.left), dict(where), len(new)),
                         (967, 86, {"portrait": 476, "unit": 463, "upgrade": 102}, 593))
        # 2026-12-24 the Typhoon Truck: its button picture and its portrait (2 redraws, 1 new cell: the portrait's)

    def test_crew_file_shipped(self):                  # 2026-12-19 vehicle crew design
        crew = "Data\\INI\\Object\\GLA\\Vanilla\\Infantry\\TankCrew.ini"
        ours = bigfile.read_file(self.out, crew)
        self.assertIn(b"SelectPortrait         = CCN_GLAInfantryTankCrew_L\r\n", ours)
        redraw = bigfile.read_file(self.out, self.REDRAW).decode("latin-1")
        for pic in ("CCN_GLAInfantryTankCrew_L", "CCN_GLAInfantryTankCrew"):
            self.assertRegex(redraw, rf"(?m)^MappedImage {pic}\s*$")

    def test_shared_pictures_named(self):            # 2026-12-19 shared pictures design
        by_pic = {r.picture.lower(): r for r in self.redraws}
        for pic in ("sukingsturm_l", "sukingsturm"):          # Sturmtiger tank + Sturmtiger Emplacement
            self.assertEqual(by_pic[pic][1:3], ("Sturmtiger", ""))
        self.assertEqual(by_pic["sascout_l"][1:3], ("Spy Drone", ""))      # aircraft + vehicle
        self.assertEqual(by_pic["sufieldatgun_l"][1:3], ("Pak-43", ""))    # soldier + building
        left = {p.lower() for p in self.left}
        for pic in ("suscudlauncher_l", "sahummer_l"):         # only leading words agree; names differ
            self.assertIn(pic, left)

    def test_badge_pixels(self):
        ranger = self._cut("Command_ConstructAmericaInfantryRanger")
        air = [ranger.getpixel((x, y)) for x in range(3, 18) for y in range(3, 18)]
        ground = [ranger.getpixel((x, y)) for x in range(3, 18) for y in range(19, 34)]
        self.assertGreater(sum(1 for r, g, b in ground if r > b + 100 and r > 150), 100)   # lit amber tile
        self.assertFalse([p for p in air if p[2] > 150 and p[2] > p[0] + 60])             # no lit sky tile
        van = self._cut("Command_ConstructGLAVehicleRadarVan")     # no can-hit, sees stealth: eye in column 1
        eye = [van.getpixel((x, y)) for x in range(3, 18) for y in range(3, 18)]
        self.assertGreater(sum(1 for r, g, b in eye if g > r + 60 and g > b + 60), 100)
        # low-power badge (2026-12-16): the Gattling Cannon's house badge is yellow, the Fire Base's stays dark
        for button, lit in (("Command_ConstructChinaGattlingCannon", True),
                            ("Command_ConstructAmericaFireBase", False)):
            cut = self._cut(button)
            w = cut.size[0]
            corner = [cut.getpixel((x, y))[:3] for x in range(w - 18, w - 1) for y in range(2, 19)]
            yellow = sum(1 for r, g, b in corner if r > 220 and g > 180 and b < 120)
            self.assertTrue(yellow > 100 if lit else yellow == 0, (button, yellow))
        chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)
        # no badge at all: the Dozer's detectors see only mines and demo traps (final review 2026-12-06)
        for button in ("Command_ConstructAmericaDozer", "Command_ConstructAmericaPowerPlant"):
            cut = self._cut(button)
            md = next(e.md for e in self.entries if e.button == button)
            plain = chaos.picture(md).convert("RGBA").resize(cn.CELL, Image.LANCZOS).convert("RGB")
            for x in range(0, 22):
                for y in range(0, 38):
                    self.assertTrue(all(abs(a - b) <= 2 for a, b in zip(cut.getpixel((x, y)), plain.getpixel((x, y)))),
                                    (button, x, y))

    def test_badge_never_on_the_name(self):
        # the badged name with the most lines in each look: its strip starts below the badge box
        gray = Image.new("RGB", (60, 48), (128, 128, 128))
        names = {e.name for e in self.entries if e.hit} | {r.name for r in self.redraws if r.hit}
        lines = {"modern": lambda n: len(cn.fit(ImageDraw.Draw(Image.new("RGB", cn.CELL)), n, cn.CELL[0] - 4,
                                                round(cn.CELL[1] * cn.TEXT))[1]),
                 "classic": lambda n: len(cn.classic_lines(n)), "tactical": lambda n: len(cn.tactical_fit(n)[1])}
        for style, painter in cn.PAINTERS.items():
            name = max(sorted(names), key=lines[style])
            plain, badged = painter(gray, name, "Vehicle"), painter(gray, name, "Vehicle", ("now", "now"))
            strip = min(y for y in range(cn.CELL[1]) if plain.getpixel((10, y)) != (128, 128, 128))
            bb = ImageChops.difference(plain, badged).getbbox()
            self.assertLess(bb[3], strip, (style, name))

    def test_stop_button_named_without_icon(self):
        ours = self._cut("Command_Stop")
        w, h = ours.size
        self.assertLess(max(ours.getpixel((1, h - 2))), 110)                       # name strip
        chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)
        md = dict(fields(chaos.ini["MappedImage"]["ssstop"]["lines"]))
        plain = chaos.picture(md).convert("RGBA").resize(cn.CELL, Image.LANCZOS).convert("RGB")
        for x in range(w - 18, w):                                                 # top right is the plain picture
            for y in range(18):
                self.assertTrue(all(abs(a - b) <= 2 for a, b in zip(ours.getpixel((x, y)), plain.getpixel((x, y)))),
                                (x, y))

    def test_classic_same_ini_files(self):
        # both add-ons replace the same files with the same INI bytes: switched on together by mistake, the game
        # still shows one consistent look (whichever archive sorts first)
        for name in (self.BUTTONS, self.IMAGES, self.REDRAW, self.STR):
            self.assertEqual(bigfile.read_file(self.classic_out, name), bigfile.read_file(self.out, name), name)
        self.assertEqual(sorted(e[0] for e in bigfile.read_entries(self.classic_out)), self.names)
        self.assertEqual(self.classic_entries, self.all_entries)

    def test_classic_sheets_differ(self):
        sheet = "Art\\Textures\\" + cn.sheet_name(0)
        self.assertNotEqual(bigfile.read_file(self.classic_out, sheet), bigfile.read_file(self.out, sheet))

    def test_classic_stop_caption(self):
        ours = self._cut("Command_Stop", self.classic_out)
        w, h = ours.size
        caption = [ours.getpixel((x, y)) for x in range(w) for y in range(84, 94)]
        self.assertTrue(any(min(p) > 240 for p in caption))                       # white pixel letters
        self.assertTrue(any(max(p) < 30 for p in caption))                        # black shadow
        chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)
        md = dict(fields(chaos.ini["MappedImage"]["ssstop"]["lines"]))
        plain = chaos.picture(md).convert("RGBA").resize(cn.CELL, Image.LANCZOS).convert("RGB")
        for x in range(w - 18, w):                                                 # no icon: top right is plain
            for y in range(18):
                self.assertTrue(all(abs(a - b) <= 2 for a, b in zip(ours.getpixel((x, y)), plain.getpixel((x, y)))),
                                (x, y))

    def test_tactical_same_ini_files(self):
        # 2026-12-03 tactical tip font: the same INI files; its Generals.str is Modern's with icons on our lines
        for name in (self.BUTTONS, self.IMAGES, self.REDRAW):
            self.assertEqual(bigfile.read_file(self.tactical_out, name), bigfile.read_file(self.out, name), name)
        self.assertEqual(sorted(e[0] for e in bigfile.read_entries(self.tactical_out)), self.names)
        self.assertEqual(self.tactical_entries, self.all_entries)
        self.assertNotEqual(self.tactical_str.encode("latin-1"), self.str_bytes)
        self.assertEqual(_no_icons(self.tactical_str).encode("latin-1"), self.str_bytes)

    def test_tactical_pins(self):
        def tip(button):
            return self.tactical_tips[(cn.TIP_PREFIX + button).lower()]
        self.assertEqual(tip("Command_AmericaMRLSEmpRockets").split("\\n")[-1],
                         "Ground: \xb6 Range 350 \xb7 \xb8 Dmg 35 \xa4 53 [30 \xa4 45/s]")
        self.assertIn("\xa6 STRONG vs.", tip("Command_ConstructAmericaTankCrusader"))
        self.assertIn("\xa8 WEAK vs.", tip("Command_ConstructAmericaTankCrusader"))
        self.assertIn("\xac HP 500 \xb7 \xaf Speed 40 \xb7 \xb4 Build 10s", tip("Command_ConstructAmericaTankCrusader"))
        self.assertTrue(tip("Command_UpgradeAmericaBunkerBusters").endswith(       # 2026-12-17 affects line
            "\xde Research 40s\\n \xaa Affects: 3 aircraft"))
        self.assertTrue(tip("Command_ShortcutNapalmStrike").endswith("\xfe Cooldown 3:00"))
        self.assertIn("Power Required: 1", tip("Command_ConstructAmericaAirfield"))
        self.assertTrue(tip("Command_ConstructAmericaAirfield").endswith(
            "\xac HP 1500 \xb7 \xd0 Power -1 \xb7 \xb4 Build 30s"))

    def test_tactical_font_draws_every_character(self):
        # 0x80-0x9F (Chaos's Windows ellipsis and quotes) draw with zero width in every font (GDI control codes)
        cmap = TTFont(os.path.join(self.tmp.name, tip_font.FONT_FILE)).getBestCmap()
        used = {c for c in self.tactical_str if ord(c) >= 0x20 and not 0x80 <= ord(c) <= 0x9F}
        self.assertEqual(sorted(c for c in used if ord(c) not in cmap), [])

    def test_tactical_lines_fit_box(self):
        # every line we add still fits one line of Ctrl Bar Pro's tooltip box in CCN Tip Mono 7 at 2560 wide
        font = TTFont(os.path.join(self.tmp.name, tip_font.FONT_FILE))
        ours = re.compile(r"^(HP \d|Speed \d|Power [+-]\d|Build \d|Ground:|Ground \+ Air:|Air:|Inside:|Dmg \d"
                          r"|Cooldown \d|Research \d|Range \d|Affects: )")
        checked = affects = 0
        for label, text in self.tactical_tips.items():
            for line in text.split("\\n")[-5:]:
                if ours.match(_no_icons(line).strip()) and (label.startswith("ccn_tip:") or "Cooldown" in line):
                    checked += 1
                    affects += _no_icons(line).strip().startswith("Affects: ")
                    self.assertLessEqual(tip_font.text_px(font, line), tip_font.BOX_PX, (label, line))
        self.assertGreater(checked, 1300)
        self.assertEqual(affects, 109)       # 2026-12-17 final review: the Affects lines are measured too

    def test_tip_font_archive(self):
        arc = os.path.join(self.tmp.name, tip_font.ARCHIVE)
        self.assertEqual([e[0] for e in bigfile.read_entries(arc)], [tip_font.WND_NAME])
        theirs = bigfile.read_file(CTRL_BAR_PRO_GIB, tip_font.WND_NAME).decode("latin-1")
        built = bigfile.read_file(arc, tip_font.WND_NAME).decode("latin-1")
        self.assertEqual(built, tip_font.popup_wnd(theirs))
        self.assertEqual(self.before_tactical, ["!!ChaosCameoNames.gib", "!!ChaosCameoNamesClassic.gib"])
        # the font each text box really gets: at END the engine takes a header template's font over FONT
        # (GameWindowManagerScript.cpp), and Chaos's LabelSmall is Comic Sans MS 8
        boxes = [w for w in built.split("WINDOWTYPE = ")[1:] if w.startswith("STATICTEXT")]
        self.assertEqual(len(boxes), 3)
        for box in boxes:
            self.assertEqual(re.findall(r'HEADERTEMPLATE = "([^"]*)";', box), ["[NONE]"])
            self.assertEqual(re.findall(r"FONT = ([^;]*);", box), ['NAME: "CCN Tip Mono", SIZE: 14, BOLD: 0'])

    def test_tactical_sheets_differ(self):
        sheet = "Art\\Textures\\" + cn.sheet_name(0)
        data = bigfile.read_file(self.tactical_out, sheet)
        self.assertNotIn(data, (bigfile.read_file(self.out, sheet), bigfile.read_file(self.classic_out, sheet)))

    def test_tactical_stop_caption(self):
        ours = self._cut("Command_Stop", self.tactical_out)
        w, h = ours.size
        bb = _white_box(ours.crop((0, h - 18, w, h)))     # the one-line strip; the Stop picture has white of its own
        self.assertTrue(bb and bb[0] >= 1 and bb[2] <= w - 1 and bb[3] <= 17, bb)   # white letters, not clipped
        chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)
        md = dict(fields(chaos.ini["MappedImage"]["ssstop"]["lines"]))
        plain = chaos.picture(md).convert("RGBA").resize(cn.CELL, Image.LANCZOS).convert("RGB")
        for x in range(w - 18, w):                                                 # no icon: top right is plain
            for y in range(18):
                self.assertTrue(all(abs(a - b) <= 2 for a, b in zip(ours.getpixel((x, y)), plain.getpixel((x, y)))),
                                (x, y))

    def test_all_looks_carry_the_plant(self):      # Heavy Weapons Plant (2026-12-08): always in, every look
        for out in (self.out, self.classic_out, self.tactical_out):
            tips = cn.str_entries(bigfile.read_file(out, self.STR).decode("latin-1"))
            for label in sorted(k.lower() for k in _hwp.labels(self.chaos_strings)) + list(PLANT_TIPS):
                self.assertTrue(label in tips, (out, label))     # not assertIn: it prints all of Generals.str
            # the look's own text of Chaos's V4 tooltip (marks, and Tactical's icons), then the numbers lines
            self.assertEqual(tips["controlbar:privtooltipv4launcher"], tips["controlbar:tooltipchinabuildv4"], out)
            self.assertTrue(tips["ccn_tip:priv_command_constructv4launcher"].startswith(
                tips["controlbar:tooltipchinabuildv4"] + "\\n"), out)
            redraw = bigfile.read_file(out, self.REDRAW).decode("latin-1")
            for p in PLANT_PICTURES:
                self.assertEqual(len(re.findall(r"^MappedImage\s+" + p + r"\s*$", redraw, re.M)), 1, (out, p))
            # the game would not start if the plant's button lists named a button this look's CommandButton.ini lacks
            self.assertEqual(plant_set_buttons_missing(bigfile.read_file(out, self.BUTTONS)), [], out)
        for entries in (self.all_entries, self.classic_entries, self.tactical_entries):
            self.assertTrue(PLANT_BUTTONS <= {e.button for e in entries})

    def test_look_output_names(self):
        self.assertEqual(os.path.basename(self.bcn.CLASSIC_OUT), "!!ChaosCameoNamesClassic.gib")
        self.assertEqual(os.path.basename(self.bcn.TACTICAL_OUT), "!!ChaosCameoNamesTactical.gib")
        self.assertEqual(self.bcn.OUTS, {"modern": self.bcn.DEFAULT_OUT, "classic": self.bcn.CLASSIC_OUT,
                                         "tactical": self.bcn.TACTICAL_OUT, "live": self.bcn.LIVE_OUT})

    def test_output_name_wins_over_chaos(self):
        self.assertEqual(os.path.basename(self.bcn.DEFAULT_OUT), "!!ChaosCameoNames.gib")
        self.assertLess("!!ChaosCameoNames.big".lower(), "!Shw_ini.big".lower())   # the game keeps the first copy


if __name__ == "__main__":
    unittest.main()
