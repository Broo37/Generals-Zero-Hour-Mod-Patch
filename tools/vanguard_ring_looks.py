"""The pictures and the layer list of the range rings' own looks on our Vanguard build (USA / China / GLA, lite or busy).

The game (fork branch ring-looks: GameClient/GXRingMath.h tells the file's lines) lays pictures along a ring: a
PATTERN repeats all the way round, MARKS sit at a few places. This module draws those pictures and writes

    <user data>\\Textures\\GXRing_*.tga     the pictures
    <user data>\\GXRingLooks.txt           one line a layer

Every piece is drawn "upright": left to right is along the ring, up is away from the ring's middle. The game wants it
turned: across the picture from the ring's inside to its outside, down the picture along the ring. `turned` does that.

World units are those of a ring of radius 250; the game shrinks and grows them with the ring.
"""
import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

PX = 4            # pixels of a finished picture per world unit
SS = 3            # drawn this many times bigger, then shrunk, for smooth edges

CYAN, ICE = (70, 225, 255), (190, 240, 255)
NAVY, FLAGRED, SILVER, WHITE = (45, 90, 205), (228, 62, 62), (226, 233, 242), (255, 255, 255)
GOLD, CRIMSON, WHITEGOLD = (255, 205, 60), (235, 70, 50), (255, 240, 190)
SAND, OLIVE, STEEL = (225, 205, 110), (165, 200, 90), (215, 205, 170)
HAZ_Y, HAZ_K = (250, 200, 50), (36, 32, 26)

SIDES = ("usa", "china", "gla")
LOOKS = ("lite", "busy")


class Piece:
    """An upright drawing `length` world units along the ring and `width` across it. y = 0 is the piece's middle
    line, up is positive (away from the ring's middle), x runs 0..length."""

    def __init__(self, length, width):
        self.length, self.width = length, width
        self.k = PX * SS
        self.img = Image.new("RGBA", (max(1, round(length * self.k)), max(1, round(width * self.k))), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def xy(self, x, y):
        return (x * self.k, (self.width / 2 - y) * self.k)

    def line(self, pts, color, w, alpha=255):
        self.d.line([self.xy(*p) for p in pts], fill=color + (alpha,), width=max(1, round(w * self.k)), joint="curve")

    def poly(self, pts, color, alpha=255):
        self.d.polygon([self.xy(*p) for p in pts], fill=color + (alpha,))

    def rect(self, x0, y0, x1, y1, color, alpha=255):
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], color, alpha)

    def disc(self, x, y, r, color, alpha=255, rim=None, rim_w=0.6):
        cx, cy = self.xy(x, y)
        q = r * self.k
        self.d.ellipse((cx - q, cy - q, cx + q, cy + q), fill=color + (alpha,))
        if rim:
            self.d.ellipse((cx - q, cy - q, cx + q, cy + q), outline=rim + (255,), width=max(1, round(rim_w * self.k)))

    def star(self, x, y, r, color, disc=None, rim=GOLD):
        if disc:
            self.disc(x, y, r * 1.45, disc, rim=rim)
        pts = []
        for i in range(10):
            a = math.radians(90 + i * 36)
            q = r * (1.0 if i % 2 == 0 else 0.42)
            pts.append((x + q * math.cos(a), y + q * math.sin(a)))
        self.poly(pts, color)

    def curve(self, pts, color, w0, w1=0.6):
        """A stroke that thins from w0 to w1 along its points."""
        n = len(pts) - 1
        for i in range(n):
            w = w0 + (w1 - w0) * i / max(1, n - 1)
            self.line([pts[i], pts[i + 1]], color, w)
            self.disc(pts[i][0], pts[i][1], w / 2, color)

    def cross(self, x, y, r, color, w=0.7):
        self.line([(x - r, y - r), (x + r, y + r)], color, w)
        self.line([(x - r, y + r), (x + r, y - r)], color, w)

    def finish(self, wrap, shadow=0.5):
        """The finished picture: shrunk, with a dark edge under every shape so it reads on bright ground. `wrap`: the
        piece repeats along the ring, so the edge is made as if its copies stood left and right of it."""
        img = self.img
        if shadow > 0:
            w, h = img.size
            src = img
            if wrap:
                src = Image.new("RGBA", (w * 3, h))
                for i in range(3):
                    src.paste(img, (i * w, 0))
            alpha = src.getchannel("A").filter(ImageFilter.MaxFilter(2 * round(0.55 * self.k) + 1))
            alpha = alpha.filter(ImageFilter.GaussianBlur(0.25 * self.k)).point(lambda a: int(a * shadow))
            under = Image.merge("RGBA", (Image.new("L", src.size, 0),) * 3 + (alpha,))
            out = Image.alpha_composite(under, src)
            img = out.crop((w, 0, 2 * w, h)) if wrap else out
        size = (pow2(img.size[0] / SS), pow2(img.size[1] / SS))
        return img.resize(size, Image.LANCZOS)


def pow2(n):
    """The power of two nearest above, between 8 and 1024: what the game's picture loader is sure to take."""
    p = 8
    while p < n and p < 1024:
        p *= 2
    return p


def turned(upright):
    """Upright piece -> the game's picture: across it from the ring's inside to its outside, down it along the ring."""
    return upright.transpose(Image.Transpose.ROTATE_270)


def tga(picture):
    """An uncompressed 32-bit .tga, rows from the bottom up: the kind the game's user pictures already are."""
    w, h = picture.size
    rgba = picture.convert("RGBA")
    header = bytes([0, 0, 2]) + bytes(9) + w.to_bytes(2, "little") + h.to_bytes(2, "little") + bytes([32, 8])
    rows = [rgba.crop((0, y, w, y + 1)).tobytes("raw", "BGRA") for y in range(h - 1, -1, -1)]
    return header + b"".join(rows)


# ---------------------------------------------------------------------------------------------------- the pieces
# Each returns (Piece, wrap). A pattern piece is one repeat.

def usa_ruler(lite=False):
    """One tick step of the scope ruler: outer silver line, the cyan ring line, a fine inner line, three ticks."""
    L, W = 66.0, 44.0
    p = Piece(L, W)
    if not lite:
        p.line([(0, 14), (L, 14)], SILVER, 0.9, 220)
    p.line([(0, 4), (L, 4)], CYAN, 2.6)
    p.line([(0, -5), (L, -5)], CYAN, 0.9, 200)
    p.line([(L / 2, -5), (L / 2, -19)], ICE, 1.8)                     # the longer tick, in the middle of the repeat
    if not lite:
        for x in (L / 6, L * 5 / 6):
            p.line([(x, -5), (x, -12)], CYAN, 1.0)
    return p, True


def usa_flag():
    L, W = 84.0, 26.0
    p = Piece(L, W)
    p.rect(4, -8, L - 4, 8, WHITE)
    x = 4.0
    i = 0
    while x < L - 4:
        if i % 2 == 0:
            p.poly([(x, -8), (min(x + 7, L - 4), -8), (min(x + 12, L - 4), 8), (min(x + 5, L - 4), 8)], FLAGRED)
        x += 7
        i += 1
    p.line([(3, 9), (L - 3, 9)], SILVER, 1.0)
    p.line([(3, -9), (L - 3, -9)], SILVER, 1.0)
    p.poly([(0, 11), (6, 4), (0, -3)], ICE)
    p.poly([(L, 11), (L - 6, 4), (L, -3)], ICE)
    return p, False


def usa_stars():
    """A blue field with three white stars inside the ring, a bracket outside it, a cross-hair stub."""
    L, W = 130.0, 128.0
    p = Piece(L, W)
    mid = L / 2
    p.rect(mid - 46, -45, mid + 46, -30, NAVY)
    p.line([(mid - 46, -29), (mid + 46, -29)], SILVER, 0.9)
    p.line([(mid - 46, -46), (mid + 46, -46)], SILVER, 0.9)
    for dx in (-30, 0, 30):
        p.star(mid + dx, -37.5, 6.2, WHITE)
    p.line([(mid - 30, 12), (mid - 30, 22), (mid + 30, 22), (mid + 30, 12)], ICE, 2.4)      # the bracket
    p.line([(mid, -52), (mid, -62)], ICE, 1.2)
    return p, False


def usa_bracket():
    L, W = 70.0, 40.0
    p = Piece(L, W)
    mid = L / 2
    p.line([(mid - 26, 4), (mid - 26, 13), (mid + 26, 13), (mid + 26, 4)], ICE, 2.4)
    p.line([(mid, -8), (mid, -16)], ICE, 1.4)
    return p, False


def usa_eagle(lite=False):
    """North: the gold star on blue; with the eagle's wings (three feathers a side) and the sword when not lite."""
    if lite:
        L, W = 48.0, 48.0
        p = Piece(L, W)
        p.star(L / 2, 0, 11.5, GOLD, disc=NAVY, rim=SILVER)
        return p, False
    L, W = 300.0, 150.0
    p = Piece(L, W)
    mid = L / 2
    base = -30.0                                         # the ring line, measured from this piece's own middle
    for span, rise, w in ((140, 26, 8.5), (112, 46, 7.5), (82, 66, 6.5)):
        for side in (-1, 1):
            pts = []
            for i in range(19):
                t = i / 18
                pts.append((mid + side * (10 + span * t), base + 8 + rise * t ** 0.55))
            p.curve(pts, SILVER, w, 1.0)
    p.poly([(mid - 5.5, base + 26), (mid - 3.5, base + 72), (mid, base + 100), (mid + 3.5, base + 72), (mid + 5.5, base + 26)], SILVER)
    p.line([(mid - 15, base + 26), (mid + 15, base + 26)], SILVER, 3.4)
    p.line([(mid, base - 28), (mid, base - 42)], ICE, 1.4)
    p.star(mid, base, 16, GOLD, disc=NAVY, rim=SILVER)
    return p, False


def usa_sweep():
    """The whole ring once: nothing, but for one bright piece with a fading tail. The game turns it round."""
    L, W = 256.0, 8.0
    p = Piece(L, W)
    n = 60
    for i in range(n):
        x0, x1 = 40 + 50 * i / n, 40 + 50 * (i + 1) / n
        p.rect(x0, -2.6, x1 + 0.3, 2.6, WHITE, int(30 + 200 * (i / n) ** 2))
    return p, True


def usa_track(lite=False):
    """An eighth of the air ring: a fine line and a row of short dashes under it, rank chevrons in the middle."""
    if lite:
        L, W = 22.0, 8.0
        p = Piece(L, W)
        p.line([(3, 0), (L / 2 + 1, 0)], ICE, 1.6)
        return p, True
    L, W = 196.0, 44.0
    p = Piece(L, W)
    p.line([(24, 0), (L - 24, 0)], ICE, 1.5)
    p.line([(24, 0), (24, -7)], ICE, 1.5)
    p.line([(L - 24, 0), (L - 24, -7)], ICE, 1.5)
    x = 30.0
    while x < L - 34:
        p.line([(x, -7), (x + 9, -7)], CYAN, 1.2, 220)
        x += 18
    for y in (6, 11, 16):
        p.line([(L / 2 - 9, y), (L / 2, y + 5), (L / 2 + 9, y)], SILVER, 1.5)
    return p, True


def star_mark(color, disc, rim, r=7.0):
    L = W = r * 4.2
    p = Piece(L, W)
    p.star(L / 2, 0, r, color, disc=disc, rim=rim)
    return p, False


def chevrons(p, x0, x1, step, half, color, w, y=0.0):
    x = x0
    while x < x1 - 0.01:
        p.line([(x, y - half), (x + step * 0.62, y), (x, y + half)], color, w)
        x += step


def china_scales(lite=False):
    """The logo's ring of dragon scales. Busy: between two gold rails, a red field and gold studs inside."""
    L, W = 78.0, 44.0
    p = Piece(L, W)
    if lite:
        chevrons(p, 0, L, 13.0, 6.0, GOLD, 2.4, y=2)
        p.line([(0, -9), (L, -9)], CRIMSON, 2.0)
        return p, True
    p.line([(0, 14), (L, 14)], GOLD, 1.6)
    p.line([(0, -6), (L, -6)], GOLD, 1.6)
    chevrons(p, 0, L, 13.0, 8.0, GOLD, 2.6, y=4)
    p.line([(0, -13), (L, -13)], CRIMSON, 4.6)
    p.line([(0, -18), (L, -18)], GOLD, 0.9, 210)
    p.poly([(L / 2, -9.5), (L / 2 + 4, -13), (L / 2, -16.5), (L / 2 - 4, -13)], GOLD)
    return p, True


def china_dragon():
    """North: the star on its red disc, the dragon's horns above it and its whiskers below."""
    L, W = 280.0, 150.0
    p = Piece(L, W)
    mid = L / 2
    base = -22.0
    for span, rise, w, color in ((128, 60, 7.0, WHITEGOLD), (70, 34, 4.2, GOLD)):
        for side in (-1, 1):
            pts = [(mid + side * (8 + span * (i / 18)), base + 14 + rise * (i / 18) ** 0.55) for i in range(19)]
            p.curve(pts, color, w, 0.8)
    for side in (-1, 1):                                  # whiskers, inside the ring
        pts = [(mid + side * (10 + 86 * (i / 16)), base - 22 - 16 * math.sin(math.pi * 0.5 * (i / 16)) + 10 * (i / 16) ** 2) for i in range(17)]
        p.curve(pts, WHITEGOLD, 3.4, 0.7)
    p.star(mid, base, 17, WHITEGOLD, disc=CRIMSON, rim=GOLD)
    return p, False


def china_air(lite=False):
    """Lite: a red dash. Busy: an eighth of the air ring, a red line carrying a run of gold scales."""
    if lite:
        L, W = 44.0, 8.0
        p = Piece(L, W)
        p.line([(4, 0), (30, 0)], CRIMSON, 2.2)
        return p, True
    L, W = 196.0, 24.0
    p = Piece(L, W)
    p.line([(0, 0), (L, 0)], CRIMSON, 2.0)
    chevrons(p, 30, L - 30, 15.0, 6.0, GOLD, 1.9)
    return p, True


def hazard(p, x0, x1, y0, y1, step=7.0):
    p.rect(x0, y0, x1, y1, HAZ_K)
    x = x0 - (y1 - y0)
    i = 0
    while x < x1:
        if i % 2 == 0:
            pts = [(x, y0), (x + step, y0), (x + step + (y1 - y0) * 0.7, y1), (x + (y1 - y0) * 0.7, y1)]
            pts = [(min(max(px, x0), x1), py) for px, py in pts]
            p.poly(pts, HAZ_Y)
        x += step
        i += 1
    p.line([(x0, y1 + 0.6), (x1, y1 + 0.6)], SAND, 1.0)
    p.line([(x0, y0 - 0.6), (x1, y0 - 0.6)], SAND, 1.0)


def gla_barbed(lite=False):
    """Hand-painted, uneven dashes with barbed-wire crosses; busy adds a scratched second stroke and spikes."""
    L, W = 262.0, 44.0
    p = Piece(L, W)
    rnd = random.Random(11)
    x = 2.0
    while x < L - 8:
        length = rnd.choice((14, 22, 22, 34, 46))
        end = min(x + length, L - 5)
        y = rnd.uniform(-1.2, 1.2)
        p.line([(x, y), (end, y + rnd.uniform(-0.8, 0.8))], SAND, rnd.choice((2.4, 3.2, 4.2)))
        if not lite:
            p.line([(x + 3, y - 5.5), (end - 3, y - 5.5 + rnd.uniform(-0.6, 0.6))], SAND, 1.0, 170)
            if rnd.random() < 0.5:
                tip = rnd.choice((11, 15, 19))
                mx = (x + end) / 2
                p.poly([(mx - 2.4, 4), (mx + 2.4, 4), (mx, 4 + tip)], SAND)
        if rnd.random() < (0.45 if lite else 0.75):
            p.cross(end + 4, 0, 4.2, STEEL, 1.0)
        x = end + rnd.choice((8, 10, 13))
    return p, True


def gla_hazard(short=False, small=False):
    L, W = (44.0, 22.0) if short else (40.0, 14.0) if small else (92.0, 30.0)
    p = Piece(L, W)
    half = W / 2 - (3.0 if small else 4.5)
    pad = 2 if small else 8
    hazard(p, pad, L - pad, -half, half, step=5.0 if small else 7.0)
    if not small:
        p.cross(3.5, 0, 3.6 if short else 5.5, STEEL, 1.2)
        p.cross(L - 3.5, 0, 3.6 if short else 5.5, STEEL, 1.2)
    return p, False


def dagger(p, x, y0, length, color, wide=1.0):
    p.poly([(x - 4.2 * wide, y0), (x - 2.8 * wide, y0 + length * 0.55), (x, y0 + length), (x + 2.8 * wide, y0 + length * 0.55), (x + 4.2 * wide, y0)], color)
    p.line([(x - 8.5 * wide, y0), (x + 8.5 * wide, y0)], color, 2.6)
    p.line([(x, y0 - 10), (x, y0)], color, 2.8)
    p.disc(x, y0 - 12, 2.2, color)


def gla_daggers(lite=False):
    """North: the three daggers of the logo, on a painted bar. Lite: one."""
    L, W = (56.0, 76.0) if lite else (150.0, 110.0)
    p = Piece(L, W)
    mid = L / 2
    base = -W / 2 + 16
    if lite:
        dagger(p, mid, base + 8, 42, STEEL)
        return p, False
    p.line([(mid - 62, base), (mid + 62, base)], SAND, 4.4)
    for dx, ln in ((-46, 50), (0, 70), (46, 50)):
        dagger(p, mid + dx, base + 12, ln, STEEL, 1.15)
    return p, False


def gla_sabres():
    """South: two crossed sabres."""
    L, W = 170.0, 80.0
    p = Piece(L, W)
    mid = L / 2
    for side in (-1, 1):
        pts = []
        for i in range(21):
            t = i / 20
            pts.append((mid + side * (-64 + 128 * t), -18 + 44 * t - 26 * math.sin(math.pi * t) * 0.55))
        p.curve(pts, STEEL, 2.2, 6.0)
        gx, gy = pts[2]
        p.line([(gx - 2, gy + 7), (gx + 2, gy - 7)], STEEL, 2.4)
    p.line([(mid - 46, -30), (mid + 46, -30)], SAND, 4.2)
    return p, False


def gla_crescent():
    L, W = 150.0, 20.0
    p = Piece(L, W)
    n = 40
    for i in range(n):
        t = i / (n - 1)
        w = 6.4 * math.sin(math.pi * t) + 0.8
        p.rect(L * i / n, -w / 2, L * (i + 1) / n + 0.3, w / 2, OLIVE)
    return p, False


def gla_tally():
    L, W = 34.0, 26.0
    p = Piece(L, W)
    for i in range(4):
        p.line([(6 + i * 6, -8), (6 + i * 6, 8)], SAND, 1.5)
    p.line([(2, -6), (30, 6)], SAND, 1.5)
    return p, False


def gla_chain(lite=False):
    """Dots; busy: every sixth is a hollow link, with a small cross outside it."""
    L, W = (22.0, 10.0) if lite else (132.0, 34.0)
    p = Piece(L, W)
    if lite:
        p.disc(L / 2, 0, 2.6, OLIVE)
        return p, True
    for i in range(6):
        x = 11 + i * 22
        if i == 3:
            q = 7.0
            p.line([(x, q), (x + q, 0), (x, -q), (x - q, 0), (x, q)], OLIVE, 1.6)
            p.cross(x, 12, 3.2, STEEL, 0.9)
        else:
            p.disc(x, 0, 2.7, OLIVE)
    return p, True


# ---------------------------------------------------------------------------------------------------- the looks
# (picture name, maker, maker's arguments). The name gets "GXRing_" in front and ".tga" behind.
PICTURES = {
    "usa_ruler": (usa_ruler, {}), "usa_ruler_lite": (usa_ruler, {"lite": True}), "usa_flag": (usa_flag, {}),
    "usa_stars": (usa_stars, {}), "usa_bracket": (usa_bracket, {}), "usa_eagle": (usa_eagle, {}),
    "usa_goldstar": (usa_eagle, {"lite": True}), "usa_sweep": (usa_sweep, {}), "usa_track": (usa_track, {}),
    "usa_dash": (usa_track, {"lite": True}),
    "usa_star_blue": (star_mark, {"color": WHITE, "disc": NAVY, "rim": SILVER}),
    "usa_star_red": (star_mark, {"color": WHITE, "disc": FLAGRED, "rim": SILVER}),
    "china_scales": (china_scales, {}), "china_scales_lite": (china_scales, {"lite": True}),
    "china_dragon": (china_dragon, {}), "china_air": (china_air, {}), "china_dash": (china_air, {"lite": True}),
    "china_star": (star_mark, {"color": WHITEGOLD, "disc": CRIMSON, "rim": GOLD, "r": 10.0}),
    "china_star_small": (star_mark, {"color": GOLD, "disc": CRIMSON, "rim": GOLD, "r": 6.5}),
    "gla_barbed": (gla_barbed, {}), "gla_barbed_lite": (gla_barbed, {"lite": True}), "gla_hazard": (gla_hazard, {}),
    "gla_hazard_short": (gla_hazard, {"short": True}), "gla_hazard_small": (gla_hazard, {"small": True}),
    "gla_daggers": (gla_daggers, {}), "gla_dagger": (gla_daggers, {"lite": True}), "gla_sabres": (gla_sabres, {}),
    "gla_crescent": (gla_crescent, {}), "gla_tally": (gla_tally, {}), "gla_chain": (gla_chain, {}),
    "gla_dot": (gla_chain, {"lite": True}),
}

ONCE = 4000.0     # a pattern length no ring is long enough for: the repeats are then exactly `count` (or one)

# How big the pieces are laid in the game, against how they are drawn here. Seen in the game 2026-12-26: at the
# drawn size the marks covered the buildings inside the ring (the game's line stands up to face the camera, so a wide
# piece looks about 1.6 times as tall at the ring's far and near side as it would lying on the ground).
PATTERN_SCALE = 0.75
MARK_SCALE = 0.62
EXTRA_SCALE = {"usa_eagle": 0.8, "china_dragon": 0.8, "usa_stars": 0.85}


def laid(layer, piece):
    """(offset, width, length) of a layer as the game lays it: the piece's own size, scaled."""
    kind, picture, offset = layer[3], layer[4], layer[5]
    scale = (MARK_SCALE if kind == "marks" else PATTERN_SCALE) * EXTRA_SCALE.get(picture, 1.0)
    if len(layer) > 9:                                   # a pattern laid a set number of times: only its width scales
        return offset * scale, piece.width * scale, layer[9]
    length = piece.length * (scale if kind == "marks" else 1.0)
    return offset * scale, piece.width * scale, length

# (side, look, ring, kind, picture, offset, count, turn in degrees from east over north, spin).
# Width and length come from the picture's own piece. Drawn in this order.
LAYERS = [
    ("usa", "busy", "ground", "pattern", "usa_ruler", -4, 8, 0, 0),
    ("usa", "busy", "ground", "pattern", "usa_sweep", -4.5, 0, 0, 5, ONCE),
    ("usa", "busy", "ground", "marks", "usa_flag", 0, 4, 45, 0),
    ("usa", "busy", "ground", "marks", "usa_stars", 0, 1, 0, 0),
    ("usa", "busy", "ground", "marks", "usa_stars", 0, 1, 180, 0),
    ("usa", "busy", "ground", "marks", "usa_stars", 0, 1, 270, 0),
    ("usa", "busy", "ground", "marks", "usa_eagle", 30, 1, 90, 0),
    ("usa", "busy", "air", "pattern", "usa_track", 0, 8, 0, 0, ONCE),
    ("usa", "busy", "air", "marks", "usa_star_blue", 0, 4, 0, 0),
    ("usa", "busy", "air", "marks", "usa_star_red", 0, 4, 45, 0),
    ("usa", "lite", "ground", "pattern", "usa_ruler_lite", -4, 8, 0, 0),
    ("usa", "lite", "ground", "marks", "usa_bracket", 0, 1, 0, 0),
    ("usa", "lite", "ground", "marks", "usa_bracket", 0, 1, 180, 0),
    ("usa", "lite", "ground", "marks", "usa_bracket", 0, 1, 270, 0),
    ("usa", "lite", "ground", "marks", "usa_goldstar", 0, 1, 90, 0),
    ("usa", "lite", "air", "pattern", "usa_dash", 0, 4, 0, 0),
    ("usa", "lite", "air", "marks", "usa_star_blue", 0, 4, 0, 0),

    ("china", "busy", "ground", "pattern", "china_scales", -4, 4, 0, 0),
    ("china", "busy", "ground", "marks", "china_star", 0, 1, 0, 0),
    ("china", "busy", "ground", "marks", "china_star", 0, 1, 180, 0),
    ("china", "busy", "ground", "marks", "china_star", 0, 1, 270, 0),
    ("china", "busy", "ground", "marks", "china_dragon", 22, 1, 90, 0),
    ("china", "busy", "air", "pattern", "china_air", 0, 8, 0, 0, ONCE),
    ("china", "busy", "air", "marks", "china_star_small", 0, 8, 0, 0),
    ("china", "lite", "ground", "pattern", "china_scales_lite", -2, 4, 0, 0),
    ("china", "lite", "ground", "marks", "china_star", 0, 4, 0, 0),
    ("china", "lite", "air", "pattern", "china_dash", 0, 4, 0, 0),
    ("china", "lite", "air", "marks", "china_star_small", 0, 4, 0, 0),

    ("gla", "busy", "ground", "pattern", "gla_barbed", 0, 4, 0, 0),
    ("gla", "busy", "ground", "marks", "gla_crescent", -26, 2, 0, 0),
    ("gla", "busy", "ground", "marks", "gla_tally", -30, 3, 20, 0),
    ("gla", "busy", "ground", "marks", "gla_hazard", 0, 4, 45, 0),
    ("gla", "busy", "ground", "marks", "gla_daggers", 39, 1, 90, 0),
    ("gla", "busy", "ground", "marks", "gla_sabres", 30, 1, 270, 0),
    ("gla", "busy", "air", "pattern", "gla_chain", 0, 4, 0, 0),
    ("gla", "busy", "air", "marks", "gla_hazard_small", 0, 4, 0, 0),
    ("gla", "lite", "ground", "pattern", "gla_barbed_lite", 0, 4, 0, 0),
    ("gla", "lite", "ground", "marks", "gla_hazard_short", 0, 4, 45, 0),
    ("gla", "lite", "ground", "marks", "gla_dagger", 22, 1, 90, 0),
    ("gla", "lite", "air", "pattern", "gla_dot", 0, 4, 0, 0),
]


def file_name(picture):
    return f"GXRing_{picture}.tga"


def pieces():
    """{picture name: (finished upright picture, its Piece)}: every picture the layers use."""
    made = {}
    for name in sorted({layer[4] for layer in LAYERS}):
        maker, args = PICTURES[name]
        piece, wrap = maker(**args)
        made[name] = (piece.finish(wrap), piece)
    return made


def layer_lines(made):
    """The lines of GXRingLooks.txt, as the game reads them."""
    lines = ["; Range ring looks for our Vanguard build. Written by tools/vanguard_ring_looks.py: change it there.",
             "; layer <side> <lite|busy> <ground|air> <pattern|marks> <picture> <offset> <width> <length> <count> <turn> <spin>"]
    for layer in LAYERS:
        side, look, ring, kind, picture, _, count, turn, spin = layer[:9]
        offset, width, length = laid(layer, made[picture][1])
        lines.append(f"layer {side} {look} {ring} {kind} {file_name(picture)} {offset:.2f} {width:.2f} {length:.2f} "
                     f"{count} {turn:g} {spin:g}")
    return lines


def write(user_dir, made=None):
    """The pictures into <user_dir>\\Textures and GXRingLooks.txt into <user_dir>. Returns the files written."""
    made = made or pieces()
    textures = os.path.join(user_dir, "Textures")
    os.makedirs(textures, exist_ok=True)
    written = []
    for name, (picture, _) in made.items():
        path = os.path.join(textures, file_name(name))
        with open(path + ".new", "wb") as f:
            f.write(tga(turned(picture)))
        os.replace(path + ".new", path)
        written.append(path)
    path = os.path.join(user_dir, "GXRingLooks.txt")
    with open(path + ".new", "w", encoding="ascii", newline="\r\n") as f:
        f.write("\n".join(layer_lines(made)) + "\n")
    os.replace(path + ".new", path)
    written.append(path)
    return written


# ---------------------------------------------------------------------------------------------------- the preview
SIZE_RADIUS, SIZE_MIN, SIZE_MAX = 250.0, 0.55, 1.25       # as in the game's GXRingMath.h


def repeats_of(radius, length, multiple):
    around = 2 * math.pi * radius
    if multiple > 0:
        return max(1, int(around / (length * multiple) + 0.5)) * multiple
    return max(1, int(around / length + 0.5))


def preview(made, side, look, ground, air, px_per_unit=1.6, tilt=0.605, tone=(98, 104, 74)):
    """A ground ring of radius `ground` and an air ring of radius `air` in a side's look, laid flat on plain ground
    and seen from the game camera's slant. Follows the game's own sums for sizes, repeats and marks."""
    import numpy as np
    reach = max(ground, air) + 100
    w, h = int(2 * reach * px_per_unit), int(2 * reach * px_per_unit * tilt)
    ys, xs = np.mgrid[0:h, 0:w]
    wx = (xs - w / 2) / px_per_unit
    wy = -(ys - h / 2) / (px_per_unit * tilt)
    r = np.hypot(wx, wy)
    theta = np.arctan2(wy, wx)
    out = np.zeros((h, w, 3), dtype=np.float32)
    out[:] = tone
    for ring, radius in (("ground", ground), ("air", air)):
        if radius <= 0:
            continue
        size = min(max(radius / SIZE_RADIUS, SIZE_MIN), SIZE_MAX)
        for layer in LAYERS:
            if layer[0] != side or layer[1] != look or layer[2] != ring:
                continue
            kind, name, count, turn = layer[3], layer[4], layer[6], layer[7]
            picture, piece = made[name]
            offset, width, length = laid(layer, piece)
            length *= size
            tex = np.asarray(picture.convert("RGBA"), dtype=np.float32)
            th, tw = tex.shape[:2]
            mid = radius + offset * size
            across = (r - mid) / (width * size) + 0.5            # 0 inside .. 1 outside
            ok = (across >= 0) & (across < 1)
            angle = (theta - math.radians(turn)) % (2 * math.pi)
            if kind == "pattern":
                along = angle / (2 * math.pi) * repeats_of(radius, length, count)
                u = along % 1.0
                starts = [None]
            else:
                starts = range(count)
            for m in starts:
                if m is not None:
                    covers = min(length / mid, math.pi / 2)
                    d = (angle - 2 * math.pi * m / count + math.pi) % (2 * math.pi) - math.pi
                    u = d / covers + 0.5
                    hit = ok & (u >= 0) & (u < 1)
                else:
                    hit = ok
                # upright picture: x along the ring as the angle grows (the game goes down its turned picture, which
                # is left to right of the upright one), y from the outside (top) to the inside
                tx = np.clip((u * tw).astype(int), 0, tw - 1)
                ty = np.clip(((1 - across) * th).astype(int), 0, th - 1)
                texel = tex[ty, tx]
                a = (texel[..., 3:4] / 255.0) * hit[..., None]
                out = out * (1 - a) + texel[..., :3] * a
    return Image.fromarray(out.clip(0, 255).astype("uint8"), "RGB")
