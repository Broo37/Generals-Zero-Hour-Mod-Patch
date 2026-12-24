"""The Live look of Cameo Names (2026-12-24 vanguard live names): the list our Generals Vanguard build reads, the
badge sheet it draws from, and an archive without name sheets."""
import io
import os
import tempfile
import unittest

from PIL import Image

from tests.ini_blocks import blocks, fields
from tests.paths import CHAOS_GIB, GAME_DIR, HAVE_CHAOS, HAVE_CTRL_BAR_PRO, HAVE_VANGUARD_HD, VANGUARD_HD_GIB
from tools import bigfile
from tools import cameo_names as cn
from tools import tip_font

CHAOS_DIR = os.path.dirname(CHAOS_GIB)


def parse_like_the_game(text):
    """gxnames::parseList (GXButtonNamesCore.h) in Python: {tag: {lower-case key: 7 fields}}; a later row wins."""
    out = {"B": {}, "T": {}, "U": {}}
    for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if not line or line.startswith("#"):
            continue
        f = [x.strip() for x in line.split("\t")]
        if len(f) < 2 or f[0] not in out or not f[1]:
            continue
        f = (f + [""] * 9)[:9]
        out[f[0]][f[1].lower()] = tuple(f[2:3] + [x.lower() for x in f[3:8]] + [f[8] == "1"])
    return out


def near(a, b, by=8):
    """True when two colours differ by at most `by` in every channel (scaled-down edges ring a little)."""
    return all(abs(x - y) <= by for x, y in zip(a, b))


def images(ini):
    """{MappedImage name: its fields} of a MappedImage INI text."""
    return {name: dict(fields(lines)) for name, lines in blocks(ini, "MappedImage").items()}


class BadgeTests(unittest.TestCase):
    def test_kind_badge(self):
        im = cn.live_kind_badge("Vehicle")
        self.assertEqual((im.mode, im.size), ("RGBA", (36, 36)))                  # 18 px on a 120 x 96 picture, twice
        self.assertEqual(im.getpixel((0, 0))[3], 0)                               # rounded corner
        self.assertEqual(im.getpixel((18, 2)), (0, 0, 0, 150))                    # the dark box
        self.assertTrue(any(p[:3] == (255, 255, 255) and p[3] == 255 for p in im.getdata()))   # the white icon

    def test_power_badge_is_yellow_with_a_dark_icon(self):
        im = cn.live_kind_badge("Building", power=True)
        self.assertEqual(im.size, (36, 36))
        self.assertEqual(im.getpixel((18, 2)), cn.POWERED_BADGE + (255,))
        self.assertTrue(any(p == cn.ON_TILE + (255,) for p in im.getdata()))

    def test_no_icon_no_badge(self):
        self.assertIsNone(cn.live_kind_badge("Other"))
        self.assertIsNone(cn.live_kind_badge(""))

    def test_hit_badge_sizes(self):
        self.assertEqual(cn.live_hit_badge(("now", "later")).size, (40, 72))      # 20 x 36, twice
        self.assertEqual(cn.live_hit_badge(None, ("now", "off")).size, (40, 72))
        self.assertEqual(cn.live_hit_badge(("off", "now"), ("later", "now")).size, (72, 72))
        self.assertEqual(cn.live_hit_badge(("off", "now"), ("off", "off")).size, (40, 72))
        self.assertIsNone(cn.live_hit_badge(None, None))
        self.assertIsNone(cn.live_hit_badge(None, ("off", "off")))

    def test_hit_badge_tiles(self):
        im = cn.live_hit_badge(("now", "off"))
        self.assertTrue(near(im.getpixel((20, 6)), cn.AIR + (255,)))              # filled air tile, top
        self.assertEqual(im.getpixel((20, 37)), (0, 0, 0, 150))                   # no tile under an "off" ground icon
        self.assertTrue(any(p == cn.DIM + (255,) for p in im.crop((4, 36, 36, 68)).getdata()))
        later = cn.live_hit_badge(("later", "now"))
        self.assertTrue(abs(later.getpixel((9, 18))[3] - 150) <= 12)              # outlined: the box shows through
        self.assertTrue(near(later.getpixel((20, 38)), cn.GROUND + (255,)))

    def test_same_drawing_as_the_painted_badge(self):
        # the block cut from a painted picture, scaled up, is the live badge (smooth edges differ a little)
        base = Image.new("RGBA", cn.CELL, (0, 0, 0, 0))
        painted = cn.attack_badge(base, ("now", "later"), ("later", "now")).crop((1, 1, 37, 37)).resize((72, 72))
        live = cn.live_hit_badge(("now", "later"), ("later", "now"))
        for xy in ((16, 16), (52, 16), (16, 50), (52, 50)):                       # inside each tile
            a, b = painted.getpixel(xy), live.getpixel(xy)
            self.assertTrue((a[3] > 200) == (b[3] > 200), (xy, a, b))

    def test_badge_name(self):
        self.assertEqual(cn.live_badge_name("now", "later", "", ""), "GXBadge_hit_now_later_x_x")
        self.assertEqual(cn.live_badge_name("", "", "now", ""), "GXBadge_hit_x_x_now_x")

    def test_sheet(self):
        hits = {("now", "later", "", ""), ("", "", "now", "later"), ("off", "now", "", "now")}
        tga, ini = cn.badge_sheet(hits)
        im = Image.open(io.BytesIO(tga))
        self.assertEqual(im.mode, "RGBA")
        self.assertEqual(tga[16:18], bytes([32, 8]))                              # 32 bits, 8 of alpha
        self.assertEqual(im.width, cn.LIVE_SHEET_W)
        self.assertEqual(im.height & (im.height - 1), 0)                          # a power of two
        got = images(ini)
        self.assertEqual(set(got), {f"GXBadge_kind_{k.lower()}{p}" for k in cn.LIVE_KINDS for p in ("", "_power")}
                         | {cn.live_badge_name(*h) for h in hits})
        boxes = []
        for name, d in got.items():
            self.assertEqual((d["Texture"], d["TextureWidth"], d["TextureHeight"]),
                             ("GXBadges.tga", str(im.width), str(im.height)))
            c = {k: int(v) for k, v in (kv.split(":") for kv in d["Coords"].split())}
            self.assertTrue(0 <= c["Left"] < c["Right"] <= im.width and 0 <= c["Top"] < c["Bottom"] <= im.height)
            boxes.append((c["Left"], c["Top"], c["Right"], c["Bottom"]))
            self.assertGreater(im.crop(boxes[-1]).getextrema()[3][1], 0, name)        # something drawn in it
        for i, a in enumerate(boxes):                                             # no two overlap
            for b in boxes[i + 1:]:
                self.assertTrue(a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1], (a, b))


class RowTests(unittest.TestCase):
    def test_row(self):
        self.assertEqual(cn._live_row("B", "Cmd", "Overlord", "Vehicle", ("later", "now"), ("off", "now"), True),
                         "B\tCmd\tOverlord\tVehicle\tlater\tnow\t\tnow\t1\t")
        self.assertEqual(cn._live_row("B", "Cmd", ""), "B\tCmd\t\t\t\t\t\t\t\t")
        # no icon: no kind, and no yellow badge to show either
        self.assertEqual(cn._live_row("T", "Obj", "Supply Pile", "Other", None, None, True), "T\tObj\tSupply Pile\t\t\t\t\t\t\t")
        self.assertEqual(cn._live_row("T", "Obj", "Bunker", "Building", None, None, False).split("\t")[8], "")

    def test_row_refuses_a_tab_or_line_break(self):
        for bad in ("Over\tlord", "Over\nlord", "Over\rlord"):
            with self.assertRaises(cn.LiveNameMismatch):
                cn._live_row("B", "Cmd", bad)

    def test_list_text(self):
        rows = [("B", "Cmd", "Overlord", "Vehicle", "later", "now", "", "", ""), ("U", "Up", "Chain Guns", "Upgrade", "", "", "", "", "")]
        text = cn.names_list(rows)
        self.assertTrue(text.endswith("\n"))
        self.assertNotIn("\r", text)
        got = parse_like_the_game(text)
        self.assertEqual(got["B"], {"cmd": ("Overlord", "vehicle", "later", "now", "", "", False)})
        self.assertEqual(got["U"], {"up": ("Chain Guns", "upgrade", "", "", "", "", False)})


@unittest.skipUnless(HAVE_CHAOS and HAVE_CTRL_BAR_PRO, "Chaos archive or its Ctrl Bar Pro add-on not installed")
class LiveBuildTests(unittest.TestCase):
    BUTTONS = "Data\\INI\\CommandButton.ini"
    STR = "Data\\Generals.str"

    @classmethod
    def setUpClass(cls):
        import build_cameo_names
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = os.path.join(cls.tmp.name, "live", "!!ChaosCameoNamesLive.gib")
        cls.entries, cls.skipped, cls.redraws, cls.left = build_cameo_names.build(CHAOS_DIR, GAME_DIR, cls.out, "live")
        cls.tactical_out = os.path.join(cls.tmp.name, "tactical", "!!ChaosCameoNamesTactical.gib")
        build_cameo_names.build(CHAOS_DIR, GAME_DIR, cls.tactical_out, "tactical")
        cls.names = [e[0] for e in bigfile.read_entries(cls.out)]
        cls.text = bigfile.read_file(cls.out, cn.LIVE_LIST).decode("utf-8")
        cls.rows = parse_like_the_game(cls.text)
        cls.badges = {n.lower() for n in images(bigfile.read_file(cls.out, cn.LIVE_BADGES_INI).decode("latin-1"))}

        def buttons(path):
            return {b["name"]: dict(fields(b["lines"])) for b in
                    cn.parse_ini([bigfile.read_file(path, cls.BUTTONS).decode("latin-1")])["CommandButton"].values()}
        cls.ours, cls.tactical = buttons(cls.out), buttons(cls.tactical_out)
        cls.chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_files(self):
        hd = [cn.HD_INI] if HAVE_VANGUARD_HD else []
        self.assertEqual(sorted(self.names), sorted([cn.LIVE_LIST, cn.LIVE_BADGES_TGA, cn.LIVE_BADGES_INI, cn.LIVE_ART_TGA,
                                                     cn.LIVE_ART_INI, self.STR, self.BUTTONS] + hd))
        self.assertEqual((self.redraws, self.left), ([], []))
        self.assertLess(os.path.getsize(self.out), 8_000_000)                     # the Tactical archive is 75 MB

    def test_tooltip_box_and_font_come_with_it(self):
        folder = os.path.dirname(self.out)
        self.assertEqual(sorted(os.listdir(folder)), sorted(["!!ChaosCameoNamesLive.gib", tip_font.ARCHIVE, tip_font.FONT_FILE]))

    def test_every_field_is_clean(self):
        for line in self.text.split("\n"):
            if line and not line.startswith("#"):
                self.assertEqual(line.count("\t"), 9, line)
                self.assertNotIn("\r", line)

    def test_every_shown_button_has_its_name(self):
        self.assertGreater(len(self.entries), 1500)
        for e in self.entries:
            row = self.rows["B"][e.button.lower()]
            self.assertEqual(row[0], e.name, e.button)
            self.assertEqual(row[1], e.kind.lower() if e.kind in cn.LIVE_KINDS else "", e.button)
            self.assertEqual(row[2:4], tuple(e.hit or ("", "")), e.button)

    def test_skipped_buttons_draw_no_name(self):
        self.assertTrue(self.skipped)
        for e in self.skipped:
            self.assertEqual(self.rows["B"][e.button.lower()][0], "", e.button)
        self.assertEqual(len(self.rows["B"]), len(self.entries) + len(self.skipped))

    def test_built_units_have_their_own_name(self):
        # a build queue slot, a passenger and a garrison slot show a unit, not a button: the unit's name
        built = sorted(cn.built_objects(self.chaos))
        self.assertGreater(len(built), 500)
        for obj in built:
            name = cn._object_name(self.chaos, obj)
            if name:
                self.assertEqual(self.rows["T"][obj][0], name, obj)
        overlord = self.rows["T"]["chinatankoverlord"]
        self.assertEqual(overlord[:2], ("Overlord", "vehicle"))

    def test_power_numbers(self):
        # the user's pick D, 2026-12-24: a building's badge shows the power it uses or gives
        import re as _re
        OB = self.chaos.ini["Object"]
        self.assertEqual(cn._live_row("B", "Cmd", "Reactor", "Building", energy=5).split("\t")[9], "+5")
        self.assertEqual(cn._live_row("B", "Cmd", "Turret", "Building", energy=-4).split("\t")[9], "-4")
        self.assertEqual(cn._live_row("B", "Cmd", "Odd", "", energy=-4).split("\t")[9], "")     # no badge, no number
        self.assertEqual(cn.energy(self.chaos, "AmericaPowerPlant"), int(cn._first(OB, "americapowerplant", "EnergyProduction")))
        self.assertGreater(cn.energy(self.chaos, "AmericaPowerPlant"), 0)
        self.assertLess(cn.energy(self.chaos, "AmericaPatriotBattery"), 0)
        self.assertEqual(cn.energy(self.chaos, "AmericaTankCrusader"), 0)
        self.assertEqual(cn.energy(self.chaos, "NoSuchObject"), 0)
        self.assertEqual(cn.button_energy(self.chaos, "Command_ConstructAmericaPowerPlant"),
                         cn.energy(self.chaos, "AmericaPowerPlant"))
        self.assertEqual(cn.button_energy(self.chaos, "Command_Stop"), 0)
        text = bigfile.read_file(self.out, cn.LIVE_LIST).decode("utf-8")
        numbers = [l.split("\t") for l in text.splitlines() if l[:1] in "BT" and l.split("\t")[9]]
        self.assertGreater(len(numbers), 100)
        for f in numbers:
            self.assertRegex(f[9], r"^[+-][1-9]\d*$", f[1])
            self.assertTrue(f[3], f[1])
        row = next(f for f in numbers if f[0] == "B" and f[1] == "Command_ConstructAmericaPowerPlant")
        self.assertEqual(row[9], "%+d" % cn.energy(self.chaos, "AmericaPowerPlant"))

    def test_upgrades(self):
        UP = self.chaos.ini["Upgrade"]
        named = [k for k in UP if cn._clean(self.chaos.strings.get((cn._first(UP, k, "DisplayName") or "").lower(), ""))]
        self.assertGreater(len(named), 100)
        self.assertEqual(set(self.rows["U"]), set(named))
        self.assertTrue(any(r[1] == "upgrade" for r in self.rows["U"].values()))

    def test_every_badge_a_row_asks_for_is_on_the_sheet(self):
        asked = set()
        for tag in ("B", "T"):
            for _name, kind, air, ground, detect, hide, power in self.rows[tag].values():
                if kind:
                    asked.add("gxbadge_kind_" + kind)
                    if power:
                        asked.add("gxbadge_kind_" + kind + "_power")
                if air or ground or detect or hide:
                    asked.add(cn.live_badge_name(air, ground, detect, hide).lower())
        self.assertFalse(asked - self.badges)
        self.assertTrue(any(r[6] for r in self.rows["T"].values()))               # some low-power rows exist
        self.assertGreater(len([b for b in self.badges if b.startswith("gxbadge_hit_")]), 10)

    def test_tooltips_are_tacticals(self):
        self.assertEqual(bigfile.read_file(self.out, self.STR), bigfile.read_file(self.tactical_out, self.STR))
        for name, d in self.ours.items():
            self.assertEqual(d.get("DescriptLabel"), self.tactical[name].get("DescriptLabel"), name)

    def test_only_own_art_buttons_change_their_picture(self):
        plain = {b["name"]: dict(fields(b["lines"])) for b in cn.parse_ini(
            [bigfile.read_file(os.path.join(CHAOS_DIR, "!Shw_ini.gib"), self.BUTTONS).decode("latin-1")])["CommandButton"].values()}
        changed = {n for n, d in self.ours.items() if n in plain and d.get("ButtonImage") != plain[n].get("ButtonImage")}
        self.assertEqual(changed, set(cn.OWN_BUTTON_PICTURES))
        for n in changed:
            self.assertEqual(self.ours[n]["ButtonImage"], cn.OWN_BUTTON_PICTURES[n][1], n)
        self.assertFalse(any((d.get("ButtonImage") or "").startswith("CCN_") for d in self.ours.values()))

    def test_own_art_is_shipped(self):
        art = images(bigfile.read_file(self.out, cn.LIVE_ART_INI).decode("latin-1"))
        used = {p for _s, p in cn.OWN_BUTTON_PICTURES.values() if p in cn.OWN_ART}
        self.assertEqual(set(art), used)
        sheet = Image.open(io.BytesIO(bigfile.read_file(self.out, cn.LIVE_ART_TGA)))
        for name, d in art.items():
            self.assertEqual((d["TextureWidth"], d["TextureHeight"]), (str(sheet.width), str(sheet.height)))
            c = {k: int(v) for k, v in (kv.split(":") for kv in d["Coords"].split())}
            self.assertEqual((c["Right"] - c["Left"], c["Bottom"] - c["Top"]), cn.LIVE_ART_CELL)
            cell = sheet.crop((c["Left"], c["Top"], c["Right"], c["Bottom"])).convert("RGB")
            self.assertGreater(max(hi for _lo, hi in cell.getextrema()), 60, name)    # a picture, not black

    def test_vehicle_crew_keeps_chaos_file(self):
        # the other looks ship a copy of TankCrew.ini for the crew's own named picture; the game names it live here
        self.assertFalse([n for n in self.names if n.lower().endswith("tankcrew.ini")])


class PictureDistanceTests(unittest.TestCase):
    def test_same_picture_upscaled_is_near(self):
        small = Image.effect_noise((60, 48), 40).convert("RGB").resize((60, 48))
        small.paste((200, 30, 30), (10, 10, 40, 30))
        self.assertLess(cn.picture_distance(small, small.resize((240, 192), Image.LANCZOS)), 2)

    def test_a_repaint_is_far(self):
        a = Image.new("RGB", (60, 48), (120, 120, 120))
        b = a.copy()
        b.paste((30, 200, 30), (5, 20, 55, 30))            # a green stripe across it
        self.assertGreater(cn.picture_distance(a, b), cn.HD_SAME)


@unittest.skipUnless(HAVE_CHAOS and HAVE_VANGUARD_HD, "Chaos archive or Vanguard's HD picture archive not installed")
class HdRowsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)
        cls.ini, cls.matched, cls.repainted = cn.hd_rows(cls.chaos, VANGUARD_HD_GIB)
        cls.rows = images(cls.ini)

    def test_counts(self):
        self.assertEqual((len(self.matched), len(self.repainted)), (192, 195))    # looked at, 2026-12-24
        self.assertEqual(sorted(self.rows), sorted(self.matched))
        self.assertIn(f"; {len(self.matched)} of {len(self.matched) + len(self.repainted)} same-name pictures match",
                      self.ini)

    def test_a_repaint_stays_chaos(self):
        # Chaos gave the Troop Crawler a green stripe, the Toxin Tractor green tanks, the Raptor blue stripes
        for name in ("SNTransport", "SUToxinTractor", "SAKingRap_L", "SNHelix"):
            self.assertIn(name, self.repainted)
            self.assertNotIn(name, self.rows)

    def test_a_match_points_at_the_hd_sheet(self):
        hd = {}
        for e in bigfile.read_entries(VANGUARD_HD_GIB):
            if e[0].lower().endswith(".ini") and "mappedimages" in e[0].lower():
                hd.update(images(bigfile.read_file(VANGUARD_HD_GIB, e[0]).decode("latin-1")))
        for name in ("SNNukeLaunch", "SURPG_L", "SSKnifeAttack"):
            self.assertIn(name, self.matched)
            d = self.rows[name]
            self.assertTrue(d["Texture"].lower().startswith("gxcameohd_"))
            self.assertEqual({k: d[k] for k in ("Texture", "TextureWidth", "TextureHeight", "Coords")},
                             {k: hd[name][k] for k in ("Texture", "TextureWidth", "TextureHeight", "Coords")})

    def test_own_names_only(self):
        MI = self.chaos.ini["MappedImage"]
        self.assertTrue(all(n.lower() in MI for n in self.rows))


if __name__ == "__main__":
    unittest.main()
