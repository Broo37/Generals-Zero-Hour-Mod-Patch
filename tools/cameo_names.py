"""Chaos Cameo Names: button pictures with the button's name (bottom) and, for build buttons, General's Powers,
superweapons and paid upgrades, an icon (top right). Three looks: paint (Modern), paint_classic, paint_tactical.

Every listed button (a selected unit's or building's command bar, the General's Powers screen, and the power
shortcut strip at the screen edge) gets a new
120 x 96 picture in our own sheets (CCN_Cameos_NN.tga), named in our own
MappedImage file, and Chaos's CommandButton.ini is copied with only those buttons' ButtonImage values changed.
See docs/superpowers/specs/2026-11-20-cameo-names-design.md.

Since 2026-11-28 the pictures shown outside the command bar (the selected unit's portrait and upgrade pictures, build
queues, units in a transport or bunker) are named too: zz_CCN_Redraw.ini defines Chaos's own picture names again,
pointing at named cells on our sheets, only where every use agrees on one name and icon
(docs/superpowers/specs/2026-11-28-cameo-names-panel-design.md). Chaos's files are still never written.
"""
import collections
import functools
import io
import math
import os
import re
import struct

from PIL import Image, ImageDraw, ImageFont

from tools import bigfile, tooltip_marks

CELL = (120, 96)          # twice the usual 60 x 48 button picture
TEXT = 0.15               # name font size, share of the picture height ("smallest" in preview 3)
ICON = 0.13               # icon size, share of the picture height
SHEET = 1024
PITCH = (CELL[0] + 2, CELL[1] + 2)   # 2 px gap so filtering never bleeds a neighbour in
COLS, ROWS = SHEET // PITCH[0], SHEET // PITCH[1]
PER_SHEET = COLS * ROWS   # 8 x 10 = 80
FONT = r"C:\Windows\Fonts\ARIALNB.TTF"   # Arial Narrow Bold
BUILD = ("UNIT_BUILD", "DOZER_CONSTRUCT")
KINDS = (("STRUCTURE", "Building"), ("INFANTRY", "Infantry"), ("AIRCRAFT", "Aircraft"), ("VEHICLE", "Vehicle"))
BUILD_KINDS = tuple(label for _w, label in KINDS) + ("Other",)
UPGRADES = ("PLAYER_UPGRADE", "OBJECT_UPGRADE")

# ---------------------------------------------------------------- painting

# our own simple icon shapes on a 0..1 square
_PLANE = [(.5, .02), (.56, .18), (.57, .38), (.96, .62), (.96, .71), (.57, .59), (.56, .80), (.72, .91), (.72, .98),
          (.5, .93), (.28, .98), (.28, .91), (.44, .80), (.43, .59), (.04, .71), (.04, .62), (.43, .38), (.44, .18)]
_HOUSE = [(.08, .96), (.08, .46), (.5, .08), (.92, .46), (.92, .96)]
_SOLDIER = [(.16, .40), (.84, .40), (.76, .70), (.66, .70), (.68, .98), (.53, .98), (.5, .76), (.47, .98), (.32, .98),
            (.34, .70), (.24, .70)]
_STAR = [(.5 + .5 * math.cos(math.radians(-90 + 36 * i)) * (1 if i % 2 == 0 else .42),
          .54 + .5 * math.sin(math.radians(-90 + 36 * i)) * (1 if i % 2 == 0 else .42)) for i in range(10)]
_BOLT = [(.62, 0), (.16, .58), (.46, .58), (.32, 1), (.84, .38), (.54, .38), (.72, 0)]
_ARROW = [(.5, .02), (.95, .5), (.68, .5), (.68, .98), (.32, .98), (.32, .5), (.05, .5)]


def icon_mask(kind, size):
    """White-on-black mask of the kind icon, drawn 4x and scaled down for smooth edges; None for other kinds."""
    s = size * 4
    im = Image.new("L", (s, s), 0)
    d = ImageDraw.Draw(im)

    def P(pts):
        return [(x * s, y * s) for x, y in pts]

    if kind == "Aircraft":
        d.polygon(P(_PLANE), fill=255)
    elif kind == "Building":
        d.polygon(P(_HOUSE), fill=255)
        d.rectangle(P([(.40, .62), (.60, .96)]), fill=0)                          # door
    elif kind == "Infantry":
        d.ellipse(P([(.33, .02), (.67, .34)]), fill=255)                         # head
        d.polygon(P(_SOLDIER), fill=255)
    elif kind == "Vehicle":
        d.rounded_rectangle(P([(.04, .64), (.96, .90)]), radius=.12 * s, fill=255)  # tracks
        for x in (.18, .34, .50, .66, .82):
            d.ellipse(P([(x - .06, .71), (x + .06, .83)]), fill=0)               # wheels
        d.polygon(P([(.12, .62), (.88, .62), (.80, .48), (.20, .48)]), fill=255)  # hull
        d.rounded_rectangle(P([(.32, .28), (.62, .50)]), radius=.06 * s, fill=255)  # turret
        d.rectangle(P([(.60, .34), (.98, .41)]), fill=255)                       # barrel
    elif kind == "General":                      # star: General's Power (promotion screen, side strip)
        d.polygon(P(_STAR), fill=255)
    elif kind == "Superweapon":                  # lightning bolt (user's pick over crosshair, 2026-11-27)
        d.polygon(P(_BOLT), fill=255)
    elif kind == "Upgrade":                      # up arrow: paid upgrade
        d.polygon(P(_ARROW), fill=255)
    else:
        return None
    return im.resize((size, size), Image.LANCZOS)


def _two_lines(name):
    words = name.split()
    if len(words) < 2:
        return [name]
    i = min(range(1, len(words)), key=lambda k: abs(len(" ".join(words[:k])) - len(" ".join(words[k:]))))
    return [" ".join(words[:i]), " ".join(words[i:])]


def fit(draw, name, width, target):
    """(font, lines): one line unless that needs a font under 80% of target, then two balanced lines."""
    for lines, low in (([name], round(target * .8)), (_two_lines(name), max(5, target // 2))):
        for s in range(target, low - 1, -1):
            f = ImageFont.truetype(FONT, s)
            if all(draw.textlength(line, font=f) <= width for line in lines):
                return f, lines
    return ImageFont.truetype(FONT, max(5, target // 2)), _two_lines(name)


def _badge(base, kind):
    """The kind icon, white on a dark rounded badge, top right of an RGBA CELL picture (unchanged if no icon)."""
    w, h = CELL
    mask = icon_mask(kind, round(h * ICON))
    if not mask:
        return base
    pad = max(2, round(h * .03))
    bw = mask.width + 2 * pad
    over = Image.new("RGBA", CELL, (0, 0, 0, 0))
    ImageDraw.Draw(over).rounded_rectangle((w - bw - 1, 1, w - 1, bw + 1), radius=pad * 1.5, fill=(0, 0, 0, 150))
    base = Image.alpha_composite(base, over)
    base.paste(Image.new("RGBA", mask.size, (255, 255, 255, 255)), (w - bw - 1 + pad, 1 + pad), mask)
    return base


# "what it can hit" badge, top left (2026-11-29, user's pick "sky over ground"): a jet tile over a tank tile; filled =
# can hit now, outlined = later (upgrade, rider, passengers), dim = no. The veterancy chevron is top right.
AIR, GROUND, ON_TILE, DIM = (94, 200, 255), (242, 169, 59), (10, 10, 12), (86, 86, 92)
ATTACK_BOX = (1, 1, 20, 36)                # left, top, right, bottom of the dark rounded box
_TILE, _TILES = 15, ((3, 3), (3, 19))      # tile size; air tile and ground tile top left corners


def attack_badge(base, hit):
    """The can-hit badge on an RGBA CELL picture for hit = (air, ground), each "now", "later" or "off"; base unchanged
    when hit is None."""
    if not hit:
        return base
    over = Image.new("RGBA", CELL, (0, 0, 0, 0))
    ImageDraw.Draw(over).rounded_rectangle(ATTACK_BOX, radius=4.5, fill=(0, 0, 0, 150))
    base = Image.alpha_composite(base, over)
    for (x, y), level, colour, kind in zip(_TILES, hit, (AIR, GROUND), ("Aircraft", "Vehicle")):
        if level != "off":
            s = 4 * _TILE                          # drawn 4x, scaled down for smooth edges
            layer = Image.new("RGBA", (s, s), (0, 0, 0, 0))
            d = ImageDraw.Draw(layer)
            if level == "now":
                d.rounded_rectangle((0, 0, s - 1, s - 1), radius=10, fill=colour + (255,))
            else:
                d.rounded_rectangle((2, 2, s - 3, s - 3), radius=10, outline=colour + (255,), width=5)
            base.alpha_composite(layer.resize((_TILE, _TILE), Image.LANCZOS), (x, y))
        mask = icon_mask(kind, 11)
        tint = ON_TILE if level == "now" else colour if level == "later" else DIM
        base.paste(Image.new("RGBA", mask.size, tint + (255,)), (x + 2, y + 2), mask)
    return base


def paint(img, name, kind, hit=None):
    """The picture scaled to CELL with the name on a dark bottom strip and the kind icon top right (RGB)."""
    base = img.convert("RGBA").resize(CELL, Image.LANCZOS)
    w, h = CELL
    font, lines = fit(ImageDraw.Draw(base), name, w - 4, round(h * TEXT))
    asc, desc = font.getmetrics()
    lh = asc + desc - round(desc * .5)
    strip = lh * len(lines) + 4
    over = Image.new("RGBA", CELL, (0, 0, 0, 0))
    ImageDraw.Draw(over).rectangle((0, h - strip, w, h), fill=(0, 0, 0, 165))
    base = attack_badge(_badge(Image.alpha_composite(base, over), kind), hit)
    d = ImageDraw.Draw(base)
    y = h - strip + 2
    for line in lines:
        d.text(((w - d.textlength(line, font=font)) / 2, y), line, font=font, fill=(255, 255, 255, 255),
               stroke_width=1, stroke_fill=(0, 0, 0, 255))
        y += lh
    return base.convert("RGB")


# ---------------------------------------------------------------- the Classic look (Tiny5 pixel capitals)

CLASSIC_FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "Tiny5.ttf")   # SIL OFL, fonts/OFL.txt
CLASSIC_PX = 8            # Tiny5's pixel size: capitals 5 px tall, no smoothing
GRID = (60, 48)           # the old cameo grid; drawn at CELL / GRID = 2x
LINE_STEP = 6             # 5 px capitals + 1 px gap
MAX_LINE = 58             # line width incl. its right shadow; centred x0 = (60 - w) // 2 >= 1, so nothing is clipped
BAND_ALPHA = 150
BREAKS = {"COUNTERMEASURES": 7, "FUNDAMENTALIST": 8, "COMMUNICATIONS": 7, "DECONSTRUCTION": 2, "FLAMETHROWER": 5,
          "SHARPSHOOTER": 5}  # syllable break of the words too wide for one line in Tiny5 (index inside the word)
_PAD = 2                  # left margin of the scratch image, so letters with a negative bearing are not cut


@functools.lru_cache(maxsize=None)
def _tiny5():
    return ImageFont.truetype(CLASSIC_FONT, CLASSIC_PX)


def _classic_mask(text):
    im = Image.new("1", (len(text) * CLASSIC_PX * 2 + 2 * _PAD, CLASSIC_PX * 4), 0)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    d.text((_PAD, CLASSIC_PX), text, font=_tiny5(), fill=1)
    return im


@functools.lru_cache(maxsize=None)
def _cap_top():
    return _classic_mask("H").getbbox()[1]


@functools.lru_cache(maxsize=None)
def classic_pixels(text):
    """frozenset of the lit (x, y) grid pixels of text; x = 0 at the pen start, y = 0 at the top of the capitals."""
    im = _classic_mask(text)
    w, h = im.size
    data, top = im.convert("L").tobytes(), _cap_top()
    return frozenset((x - _PAD, y - top) for y in range(h) for x in range(w) if data[y * w + x])


@functools.lru_cache(maxsize=None)
def classic_width(text):
    """Grid columns from the pen start to the last lit column, plus 1 for the right shadow (0 for blank text)."""
    bb = _classic_mask(text).getbbox()
    return bb[2] - _PAD + 1 if bb else 0


def _classic_parts(word):
    """A word as line-breakable parts. A word that fits on a line is never split (user's rule, 2026-11-27); a wider
    one splits after each hyphen, a part still wider at its BREAKS syllable, else (safety net for future names) at
    the longest prefix that fits with a hyphen."""
    if classic_width(word) <= MAX_LINE:
        return [word]
    parts = []
    for p in re.findall(r"[^-]+-?|-", word):
        k = BREAKS.get(p.rstrip("-"))
        parts += [p[:k] + "-", p[k:]] if k and classic_width(p) > MAX_LINE else [p]
    out = []
    for p in parts:
        while classic_width(p) > MAX_LINE:
            k = max(i for i in range(1, len(p)) if classic_width(p[:i] + "-") <= MAX_LINE)
            out.append(p[:k] + "-")
            p = p[k:]
        out.append(p)
    return out


def classic_lines(name):
    """The name in capitals, greedily wrapped into lines no wider than MAX_LINE (parts of one word join directly)."""
    lines = []
    for word in name.upper().split():
        for i, part in enumerate(_classic_parts(word)):
            joined = (lines[-1] + ("" if i else " ") + part) if lines else None
            if joined and classic_width(joined) <= MAX_LINE:
                lines[-1] = joined
            else:
                lines.append(part)
    return lines


def paint_classic(img, name, kind, hit=None):
    """The picture scaled to CELL, the name in Tiny5 capitals with a 1 px right shadow on a dark band along the
    bottom (last line ends on grid row 46), drawn at 2x; the same icon badge as paint() (RGB)."""
    base = img.convert("RGBA").resize(CELL, Image.LANCZOS)
    s = CELL[0] // GRID[0]
    lines = classic_lines(name)
    top = GRID[1] - LINE_STEP * len(lines)
    over = Image.new("RGBA", CELL, (0, 0, 0, 0))
    ImageDraw.Draw(over).rectangle((0, (top - 1) * s, CELL[0], CELL[1]), fill=(0, 0, 0, BAND_ALPHA))
    base = attack_badge(_badge(Image.alpha_composite(base, over), kind), hit)
    white = set()
    for i, line in enumerate(lines):
        x0, y0 = (GRID[0] - classic_width(line)) // 2, top + LINE_STEP * i
        white |= {(x0 + x, y0 + y) for x, y in classic_pixels(line)}
    shadow = {(x + 1, y) for x, y in white} - white
    d = ImageDraw.Draw(base)
    for pts, colour in ((shadow, (0, 0, 0, 255)), (white, (255, 255, 255, 255))):
        for x, y in pts:
            d.rectangle((x * s, y * s, x * s + s - 1, y * s + s - 1), fill=colour)
    return base.convert("RGB")


# ---------------------------------------------------------------- the Tactical look (Rajdhani Bold)

TACTICAL_FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "Rajdhani-Bold.ttf")  # OFL-Rajdhani.txt
TACTICAL_PX = 15          # capitals 10 px tall, as Modern's Arial Narrow Bold at 14 px


@functools.lru_cache(maxsize=None)
def _rajdhani(px):
    return ImageFont.truetype(TACTICAL_FONT, px)


def tactical_fit(name):
    """(pixel size, lines): wrap before shrink. One line at full size if it fits, else Modern's two balanced lines at
    the largest size (TACTICAL_PX down to 8) at which every line fits."""
    width = CELL[0] - 4
    if _rajdhani(TACTICAL_PX).getlength(name) <= width:
        return TACTICAL_PX, [name]
    lines = _two_lines(name)
    for s in range(TACTICAL_PX, 7, -1):
        if all(_rajdhani(s).getlength(line) <= width for line in lines):
            return s, lines
    return 8, lines


def paint_tactical(img, name, kind, hit=None):
    """The picture scaled to CELL with the name in Rajdhani Bold on Modern's dark bottom strip and the kind icon top
    right (RGB)."""
    base = img.convert("RGBA").resize(CELL, Image.LANCZOS)
    w, h = CELL
    size, lines = tactical_fit(name)
    font = _rajdhani(size)
    left, top, right, bottom = font.getbbox("H")
    cap = bottom - top
    step = cap + max(3, round(cap * .45))         # capital height + room for descenders (g, p, y, comma)
    strip = step * len(lines) + 4
    over = Image.new("RGBA", CELL, (0, 0, 0, 0))
    ImageDraw.Draw(over).rectangle((0, h - strip, w, h), fill=(0, 0, 0, 165))
    base = attack_badge(_badge(Image.alpha_composite(base, over), kind), hit)
    d = ImageDraw.Draw(base)
    for i, line in enumerate(lines):
        d.text(((w - font.getlength(line)) / 2, h - strip + 3 + i * step - top), line, font=font,
               fill=(255, 255, 255, 255), stroke_width=1, stroke_fill=(0, 0, 0, 255))
    return base.convert("RGB")


# ---------------------------------------------------------------- sheets and INI text

def sheet_name(i):
    return f"CCN_Cameos_{i:02d}.tga"


def layout(keys):
    """{key: (sheet index, left, top)} in order, PER_SHEET per sheet, cells PITCH apart."""
    out = {}
    for n, k in enumerate(keys):
        s, cell = divmod(n, PER_SHEET)
        row, col = divmod(cell, COLS)
        out[k] = (s, col * PITCH[0], row * PITCH[1])
    return out


IMAGES_INI = "Data\\INI\\MappedImages\\TextureSize_512\\CCN_CameoNames.ini"
# HandCreated is the last MappedImages folder the game reads (Image.cpp ImageCollection::load), files sorted by name
# ignoring case; a picture defined again keeps the later fields (INIMappedImage.cpp). So these blocks win over Chaos's.
REDRAW_INI = "Data\\INI\\MappedImages\\HandCreated\\zz_CCN_Redraw.ini"
BUTTONS_TITLE = "; Chaos Cameo Names: button pictures with their name (generated, do not edit)"
REDRAW_TITLE = "; Chaos Cameo Names: Chaos pictures redrawn with their name (generated, do not edit)"


def mapped_images_ini(images, title=BUTTONS_TITLE):
    """MappedImage blocks for [(image name, sheet index, left, top)]."""
    out = [title, ""]
    for name, s, left, top in images:
        out += [f"MappedImage {name}", f"  Texture = {sheet_name(s)}", f"  TextureWidth = {SHEET}",
                f"  TextureHeight = {SHEET}",
                f"  Coords = Left:{left} Top:{top} Right:{left + CELL[0]} Bottom:{top + CELL[1]}",
                "  Status = NONE", "End", ""]
    return "\r\n".join(out)


def tga_bytes(img):
    """24-bit uncompressed TGA with bottom-left origin, the same kind of file as Chaos's picture sheets."""
    img = img.convert("RGB")
    w, h = img.size
    header = bytes([0, 0, 2]) + bytes(9) + w.to_bytes(2, "little") + h.to_bytes(2, "little") + bytes([24, 0])
    rows = [img.crop((0, y, w, y + 1)).tobytes("raw", "BGR") for y in range(h - 1, -1, -1)]
    return header + b"".join(rows)


_HEADER_LINE = re.compile(r"^CommandButton\s+(\S+)\s*$")
_IMAGE_LINE = re.compile(r"^(\s*ButtonImage\s*=\s*)((?:[^\s;/]|/(?!/))+)(.*)$", re.S)   # value stops at ; or //


def _strip(line):
    return re.split(r";|//", line, maxsplit=1)[0].rstrip()


def patch_buttons(ini, images, field="ButtonImage"):
    """Chaos's CommandButton.ini bytes with the value of `field` (ButtonImage, or DescriptLabel for the tooltip texts)
    of each button in {button: value} replaced; every other byte unchanged. A button defined more than once is changed
    everywhere. KeyError if a button is missing or has no such line."""
    value_line = re.compile(_IMAGE_LINE.pattern.replace("ButtonImage", re.escape(field)), re.S)
    lines = ini.decode("latin-1").splitlines(keepends=True)
    done, current = collections.Counter(), None
    for i, raw in enumerate(lines):
        body = raw.rstrip("\r\n")
        code = _strip(body)
        m = _HEADER_LINE.match(code)
        if m:
            current = m.group(1) if m.group(1) in images else None
            continue
        if code.strip() == "End":
            current = None
            continue
        if current:
            im = value_line.match(body)
            if im and "=" in code:
                lines[i] = im.group(1) + images[current] + im.group(3) + raw[len(body):]
                done[current] += 1
    missing = sorted(set(images) - set(done))
    if missing:
        raise KeyError(f"buttons not found or without a {field} line: {missing[:5]}")
    return "".join(lines).encode("latin-1")


# ---------------------------------------------------------------- reading Chaos

def _fields(lines):
    out = []
    for line in lines:
        if "=" in line:
            k, v = line.split("=", 1)
            out.append((k.strip(), " ".join(v.split())))
    return out


_HEADER = re.compile(r"^([A-Za-z]\w*)\s+(\S+)(?:\s+(\S+))?\s*$")


def _is_header(code):
    m = _HEADER.match(code) if code and "=" not in code else None
    return m if m and m.group(1) != "End" else None


def parse_ini(texts):
    """{kind: {name_lower: {"name", "lines", "parent"}}} from INI texts in load order (later wins, like the game).
    Objects run to the next top-level header, because some Chaos files put a nested End in column 0."""
    out = collections.defaultdict(dict)
    for text in texts:
        lines = [_strip(line) for line in text.splitlines()]
        i = 0
        while i < len(lines):
            m = _is_header(lines[i])
            if not m:
                i += 1
                continue
            kind, name, parent = m.groups()
            j = i + 1
            if kind in ("Object", "ObjectReskin", "ChildObject"):
                while j < len(lines) and not _is_header(lines[j]):
                    j += 1
                kind, nxt = "Object", j
            else:
                while j < len(lines) and lines[j].strip().lower() != "end":   # Chaos writes END too
                    j += 1
                nxt = j + 1
            out[kind][name.lower()] = {"name": name, "lines": lines[i + 1:j], "parent": parent}
            i = nxt
    return out


def _first(blocks_, name, key, depth=0):
    b = blocks_.get((name or "").lower())
    if not b:
        return None
    for k, v in _fields(b["lines"]):
        if k == key:
            return v
    return _first(blocks_, b["parent"], key, depth + 1) if b["parent"] and depth < 5 else None


def str_entries(text):
    """{label lower-case: quoted text} of a Generals.str text."""
    return {m.group(1).lower(): m.group(2) for m in re.finditer(r"^\s*(\S+)\s*\r?\n\s*\"([^\"]*)\"", text, re.M)}


def _archives(dirs):
    out = []
    for d in dirs:
        for f in sorted(os.listdir(d)):
            if f.lower().endswith((".gib", ".big")):
                p = os.path.join(d, f)
                out.append((p, {e[0].lower(): e[0] for e in bigfile.read_entries(p)}))
    return out


class Chaos:
    """Read-only view of Chaos v49 on top of Zero Hour: INI (base INIZH.big, Chaos files replacing the same path),
    Chaos's Generals.str names, and picture sheets (Chaos archives first, then Zero Hour's, then the original
    Generals folder next to it, which Zero Hour also reads, e.g. SAControlBar512_001.tga in its Textures.big)."""

    def __init__(self, chaos_dir, game_dir):
        generals = os.path.join(os.path.dirname(os.path.abspath(game_dir)), "Command and Conquer Generals")
        self.chaos_dir = chaos_dir
        self.chaos_ini = os.path.join(chaos_dir, "!Shw_ini.gib")
        files = {}
        for arc in (os.path.join(game_dir, "INIZH.big"), self.chaos_ini):
            for e in bigfile.read_entries(arc):
                if e[0].lower().endswith(".ini"):
                    files[e[0].lower()] = (arc, e[0])
        self.ini = parse_ini(bigfile.read_file(a, n).decode("latin-1") for a, n in (files[k] for k in sorted(files)))
        strs = bigfile.read_file(self.chaos_ini, "Data\\Generals.str").decode("latin-1")
        self.strings = str_entries(strs)
        dirs = (chaos_dir, game_dir) + ((generals,) if os.path.isdir(generals) else ())
        self._dirs, self._arch, self._sheets = dirs, None, {}

    def command_button_ini(self):
        return bigfile.read_file(self.chaos_ini, "Data\\INI\\CommandButton.ini")

    def generals_str(self):
        """Raw Data\\Generals.str of the Chaos archive the game reads it from (Tooltip Marks' source)."""
        return bigfile.read_file(tooltip_marks.source_archive(self.chaos_dir), tooltip_marks.STR_NAME)

    def kind(self, obj):
        ko = (_first(self.ini["Object"], obj, "KindOf") or "").split()
        return next((label for word, label in KINDS if word in ko), "Other")

    def picture(self, md):
        """The button picture cut from its sheet (sheet size may differ from the INI's TextureWidth/Height)."""
        key = md["Texture"].lower()
        if key not in self._sheets:
            if self._arch is None:
                self._arch = _archives(self._dirs)
            stem = os.path.splitext(key)[0]
            for p, ents in self._arch:
                hit = next((ents[n] for n in ("art\\textures\\" + stem + ".tga", "art\\textures\\" + stem + ".dds")
                            if n in ents), None)
                if hit:
                    self._sheets[key] = Image.open(io.BytesIO(bigfile.read_file(p, hit))).convert("RGB")
                    break
            else:
                raise KeyError(f"picture sheet {md['Texture']} not found in Chaos or game archives")
        img = self._sheets[key]
        if "Coords" not in md:          # no Coords: the game draws the whole texture
            return img.copy()
        c = {k: int(v) for k, v in re.findall(r"(\w+):\s*(-?\d+)", md["Coords"])}
        sx, sy = img.width / int(md["TextureWidth"]), img.height / int(md["TextureHeight"])
        return img.crop((round(c["Left"] * sx), round(c["Top"] * sy), round(c["Right"] * sx), round(c["Bottom"] * sy)))


# hit: what a build button's object can hit, (air, ground) or None (can_hit, 2026-11-29); None on other buttons
Entry = collections.namedtuple("Entry", "button name kind picture md side hit", defaults=(None,))


def _label(chaos, d):
    """The string key of a button's name: a General's Powers button shows its science's name (like its tooltip), or
    its own TextLabel when the science has none (Chaos's hidden MOAB / Neutron Bomb / Anthrax Beta+Gamma buttons,
    whose pictures the power strip borrows once the science is granted)."""
    if d.get("Command") == "PURCHASE_SCIENCE":
        sciences = (d.get("Science") or "").split()
        sci_name = _first(chaos.ini["Science"], sciences[0], "DisplayName") if sciences else None
        if sci_name and chaos.strings.get(sci_name.lower()):
            return sci_name
    return d.get("TextLabel", "")


def _superweapon_powers(chaos):
    """Lower-case SpecialPower names that a building with KindOf FS_SUPERWEAPON fires."""
    OB = chaos.ini["Object"]
    out = set()
    for o in OB.values():
        if "FS_SUPERWEAPON" in (_first(OB, o["name"], "KindOf") or "").split():
            out |= {m.group(1).lower() for line in o["lines"]
                    for m in [re.search(r"SpecialPowerTemplate\s*=\s*(\S+)", line)] if m}
    return out


def _icon_kind(chaos, d, sw_powers):
    """Icon of a non-build button: "Superweapon", "General", "Upgrade" (paid) or "" (none), in that precedence."""
    sp = d.get("SpecialPower", "").lower()
    if sp and sp in sw_powers:
        return "Superweapon"
    req = _first(chaos.ini["SpecialPower"], sp, "RequiredScience") if sp else None
    if d.get("Command") == "PURCHASE_SCIENCE" or (req and req.lower() != "none"):
        return "General"
    if d.get("Command") in UPGRADES and _paid(chaos, d.get("Upgrade", "")):
        return "Upgrade"
    return ""


def _paid(chaos, upgrade):
    """True if the upgrade costs money (BuildCost > 0): those get the up-arrow icon."""
    try:
        return float(_first(chaos.ini["Upgrade"], upgrade, "BuildCost") or 0) > 0
    except ValueError:
        return False


def _clean(raw):
    """A Generals.str name as shown: hotkey marks (&) dropped, a line-break code with its spaces (\\n, Chaos's
    "Crate \\n Drop") made one space, outer spaces stripped. Chaos's slips are tidied, its spelling and jokes are not
    (user, 2026-11-29): a leftover test label before "|" ("Rider 2 Test | Anti-Infantry Gun"), a space before a
    colon or other mark ("Military Doctrine : War Wolf") and a stray end dot ("Scout Car.", not "B.L.T.") go."""
    name = re.sub(r"\s*\\n\s*", " ", raw.replace("&", "")).rsplit("|", 1)[-1]
    name = re.sub(r"\s+([:,.!?])", r"\1", name).strip()
    if name.endswith(".") and "." not in name[:-1].rsplit(" ", 1)[-1]:
        name = name[:-1]
    return name


def _in_used_sets(chaos):
    """Lower-case names of the buttons in a CommandSet that some object or PlayerTemplate uses."""
    OB = chaos.ini["Object"]
    used_sets = {v.split()[0].lower() for o in OB.values() for k, v in _fields(o["lines"]) if k.startswith("CommandSet")}
    used_sets |= {v.split()[0].lower() for p in chaos.ini["PlayerTemplate"].values() for k, v in _fields(p["lines"])
                  if k.startswith(("PurchaseScienceCommandSet", "SpecialPowerShortcutCommandSet"))}
    return {v.lower() for key, cs in chaos.ini["CommandSet"].items() if key in used_sets for _k, v in _fields(cs["lines"])}


def collect(chaos):
    """(entries, skipped): every button in a CommandSet that some object uses (the command bar of a selected unit or
    building), plus the PlayerTemplates' General's Powers buttons and power shortcut strip. Build buttons carry their
    object's kind (house/soldier/tank/jet icon); other buttons a power or upgrade icon kind, or "" (no icon). Entries
    have a name and a picture; skipped ones lack either (Chaos hides them)."""
    CB, MI, OB = (chaos.ini[k] for k in ("CommandButton", "MappedImage", "Object"))
    sw_powers = _superweapon_powers(chaos)
    in_sets = _in_used_sets(chaos)
    entries, skipped = [], []
    for key, b in sorted(CB.items()):
        d = dict(_fields(b["lines"]))
        if key not in in_sets:
            continue
        raw = chaos.strings.get(_label(chaos, d).lower(), "")
        mi = MI.get(d.get("ButtonImage", "").lower())
        obj = d.get("Object", "") if d.get("Command") in BUILD else ""
        kind = chaos.kind(obj) if obj else _icon_kind(chaos, d, sw_powers)
        e = Entry(b["name"], _clean(raw), kind, mi["name"] if mi else "",
                  dict(_fields(mi["lines"])) if mi else {}, _first(OB, obj, "Side") or "",
                  can_hit(chaos, obj) if obj else None)
        (entries if e.name and mi else skipped).append(e)
    return entries, skipped


# ---------------------------------------------------------------- numbers and what a unit can hit (2026-11-29)

# docs/superpowers/specs/2026-11-29-cameo-names-tooltip-numbers-attack-badge-design.md. Engine defaults
# (WeaponTemplate::WeaponTemplate in GeneralsMD/.../GameLogic/Object/Weapon.cpp, EA's Zero Hour source):
# m_antiMask = WEAPON_ANTI_GROUND ("but not air or projectile"), m_damageType = DAMAGE_EXPLOSION.
WeaponSet = collections.namedtuple("WeaponSet", "conditions weapons")
SLOTS = ("PRIMARY", "SECONDARY", "TERTIARY")
# damage types that only mark, clean, heal, disable or deploy: such a weapon is not an attack (plus every SUBDUAL_*)
NO_HARM = frozenset({"STATUS", "HAZARD_CLEANUP", "HEALING", "DEPLOY", "DISARM", "SURRENDER", "HACK"})
_CONTAIN = re.compile(r"^\s*Behavior\s*=\s*(\w*Contain)(?:\s|$)", re.I)


def _own_or_parent(chaos, obj, read, depth=0):
    """read(lines) of the object's own lines, else of its parent's (ObjectReskin / ChildObject), depth 5 at most;
    read returns None for "not here"."""
    b = chaos.ini["Object"].get((obj or "").lower())
    if not b:
        return None
    got = read(b["lines"])
    if got is not None:
        return got
    return _own_or_parent(chaos, b["parent"], read, depth + 1) if b["parent"] and depth < 5 else None


def _read_sets(lines):
    sets, cur = [], None
    for line in lines:
        s = line.strip()
        if cur is None:
            if s.lower() == "weaponset":
                cur = (set(), {}, set())                     # conditions, {slot: weapon}, never-auto slots
        elif s.lower() == "end":
            cond, weapons, never = cur
            sets.append(WeaponSet(frozenset(cond), {k: v for k, v in weapons.items() if k not in never}))
            cur = None
        elif "=" in s:
            cond, weapons, never = cur
            k, v = s.split("=", 1)
            key, w = k.strip().lower(), v.split()
            if key == "conditions":
                cond |= {x.upper() for x in w if x.upper() != "NONE"}
            elif key == "weapon" and len(w) >= 2 and w[0].upper() in SLOTS and w[1].upper() != "NONE":
                weapons[w[0].upper()] = w[1]
            elif key == "autochoosesources" and len(w) >= 2 and w[0].upper() in SLOTS and w[1].upper() == "NONE":
                never.add(w[0].upper())
    return sets or None          # no WeaponSet of its own: the parent's (a reskin's own set replaces all inherited)


def weapon_sets(chaos, obj):
    """The object's WeaponSets in order, its own or else its parent's, without car-bomb sets (only when an enemy
    terrorist takes it over) and without NONE weapons or slots the set never fires on its own."""
    return [s for s in (_own_or_parent(chaos, obj, _read_sets) or []) if "CARBOMB" not in s.conditions]


def hits(chaos, weapon):
    """(air, ground) for a weapon that is a real attack; (False, False) for a missing weapon or one that does no
    harm. AntiAirborneInfantry, missiles, projectiles and mines are not counted."""
    b = chaos.ini["Weapon"].get((weapon or "").lower())
    if not b:
        return False, False
    f = {k.lower(): v.split()[0].lower() for k, v in _fields(b["lines"]) if v}
    damage = f.get("damagetype", "explosion").upper()
    if damage in NO_HARM or damage.startswith("SUBDUAL_"):
        return False, False
    return f.get("antiairbornevehicle", "no") == "yes", f.get("antiground", "yes") == "yes"


def _read_contains(lines):
    out, cur = [], None
    for line in lines:
        if cur is None:
            m = _CONTAIN.match(line)
            if m:
                cur = (m.group(1), [])
        elif line.strip().lower() == "end":
            out.append((cur[0], dict(_fields(cur[1]))))
            cur = None
        else:
            cur[1].append(line)
    return out or None


def contains(chaos, obj):
    """[(module name, {field: value})] of the object's *Contain modules, its own or else its parent's."""
    return _own_or_parent(chaos, obj, _read_contains) or []


def now_set(chaos, obj):
    """The weapon set the object has when built: a rider vehicle's starting rider's set, else the set with no
    conditions, else the first; None without sets."""
    sets = weapon_sets(chaos, obj)
    if not sets:
        return None
    flags = set()
    for name, f in contains(chaos, obj):
        if name.lower() == "riderchangecontain" and f.get("InitialPayload"):
            rider = f["InitialPayload"].split()[0].lower()
            for k, v in f.items():
                w = v.split()
                if re.fullmatch(r"Rider\d+", k, re.I) and len(w) >= 3 and w[0].lower() == rider:
                    flags.add(w[2].upper())
    for want in (frozenset(flags), frozenset()):
        for s in sets:
            if s.conditions == want:
                return s
    return sets[0]


DOT = " \xb7 "             # middle dot, Latin-1 like all of Generals.str


def _number(value):
    try:
        return float(value.split()[0]) if value else None
    except (ValueError, IndexError):
        return None


def _normal_locomotor(lines):
    for k, v in _fields(lines):
        w = v.split()
        if k == "Locomotor" and len(w) >= 2 and w[0].upper() == "SET_NORMAL":
            return w[1]
    return None


def _attack_weapon(chaos, obj):
    """The first weapon of the set the object is built with that is a real attack (the Range and Dmg weapon)."""
    s = now_set(chaos, obj)
    return next((s.weapons[k] for k in SLOTS if s and k in s.weapons and any(hits(chaos, s.weapons[k]))), None)


LOGIC_FPS = 30                 # game logic frames per second (GameCommon.h LOGICFRAMES_PER_SECOND)
KILL_DAMAGE = 10000.0          # suicide and instant-kill stand-ins (terrorists, bomb trucks): no Dmg shown
PLACEHOLDER_DAMAGE = 1.0       # Chaos's stand-ins: 0.0001 aiming dummies and damage-1 placeholders (final review)


def _f32(x):
    return struct.unpack("<f", struct.pack("<f", x))[0]


_MSEC_TO_FRAMES = _f32(LOGIC_FPS / 1000)


def _frames(ms):
    """A duration in whole logic frames, rounded up in float32 as the engine reads every weapon time
    (INI.cpp parseDurationUnsignedInt, Weapon.cpp parseShotDelay): 100 ms is 3 frames, 85 ms is 3."""
    return math.ceil(_f32(_f32(ms) * _MSEC_TO_FRAMES))


def _turret(chaos, obj):
    """The built-in turret's object name (a contain's PayloadTemplateName, Chaos's Avenger laser turret), or None."""
    return next((f["PayloadTemplateName"].split()[0] for _m, f in contains(chaos, obj)
                 if (f.get("PayloadTemplateName") or "").split()), None)


def damage(chaos, obj):
    """The Dmg field of one (non-stub) object: "<per shot> [<per second>/s]", "<per shot>" when the weapon does not
    reload on its own (jets fly home to rearm) or Chaos gives it no time per shot, or None. The weapon is the Range
    weapon; a stand-in of PLACEHOLDER_DAMAGE or less (the Avenger's anti-air dummy, Chaos's damage-1 placeholders) is
    replaced by the built-in turret's weapon, one level only. Damage of KILL_DAMAGE or more is a suicide or
    instant-kill stand-in: None. Per second counts the aim before firing (PreAttackDelay) and is left out when it
    rounds to 0. Base values only: no splash, armor, bonuses, veterancy or spin-up (2026-12-01 tooltip damage
    design)."""
    W = chaos.ini["Weapon"]
    weapon = _attack_weapon(chaos, obj)
    if not weapon:
        return None
    dmg = _number(_first(W, weapon, "PrimaryDamage")) or 0.0
    if dmg <= PLACEHOLDER_DAMAGE:
        turret = _turret(chaos, obj)
        weapon = _attack_weapon(chaos, turret) if turret else None
        dmg = (_number(_first(W, weapon, "PrimaryDamage")) or 0.0) if weapon else 0.0
        if dmg <= PLACEHOLDER_DAMAGE:
            return None
    if dmg >= KILL_DAMAGE:
        return None
    shot = str(int(dmg + 0.5)) if dmg >= 10 or dmg == int(dmg) else f"{dmg:.1f}"
    delay = _first(W, weapon, "DelayBetweenShots") or ""
    pair = {k.lower(): float(v) for k, v in re.findall(r"(?i)\b(min|max)\s*:\s*(\d+(?:\.\d+)?)", delay)}
    if "min" in pair and "max" in pair:
        delay_ms, step = (pair["min"] + pair["max"]) / 2, (_frames(pair["min"]) + _frames(pair["max"])) / 2
    else:
        delay_ms = _number(delay) or 0.0
        step = _frames(delay_ms)
    clip = int(_number(_first(W, weapon, "ClipSize")) or 0)
    reload_ms = _number(_first(W, weapon, "ClipReloadTime")) or 0.0
    auto = (_first(W, weapon, "AutoReloadsClip") or "Yes").split()[0].upper()
    # the aim before firing (Weapon.cpp getPreAttackDelay): before every shot by default, once a clip for PER_CLIP
    # (every shot when there is no clip), once a target for PER_ATTACK (no effect on a long fight)
    aim_ms = _number(_first(W, weapon, "PreAttackDelay")) or 0.0
    aim_type = (_first(W, weapon, "PreAttackType") or "PER_SHOT").split()[0].upper()
    aims = 0 if aim_type == "PER_ATTACK" or aim_ms <= 0 else 1 if aim_type == "PER_CLIP" and clip > 0 else max(1, clip)
    own_cycle = (delay_ms if clip <= 0 else (clip - 1) * delay_ms + reload_ms) + aims * aim_ms
    if auto in ("NO", "RETURN_TO_BASE") or own_cycle <= 0:
        return shot
    step = max(1, step)                                   # the engine fires at most once per frame
    cycle = (step if clip <= 0 else (clip - 1) * step + max(1, _frames(reload_ms))) + aims * _frames(aim_ms)
    per_second = int(dmg * max(1, clip) * LOGIC_FPS / cycle + 0.5)
    return f"{shot} [{per_second}/s]" if per_second else shot     # never "[0/s]"


def _unit_numbers(chaos, obj):
    """{field: value} of HP, Range, Dmg and Speed that can be read for one (non-stub) object (Dmg already text)."""
    out = {"HP": _number(_first(chaos.ini["Object"], obj, "MaxHealth"))}
    weapon = _attack_weapon(chaos, obj)
    out["Range"] = _number(_first(chaos.ini["Weapon"], weapon, "AttackRange")) if weapon else None
    out["Dmg"] = damage(chaos, obj)
    loco = _own_or_parent(chaos, obj, _normal_locomotor)
    out["Speed"] = _number(_first(chaos.ini["Locomotor"], loco, "Speed")) if loco else None
    return out


def numbers(chaos, obj):
    """{"HP", "Range", "Dmg", "Speed", "Build": formatted value} of what can be read for a build button's object, in
    that order; a value that cannot be read is left out. Range is the attack range of the first weapon of the set the
    object is built with that is a real attack; Dmg see damage(). A build stub (BuildVariations) keeps its own Build
    and takes HP, Range, Dmg and Speed only where every variation gives the same value."""
    OB = chaos.ini["Object"]
    if (obj or "").lower() not in OB:
        return {}
    variations = (_first(OB, obj, "BuildVariations") or "").split()
    if variations:
        each = [_unit_numbers(chaos, v) for v in variations]
        got = {k: (each[0][k] if all(e[k] == each[0][k] for e in each) else None) for k in each[0]}
    else:
        got = _unit_numbers(chaos, obj)
    got["Build"] = _number(_first(OB, obj, "BuildTime"))
    out = {}
    for k in ("HP", "Range", "Dmg", "Speed", "Build"):
        x = got[k]
        if x is None:
            continue
        if k == "Build":
            out[k] = f"{x:.0f}s" if x == int(x) else f"{x:.1f}s"
        elif k == "Dmg":
            out[k] = x
        else:
            out[k] = str(int(x + 0.5))
    return out


NUMBER_LINES = (("HP", "Range", "Dmg"), ("Speed", "Build"))   # the fight, then moving and building (user's pick C)


def numbers_lines(chaos, obj):
    """The numbers as up to two lines joined by DOT: ["HP 1100 . Range 175 . Dmg 80 [70/s]", "Speed 20 . Build 20s"];
    a line with nothing to show is left out, [] when nothing can be read."""
    got = numbers(chaos, obj)
    lines = [DOT.join(f"{k} {got[k]}" for k in keys if k in got) for keys in NUMBER_LINES]
    return [line for line in lines if line]


_LEVEL = {"off": 0, "later": 1, "now": 2}


def _hit_tiles(chaos, obj, depth):
    """[air, ground] levels of one (non-stub) object: its own weapons, then its crew from birth."""
    tiles = ["off", "off"]

    def lift(i, level):
        if _LEVEL[level] > _LEVEL[tiles[i]]:
            tiles[i] = level

    def merge(hit):
        for i, level in enumerate(hit or ()):
            lift(i, level)

    now = now_set(chaos, obj)
    for s in weapon_sets(chaos, obj):
        level = "now" if s == now else "later"
        for w in s.weapons.values():
            for i, yes in enumerate(hits(chaos, w)):
                if yes:
                    lift(i, level)
    if depth > 0:
        for name, f in contains(chaos, obj):
            fire = (f.get("PassengersAllowedToFire", "").lower().split()[:1] == ["yes"]
                    or name.lower() == "garrisoncontain")
            turret = (f.get("PayloadTemplateName") or "").split()
            if turret:                                   # a built-in turret (Chaos's Avenger laser turret)
                merge(can_hit(chaos, turret[0], depth - 1))
            payload = (f.get("InitialPayload") or "").split()
            if fire and payload and name.lower() != "riderchangecontain":   # starting gunners (a rider: now_set)
                merge(can_hit(chaos, payload[0], depth - 1))
            # passengers are infantry or vehicles (the Tank Bunker): a contain whose AllowInsideKindOf leaves both out
            # holds only its built-in turret or what an upgrade puts there (Chaos's Armor General Dozer: the energy
            # shield; final review 2026-11-29), and adds nothing
            allow = set(f.get("AllowInsideKindOf", "").upper().split())
            if fire and (not allow or allow & {"INFANTRY", "VEHICLE"}):   # passengers / a garrison fire out later
                lift(0, "later")
                lift(1, "later")
    return tiles


def can_hit(chaos, obj, depth=2):
    """(air, ground), each "now", "later" or "off", for what the object can hit with real attacks: its own weapons
    (the set it is built with now, every other set later), a built-in turret and starting gunners as its own, and
    passengers or a garrison that may fire out (later). None when both are off. A build stub takes what all its
    variations agree on, else None. Crew lookups go `depth` levels deep."""
    OB = chaos.ini["Object"]
    if (obj or "").lower() not in OB:
        return None
    def one(o):                                          # the rule for one object (a variation is not a stub again)
        if o.lower() not in OB:
            return "missing"
        tiles = _hit_tiles(chaos, o, depth)
        return None if tiles == ["off", "off"] else tuple(tiles)
    variations = (_first(OB, obj, "BuildVariations") or "").split()
    got = {one(v) for v in variations} if variations else {one(obj)}
    hit = got.pop() if len(got) == 1 else None
    return None if hit == "missing" else hit


TIP_PREFIX = "CCN_TIP:"        # our Generals.str labels: one tooltip text per build button


def tip_text(text, lines):
    """A tooltip text with the numbers lines under it, each indented like the text's last line (Chaos's
    " - WEAK vs.")."""
    last = text.rsplit("\\n", 1)[-1]
    indent = last[:len(last) - len(last.lstrip(" "))]
    return text + "".join("\\n" + indent + line for line in lines)


def append_tips(text, tips):
    """The Generals.str text with one entry per {label: text} appended in the file's own format (label line, quoted
    text, END; a blank line before each), in its own line end."""
    eol = "\r\n" if "\r\n" in text else "\n"
    out = text if text.endswith("\n") else text + eol
    for label, tip in tips.items():
        out += eol + label + eol + '"' + tip + '"' + eol + "END" + eol
    return out


def tooltip_texts(chaos, entries, marked):
    """{button: (our label, text)} for the build buttons among entries whose object has a numbers line and whose
    DescriptLabel has a text in `marked` ({label lower-case: text}): that text plus the button's own numbers. Other
    buttons keep Chaos's label, so no tooltip ever shows the engine's MISSING text."""
    CB = chaos.ini["CommandButton"]
    out = {}
    for e in entries:
        b = CB.get(e.button.lower())
        d = dict(_fields(b["lines"])) if b else {}
        label = d.get("DescriptLabel", "")
        if d.get("Command") not in BUILD or not d.get("Object") or label.lower() not in marked:
            continue
        lines = numbers_lines(chaos, d["Object"])
        if lines:
            out[e.button] = (TIP_PREFIX + e.button, tip_text(marked[label.lower()], lines))
    return out


# ---------------------------------------------------------------- Chaos pictures redrawn in place (2026-11-28)

# A picture shown outside the command bar: the selected unit's portrait (Object SelectPortrait), its own picture in a
# build queue or a transport / bunker (Object ButtonImage), an upgrade's picture in the unit panel or a queue (Upgrade
# ButtonImage). Engine: ControlBar.cpp setPortraitByObject, ControlBarCommand.cpp. CommandButton ButtonImage is not a
# use: buttons get their own named pictures.
# hit: the can-hit badge every portrait / unit use agrees on, else None (name and icon keep their own rule)
Redraw = collections.namedtuple("Redraw", "picture name kind md where hit", defaults=(None,))
_REDRAW_USES = {("Object", "SelectPortrait"): "portrait", ("Object", "ButtonImage"): "unit",
                ("Upgrade", "ButtonImage"): "upgrade"}
_KNOWN_PICTURE_FIELDS = set(_REDRAW_USES) | {("CommandButton", "ButtonImage")}
# fields that name other things which can share a picture's name: a 3D model (Chaos's Humm-Vee model AVBradvee), an
# object (the button building "Warhog"), a cursor, a particle shader, a side. Any other field naming a picture counts
# as a use, so a new kind of picture field in a Chaos update leaves pictures unnamed rather than wrongly named.
_NOT_PICTURE_FIELDS = {("Object", "Model"), ("CommandButton", "Object"), ("CommandButton", "CursorName"),
                       ("ParticleSystem", "Shader"), ("PlayerTemplate", "Side")}


def _other_picture_uses(chaos):
    """Lower-case pictures named by any INI field outside the known picture fields (an Animation, a PlayerTemplate
    image ...): redrawing those could show a name where it does not belong."""
    MI = chaos.ini["MappedImage"]
    skip = _KNOWN_PICTURE_FIELDS | _NOT_PICTURE_FIELDS
    return {tok.lower() for kind, blocks_ in chaos.ini.items() if kind != "MappedImage"
            for b in blocks_.values() for k, v in _fields(b["lines"]) if (kind, k) not in skip
            for tok in v.split() if tok.lower() in MI}


_SENTENCE = re.compile(r"\s+-{1,2}\s+")


def _short(name):
    """The name without the tooltip sentence Chaos appends to tech buildings ("Spy Satellite -- Capture to reveal
    ...", "Flak Bunker - Capture to ...")."""
    return _SENTENCE.split(name, maxsplit=1)[0].strip()


def _object_name(chaos, obj):
    """An object's shown name; a build stub without one (Chaos's SupW_AmericaVehicleChinook: BuildVariations =
    AmericaVehicleChinook) takes the name its variations agree on, since the factory makes one of those."""
    OB = chaos.ini["Object"]

    def own(o):
        return _short(_clean(chaos.strings.get((_first(OB, o, "DisplayName") or "").lower(), "")))
    name = own(obj)
    if not name:
        names = {own(v) for v in (_first(OB, obj, "BuildVariations") or "").split()}
        name = names.pop() if len(names) == 1 else ""
    return name


def collect_redraws(chaos, skipped=()):
    """(redraws, left): Chaos pictures shown as a portrait, unit picture or upgrade picture by an object the player
    can have (built by a button of a used command set, or with a CommandSet) or an upgrade it shows or buys. A picture
    is redrawn only if every use agrees on one non-empty name and one icon; otherwise it is left as Chaos drew it (no
    name rather than a wrong one). Skipped buttons' pictures and pictures used by other INI fields disagree (name "")."""
    CB, MI, OB, UP = (chaos.ini[k] for k in ("CommandButton", "MappedImage", "Object", "Upgrade"))
    in_sets = _in_used_sets(chaos)
    buttons = [dict(_fields(b["lines"])) for key, b in CB.items() if key in in_sets]
    built = {d.get("Object", "").lower() for d in buttons if d.get("Command") in BUILD}
    uses, where, hit_of = collections.defaultdict(set), collections.defaultdict(set), collections.defaultdict(set)

    def add(picture, name, kind, use=None, hit=None):
        p = (picture or "").lower()
        if p in MI:
            uses[p].add((name, kind))
            if use:
                where[p].add(use)
            if use in ("portrait", "unit"):
                hit_of[p].add(hit)

    upgrades = {d.get("Upgrade", "").lower() for d in buttons if d.get("Command") in UPGRADES}
    for k in sorted(OB):
        # the game shows the portrait of anything selected (Chaos's dropped Sturmtiger has no CommandSet line: a rider
        # gives it its command bar), so every selectable object counts, not only built ones or those with a CommandSet
        ko = (_first(OB, k, "KindOf") or "").split()
        selectable = "SELECTABLE" in ko and "NO_SELECT" not in ko
        if k not in built and not _first(OB, k, "CommandSet") and not selectable:
            continue
        name, kind, hit = _object_name(chaos, k), chaos.kind(k), can_hit(chaos, k)
        add(_first(OB, k, "SelectPortrait"), name, kind, "portrait", hit)
        add(_first(OB, k, "ButtonImage"), name, kind, "unit", hit)
        upgrades |= {(_first(OB, k, f"UpgradeCameo{i}") or "").lower() for i in range(1, 6)}
    for u in sorted(upgrades & set(UP)):
        add(_first(UP, u, "ButtonImage"),
            _short(_clean(chaos.strings.get((_first(UP, u, "DisplayName") or "").lower(), ""))),
            "Upgrade" if _paid(chaos, u) else "", "upgrade")
    for e in skipped:
        add(e.picture, "", "")
    for p in _other_picture_uses(chaos):
        add(p, "", "")
    redraws, left = [], []
    for p in sorted(where):
        pairs = uses[p]
        if len(pairs) == 1 and next(iter(pairs))[0]:
            (name, kind), = pairs
            hit = next(iter(hit_of[p])) if len(hit_of[p]) == 1 else None
            redraws.append(Redraw(MI[p]["name"], name, kind, dict(_fields(MI[p]["lines"])), tuple(sorted(where[p])),
                                  hit))
        else:
            left.append(MI[p]["name"])
    return redraws, left


def image_name(picture, name, taken):
    """A readable, unique MappedImage name for a new picture."""
    base = "CCN_" + picture
    n, k = base, 2
    while n.lower() in taken:
        n, k = f"{base}_{k}", k + 1
    taken.add(n.lower())
    return n


PAINTERS = {"modern": paint, "classic": paint_classic, "tactical": paint_tactical}


def cell_key(x):
    """One painted cell per (picture, name, icon kind, can-hit badge) of an Entry or Redraw."""
    return x.picture.lower(), x.name, x.kind, x.hit


def build_files(chaos, style="modern"):
    """({archive path: bytes}, entries, skipped, redraws, left) for the add-on in the given look ("modern", "classic"
    or "tactical"). All looks give the same INI files; only the picture sheets differ. Button cells come first in a
    fixed order (CCN_CameoNames.ini does not change when redraws are added); a redraw reuses a button's cell when
    picture, name and icon match, else gets a new cell after them."""
    painter = PAINTERS[style]
    entries, skipped = collect(chaos)
    redraws, left = collect_redraws(chaos, skipped)
    button_keys = list(dict.fromkeys(cell_key(e) for e in entries))
    first = {}
    for e in entries:
        first.setdefault(cell_key(e), e)
    for r in redraws:
        first.setdefault(cell_key(r), r)
    keys = list(dict.fromkeys(button_keys + [cell_key(r) for r in redraws]))
    taken, names = set(), {}
    for k in button_keys:
        names[k] = image_name(first[k].picture, k[1], taken)
    pos = layout(keys)
    sheets = [Image.new("RGB", (SHEET, SHEET), (0, 0, 0)) for _ in range((len(keys) + PER_SHEET - 1) // PER_SHEET)]
    for k in keys:
        s, x, y = pos[k]
        e = first[k]
        sheets[s].paste(painter(chaos.picture(e.md), e.name, e.kind, e.hit), (x, y))
    files = {"Art\\Textures\\" + sheet_name(i): tga_bytes(img) for i, img in enumerate(sheets)}
    files[IMAGES_INI] = mapped_images_ini([(names[k], *pos[k]) for k in button_keys]).encode("latin-1")
    files[REDRAW_INI] = mapped_images_ini([(r.picture, *pos[cell_key(r)]) for r in redraws],
                                          REDRAW_TITLE).encode("latin-1")
    # tooltip numbers (2026-11-29): Tooltip Marks' marked copy of Chaos's Generals.str, byte for byte, plus one text per
    # build button; each of those buttons' DescriptLabel points at its own text
    str_files, _counts = tooltip_marks.build_files(chaos.generals_str())
    marked = str_files[tooltip_marks.STR_NAME].decode("latin-1")
    tips = tooltip_texts(chaos, entries, str_entries(marked))
    files[tooltip_marks.STR_NAME] = append_tips(marked, dict(tips.values())).encode("latin-1")
    buttons = patch_buttons(chaos.command_button_ini(),
                            {e.button: names[cell_key(e)] for e in entries})
    files["Data\\INI\\CommandButton.ini"] = patch_buttons(
        buttons, {b: label for b, (label, _t) in tips.items()}, "DescriptLabel")
    return files, entries, skipped, redraws, left
