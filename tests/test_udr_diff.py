"""build_udr_diff.py: each udr map against the MD_ map it is built on (the udr diff, 2026-12-15)."""
import os
import tempfile
import unittest

import build_udr_diff as udr

HAVE_MAPS = (os.path.isdir(os.path.join(udr.DATA, "Maps", "GLA12 Chaos Stealth Ver2"))
             and os.path.isdir(os.path.join(udr.DATA, "Maps_backup_2026-12-15_md_pack", "MD_GLA12")))
skip_without_maps = unittest.skipUnless(HAVE_MAPS, "udr's maps or the MD_ backup not in the user's folders")


class NameTest(unittest.TestCase):
    def test_base_names(self):
        self.assertEqual([udr.base_name(n) for n in ("China01 Chaos Tank",
                                                      "China 04 Chaos Artillery General - Easy & Unlocked",
                                                      "GLA12 Chaos Stealth Ver2", "USA03 Chaos Laser - Unlocked")],
                         ["MD_CHI01", "MD_CHI04", "MD_GLA12", "MD_USA03"])

    def test_our_copies_are_not_udr_maps(self):
        for n in ("China01 Chaos Nuke", "GLA01 Chaos Demolition", "China01 Chaos Tank - Lend Lease Fix",
                  "China 01 Chaos Artillery General - Warned", "China10 Chaos Tank - Tao"):
            self.assertTrue(udr.is_ours(n), n)
        self.assertFalse(udr.is_ours("China 02 Chaos Artillery General - Fully Unlocked HARD"))

    def test_every_play_as_copy_is_ours(self):
        # a new play-as set must not be read as a udr map (the Toxin copies were, 2026-12-15)
        import build_play_as_air_force
        import build_play_as_armor
        import build_play_as_demolition
        import build_play_as_infantry
        import build_play_as_salvage
        import build_play_as_super_weapon
        import build_play_as_tao
        import build_play_as_toxin
        for gen in (build_play_as_tao.TAO_GENERAL, build_play_as_infantry.INFANTRY,
                    build_play_as_demolition.DEMOLITION, build_play_as_toxin.TOXIN, build_play_as_air_force.AIR_FORCE,
                    build_play_as_super_weapon.SUPER_WEAPON, build_play_as_armor.ARMOR,
                    build_play_as_salvage.SALVAGE):
            for _src, out in gen.copies:
                self.assertTrue(udr.is_ours(out), out)


@skip_without_maps
class PairTest(unittest.TestCase):
    def test_56_pairs_all_with_a_base(self):
        p = udr.pairs(os.path.join(udr.DATA, "Maps"))
        self.assertEqual(len(p), 56)
        for _u, b in p:
            udr.find_folder(b)  # raises when a base is missing

    def test_gla12_additions(self):
        c = udr.diff_pair("GLA12 Chaos Stealth Ver2", "MD_GLA12")
        self.assertEqual(sorted(k.split(": ", 1)[1].split("/")[-1] for k in c["scripts"].added),
                         ["Build Upgrades", "Display POW message 3 C", "GO TRUMP GO", "SICK EM BOI !", "Script 17861"])

    def test_a_different_mission_is_refused(self):
        with self.assertRaises(udr.UdrDiffMismatch):
            udr.diff_pair("GLA12 Chaos Stealth Ver2", "MD_CHI01")

    @unittest.skipUnless(os.path.isdir(os.path.join(udr.DATA, "Maps", "China01 Chaos Nuke")), "no Nuke copy in Maps")
    def test_compressed_against_uncompressed(self):  # Review Focus 3 (our copies are uncompressed)
        c = udr.diff_pair("China01 Chaos Nuke", "China01 Chaos Tank")
        old, new = c["sides"].changed["Player"]
        self.assertIn("faction=FactionChinaTankGeneral", old)
        self.assertIn("faction=FactionChinaNukeGeneral", new)

    def test_finds_map_and_ini_whatever_their_names(self):  # Review Focus 5
        buf, ini = udr.load(udr.find_folder("MD_GLA01"))  # its map.ini is spelled Map.ini
        self.assertTrue(ini and "Object GLATankMarauder" in ini)
        self.assertTrue(buf.startswith(b"CkMp"))

    def test_write_reports(self):
        with tempfile.TemporaryDirectory() as out:
            lines = udr.write_reports(out, ["China01 Chaos Tank"])
            self.assertEqual(sorted(os.listdir(out)), ["China01 Chaos Tank.md", "index.md"])
            self.assertIn("China01 Chaos Tank", lines[0])


if __name__ == "__main__":
    unittest.main()
