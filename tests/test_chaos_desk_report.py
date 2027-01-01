import os
import tempfile
import time
import unittest
import zipfile

from tools import chaos_desk as cd


class ProblemReportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.user = os.path.join(self.tmp.name, "user")
        self.run = os.path.join(self.tmp.name, "run")
        self.settings = os.path.join(self.tmp.name, "desk", "settings.json")
        for d in (os.path.join(self.user, cd.SAVE_DIR), self.run, os.path.dirname(self.settings)):
            os.makedirs(d)
        self.when = lambda: time.struct_time((2027, 1, 1, 12, 4, 9, 4, 1, 0))

    def put(self, path, data=b"x", age=0):
        with open(path, "wb") as f:
            f.write(data)
        if age:
            os.utime(path, (time.time() - age, time.time() - age))

    def make(self):
        return cd.problem_report(self.user, self.run, self.settings, now=self.when)

    def names(self, made):
        with zipfile.ZipFile(made["file"]) as z:
            return sorted(z.namelist())

    def test_packs_the_diary_crash_note_settings_build_and_newest_save(self):
        self.put(os.path.join(self.user, cd.GAME_LOG), b"[GXREC] line\n")
        self.put(os.path.join(self.user, "generals-stderr-prev.log"), b"old\n")
        self.put(os.path.join(self.user, "ReleaseCrashInfo.txt"), b"crash\n")
        self.put(os.path.join(self.user, "GXHud.ini"), b"FairEyes = 1\n")
        self.put(os.path.join(self.user, "Options.ini"))
        self.put(os.path.join(self.user, "GXKeyList.txt"))
        self.put(os.path.join(self.user, "notes.docx"))
        self.put(os.path.join(self.user, cd.SAVE_DIR, "00000001.sav"), b"old", age=500)
        self.put(os.path.join(self.user, cd.SAVE_DIR, "00000002.sav"), b"new")
        self.put(os.path.join(self.run, "BUILD.txt"), b"ref    : fair-eyes\ncommit : 3e6805d\n")
        self.put(self.settings, b"{}")
        made = self.make()
        self.assertEqual(os.path.basename(made["file"]), "problem-2027-01-01-120409.zip")
        self.assertEqual(os.path.dirname(made["file"]), os.path.join(self.user, cd.REPORT_DIR))
        self.assertEqual(self.names(made), sorted([
            "report.txt", "BUILD.txt", "GXHud.ini", "GXKeyList.txt", "Options.ini", "ReleaseCrashInfo.txt",
            "generals-stderr.log", "generals-stderr-prev.log", "Save/00000002.sav", "FieldDesk/settings.json"]))
        self.assertEqual((made["files"], made["bytes"]), (9, os.path.getsize(made["file"])))
        with zipfile.ZipFile(made["file"]) as z:
            words = z.read("report.txt").decode("utf-8")
        self.assertIn("fair-eyes", words)
        self.assertIn("3e6805d", words)
        self.assertIn("2027-01-01 12:04", words)
        self.assertIn("generals-stderr.log", words)

    def test_a_long_diary_keeps_its_end(self):
        self.put(os.path.join(self.user, cd.GAME_LOG), b"a" * 50 + b"THE END")
        made = cd.problem_report(self.user, self.run, self.settings, now=self.when, log_max=10)
        with zipfile.ZipFile(made["file"]) as z:
            self.assertEqual(z.read("generals-stderr.log"), b"aaaTHE END")
            self.assertIn("only its last", z.read("report.txt").decode("utf-8"))

    def test_a_big_settings_file_is_left_out_and_named(self):
        self.put(os.path.join(self.user, cd.GAME_LOG))
        self.put(os.path.join(self.user, "Huge.ini"), b"x" * 40)
        made = cd.problem_report(self.user, self.run, self.settings, now=self.when, file_max=10)
        self.assertNotIn("Huge.ini", self.names(made))
        with zipfile.ZipFile(made["file"]) as z:
            self.assertIn("Huge.ini", z.read("report.txt").decode("utf-8"))

    def test_nothing_to_pack_is_told(self):
        with self.assertRaises(cd.DeskError) as e:
            self.make()
        self.assertEqual(str(e.exception), "There is nothing to pack yet: the game has not written a diary or a settings file.")
        self.assertFalse(os.path.isdir(os.path.join(self.user, cd.REPORT_DIR)))

    def test_no_user_folder_is_told(self):
        with self.assertRaises(cd.DeskError):
            cd.problem_report(os.path.join(self.tmp.name, "nowhere"), self.run, self.settings, now=self.when)
        with self.assertRaises(cd.DeskError):
            cd.problem_report("", self.run, self.settings, now=self.when)

    def test_a_second_report_in_the_same_second_gets_its_own_name(self):
        self.put(os.path.join(self.user, cd.GAME_LOG))
        first, second = self.make(), self.make()
        self.assertNotEqual(first["file"], second["file"])
        self.assertTrue(os.path.isfile(first["file"]) and os.path.isfile(second["file"]))

    def test_the_game_folder_and_the_other_saves_are_not_touched(self):
        self.put(os.path.join(self.user, cd.GAME_LOG), b"log")
        self.put(os.path.join(self.user, cd.SAVE_DIR, "00000001.sav"), b"save")
        before = sorted(os.listdir(self.user))
        self.make()
        self.assertEqual(sorted(os.listdir(self.user)), sorted(before + [cd.REPORT_DIR]))
        with open(os.path.join(self.user, cd.GAME_LOG), "rb") as f:
            self.assertEqual(f.read(), b"log")


if __name__ == "__main__":
    unittest.main()