"""Chaos Vanguard Bar: Vanguard's bottom bar carried into the Chaos mod. Reads the installed Vanguard and Chaos."""
import os
import unittest

import build_vanguard_bar as vb

SAMPLE = (
    "; themes\r\n"
    "ControlBarScheme America8x6\r\n"
    "  ScreenCreationRes X:800 Y:600\r\n"
    "  Side America\r\n"
    "  ImagePart\r\n"
    "    Position X:0 Y:408\r\n"
    "  End\r\n"
    "End\r\n"
    "\r\n"
    "ControlBarScheme GLA8x6\r\n"
    "  Side GLA\r\n"
    "End\r\n"
)


class AddSides(unittest.TestCase):
    def test_new_side_is_a_copy_of_its_faction_theme(self):
        out = vb.add_sides(SAMPLE, {"AmericaArmorGeneral": "America"})
        self.assertEqual(vb.scheme_sides(out), {"America": "America8x6", "GLA": "GLA8x6",
                                                "AmericaArmorGeneral": "AmericaArmorGeneral8x6"})
        self.assertTrue(out.startswith(SAMPLE.rstrip("\r\n")))
        new = out[out.index("ControlBarScheme AmericaArmorGeneral8x6"):]
        self.assertIn("    Position X:0 Y:408\r\n", new)
        self.assertEqual(new.count("ControlBarScheme"), 1)
        self.assertNotIn("\n", out.replace("\r\n", ""))

    def test_inner_end_does_not_cut_a_theme_short(self):
        out = vb.add_sides(SAMPLE, {"AmericaArmorGeneral": "America"})
        self.assertTrue(out.rstrip().endswith("  End\r\nEnd"))

    def test_refuses_a_side_already_there_or_a_missing_faction(self):
        with self.assertRaises(vb.VanguardBarMismatch):
            vb.add_sides(SAMPLE, {"GLA": "America"})
        with self.assertRaises(vb.VanguardBarMismatch):
            vb.add_sides(SAMPLE, {"ChinaSpecialWeaponsGeneral": "China"})

    def test_window_names_skip_the_empty_name(self):
        wnd = b'NAME = "ControlBar.wnd:";\nNAME = "ControlBar.wnd:MoneyDisplay";\n'
        self.assertEqual(vb.window_names(wnd), {"ControlBar.wnd:MoneyDisplay"})


@unittest.skipUnless(os.path.isfile(vb.VANGUARD_BAR) and os.path.isdir(vb.CHAOS_DIR), "needs Vanguard and Chaos")
class RealFiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = vb.build_files()

    def test_only_the_bar_files(self):
        self.assertEqual(set(self.files), {vb.SCHEME, *vb.LAYOUTS})

    def test_every_chaos_side_has_a_theme(self):
        chaos = vb.scheme_sides(vb.chaos_file(vb.SCHEME).decode("latin-1"))
        ours = vb.scheme_sides(self.files[vb.SCHEME].decode("latin-1"))
        self.assertEqual(set(chaos) - set(ours), set())
        self.assertEqual(len(ours), 17)

    def test_new_themes_use_their_faction_art(self):
        text = self.files[vb.SCHEME].decode("latin-1")
        blocks = {b.group(1): b.group(0) for b in vb._BLOCK.finditer(text)}
        for side, like in vb.NEW_SIDES.items():
            new, old = blocks[side + "8x6"], blocks[vb.scheme_sides(text)[like]]
            a, b = new.splitlines(), old.splitlines()
            self.assertEqual(len(a), len(b), side)
            differ = [x.strip() for x, y in zip(a, b) if x != y]
            self.assertEqual(len(differ), 2, differ)
            self.assertTrue(differ[0].startswith(f"ControlBarScheme {side}8x6"), differ)
            self.assertEqual(differ[1].split(), ["Side", side])

    def test_layouts_are_vanguards_own_bytes(self):
        from tools import bigfile
        for name in vb.LAYOUTS:
            self.assertEqual(self.files[name], bigfile.read_file(vb.VANGUARD_BAR, name), name)

    def test_art_the_themes_name_is_in_vanguards_patch_folder(self):
        # the add-on ships no art: every picture a theme names must come from Vanguard's own archives
        import re
        from tools import bigfile
        patch = os.path.dirname(vb.VANGUARD_BAR)
        known = set()
        for archive in os.listdir(patch):
            if not archive.lower().endswith(".big"):
                continue
            path = os.path.join(patch, archive)
            for name, _, _ in bigfile.read_entries(path):
                if "mappedimages" in name.lower() and name.lower().endswith(".ini"):
                    known |= set(re.findall(r"^MappedImage\s+(\S+)", bigfile.read_file(path, name).decode("latin-1"),
                                            re.M))
        text = self.files[vb.SCHEME].decode("latin-1")
        america = next(b.group(0) for b in vb._BLOCK.finditer(text) if b.group(1) == "AmericaArmorGeneral8x6")
        pro = set(re.findall(r"\b(\w*Pro\w*)\b", america)) - {"ControlBarPro"}
        named = {n for n in pro if not n.startswith("ControlBarScheme")}
        self.assertTrue(named, "the theme names no Control Bar Pro picture")
        self.assertEqual(sorted(n for n in named if n not in known), [])


if __name__ == "__main__":
    unittest.main()
