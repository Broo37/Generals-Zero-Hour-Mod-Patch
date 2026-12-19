"""Contra Cameo Names: the Contra reader and Contra's own tooltip lines (2026-12-03 design)."""
import collections
import os
import re
import tempfile
import unittest

from tests.paths import CONTRA_DIR, GAME_DIR, HAVE_CONTRA, HD_CAMEOS_GIB
from tools import bigfile
from tools import cameo_names as cn
from tools import contra
from tools import tip_font
from tools import tooltip_marks

STR = 'CONTROLBAR:X\n"Text"\nEND\n'
TANK = "Object Tank\n  MaxHealth = 100\nEnd\n"


def _arch(path, files):
    bigfile.write_big(path, {k: v.encode("latin-1") for k, v in files.items()})


class ReaderTests(unittest.TestCase):
    """Archives in the game's order, Default INI first, Data\\INI only (2026-12-03 design, Reader)."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.contra = os.path.join(tmp.name, "Contra")
        self.game = os.path.join(tmp.name, "Game")
        os.makedirs(self.contra)
        os.makedirs(self.game)
        _arch(os.path.join(self.game, "INIZH.big"), {"Data\\INI\\Object\\Tank.ini": TANK})
        _arch(os.path.join(self.contra, "!Str.gib"), {"Data\\Generals.str": STR})

    def reader(self, hd=None):
        return contra.Contra(self.contra, hd, self.game)

    def test_first_archive_by_lower_case_name_wins(self):
        _arch(os.path.join(self.contra, "!A.gib"),
              {"Data\\INI\\CommandButton.ini": "CommandButton X\n  TextLabel = FromA\nEnd\n"})
        _arch(os.path.join(self.contra, "!!b.gib"),
              {"Data\\INI\\CommandButton.ini": "CommandButton X\n  TextLabel = FromB\nEnd\n"})
        r = self.reader()
        self.assertEqual(cn._first(r.ini["CommandButton"], "X", "TextLabel"), "FromB")
        self.assertEqual(r.command_button_ini(), b"CommandButton X\n  TextLabel = FromB\nEnd\n")

    def test_default_parsed_before_main(self):
        _arch(os.path.join(self.contra, "!Ini.gib"),
              {"Data\\INI\\CommandButton.ini": "CommandButton X\n  TextLabel = B\nEnd\n",
               "Data\\INI\\Default\\CommandButton.ini": "CommandButton X\n  TextLabel = A\nEnd\n"})
        self.assertEqual(cn._first(self.reader().ini["CommandButton"], "X", "TextLabel"), "B")

    def test_map_and_language_ini_ignored(self):
        _arch(os.path.join(self.contra, "!!Patch.gib"),
              {"Maps\\GC_X\\map.ini": "Object Tank\n  MaxSimultaneousOfType = 1\nEnd\n",
               "Data\\English\\Language.ini": "Language\n  UnicodeFontName = Arial\nEnd\n"})
        r = self.reader()
        self.assertEqual(cn._first(r.ini["Object"], "Tank", "MaxHealth"), "100")
        self.assertNotIn("Language", r.ini)

    def test_hd_gib_wins_mapped_images(self):
        path = "Data\\INI\\MappedImages\\TextureSize_512\\SAUserInterface512.INI"
        _arch(os.path.join(self.contra, "!!ContraXBeta2_Patch1.gib"),
              {path: "MappedImage SAChinook\n  Coords = Left:1 Top:1 Right:61 Bottom:49\nEnd\n"})
        hd = os.path.join(self.contra, "..", "!!ContraXBeta2_CameosHD.gib")
        _arch(hd, {path: "MappedImage SAChinook\n  Coords = Left:367 Top:393 Right:487 Bottom:489\nEnd\n"})
        self.assertEqual(cn._first(self.reader(hd).ini["MappedImage"], "SAChinook", "Coords"),
                         "Left:367 Top:393 Right:487 Bottom:489")

    def test_ini_archives_order(self):
        for name in ("!ContraXBeta2_INI.gib", "!!ContraXBeta2_Patch1.gib"):
            _arch(os.path.join(self.contra, name), {})
        hd = os.path.join(self.game, "!!ContraXBeta2_CameosHD.gib")
        _arch(hd, {})
        got = [os.path.basename(p) for p in contra.ini_archives(self.contra, hd, self.game)]
        self.assertEqual(got, ["!!ContraXBeta2_CameosHD.gib", "!!ContraXBeta2_Patch1.gib",
                               "!ContraXBeta2_INI.gib", "!Str.gib", "INIZH.big"])

    def test_ini_load_order_default_first(self):
        keys = ["data\\ini\\weapon.ini", "data\\ini\\commandbutton.ini", "data\\ini\\default\\weapon.ini",
                "data\\ini\\default\\commandbutton.ini"]
        self.assertEqual(contra.ini_load_order(keys),
                         ["data\\ini\\default\\commandbutton.ini", "data\\ini\\default\\weapon.ini",
                          "data\\ini\\commandbutton.ini", "data\\ini\\weapon.ini"])


LINES_INI = """
Object Uplink
  MaxHealth = 7000
  BuildTime = 60.0
  EnergyProduction = -4
End
Object Reactor
  MaxHealth = 800
  BuildTime = 10.0
  EnergyProduction = 5
End
Object UplinkA
  MaxHealth = 7000
  BuildTime = 60.0
  EnergyProduction = -4
End
Object UplinkB
  MaxHealth = 7000
  BuildTime = 60.0
  EnergyProduction = -6
End
Object MixedStub
  BuildVariations = UplinkA UplinkB
  BuildTime = 12.0
End
SpecialPower A10
  ReloadTime = 300000 (5:00 min)
End
SpecialPower Frenzy
  ReloadTime = 240000
End
SpecialPower Napalm
  ReloadTime = 180000
End
""" + "".join(f"CommandButton Cmd_{n}\n  Command = {c}\n  {k} = {v}\n  DescriptLabel = CONTROLBAR:Tip{n}\nEnd\n"
              for n, c, k, v in (("A10", "SPECIAL_POWER_FROM_SHORTCUT", "SpecialPower", "A10"),
                                 ("Frenzy", "SPECIAL_POWER", "SpecialPower", "Frenzy"),
                                 ("Napalm", "SPECIAL_POWER", "SpecialPower", "Napalm"),
                                 ("Uplink", "DOZER_CONSTRUCT", "Object", "Uplink"),
                                 ("Reactor", "DOZER_CONSTRUCT", "Object", "Reactor"),
                                 ("Stub", "DOZER_CONSTRUCT", "Object", "MixedStub")))


class OwnLinesTests(unittest.TestCase):
    """Contra's own "Countdown Timer: m:ss" and "Power Required/Supplied: N" get the real number instead of a second
    line (user's pick 2026-12-03, "Correct Contra's line")."""

    def setUp(self):
        self.r = contra.Contra.__new__(contra.Contra)       # Contra's rules on a tiny INI instead of the archives
        self.r.ini, self.r.strings = cn.parse_ini([LINES_INI]), {}
        self.r.corrections = collections.Counter()

    def tips(self, texts):
        """{button: tip text} for buttons Cmd_<name> with {name: Contra text} as their own DescriptLabel text."""
        entries = [cn.Entry("Cmd_" + n, n, "", "Pic", {}, "") for n in texts]
        marked = {f"controlbar:tip{n}".lower(): t for n, t in texts.items()}
        return {b: t for b, (_label, t) in cn.tooltip_texts(self.r, entries, marked).items()}

    def test_countdown_text(self):
        self.assertEqual([contra.countdown_text(ms) for ms in (30000, 59000, 60000, 300000, 600000)],
                         ["0:30", "0:59", "1:00", "5:00", "10:00"])

    def test_wrong_countdown_corrected_no_cooldown_line(self):
        got = self.tips({"A10": "Strong vs. Buildings. \\n\\n Countdown Timer: 5:45"})
        self.assertEqual(got, {"Cmd_A10": "Strong vs. Buildings. \\n\\n Countdown Timer: 5:00"})
        self.assertEqual(self.r.corrections["Countdown Timer"], 1)

    def test_right_countdown_no_tip(self):
        self.assertEqual(self.tips({"A10": "Strong vs. Buildings. \\n\\n Countdown Timer: 5:00"}), {})
        self.assertEqual(self.r.corrections["Countdown Timer"], 0)

    def test_no_countdown_gets_cooldown_line(self):
        self.assertEqual(self.tips({"Napalm": "Burns."}), {"Cmd_Napalm": "Burns.\\nCooldown 3:00"})

    def test_two_countdowns_left_alone(self):
        self.assertEqual(self.tips({"A10": "Countdown Timer: 2:00 \\n Upgraded: Countdown Timer: 1:30"}), {})

    def test_shared_label_corrected_per_button(self):
        self.r.ini = cn.parse_ini([LINES_INI.replace("CONTROLBAR:TipFrenzy", "CONTROLBAR:TipA10")])
        entries = [cn.Entry(b, "N", "", "Pic", {}, "") for b in ("Cmd_A10", "Cmd_Frenzy")]
        got = cn.tooltip_texts(self.r, entries, {"controlbar:tipa10": "Rage. \\n Countdown Timer: 1:00"})
        self.assertEqual({b: t for b, (_l, t) in got.items()},
                         {"Cmd_A10": "Rage. \\n Countdown Timer: 5:00", "Cmd_Frenzy": "Rage. \\n Countdown Timer: 4:00"})

    def test_power_required_corrected_top_line_without_power(self):
        self.assertEqual(self.tips({"Uplink": "Uplink. \\n\\n Power Required: 8"}),
                         {"Cmd_Uplink": "Uplink. \\n\\n Power Required: 4\\n HP 7000 \xb7 Build 60s"})
        self.assertEqual(self.r.corrections["Power"], 1)

    def test_power_supplied_corrected(self):
        self.assertEqual(self.tips({"Reactor": "Plant. \\n Power Supplied: 3"}),
                         {"Cmd_Reactor": "Plant. \\n Power Supplied: 5\\n HP 800 \xb7 Build 10s"})

    def test_lowercase_power_supplied_corrected(self):     # Contra's Super Power Plant: "Power supplied: 60"
        self.assertEqual(self.tips({"Reactor": "Plant. \\n Power supplied: 3"}),
                         {"Cmd_Reactor": "Plant. \\n Power supplied: 5\\n HP 800 \xb7 Build 10s"})

    def test_lowercase_countdown_corrected(self):
        self.assertEqual(self.tips({"A10": "Strike. \\n Countdown timer: 5:45"}),
                         {"Cmd_A10": "Strike. \\n Countdown timer: 5:00"})

    def test_power_word_and_sign_must_agree(self):
        self.assertEqual(self.tips({"Reactor": "Plant. \\n Power Required: 5"}),
                         {"Cmd_Reactor": "Plant. \\n Power Required: 5\\n HP 800 \xb7 Build 10s"})
        self.assertEqual(self.r.corrections["Power"], 0)

    def test_stub_power_disagreement_keeps_contra_line(self):
        self.assertEqual(self.tips({"Stub": "Stub. \\n Power Required: 9"}),
                         {"Cmd_Stub": "Stub. \\n Power Required: 9\\n HP 7000 \xb7 Build 12s"})

    def test_no_contra_power_line_keeps_power_in_top_line(self):        # Chaos's rule where Contra says nothing
        self.assertEqual(self.tips({"Uplink": "Uplink."}), {"Cmd_Uplink": "Uplink.\\nHP 7000 \xb7 Power -4 \xb7 Build 60s"})


class OutputNameTests(unittest.TestCase):
    def test_output_names_sort_before_patch1(self):
        # the game keeps the first archive's copy by lower-case name: our CommandButton.ini must beat Patch 1's
        import build_contra_cameo_names as bcc
        for path in bcc.OUTS.values():
            name = os.path.basename(path).lower()
            self.assertLess(name, "!!contraxbeta2_patch1.gib")
            self.assertLess(name, "!!contraxbeta2_cameoshd.gib")

    def test_control_bar_pro_path(self):
        # 2026-12-04 contra tip font: the tooltip box comes from Contra's Control Bar Pro next to --contra, and the
        # Tactical archive holding our copy sorts before it, so ours is the copy the game keeps
        import build_contra_cameo_names as bcc
        want = r"X:\ZH\GLM\Contra\Addons\Control Bar Pro\10.0.2 Beta 2 Patch 1\!!ContraXBeta2_ControlBarPro.gib"
        self.assertEqual(bcc.ctrl_bar_pro_path(r"X:\ZH\GLM\Contra\10.0.2 Beta 2 Patch 1"), want)
        self.assertEqual(bcc.ctrl_bar_pro_path("X:\\ZH\\GLM\\Contra\\10.0.2 Beta 2 Patch 1\\"), want)
        self.assertLess(os.path.basename(bcc.OUTS["tactical"]).lower(), "!!contraxbeta2_controlbarpro.gib")


@unittest.skipUnless(HAVE_CONTRA, "Contra X Beta 2 Patch 1 + HD Cameos not installed")
class ContraInstalledTests(unittest.TestCase):
    """The installed Contra X 10.0.2 Beta 2 Patch 1: stops when Contra changes what the add-on relies on."""

    @classmethod
    def setUpClass(cls):
        cls.contra = contra.Contra(CONTRA_DIR, HD_CAMEOS_GIB, GAME_DIR)

    def test_shared_pictures_named(self):    # 2026-12-19 shared pictures design: same name, icons differ -> name only
        _entries, skipped = cn.collect(self.contra)
        redraws, left = cn.collect_redraws(self.contra, skipped)
        by_pic = {r.picture.lower(): r for r in redraws}
        self.assertEqual(by_pic["saaidecore_l"][1:3], ("AIDE Defense Core", ""))     # building + vehicle
        self.assertEqual(by_pic["salittlebird_l"][1:3], ("Little Bird", ""))
        self.assertEqual((len(redraws), len(left)), (1026, 63))     # was (961, 128): 65 named, all same-name pictures

    def test_challenge_map_ini_not_read(self):           # Maps\GC_NukeGeneral\map.ini makes it a one-line stub
        self.assertGreater(len(cn._fields(self.contra.ini["CommandSet"]["nuke_chinadozercommandset"]["lines"])), 1)
        self.assertTrue(cn._first(self.contra.ini["Object"], "Boss_ChinaNuclearMissileLauncher", "EnergyProduction")
                        .startswith("-10"))

    def test_hd_picture_is_120_by_96(self):
        md = dict(cn._fields(self.contra.ini["MappedImage"]["sachinook"]["lines"]))
        self.assertEqual(self.contra.picture(md).size, (120, 96))

    def test_contra_text(self):
        self.assertIn("Countdown Timer: 5:45", self.contra.strings["controlbar:tooltipa10strike"])

    def test_upgrade_reach_on_contra(self):              # 2026-12-17 affects line design (survey: 89 buttons, 5 none)
        from tools import affects
        r = affects.upgrade_reach(self.contra)
        line = lambda b: affects.affects_line(r[b.lower()])
        self.assertEqual(len(r), 89)
        self.assertEqual(sum(1 for v in r.values() if not v), 5)
        self.assertEqual(line("Command_UpgradeAmericaSupplyLines"), "Affects: Chinook, Supply Drop Zone, Vorta")
        self.assertEqual(line("SupW_Command_UpgradeAmericaCompositeArmor"), "Affects: Crusader, Tomahawk")
        self.assertEqual(line("Tank_Command_UpgradeChinaNationalism"), "Affects: 3 vehicles, 2 soldiers")
        # 2026-12-17 final review (user: "Leave them out"): Command Truck / Factory only hand out the science
        self.assertEqual(line("Command_UpgradeGLARecycling"), "Affects: Karkadann")
        self.assertEqual(line("Command_UpgradeGLAAnthraxBeta"), "Affects: Temple, Toxin Tractor")

    def test_stealth_levels_on_contra(self):             # 2026-12-06 stealth + seats design
        for obj, want in (("AirF_AmericaInfantryColonelBurton", ("off", "now")),   # detector: mines + traps only
                          ("AirF_AmericaStrategyCenter", ("later", "off")), ("AirF_AmericaJetF35", ("off", "now")),
                          ("AirF_AmericaVehicleChinook", None),
                          ("Slth_GLAInfantryRebel", ("off", "now"))):   # UseRiderStealth, no starting rider: its own
                                                                       # InnateStealth (final review 2026-12-06)
            self.assertEqual(cn.stealth_levels(self.contra, obj), want, obj)

    def test_capacity_on_contra(self):                   # 2026-12-06 stealth + seats design
        for obj, want in (("AirF_AmericaVehicleChinook", {"Seats": "8"}), ("AirF_AmericaVehicleAPC", {"Seats": "4"}),
                          ("AirF_AmericaInfantryColonelBurton", {"Max": "1"}), ("AirF_AmericaFireBase", {})):
            self.assertEqual(cn.capacity(self.contra, obj), want, obj)
        self.assertRegex(self.contra.game_data("MaxTunnelCapacity"), r"^\d+$")

    def test_low_power_on_contra(self):                   # 2026-12-16 low-power design (80 buttons, 38 names)
        for obj, want in (("Infa_ChinaPropagandaCenter", True), ("Boss_ChinaGattlingCannon", True),
                          ("Boss_ChinaParticleCannonUplink_GC_Limit_Hard", True),     # a build stub
                          ("SupW_AmericaFireBase", False)):
            self.assertIs(cn.low_power(self.contra, obj), want, obj)

    def test_select_all_entries(self):
        got = {e.button: e for e in cn.collect(self.contra)[0]}
        aurora, powers = got["AirF_SelectAurorasFromShortcut"], got["AirF_SelectSpecialPowersFromShortcut"]
        self.assertEqual(aurora.kind, "Aircraft")
        self.assertIsNotNone(aurora.hit)
        self.assertEqual((powers.name, powers.kind, powers.hit), ("Special Powers", "", None))
        self.assertEqual(got["GLA_SelectAlshainFromShortcut"].kind, "Infantry")      # a starting unit (final review)

    @classmethod
    def _tips(cls):
        """({button: tip text}, entries, corrections) of the real Contra, computed once."""
        if not hasattr(cls, "_tips_cache"):
            cls.contra.corrections = collections.Counter()
            entries = cn.collect(cls.contra)[0]
            marked = tooltip_marks.build_files(cls.contra.generals_str(), inline_ok=True)[0][tooltip_marks.STR_NAME]
            tips = {b: t for b, (_l, t) in
                    cn.tooltip_texts(cls.contra, entries, cn.str_entries(marked.decode("latin-1"))).items()}
            cls._tips_cache = tips, entries, collections.Counter(cls.contra.corrections)
        return cls._tips_cache

    def test_no_line_said_twice(self):
        # the user's pick: Contra's own power / countdown line is corrected, never repeated by ours (any case:
        # Contra writes "Power supplied: 60" on the Super Power Plant)
        tips, _e, _c = self._tips()
        twice = [b for b, t in tips.items()
                 if (re.search(r"(?i)power (required|supplied):", t) and re.search(r"\bPower [+-]\d", t))
                 or (re.search(r"(?i)countdown timer:", t) and "Cooldown " in t)]
        self.assertEqual(twice, [])

    def test_real_corrections(self):
        tips, entries, corrections = self._tips()
        a10 = tips["Command_A10ThunderboltMissileStrikeFromShortcut"]
        self.assertIn("Countdown Timer: 5:00", a10)
        self.assertNotIn("Cooldown", a10)
        CB = self.contra.ini["CommandButton"]
        cannon = next(e.button for e in entries
                      if cn._first(CB, e.button, "Object") == "Boss_AmericaParticleCannonUplink"
                      and cn._first(CB, e.button, "Command") == "DOZER_CONSTRUCT")
        after = tips[cannon].split("Power Required: 4\\n", 1)
        self.assertEqual(len(after), 2, tips[cannon])
        self.assertIn("HP ", after[1])
        self.assertNotIn("Power ", after[1])
        self.assertIn("HP ", tips["AirF_SelectAurorasFromShortcut"])
        self.assertEqual(corrections["Countdown Timer"], 14)     # 2026-12-03 probe

    def test_build_classic(self):
        import build_contra_cameo_names as bcc
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "classic.gib")
            bcc.build(CONTRA_DIR, HD_CAMEOS_GIB, GAME_DIR, out, "classic")
            names = {n for n, _o, _s in bigfile.read_entries(out)}
            images = bigfile.read_file(out, cn.IMAGES_INI).decode("latin-1")
            buttons = bigfile.read_file(out, "Data\\INI\\CommandButton.ini").decode("latin-1")
            self.assertEqual(os.listdir(tmp), ["classic.gib"])          # no tooltip font: Tactical's alone
        self.assertNotIn(tip_font.WND_NAME, names)
        self.assertTrue({"Data\\INI\\CommandButton.ini", "Data\\Generals.str", cn.IMAGES_INI, cn.REDRAW_INI} <= names)
        self.assertGreaterEqual(sum(1 for n in names if n.startswith("Art\\Textures\\")), 15)
        self.assertIn("Contra Cameo Names", images.splitlines()[0])
        defined = {m.lower() for m in re.findall(r"^MappedImage\s+(\S+)", images, re.M)}
        used = {m.lower() for m in re.findall(r"^\s*ButtonImage\s*=\s*(CCN_\S+)", buttons, re.M)}
        self.assertTrue(used)
        self.assertEqual(used - defined, set())

    def test_tactical_needs_control_bar_pro(self):
        # without Contra's Control Bar Pro the build stops before it writes anything (no stock box shipped)
        import build_contra_cameo_names as bcc
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "tactical.gib")
            with self.assertRaises(FileNotFoundError):
                bcc.build(CONTRA_DIR, HD_CAMEOS_GIB, GAME_DIR, out, "tactical",
                          ctrl_bar_pro=os.path.join(tmp, "missing.gib"))
            self.assertEqual(os.listdir(tmp), [])

    def test_build_tactical(self):
        # 2026-12-04 contra tip font: Contra's Control Bar Pro tooltip box naming CCN Tip Code, inside the archive,
        # and the font next to it
        import build_contra_cameo_names as bcc
        from fontTools.ttLib import TTFont
        cbp = bcc.ctrl_bar_pro_path(CONTRA_DIR)
        if not os.path.exists(cbp):
            self.skipTest("Contra's Control Bar Pro add-on not installed")
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "tactical.gib")
            bcc.build(CONTRA_DIR, HD_CAMEOS_GIB, GAME_DIR, out, "tactical")
            self.assertEqual(sorted(os.listdir(tmp)), [tip_font.CODE_FILE, "tactical.gib"])
            box = bigfile.read_file(out, tip_font.WND_NAME).decode("latin-1")
            text = bigfile.read_file(out, "Data\\Generals.str").decode("latin-1")
            font = TTFont(os.path.join(tmp, tip_font.CODE_FILE))
            font.ensureDecompiled()
        self.assertEqual(box, tip_font.popup_wnd(bigfile.read_file(cbp, tip_font.WND_NAME).decode("latin-1"),
                                                 tip_font.CODE_FAMILY))
        boxes = [w for w in box.split("WINDOWTYPE = ")[1:] if w.startswith("STATICTEXT")]
        self.assertEqual(len(boxes), 3)
        for b in boxes:
            self.assertEqual(re.findall(r'HEADERTEMPLATE = "([^"]*)";', b), ["[NONE]"])
            self.assertEqual(re.findall(r"FONT = ([^;]*);", b), ['NAME: "CCN Tip Code", SIZE: 14, BOLD: 0'])
        cmap = font.getBestCmap()
        self.assertEqual(sorted({c for c in text if ord(c) >= 0x20 and ord(c) not in cmap}), [])
        self.assertIn("\xac HP ", text)
        self.assertNotIn("+ STRONG vs.", text)
        self.assertNotIn("- WEAK vs.", text)
        # our own lines (a field icon, the upgrade arrow, or a soldiers line) fit the box: the game wraps at 672 px
        words = "".join(ch for key, (ch, _cp) in tip_font.ICONS.items() if key not in ("strong", "weak"))
        checked = 0
        for label, tip in cn.str_entries(text).items():
            if not label.startswith("ccn_tip:"):
                continue
            for line in tip.split("\\n"):
                if any(ch in line for ch in words) or line.strip().startswith("Inside:"):
                    checked += 1
                    self.assertLessEqual(tip_font.text_px(font, line), tip_font.BOX_PX - 10, (label, line))
        self.assertGreater(checked, 900)


if __name__ == "__main__":
    unittest.main()
