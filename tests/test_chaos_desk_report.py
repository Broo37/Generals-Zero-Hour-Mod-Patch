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

    def test_packs_the_older_parts_of_a_long_match(self):
        self.put(os.path.join(self.user, cd.GAME_LOG), b"newest\n")
        self.put(os.path.join(self.user, "generals-stderr-start.log"), b"launch\n")
        self.put(os.path.join(self.user, "generals-stderr-mid.log"), b"before\n")
        names = self.names(self.make())
        self.assertIn("generals-stderr-start.log", names)
        self.assertIn("generals-stderr-mid.log", names)
        self.assertIn("generals-stderr-mid.log", cd.claude_prompt("it lagged"))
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

class ReportToClaudeTests(ProblemReportTests):
    def case(self, words="The game froze on loading."):
        return cd.claude_case(self.user, self.run, words, self.settings, now=self.when)

    def test_the_case_folder_holds_the_files_the_words_the_diary_end_and_screenshots(self):
        self.put(os.path.join(self.user, cd.GAME_LOG), b"".join(b"line %d\n" % i for i in range(1000)))
        os.makedirs(os.path.join(self.user, cd.SHOTS_DIR))
        for i, name in enumerate(("a.jpg", "b.jpg", "c.png", "d.jpg", "e.bmp")):
            self.put(os.path.join(self.user, cd.SHOTS_DIR, name), age=100 - i * 10)
        case = self.case()
        self.assertEqual(case["folder"] + ".zip", case["zip"])
        self.assertTrue(os.path.isfile(case["zip"]))
        here = lambda *n: os.path.join(case["folder"], *n)
        with open(here("words.txt"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "The game froze on loading.\n")
        with open(here("diary-tail.txt"), encoding="utf-8") as f:
            tail = f.read().splitlines()
        self.assertEqual((len(tail), tail[0], tail[-1]), (cd.CLAUDE_TAIL_LINES, "line 600", "line 999"))
        self.assertEqual(sorted(os.listdir(here(cd.SHOTS_DIR))), ["b.jpg", "c.png", "d.jpg"])      # the newest three Claude can look at
        self.assertTrue(os.path.isfile(here("report.txt")) and os.path.isfile(here("pc.txt")) and os.path.isfile(here(cd.GAME_LOG)))
        self.assertEqual(case["files"], sum(len(fs) for _, _, fs in os.walk(case["folder"])))

    def test_it_wants_words_and_not_too_many(self):
        self.put(os.path.join(self.user, cd.GAME_LOG))
        for words in ("", "   ", None, "x" * (cd.CLAUDE_WORDS_MAX + 1)):
            with self.assertRaises(cd.DeskError):
                self.case(words)
        self.assertFalse(os.path.isdir(os.path.join(self.user, cd.REPORT_DIR)))                   # nothing was packed for a refusal

    def test_the_prompt_carries_the_words_and_names_the_files(self):
        prompt = cd.claude_prompt("  it froze at 41 minutes ")
        for part in ("it froze at 41 minutes", "diary-tail.txt", "ReleaseCrashInfo.txt", "For the modding chat", "only read"):
            self.assertIn(part, prompt)

    def test_the_answer_is_the_last_result_of_what_claude_printed(self):
        raw = 'Warning: something\n[{"type":"system","subtype":"init"},{"type":"result","is_error":false,"result":" Found it. ","total_cost_usd":0.31}]'
        self.assertEqual(cd.claude_answer(raw), ("Found it.", 0.31))
        self.assertEqual(cd.claude_answer('{"type":"result","is_error":false,"result":"One object."}'), ("One object.", None))
        for bad in ("", "no json here", "[]", '[{"type":"result","is_error":true,"result":"limit reached"}]', '[{"type":"result","is_error":false,"result":""}]'):
            with self.assertRaises(cd.DeskError):
                cd.claude_answer(bad)

    def test_asking_runs_claude_read_only_in_the_folder_and_keeps_the_answer(self):
        import subprocess
        self.put(os.path.join(self.user, cd.GAME_LOG))
        folder, calls = self.case()["folder"], []

        def run(args, **kw):
            calls.append((args, kw))
            return subprocess.CompletedProcess(args, 0, b'[{"type":"result","is_error":false,"result":"Most likely cause\\nMemory.","total_cost_usd":0.2}]')
        got = cd.claude_ask(folder, "it froze", exe="claude.exe", run=run)
        args, kw = calls[0]
        self.assertEqual((args[0], args[1], kw["cwd"]), ("claude.exe", "-p", folder))
        self.assertEqual(args[args.index("--allowedTools") + 1], "Read,Grep,Glob")
        self.assertNotIn("--dangerously-skip-permissions", args)
        self.assertEqual((got["answer"], got["cost"]), ("Most likely cause\nMemory.", 0.2))
        with open(os.path.join(folder, cd.CLAUDE_ANSWER), encoding="utf-8") as f:
            self.assertEqual(f.read(), "Most likely cause\nMemory.\n")

    def test_asking_says_so_when_claude_is_missing_or_slow(self):
        import subprocess

        def slow(args, **kw):
            raise subprocess.TimeoutExpired(args, kw["timeout"])
        with self.assertRaisesRegex(cd.DeskError, "not on this PC"):
            cd.claude_ask(self.tmp.name, "x", exe="")
        with self.assertRaisesRegex(cd.DeskError, "did not answer in 10 minutes"):
            cd.claude_ask(self.tmp.name, "x", exe="claude.exe", run=slow)
