"""Cameo Names Tactical's tooltip font (2026-12-03 tactical tip font design): icons before our own words, the
marks' carets, the Ctrl Bar Pro tooltip box naming our font, and the cut-down renamed Comic Shanns font."""
import io
import os
import subprocess
import sys
import unittest

from fontTools.ttLib import TTFont

from tools import tip_font as tf


class IconizeTests(unittest.TestCase):
    def test_capacity_fields(self):                      # 2026-12-06 stealth + seats design: people, fort, lock
        self.assertEqual(tf.iconize("HP 400 \xb7 Speed 70 \xb7 Build 15s \xb7 Seats 10"),
                         "\xac HP 400 \xb7 \xaf Speed 70 \xb7 \xb4 Build 15s \xb7 \xa2 Seats 10")
        self.assertEqual(tf.iconize("Garrison 10 \xb7 Max 1"), "\xa5 Garrison 10 \xb7 \xa7 Max 1")
        self.assertEqual(tf.iconize("Seats 10 shared"), "\xa2 Seats 10 shared")
        self.assertEqual(tf.iconize("Max speed is low."), "Max speed is low.")      # no number: unchanged

    def test_numbers_line(self):
        self.assertEqual(tf.iconize("HP 500 \xb7 Speed 40 \xb7 Power -2 \xb7 Build 10s"),
                         "\xac HP 500 \xb7 \xaf Speed 40 \xb7 \xd0 Power -2 \xb7 \xb4 Build 10s")

    def test_target_lines(self):
        self.assertEqual(tf.iconize("Ground: Range 150 \xb7 Dmg 60 [30/s]"),
                         "Ground: \xb6 Range 150 \xb7 \xb8 Dmg 60 [30/s]")
        self.assertEqual(tf.iconize("Ground + Air: Range 175 \xb7 Dmg 45 [45/s]"),
                         "Ground + Air: \xb6 Range 175 \xb7 \xb8 Dmg 45 [45/s]")
        self.assertEqual(tf.iconize("Ground: Range 350 \xb7 Dmg 35 \xbb 53 [30 \xbb 45/s]"),
                         "Ground: \xb6 Range 350 \xb7 \xb8 Dmg 35 \xa4 53 [30 \xa4 45/s]")

    def test_lone_fields(self):          # weapon Range-only lines, a Dmg split onto its own line, times
        for plain, icons in (("Range 175", "\xb6 Range 175"), ("Range 225 \xbb 300", "\xb6 Range 225 \xa4 300"),
                             ("Dmg 120 [92/s]", "\xb8 Dmg 120 [92/s]"), ("Dmg 1.2", "\xb8 Dmg 1.2"),
                             ("Research 40s", "\xde Research 40s"), ("Cooldown 4:00", "\xfe Cooldown 4:00"),
                             ("Cooldown 7.5s", "\xfe Cooldown 7.5s"), ("Power +10", "\xd0 Power +10")):
            self.assertEqual(tf.iconize(plain), icons)

    def test_affects(self):              # 2026-12-17 affects line design: a bullseye, with or without a number
        self.assertEqual(tf.ICONS["Affects"], ("\xaa", 0xF140))
        self.assertEqual(tf.iconize("Affects: Oil Derrick, Supply Center"), "\xaa Affects: Oil Derrick, Supply Center")
        self.assertEqual(tf.iconize("Affects: 7 vehicles"), "\xaa Affects: 7 vehicles")
        self.assertEqual(tf.iconize(" Affects: 7 vehicles"), " \xaa Affects: 7 vehicles")
        self.assertEqual(tf.iconize("It affects: all units"), "It affects: all units")

    def test_words_without_a_number_stay(self):
        for line in ("Inside: Missile Defender \xd72", "Power Required: 1", "Research ramjet-assisted shells.",
                     "Build concrete walls."):
            self.assertEqual(tf.iconize(line), line)


class MarkTests(unittest.TestCase):
    def test_mark_icons(self):
        self.assertEqual(tf.mark_icons("A\\n + STRONG vs. Tanks \\n - WEAK vs. Infantry"),
                         "A\\n \xa6 STRONG vs. Tanks \\n \xa8 WEAK vs. Infantry")

    def test_check_unused(self):
        tf.check_unused("HP \xb7 \xbb \xe9 \xd7 \xa9")                  # Chaos's own Latin-1: fine
        with self.assertRaisesRegex(ValueError, "\xa4"):
            tf.check_unused("Price \xa4 5")


class PopupTests(unittest.TestCase):
    # Ctrl Bar Pro's shape: each text box names Arial 8 and the LabelSmall header template
    BOX = '    FONT = NAME: "Arial", SIZE: 8, BOLD: 0;\r\n    HEADERTEMPLATE = "LabelSmall";\r\n'
    WND = '  FONT = NAME: "Times New Roman", SIZE: 14, BOLD: 0;\r\n  HEADERTEMPLATE = "[NONE]";\r\n' + BOX * 3

    def test_three_fonts(self):
        # at END the engine takes a header template's font over FONT (Chaos's LabelSmall: Comic Sans MS 8), so the
        # template goes, and FONT carries the size the template would have scaled 7 to (FONT sizes are not scaled)
        ours = '    FONT = NAME: "CCN Tip Mono", SIZE: 14, BOLD: 0;\r\n    HEADERTEMPLATE = "[NONE]";\r\n'
        self.assertEqual(tf.popup_wnd(self.WND), self.WND.replace(self.BOX, ours))

    def test_family(self):                # Contra's Tactical look names its own font (2026-12-04 contra tip font)
        ours = '    FONT = NAME: "CCN Tip Code", SIZE: 14, BOLD: 0;\r\n    HEADERTEMPLATE = "[NONE]";\r\n'
        self.assertEqual(tf.popup_wnd(self.WND, family=tf.CODE_FAMILY), self.WND.replace(self.BOX, ours))

    def test_point(self):                 # GlobalLanguage::adjustFontSize(7) at 2560 wide: 2x cap
        self.assertEqual((tf.POINT, tf.EM_PX), (14, 19))

    def test_refuses_other_shapes(self):
        for wnd in (self.WND.replace('"Arial", SIZE: 8', '"Arial", SIZE: 9', 1),      # a box in another font
                    self.WND.replace('"LabelSmall"', '"LabelBig"', 1),              # another template
                    self.WND.replace('    HEADERTEMPLATE = "LabelSmall";\r\n', "", 1),   # no template line
                    self.WND + self.BOX, self.WND.replace(self.BOX, "", 1)):         # four boxes, two boxes
            with self.assertRaises(ValueError):
                tf.popup_wnd(wnd)


class ImportTests(unittest.TestCase):
    def test_modern_needs_no_fonttools(self):   # README: fontTools only for the Tactical look's tooltip font
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        code = ("import sys; sys.modules['fontTools'] = None; sys.path.insert(0, sys.argv[1]); "
                "import build_cameo_names, build_unit_lookup, build_contra_cameo_names")
        r = subprocess.run([sys.executable, "-I", "-c", code, root], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)


class CtrlBarProPathTests(unittest.TestCase):
    def test_follows_chaos_folder(self):        # --chaos points the build elsewhere: Ctrl Bar Pro's archive follows
        import build_cameo_names as bcn
        want = r"X:\ZH\GLM\Shockwave Chaos Mod\Addons\Ctrl Bar Pro\1\!!!!!ControlBarPro SHW.gib"
        self.assertEqual(bcn.ctrl_bar_pro_path(r"X:\ZH\GLM\Shockwave Chaos Mod\49"), want)
        self.assertEqual(bcn.ctrl_bar_pro_path("X:\\ZH\\GLM\\Shockwave Chaos Mod\\49\\"), want)
        self.assertEqual(bcn.ctrl_bar_pro_path(bcn.CHAOS_DIR), bcn.CTRL_BAR_PRO)


class FontTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = tf.build_font()
        cls.font = TTFont(io.BytesIO(cls.data))
        cls.src = TTFont(tf.SOURCE)

    def test_names(self):                 # every family / full / PostScript / unique / typographic record renamed
        n = self.font["name"]
        for i in (1, 4):
            self.assertEqual({str(r) for r in n.names if r.nameID == i}, {tf.FAMILY})
        self.assertLessEqual({str(r) for r in n.names if r.nameID == 16}, {tf.FAMILY})   # the source has none
        self.assertEqual({str(r) for r in n.names if r.nameID == 6}, {"CCNTipMono-Regular"})
        self.assertFalse([str(r) for r in n.names if r.nameID in (1, 3, 4, 6) and "ComicShanns" in str(r)])
        self.assertIn("Shannon Miwa", str(n.getName(0, 3, 1, 0x409)))   # MIT notice kept

    def test_slots(self):                 # each character draws its icon's glyph; · and © draw stand-ins
        got, src = self.font.getBestCmap(), self.src.getBestCmap()
        for ch, cp in list(tf.ICONS.values()) + list(tf.EXTRA.items()):
            self.assertEqual(got[ord(ch)], src[cp], hex(ord(ch)))
        for c in range(0x20, 0x7F):
            self.assertEqual(got[c], src[c])

    def test_small(self):
        self.assertLess(len(self.data), 200_000)

    def test_text_px(self):               # GDI widths at size 7 measured in the spike: 'a' 10-11 px, heart 18
        self.assertIn(tf.text_px(self.font, "a"), (10, 11))
        self.assertIn(tf.text_px(self.font, "\xac"), (17, 18, 19))


class CodeFontTests(unittest.TestCase):
    """Contra's Tactical tooltip font (2026-12-04 contra tip font design): Google Sans Code NF Propo, TrueType."""

    @classmethod
    def setUpClass(cls):
        cls.data = tf.build_font(tf.CODE_SOURCE, tf.CODE_FAMILY, tf.CODE_POSTSCRIPT, {},
                                 "Google Sans Code Nerd Font Propo")
        cls.font = TTFont(io.BytesIO(cls.data))
        cls.src = TTFont(tf.CODE_SOURCE)

    def test_code_names(self):            # Windows must find it by name at normal weight, or it draws a stand-in
        n = self.font["name"]
        for i in (1, 4, 16):
            self.assertEqual({str(r) for r in n.names if r.nameID == i}, {"CCN Tip Code"}, i)
        self.assertEqual({str(r) for r in n.names if r.nameID == 6}, {"CCNTipCode-Regular"})
        self.assertEqual({str(r) for r in n.names if r.nameID == 2}, {"Regular"})
        self.assertFalse([str(r) for r in n.names if r.nameID in (1, 3, 4, 6, 16) and "GoogleSans" in str(r)])
        self.assertIn("Google Sans Code Project Authors", str(n.getName(0, 3, 1, 0x409)))   # OFL notice kept
        self.assertIn("SIL Open Font License", str(n.getName(13, 3, 1, 0x409)))
        self.assertEqual(self.font["OS/2"].usWeightClass, 400)
        self.assertNotIn("CFF ", self.font)
        self.assertIn("glyf", self.font)

    @staticmethod
    def _shape(font, glyph):
        """Outline and advance width: the cut-down TrueType font stores no glyph names (post format 3), so fontTools
        names its glyphs after a character on loading and names cannot be compared with the source's."""
        coords, ends, _flags = font["glyf"][glyph].getCoordinates(font["glyf"])
        return list(coords), list(ends), font["hmtx"][glyph][0]

    def test_code_slots(self):            # each icon character draws its icon; · and × keep the font's own
        got, src = self.font.getBestCmap(), self.src.getBestCmap()
        for ch, cp in tf.ICONS.values():
            self.assertEqual(self._shape(self.font, got[ord(ch)]), self._shape(self.src, src[cp]), hex(ord(ch)))
        for c in list(range(0x20, 0x7F)) + [0xB7, 0xD7]:
            self.assertEqual(self._shape(self.font, got[c]), self._shape(self.src, src[c]), hex(c))
        self.assertNotEqual(self._shape(self.font, got[0xA4]), self._shape(self.src, src[0xA4]))   # not the ¤ sign

    def test_code_small(self):
        self.assertLess(len(self.data), 200_000)

    def test_code_text_px(self):          # 'a' 0.60 em, the heart 0.923 em, at 19 px
        self.assertEqual(tf.text_px(self.font, "a"), 11)
        self.assertEqual(tf.text_px(self.font, "\xac"), 18)

    def test_code_distinct_from_chaos(self):    # both fonts installed for the user at once
        self.assertNotEqual(tf.CODE_FAMILY, tf.FAMILY)
        self.assertNotEqual(tf.CODE_POSTSCRIPT, tf.POSTSCRIPT)
        self.assertNotEqual(tf.CODE_FILE, tf.FONT_FILE)


class CaptionFontTests(unittest.TestCase):
    """Vanguard's "Building: 65%" font: CCN Tip Mono's letters under the name Vanguard hardcodes."""

    def test_caption_font(self):
        import io
        from fontTools.ttLib import TTFont
        font = TTFont(io.BytesIO(tf.build_caption_font()))
        source = TTFont(tf.SOURCE)
        self.assertEqual({str(r) for r in font["name"].names if r.nameID in (1, 4, 16)}, {"Arial Unicode MS"})
        cmap, theirs = font.getBestCmap(), source.getBestCmap()
        for ch in "Building: 0123456789%\xa4\xa6\xac\u2014\u2026":       # no icons on the Latin-1 signs
            self.assertEqual(cmap[ord(ch)], theirs[ord(ch)], ch)
        self.assertFalse([c for c in cmap if c >= 0xE000])
        for ch in "\u0416\u044f\u0451\u03a9\u03bb\xdf\xf8":     # Vanguard draws foreign names with this font too
            self.assertTrue(ord(ch) in cmap, hex(ord(ch)))


if __name__ == "__main__":
    unittest.main()
