"""Chaos Desk's window: shows ui/index.html and hands its clicks to tools/chaos_desk.py (docs/chaos-desk.md).

Start it with the desktop shortcut (make_shortcut.ps1), or:  pythonw -I tools\\chaos_desk_app\\app.py

Every Api method returns the whole state the page draws. pywebview offers the page every public method of the object,
and walks its public attributes too, so everything that is not for the page starts with an underscore.
"""
import os
import subprocess
import sys
import threading
import time

if __name__ == "__main__":      # started as a file: the repo is two folders up
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from tools import chaos_desk as cd, chaos_desk_keys as ck, chaos_desk_menus as cm, cool_card, vanguard_mod as vm  # noqa: E402

UI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui", "index.html")
UNFINISHED = "The last build did not finish. Press Build first."
NO_CARD = "Cool card needs an NVIDIA graphics card."
NOT_BUILT = "Your add-on changes are not built yet. Press Build first."


def build_warnings(mod_dir):
    """What build_vanguard_chaos.py warns about after a build (loose files, a unit file that hides Chaos's units,
    clashes in the game folder), as lines."""
    import contextlib
    import io
    import build_vanguard_chaos as script
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        script.warn(mod_dir, vm.mod_archives(mod_dir))
    return out.getvalue().splitlines()


OFFICIAL_LAUNCHER = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "GeneralsVanguard",
                                 "GeneralsXLauncher.exe")


class Api:

    def __init__(self, settings_path=cd.SETTINGS, mods_dir=None, game_dir=vm.GAME_DIR, run_dir=cd.RUN_DIR,
                 running=cd.game_running, builder=vm, start=subprocess.Popen, opener=None,
                 official=OFFICIAL_LAUNCHER, yaml_path=vm.YAML, threaded=True, warn=build_warnings,
                 picker=None, folder_picker=None, modes=cd.monitor_modes, picture=cd.mod_picture, sleep=time.sleep,
                 obsidian=cd.has_obsidian, recycler=cd.recycle, cool=cool_card):
        if mods_dir is None:
            try:
                mods_dir = vm.vanguard_mods_dir()
            except vm.VanguardMismatch:
                mods_dir = ""
        self._settings_path, self._mods_dir, self._game_dir, self._run_dir = settings_path, mods_dir, game_dir, run_dir
        self._running, self._builder, self._start, self._official = running, builder, start, official
        self._opener = opener or getattr(os, "startfile", None)
        self._yaml_path, self._threaded = yaml_path, threaded
        self._window = None
        self._sleep = sleep
        self._girls_note = ""                       # what the last picture import did
        self._lock = threading.Lock()
        self._gate = threading.Lock()      # pywebview runs every click in its own thread: one Apply or Play at a time
        self._warn = warn
        self._picture = picture
        self._obsidian = obsidian
        self._recycler = recycler
        self._cool = cool
        self._cool_lock = threading.Lock()          # one permission question at a time
        self._picker = picker or self._ask_picture
        self._folder_picker = folder_picker or self._ask_folder
        self._user_dir = os.path.dirname(mods_dir) if mods_dir else ""      # GXHud.ini and Textures live beside Mods
        self._busy, self._log, self._message = False, [], ""
        self._progress = None                       # {"what", "done", "total"} while a build runs
        try:
            self._modes = list(modes())    # the monitor's screen sizes, asked once: the list does not change while we run
        except Exception:                  # noqa: BLE001 - a failed question must not stop the window
            self._modes = []
        self._settings = cd.load_settings(settings_path)
        self._plays_path = os.path.join(os.path.dirname(settings_path), os.path.basename(cd.PLAYS))
        self._pictures_dir = os.path.join(os.path.dirname(settings_path), os.path.basename(cd.PICTURE_DIR))
        self._portrait_dir = os.path.join(os.path.dirname(settings_path), "portraits")
        self._done_path = os.path.join(os.path.dirname(settings_path), os.path.basename(cd.DONE))
        self._news_path = os.path.join(os.path.dirname(settings_path), os.path.basename(cd.NEWS_TICKS))
        self._usage_path = os.path.join(os.path.dirname(settings_path), os.path.basename(cd.USAGE))
        self._backup_note = ""                      # what the last backup of this run did
        self._report_note = ""                      # the last problem report of this run
        self._claude = {"state": "idle", "answer": "", "note": "", "folder": ""}   # Report to Claude: idle, busy, done, failed
        self._claude_ask = cd.claude_ask
        self._claude_start = lambda work: threading.Thread(target=work, daemon=True).start()
        self._menus_dir = os.path.join(os.path.dirname(settings_path), "menus")
        self._menus_kept = (None, {}, {})
        self._menus_lock = threading.Lock()         # reading a mod's menus takes seconds: once is enough
        cd.prune_pictures(self._pictures_dir)       # old map and screenshot pictures of our own cache
        available = [a["name"] for a in cd.list_addons(game_dir)]
        if self._settings["addons"] is None:       # first start: what GenLauncher has on is what the package holds
            first = cd.first_addons(available, yaml_path)
            self._settings["addons"], self._settings["applied"] = list(first), list(first)
            self._save()

    # ------------------------------------------------------------ helpers

    def _save(self):
        try:
            cd.save_settings(self._settings, self._settings_path)
        except OSError as e:
            self._message = f"Could not save the settings: {e}"

    def _mods(self):
        return cd.list_mods(self._mods_dir)

    def _mod_path(self):
        return next((m["path"] for m in self._mods() if m["name"] == self._settings["mod"]), None)

    def _state(self):
        try:
            return self._read_state()
        except OSError as e:               # a folder that cannot be read must not leave the page without an answer
            self._message = f"Could not read a folder: {e}"
            return {"build": {}, "zero_hour": cd.ZERO_HOUR, "mods": [{"name": cd.ZERO_HOUR, "ours": False}],
                    "mod": self._settings["mod"], "is_chaos": False,
                    "details": {"archives": 0, "bytes": 0, "built": None, "rows": []}, "addons": [],
                    "pending": cd.pending(self._settings), "busy": self._busy, "log": [], "patches": [], "engine_fixes": cd.engine_fixes(),
                    "hud": {"icons": False, "bar": cd.HUD_BARS[0], "picture": False, "theme": False},
                    "rings": True, "ring_look": cd.ring_look(""), "guard": {"mode": cd.GUARD_MODES[0], "choices": list(cd.GUARD_MODES)}, "subtitles": False, "subtitles_eva": False, "objectives": True, "aim_circles": True, "tooltip_card": True, "selection_box": cd.SELECTION_USUAL, "build_tabs": cd.BUILD_TABS_USUAL, "unit_lines": cd.unit_lines(""), "card_size": {"size": cd.CARD_SIZE_USUAL, "choices": list(cd.CARD_SIZES)}, "setting_pictures": [], "salvage": {"on": False, "cost": cd.SALVAGE_COST, "seconds": cd.SALVAGE_SECONDS},"looks": [], "girls": None, "font": {"file": "", "name": "", "folder": "", "fonts": []}, "graphics": None,
                    "keys": None, "saves": None, "maps": None, "shots": None, "options": None, "replays": None, "news": cd.news_page([], {}), "report": {"note": ""}, "claude": {"state": "idle", "answer": "", "note": "", "folder": "", "ready": False}, "backups": None, "played": cd.play_time([]), "usage": cd.load_usage(self._usage_path), "progress": None, "message": self._message}

    def _read_state(self):
        mods = self._mods()
        if self._settings["mod"] not in [m["name"] for m in mods]:
            self._settings["mod"] = cd.ZERO_HOUR
        addons = cd.list_addons(self._game_dir)
        kept, dropped = cd.clean_addons(self._settings["addons"] or [], [a["name"] for a in addons])
        if dropped and not self._busy:
            self._settings["addons"] = kept
            self._save()
            self._message = (", ".join(dropped) + (" is" if len(dropped) == 1 else " are")
                             + " no longer installed and left the list.")
        chosen = set(self._settings["addons"] or [])
        live = cd.build_has(cd.LIVE_MARK, self._run_dir)
        with self._lock:
            log = list(self._log)
            progress = dict(self._progress) if self._busy and self._progress else None
        saves = cd.saves_page(self._user_dir, cd.load_plays(self._plays_path))
        guides = cd.map_guides(self._settings.get("guides_dir"))
        maps = cd.maps_page(self._user_dir, saves["rows"], guides, cd.load_done(self._done_path))
        maps["notes"] = {"folder": self._settings.get("guides_dir") or "", "count": len(guides)}
        return {
            "progress": progress,
            "build": cd.build_info(self._run_dir),
            "steps": cd.steps_state(self._run_dir),
            "zero_hour": cd.ZERO_HOUR,
            "mods": [{"name": m["name"], "ours": m["ours"]} for m in mods],
            "mod": self._settings["mod"],
            "is_chaos": self._settings["mod"] == vm.MOD_NAME,
            "details": cd.mod_details(self._mod_path()),
            "addons": [{"name": a["name"], "note": a["note"], "on": a["name"] in chosen, "look": a["name"] in cd.LOOKS,
                        "group": cd.group_of(a["name"]), "ready": a["ready"],
                        "picture": bool(cd.addon_picture_file(a["name"], self._game_dir)),
                        "wanted": a["name"].lower() in cd.ADDON_WANTED,
                        "needs_build": a["name"] == cd.LIVE_LOOK and not live}
                       for a in cd.shown_addons(addons, chosen)],
            "groups": [title for title, _ in cd.GROUPS],
            "names": dict(cd.names_settings(self._user_dir), sizes=list(cd.NAME_SIZES), live=live),
            "pending": cd.pending(self._settings),
            "busy": self._busy,
            "log": log,
            "patches": cd.list_patches(os.path.join(self._run_dir, "GeneralsXPatch")),
            "engine_fixes": cd.engine_fixes(),
            "hud": cd.hud_settings(self._user_dir),
            "logo": dict(cd.logo_settings(self._user_dir), looks=list(cd.LOGO_LOOKS), places=list(cd.PICTURE_LOGOS)),
            "general_look": cd.general_look(self._user_dir),
            "medal_look": cd.medal_look(self._user_dir),
            "portrait_look": cd.portrait_look(self._user_dir),
            "both_generals": cd.both_generals_on(self._user_dir),
            "honor_look": cd.honor_look(self._user_dir),
            "side_pictures": self._side_pictures(),
            "rings": cd.rings_on(self._user_dir),
            "ring_look": cd.ring_look(self._user_dir),
            "guard": {"mode": cd.guard_mode(self._user_dir), "choices": list(cd.GUARD_MODES)},
            "escort": cd.escort_on(self._user_dir),
            "scene_skip": cd.scene_skip_on(self._user_dir),
            "capture_bar": cd.capture_bar_on(self._user_dir),
            "rally_remove": cd.rally_remove_on(self._user_dir),
            "news_feed": cd.news_feed_on(self._user_dir),
            "unit_stances": cd.unit_stances_on(self._user_dir),
            "map_counts": cd.map_counts_on(self._user_dir),
            "unit_lines": cd.unit_lines(self._user_dir),
            "online_play": cd.online_play_on(self._user_dir),
            "official_launcher": os.path.isfile(self._official),

            "groups_all_fire": cd.groups_all_fire(self._user_dir),
            "fair_eyes": cd.fair_eyes_on(self._user_dir),
            "rebuild_lost": cd.rebuild_lost_on(self._user_dir),
            "order_queue": cd.order_queue_on(self._user_dir),
            "shift_build": cd.shift_build_on(self._user_dir),
            "rally_all": cd.rally_all_on(self._user_dir),
            "rally_inside": cd.rally_inside_on(self._user_dir),
            "repeat_build": cd.repeat_build_on(self._user_dir),
            "promotion": cd.promotion_speed(self._user_dir),
            "auto_save": cd.auto_save(self._user_dir),
            "quick_save": cd.quick_save_on(self._user_dir),
            "subtitles": cd.subtitles_on(self._user_dir),
            "subtitles_eva": cd.subtitles_eva(self._user_dir),
            "subtitle_box": cd.subtitle_box_on(self._user_dir),
            "aim_circles": cd.aim_circles_on(self._user_dir),
            "tooltip_card": cd.tooltip_card_on(self._user_dir),
            "tooltip_girl": cd.tooltip_girl_on(self._user_dir),
            "selection_box": cd.selection_box(self._user_dir),
            "build_tabs": cd.build_tabs(self._user_dir),
            "card_size": {"size": cd.card_size(self._user_dir), "choices": list(cd.CARD_SIZES)},
            "setting_pictures": cd.setting_pictures(),
            "looks": cd.battle_looks(self._user_dir),
            "first_person": cd.first_person(self._user_dir, self._run_dir),
            "salvage": cd.salvage_state(self._user_dir),
            "supply_warn": cd.supply_warn_on(self._user_dir),
            "girls": dict(cd.girls_state(self._user_dir), note=self._girls_note),
            "paths": self._paths(),
            "zoom": {"height": cd.zoom_height(self._user_dir), "choices": list(cd.ZOOM_HEIGHTS)},
            "recorder": bool(self._settings.get("recorder", True)),
            "hotkeys": dict(cd.hotkey_settings(self._user_dir), corners=list(cd.KEY_CORNERS)),
            "strikes": dict(cd.strikes_settings(self._user_dir), choices=list(cd.STRIKE_SECONDS)),
            "font": self._font_state(),
            "graphics": self._graphics_state(),
            "keys": ck.page(self._user_dir, self._settings["mod"], self._my_keys(), self._run_dir),
            "saves": saves,
            "maps": maps,
            "shots": cd.shots_page(self._user_dir) if self._user_dir else None,
            "backups": dict(cd.backups(self._user_dir), note=self._backup_note) if self._user_dir else None,
            "played": cd.play_time(cd.load_sessions(self._plays_path)),
            "replays": cd.replays_page(self._user_dir, [r["folder"] for g in maps["groups"] for r in g["rows"]]),
            "news": cd.news_page(cd.load_news(), cd.load_news_ticks(self._news_path)),
            "usage": cd.load_usage(self._usage_path),
            "report": {"note": self._report_note},
            "claude": dict(self._claude, ready=bool(cd.claude_exe())),
            "options": cd.option_settings(self._user_dir) if self._user_dir and os.path.isdir(self._user_dir) else None,
            "message": self._message,
        }

    def _do(self, action):
        """Run one click: a DeskError becomes the page's message; nothing is done while Apply runs."""
        if not self._busy:
            self._message = ""
            try:
                action()
            except cd.DeskError as e:
                self._message = str(e)
        return self._state()

    # ------------------------------------------------------------ for the page

    def state(self):
        return self._state()

    def mod_picture(self, name):
        """The big picture of one mod as a data URI ("" when it has none). Not part of the state: the page asks once
        per mod and keeps the answer."""
        if name == cd.ZERO_HOUR:
            return self._picture(self._game_dir)
        path = next((m["path"] for m in self._mods() if m["name"] == name and m["path"]), None)
        return self._picture(path) if path else ""

    def addon_picture(self, name, large=False):
        """One add-on's preview picture as a data URI ("" when it has none): small for its row, large for a look.
        Not part of the state: the page asks once and keeps the answer."""
        return cd.addon_picture(name, bool(large), game_dir=self._game_dir)

    def setting_picture(self, name, large=False):
        """One Settings row's preview picture as a data URI ("" when it has none)."""
        return cd.setting_picture(name, bool(large), cache_dir=self._pictures_dir)

    def map_picture(self, name, large=False):
        """One map's small picture as a data URI ("" when it has none; there is one size only). The page asks as a
        row scrolls into view."""
        return cd.map_picture(self._user_dir, name, self._pictures_dir)

    def shot_picture(self, name, large=False):
        """One screenshot as a data URI: small for the page, large for a look."""
        return cd.shot_picture(self._user_dir, name, bool(large), self._pictures_dir)

    def dismiss(self):
        self._message = ""
        return self._state()

    def pick_mod(self, name):
        def action():
            if name in [m["name"] for m in self._mods()]:
                self._settings["mod"] = name
                self._save()
        return self._do(action)

    def toggle_addon(self, name, on):
        def action():
            addons = cd.list_addons(self._game_dir)
            available = [a["name"] for a in addons]
            if name not in available:
                raise cd.DeskError(f"{name} is not an add-on of Chaos.")
            if on and not next(a["ready"] for a in addons if a["name"] == name):
                raise cd.DeskError(f"{name} is not installed (GenLauncher has no files for it).")
            if on and name == cd.LIVE_LOOK and not cd.build_has(cd.LIVE_MARK, self._run_dir):
                raise cd.DeskError(cd.NEEDS_BUILD)
            chosen = cd.toggle_addon(self._settings["addons"] or [], name, bool(on))
            # always in the folder's order: the package's archives are numbered in the order they are asked for
            self._settings["addons"] = cd.clean_addons(chosen, available)[0]
            self._save()
        return self._do(action)

    def set_patch(self, file, on):
        return self._do(lambda: cd.set_patch(file, bool(on), os.path.join(self._run_dir, "GeneralsXPatch"),
                                              running=self._running))

    def set_hud(self, what, value):
        return self._do(lambda: cd.set_hud(self._user_dir, what, value, running=self._running))

    def set_rings(self, on):
        return self._do(lambda: cd.set_rings(self._user_dir, bool(on), running=self._running))

    def set_zoom(self, height):
        return self._do(lambda: cd.set_zoom_height(self._user_dir, height, running=self._running))

    def set_recorder(self, on):
        def action():
            self._settings["recorder"] = bool(on)
            self._save()
        return self._do(action)

    def _graphics_state(self):
        g = cd.graphics_settings(self._user_dir, self._modes)
        return dict(g, display_mode=self._settings.get("display_mode", cd.DISPLAY_MODES[0]),
                    cool_card={"on": bool(self._settings.get("cool_card")) and self._cool.found(), "found": self._cool.found()},
                    max_fps=cd.fps_cap(self._settings.get("max_fps")), max_fps_choices=list(cd.MAX_FPS),
                    display_modes=list(cd.DISPLAY_MODES), fullscreen_ok=cd.fullscreen_ok(g["size"], self._modes))

    def set_graphics(self, what, value):
        return self._do(lambda: cd.set_graphics(self._user_dir, what, value, running=self._running,
                                                 modes=self._modes))

    def set_display_mode(self, mode):
        def action():
            if not isinstance(mode, str) or mode not in cd.DISPLAY_MODES:
                raise cd.DeskError("That is not a window choice.")
            if self._running():
                raise cd.DeskError(cd.CLOSE_FIRST)
            self._settings["display_mode"] = mode
            self._save()
        return self._do(action)

    def set_cool_card(self, on):
        """Hold the graphics card back while the game runs. The first time Windows asks the user for permission."""
        def action():
            if self._running():
                raise cd.DeskError(cd.CLOSE_FIRST)
            if not self._cool_lock.acquire(blocking=False):
                return                                      # the question is still on the screen
            try:
                if on and not self._cool.found():
                    raise cd.DeskError(NO_CARD)
                if on and not self._cool.ready():
                    self._cool.setup()
                self._settings["cool_card"] = bool(on)
                self._save()
            finally:
                self._cool_lock.release()
        return self._do(action)

    def set_max_fps(self, cap):
        def action():
            if type(cap) is not int or cap not in cd.MAX_FPS:
                raise cd.DeskError("That is not a Max FPS choice.")
            if self._running():
                raise cd.DeskError(cd.CLOSE_FIRST)
            self._settings["max_fps"] = cap
            self._save()
        return self._do(action)

    def set_option(self, what, value):
        return self._do(lambda: cd.set_option(self._user_dir, what, value, running=self._running))

    def set_hotkeys(self, what, value):
        return self._do(lambda: cd.set_hotkeys(self._user_dir, what, value, running=self._running))

    # ---- the Keys page: the user's own keys (tools/chaos_desk_keys.py). `edits` are the page's unsaved changes.

    def _my_keys(self):
        return ck.clean_store(self._settings.get("keys"))

    def _keep_keys(self, store):
        self._settings["keys"] = store
        self._save()

    def _menus(self):
        """(the picked mod's button menus, who holds each file) for the build buttons, kept until an archive changes."""
        patches, path = os.path.join(self._run_dir, "GeneralsXPatch"), self._mod_path()
        with self._menus_lock:
            mark = cm.mark(path, self._game_dir, patches)
            if self._menus_kept[0] != mark:
                data = cm.menus(path, self._menus_dir, self._game_dir, patches)
                self._menus_kept = (mark, data, cm.holders(path, self._game_dir, patches) if data else {})
            return self._menus_kept[1:]

    def try_key(self, edits, action, key, mods):
        """What stands in the way of one key the user pressed; nothing is written."""
        try:
            return ck.try_key(self._user_dir, self._my_keys(), edits, action, key, mods)
        except cd.DeskError as e:
            return {"error": str(e)}

    def save_keys(self, edits):
        def action():
            letters = isinstance(edits, dict) and edits.get("buttons")
            known = set(self._menus()[0].get("buttons", {})) if letters else None
            self._keep_keys(ck.save(self._user_dir, self._my_keys(), edits, self._run_dir, self._running, known))
        return self._do(action)

    def use_my_keys(self, on):
        return self._do(lambda: self._keep_keys(ck.switch(self._user_dir, self._my_keys(), bool(on), self._run_dir,
                                                          self._running)))

    def key_menus(self):
        """The build buttons of the picked mod: {"mod", "menus", "buttons": {id: {"name", "now", "was"}}}. Not part of
        the state: the page asks when the Keys page is open."""
        try:
            data = self._menus()[0]
            letters = ck.button_letters(data, self._user_dir, self._my_keys())
        except cd.DeskError:
            data, letters = {}, {}
        return {"mod": self._settings["mod"], "menus": data.get("menus", []),
                "buttons": {b: {"name": i["name"], "now": letters[b][0], "was": letters[b][1]}
                            for b, i in data.get("buttons", {}).items()} if data else {}}

    def fix_letters(self, letters, menu=None):
        """{button: a free letter} for every button that has no key because another one of its menu has it. `letters`:
        {button: letter or ""} as the page shows them; `menu`: one menu, or None for all."""
        data = self._menus()[0]
        if not data or not isinstance(letters, dict):
            return {}
        known = {b: str(x) for b, x in letters.items() if b in data["buttons"]}
        return cm.fix(data, known, ck.bare_letters(self._user_dir, self._my_keys()), menu)

    def button_picture(self, button, large=False):
        """One build button's picture as a data URI, "" when it has none."""
        import base64
        data, files = self._menus()
        try:
            png = cm.button_picture(data["buttons"][button]["image"], data, files)
        except Exception:                           # noqa: BLE001 - a picture we cannot read is no picture
            return ""
        return "data:image/png;base64," + base64.b64encode(png).decode("ascii") if png else ""

    def set_strikes(self, what, value):
        return self._do(lambda: cd.set_strikes(self._user_dir, what, value, running=self._running))

    def set_names(self, what, value):
        return self._do(lambda: cd.set_names(self._user_dir, what, value, running=self._running))

    def _paths(self):
        """For the rows that take a file or a folder: the path to show under each, "" for none. The place the user
        picked when Field Desk knows it; for a picture set before it kept that, the game's own copy."""
        user = self._user_dir or ""
        own = os.path.join(user, cd.HUD_PICTURE) if user else ""
        picture = ""
        if own and os.path.isfile(own):
            picture = self._settings.get("picture_file") or own
        girls = ""
        if user and cd.girls_state(user)["have"]:
            girls = self._settings.get("girls_folder") or os.path.join(user, "Textures")
        return {"picture": picture, "girls": girls, "font": self._font_state()["folder"]}

    def _font_state(self):
        """The font the game is told to use, and the font files of the folder the user last looked in."""
        file = cd.font_file(self._user_dir)
        folder = self._settings.get("font_folder") or (os.path.dirname(file) if file else "")
        return {"file": file, "name": os.path.basename(file), "folder": folder, "fonts": cd.list_fonts(folder)}

    def set_girls(self, on):
        return self._do(lambda: cd.set_girls(self._user_dir, bool(on), running=self._running))

    def set_girl_news(self, on):
        return self._do(lambda: cd.set_girl_news(self._user_dir, bool(on), running=self._running))

    def set_girl_tips(self, on):
        return self._do(lambda: cd.set_girl_tips(self._user_dir, bool(on), running=self._running))

    def set_girl_reminders(self, on):
        return self._do(lambda: cd.set_girl_reminders(self._user_dir, bool(on), running=self._running))

    def set_girl_comfort(self, on):
        return self._do(lambda: cd.set_girl_comfort(self._user_dir, bool(on), running=self._running))

    def set_girl_place(self, place):
        return self._do(lambda: cd.set_girl_place(self._user_dir, place, running=self._running))

    def set_ring_look(self, look):
        return self._do(lambda: cd.set_ring_look(self._user_dir, look, running=self._running))

    def set_guard(self, mode):
        return self._do(lambda: cd.set_guard(self._user_dir, mode, running=self._running))

    def set_escort(self, on):
        return self._do(lambda: cd.set_escort(self._user_dir, bool(on), running=self._running))

    def set_unit_line(self, part, value):
        return self._do(lambda: cd.set_unit_line(self._user_dir, part, value, running=self._running))

    def set_map_counts(self, on):
        return self._do(lambda: cd.set_map_counts(self._user_dir, bool(on), running=self._running))

    def set_news_feed(self, on):
        return self._do(lambda: cd.set_news_feed(self._user_dir, bool(on), running=self._running))

    def set_unit_stances(self, on):
        return self._do(lambda: cd.set_unit_stances(self._user_dir, bool(on), running=self._running))

    def set_capture_bar(self, on):
        return self._do(lambda: cd.set_capture_bar(self._user_dir, bool(on), running=self._running))

    def set_rally_remove(self, on):
        return self._do(lambda: cd.set_rally_remove(self._user_dir, bool(on), running=self._running))

    def set_online_play(self, on):
        return self._do(lambda: cd.set_online_play(self._user_dir, bool(on), running=self._running))

    def set_scene_skip(self, on):
        return self._do(lambda: cd.set_scene_skip(self._user_dir, bool(on), running=self._running))

    def set_groups_all_fire(self, on):
        return self._do(lambda: cd.set_groups_all_fire(self._user_dir, bool(on), running=self._running))

    def set_fair_eyes(self, on):
        return self._do(lambda: cd.set_fair_eyes(self._user_dir, bool(on), running=self._running))

    def set_rebuild_lost(self, on):
        return self._do(lambda: cd.set_rebuild_lost(self._user_dir, bool(on), running=self._running))

    def set_order_queue(self, on):
        return self._do(lambda: cd.set_order_queue(self._user_dir, bool(on), running=self._running))

    def set_shift_build(self, on):
        return self._do(lambda: cd.set_shift_build(self._user_dir, bool(on), running=self._running))

    def set_rally_all(self, on):
        return self._do(lambda: cd.set_rally_all(self._user_dir, bool(on), running=self._running))

    def set_rally_inside(self, on):
        return self._do(lambda: cd.set_rally_inside(self._user_dir, bool(on), running=self._running))

    def set_repeat_build(self, on):
        return self._do(lambda: cd.set_repeat_build(self._user_dir, bool(on), running=self._running))

    def set_promotion_speed(self, speed):
        return self._do(lambda: cd.set_promotion_speed(self._user_dir, speed, running=self._running))

    def set_auto_save(self, minutes):
        return self._do(lambda: cd.set_auto_save(self._user_dir, minutes, running=self._running))

    def set_quick_save(self, on):
        return self._do(lambda: cd.set_quick_save(self._user_dir, bool(on), running=self._running))

    def set_subtitles(self, on):
        return self._do(lambda: cd.set_subtitles(self._user_dir, bool(on), running=self._running))

    def set_subtitle_box(self, on):
        return self._do(lambda: cd.set_subtitle_box(self._user_dir, bool(on), running=self._running))

    def set_subtitles_eva(self, on):
        return self._do(lambda: cd.set_subtitles_eva(self._user_dir, bool(on), running=self._running))

    def set_aim_circles(self, on):
        return self._do(lambda: cd.set_aim_circles(self._user_dir, bool(on), running=self._running))

    def set_tooltip_card(self, on):
        return self._do(lambda: cd.set_tooltip_card(self._user_dir, bool(on), running=self._running))

    def set_build_tabs(self, look):
        return self._do(lambda: cd.set_build_tabs(self._user_dir, look, running=self._running))

    def set_selection_box(self, look):
        return self._do(lambda: cd.set_selection_box(self._user_dir, look, running=self._running))

    def set_card_size(self, size):
        return self._do(lambda: cd.set_card_size(self._user_dir, size, running=self._running))

    def set_tooltip_girl(self, on):
        return self._do(lambda: cd.set_tooltip_girl(self._user_dir, bool(on), running=self._running))

    def set_battle_look(self, key, value):
        value = int(value) if isinstance(value, float) and value.is_integer() else value
        return self._do(lambda: cd.set_battle_look(self._user_dir, key, value, running=self._running))

    def set_all_battle_looks(self, on):
        return self._do(lambda: cd.set_all_battle_looks(self._user_dir, bool(on), running=self._running))

    def set_first_person(self, key, value):
        value = int(value) if isinstance(value, (bool, float)) and value == int(value) else value
        return self._do(lambda: cd.set_first_person(self._user_dir, key, value, running=self._running))

    def reset_first_person(self):
        return self._do(lambda: cd.reset_first_person(self._user_dir, self._run_dir, running=self._running))

    def set_supply_warn(self, on):
        return self._do(lambda: cd.set_supply_warn(self._user_dir, bool(on), running=self._running))

    def set_salvage(self, on):
        return self._do(lambda: cd.set_salvage(self._user_dir, bool(on), running=self._running))

    def set_steps(self, steps):
        return self._do(lambda: cd.set_steps(self._run_dir, steps, running=self._running))

    def set_girl_voices(self, on):
        return self._do(lambda: cd.set_girl_voices(self._user_dir, bool(on), running=self._running))

    def choose_girls_folder(self):
        """Take the faction girls' pictures from a folder the user picks."""
        def action():
            if self._running():
                raise cd.DeskError(cd.CLOSE_FIRST)        # before the dialog, not after it
            folder = self._folder_picker()
            if not folder:
                return
            out = cd.import_girls(self._user_dir, folder, running=self._running)

            def count(n, word):
                return f"{n} {word}" + ("" if n == 1 else "s")
            note = count(len(out["copied"]), "picture") + " taken"
            if out["skipped"]:
                names = [name for name, why in out["skipped"]]
                note += (", " + count(len(names), "file") + " left out: " + ", ".join(names[:5])
                         + (" and more" if len(names) > 5 else ""))
            self._girls_note = note
            if out["copied"]:
                self._settings["girls_folder"] = folder
                self._save()
        return self._do(action)

    def _ask_folder(self):
        import webview
        picked = self._window.create_file_dialog(webview.FOLDER_DIALOG) if self._window else None
        return picked[0] if picked else None

    def choose_font_folder(self):
        def action():
            folder = self._folder_picker()
            if folder and os.path.isdir(folder):
                self._settings["font_folder"] = folder
                self._save()
        return self._do(action)

    def set_font(self, name):
        """One of the listed font files by its name, or "" for the game's own fonts."""
        def action():
            if not name:
                return cd.set_font(self._user_dir, "", running=self._running)
            font = self._font_state()
            if name not in font["fonts"]:
                raise cd.DeskError(f"{name} is not a font file of that folder.")
            cd.set_font(self._user_dir, os.path.join(font["folder"], name), running=self._running)
        return self._do(action)

    def _ask_picture(self):
        """The file the user picks in the window's own dialog, or None."""
        import webview
        picked = self._window.create_file_dialog(
            webview.OPEN_DIALOG, allow_multiple=False,
            file_types=("Pictures (*.png;*.jpg;*.jpeg;*.webp;*.bmp;*.gif)",)) if self._window else None
        return picked[0] if picked else None

    def _side_pictures(self):
        """{side: {"on", "path"}}: which sides have a picture of their own, and where the user took it from."""
        kept = self._settings.get("side_picture_files") or {}
        return {side: {"on": on, "path": (kept.get(side) or os.path.join(self._user_dir, cd.SIDE_PICTURE.format(side)))
                       if on else ""} for side, on in cd.side_pictures(self._user_dir).items()}

    def _keep_picture_file(self, side, source):
        if side is None:
            self._settings["picture_file"] = source
        else:
            files = dict(self._settings.get("side_picture_files") or {})
            files.pop(side, None)
            self._settings["side_picture_files"] = dict(files, **({side: source} if source else {}))
        self._save()

    def set_logo_look(self, look):
        return self._do(lambda: cd.set_logo_look(self._user_dir, look, running=self._running))

    def set_general_look(self, look):
        return self._do(lambda: cd.set_general_look(self._user_dir, look, running=self._running))

    def set_medal_look(self, look):
        return self._do(lambda: cd.set_medal_look(self._user_dir, look, running=self._running))

    def set_portrait_look(self, look):
        return self._do(lambda: cd.set_portrait_look(self._user_dir, look, running=self._running, source_dir=self._portrait_dir))

    def set_both_generals(self, on):
        return self._do(lambda: cd.set_both_generals(self._user_dir, bool(on), running=self._running))

    def set_honor_look(self, look):
        return self._do(lambda: cd.set_honor_look(self._user_dir, look, running=self._running))

    def set_picture_logo(self, place):
        return self._do(lambda: cd.set_picture_logo(self._user_dir, place, running=self._running))

    def choose_picture(self, side=None):
        """The picture for every side, or the one shown only while playing `side`."""
        def action():
            if self._running():                     # before the dialog: no point picking a file that will be refused
                raise cd.DeskError(cd.CLOSE_FIRST)
            source = self._picker()
            if source:
                cd.set_picture(self._user_dir, source, running=self._running, side=side)
                self._keep_picture_file(side, source)
        return self._do(action)

    def remove_picture(self, side=None):
        def action():
            cd.clear_picture(self._user_dir, running=self._running, side=side)
            self._keep_picture_file(side, None)
        return self._do(action)

    def apply(self):
        """Build the package with the chosen add-ons; with nothing changed, build it again (a new add-on build)."""
        if not self._gate.acquire(blocking=False):
            return self._state()
        try:
            if self._busy or self._settings["mod"] != vm.MOD_NAME:
                return self._state()
            if self._running():
                self._message = cd.CLOSE_FIRST
                return self._state()
            chosen = list(self._settings["addons"] or [])
            self._busy, self._message = True, ""
            with self._lock:
                self._log = []
                self._progress = {"what": "Starting", "done": 0, "total": None}
            self._settings["applying"] = chosen      # stays in the file if the window is closed half way
            self._save()
        finally:
            self._gate.release()

        def log(line):
            with self._lock:
                self._log.append(str(line))

        def step(what, done, total):
            with self._lock:
                self._progress = {"what": what, "done": done, "total": total}

        def work():
            try:
                done = cd.apply_addons(chosen, mod_dir=os.path.join(self._mods_dir, vm.MOD_NAME), log=log,
                                       running=self._running, builder=self._builder, progress=step)
                with self._lock:
                    total = (self._progress or {}).get("total")
                step("Checking the result", total, total)
                self._settings["applied"], self._settings["applying"] = done, None
                self._save()
                try:
                    for line in self._warn(os.path.join(self._mods_dir, vm.MOD_NAME)):
                        log(line)
                except Exception as e:
                    log(f"(the after-build checks did not run: {e})")
                log("Done.")
            except cd.DeskError as e:
                self._message = str(e)
                log("Stopped: " + str(e))
            except Exception as e:      # a bug must not leave the page busy for ever
                self._message = f"Apply stopped on an error: {e}"
                log("Stopped: " + repr(e))
            finally:
                self._busy = False
                with self._lock:
                    self._progress = None

        if self._threaded:
            threading.Thread(target=work, daemon=True).start()
        else:
            work()
        return self._state()

    def play(self):
        def action():
            if not self._gate.acquire(blocking=False):
                return
            try:
                start()
            finally:
                self._gate.release()

        def start():
            if self._running():
                raise cd.DeskError("The game is already running.")
            if self._settings["mod"] == vm.MOD_NAME and self._settings.get("applying") is not None:
                raise cd.DeskError(UNFINISHED)
            if self._settings["mod"] == vm.MOD_NAME and cd.pending(self._settings):
                raise cd.DeskError(NOT_BUILT)
            mode = self._settings.get("display_mode", cd.DISPLAY_MODES[0])
            if mode == "fullscreen" and not cd.fullscreen_ok(
                    cd.graphics_settings(self._user_dir, self._modes)["size"], self._modes):
                raise cd.DeskError(cd.BAD_FULLSCREEN)
            mine = self._my_keys()
            if ck.count(mine):                          # another launcher may have written the key files since
                ck.ensure(self._user_dir, mine, self._run_dir)
            cd.keep_engine_fixes(self._user_dir)
            recorder = bool(self._settings.get("recorder", True))
            if recorder:
                cd.keep_log(self._user_dir)             # the last session's diary, before the game replaces its log
            cmd = cd.play_command(self._mod_path(), self._run_dir, self._game_dir, recorder=recorder,
                                  display_mode=mode, max_fps=self._settings.get("max_fps"))
            cmd["env"].update(cd.dxvk_env(self._user_dir, os.path.dirname(self._settings_path)))
            try:
                game = self._start(cmd["args"], cwd=cmd["cwd"], env={**os.environ, **cmd["env"]})
            except OSError as e:
                raise cd.DeskError(f"The game did not start: {e}") from e
            if self._settings.get("cool_card"):
                try:
                    self._cool.start()                      # it lets go of the card by itself when the game is over
                except cd.DeskError as e:
                    self._message = str(e)
            cd.note_play(self._settings["mod"], self._plays_path)      # for the Saves page: which mod a save is from
            self._step_aside(game)
        return self._do(action)

    def _step_aside(self, game):
        """The game started: hide the window and bring it back when the game is over. A window that cannot hide
        closes, as it always did."""
        window = self._window
        if window is None:
            return
        try:
            window.hide()
        except Exception:
            window.destroy()
            return

        def running():
            # our own process costs nothing to ask; the task list only once it has ended (it may have handed over)
            if game is not None and getattr(game, "poll", None) and game.poll() is None:
                return True
            return self._running()

        def watch():
            seen = False
            try:
                seen = cd.wait_for_game_over(running, sleep=self._sleep)
            except Exception:
                pass                                  # whatever went wrong, the user gets the launcher back
            if seen:                                  # a game that never came up is not a session
                cd.note_play_end(self._plays_path)    # for the play time on the Library page
            self._come_back(window)

        if self._threaded:
            threading.Thread(target=watch, daemon=True).start()
        else:
            watch()

    @staticmethod

    def _come_back(window):
        try:
            window.show()
        except Exception:
            try:
                window.destroy()                      # a window that will not show: end, so the shortcut opens a new one
            except Exception:
                pass
            return
        for more in (window.restore, lambda: window.evaluate_js("window.fieldDeskRefresh && window.fieldDeskRefresh()")):
            try:
                more()
            except Exception:
                pass

    def restart(self):
        """Close this Field Desk and open a new one, which reads its code and the settings again: the page's Restart
        button. The new one asks this window to close (main, --restart)."""
        def action():
            try:
                self._start(restart_command(), cwd=os.path.dirname(os.path.dirname(os.path.dirname(UI))))
            except OSError as e:
                raise cd.DeskError(f"Field Desk could not start again: {e}") from e
        return self._do(action)

    def open_settings(self):
        def action():
            if not os.path.isfile(self._official):
                raise cd.DeskError("Vanguard's own launcher is not installed here.")
            try:
                self._start([self._official], cwd=os.path.dirname(self._official))
            except OSError as e:
                raise cd.DeskError(f"Vanguard's launcher did not start: {e}") from e
        return self._do(action)

    def choose_guides_folder(self):
        """Pick the folder that holds the mission notes (one folder per campaign set inside it)."""
        def action():
            folder = self._folder_picker()
            if folder and os.path.isdir(folder):
                self._settings["guides_dir"] = folder
                self._save()
        return self._do(action)

    def open_guide(self, name):
        """Open the mission note of one map (a plain folder name of Maps): in Obsidian when the PC has it."""
        def action():
            note = ""
            if cd.map_folder(self._user_dir, name):
                note = cd.map_guide(name, cd.map_guides(self._settings.get("guides_dir")))[0]
            if not note or not os.path.isfile(note):
                raise cd.DeskError("That map has no note.")
            self._opener(cd.guide_link(note, bool(self._obsidian())))
        return self._do(action)

    def open_map(self, name):
        """Open one map's folder (a plain folder name of Maps, nothing else)."""
        def action():
            folder = cd.map_folder(self._user_dir, name)
            if not folder:
                raise cd.DeskError("That folder is not there.")
            self._opener(folder)
        return self._do(action)

    def set_map_done(self, name, on):
        """Tick or untick one mission as beaten (a plain folder name of Maps)."""
        def action():
            if not cd.map_folder(self._user_dir, name):
                raise cd.DeskError("That folder is not there.")
            cd.set_done(name, on, self._done_path)
        return self._do(action)

    def set_news_tick(self, ident, state, note=""):
        """What's new: the user's word on one thing ("good", "problem" with a note, "" = not tried)."""
        return self._do(lambda: cd.set_news_tick(ident, state, note, self._news_path))

    def note_use(self, kind, name):
        """What you use: count one change, page, search or find. The page does not wait for it and gets no answer."""
        cd.note_use(kind, name, self._usage_path)

    def backup(self):
        """Copy the saves and the settings files into a new dated folder beside the game's user folder."""
        def action():
            made = cd.backup_user(self._user_dir)
            self._backup_note = f"{made['files']} files copied to {os.path.basename(made['folder'])}"
        return self._do(action)

    def problem_report(self):
        """Pack the diary, the crash note, the settings, BUILD.txt and the newest save into one zip, then show it."""
        def action():
            made = cd.problem_report(self._user_dir, self._run_dir, self._settings_path)
            self._report_note = f"{os.path.basename(made['file'])}, {made['files']} files, {max(1, round(made['bytes'] / 1024))} KB"
            if self._opener:
                self._opener(os.path.dirname(made["file"]))
        return self._do(action)

    def report_to_claude(self, words):
        """Pack a report with the user's words, then let one read-only Claude run read it. The answer comes later:
        the page asks for the state until "claude" is done or failed."""
        def action():
            if self._claude["state"] == "busy":
                raise cd.DeskError("Claude is still reading the last report.")
            case = cd.claude_case(self._user_dir, self._run_dir, words, self._settings_path)
            folder, name = case["folder"], os.path.basename(case["folder"])
            self._claude = {"state": "busy", "answer": "", "note": name, "folder": folder}

            def work():
                try:
                    got = self._claude_ask(folder, words)
                    cost = f", about ${got['cost']:.2f} of your Claude plan" if got.get("cost") else ""
                    self._claude = {"state": "done", "answer": got["answer"], "note": name + cost, "folder": folder}
                except cd.DeskError as e:
                    self._claude = {"state": "failed", "answer": str(e), "note": name, "folder": folder}
                except Exception as e:               # noqa: BLE001 - the page must get an end, whatever went wrong
                    self._claude = {"state": "failed", "answer": f"Claude could not be asked: {e}", "note": name, "folder": folder}
            self._claude_start(work)
        return self._do(action)

    def remove_shots(self, names):
        """Several screenshots to the Recycle Bin."""
        return self._do(lambda: cd.remove_shots(self._user_dir, names, self._recycler))

    def remove_shot(self, name):
        """Move one screenshot to the Recycle Bin (it can be put back from there)."""
        return self._do(lambda: cd.remove_shot(self._user_dir, name, self._recycler))

    def open_shot(self, name):
        """Open one screenshot in the PC's own picture viewer (a plain file name of Screenshots, nothing else)."""
        def action():
            file = cd.shot_file(self._user_dir, name)
            if not file:
                raise cd.DeskError("That picture is not there.")
            self._opener(file)
        return self._do(action)

    def storage(self):
        """What the game's folders and our picture cache hold on disk, largest first (read only; asked for by the
        Disk space section, not part of every state)."""
        try:
            return cd.storage(self._user_dir, self._pictures_dir)
        except Exception:                             # noqa: BLE001 - a page question must not raise
            return []

    def _shown_folder(self, kind):
        """The folder behind a row that shows a path (the page names the row, never the path): the folder itself, or
        the one the row's picture is in. "" when the row shows none."""
        if kind in ("girls", "font"):
            return self._paths()[kind]
        if kind == "notes":
            return self._settings.get("guides_dir") or ""
        file = (self._paths()["picture"] if kind == "picture"
                else (self._side_pictures().get(kind[len("picture-"):]) or {}).get("path", ""))
        return os.path.dirname(file) if file else ""

    def open_folder(self, kind):
        def action():
            shown = isinstance(kind, str) and (kind in ("girls", "font", "notes", "picture") or kind.startswith("picture-"))
            folder = (self._shown_folder(kind) if shown
                      else self._mod_path() if kind == "mod" else os.path.join(self._user_dir, cd.SAVE_DIR) if kind == "saves"
                      else os.path.join(self._user_dir, cd.SHOTS_DIR) if kind == "shots"
                      else os.path.join(self._user_dir, cd.REPLAY_DIRS[1]) if kind == "replays"
                      else cd.backups_dir(self._user_dir) if kind == "backups" and self._user_dir
                      else self._claude["folder"] if kind == "claude"
                      else os.path.join(os.path.dirname(self._mods_dir), "Maps"))
            if not folder or not os.path.isdir(folder):
                raise cd.DeskError("That folder is not there.")
            self._opener(folder)
        return self._do(action)


ONE_NAME = "Local\\FieldDesk.OneWindow"
_one = []                                              # the mark of the first copy, held while this program lives


class _Windows:
    """The few Windows calls first_copy needs (tests hand in their own)."""

    def __init__(self):
        import ctypes
        from ctypes import wintypes
        self._k = ctypes.WinDLL("kernel32", use_last_error=True)
        self._u = ctypes.WinDLL("user32", use_last_error=True)
        self._err = ctypes.get_last_error
        self._k.CreateMutexW.restype = wintypes.HANDLE
        self._k.CreateMutexW.argtypes = (ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR)
        self._u.FindWindowExW.restype = wintypes.HWND
        self._u.FindWindowExW.argtypes = (wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR)
        self._u.GetClassNameW.argtypes = (wintypes.HWND, wintypes.LPWSTR, ctypes.c_int)
        for f in (self._u.IsWindowVisible, self._u.IsIconic, self._u.SetForegroundWindow):
            f.argtypes = (wintypes.HWND,)
        self._u.ShowWindow.argtypes = (wintypes.HWND, ctypes.c_int)
        self._u.PostMessageW.argtypes = (wintypes.HWND, ctypes.c_uint, wintypes.WPARAM, wintypes.LPARAM)

    def mark(self, name):
        """(handle, it was there already)"""
        handle = self._k.CreateMutexW(None, False, name)
        return handle, self._err() == 183              # ERROR_ALREADY_EXISTS

    def find(self, title):
        """Field Desk's own window. The title alone is not enough: the Windows taskbar keeps hidden windows with the
        same title, often ahead of ours, and a folder can have that name too. Ours is a WinForms one (pywebview)."""
        import ctypes
        window, kind = None, ctypes.create_unicode_buffer(256)
        for _ in range(100):                           # windows open and close meanwhile: never look forever
            window = self._u.FindWindowExW(None, window, None, title)
            if not window:
                break
            self._u.GetClassNameW(window, kind, len(kind))
            if kind.value.startswith("WindowsForms10.Window."):
                return window
        return None

    def close(self, window):
        self._u.PostMessageW(window, 0x0010, 0, 0)     # WM_CLOSE: as a click on the window's own close button

    def visible(self, window):
        return bool(self._u.IsWindowVisible(window))

    def small(self, window):
        return bool(self._u.IsIconic(window))

    def show(self, window, how):
        self._u.ShowWindow(window, how)

    def front(self, window):
        self._u.SetForegroundWindow(window)


def first_copy(name=ONE_NAME, title=cd.APP_NAME, windows=None, running=cd.game_running, sleep=time.sleep, waits=20):
    """True when this is the only Field Desk. With another one open this brings that window to the front and answers
    False. A window hidden because the game runs is left hidden (it returns by itself); hidden with no game running,
    it is shown. The other copy may still be opening its window (two starts at once): that is waited for. Whatever
    fails answers True: a second window is better than none."""
    try:
        w = windows or _Windows()
        handle, there = w.mark(name)
        if not there:
            _one.append(handle)
            return True
        other = w.find(title)
        for _ in range(waits):                         # two starts in the same second: the first has no window yet
            if other:
                break
            sleep(0.5)
            other = w.find(title)
        if not other:
            return True                                # the mark without a window for ten seconds: a copy that hangs
        if w.visible(other):
            if w.small(other):
                w.show(other, 9)                       # SW_RESTORE
            w.front(other)
        elif not running():
            w.show(other, 5)                           # SW_SHOW
            w.front(other)
        return False
    except Exception:                                  # noqa: BLE001
        return True


def restart_command(executable=None, app=None):
    """How to start the Field Desk that takes this one's place: the same Python without a console window, told to
    close the one that is open first."""
    executable = executable or sys.executable
    windowless = os.path.join(os.path.dirname(executable), "pythonw.exe")
    return [windowless if os.path.isfile(windowless) else executable, "-I", app or os.path.abspath(__file__), "--restart"]


def close_other(title=cd.APP_NAME, name=ONE_NAME, windows=None, sleep=time.sleep, waits=40):
    """Ask the Field Desk that is open to close, wait until its window is gone, and take the one-window mark. True
    when none is left. Whatever fails answers True: the new window opens anyway."""
    try:
        w = windows or _Windows()
        other = w.find(title)
        if other:
            w.close(other)
            for _ in range(waits):
                sleep(0.25)
                if not w.find(title):
                    break
            else:
                return False                           # it did not close (a question box is open, or it hangs)
        _one.append(w.mark(name)[0])                   # ours from here on, also while the old one still winds down
        return True
    except Exception:                                  # noqa: BLE001
        return True


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--restart" in argv:
        if cd.game_running() or not close_other():     # hidden for a game, or it would not close: leave it be
            return
    elif not first_copy():
        return
    import webview
    api = Api()
    try:
        cd.refresh_girl_voices(api._user_dir)
    except cd.DeskError:                    # a file that cannot be read or written must not stop the window
        pass
    api._window = webview.create_window(cd.APP_NAME, url=UI, js_api=api, width=1300, height=900,
                                        min_size=(900, 620), background_color="#12161c")
    webview.start()


if __name__ == "__main__":
    main()
