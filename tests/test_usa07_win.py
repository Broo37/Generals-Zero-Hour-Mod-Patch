import os
import re
import shutil
import tempfile
import unittest

import build_lend_lease_fix as lend_lease
import build_play_as_armor
import build_usa07_win
from tools import bigfile, mapcopy, mapfile, play_as, truck_win

UDR = "USA07 Chaos Laser - Unlocked"


def udr_text():
    """udr's own USA07 map.ini, without our block when it is already installed."""
    text = mapcopy.read_map_ini(mapcopy.source_folder(play_as.MAPS_DIR, UDR))
    return text.replace(truck_win.block(text), "")


def chaos_object(name):
    """The first (winning) copy of an object's block in Chaos's archives."""
    folder = lend_lease.CHAOS_DIR
    for arc in sorted(f for f in os.listdir(folder) if f.lower().endswith(".gib")):
        path = os.path.join(folder, arc)
        for e in bigfile.read_entries(path):
            n = e if isinstance(e, str) else e[0]
            if n.lower().endswith("cctruck.ini"):
                m = re.search(r"(?ms)^Object[ \t]+%s\b[^\n]*\n(.*?)^End" % name, bigfile.read_file(path, n).decode("latin-1"))
                if m:
                    return m.group(1)
    raise AssertionError(f"Chaos has no {name}")


def kinds(block):
    return re.search(r"(?m)^\s*KindOf\s*=\s*([^;\r\n]*)", block).group(1).split()


class TrapTest(unittest.TestCase):
    """What the fix relies on, in Chaos's and udr's own files."""

    def test_hidden_helper_counts_as_a_building(self):
        self.assertLessEqual({"STRUCTURE", "MP_COUNT_FOR_VICTORY"}, set(kinds(chaos_object(truck_win.HELPER))))
        self.assertIn("InvulnerableAllArmor", chaos_object(truck_win.HELPER))

    def test_gla_truck_carries_it_and_is_no_building_itself(self):
        truck = chaos_object("GLAVehicleCommandTruck")
        self.assertIn("OCL_AmericaCommandTankIsStructure", truck)
        self.assertNotIn("STRUCTURE", kinds(truck))

    def test_usa07_win_counts_bg01s_buildings_and_nothing_counts_the_players(self):
        with open(os.path.join(mapcopy.source_folder(play_as.MAPS_DIR, UDR), UDR + ".map"), "rb") as f:
            buf = mapfile.decompress_map(f.read())
        counted = {(s.name, c.params[0].str_value) for s in mapfile.iter_scripts(buf) for ors in s.conditions for c in ors
                   if c.name == "PLAYER_HAS_N_OR_FEWER_FACTION_BUILDINGS"}
        self.assertEqual(counted, {("Win 01", "BG01"), ("Win 01", "BG02")})
        owner = mapfile.team_owners(buf)
        self.assertEqual([owner[p.team] for p in mapfile.placed(buf) if p.template == "GLAVehicleCommandTruck"], ["BG01"] * 9)


class AddTest(unittest.TestCase):
    def test_block_goes_at_the_end_and_the_rest_stays(self):
        text = udr_text()
        got = truck_win.add(text)
        self.assertTrue(got.startswith(text))
        lines = [ln.strip() for ln in got[len(text):].splitlines() if ln.strip() and not ln.strip().startswith(";")]
        self.assertEqual(lines, ["Object AmericaCommandTruckStructure", "KindOf = -MP_COUNT_FOR_VICTORY", "End"])
        self.assertNotRegex(got, r"(?<!\r)\n") if "\r\n" in text else self.assertNotIn("\r", got)

    def test_twice_is_once(self):
        once = truck_win.add(udr_text())
        self.assertEqual(truck_win.add(once), once)

    def test_text_without_a_last_line_break(self):
        got = truck_win.add("Object X\nEnd")
        self.assertIn("End\n", got)
        self.assertTrue(got.startswith("Object X\nEnd\n"))

    def test_no_map_ini(self):
        self.assertIn("KindOf = -MP_COUNT_FOR_VICTORY", truck_win.add(None))

    def test_another_change_to_the_helper_is_refused(self):
        with self.assertRaises(truck_win.TruckWinMismatch):
            truck_win.add("Object AmericaCommandTruckStructure\n  KindOf = VEHICLE\nEnd\n")


class PlayAsTest(unittest.TestCase):
    def test_a_rebuilt_usa07_copy_gets_the_block(self):
        with tempfile.TemporaryDirectory() as maps:
            src = os.path.join(maps, UDR)
            shutil.copytree(mapcopy.source_folder(play_as.MAPS_DIR, UDR), src)
            path, udr = mapcopy.map_ini_path(src), udr_text()
            with open(path, "w", encoding="latin-1", newline="") as f:
                f.write(udr)
            gen = build_play_as_armor.ARMOR
            dst = play_as.build(gen, maps, UDR, gen.copy_name(UDR), lend_lease.load_chaos())
            self.assertEqual(mapcopy.read_map_ini(dst), truck_win.add(udr))
            self.assertEqual(mapcopy.read_map_ini(src), udr)


class InstallTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.maps = os.path.join(tmp.name, "Maps")
        self.udr = udr_text()
        for name in (UDR, "USA07 Chaos Armor", "USA01 Chaos Armor"):
            os.makedirs(os.path.join(self.maps, name))
            for fn, data in (("map.ini", self.udr), (name + ".map", "map bytes")):
                with open(os.path.join(self.maps, name, fn), "w", encoding="latin-1", newline="") as f:
                    f.write(data)

    def ini(self, name):
        return mapcopy.read_map_ini(os.path.join(self.maps, name))

    def test_changes_usa07_only_and_keeps_a_backup(self):
        done = build_usa07_win.install(self.maps, "backup")
        self.assertEqual(sorted(done), ["USA07 Chaos Armor", UDR])
        for name in done:
            self.assertEqual(self.ini(name), truck_win.add(self.udr))
            self.assertEqual(mapcopy.read_map_ini(os.path.join(os.path.dirname(self.maps), "backup", name)), self.udr)
            with open(os.path.join(self.maps, name, name + ".map"), encoding="latin-1") as f:
                self.assertEqual(f.read(), "map bytes")
        self.assertEqual(self.ini("USA01 Chaos Armor"), self.udr)

    def test_second_run_changes_nothing_and_keeps_the_first_backup(self):
        build_usa07_win.install(self.maps, "backup")
        self.assertEqual(build_usa07_win.install(self.maps, "backup"), [])
        self.assertEqual(mapcopy.read_map_ini(os.path.join(os.path.dirname(self.maps), "backup", UDR)), self.udr)


if __name__ == "__main__":
    unittest.main()
