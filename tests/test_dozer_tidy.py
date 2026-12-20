import os
import re
import unittest

from tests.paths import CHAOS_INI_GIB, GAME_DIR, HAVE_CHAOS_INI
from tools import bigfile
from tools import cameo_names as cn
from tools import dozer_tidy as dt

CHAOS_DIR = os.path.dirname(CHAOS_INI_GIB)
COMMAND_SET_INI = "data\\ini\\commandset.ini"
NAMES = [name for _dozer, page1, page2 in dt.PAGES for name in (page1, page2)]
PAGE1 = [page1 for _dozer, page1, _page2 in dt.PAGES]
PAGE2 = [page2 for _dozer, _page1, page2 in dt.PAGES]
DISARM = "Command_DisarmMinesAtPosition"

OTHER = "CommandSet Other\r\n  1  = Command_Sell\r\nEnd\r\n"
OTHER_AFTER = "CommandSet OtherAfter\n  1  = Command_Stop\nEnd\n"


def _block(name, eol="\n", slots=None, end=True, extra=None):
    """One list in Chaos's format: header, slot lines, End; `extra` is a line put after the first slot line."""
    slots = dt.CHAOS_BEFORE[name] if slots is None else slots
    lines = [f"CommandSet {name}"] + [f"{s:>3}  = {b}" for s, b in sorted(slots.items())]
    if extra is not None:
        lines.insert(2, extra)
    if end:
        lines.append("End")
    return "".join(line + eol for line in lines)


def _text(blocks):
    """A CommandSet.ini text: an unrelated list, the given lists, another unrelated list."""
    return OTHER + "\r\n" + "".join(blocks) + "\n" + OTHER_AFTER


EOLS = {NAMES[0]: "\n", NAMES[1]: "\r\n", NAMES[2]: "\n", NAMES[3]: "\r\n"}


class TidyTextTests(unittest.TestCase):
    def test_tidy_rewrites_only_the_four_blocks(self):
        before = _text(_block(n, EOLS[n]) for n in NAMES)
        after = dt.tidy(before)
        self.assertEqual(after, _text(_block(n, EOLS[n], dt.LAYOUTS[n]) for n in NAMES))
        sets = cn.parse_ini([after])["CommandSet"]
        for name in NAMES:
            self.assertEqual({int(k): v for k, v in cn._fields(sets[name.lower()]["lines"])}, dt.LAYOUTS[name], name)
        self.assertTrue(after.startswith(OTHER + "\r\n") and after.endswith("\n" + OTHER_AFTER))
        for name in NAMES:
            self.assertIn(f"CommandSet {name}{EOLS[name]}", after)

    def test_slot_line_format(self):
        tao = NAMES[0]
        after = dt.tidy(_text(_block(n, EOLS[n]) for n in NAMES))
        self.assertIn("  1  = Nuke_Command_ConstructChinaPowerPlant\n", after)
        self.assertIn(" 13  = Command_ChinaSwitchToBaseDefenses\n", after)
        # Chaos's Tao page 1 mixes line ends: the first slot line's end is used for every new line; header and End
        # keep their own
        mixed = _block(tao, "\r\n").replace(f"CommandSet {tao}\r\n", f"CommandSet {tao}\n") \
                                   .replace("Nuke_Command_ConstructChinaPowerPlant\r\n",
                                            "Nuke_Command_ConstructChinaPowerPlant\n")
        after = dt.tidy(_text([mixed] + [_block(n, EOLS[n]) for n in NAMES[1:]]))
        block = after[after.index(f"CommandSet {tao}\n"):after.index(f"CommandSet {NAMES[1]}")]
        self.assertEqual(block, f"CommandSet {tao}\n" + "".join(f"{s:>3}  = {b}\n" for s, b in
                                                               sorted(dt.LAYOUTS[tao].items())) + "End\r\n")
        crlf = dt.tidy(_text(_block(n, "\r\n") for n in NAMES))
        block = crlf[crlf.index(f"CommandSet {tao}\r\n"):crlf.index(f"CommandSet {NAMES[1]}")]
        self.assertEqual(block.count("\r\n"), block.count("\n"))
        self.assertEqual(block.count("\n"), len(dt.LAYOUTS[tao]) + 2)

    def test_refuses(self):
        good = {n: _block(n, EOLS[n]) for n in NAMES}
        last = NAMES[-1]
        changed = {**dt.CHAOS_BEFORE[NAMES[2]], 7: "Command_ConstructChinaGattlingCannon"}
        cases = {
            "a list missing": _text(good[n] for n in NAMES[1:]),
            "a list twice": _text([good[n] for n in NAMES] + [good[NAMES[0]]]),
            "a slot differs": _text(good[n] if n != NAMES[2] else _block(n, slots=changed) for n in NAMES),
            "a slot missing": _text(good[n] if n != NAMES[3] else
                                    _block(n, slots={k: v for k, v in dt.CHAOS_BEFORE[n].items() if k != 11})
                                    for n in NAMES),
            "no End": OTHER + "".join(good[n] for n in NAMES[:-1]) + _block(last, end=False),
            "a comment line": _text(good[n] if n != NAMES[1] else _block(n, extra="; note") for n in NAMES),
            "a blank line": _text(good[n] if n != NAMES[1] else _block(n, extra="") for n in NAMES),
            "a slot line with a comment": _text(good[n] if n != NAMES[0] else
                                                _block(n).replace("Barracks\n", "Barracks ; note\n") for n in NAMES),
        }
        for what, text in cases.items():
            with self.subTest(what), self.assertRaises(dt.TidyMismatch):
                dt.tidy(text)


class LayoutTableTests(unittest.TestCase):
    def test_pages(self):
        self.assertEqual(dt.PAGES, (("Nuke_ChinaVehicleDozer", "Nuke_ChinaDozerCommandSet",
                                     "Nuke_ChinaDozerCommandSet_Down"),
                                    ("ChinaVehicleDozer", "ChinaDozerCommandSet", "ChinaDozerCommandSet_Down")))
        self.assertEqual(sorted(dt.CHAOS_BEFORE), sorted(NAMES))
        self.assertEqual(sorted(dt.LAYOUTS), sorted(NAMES))
        self.assertEqual(dt.CHAOS_BEFORE["ChinaDozerCommandSet"][15], "Command_ConstructChinaFlameTowerScriptedOnly")
        self.assertEqual(dt.DROPPED_REACH, {"Nuke_ChinaDozerCommandSet": {"nuke_chinanukesite"}})

    def test_same_buttons(self):
        for _dozer, page1, page2 in dt.PAGES:
            old = {dt.SWAPS.get(b, b) for b in [*dt.CHAOS_BEFORE[page1].values(), *dt.CHAOS_BEFORE[page2].values()]}
            new = {*dt.LAYOUTS[page1].values(), *dt.LAYOUTS[page2].values()}
            self.assertEqual(new, old, page1)

    def test_layout_rules(self):
        for name in PAGE2:
            self.assertTrue(all(1 <= s <= 14 for s in dt.LAYOUTS[name]), name)
        for name in PAGE1:
            self.assertTrue(all(1 <= s <= 18 for s in dt.LAYOUTS[name]), name)
            self.assertNotIn(12, dt.LAYOUTS[name], name)          # the coming Heavy Weapons Plant's spot
        for name in NAMES:
            self.assertIn(dt.LAYOUTS[name][13], dt.SWAPS.values(), name)
            self.assertEqual(dt.LAYOUTS[name][14], DISARM, name)
        for name in PAGE1:
            self.assertEqual(dt.LAYOUTS[name][13], "Command_ChinaSwitchToBaseDefenses")
        for name in PAGE2:
            self.assertEqual(dt.LAYOUTS[name][13], "Command_ChinaSwitchToStructures")
        for name in NAMES:                                     # no button twice on one page
            self.assertEqual(len(set(dt.LAYOUTS[name].values())), len(dt.LAYOUTS[name]), name)

    def test_spec_layouts(self):
        # the spec's "The layout (approved)" tables, spot-checked where the plan and the spec pin a slot
        tao1, tao2, cn1, cn2 = (dt.LAYOUTS[n] for n in NAMES)
        self.assertEqual(tao1[8], "Nuke_Command_ConstructChinaNuclearResearchPlant")
        self.assertEqual(tao1[11], "Nuke_Command_ConstructChinaNuclearWarBunker")
        self.assertEqual([tao1[s] for s in (15, 16, 17, 18)],
                         ["Nuke_Command_ConstructChinaBunker", "Nuke_Command_ConstructChinaSpeakerTower",
                          "Nuke_Command_ConstructChinaGattlingCannon", "Nuke_Command_ConstructChinaGunBattery"])
        self.assertEqual(sorted(tao2), [1, 2, 3, 4, 5, 6, 7, 13, 14])
        self.assertEqual(cn1[11], "Command_ConstructChinaListeningPostTower")
        self.assertNotIn(8, cn1)
        self.assertEqual(cn1[18], "Command_ConstructChinaFlameTowerScriptedOnly")
        self.assertEqual(sorted(cn2), [1, 2, 3, 4, 5, 6, 7, 8, 13, 14])
        self.assertEqual(cn2[8], "Command_ConstructChinaMineDispenser")


def _outside(text):
    """The text's lines (line ends kept) without the slot lines of the four lists."""
    out, inside = [], False
    for line in text.splitlines(keepends=True):
        code = line.split(";")[0].strip()
        if code.split()[:1] == ["CommandSet"]:
            inside = code.split()[1:] in ([n] for n in NAMES)
        elif code.lower() == "end":
            inside = False
        elif inside and re.match(r"^\d+\s*=", code):
            continue
        out.append(line)
    return out


def _kind_of(chaos, obj):
    return (cn._first(chaos.ini["Object"], obj, "KindOf") or "").split()


def _button(chaos, name):
    return dict(cn._fields(chaos.ini["CommandButton"][name.lower()]["lines"]))


def _builds(chaos, name):
    """The object a DOZER_CONSTRUCT button builds, else None."""
    f = _button(chaos, name)
    return f.get("Object") if f.get("Command") == "DOZER_CONSTRUCT" else None


def _hotkeys(chaos, slots):
    """{letter: [buttons in slot order]} for the shown slots 1-14 (the letter after & in the button's text)."""
    out = {}
    for s in sorted(slots):
        if s > 14:
            continue
        label = _button(chaos, slots[s]).get("TextLabel", "")
        m = re.search(r"&(\w)", chaos.strings.get(label.lower(), ""))
        if m:
            out.setdefault(m.group(1).lower(), []).append(slots[s])
    return out


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos v49 not installed")
class ChaosTidyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)
        cls.raw = bigfile.read_file(*cls.chaos.ini_files[COMMAND_SET_INI]).decode("latin-1")
        cls.tidied = dt.tidy(cls.raw)

    def test_chaos_before_matches(self):
        sets = cn.parse_ini([self.raw])["CommandSet"]
        for name in NAMES:
            self.assertEqual({int(k): v for k, v in cn._fields(sets[name.lower()]["lines"])}, dt.CHAOS_BEFORE[name],
                             name)

    def test_tidy_real_text(self):
        old = cn.parse_ini([self.raw])["CommandSet"]
        new = cn.parse_ini([self.tidied])["CommandSet"]
        self.assertEqual(sorted(new), sorted(old))
        for name in NAMES:
            self.assertEqual({int(k): v for k, v in cn._fields(new[name.lower()]["lines"])}, dt.LAYOUTS[name], name)
        lowered = {n.lower() for n in NAMES}
        for name, block in old.items():
            if name not in lowered:
                self.assertEqual(new[name]["lines"], block["lines"], name)
        old_lines = sum(len(dt.CHAOS_BEFORE[n]) for n in NAMES)
        new_lines = sum(len(dt.LAYOUTS[n]) for n in NAMES)
        self.assertEqual(self.raw.count("\n") - old_lines + new_lines, self.tidied.count("\n"))
        self.assertEqual(_outside(self.tidied), _outside(self.raw))        # every other byte, line ends included

    def test_every_layout_button_exists(self):
        for name in NAMES:
            for button in dt.LAYOUTS[name].values():
                self.assertIn(button.lower(), self.chaos.ini["CommandButton"], f"{name}: {button}")

    def test_pages_split(self):
        for name in PAGE1:
            for s, button in dt.LAYOUTS[name].items():
                obj = _builds(self.chaos, button)
                if s <= 14 and obj and "FS_BASE_DEFENSE" in _kind_of(self.chaos, obj):
                    self.assertEqual((name, s, obj), ("ChinaDozerCommandSet", 11, "ChinaBuildingListeningPostTower"))
        for name in PAGE2:
            for button in dt.LAYOUTS[name].values():
                obj = _builds(self.chaos, button)
                if obj and obj != "ChinaMineDispenser":
                    self.assertIn("FS_BASE_DEFENSE", _kind_of(self.chaos, obj), f"{name}: {button} -> {obj}")

    def test_computer_reach(self):
        for name in PAGE1:
            before = dt.reach(self.chaos, dt.CHAOS_BEFORE[name])
            after = dt.reach(self.chaos, dt.LAYOUTS[name])
            self.assertEqual(after, before - dt.DROPPED_REACH.get(name, set()), name)
            self.assertEqual(before - after, dt.DROPPED_REACH.get(name, set()), name)
        self.assertEqual(dt.reach(self.chaos, dt.CHAOS_BEFORE["Nuke_ChinaDozerCommandSet"])
                         - dt.reach(self.chaos, dt.LAYOUTS["Nuke_ChinaDozerCommandSet"]), {"nuke_chinanukesite"})
        # plain China's computer keeps every defense it builds (its skirmish script list), Listening Post included
        self.assertTrue({"chinabuildinglisteningposttower", "chinabunker", "chinaspeakertower",
                         "chinagattlingcannon"} <= dt.reach(self.chaos, dt.LAYOUTS["ChinaDozerCommandSet"]))

    def test_reach_reads_only_build_buttons(self):
        self.assertEqual(dt.reach(self.chaos, {13: "Command_ChinaSwitchToBaseDefenses", 14: DISARM}), set())
        self.assertEqual(dt.reach(self.chaos, {1: "Command_ConstructChinaPowerPlant"}), {"chinapowerplant"})

    def test_hidden_slots_are_on_page_2(self):
        for _dozer, page1, page2 in dt.PAGES:
            shown = dt.reach(self.chaos, dt.LAYOUTS[page2])
            for s, button in dt.LAYOUTS[page1].items():
                if s > 14:
                    self.assertIn(_builds(self.chaos, button).lower(), shown, f"{page1} {s}: {button}")

    def test_switch_buttons_and_dozers(self):
        dt.check_chaos(self.chaos)
        for button, upgrade in dt.UPGRADES.items():
            self.assertEqual(_button(self.chaos, button).get("Upgrade"), upgrade, button)
        self.assertEqual(dt.UPGRADES, {"Command_ChinaSwitchToBaseDefenses": "Upgrade_GLAWorkerFakeCommandSet",
                                       "Command_ChinaSwitchToStructures": "Upgrade_GLAWorkerRealCommandSet"})
        self.assertEqual(dt.SWAPS, {"Command_ChinaButtonCommandSetOneDown": "Command_ChinaSwitchToBaseDefenses",
                                    "Command_ChinaButtonCommandSetOneUp": "Command_ChinaSwitchToStructures"})

    def test_check_chaos_refuses(self):
        chaos = _Fake(self.chaos)
        chaos.ini["CommandButton"]["command_chinaswitchtobasedefenses"] = {
            "name": "Command_ChinaSwitchToBaseDefenses", "parent": None,
            "lines": ["  Command = OBJECT_UPGRADE", "  Upgrade = Upgrade_GLAWorkerRealCommandSet"]}
        with self.assertRaises(dt.TidyMismatch):
            dt.check_chaos(chaos)
        chaos = _Fake(self.chaos)
        dozer = dict(chaos.ini["Object"]["nuke_chinavehicledozer"])
        dozer["lines"] = [line.replace("CommandSet = Nuke_ChinaDozerCommandSet_Down", "CommandSet = X")
                          for line in dozer["lines"]]
        chaos.ini["Object"]["nuke_chinavehicledozer"] = dozer
        with self.assertRaises(dt.TidyMismatch):
            dt.check_chaos(chaos)
        chaos = _Fake(self.chaos)
        del chaos.ini["CommandButton"]["tank_command_constructchinabunker"]
        with self.assertRaises(dt.TidyMismatch):
            dt.check_chaos(chaos)
        chaos = _Fake(self.chaos)                   # page 2 no longer offers what page 1's hidden slot 18 builds
        chaos.ini["CommandButton"]["command_constructchinaflametower"] = {
            "name": "Command_ConstructChinaFlameTower", "parent": None,
            "lines": ["  Command = DOZER_CONSTRUCT", "  Object = ChinaFlameTowerSomethingElse"]}
        with self.assertRaises(dt.TidyMismatch):
            dt.check_chaos(chaos)
        chaos = _Fake(self.chaos)                   # a page-1 hidden defense that now builds something else
        chaos.ini["CommandButton"]["nuke_command_constructchinagattlingcannon"] = {
            "name": "Nuke_Command_ConstructChinaGattlingCannon", "parent": None,
            "lines": ["  Command = DOZER_CONSTRUCT", "  Object = Nuke_ChinaNukeSite"]}
        with self.assertRaises(dt.TidyMismatch):
            dt.check_chaos(chaos)

    def test_hotkeys(self):
        want = {"Nuke_ChinaDozerCommandSet": {"n": "Nuke_Command_ConstructChinaNuclearResearchPlant"},
                "Nuke_ChinaDozerCommandSet_Down": {"k": "Nuke_Command_ConstructChinaBunker",
                                                   "t": "Nuke_Command_ConstructChinaSpeakerTower",
                                                   "l": "Command_ConstructChinaListeningPostTower"},
                "ChinaDozerCommandSet": {"l": "Command_ConstructChinaListeningPostTower"},
                "ChinaDozerCommandSet_Down": {"k": "Command_ConstructChinaBunker",
                                              "n": "Command_ConstructChinaMineDispenser",
                                              "l": "Command_ConstructChinaListeningPostTower"}}
        for name in NAMES:
            keys = _hotkeys(self.chaos, dt.LAYOUTS[name])
            shared = {k: v[0] for k, v in keys.items() if len(v) > 1}      # first in slot order keeps the key
            self.assertEqual(shared, want[name], name)
        for name in PAGE1:
            self.assertNotIn("v", _hotkeys(self.chaos, dt.LAYOUTS[name]), name)   # the plant's Hea&vy


class _Fake:
    """A copy of the reader with its own top-level INI dicts, to change one block."""

    def __init__(self, chaos):
        self.__dict__.update(chaos.__dict__)
        self.ini = {k: dict(v) for k, v in chaos.ini.items()}


if __name__ == "__main__":
    unittest.main()
