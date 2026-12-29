"""The Cool card switch of Field Desk (tools/cool_card.py). Nothing here asks for admin rights or touches the card."""
import os
import re
import shutil
import subprocess
import tempfile
import time
import unittest

from tools import chaos_desk as cd, cool_card as cc

SID = "S-1-5-21-1111111111-222222222-3333333333-1001"
POWERSHELL = cc.POWERSHELL


class Done:
    def __init__(self, returncode=0, stdout=""):
        self.returncode, self.stdout = returncode, stdout


class CoolCardTests(unittest.TestCase):
    def test_ready_asks_windows_for_the_task(self):
        seen = []
        self.assertTrue(cc.ready(run=lambda args, **kw: seen.append(args) or Done(0)))
        self.assertEqual(seen, [[cc.SCHTASKS, "/query", "/tn", cc.TASK]])
        self.assertFalse(cc.ready(run=lambda args, **kw: Done(1)))

        def broken(args, **kw):
            raise OSError("no schtasks")
        self.assertFalse(cc.ready(run=broken))

    def test_start_runs_the_task_or_says_so(self):
        seen = []
        cc.start(run=lambda args, **kw: seen.append(args) or Done(0))
        self.assertEqual(seen, [[cc.SCHTASKS, "/run", "/tn", cc.TASK]])
        with self.assertRaisesRegex(cd.DeskError, "card limit did not start"):
            cc.start(run=lambda args, **kw: Done(1))

    def test_the_users_own_number(self):
        self.assertEqual(cc.user_sid(run=lambda args, **kw: Done(0, f'"pc\\me","{SID}"\r\n')), SID)
        for answer in (Done(1), Done(0, ""), Done(0, '"pc\\me","S-1-5-21-1;evil"')):
            with self.assertRaises(cd.DeskError):
                cc.user_sid(run=lambda args, **kw: answer)

    def test_setup_script_is_fixed_and_safe(self):
        text = cc.setup_script(SID)
        self.assertIn(f"(A;;FRFX;;;{SID})", text)               # the player may read and start it, not change it
        self.assertEqual(re.findall(r"\(A;;(\w+);;;(\S+?)\)", text), [("FA", "SY"), ("FA", "BA"), ("FRFX", SID)])
        self.assertIn("-lgc 210,1300", text)
        self.assertIn("-rgc", text)
        self.assertIn("-MultipleInstances Queue", text)          # a second match right after the first keeps its limit
        self.assertIn("-ExecutionTimeLimit ([TimeSpan]::Zero)", text)
        self.assertIn("-AllowStartIfOnBatteries -DontStopIfGoingOnBatteries", text)
        for bad in ("", "S-1-5-21-1'); evil", None, "Everyone"):
            with self.assertRaises(cd.DeskError):
                cc.setup_script(bad)
        watch = cc.watch_script()
        self.assertNotIn("'", watch)                             # it stands inside '...' and "..." there
        self.assertNotIn('"', watch)
        self.assertLess(len(cc.encoded(text)), 8000)

    def test_setup(self):
        asked = []
        cc.setup(elevated=lambda text: asked.append(text) or 0, sid=lambda: SID, there=lambda: True)
        self.assertEqual(asked, [cc.setup_script(SID)])
        with self.assertRaisesRegex(cd.DeskError, "permission"):
            cc.setup(elevated=lambda text: None, sid=lambda: SID, there=lambda: True)       # the user said No
        with self.assertRaisesRegex(cd.DeskError, "could not be set up"):
            cc.setup(elevated=lambda text: 1, sid=lambda: SID, there=lambda: True)
        with self.assertRaisesRegex(cd.DeskError, "could not be set up"):
            cc.setup(elevated=lambda text: 0, sid=lambda: SID, there=lambda: False)

    @unittest.skipUnless(os.name == "nt", "Windows only")
    def test_powershell_can_read_the_setup_script(self):
        check = ("$e = $null; [void][Management.Automation.Language.Parser]::ParseInput([Text.Encoding]::Unicode.GetString("
                 f"[Convert]::FromBase64String('{cc.encoded(cc.setup_script(SID))}')), [ref]$null, [ref]$e); exit $e.Count")
        self.assertEqual(subprocess.run([POWERSHELL, "-NoProfile", "-EncodedCommand", cc.encoded(check)],
                                        capture_output=True).returncode, 0)


@unittest.skipUnless(os.name == "nt", "Windows only")
class WatchTests(unittest.TestCase):
    """The real script with a stand-in for the card's tool and one for the game."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.log = os.path.join(self.tmp.name, "log.txt")
        self.smi = os.path.join(self.tmp.name, "smi.cmd")
        with open(self.smi, "w") as f:
            f.write(f'@echo %1 %2 %3>>"{self.log}"\n')
        self.name = f"gxcool{os.getpid()}"
        self.game = os.path.join(self.tmp.name, self.name + ".exe")
        shutil.copy(os.path.join(os.environ["SystemRoot"], "System32", "PING.EXE"), self.game)

    def lines(self):
        if not os.path.exists(self.log):
            return []
        with open(self.log) as f:
            return [" ".join(l.replace(",", " ").split()) for l in f]

    def watch(self, wait):
        return subprocess.Popen([POWERSHELL, "-NoProfile", "-NonInteractive", "-Command",
                                 cc.watch_script(self.smi, self.name, wait)], stdout=subprocess.DEVNULL)

    def test_limit_stays_while_the_game_runs_and_goes_after(self):
        game = subprocess.Popen([self.game, "-n", "9", "127.0.0.1"], stdout=subprocess.DEVNULL)
        watch = self.watch(20)
        until = time.time() + 7
        while not self.lines() and time.time() < until:
            time.sleep(0.2)
        self.assertEqual(self.lines(), ["-lgc 210 1300"])
        self.assertIsNone(game.poll())
        game.wait(30)
        self.assertEqual(watch.wait(30), 0)
        self.assertEqual(self.lines(), ["-lgc 210 1300", "-rgc"])

    def test_a_game_that_never_came_up(self):
        self.assertEqual(self.watch(1).wait(30), 0)
        self.assertEqual(self.lines(), ["-lgc 210 1300", "-rgc"])


if __name__ == "__main__":
    unittest.main()