"""tools/mapcopy.py: a source map folder is read from the backup next to Maps the user moved it to, or from Maps (udr's
China Chaos Tank originals, 2026-12-15: only the fixed copy of each mission shows in the game; since 2026-12-23 the
fixed copy has udr's name, so the backup comes first)."""
import contextlib
import io
import os
import shutil
import tempfile
import unittest

import build_china10_no_drain as no_drain
import build_lend_lease_fix as ll
import build_play_as_tao as tao
import build_scout_report as bsr
import build_udr_diff as udr
from tools import mapcopy, play_as

BACKUP = "Maps_backup_2026-12-15_china_tank_originals"


class Layout(unittest.TestCase):
    """A scratch <top>\\Maps plus <top>\\<BACKUP>, like the user's data folder."""

    def setUp(self):
        self.top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.top)
        self.maps = os.path.join(self.top, "Maps")
        self.backup = os.path.join(self.top, BACKUP)
        os.makedirs(self.maps)
        os.makedirs(self.backup)

    def folder(self, root, name, files):
        os.makedirs(os.path.join(root, name))
        for fn, data in files.items():
            with open(os.path.join(root, name, fn), "wb") as f:
                f.write(data)

    def real_source(self, name):
        """Copy one of the user's real map folders (wherever it is now) into the scratch backup."""
        src = mapcopy.source_folder(ll.MAPS_DIR, name)
        if not os.path.isdir(src):
            self.skipTest(f"{name} not in the user's Maps or {BACKUP}")
        shutil.copytree(src, os.path.join(self.backup, name))


class SourceFolderTest(Layout):
    def test_the_backup_is_the_one_the_user_made(self):
        self.assertEqual(mapcopy.BACKUPS, (BACKUP,))

    def test_the_backup_comes_first(self):   # Maps has our fixed copy under udr's name, the backup udr's own map
        self.folder(self.maps, "X", {"X.map": b"ours"})
        self.folder(self.backup, "X", {"X.map": b"udr"})
        self.assertEqual(mapcopy.source_folder(self.maps, "X"), os.path.join(self.backup, "X"))

    def test_a_folder_only_in_maps_is_read_there(self):
        self.folder(self.maps, "X", {"X.map": b"m"})
        self.assertEqual(mapcopy.source_folder(self.maps, "X"), os.path.join(self.maps, "X"))

    def test_a_moved_folder_is_found_in_the_backup(self):
        self.folder(self.backup, "X", {"X.map": b"m"})
        self.assertEqual(mapcopy.source_folder(self.maps, "X"), os.path.join(self.backup, "X"))

    def test_a_trailing_separator_on_maps_is_fine(self):
        self.folder(self.backup, "X", {"X.map": b"m"})
        self.assertEqual(mapcopy.source_folder(self.maps + os.sep, "X"), os.path.join(self.backup, "X"))

    def test_missing_everywhere_gives_the_maps_path(self):
        self.assertEqual(mapcopy.source_folder(self.maps, "X"), os.path.join(self.maps, "X"))

    def test_write_copy_reads_the_backup_and_writes_into_maps(self):
        self.folder(self.backup, "Src", {"Src.map": b"m", "Src.tga": b"t"})
        dst = mapcopy.write_copy(self.maps, "Src", "Out", None, "ini")
        self.assertEqual(dst, os.path.join(self.maps, "Out"))
        self.assertEqual(sorted(os.listdir(dst)), ["Out.map", "Out.tga", "map.ini"])
        self.assertEqual(os.listdir(self.backup), ["Src"])                 # the backup is only read

    def test_write_copy_under_the_sources_own_name(self):
        self.folder(self.backup, "Src", {"Src.map": b"udr"})
        for _ in range(2):                                                  # a rebuild reads udr's map again
            mapcopy.write_copy(self.maps, "Src", "Src", None, "ini")
            self.assertEqual(sorted(os.listdir(os.path.join(self.maps, "Src"))), ["Src.map", "map.ini"])
        self.assertEqual(os.listdir(os.path.join(self.backup, "Src")), ["Src.map"])

    def test_write_copy_never_writes_over_its_source(self):   # udr's original still in Maps, no backup
        self.folder(self.maps, "Src", {"Src.map": b"udr", "map.ini": b"udr's"})
        with self.assertRaises(mapcopy.SourceInTheWay):
            mapcopy.write_copy(self.maps, "Src", "Src", b"new", "new")
        with open(os.path.join(self.maps, "Src", "Src.map"), "rb") as f:
            self.assertEqual(f.read(), b"udr")


class BuildersReadTheBackupTest(Layout):
    def test_lend_lease_fix(self):
        self.folder(self.backup, "Src", {"Src.map": b"m", "map.ini": b"Object X\r\nEnd"})
        dst = ll.build(self.maps, "Src", "Src")
        with open(os.path.join(dst, "map.ini"), "rb") as f:
            self.assertEqual(f.read(), ll.fix_map_ini("Object X\r\nEnd").encode("latin-1"))

    def test_no_drain(self):
        self.real_source("China10 Chaos Tank")
        with contextlib.redirect_stdout(io.StringIO()):
            dst = no_drain.build(self.maps, "China10 Chaos Tank", "China10 Chaos Tank - No Opinion Drain")
        mine = os.path.join(no_drain.MAPS_DIR, "China10 Chaos Tank - No Opinion Drain")
        if not os.path.isdir(mine):
            self.skipTest("the user's No Opinion Drain copy is not in Maps")
        for f in sorted(os.listdir(mine)):
            with open(os.path.join(dst, f), "rb") as a, open(os.path.join(mine, f), "rb") as b:
                self.assertEqual(a.read(), b.read(), f)

    def test_play_as(self):
        self.real_source("China05 Chaos Tank")
        with contextlib.redirect_stdout(io.StringIO()):
            dst = play_as.build(tao.TAO_GENERAL, self.maps, "China05 Chaos Tank", "China05 Chaos Nuke", ll.load_chaos())
        mine = os.path.join(play_as.MAPS_DIR, "China05 Chaos Nuke")
        if not os.path.isdir(mine):
            self.skipTest("the user's China05 Chaos Nuke copy is not in Maps")
        self.assertEqual(sorted(os.listdir(dst)), sorted(os.listdir(mine)))
        for f in sorted(os.listdir(mine)):
            with open(os.path.join(dst, f), "rb") as a, open(os.path.join(mine, f), "rb") as b:
                self.assertEqual(a.read(), b.read(), f)

    def test_play_as_missing_sources(self):
        gen = tao.TAO_GENERAL
        self.assertEqual(play_as.missing_sources(gen, self.maps), [s for s, _o in gen.copies])
        for src, _out in gen.copies:
            self.folder(self.backup, src, {src + ".map": b"m"})
        self.assertEqual(play_as.missing_sources(gen, self.maps), [])

    def test_scout_report_finds_the_map(self):
        self.folder(self.backup, "China06 Chaos Tank", {"China06 Chaos Tank.map": b"m"})
        self.assertEqual(bsr.missing_maps(self.maps, ["China06 Chaos Tank"]), [])

    def test_udr_diff_pairs_list_the_backup(self):
        os.makedirs(os.path.join(self.maps, "GLA01 Chaos Stealth Ver2"))
        os.makedirs(os.path.join(self.maps, "China01 Chaos Tank"))   # our fixed copy, under udr's name
        os.makedirs(os.path.join(self.backup, "China01 Chaos Tank"))
        self.assertEqual(udr.pairs(self.maps),
                         [("China01 Chaos Tank", "MD_CHI01"), ("GLA01 Chaos Stealth Ver2", "MD_GLA01")])

    def test_udr_diff_searches_the_backup(self):
        self.assertLess(udr.SEARCH.index(BACKUP), udr.SEARCH.index("Maps"))   # Maps has our copy under that name
