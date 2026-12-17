"""tools/map_diff.py: what changed between two maps, section by section (the udr diff, 2026-12-15)."""
import os
import re
import unittest

from tools import map_diff, mapcopy, mapfile

DATA = os.path.join(os.path.expanduser("~"), "Documents", "Command and Conquer Generals Zero Hour Data")
MAPS = os.path.join(DATA, "Maps")
MD = os.path.join(DATA, "Maps_backup_2026-12-15_md_pack")
HAVE_MAPS = (os.path.isdir(mapcopy.source_folder(MAPS, "China01 Chaos Tank"))
             and os.path.isdir(os.path.join(MD, "MD_CHI01")))


def load_buf(maps, name):
    """The folder's map, decompressed: <name>.map, else its only .map; skips the test when the folder is missing."""
    folder = mapcopy.source_folder(maps, name)
    if not os.path.isdir(folder):
        raise unittest.SkipTest(f"no map folder {name!r} in the user's folders")
    files = [f for f in os.listdir(folder) if f.lower().endswith(".map")]
    own = [f for f in files if f[:-4].lower() == name.lower()]
    with open(os.path.join(folder, (own or files)[0]), "rb") as f:
        return mapfile.decompress_map(f.read())


def dump_folder(maps, name):
    return map_diff.dump(load_buf(maps, name), mapcopy.read_map_ini(mapcopy.source_folder(maps, name)))


def named(keys, name):
    """The keys whose script name (after the side and group) is `name`, repeats (" #2") included."""
    return [k for k in keys if re.sub(r" #\d+$", "", k).rsplit("/", 1)[-1].split(": ", 1)[-1] == name]


A = {"sides": {"Player": ["faction=FactionChinaChooseAGeneral", "human=True"]},
     "scripts": {"Player: Intro": ["flags x", "THEN A()"], "Player: Gone": ["flags x"]}}
B = {"sides": {"Player": ["faction=FactionChinaTankGeneral", "human=True"]},
     "scripts": {"Player: Intro": ["flags x", "THEN A()", "THEN B()"], "Player: TechSetup C": ["flags x"]}}


class CompareTest(unittest.TestCase):
    def test_added_removed_changed(self):
        c = map_diff.compare(A, B)
        self.assertEqual(c["scripts"].added, ["Player: TechSetup C"])
        self.assertEqual(c["scripts"].removed, ["Player: Gone"])
        self.assertEqual(list(c["scripts"].changed), ["Player: Intro"])
        self.assertEqual(list(c["sides"].changed), ["Player"])
        self.assertEqual(set(c), set(map_diff.SECTIONS))  # every section present, empty ones too

    def test_same_dump_has_no_changes(self):
        c = map_diff.compare(B, B)
        self.assertFalse(any(x.added or x.removed or x.changed for x in c.values()))


class ReportTest(unittest.TestCase):
    def test_report_shows_only_changed_lines(self):
        r = map_diff.report(map_diff.compare(A, B), "MD_CHI01", "China01 Chaos Tank")
        self.assertIn("# China01 Chaos Tank vs MD_CHI01", r)
        self.assertIn("FactionChinaChooseAGeneral", r)
        self.assertIn("FactionChinaTankGeneral", r)
        self.assertIn("THEN B()", r)
        self.assertNotIn("THEN A()", r)  # an unchanged line of a changed script is not repeated
        self.assertIn("TechSetup C", r.split("##")[0])  # the summary names the added scripts

    def test_report_keeps_odd_characters(self):  # Review Focus 4
        odd = {"scripts": {"P: !fuck em ! | *x* #1 é": ["flags"]}, "map_ini": {"map.ini": ["; café | *"]}}
        r = map_diff.report(map_diff.compare({}, odd), "a", "b")
        self.assertIn("!fuck em ! | *x* #1 é", r)
        self.assertIn("; café | *", r)

    def test_changed_lines_starting_with_dashes_stay(self):  # only the ---/+++ header and @@ lines are dropped
        c = map_diff.compare({"map_ini": {"map.ini": ["--x", "keep"]}}, {"map_ini": {"map.ini": ["++y", "keep"]}})
        r = map_diff.report(c, "a", "b")
        self.assertIn("---x", r)
        self.assertIn("+++y", r)

    def test_map_ini_hunks_say_where_they_are(self):  # final review #4
        old = ["AIData", "TeamSeconds = 60", "SideInfo America", "ResourceGatherersEasy = 1", "End", "End"]
        new = ["AIData", "TeamSeconds = 30", "SideInfo America", "ResourceGatherersEasy = 6", "End", "End"]
        r = map_diff.report(map_diff.compare({"map_ini": {"map.ini": old}}, {"map_ini": {"map.ini": new}}), "a", "b")
        lines = r.splitlines()
        first, second = lines.index("-TeamSeconds = 60"), lines.index("-ResourceGatherersEasy = 1")
        self.assertEqual(lines[first - 1], "@@ near: AIData")
        self.assertEqual(lines[second - 1], "@@ near: AIData > SideInfo America")


class PairingTest(unittest.TestCase):  # final review #3
    def test_same_named_items_pair_by_content(self):
        a = {"scripts": {"P: X": ["a", "b", "c"]}}
        b = {"scripts": {"P: X": ["z"], "P: X #2": ["a", "b"]}}  # a new X put in front of the old one
        c = map_diff.compare(a, b)
        self.assertEqual(c["scripts"].added, ["P: X"])
        self.assertEqual(c["scripts"].changed, {"P: X #2": (["a", "b", "c"], ["a", "b"])})
        self.assertEqual(c["scripts"].removed, [])

    def test_identical_twins_are_not_changes(self):
        a = {"objects": {"@(1.0, 2.0)": ["Tree"], "@(1.0, 2.0) #2": ["Rock"]}}
        b = {"objects": {"@(1.0, 2.0)": ["Rock"], "@(1.0, 2.0) #2": ["Tree"]}}
        c = map_diff.compare(a, b)
        self.assertFalse(c["objects"].added or c["objects"].removed or c["objects"].changed)


@unittest.skipUnless(HAVE_MAPS, "udr's China01 or the MD_ backup not in the user's folders")
class DumpTest(unittest.TestCase):
    def test_map_against_itself_is_empty(self):
        d = dump_folder(MAPS, "China01 Chaos Tank")
        self.assertEqual(set(d), set(map_diff.SECTIONS))
        c = map_diff.compare(d, d)
        self.assertFalse(any(x.added or x.removed or x.changed for x in c.values()))

    def test_china01_against_its_base(self):
        c = map_diff.compare(dump_folder(MD, "MD_CHI01"), dump_folder(MAPS, "China01 Chaos Tank"))
        self.assertEqual(c["scripts"].added, ["(neutral): MapInit/TechSetup C"])
        self.assertEqual(c["scripts"].removed, [])
        old, new = c["sides"].changed["Player"]
        self.assertIn("faction=FactionChinaChooseAGeneral", old)
        self.assertIn("faction=FactionChinaTankGeneral", new)

    def test_every_script_gets_a_key(self):  # Review Focus 1
        buf = load_buf(MAPS, "GLA12 Chaos Stealth Ver2")
        self.assertEqual(len(map_diff.dump(buf, None)["scripts"]), len(mapfile.iter_scripts(buf)))

    def test_no_map_ini_is_an_empty_section(self):  # Review Focus 2
        self.assertEqual(dump_folder(MD, "MD_CHI05 Reborn")["map_ini"], {})
        c = map_diff.compare(dump_folder(MD, "MD_CHI05 Reborn"), dump_folder(MD, "MD_CHI05"))
        self.assertEqual(c["map_ini"].added, ["map.ini"])


@unittest.skipUnless(HAVE_MAPS, "udr's maps or the MD_ backup not in the user's folders")
class FieldsTest(unittest.TestCase):  # final review #1, #2, #3, #5: what udr changes must reach the report
    def test_team_sizes_are_compared(self):
        c = map_diff.compare(dump_folder(MD, "MD_CHI02"),
                             dump_folder(MAPS, "China 02 Chaos Artillery General - Fully Unlocked EASY"))
        old, new = c["teams"].changed["Terror_Atkd Con_Right Terror"]
        self.assertTrue({ln for ln in old if ln.startswith("teamUnitMaxCount")}
                        ^ {ln for ln in new if ln.startswith("teamUnitMaxCount")})

    def test_object_veterancy_is_compared(self):
        c = map_diff.compare(dump_folder(MD, "MD_CHI01"),
                             dump_folder(MAPS, "China 01 Chaos Artility General - Fully Unlocked"))
        keys = [k for k in c["objects"].changed if k.startswith("Cave1Tech@")]
        self.assertEqual(len(keys), 1)
        self.assertIn("objectVeterancy=3", c["objects"].changed[keys[0]][1])

    def test_build_list_rebuilds_are_compared(self):
        c = map_diff.compare(dump_folder(MD, "MD_CHI03"),
                             dump_folder(MAPS, "China 03 Chaos Artillery General - Fully Unlocked"))
        pairs = [v for k, v in c["build_lists"].changed.items() if k.startswith("GLAMainForce@")]
        self.assertTrue(any("rebuilds=0" in old and "rebuilds=5" in new for old, new in pairs))

    def test_waypoints_are_keyed_by_name(self):
        c = map_diff.compare(dump_folder(MD, "MD_CHI01"),
                             dump_folder(MAPS, "China 01 Chaos Artility General - Fully Unlocked"))
        self.assertTrue([k for k in c["objects"].added if k.startswith("!fuck you vrig@")])

    def test_same_named_scripts_pair_by_content(self):
        c = map_diff.compare(dump_folder(MD, "MD_CHI05"), dump_folder(MAPS, "China 05 Chaos Artillery General"))
        self.assertEqual(len(named(c["scripts"].added, "mission obj C")), 1)
        (key,) = named(c["scripts"].changed, "mission obj C")
        old, new = c["scripts"].changed[key]
        self.assertTrue(set(new) <= set(old))
        self.assertTrue(all("MAP_REVEAL_AT_WAYPOINT" in ln for ln in set(old) - set(new)))

    def test_trigger_areas_are_compared(self):
        c = map_diff.compare(dump_folder(MD, "MD_CHI08"), dump_folder(MAPS, "China 08 Chaos Artillery General"))
        self.assertEqual(sorted(c["areas"].added), ["!area 51", "!area final"])  # added keys keep file order
        c = map_diff.compare(dump_folder(MD, "MD_CHI07"), dump_folder(MAPS, "China 07 Chaos Artillery General"))
        self.assertIn("GLA Main Base", c["areas"].changed)

    def test_waypoint_links_by_name(self):
        buf = load_buf(MAPS, "China01 Chaos Tank")
        paths = map_diff.dump(buf, None)["paths"]
        names = set(mapfile.waypoints(buf))
        self.assertTrue(paths and set(paths) <= names)
        self.assertEqual(sum(len(v) for v in paths.values()), 47)  # the map's WaypointsList holds 47 links
        self.assertTrue(all(ln.startswith("-> ") and ln[3:] in names for v in paths.values() for ln in v))


if __name__ == "__main__":
    unittest.main()
