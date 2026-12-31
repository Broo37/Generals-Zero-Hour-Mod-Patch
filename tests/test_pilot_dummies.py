"""The per-map fix for the heroic helicopters' 100 hidden pilot blockers (tools/pilot_dummies.py), checked against
Chaos's own files and udr's GLA07."""
import os
import re
import shutil
import tempfile
import unittest

import build_lend_lease_fix as lend_lease
import build_pilot_dummies as build
from tools import bigfile, mapcopy, mapfile, pilot_dummies, play_as

GLA07 = "GLA07 Chaos Stealth Ver2"


def chaos_inis():
    """{archive path in lower case: text} of every Chaos INI; the first archive that has a path wins, as in the game."""
    folder, out = lend_lease.CHAOS_DIR, {}
    for arc in sorted(f for f in os.listdir(folder) if f.lower().endswith(".gib")):
        path = os.path.join(folder, arc)
        for e in bigfile.read_entries(path):
            n = e if isinstance(e, str) else e[0]
            if n.lower().endswith(".ini") and n.lower() not in out:
                out[n.lower()] = bigfile.read_file(path, n).decode("latin-1")
    return out


def objects(inis):
    """{object name: its text without comments} for every Object in Chaos's object files."""
    out = {}
    for name, text in inis.items():
        if "\\object\\" in name:
            for m in re.finditer(r"(?ms)^Object[ \t]+(\S+)(.*?)(?=^Object[ \t]+\S|^ChildObject[ \t]+\S|\Z)", text):
                out.setdefault(m.group(1), re.sub(r";.*", "", m.group(2)))
    return out


def gla07():
    src = mapcopy.source_folder(play_as.MAPS_DIR, GLA07)
    with open(os.path.join(src, GLA07 + ".map"), "rb") as f:
        return mapfile.decompress_map(f.read())


@unittest.skipUnless(os.path.isdir(lend_lease.CHAOS_DIR), "Chaos is not installed")
class ChaosTest(unittest.TestCase):
    """What the fix relies on in Chaos's files."""

    @classmethod
    def setUpClass(cls):
        cls.inis = chaos_inis()
        cls.objects = objects(cls.inis)

    def modules_running_the_list(self):
        found = {}
        for name, body in self.objects.items():
            for m in re.finditer(r"(?ms)Behavior\s*=\s*(\w+)\s+(\S+)(.*?)^\s{2}End", body):
                if re.search(r"\b%s\b" % pilot_dummies.OCL, m.group(3)):
                    trig = re.search(r"TriggeredBy\s*=\s*(\S+)", m.group(3))
                    found.setdefault(name, []).append((m.group(1), m.group(2), trig.group(1)))
        return found

    def test_the_list_puts_99_blockers_inside_the_helicopter(self):
        text = self.inis[r"data\ini\objectcreationlist.ini"]
        m = re.search(r"(?ms)^ObjectCreationList[ \t]+%s\b(.*?)^End" % pilot_dummies.OCL, text)
        body = re.sub(r";.*", "", m.group(1))
        self.assertRegex(body, r"ObjectNames\s*=\s*%s\b" % pilot_dummies.DUMMY)
        self.assertEqual(re.findall(r"Count\s*=\s*(\d+)", body), ["99"])
        self.assertRegex(body, r"ContainInsideSourceObject\s*=\s*Yes")

    def test_the_five_kinds_run_it_when_heroic_under_one_tag(self):
        heroic = {name: [(kind, tag) for kind, tag, trig in mods if trig == "Upgrade_Veterancy_HEROIC"]
                  for name, mods in self.modules_running_the_list().items()}
        self.assertEqual({n: m for n, m in heroic.items() if m},
                         {kind: [("ObjectCreationUpgrade", pilot_dummies.TAG)] for kind in pilot_dummies.KINDS})

    def test_the_tag_names_one_module_in_each_kind(self):
        for kind in pilot_dummies.KINDS:
            tags = re.findall(r"(?m)^\s*(?:Behavior|Draw|Body|ClientUpdate)\s*=\s*\w+\s+(\S+)", self.objects[kind])
            self.assertEqual(tags.count(pilot_dummies.TAG), 1, kind)


class AddTest(unittest.TestCase):
    def test_one_block_for_each_kind_at_the_end(self):
        text = "Object Thing\r\n  KindOf = -STRUCTURE\r\nEnd\r\n"
        got = pilot_dummies.add(text)
        self.assertTrue(got.startswith(text))
        lines = [ln.strip() for ln in got[len(text):].splitlines() if ln.strip() and not ln.strip().startswith(";")]
        want = []
        for kind in pilot_dummies.KINDS:
            want += [f"Object {kind}", f"RemoveModule {pilot_dummies.TAG}", "End"]
        self.assertEqual(lines, want)
        self.assertNotRegex(got, r"(?<!\r)\n")

    def test_a_map_without_map_ini_gets_only_the_block(self):
        got = pilot_dummies.add(None)
        self.assertEqual(got, pilot_dummies.block(""))
        self.assertNotIn("\r", got)

    def test_twice_is_once(self):
        once = pilot_dummies.add("; x\n")
        self.assertEqual(pilot_dummies.add(once), once)

    def test_a_map_ini_that_already_changes_a_kind_is_refused(self):
        for kind in pilot_dummies.KINDS:
            with self.assertRaises(pilot_dummies.PilotDummiesMismatch):
                pilot_dummies.add(f"object  {kind}\n  VisionRange = 1\nEnd\n")

    def test_another_object_with_a_longer_name_is_not_a_clash(self):
        text = "Object AmericaVehicleComancheWreck\n  VisionRange = 1\nEnd\n"
        self.assertTrue(pilot_dummies.add(text).startswith(text))


@unittest.skipUnless(os.path.isdir(mapcopy.source_folder(play_as.MAPS_DIR, GLA07)), f"{GLA07} is not installed")
class MapTest(unittest.TestCase):
    def test_gla07_places_ten_plain_comanches(self):
        buf = gla07()
        self.assertEqual(sum(p.template == "AmericaVehicleComanche" for p in mapfile.placed(buf)), 10)
        self.assertEqual(pilot_dummies.named(buf), {"AmericaVehicleComanche"})

    def test_a_kind_only_a_team_or_a_script_names_is_found(self):
        buf = gla07()
        teams = {d.get(f"teamUnitType{i}") for d in mapfile.teams(buf).values() for i in range(1, 8)}
        self.assertIn("AmericaVehicleComanche", teams)
        self.assertEqual(pilot_dummies.named(buf.replace(b"AmericaVehicleComanche", b"AmericaVehicleComanchX")), set())


class InstallTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.maps = os.path.join(self.tmp, "Maps")
        os.makedirs(self.maps)
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def put(self, name, kind, ini=None):
        """A folder with a stand-in .map that names `kind` (the scan is replaced below) and, if given, a map.ini."""
        os.makedirs(os.path.join(self.maps, name))
        with open(os.path.join(self.maps, name, name + ".map"), "wb") as f:
            f.write(kind.encode())
        if ini is not None:
            with open(os.path.join(self.maps, name, "map.ini"), "w", encoding="latin-1", newline="") as f:
                f.write(ini)

    def run_install(self):
        def named(path):
            with open(path, "rb") as f:
                return {f.read().decode()} - {""}
        return build.install(self.maps, backup="keep", named=named)

    def ini(self, name):
        return mapcopy.read_map_ini(os.path.join(self.maps, name))

    def test_only_maps_that_name_a_kind_change_and_old_files_are_kept(self):
        self.put("A", "AmericaVehicleComanche", "; a\r\n")
        self.put("B", "", "; b\n")
        self.put("C", "SupW_AmericaVehicleHeliTrain")
        done, skipped = self.run_install()
        self.assertEqual((done, skipped), (["A", "C"], []))
        self.assertEqual(self.ini("A"), pilot_dummies.add("; a\r\n"))
        self.assertEqual(self.ini("B"), "; b\n")
        self.assertEqual(self.ini("C"), pilot_dummies.block(""))
        with open(os.path.join(self.tmp, "keep", "A", "map.ini"), newline="", encoding="latin-1") as f:
            self.assertEqual(f.read(), "; a\r\n")
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "keep", "B")))
        with open(os.path.join(self.tmp, "keep", "C", build.NO_INI)) as f:
            self.assertIn("no map.ini", f.read())

    def test_a_second_run_changes_nothing(self):
        self.put("A", "AmericaVehicleComanche", "; a\n")
        self.run_install()
        self.assertEqual(self.run_install(), ([], []))

    def test_a_map_ini_that_changes_a_kind_is_left_alone_and_reported(self):
        self.put("A", "AmericaVehicleComanche", "Object AmericaVehicleComanche\n  VisionRange = 1\nEnd\n")
        self.put("D", "AmericaVehicleComanche")
        done, skipped = self.run_install()
        self.assertEqual((done, [name for name, _why in skipped]), (["D"], ["A"]))
        self.assertNotIn("RemoveModule", self.ini("A"))

    def test_folders_named_in_keep_out_are_left_alone(self):
        self.put("GLA04 Chaos Stealth Ver2 (PROBLEM)", "AmericaVehicleComanche")
        self.assertEqual(self.run_install(), ([], []))

    def test_only_asks_for_named_folders_when_given(self):
        self.put("A", "AmericaVehicleComanche")
        self.put("C", "AmericaVehicleComanche")
        done, _skipped = build.install(self.maps, backup="keep", only=["C"],
                                       named=lambda path: {"AmericaVehicleComanche"})
        self.assertEqual(done, ["C"])

class UndoTest(InstallTest):
    def test_undo_puts_the_old_files_back(self):
        self.put("A", "AmericaVehicleComanche", "; a\r\n")
        self.put("C", "SupW_AmericaVehicleHeliTrain")
        self.run_install()
        done, left = build.undo(self.maps, backup="keep")
        self.assertEqual((done, left), (["A", "C"], []))
        self.assertEqual(self.ini("A"), "; a\r\n")
        self.assertFalse(os.path.exists(os.path.join(self.maps, "C", "map.ini")))

    def test_undo_leaves_a_map_ini_that_changed_after_the_install(self):
        self.put("C", "SupW_AmericaVehicleHeliTrain")
        self.run_install()
        with open(os.path.join(self.maps, "C", "map.ini"), "a", encoding="latin-1", newline="") as f:
            f.write("; mine\n")
        done, left = build.undo(self.maps, backup="keep")
        self.assertEqual(done, [])
        self.assertEqual([name for name, _why in left], ["C"])
        self.assertIn("; mine", self.ini("C"))


if __name__ == "__main__":
    unittest.main()
