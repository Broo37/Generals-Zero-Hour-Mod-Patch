import os
import re
import shutil
import tempfile
import unittest
from unittest import mock

from tools import chaos_desk as cd, vanguard_mod as vm
from tools.chaos_desk_app import app as desk_app
from tests.test_chaos_desk import FakeBuilder, YAML


class FakeCool:
    """tools/cool_card.py without Windows: the permission is given unless `refuse` says why not."""

    def __init__(self):
        self.card, self.set_up, self.refuse, self.calls = True, False, "", []

    def found(self):
        return self.card

    def ready(self):
        return self.set_up

    def _call(self, name):
        if self.refuse:
            raise cd.DeskError(self.refuse)
        self.calls.append(name)

    def setup(self):
        self._call("setup")
        self.set_up = True

    def start(self):
        self._call("start")


class ApiTests(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        r = self.root = self.tmp.name
        self.mods = os.path.join(r, "Docs", "Mods")
        self.maps = os.path.join(r, "Docs", "Maps")
        self.game = os.path.join(r, "ZH")
        self.run = os.path.join(r, "run")
        self.settings = os.path.join(r, "desk", "settings.json")
        self.yaml = os.path.join(r, "cfg.yaml")
        self.official = os.path.join(r, "official", "GeneralsXLauncher.exe")
        for d in (os.path.join(self.mods, vm.MOD_NAME), os.path.join(self.mods, "Other"), self.maps,
                  os.path.join(self.run, "GeneralsXPatch"), os.path.dirname(self.official)):
            os.makedirs(d)
        for name in ("Chaos Zoom Out", "Ctrl Bar Pro", "Chaos Cameo Names", "Chaos Cameo Names Classic"):
            os.makedirs(os.path.join(self.game, "GLM", vm.CHAOS, "Addons", name, "1"))
            self.put(os.path.join(self.game, "GLM", vm.CHAOS, "Addons", name, "1", "!!x.gib"))
        os.makedirs(os.path.join(self.game, "GLM", vm.CHAOS, "Addons", "Empty One"))
        self.put(self.yaml, YAML.encode())
        self.put(os.path.join(self.run, "generalszh.exe"))
        self.put(os.path.join(self.run, "BUILD.txt"), b"ref    : try-all\ncommit : abc1234\n")
        self.put(os.path.join(self.run, "GeneralsXPatch", "optional.txt"), b"a.big|Patch A|on\n")
        self.put(os.path.join(self.run, "GeneralsXPatch", "a.big"))
        self.put(self.official)
        self.is_running = False
        self.started, self.opened, self.binned = [], [], []
        self.builder = FakeBuilder()
        self.warned = []
        self.cool = FakeCool()

    def tearDown(self):
        self.tmp.cleanup()

    @staticmethod

    def put(path, data=b"x"):
        with open(path, "wb") as f:
            f.write(data)

    def api(self, **kw):
        def start(args, **more):
            self.started.append((args, more))

        args = dict(settings_path=self.settings, mods_dir=self.mods, game_dir=self.game, run_dir=self.run,
                    running=lambda: self.is_running, builder=self.builder, start=start, opener=self.opened.append,
                    official=self.official, yaml_path=self.yaml, threaded=False,
                    warn=lambda mod_dir: self.warned.append(mod_dir) or ["WARNING: loose file"], obsidian=lambda: False,
                    recycler=lambda path: self.binned.append(path) or os.remove(path), cool=self.cool)
        args.update(kw)
        return desk_app.Api(**args)

    def graphics_api(self):
        return self.api(modes=lambda: [(800, 600), (1920, 1080)])

    def write_options(self, text):
        with open(os.path.join(os.path.dirname(self.mods), "Options.ini"), "w", encoding="latin-1", newline="") as f:
            f.write(text)

    def test_play_on_native_and_on_classic(self):
        for renderer, want in (("native", True), ("classic", False)):
            self.write_options(f"GXRenderer = {renderer}\r\n")
            self.api().play()
            self.assertEqual("DXVK_CONFIG_FILE" in self.started[-1][1]["env"], want)
        self.assertEqual(self.api().state()["graphics"]["renderer_ran"], ["", ""])

    def test_graphics_in_the_state_and_a_click(self):
        api = self.graphics_api()
        s = api.state()["graphics"]
        self.assertEqual((s["display_mode"], s["display_modes"], s["fullscreen_ok"]),
                         ("borderless", ["borderless", "window", "fullscreen"], True))
        self.assertEqual(s["sizes"], [[800, 600], [1920, 1080]])
        s = api.set_graphics("smooth", 4)
        self.assertEqual((s["graphics"]["smooth"], s["message"]), (4, ""))
        self.assertEqual(api.set_graphics("smooth", 5)["message"], "That is not a graphics choice.")

    def test_window_mode_reaches_play(self):
        api = self.graphics_api()
        self.assertEqual(api.set_display_mode("sideways")["message"], "That is not a window choice.")
        api.set_display_mode("window")
        self.assertEqual(cd.load_settings(self.settings)["display_mode"], "window")
        api.play()
        self.assertEqual(self.started[0][0][-1], "-win")

    def test_cool_card(self):
        api = self.graphics_api()
        self.assertEqual(api.state()["graphics"]["cool_card"], {"on": False, "found": True})
        api.play()
        self.assertEqual(self.cool.calls, [])                                # off: Windows is not even asked
        s = api.set_cool_card(True)                                          # the first time: Windows asks the user
        self.assertEqual((s["graphics"]["cool_card"]["on"], s["message"], self.cool.calls), (True, "", ["setup"]))
        self.api().play()                                                    # also after Field Desk was opened again
        self.assertEqual((len(self.started), self.cool.calls), (2, ["setup", "start"]))
        api.set_cool_card(False)
        api.set_cool_card(True)
        self.assertEqual(self.cool.calls, ["setup", "start"])                # permission is asked once only

    def test_cool_card_without_permission_or_card(self):
        api = self.graphics_api()
        self.cool.refuse = "No permission."
        s = api.set_cool_card(True)
        self.assertEqual((s["graphics"]["cool_card"]["on"], s["message"]), (False, "No permission."))
        self.assertFalse(cd.load_settings(self.settings)["cool_card"])
        self.cool.refuse, self.cool.card = "", False
        self.assertEqual(api.set_cool_card(True)["message"], desk_app.NO_CARD)
        self.assertEqual(api.state()["graphics"]["cool_card"], {"on": False, "found": False})
        self.cool.card, self.is_running = True, True
        self.assertEqual(api.set_cool_card(True)["message"], cd.CLOSE_FIRST)

    def test_the_game_starts_even_when_the_limit_does_not(self):
        api = self.graphics_api()
        api.set_cool_card(True)
        self.cool.refuse = "The card limit did not start."
        self.assertEqual(api.play()["message"], "The card limit did not start.")
        self.assertEqual(len(self.started), 1)

    def test_max_fps_reaches_play(self):
        api = self.graphics_api()
        s = api.state()["graphics"]
        self.assertEqual((s["max_fps"], s["max_fps_choices"]), (0, [0, 120, 90]))
        for junk in (100, "120", None, True):
            self.assertEqual(api.set_max_fps(junk)["message"], "That is not a Max FPS choice.")
        api.play()
        self.assertNotIn("-fps", self.started[-1][0])
        self.assertEqual(api.set_max_fps(120)["graphics"]["max_fps"], 120)
        self.assertEqual(cd.load_settings(self.settings)["max_fps"], 120)
        self.api().play()                                   # also after Field Desk was closed and opened again
        self.assertEqual(self.started[-1][0][-2:], ["-fps", "120"])
        self.is_running = True
        self.assertEqual(api.set_max_fps(90)["message"], cd.CLOSE_FIRST)
        self.assertEqual(cd.load_settings(self.settings)["max_fps"], 120)

    def test_fullscreen_needs_a_size_the_monitor_has(self):
        api = self.graphics_api()
        self.write_options("Resolution = 1234 777\r\n")
        api.set_display_mode("fullscreen")
        self.assertFalse(api.state()["graphics"]["fullscreen_ok"])
        self.assertEqual(api.play()["message"], cd.BAD_FULLSCREEN)
        self.assertEqual(self.started, [])
        api.set_graphics("size", [1920, 1080])
        api.play()
        self.assertEqual(self.started[0][0][-1], "-fullscreen")

    def test_graphics_changes_wait_for_the_game_to_close(self):
        api = self.graphics_api()
        self.is_running = True
        self.assertEqual(api.set_graphics("trees", False)["message"], cd.CLOSE_FIRST)
        self.assertEqual(api.set_display_mode("window")["message"], cd.CLOSE_FIRST)
        self.assertEqual(cd.load_settings(self.settings)["display_mode"], "borderless")

    def test_extras_reach_the_state_through_set_graphics(self):
        api = self.graphics_api()
        s = api.set_graphics("upscaler", "fsr1")["graphics"]
        self.assertEqual((s["upscaler"], s["upscale_level"], s["upscale_percent"]), ("fsr1", "quality", 67))
        self.assertEqual(api.set_graphics("upscaler", "dlss")["message"], "That is not a graphics choice.")

    def test_the_state_carries_the_keys_page(self):
        keys = self.api().state()["keys"]
        self.assertEqual((keys["found"], keys["sections"], keys["can"]), (False, [], False))

    def keys_api(self, **kw):
        """An Api with a key list, a build that knows two actions, and a mod with one menu of two clashing buttons."""
        from tools import bigfile
        user = os.path.dirname(self.mods)
        row = "map\t{}\tKEY_{}\tNONE\tDOWN\tGAME\tCONTROL\t{}\t\n"
        self.put(os.path.join(user, cd.KEYS_LIST),
                 ("# GXKeyList 1\n# mod=\n" + row.format("SCATTER", "X", "Scatter") + row.format("STOP", "S", "Stop")).encode())
        self.put(os.path.join(self.run, "generalszh.exe"), b"GXKeyList.txt\0SCATTER\0STOP\0")
        bigfile.write_big(os.path.join(self.mods, vm.MOD_NAME, "V001_a.big"), {
            r"Data\INI\CommandButton.ini": b"CommandButton Cmd_A\n TextLabel = L:A\nEnd\nCommandButton Cmd_B\n TextLabel = L:B\nEnd\n",
            r"Data\INI\CommandSet.ini": b"CommandSet SetA\n 1 = Cmd_A\n 2 = Cmd_B\nEnd\n",
            r"Data\Generals.str": b"L:A\n\"&Tank\"\nEND\nL:B\n\"&Truck\"\nEND\nL:U\n\"Factory\"\nEND\nL:S\n\"Kwai\"\nEND\n",
            r"Data\INI\Object\a.ini": b"Object Fac\n DisplayName = L:U\n Side = K\n CommandSet = SetA\nEnd\n",
            r"Data\INI\PlayerTemplate.ini": b"PlayerTemplate P\n Side = K\n DisplayName = L:S\nEnd\n"})
        return self.api(**kw)

    def test_changing_keys_from_the_page(self):
        api = self.keys_api()
        menus = api.key_menus()
        self.assertEqual((menus["mod"], [m["name"] for m in menus["menus"]]), (vm.MOD_NAME, ["Factory"]))
        self.assertEqual(menus["buttons"], {"Cmd_A": {"name": "Tank", "now": "t", "was": "t"},
                                            "Cmd_B": {"name": "Truck", "now": "t", "was": "t"}})
        self.assertEqual(api.fix_letters({"Cmd_A": "t", "Cmd_B": "t", "Nothing": "t"}, "SetA"), {"Cmd_B": "r"})
        edits = {"keys": {"SCATTER": {"key": "KEY_S", "mods": "NONE"}}, "buttons": {"Cmd_B": "r"}}
        self.assertEqual(api.try_key({"keys": {}, "buttons": {}}, "SCATTER", "KEY_S", "NONE")["clash"]["id"], "STOP")
        self.assertIn("caps", api.try_key({"keys": {"STOP": {"key": "KEY_X", "mods": "NONE"}}}, "SCATTER", "KEY_S", "NONE"))
        self.assertIn("error", api.try_key({}, "NOTHING", "KEY_S", "NONE"))
        self.assertIn("both on S", api.save_keys(edits)["message"])
        self.assertEqual(cd.load_settings(self.settings)["keys"], {})                    # refused: nothing kept
        edits["keys"]["STOP"] = {"key": "KEY_X", "mods": "NONE"}
        s = api.save_keys(edits)
        self.assertEqual((s["message"], s["keys"]["changes"], s["keys"]["letters"]), ("", 3, {"Cmd_B": "r"}))
        self.assertEqual(api.key_menus()["buttons"]["Cmd_B"], {"name": "Truck", "now": "r", "was": "t"})
        self.assertIn("does not know that button", api.save_keys({"buttons": {"Cmd_Z": "r"}})["message"])
        # a new window has them too; the switch turns them off and on
        api = self.api()
        self.assertFalse(api.use_my_keys(False)["keys"]["on"])
        self.assertEqual(api.key_menus()["buttons"]["Cmd_B"]["now"], "t")
        self.assertEqual(api.use_my_keys(True)["keys"]["changes"], 3)
        self.is_running = True
        self.assertEqual(api.use_my_keys(False)["message"], cd.CLOSE_FIRST)

    def test_play_writes_the_keys_again_when_they_are_gone(self):
        api = self.keys_api()
        api.save_keys({"keys": {"SCATTER": {"key": "KEY_D", "mods": "CTRL"}}})
        path = os.path.join(os.path.dirname(self.mods), cd.USER_KEYS)
        os.remove(path)
        api.play()
        with open(path) as f:
            self.assertIn("CommandMap SCATTER", f.read())
        self.assertEqual(len(self.started), 1)

    def test_play_leaves_the_key_files_alone_without_changes(self):
        api = self.keys_api()
        api.play()
        self.assertFalse(os.path.exists(os.path.join(os.path.dirname(self.mods), cd.USER_KEYS)))

    def test_the_state_carries_the_build_step_only_while_building(self):
        seen = []

        class Watching(FakeBuilder):
            def build(inner, mod_dir, paths, loose, fixes, log, emoji):
                log("copy   V001_x.big")
                seen.append(api.state()["progress"])
        api = self.api(builder=Watching())
        self.assertIsNone(api.state()["progress"])
        api.apply()
        self.assertEqual(seen, [{"what": "Copying V001_x.big", "done": 3, "total": 5}])
        self.assertIsNone(api.state()["progress"])

    def test_a_mods_picture_comes_from_its_own_folder_and_zero_hours_from_the_game(self):
        asked = []
        api = self.api(picture=lambda folder: asked.append(folder) or "data:x")
        self.assertEqual(api.mod_picture(vm.MOD_NAME), "data:x")
        self.assertEqual(api.mod_picture(cd.ZERO_HOUR), "data:x")
        self.assertEqual(api.mod_picture("No Such Mod"), "")
        self.assertEqual(asked, [os.path.join(self.mods, vm.MOD_NAME), self.game])

    def test_addon_pictures(self):
        from PIL import Image
        folder = os.path.join(self.game, "GLM", vm.CHAOS, "Addons", "Ctrl Bar Pro")
        Image.new("RGB", (40, 20), (9, 9, 9)).save(os.path.join(folder, "preview.png"))
        api = self.api()
        self.assertEqual({a["name"]: a["picture"] for a in api.state()["addons"]}["Ctrl Bar Pro"], True)
        self.assertEqual({a["name"]: a["wanted"] for a in api.state()["addons"]},
                         {"Chaos Cameo Names": False, "Chaos Cameo Names Classic": False, "Chaos Zoom Out": False,
                          "Ctrl Bar Pro": False, "Empty One": False})
        with mock.patch.object(cd, "ADDON_WANTED", {"chaos zoom out"}):
            self.assertTrue({a["name"]: a["wanted"] for a in api.state()["addons"]}["Chaos Zoom Out"])
        self.assertEqual(api.addon_picture("..\\Addons"), "")        # (a real picture would be cached beside our settings)
        self.assertEqual(api.addon_picture("Empty One"), "")

    def test_only_page_methods_are_public(self):
        public = sorted(n for n in dir(self.api()) if not n.startswith("_"))
        self.assertEqual(public, ["addon_picture", "apply", "backup", "button_picture", "choose_font_folder", "choose_girls_folder", "choose_guides_folder",
                                  "choose_picture", "dismiss", "fix_letters", "key_menus",
                                  "map_picture", "mod_picture", "note_use", "open_folder", "open_guide", "open_map",
                                  "open_settings", "open_shot", "pick_mod", "play", "problem_report", "remove_picture", "remove_shot", "remove_shots", "report_to_claude",
                                  "reset_first_person", "restart", "save_keys", "set_aim_circles", "set_all_battle_looks", "set_auto_save", "set_battle_look",
                                  "set_both_generals", "set_build_tabs", "set_capture_bar", "set_card_size", "set_cool_card", "set_display_mode", "set_escort", "set_fair_eyes",
                                  "set_first_person", "set_font", "set_general_look", "set_girl_comfort", "set_girl_news", "set_girl_place", "set_girl_reminders", "set_girl_tips", "set_girl_voices",
                                  "set_girls", "set_graphics", "set_groups_all_fire", "set_guard", "set_honor_look", "set_hotkeys", "set_hud",
                                  "set_logo_look", "set_map_counts", "set_map_done", "set_max_fps", "set_medal_look", "set_names", "set_news_feed",
                                  "set_news_tick", "set_online_play", "set_option", "set_order_queue", "set_patch", "set_picture_logo",
                                  "set_portrait_look", "set_promotion_speed", "set_quick_save", "set_rally_all", "set_rally_inside",
                                  "set_rally_remove", "set_rebuild_lost", "set_recorder", "set_repeat_build", "set_ring_look", "set_rings",
                                  "set_salvage", "set_scene_skip", "set_selection_box", "set_shift_build", "set_steps", "set_strikes",
                                  "set_subtitle_box", "set_subtitles", "set_subtitles_eva", "set_supply_warn", "set_tooltip_card",
                                  "set_tooltip_girl", "set_unit_line", "set_unit_stances", "set_zoom", "setting_picture",
                                  "shot_picture", "state", "storage", "toggle_addon", "try_key", "use_my_keys"])

    def test_what_you_use_is_counted_beside_the_settings(self):
        api = self.api()
        self.assertEqual(api.state()["usage"], {"since": 0, "rows": {}, "sections": {}, "searches": []})
        for kind, name in (("change", "Music"), ("section", "Sound"), ("search", "Zoom"), ("found", "Music"), ("junk", "Music"), (None, None)):
            self.assertIsNone(api.note_use(kind, name))
        u = self.api().state()["usage"]                                      # a new window has them too
        self.assertEqual((u["rows"]["Music"]["changed"], u["rows"]["Music"]["found"], u["sections"], u["searches"][0]["words"]),
                         (1, 1, {"Sound": 1}, "zoom"))
        self.assertTrue(os.path.isfile(os.path.join(os.path.dirname(self.settings), "usage.json")))
        with mock.patch.object(cd, "_write_list", side_effect=OSError("disk full")):
            self.assertIsNone(api.note_use("change", "Music"))               # never raises into the page
        with mock.patch.object(api, "_read_state", side_effect=OSError("no folder")):
            self.assertEqual(api.state()["usage"], u)                        # the short answer has the key too

    def test_first_start_takes_genlaunchers_choice_as_applied(self):
        s = self.api().state()
        self.assertEqual([a["name"] for a in s["addons"] if a["on"]], ["Chaos Zoom Out", "Ctrl Bar Pro"])
        self.assertFalse(s["pending"])
        self.assertEqual(cd.load_settings(self.settings)["applied"], ["Chaos Zoom Out", "Ctrl Bar Pro"])
        self.assertEqual((s["mod"], s["is_chaos"], s["build"]["commit"]), (vm.MOD_NAME, True, "abc1234"))
        self.assertEqual([m["name"] for m in s["mods"]], [cd.ZERO_HOUR, "Other", vm.MOD_NAME])
        self.assertEqual([m["ours"] for m in s["mods"]], [False, False, False])     # no list file of ours in them
        self.assertEqual([a["look"] for a in s["addons"]], [True, True, False, False, False])
        self.assertEqual([a["group"] for a in s["addons"]], ["Button names", "Button names", "", "Bottom bar", ""])
        self.assertEqual(s["groups"], ["Button names", "Bottom bar"])
        self.assertEqual([a["name"] for a in s["addons"] if not a["ready"]], ["Empty One"])

    def test_second_start_does_not_read_genlauncher_again(self):
        self.api().toggle_addon("Ctrl Bar Pro", False)
        s = self.api().state()
        self.assertEqual([a["name"] for a in s["addons"] if a["on"]], ["Chaos Zoom Out"])
        self.assertTrue(s["pending"])

    def test_toggle_then_apply(self):
        api = self.api()
        s = api.toggle_addon("Chaos Cameo Names", True)
        self.assertTrue(s["pending"])
        s = api.toggle_addon("Chaos Cameo Names Classic", True)      # the other look leaves
        self.assertEqual([a["name"] for a in s["addons"] if a["on"]],
                         ["Chaos Cameo Names Classic", "Chaos Zoom Out", "Ctrl Bar Pro"])
        self.assertEqual(api.toggle_addon("Nope", True)["message"], "Nope is not an add-on of Chaos.")
        s = api.apply()
        self.assertEqual((s["pending"], s["busy"], s["message"]), (False, False, ""))
        self.assertEqual(s["log"][-2:], ["WARNING: loose file", "Done."])
        self.assertEqual(self.warned, [os.path.join(self.mods, vm.MOD_NAME)])
        build = self.builder.calls[-1]
        self.assertEqual((build[0], build[1]), ("build", os.path.join(self.mods, vm.MOD_NAME)))
        self.assertEqual(self.builder.calls[0][2], ("Chaos Cameo Names Classic", "Chaos Zoom Out", "Ctrl Bar Pro"))
        self.assertFalse(self.api().state()["pending"])                 # remembered on disk

    def test_apply_without_changes_rebuilds(self):
        s = self.api().apply()
        self.assertEqual(self.builder.calls[-1][0], "build")
        self.assertEqual(s["log"][-1], "Done.")

    def test_a_second_apply_or_play_while_one_starts_does_nothing(self):
        api = self.api()
        self.assertTrue(api._gate.acquire(blocking=False))       # the first click is still inside apply()
        api.apply()
        api.play()
        self.assertEqual((self.builder.calls, self.started), ([], []))
        api._gate.release()
        api.apply()
        self.assertEqual(self.builder.calls[-1][0], "build")

    def test_an_apply_that_did_not_finish_stays_pending_and_holds_play(self):
        self.builder.fail = "build"
        api = self.api()
        api.toggle_addon("Ctrl Bar Pro", False)
        api.apply()
        s = api.toggle_addon("Ctrl Bar Pro", True)               # switch put back: the folder is still half built
        self.assertTrue(s["pending"])
        self.assertEqual(api.play()["message"], "The last build did not finish. Press Build first.")
        self.assertEqual(self.started, [])
        again = self.api()                                        # and after closing the window
        self.assertTrue(again.state()["pending"])
        self.assertIn("did not finish", again.play()["message"])
        again.pick_mod("Other")
        again.play()                                              # another mod is not held back
        self.assertEqual(len(self.started), 1)
        again.pick_mod(vm.MOD_NAME)
        self.builder.fail = None
        s = again.apply()
        self.assertFalse(s["pending"])
        self.assertEqual(cd.load_settings(self.settings)["applying"], None)
        again.play()
        self.assertEqual(len(self.started), 2)

    def test_an_addon_that_is_not_installed_cannot_be_switched_on(self):
        s = self.api().toggle_addon("Empty One", True)
        self.assertEqual(s["message"], "Empty One is not installed (GenLauncher has no files for it).")
        self.assertFalse(s["pending"])

    def test_state_survives_a_folder_error(self):
        api = self.api()

        def broken(_path):
            raise PermissionError(13, "denied")

        real, cd.mod_details = cd.mod_details, broken
        try:
            s = api.state()
        finally:
            cd.mod_details = real
        self.assertEqual(s["details"]["rows"], [])
        self.assertIn("denied", s["message"])

    def test_apply_refused_while_the_game_runs(self):
        api = self.api()
        api.toggle_addon("Ctrl Bar Pro", False)
        self.is_running = True
        s = api.apply()
        self.assertEqual((s["message"], s["pending"], s["busy"]), (cd.CLOSE_FIRST, True, False))
        self.assertEqual(self.builder.calls, [])

    def test_apply_failure_stays_pending_and_says_why(self):
        self.builder.fail = "build"
        api = self.api()
        api.toggle_addon("Ctrl Bar Pro", False)
        s = api.apply()
        self.assertEqual((s["pending"], s["busy"]), (True, False))
        self.assertIn("went wrong", s["message"])
        self.assertTrue(s["log"][-1].startswith("Stopped:"))

    def test_apply_survives_a_bug_in_the_builder(self):
        class Buggy(FakeBuilder):
            def build(self, *a, **k):
                raise KeyError("oops")

        api = self.api(builder=Buggy())
        api.toggle_addon("Ctrl Bar Pro", False)
        s = api.apply()
        self.assertEqual((s["pending"], s["busy"]), (True, False))
        self.assertIn("oops", s["message"])

    def test_clicks_are_ignored_while_busy(self):
        api = self.api()
        api._busy = True
        self.assertEqual([a["name"] for a in api.toggle_addon("Ctrl Bar Pro", False)["addons"] if a["on"]],
                         ["Chaos Zoom Out", "Ctrl Bar Pro"])
        api.pick_mod("Other")
        api.play()
        api.set_patch("a.big", False)
        self.assertEqual((api.state()["mod"], self.started), (vm.MOD_NAME, []))
        self.assertTrue(os.path.exists(os.path.join(self.run, "GeneralsXPatch", "a.big")))

    def test_a_removed_addon_leaves_the_list_with_a_message(self):
        api = self.api()
        shutil.rmtree(os.path.join(self.game, "GLM", vm.CHAOS, "Addons", "Ctrl Bar Pro"))
        s = api.state()
        self.assertEqual(s["message"], "Ctrl Bar Pro is no longer installed and left the list.")
        self.assertTrue(s["pending"])
        self.assertEqual(cd.load_settings(self.settings)["addons"], ["Chaos Zoom Out"])

    def test_pick_mod(self):
        api = self.api()
        s = api.pick_mod("Other")
        self.assertEqual((s["mod"], s["is_chaos"]), ("Other", False))
        self.assertEqual(api.pick_mod("Not there")["mod"], "Other")
        self.assertEqual(self.api().state()["mod"], "Other")
        os.rmdir(os.path.join(self.mods, "Other"))
        self.assertEqual(self.api().state()["mod"], cd.ZERO_HOUR)        # a mod that is gone falls back

    class Window:
        """Stands in for the pywebview window: records what Field Desk asks of it."""

        def __init__(self, fail=()):
            self.did, self.fail = [], fail

        def _note(self, what):
            self.did.append(what)
            if what in self.fail:
                raise RuntimeError(what + " went wrong")

        def hide(self): self._note("hide")
        def show(self): self._note("show")
        def restore(self): self._note("restore")
        def destroy(self): self._note("destroy")
        def evaluate_js(self, code): self._note("js")

    def test_play_hide_and_return(self):
        answers = [False, True, True, False, False]        # Play's own check, then the watcher's
        api = self.api(running=lambda: answers.pop(0) if answers else False, sleep=lambda s: None)
        api._window = self.Window()
        self.assertEqual(api.play()["message"], "")
        self.assertEqual(api._window.did, ["hide", "show", "restore", "js"])
        self.assertEqual(answers, [])
        self.assertEqual(len(self.started), 1)
        played = api.state()["played"]                       # the game's end was noted: the session is timed
        self.assertEqual([(m["mod"], m["sessions"]) for m in played["mods"]], [(api.state()["mod"], 1)])
        self.assertLess(played["total"], 60)

    def test_a_game_that_never_came_up_is_not_a_session(self):
        api = self.api(running=lambda: False, sleep=lambda s: None)
        api._window = self.Window()
        self.assertEqual(api.play()["message"], "")
        self.assertEqual(api._window.did[:2], ["hide", "show"])
        self.assertEqual(api.state()["played"]["mods"], [])

    def test_a_play_whose_end_was_not_seen_is_not_timed_and_storage_answers(self):
        api = self.api()                                     # no window: nothing watches the game
        self.assertEqual(api.play()["message"], "")
        self.assertEqual(api.state()["played"], {"mods": [], "week": 0, "total": 0})
        docs = os.path.dirname(self.maps)
        os.makedirs(os.path.join(docs, "Screenshots"))
        self.put(os.path.join(docs, "Screenshots", "a.png"))
        rows = {r["what"]: r for r in api.storage()}
        self.assertEqual(sorted(rows), ["Backups", "Field Desk picture cache", "Game diary and logs", "Maps", "Replays",
                                        "Saved games", "Screenshots"])
        self.assertEqual((rows["Screenshots"]["files"], rows["Screenshots"]["kind"]), (1, "shots"))

    def test_a_refused_or_failed_play_leaves_the_window_alone(self):
        self.is_running = True
        api = self.api(sleep=lambda s: None)
        api._window = self.Window()
        self.assertIn("already running", api.play()["message"])
        self.is_running = False

        def broken(args, **more):
            raise OSError("no such file")
        api = self.api(start=broken, sleep=lambda s: None)
        api._window = self.Window()
        self.assertIn("did not start", api.play()["message"])
        self.assertEqual(api._window.did, [])

    def test_a_window_that_cannot_hide_closes_as_before(self):
        api = self.api(sleep=lambda s: None)
        api._window = self.Window(fail=("hide",))
        api.play()
        self.assertEqual(api._window.did, ["hide", "destroy"])

    def test_a_watcher_that_breaks_still_shows_the_window(self):
        answers = [False]

        def running():
            if answers:
                return answers.pop(0)
            raise RuntimeError("cannot ask")
        api = self.api(running=running, sleep=lambda s: None)
        api._window = self.Window()
        api.play()
        self.assertEqual(api._window.did[:2], ["hide", "show"])

    def test_a_started_process_is_asked_before_the_task_list(self):
        class Proc:
            polls = [None, None, 0]

            def poll(self):
                return self.polls.pop(0) if self.polls else 0
        asked = []

        def running():
            asked.append(1)
            return False
        api = self.api(start=lambda args, **more: Proc(), running=running, sleep=lambda s: None)
        api._window = self.Window()
        api.play()
        self.assertEqual(len(asked), 3)                    # Play's own check, then only after the process ended
        self.assertEqual(api._window.did, ["hide", "show", "restore", "js"])

    def test_play_starts_our_build(self):
        api = self.api()
        s = api.play()
        self.assertEqual(s["message"], "")
        args, more = self.started[0]
        mod = os.path.join(self.mods, vm.MOD_NAME)
        self.assertEqual(args, [os.path.join(self.run, "generalszh.exe"), "-mod", mod, "-useCwd"])
        self.assertEqual((more["cwd"], more["env"]["CNC_GENERALS_ZH_PATH"]), (self.game, self.game + "\\"))
        self.assertIn("PATH", {k.upper() for k in more["env"]})         # the rest of the environment is kept

    def test_play_zero_hour(self):
        api = self.api()
        api.pick_mod(cd.ZERO_HOUR)
        api.play()
        self.assertEqual(self.started[0][0], [os.path.join(self.run, "generalszh.exe"), "-useCwd"])
        notes = cd.load_plays(os.path.join(os.path.dirname(self.settings), "plays.json"))
        self.assertEqual([m for _, m in notes], [cd.ZERO_HOUR])              # each Play is noted, for the Saves page

    def test_play_refused(self):
        self.is_running = True
        self.api().play()
        self.assertEqual(cd.load_plays(os.path.join(os.path.dirname(self.settings), "plays.json")), [])
        self.is_running = False
        api = self.api()
        self.is_running = True
        self.assertEqual(api.play()["message"], "The game is already running.")
        self.is_running = False
        os.remove(os.path.join(self.run, "generalszh.exe"))
        self.assertIn("Our build is not in", api.play()["message"])
        self.assertEqual(self.started, [])

    def test_play_that_cannot_start(self):
        def start(args, **more):
            raise OSError("blocked")

        self.assertIn("blocked", self.api(start=start).play()["message"])

    def test_set_patch(self):
        api = self.api()
        s = api.set_patch("a.big", False)
        self.assertEqual((s["patches"][0]["on"], s["message"]), (False, ""))
        self.is_running = True
        s = api.set_patch("a.big", True)
        self.assertEqual((s["patches"][0]["on"], s["message"]), (False, cd.CLOSE_FIRST))
        self.assertIn("not one of", api.set_patch("..\\BUILD.txt", False)["message"])
        self.assertEqual(api.dismiss()["message"], "")

    def test_hud_choices_go_to_the_games_own_settings_file(self):
        api = self.api()
        self.assertEqual(api.state()["hud"], {"icons": False, "bar": "old", "picture": False, "theme": False})
        api.set_hud("icons", True)
        s = api.set_hud("bar", "usage")
        self.assertEqual((s["hud"], s["message"]), ({"icons": True, "bar": "usage", "picture": False, "theme": False}, ""))
        with open(os.path.join(self.root, "Docs", "GXHud.ini"), encoding="latin-1") as f:
            self.assertEqual(f.read().split(), "PlayerHudIcons = 1 PlayerPowerBar = 1".split())
        self.assertIn("not a HUD choice", api.set_hud("bar", "thick")["message"])
        self.is_running = True
        s = api.set_hud("bar", "off")
        self.assertEqual((s["hud"]["bar"], s["message"]), ("usage", cd.CLOSE_FIRST))

    def test_choose_and_remove_picture(self):
        from PIL import Image
        source = os.path.join(self.root, "girl.png")
        Image.new("RGB", (200, 400), (10, 20, 30)).save(source)
        asked = []
        api = self.api(picker=lambda: asked.append(1) or source)
        self.assertEqual(api.state()["paths"]["picture"], "")
        s = api.choose_picture()
        self.assertEqual((s["hud"]["picture"], s["message"]), (True, ""))
        self.assertTrue(os.path.isfile(os.path.join(self.root, "Docs", "Textures", "GXOwnPicture.tga")))
        self.assertEqual(s["paths"]["picture"], source)                 # the row shows where the picture came from
        self.assertEqual(self.api().state()["paths"]["picture"], source)        # and still after a restart
        s = api.remove_picture()
        self.assertEqual((s["hud"]["picture"], s["message"]), (False, ""))
        self.assertEqual(s["paths"]["picture"], "")
        self.assertEqual(self.api().state()["paths"]["picture"], "")
        self.assertFalse(os.path.exists(os.path.join(self.root, "Docs", "Textures", "GXOwnPicture.tga")))
        self.assertEqual(api.choose_picture.__self__ is api and len(asked), 1)

    def test_a_picture_for_one_side(self):
        from PIL import Image
        source = os.path.join(self.root, "general.png")
        Image.new("RGB", (400, 400), (10, 20, 30)).save(source)
        api = self.api(picker=lambda: source)
        self.assertEqual(api.state()["side_pictures"]["gla"], {"on": False, "path": ""})
        s = api.choose_picture("gla")
        self.assertEqual((s["side_pictures"]["gla"], s["hud"]["picture"], s["message"]), ({"on": True, "path": source}, False, ""))
        self.assertEqual(self.api().state()["side_pictures"]["gla"]["path"], source)    # kept over a restart
        self.assertIn("A picture can be for", api.choose_picture("boss")["message"])
        s = api.remove_picture("gla")
        self.assertEqual((s["side_pictures"]["gla"], s["message"]), ({"on": False, "path": ""}, ""))
        self.assertEqual(self.api().state()["side_pictures"]["gla"], {"on": False, "path": ""})

    def test_faction_logo_rows(self):
        api = self.api()
        self.assertEqual(api.state()["logo"], {"look": "default", "place": "corner", "looks": ["default", "flat", "metal"],
                                               "places": ["off", "corner", "behind"]})
        self.assertEqual(api.set_logo_look("metal")["logo"]["look"], "metal")
        self.assertEqual(api.set_picture_logo("behind")["logo"]["place"], "behind")
        self.is_running = True
        s = api.set_logo_look("flat")
        self.assertEqual((s["logo"]["look"], s["message"]), ("metal", cd.CLOSE_FIRST))

    def test_general_icon_row(self):
        api = self.api()
        self.assertEqual(api.state()["general_look"], "default")
        s = api.set_general_look("flat")
        self.assertEqual((s["general_look"], s["logo"]["look"], s["message"]), ("flat", "default", ""))
        self.is_running = True
        s = api.set_general_look("metal")
        self.assertEqual((s["general_look"], s["message"]), ("flat", cd.CLOSE_FIRST))

    def test_challenge_medals_row(self):
        api = self.api()
        self.assertEqual(api.state()["medal_look"], "default")
        s = api.set_medal_look("metal")
        self.assertEqual((s["medal_look"], s["general_look"], s["message"]), ("metal", "default", ""))
        self.is_running = True
        s = api.set_medal_look("flat")
        self.assertEqual((s["medal_look"], s["message"]), ("metal", cd.CLOSE_FIRST))

    def test_general_portrait_row(self):
        from PIL import Image
        api = self.api()
        self.assertEqual(api.state()["portrait_look"], "default")
        s = api.set_portrait_look("anime")                       # the sets are not in the repository
        self.assertEqual(s["portrait_look"], "default")
        self.assertIn("not on this PC", s["message"])
        folder = os.path.join(os.path.dirname(self.settings), "portraits", "anime")
        os.makedirs(folder)
        for general in cd.GENERALS:
            for pose in ("", "_lost", "_won"):
                Image.new("RGB", (16, 16), "gray").save(os.path.join(folder, f"{general}{pose}.jpg"))
        s = api.set_portrait_look("anime")
        self.assertEqual((s["portrait_look"], s["general_look"], s["message"]), ("anime", "default", ""))
        self.is_running = True
        s = api.set_portrait_look("default")
        self.assertEqual((s["portrait_look"], s["message"]), ("anime", cd.CLOSE_FIRST))

    def test_both_generals_row(self):
        api = self.api()
        self.assertIs(api.state()["both_generals"], False)
        s = api.set_both_generals(True)
        self.assertEqual((s["both_generals"], s["portrait_look"], s["message"]), (True, "default", ""))
        self.is_running = True
        s = api.set_both_generals(False)
        self.assertEqual((s["both_generals"], s["message"]), (True, cd.CLOSE_FIRST))

    def test_skirmish_medals_row(self):
        api = self.api()
        self.assertEqual(api.state()["honor_look"], "default")
        s = api.set_honor_look("metal")
        self.assertEqual((s["honor_look"], s["medal_look"], s["message"]), ("metal", "default", ""))
        self.is_running = True
        s = api.set_honor_look("flat")
        self.assertEqual((s["honor_look"], s["message"]), ("metal", cd.CLOSE_FIRST))

    def test_a_picture_from_before_the_path_was_kept_shows_the_games_own_copy(self):
        own = os.path.join(self.root, "Docs", "Textures", "GXOwnPicture.tga")
        os.makedirs(os.path.dirname(own), exist_ok=True)
        self.put(own)
        self.assertEqual(self.api().state()["paths"]["picture"], own)

    def test_the_girls_and_font_rows_show_their_folders(self):
        from PIL import Image
        pics, fonts = os.path.join(self.root, "my girls"), os.path.join(self.root, "my fonts")
        os.makedirs(pics)
        os.makedirs(fonts)
        Image.new("RGBA", (64, 64), (1, 2, 3, 255)).save(os.path.join(pics, "gla_happy.png"), "PNG")
        self.assertEqual(self.api().state()["paths"], {"picture": "", "girls": "", "font": ""})
        self.assertEqual(self.api(folder_picker=lambda: pics).choose_girls_folder()["paths"]["girls"], pics)
        self.assertEqual(self.api().state()["paths"]["girls"], pics)                    # kept over a restart
        empty = os.path.join(self.root, "empty")
        os.makedirs(empty)
        self.assertEqual(self.api(folder_picker=lambda: empty).choose_girls_folder()["paths"]["girls"], pics)   # nothing taken: the old place stays
        self.assertEqual(self.api(folder_picker=lambda: fonts).choose_font_folder()["paths"]["font"], fonts)

    def test_picture_dialog_closed_or_game_running_changes_nothing(self):
        asked = []
        api = self.api(picker=lambda: asked.append(1) and None)
        s = api.choose_picture()
        self.assertEqual((s["hud"]["picture"], s["message"], len(asked)), (False, "", 1))
        self.is_running = True
        s = api.choose_picture()
        self.assertEqual((s["message"], len(asked)), (cd.CLOSE_FIRST, 1))       # the dialog is not even opened
        self.assertFalse(os.path.exists(os.path.join(self.root, "Docs", "GXHud.ini")))

    def test_live_look_waits_for_a_build_that_draws_names(self):
        folder = os.path.join(self.game, "GLM", vm.CHAOS, "Addons", cd.LIVE_LOOK, "1")
        os.makedirs(folder)
        self.put(os.path.join(folder, "!!x.gib"))
        api = self.api()
        api.toggle_addon("Chaos Cameo Names", True)
        s = api.toggle_addon(cd.LIVE_LOOK, True)
        self.assertEqual(s["message"], cd.NEEDS_BUILD)
        live = next(a for a in s["addons"] if a["name"] == cd.LIVE_LOOK)
        self.assertEqual((live["on"], live["needs_build"], live["group"], s["names"]["live"]),
                         (False, True, "Button names", False))
        self.assertIn("Chaos Cameo Names", [a["name"] for a in s["addons"] if a["on"]])   # the old look stays on

        self.put(os.path.join(self.run, "generalszh.exe"), b"a longer exe that reads GXNames.ini")
        s = api.toggle_addon(cd.LIVE_LOOK, True)
        live = next(a for a in s["addons"] if a["name"] == cd.LIVE_LOOK)
        self.assertEqual((s["message"], live["on"], live["needs_build"], s["names"]["live"]), ("", True, False, True))
        self.assertNotIn("Chaos Cameo Names", [a["name"] for a in s["addons"] if a["on"]])

    def test_play_waits_for_unbuilt_add_on_changes(self):
        api = self.api()
        first = api.state()["addons"][0]
        s = api.toggle_addon(first["name"], not first["on"])
        self.assertTrue(s["pending"])
        self.assertEqual(api.play()["message"], "Your add-on changes are not built yet. Press Build first.")
        self.assertEqual(self.started, [])
        api.toggle_addon(first["name"], first["on"])                    # back to what was built
        self.assertEqual(api.play()["message"], "")

    def test_flight_recorder_switch(self):
        api = self.api()
        self.assertTrue(api.state()["recorder"])                        # on unless switched off
        user = os.path.dirname(self.mods)
        with open(os.path.join(user, cd.GAME_LOG), "wb") as f:
            f.write(b"[GXREC] f=9 hud.row at 1,2 3x4\n")
        api.play()
        self.assertEqual(self.started[-1][1]["env"].get("GX_REC"), "1")
        self.assertEqual(len(os.listdir(os.path.join(user, cd.RECORDER_DIR))), 1)
        again = self.api()
        self.assertFalse(again.set_recorder(False)["recorder"])
        self.assertFalse(self.api().state()["recorder"])                # remembered on disk
        again.play()
        self.assertNotIn("GX_REC", self.started[-1][1]["env"])

    def test_strike_warnings_row(self):
        api = self.api()
        self.assertEqual(api.state()["strikes"], {"on": True, "seconds": 60, "attacks": True, "choices": [30, 60, 90, 120]})
        s = api.set_strikes("seconds", 120)
        s = api.set_strikes("on", False)
        self.assertEqual((s["strikes"]["on"], s["strikes"]["seconds"], s["message"]), (False, 120, ""))
        self.assertEqual(api.set_strikes("seconds", 7)["message"], "That is not a strike warning choice.")
        self.is_running = True
        s = api.set_strikes("on", True)
        self.assertEqual((s["strikes"]["on"], s["message"]), (False, cd.CLOSE_FIRST))

    def test_names_row(self):
        api = self.api()
        s = api.state()
        self.assertEqual((s["names"]["names"], s["names"]["badges"], s["names"]["size"], s["names"]["sizes"]),
                         (True, True, 100, [60, 80, 100, 120, 140, 160]))
        s = api.set_names("badges", False)
        s = api.set_names("size", 120)
        self.assertEqual((s["names"]["badges"], s["names"]["size"], s["message"]), (False, 120, ""))
        self.assertEqual(api.set_names("size", 7)["message"], "That is not a names choice.")
        self.is_running = True
        s = api.set_names("names", False)
        self.assertEqual((s["names"]["names"], s["message"]), (True, cd.CLOSE_FIRST))

    def test_faction_girls_switches_and_pictures(self):
        from PIL import Image
        pics = os.path.join(self.root, "my girls")
        os.makedirs(pics)
        Image.new("RGBA", (64, 64), (1, 2, 3, 255)).save(os.path.join(pics, "gla_happy.png"), "PNG")
        self.put(os.path.join(pics, "readme.txt"))
        api = self.api(folder_picker=lambda: pics)
        g = api.state()["girls"]
        self.assertEqual((g["on"], g["good_news"], g["have"], g["note"]), (True, True, [], ""))
        self.assertFalse(api.set_girls(False)["girls"]["on"])
        self.assertFalse(api.set_girl_news(False)["girls"]["good_news"])
        self.assertTrue(g["tips"])
        self.assertFalse(api.set_girl_tips(False)["girls"]["tips"])
        self.assertTrue(api.set_girl_tips(True)["girls"]["tips"])
        self.assertTrue(g["reminders"] and g["comfort"])
        self.assertFalse(api.set_girl_reminders(False)["girls"]["reminders"])
        self.assertFalse(api.set_girl_comfort(False)["girls"]["comfort"])
        self.assertEqual((g["place"], g["places"]), ("bar", ["bar", "right", "left"]))
        self.assertEqual(api.set_girl_place("right")["girls"]["place"], "right")
        self.assertFalse(g["voices"])
        self.assertEqual(api.state()["steps"], {"now": 60, "have": [60]})
        self.assertIn("30", api.set_steps(30)["message"])
        self.assertEqual(api.state()["guard"], {"mode": "plain", "choices": ["plain", "close", "hold"]})
        self.assertEqual(api.set_guard("hold")["guard"]["mode"], "hold")
        self.assertEqual(api.set_guard("plain")["guard"]["mode"], "plain")
        self.assertIs(api.state()["escort"], True)
        self.assertIs(api.set_escort(False)["escort"], False)
        self.assertIs(api.state()["unit_stances"], True)
        self.assertIs(api.set_unit_stances(False)["unit_stances"], False)
        self.assertIs(api.state()["capture_bar"], True)
        self.assertIs(api.set_capture_bar(False)["capture_bar"], False)
        self.assertEqual(api.state()["unit_lines"]["air"], "selected")
        self.assertEqual(api.set_unit_line("air", "all")["unit_lines"]["air"], "all")
        self.assertIs(api.set_unit_line("orders", False)["unit_lines"]["orders"], False)
        self.assertIs(api.state()["rally_remove"], True)
        self.assertIs(api.set_rally_remove(False)["rally_remove"], False)
        self.assertIs(api.state()["news_feed"], True)
        self.assertIs(api.set_news_feed(False)["news_feed"], False)
        self.assertIs(api.state()["map_counts"], True)
        self.assertIs(api.set_map_counts(False)["map_counts"], False)
        self.assertIs(api.state()["online_play"], False)
        self.assertIs(api.set_online_play(True)["online_play"], True)
        self.assertIs(api.state()["scene_skip"], True)
        self.assertIs(api.set_scene_skip(False)["scene_skip"], False)

        self.assertIs(api.state()["groups_all_fire"], True)
        self.assertIs(api.set_groups_all_fire(False)["groups_all_fire"], False)
        self.assertIs(api.state()["fair_eyes"], False)
        self.assertIs(api.set_fair_eyes(True)["fair_eyes"], True)
        self.assertIs(api.state()["rebuild_lost"], True)
        self.assertIs(api.set_rebuild_lost(False)["rebuild_lost"], False)
        self.assertIs(api.state()["order_queue"], True)
        self.assertIs(api.set_order_queue(False)["order_queue"], False)
        self.assertIs(api.state()["shift_build"], True)
        self.assertIs(api.set_shift_build(False)["shift_build"], False)
        self.assertIs(api.state()["rally_all"], True)
        self.assertIs(api.set_rally_all(False)["rally_all"], False)
        self.assertIs(api.state()["rally_inside"], True)
        self.assertIs(api.set_rally_inside(False)["rally_inside"], False)
        self.assertIs(api.state()["repeat_build"], True)
        self.assertIs(api.set_repeat_build(False)["repeat_build"], False)
        self.assertEqual(api.state()["promotion"]["speed"], 100)
        self.assertEqual(api.set_promotion_speed(200)["promotion"]["speed"], 200)
        self.assertEqual(api.state()["auto_save"]["minutes"], 5)
        self.assertEqual(api.set_auto_save(0)["auto_save"]["minutes"], 0)
        self.assertIs(api.state()["quick_save"], True)
        self.assertIs(api.set_quick_save(False)["quick_save"], False)
        self.assertIs(api.state()["subtitles"], False)
        self.assertIs(api.set_subtitles(True)["subtitles"], True)
        self.assertIs(api.set_subtitles(False)["subtitles"], False)
        self.assertIs(api.state()["subtitle_box"], True)
        self.assertIs(api.set_subtitle_box(False)["subtitle_box"], False)
        self.assertIs(api.state()["subtitles_eva"], False)
        self.assertIs(api.set_subtitles_eva(True)["subtitles_eva"], True)
        self.assertNotIn("objectives", api.state())                     # retired: the game always shows the list
        self.assertIs(api.state()["aim_circles"], True)
        self.assertIs(api.set_aim_circles(False)["aim_circles"], False)
        self.assertIs(api.set_aim_circles(True)["aim_circles"], True)
        self.assertIs(api.state()["tooltip_card"], True)
        self.assertIs(api.set_tooltip_card(False)["tooltip_card"], False)
        self.assertIs(api.set_tooltip_card(True)["tooltip_card"], True)
        self.assertEqual(api.state()["card_size"], {"size": "compact", "choices": ["large", "tight", "compact", "small"]})
        self.assertEqual(api.set_card_size("large")["card_size"]["size"], "large")
        self.assertEqual(api.state()["build_tabs"], "symbols")
        self.assertEqual(api.set_build_tabs("words")["build_tabs"], "words")
        self.assertEqual(api.state()["selection_box"], "units")
        self.assertEqual(api.set_selection_box("kinds")["selection_box"], "kinds")
        self.assertIs(api.state()["tooltip_girl"], True)
        self.assertIs(api.set_tooltip_girl(False)["tooltip_girl"], False)
        self.assertIs(api.set_tooltip_girl(True)["tooltip_girl"], True)
        self.assertIsInstance(api.state()["setting_pictures"], list)
        self.assertEqual(api.setting_picture("no such row"), "")
        look = lambda s, key: next(r["value"] for r in s["looks"] if r["key"] == key)
        self.assertEqual((look(api.state(), "NewFire"), look(api.state(), "Rain")), (1, 0))
        self.assertEqual(look(api.set_battle_look("NewFire", 0), "NewFire"), 0)
        self.assertEqual(look(api.set_battle_look("SmoothFog", 1.0), "SmoothFog"), 1)       # the page's numbers may arrive as floats
        self.assertEqual({r["value"] for r in api.set_all_battle_looks(False)["looks"] if r["key"] != "CameraShakeStrength"}, {0})
        self.assertEqual(look(api.set_all_battle_looks(True), "SmoothFog"), 2)
        self.assertEqual(api.state()["first_person"], [])                     # this game does not know the page
        with open(os.path.join(api._run_dir, cd.EXE), "ab") as f:
            f.write(b"\0".join([b""] + [r[1].encode() for r in cd.FIRST_PERSON if not r[1].startswith("Drive")] + [b""]))
        person = lambda s, key: next(r["value"] for r in s["first_person"] if r["key"] == key)
        self.assertEqual(len(api.state()["first_person"]), 16)
        self.assertEqual(person(api.set_first_person("PlaySoldier", False), "PlaySoldier"), 0)
        self.assertEqual(person(api.set_first_person("FirstPersonMouse", 140.0), "FirstPersonMouse"), 140)
        self.assertNotEqual(api.set_first_person("FirstPersonMouse", 1.5)["message"], "")
        s = api.reset_first_person()
        self.assertEqual((person(s, "PlaySoldier"), person(s, "FirstPersonMouse"), s["message"]), (1, 100, ""))
        self.assertEqual(api.state()["salvage"], {"on": False, "cost": 4000, "seconds": 60})
        self.assertIs(api.set_salvage(True)["salvage"]["on"], True)
        self.assertIs(api.set_salvage(False)["salvage"]["on"], False)
        self.assertIs(api.state()["supply_warn"], True)
        self.assertIs(api.set_supply_warn(False)["supply_warn"], False)
        self.assertTrue(api.set_girl_voices(True)["girls"]["voices"])
        self.assertFalse(api.set_girl_voices(False)["girls"]["voices"])
        s = api.choose_girls_folder()
        self.assertEqual((s["girls"]["have"], s["message"]), (["gla_happy"], ""))
        self.assertEqual(s["girls"]["note"], "1 picture taken, 1 file left out: readme.txt")
        self.is_running = True
        s = api.set_girls(True)
        self.assertEqual((s["girls"]["on"], s["message"]), (False, cd.CLOSE_FIRST))
        self.assertEqual(api.choose_girls_folder()["message"], cd.CLOSE_FIRST)
        self.is_running = False
        self.assertEqual(self.api(folder_picker=lambda: None).choose_girls_folder()["message"], "")     # the dialog was closed

    def test_range_rings_switch(self):
        api = self.api()
        self.assertTrue(api.state()["rings"])
        s = api.set_rings(False)
        self.assertEqual((s["rings"], s["message"]), (False, ""))
        self.is_running = True
        s = api.set_rings(True)
        self.assertEqual((s["rings"], s["message"]), (False, cd.CLOSE_FIRST))

    def test_ring_look_choice(self):
        api = self.api()
        self.assertEqual(api.state()["ring_look"], {"look": "Classic", "choices": ["Classic", "Lite", "Busy", "hud-glow", "bar-scope", "scope-ruler", "scope-lock", "dash-glow", "spokes", "zone", "soft-zone", "radar"], "names": {c: cd.RING_LOOK_NAMES.get(c, c) for c in cd.RING_LOOKS}, "ready": False})
        s = api.set_ring_look("Busy")
        self.assertEqual((s["ring_look"]["look"], s["message"]), ("Busy", ""))
        self.assertEqual(api.set_ring_look("Neon")["message"], "The ring look can be: Classic, Lite, Busy, A HUD Glow, B Bar Scope, C Scope Ruler, D Scope Lock, E Dash Glow, F Spokes, G Zone, H Soft Zone, I Radar.")
        self.is_running = True
        s = api.set_ring_look("Lite")
        self.assertEqual((s["ring_look"]["look"], s["message"]), ("Busy", cd.CLOSE_FIRST))

    def test_font_folder_then_font_then_game_default(self):
        fonts = os.path.join(self.root, "My Fonts")
        os.makedirs(fonts)
        for name in ("B.ttf", "a.otf"):
            self.put(os.path.join(fonts, name))
        api = self.api(folder_picker=lambda: fonts)
        self.assertEqual(api.state()["font"], {"file": "", "name": "", "folder": "", "fonts": []})
        s = api.choose_font_folder()
        self.assertEqual((s["font"]["folder"], s["font"]["fonts"]), (fonts, ["a.otf", "B.ttf"]))
        s = api.set_font("B.ttf")
        self.assertEqual((s["font"]["name"], s["font"]["file"], s["message"]), ("B.ttf", os.path.join(fonts, "B.ttf"), ""))
        self.assertIn("not a font file of that folder", api.set_font("..\\cfg.yaml")["message"])
        self.assertEqual(self.api().state()["font"]["folder"], fonts)       # remembered for the next start
        s = api.set_font("")
        self.assertEqual((s["font"]["name"], s["font"]["file"], s["font"]["fonts"]), ("", "", ["a.otf", "B.ttf"]))
        self.is_running = True
        self.assertEqual(api.set_font("B.ttf")["message"], cd.CLOSE_FIRST)

    def test_folder_dialog_closed_keeps_the_folder(self):
        api = self.api(folder_picker=lambda: None)
        s = api.choose_font_folder()
        self.assertEqual((s["font"]["folder"], s["message"]), ("", ""))

    def test_open_settings_starts_vanguards_launcher(self):
        api = self.api()
        self.assertEqual(api.open_settings()["message"], "")
        self.assertEqual(self.started[0][0], [self.official])
        self.assertIs(api.state()["official_launcher"], True)
        os.remove(self.official)
        self.assertIs(api.state()["official_launcher"], False)
        self.assertEqual(api.open_settings()["message"], "Vanguard's own launcher is not installed here.")

    def test_restart_starts_the_copy_that_takes_this_ones_place(self):
        api = self.api()
        self.assertEqual(api.restart()["message"], "")
        self.assertEqual(self.started[-1][0], desk_app.restart_command())
        self.assertEqual(self.started[-1][0][-1], "--restart")

    def test_saves_in_the_state_and_their_folder_opens(self):
        api = self.api()
        self.assertEqual(api.state()["saves"], {"found": False, "rows": []})
        self.assertEqual(api.open_folder("saves")["message"], "That folder is not there.")
        os.makedirs(os.path.join(self.root, "Docs", "Save"))
        self.put(os.path.join(self.root, "Docs", "Save", "00000001.sav"), b"junk")
        self.assertEqual([(r["file"], r["read"], r["mod"]) for r in api.state()["saves"]["rows"]], [("00000001.sav", False, "")])
        api.open_folder("saves")
        self.assertEqual(self.opened, [os.path.join(self.root, "Docs", "Save")])

    def test_maps_in_the_state_and_one_opens(self):
        os.makedirs(os.path.join(self.maps, "China01 Chaos Tank"))
        api = self.api()
        page = api.state()["maps"]
        self.assertEqual((page["count"], page["groups"][0]["title"]), (1, "China: Tank"))
        api.open_map("China01 Chaos Tank")
        self.assertEqual(self.opened, [os.path.join(self.maps, "China01 Chaos Tank")])
        self.assertEqual(api.open_map("..\\Mods")["message"], "That folder is not there.")
        self.assertEqual(len(self.opened), 1)

    def test_sound_and_controls_rows(self):
        docs = os.path.dirname(self.maps)
        self.put(os.path.join(docs, "Options.ini"), b"MusicVolume = 70\r\nUseAlternateMouse = yes\r\n")
        api = self.api()
        o = api.state()["options"]
        self.assertEqual((o["music"], o["right_click"], o["sounds"]), (70, True, None))
        o = api.set_option("music", 20)["options"]
        self.assertEqual(o["music"], 20)
        self.assertEqual(api.set_option("music", 500)["message"], cd.NOT_OPTION)
        self.is_running = True
        self.assertEqual(api.set_option("right_click", False)["message"], cd.CLOSE_FIRST)
        self.assertTrue(api.state()["options"]["right_click"])

    def test_screenshots_and_map_pictures(self):
        from PIL import Image
        docs = os.path.dirname(self.maps)
        os.makedirs(os.path.join(docs, "Screenshots"))
        os.makedirs(os.path.join(self.maps, "China01 Chaos Tank"))
        Image.new("RGB", (640, 400), (9, 9, 9)).save(os.path.join(docs, "Screenshots", "sshot_1.png"))
        Image.new("RGB", (128, 128), (9, 9, 9)).save(os.path.join(self.maps, "China01 Chaos Tank", "China01 Chaos Tank.tga"))
        api = self.api()
        shots = api.state()["shots"]
        self.assertEqual((shots["count"], shots["rows"][0]["file"]), (1, "sshot_1.png"))
        self.assertTrue(api.shot_picture("sshot_1.png").startswith("data:image/jpeg;base64,"))
        self.assertTrue(api.shot_picture("sshot_1.png", True).startswith("data:image/jpeg;base64,"))
        self.assertTrue(api.map_picture("China01 Chaos Tank").startswith("data:image/jpeg;base64,"))
        self.assertEqual((api.shot_picture("..\\Options.ini"), api.map_picture("..")), ("", ""))
        self.assertEqual(sorted(n[:4] for n in os.listdir(os.path.join(os.path.dirname(self.settings), "pictures"))), ["map-", "shot", "shot"])
        api.open_shot("sshot_1.png")
        api.open_folder("shots")
        self.assertEqual(self.opened, [os.path.join(docs, "Screenshots", "sshot_1.png"), os.path.join(docs, "Screenshots")])
        for bad in ("gone.png", "notes.txt", "..\\Options.ini"):
            self.assertEqual(api.open_shot(bad)["message"], "That picture is not there.")
        self.assertEqual(len(self.opened), 2)

    def test_replays_in_the_state(self):
        import struct
        docs = os.path.dirname(self.maps)
        os.makedirs(os.path.join(docs, "ArchivedReplays"))
        os.makedirs(os.path.join(self.maps, "Quarry8ZHv1"))
        self.put(os.path.join(docs, "ArchivedReplays", "20261224_114513.rep"), b"GENS34" + struct.pack("<III", 500, 620, 1) + b"\x00" * 20
                 + b"M=03userdata/maps/quarry8zhv1;MC=1;S=HME,0:CH,1:X:;")
        api = self.api()
        row = api.state()["replays"]["rows"][0]
        self.assertEqual((row["map"], row["seconds"], row["players"], row["computers"]), ("Quarry8ZHv1", 120, ["ME"], ["Hard"]))
        api.open_folder("replays")
        self.assertEqual(self.opened, [os.path.join(docs, "ArchivedReplays")])

    def test_mission_notes_on_the_maps_page(self):
        notes = os.path.join(self.root, "notes")
        os.makedirs(os.path.join(notes, "China Chaos Tank"))
        note = os.path.join(notes, "China Chaos Tank", "China02 - Scout Report.md")
        self.put(note)
        for n in ("China02 Chaos Tank", "China02 Chaos Nuke", "China03 Chaos Tank"):
            os.makedirs(os.path.join(self.maps, n))
        api = self.api(folder_picker=lambda: notes)
        maps = api.state()["maps"]
        self.assertEqual((maps["notes"], {r["guide"] for g in maps["groups"] for r in g["rows"]}), ({"folder": "", "count": 0}, {""}))
        self.assertEqual(api.open_guide("China02 Chaos Tank")["message"], "That map has no note.")
        maps = api.choose_guides_folder()["maps"]
        self.assertEqual(maps["notes"], {"folder": notes, "count": 1})
        self.assertEqual({r["folder"]: r["guide"] for g in maps["groups"] for r in g["rows"]},
                         {"China02 Chaos Nuke": "Tank", "China02 Chaos Tank": "own", "China03 Chaos Tank": ""})
        api.open_guide("China02 Chaos Tank")
        api.open_guide("China02 Chaos Nuke")
        self.assertEqual(self.opened, [note, note])
        for bad in ("China03 Chaos Tank", "..", "Not There"):
            self.assertEqual(api.open_guide(bad)["message"], "That map has no note.")
        self.assertEqual(self.api().state()["maps"]["notes"]["folder"], notes)            # kept in the settings
        self.api(obsidian=lambda: True).open_guide("China02 Chaos Tank")
        self.assertTrue(self.opened[-1].startswith("obsidian://open?path="))
        self.assertEqual(self.api(folder_picker=lambda: "").choose_guides_folder()["maps"]["notes"]["folder"], notes)   # cancelled

    def test_a_screenshot_goes_to_the_recycle_bin(self):
        docs = os.path.dirname(self.maps)
        os.makedirs(os.path.join(docs, "Screenshots"))
        for n in ("sshot_1.png", "sshot_2.jpg"):
            self.put(os.path.join(docs, "Screenshots", n))
        self.put(os.path.join(docs, "Options.ini"))
        api = self.api()
        s = api.remove_shot("sshot_1.png")
        self.assertEqual((s["message"], [r["file"] for r in s["shots"]["rows"]]), ("", ["sshot_2.jpg"]))
        self.assertEqual(self.binned, [os.path.join(docs, "Screenshots", "sshot_1.png")])
        for bad in ("sshot_1.png", "..\\Options.ini", "Options.ini", "", None):
            self.assertEqual(api.remove_shot(bad)["message"], "That picture is not there.")
        self.assertEqual(len(self.binned), 1)
        self.assertTrue(os.path.isfile(os.path.join(docs, "Options.ini")))

        def refuses(path):
            raise cd.DeskError("Windows did not move the picture to the Recycle Bin.")
        s = self.api(recycler=refuses).remove_shot("sshot_2.jpg")
        self.assertEqual((s["message"], s["shots"]["count"]), ("Windows did not move the picture to the Recycle Bin.", 1))

    def test_whats_new_keeps_a_tick_beside_the_settings(self):
        api = self.api()
        first = api.state()["news"]["groups"][0]["rows"][0]["id"]
        s = api.set_news_tick(first, "problem", "looks wrong")
        self.assertEqual((s["news"]["problem"], s["message"]), (1, ""))
        row = self.api().state()["news"]["groups"][0]["rows"][0]
        self.assertEqual((row["state"], row["note"]), ("problem", "looks wrong"))
        self.assertTrue(os.path.isfile(os.path.join(os.path.dirname(self.settings), "news_ticks.json")))
        self.assertEqual(api.set_news_tick(first, "")["news"]["problem"], 0)
        self.assertEqual(api.set_news_tick(first, "maybe")["message"], "That is not a thing to tick.")

    def test_problem_report_packs_a_zip_and_opens_its_folder(self):
        docs = os.path.dirname(self.maps)
        self.put(os.path.join(docs, "generals-stderr.log"))
        self.put(os.path.join(self.run, "BUILD.txt"))
        opened = []
        api = self.api(opener=opened.append)
        self.assertEqual(api.state()["report"], {"note": ""})
        s = api.problem_report()
        folder = os.path.join(docs, cd.REPORT_DIR)
        self.assertEqual((s["message"], opened), ("", [folder]))
        self.assertEqual(len(os.listdir(folder)), 1)
        self.assertRegex(s["report"]["note"], r"^problem-\d{4}-\d\d-\d\d-\d{6}\.zip, \d files, \d+ KB$")

    def test_report_to_claude_packs_asks_and_shows_the_answer(self):
        docs = os.path.dirname(self.maps)
        self.put(os.path.join(docs, "generals-stderr.log"))
        api = self.api(opener=lambda f: None)
        self.assertEqual(api.state()["claude"]["state"], "idle")
        self.assertIn("Type what happened", api.report_to_claude("  ")["message"])
        asked, later = [], []
        api._claude_ask = lambda folder, words: asked.append((folder, words)) or {"answer": "What I found\nA crash.", "cost": 0.2104, "file": ""}
        api._claude_start = later.append
        s = api.report_to_claude("it froze")
        self.assertEqual((s["message"], s["claude"]["state"], asked), ("", "busy", []))
        self.assertIn("still reading", api.report_to_claude("again")["message"])
        later[0]()
        c = api.state()["claude"]
        self.assertEqual((c["state"], c["answer"], asked[0][1]), ("done", "What I found\nA crash.", "it froze"))
        self.assertRegex(c["note"], r"^problem-\d{4}-\d\d-\d\d-\d{6}, about \$0\.21 of your Claude plan$")
        self.assertTrue(os.path.isfile(os.path.join(c["folder"], "words.txt")))

        def fails(folder, words):
            raise cd.DeskError("Claude did not answer in 10 minutes.")
        api._claude_ask, api._claude_start = fails, lambda work: work()
        c = api.report_to_claude("again")["claude"]
        self.assertEqual((c["state"], c["answer"]), ("failed", "Claude did not answer in 10 minutes."))

    def test_problem_report_with_nothing_to_pack_says_so(self):
        s = self.api(opener=lambda f: None).problem_report()
        self.assertIn("nothing to pack", s["message"])

    def test_ticks_backup_and_several_screenshots(self):
        docs = os.path.dirname(self.maps)
        os.makedirs(os.path.join(self.maps, "China01 Chaos Tank"))
        os.makedirs(os.path.join(docs, "Screenshots"))
        os.makedirs(os.path.join(docs, "Save"))
        for n in (os.path.join("Screenshots", "a.png"), os.path.join("Screenshots", "b.png"), "Options.ini", os.path.join("Save", "1.sav")):
            self.put(os.path.join(docs, n))
        api = self.api()
        row = lambda s: s["maps"]["groups"][0]["rows"][0]                              # noqa: E731
        self.assertFalse(row(api.state())["done"])
        self.assertTrue(row(api.set_map_done("China01 Chaos Tank", True))["done"])
        self.assertTrue(row(self.api().state())["done"])                               # kept beside the settings
        self.assertFalse(row(api.set_map_done("China01 Chaos Tank", False))["done"])
        self.assertEqual(api.set_map_done("Not There", True)["message"], "That folder is not there.")
        self.assertEqual(api.set_map_done("China01 Chaos Tank", "yes")["message"], "That is not a mission to tick.")
        s = api.state()["backups"]
        self.assertEqual((s["count"], s["note"]), (0, ""))
        s = api.backup()
        self.assertEqual((s["message"], s["backups"]["count"]), ("", 1))
        self.assertTrue(s["backups"]["note"].startswith("2 files copied to 20"))
        self.assertEqual(sorted(os.listdir(os.path.join(s["backups"]["folder"], s["backups"]["last"]))), ["Options.ini", "Save"])
        api.open_folder("backups")
        self.assertEqual(self.opened, [s["backups"]["folder"]])
        s = api.remove_shots(["a.png", "b.png"])
        self.assertEqual((s["message"], s["shots"]["count"], len(self.binned)), ("", 0, 2))
        self.assertEqual(api.remove_shots(["a.png"])["message"], "0 moved to the Recycle Bin, 1 stayed. That picture is not there.")
        self.assertEqual(api.remove_shots([])["message"], "No pictures were picked.")

    def test_open_folder(self):
        api = self.api()
        api.open_folder("mod")
        api.open_folder("maps")
        self.assertEqual(self.opened, [os.path.join(self.mods, vm.MOD_NAME), self.maps])
        api.pick_mod(cd.ZERO_HOUR)
        self.assertEqual(api.open_folder("mod")["message"], "That folder is not there.")
        api.open_folder("C:\\Windows")                                   # anything else is the maps folder
        self.assertEqual(self.opened[-1], self.maps)

    def test_open_folder_of_a_row_that_shows_a_path(self):
        from PIL import Image
        pics, fonts, notes = (os.path.join(self.root, n) for n in ("my girls", "my fonts", "my notes"))
        for d in (pics, fonts, notes):
            os.makedirs(d)
        source = os.path.join(pics, "gla_happy.png")
        Image.new("RGBA", (64, 64), (1, 2, 3, 255)).save(source, "PNG")
        api = self.api()
        for kind in ("picture", "picture-gla", "girls", "font", "notes"):       # nothing chosen yet: nothing to open
            self.assertEqual(api.open_folder(kind)["message"], "That folder is not there.", kind)
        self.assertEqual(self.opened, [])
        api = self.api(picker=lambda: source, folder_picker=lambda: pics)
        api.choose_picture()
        api.choose_picture("gla")
        api.choose_girls_folder()
        self.api(folder_picker=lambda: fonts).choose_font_folder()
        self.api(folder_picker=lambda: notes).choose_guides_folder()
        api = self.api()
        for kind in ("picture", "picture-gla", "girls", "font", "notes"):
            self.assertEqual(api.open_folder(kind)["message"], "", kind)
        self.assertEqual(self.opened, [pics, pics, pics, fonts, notes])          # a picture opens the folder it is in
        self.assertEqual(api.open_folder("picture-usa")["message"], "That folder is not there.")    # no picture for that side
        self.assertEqual(api.open_folder("picture-boss")["message"], "That folder is not there.")


class FirstCopyTests(unittest.TestCase):
    class Windows:
        def __init__(self, there, window=7, visible=True, small=False):
            self.there, self.window, self.is_visible, self.is_small, self.did = there, window, visible, small, []

        def mark(self, name):
            return 1, self.there

        def find(self, title):
            return self.window

        def visible(self, window):
            return self.is_visible

        def small(self, window):
            return self.is_small

        def show(self, window, how):
            self.did.append(("show", how))

        def front(self, window):
            self.did.append(("front",))

    def ask(self, w, running=False):
        return desk_app.first_copy(windows=w, running=lambda: running, sleep=lambda s: w.did.append(("wait",))), w.did

    def test_the_first_copy_goes_on(self):
        self.assertEqual(self.ask(self.Windows(False)), (True, []))

    def test_a_second_copy_brings_the_first_forward_and_ends(self):
        self.assertEqual(self.ask(self.Windows(True)), (False, [("front",)]))
        self.assertEqual(self.ask(self.Windows(True, small=True)), (False, [("show", 9), ("front",)]))

    def test_hidden_for_a_game_stays_hidden_and_hidden_without_a_game_is_shown(self):
        self.assertEqual(self.ask(self.Windows(True, visible=False), running=True), (False, []))
        self.assertEqual(self.ask(self.Windows(True, visible=False), running=False), (False, [("show", 5), ("front",)]))

    def test_two_starts_at_once_the_second_waits_for_the_first_window(self):
        w = self.Windows(True, window=0)
        seen = []

        def find(title):
            seen.append(title)
            return 7 if len(seen) >= 3 else 0
        w.find = find
        self.assertEqual(self.ask(w), (False, [("wait",), ("wait",), ("front",)]))

    def test_no_window_or_a_failure_lets_this_copy_open(self):
        self.assertEqual(self.ask(self.Windows(True, window=0)), (True, [("wait",)] * 20))

        class Broken:
            def mark(self, name):
                raise OSError("no")
        self.assertTrue(desk_app.first_copy(windows=Broken()))

    def test_windows_own_taskbar_copies_of_the_title_are_not_field_desk(self):
        """Seen 2027-01-02: the taskbar keeps windows with the same title, ahead of ours. Restart asked one of those to
        close, and the new Field Desk gave up without a word."""
        proxy, ours = "Windows.Internal.Shell.TabProxyWindow", "WindowsForms10.Window.8.app.0.aec740_r22_ad1"

        def find(*classes):
            class User32:
                def FindWindowW(self, kind, title):
                    return 1 if classes else None

                def FindWindowExW(self, parent, after, kind, title):
                    at = (after or 0) + 1                                   # window n has the n-th class
                    return at if title == "Field Desk" and at <= len(classes) else None

                def GetClassNameW(self, window, text, size):
                    text.value = classes[window - 1]
            w = desk_app._Windows.__new__(desk_app._Windows)
            w._u = User32()
            return w.find("Field Desk")
        self.assertEqual(find(proxy, proxy, ours), 3)
        self.assertEqual(find(ours, proxy), 1)
        self.assertFalse(find(proxy, proxy))
        self.assertFalse(find())

    def test_restart_asks_the_open_one_to_close_and_takes_its_place(self):
        w = self.Windows(True)
        left = [7, 7, 0]                                # the window is there, still there, then gone
        w.find = lambda title: left.pop(0) if left else 0
        w.close = lambda window: w.did.append(("close", window))
        before = len(desk_app._one)
        self.assertTrue(desk_app.close_other(windows=w, sleep=lambda s: w.did.append(("wait",))))
        self.assertEqual(w.did, [("close", 7), ("wait",), ("wait",)])
        self.assertEqual(len(desk_app._one), before + 1)        # the one-window mark is the new copy's now
        del desk_app._one[before:]

    def test_restart_with_none_open_just_opens_and_one_that_will_not_close_is_left_alone(self):
        w = self.Windows(False, window=0)
        w.close = lambda window: w.did.append(("close", window))
        before = len(desk_app._one)
        self.assertTrue(desk_app.close_other(windows=w, sleep=lambda s: None))
        self.assertEqual(w.did, [])
        del desk_app._one[before:]
        stuck = self.Windows(True)
        stuck.close = lambda window: stuck.did.append(("close", window))
        self.assertFalse(desk_app.close_other(windows=stuck, sleep=lambda s: None, waits=3))
        self.assertEqual(len(desk_app._one), before)

        class Broken:
            def find(self, title):
                raise OSError("no")
        self.assertTrue(desk_app.close_other(windows=Broken()))

    def test_the_restart_command_starts_this_program_without_a_console(self):
        with tempfile.TemporaryDirectory() as d:
            python = os.path.join(d, "python.exe")
            self.assertEqual(desk_app.restart_command(python, "app.py"), [python, "-I", "app.py", "--restart"])
            open(os.path.join(d, "pythonw.exe"), "w").close()
            self.assertEqual(desk_app.restart_command(python, "app.py"),
                             [os.path.join(d, "pythonw.exe"), "-I", "app.py", "--restart"])
        self.assertTrue(desk_app.restart_command()[2].endswith("app.py"))

    def test_the_real_calls_answer(self):
        self.assertTrue(desk_app.first_copy(name="Local\\FieldDesk.Test." + str(os.getpid())))
        w = desk_app._Windows()
        self.assertEqual(w.mark("Local\\FieldDesk.Test." + str(os.getpid()))[1], True)
        self.assertFalse(w.find("No window has this title 9d2c"))


class BarPickerTests(unittest.TestCase):
    """The Bottom bar cards are the bar add-ons only: no card for the mod's own bar."""

    def test_no_card_for_the_mods_own_bar(self):
        with open(os.path.join(os.path.dirname(desk_app.__file__), "ui", "app.js"), encoding="utf-8") as f:
            app = f.read()
        self.assertNotIn("own bar", app)
        self.assertNotIn("The bar the mod ships with", app)
        self.assertIn('var PICKERS = { "Bottom bar": true };', app)


class RowIconTests(unittest.TestCase):
    """The icons of the Settings rows: ROW_ICONS in ui/app.js names drawings that ui/icons.js must have."""

    @staticmethod

    def ui(name):
        with open(os.path.join(os.path.dirname(desk_app.__file__), "ui", name), encoding="utf-8") as f:
            return f.read()

    def test_every_row_icon_has_a_drawing(self):
        app, icons = self.ui("app.js"), self.ui("icons.js")
        drawn = set(re.findall(r'^    "([\w-]+)": \'<', icons, re.M))
        table = re.search(r"var ROW_ICONS = \{(.*?)\n  \};", app, re.S).group(1)
        rows = re.findall(r'^    "([^"]+)": "([\w-]+)",?$', table, re.M)
        lines = [r for r in table.splitlines() if r.strip() and not r.strip().startswith("//")]
        self.assertEqual(len(rows), len(lines))                      # the pattern read every line of the table
        self.assertGreater(len(rows), 70)
        self.assertEqual(len(rows), len({name for name, _ in rows}))
        others = re.search(r'var PATCH_ICON = "([\w-]+)", NO_ICON = "([\w-]+)";', app).groups()
        self.assertEqual(sorted(({icon for _, icon in rows} | set(others)) - drawn), [])

    def test_every_folded_row_is_a_row(self):
        """SET_ONCE, the rows behind a "More" line: a name that is not in ROW_ICONS would fold nothing."""
        app = self.ui("app.js")
        known = set(re.findall(r'^    "([^"]+)": "', re.search(r"var ROW_ICONS = \{(.*?)\n  \};", app, re.S).group(1), re.M))
        table = re.search(r"var SET_ONCE = \[(.*?)\n  \];", app, re.S).group(1)
        rows = re.findall(r'^    "([^"]+)",?$', table, re.M)
        self.assertEqual(len(rows), len([r for r in table.splitlines() if r.strip()]))
        self.assertGreater(len(rows), 10)
        self.assertEqual((len(rows), sorted(set(rows) - known)), (len(set(rows)), []))

    def test_every_settings_page_has_its_button_and_its_box(self):
        app, page = self.ui("app.js"), self.ui("index.html")
        sections = re.findall(r'"(\w+)"', re.search(r"var SECTIONS = \[(.*?)\];", app, re.S).group(1))
        self.assertEqual(re.findall(r'id="section-(\w+)"', page), sections)                  # the side menu's order
        self.assertEqual([s for s in sections if f'<div id="settings-{s}">' not in page], [])
        self.assertIn("screen", sections)                                    # the old page's id still opens one


if __name__ == "__main__":
    unittest.main()
