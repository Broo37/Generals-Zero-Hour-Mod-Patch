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
import copy
import functools
import io
import math
import os
import re
import struct

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

from tools import bigfile, tip_font, tooltip_marks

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


# low-power badge (2026-12-16 low-power design; the user's idea "house icon on top-right give the color", their pick
# "Yellow"): the icon badge of something that switches off when its player's power runs low is filled yellow with a
# dark icon, like a "now" tile
POWERED_BADGE = (255, 214, 64)


def _badge(base, kind, power=None):
    """The kind icon, white on a dark rounded badge, top right of an RGBA CELL picture (unchanged if no icon); with
    power True, a dark icon on a yellow badge (low_power)."""
    w, h = CELL
    mask = icon_mask(kind, round(h * ICON))
    if not mask:
        return base
    pad = max(2, round(h * .03))
    bw = mask.width + 2 * pad
    if power is True:
        s = 4                                      # opaque, so drawn 4x and scaled down for smooth corners
        layer = Image.new("RGBA", ((bw + 1) * s, (bw + 1) * s), (0, 0, 0, 0))
        ImageDraw.Draw(layer).rounded_rectangle((0, 0, (bw + 1) * s - 1, (bw + 1) * s - 1), radius=pad * 1.5 * s,
                                                fill=POWERED_BADGE + (255,))
        base = base.copy()
        base.alpha_composite(layer.resize((bw + 1, bw + 1), Image.LANCZOS), (w - bw - 1, 1))
        icon = ON_TILE
    else:
        over = Image.new("RGBA", CELL, (0, 0, 0, 0))
        ImageDraw.Draw(over).rounded_rectangle((w - bw - 1, 1, w - 1, bw + 1), radius=pad * 1.5, fill=(0, 0, 0, 150))
        base = Image.alpha_composite(base, over)
        icon = (255, 255, 255)
    base.paste(Image.new("RGBA", mask.size, icon + (255,)), (w - bw - 1 + pad, 1 + pad), mask)
    return base


# "what it can hit" badge, top left (2026-11-29, user's pick "sky over ground"): a jet tile over a tank tile; filled =
# can hit now, outlined = later (upgrade, rider, passengers), dim = no. The veterancy chevron is top right.
AIR, GROUND, ON_TILE, DIM = (94, 200, 255), (242, 169, 59), (10, 10, 12), (86, 86, 92)
ATTACK_BOX = (1, 1, 20, 36)                # left, top, right, bottom of the dark rounded box
_TILE, _TILES = 15, ((3, 3), (3, 19))      # tile size; air tile and ground tile top left corners


# stealth tiles beside the can-hit tiles (2026-12-06 stealth + seats design, user's pick "C: 2x2 block"): an eye =
# sees stealthed units (top row), a ghost = hides itself (bottom row); filled = now, outlined = later, off = not drawn
STEALTH_EYE, STEALTH_GHOST = (120, 225, 110), (190, 145, 255)
_STEALTH_BOX = (1, 1, 36, 36)              # the block with both columns
_STEALTH_X = 19                            # the stealth column beside the can-hit one (x = 3 when it is alone)


def _tile(base, x, y, level, colour, mask):
    """One 15 px tile at (x, y) in place: now = filled in the colour with a dark icon, later = outlined with the icon
    in the colour, off = no tile and a dim icon."""
    if level != "off":
        s = 4 * _TILE                              # drawn 4x, scaled down for smooth edges
        layer = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        if level == "now":
            d.rounded_rectangle((0, 0, s - 1, s - 1), radius=10, fill=colour + (255,))
        else:
            d.rounded_rectangle((2, 2, s - 3, s - 3), radius=10, outline=colour + (255,), width=5)
        base.alpha_composite(layer.resize((_TILE, _TILE), Image.LANCZOS), (x, y))
    tint = ON_TILE if level == "now" else colour if level == "later" else DIM
    base.paste(Image.new("RGBA", mask.size, tint + (255,)), (x + 2, y + 2), mask)


def _eye_44():
    m = Image.new("L", (44, 44), 0)
    d = ImageDraw.Draw(m)
    d.ellipse((1, 9, 42, 34), outline=255, width=5)
    d.ellipse((14, 14, 29, 29), fill=255)
    return m


def _ghost_44():
    m = Image.new("L", (44, 44), 0)
    d = ImageDraw.Draw(m)
    d.ellipse((6, 1, 37, 30), fill=255)
    d.rectangle((6, 15, 37, 38), fill=255)
    for x in (6, 17, 28):                          # the wavy hem
        d.polygon([(x, 43), (x + 5, 35), (x + 10, 43)], fill=255)
    d.polygon([(6, 38), (6, 44), (11, 38)], fill=255)
    d.ellipse((13, 12, 19, 21), fill=0)            # eye holes
    d.ellipse((24, 12, 30, 21), fill=0)
    return m


_STEALTH_SHAPES = {"eye": _eye_44, "ghost": _ghost_44}


def stealth_mask(kind, size):
    """The eye or ghost icon as an "L" mask of size x size, drawn at 44 px (the approved 2026-12-06 mockup)."""
    return _STEALTH_SHAPES[kind]().resize((size, size), Image.LANCZOS)


def attack_badge(base, hit, stealth=None):
    """The can-hit badge on an RGBA CELL picture for hit = (air, ground), each "now", "later" or "off", with the
    stealth tiles for stealth = (detect, hide) beside it (2026-12-06); base unchanged when neither shows anything."""
    shown = [(row, level, colour, kind) for row, (level, colour, kind)
             in enumerate(zip(stealth or (), (STEALTH_EYE, STEALTH_GHOST), ("eye", "ghost"))) if level != "off"]
    if not hit and not shown:
        return base
    over = Image.new("RGBA", CELL, (0, 0, 0, 0))
    ImageDraw.Draw(over).rounded_rectangle(_STEALTH_BOX if hit and shown else ATTACK_BOX, radius=4.5,
                                           fill=(0, 0, 0, 150))
    base = Image.alpha_composite(base, over)
    for (x, y), level, colour, kind in zip(_TILES, hit or (), (AIR, GROUND), ("Aircraft", "Vehicle")):
        _tile(base, x, y, level, colour, icon_mask(kind, 11))
    x = _STEALTH_X if hit else _TILES[0][0]
    for row, level, colour, kind in shown:
        _tile(base, x, _TILES[row][1], level, colour, stealth_mask(kind, 11))
    return base


def paint(img, name, kind, hit=None, stealth=None, power=None):
    """The picture scaled to CELL with the name on a dark bottom strip and the kind icon top right (RGB)."""
    base = img.convert("RGBA").resize(CELL, Image.LANCZOS)
    w, h = CELL
    font, lines = fit(ImageDraw.Draw(base), name, w - 4, round(h * TEXT))
    asc, desc = font.getmetrics()
    lh = asc + desc - round(desc * .5)
    strip = lh * len(lines) + 4
    over = Image.new("RGBA", CELL, (0, 0, 0, 0))
    ImageDraw.Draw(over).rectangle((0, h - strip, w, h), fill=(0, 0, 0, 165))
    base = attack_badge(_badge(Image.alpha_composite(base, over), kind, power), hit, stealth)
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


def paint_classic(img, name, kind, hit=None, stealth=None, power=None):
    """The picture scaled to CELL, the name in Tiny5 capitals with a 1 px right shadow on a dark band along the
    bottom (last line ends on grid row 46), drawn at 2x; the same icon badge as paint() (RGB)."""
    base = img.convert("RGBA").resize(CELL, Image.LANCZOS)
    s = CELL[0] // GRID[0]
    lines = classic_lines(name)
    top = GRID[1] - LINE_STEP * len(lines)
    over = Image.new("RGBA", CELL, (0, 0, 0, 0))
    ImageDraw.Draw(over).rectangle((0, (top - 1) * s, CELL[0], CELL[1]), fill=(0, 0, 0, BAND_ALPHA))
    base = attack_badge(_badge(Image.alpha_composite(base, over), kind, power), hit, stealth)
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


def paint_tactical(img, name, kind, hit=None, stealth=None, power=None):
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
    base = attack_badge(_badge(Image.alpha_composite(base, over), kind, power), hit, stealth)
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


def add_field(ini, values, field):
    """Chaos's CommandButton.ini bytes with a "  <field> = <value>" line added right before the End of each button in
    {button: value}, in that End line's own line end, or the line before's when End ends the file without one
    (2026-12-02: Chaos's Summon the Balrog, the file's last button, has no DescriptLabel); every other byte unchanged.
    KeyError if a button is missing or already has such a line."""
    has_field = re.compile(r"^\s*" + re.escape(field) + r"\s*=")
    out, done, current, present = [], collections.Counter(), None, False
    for raw in ini.decode("latin-1").splitlines(keepends=True):
        body = raw.rstrip("\r\n")
        code = _strip(body)
        m = _HEADER_LINE.match(code)
        if m:
            current, present = (m.group(1) if m.group(1) in values else None), False
        elif current and code.strip().lower() == "end":
            if present:
                raise KeyError(f"{current} already has a {field} line")
            eol = raw[len(body):] or (out[-1][len(out[-1].rstrip("\r\n")):] if out else "") or "\r\n"
            out.append(f"  {field} = {values[current]}" + eol)
            done[current] += 1
            current = None
        elif current and has_field.match(code):
            present = True
        out.append(raw)
    missing = sorted(set(values) - set(done))
    if missing:
        raise KeyError(f"buttons not found: {missing[:5]}")
    return "".join(out).encode("latin-1")


# ---------------------------------------------------------------- reading Chaos

def _fields(lines):
    out = []
    for line in lines:
        if "=" in line:
            k, v = line.split("=", 1)
            out.append((k.strip(), " ".join(v.split())))
    return out


_HEADER = re.compile(r"^([A-Za-z]\w*)\s+(\S+)(?:\s+(\S+))?\s*$")
# block kinds whose header is also read after spaces, as the game reads every header (Chaos's " Object
# FundamentalistDummy1", " Object GoreExplosionBloodBits", " Weapon NapalmPuddleFireField"); no line inside a block of
# Zero Hour or Chaos starts with one of these words then a name without "=". Other kinds stay column-0 only: indented
# two-word lines such as "  Structure X" are fields inside blocks, and Chaos's three indented CommandButtons stay out
# because patch_buttons (column 0) could not give them pictures. Effect on the add-ons (checked 2026-12-09 by building
# them before and after): only the Dragon Tank's napalm button gains its Cameo Names tooltip "Range 50"
# (DragonTankNapalmPuddleWeapon, an indented Weapon block the reader used to miss); Contra and Tooltip Marks unchanged
_INDENTED_KINDS = frozenset({"Object", "ObjectReskin", "ChildObject", "Weapon"})


def _is_header(code):
    if not code or "=" in code:
        return None
    m = _HEADER.match(code.lstrip())
    if m and code[:1].isspace() and m.group(1) not in _INDENTED_KINDS:
        return None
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
        self.ini_files = files
        self.ini = parse_ini(bigfile.read_file(a, n).decode("latin-1") for a, n in (files[k] for k in sorted(files)))
        strs = bigfile.read_file(self.chaos_ini, "Data\\Generals.str").decode("latin-1")
        self.strings = str_entries(strs)
        dirs = (chaos_dir, game_dir) + ((generals,) if os.path.isdir(generals) else ())
        self._dirs, self._arch, self._sheets = dirs, None, {}

    # an add-on's own INI files and text labels layered over the reader (add_overlay; the Heavy Weapons Plant,
    # 2026-12-08). The exe reads one CommandButton.ini, so an overlay that ships one (Chaos's + its buttons) is the
    # file build_files patches, and its buttons get our pictures and tooltips like Chaos's own
    overlay_strings = {}
    overlay_files = {}
    button_pictures = {}            # {button (lower case): its own picture}, own_button_pictures (2026-12-20)
    COMMAND_BUTTON_INI = "data\\ini\\commandbutton.ini"

    def add_overlay(self, files, strings, images=None, buttons=None):
        """Layer an add-on over the reader: its INI files ({archive path: bytes}) replace Chaos's file of the same path
        or come in as new ones, and all INI is parsed again in the same path order; its {label: text} join the
        strings; `images` ({new picture: Chaos's picture}, own_pictures) come in as copies of Chaos's MappedImage;
        `buttons` ({button: picture}, own_button_pictures) become button_pictures, the pictures collect() gives those
        buttons instead of their ButtonImage (none given: none). ini_files stays Chaos's (GameData reads). Sets
        overlay_strings (as given) and overlay_files ({lower-case path: bytes}) and drops the cached built / starting
        objects. The INI and strings from before the first overlay stay for without_overlay."""
        self.__dict__.setdefault("_before_overlay", (self.ini, self.strings))
        self.button_pictures = {b.lower(): p for b, p in (buttons or {}).items()}
        self.overlay_files = {p.lower(): data for p, data in files.items()}
        texts = dict(self.ini_files)                # path -> (archive, name) to read, or our text
        texts.update({p: data.decode("latin-1") for p, data in self.overlay_files.items() if p.endswith(".ini")})
        self.ini = parse_ini(t if isinstance(t, str) else bigfile.read_file(*t).decode("latin-1")
                             for t in (texts[k] for k in sorted(texts)))
        MI = self.ini["MappedImage"]
        for new, old in (images or {}).items():
            MI[new.lower()] = {**MI[old.lower()], "name": new}
        self.strings = {**self.strings, **{k.lower(): v for k, v in strings.items()}}
        self.overlay_strings = dict(strings)
        for cache in ("_ccn_built", "_ccn_starting"):
            self.__dict__.pop(cache, None)

    def without_overlay(self):
        """The reader as it was before add_overlay (a shallow copy with Chaos's own INI and strings, no overlay, no
        cached built / starting objects), or itself when it has none. The Affects line reads Chaos through it, so
        Chaos's own tooltips stay as without the Heavy Weapons Plant (2026-12-17 affects line)."""
        if "_before_overlay" not in self.__dict__:
            return self
        plain = copy.copy(self)
        plain.ini, plain.strings = self._before_overlay
        plain.overlay_files, plain.overlay_strings = {}, {}
        for key in ("_before_overlay", "_ccn_built", "_ccn_starting"):
            plain.__dict__.pop(key, None)
        return plain

    def command_button_ini(self):
        """The CommandButton.ini the game would read: an overlay's copy, else Chaos's."""
        if self.COMMAND_BUTTON_INI in self.overlay_files:
            return self.overlay_files[self.COMMAND_BUTTON_INI]
        return bigfile.read_file(self.chaos_ini, "Data\\INI\\CommandButton.ini")

    GAME_DATA = ("data\\ini\\gamedata.ini", "data\\ini\\default\\gamedata.ini")   # the game reads both; first wins

    def game_data(self, field):
        """A GameData field's value as the game reads it (Data\\INI\\GameData.ini, else the Default one; comments cut
        off like zoom_out._code), None when neither file sets it (2026-12-06: MaxTunnelCapacity)."""
        for key in self.GAME_DATA:
            if key not in self.ini_files:
                continue
            for line in bigfile.read_file(*self.ini_files[key]).decode("latin-1").splitlines():
                code = re.split(r";|//", line, maxsplit=1)[0]
                if "=" in code and code.split("=", 1)[0].strip().lower() == field.lower():
                    return " ".join(code.split("=", 1)[1].split()) or None
        return None

    def generals_str(self):
        """Raw Data\\Generals.str of the Chaos archive the game reads it from (Tooltip Marks' source)."""
        return bigfile.read_file(tooltip_marks.source_archive(self.chaos_dir), tooltip_marks.STR_NAME)

    def kind(self, obj):
        ko = (_first(self.ini["Object"], obj, "KindOf") or "").split()
        return next((label for word, label in KINDS if word in ko), "Other")

    def picture(self, md, alpha=False):
        """The button picture cut from its sheet (sheet size may differ from the INI's TextureWidth/Height), RGB, or
        RGBA with the sheet's transparency when `alpha`. Sheets are looked for in Art\\Textures, then in Zero Hour's
        Data\\English\\Art\\Textures (where its 388 px faction crests are): an overlay's own files first (add_overlay;
        its archive sorts before Chaos's), then archive by archive."""
        key = md["Texture"].lower()
        if key not in self._sheets:
            stem = os.path.splitext(key)[0]
            names = [folder + stem + ext for folder in ("art\\textures\\", "data\\english\\art\\textures\\")
                     for ext in (".tga", ".dds")]
            data = next((self.overlay_files[n] for n in names if n in self.overlay_files), None)
            if data is None:
                if self._arch is None:
                    self._arch = _archives(self._dirs)
                for p, ents in self._arch:
                    hit = next((ents[n] for n in names if n in ents), None)
                    if hit:
                        data = bigfile.read_file(p, hit)
                        break
                else:
                    raise KeyError(f"picture sheet {md['Texture']} not found in Chaos or game archives")
            self._sheets[key] = Image.open(io.BytesIO(data)).convert("RGBA")
        img = self._sheets[key]
        if "Coords" in md:              # no Coords: the game draws the whole texture
            c = {k: int(v) for k, v in re.findall(r"(\w+):\s*(-?\d+)", md["Coords"])}
            sx, sy = img.width / int(md["TextureWidth"]), img.height / int(md["TextureHeight"])
            img = img.crop((round(c["Left"] * sx), round(c["Top"] * sy), round(c["Right"] * sx),
                            round(c["Bottom"] * sy)))
        return img.copy() if alpha else img.convert("RGB")


# hit: what a build button's object can hit, (air, ground) or None (can_hit, 2026-11-29); None on other buttons
# stealth: its (detect, hide) stealth tiles or None (stealth_levels, 2026-12-06); None on other buttons
# power: True when it switches off on low power, False when not, None when unknown (low_power, 2026-12-16)
Entry = collections.namedtuple("Entry", "button name kind picture md side hit stealth power",
                               defaults=(None, None, None))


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
    raw = re.sub(r"\s*&`\s*$", "", raw)     # Contra's Special Powers menu: "&`", the tilde key as its hotkey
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


SELECT_ALL = "SELECT_ALL_UNITS_OF_TYPE"


def built_objects(chaos):
    """Lower-case objects that a build button of a used command set makes (cached on the reader)."""
    built = getattr(chaos, "_ccn_built", None)
    if built is None:
        CB = chaos.ini["CommandButton"]
        built = frozenset(d.get("Object", "").lower() for d in (dict(_fields(CB[k]["lines"]))
                                                                 for k in _in_used_sets(chaos) if k in CB)
                          if d.get("Command") in BUILD and d.get("Object"))
        chaos._ccn_built = built
    return built


def selectable_starting_units(chaos):
    """Lower-case objects a PlayerTemplate starts with (StartingUnitN) that the player can select: KindOf SELECTABLE
    and not NO_SELECT (cached on the reader). Contra's Alshain is one; the hidden Special Powers holders start too,
    but are NO_SELECT."""
    got = getattr(chaos, "_ccn_starting", None)
    if got is None:
        OB = chaos.ini["Object"]
        names = {v.split()[0].lower() for p in chaos.ini["PlayerTemplate"].values() for k, v in _fields(p["lines"])
                 if re.match(r"StartingUnit\d*$", k) and v}
        got = frozenset(o for o in names
                        if "SELECTABLE" in (ko := set((_first(OB, o, "KindOf") or "").upper().split()))
                        and "NO_SELECT" not in ko)
        chaos._ccn_starting = got
    return got


def unit_object(chaos, d):
    """The unit a button stands for, "" for none: a build button's Object, and for a reader that asks
    (SELECT_ALL_AS_UNITS: Contra, 2026-12-03) a select-all button's Object when a build button makes it or the player
    starts with it and can select it, so Contra's side strip "select all Aurora Bombers" (or Alshain) gets the unit's
    icon, badge and numbers; the Special Powers menu buttons select a hidden holder that no button builds and that
    cannot be selected, and stay name-only."""
    if d.get("Command") in BUILD:
        return d.get("Object", "")
    obj = d.get("Object", "").lower()
    if (d.get("Command") == SELECT_ALL and getattr(chaos, "SELECT_ALL_AS_UNITS", False)
            and (obj in built_objects(chaos) or obj in selectable_starting_units(chaos))):
        return d["Object"]
    return ""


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
        mi = MI.get(chaos.button_pictures.get(key, d.get("ButtonImage", "")).lower())
        obj = unit_object(chaos, d)
        kind = chaos.kind(obj) if obj else _icon_kind(chaos, d, sw_powers)
        e = Entry(b["name"], _clean(raw), kind, mi["name"] if mi else "",
                  dict(_fields(mi["lines"])) if mi else {}, _first(OB, obj, "Side") or "",
                  can_hit(chaos, obj) if obj else None, stealth_levels(chaos, obj) if obj else None,
                  low_power(chaos, obj) if obj else None)
        (entries if e.name and mi else skipped).append(e)
    return entries, skipped


# ---------------------------------------------------------------- numbers and what a unit can hit (2026-11-29)

# docs/superpowers/specs/2026-11-29-cameo-names-tooltip-numbers-attack-badge-design.md. Engine defaults
# (WeaponTemplate::WeaponTemplate in GeneralsMD/.../GameLogic/Object/Weapon.cpp, EA's Zero Hour source):
# m_antiMask = WEAPON_ANTI_GROUND ("but not air or projectile"), m_damageType = DAMAGE_EXPLOSION.
WeaponSet = collections.namedtuple("WeaponSet", "conditions weapons ordered", defaults=(None,))   # ordered: fired
                                                                       # only on the player's order (AutoChooseSources NONE)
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
            sets.append(WeaponSet(frozenset(cond), {k: v for k, v in weapons.items() if k not in never},
                                  {k: v for k, v in weapons.items() if k in never}))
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


_MODULE = re.compile(r"^\s*Behavior\s*=\s*(\w+)(?:\s|$)", re.I)


def _read_modules(lines, kind):
    out, cur = [], None
    for line in lines:
        if cur is None:
            m = _MODULE.match(line)
            if m and m.group(1).lower() == kind.lower():
                cur = []
        elif line.strip().lower() == "end":
            out.append(_fields(cur))
            cur = None
        else:
            cur.append(line)
    return out or None


def modules(chaos, obj, kind):
    """[[(field, value)]] of the object's Behavior modules of one kind in order, its own or else its parent's; a list
    of pairs because a field may repeat (SpawnTemplateName)."""
    return _own_or_parent(chaos, obj, lambda lines: _read_modules(lines, kind)) or []


def _riders(chaos, obj):
    """The Rider lines' words (template, model flag, weapon set flag, status, ...) of the rider a rider vehicle is
    built with."""
    out = []
    for name, f in contains(chaos, obj):
        if name.lower() == "riderchangecontain" and f.get("InitialPayload"):
            rider = f["InitialPayload"].split()[0].lower()
            for k, v in f.items():
                w = v.split()
                if re.fullmatch(r"Rider\d+", k, re.I) and len(w) >= 3 and w[0].lower() == rider:
                    out.append(w)
    return out


def now_set(chaos, obj):
    """The weapon set the object has when built: a rider vehicle's starting rider's set, else the set with no
    conditions, else the first; None without sets."""
    sets = weapon_sets(chaos, obj)
    if not sets:
        return None
    flags = {w[2].upper() for w in _riders(chaos, obj)}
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


# what a tooltip line is for (2026-12-02 per-target design): an index into hits()' (air, ground); AIR and GROUND
# are the badge's tile colours
HIT_AIR, HIT_GROUND = 0, 1
TARGETS = (("Ground", HIT_GROUND), ("Air", HIT_AIR))     # line label and target, ground first


def _gun(chaos, obj, t):
    """The first weapon of the set the object is built with that is a real attack on target t (HIT_AIR /
    HIT_GROUND): the gun of that target's line, or None."""
    s = now_set(chaos, obj)
    return next((s.weapons[k] for k in SLOTS if s and k in s.weapons and hits(chaos, s.weapons[k])[t]), None)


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


def _last(blocks_, name, key, depth=0):
    """A field of a flat block (a Weapon) as the engine reads it: the last line wins (Chaos lists the Big Laser Tank's
    DelayBetweenShots and the SEAL guns' ClipSize twice), else the parent's."""
    b = blocks_.get((name or "").lower())
    if not b:
        return None
    got = [v for k, v in _fields(b["lines"]) if k == key]
    if got:
        return got[-1]
    return _last(blocks_, b["parent"], key, depth + 1) if b["parent"] and depth < 5 else None


def _weapon(chaos, weapon, key):
    return _last(chaos.ini["Weapon"], weapon, key)


def _primary_damage(chaos, weapon):
    return (_number(_weapon(chaos, weapon, "PrimaryDamage")) or 0.0) if weapon else 0.0


def damage_kind(chaos, weapon):
    """The weapon's DamageType, upper case (the last line wins, like every weapon field); EXPLOSION when it gives
    none (the engine's default, WeaponTemplate::WeaponTemplate)."""
    w = (_weapon(chaos, weapon, "DamageType") or "").split()
    return w[0].upper() if w else "EXPLOSION"


def _main_kind(chaos, parts):
    """The damage type of what does most of a summed damage, [(weapon, harm)]: the weapon with the largest harm, the
    first on a tie; EXPLOSION for no parts (2026-12-03 Unit Lookup design)."""
    best = max(parts, key=lambda p: p[1], default=None)
    return damage_kind(chaos, best[0]) if best else "EXPLOSION"


def _harm(chaos, weapon):
    """The weapon's damage when it is a real attack (hits) under KILL_DAMAGE, else 0."""
    d = _primary_damage(chaos, weapon)
    return d if any(hits(chaos, weapon)) and d < KILL_DAMAGE else 0.0


def _starts_active(fields):
    return (dict(fields).get("StartsActive") or "").lower().split()[:1] == ["yes"]


def _shot_payload_parts(chaos, weapon):
    """[(weapon, harm)] of what one shot of a stand-in weapon carries on (see _shot_payload), in order."""
    names = (_weapon(chaos, weapon, "ProjectileDetonationWeapon") or "").split()[:1]
    for p in (_weapon(chaos, weapon, "ProjectileObject") or "").split()[:1]:
        for f in modules(chaos, p, "FireWeaponWhenDeadBehavior"):
            if _starts_active(f):
                names += (dict(f).get("DeathWeapon") or "").split()[:1]
        for f in modules(chaos, p, "FireWeaponUpdate"):
            names += (dict(f).get("Weapon") or "").split()[:1]
    return [(w, _harm(chaos, w)) for w in names]


def _shot_payload(chaos, weapon):
    """The damage one shot of a stand-in weapon carries on (Chaos's Grinder Cannon: a shell that bursts into 33
    flechettes; the MiG bombers' bombs; the Big Laser Tank's beam): its ProjectileDetonationWeapon and, on its
    projectile, the death weapons that start active and each FireWeaponUpdate weapon counted once (how long the
    projectile lives is not read, so a beam or a flame wall that burns for a while is a minimum)."""
    return sum(h for _w, h in _shot_payload_parts(chaos, weapon))


def _aura(chaos, obj, t):
    """The first weapon the object fires around itself on its own (a FireWeaponUpdate: Chaos's Microwave Tank burns
    the infantry near it) that hits target t and does more than PLACEHOLDER_DAMAGE, or None."""
    for f in modules(chaos, obj, "FireWeaponUpdate"):
        for w in (dict(f).get("Weapon") or "").split()[:1]:
            if hits(chaos, w)[t] and _harm(chaos, w) > PLACEHOLDER_DAMAGE:
                return w
    return None


def _stand_in_job(chaos, obj, stand_in, t):
    """(weapon whose timing counts, damage per shot, damage type) of what does a stand-in's job on target t, or None
    (the type: the carried shot's main part, _main_kind, else the weapon's own). In order:
    another gun of the set the object is built with that hits t (the Tank General's Emperor Overlord: a damage-1
    dummy, then its real gun; 2026-12-02 in-game check); what the stand-in's own shot carries (_shot_payload, the
    stand-in's timing; Chaos's Desert Fly: bullets that burst for 20 + 40); the built-in turret's gun for t, one level
    only (Chaos's Avenger); an aura on t (_aura); a gun of the set fired only on the player's order that hits t
    (Chaos's Field Gun; after the others, so the Desert Fly's bombs on order do not hide its machine gun). Every one
    does more than PLACEHOLDER_DAMAGE. A gun for the other target is never a stand-in's job: it has its own line
    (2026-12-02 per-target design; Chaos's ME262)."""
    s = now_set(chaos, obj)
    guns = lambda d: [w for w in (d.get(k) for k in SLOTS)
                      if w and w != stand_in and hits(chaos, w)[t] and _harm(chaos, w) > PLACEHOLDER_DAMAGE]
    own, ordered = (guns(s.weapons), guns(s.ordered or {})) if s else ([], [])
    if own:
        return own[0], _primary_damage(chaos, own[0]), damage_kind(chaos, own[0])
    parts = _shot_payload_parts(chaos, stand_in)
    carried = sum(h for _w, h in parts)
    if carried > PLACEHOLDER_DAMAGE:
        return stand_in, carried, _main_kind(chaos, parts)
    turret = _turret(chaos, obj)
    w = _gun(chaos, turret, t) if turret else None
    if _harm(chaos, w) > PLACEHOLDER_DAMAGE:
        return w, _primary_damage(chaos, w), damage_kind(chaos, w)
    w = _aura(chaos, obj, t) or next(iter(ordered), None)
    return (w, _primary_damage(chaos, w), damage_kind(chaos, w)) if w else None


def _fires_out(name, f):
    """Whether passengers of this contain module fire out (a garrison always does)."""
    return f.get("PassengersAllowedToFire", "").lower().split()[:1] == ["yes"] or name.lower() == "garrisoncontain"


def _crew(chaos, obj):
    """{member: count} of who fights for the object as part of it: the units a SpawnBehavior keeps replacing, its
    SpawnTemplateNames taken in turn up to SpawnNumber (squads, Stinger Sites; a OneShot spawn is a unit of its own,
    the Supply Center's truck). Starting passengers are not a crew but whoever rides inside (_inside)."""
    out = {}
    for f in modules(chaos, obj, "SpawnBehavior"):
        d = dict(f)
        names = [v.split()[0] for k, v in f if k == "SpawnTemplateName" and v.split()]
        if not names or (d.get("OneShot") or "").lower().split()[:1] == ["yes"]:
            continue
        for i in range(int(_number(d.get("SpawnNumber")) or 0)):
            out[names[i % len(names)]] = out.get(names[i % len(names)], 0) + 1
    return out


def _inside(chaos, obj):
    """{member: count} of the passengers the object comes with (a contain's InitialPayload, firing out or not: the
    Battle Bus's RPG Troopers, the Troop Crawler's Red Guards); a rider (RiderChangeContain) drives it and is not."""
    out = {}
    for name, f in contains(chaos, obj):
        payload = (f.get("InitialPayload") or "").split()
        if payload and name.lower() != "riderchangecontain":
            out[payload[0]] = out.get(payload[0], 0) + (int(_number(payload[1]) or 1) if len(payload) > 1 else 1)
    return out


def _inside_text(chaos, obj):
    """The passengers as shown, "Missile Defender \xd72", "Trooper \xd72 + Envoy" (one: no count), or None when there
    are none or one has no name (never a code name). Named only, no damage (user, 2026-12-02: "i look at humvee not
    inside"): a Battle Bus does 40 a shot only while its starting soldiers ride in it."""
    inside = _inside(chaos, obj)
    names = {member: _object_name(chaos, member) for member in inside}
    if not inside or not all(names.values()):
        return None
    return " + ".join(names[m] if n == 1 else f"{names[m]} \xd7{n}" for m, n in inside.items())


def _crew_hits(chaos, obj, t):
    """(Range, [Hit]) of the crew (_crew) on target t: each member's hits with its head count, in member order; [] when
    no member has a Dmg of its own on t. Range: the members' with a Dmg on t when they all have the same (Chaos's
    Stinger Site), else None (the Angry Mob's stones, pistols and molotovs)."""
    hits, ranges = [], set()
    for member, n in _crew(chaos, obj).items():
        r, member_hits = target_hits(chaos, member, t, crew=False)
        if member_hits:
            hits += [h._replace(count=h.count * n) for h in member_hits]
            ranges.add(r)
    if not hits:
        return None, []
    return (ranges.pop() if len(ranges) == 1 else None), hits


def _crew_target(chaos, obj, t):
    """(Range, Dmg) of the crew on target t (_crew_hits). Dmg: each kind of gun with its head count, "40 [40/s] \xd74",
    "5.5 [64/s] \xd76 + 40 [40/s] \xd74"; one lone member without "\xd71"; None when no member has a Dmg of its own on
    t (hits_text)."""
    rng, hits = _crew_hits(chaos, obj, t)
    return rng, hits_text(hits)


def _blast(chaos, obj):
    """What a suicide unit does when it goes off: its death weapons that work from the start (FireWeaponWhenDeadBehavior
    with StartsActive; a RequiredStatus only when the starting rider gives it, Chaos's Combat Bike and its terrorist)
    plus the most any SlowDeathBehavior's weapons do. 0 when nothing does damage (the Battle Dozer's crush stand-in,
    deaths that only create objects)."""
    status = {w[3].upper() for w in _riders(chaos, obj) if len(w) > 3}
    ok = lambda d: set((d.get("RequiredStatus") or "").upper().split()) <= status
    total = 0.0
    for f in modules(chaos, obj, "FireWeaponWhenDeadBehavior"):
        if _starts_active(f) and ok(dict(f)):
            total += sum(_harm(chaos, w) for w in (dict(f).get("DeathWeapon") or "").split()[:1])
    slow = [sum(_harm(chaos, v.split()[1]) for k, v in f if k == "Weapon" and len(v.split()) > 1)
            for f in modules(chaos, obj, "SlowDeathBehavior") if ok(dict(f))]
    return total + max(slow, default=0.0)


def _blast_parts(chaos, obj):
    """[(weapon, harm)] of what _blast adds up: the active death weapons, then the SlowDeathBehavior group with the
    largest total (the first on a tie). For the blast's damage type (_main_kind)."""
    status = {w[3].upper() for w in _riders(chaos, obj) if len(w) > 3}
    ok = lambda d: set((d.get("RequiredStatus") or "").upper().split()) <= status
    parts = [(w, _harm(chaos, w)) for f in modules(chaos, obj, "FireWeaponWhenDeadBehavior")
             if _starts_active(f) and ok(dict(f)) for w in (dict(f).get("DeathWeapon") or "").split()[:1]]
    groups = [[(v.split()[1], _harm(chaos, v.split()[1])) for k, v in f if k == "Weapon" and len(v.split()) > 1]
              for f in modules(chaos, obj, "SlowDeathBehavior") if ok(dict(f))]
    return parts + max(groups, key=lambda g: sum(h for _w, h in g), default=[])


def _shot(dmg):
    return str(int(dmg + 0.5)) if dmg >= 10 or dmg == int(dmg) else f"{dmg:.1f}"


def _creates_objects(chaos, weapon):
    """Whether the weapon's shot creates objects (FireOCL / ProjectileDetonationOCL): its damage is then done by what
    it creates (Chaos's Flak Trooper: random flak bursts), not by its own damage-1 placeholder."""
    return any((_weapon(chaos, weapon, k) or "").split()[:1] for k in ("FireOCL", "ProjectileDetonationOCL"))


# one source of damage numbers for the tooltips and the Unit Lookup page (2026-12-03 Unit Lookup design): shot =
# damage per shot (a suicide unit's blast), per_second = the tooltip's [x/s] or None, per_trip = damage in one go when
# there is no per second (shot x max(1, ClipSize), or the blast), kind = damage type, count = head count (crews)
Hit = collections.namedtuple("Hit", "shot per_second per_trip kind count")


def _weapon_hit(chaos, weapon, dmg, kind):
    """The Hit of dmg per shot with the weapon's timing."""
    per_second = _per_second(chaos, weapon, dmg)
    clip = int(_number(_weapon(chaos, weapon, "ClipSize")) or 0)
    return Hit(dmg, per_second, None if per_second else dmg * max(1, clip), kind, 1)


def _hit_text(h):
    return _shot(h.shot) + (f" [{h.per_second}/s]" if h.per_second else "")


def hits_text(hits):
    """The Dmg text of hits: one gun "60 [30/s]" (or "100" without a per second); a crew each kind of gun with its
    head count, "40 [40/s] \xd74", "5.5 [64/s] \xd76 + 40 [40/s] \xd74" (hits that read the same merge, first seen
    first), one lone member without "\xd71"; None for no hits."""
    groups = {}
    for h in hits:
        groups[_hit_text(h)] = groups.get(_hit_text(h), 0) + h.count
    if not groups:
        return None
    if list(groups.values()) == [1]:
        return next(iter(groups))
    return " + ".join(f"{text} \xd7{n}" for text, n in groups.items())


def _target(chaos, obj, t, crew=True, turret=True):
    """(Range, Dmg) of one (non-stub) object on target t: target_hits as the tooltip shows it (hits_text)."""
    rng, hits = target_hits(chaos, obj, t, crew, turret)
    return rng, hits_text(hits)


def target_hits(chaos, obj, t, crew=True, turret=True):
    """(Range, [Hit]) of one (non-stub) object on target t (HIT_AIR / HIT_GROUND): Range a number or None, the hits
    whose text (hits_text) is the tooltip's Dmg: "<per shot> [<per second>/s]", "<per shot>" when the weapon does not
    reload on its own (jets fly home to rearm) or Chaos gives it no time per shot, or [] (2026-12-02 per-target design).
    The gun is _gun's. Without one, the built-in turret's line on t (its own rules, no crew, one level; Chaos's E100
    and its flak platform). Chaos's stand-ins (2026-12-02 in-game round): a gun of KILL_DAMAGE or more is a suicide
    unit's, which shows its blast once (_blast); one of PLACEHOLDER_DAMAGE or less is replaced by what does its job on
    t (_stand_in_job). No Dmg of its own on t: the crew's Range and hits (_crew_hits, unless crew is False). Last, a
    damage-1 gun nothing replaces counts as itself when it does at least 1 a second (Chaos's Red Guard), but not a
    garrison clearer (KILL_GARRISONED) nor a gun whose shot creates objects (_creates_objects). Per second counts the
    aim before firing (PreAttackDelay) and is left out when it rounds to 0. Base values only: no splash, armor,
    bonuses, veterancy or spin-up (2026-12-01 tooltip damage design)."""
    weapon = _gun(chaos, obj, t)
    built_in = _turret(chaos, obj) if turret and not weapon else None
    if built_in:
        got = target_hits(chaos, built_in, t, crew=False, turret=False)
        if got != (None, []):
            return got
    rng = _number(_weapon(chaos, weapon, "AttackRange")) if weapon else None
    dmg = _primary_damage(chaos, weapon)
    if weapon and dmg >= KILL_DAMAGE:
        blast = _blast(chaos, obj)
        return rng, ([Hit(blast, None, blast, _main_kind(chaos, _blast_parts(chaos, obj)), 1)] if blast else [])
    if weapon and dmg > PLACEHOLDER_DAMAGE:
        return rng, [_weapon_hit(chaos, weapon, dmg, damage_kind(chaos, weapon))]
    job = _stand_in_job(chaos, obj, weapon, t) if weapon else None
    if job:
        return rng, [_weapon_hit(chaos, *job)]
    if crew:
        got = _crew_hits(chaos, obj, t)
        if got[1]:
            return got
    if (weapon and dmg >= PLACEHOLDER_DAMAGE and not _creates_objects(chaos, weapon)
            and (_weapon(chaos, weapon, "DamageType") or "").upper().split()[:1] != ["KILL_GARRISONED"]):
        hit = _weapon_hit(chaos, weapon, dmg, damage_kind(chaos, weapon))
        if hit.per_second:
            return rng, [hit]
    return rng, []


def damage(chaos, obj, t, crew=True):
    """The Dmg field of one (non-stub) object on target t, or None (see _target)."""
    return _target(chaos, obj, t, crew)[1]


def _dmg_text(chaos, weapon, dmg):
    """dmg per shot with the weapon's timing: "<per shot> [<per second>/s]", or "<per shot>" (see damage)."""
    per_second = _per_second(chaos, weapon, dmg)
    return f"{_shot(dmg)} [{per_second}/s]" if per_second else _shot(dmg)


def _per_second(chaos, weapon, dmg):
    """dmg per shot as damage per second with the weapon's timing, the tooltip's [x/s]; None when the weapon does not
    reload on its own (jets fly home to rearm), Chaos gives it no time per shot, or it rounds to 0 (never "[0/s]")."""
    delay = _weapon(chaos, weapon, "DelayBetweenShots") or ""
    pair = {k.lower(): float(v) for k, v in re.findall(r"(?i)\b(min|max)\s*:\s*(\d+(?:\.\d+)?)", delay)}
    if "min" in pair and "max" in pair:
        delay_ms, step = (pair["min"] + pair["max"]) / 2, (_frames(pair["min"]) + _frames(pair["max"])) / 2
    else:
        delay_ms = _number(delay) or 0.0
        step = _frames(delay_ms)
    clip = int(_number(_weapon(chaos, weapon, "ClipSize")) or 0)
    reload_ms = _number(_weapon(chaos, weapon, "ClipReloadTime")) or 0.0
    auto = (_weapon(chaos, weapon, "AutoReloadsClip") or "Yes").split()[0].upper()
    # the aim before firing (Weapon.cpp getPreAttackDelay): before every shot by default, once a clip for PER_CLIP
    # (every shot when there is no clip), once a target for PER_ATTACK (no effect on a long fight)
    aim_ms = _number(_weapon(chaos, weapon, "PreAttackDelay")) or 0.0
    aim_type = (_weapon(chaos, weapon, "PreAttackType") or "PER_SHOT").split()[0].upper()
    aims = 0 if aim_type == "PER_ATTACK" or aim_ms <= 0 else 1 if aim_type == "PER_CLIP" and clip > 0 else max(1, clip)
    own_cycle = (delay_ms if clip <= 0 else (clip - 1) * delay_ms + reload_ms) + aims * aim_ms
    if auto in ("NO", "RETURN_TO_BASE") or own_cycle <= 0:
        return None
    step = max(1, step)                                   # the engine fires at most once per frame
    cycle = (step if clip <= 0 else (clip - 1) * step + max(1, _frames(reload_ms))) + aims * _frames(aim_ms)
    return int(dmg * max(1, clip) * LOGIC_FPS / cycle + 0.5) or None


def _unit_numbers(chaos, obj):
    """{field: value} of HP, Speed, Power, each target's Range and Dmg and who is Inside (NUMBER_KEYS) for one
    (non-stub) object; None where it cannot be read or Power is 0 (Dmg and Inside already text)."""
    out = {"HP": _number(_first(chaos.ini["Object"], obj, "MaxHealth"))}
    loco = _own_or_parent(chaos, obj, _normal_locomotor)
    out["Speed"] = _number(_first(chaos.ini["Locomotor"], loco, "Speed")) if loco else None
    out["Power"] = _number(_first(chaos.ini["Object"], obj, "EnergyProduction")) or None   # units count too
    for label, t in TARGETS:
        out[label + " Range"], out[label + " Dmg"] = _target(chaos, obj, t)
    out["Inside"] = _inside_text(chaos, obj)
    return out


TOP_LINE = ("HP", "Speed", "Power", "Build")   # the unit, then one line per target (user's pick B, 2026-12-02);
                                               # Power signed, everywhere it is not 0 (user, 2026-12-02)
NUMBER_KEYS = TOP_LINE + tuple(f"{label} {k}" for label, _t in TARGETS for k in ("Range", "Dmg")) + ("Inside",)


def _secs(x):
    """Seconds as the tooltips show them: whole ("8s") or with one decimal ("7.5s")."""
    return f"{x:.0f}s" if x == int(x) else f"{x:.1f}s"


def numbers(chaos, obj):
    """{"HP", "Speed", "Power", "Build", "Ground Range", "Ground Dmg", "Air Range", "Air Dmg", "Inside": formatted
    value} of what can be read for a build button's object, in that order (NUMBER_KEYS); a value that cannot be read
    is left out, Power also when it is 0, and it is signed ("+5" makes power, "-10" uses it). Range and
    Dmg per target: see _target. A build stub (BuildVariations) keeps its own Build and takes every other field only
    where every variation gives the same value."""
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
    for k in NUMBER_KEYS:
        x = got[k]
        if x is None:
            continue
        if k == "Build":
            out[k] = _secs(x)
        elif k == "Power":
            out[k] = f"{int(x):+d}"
        elif k.endswith("Dmg") or k == "Inside":
            out[k] = x
        else:
            out[k] = str(int(x + 0.5))
    return out


TIP_LINE_MAX = 58   # characters that fit one tooltip line at the user's 2560x1600 (2026-12-01 tooltip damage design)

# docs/superpowers/specs/2026-12-06-cameo-names-stealth-seats-design.md: how many fit inside, and how many you may have
CAPACITY_KEYS = ("Seats", "Garrison", "Max")
_SEATS = {"transportcontain": ("Seats", "Slots"), "helixcontain": ("Seats", "Slots"),
          "internethackcontain": ("Seats", "Slots"), "garrisoncontain": ("Garrison", "ContainMax")}
_NO_SEATS = {"overlordcontain", "riderchangecontain", "healcontain"}   # an add-on / turret slot, the rider, healing
_PASSENGERS = {"INFANTRY", "VEHICLE", "MONEY_HACKER"}   # who may enter for Seats to count; hackers: Internet Center


def _count(text):
    """A whole number above 0 as text, else None."""
    w = (text or "").split()
    return str(int(w[0])) if w and w[0].isdigit() and int(w[0]) > 0 else None


def _unit_capacity(chaos, o):
    out = {}
    for name, f in contains(chaos, o):
        kind = name.lower()
        if kind in _NO_SEATS:
            continue
        if kind == "tunnelcontain":                    # every tunnel of a player shares one capacity
            n = _count(chaos.game_data("MaxTunnelCapacity"))
            if not n:
                raise ValueError(f"{o}: TunnelContain, but GameData.ini sets no MaxTunnelCapacity")
            label, n = "Seats", f"{n} shared"
        elif kind in _SEATS:
            label, field = _SEATS[kind]
            allow = set(f.get("AllowInsideKindOf", "").upper().split())
            n = _count(f.get(field))
            if not n or (allow and not allow & _PASSENGERS):   # a turret / add-on slot (can_hit's rule)
                continue
        else:
            raise ValueError(f"{o}: contain kind {name} has no Seats rule (2026-12-06 design): decide one")
        if "Seats" not in out and "Garrison" not in out:                   # the first one that counts
            out[label] = n
    n = _count(_first(chaos.ini["Object"], o, "MaxSimultaneousOfType"))   # DeterminedBySuperweaponRestriction: none
    if n:
        out["Max"] = n
    return {k: out[k] for k in CAPACITY_KEYS if k in out}


def capacity(chaos, obj):
    """{"Seats", "Garrison", "Max": text} in that order (CAPACITY_KEYS), e.g. {"Seats": "10"}, {"Seats": "10 shared"}
    (a Tunnel Network), {"Garrison": "5", "Max": "1"}: Seats from a transport / helicopter / Internet Center contain,
    Garrison from a garrison, only where infantry or vehicles may enter; Max from MaxSimultaneousOfType. {} for a
    missing object. A contain kind with no rule raises ValueError, so a new kind gets a decision. A build stub keeps the
    fields every variation gives the same value (like numbers)."""
    OB = chaos.ini["Object"]
    if (obj or "").lower() not in OB:
        return {}
    variations = (_first(OB, obj, "BuildVariations") or "").split()
    if not variations:
        return _unit_capacity(chaos, obj)
    each = [_unit_capacity(chaos, v) for v in variations]
    return {k: each[0][k] for k in CAPACITY_KEYS if k in each[0] and all(e.get(k) == each[0][k] for e in each)}


_capacity = capacity   # numbers_lines' keyword argument has the same name


def numbers_lines(chaos, obj, without=(), capacity=False):
    """The numbers as lines (2026-12-02 per-target design, user's pick B): the unit, "HP 300 . Speed 40 . Build 8s"
    (with "Power -2" before Build when it uses or makes power, 2026-12-02),
    then one line per target it can hit when built, ground first, "Ground: Range 150 . Dmg 15 [38/s]" / "Air: Range
    350 . Dmg 12 [30/s]" (DOT between fields); one "Ground + Air:" line when both would read the same. A line with
    nothing to show is left out, [] when nothing can be read. A target line longer than TIP_LINE_MAX (a squad of
    three kinds of gun) puts Dmg on a line of its own, so the game does not wrap it at a random spot. Last, the
    soldiers it comes with, named without damage: "Inside: Missile Defender \xd72" (user, 2026-12-02). Top-line fields
    named in `without` are left out (Contra: its own "Power Required: N" line already says Power, 2026-12-03).
    With `capacity`, Seats / Garrison / Max (capacity()) end the top line, or go on a line of their own right after it
    when the line would pass TIP_LINE_MAX (2026-12-06); off by default, because Unit Lookup reads these lines."""
    got = numbers(chaos, obj)
    top = DOT.join(f"{k} {got[k]}" for k in TOP_LINE if k in got and k not in without)
    fields = {label: [f"{k} {got[f'{label} {k}']}" for k in ("Range", "Dmg") if f"{label} {k}" in got]
              for label, _t in TARGETS}
    if fields["Ground"] and fields["Ground"] == fields["Air"]:
        rows = [("Ground + Air", fields["Ground"])]
    else:
        rows = [(label, fields[label]) for label, _t in TARGETS if fields[label]]
    lines = [top] if top else []
    cap = DOT.join(f"{k} {v}" for k, v in _capacity(chaos, obj).items()) if capacity else ""
    if cap and top and len(top + DOT + cap) <= TIP_LINE_MAX:
        lines[0] = top + DOT + cap
    elif cap:
        lines.insert(1 if top else 0, cap)
    for label, row in rows:
        line = f"{label}: " + DOT.join(row)
        if len(line) > TIP_LINE_MAX and row[-1].startswith("Dmg "):
            lines += [(f"{label}: " + DOT.join(row[:-1])).rstrip(), row[-1]]
        else:
            lines.append(line)
    if "Inside" in got:                       # the soldiers it comes with, named only (user, 2026-12-02)
        lines.append(f"Inside: {got['Inside']}")
    return lines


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
            fire = _fires_out(name, f)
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


# ---------------------------------------------------------------- stealth badge (2026-12-06 stealth + seats design)

def _yes(fields, key, default):
    """A Yes/No module field by its first word, any case; `default` when the field is missing."""
    words = (fields.get(key) or "").split()
    return words[0].lower() == "yes" if words else default


# Unit shapes a detector may reveal: infantry, a ground vehicle, an aircraft (Chaos and Contra aircraft are VEHICLE too)
_UNIT_SHAPES = ({"INFANTRY"}, {"VEHICLE"}, {"VEHICLE", "AIRCRAFT"})


def _sees_units(f):
    """A StealthDetectorUpdate that can reveal some stealthed unit: it reveals an object only with every
    ExtraRequiredKindOf kind and none of ExtraForbiddenKindOf (Object::isKindOfMulti), so MINE / DEMOTRAP / OBSTACLE
    detectors (every Dozer and Worker, Colonel Burton) see no units. Aircraft-only or infantry-only ones count (user,
    2026-12-06 final review: "Keep eye")."""
    need = set((f.get("ExtraRequiredKindOf") or "").upper().split())
    never = set((f.get("ExtraForbiddenKindOf") or "").upper().split())
    return any(need <= shape and not never & shape for shape in _UNIT_SHAPES)


def _stealth_pair(chaos, o, rider_depth):
    """[detect, hide] of one (non-stub) object."""
    detect = [dict(m) for m in modules(chaos, o, "StealthDetectorUpdate")]
    stealth = [dict(m) for m in modules(chaos, o, "StealthUpdate")]
    seeing = [f for f in detect if _sees_units(f)]
    eye = ("now" if any(not _yes(f, "InitiallyDisabled", False) for f in seeing) else
           "later" if seeing else "off")
    ghost = "off"
    if stealth:
        s = stealth[0]
        rider = next(((f.get("InitialPayload") or "").split()[:1] for name, f in contains(chaos, o)
                      if name.lower() == "riderchangecontain" and f.get("InitialPayload")), [])
        if _yes(s, "UseRiderStealth", False) and rider:  # the rider decides (StealthUpdate::calcStealthOwner)...
            if rider_depth > 0:
                ghost = (stealth_levels(chaos, rider[0], rider_depth - 1) or ("off", "off"))[1]
        elif _yes(s, "GrantedBySpecialPower", False):   # ...else the object's own rules; only from a General's Power
            ghost = "later"
        elif _yes(s, "InnateStealth", True):            # StealthUpdateModuleData: m_innateStealth = true
            ghost = "now"
        elif modules(chaos, o, "StealthUpgrade"):
            ghost = "later"
    return [eye, ghost]


def stealth_levels(chaos, obj, rider_depth=1):
    """(detect, hide), each "now", "later" or "off": the eye (a StealthDetectorUpdate; later when InitiallyDisabled)
    and the ghost (a StealthUpdate: innate now, from an upgrade or a General's Power later, a rider vehicle its
    starting rider's; disguises count). None when both are off, the object is missing, or a build stub's variations
    disagree (like can_hit)."""
    OB = chaos.ini["Object"]
    if (obj or "").lower() not in OB:
        return None

    def one(o):
        if o.lower() not in OB:
            return "missing"
        pair = _stealth_pair(chaos, o, rider_depth)
        return None if pair == ["off", "off"] else tuple(pair)
    variations = (_first(OB, obj, "BuildVariations") or "").split()
    got = {one(v) for v in variations} if variations else {one(obj)}
    pair = got.pop() if len(got) == 1 else None
    return None if pair == "missing" else pair


def low_power(chaos, obj):
    """True when the object switches off as its player's power runs low: KindOf POWERED (Player::onPowerBrownOutChange
    -> iterateObjects(doPowerDisable) sets DISABLED_UNDERPOWERED; superweapon timers pause), else False. None when the
    object is missing or a build stub's variations disagree (like stealth_levels; 2026-12-16 low-power design)."""
    OB = chaos.ini["Object"]
    if (obj or "").lower() not in OB:
        return None

    def one(o):
        if o.lower() not in OB:
            return "missing"
        return "POWERED" in (_first(OB, o, "KindOf") or "").upper().split()
    variations = (_first(OB, obj, "BuildVariations") or "").split()
    got = {one(v) for v in variations} if variations else {one(obj)}
    power = got.pop() if len(got) == 1 else None
    return None if power == "missing" else power


POWER_COMMANDS = ("SPECIAL_POWER", "SPECIAL_POWER_FROM_SHORTCUT", "SPECIAL_POWER_CONSTRUCT",
                  "SPECIAL_POWER_CONSTRUCT_FROM_SHORTCUT")


def _power(d):
    """A power button's power, as the engine reads it: the first word of `SpecialPower` (INI::parseSpecialPowerTemplate;
    Chaos's GPS Scrambler buttons name three); None for any other button."""
    words = (d.get("SpecialPower") or "").split() if d.get("Command") in POWER_COMMANDS else []
    return words[0] if words else None


def cooldown_text(ms):
    """A power's ReloadTime as its tooltip line (2026-12-02, the user's word "Cooldown"): seconds under a minute
    ("Cooldown 7.5s"), else minutes and seconds ("Cooldown 3:00"); None when it does not wait."""
    if not ms or ms <= 0:
        return None
    s = ms / 1000
    if s < 60:
        return "Cooldown " + _secs(s)
    whole = int(s + 0.5)
    return f"Cooldown {whole // 60}:{whole % 60:02d}"


def button_lines(chaos, d, users=()):
    """The lines a button's tooltip gets under its text, from its CommandButton fields `d`: a build button its object's
    numbers, a power button its Cooldown, an upgrade button its Research time (2026-12-02 cooldown design), a weapon
    switch / fire button its weapon's line over the units `users` that carry it (weapon_lines, 2026-12-03); [] when
    there is nothing to show (no wait, no time, a missing power or upgrade, no line, any other button)."""
    command = d.get("Command")
    if command in WEAPON_COMMANDS:
        return weapon_lines(chaos, d, list(users))
    unit = unit_object(chaos, d)
    if command in BUILD or unit:
        return numbers_lines(chaos, unit, capacity=True) if unit else []
    if command in POWER_COMMANDS:
        line = cooldown_text(_number(_first(chaos.ini["SpecialPower"], _power(d), "ReloadTime")))
        return [line] if line else []
    if command in UPGRADES:
        t = _number(_first(chaos.ini["Upgrade"], d.get("Upgrade"), "BuildTime"))
        return [f"Research {_secs(t)}"] if t and t > 0 else []
    return []


# ---------------------------------------------------------------- weapon buttons (2026-12-03)

# docs/superpowers/specs/2026-12-03-tooltip-weapon-buttons-design.md: a weapon switch / fire button shows the weapon its
# slot picks, as a build tooltip's target line, "a \xbb b" where the full upgrades change a number (the user's pick).
WEAPON_COMMANDS = ("SWITCH_WEAPON", "FIRE_WEAPON")
UPGRADE_FLAGS = frozenset({"PLAYER_UPGRADE", "CRATEUPGRADE_ONE", "CRATEUPGRADE_TWO"})   # bought, Salvage crates 1, 2
VETERANCY = frozenset({"HERO", "VETERAN", "ELITE"})                                     # never an upgrade, never shown


def button_users(chaos):
    """{button lower-case: sorted (object name, rider weapon-set flag)} of the units that carry the button: through
    their command sets (every field whose key starts with CommandSet, upgrade command sets included; flag "", the
    unit as built), or through a rider (a RiderChangeContain RiderN line's command set: Jarmen Kell on a combat bike;
    flag that rider's weapon-set flag). Cutscene and minigame units (CINE_..., Minigame...) left out."""
    held = {key: {v.lower() for _k, v in _fields(cs["lines"])} for key, cs in chaos.ini["CommandSet"].items()}
    out = collections.defaultdict(set)
    for o in chaos.ini["Object"].values():
        if o["name"].lower().startswith(("cine_", "minigame")):
            continue
        sets = [(v.split()[0], "") for k, v in _fields(o["lines"]) if k.startswith("CommandSet") and v.split()]
        sets += [(w[4], w[2].upper()) for name, f in contains(chaos, o["name"]) if name.lower() == "riderchangecontain"
                 for k, v in f.items() if re.fullmatch(r"Rider\d+", k, re.I) for w in [v.split()] if len(w) >= 5]
        for command_set, rider in sets:
            for button in held.get(command_set.lower(), ()):
                out[button].add((o["name"], rider))
    return {k: sorted(v) for k, v in out.items()}


def _slot(s, slot):
    """The set's weapon in that slot, also one it fires only on order (AutoChooseSources NONE), or None."""
    return s.weapons.get(slot) or (s.ordered or {}).get(slot)


def _reachable_upgrades(chaos, obj):
    """The UPGRADE_FLAGS the object can get: PLAYER_UPGRADE from a WeaponSetUpgrade module (the engine's only setter,
    WeaponSetUpgrade.cpp), the Salvage crate levels with KindOf WEAPON_SALVAGER (SalvageCrateCollide.cpp). The
    Enforcer's PLAYER_UPGRADE set without the module is never used."""
    out = {"PLAYER_UPGRADE"} if modules(chaos, obj, "WeaponSetUpgrade") else set()
    if "WEAPON_SALVAGER" in (_first(chaos.ini["Object"], obj, "KindOf") or "").upper().split():
        out |= {"CRATEUPGRADE_ONE", "CRATEUPGRADE_TWO"}
    return out


def slot_weapons(chaos, obj, slot, rider=""):
    """(weapon when built, weapon fully upgraded) in the object's slot (PRIMARY / SECONDARY / TERTIARY), or (None,
    None). Start: the slot of the set it is built with (now_set; with a rider weapon-set flag, that rider's plain
    set), else of the first such set that has it (a button that needs an upgrade first). Full: among the sets with
    the start's other conditions and only upgrades the unit can get (_reachable_upgrades), the one with the most
    UPGRADE_FLAGS, Salvage crate level two over level one, the first on a tie. Veterancy sets never count."""
    sets = [s for s in weapon_sets(chaos, obj) if not s.conditions & VETERANCY]
    if rider:
        sets = [s for s in sets if s.conditions - UPGRADE_FLAGS == {rider.upper()}]
        now = next((s for s in sets if s.conditions == {rider.upper()}), None)
    else:
        now = now_set(chaos, obj)
    start = now if now in sets and _slot(now, slot) else next((s for s in sets if _slot(s, slot)), None)
    if not start:
        return None, None
    rest, can = start.conditions - UPGRADE_FLAGS, _reachable_upgrades(chaos, obj)
    same = [s for s in sets if s.conditions - UPGRADE_FLAGS == rest and _slot(s, slot)
            and (s == start or s.conditions & UPGRADE_FLAGS <= can)]
    full = max(same, key=lambda s: (len(s.conditions & UPGRADE_FLAGS), "CRATEUPGRADE_TWO" in s.conditions))
    return _slot(start, slot), _slot(full, slot)


ARROW = " \xbb "     # the user's pick "\xbb with spaces"; Latin-1 0xBB, as Generals.str holds no real arrow
ANTI_FIELDS = ("AntiGround", "AntiAirborneVehicle", "AntiAirborneInfantry", "AntiSmallMissile", "AntiProjectile",
               "AntiBallisticMissile", "AntiMine", "AntiParachute")
ANYWHERE = 100000    # an AttackRange this long means anywhere (carrier launch, Tech Airport call-ins, radio jammer)
WeaponLine = collections.namedtuple("WeaponLine", "kind label range shot per_second")


def arrow(a, b):
    """A field when built and fully upgraded: "a \xbb b", a alone when they agree or b is missing, None without a."""
    if a is None:
        return None
    return str(a) if b is None or b == a else f"{a}{ARROW}{b}"


def _can_aim(chaos, weapon):
    """Whether the weapon can aim at anything: some Anti... field reads Yes (engine defaults: AntiGround Yes, the
    others No). Chaos's hold-fire dummies set them all to No."""
    def yes(field):
        w = (_weapon(chaos, weapon, field) or "").split()[:1]
        return (w[0].lower() if w else "yes" if field == "AntiGround" else "no") == "yes"
    return any(yes(f) for f in ANTI_FIELDS)


def _lands(chaos, weapon):
    """Whether the weapon's shell creates objects or fires a weapon when it lands (CreateObjectDie,
    FireWeaponWhenDeadBehavior: Chaos's siege soldier flare and mine shells), unlike a dummy shell."""
    shell = (_weapon(chaos, weapon, "ProjectileObject") or "").split()[:1]
    return bool(shell) and any(modules(chaos, shell[0], m) for m in ("CreateObjectDie", "FireWeaponWhenDeadBehavior"))


def weapon_info(chaos, weapon, aims):
    """The weapon's WeaponLine, or None when it gets no line. An attack (hits ground or air, damage above
    PLACEHOLDER_DAMAGE and below KILL_DAMAGE): kind "attack", its target label, Range, Dmg per shot and per second (as
    _dmg_text). Else Range only (the user's pick for odd weapons) when the button aims (`aims`), the weapon can aim at
    something (_can_aim), does something (damage above PLACEHOLDER_DAMAGE, objects created by the shot or its shell)
    and is no suicide. Range is rounded; left out when missing or 0. A weapon that reaches ANYWHERE gets no line: a
    call-in whose shot only stands in for what it calls (the carrier's launch, the Tech Airport's paratroopers and
    air strike, Dmg 10 on the stand-in)."""
    rng = _number(_weapon(chaos, weapon, "AttackRange"))
    if rng is not None and rng >= ANYWHERE:
        return None
    rng = int(rng + 0.5) if rng is not None and int(rng + 0.5) >= 1 else None
    dmg = _primary_damage(chaos, weapon)
    air, ground = hits(chaos, weapon)
    if (air or ground) and PLACEHOLDER_DAMAGE < dmg < KILL_DAMAGE:
        shot, _sp, per_second = _dmg_text(chaos, weapon, dmg).partition(" [")
        return WeaponLine("attack", "Ground + Air" if air and ground else "Air" if air else "Ground", rng, shot,
                          per_second[:-3] or None)
    does = dmg > PLACEHOLDER_DAMAGE or _creates_objects(chaos, weapon) or _lands(chaos, weapon)
    if aims and rng is not None and dmg < KILL_DAMAGE and does and _can_aim(chaos, weapon):
        return WeaponLine("range", None, rng, None, None)
    return None


def weapon_lines(chaos, d, users):
    """The tooltip line of a weapon switch / fire button (CommandButton fields `d`) carried by `users`, (object name,
    rider weapon-set flag or "") pairs as button_users gives them:
    "Ground: Range 350 \xb7 Dmg 35 \xbb 53 [30 \xbb 45/s]" or "Range 175" (2026-12-03 weapon-button design). Each unit
    with a weapon in the button's slot gives its line when built \xbb fully upgraded (slot_weapons); an upgrade that
    changes the kind or target gives the start alone. Fields are kept only where every unit agrees; [] when a unit's
    weapon gets no line, when no unit has the slot, or when nothing agrees. Over TIP_LINE_MAX, Dmg goes on its own
    line, as in the build tooltips."""
    slot = (d.get("WeaponSlot") or "PRIMARY").split()[0].upper()
    aims = d.get("Command") == "SWITCH_WEAPON" or any(o.upper().startswith("NEED_TARGET")
                                                      for o in (d.get("Options") or "").split())
    each = []
    for obj, rider in users:
        start, full = slot_weapons(chaos, obj, slot, rider)
        if not start:
            continue
        a = weapon_info(chaos, start, aims)
        if a is None:
            return []
        b = weapon_info(chaos, full, aims)
        if b is None or (b.kind, b.label) != (a.kind, a.label):
            b = a
        each.append((a.kind, a.label) + tuple(arrow(x, y) for x, y in zip(a[2:], b[2:])))
    if not each:
        return []
    kind, label, rng, shot, per_second = (f[0] if all(x == f[0] for x in f) else None for f in zip(*each))
    if kind is None:
        return []
    row = ([f"Range {rng}"] if rng else []) + ([f"Dmg {shot}" + (f" [{per_second}/s]" if per_second else "")]
                                              if shot else [])
    if not row:
        return []
    head = f"{label}: " if label else ""
    line = head + DOT.join(row)
    if len(line) > TIP_LINE_MAX and shot and len(row) > 1:
        return [(head + DOT.join(row[:-1])).rstrip(), row[-1]]
    return [line]


TIP_PREFIX = "CCN_TIP:"        # our Generals.str labels: one tooltip text per build, power, upgrade and weapon button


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


RANK_SCIENCE = re.compile(r"^science_(chaos)?rank\d+$", re.I)    # the promotion ranks, never a power's science


def science_cooldowns(chaos):
    """{Science Description label, lower-case: "Cooldown m:ss"} for the General's Powers (promotion) screen, which
    shows a science's text, not its button's (ControlBarPopupDescription.cpp; 2026-12-02 cooldown design). A
    science's cooldowns are those of the powers on used power buttons that require it, or, when none does (levels 2
    and 3), its prerequisite sciences' (ranks skipped, at most 5 deep). One text is shared by every science that
    names it, often of several generals: it gets the line only when all of them lead to one cooldown (Carpet Bomb,
    3:00 for one general and 4:00 for another, gets none)."""
    CB, SP, SC = (chaos.ini[k] for k in ("CommandButton", "SpecialPower", "Science"))
    used = [dict(_fields(CB[k]["lines"])) for k in sorted(_in_used_sets(chaos)) if k in CB]
    by_science = collections.defaultdict(set)
    for d in used:
        power = _power(d)
        ms = _number(_first(SP, power, "ReloadTime")) if power else None
        science = (_first(SP, power, "RequiredScience") or "").lower() if power else ""
        if ms and ms > 0 and science and science != "none":
            by_science[science].add(ms)

    def cooldowns(science, depth=0):
        if science in by_science or depth >= 5:
            return by_science.get(science, set())
        return set().union(*(cooldowns(p, depth + 1) for p in (_first(SC, science, "PrerequisiteSciences") or "")
                             .lower().split() if not RANK_SCIENCE.match(p)))

    users = collections.defaultdict(set)        # Description label -> the sciences that show it
    for s in SC.values():
        label = (_first(SC, s["name"], "Description") or "").lower()
        if label:
            users[label].add(s["name"].lower())
    out = {}
    for d in used:
        if d.get("Command") != "PURCHASE_SCIENCE":
            continue
        for science in (d.get("Science") or "").split():
            label = (_first(SC, science, "Description") or "").lower()
            values = set().union(*(cooldowns(u) for u in users.get(label, ())))
            if label and len(values) == 1:
                out[label] = cooldown_text(values.pop())
    return out


def edit_entries(text, new):
    """The Generals.str text with the quoted text of each label in {label lower-case: text} replaced, every copy of
    it, every other byte unchanged (labels found the way str_entries finds them). KeyError if a label is not there."""
    found = set()

    def swap(m):
        label = m.group(2).lower()
        if label not in new:
            return m.group(0)
        found.add(label)
        return m.group(1) + new[label] + '"'

    out = re.sub(r'^(\s*(\S+)\s*\r?\n\s*")([^"]*)"', swap, text, flags=re.M)
    missing = sorted(set(new) - found)
    if missing:
        raise KeyError(f"labels not found in Generals.str: {missing[:5]}")
    return out


def tooltip_texts(chaos, entries, marked, iconize=None):
    """{button: (our label, text)} for the buttons among entries that have lines to show (button_lines: a build
    button's numbers, a power's Cooldown, an upgrade's Research, a weapon button's weapon) and whose DescriptLabel has
    a text in `marked` ({label lower-case: text}): that text plus the button's own lines. A button with no
    DescriptLabel at all (Chaos's Summon the Balrog) or an empty text (Chaos's "Nada" on some weapon buttons) gets its
    lines alone. Other buttons keep Chaos's label, so no tooltip ever shows the engine's MISSING text. A reader with
    adjust_tip (Contra, 2026-12-03) may change the text and the lines first: a button whose text it changed gets its
    own text even with no lines. `iconize` (the Tactical look's tip_font.iconize, 2026-12-03) then rewrites each of the
    button's own lines, never the mod's text. An upgrade bought for the whole side (PLAYER_UPGRADE) gets its
    "Affects:" line after the others when it reaches any unit (tools/affects.py, 2026-12-17 affects line design)."""
    from tools import affects          # here, not at the top: affects imports unit_lookup, which imports this module
    CB = chaos.ini["CommandButton"]
    users = button_users(chaos)
    plain = getattr(chaos, "without_overlay", None)      # Chaos's own units only: the plant add-on may be off
    reach = affects.upgrade_reach(plain() if plain else chaos)
    adjust = getattr(chaos, "adjust_tip", None)
    out = {}
    for e in entries:
        b = CB.get(e.button.lower())
        d = dict(_fields(b["lines"])) if b else {}
        label = d.get("DescriptLabel")
        if label is not None and label.lower() not in marked:
            continue
        text = marked[label.lower()] if label is not None else None
        lines = button_lines(chaos, d, users.get(e.button.lower(), ()))
        if d.get("Command") == "PLAYER_UPGRADE":
            lines = lines + [line for line in [affects.affects_line(reach.get(e.button.lower(), {}))] if line]
        new, lines = adjust(d, text, lines) if adjust else (text, lines)
        if iconize:
            lines = [iconize(line) for line in lines]
        if lines or new != text:
            out[e.button] = (TIP_PREFIX + e.button,
                             tip_text(new, lines) if new is not None and new.strip() else "\\n".join(lines))
    return out


# ---------------------------------------------------------------- Chaos pictures redrawn in place (2026-11-28)

# A picture shown outside the command bar: the selected unit's portrait (Object SelectPortrait), its own picture in a
# build queue or a transport / bunker (Object ButtonImage), an upgrade's picture in the unit panel or a queue (Upgrade
# ButtonImage). Engine: ControlBar.cpp setPortraitByObject, ControlBarCommand.cpp. CommandButton ButtonImage is not a
# use: buttons get their own named pictures.
# hit: the can-hit badge every portrait / unit use agrees on, else None (name and icon keep their own rule)
# stealth: the stealth tiles every portrait / unit use agrees on, else None (2026-12-06)
# power: the low-power flag every portrait / unit use agrees on, else None (2026-12-16)
Redraw = collections.namedtuple("Redraw", "picture name kind md where hit stealth power", defaults=(None, None, None))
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


def _agreed_name(names):
    """The name every use of a shared picture agrees on: the one name, or the shortest when every other name starts
    with it and a space ("Sturmtiger" for the Sturmtiger and the Sturmtiger Emplacement, 2026-12-19); "" when a use
    has no name or the names differ."""
    if not names or "" in names:
        return ""
    first = min(names, key=len)
    return first if all(n == first or n.startswith(first + " ") for n in names) else ""


# 2026-12-19 vehicle crew design (user: "bro vehicle crew from gla too bro"; pick "Crew only"): a unit whose shared
# picture stays plain because its users' names differ gets its own copies, CCN_<object>_L (portrait) and CCN_<object>
# (unit picture), through a copy of its Chaos file with only those two lines changed. {object: its Chaos file}
OWN_PICTURES = {"GLAInfantryTankCrew": "Data\\INI\\Object\\GLA\\Vanilla\\Infantry\\TankCrew.ini"}
OWN_FIELDS = (("SelectPortrait", "_L"), ("ButtonImage", ""))


class OwnPictureMismatch(ValueError):
    """Chaos changed a unit that gets its own pictures (own_pictures): file gone, object moved, or a picture line
    not there exactly once."""


def own_pictures(chaos, own=None):
    """({archive path: bytes}, {new picture: Chaos's picture}) for OWN_PICTURES (or `own`, {object: Chaos file}):
    each unit's Chaos file, byte for byte but for its SelectPortrait and ButtonImage values, now the new pictures.
    Give both to add_overlay (and ship the files): the redraw step then names the copies like a picture with one user.
    Raises OwnPictureMismatch when the file is not Chaos's, does not define the object once, or holds a picture line
    of it other than once."""
    files, images = {}, {}
    MI = chaos.ini["MappedImage"]
    for obj, path in (OWN_PICTURES if own is None else own).items():
        src = chaos.ini_files.get(path.lower())
        if src is None:
            raise OwnPictureMismatch(f"{path}: no such Chaos INI file")
        lines = bigfile.read_file(*src).decode("latin-1").splitlines(keepends=True)
        heads = [i for i, line in enumerate(lines) if _is_header(_strip(line))]
        mine = [i for i in heads if _is_header(_strip(lines[i])).group(1) in ("Object", "ObjectReskin", "ChildObject")
                and _is_header(_strip(lines[i])).group(2).lower() == obj.lower()]
        if len(mine) != 1:
            raise OwnPictureMismatch(f"{path}: Object {obj} found {len(mine)} times")
        start = mine[0]
        end = next((i for i in heads if i > start), len(lines))
        for field, suffix in OWN_FIELDS:
            pat = re.compile(rf"^(\s*{field}\s*=\s*)(\S+)")
            at = [i for i in range(start + 1, end) if pat.match(_strip(lines[i]))]
            if len(at) != 1 or pat.match(_strip(lines[at[0]])).group(2).lower() not in MI:
                raise OwnPictureMismatch(f"{path}: {obj} has {len(at)} {field} lines (or an unknown picture)")
            old = pat.match(_strip(lines[at[0]])).group(2)
            new = f"CCN_{obj}{suffix}"
            lines[at[0]] = pat.sub(lambda m: m.group(1) + new, lines[at[0]], count=1)
            images[new] = MI[old.lower()]["name"]
        files[path] = "".join(lines).encode("latin-1")
    return files, images


# 2026-12-20 own button art design (user: "is there any unit sharing same pic but different unit? ... generate with
# codex"; picks "Build menu only", "Chaos art first"; the Demolition Jarmen Kell keeps the "Ricardmen Kellos" meme
# picture): build buttons whose picture a differently named unit's button also shows get their own. The unit the
# picture was drawn for keeps it. Codex drew 18 (gpt-6.3-astra; 3 meme versions, the user's picks), kept here at
# 600 x 480; two take Chaos pictures that no button shows. {MappedImage name: file in tools\pictures}
PICTURES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pictures")
ART_SIZE = (600, 480)
OWN_ART = {"OwnArt_FlakTrooper": "ccn_flak_trooper.png", "OwnArt_AdvancedHumvee": "ccn_advanced_humvee.png",
           "OwnArt_CruiseMissileSilo": "ccn_cruise_missile_silo.png",
           "OwnArt_LaserUplinkCannon": "ccn_laser_uplink_cannon.png", "OwnArt_CommandTank": "ccn_command_tank.png",
           "OwnArt_ImmolatorCannon": "ccn_immolator_cannon.png", "OwnArt_AirSupportCenter": "ccn_air_support_center.png",
           "OwnArt_SentinelTower": "ccn_sentinel_tower.png", "OwnArt_RamjetTankHunter": "ccn_ramjet_tank_hunter.png",
           "OwnArt_NuclearWarfareBunker": "ccn_nuclear_warfare_bunker.png", "OwnArt_FireDrill": "ccn_fire_drill.png",
           "OwnArt_PhosphorusDemoTrap": "ccn_phosphorus_demo_trap.png", "OwnArt_AngryMan": "ccn_angry_man.png",
           "OwnArt_WalkingStuka": "ccn_walking_stuka.png", "OwnArt_FrogRocketLauncher": "ccn_frog_rocket_launcher.png",
           "OwnArt_MegaManCannon": "ccn_mega_man_cannon.png", "OwnArt_AntiTankRedoubt": "ccn_anti_tank_redoubt.png",
           "OwnArt_ScudPosition": "ccn_scud_position.png"}
OWN_ART_INI = "Data\\INI\\MappedImages\\TextureSize_512\\zz_CCN_OwnArt.ini"
OWN_ART_TITLE = "; Cameo Names: own button pictures (read by the build only, not shipped)"
_FLAK, _SILO, _CMDT, _KARL = ("OwnArt_FlakTrooper", "OwnArt_CruiseMissileSilo", "OwnArt_CommandTank",
                              "OwnArt_MegaManCannon")
# {button: (the shared Chaos picture it shows, its own picture)}
OWN_BUTTON_PICTURES = {
    "Command_ConstructGLAInfantryFlakTrooper": ("SUStinger", _FLAK),          # Stinger Site keeps it
    "Slth_Command_ConstructGLAInfantryFlakTrooper": ("SUStinger", _FLAK),
    "Salv_Command_ConstructGLAInfantryFlakTrooper": ("SUStinger", _FLAK),
    "Chem_Command_ConstructGLAInfantryFlakTrooper": ("SUToxinStingerSite", _FLAK),
    "Demo_Command_ConstructGLAInfantryFlakTrooper": ("Demo_StingerSite", _FLAK),
    "SupW_Command_ConstructAmericaVehicleBetaHumvee": ("SAHummer", "OwnArt_AdvancedHumvee"),     # Humm-Vee keeps it
    "Command_ConstructAmericaCruiseMissileSilo": ("SAICBM", _SILO),                            # ICBM keeps it
    "Airf_Command_ConstructAmericaCruiseMissileSilo": ("SAICBM", _SILO),
    "Armor_Command_ConstructAmericaCruiseMissileSilo": ("SAICBM", _SILO),
    "Lazr_Command_ConstructAmericaCruiseMissileSilo": ("SAICBM", _SILO),
    "SupW_Command_ConstructAmericaCruiseMissileSilo": ("SAICBM", _SILO),
    "Lazr_Command_ConstructAmericaParticleCannonUplink": ("SAUplink", "OwnArt_LaserUplinkCannon"),  # Particle Cannon
    "Command_ConstructChinaTankCommandTank": ("SNBattlemaster", _CMDT),                         # Battlemaster keeps it
    "Infa_Command_ConstructChinaTankCommandTank": ("SNBattlemaster", _CMDT),
    "Nuke_Command_ConstructChinaTankCommandTank": ("SNBattlemaster", _CMDT),
    "Spec_Command_ConstructChinaTankCommandTank": ("SNBattlemaster", _CMDT),
    "Tank_Command_ConstructChinaTankCommandTank": ("SNBattlemaster", _CMDT),
    "Spec_Command_ConstructChinaVehicleFirestormCannon": ("SNInferno", "OwnArt_ImmolatorCannon"),   # Inferno Cannon
    "Command_ConstructAmericaAirControlCenter": ("SNListeningPost", "OwnArt_AirSupportCenter"),     # Listening Post
    "Command_ConstructAirF_AmericaGuardTower": ("SNListeningPost", "OwnArt_SentinelTower"),
    "Tank_Command_ConstructChinaInfantryTankHunter": ("SNTankHunter", "OwnArt_RamjetTankHunter"),   # Tank Hunter
    "Nuke_Command_ConstructChinaNuclearWarBunker": ("SSChemBunk_L", "OwnArt_NuclearWarfareBunker"),  # Chemical Bunker
    "Command_UnderminerSuperweaponAttack": ("SSFakeStructureDetonation", "OwnArt_FireDrill"),       # Cannon Barrage
    "Command_UnderminerSuperweaponAttackFromShortcut": ("SSFakeStructureDetonation", "OwnArt_FireDrill"),
    "Salv_Command_ConstructGLADemoTrap": ("SSHideBomb", "OwnArt_PhosphorusDemoTrap"),               # Demo Trap
    "Command_Crazy_ConstructGLAAngryMan": ("SUAngryMob", "OwnArt_AngryMan"),                        # Angry Mob
    "Command_Crazy_Demo_ConstructGLAInfantryFanatic": ("SUAngryMob", "SUFanatic"),                  # its unit picture
    "Command_Construct_ChinaVehicleWalkingStuka": ("SUCamel", "OwnArt_WalkingStuka"),               # Camel keeps it
    "Slth_Command_ConstructGLAVehicleScudLauncher": ("SULatrun", "OwnArt_FrogRocketLauncher"),      # Latrun keeps it
    "Command_ConstructGLAKarlGeratSuperweapon": ("SUMortarSite", _KARL),                            # Heavy Mortar
    "Chem_Command_ConstructGLAKarlGeratSuperweapon": ("SUMortarSite", _KARL),
    "Demo_Command_ConstructGLAKarlGeratSuperweapon": ("SUMortarSite", _KARL),
    "Salv_Command_ConstructGLAKarlGeratSuperweapon": ("SUMortarSite", _KARL),
    "Demo_Command_ConstructGLAATSite": ("SURecoillesRifleman", "OwnArt_AntiTankRedoubt"),           # Recoilless Rifleman
    "Demo_Command_ConstructGLAVehicleBRDM1": ("SURoach", "SRBrdm"),          # Flying Roach keeps it; SRBrdm unused
    "Command_ConstructGLASCUDPosition": ("SUScudLauncher", "OwnArt_ScudPosition"),                  # SCUD Launcher
}


class ButtonPictureMismatch(ValueError):
    """Chaos changed a button that gets its own picture (own_button_pictures): button gone, another picture shown,
    or the new picture missing or already shown by a button outside the table."""


def own_button_pictures(chaos, own=None):
    """({archive path: bytes}, {button (lower case): its own picture}) for OWN_BUTTON_PICTURES (or `own`, {button:
    (shared Chaos picture, own picture)}). The files are an overlay for add_overlay, never shipped: one sheet per
    OWN_ART picture used and one MappedImage INI for them, so collect() and the painters cut it like a Chaos picture.
    Raises ButtonPictureMismatch when a button is not Chaos's or no longer shows its shared picture, or when its own
    picture is neither ours nor Chaos's, or is a Chaos picture that a button outside the table shows."""
    table = OWN_BUTTON_PICTURES if own is None else own
    CB, MI = chaos.ini["CommandButton"], chaos.ini["MappedImage"]
    mine = {b.lower() for b in table}
    shown = collections.defaultdict(set)                 # Chaos picture (lower case) -> buttons that show it
    for key, b in CB.items():
        shown[dict(_fields(b["lines"])).get("ButtonImage", "").lower()].add(key)
    buttons = {}
    for button, (shared, new) in table.items():
        b = CB.get(button.lower())
        if b is None:
            raise ButtonPictureMismatch(f"{button}: no such Chaos button")
        pic = dict(_fields(b["lines"])).get("ButtonImage", "")
        if pic.lower() != shared.lower():
            raise ButtonPictureMismatch(f"{button}: shows {pic or 'no picture'}, not {shared}")
        if new not in OWN_ART:
            if new.lower() not in MI:
                raise ButtonPictureMismatch(f"{button}: no picture {new}")
            if shown[new.lower()] - mine:
                raise ButtonPictureMismatch(f"{button}: {new} is also shown by {sorted(shown[new.lower()] - mine)}")
        buttons[button.lower()] = new
    files, ini = {}, [OWN_ART_TITLE, ""]
    for name in sorted({n for n in buttons.values() if n in OWN_ART}):
        with Image.open(os.path.join(PICTURES_DIR, OWN_ART[name])) as im:
            files["Art\\Textures\\" + name + ".tga"] = tga_bytes(im)
        ini += [f"MappedImage {name}", f"  Texture = {name}.tga", f"  TextureWidth = {ART_SIZE[0]}",
                f"  TextureHeight = {ART_SIZE[1]}", f"  Coords = Left:0 Top:0 Right:{ART_SIZE[0]} Bottom:{ART_SIZE[1]}",
                "  Status = NONE", "End", ""]
    files[OWN_ART_INI] = "\r\n".join(ini).encode("latin-1")
    return files, buttons


def collect_redraws(chaos, skipped=()):
    """(redraws, left): Chaos pictures shown as a portrait, unit picture or upgrade picture by an object the player
    can have (built by a button of a used command set, or with a CommandSet) or an upgrade it shows or buys. A picture
    is redrawn only if every use agrees on one non-empty name (_agreed_name); its icon only if every use agrees on one,
    else none (2026-12-19 shared pictures design, user's pick). Otherwise it is left as Chaos drew it (no name rather
    than a wrong one). Skipped buttons' pictures and pictures used by other INI fields disagree (name "")."""
    CB, MI, OB, UP = (chaos.ini[k] for k in ("CommandButton", "MappedImage", "Object", "Upgrade"))
    in_sets = _in_used_sets(chaos)
    buttons = [dict(_fields(b["lines"])) for key, b in CB.items() if key in in_sets]
    built = {d.get("Object", "").lower() for d in buttons if d.get("Command") in BUILD}
    uses, where, hit_of = collections.defaultdict(set), collections.defaultdict(set), collections.defaultdict(set)
    stealth_of, power_of = collections.defaultdict(set), collections.defaultdict(set)

    def add(picture, name, kind, use=None, hit=None, stealth=None, power=None):
        p = (picture or "").lower()
        if p in MI:
            uses[p].add((name, kind))
            if use:
                where[p].add(use)
            if use in ("portrait", "unit"):
                hit_of[p].add(hit)
                stealth_of[p].add(stealth)
                power_of[p].add(power)

    upgrades = {d.get("Upgrade", "").lower() for d in buttons if d.get("Command") in UPGRADES}
    for k in sorted(OB):
        # the game shows the portrait of anything selected (Chaos's dropped Sturmtiger has no CommandSet line: a rider
        # gives it its command bar), so every selectable object counts, not only built ones or those with a CommandSet
        ko = (_first(OB, k, "KindOf") or "").split()
        selectable = "SELECTABLE" in ko and "NO_SELECT" not in ko
        if k not in built and not _first(OB, k, "CommandSet") and not selectable:
            continue
        name, kind, hit = _object_name(chaos, k), chaos.kind(k), can_hit(chaos, k)
        stealth, power = stealth_levels(chaos, k), low_power(chaos, k)
        add(_first(OB, k, "SelectPortrait"), name, kind, "portrait", hit, stealth, power)
        add(_first(OB, k, "ButtonImage"), name, kind, "unit", hit, stealth, power)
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
        name = _agreed_name({n for n, _ in pairs})
        if name:
            kinds = {k for _, k in pairs}
            kind = next(iter(kinds)) if len(kinds) == 1 else ""      # icons disagree: the name alone
            hit = next(iter(hit_of[p])) if len(hit_of[p]) == 1 else None
            stealth = next(iter(stealth_of[p])) if len(stealth_of[p]) == 1 else None
            power = next(iter(power_of[p])) if len(power_of[p]) == 1 else None
            redraws.append(Redraw(MI[p]["name"], name, kind, dict(_fields(MI[p]["lines"])), tuple(sorted(where[p])),
                                  hit, stealth, power))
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
    """One painted cell per (picture, name, icon kind, can-hit badge, stealth tiles, low-power flag) of an Entry or
    Redraw."""
    return x.picture.lower(), x.name, x.kind, x.hit, x.stealth, x.power


def build_files(chaos, style="modern", hd_archive=None):
    """({archive path: bytes}, entries, skipped, redraws, left) for the add-on in the given look ("modern", "classic"
    or "tactical"). All looks give the same INI files and only the picture sheets differ, but for Tactical's
    Generals.str, whose own lines and marks carry its tooltip font's icons (tip_font). Button cells come first in a
    fixed order (CCN_CameoNames.ini does not change when redraws are added); a redraw reuses a button's cell when
    picture, name and icon match, else gets a new cell after them. "live" is the look whose names the game draws
    itself (build_live_files): no name sheets, no redraws; hd_archive (Vanguard's HD picture archive) is its alone."""
    if style == "live":
        return build_live_files(chaos, hd_archive)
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
        sheets[s].paste(painter(chaos.picture(e.md), e.name, e.kind, e.hit, e.stealth, e.power), (x, y))
    files = {"Art\\Textures\\" + sheet_name(i): tga_bytes(img) for i, img in enumerate(sheets)}
    title = getattr(chaos, "TITLE", None)          # Contra's add-on names itself; Chaos's titles stay byte for byte
    buttons_title = f"; {title}: button pictures with their name (generated, do not edit)" if title else BUTTONS_TITLE
    redraw_title = (f"; {title}: {title.split()[0]} pictures redrawn with their name (generated, do not edit)"
                    if title else REDRAW_TITLE)
    files[IMAGES_INI] = mapped_images_ini([(names[k], *pos[k]) for k in button_keys], buttons_title).encode("latin-1")
    files[REDRAW_INI] = mapped_images_ini([(r.picture, *pos[cell_key(r)]) for r in redraws],
                                          redraw_title).encode("latin-1")
    files.update(_texts_and_buttons(chaos, entries, style == "tactical",
                                    {e.button: names[cell_key(e)] for e in entries}))
    return files, entries, skipped, redraws, left


def _texts_and_buttons(chaos, entries, icons, pictures):
    """{archive path: bytes} of a look's Data\\Generals.str and Data\\INI\\CommandButton.ini: the tooltip texts (with
    the Tactical tooltip font's icons when `icons`) and the buttons, each pointing at its text and, for `pictures`
    ({button: MappedImage name}), at its picture."""
    files = {}
    # tooltip numbers (2026-11-29): Tooltip Marks' marked copy of Chaos's Generals.str, byte for byte but for the
    # promotion-screen texts that get a Cooldown line (2026-12-02), plus one text per build, power and upgrade button;
    # each of those buttons' DescriptLabel points at its own text
    str_files, _counts = tooltip_marks.build_files(chaos.generals_str(),
                                                   inline_ok=getattr(chaos, "INLINE_STRONG_WEAK_OK", False))
    marked = str_files[tooltip_marks.STR_NAME].decode("latin-1")
    if chaos.overlay_strings:          # an overlay's own labels (add_overlay), before Tactical's icon step checks the text
        marked = append_tips(marked, chaos.overlay_strings)
    iconize = None
    if icons:                 # its own tooltip font draws icons on Latin-1 characters (tip_font.ICONS, 2026-12-03)
        tip_font.check_unused(marked)
        marked, iconize = tip_font.mark_icons(marked), tip_font.iconize
    texts = str_entries(marked)
    tips = tooltip_texts(chaos, entries, texts, iconize)
    CB = chaos.ini["CommandButton"]
    plain = set()             # labels a shown button keeps: the game shows them as they are, so they are not edited
    for e in entries:
        d = dict(_fields(CB[e.button.lower()]["lines"]))
        if e.button not in tips and d.get("Command") != "PURCHASE_SCIENCE":
            plain.add((d.get("DescriptLabel") or "").lower())
    science = {label: tip_text(texts[label], [iconize(line) if iconize else line])
               for label, line in science_cooldowns(chaos).items() if label in texts and label not in plain}
    files[tooltip_marks.STR_NAME] = append_tips(edit_entries(marked, science), dict(tips.values())).encode("latin-1")
    buttons = patch_buttons(chaos.command_button_ini(), pictures)
    has_label = {b for b in tips if "DescriptLabel" in dict(_fields(CB[b.lower()]["lines"]))}
    buttons = patch_buttons(buttons, {b: label for b, (label, _t) in tips.items() if b in has_label}, "DescriptLabel")
    files["Data\\INI\\CommandButton.ini"] = add_field(    # a button Chaos left without one gets the line (2026-12-02)
        buttons, {b: label for b, (label, _t) in tips.items() if b not in has_label}, "DescriptLabel")
    return files


# ---------------------------------------------------------------- the Live look (2026-12-24 vanguard live names)

# docs/superpowers/specs/2026-12-24-vanguard-live-names-design.md: our Generals Vanguard build draws each button's
# name and badges itself (GXButtonNames.h), so this look ships no name sheets: a list of names (LIVE_LIST), one small
# sheet of badge pictures, Tactical's tooltips, and the pictures of the buttons that got their own art.
LIVE_LIST = "Data\\GXButtonNames.txt"
LIVE_BADGES_TGA = "Art\\Textures\\GXBadges.tga"
LIVE_BADGES_INI = "Data\\INI\\MappedImages\\HandCreated\\GXBadges.ini"
LIVE_ART_TGA = "Art\\Textures\\CCN_OwnArtLive.tga"
LIVE_ART_INI = "Data\\INI\\MappedImages\\HandCreated\\CCN_OwnArtLive.ini"
LIVE_SCALE = 2                    # badges are drawn at twice their size on a 120 x 96 picture: sharp at 160 x 128
LIVE_ART_CELL = (240, 192)        # an own-art picture as shipped: the size of Vanguard's HD button pictures
LIVE_SHEET_W = 512
LIVE_KINDS = ("Aircraft", "Building", "Infantry", "Vehicle", "General", "Superweapon", "Upgrade")


class LiveNameMismatch(ValueError):
    """A name or key that cannot go into the list: it holds a tab or a line break, or two rows share a key."""


def live_kind_badge(kind, power=False, scale=LIVE_SCALE):
    """_badge's box alone, RGBA, `scale` times its size on a CELL picture (18 px): the white kind icon on the dark
    rounded box, or with `power` a dark icon on the yellow one. None for a kind without an icon."""
    q = scale * 2                                  # drawn at twice the result, scaled down for smooth corners
    mask = icon_mask(kind, round(CELL[1] * ICON) * q)
    if not mask:
        return None
    pad = max(2, round(CELL[1] * .03)) * q
    bw = mask.width + 2 * pad
    im = Image.new("RGBA", (bw, bw), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, bw - 1, bw - 1), radius=pad * 1.5,
                                         fill=POWERED_BADGE + (255,) if power else (0, 0, 0, 150))
    im.paste(Image.new("RGBA", mask.size, (ON_TILE if power else (255, 255, 255)) + (255,)), (pad, pad), mask)
    return im.resize((bw // 2, bw // 2), Image.LANCZOS)


def live_hit_badge(hit, stealth=None, scale=LIVE_SCALE):
    """attack_badge's block alone, RGBA, `scale` times its size on a CELL picture (20 x 36, or 36 x 36 with both
    columns): hit = (air, ground) or None, stealth = (detect, hide) or None, as on an Entry. None when neither shows
    anything."""
    shown = [(row, level, colour, kind) for row, (level, colour, kind)
             in enumerate(zip(stealth or (), (STEALTH_EYE, STEALTH_GHOST), ("eye", "ghost"))) if level in ("now", "later")]
    if not hit and not shown:
        return None
    q = scale * 2
    box = _STEALTH_BOX if hit and shown else ATTACK_BOX
    w, h = box[2] - box[0] + 1, box[3] - box[1] + 1
    im = Image.new("RGBA", (w * q, h * q), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w * q - 1, h * q - 1), radius=4.5 * q, fill=(0, 0, 0, 150))

    def tile(x, y, level, colour, mask):
        x, y, t = (x - box[0]) * q, (y - box[1]) * q, _TILE * q
        if level != "off":
            layer = Image.new("RGBA", (t, t), (0, 0, 0, 0))
            d = ImageDraw.Draw(layer)
            if level == "now":
                d.rounded_rectangle((0, 0, t - 1, t - 1), radius=2.5 * q, fill=colour + (255,))
            else:
                d.rounded_rectangle((q // 2, q // 2, t - 1 - q // 2, t - 1 - q // 2), radius=2.5 * q,
                                    outline=colour + (255,), width=max(1, round(1.25 * q)))
            im.alpha_composite(layer, (x, y))
        tint = ON_TILE if level == "now" else colour if level == "later" else DIM
        im.paste(Image.new("RGBA", mask.size, tint + (255,)), (x + 2 * q, y + 2 * q), mask)

    for (x, y), level, colour, kind in zip(_TILES, hit or (), (AIR, GROUND), ("Aircraft", "Vehicle")):
        tile(x, y, level, colour, icon_mask(kind, 11 * q))
    x = _STEALTH_X if hit else _TILES[0][0]
    for row, level, colour, kind in shown:
        tile(x, _TILES[row][1], level, colour, stealth_mask(kind, 11 * q))
    return im.resize((w * scale, h * scale), Image.LANCZOS)


def tga_bytes_alpha(img):
    """32-bit uncompressed TGA with bottom-left origin and 8 alpha bits."""
    img = img.convert("RGBA")
    w, h = img.size
    header = bytes([0, 0, 2]) + bytes(9) + w.to_bytes(2, "little") + h.to_bytes(2, "little") + bytes([32, 8])
    rows = [img.crop((0, y, w, y + 1)).tobytes("raw", "BGRA") for y in range(h - 1, -1, -1)]
    return header + b"".join(rows)


def _live_hit_fields(hit, stealth):
    """(air, ground, detect, hide) as the list holds them: "" for a tile that is not there; a stealth tile that is
    off is not drawn, so it is not there either."""
    air, ground = hit or ("", "")
    detect, hide = ("" if v == "off" else v for v in (stealth or ("", "")))
    return air, ground, detect, hide


def live_badge_name(air, ground, detect, hide):
    """The MappedImage the game looks for: GXBadge_hit_<air>_<ground>_<detect>_<hide>, x for a tile not there."""
    return "GXBadge_hit_" + "_".join(v or "x" for v in (air, ground, detect, hide))


def badge_sheet(hits=()):
    """(TGA bytes, MappedImage INI text) of the badge pictures the game draws on buttons: GXBadge_kind_<kind> and
    GXBadge_kind_<kind>_power for every LIVE_KINDS icon, and one GXBadge_hit_... block per (air, ground, detect, hide)
    in `hits`. Shelf-packed with a 2 px gap on a LIVE_SHEET_W wide sheet whose height is a power of two."""
    images = []
    for kind in LIVE_KINDS:
        images.append((f"GXBadge_kind_{kind.lower()}", live_kind_badge(kind)))
        images.append((f"GXBadge_kind_{kind.lower()}_power", live_kind_badge(kind, power=True)))
    for air, ground, detect, hide in sorted(set(hits)):
        im = live_hit_badge((air, ground) if air or ground else None, (detect or "off", hide or "off"))
        if im is not None:
            images.append((live_badge_name(air, ground, detect, hide), im))
    x = y = shelf = 0
    places = []
    for name, im in images:
        if x + im.width > LIVE_SHEET_W:
            x, y, shelf = 0, y + shelf + 2, 0
        places.append((name, im, x, y))
        x, shelf = x + im.width + 2, max(shelf, im.height)
    height = 64
    while height < y + shelf:
        height *= 2
    sheet = Image.new("RGBA", (LIVE_SHEET_W, height), (0, 0, 0, 0))
    ini = ["; Cameo Names Live: the badges the game draws on buttons (generated, do not edit)", ""]
    for name, im, left, top in places:
        sheet.paste(im, (left, top))
        ini += [f"MappedImage {name}", "  Texture = GXBadges.tga", f"  TextureWidth = {LIVE_SHEET_W}",
                f"  TextureHeight = {height}",
                f"  Coords = Left:{left} Top:{top} Right:{left + im.width} Bottom:{top + im.height}",
                "  Status = NONE", "End", ""]
    return tga_bytes_alpha(sheet), "\r\n".join(ini)


def live_art_sheet(names):
    """(TGA bytes, MappedImage INI text) for the OWN_ART pictures in `names`, each LIVE_ART_CELL, four to a row on a
    1024 wide sheet: in the other looks these are painted into the name sheets; here the game shows them as they are."""
    names = sorted(names)
    cw, ch = LIVE_ART_CELL
    height = 256
    while height < ((len(names) + 3) // 4) * (ch + 2):
        height *= 2
    sheet = Image.new("RGB", (SHEET, height), (0, 0, 0))
    ini = ["; Cameo Names Live: own button pictures (generated, do not edit)", ""]
    for i, name in enumerate(names):
        left, top = (i % 4) * (cw + 2), (i // 4) * (ch + 2)
        with Image.open(os.path.join(PICTURES_DIR, OWN_ART[name])) as im:
            sheet.paste(im.convert("RGB").resize(LIVE_ART_CELL, Image.LANCZOS), (left, top))
        ini += [f"MappedImage {name}", "  Texture = CCN_OwnArtLive.tga", f"  TextureWidth = {SHEET}",
                f"  TextureHeight = {height}", f"  Coords = Left:{left} Top:{top} Right:{left + cw} Bottom:{top + ch}",
                "  Status = NONE", "End", ""]
    return tga_bytes(sheet), "\r\n".join(ini)


def energy(chaos, obj):
    """The power an object gives (+) or uses (-) once built: its EnergyProduction; a build stub's when its variations
    agree. 0 for none, a missing object or variations that disagree. Upgrades' bonuses (Control Rods) are not in it."""
    OB = chaos.ini["Object"]
    if (obj or "").lower() not in OB:
        return 0

    def one(o):
        try:
            return int(_first(OB, o, "EnergyProduction") or 0) if o.lower() in OB else None
        except ValueError:
            return None
    variations = (_first(OB, obj, "BuildVariations") or "").split()
    got = {one(v) for v in variations} if variations else {one(obj)}
    value = got.pop() if len(got) == 1 else None
    return value or 0


def button_energy(chaos, button):
    """energy() of what a build button builds (DOZER_CONSTRUCT / UNIT_BUILD), else 0."""
    b = chaos.ini["CommandButton"].get((button or "").lower())
    f = dict(_fields(b["lines"])) if b else {}
    return energy(chaos, f.get("Object")) if f.get("Command", "").upper() in ("DOZER_CONSTRUCT", "UNIT_BUILD") else 0


def _live_row(tag, key, name, kind="", hit=None, stealth=None, power=None, energy=0):
    """One list row. A kind without an icon is left out; the power flag is only set where the yellow badge has an
    icon to sit on; the power number (the user's pick D, 2026-12-24: the badge shows it in place of its icon) only
    where there is a badge. Raises LiveNameMismatch for a tab or a line break in a field."""
    kind = kind if kind in LIVE_KINDS else ""
    fields = [tag, key, name, kind, *_live_hit_fields(hit, stealth), "1" if power is True and kind else "",
              "%+d" % energy if energy and kind else ""]
    for f in fields:
        if "\t" in f or "\r" in f or "\n" in f:
            raise LiveNameMismatch(f"{key}: a tab or a line break in {f!r}")
    return "\t".join(fields)


def live_rows(chaos, entries, skipped):
    """The list's rows as tuples (tag, key, name, kind, air, ground, detect, hide, power, energy): a B row per button of a
    used command set (a skipped one with an empty name: the game then draws none, as the picture looks leave it
    plain), a T row per object the player can have that has a name (collect_redraws's objects: build queues,
    passengers, garrisons and the portrait show a unit, not a button), a U row per upgrade with a name."""
    OB, UP = chaos.ini["Object"], chaos.ini["Upgrade"]
    rows = [_live_row("B", e.button, e.name, e.kind, e.hit, e.stealth, e.power, button_energy(chaos, e.button))
            for e in entries]
    rows += [_live_row("B", e.button, "") for e in skipped]
    built = built_objects(chaos)
    for k in sorted(OB):
        ko = (_first(OB, k, "KindOf") or "").split()
        if k not in built and not _first(OB, k, "CommandSet") and not ("SELECTABLE" in ko and "NO_SELECT" not in ko):
            continue
        name = _object_name(chaos, k)
        if name:
            rows.append(_live_row("T", OB[k]["name"], name, chaos.kind(k), can_hit(chaos, k), stealth_levels(chaos, k),
                                  low_power(chaos, k), energy(chaos, k)))
    for k in sorted(UP):
        name = _short(_clean(chaos.strings.get((_first(UP, k, "DisplayName") or "").lower(), "")))
        if name:
            rows.append(_live_row("U", UP[k]["name"], name, "Upgrade" if _paid(chaos, k) else ""))
    out, seen = [], set()
    for row in rows:
        r = tuple(row.split("\t"))
        if (r[0], r[1].lower()) in seen:
            raise LiveNameMismatch(f"two {r[0]} rows for {r[1]}")
        seen.add((r[0], r[1].lower()))
        out.append(r)
    return out


def names_list(rows):
    """The text of LIVE_LIST for live_rows' rows (UTF-8 when encoded; the game cuts fields at tabs)."""
    head = ["# Cameo Names Live: the names and badges our Generals Vanguard build draws on buttons.",
            "# B button / T object / U upgrade, then: name, kind, air, ground, detect, hide, power, energy. Tab "
            "separated.",
            "# Generated, do not edit."]
    return "\n".join(head + ["\t".join(r) for r in rows]) + "\n"


def build_live_files(chaos, hd_archive=None):
    """({archive path: bytes}, entries, skipped, [], []) for the Live look: the list, the badge sheet, Tactical's
    Generals.str and tooltip pointers, and a CommandButton.ini whose only picture changes are the buttons with their
    own art (chaos.button_pictures), with that art on one sheet. With hd_archive (Vanguard's !!GXCameoHD.big) also
    HD_INI, which points Chaos's unchanged plain-game pictures at the HD ones (hd_rows)."""
    entries, skipped = collect(chaos)
    rows = live_rows(chaos, entries, skipped)
    tga, ini = badge_sheet({r[4:8] for r in rows if r[0] != "U" and any(r[4:8])})
    files = {LIVE_LIST: names_list(rows).encode("utf-8"), LIVE_BADGES_TGA: tga, LIVE_BADGES_INI: ini.encode("latin-1")}
    own = {e.button: e.picture for e in entries if e.button.lower() in chaos.button_pictures}
    art = {p for p in own.values() if p in OWN_ART}
    if art:
        tga, ini = live_art_sheet(art)
        files[LIVE_ART_TGA], files[LIVE_ART_INI] = tga, ini.encode("latin-1")
    files.update(_texts_and_buttons(chaos, entries, True, own))
    if hd_archive:
        files[HD_INI] = hd_rows(chaos, hd_archive)[0].encode("latin-1")
    return files, entries, skipped, [], []


# HD pictures (the user, 2026-12-24: "can we use the HD upscaled by vanguard?"): Vanguard ships 240 x 192 versions of
# the plain game's button pictures (GeneralsXPatch\\!!GXCameoHD.big), under the plain game's MappedImage file paths,
# which Chaos ships too, so under Chaos they never load. A picture Chaos kept as the plain game drew it can point at
# the HD one; Chaos repainted many under the same name (team colours, new art), and those must stay Chaos's.
HD_INI = "Data\\INI\\MappedImages\\HandCreated\\zz_CCN_HDCameos.ini"   # zz: after Chaos's HandCreated file
HD_TEXTURES = "gxcameohd_"
HD_SAME = 6.0     # picture_distance under this: the same picture. Looked at side by side, 2026-12-24: every pair
                  # under 6 is one picture (some cut a little differently), repaints start at 7 (APC and tractor
                  # stripes, the dozer); 192 of the 387 same-name pictures were under it


def picture_distance(a, b):
    """Mean absolute difference per channel (0..255) of two pictures, each averaged down to 12 x 10 blocks: blind to
    the fine detail an upscaler adds, sensitive to a repaint."""
    a, b = (x.convert("RGB").resize((12, 10), Image.BOX) for x in (a, b))
    return sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 3


def hd_rows(chaos, hd_archive, same=HD_SAME):
    """(MappedImage INI text, matched, repainted) for Vanguard's HD picture archive: every Chaos picture with the name
    of an HD one is cut out beside it; where they are the same picture (picture_distance under `same`) the INI
    defines Chaos's name again, pointing at the HD sheet. matched and repainted are Chaos's picture names, sorted."""
    names = [e[0] for e in bigfile.read_entries(hd_archive)]
    inis = [n for n in names if n.lower().endswith(".ini") and "\\mappedimages\\" in n.lower()]
    hd = {k: dict(_fields(b["lines"])) for k, b in
          parse_ini(bigfile.read_file(hd_archive, n).decode("latin-1") for n in sorted(inis))["MappedImage"].items()}
    hd = {k: d for k, d in hd.items() if d.get("Texture", "").lower().startswith(HD_TEXTURES) and "Coords" in d}
    sheets = {}

    def cut(d):
        key = d["Texture"].lower()
        if key not in sheets:
            entry = next(n for n in names if n.lower() == "art\\textures\\" + key)
            sheets[key] = Image.open(io.BytesIO(bigfile.read_file(hd_archive, entry))).convert("RGB")
        c = {k: int(v) for k, v in re.findall(r"(\w+):\s*(-?\d+)", d["Coords"])}
        sx, sy = sheets[key].width / int(d["TextureWidth"]), sheets[key].height / int(d["TextureHeight"])
        return sheets[key].crop((round(c["Left"] * sx), round(c["Top"] * sy), round(c["Right"] * sx),
                                 round(c["Bottom"] * sy)))
    MI = chaos.ini["MappedImage"]
    matched, repainted, rows = [], [], []
    for k in sorted(set(hd) & set(MI)):
        ours = chaos.picture(dict(_fields(MI[k]["lines"])))
        if picture_distance(ours, cut(hd[k])) < same:
            matched.append(MI[k]["name"])
            rows += [f"MappedImage {MI[k]['name']}"] + [f"  {f} = {hd[k][f]}" for f in
                                                        ("Texture", "TextureWidth", "TextureHeight", "Coords")]
            rows += ["  Status = NONE", "End", ""]
        else:
            repainted.append(MI[k]["name"])
    head = ["; Cameo Names Live: Chaos pictures that are the plain game's, pointed at Vanguard's HD ones (generated)",
            f"; {len(matched)} of {len(matched) + len(repainted)} same-name pictures match; the other "
            f"{len(repainted)} are Chaos's own and stay", ""]
    return "\r\n".join(head + rows), matched, repainted
