import os
import re
import shutil
import tempfile
import unittest

import build_gla04_win
import build_lend_lease_fix as lend_lease
import build_play_as_toxin
from tools import bigfile, mapcopy, mapfile, play_as, sentry_win

UDR = "GLA04 Chaos Stealth Ver2"


def udr_text():
    """udr's own GLA04 map.ini, without our block when it is already installed."""
    text = mapcopy.read_map_ini(mapcopy.source_folder(play_as.MAPS_DIR, UDR))
    return text.replace(sentry_win.block(text), "")


def chaos_ini(ending):
    folder = lend_lease.CHAOS_DIR
    for arc in sorted(f for f in os.listdir(folder) if f.lower().endswith(".gib")):
        path = os.path.join(folder, arc)
        for e in bigfile.read_entries(path):
            n = e if isinstance(e, str) else e[0]
            if n.lower().endswith(ending.lower()):
                return bigfile.read_file(path, n).decode("latin-1")
    raise AssertionError(f"Chaos has no {ending}")


def udr_map():
    with open(os.path.join(mapcopy.source_folder(play_as.MAPS_DIR, UDR), UDR + ".map"), "rb") as f:
        return mapfile.decompress_map(f.read())


class TrapTest(unittest.TestCase):
    """What the fix relies on, in Chaos's and udr's own files."""

    def test_the_sentry_gun_is_a_building(self):
        m = re.search(r"(?ms)^Object[ \t]+%s\b[^\n]*\n(.*?)^End" % sentry_win.GUN, chaos_ini(r"Defences\PopoSentry.ini"))
        kinds = re.search(r"(?m)^\s*KindOf\s*=\s*([^;\r\n]*)", m.group(1)).group(1).split()
        self.assertIn("STRUCTURE", kinds)

    def test_the_air_force_strategy_center_lays_a_ring_of_them(self):
        text = chaos_ini(r"USA\Airforce\Buildings\StrategyCenter.ini")
        self.assertRegex(text, r"(?s)GenerateMinefieldBehavior[^\n]*\n\s*TriggeredBy\s*=\s*Upgrade_AmericaSentryGunDefense"
                               r"\s*\n\s*MineName\s*=\s*" + sentry_win.GUN)

    def test_gla04_win_counts_every_air_force_building_and_the_map_buys_the_ring(self):
        scripts = list(mapfile.iter_scripts(udr_map()))
        counted = {(s.name, c.params[0].str_value, c.params[1].int_value) for s in scripts for ors in s.conditions
                   for c in ors if c.name == "PLAYER_HAS_N_OR_FEWER_BUILDINGS"}
        self.assertEqual(counted, {("Player Win", "American_Air_Force", 0)})
        bought = [a.params[0].str_value for s in scripts for a in s.actions
                  if [p.str_value for p in a.params][1:] == ["Command_UpgradeAmericaSentryGunDefense"]]
        self.assertEqual(bought, ["Sexy Strat"])

    def test_that_strategy_center_stands_where_the_ring_reaches_past_the_map_edge(self):
        center = [p for p in mapfile.placed(udr_map()) if p.name == "Sexy Strat"]
        self.assertEqual([p.template for p in center], ["AirF_AmericaStrategyCenter"])
        self.assertLess(center[0].x, 120)     # a save had the ring's west gun at x = -11; the map starts at 0


class AddTest(unittest.TestCase):
    def test_block_goes_at_the_end_and_the_rest_stays(self):
        text = udr_text()
        got = sentry_win.add(text)
        self.assertTrue(got.startswith(text))
        lines = [ln.strip() for ln in got[len(text):].splitlines() if ln.strip() and not ln.strip().startswith(";")]
        self.assertEqual(lines, ["Object AmericaPopoSentryGunStructure", "KindOf = -STRUCTURE", "End"])
        self.assertNotRegex(got, r"(?<!\r)\n") if "\r\n" in text else self.assertNotIn("\r", got)

    def test_twice_is_once(self):
        once = sentry_win.add(udr_text())
        self.assertEqual(sentry_win.add(once), once)

    def test_text_without_a_last_line_break(self):
        self.assertTrue(sentry_win.add("Object X\nEnd").startswith("Object X\nEnd\n"))

    def test_no_map_ini(self):
        self.assertIn("KindOf = -STRUCTURE", sentry_win.add(None))

    def test_another_change_to_the_gun_is_refused(self):
        with self.assertRaises(sentry_win.SentryWinMismatch):
            sentry_win.add("Object AmericaPopoSentryGunStructure\n  KindOf = VEHICLE\nEnd\n")


class PlayAsTest(unittest.TestCase):
    def test_a_rebuilt_gla04_copy_gets_the_block(self):
        with tempfile.TemporaryDirectory() as maps:
            src = os.path.join(maps, UDR)
            shutil.copytree(mapcopy.source_folder(play_as.MAPS_DIR, UDR), src)
            path, udr = mapcopy.map_ini_path(src), udr_text()
            with open(path, "w", encoding="latin-1", newline="") as f:
                f.write(udr)
            gen = build_play_as_toxin.TOXIN
            dst = play_as.build(gen, maps, UDR, gen.copy_name(UDR), lend_lease.load_chaos())
            got = mapcopy.read_map_ini(dst)
            self.assertTrue(got.endswith(sentry_win.block(got)))
            self.assertEqual(mapcopy.read_map_ini(src), udr)


class InstallTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.maps = os.path.join(tmp.name, "Maps")
        self.udr = udr_text()
        for name in (UDR, "GLA04 Chaos Toxin", "GLA05 Chaos Toxin"):
            os.makedirs(os.path.join(self.maps, name))
            for fn, data in (("map.ini", self.udr), (name + ".map", "map bytes"), (name + ".tga", "picture")):
                with open(os.path.join(self.maps, name, fn), "w", encoding="latin-1", newline="") as f:
                    f.write(data)

    def ini(self, name):
        return mapcopy.read_map_ini(os.path.join(self.maps, name))

    def test_changes_gla04_only_and_keeps_a_backup(self):
        done = build_gla04_win.install(self.maps, "backup")
        self.assertEqual(sorted(done), ["GLA04 Chaos Stealth Ver2", "GLA04 Chaos Toxin"])
        for name in done:
            self.assertEqual(self.ini(name), sentry_win.add(self.udr))
            self.assertEqual(mapcopy.read_map_ini(os.path.join(os.path.dirname(self.maps), "backup", name)), self.udr)
            with open(os.path.join(self.maps, name, name + ".map"), encoding="latin-1") as f:
                self.assertEqual(f.read(), "map bytes")
        self.assertEqual(self.ini("GLA05 Chaos Toxin"), self.udr)

    def test_second_run_changes_nothing_and_keeps_the_first_backup(self):
        build_gla04_win.install(self.maps, "backup")
        self.assertEqual(build_gla04_win.install(self.maps, "backup"), [])
        self.assertEqual(mapcopy.read_map_ini(os.path.join(os.path.dirname(self.maps), "backup", UDR)), self.udr)

    def test_tag_keeps_udrs_untouched_map_under_the_problem_name(self):
        build_gla04_win.tag(self.maps)
        build_gla04_win.install(self.maps, "backup")
        build_gla04_win.tag(self.maps)             # a second run, after the fix, must not copy the fixed map.ini over it
        name = UDR + " (PROBLEM)"
        self.assertEqual(sorted(os.listdir(os.path.join(self.maps, name))), sorted(["map.ini", name + ".map", name + ".tga"]))
        self.assertEqual(self.ini(name), self.udr)
        with open(os.path.join(self.maps, name, name + ".map"), encoding="latin-1") as f:
            self.assertEqual(f.read(), "map bytes")

    def test_tag_after_the_fix_takes_the_map_ini_without_our_block(self):
        build_gla04_win.install(self.maps, "backup")
        build_gla04_win.tag(self.maps)
        self.assertEqual(self.ini(UDR + " (PROBLEM)"), self.udr)


if __name__ == "__main__":
    unittest.main()
