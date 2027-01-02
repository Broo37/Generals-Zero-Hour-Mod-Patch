"""The user's own keys (tools/chaos_desk_keys.py) and the button menus (tools/chaos_desk_menus.py), on temp folders."""
import os
import tempfile
import unittest

from tools import bigfile, chaos_desk as cd, chaos_desk_keys as ck, chaos_desk_menus as cm

LIST = [("map", "SCATTER", "KEY_X", "NONE", "DOWN", "GAME", "CONTROL", "Scatter"),
        ("map", "STOP", "KEY_S", "NONE", "DOWN", "GAME", "CONTROL", "Stop"),
        ("map", "SELECT_ALL", "KEY_Q", "NONE", "DOWN", "GAME", "SELECTION", "Select All"),
        ("map", "SELECT_HERO", "KEY_NONE", "NONE", "DOWN", "GAME", "SELECTION", ""),
        ("map", "SELECT_TEAM1", "KEY_1", "NONE", "DOWN", "GAME", "TEAM", "Select Team 1"),
        ("map", "SELECT_TEAM2", "KEY_2", "NONE", "DOWN", "GAME", "TEAM", "Select Team 2"),
        ("map", "OPTIONS", "KEY_ESC", "NONE", "DOWN", "GAME", "INTERFACE", "Options"),
        ("map", "BEGIN_WAYPOINTS", "KEY_NONE", "ALT", "DOWN", "GAME", "MISC", ""),
        ("map", "END_WAYPOINTS", "KEY_NONE", "ALT", "UP", "GAME", "MISC", ""),
        ("map", "BEGIN_CAMERA_ZOOM_IN", "KEY_KP8", "NONE", "DOWN", "GAME", "MISC", ""),
        ("map", "END_CAMERA_ZOOM_IN", "KEY_KP8", "NONE", "UP", "GAME", "MISC", ""),
        ("map", "TOGGLE_PAUSE", "KEY_P", "NONE", "DOWN", "OBSERVER", "MISC", ""),
        ("map", "SELECT_NEXT_IDLE_WORKER", "KEY_I", "SHIFT_CTRL", "DOWN", "GAME", "SELECTION", "Next Idle Worker"),
        ("map", "TOGGLE_GAME_HUD", "KEY_F10", "NONE", "DOWN", "GAME OBSERVER", "MISC", ""),
        ("general", "GXGuardCloseKey", "KEY_G", "CTRL", "DOWN", "GAME", "-", "Guard Close"),
        ("general", "GXLoadUpKey", "KEY_V", "CTRL", "DOWN", "GAME", "-", "Load up"),
        ("general", "GXStrikePlanKey", "KEY_K", "NONE", "DOWN", "GAME", "-", "Strike plan"),
        ("general", "GXRebuildKey", "KEY_R", "CTRL", "DOWN", "GAME", "-", "Rebuild what I lost"),
        ("general", "GXQuickSaveKey", "KEY_S", "CTRL", "DOWN", "GAME", "-", "Quick save"),
        ("general", "GXFriendsKey", "KEY_F5", "NONE", "DOWN", "GAME", "-", "Friends list"),
        ("ours", "RingsHoldKey", "KEY_CAPSLOCK", "NONE", "DOWN", "GAME", "-", "Range rings")]

LAUNCHER = ("; written by the launcher\r\nCommandMap TOGGLE_GAME_HUD\r\n  Key = KEY_F10\r\n  Transition = DOWN\r\n"
            "  Modifiers = NONE\r\n  UseableIn = GAME OBSERVER\r\n  Category = MISC\r\nEnd\r\n")
HOT = "; hotkeys\r\nShowHotKeyIndicators = yes\r\nCommand_Old = q\r\n"


def key(k, mods="NONE"):
    return {"key": "KEY_" + k, "mods": mods}


class KeyCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.user, self.rundir = os.path.join(self.tmp.name, "user"), os.path.join(self.tmp.name, "run")
        os.makedirs(self.user)
        os.makedirs(self.rundir)
        self.exe([r[1] for r in LIST])
        self.write_list(LIST)
        self.put(cd.USER_KEYS, LAUNCHER)
        self.put(cd.KEYS_FILE, HOT)
        self.store = ck.clean_store(None)

    def tearDown(self):
        self.tmp.cleanup()

    def exe(self, names):
        with open(os.path.join(self.rundir, cd.EXE), "wb") as f:
            f.write(b"MZ GXKeyList.txt\0" + b"".join(n.encode() + b"\0" for n in names))

    def put(self, file, text):
        with open(os.path.join(self.user, file), "w", encoding="latin-1", newline="") as f:
            f.write(text)

    def text(self, file):
        with open(os.path.join(self.user, file), encoding="latin-1", newline="") as f:
            return f.read()

    def write_list(self, rows):
        self.put(cd.KEYS_LIST, "# GXKeyList 1\n# mod=\n" + "".join("\t".join(r + ("",)) + "\n" for r in rows))

    def save(self, keys=None, buttons=None, **kw):
        self.store = ck.save(self.user, self.store, {"keys": keys or {}, "buttons": buttons or {}}, self.rundir,
                             running=lambda: False, **kw)
        return self.store

    def refused(self, words, keys=None, buttons=None, **kw):
        before = self.text(cd.USER_KEYS), self.text(cd.KEYS_FILE)
        with self.assertRaises(cd.DeskError) as e:
            self.save(keys, buttons, **kw)
        self.assertIn(words, str(e.exception))
        self.assertEqual(before, (self.text(cd.USER_KEYS), self.text(cd.KEYS_FILE)))

    def try_key(self, i, k, mods="NONE", edits=None):
        return ck.try_key(self.user, self.store, {"keys": edits or {}, "buttons": {}}, i, k if k.startswith("KEY_") else "KEY_" + k, mods)

    def page(self):
        return ck.page(self.user, cd.ZERO_HOUR, self.store, self.rundir)

    def row(self, i):
        return next(r for s in self.page()["sections"] for r in s["rows"] if r["id"] == i)


class SaveTests(KeyCase):
    def test_a_moved_key_goes_to_the_end_and_the_launchers_lines_stay(self):
        self.save({"SCATTER": key("D", "CTRL")})
        text = self.text(cd.USER_KEYS)
        self.assertTrue(text.startswith(LAUNCHER))
        self.assertEqual(text[len(LAUNCHER):].split("\r\n"),
                         [ck.BEGIN, "CommandMap SCATTER", "  Key = KEY_D", "  Modifiers = CTRL", "End", ck.END, ""])
        self.assertEqual(self.text(cd.KEYS_FILE), HOT)          # nothing for that file: not touched

    def test_added_keys_and_the_idle_worker_go_to_the_other_file(self):
        self.save({"GXGuardCloseKey": key("B", "ALT"), "SELECT_NEXT_IDLE_WORKER": key("W", "CTRL")})
        self.assertEqual(self.text(cd.USER_KEYS), LAUNCHER)
        lines = cd._hud_lines(self.user, cd.KEYS_FILE)
        self.assertEqual((lines["gxguardclosekey"], lines["gxidleworkerkey"]), ("ALT+KEY_B", "CTRL+KEY_W"))
        self.assertTrue(self.text(cd.KEYS_FILE).startswith(HOT))

    def test_a_hold_moves_both_its_halves(self):
        self.save({"BEGIN_CAMERA_ZOOM_IN": key("PGUP")})
        text = self.text(cd.USER_KEYS)
        for name in ("BEGIN_CAMERA_ZOOM_IN", "END_CAMERA_ZOOM_IN"):
            self.assertIn(f"CommandMap {name}\r\n  Key = KEY_PGUP\r\n", text)
        self.refused("one key without", {"BEGIN_CAMERA_ZOOM_IN": key("Z", "CTRL")})

    def test_back_to_normal_leaves_the_files_as_they_were(self):
        self.save({"SCATTER": key("D", "CTRL"), "GXLoadUpKey": key("L", "CTRL")}, {"Command_Tank": "d"})
        self.save({"SCATTER": None, "GXLoadUpKey": None}, {"Command_Tank": None})
        self.assertEqual((self.text(cd.USER_KEYS), self.text(cd.KEYS_FILE)), (LAUNCHER, HOT))
        self.assertEqual(self.store, {"on": True, "keys": {}, "buttons": {}})

    def test_a_second_save_does_not_grow_the_file(self):
        self.save({"SCATTER": key("D", "CTRL")})
        self.save({"STOP": key("Z")})
        self.assertEqual(self.text(cd.USER_KEYS).count(ck.BEGIN), 1)
        self.assertEqual(self.text(cd.USER_KEYS).count("CommandMap SCATTER"), 1)

    def test_no_files_yet(self):
        os.remove(os.path.join(self.user, cd.USER_KEYS))
        os.remove(os.path.join(self.user, cd.KEYS_FILE))
        self.save({"SCATTER": key("D", "CTRL")})
        self.assertTrue(self.text(cd.USER_KEYS).startswith(ck.BEGIN))
        self.assertFalse(os.path.exists(os.path.join(self.user, cd.KEYS_FILE)))

    def test_only_with_the_game_closed(self):
        with self.assertRaises(cd.DeskError) as e:
            ck.save(self.user, self.store, {"keys": {"STOP": key("Z")}}, self.rundir, running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)

    def test_a_name_the_game_does_not_know_is_never_written(self):
        self.exe(["STOP", "MSG_META_SCATTER"])                  # only as part of a longer name
        self.refused("cannot change", {"SCATTER": key("D", "CTRL")})
        self.exe([r[1] for r in LIST])
        self.save({"SCATTER": key("D", "CTRL")})
        self.exe(["STOP"])                                       # another build was staged since
        self.assertTrue(ck.ensure(self.user, self.store, self.rundir))
        self.assertNotIn("SCATTER", self.text(cd.USER_KEYS))

    def test_two_actions_on_one_key_are_refused(self):
        self.refused("both on S", {"SCATTER": key("S")})
        self.save({"SCATTER": key("S"), "STOP": key("X")})       # a swap in one go
        self.assertEqual((self.row("SCATTER")["keys"], self.row("STOP")["keys"]), (["S"], ["X"]))

    def test_a_key_only_an_observer_has_is_free(self):
        self.save({"SCATTER": key("P")})

    def test_what_cannot_be_changed(self):
        self.refused("stay together", {"SELECT_TEAM1": key("Z")})
        self.refused("cannot be moved", {"BEGIN_WAYPOINTS": key("Z")})
        self.refused("built into", {"RingsHoldKey": key("Z", "CTRL")})
        self.refused("Esc", {"OPTIONS": key("Z")})
        self.refused("does not know", {"NOTHING": key("Z")})
        self.refused("cannot use", {"SCATTER": key("CAPSLOCK")})
        self.refused("cannot use", {"SCATTER": {"key": "KEY_D\nEnd", "mods": "NONE"}})
        self.refused("not a key", {"SCATTER": "KEY_D"})

    def test_letters(self):
        self.save({}, {"Command_Tank": "d", "Command_Sell": "none"})
        self.assertIn("Command_Tank = d\r\nCommand_Sell = none\r\n", self.text(cd.KEYS_FILE))
        self.refused("one letter", {}, {"Command_Tank": "dd"})
        self.refused("does not know", {}, {"Bad = x": "d"})
        self.refused("does not know", {}, {"Command_Other": "d"}, known={"Command_Tank"})
        self.assertEqual(ck.own_letters(self.user), {"command_old": "q"})      # not ours, not the settings lines


class SwitchTests(KeyCase):
    def test_off_puts_the_normal_keys_back_and_on_brings_them_again(self):
        self.save({"SCATTER": key("D", "CTRL")}, {"Command_Tank": "d"})
        saved = self.text(cd.USER_KEYS), self.text(cd.KEYS_FILE)
        self.store = ck.switch(self.user, self.store, False, self.rundir, running=lambda: False)
        self.assertEqual((self.text(cd.USER_KEYS), self.text(cd.KEYS_FILE)), (LAUNCHER, HOT))
        self.assertEqual((self.row("SCATTER")["keys"], self.page()["changes"], self.page()["on"]), (["X"], 2, False))
        self.store = ck.switch(self.user, self.store, True, self.rundir, running=lambda: False)
        self.assertEqual((self.text(cd.USER_KEYS), self.text(cd.KEYS_FILE)), saved)

    def test_saving_while_off_switches_on_and_checks_the_old_changes_too(self):
        self.save({"SCATTER": key("Z")})
        self.store = ck.switch(self.user, self.store, False, self.rundir, running=lambda: False)
        self.refused("both on Z", {"STOP": key("Z")})
        self.save({"STOP": key("C")})
        self.assertTrue(self.store["on"])
        self.assertEqual(self.row("SCATTER")["keys"], ["Z"])

    def test_play_puts_back_what_another_program_dropped(self):
        self.save({"SCATTER": key("D", "CTRL")})
        self.put(cd.USER_KEYS, LAUNCHER)                         # the launcher wrote its file again
        self.assertTrue(ck.ensure(self.user, self.store, self.rundir))
        self.assertIn("CommandMap SCATTER", self.text(cd.USER_KEYS))
        self.assertFalse(ck.ensure(self.user, self.store, self.rundir))      # nothing to do: nothing written
        self.assertFalse(ck.ensure("", self.store, self.rundir))

    def test_a_broken_store_is_cleaned(self):
        bad = {"on": "yes", "keys": {"A B": {}, "STOP": {"key": "KEY_Z\nEnd", "mods": "NONE", "was_key": "KEY_S",
                                                         "was_mods": "NONE", "source": "map"}},
               "buttons": {"Command_A": "xx", "Command_B": "b", "C = d": "c"}}
        self.assertEqual(ck.clean_store(bad), {"on": True, "keys": {}, "buttons": {"Command_B": "b"}})
        self.save({"SCATTER": key("D", "CTRL")})
        self.assertEqual(ck.clean_store(self.store), self.store)


class CheckTests(KeyCase):
    def test_free_and_taken(self):
        self.assertEqual(self.try_key("SCATTER", "D", "CTRL"), {"caps": ["Ctrl", "D"]})
        got = self.try_key("SCATTER", "S")["clash"]
        self.assertEqual((got["id"], got["swap"], got["clear"]), ("STOP", True, True))

    def test_a_swap_the_game_would_not_take(self):
        got = self.try_key("SCATTER", "G", "CTRL")["clash"]      # Guard Close cannot go to a bare X
        self.assertEqual((got["id"], got["swap"], got["clear"]), ("GXGuardCloseKey", False, False))
        self.assertIn("Add Ctrl", got["why"])
        got = self.try_key("SCATTER", "1")["clash"]
        self.assertEqual((got["swap"], got["clear"]), (False, False))
        self.assertTrue(self.try_key("GXLoadUpKey", "G", "CTRL")["clash"]["swap"])

    def test_an_action_without_a_key_has_nothing_to_swap(self):
        got = self.try_key("SELECT_HERO", "S")["clash"]
        self.assertEqual((got["swap"], got["clear"]), (False, True))
        self.save({"SELECT_HERO": key("S"), "STOP": {"key": "KEY_NONE", "mods": "NONE"}})
        self.assertIn("CommandMap STOP\r\n  Key = KEY_NONE\r\n  Modifiers = NONE\r\n", self.text(cd.USER_KEYS))
        self.assertEqual([(f["id"], f["was"]) for f in self.page()["free"]], [("STOP", ["S"])])

    def test_the_unsaved_changes_count(self):
        self.assertEqual(self.try_key("STOP", "X", edits={"SCATTER": key("D", "CTRL")}), {"caps": ["X"]})
        self.assertEqual(self.try_key("STOP", "D", "CTRL", {"SCATTER": key("D", "CTRL")})["clash"]["id"], "SCATTER")

    def test_rules_of_the_added_keys(self):
        for i, k, mods, fine in (("GXGuardCloseKey", "Z", "NONE", False), ("GXStrikePlanKey", "HOME", "NONE", True),
                                 ("GXStrikePlanKey", "Z", "NONE", False), ("GXStrikePlanKey", "K", "NONE", True),
                                 ("GXRebuildKey", "R", "NONE", False), ("GXRebuildKey", "B", "CTRL", True),
                                 ("GXQuickSaveKey", "S", "NONE", False), ("GXQuickSaveKey", "F9", "CTRL", True),
                                 ("GXFriendsKey", "F9", "NONE", True), ("GXFriendsKey", "F9", "CTRL", False),
                                 ("SELECT_NEXT_IDLE_WORKER", "Z", "NONE", False),
                                 ("GXLoadUpKey", "NONE", "NONE", False), ("TOGGLE_PAUSE", "NONE", "NONE", False)):
            self.assertEqual("error" not in self.try_key(i, k, mods), fine, (i, k, mods))

    def test_keys_that_are_not_in_the_list_but_taken(self):
        for k, mods in (("UP", "NONE"), ("F4", "ALT"), ("O", "ALT"), ("P", "ALT")):
            self.assertIn("not free", self.try_key("SCATTER", k, mods)["error"])
        self.put(cd.KEYS_FILE, HOT + "GXPlayObjectivesKey = CTRL+KEY_M\r\n")
        self.assertNotIn("error", self.try_key("SCATTER", "O", "ALT"))
        self.assertIn("error", self.try_key("SCATTER", "M", "CTRL"))


class PageTests(KeyCase):
    def test_an_action_the_game_reads_from_no_file_is_fixed(self):
        """The engine has these two but its name table does not: in the file they would stop the game from starting."""
        self.write_list(LIST + [("map", "ALT_CAMERA_ROTATE_" + s, "KEY_KP" + n, "CTRL", "DOWN", "GAME", "MISC", "")
                                for s, n in (("LEFT", "4"), ("RIGHT", "6"))])
        rows = [r for s in ck.page(self.user, "", self.store, self.rundir)["sections"] for r in s["rows"]
                if r["name"].endswith("a step")]
        self.assertEqual([r["id"] for r in rows], ["", ""])
        self.assertTrue(all(r["fixed"] for r in rows))

    def test_a_row_knows_its_action_and_why_it_is_fixed(self):
        rows = [r for s in self.page()["sections"] for r in s["rows"]]
        self.assertEqual({r["name"] for r in rows if not r["id"]},
                         {"Select Team", "Options", "Set waypoints", "Range rings"})
        self.assertTrue(all(bool(r["fixed"]) != bool(r["id"]) for r in rows))
        free = self.page()["free"]
        self.assertEqual([(f["id"], f["name"], f["was"], f["chord"]) for f in free],
                         [("SELECT_HERO", "Select the hero", None, ["KEY_NONE", "NONE"])])
        self.assertLessEqual(set(rows[0]) - {"ids"}, set(free[0]))          # the page draws both with one function

    def test_a_saved_key_shows_before_the_game_has_read_it(self):
        self.save({"SCATTER": key("D", "CTRL"), "BEGIN_CAMERA_ZOOM_IN": key("PGUP")})
        r = self.row("SCATTER")
        self.assertEqual((r["keys"], r["was"], r["yours"], self.page()["waiting"]), (["Ctrl", "D"], ["X"], True, True))
        self.assertEqual(self.row("BEGIN_CAMERA_ZOOM_IN")["keys"], ["Page Up"])
        # the next start: the list has it, the normal key is still known
        self.write_list([(r[:2] + ("KEY_D", "CTRL") + r[4:]) if r[1] == "SCATTER" else
                         (r[:2] + ("KEY_PGUP", "NONE") + r[4:]) if "ZOOM_IN" in r[1] else r for r in LIST])
        self.assertEqual((self.row("SCATTER")["was"], self.page()["waiting"]), (["X"], False))
        # taken back, and the game not started since: X again, though the list still says Ctrl+D
        self.save({"SCATTER": None})
        self.assertEqual((self.row("SCATTER")["keys"], self.row("SCATTER")["yours"], self.page()["changes"]),
                         (["X"], False, 1))
        self.assertNotIn("SCATTER", self.text(cd.USER_KEYS))

    def test_an_added_key_the_game_left_out_still_has_its_row(self):
        self.save({"GXLoadUpKey": key("L", "CTRL")})
        self.write_list([r for r in LIST if r[1] != "GXLoadUpKey"])
        self.assertEqual((self.row("GXLoadUpKey")["name"], self.row("GXLoadUpKey")["keys"]), ("Load up", ["Ctrl", "L"]))

    def test_the_launchers_own_change_keeps_its_tag(self):
        self.assertTrue(self.row("TOGGLE_GAME_HUD")["yours"])
        self.assertFalse(self.row("SCATTER")["yours"])


BUTTONS = """
CommandButton Command_Plant
  Command = DOZER_CONSTRUCT
  Object = Tank_Plant ; the building
  TextLabel = CONTROLBAR:Plant
  ButtonImage = PlantPic
End
CommandButton Command_Defenses
  TextLabel = CONTROLBAR:Defenses
End
CommandButton Command_Mines
  TextLabel = CONTROLBAR:Mines
End
CommandButton Command_Sell
  TextLabel = CONTROLBAR:Sell
End
CommandButton Command_Hidden
  TextLabel = CONTROLBAR:Hidden
End
"""
SETS = """
CommandSet DozerSet
  1 = Command_Plant
  2 = Command_Defenses
  3 = Command_Mines
  14 = Command_Sell
  15 = Command_Hidden
End
CommandSet PlantSet
  1 = Command_Defenses
  2 = Command_Sell
End
"""
STRINGS = """
CONTROLBAR:Plant
"I&ndustrial Plant"
END
CONTROLBAR:Defenses
"Base Defe&nses"
END
CONTROLBAR:Mines
"&Land Mines"
END
CONTROLBAR:Sell
"Sell"
END
CONTROLBAR:Hidden
"Hidde&n"
END
OBJECT:Dozer
"Construction Dozer"
END
OBJECT:Plant
"Industrial Plant"
END
SIDE:Kwai
"Tank General"
END
"""
OBJECTS = """
Object Tank_Dozer
  DisplayName = OBJECT:Dozer
  Side = Tank
  CommandSet = DozerSet
  KindOf = VEHICLE DOZER
End
Object Tank_Plant
  DisplayName = OBJECT:Plant
  Side = Tank
  CommandSet = PlantSet
  KindOf = STRUCTURE SELECTABLE
End
Object Prop_Tree
  DisplayName = OBJECT:Dozer
  Side = Nobody
  CommandSet = DozerSet
End
"""


class MenuTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.mod, self.cache = os.path.join(self.tmp.name, "mod"), os.path.join(self.tmp.name, "cache")
        os.makedirs(self.mod)
        files = {r"Data\INI\CommandButton.ini": BUTTONS, r"Data\INI\CommandSet.ini": SETS, r"Data\Generals.str": STRINGS,
                 r"Data\INI\Object\Tank.ini": OBJECTS,
                 r"Data\INI\PlayerTemplate.ini": "PlayerTemplate A\n Side = Tank\n DisplayName = SIDE:Kwai\nEnd\n",
                 r"Data\INI\MappedImages\a.ini": "MappedImage PlantPic\n Texture = sheet.tga\n TextureWidth = 64\n"
                                                 " TextureHeight = 64\n Coords = Left:0 Top:0 Right:32 Bottom:16\nEnd\n"}
        import io
        from PIL import Image
        pic = io.BytesIO()
        Image.new("RGB", (64, 64), (200, 10, 10)).save(pic, format="TGA")
        packed = {n: t.encode("latin-1") for n, t in files.items()}
        packed[r"Art\Textures\Sheet.tga"] = pic.getvalue()
        bigfile.write_big(os.path.join(self.mod, "a.big"), packed)

    def tearDown(self):
        self.tmp.cleanup()

    def data(self):
        return cm.menus(self.mod, self.cache, game_dir="")

    def test_menus_with_their_names_letters_and_clashes(self):
        d = self.data()
        self.assertEqual([(m["name"], m["side"], m["building"]) for m in d["menus"]],
                         [("Industrial Plant", "Tank General", True), ("Construction Dozer", "Tank General", False)])
        dozer = d["menus"][1]
        self.assertEqual(dozer["buttons"], ["Command_Plant", "Command_Defenses", "Command_Mines", "Command_Sell"])
        self.assertEqual(d["buttons"]["Command_Sell"]["letter"], "z")
        self.assertEqual(cm.clashes(dozer, lambda b: d["buttons"][b]["letter"]), {"n": ["Command_Plant", "Command_Defenses"]})

    def test_fix_gives_the_later_button_a_free_letter_of_its_name(self):
        d = self.data()
        self.assertEqual(cm.fix(d, {}), {"Command_Defenses": "b"})
        self.assertEqual(cm.fix(d, {}, taken={"b", "a", "s", "e"}), {"Command_Defenses": "d"})
        self.assertEqual(cm.fix(d, {"Command_Defenses": "d"}), {})
        self.assertEqual(cm.fix(d, {}, only="PlantSet"), {})
        # a letter that would clash in the button's other menu is not free
        self.assertEqual(cm.fix(d, {"Command_Sell": "b"}), {"Command_Defenses": "a"})

    def test_the_answer_is_kept_until_an_archive_changes(self):
        first = self.data()
        self.assertEqual(len(os.listdir(self.cache)), 1)
        self.assertEqual(self.data(), first)
        os.utime(os.path.join(self.mod, "a.big"), (1, 1))
        self.assertEqual(self.data(), first)
        self.assertEqual(len(os.listdir(self.cache)), 2)
        self.assertEqual(cm.menus(os.path.join(self.tmp.name, "none"), self.cache, game_dir="")["menus"], [])

    def test_a_buttons_picture(self):
        import io
        from PIL import Image
        d, files = self.data(), cm.holders(self.mod, "")
        self.assertEqual(Image.open(io.BytesIO(cm.button_picture("PlantPic", d, files))).size, (32, 16))
        self.assertEqual(cm.button_picture("Nothing", d, files), b"")

    def test_letters_now_and_before(self):
        d = self.data()
        user = os.path.join(self.tmp.name, "user")
        os.makedirs(user)
        with open(os.path.join(user, cd.KEYS_FILE), "w") as f:
            f.write("command_mines = q\nCommand_Sell = none\n")
        store = {"on": True, "keys": {}, "buttons": {"Command_Defenses": "d", "Command_Plant": "none"}}
        got = ck.button_letters(d, user, store)
        self.assertEqual(got, {"Command_Plant": ("", "n"), "Command_Defenses": ("d", "n"), "Command_Mines": ("q", "q"),
                               "Command_Sell": ("", "")})
        self.assertEqual(ck.button_letters(d, user, dict(store, on=False))["Command_Defenses"], ("n", "n"))


if __name__ == "__main__":
    unittest.main()
