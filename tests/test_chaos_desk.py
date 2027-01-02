import json
import os
import re
import tempfile
import unittest

from tools import bigfile, chaos_desk as cd, vanguard_mod as vm

YAML = """FirstStart: false
Modifications:
- IsSelected: true
  Name: Shockwave Chaos Mod
  DependenceName: ''
Addons:
- IsSelected: true
  ModificationVersions:
  - IsSelected: true
    Name: Ctrl Bar Pro
  Name: Ctrl Bar Pro
  DependenceName: Shockwave Chaos Mod
- IsSelected: false
  Name: Chaos Cameo Names
  DependenceName: Shockwave Chaos Mod
- IsSelected: true
  Name: Chaos Zoom Out
  DependenceName: Shockwave Chaos Mod
- IsSelected: true
  Name: Gone Add-on
  DependenceName: Shockwave Chaos Mod
"""


def not_running():
    return False


def running():
    return True


class Folders(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def path(self, *parts):
        return os.path.join(self.root, *parts)

    def write(self, rel, data=b"x"):
        full = self.path(rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as f:
            f.write(data)
        return full


class SettingsTests(Folders):
    def test_defaults_when_there_is_no_file(self):
        self.assertEqual(cd.load_settings(self.path("none", "settings.json")),
                         {"mod": "Shockwave Chaos", "addons": None, "applied": None, "applying": None, "font_folder": None, "recorder": True, "display_mode": "borderless", "max_fps": 0, "cool_card": False, "guides_dir": None, "girls_folder": None, "picture_file": None, "side_picture_files": {}, "keys": {}})

    def test_round_trip(self):
        path = self.path("ChaosDesk", "settings.json")
        cd.save_settings({"mod": "Zero Hour", "addons": ["A"], "applied": ["A"]}, path)
        self.assertEqual(cd.load_settings(path),
                         {"mod": "Zero Hour", "addons": ["A"], "applied": ["A"], "applying": None, "font_folder": None, "recorder": True, "display_mode": "borderless", "max_fps": 0, "cool_card": False, "guides_dir": None, "girls_folder": None, "picture_file": None, "side_picture_files": {}, "keys": {}})
        cd.save_settings({"mod": "Zero Hour", "addons": ["A"], "applied": [], "applying": ["A"]}, path)
        self.assertEqual(cd.load_settings(path)["applying"], ["A"])

    def test_settings_bad_json_gives_defaults(self):
        path = self.write("settings.json", b"{not json")
        self.assertEqual(cd.load_settings(path)["mod"], "Shockwave Chaos")
        with open(path, "w") as f:
            json.dump(["a list"], f)
        self.assertEqual(cd.load_settings(path)["addons"], None)
        with open(path, "w") as f:
            json.dump({"mod": 5, "addons": "x", "applied": [1], "extra": True}, f)
        self.assertEqual(cd.load_settings(path), {"mod": "Shockwave Chaos", "addons": None, "applied": None, "applying": None, "font_folder": None, "recorder": True, "display_mode": "borderless", "max_fps": 0, "cool_card": False, "guides_dir": None, "girls_folder": None, "picture_file": None, "side_picture_files": {}, "keys": {}})


    def test_cool_card_in_the_settings(self):
        path = self.path("ChaosDesk", "settings.json")
        for junk in ("yes", 1, None, []):
            self.write("ChaosDesk\\settings.json", json.dumps({"cool_card": junk}).encode())
            self.assertIs(cd.load_settings(path)["cool_card"], False)
        cd.save_settings({"mod": "Zero Hour", "cool_card": True}, path)
        self.assertIs(cd.load_settings(path)["cool_card"], True)

    def test_max_fps_in_the_settings(self):
        path = self.path("ChaosDesk", "settings.json")
        self.assertEqual(cd.load_settings(path)["max_fps"], 0)
        for junk in ("120", 121, -1, None, True, False, 120.0, [120]):
            self.write("ChaosDesk\\settings.json", json.dumps({"max_fps": junk}).encode())
            self.assertIs(type(cd.load_settings(path)["max_fps"]), int)
            self.assertEqual(cd.load_settings(path)["max_fps"], 0, junk)
        cd.save_settings({"mod": "Zero Hour", "max_fps": 120}, path)
        self.assertEqual(cd.load_settings(path)["max_fps"], 120)

    def test_display_mode_in_the_settings(self):
        self.assertEqual(cd.load_settings(self.path("ChaosDesk", "settings.json"))["display_mode"], "borderless")
        for junk in ("Fullscreen", 3, None, ""):
            self.write("ChaosDesk\\settings.json", json.dumps({"display_mode": junk}).encode())
            self.assertEqual(cd.load_settings(self.path("ChaosDesk", "settings.json"))["display_mode"], "borderless")
        self.write("ChaosDesk\\settings.json", json.dumps({"display_mode": "window"}).encode())
        self.assertEqual(cd.load_settings(self.path("ChaosDesk", "settings.json"))["display_mode"], "window")


class ModTests(Folders):
    def test_list_mods(self):
        os.makedirs(self.path("Mods", "Shockwave Chaos"))
        os.makedirs(self.path("Mods", "Another Mod"))
        self.write("Mods\\notes.txt")
        self.write("Mods\\Shockwave Chaos\\" + vm.MOD_LIST)        # our builder's list: this one is ours
        self.assertEqual(cd.list_mods(self.path("Mods")),
                         [{"name": cd.ZERO_HOUR, "path": None, "ours": False},
                          {"name": "Another Mod", "path": self.path("Mods", "Another Mod"), "ours": False},
                          {"name": "Shockwave Chaos", "path": self.path("Mods", "Shockwave Chaos"),
                           "ours": True}])

    def test_list_mods_no_folder(self):
        self.assertEqual(cd.list_mods(self.path("nothing")), [{"name": cd.ZERO_HOUR, "path": None, "ours": False}])

    def test_details_from_the_list_file(self):
        mod = self.path("Mods", "Chaos")
        self.write("Mods\\Chaos\\V001_a.big", b"12345")
        self.write("Mods\\Chaos\\V002_b.big", b"123")
        self.write("Mods\\Chaos\\V003_c.big", b"1")
        self.write("Mods\\Chaos\\V004_unlisted.big", b"1")
        self.write("Mods\\Chaos\\" + vm.MOD_LIST,
                   b"; comment\r\nV001_a.big | Mod | Chaos 49 | The mod itself\r\nV002_b.big | Mod | Chaos 49 | The mod itself\r\n"
                   b"V003_c.big | Add-ons | Zoom Out\r\nV009_gone.big | Add-ons | Gone | not here\r\nbroken line\r\n")
        os.utime(os.path.join(mod, "V001_a.big"), (1000, 1000))
        os.utime(os.path.join(mod, "V002_b.big"), (3000, 3000))
        os.utime(os.path.join(mod, "V003_c.big"), (2000, 2000))
        os.utime(os.path.join(mod, "V004_unlisted.big"), (500, 500))
        d = cd.mod_details(mod)
        self.assertEqual((d["archives"], d["bytes"], d["built"]), (4, 10, 3000))
        self.assertEqual(d["rows"], [
            {"group": "Mod", "name": "Chaos 49", "note": "The mod itself", "archives": 2},
            {"group": "Add-ons", "name": "Zoom Out", "note": "", "archives": 1},
            {"group": "Other", "name": "V004_unlisted.big", "note": "", "archives": 1}])

    def test_details_without_list_file(self):
        self.write("Mods\\Plain\\b.big", b"12")
        self.write("Mods\\Plain\\A.BIG", b"1")
        self.write("Mods\\Plain\\readme.txt", b"123456")
        d = cd.mod_details(self.path("Mods", "Plain"))
        self.assertEqual((d["archives"], d["bytes"]), (2, 3))
        self.assertEqual(d["rows"], [{"group": "Other", "name": "A.BIG", "note": "", "archives": 1},
                                     {"group": "Other", "name": "b.big", "note": "", "archives": 1}])

    def test_details_empty_folder(self):
        os.makedirs(self.path("Mods", "Empty"))
        self.assertEqual(cd.mod_details(self.path("Mods", "Empty")),
                         {"archives": 0, "bytes": 0, "built": None, "rows": []})

    def test_details_survive_an_archive_that_vanishes(self):
        self.write("Mods\\Busy\\a.big", b"12")
        self.write("Mods\\Busy\\b.big", b"123")
        real = os.stat

        def stat(path, *a, **k):
            if str(path).endswith("a.big"):
                raise FileNotFoundError(path)       # Apply removed it between the listing and the look
            return real(path, *a, **k)

        cd.os.stat = stat
        try:
            d = cd.mod_details(self.path("Mods", "Busy"))
        finally:
            cd.os.stat = real
        self.assertEqual((d["archives"], d["bytes"], [r["name"] for r in d["rows"]]), (1, 3, ["b.big"]))

    def test_details_zero_hour_and_missing_folder(self):
        empty = {"archives": 0, "bytes": 0, "built": None, "rows": []}
        self.assertEqual(cd.mod_details(None), empty)
        self.assertEqual(cd.mod_details(self.path("gone")), empty)


class AddonTests(Folders):
    def setUp(self):
        super().setUp()
        for name in ("Chaos Zoom Out", "Ctrl Bar Pro", "Chaos Cameo Names", "Somebody's"):
            os.makedirs(self.path("GLM", vm.CHAOS, "Addons", name, "1"))
            if name != "Somebody's":
                self.write(os.path.join("GLM", vm.CHAOS, "Addons", name, "1", "!!x.gib"))
        self.write(os.path.join("GLM", vm.CHAOS, "Addons", "stray.txt"))

    def test_list_addons(self):
        self.assertEqual(cd.list_addons(self.root), [
            {"name": "Chaos Cameo Names", "note": vm.ADDON_NOTES["chaos cameo names"], "ready": True},
            {"name": "Chaos Zoom Out", "note": vm.ADDON_NOTES["chaos zoom out"], "ready": True},
            {"name": "Ctrl Bar Pro", "note": vm.ADDON_NOTES["ctrl bar pro"], "ready": True},
            {"name": "Somebody's", "note": "", "ready": False}])          # its version folder holds no archive

    def test_addon_with_two_version_folders_is_not_ready(self):
        os.makedirs(self.path("GLM", vm.CHAOS, "Addons", "Ctrl Bar Pro", "2"))
        self.assertEqual([a["ready"] for a in cd.list_addons(self.root)], [True, True, False, False])

    def test_list_addons_no_folder(self):
        self.assertEqual(cd.list_addons(self.path("nowhere")), [])

    def test_clean_addons_drops_missing(self):
        # rows the list leaves out (Vanguard's own setting does the zoom; the other was never installed), unless one is on
        rows = [{"name": n} for n in ("Chaos Private Tweaks", "Chaos Zoom Out", "Classic Cameos for SW", "Ctrl Bar Pro")]
        self.assertEqual([a["name"] for a in cd.shown_addons(rows, [])], ["Chaos Private Tweaks", "Ctrl Bar Pro"])
        self.assertEqual([a["name"] for a in cd.shown_addons(rows, ["Chaos Zoom Out"])],
                         ["Chaos Private Tweaks", "Chaos Zoom Out", "Ctrl Bar Pro"])
        self.assertEqual(cd.shown_addons([{"name": "CHAOS ZOOM OUT"}], []), [])
        available = ["Chaos Cameo Names", "Chaos Zoom Out", "Ctrl Bar Pro"]
        self.assertEqual(cd.clean_addons(["Ctrl Bar Pro", "Gone", "Chaos Zoom Out", "Ctrl Bar Pro"], available),
                         (["Chaos Zoom Out", "Ctrl Bar Pro"], ["Gone"]))
        self.assertEqual(cd.clean_addons([], available), ([], []))

    def test_toggle(self):
        self.assertEqual(cd.toggle_addon(["A"], "B", True), ["A", "B"])
        self.assertEqual(cd.toggle_addon(["A", "B"], "A", False), ["B"])
        self.assertEqual(cd.toggle_addon(["A"], "A", True), ["A"])
        self.assertEqual(cd.toggle_addon(["A"], "B", False), ["A"])

    def test_toggle_looks_exclude(self):
        chosen = ["Ctrl Bar Pro", "Chaos Cameo Names Classic"]
        self.assertEqual(cd.toggle_addon(chosen, "Chaos Cameo Names Tactical", True),
                         ["Ctrl Bar Pro", "Chaos Cameo Names Tactical"])
        self.assertEqual(cd.toggle_addon(["Chaos Cameo Names", "Chaos Cameo Names Classic"], "Chaos Cameo Names", True),
                         ["Chaos Cameo Names"])
        self.assertEqual(cd.toggle_addon(["Chaos Cameo Names Tactical"], "Chaos Cameo Names Tactical", False), [])
        self.assertEqual(chosen, ["Ctrl Bar Pro", "Chaos Cameo Names Classic"])     # the caller's list is not changed

    def test_live_look_and_bottom_bars_are_pick_one_groups(self):
        self.assertEqual(cd.toggle_addon(["Chaos Cameo Names Tactical", "Chaos Zoom Out"], cd.LIVE_LOOK, True),
                         ["Chaos Zoom Out", cd.LIVE_LOOK])
        self.assertEqual(cd.toggle_addon(["Ctrl Bar Pro", "Chaos Zoom Out", cd.LIVE_LOOK], "Chaos Vanguard Bar", True),
                         ["Chaos Zoom Out", cd.LIVE_LOOK, "Chaos Vanguard Bar"])     # a bar leaves, the look stays
        self.assertEqual(cd.toggle_addon(["Chaos Vanguard Bar"], "Ctrl Bar Pro", True), ["Ctrl Bar Pro"])
        self.assertEqual(cd.toggle_addon(["Ctrl Bar Pro", "Chaos Vanguard Bar"], "Ctrl Bar Pro", False),
                         ["Chaos Vanguard Bar"])                                 # switching off touches nothing else
        self.assertEqual([cd.group_of(n) for n in (cd.LIVE_LOOK, "Chaos Cameo Names", "Ctrl Bar Pro",
                                                   "Chaos Vanguard Bar", "Chaos Zoom Out")],
                         ["Button names", "Button names", "Bottom bar", "Bottom bar", ""])

    def test_first_addons_from_yaml(self):
        yaml = self.write("cfg.yaml", YAML.encode())
        available = [a["name"] for a in cd.list_addons(self.root)]
        self.assertEqual(cd.first_addons(available, yaml), ["Chaos Zoom Out", "Ctrl Bar Pro"])

    def test_first_addons_unreadable_yaml(self):
        self.assertEqual(cd.first_addons(["A"], self.path("no.yaml")), [])


class PatchTests(Folders):
    def setUp(self):
        super().setUp()
        self.dir = self.path("GeneralsXPatch")
        self.write("GeneralsXPatch\\optional.txt",
                   b"\xef\xbb\xbf340_Bar.big|ControlBar Pro|on\r\n!GXUI.big|UI layouts (adds a field)|on\r\nnope.big|Not shipped|on\r\n\r\n")
        self.write("GeneralsXPatch\\required.txt", b"\xef\xbb\xbf500_Core.big\r\n!!HD.big\r\n")
        self.write("GeneralsXPatch\\340_Bar.big", b"bar")
        self.write("GeneralsXPatch\\!GXUI.big.off", b"ui")
        self.write("GeneralsXPatch\\500_Core.big", b"core")

    def test_list_patches(self):
        self.assertEqual(cd.list_patches(self.dir), [
            {"file": "340_Bar.big", "label": "ControlBar Pro", "on": True, "required": False, "missing": False},
            {"file": "!GXUI.big", "label": "UI layouts (adds a field)", "on": False, "required": False, "missing": False},
            {"file": "nope.big", "label": "Not shipped", "on": False, "required": False, "missing": True},
            {"file": "500_Core.big", "label": "500_Core.big", "on": True, "required": True, "missing": False},
            {"file": "!!HD.big", "label": "!!HD.big", "on": False, "required": True, "missing": True}])

    def test_required_patches_we_know_get_words(self):
        self.write("GeneralsXPatch\\required.txt", b"\xef\xbb\xbf!!GXCameoHD.big\r\n500_900_CommunityPatch_CoreINI.big\r\nOther.big\r\n")
        self.write("GeneralsXPatch\\!!GXCameoHD.big", b"hd")
        rows = {r["file"]: r["label"] for r in cd.list_patches(self.dir) if r["required"]}
        self.assertEqual(rows["!!GXCameoHD.big"], "HD button pictures for the plain game's units and buildings")
        self.assertIn("Community patch", rows["500_900_CommunityPatch_CoreINI.big"])
        self.assertEqual(rows["Other.big"], "Other.big")                # an unknown one keeps its file name
        self.assertEqual(set(cd.PATCH_NOTES), {k.lower() for k in cd.PATCH_NOTES})

    def test_list_patches_no_folder(self):
        self.assertEqual(cd.list_patches(self.path("none")), [])

    def test_set_patch_round_trip(self):
        cd.set_patch("340_Bar.big", False, self.dir, running=not_running)
        self.assertEqual(sorted(n for n in os.listdir(self.dir) if n.startswith("340")), ["340_Bar.big.off"])
        cd.set_patch("340_Bar.big", False, self.dir, running=not_running)         # already off: nothing happens
        cd.set_patch("340_Bar.big", True, self.dir, running=not_running)
        with open(os.path.join(self.dir, "340_Bar.big"), "rb") as f:
            self.assertEqual(f.read(), b"bar")
        self.assertFalse(os.path.exists(os.path.join(self.dir, "340_Bar.big.off")))
        cd.set_patch("!GXUI.big", True, self.dir, running=not_running)
        self.assertTrue(os.path.exists(os.path.join(self.dir, "!GXUI.big")))

    def test_set_patch_refuses_required(self):
        with self.assertRaises(cd.DeskError):
            cd.set_patch("500_Core.big", False, self.dir, running=not_running)
        self.assertTrue(os.path.exists(os.path.join(self.dir, "500_Core.big")))

    def test_set_patch_refuses_unknown_names(self):
        self.write("GeneralsXPatch\\other.big")
        for name in ("other.big", "..\\optional.txt", "optional.txt", ""):
            with self.assertRaises(cd.DeskError):
                cd.set_patch(name, False, self.dir, running=not_running)

    def test_patch_missing_file(self):
        with self.assertRaises(cd.DeskError):
            cd.set_patch("nope.big", True, self.dir, running=not_running)

    def test_set_patch_refuses_while_running(self):
        with self.assertRaises(cd.DeskError) as caught:
            cd.set_patch("340_Bar.big", False, self.dir, running=running)
        self.assertEqual(str(caught.exception), "Close the game first.")
        self.assertTrue(os.path.exists(os.path.join(self.dir, "340_Bar.big")))


class PlayTests(Folders):
    def setUp(self):
        super().setUp()
        self.run = self.path("run")
        self.exe = self.write("run\\generalszh.exe")
        self.game = self.path("Zero Hour")
        os.makedirs(self.game)
        self.mod = self.path("Mods", "Shockwave Chaos")
        os.makedirs(self.mod)

    def test_play_command(self):
        self.assertEqual(cd.play_command(self.mod, self.run, self.game),
                         {"args": [self.exe, "-mod", self.mod, "-useCwd"], "cwd": self.game,
                          "env": {"CNC_GENERALS_ZH_PATH": self.game + "\\"}})

    def test_play_command_with_the_flight_recorder(self):
        env = cd.play_command(self.mod, self.run, self.game, recorder=True)["env"]
        self.assertEqual({k: env.get(k) for k in ("GX_REC", "GX_GFX", "GX_HITCH")},
                         {"GX_REC": "1", "GX_GFX": "1", "GX_HITCH": "100"})
        self.assertNotIn("GX_REC", cd.play_command(self.mod, self.run, self.game)["env"])

    def test_native_gets_its_own_dxvk_file(self):
        """The old game's dxvk.conf (textureMemory = 0) lies in the folder the game starts in; Native refuses it."""
        user, desk = self.path("user"), self.path("desk")
        os.makedirs(user)
        for text in (None, "GXRenderer = classic\r\n"):
            if text:
                self.write("user\\Options.ini", text.encode())
            self.assertEqual(cd.dxvk_env(user, desk), {})
        self.assertFalse(os.path.exists(desk))
        self.write("user\\Options.ini", b"GXRenderer = Native\r\n")
        path = os.path.join(desk, "vanguard-dxvk.conf")
        self.assertEqual(cd.dxvk_env(user, desk), {"DXVK_CONFIG_FILE": path})
        with open(path) as f:
            options = [r for r in f.read().splitlines() if r and not r.startswith("#")]
        self.assertEqual(options, ["dxvk.logLevel = info"])
        self.write("blocked", b"")                                  # no folder can be made there: the game still starts
        self.assertEqual(cd.dxvk_env(user, self.path("blocked", "x")), {})

    def test_what_the_last_game_really_ran_on(self):
        user = self.path("user")
        os.makedirs(user)
        self.assertEqual(cd.renderer_ran(user), ["", ""])
        for line, want in (("[GXNATIVE] session=native device=\"RTX\" uuid=1", ["native", ""]),
                           ("[GXNATIVE] session=classic reason=\"dxvk config: a not reproduced\" row=S5",
                            ["classic", "dxvk config: a not reproduced"]),
                           ("[GXNATIVE] session=classic reason=compat-graphics backend_reason=x", ["classic", "compat-graphics"]),
                           ("[GXGFX] backend=dxvk", ["", ""])):
            self.write("user\\" + cd.GAME_LOG, ("first\n" + line + "\nlast\n").encode())
            self.assertEqual(cd.renderer_ran(user), want)

    def test_play_command_zero_hour(self):
        self.assertEqual(cd.play_command(None, self.run, self.game)["args"], [self.exe, "-useCwd"])

    def test_play_command_missing_things(self):
        for args in ((self.path("Mods", "Gone"), self.run, self.game), (self.mod, self.path("norun"), self.game),
                     (self.mod, self.run, self.path("nogame"))):
            with self.assertRaises(cd.DeskError):
                cd.play_command(*args)

    def test_build_info(self):
        self.write("run\\BUILD.txt", b"ref    : try-all\r\ncommit : 2244d4e538ca\r\nsha256 : 16BB98\r\n")
        self.assertEqual(cd.build_info(self.run), {"ref": "try-all", "commit": "2244d4e538ca", "sha256": "16BB98"})
        self.assertEqual(cd.build_info(self.path("norun")), {})

    def test_game_running_parses_tasklist(self):
        class Done:
            def __init__(self, out, code=0):
                self.stdout, self.returncode = out, code

        seen = []

        def fake(out, code=0):
            def run(args, **kw):
                seen.append(args)
                return Done(out, code)
            return run

        self.assertTrue(cd.game_running(fake('"generalszh.exe","123","Console","1","900,000 K"\r\n')))
        self.assertTrue(cd.game_running(fake('"GeneralsZH.exe","123","Console","1","900,000 K"\r\n')))
        self.assertFalse(cd.game_running(fake("INFO: No tasks are running which match the specified criteria.\r\n")))
        # tasklist ran but did not answer: cannot tell, so act as if the game runs
        self.assertTrue(cd.game_running(fake("")))
        self.assertTrue(cd.game_running(fake("INFO: No tasks are running which match the specified criteria.\r\n", 1)))
        self.assertIn("IMAGENAME eq generalszh.exe", seen[0])

        def broken(args, **kw):
            raise OSError("no tasklist")

        self.assertTrue(cd.game_running(broken))         # cannot tell: act as if it runs, change nothing


    def test_play_command_window_modes(self):
        for mode, flags in (("borderless", []), ("window", ["-win"]), ("fullscreen", ["-fullscreen"]), ("junk", [])):
            args = cd.play_command(self.mod, self.run, self.game, display_mode=mode)["args"]
            self.assertEqual(args, [self.exe, "-mod", self.mod, "-useCwd"] + flags)

    def test_play_command_max_fps(self):
        usual = [self.exe, "-mod", self.mod, "-useCwd"]
        for cap, flags in ((0, []), (120, ["-fps", "120"]), (90, ["-fps", "90"]), (7, []), ("120", []), (None, []), (True, [])):
            self.assertEqual(cd.play_command(self.mod, self.run, self.game, max_fps=cap)["args"], usual + flags)
        self.assertEqual(cd.play_command(self.mod, self.run, self.game)["args"], usual)      # as it was
        self.assertEqual(cd.play_command(self.mod, self.run, self.game, display_mode="window", max_fps=90)["args"],
                         usual + ["-win", "-fps", "90"])

    def test_monitor_modes(self):
        listed = [(800, 600), (1920, 1080), (1920, 1080)]
        self.assertEqual(cd.monitor_modes(enum=lambda i: listed[i] if i < len(listed) else None), listed)
        def broken(i): raise OSError("no display")
        self.assertEqual(cd.monitor_modes(enum=broken), [])

    def test_fullscreen_ok(self):
        self.assertTrue(cd.fullscreen_ok([1920, 1080], [(1920, 1080)]))
        self.assertFalse(cd.fullscreen_ok([1234, 777], [(1920, 1080)]))
        self.assertTrue(cd.fullscreen_ok([1234, 777], []))      # no answer from Windows must not lock Play
        self.assertTrue(cd.fullscreen_ok(None, [(1920, 1080)]))


class PictureTests(Folders):
    """The big picture of a mod: its own menu or loading picture, cut from its archives into a local cache."""

    def tga(self, size, colour):
        import io
        from PIL import Image
        out = io.BytesIO()
        Image.new("RGB", size, colour).save(out, format="TGA")
        return out.getvalue()

    def picture(self, uri):
        import base64
        import io
        from PIL import Image
        self.assertTrue(uri.startswith("data:image/jpeg;base64,"))
        return Image.open(io.BytesIO(base64.b64decode(uri.split(",", 1)[1])))

    def test_the_menu_picture_wins_over_a_loading_picture(self):
        mod, cache = self.path("Mods", "Chaos"), self.path("cache")
        os.makedirs(mod)
        bigfile.write_big(os.path.join(mod, "V010_art.big"), {
            "Art\\Textures\\SWLoadPageUserInterface_001.tga": self.tga((64, 48), (0, 0, 255)),
            "Art\\Textures\\SWMainMenuBackdropuserinterface.tga": self.tga((64, 48), (255, 0, 0)),
            "Art\\Textures\\tank.tga": self.tga((8, 8), (0, 255, 0))})
        im = self.picture(cd.mod_picture(mod, cache))
        self.assertEqual(im.size, (64, 48))
        r, g, b = im.convert("RGB").getpixel((30, 20))
        self.assertTrue(r > 200 and g < 60 and b < 60)
        self.assertEqual(len(os.listdir(cache)), 1)

    def test_the_games_square_sheet_is_cut_to_its_800_by_600_picture(self):
        mod, cache = self.path("Mods", "Sheet"), self.path("cache")
        os.makedirs(mod)
        bigfile.write_big(os.path.join(mod, "a.big"),
                          {"Data\\English\\Art\\Textures\\loadpageuserinterface.tga": self.tga((1024, 1024), (9, 9, 9))})
        self.assertEqual(self.picture(cd.mod_picture(mod, cache)).size, (800, 600))

    def test_the_cache_answers_until_the_archives_change(self):
        mod, cache = self.path("Mods", "Chaos"), self.path("cache")
        os.makedirs(mod)
        arc = os.path.join(mod, "a.big")
        bigfile.write_big(arc, {"Art\\Textures\\XMainMenuBackdrop.tga": self.tga((40, 30), (255, 0, 0))})
        first = cd.mod_picture(mod, cache)
        seen = []
        self.assertEqual(cd.mod_picture(mod, cache, entries=lambda path: seen.append(path) or []), first)
        self.assertEqual(seen, [])                                    # the archives were not opened again
        bigfile.write_big(arc, {"Art\\Textures\\XMainMenuBackdrop.tga": self.tga((44, 30), (0, 0, 255))})
        os.utime(arc, (1, 1))
        self.assertEqual(self.picture(cd.mod_picture(mod, cache)).size, (44, 30))

    def test_no_picture_is_an_empty_answer_and_never_an_error(self):
        cache = self.path("cache")
        self.assertEqual(cd.mod_picture(self.path("gone"), cache), "")
        self.assertEqual(cd.mod_picture(None, cache), "")
        mod = self.path("Mods", "Plain")
        os.makedirs(mod)
        bigfile.write_big(os.path.join(mod, "a.big"), {"Art\\Textures\\tank.tga": self.tga((8, 8), (1, 2, 3)),
                                                       "Art\\Textures\\BadMainMenuBackdrop.tga": b"not a picture"})
        self.write("Mods\\Plain\\broken.big", b"nonsense")
        self.assertEqual(cd.mod_picture(mod, cache), "")
        self.assertEqual(cd.mod_picture(mod, cache), "")              # the empty answer is remembered too

class FakeBuilder:
    """Stands in for tools.vanguard_mod: records what Apply asks of it."""
    GAME_DIR, OVERLAY_DIR, MOD_NAME, LANGUAGE_INI = "G", "O", "Shockwave Chaos", vm.LANGUAGE_INI
    VanguardMismatch = vm.VanguardMismatch

    def __init__(self, language=b"", fail=None):
        self.calls, self.language, self.fail = [], language, fail

    def _note(self, name, *args):
        self.calls.append((name,) + args)
        if self.fail == name:
            raise vm.VanguardMismatch(f"{name} went wrong")

    def chaos_archives(self, game_dir, addons):
        self._note("chaos_archives", game_dir, tuple(addons))
        return ["p1", "p2"]

    def chaos_loose_files(self, game_dir):
        self._note("chaos_loose_files", game_dir)
        return {"l": "s"}

    def vanguard_fixes(self, game_dir, overlay, paths):
        self._note("vanguard_fixes", game_dir, overlay, tuple(paths))
        return {vm.LANGUAGE_INI: self.language}

    def emoji_files(self):
        self._note("emoji_files")
        return {"e": b"1"}

    def write_caption_font(self, log):
        self._note("write_caption_font")

    def vanguard_mods_dir(self):
        return "M"

    def build(self, mod_dir, paths, loose, fixes, log, emoji):
        self._note("build", mod_dir, tuple(paths), tuple(loose), tuple(emoji))
        log("copy   V001_x.big")


class AddonPictureTests(Folders):
    """A preview picture per add-on: one dropped in its folder, else one of the repository's previews."""

    def setUp(self):
        super().setUp()
        self.game, self.repo, self.cache = self.path("ZH"), self.path("repo"), self.path("cache")
        self.addons = os.path.join(self.game, "GLM", vm.CHAOS, "Addons")
        os.makedirs(os.path.join(self.addons, "Chaos Zoom Out", "1"))
        os.makedirs(os.path.join(self.repo, "previews"))

    def png(self, path, size, colour=(200, 40, 40)):
        from PIL import Image
        Image.new("RGB", size, colour).save(path)

    def picture(self, uri):
        import base64
        import io
        from PIL import Image
        self.assertTrue(uri.startswith("data:image/jpeg;base64,"))
        return Image.open(io.BytesIO(base64.b64decode(uri.split(",", 1)[1])))

    def get(self, name, large=False, table=None):
        return cd.addon_picture(name, large, game_dir=self.game, repo=self.repo, cache_dir=self.cache,
                                table=table or {})

    def test_none_without_a_picture(self):
        self.assertEqual(cd.addon_picture_file("Chaos Zoom Out", self.game, self.repo, {}), "")
        self.assertEqual(self.get("Chaos Zoom Out"), "")

    def test_small_and_large_from_the_folder(self):
        self.png(os.path.join(self.addons, "Chaos Zoom Out", "preview.png"), (3000, 1500))
        self.assertEqual(self.picture(self.get("Chaos Zoom Out")).size, (cd.ADDON_SMALL, cd.ADDON_SMALL // 2))
        self.assertEqual(self.picture(self.get("Chaos Zoom Out", True)).size, (cd.ADDON_LARGE, cd.ADDON_LARGE // 2))
        self.assertEqual(len(os.listdir(self.cache)), 2)

    def test_a_small_picture_is_not_blown_up(self):
        self.png(os.path.join(self.addons, "Chaos Zoom Out", "preview.jpg"), (100, 60))
        self.assertEqual(self.picture(self.get("Chaos Zoom Out", True)).size, (100, 60))

    def test_the_table_is_used_and_the_folder_wins(self):
        self.png(os.path.join(self.repo, "previews", "zoom.png"), (64, 64), (0, 0, 255))
        table = {"chaos zoom out": "previews/zoom.png"}
        self.assertEqual(cd.addon_picture_file("Chaos Zoom Out", self.game, self.repo, table),
                         os.path.join(self.repo, "previews", "zoom.png"))
        r, g, b = self.picture(self.get("Chaos Zoom Out", table=table)).getpixel((5, 5))
        self.assertGreater(b, 200)
        self.png(os.path.join(self.addons, "Chaos Zoom Out", "preview.png"), (64, 64), (255, 0, 0))
        r, g, b = self.picture(self.get("Chaos Zoom Out", table=table)).getpixel((5, 5))
        self.assertGreater(r, 200)

    def test_a_changed_file_is_cut_again(self):
        path = os.path.join(self.addons, "Chaos Zoom Out", "preview.png")
        self.png(path, (64, 64), (255, 0, 0))
        self.get("Chaos Zoom Out")
        self.png(path, (80, 64), (0, 255, 0))
        self.assertEqual(self.picture(self.get("Chaos Zoom Out")).size, (80, 64))

    def test_odd_names_and_broken_files_give_nothing(self):
        self.write(os.path.join("ZH", "GLM", vm.CHAOS, "Addons", "Chaos Zoom Out", "preview.png"), b"not a picture")
        self.assertEqual(self.get("Chaos Zoom Out"), "")
        self.png(os.path.join(self.addons, "preview.png"), (10, 10))
        for name in ("", ".", "..", "..\\Addons", "Chaos Zoom Out/..", "C:\\Windows", None, 7):
            self.assertEqual(cd.addon_picture_file(name, self.game, self.repo, {}), "", name)
            self.assertEqual(self.get(name), "", name)

    def test_the_table_is_lower_case_and_stays_in_previews(self):
        for name, rel in cd.ADDON_PICTURES.items():        # a named file may be missing (kept off the public repo)
            self.assertEqual(name, name.lower())
            self.assertRegex(rel, r"^previews/[a-z0-9-]+\.png$")


class SavesTests(Folders):
    """The Saves page: what the game wrote in each save's first block; read only."""

    def save(self, name, described, label, when=(2026, 12, 25, 5, 56, 51), version=3, kind=0, tail=b"x" * 50):
        import struct
        body = bytes([version])
        if version >= 2:
            body += struct.pack("<i", kind) + bytes([len(b"maps\\m.map")]) + b"maps\\m.map"
        y, mo, d, h, mi, s = when
        body += struct.pack("<8H", y, mo, d, 5, h, mi, s, 343)
        body += bytes([len(described)]) + described.encode("utf-16-le")
        body += bytes([len(label)]) + label.encode("latin-1")
        self.write(os.path.join("user", "Save", name), b"\x0fCHUNK_GameState" + struct.pack("<i", len(body)) + body + tail)

    def test_no_folder(self):
        self.assertEqual(cd.saves_page(self.path("user")), {"found": False, "rows": []})

    def test_rows_newest_first_with_what_the_game_wrote(self):
        import datetime
        self.save("00000001.sav", "usa11 chaos laser - soft", "usa11 chaos laser - soft.map")
        self.save("00000002.sav", "Tao \u00e9t\u00e9 \u6218", "china06.map", when=(2026, 12, 26, 1, 2, 3), kind=1)
        self.save("00000003.sav", "old one", "x.map", when=(2020, 1, 1, 0, 0, 0), version=1)
        self.write(os.path.join("user", "Save", "usa09 - unlocked.map"), b"not a save")
        page = cd.saves_page(self.path("user"))
        self.assertEqual([(r["file"], r["name"], r["map"], r["between"], r["read"]) for r in page["rows"]], [
            ("00000002.sav", "Tao \u00e9t\u00e9 \u6218", "china06.map", True, True),
            ("00000001.sav", "usa11 chaos laser - soft", "usa11 chaos laser - soft.map", False, True),
            ("00000003.sav", "old one", "x.map", False, True)])
        self.assertEqual(page["rows"][1]["when"], datetime.datetime(2026, 12, 25, 5, 56, 51).timestamp())
        self.assertGreater(page["rows"][0]["bytes"], 60)

    def test_a_file_we_cannot_read_is_listed_by_its_file_name(self):
        self.write(os.path.join("user", "Save", "00000009.sav"), b"something else entirely")
        self.write(os.path.join("user", "Save", "00000010.sav"), b"\x0fCHUNK_GameState\x00\x00")      # cut short
        self.save("00000011.sav", "bad date", "x.map", when=(2026, 13, 40, 5, 0, 0))
        rows = cd.saves_page(self.path("user"))["rows"]
        self.assertEqual(sorted((r["file"], r["name"], r["read"]) for r in rows), [
            ("00000009.sav", "00000009.sav", False), ("00000010.sav", "00000010.sav", False),
            ("00000011.sav", "00000011.sav", False)])

    def test_the_mod_from_the_play_note_else_a_guess(self):
        import datetime
        at = lambda *d: datetime.datetime(*d).timestamp()          # noqa: E731
        self.save("00000001.sav", "tao run", "china06.map", when=(2026, 12, 25, 5, 56, 51))
        self.save("00000002.sav", "usa11 chaos laser", "usa11 chaos laser.map", when=(2026, 12, 20, 1, 0, 0))
        self.save("00000003.sav", "plain", "x.map", when=(2026, 12, 20, 2, 0, 0))
        self.save("00000004.sav", "late", "contra map.map", when=(2026, 12, 28, 9, 0, 0))
        notes = self.path("desk", "plays.json")
        self.assertEqual(cd.load_plays(notes), [])
        cd.note_play("Contra X", notes, now=at(2026, 12, 25, 4, 0, 0))
        cd.note_play("Zero Hour", notes, now=at(2026, 12, 25, 5, 0, 0))
        cd.note_play("Shockwave Chaos", notes, now=at(2026, 12, 25, 6, 0, 0))
        rows = cd.saves_page(self.path("user"), cd.load_plays(notes))["rows"]
        self.assertEqual({r["file"]: (r["mod"], r["sure"]) for r in rows}, {
            "00000001.sav": ("Zero Hour", True),                    # the last Play before it
            "00000002.sav": ("Shockwave Chaos", False),             # before any note: the word in its name
            "00000003.sav": ("", False),
            "00000004.sav": ("Contra X", False)})                   # more than a day after the last Play: a guess
        self.write(os.path.join("desk", "plays.json"), b"{broken")
        self.assertEqual(cd.load_plays(notes), [])
        cd.note_play("A", notes, now=1.0)
        self.assertEqual(cd.load_plays(notes), [(1.0, "A")])
        self.assertEqual(cd.saves_page(self.path("user"))["rows"][0]["mod"], "Contra X")

    def test_a_save_written_again_is_read_again(self):
        self.save("00000001.sav", "first", "a.map")
        self.assertEqual(cd.saves_page(self.path("user"))["rows"][0]["name"], "first")
        self.save("00000001.sav", "second try", "a.map")
        self.assertEqual(cd.saves_page(self.path("user"))["rows"][0]["name"], "second try")

    def test_the_real_folder_reads(self):
        real = os.path.join(os.path.expanduser("~"), "Documents", "GeneralsX", "GeneralsZH")
        page = cd.saves_page(real)
        if not page["rows"]:
            self.skipTest("no saves on this machine")
        self.assertGreater(sum(r["read"] for r in page["rows"]), len(page["rows"]) * 0.8)


class MapsTests(Folders):
    """The Maps page: the folders of Maps filed into campaign sets; read only."""

    def test_how_a_folder_is_filed(self):
        f = lambda n: tuple(cd.map_row(n)[k] for k in ("side", "group", "title", "variant"))      # noqa: E731
        self.assertEqual(f("China01 Chaos Tank"), ("China", "China: Tank", "Mission 01", ""))
        self.assertEqual(f("China 01 Chaos Artility General - Fully Unlocked"),
                         ("China", "China: Artillery", "Mission 01", "Fully Unlocked"))
        self.assertEqual(f("China 10 Chaos Artillery General - No Opinion Drain"),
                         ("China", "China: Artillery", "Mission 10", "No Opinion Drain"))
        self.assertEqual(f("usa11 chaos laser - soft"), ("USA", "USA: laser", "Mission 11", "soft"))
        self.assertEqual(f("GLA03 Chaos Stealth Ver2"), ("GLA", "GLA: Stealth", "Mission 03", "Ver2"))
        self.assertEqual(f("USA07 Chaos Super Weapon"), ("USA", "USA: Super Weapon", "Mission 07", ""))
        self.assertEqual(f("[Mission] TK-Part 01 Trapped"), ("Missions", "Other missions", "TK-Part 01 Trapped", ""))
        self.assertEqual(f("[Coop] North-Korea Conflict"), ("Missions", "Other missions", "North-Korea Conflict", "Co-op"))
        self.assertEqual(f("Battle for Arthandir - Mission 2")[:2], ("Missions", "Other missions"))
        self.assertEqual(f("TwinRidgesZHv2"), ("Other", "Skirmish and other maps", "TwinRidgesZHv2", ""))

    def test_the_page(self):
        self.assertEqual(cd.maps_page(self.path("user")), {"found": False, "count": 0, "sides": [], "groups": []})
        for n in ("USA02 Chaos Laser - Unlocked", "China02 Chaos Tank", "China01 Chaos Tank", "China01 Chaos Nuke",
                  "GLA01 Chaos Toxin", "Quarry8ZHv1", "[Mission] Avis", "China 01 Chaos Tank - Soft"):
            os.makedirs(self.path("user", "Maps", n))
        self.write(os.path.join("user", "Maps", "MapCache.ini"))
        saves = [{"map": "china01 chaos tank.map", "when": 50.0}, {"map": "China01 Chaos Tank.map", "when": 90.0},
                 {"map": "gone.map", "when": 5.0}, {"map": "", "when": 1.0}]
        page = cd.maps_page(self.path("user"), saves)
        self.assertEqual((page["found"], page["count"], page["sides"]), (True, 8, ["China", "USA", "GLA", "Missions", "Other"]))
        self.assertEqual([(g["title"], [r["folder"] for r in g["rows"]]) for g in page["groups"]], [
            ("China: Nuke", ["China01 Chaos Nuke"]),
            ("China: Tank", ["China01 Chaos Tank", "China 01 Chaos Tank - Soft", "China02 Chaos Tank"]),
            ("USA: Laser", ["USA02 Chaos Laser - Unlocked"]),
            ("GLA: Toxin", ["GLA01 Chaos Toxin"]),
            ("Other missions", ["[Mission] Avis"]),
            ("Skirmish and other maps", ["Quarry8ZHv1"])])
        first = page["groups"][1]["rows"][0]
        self.assertEqual((first["title"], first["variant"], first["saves"], first["last"]), ("Mission 01", "", 2, 90.0))

    REAL_NOTES = ("China Chaos Tank/China Chaos Tank - Scout Reports.md", "China Chaos Tank/China02 - Scout Report.md",
                  "China Chaos Artillery/China 02 Artillery - Scout Report.md", "China Chaos Artillery/China Chaos Artillery - Scout Reports.md",
                  "GLA Chaos Stealth/GLA01 Stealth - Scout Report.md", "USA Chaos Laser/USA11 Laser - Trip Wires and Guide.md",
                  "Generals Challenge/GC Tao - Scout Report.md", "Dr. Thrax - what sets off his attacks.md",
                  "China Chaos Tank/GLA05 stray.md", "China Chaos Tank/China02 notes.txt")

    def notes(self):
        for n in self.REAL_NOTES:
            self.write(os.path.join("notes", *n.split("/")))
        return cd.map_guides(self.path("notes"))

    def test_guides_are_found_by_set_and_mission(self):
        guides = self.notes()
        self.assertEqual(sorted(guides), [("china", "artillery", 2), ("china", "tank", 2), ("gla", "stealth", 1), ("usa", "laser", 11)])
        self.assertEqual(guides[("usa", "laser", 11)], self.path("notes", "USA Chaos Laser", "USA11 Laser - Trip Wires and Guide.md"))
        self.assertEqual((cd.map_guides(self.path("no notes")), cd.map_guides("")), ({}, {}))
        g = lambda n: cd.map_guide(n, guides)                                           # noqa: E731
        self.assertEqual(g("China02 Chaos Tank"), (guides[("china", "tank", 2)], ""))
        self.assertEqual(g("China10 Chaos Tank - No Opinion Drain"), ("", ""))          # no note for mission 10 here
        self.assertEqual(g("China02 Chaos Nuke"), (guides[("china", "tank", 2)], "Tank"))     # a play-as copy borrows
        self.assertEqual(g("China 02 Chaos Artillery General - Fully Unlocked EASY"), (guides[("china", "artillery", 2)], ""))
        self.assertEqual(g("China 03 Chaos Artillery General"), ("", ""))               # its own campaign: never the Tank note
        self.assertEqual(g("USA11 Chaos Laser - Soft"), (guides[("usa", "laser", 11)], ""))
        self.assertEqual(g("USA11 Chaos Armor"), (guides[("usa", "laser", 11)], "Laser"))
        self.assertEqual(g("GLA01 Chaos Stealth Ver2"), (guides[("gla", "stealth", 1)], ""))
        self.assertEqual(g("GLA01 Chaos Toxin"), (guides[("gla", "stealth", 1)], "Stealth"))
        self.assertEqual((g("Quarry8ZHv1"), g("[Mission] Avis")), (("", ""), ("", "")))

    def test_a_note_opens_in_obsidian_when_it_is_there(self):
        self.assertEqual(cd.guide_link("C:\\Notes\\China Chaos Tank\\China02 - Scout Report.md"),
                         "C:\\Notes\\China Chaos Tank\\China02 - Scout Report.md")
        self.assertEqual(cd.guide_link("C:\\Notes\\A & B\\China02 - Scout Report.md", True),
                         "obsidian://open?path=C%3A%5CNotes%5CA%20%26%20B%5CChina02%20-%20Scout%20Report.md")

    def test_settings_keep_the_notes_folder(self):
        path = self.path("desk", "settings.json")
        s = cd.load_settings(path)
        self.assertIsNone(s["guides_dir"])
        s["guides_dir"] = "D:\\Notes"
        cd.save_settings(s, path)
        self.assertEqual(cd.load_settings(path)["guides_dir"], "D:\\Notes")

    def test_the_page_marks_rows_with_a_guide(self):
        guides = self.notes()
        for n in ("China02 Chaos Tank", "China02 Chaos Nuke", "China03 Chaos Tank"):
            os.makedirs(self.path("user", "Maps", n))
        marks = {r["folder"]: r["guide"] for g in cd.maps_page(self.path("user"), (), guides)["groups"] for r in g["rows"]}
        self.assertEqual(marks, {"China02 Chaos Tank": "own", "China02 Chaos Nuke": "Tank", "China03 Chaos Tank": ""})
        self.assertEqual({r["guide"] for g in cd.maps_page(self.path("user"))["groups"] for r in g["rows"]}, {""})

    def test_map_folder_takes_plain_names_only(self):
        os.makedirs(self.path("user", "Maps", "China01 Chaos Tank"))
        self.assertEqual(cd.map_folder(self.path("user"), "China01 Chaos Tank"), self.path("user", "Maps", "China01 Chaos Tank"))
        for bad in ("", "..", "..\\Save", "China01 Chaos Tank\\..", "C:\\Windows", "Not There", None, 3):
            self.assertEqual(cd.map_folder(self.path("user"), bad), "", bad)


class OptionTests(Folders):
    """The Sound and Controls boxes: more lines of the game's Options.ini."""

    def options(self, text):
        self.write(os.path.join("user", "Options.ini"), text.replace("\n", "\r\n").encode("latin-1"))

    def lines(self):
        with open(self.path("user", "Options.ini"), encoding="latin-1", newline="") as f:
            return f.read()

    def test_reading(self):
        o = cd.option_settings(self.path("user"))                       # no file: the game's defaults
        self.assertEqual((o["music"], o["scroll"], o["right_click"], o["retaliate"], o["edge_scroll"], o["fps"]),
                         (None, None, False, True, True, 8))
        self.assertEqual((o["ranges"]["scroll"], o["ranges"]["shot_quality"], o["sizes"]), ([5, 200], [50, 95], [0, 5, 8, 12, 16]))
        self.options("MusicVolume = 70\nSFXVolume = 63.4\nVoiceVolume = 900\nScrollFactor = junk\nUseAlternateMouse = yes\n"
                     "Retaliation = no\nScreenEdgeScrollEnabledInWindowedApp = no\nScreenEdgeScrollEnabledInFullscreenApp = yes\n"
                     "CursorCaptureEnabledInWindowedGame = no\nCursorCaptureEnabledInFullscreenGame = NO\n"
                     "RenderFpsFontSize = 5\nSystemTimeFontSize = 0\nGameTimeFontSize = -3\nJpegQuality = 10\n")
        o = cd.option_settings(self.path("user"))
        self.assertEqual((o["music"], o["sounds"], o["voices"], o["scroll"], o["sounds3d"]), (70, 63, 100, None, None))
        self.assertEqual((o["right_click"], o["retaliate"], o["edge_scroll"], o["keep_mouse"]), (True, False, True, False))
        self.assertEqual((o["fps"], o["clock"], o["timer"], o["shot_quality"]), (5, 0, 0, 50))

    SAGE = ("; written by the launcher\n; TerrainDrawDistanceScale = 1.9\nGameData\n  MaxCameraHeight = 310.0\n  MinCameraHeight = 90.0 ; near\n"
            "  EnforceMaxCameraHeight = No\n  TerrainDrawDistanceScale = 1.1\n  ShellMapSoundVolumeScale = 30%\nEnd\n; below\n")

    def sage(self, text=None):
        if text is not None:
            self.write(os.path.join("user", "SagePatch.ini"), text.encode("latin-1"))
        with open(self.path("user", "SagePatch.ini"), encoding="latin-1", newline="") as f:
            return f.read()

    def test_the_rows_only_vanguards_launcher_had(self):
        rows = lambda: tuple(cd.option_settings(self.path("user"))[w] for w in ("closest", "ground_far", "scroll_limit", "menu_battle"))
        self.assertEqual(rows(), (100, 105, False, 50))                         # no file: what the game writes itself
        self.sage(self.SAGE)
        self.assertEqual(rows(), (90, 110, False, 30))
        self.options("MinCameraHeight = 75\nTerrainDrawDistanceScale = 1.50\n")  # Options.ini wins over SagePatch.ini
        self.assertEqual(rows()[:2], (75, 150))
        self.options("MinCameraHeight = 5\nTerrainDrawDistanceScale = 105\n")    # pinned to 50; a percent there is skipped
        self.assertEqual(rows()[:2], (50, 110))
        self.options("MinCameraHeight = junk\n")
        self.sage("GameData\n  TerrainDrawDistanceScale = junk\n  ShellMapSoundVolumeScale = 250%\n  EnforceMaxCameraHeight = Yes\nEnd\n")
        self.assertEqual(rows(), (100, 105, True, 100))

    def test_writing_them_changes_one_line_each(self):
        closed = lambda: False
        user = self.path("user")
        self.options("Gamma = 50\n")
        self.sage(self.SAGE)
        cd.set_option(user, "closest", 50, running=closed)
        cd.set_option(user, "ground_far", 125, running=closed)
        self.assertEqual(self.lines(), "Gamma = 50\r\nMinCameraHeight = 50\r\nTerrainDrawDistanceScale = 1.25\r\n")
        self.assertEqual(self.sage(), self.SAGE)
        cd.set_option(user, "scroll_limit", True, running=closed)
        cd.set_option(user, "menu_battle", 0, running=closed)
        self.assertEqual(self.sage(), self.SAGE.replace("Height = No", "Height = Yes").replace("= 30%", "= 0%"))
        o = cd.option_settings(user)
        self.assertEqual((o["closest"], o["ground_far"], o["scroll_limit"], o["menu_battle"]), (50, 125, True, 0))
        for what, bad in (("closest", 60), ("ground_far", 300), ("ground_far", True), ("scroll_limit", 1), ("menu_battle", 101), ("menu_battle", True)):
            with self.assertRaises(cd.DeskError):
                cd.set_option(user, what, bad, running=closed)
        with self.assertRaises(cd.DeskError):
            cd.set_option(user, "menu_battle", 10, running=lambda: True)
        self.assertEqual(cd.option_settings(user)["menu_battle"], 0)

    def test_a_line_that_is_missing_goes_inside_the_block_and_a_missing_file_is_made(self):
        closed = lambda: False
        user = self.path("user")
        os.makedirs(user, exist_ok=True)
        cd.set_option(user, "menu_battle", 20, running=closed)
        text = self.sage()
        self.assertTrue(text.startswith("GameData\r\n") and text.endswith("  ShellMapSoundVolumeScale = 20%\r\nEnd\r\n"), text)
        self.sage("GameData\r\n  MaxCameraHeight = 310.0\r\nEnd\r\n; mine\r\n")
        cd.set_option(user, "scroll_limit", True, running=closed)
        self.assertEqual(self.sage(), "GameData\r\n  MaxCameraHeight = 310.0\r\n  EnforceMaxCameraHeight = Yes\r\nEnd\r\n; mine\r\n")
        self.sage("nothing here\r\n")
        with self.assertRaises(cd.DeskError):
            cd.set_option(user, "scroll_limit", True, running=closed)
        self.assertEqual(self.sage(), "nothing here\r\n")

    def test_a_pair_reads_each_key_with_its_own_default(self):
        self.options("ScreenEdgeScrollEnabledInWindowedApp = no\n")              # fullscreen absent: the game's default is on
        self.assertTrue(cd.option_settings(self.path("user"))["edge_scroll"])
        self.options("ScreenEdgeScrollEnabledInFullscreenApp = no\n")            # windowed absent: the game's default is off
        self.assertFalse(cd.option_settings(self.path("user"))["edge_scroll"])
        self.options("CursorCaptureEnabledInWindowedGame = no\nUseAlternateMouse = YES\nRetaliation = Yes\n")
        o = cd.option_settings(self.path("user"))
        self.assertEqual((o["keep_mouse"], o["right_click"], o["retaliate"]), (True, True, True))

    def test_many_rows_written_at_once_all_land(self):
        import threading
        self.options("Gamma = 50\n")
        rows = {"music": 11, "sounds": 22, "sounds3d": 33, "voices": 44, "money": 55, "scroll": 66}
        errors = []

        def one(what, value):
            try:
                for _ in range(15):
                    cd.set_option(self.path("user"), what, value, running=lambda: False)
            except Exception as e:                                                # noqa: BLE001
                errors.append(e)
        threads = [threading.Thread(target=one, args=item) for item in rows.items()]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])
        o = cd.option_settings(self.path("user"))
        self.assertEqual({w: o[w] for w in rows}, rows)

    def test_a_pair_is_written_whole_or_not_at_all(self):
        from unittest import mock
        self.options("ScreenEdgeScrollEnabledInWindowedApp = no\nScreenEdgeScrollEnabledInFullscreenApp = no\n")
        with mock.patch("os.replace", side_effect=OSError("held")), self.assertRaises(cd.DeskError):
            cd.set_option(self.path("user"), "edge_scroll", True, running=lambda: False)
        self.assertEqual(self.lines(), "ScreenEdgeScrollEnabledInWindowedApp = no\r\nScreenEdgeScrollEnabledInFullscreenApp = no\r\n")

    def test_writing_one_row_keeps_the_rest(self):
        self.options("Gamma = 50\nMusicVolume = 70\nResolution = 2560 1600\n")
        quiet = lambda: False                                                         # noqa: E731
        cd.set_option(self.path("user"), "music", 35, running=quiet)
        cd.set_option(self.path("user"), "edge_scroll", False, running=quiet)
        cd.set_option(self.path("user"), "clock", 12, running=quiet)
        self.assertEqual(self.lines(), "Gamma = 50\r\nMusicVolume = 35\r\nResolution = 2560 1600\r\n"
                         "ScreenEdgeScrollEnabledInWindowedApp = no\r\nScreenEdgeScrollEnabledInFullscreenApp = no\r\n"
                         "SystemTimeFontSize = 12\r\n")

    def test_refusals(self):
        self.options("MusicVolume = 70\n")
        quiet = lambda: False                                                         # noqa: E731
        for what, value in (("music", 101), ("music", -1), ("music", True), ("music", "50"), ("music", 50.0),
                            ("scroll", 4), ("shot_quality", 96), ("right_click", 1), ("right_click", "yes"),
                            ("fps", 9), ("fps", True), ("Gamma", 10), ("nothing", True), (None, 1)):
            with self.assertRaises(cd.DeskError, msg=(what, value)) as e:
                cd.set_option(self.path("user"), what, value, running=quiet)
            self.assertEqual(str(e.exception), cd.NOT_OPTION)
        with self.assertRaises(cd.DeskError) as e:
            cd.set_option(self.path("user"), "music", 10, running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)
        self.assertEqual(self.lines(), "MusicVolume = 70\r\n")


class MapPictureAndShotTests(Folders):
    """The small map pictures and the Screenshots page; read only."""

    def picture(self, *parts, size=(128, 128), kind="TGA"):
        from PIL import Image
        os.makedirs(os.path.dirname(self.path(*parts)), exist_ok=True)
        Image.new("RGB", size, (40, 90, 160)).save(self.path(*parts), kind)

    def opened(self, uri):
        import base64
        import io
        from PIL import Image
        self.assertTrue(uri.startswith("data:image/jpeg;base64,"), uri[:40])
        return Image.open(io.BytesIO(base64.b64decode(uri.split(",", 1)[1]))).size

    def test_map_picture(self):
        user, cache = self.path("user"), self.path("cache")
        os.makedirs(self.path("user", "Maps", "Bare"))
        self.assertEqual(cd.map_picture(user, "Bare", cache), "")
        self.picture("user", "Maps", "China01 Chaos Tank", "China01 Chaos Tank.tga")
        self.assertEqual(self.opened(cd.map_picture(user, "China01 Chaos Tank", cache)), (128, 128))
        self.assertEqual(len(os.listdir(cache)), 1)
        made = os.stat(os.path.join(cache, os.listdir(cache)[0])).st_mtime_ns
        from unittest import mock
        with mock.patch("PIL.Image.open", side_effect=AssertionError("made again")):
            again = cd.map_picture(user, "China01 Chaos Tank", cache)
        self.assertEqual(self.opened(again), (128, 128))
        self.assertEqual([os.stat(os.path.join(cache, n)).st_mtime_ns for n in os.listdir(cache)], [made])      # from the cache
        self.picture("user", "MapPreviews", "userdata_maps_bare_bare.tga", size=(600, 300))
        self.assertEqual(self.opened(cd.map_picture(user, "Bare", cache)), (256, 128))      # the game's cache, made smaller
        self.write(os.path.join("user", "Maps", "Broken", "Broken.tga"), b"not a picture")
        self.assertIsNone(cd.map_picture(user, "Broken", cache))       # there, but no picture: the page may ask again
        for bad in ("..", "..\\Save", "Not There", " ", "...", None):
            self.assertEqual(cd.map_picture(user, bad, cache), "")
        self.assertEqual((cd.map_folder("", "Bare"), cd.maps_page("")["found"], cd.shots_page("")["found"], cd.shot_file("", "a.png")),
                         ("", False, False, ""))

    def test_one_picture_asked_by_many_at_once(self):
        import threading
        user, cache, answers = self.path("user"), self.path("cache"), []
        self.picture("user", "Screenshots", "big.png", size=(2560, 1600), kind="PNG")
        threads = [threading.Thread(target=lambda: answers.append(cd.shot_picture(user, "big.png", False, cache))) for _ in range(6)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(set(answers)), 1)
        self.assertTrue(answers[0].startswith("data:image/jpeg;base64,"))
        self.assertEqual(len(os.listdir(cache)), 1)                    # no temp file left behind

    def test_shots_page_and_pictures(self):
        user, cache = self.path("user"), self.path("cache")
        self.assertEqual(cd.shots_page(user), {"found": False, "count": 0, "bytes": 0, "rows": []})
        self.picture("user", "Screenshots", "sshot_1.png", size=(2560, 1600), kind="PNG")
        self.picture("user", "Screenshots", "sshot_2.jpg", size=(300, 200), kind="JPEG")
        self.write(os.path.join("user", "Screenshots", "notes.txt"), b"x")
        os.utime(self.path("user", "Screenshots", "sshot_1.png"), (1000, 1000))
        os.utime(self.path("user", "Screenshots", "sshot_2.jpg"), (2000, 2000))
        page = cd.shots_page(user)
        self.assertEqual((page["found"], page["count"], [r["file"] for r in page["rows"]]), (True, 2, ["sshot_2.jpg", "sshot_1.png"]))
        self.assertEqual(page["bytes"], sum(r["bytes"] for r in page["rows"]))
        self.assertEqual(self.opened(cd.shot_picture(user, "sshot_1.png", False, cache)), (420, 262))
        self.assertEqual(self.opened(cd.shot_picture(user, "sshot_1.png", True, cache)), (1920, 1200))
        self.assertEqual(self.opened(cd.shot_picture(user, "sshot_2.jpg", True, cache)), (300, 200))
        for bad in ("notes.txt", "..\\Options.ini", "", "gone.png", None, 5):
            self.assertEqual(cd.shot_file(user, bad), "", bad)
            self.assertEqual(cd.shot_picture(user, bad, False, cache), "")


class ReplayTests(Folders):
    """The Replays page and the picture cache tidy; read only (the tidy touches our own cache alone)."""
    GAME = (b"M=03userdata/maps/china01 chaos tank;MC=49917400;MS=2475550;SD=3355734;C=200;SR=0;SC=420000;O=N;"
            b"S=HMY-PC,0,.,TT,-1,4,-1,0,1:CE,-1,-1,-1,-1:CB,1,2,3,4:X:O:X:;")

    def replay(self, *parts, magic=b"GENS34", start=1000, end=1166, game=None):
        import struct
        data = magic + struct.pack("<III", start, end, 9348) + b"\x00" * 12 + "Last Replay".encode("utf-16-le") + b"\x00\x00"
        self.write(os.path.join(*parts), data + b"\x07junk\x00" + (self.GAME if game is None else game) + b"\x00" * 40)

    def test_one_replay(self):
        self.replay("user", "Replays", "a.rep")
        r = cd.read_replay(self.path("user", "Replays", "a.rep"), ["China01 Chaos Tank", "Other"])
        self.assertEqual(r, {"start": 1000, "seconds": 166, "map": "China01 Chaos Tank", "players": ["MY-PC"],
                             "computers": ["Easy", "Brutal"], "read": True})
        self.replay("user", "Replays", "old.rep", magic=b"GENREP", end=900)
        r = cd.read_replay(self.path("user", "Replays", "old.rep"))
        self.assertEqual((r["seconds"], r["map"], r["read"]), (0, "china01 chaos tank", True))
        self.replay("user", "Replays", "coop.rep", game=b"M=03userdata/maps/%5Bcoop%5D%20a%20b;MC=1;S=HME,0:X:;")
        self.assertEqual(cd.read_replay(self.path("user", "Replays", "coop.rep"), ["[Coop] A B"])["map"], "[Coop] A B")
        self.replay("user", "Replays", "bare.rep", game=b"nothing here")
        self.assertEqual(cd.read_replay(self.path("user", "Replays", "bare.rep")),
                         {"start": 1000, "seconds": 0 + 166, "map": "", "players": [], "computers": [], "read": False})
        self.write(os.path.join("user", "Replays", "not.rep"), b"hello there, not a replay")
        self.assertFalse(cd.read_replay(self.path("user", "Replays", "not.rep"))["read"])
        self.assertFalse(cd.read_replay(self.path("user", "Replays", "gone.rep"))["read"])

    def test_the_page(self):
        self.assertEqual(cd.replays_page(self.path("user")), {"found": False, "rows": []})
        self.assertEqual(cd.replays_page(""), {"found": False, "rows": []})
        self.replay("user", "Replays", "00000000.rep", start=3000, end=3100)
        self.replay("user", "ArchivedReplays", "20261224_114513.rep", start=2000, end=2100)
        self.replay("user", "ArchivedReplays", "20261225_010101.rep", start=3000, end=3100)
        self.write(os.path.join("user", "ArchivedReplays", "notes.txt"), b"x")
        page = cd.replays_page(self.path("user"), ["China01 Chaos Tank"])
        self.assertTrue(page["found"])
        self.assertEqual([(r["folder"], r["file"], r["last"]) for r in page["rows"]],
                         [("ArchivedReplays", "20261225_010101.rep", False), ("Replays", "00000000.rep", True),
                          ("ArchivedReplays", "20261224_114513.rep", False)])
        self.assertEqual((page["rows"][0]["map"], page["rows"][0]["seconds"], page["rows"][0]["computers"]),
                         ("China01 Chaos Tank", 100, ["Easy", "Brutal"]))

    def test_no_recycle_bin_means_the_file_stays(self):
        self.assertTrue(cd.has_bin("C:\\Users\\me\\a.png", query=lambda root: 0 if root == "C:\\" else 1))
        self.assertFalse(cd.has_bin("Z:\\share\\a.png", query=lambda root: 0x80070003))
        self.assertFalse(cd.has_bin("\\\\server\\share\\a.png", query=lambda root: 0))
        self.assertFalse(cd.has_bin("C:\\a.png", query=lambda root: 1 // 0))
        self.write(os.path.join("user", "Screenshots", "keep.png"))
        from unittest import mock
        with mock.patch.object(cd, "has_bin", return_value=False), self.assertRaises(cd.DeskError) as e:
            cd.recycle(self.path("user", "Screenshots", "keep.png"))
        self.assertEqual(str(e.exception), cd.NO_BIN)
        self.assertTrue(os.path.isfile(self.path("user", "Screenshots", "keep.png")))

    def test_cache_tidy(self):
        day = 86400
        for name, age in (("map-old.jpg", 50), ("shot-old.jpg", 46), ("map-new.jpg", 3), ("addon-old.jpg", 400),
                          ("x.123.456.new", 2), ("y.1.2.new", 0)):
            self.write(os.path.join("cache", name))
            os.utime(self.path("cache", name), (10 ** 9 - age * day, 10 ** 9 - age * day))
        self.assertEqual(cd.prune_pictures(self.path("cache"), now=10 ** 9 + 60), 3)
        self.assertEqual(sorted(os.listdir(self.path("cache"))), ["addon-old.jpg", "map-new.jpg", "y.1.2.new"])
        self.assertEqual(cd.prune_pictures(self.path("no such folder")), 0)


class ProgressAndBackupTests(Folders):
    """Mission ticks, the backup of saves and settings, several screenshots to the bin."""

    def test_ticks(self):
        path = self.path("desk", "done.json")
        self.assertEqual(cd.load_done(path), set())
        cd.set_done("China01 Chaos Tank", True, path)
        cd.set_done("USA11 Chaos Laser - Soft", True, path)
        cd.set_done("china01 chaos tank", True, path)
        self.assertEqual(cd.load_done(path), {"china01 chaos tank", "usa11 chaos laser - soft"})
        cd.set_done("CHINA01 Chaos Tank", False, path)
        cd.set_done("never ticked", False, path)
        self.assertEqual(cd.load_done(path), {"usa11 chaos laser - soft"})
        for folder, on in (("", True), (None, True), ("x", "yes"), ("  ", True)):
            with self.assertRaises(cd.DeskError):
                cd.set_done(folder, on, path)
        self.write(os.path.join("desk", "broken.json"), b"{not json")
        self.assertEqual(cd.load_done(self.path("desk", "broken.json")), set())
        for n in ("China01 Chaos Tank", "USA11 Chaos Laser - Soft"):
            os.makedirs(self.path("user", "Maps", n))
        marks = {r["folder"]: r["done"] for g in cd.maps_page(self.path("user"), done=cd.load_done(path))["groups"] for r in g["rows"]}
        self.assertEqual(marks, {"China01 Chaos Tank": False, "USA11 Chaos Laser - Soft": True})

    def test_backup(self):
        user = self.path("docs", "GeneralsZH")
        self.assertEqual(cd.backups(user), {"folder": self.path("docs", "Field Desk backups"), "count": 0, "last": "", "when": 0})
        with self.assertRaises(cd.DeskError):
            cd.backup_user(user)
        for name, data in (("Options.ini", b"a=1"), ("GXHud.ini", b"bb"), ("generals-stderr.log", b"log"), ("GXKeyList.txt", b"k"),
                           (os.path.join("Save", "00000001.sav"), b"save1"), (os.path.join("Save", "00000002.sav"), b"save22"),
                           (os.path.join("Maps", "M", "M.map"), b"map"), (os.path.join("Screenshots", "s.png"), b"p")):
            self.write(os.path.join("docs", "GeneralsZH", name), data)
        made = cd.backup_user(user, now=1798153011)
        self.assertEqual((made["files"], made["bytes"]), (4, 3 + 2 + 5 + 6))
        self.assertEqual(os.path.dirname(made["folder"]), self.path("docs", "Field Desk backups"))
        found = sorted(os.path.relpath(os.path.join(d, f), made["folder"]) for d, _, fs in os.walk(made["folder"]) for f in fs)
        self.assertEqual(found, ["GXHud.ini", "Options.ini", os.path.join("Save", "00000001.sav"), os.path.join("Save", "00000002.sav")])
        with open(os.path.join(made["folder"], "Save", "00000002.sav"), "rb") as f:
            self.assertEqual(f.read(), b"save22")
        with self.assertRaises(cd.DeskError):                                    # the same second: never over an old one
            cd.backup_user(user, now=1798153011)
        cd.backup_user(user, now=1798153011 + 86400)
        state = cd.backups(user)
        self.assertEqual((state["count"], state["last"]), (2, os.path.basename(made["folder"])[:8] + "26 " + os.path.basename(made["folder"])[11:]))
        self.assertEqual(sorted(os.listdir(user)), ["GXHud.ini", "GXKeyList.txt", "Maps", "Options.ini", "Save", "Screenshots", "generals-stderr.log"])

    def test_a_backup_is_whole_or_not_there(self):
        from unittest import mock
        import shutil
        user = self.path("docs", "GeneralsZH")
        for name in ("Options.ini", os.path.join("Save", "1.sav"), os.path.join("Save", "2.sav")):
            self.write(os.path.join("docs", "GeneralsZH", name), b"x")
        real = shutil.copy2

        def copy(source, target):
            if source.endswith("2.sav"):
                raise PermissionError("held by another program")
            return real(source, target)
        with mock.patch.object(shutil, "copy2", copy), self.assertRaises(cd.DeskError) as e:
            cd.backup_user(user, now=1798153011)
        self.assertTrue(str(e.exception).startswith("No backup was made: a file could not be copied"))
        self.assertEqual(os.listdir(cd.backups_dir(user)), [])
        self.assertEqual(cd.backups(user)["count"], 0)
        os.makedirs(os.path.join(cd.backups_dir(user), "2026-12-01 000000.part"))      # left by a crash: not a backup
        self.assertEqual(cd.backups(user)["count"], 0)
        self.assertEqual(cd.backup_user(user, now=1798153011)["files"], 3)
        self.assertEqual(cd.backups(user)["count"], 1)

    def test_damaged_notes_are_not_written_over(self):
        plays, done = self.path("desk", "plays.json"), self.path("desk", "done.json")
        self.write(os.path.join("desk", "plays.json"),
                   b'[{"at": 1, "mod": "A", "until": 50}, {"mod": "B"}, {"at": NaN, "mod": "C"}, {"at": 9, "mod": "D", "until": NaN},'
                   b' {"at": 1e999, "mod": "E"}, {"at": 20, "mod": "F", "until": 5}, 7, {"at": true, "mod": "G"}]')
        want = [{"at": 1.0, "mod": "A", "until": 50.0}, {"at": 9.0, "mod": "D", "until": None}, {"at": 20.0, "mod": "F", "until": None}]
        self.assertEqual(cd.load_sessions(plays), want)
        cd.play_time(cd.load_sessions(plays))                                        # no error on any of it
        cd.note_play("H", plays, now=30)
        self.assertEqual(cd.load_sessions(plays), want + [{"at": 30.0, "mod": "H", "until": None}])
        for path, name in ((plays, "plays.json"), (done, "done.json")):
            self.write(os.path.join("desk", name), b"{broken")
        cd.note_play_end(plays, now=40)                                              # nothing sure to end: untouched
        with open(plays, "rb") as f:
            self.assertEqual(f.read(), b"{broken")
        cd.note_play("A", plays, now=50)
        cd.set_done("China01 Chaos Tank", True, done)
        for path in (plays, done):
            with open(path + ".bad", "rb") as f:
                self.assertEqual(f.read(), b"{broken")                               # kept, not lost
        self.assertEqual((cd.load_plays(plays), cd.load_done(done)), ([(50.0, "A")], {"china01 chaos tank"}))

    def test_a_note_file_held_for_a_moment(self):
        from unittest import mock
        path, real, calls, naps = self.path("desk", "plays.json"), os.replace, [], []

        def replace(a, b):
            calls.append(b)
            if len(calls) < 3:
                raise PermissionError("held")
            return real(a, b)
        os.makedirs(self.path("desk"))
        with mock.patch.object(os, "replace", replace):
            cd._write_list([1], path, sleep=naps.append)
        self.assertEqual((cd._read_list(path), len(calls), naps), (([1], True), 3, [0.05, 0.05]))

    def test_several_screenshots_to_the_bin(self):
        user, binned = self.path("user"), []
        for n in ("a.png", "b.jpg", "c.png"):
            self.write(os.path.join("user", "Screenshots", n))

        def recycler(path):
            if path.endswith("b.jpg"):
                raise cd.DeskError("Windows did not move the picture to the Recycle Bin.")
            binned.append(os.path.basename(path))
            os.remove(path)
        self.assertEqual(cd.remove_shots(user, ["a.png"], recycler), 1)
        with self.assertRaises(cd.DeskError) as e:
            cd.remove_shots(user, ["c.png", "b.jpg", "..\\Options.ini"], recycler)
        self.assertEqual(str(e.exception), "1 moved to the Recycle Bin, 2 stayed. That picture is not there.")
        self.assertEqual((binned, os.listdir(self.path("user", "Screenshots"))), (["a.png", "c.png"], ["b.jpg"]))
        for bad in ([], None, "a.png", 5):
            with self.assertRaises(cd.DeskError):
                cd.remove_shots(user, bad, recycler)


class PlayTimeAndStorageTests(Folders):
    def test_sessions_and_play_time(self):
        path = self.path("desk", "plays.json")
        cd.note_play_end(path, now=5)                                   # nothing to end: no file is made
        self.assertEqual(cd.load_sessions(path), [])
        cd.note_play("Shockwave Chaos", path, now=1000)
        cd.note_play_end(path, now=4600)
        cd.note_play_end(path, now=9999)                                # already ended: stays
        cd.note_play("Contra X", path, now=10000)                       # its ending was never seen
        cd.note_play("Shockwave Chaos", path, now=20000)
        cd.note_play_end(path, now=20000 + 30 * 3600)                   # left on: counts as 24 h
        self.assertEqual(cd.load_sessions(path), [{"at": 1000.0, "mod": "Shockwave Chaos", "until": 4600.0},
                                                  {"at": 10000.0, "mod": "Contra X", "until": None},
                                                  {"at": 20000.0, "mod": "Shockwave Chaos", "until": 128000.0}])
        self.assertEqual(cd.load_plays(path), [(1000.0, "Shockwave Chaos"), (10000.0, "Contra X"), (20000.0, "Shockwave Chaos")])
        t = cd.play_time(cd.load_sessions(path), now=130000)
        self.assertEqual(t, {"mods": [{"mod": "Shockwave Chaos", "week": 3600 + 86400, "total": 3600 + 86400, "sessions": 2}],
                             "week": 90000, "total": 90000})
        week = cd.WEEK
        t = cd.play_time([{"at": 0.0, "mod": "A", "until": 600.0}, {"at": week - 100.0, "mod": "A", "until": week + 500.0},
                          {"at": week + 1000.0, "mod": "B", "until": week + 1300.0}], now=2 * week + 200)
        self.assertEqual(t["mods"], [{"mod": "A", "week": 300, "total": 1200, "sessions": 2}, {"mod": "B", "week": 300, "total": 300, "sessions": 1}])
        self.assertEqual(cd.play_time([]), {"mods": [], "week": 0, "total": 0})

    def test_storage(self):
        user = self.path("docs", "GeneralsZH")
        self.assertEqual(cd.storage(""), [])
        for name, n in ((os.path.join("Screenshots", "a.png"), 500), (os.path.join("Maps", "M", "M.map"), 300),
                        (os.path.join("Maps", "M", "map.ini"), 20), (os.path.join("Save", "1.sav"), 100),
                        (os.path.join("Replays", "r.rep"), 40), (os.path.join("ArchivedReplays", "x.rep"), 30),
                        ("generals-stderr.log", 7), ("Options.ini", 9), (os.path.join("FlightRecorder", "s.log"), 3)):
            self.write(os.path.join("docs", "GeneralsZH", name), b"x" * n)
        self.write(os.path.join("docs", "Field Desk backups", "2026-12-25 100000", "Options.ini"), b"x" * 9)
        self.write(os.path.join("cache", "map-1.jpg"), b"x" * 60)
        rows = cd.storage(user, self.path("cache"))
        self.assertEqual([(r["what"], r["kind"], r["bytes"], r["files"]) for r in rows], [
            ("Screenshots", "shots", 500, 1), ("Maps", "maps", 320, 2), ("Saved games", "saves", 100, 1),
            ("Replays", "replays", 70, 2), ("Field Desk picture cache", "", 60, 1), ("Game diary and logs", "", 10, 2),
            ("Backups", "backups", 9, 1)])


class UsageTests(Folders):
    """What you use: the counts behind the page of that name."""

    EMPTY = {"since": 0, "rows": {}, "sections": {}, "searches": []}

    def setUp(self):
        super().setUp()
        self.file = self.path("desk", "usage.json")

    def test_counts(self):
        import time
        self.assertEqual(cd.load_usage(self.file), self.EMPTY)
        self.assertFalse(os.path.exists(self.file))                     # reading makes no file
        for kind, name, now in (("section", "Sound", 100), ("change", "Music", 110), ("change", " Music ", 120.9),
                                ("search", "Scroll SPEED", 130), ("found", "Scroll speed", 131), ("section", "Sound", 140)):
            cd.note_use(kind, name, self.file, now=now)
        self.assertEqual(cd.load_usage(self.file), {
            "since": 100, "sections": {"Sound": 2}, "searches": [{"words": "scroll speed", "at": 130}],
            "rows": {"Music": {"changed": 2, "found": 0, "last": 120}, "Scroll speed": {"changed": 0, "found": 1, "last": 0}}})
        cd.note_use("change", "Music", self.file)                       # without a time: now
        self.assertAlmostEqual(cd.load_usage(self.file)["rows"]["Music"]["last"], time.time(), delta=5)

    def test_what_is_not_counted(self):
        for kind, name in (("delete", "Music"), ("", "Music"), (None, "Music"), (["change"], "Music"), ("change", ""), ("change", "  "),
                           ("change", None), ("change", 7), ("change", "x" * 121), ("search", "x" * 121)):
            cd.note_use(kind, name, self.file, now=1)
        self.assertFalse(os.path.exists(self.file))
        cd.note_use("change", "x" * 120, self.file, now=1)
        self.assertEqual(list(cd.load_usage(self.file)["rows"]), ["x" * 120])

    def test_the_last_200_searches_stay(self):
        for n in range(205):
            cd.note_use("search", f"word {n}", self.file, now=n + 1)
        searches = cd.load_usage(self.file)["searches"]
        self.assertEqual((len(searches), searches[0]["words"], searches[-1]), (200, "word 5", {"words": "word 204", "at": 205}))

    def test_a_damaged_file_is_kept_and_a_bad_entry_left_out(self):
        for broken in (b"{broken", b"[1, 2]", b"\xff\xfe\x00"):
            self.write(os.path.join("desk", "usage.json"), broken)
            self.assertEqual(cd.load_usage(self.file), self.EMPTY)
            cd.note_use("change", "Music", self.file, now=5)
            with open(self.file + ".bad", "rb") as f:
                self.assertEqual(f.read(), broken)
            self.assertEqual(cd.load_usage(self.file)["rows"], {"Music": {"changed": 1, "found": 0, "last": 5}})
        self.write(os.path.join("desk", "usage.json"), b'{"since": "x", "rows": {"A": {"changed": 3, "last": -1}, "B": 4, "C": {"changed": true}},'
                   b' "sections": {"Sound": 2, "Bad": "2"}, "searches": [{"words": "a"}, {"words": 1}, 5]}')
        self.assertEqual(cd.load_usage(self.file), {
            "since": 0, "rows": {"A": {"changed": 3, "found": 0, "last": 0}, "C": {"changed": 0, "found": 0, "last": 0}},
            "sections": {"Sound": 2}, "searches": [{"words": "a", "at": 0}]})

    def test_a_file_that_cannot_be_opened_right_now_stays(self):
        from unittest import mock
        cd.note_use("change", "Music", self.file, now=5)
        with mock.patch("builtins.open", side_effect=PermissionError("held")):
            self.assertEqual(cd.load_usage(self.file), self.EMPTY)
            cd.note_use("change", "Music", self.file, now=6)            # this one count is lost, not the file
        self.assertEqual(cd.load_usage(self.file)["rows"]["Music"]["changed"], 1)
        self.assertFalse(os.path.exists(self.file + ".bad"))

    def test_two_threads_lose_no_count(self):
        import threading

        def work(name):
            for _ in range(40):
                cd.note_use("change", "Both", self.file)
                cd.note_use("section", name, self.file)
                cd.load_usage(self.file)
        threads = [threading.Thread(target=work, args=(n,)) for n in ("One", "Two")]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        u = cd.load_usage(self.file)
        self.assertEqual((u["rows"]["Both"]["changed"], u["sections"]), (80, {"One": 40, "Two": 40}))


class GameOverTests(unittest.TestCase):
    """Field Desk hides while the game runs: when is the game over?"""

    def over(self, seen, appear=30.0):
        """Feed `seen` (one answer per check) and return how many checks it took; the list must be long enough."""
        answers, naps = list(seen), []
        cd.wait_for_game_over(lambda: answers.pop(0), sleep=naps.append, poll=2.0, appear=appear)
        return len(seen) - len(answers), naps

    def test_running_then_gone_twice(self):
        checks, naps = self.over([True, True, False, False, True])
        self.assertEqual((checks, naps), (4, [2.0, 2.0, 2.0]))

    def test_one_gone_between_two_running_is_not_the_end(self):
        self.assertEqual(self.over([True, False, True, False, False, True])[0], 5)

    def test_a_game_that_is_slow_to_appear_is_waited_for(self):
        self.assertEqual(self.over([False, False, False, True, False, False, True])[0], 6)

    def test_a_game_that_never_appears_ends_after_the_wait(self):
        checks, naps = self.over([False] * 40, appear=30.0)
        self.assertEqual(checks, 17)                  # 15 checks cover the 30 s, then two more say gone
        self.assertEqual(sum(naps), 32.0)


class ApplyTests(unittest.TestCase):
    def test_apply_calls_the_builder_in_order(self):
        b, log = FakeBuilder(language=b"  LocalFontFile = C:\\f.otf\r\n"), []
        self.assertEqual(cd.apply_addons(["A", "B"], log=log.append, running=not_running, builder=b), ["A", "B"])
        self.assertEqual(b.calls, [("chaos_archives", "G", ("A", "B")), ("chaos_loose_files", "G"),
                                   ("vanguard_fixes", "G", "O", ("p1", "p2")), ("emoji_files",),
                                   ("write_caption_font",),
                                   ("build", os.path.join("M", "Shockwave Chaos"), ("p1", "p2"), ("l",), ("e",))])
        self.assertEqual(log, ["copy   V001_x.big"])

    def test_apply_tells_each_step_and_counts_the_archives(self):
        class Two(FakeBuilder):
            def build(self, mod_dir, paths, loose, fixes, log, emoji):
                log("remove V009_old.big (no longer wanted)")
                log("same   V001_a.big")
                log("copy   V002_b.big")
                log("write  V003_fixes.big (12 fixes)")
        steps = []
        cd.apply_addons(["A"], mod_dir="X", log=lambda _l: None, running=not_running, builder=Two(),
                        progress=lambda what, done, total: steps.append((what, done, total)))
        self.assertEqual(steps, [
            ("Reading the chosen add-ons", 0, None),
            ("Reading Chaos's loose files", 1, 5),
            ("Making the fixes for Vanguard", 2, 5),
            ("Removing V009_old.big", 2, 5),
            ("Already up to date: V001_a.big", 3, 5),
            ("Copying V002_b.big", 4, 5),
            ("Writing V003_fixes.big", 4, 5)])

    def test_apply_skips_the_font_when_the_fixes_do_not_name_it(self):
        b = FakeBuilder()
        cd.apply_addons([], mod_dir="X", log=lambda _l: None, running=not_running, builder=b)
        self.assertNotIn(("write_caption_font",), b.calls)
        self.assertEqual(b.calls[-1][1], "X")

    def test_apply_refuses_while_running(self):
        b = FakeBuilder()
        with self.assertRaises(cd.DeskError) as caught:
            cd.apply_addons(["A"], running=running, builder=b)
        self.assertEqual(str(caught.exception), "Close the game first.")
        self.assertEqual(b.calls, [])

    def test_apply_failure_keeps_pending(self):
        settings = {"mod": "Shockwave Chaos", "addons": ["A"], "applied": []}
        for step in ("chaos_archives", "vanguard_fixes", "build"):
            with self.assertRaises(cd.DeskError) as caught:
                settings["applied"] = cd.apply_addons(settings["addons"], running=not_running,
                                                      builder=FakeBuilder(fail=step), log=lambda _l: None)
            self.assertIn("went wrong", str(caught.exception))
            self.assertTrue(cd.pending(settings))
        settings["applied"] = cd.apply_addons(settings["addons"], running=not_running, builder=FakeBuilder(),
                                              log=lambda _l: None)
        self.assertFalse(cd.pending(settings))

    def test_apply_turns_a_file_error_into_a_message(self):
        class Locked(FakeBuilder):
            def build(self, *a, **k):
                raise PermissionError(13, "Permission denied", "V001_x.big")

        with self.assertRaises(cd.DeskError) as caught:
            cd.apply_addons([], running=not_running, builder=Locked(), log=lambda _l: None)
        self.assertIn("V001_x.big", str(caught.exception))

    def test_pending(self):
        self.assertFalse(cd.pending({"addons": ["A", "B"], "applied": ["B", "A"]}))    # order does not matter
        self.assertTrue(cd.pending({"addons": ["A"], "applied": ["A", "B"]}))
        self.assertTrue(cd.pending({"addons": ["A"], "applied": None}))
        self.assertFalse(cd.pending({"addons": None, "applied": None}))
        self.assertTrue(cd.pending({"addons": ["A"], "applied": ["A"], "applying": ["A"]}))   # an Apply did not finish


class HudTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.user = self.tmp.name
        self.ini = os.path.join(self.user, cd.HUD_FILE)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, text):
        with open(self.ini, "w", encoding="latin-1", newline="") as f:
            f.write(text)

    def read(self):
        with open(self.ini, encoding="latin-1", newline="") as f:
            return f.read()

    def picture(self, size=(300, 400), name="girl.png"):
        from PIL import Image
        path = os.path.join(self.user, name)
        Image.new("RGB", size, (200, 40, 90)).save(path)
        return path

    def test_no_file_is_vanguards_own_look(self):
        self.assertEqual(cd.hud_settings(self.user), {"icons": False, "bar": "old", "picture": False, "theme": False})
        self.assertEqual(cd.hud_settings(""), {"icons": False, "bar": "old", "picture": False, "theme": False})

    def test_a_choice_changes_its_line_and_keeps_the_rest(self):
        self.write("MessageDelaySeconds = 10\r\nSpectatorUI = generalsx\r\nPlayerHudInSoloMaps = 1\r\n")
        cd.set_hud(self.user, "icons", True, running=lambda: False)
        cd.set_hud(self.user, "bar", "usage", running=lambda: False)
        self.assertEqual(self.read(), "MessageDelaySeconds = 10\r\nSpectatorUI = generalsx\r\nPlayerHudInSoloMaps = 1\r\n"
                                      "PlayerHudIcons = 1\r\nPlayerPowerBar = 1\r\n")
        cd.set_hud(self.user, "bar", "off", running=lambda: False)
        cd.set_hud(self.user, "icons", False, running=lambda: False)
        self.assertEqual(self.read(), "MessageDelaySeconds = 10\r\nSpectatorUI = generalsx\r\nPlayerHudInSoloMaps = 1\r\n"
                                      "PlayerHudIcons = 0\r\nPlayerPowerBar = 2\r\n")
        self.assertEqual(cd.hud_settings(self.user), {"icons": False, "bar": "off", "picture": False, "theme": False})

    def test_a_key_in_other_letters_is_the_same_line(self):
        self.write("playerhudicons=0\n")
        cd.set_hud(self.user, "icons", True, running=lambda: False)
        self.assertEqual(self.read(), "PlayerHudIcons = 1\n")

    def test_nothing_changes_while_the_game_runs(self):
        self.write("SpectatorUI = generalsx\r\n")
        for change in (lambda: cd.set_hud(self.user, "icons", True, running=lambda: True),
                       lambda: cd.set_picture(self.user, self.picture(), running=lambda: True),
                       lambda: cd.clear_picture(self.user, running=lambda: True)):
            with self.assertRaises(cd.DeskError) as e:
                change()
            self.assertEqual(str(e.exception), cd.CLOSE_FIRST)
        self.assertEqual(self.read(), "SpectatorUI = generalsx\r\n")
        self.assertFalse(os.path.exists(os.path.join(self.user, cd.HUD_PICTURE)))

    def test_odd_choices_are_refused(self):
        for what, value in (("bar", "thick"), ("colour", "red")):
            with self.assertRaises(cd.DeskError):
                cd.set_hud(self.user, what, value, running=lambda: False)
        with self.assertRaises(cd.DeskError) as e:
            cd.set_hud(os.path.join(self.user, "gone"), "icons", True, running=lambda: False)
        self.assertEqual(str(e.exception), cd.NO_USER_DIR)
        self.assertFalse(os.path.exists(self.ini))

    def test_picture_becomes_a_square_tga_and_its_shape_a_line(self):
        cd.set_picture(self.user, self.picture((300, 400)), running=lambda: False)
        with open(os.path.join(self.user, cd.HUD_PICTURE), "rb") as f:
            tga = f.read()
        self.assertEqual(tga[:3], bytes([0, 0, 2]))
        self.assertEqual((int.from_bytes(tga[12:14], "little"), int.from_bytes(tga[14:16], "little")), (512, 512))
        self.assertEqual((tga[16], len(tga)), (32, 18 + 512 * 512 * 4))
        self.assertEqual(tga[18:22], bytes([90, 40, 200, 255]))        # blue, green, red, solid
        self.assertEqual(self.read(), "PlayerPicture = 750\r\n")
        self.assertTrue(cd.hud_settings(self.user)["picture"])

    def test_not_a_picture_is_refused_and_nothing_is_written(self):
        bad = os.path.join(self.user, "notes.txt")
        with open(bad, "w") as f:
            f.write("hello")
        with self.assertRaises(cd.DeskError) as e:
            cd.set_picture(self.user, bad, running=lambda: False)
        self.assertIn("notes.txt could not be read as a picture", str(e.exception))
        with self.assertRaises(cd.DeskError):
            cd.set_picture(self.user, self.picture((8, 8), "dot.png"), running=lambda: False)
        self.assertFalse(os.path.exists(os.path.join(self.user, cd.HUD_PICTURE)))
        self.assertFalse(os.path.exists(self.ini))

    def test_remove_picture(self):
        cd.set_picture(self.user, self.picture(), running=lambda: False)
        cd.clear_picture(self.user, running=lambda: False)
        self.assertFalse(os.path.exists(os.path.join(self.user, cd.HUD_PICTURE)))
        self.assertEqual(self.read(), "PlayerPicture = 0\r\n")
        self.assertFalse(cd.hud_settings(self.user)["picture"])
        cd.clear_picture(self.user, running=lambda: False)             # twice is fine

    def test_a_side_has_its_own_picture(self):
        cd.set_picture(self.user, self.picture((400, 400)), running=lambda: False, side="china")
        self.assertEqual(self.read(), "PlayerPictureChina = 1000\r\n")
        self.assertTrue(os.path.isfile(os.path.join(self.user, "Textures", "GXOwnPicture_china.tga")))
        self.assertFalse(os.path.exists(os.path.join(self.user, cd.HUD_PICTURE)))       # the one for every side is not touched
        self.assertEqual(cd.side_pictures(self.user), {"usa": False, "china": True, "gla": False})
        self.assertFalse(cd.hud_settings(self.user)["picture"])
        cd.clear_picture(self.user, running=lambda: False, side="china")
        self.assertEqual(self.read(), "PlayerPictureChina = 0\r\n")
        self.assertEqual(cd.side_pictures(self.user), {"usa": False, "china": False, "gla": False})
        for change in (lambda: cd.set_picture(self.user, self.picture(), running=lambda: False, side="..\\x"),
                       lambda: cd.clear_picture(self.user, running=lambda: False, side="boss")):
            with self.assertRaises(cd.DeskError):
                change()
        self.assertEqual(cd.side_pictures(None), {"usa": False, "china": False, "gla": False})

    def test_faction_logo_looks(self):
        self.assertEqual(cd.logo_settings(None), {"look": "default", "place": "corner"})
        with open(os.path.join(self.user, cd.OPTIONS_FILE), "w") as f:
            f.write("Resolution = 2560 1600\n")
        cd.set_logo_look(self.user, "flat", running=lambda: False)
        first = {}
        for side in cd.SIDES:
            for name, edge in (("GXLogo_", 512), ("GXLogoSmall_", 128)):
                with open(os.path.join(self.user, "Textures", f"{name}{side}.tga"), "rb") as f:
                    first[name + side] = tga = f.read()
                self.assertEqual((int.from_bytes(tga[12:14], "little"), int.from_bytes(tga[14:16], "little"), tga[16], len(tga)),
                                 (edge, edge, 32, 18 + edge * edge * 4))
                self.assertEqual(tga[18:22], bytes(4))                  # see-through around the logo
        self.assertEqual((self.read(), cd.logo_settings(self.user)["look"]), ("PlayerLogoLook = 1\r\n", "flat"))
        cd.set_logo_look(self.user, "metal", running=lambda: False)
        with open(os.path.join(self.user, "Textures", "GXLogo_usa.tga"), "rb") as f:
            self.assertNotEqual(f.read(), first["GXLogo_usa"])
        self.assertEqual(self.read(), "PlayerLogoLook = 2\r\n")
        cd.set_logo_look(self.user, "default", running=lambda: False)
        self.assertEqual((self.read(), cd.logo_settings(self.user)["look"]), ("PlayerLogoLook = 0\r\n", "default"))
        with self.assertRaises(cd.DeskError):
            cd.set_logo_look(self.user, "gold", running=lambda: False)
        with self.assertRaises(cd.DeskError) as e:
            cd.set_logo_look(self.user, "flat", running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)

    def test_the_big_logo_keeps_its_shape_on_the_users_screen(self):
        for screen in ((2560, 1600), (1920, 1080), (1024, 768)):
            big, small = cd._logo_pictures("metal", "china", screen)      # the China logo is nearly round
            left, top, right, bottom = big.getbbox()
            shown = ((right - left) / 512 * cd.LOGO_BOX[0] * screen[0] / 1920) / ((bottom - top) / 512 * cd.LOGO_BOX[1] * screen[1] / 1080)
            self.assertAlmostEqual(shown, 942 / 1006, delta=0.02)
            self.assertEqual((big.size, small.size), ((512, 512), (128, 128)))
            box = small.getbbox()
            self.assertTrue(box[0] >= 16 and box[1] >= 16 and box[2] <= 112 and box[3] <= 112)

    def test_general_icon_looks(self):
        self.assertEqual((cd.general_look(None), cd.general_look(self.user)), ("default", "default"))
        cd.set_general_look(self.user, "metal", running=lambda: False)
        seen = set()
        for name in cd.GENERALS + cd.SIDES:                          # a plain side wears our faction logo
            with open(os.path.join(self.user, "Textures", f"GXGeneral_{name}.tga"), "rb") as f:
                tga = f.read()
            self.assertEqual((int.from_bytes(tga[12:14], "little"), int.from_bytes(tga[14:16], "little"), tga[16], len(tga)),
                             (64, 64, 32, 18 + 64 * 64 * 4))
            rows = [tga[18 + y * 256:18 + y * 256 + 256] for y in range(64)]
            self.assertEqual(b"".join(rows[:8] + rows[56:]), bytes(256 * 16))       # the game cuts these 8 off all around
            self.assertTrue(any(tga[18 + 3::4]))
            seen.add(tga)
        self.assertEqual(len(seen), 15)                              # fifteen different pictures
        self.assertEqual((self.read(), cd.general_look(self.user)), ("PlayerGeneralLook = 2\r\n", "metal"))
        self.assertEqual(cd.logo_settings(self.user)["look"], "default")    # the faction logo is a switch of its own
        cd.set_general_look(self.user, "default", running=lambda: False)
        self.assertEqual((self.read(), cd.general_look(self.user)), ("PlayerGeneralLook = 0\r\n", "default"))
        self.write("PlayerGeneralLook = 9\r\n")
        self.assertEqual(cd.general_look(self.user), "default")
        with self.assertRaises(cd.DeskError):
            cd.set_general_look(self.user, "gold", running=lambda: False)
        with self.assertRaises(cd.DeskError) as e:
            cd.set_general_look(self.user, "flat", running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)

    def test_medal_looks(self):
        self.assertEqual((cd.medal_look(None), cd.medal_look(self.user)), ("default", "default"))
        cd.set_medal_look(self.user, "metal", running=lambda: False)
        seen, light = set(), {}
        for name in cd.GENERALS:
            for state in ("", "_over", "_picked"):                   # plain, under the mouse, picked
                with open(os.path.join(self.user, "Textures", f"GXMedal_{name}{state}.tga"), "rb") as f:
                    tga = f.read()
                self.assertEqual((int.from_bytes(tga[12:14], "little"), int.from_bytes(tga[14:16], "little"), tga[16], len(tga)),
                                 (128, 128, 32, 18 + 128 * 128 * 4))
                rows = [tga[18 + y * 512:18 + y * 512 + 512] for y in range(128)]
                self.assertEqual(b"".join(rows[:16] + rows[112:]), bytes(512 * 32))     # the game cuts these 16 off all around
                seen.add(tga)
                light[name, state] = sum(tga[18 + 3::4])
            self.assertGreater(light[name, "_picked"], light[name, ""])     # the picked one has a glow around it
        self.assertEqual(len(seen), 36)
        self.assertEqual((self.read(), cd.medal_look(self.user)), ("PlayerMedalLook = 2\r\n", "metal"))
        self.assertEqual(cd.general_look(self.user), "default")      # the general icon is a switch of its own
        cd.set_medal_look(self.user, "default", running=lambda: False)
        self.assertEqual((self.read(), cd.medal_look(self.user)), ("PlayerMedalLook = 0\r\n", "default"))
        self.write("PlayerMedalLook = 9\r\n")
        self.assertEqual(cd.medal_look(self.user), "default")
        with self.assertRaises(cd.DeskError):
            cd.set_medal_look(self.user, "gold", running=lambda: False)
        with self.assertRaises(cd.DeskError) as e:
            cd.set_medal_look(self.user, "flat", running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)

    def portraits(self, look):
        """A set of portraits on this PC: every file in its own grey."""
        from PIL import Image
        folder = os.path.join(self.user, "sets")
        os.makedirs(os.path.join(folder, look))
        names = [f"{g}{pose}" for g in cd.GENERALS for pose in ("", "_lost", "_won")]
        for i, name in enumerate(names):
            Image.new("RGB", (300, 300), (3 * i + 40,) * 3).save(os.path.join(folder, look, name + ".jpg"), quality=100)
        return folder

    def test_portrait_looks(self):
        self.assertEqual((cd.portrait_look(None), cd.portrait_look(self.user)), ("default", "default"))
        folder = self.portraits("hd")
        cd.set_portrait_look(self.user, "hd", running=lambda: False, source_dir=folder)
        self.assertEqual((self.read(), cd.portrait_look(self.user)), ("PlayerPortraitLook = 1\r\n", "hd"))
        made = sorted(n for n in os.listdir(os.path.join(self.user, "Textures")) if n.startswith("GXPortrait_"))
        versus = made.pop(made.index("GXPortrait_versus.tga"))   # gxPortraitVersus: 512 square, see-through around it
        with open(os.path.join(self.user, "Textures", versus), "rb") as f:
            tga = f.read()
        self.assertEqual((tga[12:17], len(tga), tga[18 + 3]), (bytes([0, 2, 0, 2, 32]), 18 + 512 * 512 * 4, 0))
        self.assertEqual(len(made), 48)                          # gxLogoLook asks for 44 of these,
        for name in ("armor_lost", "armor_won", "salvage_lost", "salvage_won"):      # gxPortraitFor for the last four
            self.assertIn(f"GXPortrait_{name}.tga", made)
        middle = {}
        for name in made:
            with open(os.path.join(self.user, "Textures", name), "rb") as f:
                tga = f.read()
            side = 512 if name.endswith("_small.tga") else 1024
            self.assertEqual((int.from_bytes(tga[12:14], "little"), int.from_bytes(tga[14:16], "little"), tga[16], len(tga)),
                             (side, side, 32, 18 + side * side * 4))
            middle[name] = tga[18 + side * side * 2]
            self.assertEqual(tga[18 + side * side * 2 + 3], 255)
        self.assertEqual(middle["GXPortrait_nuke.tga"], middle["GXPortrait_nuke_small.tga"])
        self.assertEqual(len({v for k, v in middle.items() if "_small" not in k}), 36)     # no general has another's picture
        cd.set_portrait_look(self.user, "default", running=lambda: False)
        self.assertEqual((self.read(), cd.portrait_look(self.user)), ("PlayerPortraitLook = 0\r\n", "default"))
        with self.assertRaises(cd.DeskError):
            cd.set_portrait_look(self.user, "metal", running=lambda: False, source_dir=folder)
        with self.assertRaises(cd.DeskError) as e:
            cd.set_portrait_look(self.user, "hd", running=lambda: True, source_dir=folder)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)

    def test_both_generals_at_the_end(self):
        self.assertEqual((cd.both_generals_on(None), cd.both_generals_on(self.user)), (False, False))    # the game's own: the enemy alone
        cd.set_both_generals(self.user, True, running=lambda: False)
        self.assertEqual((self.read(), cd.both_generals_on(self.user)), ("PlayerBothGenerals = 1\r\n", True))
        cd.set_both_generals(self.user, False, running=lambda: False)
        self.assertEqual((self.read(), cd.both_generals_on(self.user)), ("PlayerBothGenerals = 0\r\n", False))
        with self.assertRaises(cd.DeskError) as e:
            cd.set_both_generals(self.user, True, running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)

    def test_half_a_portrait_set_changes_nothing(self):
        folder = self.portraits("anime")
        os.remove(os.path.join(folder, "anime", "tank_won.jpg"))
        for look in ("anime", "hd"):                             # one file missing, the whole set missing
            with self.assertRaises(cd.DeskError) as e:
                cd.set_portrait_look(self.user, look, running=lambda: False, source_dir=folder)
            self.assertIn("not on this PC: " + ("tank_won.jpg" if look == "anime" else "airforce.jpg"), str(e.exception))
        self.assertEqual(cd.portrait_look(self.user), "default")
        self.assertFalse(os.path.isdir(os.path.join(self.user, "Textures")))

    def test_honor_looks(self):
        self.assertEqual((cd.honor_look(None), cd.honor_look(self.user)), ("default", "default"))
        for look, number in (("flat", 1), ("metal", 2)):
            cd.set_honor_look(self.user, look, running=lambda: False)
            seen = set()
            for medal in cd.HONORS:
                for step in ("bronze", "silver", "gold"):
                    with open(os.path.join(self.user, "Textures", f"GXHonor_{medal}_{step}.tga"), "rb") as f:
                        tga = f.read()
                    self.assertEqual((int.from_bytes(tga[12:14], "little"), int.from_bytes(tga[14:16], "little"), tga[16], len(tga)),
                                     (256, 256, 32, 18 + 256 * 256 * 4))
                    rows = [tga[18 + y * 1024:18 + y * 1024 + 1024] for y in range(256)]
                    self.assertEqual(b"".join(rows[:16] + rows[240:]), bytes(1024 * 32))     # the game cuts these 16 off
                    self.assertEqual(rows[128][128 * 4 + 3], 255)            # no see-through middle
                    seen.add(tga)
            self.assertEqual(len(seen), 36)
            self.assertEqual((self.read(), cd.honor_look(self.user)), (f"PlayerHonorLook = {number}\r\n", look))
        self.assertEqual(cd.medal_look(self.user), "default")        # the Challenge medals are a switch of their own
        cd.set_honor_look(self.user, "default", running=lambda: False)
        self.assertEqual((self.read(), cd.honor_look(self.user)), ("PlayerHonorLook = 0\r\n", "default"))
        with self.assertRaises(cd.DeskError):
            cd.set_honor_look(self.user, "gold", running=lambda: False)
        with self.assertRaises(cd.DeskError) as e:
            cd.set_honor_look(self.user, "flat", running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)

    def test_logo_place(self):
        for place, number in (("behind", 2), ("off", 0), ("corner", 1)):
            cd.set_picture_logo(self.user, place, running=lambda: False)
            self.assertEqual((self.read(), cd.logo_settings(self.user)["place"]), (f"PlayerPictureLogo = {number}\r\n", place))
        self.write("PlayerPictureLogo = 9\r\nPlayerLogoLook = 7\r\n")
        self.assertEqual(cd.logo_settings(self.user), {"look": "default", "place": "corner"})
        with self.assertRaises(cd.DeskError):
            cd.set_picture_logo(self.user, "top", running=lambda: False)

    def test_a_line_without_its_file_is_no_picture(self):
        self.write("PlayerPicture = 750\r\n")
        self.assertFalse(cd.hud_settings(self.user)["picture"])


class HudThemeTests(unittest.TestCase):
    def test_faction_colours_switch(self):
        with tempfile.TemporaryDirectory() as user:
            with open(os.path.join(user, cd.HUD_FILE), "w", newline="") as f:
                f.write("PlayerHudIcons = 1\r\n")
            cd.set_hud(user, "theme", True, running=lambda: False)
            with open(os.path.join(user, cd.HUD_FILE), newline="") as f:
                self.assertEqual(f.read(), "PlayerHudIcons = 1\r\nPlayerHudTheme = 1\r\n")
            self.assertEqual(cd.hud_settings(user), {"icons": True, "bar": "old", "picture": False, "theme": True})
            cd.set_hud(user, "theme", False, running=lambda: False)
            self.assertFalse(cd.hud_settings(user)["theme"])
            with self.assertRaises(cd.DeskError) as e:
                cd.set_hud(user, "theme", True, running=lambda: True)
            self.assertEqual(str(e.exception), cd.CLOSE_FIRST)


class EngineFixTests(unittest.TestCase):
    def test_the_fix_is_listed_as_on_and_required(self):
        rows = cd.engine_fixes()
        self.assertEqual([r["key"] for r in rows], ["PassengersOffGrid", "AiDozerSearchOnce"])
        self.assertTrue(all(r["on"] and r["required"] and r["name"] and r["note"] for r in rows))

    def test_a_fix_switched_off_by_hand_is_switched_on_again(self):
        with tempfile.TemporaryDirectory() as user:
            with open(os.path.join(user, cd.HUD_FILE), "w", newline="") as f:
                f.write("PlayerHudIcons = 1\r\nPassengersOffGrid = 0\r\n")
            cd.keep_engine_fixes(user)
            with open(os.path.join(user, cd.HUD_FILE), newline="") as f:
                self.assertEqual(f.read(), "PlayerHudIcons = 1\r\nPassengersOffGrid = 1\r\n")

    def test_a_file_without_the_line_is_left_as_it_is(self):
        with tempfile.TemporaryDirectory() as user:
            with open(os.path.join(user, cd.HUD_FILE), "w", newline="") as f:
                f.write("PlayerHudIcons = 1\r\n")
            cd.keep_engine_fixes(user)
            with open(os.path.join(user, cd.HUD_FILE), newline="") as f:
                self.assertEqual(f.read(), "PlayerHudIcons = 1\r\n")
            cd.keep_engine_fixes(os.path.join(user, "none"))        # no folder, no error
            cd.keep_engine_fixes("")


class RingsAndFontTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.user = os.path.join(self.tmp.name, "user")
        self.fonts = os.path.join(self.tmp.name, "My Fonts")
        os.makedirs(self.user)
        os.makedirs(os.path.join(self.fonts, "sub"))
        for name in ("Zed.ttf", "alpha.OTF", "notes.txt", "set.ttc", os.path.join("sub", "deep.ttf")):
            with open(os.path.join(self.fonts, name), "wb") as f:
                f.write(b"x")

    def tearDown(self):
        self.tmp.cleanup()

    def text(self, name):
        with open(os.path.join(self.user, name), encoding="utf-8", newline="") as f:
            return f.read()

    def test_shortcut_letter_changes_only_its_own_lines(self):
        self.assertEqual(cd.hotkey_settings(self.user), {"on": True, "corner": "BottomLeft"})
        own = b"; GeneralsX key bindings\n\nShowHotKeyIndicators = yes\nGXHotKeyBadgeSize = Small\nCommand_Foo = F\n"
        with open(os.path.join(self.user, cd.KEYS_FILE), "wb") as f:
            f.write(own)
        cd.set_hotkeys(self.user, "on", False, running=lambda: False)
        cd.set_hotkeys(self.user, "corner", "BottomRight", running=lambda: False)
        with open(os.path.join(self.user, cd.KEYS_FILE), "rb") as f:
            self.assertEqual(f.read(), own.replace(b"= yes", b"= no") + b"GXHotKeyBadgeCorner = BottomRight\n")
        self.assertEqual(cd.hotkey_settings(self.user), {"on": False, "corner": "BottomRight"})
        for what, value in (("corner", "Middle"), ("size", "Small")):
            with self.assertRaises(cd.DeskError):
                cd.set_hotkeys(self.user, what, value, running=lambda: False)
        with self.assertRaises(cd.DeskError) as e:
            cd.set_hotkeys(self.user, "on", True, running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)

    def test_keep_log_copies_a_session_with_recorder_lines_once(self):
        log = os.path.join(self.user, cd.GAME_LOG)
        self.assertEqual(cd.keep_log(self.user), "")                    # no log yet
        with open(log, "wb") as f:
            f.write(b"plain start\n")
        self.assertEqual(cd.keep_log(self.user), "")                    # nothing of the recorder in it
        with open(log, "wb") as f:
            f.write(b"x\n[GXREC] f=120 strike.soon SCUD STORM in 60s\n")
        os.utime(log, (1766556000, 1766556000))
        kept = cd.keep_log(self.user)
        self.assertEqual(os.path.dirname(kept), os.path.join(self.user, cd.RECORDER_DIR))
        with open(kept, "rb") as f:
            self.assertIn(b"strike.soon", f.read())
        self.assertEqual(cd.keep_log(self.user), kept)                  # the same session is not copied twice
        self.assertEqual(len(os.listdir(os.path.dirname(kept))), 1)
        for i in range(1, 5):                                           # older ones go past the limit
            os.utime(log, (1766556000 + 100 * i, 1766556000 + 100 * i))
            last = cd.keep_log(self.user, keep=3)
        names = sorted(os.listdir(os.path.dirname(kept)))
        self.assertEqual((len(names), os.path.basename(last)), (3, names[-1]))
        self.assertEqual(cd.keep_log(os.path.join(self.user, "none")), "")

    def test_keep_log_joins_the_parts_of_a_long_match_in_order(self):
        for name, data in (("generals-stderr-start.log", b"launch\n"), ("generals-stderr-mid.log", b"[GXREC] middle\n"),
                           (cd.GAME_LOG, b"newest\n")):
            with open(os.path.join(self.user, name), "wb") as f:
                f.write(data)
        with open(cd.keep_log(self.user), "rb") as f:                   # the recorder lines may sit in an older part
            self.assertEqual(f.read(), b"launch\n[GXREC] middle\nnewest\n")
    def test_zoom_height_changes_only_its_line_of_the_options(self):
        self.assertEqual(cd.zoom_height(self.user), 310)                # no file: Vanguard's own
        own = b"UseShadowVolumes = no\r\nMaxCameraHeight = 450\r\nGXDisplayMode = borderless\r\n"
        with open(os.path.join(self.user, cd.OPTIONS_FILE), "wb") as f:
            f.write(own)
        self.assertEqual(cd.zoom_height(self.user), 450)
        cd.set_zoom_height(self.user, 600, running=lambda: False)
        with open(os.path.join(self.user, cd.OPTIONS_FILE), "rb") as f:
            self.assertEqual(f.read(), own.replace(b"450", b"600"))
        self.assertEqual(cd.zoom_height(self.user), 600)
        for bad in (700, "450", True, None):
            with self.assertRaises(cd.DeskError):
                cd.set_zoom_height(self.user, bad, running=lambda: False)
        with self.assertRaises(cd.DeskError) as e:
            cd.set_zoom_height(self.user, 350, running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)
        with open(os.path.join(self.user, cd.OPTIONS_FILE), "wb") as f:
            f.write(b"MaxCameraHeight = 99999.0\r\n")
        self.assertEqual(cd.zoom_height(self.user), 1000)               # as the game clamps it
        with open(os.path.join(self.user, cd.OPTIONS_FILE), "wb") as f:
            f.write(b"MaxCameraHeight = far\r\n")
        self.assertEqual(cd.zoom_height(self.user), 310)

    def test_strikes_file(self):
        self.assertEqual(cd.strikes_settings(self.user), {"on": True, "seconds": 60, "attacks": True})
        self.assertEqual(cd.strikes_settings(""), {"on": True, "seconds": 60, "attacks": True})
        cd.set_strikes(self.user, "seconds", 90, running=lambda: False)
        cd.set_strikes(self.user, "on", False, running=lambda: False)
        self.assertEqual(self.text(cd.STRIKES_FILE), "WarnSeconds = 90\r\nStrikes = Off\r\n")
        self.assertEqual(cd.strikes_settings(self.user), {"on": False, "seconds": 90, "attacks": True})
        cd.set_strikes(self.user, "on", True, running=lambda: False)
        cd.set_strikes(self.user, "attacks", False, running=lambda: False)
        self.assertFalse(cd.strikes_settings(self.user)["attacks"])
        cd.set_strikes(self.user, "attacks", True, running=lambda: False)
        self.assertEqual(self.text(cd.STRIKES_FILE), "WarnSeconds = 90\r\nStrikes = On\r\nAttacks = On\r\n")
        with open(os.path.join(self.user, cd.STRIKES_FILE), "w") as f:
            f.write("warnseconds = 5000\nstrikes = no\n")
        self.assertEqual(cd.strikes_settings(self.user), {"on": False, "seconds": 300, "attacks": True})    # as the game clamps it
        for what, value in (("seconds", 45), ("seconds", "60"), ("siren", True)):
            with self.assertRaises(cd.DeskError):
                cd.set_strikes(self.user, what, value, running=lambda: False)
        with self.assertRaises(cd.DeskError) as e:
            cd.set_strikes(self.user, "on", True, running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)

    def test_names_file(self):
        self.assertEqual(cd.names_settings(self.user), {"names": True, "badges": True, "size": 100})
        self.assertEqual(cd.names_settings(""), {"names": True, "badges": True, "size": 100})
        cd.set_names(self.user, "names", False, running=lambda: False)
        cd.set_names(self.user, "size", 140, running=lambda: False)
        self.assertEqual(self.text(cd.NAMES_FILE), "Names = Off\r\nNameSize = 140\r\n")
        cd.set_names(self.user, "badges", False, running=lambda: False)
        cd.set_names(self.user, "names", True, running=lambda: False)
        self.assertEqual(self.text(cd.NAMES_FILE), "Names = On\r\nNameSize = 140\r\nBadges = Off\r\n")
        self.assertEqual(cd.names_settings(self.user), {"names": True, "badges": False, "size": 140})
        with open(os.path.join(self.user, cd.NAMES_FILE), "w") as f:
            f.write("NameFont = Rajdhani\nNameSize = 900\nnames = no\n")
        self.assertEqual(cd.names_settings(self.user), {"names": False, "badges": True, "size": 160})
        cd.set_names(self.user, "size", 60, running=lambda: False)
        self.assertEqual(self.text(cd.NAMES_FILE), "NameFont = Rajdhani\r\nNameSize = 60\r\nnames = no\r\n")   # other lines stay
        for what, value in (("size", 75), ("font", "x"), ("size", "100")):
            with self.assertRaises(cd.DeskError):
                cd.set_names(self.user, what, value, running=lambda: False)
        with self.assertRaises(cd.DeskError) as e:
            cd.set_names(self.user, "names", True, running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)

    def test_build_has_reads_the_exe_again_only_when_it_changes(self):
        run = os.path.join(self.tmp.name, "run")
        os.makedirs(run)
        self.assertFalse(cd.build_has(cd.LIVE_MARK, run))              # no exe
        exe = os.path.join(run, cd.EXE)
        with open(exe, "wb") as f:
            f.write(b"old game")
        self.assertFalse(cd.build_has(cd.LIVE_MARK, run))
        with open(exe, "wb") as f:
            f.write(b"new game that reads GXNames.ini at a match's start")
        self.assertTrue(cd.build_has(cd.LIVE_MARK, run))

    def test_ring_look_is_classic_until_picked_and_keeps_the_other_lines(self):
        self.assertEqual(cd.ring_look(""), {"look": "Classic", "choices": ["Classic", "Lite", "Busy", "hud-glow", "bar-scope", "scope-ruler", "scope-lock", "dash-glow", "spokes", "zone", "soft-zone", "radar"], "names": {c: cd.RING_LOOK_NAMES.get(c, c) for c in cd.RING_LOOKS}, "ready": False})
        self.assertEqual(cd.ring_look(self.user)["look"], "Classic")
        with open(os.path.join(self.user, "GXRings.ini"), "w") as f:
            f.write("Rings = Off\nDashes = Pieces\nlook = busy\n")
        self.assertEqual(cd.ring_look(self.user)["look"], "Busy")
        cd.set_ring_look(self.user, "Lite", running=lambda: False)
        with open(os.path.join(self.user, "GXRings.ini")) as f:
            self.assertEqual(f.read().split(), "Rings = Off Dashes = Pieces Look = Lite".split())
        self.assertFalse(cd.rings_on(self.user))
        with open(os.path.join(self.user, "GXRings.ini"), "w") as f:
            f.write("Look = Neon\n")
        self.assertEqual(cd.ring_look(self.user)["look"], "Classic")          # as the game: an unknown word is Classic
        with self.assertRaises(cd.DeskError):
            cd.set_ring_look(self.user, "Neon", running=lambda: False)
        with self.assertRaises(cd.DeskError) as e:
            cd.set_ring_look(self.user, "Lite", running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)

    def test_ring_look_writes_the_games_word_for_a_tactical_look(self):
        cd.set_ring_look(self.user, "scope-lock", running=lambda: False)
        with open(os.path.join(self.user, "GXRings.ini")) as f:
            self.assertEqual(f.read().split(), "Look = scope-lock".split())
        got = cd.ring_look(self.user)
        self.assertEqual((got["look"], got["names"]["scope-lock"], got["names"]["Lite"]), ("scope-lock", "D Scope Lock", "Lite"))
        self.assertEqual(len(got["choices"]), 12)
        with self.assertRaises(cd.DeskError):
            cd.set_ring_look(self.user, "D Scope Lock", running=lambda: False)     # the shown name is not the game's word

    def test_every_ring_look_has_a_place_for_its_preview_picture(self):
        for look in cd.RING_LOOKS:
            self.assertEqual(cd.SETTING_PICTURES[f"ring look: {look.lower()}"], f"previews/ring-look/{look.lower()}.jpg")
        self.assertEqual(cd.setting_picture_file("Ring look: Radar", repo=self.user), "")      # not on this PC: no picture

    def test_ring_look_is_ready_with_its_layer_list_and_pictures(self):
        self.assertFalse(cd.ring_look(self.user)["ready"])
        open(os.path.join(self.user, "GXRingLooks.txt"), "w").close()
        self.assertFalse(cd.ring_look(self.user)["ready"])
        os.makedirs(os.path.join(self.user, "Textures"), exist_ok=True)
        open(os.path.join(self.user, "Textures", "GXRing_usa_lite.tga"), "w").close()
        self.assertTrue(cd.ring_look(self.user)["ready"])

    def test_rings_are_on_until_the_file_says_off(self):
        self.assertTrue(cd.rings_on(self.user))
        self.assertTrue(cd.rings_on(""))
        cd.set_rings(self.user, False, running=lambda: False)
        self.assertEqual(self.text(cd.RINGS_FILE), "Rings = Off\r\n")
        self.assertFalse(cd.rings_on(self.user))
        cd.set_rings(self.user, True, running=lambda: False)
        self.assertEqual(self.text(cd.RINGS_FILE), "Rings = On\r\n")
        for word in ("off", "NO", "False", "0"):
            with open(os.path.join(self.user, cd.RINGS_FILE), "w") as f:
                f.write(f"; note\nrings={word}\n")
            self.assertFalse(cd.rings_on(self.user), word)

    def test_fonts_of_a_folder(self):
        self.assertEqual(cd.list_fonts(self.fonts), ["alpha.OTF", "Zed.ttf"])       # no .ttc, no sub-folders
        self.assertEqual(cd.list_fonts(os.path.join(self.fonts, "gone")), [])

    def test_font_line_and_back_to_the_games_own(self):
        self.assertEqual(cd.font_file(self.user), "")
        with open(os.path.join(self.user, cd.FONT_FILE), "w", encoding="utf-8", newline="") as f:
            f.write("; one font\r\nKeep = CCN*\r\n")
        path = os.path.join(self.fonts, "Zed.ttf")
        cd.set_font(self.user, path, running=lambda: False)
        self.assertEqual(self.text(cd.FONT_FILE), f"; one font\r\nKeep = CCN*\r\nFontFile = {path}\r\n")
        self.assertEqual(cd.font_file(self.user), path)
        cd.set_font(self.user, "", running=lambda: False)
        self.assertEqual(self.text(cd.FONT_FILE), "; one font\r\nKeep = CCN*\r\nFontFile = \r\n")
        self.assertEqual(cd.font_file(self.user), "")

    def test_a_quoted_path_reads_without_its_quotes(self):
        with open(os.path.join(self.user, cd.FONT_FILE), "w", encoding="utf-8") as f:
            f.write('fontfile = "D:\\Fonts\\A b.ttf"\n')
        self.assertEqual(cd.font_file(self.user), "D:\\Fonts\\A b.ttf")

    def test_refusals(self):
        path = os.path.join(self.fonts, "Zed.ttf")
        for change, words in ((lambda: cd.set_font(self.user, os.path.join(self.fonts, "set.ttc"), running=lambda: False), ".ttf or .otf"),
                              (lambda: cd.set_font(self.user, os.path.join(self.fonts, "gone.ttf"), running=lambda: False), "not there"),
                              (lambda: cd.set_font(self.user, path, running=lambda: True), cd.CLOSE_FIRST),
                              (lambda: cd.set_rings(self.user, False, running=lambda: True), cd.CLOSE_FIRST)):
            with self.assertRaises(cd.DeskError) as e:
                change()
            self.assertIn(words, str(e.exception))
        self.assertEqual(os.listdir(self.user), [])


quiet = lambda: False


class SubtitleBoxTests(unittest.TestCase):
    """The row Subtitle box: one line in the game's GXHud.ini, on without it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.user = self.tmp.name
        self.path = os.path.join(self.user, cd.HUD_FILE)

    def test_on_unless_the_line_says_0(self):
        for user in (self.user, ""):
            self.assertIs(cd.subtitle_box_on(user), True)
        for written, on in (("0", False), ("1", True), ("yes", False)):
            with open(self.path, "w", encoding="latin-1", newline="") as f:
                f.write(f"SubtitleBox = {written}\r\n")
            self.assertIs(cd.subtitle_box_on(self.user), on, written)

    def test_the_switch_writes_its_line_and_leaves_the_others(self):
        with open(self.path, "w", encoding="latin-1", newline="") as f:
            f.write("Subtitles = 1\r\n")
        for on in (True, False):
            cd.set_subtitle_box(self.user, on, running=lambda: False)
            with open(self.path, encoding="latin-1", newline="") as f:
                self.assertEqual(f.read(), f"Subtitles = 1\r\nSubtitleBox = {int(on)}\r\n")
            self.assertIs(cd.subtitle_box_on(self.user), on)

    def test_nothing_changes_while_the_game_runs(self):
        with self.assertRaises(cd.DeskError) as e:
            cd.set_subtitle_box(self.user, True, running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)
        self.assertFalse(os.path.exists(self.path))


class SubtitleTests(unittest.TestCase):
    """The Mission subtitles switch: one line of the game's GXHud.ini."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.user = self.tmp.name
        self.closed = lambda: False

    def write(self, text):
        with open(os.path.join(self.user, cd.HUD_FILE), "w", encoding="latin-1", newline="") as f:
            f.write(text)

    def text(self):
        with open(os.path.join(self.user, cd.HUD_FILE), encoding="latin-1", newline="") as f:
            return f.read()

    def test_off_until_the_file_says_a_number_that_is_not_zero(self):
        self.assertFalse(cd.subtitles_on(self.user))
        self.assertFalse(cd.subtitles_on(""))
        for text, on in (("Subtitles = 1\n", True), ("subtitles=2\n", True), ("Subtitles = 0\n", False),
                         ("Subtitles = yes\n", False), ("; Subtitles = 1\n", False)):
            self.write(text)
            self.assertEqual(cd.subtitles_on(self.user), on, text)

    def test_the_switch_writes_its_line_and_keeps_the_others(self):
        self.write("HudScale = 120\r\nGuardNoChase = 1\r\n")
        cd.set_subtitles(self.user, True, running=self.closed)
        self.assertEqual(self.text(), "HudScale = 120\r\nGuardNoChase = 1\r\nSubtitles = 1\r\n")
        self.assertTrue(cd.subtitles_on(self.user))
        cd.set_subtitles(self.user, False, running=self.closed)
        self.assertEqual(self.text(), "HudScale = 120\r\nGuardNoChase = 1\r\nSubtitles = 0\r\n")
        self.assertFalse(cd.subtitles_on(self.user))

    def test_the_objective_list_has_no_switch_any_more(self):
        self.assertFalse(hasattr(cd, "set_objectives"))                 # retired 2026-12-31: the game always shows it
        self.assertFalse(hasattr(cd, "objectives_on"))

    def test_aim_circles_are_on_until_the_file_says_0(self):
        self.assertTrue(cd.aim_circles_on(self.user))                   # no file: the game draws them
        self.assertTrue(cd.aim_circles_on(""))
        self.write("Subtitles = 1\r\n")
        cd.set_aim_circles(self.user, False, running=self.closed)
        self.assertEqual(self.text(), "Subtitles = 1\r\nAimCircles = 0\r\n")
        self.assertFalse(cd.aim_circles_on(self.user))
        cd.set_aim_circles(self.user, True, running=self.closed)
        self.assertEqual(self.text(), "Subtitles = 1\r\nAimCircles = 1\r\n")
        self.assertTrue(cd.aim_circles_on(self.user))
        with self.assertRaises(cd.DeskError):
            cd.set_aim_circles(self.user, False, running=lambda: True)

    def test_the_tooltip_card_is_on_until_the_file_says_0(self):
        self.assertTrue(cd.tooltip_card_on(self.user))
        self.assertTrue(cd.tooltip_card_on(""))
        cd.set_tooltip_card(self.user, False, running=self.closed)
        self.assertEqual(self.text(), "TooltipCard = 0\r\n")
        self.assertFalse(cd.tooltip_card_on(self.user))
        cd.set_tooltip_card(self.user, True, running=self.closed)
        self.assertTrue(cd.tooltip_card_on(self.user))
        with self.assertRaises(cd.DeskError):
            cd.set_tooltip_card(self.user, False, running=lambda: True)

    def test_the_tooltip_card_has_four_sizes_and_compact_without_a_line(self):
        self.assertEqual(cd.CARD_SIZES, ("large", "tight", "compact", "small"))
        self.assertEqual(cd.card_size(self.user), "compact")
        self.assertEqual(cd.card_size(""), "compact")
        cd.set_card_size(self.user, "large", running=self.closed)
        self.assertEqual(self.text(), "TooltipCardSize = 0\r\n")
        self.assertEqual(cd.card_size(self.user), "large")
        self.assertTrue(cd.tooltip_card_on(self.user))          # the size line is not the card's own switch
        cd.set_card_size(self.user, "small", running=self.closed)
        self.assertEqual(self.text(), "TooltipCardSize = 3\r\n")
        self.assertEqual(cd.card_size(self.user), "small")
        cd.set_tooltip_card(self.user, False, running=self.closed)
        self.assertEqual(cd.card_size(self.user), "small")      # and the switch is not the size
        for size in ("huge", "", None, 2):
            with self.assertRaises(cd.DeskError):
                cd.set_card_size(self.user, size, running=self.closed)
        with self.assertRaises(cd.DeskError):
            cd.set_card_size(self.user, "tight", running=lambda: True)

    def test_a_size_the_game_does_not_know_reads_as_the_games_own(self):
        for line in ("TooltipCardSize = 9", "TooltipCardSize = -1", "TooltipCardSize = big", "TooltipCardSize ="):
            with open(os.path.join(self.user, "GXHud.ini"), "w", newline="") as f:
                f.write(line + "\r\n")
            self.assertEqual(cd.card_size(self.user), "compact", line)

    def test_the_build_tabs_have_symbols_or_words(self):
        self.assertEqual((cd.build_tabs(self.user), cd.build_tabs("")), ("symbols", "symbols"))
        for look, number in (("words", 1), ("symbols", 2)):
            cd.set_build_tabs(self.user, look, running=self.closed)
            self.assertEqual((self.text(), cd.build_tabs(self.user)), (f"BuildTabs = {number}\r\n", look))
        with open(os.path.join(self.user, "GXHud.ini"), "w", newline="") as f:
            f.write("BuildTabs = 0\r\n")
        self.assertEqual(cd.build_tabs(self.user), "symbols")       # as the game reads it
        with self.assertRaises(cd.DeskError):
            cd.set_build_tabs(self.user, "pictures", running=self.closed)
        with self.assertRaises(cd.DeskError):
            cd.set_build_tabs(self.user, "words", running=lambda: True)

    def test_the_selection_box_has_three_looks_and_a_picture_a_unit_without_a_line(self):
        self.assertEqual((cd.selection_box(self.user), cd.selection_box("")), ("units", "units"))
        for look, number in (("off", 0), ("kinds", 1), ("units", 2)):
            cd.set_selection_box(self.user, look, running=self.closed)
            self.assertEqual((self.text(), cd.selection_box(self.user)), (f"PickTypes = {number}\r\n", look))
        for value, look in (("9", "units"), ("-3", "off"), ("no", "off")):      # as the game reads them
            with open(os.path.join(self.user, "GXHud.ini"), "w", newline="") as f:
                f.write(f"PickTypes = {value}\r\n")
            self.assertEqual(cd.selection_box(self.user), look, value)
        with self.assertRaises(cd.DeskError):
            cd.set_selection_box(self.user, "grid", running=self.closed)
        with self.assertRaises(cd.DeskError):
            cd.set_selection_box(self.user, "off", running=lambda: True)

    def test_her_comment_on_the_card_is_on_until_the_file_says_0(self):
        self.assertTrue(cd.tooltip_girl_on(self.user))
        self.assertTrue(cd.tooltip_girl_on(""))
        cd.set_tooltip_girl(self.user, False, running=self.closed)
        self.assertEqual(self.text(), "TooltipGirl = 0\r\n")
        self.assertFalse(cd.tooltip_girl_on(self.user))
        cd.set_tooltip_girl(self.user, True, running=self.closed)
        self.assertTrue(cd.tooltip_girl_on(self.user))
        with self.assertRaises(cd.DeskError):
            cd.set_tooltip_girl(self.user, False, running=lambda: True)

    def test_the_girls_have_an_explaining_face_for_the_card(self):
        self.assertIn("explain", cd.GIRL_FACES)

    def test_a_settings_row_has_a_picture_only_when_its_file_is_there(self):
        import tempfile
        from PIL import Image
        with tempfile.TemporaryDirectory() as repo:
            table = {"aim circles": "previews/a.png", "other row": "previews/missing.png"}
            self.assertEqual(cd.setting_pictures(repo, table), [])
            self.assertEqual(cd.setting_picture("aim circles", repo=repo, cache_dir=os.path.join(repo, "c"), table=table), "")
            os.makedirs(os.path.join(repo, "previews"))
            Image.new("RGB", (900, 300), (200, 150, 40)).save(os.path.join(repo, "previews", "a.png"))
            self.assertEqual(cd.setting_pictures(repo, table), ["aim circles"])
            uri = cd.setting_picture("Aim circles", repo=repo, cache_dir=os.path.join(repo, "c"), table=table)
            self.assertTrue(uri.startswith("data:image/jpeg;base64,"))
            self.assertEqual(cd.setting_picture("other row", repo=repo, cache_dir=os.path.join(repo, "c"), table=table), "")
            self.assertEqual(cd.setting_picture(None, repo=repo, cache_dir=os.path.join(repo, "c"), table=table), "")
            self.assertEqual(cd.setting_picture("..\\x", repo=repo, cache_dir=os.path.join(repo, "c"), table=table), "")

    def test_battle_effects_have_the_games_own_values_until_the_file_says_otherwise(self):
        now = lambda: {r["key"]: r["value"] for r in cd.battle_looks(self.user)}
        defaults = {row[1]: row[2] for row in cd.BATTLE_LOOKS}
        self.assertEqual(now(), defaults)
        self.assertEqual({r["key"]: r["value"] for r in cd.battle_looks("")}, defaults)
        self.write("HudScale = 120\r\nNewFire = 0\r\nWind = 5\r\nSmoothFog = 1\r\nCameraShakeStrength = 80\r\nCraters = yes\r\n")
        self.assertEqual(now(), dict(defaults, NewFire=0, Wind=1, SmoothFog=1, CameraShakeStrength=100, Craters=0))

    def test_a_battle_effect_writes_its_own_line_only(self):
        self.write("HudScale = 120\r\nNewFire = 1\r\n")
        cd.set_battle_look(self.user, "NewFire", 0, running=self.closed)
        cd.set_battle_look(self.user, "SmoothFog", 2, running=self.closed)
        self.assertEqual(self.text(), "HudScale = 120\r\nNewFire = 0\r\nSmoothFog = 2\r\n")
        for key, value in (("NewFire", 2), ("SmoothFog", 4), ("HudScale", 1), ("NewFire", True), ("NewFire", "0")):
            with self.assertRaises(cd.DeskError):
                cd.set_battle_look(self.user, key, value, running=self.closed)
        with self.assertRaises(cd.DeskError):
            cd.set_battle_look(self.user, "NewFire", 1, running=lambda: True)
        self.assertEqual(self.text(), "HudScale = 120\r\nNewFire = 0\r\nSmoothFog = 2\r\n")

    def test_all_battle_effects_off_and_back(self):
        self.write("CameraShakeStrength = 50\r\n")
        cd.set_all_battle_looks(self.user, False, running=self.closed)
        rows = {r["key"]: r["value"] for r in cd.battle_looks(self.user)}
        self.assertEqual(rows.pop("CameraShakeStrength"), 50)
        self.assertEqual(set(rows.values()), {0})
        cd.set_all_battle_looks(self.user, True, running=self.closed)
        self.assertEqual({r["key"]: r["value"] for r in cd.battle_looks(self.user)},
                         dict({row[1]: row[2] for row in cd.BATTLE_LOOKS}, CameraShakeStrength=50))

    def test_the_toxin_fog_stays_off_until_the_player_picks_it(self):
        fog = lambda: next(r for r in cd.battle_looks(self.user) if r["key"] == "ToxinFog")
        self.assertEqual(fog()["value"], 0)
        cd.set_all_battle_looks(self.user, True, running=self.closed)
        self.assertEqual(fog()["value"], 0)
        cd.set_battle_look(self.user, "ToxinFog", 2, running=self.closed)
        self.assertEqual(fog()["value"], 2)
        self.assertIn("Native", fog()["note"])

    def test_the_big_explosions_stay_off_until_the_player_picks_them(self):
        blasts = lambda: next(r for r in cd.battle_looks(self.user) if r["key"] == "BigBlasts")
        self.assertEqual((blasts()["value"], blasts()["part"], blasts()["flip"]), (0, "Blasts", True))
        cd.set_all_battle_looks(self.user, True, running=self.closed)
        self.assertEqual(blasts()["value"], 0)
        cd.set_battle_look(self.user, "BigBlasts", 1, running=self.closed)
        self.assertEqual(blasts()["value"], 1)
        self.assertIn("BigBlasts = 1", self.text())
        self.assertIn("Native", blasts()["note"])

    def test_the_big_nukes_have_a_switch_of_their_own(self):
        nukes = lambda: next(r for r in cd.battle_looks(self.user) if r["key"] == "BigNukes")
        cd.set_all_battle_looks(self.user, True, running=self.closed)
        self.assertEqual((nukes()["value"], nukes()["part"]), (0, "Blasts"))
        cd.set_battle_look(self.user, "BigNukes", 1, running=self.closed)
        self.assertEqual(nukes()["value"], 1)
        self.assertEqual(next(r["value"] for r in cd.battle_looks(self.user) if r["key"] == "BigBlasts"), 0)
        self.assertIn("Native", nukes()["note"])

    def test_the_small_nukes_have_a_switch_of_their_own(self):
        value = lambda key: next(r["value"] for r in cd.battle_looks(self.user) if r["key"] == key)
        cd.set_all_battle_looks(self.user, True, running=self.closed)
        self.assertEqual(value("SmallNukes"), 0)
        cd.set_battle_look(self.user, "SmallNukes", 1, running=self.closed)
        self.assertEqual((value("SmallNukes"), value("BigNukes")), (1, 0))
        self.assertIn("SmallNukes = 1", self.text())
        self.assertIn("Native", next(r["note"] for r in cd.battle_looks(self.user) if r["key"] == "SmallNukes"))

    def test_the_bomb_trucks_have_a_switch_of_their_own(self):
        value = lambda key: next(r["value"] for r in cd.battle_looks(self.user) if r["key"] == key)
        cd.set_all_battle_looks(self.user, True, running=self.closed)
        self.assertEqual(value("FireTrucks"), 0)
        cd.set_battle_look(self.user, "FireTrucks", 1, running=self.closed)
        self.assertEqual((value("FireTrucks"), value("SmallNukes"), value("BigBlasts")), (1, 0, 0))
        self.assertIn("FireTrucks = 1", self.text())
        self.assertIn("Native", next(r["note"] for r in cd.battle_looks(self.user) if r["key"] == "FireTrucks"))

    def test_every_battle_effect_has_a_drawn_icon(self):
        ui = os.path.join(os.path.dirname(cd.__file__), "chaos_desk_app", "ui", "icons.js")
        with open(ui, encoding="utf-8") as f:
            icons = f.read()
        for row in cd.BATTLE_LOOKS:
            self.assertIn(f'"{row[4]}": ', icons, row[1])

    def game_with(self, *keys):
        """A run folder whose game file holds these keys."""
        run = os.path.join(self.user, "run")
        os.makedirs(run, exist_ok=True)
        with open(os.path.join(run, cd.EXE), "wb") as f:
            f.write(b"MZ\0" + b"\0".join(k.encode("ascii") for k in keys) + b"\0end")
        return run

    def test_first_person_shows_the_rows_the_staged_game_knows(self):
        keys = lambda run: [r["key"] for r in cd.first_person(self.user, run)]
        every = [r[1] for r in cd.FIRST_PERSON]
        self.assertEqual(keys(os.path.join(self.user, "nothing")), [])
        self.assertEqual(keys(self.game_with("NewFire", "DriveTanksBehind2")), [])
        soldier = [k for k in every if not k.startswith("DriveTanks")]
        self.assertEqual(keys(self.game_with(*soldier)), soldier)
        self.assertEqual(keys(self.game_with(*every)), every)
        self.assertEqual(every[0], cd.FIRST_PERSON_ON)

    def test_first_person_reads_the_file_as_the_game_does(self):
        run = self.game_with(*[r[1] for r in cd.FIRST_PERSON])
        now = lambda: {r["key"]: r["value"] for r in cd.first_person(self.user, run)}
        usual = {r[1]: r[2] for r in cd.FIRST_PERSON}
        self.assertEqual(now(), usual)
        self.assertEqual({r["key"]: r["value"] for r in cd.first_person("", run)}, usual)
        self.write("SoldierGun=0\nplaysoldieratonce = 7\nFirstPersonMouse=900\nFirstPersonWidth = 5\nSniperScope = no\n"
                   "SoldierGunSize = 80 percent\n; SoldierCross = 0\n")
        self.assertEqual(now(), dict(usual, SoldierGun=0, PlaySoldierAtOnce=1, FirstPersonMouse=300, FirstPersonWidth=60,
                                     SoldierGunSize=80))

    def test_first_person_rows_do_not_count_while_what_they_need_is_off(self):
        run = self.game_with(*[r[1] for r in cd.FIRST_PERSON])
        idle = lambda: {r["key"] for r in cd.first_person(self.user, run) if not r["counts"]}
        self.assertEqual(idle(), set())
        self.write("SoldierGun = 0\n")
        self.assertEqual(idle(), {"SoldierGunMoves", "SoldierGunKicks", "SniperScope", "SoldierGunSize"})
        self.write("UnitEyes = 0\n")
        self.assertEqual(idle(), {r[1] for r in cd.FIRST_PERSON} - {"UnitEyes"})

    def test_first_person_writes_its_own_line_and_defaults_only_what_the_game_knows(self):
        run = self.game_with("UnitEyes", "PlaySoldier", "FirstPersonMouse")
        self.write("HudScale = 120\r\nPlaySoldier=0\r\n")
        cd.set_first_person(self.user, "FirstPersonMouse", 150, running=self.closed)
        cd.set_first_person(self.user, "PlaySoldier", 1, running=self.closed)
        self.assertEqual(self.text(), "HudScale = 120\r\nPlaySoldier = 1\r\nFirstPersonMouse = 150\r\n")
        for key, value in (("PlaySoldier", 2), ("FirstPersonMouse", 19), ("FirstPersonMouse", 301), ("HudScale", 1),
                           ("PlaySoldier", True), ("PlaySoldier", "0")):
            with self.assertRaises(cd.DeskError):
                cd.set_first_person(self.user, key, value, running=self.closed)
        for write in (lambda: cd.set_first_person(self.user, "PlaySoldier", 0, running=lambda: True),
                      lambda: cd.reset_first_person(self.user, run, running=lambda: True)):
            with self.assertRaises(cd.DeskError):
                write()
        cd.reset_first_person(self.user, run, running=self.closed)
        self.assertEqual(self.text(), "HudScale = 120\r\nPlaySoldier = 1\r\nFirstPersonMouse = 100\r\nUnitEyes = 1\r\n")

    def test_every_first_person_row_has_a_drawn_icon_and_needs_a_row_that_is_there(self):
        ui = os.path.join(os.path.dirname(cd.__file__), "chaos_desk_app", "ui", "icons.js")
        with open(ui, encoding="utf-8") as f:
            icons = f.read()
        keys = [r[1] for r in cd.FIRST_PERSON]
        for row in cd.FIRST_PERSON:
            self.assertIn(f'"{row[6]}": ', icons, row[1])
            self.assertTrue(row[5] == "" if row[1] == cd.FIRST_PERSON_ON else row[5] in keys, row[1])

    def test_first_person_is_the_same_page_as_the_games(self):
        """The game's own table, from whichever branch of the fork on this PC knows the most rows."""
        trees = os.path.join("C:\\dev", "gx", ".claude", "worktrees")
        rule = os.path.join("Core", "GameEngine", "Include", "GameClient", "GXFirstPersonRule.h")
        texts = []
        for tree in ([trees] + [os.path.join(trees, n) for n in os.listdir(trees)] if os.path.isdir(trees) else []):
            try:
                with open(os.path.join(tree, rule), encoding="utf-8", errors="replace") as f:
                    texts.append(f.read())
            except OSError:
                pass
        if not texts:
            self.skipTest("no fork of the game on this PC")
        row = re.compile(r'\{ "(\w+)", L"([^"]*)", L"([^"]*)", (\d+), (\d+), (\d+), (\w+) \}')
        found = max((row.findall(t) for t in texts), key=len)
        names = re.sub(r"\s", "", re.search(r"enum Setting\s*\{(.*?)COUNT", max(texts, key=lambda t: len(row.findall(t))), re.S)
                       .group(1)).strip(",").split(",")
        keys = {name: r[0] for name, r in zip(names, found)}
        game = [(key, int(usual), int(low), int(high), "" if keys[need] == key else keys[need], label, tip)
                for key, label, tip, usual, low, high, need in found]
        self.assertEqual([(r[1], r[2], r[3], r[4], r[5], r[7], r[8]) for r in cd.FIRST_PERSON], game)

    def test_the_full_salvage_upgrade_is_off_until_the_file_says_a_number_that_is_not_zero(self):
        usual = {"on": False, "cost": 4000, "seconds": 60}
        self.assertEqual(cd.salvage_state(self.user), usual)            # no file
        self.assertEqual(cd.salvage_state(""), usual)
        for text, on in (("FullSalvageUpgrade = 1\n", True), ("fullsalvageupgrade=2\n", True),
                         ("FullSalvageUpgrade = 0\n", False), ("FullSalvageUpgrade = yes\n", False),
                         ("; FullSalvageUpgrade = 1\n", False)):
            self.write(text)
            self.assertEqual(cd.salvage_state(self.user)["on"], on, text)

    def test_the_full_salvage_price_and_time_are_read_inside_what_the_game_allows(self):
        self.write("FullSalvageCost = 2500\r\nFullSalvageSeconds = 30\r\n")
        self.assertEqual(cd.salvage_state(self.user), {"on": False, "cost": 2500, "seconds": 30})
        self.write("FullSalvageCost = -5\r\nFullSalvageSeconds = 0\r\n")
        self.assertEqual(cd.salvage_state(self.user), {"on": False, "cost": 0, "seconds": 1})
        self.write("FullSalvageCost = 99999999\r\nFullSalvageSeconds = 99999\r\n")
        self.assertEqual(cd.salvage_state(self.user), {"on": False, "cost": 100000, "seconds": 3600})
        self.write("FullSalvageCost = lots\r\nFullSalvageSeconds = soon\r\n")
        self.assertEqual(cd.salvage_state(self.user), {"on": False, "cost": 4000, "seconds": 60})

    def test_the_full_salvage_switch_writes_its_line_and_puts_the_picture_there(self):
        from PIL import Image
        art = os.path.join(self.user, "art.png")
        Image.new("RGBA", (600, 480), (255, 0, 0, 255)).save(art)
        self.write("Subtitles = 1\r\nFullSalvageCost = 2500\r\n")
        cd.set_salvage(self.user, True, running=self.closed, art=art)
        self.assertEqual(self.text(), "Subtitles = 1\r\nFullSalvageCost = 2500\r\nFullSalvageUpgrade = 1\r\n")
        self.assertEqual(cd.salvage_state(self.user), {"on": True, "cost": 2500, "seconds": 60})
        with open(os.path.join(self.user, cd.SALVAGE_PICTURE), "rb") as f:
            data = f.read()
        self.assertEqual(len(data), 18 + 256 * 256 * 4)
        self.assertEqual((data[2], data[16], data[17]), (2, 32, 8))     # plain 32-bit, bottom row first
        self.assertEqual((int.from_bytes(data[12:14], "little"), int.from_bytes(data[14:16], "little")), (256, 256))

        def pixel(x, y):                                                # y from the top, as the game shows it
            at = 18 + ((255 - y) * 256 + x) * 4
            return tuple(data[at:at + 4])                               # blue, green, red, see-through

        self.assertEqual(pixel(0, 0), (0, 0, 255, 255))                 # the drawing: the top left 250 x 200
        self.assertEqual(pixel(249, 199), (0, 0, 255, 255))
        self.assertEqual(pixel(250, 0)[3], 0)                           # the rest is see-through
        self.assertEqual(pixel(0, 200)[3], 0)
        self.assertEqual(pixel(255, 255)[3], 0)
        cd.set_salvage(self.user, False, running=self.closed, art=art)
        self.assertEqual(self.text(), "Subtitles = 1\r\nFullSalvageCost = 2500\r\nFullSalvageUpgrade = 0\r\n")
        self.assertTrue(os.path.isfile(os.path.join(self.user, cd.SALVAGE_PICTURE)))    # off keeps the picture

    def test_the_full_salvage_switch_works_without_a_picture_and_never_while_the_game_runs(self):
        cd.set_salvage(self.user, True, running=self.closed, art=os.path.join(self.user, "none.png"))
        self.assertEqual(self.text(), "FullSalvageUpgrade = 1\r\n")     # the game borrows a picture of the mod
        self.assertFalse(os.path.exists(os.path.join(self.user, cd.SALVAGE_PICTURE)))
        broken = os.path.join(self.user, "broken.png")
        with open(broken, "wb") as f:
            f.write(b"not a picture")
        with self.assertRaises(cd.DeskError):
            cd.set_salvage(self.user, True, running=self.closed, art=broken)
        with self.assertRaises(cd.DeskError):
            cd.set_salvage(self.user, False, running=lambda: True)
        self.assertEqual(self.text(), "FullSalvageUpgrade = 1\r\n")

    def test_the_full_salvage_drawing_of_the_repository_is_a_button_shaped_picture(self):
        from PIL import Image
        with Image.open(cd.SALVAGE_ART) as picture:
            self.assertEqual(picture.size[0] * 4, picture.size[1] * 5)  # 5 wide to 4 high, as a button

    def test_evas_words_are_a_second_line_of_the_file(self):
        self.assertFalse(cd.subtitles_eva(self.user))
        self.assertFalse(cd.subtitles_eva(""))
        self.write("Subtitles = 1\r\n")
        cd.set_subtitles_eva(self.user, True, running=self.closed)
        self.assertEqual(self.text(), "Subtitles = 1\r\nSubtitlesEva = 1\r\n")
        self.assertTrue(cd.subtitles_eva(self.user) and cd.subtitles_on(self.user))
        cd.set_subtitles(self.user, False, running=self.closed)          # the main switch leaves hers as it is
        self.assertEqual(self.text(), "Subtitles = 0\r\nSubtitlesEva = 1\r\n")
        cd.set_subtitles_eva(self.user, False, running=self.closed)
        self.assertFalse(cd.subtitles_eva(self.user))
        with self.assertRaises(cd.DeskError):
            cd.set_subtitles_eva(self.user, True, running=lambda: True)

    def test_nothing_changes_while_the_game_runs(self):
        with self.assertRaises(cd.DeskError) as e:
            cd.set_subtitles(self.user, True, running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)
        self.assertFalse(os.path.exists(os.path.join(self.user, cd.HUD_FILE)))


class GuardTests(unittest.TestCase):
    """The Guard orders row: two lines of the game's GXHud.ini."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.user = self.tmp.name
        self.closed = lambda: False

    def text(self):
        with open(os.path.join(self.user, cd.HUD_FILE), encoding="latin-1", newline="") as f:
            return f.read()

    def test_nothing_set_is_the_game_as_chaos_made_it(self):
        self.assertEqual(cd.guard_mode(self.user), "plain")
        self.assertEqual(cd.guard_mode(""), "plain")

    def test_each_choice_writes_both_lines_and_reads_back(self):
        with open(os.path.join(self.user, cd.HUD_FILE), "w", encoding="latin-1", newline="") as f:
            f.write("HudScale = 120\r\n")
        for mode, lines in (("close", "GuardNoChase = 1\r\nGuardHoldGround = 0\r\n"),
                            ("hold", "GuardNoChase = 1\r\nGuardHoldGround = 1\r\n"),
                            ("plain", "GuardNoChase = 0\r\nGuardHoldGround = 0\r\n")):
            cd.set_guard(self.user, mode, running=self.closed)
            self.assertEqual(self.text(), "HudScale = 120\r\n" + lines)
            self.assertEqual(cd.guard_mode(self.user), mode)

    def test_a_hand_made_file_reads_as_the_game_reads_it(self):
        for text, mode in (("GuardHoldGround = 1\n", "plain"),          # the Guard button still chases: Guard Close holds
                           ("guardnochase = 1\n", "close"),
                           ("GuardNoChase = 2\nGuardHoldGround = 7\n", "hold"),
                           ("GuardNoChase = yes\n", "plain")):
            with open(os.path.join(self.user, cd.HUD_FILE), "w", encoding="latin-1", newline="") as f:
                f.write(text)
            self.assertEqual(cd.guard_mode(self.user), mode, text)

    def test_nothing_changes_while_the_game_runs_or_for_a_wrong_choice(self):
        with self.assertRaises(cd.DeskError) as e:
            cd.set_guard(self.user, "hold", running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)
        with self.assertRaises(cd.DeskError):
            cd.set_guard(self.user, "always", running=self.closed)
        self.assertFalse(os.path.exists(os.path.join(self.user, cd.HUD_FILE)))


class EscortAndPromotionTests(unittest.TestCase):
    """The rows Escorts keep up and Promotion speed: a line each in the game's GXHud.ini."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.user = self.tmp.name
        self.closed = lambda: False

    def write(self, text):
        with open(os.path.join(self.user, cd.HUD_FILE), "w", encoding="latin-1", newline="") as f:
            f.write(text)

    def text(self):
        with open(os.path.join(self.user, cd.HUD_FILE), encoding="latin-1", newline="") as f:
            return f.read()

    def test_nothing_set_is_escorts_on_and_normal_speed(self):
        for user in (self.user, ""):
            self.assertIs(cd.escort_on(user), True)
            self.assertEqual(cd.promotion_speed(user), {"speed": 100, "choices": [50, 100, 150, 200, 300, 500]})

    def test_the_escort_switch_writes_its_line_and_leaves_the_others(self):
        self.write("GuardNoChase = 1\r\n")
        cd.set_escort(self.user, False, running=self.closed)
        self.assertEqual(self.text(), "GuardNoChase = 1\r\nGuardEscort = 0\r\n")
        self.assertIs(cd.escort_on(self.user), False)
        cd.set_escort(self.user, True, running=self.closed)
        self.assertEqual(self.text(), "GuardNoChase = 1\r\nGuardEscort = 1\r\n")
        self.assertIs(cd.escort_on(self.user), True)

    def test_the_scene_switch_is_on_writes_its_line_and_waits_for_the_game(self):
        self.assertIs(cd.scene_skip_on(""), True)
        self.assertIs(cd.scene_skip_on(self.user), True)
        with self.assertRaises(cd.DeskError):
            cd.set_scene_skip(self.user, False, running=lambda: True)
        self.write("Subtitles = 1\r\n")
        cd.set_scene_skip(self.user, False, running=self.closed)
        self.assertEqual(self.text(), "Subtitles = 1\r\nSceneSkip = 0\r\n")
        self.assertIs(cd.scene_skip_on(self.user), False)
        cd.set_scene_skip(self.user, True, running=self.closed)
        self.assertIs(cd.scene_skip_on(self.user), True)

    def test_the_map_counts_switch_is_on_and_writes_its_line(self):
        self.assertIs(cd.map_counts_on(""), True)
        self.assertIs(cd.map_counts_on(self.user), True)
        with self.assertRaises(cd.DeskError):
            cd.set_map_counts(self.user, False, running=lambda: True)
        cd.set_map_counts(self.user, False, running=self.closed)
        self.assertEqual((self.text(), cd.map_counts_on(self.user)), ("MapCounts = 0\r\n", False))
        cd.set_map_counts(self.user, True, running=self.closed)
        self.assertIs(cd.map_counts_on(self.user), True)

    def test_the_lines_on_the_map_are_on_and_write_their_own_line(self):
        usual = {"air_look": "arrow", "air_looks": ["ring", "scope", "brackets", "arrow"], "builders": True, "orders": True, "air": "selected", "air_choices": ["off", "selected", "all"]}
        self.assertEqual((cd.unit_lines(""), cd.unit_lines(self.user)), (usual, usual))
        for part, value, line in (("builders", False, "BuilderLines = 0"), ("orders", False, "OrderLines = 0"),
                                  ("air", "off", "AirLines = 0"), ("air", "all", "AirLines = 2"), ("air", "selected", "AirLines = 1"),
                                  ("builders", True, "BuilderLines = 1"), ("air_look", "ring", "AirLineLook = 0"),
                                  ("air_look", "arrow", "AirLineLook = 3"), ("air_look", "scope", "AirLineLook = 1")):
            cd.set_unit_line(self.user, part, value, running=self.closed)
            self.assertIn(line + "\r\n", self.text())
            self.assertEqual(cd.unit_lines(self.user)[part], value)
        for wrong in (("ships", True), ("air", "some"), ("air", True), ("air_look", "star"), ("air_look", 1)):
            with self.assertRaises(cd.DeskError):
                cd.set_unit_line(self.user, *wrong, running=self.closed)
        with self.assertRaises(cd.DeskError):
            cd.set_unit_line(self.user, "orders", True, running=lambda: True)
        with open(os.path.join(self.user, "GXHud.ini"), "w", newline="") as f:
            f.write("AirLines = 7\r\nAirLineLook = 7\r\n")
        self.assertEqual((cd.unit_lines(self.user)["air"], cd.unit_lines(self.user)["air_look"]), ("all", "arrow"))     # as the game reads it

    def test_the_capture_bar_switch_is_on_and_writes_its_line(self):
        self.assertIs(cd.capture_bar_on(""), True)
        self.assertIs(cd.capture_bar_on(self.user), True)
        with self.assertRaises(cd.DeskError):
            cd.set_capture_bar(self.user, False, running=lambda: True)
        cd.set_capture_bar(self.user, False, running=self.closed)
        self.assertEqual((self.text(), cd.capture_bar_on(self.user)), ("CaptureBar = 0\r\n", False))
        cd.set_capture_bar(self.user, True, running=self.closed)
        self.assertIs(cd.capture_bar_on(self.user), True)

    def test_online_play_is_off_until_switched_on(self):
        self.assertIs(cd.online_play_on(""), False)
        self.assertIs(cd.online_play_on(self.user), False)
        with self.assertRaises(cd.DeskError):
            cd.set_online_play(self.user, True, running=lambda: True)
        cd.set_online_play(self.user, True, running=self.closed)
        self.assertEqual((self.text(), cd.online_play_on(self.user)), ("OnlinePlay = 1\r\n", True))
        cd.set_online_play(self.user, False, running=self.closed)
        self.assertEqual((self.text(), cd.online_play_on(self.user)), ("OnlinePlay = 0\r\n", False))
        self.write("OnlinePlay = maybe\r\n")
        self.assertIs(cd.online_play_on(self.user), False)

    def test_how_many_wrecks_stay_is_one_of_four_and_a_number_by_hand_shows_as_the_nearest(self):
        stay = lambda: next(r["value"] for r in cd.battle_looks(self.user) if r["key"] == "WrecksStay")
        self.assertEqual(stay(), 150)
        for many in (0, 50, 150, 300):
            cd.set_battle_look(self.user, "WrecksStay", many, running=self.closed)
            self.assertEqual((self.text(), stay()), (f"WrecksStay = {many}\r\n", many))
        self.write("WrecksStay = 500\r\n")
        self.assertEqual(stay(), 300)
        with self.assertRaises(cd.DeskError):
            cd.set_battle_look(self.user, "WrecksStay", 1, running=self.closed)

    def test_the_automatic_saves_are_every_five_minutes_and_write_their_line(self):
        for user in (self.user, ""):
            self.assertEqual(cd.auto_save(user), {"minutes": 5, "choices": [0, 3, 5, 10]})
        for minutes in cd.AUTO_SAVE_MINUTES:
            cd.set_auto_save(self.user, minutes, running=self.closed)
            self.assertEqual((self.text(), cd.auto_save(self.user)["minutes"]), (f"AutoSaveMinutes = {minutes}\r\n", minutes))
        for written, minutes in (("-2", 0), ("900", 60), ("often", 5), ("7", 7)):       # as the game reads them
            self.write(f"AutoSaveMinutes = {written}\n")
            self.assertEqual(cd.auto_save(self.user)["minutes"], minutes, written)
        self.assertEqual(cd.auto_save(self.user)["choices"], [0, 3, 5, 7, 10])
        with self.assertRaises(cd.DeskError):
            cd.set_auto_save(self.user, 5, running=lambda: True)
        for wrong in (7, "5", True, None):
            with self.assertRaises(cd.DeskError):
                cd.set_auto_save(self.user, wrong, running=self.closed)

    def test_each_speed_is_written_and_read_back(self):
        for speed in cd.PROMOTION_SPEEDS:
            cd.set_promotion_speed(self.user, speed, running=self.closed)
            self.assertEqual(self.text(), f"PromotionSpeed = {speed}\r\n")
            self.assertEqual(cd.promotion_speed(self.user)["speed"], speed)

    def test_a_hand_made_speed_reads_as_the_game_reads_it(self):
        for written, speed in (("0", 100), ("-5", 100), ("10", 50), ("9000", 500), ("fast", 100)):
            self.write(f"PromotionSpeed = {written}\n")
            self.assertEqual(cd.promotion_speed(self.user)["speed"], speed, written)
        self.write("PromotionSpeed = 125\n")
        self.assertEqual(cd.promotion_speed(self.user), {"speed": 125, "choices": [50, 100, 125, 150, 200, 300, 500]})

    def test_nothing_changes_while_the_game_runs_or_for_a_wrong_speed(self):
        for change in (lambda: cd.set_escort(self.user, False, running=lambda: True),
                       lambda: cd.set_promotion_speed(self.user, 200, running=lambda: True)):
            with self.assertRaises(cd.DeskError) as e:
                change()
            self.assertEqual(str(e.exception), cd.CLOSE_FIRST)
        for wrong in (125, 0, "200", None):
            with self.assertRaises(cd.DeskError):
                cd.set_promotion_speed(self.user, wrong, running=self.closed)
        self.assertFalse(os.path.exists(os.path.join(self.user, cd.HUD_FILE)))


class GroupsAllFireTests(unittest.TestCase):
    """The row Groups all fire: one line in the game's GXHud.ini."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.user = self.tmp.name
        self.path = os.path.join(self.user, cd.HUD_FILE)

    def text(self):
        with open(self.path, encoding="latin-1", newline="") as f:
            return f.read()

    def test_on_without_the_line(self):
        for user in (self.user, ""):
            self.assertIs(cd.groups_all_fire(user), True)

    def test_the_switch_writes_its_line_and_leaves_the_others(self):
        with open(self.path, "w", encoding="latin-1", newline="") as f:
            f.write("GuardEscort = 1\r\n")
        cd.set_groups_all_fire(self.user, False, running=lambda: False)
        self.assertEqual(self.text(), "GuardEscort = 1\r\nGroupsAllFire = 0\r\n")
        self.assertIs(cd.groups_all_fire(self.user), False)
        cd.set_groups_all_fire(self.user, True, running=lambda: False)
        self.assertEqual(self.text(), "GuardEscort = 1\r\nGroupsAllFire = 1\r\n")
        self.assertIs(cd.groups_all_fire(self.user), True)

    def test_nothing_changes_while_the_game_runs(self):
        with self.assertRaises(cd.DeskError) as e:
            cd.set_groups_all_fire(self.user, False, running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)
        self.assertFalse(os.path.exists(self.path))


class RallyRemoveTests(unittest.TestCase):
    """The row Remove a rally point: one line in the game's GXHud.ini, on without it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.user = self.tmp.name
        self.path = os.path.join(self.user, cd.HUD_FILE)

    def text(self):
        with open(self.path, encoding="latin-1", newline="") as f:
            return f.read()

    def test_on_unless_the_line_says_0(self):
        for user in (self.user, ""):
            self.assertIs(cd.rally_remove_on(user), True)
        for written, on in (("0", False), ("1", True), ("yes", False)):
            with open(self.path, "w", encoding="latin-1", newline="") as f:
                f.write(f"RallyRemove = {written}\r\n")
            self.assertIs(cd.rally_remove_on(self.user), on, written)

    def test_the_switch_writes_its_line_and_leaves_the_others(self):
        with open(self.path, "w", encoding="latin-1", newline="") as f:
            f.write("CaptureBar = 1\r\n")
        for on in (True, False):
            cd.set_rally_remove(self.user, on, running=lambda: False)
            self.assertEqual(self.text(), f"CaptureBar = 1\r\nRallyRemove = {int(on)}\r\n")
            self.assertIs(cd.rally_remove_on(self.user), on)

    def test_nothing_changes_while_the_game_runs(self):
        with self.assertRaises(cd.DeskError) as e:
            cd.set_rally_remove(self.user, True, running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)
        self.assertFalse(os.path.exists(self.path))


class FairEyesTests(unittest.TestCase):
    """The row Fair eyes: one line in the game's GXHud.ini, off without it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.user = self.tmp.name
        self.path = os.path.join(self.user, cd.HUD_FILE)

    def text(self):
        with open(self.path, encoding="latin-1", newline="") as f:
            return f.read()

    def test_off_unless_the_line_has_a_number_other_than_0(self):
        for user in (self.user, ""):
            self.assertIs(cd.fair_eyes_on(user), False)
        for written, on in (("0", False), ("1", True), ("yes", False)):
            with open(self.path, "w", encoding="latin-1", newline="") as f:
                f.write(f"FairEyes = {written}\r\n")
            self.assertIs(cd.fair_eyes_on(self.user), on, written)

    def test_the_switch_writes_its_line_and_leaves_the_others(self):
        with open(self.path, "w", encoding="latin-1", newline="") as f:
            f.write("GroupsAllFire = 1\r\n")
        for on in (True, False):
            cd.set_fair_eyes(self.user, on, running=lambda: False)
            self.assertEqual(self.text(), f"GroupsAllFire = 1\r\nFairEyes = {int(on)}\r\n")
            self.assertIs(cd.fair_eyes_on(self.user), on)

    def test_nothing_changes_while_the_game_runs(self):
        with self.assertRaises(cd.DeskError) as e:
            cd.set_fair_eyes(self.user, True, running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)
        self.assertFalse(os.path.exists(self.path))


class RepeatBuildTests(unittest.TestCase):
    """The row Repeat production: one line in the game's GXHud.ini, on without it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.user = self.tmp.name
        self.path = os.path.join(self.user, cd.HUD_FILE)

    def text(self):
        with open(self.path, encoding="latin-1", newline="") as f:
            return f.read()

    def test_on_unless_the_line_says_0(self):
        for user in (self.user, ""):
            self.assertIs(cd.repeat_build_on(user), True)
        for written, on in (("0", False), ("1", True), ("yes", False)):
            with open(self.path, "w", encoding="latin-1", newline="") as f:
                f.write(f"RepeatBuild = {written}\r\n")
            self.assertIs(cd.repeat_build_on(self.user), on, written)

    def test_the_switch_writes_its_line_and_leaves_the_others(self):
        with open(self.path, "w", encoding="latin-1", newline="") as f:
            f.write("RebuildLost = 1\r\n")
        for on in (True, False):
            cd.set_repeat_build(self.user, on, running=lambda: False)
            self.assertEqual(self.text(), f"RebuildLost = 1\r\nRepeatBuild = {int(on)}\r\n")
            self.assertIs(cd.repeat_build_on(self.user), on)

    def test_nothing_changes_while_the_game_runs(self):
        with self.assertRaises(cd.DeskError) as e:
            cd.set_repeat_build(self.user, True, running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)
        self.assertFalse(os.path.exists(self.path))


class RebuildLostTests(unittest.TestCase):
    """The row Rebuild what I lost: one line in the game's GXHud.ini, on without it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.user = self.tmp.name
        self.path = os.path.join(self.user, cd.HUD_FILE)

    def text(self):
        with open(self.path, encoding="latin-1", newline="") as f:
            return f.read()

    def test_on_unless_the_line_says_0(self):
        for user in (self.user, ""):
            self.assertIs(cd.rebuild_lost_on(user), True)
        for written, on in (("0", False), ("1", True), ("yes", False)):
            with open(self.path, "w", encoding="latin-1", newline="") as f:
                f.write(f"RebuildLost = {written}\r\n")
            self.assertIs(cd.rebuild_lost_on(self.user), on, written)

    def test_the_switch_writes_its_line_and_leaves_the_others(self):
        with open(self.path, "w", encoding="latin-1", newline="") as f:
            f.write("GroupsAllFire = 1\r\n")
        for on in (True, False):
            cd.set_rebuild_lost(self.user, on, running=lambda: False)
            self.assertEqual(self.text(), f"GroupsAllFire = 1\r\nRebuildLost = {int(on)}\r\n")
            self.assertIs(cd.rebuild_lost_on(self.user), on)

    def test_nothing_changes_while_the_game_runs(self):
        with self.assertRaises(cd.DeskError) as e:
            cd.set_rebuild_lost(self.user, True, running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)
        self.assertFalse(os.path.exists(self.path))


class OrderQueueTests(unittest.TestCase):
    """The row Orders in a row: one line in the game's GXHud.ini, on without it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.user = self.tmp.name
        self.path = os.path.join(self.user, cd.HUD_FILE)

    def test_on_unless_the_line_says_0(self):
        for user in (self.user, ""):
            self.assertIs(cd.order_queue_on(user), True)
        for written, on in (("0", False), ("1", True), ("yes", False)):
            with open(self.path, "w", encoding="latin-1", newline="") as f:
                f.write(f"OrderQueue = {written}\r\n")
            self.assertIs(cd.order_queue_on(self.user), on, written)

    def test_the_switch_writes_its_line_and_leaves_the_others(self):
        with open(self.path, "w", encoding="latin-1", newline="") as f:
            f.write("RebuildLost = 1\r\n")
        for on in (True, False):
            cd.set_order_queue(self.user, on, running=lambda: False)
            with open(self.path, encoding="latin-1", newline="") as f:
                self.assertEqual(f.read(), f"RebuildLost = 1\r\nOrderQueue = {int(on)}\r\n")
            self.assertIs(cd.order_queue_on(self.user), on)

    def test_nothing_changes_while_the_game_runs(self):
        with self.assertRaises(cd.DeskError) as e:
            cd.set_order_queue(self.user, True, running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)
        self.assertFalse(os.path.exists(self.path))


class ShiftBuildTests(unittest.TestCase):
    """The row Build more with Shift: one line in the game's GXHud.ini, on without it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.user = self.tmp.name
        self.path = os.path.join(self.user, cd.HUD_FILE)

    def test_on_unless_the_line_says_0(self):
        for user in (self.user, ""):
            self.assertIs(cd.shift_build_on(user), True)
        for written, on in (("0", False), ("1", True), ("yes", False)):
            with open(self.path, "w", encoding="latin-1", newline="") as f:
                f.write(f"ShiftBuild = {written}\r\n")
            self.assertIs(cd.shift_build_on(self.user), on, written)

    def test_the_switch_writes_its_line_and_leaves_the_others(self):
        with open(self.path, "w", encoding="latin-1", newline="") as f:
            f.write("RebuildLost = 1\r\n")
        for on in (True, False):
            cd.set_shift_build(self.user, on, running=lambda: False)
            with open(self.path, encoding="latin-1", newline="") as f:
                self.assertEqual(f.read(), f"RebuildLost = 1\r\nShiftBuild = {int(on)}\r\n")
            self.assertIs(cd.shift_build_on(self.user), on)

    def test_nothing_changes_while_the_game_runs(self):
        with self.assertRaises(cd.DeskError) as e:
            cd.set_shift_build(self.user, True, running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)
        self.assertFalse(os.path.exists(self.path))


class RallyAllTests(unittest.TestCase):
    """The row One rally point for all: one line in the game's GXHud.ini, on without it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.user = self.tmp.name
        self.path = os.path.join(self.user, cd.HUD_FILE)

    def test_on_unless_the_line_says_0(self):
        for user in (self.user, ""):
            self.assertIs(cd.rally_all_on(user), True)
        for written, on in (("0", False), ("1", True), ("yes", False)):
            with open(self.path, "w", encoding="latin-1", newline="") as f:
                f.write(f"RallyAll = {written}\r\n")
            self.assertIs(cd.rally_all_on(self.user), on, written)

    def test_the_switch_writes_its_line_and_leaves_the_others(self):
        with open(self.path, "w", encoding="latin-1", newline="") as f:
            f.write("RebuildLost = 1\r\n")
        for on in (True, False):
            cd.set_rally_all(self.user, on, running=lambda: False)
            with open(self.path, encoding="latin-1", newline="") as f:
                self.assertEqual(f.read(), f"RebuildLost = 1\r\nRallyAll = {int(on)}\r\n")
            self.assertIs(cd.rally_all_on(self.user), on)

    def test_nothing_changes_while_the_game_runs(self):
        with self.assertRaises(cd.DeskError) as e:
            cd.set_rally_all(self.user, True, running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)
        self.assertFalse(os.path.exists(self.path))


class StepsTests(unittest.TestCase):
    """Simulation steps: the same build compiled twice, the picked one is the game's exe."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run = os.path.join(self.tmp.name, "run")
        os.makedirs(self.run)
        self.closed = lambda: False

    def tearDown(self):
        self.tmp.cleanup()

    def build(self, folder, exe, commit="abc1234", steps=None, sha=None):
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, cd.EXE), "wb") as f:
            f.write(exe)
        import hashlib
        text = f"ref    : try-all\ncommit : {commit}\nsha256 : {sha or hashlib.sha256(exe).hexdigest().upper()}\n"
        if steps:
            text += f"steps  : {steps}\n"
        with open(os.path.join(folder, "BUILD.txt"), "w", encoding="utf-8") as f:
            f.write(text)

    def pair(self, **kw):
        self.build(self.run, b"sixty")
        self.build(os.path.join(self.run, cd.STEPS_DIR, "60"), b"sixty")
        self.build(os.path.join(self.run, cd.STEPS_DIR, "30"), b"thirty", steps=30, **kw)

    def exe(self):
        with open(os.path.join(self.run, cd.EXE), "rb") as f:
            return f.read()

    def test_a_build_without_the_pair_has_one_choice(self):
        self.build(self.run, b"sixty")
        self.assertEqual(cd.steps_state(self.run), {"now": 60, "have": [60]})
        self.assertEqual(cd.steps_state(os.path.join(self.run, "nothing")), {"now": 60, "have": [60]})
        with self.assertRaises(cd.DeskError) as e:
            cd.set_steps(self.run, 30, running=self.closed)
        self.assertIn("30", str(e.exception))
        self.assertEqual(self.exe(), b"sixty")

    def test_picking_swaps_the_exe_and_its_build_note(self):
        self.pair()
        self.assertEqual(cd.steps_state(self.run), {"now": 60, "have": [60, 30]})
        cd.set_steps(self.run, 30, running=self.closed)
        self.assertEqual(self.exe(), b"thirty")
        self.assertEqual(cd.steps_state(self.run), {"now": 30, "have": [60, 30]})
        self.assertEqual(cd.build_info(self.run)["commit"], "abc1234")
        cd.set_steps(self.run, 60, running=self.closed)
        self.assertEqual(self.exe(), b"sixty")
        self.assertEqual(cd.steps_state(self.run)["now"], 60)
        self.assertEqual(os.listdir(self.run).count(cd.EXE + ".new"), 0)

    def test_a_switch_that_fails_half_way_puts_the_old_game_back(self):
        self.pair()
        real = os.replace

        def replace(src, dst):
            if dst.endswith("BUILD.txt") and src.endswith(".new"):
                raise PermissionError("in use")
            real(src, dst)

        cd.os.replace = replace
        try:
            with self.assertRaises(cd.DeskError):
                cd.set_steps(self.run, 30, running=self.closed)
        finally:
            cd.os.replace = real
        self.assertEqual(self.exe(), b"sixty")
        self.assertEqual(cd.steps_state(self.run)["now"], 60)
        self.assertEqual(sorted(os.listdir(self.run)), ["BUILD.txt", cd.EXE, cd.STEPS_DIR])

    def test_nothing_changes_while_the_game_runs_or_for_a_wrong_number(self):
        self.pair()
        with self.assertRaises(cd.DeskError) as e:
            cd.set_steps(self.run, 30, running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)
        with self.assertRaises(cd.DeskError):
            cd.set_steps(self.run, 45, running=self.closed)
        self.assertEqual(self.exe(), b"sixty")

    def test_a_pair_from_another_build_or_a_damaged_exe_is_not_offered(self):
        self.pair(commit="fff9999")
        self.assertEqual(cd.steps_state(self.run)["have"], [60])
        with self.assertRaises(cd.DeskError):
            cd.set_steps(self.run, 30, running=self.closed)
        self.pair(sha="0" * 64)
        self.assertEqual(cd.steps_state(self.run)["have"], [60, 30])       # the list does not read whole exes
        with self.assertRaises(cd.DeskError) as e:
            cd.set_steps(self.run, 30, running=self.closed)
        self.assertIn("damaged", str(e.exception))
        self.assertEqual(self.exe(), b"sixty")


class GirlTests(unittest.TestCase):
    """The faction girls: two switches in GXGirl.ini and her pictures in the game's Textures folder."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.user = os.path.join(self.tmp.name, "user")
        self.pics = os.path.join(self.tmp.name, "my girls")
        os.makedirs(self.user)
        os.makedirs(self.pics)
        self.closed = lambda: False

    def tearDown(self):
        self.tmp.cleanup()

    def png(self, name, size=(300, 400)):
        from PIL import Image
        Image.new("RGBA", size, (10, 200, 30, 128)).save(os.path.join(self.pics, name), "PNG")

    def text(self):
        with open(os.path.join(self.user, cd.GIRLS_FILE), encoding="utf-8", newline="") as f:
            return f.read()

    def test_every_girl_has_her_own_lines_for_every_moment(self):
        self.assertEqual(sorted(cd.GIRL_VOICES), sorted(cd.GIRL_NAMES))
        said = set()
        for girl in cd.GIRL_NAMES:
            self.assertEqual(sorted(cd.GIRL_VOICES[girl]), sorted(cd.GIRL_MOMENTS), girl)
            for moment, lines in cd.GIRL_VOICES[girl].items():
                self.assertGreaterEqual(len(lines), 2, (girl, moment))
                self.assertLessEqual(len(lines), 8, (girl, moment))        # the game reads 8 lines of one moment
                for line in lines:
                    self.assertTrue(line.isascii() and line == line.strip() and line, (girl, moment, line))
                    self.assertNotIn('"', line)
                    self.assertLessEqual(len(line), 48, line)               # a small note stays small
                    self.assertNotIn(line, said, "two girls say the same line")
                    said.add(line)
        self.assertEqual(len(cd.GIRL_MOMENTS), 20)
        self.assertEqual(cd.GIRL_MOMENTS[-6:], ("MoneyPiling", "IdleBuilder", "SparePoints", "PowerUnused", "IdleFactory",
                                                "Defeat"))                      # the game's names (GXGirl.h)
        self.assertLess(len("\r\n".join(cd.girl_voice_lines()).encode("utf-8")), 7500)   # the game reads 8191 bytes

    def test_lines_of_an_older_field_desk_are_brought_up_to_date(self):
        cd.set_girl_voices(self.user, True, running=self.closed)
        cd.set_girl_tips(self.user, False, running=self.closed)
        now = self.text()
        old = "".join(x for x in now.splitlines(keepends=True) if "SparePoints" not in x and "Defeat" not in x)
        with open(os.path.join(self.user, cd.GIRLS_FILE), "w", encoding="utf-8", newline="") as f:
            f.write(old)
        self.assertFalse(cd.refresh_girl_voices(self.user, running=lambda: True))     # the game reads the file: not now
        self.assertEqual(self.text(), old)
        self.assertTrue(cd.refresh_girl_voices(self.user, running=self.closed))
        self.assertEqual(sorted(self.text().splitlines()), sorted(now.splitlines()))
        self.assertFalse(cd.girls_state(self.user)["tips"])                           # the switches stay
        self.assertFalse(cd.refresh_girl_voices(self.user, running=self.closed))      # up to date: nothing is written
        cd.set_girl_voices(self.user, False, running=self.closed)
        off = self.text()
        self.assertFalse(cd.refresh_girl_voices(self.user, running=self.closed))      # switched off: stays off
        self.assertEqual(self.text(), off)
        self.assertFalse(cd.refresh_girl_voices("", running=self.closed))

    def test_reminders_and_comfort_have_a_switch_each(self):
        s = cd.girls_state(self.user)
        self.assertEqual((s["reminders"], s["comfort"]), (True, True))                # on until the file says off
        cd.set_girl_reminders(self.user, False, running=self.closed)
        s = cd.girls_state(self.user)
        self.assertEqual((s["reminders"], s["comfort"], s["tips"]), (False, True, True))
        cd.set_girl_comfort(self.user, False, running=self.closed)
        cd.set_girl_reminders(self.user, True, running=self.closed)
        self.assertEqual(self.text().split(), "Reminders = On Comfort = Off".split())
        s = cd.girls_state(self.user)
        self.assertEqual((s["reminders"], s["comfort"]), (True, False))
        for change in (cd.set_girl_reminders, cd.set_girl_comfort):
            with self.assertRaises(cd.DeskError):
                change(self.user, False, running=lambda: True)

    def test_her_place_is_one_line_the_game_reads_the_same_way(self):
        self.assertEqual(cd.girls_state(self.user)["place"], "bar")                  # above the bar until the file says so
        self.assertEqual(cd.girls_state("")["place"], "bar")
        cd.set_girl_place(self.user, "right", running=self.closed)
        self.assertEqual(self.text().split(), "Place = Right".split())
        self.assertEqual(cd.girls_state(self.user)["place"], "right")
        cd.set_girl_place(self.user, "left", running=self.closed)
        self.assertEqual(self.text().split(), "Place = Left".split())              # the line is changed, not added again
        cd.set_girl_place(self.user, "bar", running=self.closed)
        self.assertEqual(cd.girls_state(self.user)["place"], "bar")
        for value, place in (("Right", "right"), ("LEFT", "left"), ('"Right"', "right"), ("1", "right"), ("2", "left"),
                             ("Bar", "bar"), ("", "bar"), ("somewhere", "bar"), ("0", "bar")):
            self.assertEqual(cd.girl_place(value), place, value)
        with self.assertRaises(cd.DeskError):
            cd.set_girl_place(self.user, "top", running=self.closed)
        with self.assertRaises(cd.DeskError):
            cd.set_girl_place(self.user, "right", running=lambda: True)

    def test_her_own_voice_goes_into_the_file_and_out_again(self):
        mine = "Girls = Off\r\nLine.Victory = My own line for all\r\n"
        with open(os.path.join(self.user, cd.GIRLS_FILE), "w", encoding="utf-8", newline="") as f:
            f.write(mine)
        self.assertFalse(cd.girls_state(self.user)["voices"])
        cd.set_girl_voices(self.user, True, running=self.closed)
        text = self.text()
        self.assertTrue(text.startswith(mine))
        self.assertIn("Line.UnderAttack.usa = Contact! Hostiles on our units!\r\n", text)
        self.assertIn("Line.Victory.gla = Victory, Boss! The desert is ours!\r\n", text)
        self.assertEqual(text.count("Line.MatchStart.china = "), 2)
        self.assertLessEqual(len(text.encode("utf-8")), cd.GIRLS_FILE_LIMIT)
        state = cd.girls_state(self.user)
        self.assertEqual((state["voices"], state["on"]), (True, False))
        cd.set_girl_voices(self.user, True, running=self.closed)            # again: the same file, not two parts
        self.assertEqual(self.text(), text)
        cd.set_girls(self.user, True, running=self.closed)                  # a switch keeps her lines
        self.assertEqual(self.text().count("Line.MatchStart.china = "), 2)
        cd.set_girl_voices(self.user, False, running=self.closed)
        self.assertEqual(self.text(), mine.replace("Off", "On"))
        self.assertFalse(cd.girls_state(self.user)["voices"])

    def test_a_lost_closing_mark_changes_nothing(self):
        cd.set_girl_voices(self.user, True, running=self.closed)
        broken = self.text().replace(cd.VOICES_END + "\r\n", "") + "Girls = Off\r\nLine.Victory = mine\r\n"
        with open(os.path.join(self.user, cd.GIRLS_FILE), "w", encoding="utf-8", newline="") as f:
            f.write(broken)
        for on in (False, True):
            with self.assertRaises(cd.DeskError) as e:
                cd.set_girl_voices(self.user, on, running=self.closed)
            self.assertIn("closing mark", str(e.exception))
            self.assertEqual(self.text(), broken)

    def test_a_file_an_editor_saved_with_a_mark_in_front_still_switches(self):
        cd.set_girl_voices(self.user, True, running=self.closed)
        path = os.path.join(self.user, cd.GIRLS_FILE)
        with open(path, "rb") as f:
            data = f.read()
        with open(path, "wb") as f:
            f.write(b"\xef\xbb\xbf" + data)                 # a byte order mark, as Notepad may add
        self.assertTrue(cd.girls_state(self.user)["voices"])
        cd.set_girl_voices(self.user, True, running=self.closed)
        self.assertEqual(self.text().count(cd.VOICES_START), 1)
        cd.set_girl_voices(self.user, False, running=self.closed)
        self.assertFalse(cd.girls_state(self.user)["voices"])
        self.assertEqual(self.text(), "")
        with open(path, "wb") as f:
            f.write(b"\xef\xbb\xbfGirls = Off\r\n")
        self.assertFalse(cd.girls_state(self.user)["on"])
        cd.set_girl_news(self.user, False, running=self.closed)
        with open(path, "rb") as f:
            self.assertEqual(f.read(), b"Girls = Off\r\nGoodNews = Off\r\n")    # the game cannot read past the mark

    def test_a_line_that_only_looks_like_a_mark_is_not_one(self):
        mine = "Line.Victory = " + cd.VOICES_START + "\r\n"
        with open(os.path.join(self.user, cd.GIRLS_FILE), "w", encoding="utf-8", newline="") as f:
            f.write(mine)
        self.assertFalse(cd.girls_state(self.user)["voices"])

    def test_her_own_voice_waits_for_the_game_and_never_overfills_the_file(self):
        with self.assertRaises(cd.DeskError):
            cd.set_girl_voices(self.user, True, running=lambda: True)
        self.assertFalse(os.path.exists(os.path.join(self.user, cd.GIRLS_FILE)))
        big = "".join(f"Line.Victory = {'x' * 60} {i}\r\n" for i in range(40))
        with open(os.path.join(self.user, cd.GIRLS_FILE), "w", encoding="utf-8", newline="") as f:
            f.write(big)
        with self.assertRaises(cd.DeskError) as e:
            cd.set_girl_voices(self.user, True, running=self.closed)
        self.assertIn("too long", str(e.exception))
        self.assertEqual(self.text(), big)
    def test_no_file_means_on_with_nothing_there(self):
        s = cd.girls_state(self.user)
        self.assertEqual((s["on"], s["good_news"], s["have"]), (True, True, []))
        self.assertEqual(len(s["missing"]), 18)
        self.assertEqual(s["missing"][:7], ["usa_calm", "usa_happy", "usa_worried", "usa_panic", "usa_angry", "usa_explain", "china_calm"])
        self.assertEqual(cd.girls_state("")["on"], True)

    def test_the_switches_keep_her_own_lines(self):
        with open(os.path.join(self.user, cd.GIRLS_FILE), "w", encoding="utf-8", newline="") as f:
            f.write("Line.BuildingDone = Yay \u2665\r\n")
        cd.set_girls(self.user, False, running=self.closed)
        self.assertEqual(self.text(), "Line.BuildingDone = Yay \u2665\r\nGirls = Off\r\n")
        cd.set_girl_news(self.user, False, running=self.closed)
        cd.set_girls(self.user, True, running=self.closed)
        self.assertEqual(self.text(), "Line.BuildingDone = Yay \u2665\r\nGirls = On\r\nGoodNews = Off\r\n")
        s = cd.girls_state(self.user)
        self.assertEqual((s["on"], s["good_news"]), (True, False))
        self.assertTrue(s["tips"])                                   # her tips: on until the file says off
        cd.set_girl_tips(self.user, False, running=self.closed)
        self.assertEqual(self.text(), "Line.BuildingDone = Yay \u2665\r\nGirls = On\r\nGoodNews = Off\r\nTips = Off\r\n")
        self.assertFalse(cd.girls_state(self.user)["tips"])
        cd.set_girl_tips(self.user, True, running=self.closed)
        self.assertTrue(cd.girls_state(self.user)["tips"])
        with self.assertRaises(cd.DeskError):
            cd.set_girl_tips(self.user, False, running=lambda: True)
        cd.set_girl_news(self.user, False, running=self.closed)
        with open(os.path.join(self.user, cd.GIRLS_FILE), "w", encoding="utf-8", newline="") as f:
            f.write("Line.BuildingDone = Yay \u2665\r\nGirls = On\r\nGoodNews = Off\r\n")
        for word in ("off", "NO", "False", "0"):
            with open(os.path.join(self.user, cd.GIRLS_FILE), "w") as f:
                f.write(f"girls={word}\n")
            self.assertFalse(cd.girls_state(self.user)["on"], word)

    def test_import_takes_the_named_pictures_and_says_why_not_the_rest(self):
        self.png("usa_happy.png")
        self.png("USA_Panic.PNG")
        self.png("usa_sad.png")
        self.png("mars_happy.png")
        with open(os.path.join(self.pics, "notes.txt"), "w") as f:
            f.write("x")
        with open(os.path.join(self.pics, "gla_calm.png"), "wb") as f:
            f.write(b"not a picture")
        out = cd.import_girls(self.user, self.pics, running=self.closed)
        self.assertEqual(out["copied"], ["usa_happy", "usa_panic"])
        self.assertEqual(sorted(name for name, why in out["skipped"]),
                         ["gla_calm.png", "mars_happy.png", "notes.txt", "usa_sad.png"])
        self.assertTrue(all(why for name, why in out["skipped"]))
        for name in ("GXGirl_usa_happy.tga", "GXGirl_usa_panic.tga"):
            with open(os.path.join(self.user, "Textures", name), "rb") as f:
                data = f.read()
            self.assertEqual((data[2], int.from_bytes(data[12:14], "little"), int.from_bytes(data[14:16], "little"), data[16]),
                             (2, 512, 512, 32))
            self.assertEqual(len(data), 18 + 512 * 512 * 4)
            middle = 18 + (256 * 512 + 256) * 4
            for got, want in zip(data[middle:middle + 4], (30, 200, 10, 128)):      # blue, green, red, how see-through
                self.assertLessEqual(abs(got - want), 2)                             # resizing may round by one
            self.assertEqual(data[18:22], bytes(4))                # a tall picture is not stretched: clear at its sides
        self.assertFalse(os.path.exists(os.path.join(self.user, "Textures", "GXGirl_gla_calm.tga")))
        s = cd.girls_state(self.user)
        self.assertEqual((s["have"], len(s["missing"])), (["usa_happy", "usa_panic"], 16))

    def test_a_second_import_replaces(self):
        self.png("china_angry.png")
        cd.import_girls(self.user, self.pics, running=self.closed)
        from PIL import Image
        Image.new("RGBA", (64, 64), (1, 2, 3, 255)).save(os.path.join(self.pics, "china_angry.png"), "PNG")
        cd.import_girls(self.user, self.pics, running=self.closed)
        with open(os.path.join(self.user, "Textures", "GXGirl_china_angry.tga"), "rb") as f:
            self.assertEqual(f.read()[18:22], bytes([3, 2, 1, 255]))

    def test_nothing_changes_while_the_game_runs_or_without_a_folder(self):
        self.png("usa_happy.png")
        running = lambda: True
        for change in (lambda: cd.set_girls(self.user, False, running=running),
                       lambda: cd.set_girl_news(self.user, False, running=running),
                       lambda: cd.import_girls(self.user, self.pics, running=running)):
            with self.assertRaises(cd.DeskError) as e:
                change()
            self.assertEqual(str(e.exception), cd.CLOSE_FIRST)
        self.assertFalse(os.path.exists(os.path.join(self.user, cd.GIRLS_FILE)))
        self.assertFalse(os.path.exists(os.path.join(self.user, "Textures")))
        with self.assertRaises(cd.DeskError):
            cd.import_girls(self.user, os.path.join(self.tmp.name, "nowhere"), running=self.closed)
        with self.assertRaises(cd.DeskError):
            cd.set_girls("", True, running=self.closed)


class GraphicsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.user = os.path.join(self.tmp.name, "user")
        os.makedirs(self.user)

    def tearDown(self):
        self.tmp.cleanup()

    def options(self, text):
        with open(os.path.join(self.user, "Options.ini"), "w", encoding="latin-1", newline="") as f:
            f.write(text)

    def read(self):
        with open(os.path.join(self.user, "Options.ini"), encoding="latin-1", newline="") as f:
            return f.read()

    def test_no_file_gives_the_games_defaults(self):
        g = cd.graphics_settings(self.user)
        self.assertEqual((g["renderer"], g["smooth"], g["detail"], g["particles"], g["textures"], g["size"]),
                         ("classic", 0, None, 2500, 0, None))
        self.assertTrue(all(g[w] == d for w, (_, d, _) in cd.GRAPHICS_SWITCHES.items()))
        self.assertEqual(g["route"], "")

    def test_first_click_creates_the_file(self):
        cd.set_graphics(self.user, "water_live", False, running=quiet)
        self.assertEqual(self.read(), "GXWaterLive = no\r\n")

    def test_switch_words(self):
        self.options("UseShadowVolumes = 1\r\nShowTrees = YES\r\nGXGround = true\r\nGXWaterRA3 = on\r\nGXFxLight = ok\r\n")
        g = cd.graphics_settings(self.user)
        self.assertEqual((g["shadows3d"], g["trees"], g["ground"], g["water_ra3"], g["fx_light"]),
                         (False, True, True, False, True))

    def test_every_row_writes_its_exact_text(self):
        for what, (key, _, _) in cd.GRAPHICS_SWITCHES.items():
            for value, word in ((True, "yes"), (False, "no")):
                cd.set_graphics(self.user, what, value, running=quiet)
                self.assertIn(f"{key} = {word}", self.read().splitlines())
        for what, (key, values, _) in cd.GRAPHICS_CHOICES.items():
            for value in values:
                cd.set_graphics(self.user, what, value, running=quiet)
                self.assertIn(f"{key} = {value}", self.read().splitlines())
                self.assertEqual(cd.graphics_settings(self.user)[what], value)

    def test_other_lines_stay(self):
        self.options("GXDisplayMode = borderless\r\nResolution = 2560 1600\r\nSomething = else\r\nAntiAliasing = 2\r\n")
        cd.set_graphics(self.user, "smooth", 4, running=quiet)
        self.assertEqual(self.read(),
                         "GXDisplayMode = borderless\r\nResolution = 2560 1600\r\nSomething = else\r\nAntiAliasing = 4\r\n")

    def test_odd_case_and_spaces_are_read(self):
        self.options("StaticGameLOD = veryhigh\r\nGXRenderer = NATIVE \r\nAntiAliasing = 3\r\nMaxParticleCount = 4000\r\n"
                     "TextureReduction = -1\r\n")
        g = cd.graphics_settings(self.user)
        self.assertEqual((g["detail"], g["renderer"], g["smooth"], g["particles"], g["textures"]),
                         ("VeryHigh", "native", 2, 4000, 0))

    def test_custom_writes_the_texture_line_first(self):
        self.options("StaticGameLOD = High\r\n")
        cd.set_graphics(self.user, "detail", "Custom", running=quiet)
        self.assertEqual(self.read(), "StaticGameLOD = Custom\r\nTextureReduction = 0\r\n")
        self.options("StaticGameLOD = High\r\nTextureReduction = 2\r\n")
        cd.set_graphics(self.user, "detail", "Custom", running=quiet)
        self.assertEqual(self.read(), "StaticGameLOD = Custom\r\nTextureReduction = 2\r\n")

    def test_sizes(self):
        modes = [(640, 480), (1920, 1080), (800, 600), (1920, 1080), (2560, 1600)]
        for bad in ("1920x1080", "abc", "0 0", "1920", "-5 600"):
            self.options(f"Resolution = {bad}\r\n")
            self.assertIsNone(cd.graphics_settings(self.user, modes)["size"])
        self.options("Resolution = 1234 777\r\n")
        g = cd.graphics_settings(self.user, modes)
        self.assertEqual(g["size"], [1234, 777])
        self.assertEqual(g["sizes"], [[800, 600], [1234, 777], [1920, 1080], [2560, 1600]])
        cd.set_graphics(self.user, "size", [1920, 1080], running=quiet, modes=modes)
        self.assertEqual(self.read(), "Resolution = 1920 1080\r\n")

    def test_a_wrong_case_key_ends_as_one_right_line(self):
        self.options("resolution = 1024 768\r\n")
        cd.set_graphics(self.user, "size", [800, 600], running=quiet, modes=[(800, 600)])
        self.assertEqual(self.read(), "Resolution = 800 600\r\n")

    def test_refusals(self):
        for what, value in (("smooth", 3), ("smooth", True), ("detail", "Ultra"), ("trees", "yes"), ("trees", 1),
                            ("size", [640, 480]), ("size", "800 600"), ("backend", "dxvk"), ("particles", 4000)):
            with self.assertRaises(cd.DeskError):
                cd.set_graphics(self.user, what, value, running=quiet, modes=[(800, 600), (640, 480)])
        with self.assertRaisesRegex(cd.DeskError, cd.CLOSE_FIRST):
            cd.set_graphics(self.user, "trees", False, running=lambda: True)
        with self.assertRaisesRegex(cd.DeskError, cd.NO_USER_DIR):
            cd.set_graphics(os.path.join(self.user, "gone"), "trees", False, running=quiet)
        self.assertFalse(os.path.exists(os.path.join(self.user, "Options.ini")))

    def test_route_line(self):
        for text, want in (("dxvk vulkan-ok\r\n", "dxvk vulkan-ok"), ("", ""),
                           ("compat crashed\r\npending=1\r\nfailures=2\r\n", "compat crashed")):
            with open(os.path.join(self.user, "gxgraphics.txt"), "w") as f:
                f.write(text)
            self.assertEqual(cd.graphics_settings(self.user)["route"], want)
    def extras(self, text):
        with open(os.path.join(self.user, "GXGraphics.ini"), "w", encoding="latin-1", newline="") as f:
            f.write(text)

    def read_extras(self):
        with open(os.path.join(self.user, "GXGraphics.ini"), encoding="latin-1", newline="") as f:
            return f.read()
    def test_extras_defaults_with_no_file(self):
        g = cd.graphics_settings(self.user)
        self.assertEqual((g["upscaler"], g["upscaler_asked"], g["upscale_level"], g["upscale_percent"], g["sharpness"],
                          g["shadow_map"], g["leaf_edges"]), ("off", "", "custom", 67, 20, False, True))
        self.assertEqual(g["choices"]["upscale_level"], ["native", "quality", "balanced", "performance", "ultra"])

    def test_extras_write_their_exact_text(self):
        for what, value, line in (("upscale_level", "balanced", "GXUpscaleQuality = balanced"),
                                  ("upscaler", "fsr1", "GXUpscaler = fsr1"), ("upscaler", "off", "GXUpscaler = off"),
                                  ("sharpness", 60, "GXUpscaleSharpness = 60"),
                                  ("shadow_map", True, "GXShadowMap = on"), ("shadow_map", False, "GXShadowMap = off"),
                                  ("leaf_edges", False, "GXAlphaToCoverage = no"),
                                  ("leaf_edges", True, "GXAlphaToCoverage = yes")):
            cd.set_graphics(self.user, what, value, running=quiet)
            self.assertIn(line, self.read_extras().splitlines())
            self.assertEqual(cd.graphics_settings(self.user)[what], value)

    def test_the_first_upscaler_click_sets_a_level(self):
        cd.set_graphics(self.user, "upscaler", "fsr1", running=quiet)
        self.assertEqual(self.read_extras(), "GXUpscaleQuality = quality\r\nGXUpscaler = fsr1\r\n")
        self.extras("GXUpscaleQuality = custom\r\nGXRenderScale = 45\r\nGXUpscaler = off\r\n")
        g = cd.graphics_settings(self.user)
        self.assertEqual((g["upscale_level"], g["upscale_percent"]), ("custom", 45))
        cd.set_graphics(self.user, "upscaler", "bilinear", running=quiet)
        self.assertEqual(self.read_extras(), "GXUpscaleQuality = quality\r\nGXRenderScale = 45\r\nGXUpscaler = bilinear\r\n")
        cd.set_graphics(self.user, "upscale_level", "ultra", running=quiet)
        cd.set_graphics(self.user, "upscaler", "fsr1", running=quiet)
        self.assertIn("GXUpscaleQuality = ultra", self.read_extras().splitlines())     # a chosen level is kept

    def test_extras_odd_values_are_read_as_the_game_reads_them(self):
        self.extras("GXUpscaler = DLSS\r\nGXUpscaleQuality = Performance\r\nGXUpscaleSharpness = 250\r\n"
                    "GXShadowMap = YES\r\nGXAlphaToCoverage = maybe\r\nGXRemastered = 1\r\n")
        g = cd.graphics_settings(self.user)
        self.assertEqual((g["upscaler"], g["upscaler_asked"], g["upscale_level"], g["upscale_percent"], g["sharpness"],
                          g["shadow_map"], g["leaf_edges"]), ("off", "dlss", "performance", 50, 100, True, False))
        for text, want in (("abc", 20), ("35", 35), ("-4", 0)):
            self.extras(f"GXUpscaleSharpness = {text}\r\n")
            self.assertEqual(cd.graphics_settings(self.user)["sharpness"], want)
        self.extras("GXUpscaler = DLSS\r\nGXRemastered = 1\r\n")
        cd.set_graphics(self.user, "upscaler", "off", running=quiet)
        self.assertEqual(self.read_extras(), "GXUpscaler = off\r\nGXRemastered = 1\r\n")

    def test_extras_refusals(self):
        for what, value in (("upscaler", "dlss"), ("upscaler", "FSR1"), ("upscale_level", "custom"), ("sharpness", 35),
                            ("sharpness", True), ("shadow_map", "on"), ("leaf_edges", 1), ("remastered", True),
                            ("framegen", 2)):
            with self.assertRaises(cd.DeskError):
                cd.set_graphics(self.user, what, value, running=quiet)
        with self.assertRaisesRegex(cd.DeskError, cd.CLOSE_FIRST):
            cd.set_graphics(self.user, "shadow_map", True, running=lambda: True)
        self.assertFalse(os.path.exists(os.path.join(self.user, "GXGraphics.ini")))

    def test_each_round_keeps_to_its_own_file(self):
        self.options("Resolution = 2560 1600\r\n")
        cd.set_graphics(self.user, "trees", False, running=quiet)
        self.assertFalse(os.path.exists(os.path.join(self.user, "GXGraphics.ini")))
        before = self.read()
        cd.set_graphics(self.user, "sharpness", 40, running=quiet)
        self.assertEqual(self.read(), before)


class RealFolderTests(unittest.TestCase):
    """Against this PC's own folders, read only; skipped where they are not there."""

    def test_real_patch_list(self):
        folder = os.path.join(cd.RUN_DIR, "GeneralsXPatch")
        if not os.path.isfile(os.path.join(folder, "optional.txt")):
            self.skipTest("no staged build")
        patches = cd.list_patches(folder)
        self.assertTrue(any(p["required"] and p["on"] for p in patches))
        self.assertTrue(any(not p["required"] for p in patches))
        self.assertFalse([p["file"] for p in patches if p["missing"]])
        self.assertTrue(all(p["label"] for p in patches))


ROW = "{}\t{}\t{}\t{}\tDOWN\tGAME\t{}\t{}\t{}\n"


class KeyListTests(unittest.TestCase):
    """The Keys page: the list our game build writes at every start, shaped into sections of rows."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.user = os.path.join(self.tmp.name, "user")
        self.rundir = os.path.join(self.tmp.name, "run")          # (the plan's self.run would hide TestCase.run)
        os.makedirs(self.user)
        os.makedirs(self.rundir)
        with open(os.path.join(self.rundir, "generalszh.exe"), "wb") as f:
            f.write(b"MZ..GXKeyList.txt..")

    def tearDown(self):
        self.tmp.cleanup()

    def keys(self, text):
        with open(os.path.join(self.user, "GXKeyList.txt"), "w", encoding="utf-8", newline="") as f:
            f.write(text)

    def rows(self, picked=None):
        page = cd.keys_page(self.user, picked or cd.ZERO_HOUR, self.rundir)
        return [r for s in page["sections"] for r in s["rows"]]

    def test_no_file_and_wrong_header(self):
        self.assertEqual(cd.read_key_list(self.user), {"found": False, "mod": "", "when": None, "rows": []})
        self.keys("something else\n")
        self.assertFalse(cd.read_key_list(self.user)["found"])
        page = cd.keys_page(self.user, cd.ZERO_HOUR, self.rundir)
        self.assertEqual((page["can"], page["found"], page["sections"], page["unbound"], page["shown"]),
                         (True, False, [], [], 0))

    def test_a_build_without_the_list_says_so(self):
        with open(os.path.join(self.rundir, "generalszh.exe"), "wb") as f:
            f.write(b"MZ..an older build..")
        self.assertFalse(cd.keys_page(self.user, cd.ZERO_HOUR, self.rundir)["can"])

    def test_rows_and_bad_rows(self):
        self.keys("# GXKeyList 1\n# mod=C:\\Mods\\Shockwave Chaos\n"
                  + ROW.format("map", "SAVE_VIEW1", "KEY_F1", "CTRL", "INTERFACE", "Set Bookmark 1", "Saves a view")
                  + "map\tBROKEN\tKEY_F2\n" + ROW.format("map", "STOP", "KEY_S", "NONE", "CONTROL", "Stop Object", ""))
        got = cd.read_key_list(self.user)
        self.assertEqual((got["found"], got["mod"], len(got["rows"])), (True, "C:\\Mods\\Shockwave Chaos", 2))
        self.assertEqual(got["rows"][0]["name"], "Set Bookmark 1")
        self.assertIsInstance(got["when"], float)

    def test_runs_fold_and_a_gap_breaks_the_run(self):
        rows = "".join(ROW.format("map", f"CREATE_TEAM{n}", f"KEY_{n}", "CTRL", "TEAM", f"Create Team {n}", "")
                       for n in (0, 1, 2, 3, 4, 6, 7, 8, 9))
        rows += ROW.format("map", "CREATE_TEAM5", "KEY_G", "CTRL", "TEAM", "Create Team 5", "")
        self.keys("# GXKeyList 1\n# mod=\n" + rows)
        groups = [s for s in cd.keys_page(self.user, cd.ZERO_HOUR, self.rundir)["sections"] if s["title"] == "Groups"][0]
        self.assertEqual([r["keys"] for r in groups["rows"]],
                         [["Ctrl", "0-4"], ["Ctrl", "G"], ["Ctrl", "6-9"]])
        self.assertEqual([r["name"] for r in groups["rows"]], ["Create Team", "Create Team 5", "Create Team"])

    def test_function_keys_fold_too(self):
        self.keys("# GXKeyList 1\n# mod=\n" + "".join(
            ROW.format("map", f"VIEW_VIEW{n}", f"KEY_F{n}", "NONE", "INTERFACE", f"View {n}", "") for n in range(1, 9)))
        self.assertEqual([(r["keys"], r["name"]) for r in self.rows()], [(["F1-F8"], "View")])

    def test_hold_pairs_and_modifier_only(self):
        self.keys("# GXKeyList 1\n# mod=\n"
                  + ROW.format("map", "BEGIN_CAMERA_ZOOM_IN", "KEY_KP8", "NONE", "-", "", "")
                  + ROW.format("map", "END_CAMERA_ZOOM_IN", "KEY_KP8", "NONE", "-", "", "")
                  + ROW.format("map", "BEGIN_FORCEATTACK", "KEY_NONE", "CTRL", "-", "", "")
                  + ROW.format("map", "END_FORCEATTACK", "KEY_NONE", "CTRL", "-", "", ""))
        rows = self.rows()
        self.assertEqual([(r["keys"], r["hold"]) for r in rows], [(["Numpad 8"], True), (["Ctrl"], True)])
        self.assertEqual([r["name"] for r in rows], ["Zoom in", "Force attack"])

    def test_same_key_twice_keeps_both_and_yours_is_marked(self):
        self.keys("# GXKeyList 1\n# mod=\n"
                  + ROW.format("map", "TOGGLE_GAME_HUD", "KEY_F10", "NONE", "MISC", "", "")
                  + ROW.format("map", "OPTIONS", "KEY_F10", "NONE", "INTERFACE", "OPTIONS", ""))
        with open(os.path.join(self.user, "GXUserKeys.ini"), "w") as f:
            f.write("; note\nCommandMap TOGGLE_GAME_HUD\n  Key = KEY_F10\nEnd\n")
        self.assertEqual(cd.user_key_actions(self.user), {"TOGGLE_GAME_HUD"})
        rows = self.rows()
        self.assertEqual(sorted(r["yours"] for r in rows), [False, True])

    def test_unbound_debug_and_other_mod(self):
        self.keys("# GXKeyList 1\n# mod=D:\\x\\Shockwave Chaos\n"
                  + ROW.format("map", "SELECT_HERO", "KEY_NONE", "NONE", "SELECTION", "Select Hero", "")
                  + ROW.format("map", "DEMO_INSTANT_QUIT", "KEY_BACKSPACE", "SHIFT_CTRL", "-", "", "")
                  + ROW.format("ours", "RingsHoldKey", "KEY_CAPSLOCK", "NONE", "-", "Range rings", "Hold to see ranges"))
        page = cd.keys_page(self.user, cd.ZERO_HOUR, self.rundir)
        self.assertEqual((page["found"], page["same_mod"], page["unbound"], page["shown"]),
                         (True, False, ["Select Hero"], 1))
        self.assertEqual(page["sections"][-1]["title"], "Our build")
        self.assertEqual(page["sections"][-1]["rows"][0]["keys"], ["Caps Lock"])
        self.assertTrue(cd.keys_page(self.user, "Shockwave Chaos", self.rundir)["same_mod"])

    def test_an_empty_mod_is_zero_hour(self):
        self.keys("# GXKeyList 1\n# mod=\n" + ROW.format("map", "STOP", "KEY_S", "NONE", "CONTROL", "Stop", ""))
        self.assertTrue(cd.keys_page(self.user, cd.ZERO_HOUR, self.rundir)["same_mod"])
        self.assertFalse(cd.keys_page(self.user, "Shockwave Chaos", self.rundir)["same_mod"])

    def test_sections_keep_their_order_and_unknown_actions_go_last(self):
        self.keys("# GXKeyList 1\n# mod=\n"
                  + ROW.format("map", "BRAND_NEW_THING", "KEY_Z", "SHIFT_ALT_CTRL", "-", "", "")
                  + ROW.format("general", "GXSelectAllKey", "KEY_A", "CTRL", "-", "Select all units", "")
                  + ROW.format("map", "STOP", "KEY_S", "NONE", "CONTROL", "Stop Object", "")
                  + ROW.format("map", "CHAT_ALLIES", "KEY_BACKSPACE", "NONE", "-", "", "")
                  + ROW.format("map", "CAMERA_RESET", "KEY_KP5", "NONE", "-", "", ""))
        page = cd.keys_page(self.user, cd.ZERO_HOUR, self.rundir)
        self.assertEqual([s["title"] for s in page["sections"]],
                         ["Camera", "Orders", "Chat and beacons", "Vanguard extras", "Other"])
        other = page["sections"][-1]["rows"][0]
        self.assertEqual((other["keys"], other["name"]), (["Ctrl", "Alt", "Shift", "Z"], "Brand new thing"))

    def test_what_the_real_list_taught(self):
        # seen in the first list a real game start wrote (2026-12-24)
        self.keys("# GXKeyList 1\n# mod=\n"
                  + ROW.format("map", "SELECT_HERO", "KEY_H", "CTRL", "SELECTION", "MISSING: 'GUI:SelectHero'", "MISSING: 'x'")
                  + ROW.format("map", "DECREASE_LOGIC_TIME_SCALE", "KEY_KPMINUS", "SHIFT_CTRL", "MISC", "", "")
                  + ROW.format("map", "INCREASE_MAX_RENDER_FPS", "KEY_KPPLUS", "CTRL", "MISC", "", "")
                  + ROW.format("map", "TOGGLE_PAUSE", "KEY_P", "NONE", "MISC", "", ""))
        page = cd.keys_page(self.user, cd.ZERO_HOUR, self.rundir)
        self.assertEqual([(s["title"], [(r["keys"], r["name"], r["description"]) for r in s["rows"]]) for s in page["sections"]], [
            ("Selecting", [(["Ctrl", "H"], "Select the hero", "")]),
            ("Speed and replay", [(["Ctrl", "Shift", "Numpad -"], "Slow the game down", ""),
                                  (["Ctrl", "Numpad +"], "Raise the FPS limit", ""),
                                  (["P"], "Pause", "")])])

    def test_odd_bytes_do_not_raise(self):
        with open(os.path.join(self.user, "GXKeyList.txt"), "wb") as f:
            f.write(b"# GXKeyList 1\n# mod=\nmap\tSTOP\tKEY_S\tNONE\tDOWN\tGAME\tCONTROL\t\xff\xfe<b>Stop</b>\t\n")
        self.assertEqual(len(self.rows()), 1)


class RallyInsideTests(unittest.TestCase):
    """The row Rally into bunkers: one line in the game's GXHud.ini, on without it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.user = self.tmp.name
        self.path = os.path.join(self.user, cd.HUD_FILE)

    def test_on_unless_the_line_says_0(self):
        for user in (self.user, ""):
            self.assertIs(cd.rally_inside_on(user), True)
        for written, on in (("0", False), ("1", True), ("yes", False)):
            with open(self.path, "w", encoding="latin-1", newline="") as f:
                f.write(f"RallyInside = {written}\r\n")
            self.assertIs(cd.rally_inside_on(self.user), on, written)

    def test_the_switch_writes_its_line_and_leaves_the_others(self):
        with open(self.path, "w", encoding="latin-1", newline="") as f:
            f.write("RebuildLost = 1\r\n")
        for on in (True, False):
            cd.set_rally_inside(self.user, on, running=lambda: False)
            with open(self.path, encoding="latin-1", newline="") as f:
                self.assertEqual(f.read(), f"RebuildLost = 1\r\nRallyInside = {int(on)}\r\n")

    def test_nothing_changes_while_the_game_runs(self):
        with self.assertRaises(cd.DeskError):
            cd.set_rally_inside(self.user, True, running=lambda: True)
        self.assertFalse(os.path.exists(self.path))


class QuickSaveTests(unittest.TestCase):
    """The row Quick save and quick load: one line in the game's GXHud.ini, on without it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.user = self.tmp.name
        self.path = os.path.join(self.user, cd.HUD_FILE)

    def text(self):
        with open(self.path, encoding="latin-1", newline="") as f:
            return f.read()

    def test_on_unless_the_line_says_0(self):
        for user in (self.user, ""):
            self.assertIs(cd.quick_save_on(user), True)
        for written, on in (("0", False), ("1", True), ("yes", False)):
            with open(self.path, "w", encoding="latin-1", newline="") as f:
                f.write(f"QuickSave = {written}\r\n")
            self.assertIs(cd.quick_save_on(self.user), on, written)

    def test_the_switch_writes_its_line_and_leaves_the_others(self):
        with open(self.path, "w", encoding="latin-1", newline="") as f:
            f.write("AutoSaveMinutes = 5\r\n")
        for on in (True, False):
            cd.set_quick_save(self.user, on, running=lambda: False)
            self.assertEqual(self.text(), f"AutoSaveMinutes = 5\r\nQuickSave = {int(on)}\r\n")
            self.assertIs(cd.quick_save_on(self.user), on)

    def test_nothing_changes_while_the_game_runs(self):
        with self.assertRaises(cd.DeskError) as e:
            cd.set_quick_save(self.user, True, running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)
        self.assertFalse(os.path.exists(self.path))


class SupplyWarnTests(unittest.TestCase):
    """The row Low supply warning: one line in the game's GXHud.ini, on without it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.user = self.tmp.name
        self.path = os.path.join(self.user, cd.HUD_FILE)

    def text(self):
        with open(self.path, encoding="latin-1", newline="") as f:
            return f.read()

    def test_on_unless_the_line_says_0(self):
        for user in (self.user, ""):
            self.assertIs(cd.supply_warn_on(user), True)
        for written, on in (("0", False), ("1", True), ("yes", False)):
            with open(self.path, "w", encoding="latin-1", newline="") as f:
                f.write(f"SupplyWarn = {written}\r\n")
            self.assertIs(cd.supply_warn_on(self.user), on, written)

    def test_the_switch_writes_its_line_and_leaves_the_others(self):
        with open(self.path, "w", encoding="latin-1", newline="") as f:
            f.write("CaptureBar = 1\r\n")
        for on in (True, False):
            cd.set_supply_warn(self.user, on, running=lambda: False)
            self.assertEqual(self.text(), f"CaptureBar = 1\r\nSupplyWarn = {int(on)}\r\n")
            self.assertIs(cd.supply_warn_on(self.user), on)

    def test_nothing_changes_while_the_game_runs(self):
        with self.assertRaises(cd.DeskError) as e:
            cd.set_supply_warn(self.user, True, running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)
        self.assertFalse(os.path.exists(self.path))


class NewsFeedTests(unittest.TestCase):
    """The row News feed: one line in the game's GXHud.ini, on without it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.user = self.tmp.name
        self.path = os.path.join(self.user, cd.HUD_FILE)

    def test_on_unless_the_line_says_0(self):
        for user in (self.user, ""):
            self.assertIs(cd.news_feed_on(user), True)
        for written, on in (("0", False), ("1", True), ("yes", False)):
            with open(self.path, "w", encoding="latin-1", newline="") as f:
                f.write(f"NewsFeed = {written}\r\n")
            self.assertIs(cd.news_feed_on(self.user), on, written)

    def test_the_switch_writes_its_line_and_leaves_the_others(self):
        with open(self.path, "w", encoding="latin-1", newline="") as f:
            f.write("CaptureBar = 1\r\n")
        for on in (True, False):
            cd.set_news_feed(self.user, on, running=lambda: False)
            with open(self.path, encoding="latin-1", newline="") as f:
                self.assertEqual(f.read(), f"CaptureBar = 1\r\nNewsFeed = {int(on)}\r\n")
            self.assertIs(cd.news_feed_on(self.user), on)

    def test_nothing_changes_while_the_game_runs(self):
        with self.assertRaises(cd.DeskError) as e:
            cd.set_news_feed(self.user, True, running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)
        self.assertFalse(os.path.exists(self.path))


class UnitStancesTests(unittest.TestCase):
    """The row Unit stances: one line in the game's GXHud.ini, on without it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.user = self.tmp.name
        self.path = os.path.join(self.user, cd.HUD_FILE)

    def test_on_unless_the_line_says_0(self):
        for user in (self.user, ""):
            self.assertIs(cd.unit_stances_on(user), True)
        for written, on in (("0", False), ("1", True), ("yes", False)):
            with open(self.path, "w", encoding="latin-1", newline="") as f:
                f.write(f"UnitStances = {written}\r\n")
            self.assertIs(cd.unit_stances_on(self.user), on, written)

    def test_the_switch_writes_its_line_and_leaves_the_others(self):
        with open(self.path, "w", encoding="latin-1", newline="") as f:
            f.write("CaptureBar = 1\r\n")
        for on in (True, False):
            cd.set_unit_stances(self.user, on, running=lambda: False)
            with open(self.path, encoding="latin-1", newline="") as f:
                self.assertEqual(f.read(), f"CaptureBar = 1\r\nUnitStances = {int(on)}\r\n")
            self.assertIs(cd.unit_stances_on(self.user), on)

    def test_nothing_changes_while_the_game_runs(self):
        with self.assertRaises(cd.DeskError) as e:
            cd.set_unit_stances(self.user, True, running=lambda: True)
        self.assertEqual(str(e.exception), cd.CLOSE_FIRST)
        self.assertFalse(os.path.exists(self.path))


if __name__ == "__main__":
    unittest.main()
