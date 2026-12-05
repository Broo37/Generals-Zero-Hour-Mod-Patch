"""The game's logos in HD, for any tool: each general's lobby badge at 8x and the sides' 388 px crests.

The game has the generals' badges (Chaos's SideIconImage) only at 24x22. Most are a coloured tile (a vertical colour
fade with a 1-pixel bevel) carrying a near-black symbol: those are redrawn, the tile rebuilt the way the game draws it
and the symbol cut again with clean curves. The base generals' badges are the side's crest shrunk onto the tile: those
get the redrawn tile with the side's real 388 px crest. Anything else is blown up with its square pixels kept, so a
badge this code does not recognise is never mangled. The pictures are Chaos's and EA's art: made from the user's
install, never committed (docs/game-logos.md)."""
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from tools import cameo_names as cn

DARK = 40           # brightest channel below this: the symbol's ink
TILE = 90           # brightest channel at least this: a tile colour candidate
NEAR = 60           # sum of channel differences from its row's tile colour below this: tile
CHROMA = 0.12       # a tile pixel's colour (brightness aside) within this of the tile's own, as r, g, b shares
SYMBOL_SHARE = 0.75  # this share of the inner pixels ink or tile: a symbol badge (the game's: 83-96%; crests: 41-59%)

BASE_SIDES = {"America": "USA", "China": "China", "GLA": "GLA"}    # base Side -> its side family
# each side's crest at 388 px, in Zero Hour's EnglishZH.big (Data\English\Art\Textures)
CRESTS = {"USA": "SAFactionLogoLg_US", "China": "SNFactionLogoLg_China", "GLA": "SUFactionLogoLg_GLA"}


def _bright(c):
    return max(c[:3])


def _median(colours):
    return tuple(sorted(c[n] for c in colours)[len(colours) // 2] for n in range(3))


def _chroma(c):
    s = c[0] + c[1] + c[2] + 1
    return c[0] / s, c[1] / s, c[2] / s


def _row_tile(px, w, y, tint=None):
    found = [px[x, y][:3] for x in range(1, w - 1) if _bright(px[x, y]) >= TILE
             and (tint is None or sum(abs(a - b) for a, b in zip(_chroma(px[x, y]), tint)) < CHROMA)]
    return _median(found) if found else None


def _tint(px, w, h):
    """The tile's own colour, brightness aside: the median r, g, b shares of the bright pixels just inside the
    bevel, which a crest or symbol rarely covers."""
    ring = ([px[x, y] for y in (1, h - 2) for x in range(1, w - 1)]
            + [px[x, y] for x in (1, w - 2) for y in range(2, h - 2)])
    shares = [_chroma(c) for c in ring if _bright(c) >= TILE]
    return tuple(sorted(s[n] for s in shares)[len(shares) // 2] for n in range(3)) if shares else None


def is_symbol_badge(img):
    """True when at least 75% of the badge's inner pixels (inside its 1-pixel bevel) are near-black ink or near their
    row's tile colour: a tile with a symbol, which the redraw handles."""
    img = img.convert("RGB")
    px, (w, h) = img.load(), img.size
    ok = total = 0
    for y in range(1, h - 1):
        tile = _row_tile(px, w, y)
        for x in range(1, w - 1):
            c = px[x, y]
            total += 1
            if _bright(c) < DARK or (tile and sum(abs(a - b) for a, b in zip(c, tile)) < NEAR):
                ok += 1
    return total > 0 and ok / total >= SYMBOL_SHARE


def tile_rows(img):
    """Each inner row's tile colour: the median of its bright pixels in the tile's own colour (so a crest's white,
    red or grey is not tile); a row with none (the symbol or crest spans it) takes the straight line between its
    nearest known rows, or the nearest one at either end. Then each row takes the median of the five rows around it,
    so a row seen only through a symbol's dim gaps (the Salvage General's mortar) does not stripe the fade."""
    img = img.convert("RGB")
    px, (w, h) = img.load(), img.size
    tint = _tint(px, w, h)
    rows = [_row_tile(px, w, y, tint) for y in range(1, h - 1)]
    known = [i for i, c in enumerate(rows) if c]
    if not known:
        return [_median([px[x, y] for y in range(h) for x in range(w)])] * len(rows)
    out = []
    for i, c in enumerate(rows):
        if c:
            out.append(c)
            continue
        a = max((j for j in known if j < i), default=None)
        b = min((j for j in known if j > i), default=None)
        if a is None or b is None:
            out.append(rows[a if b is None else b])
            continue
        f = (i - a) / (b - a)
        out.append(tuple(round(rows[a][n] + (rows[b][n] - rows[a][n]) * f) for n in range(3)))
    return [_median(out[max(0, i - 2):i + 3]) for i in range(len(out))]


def _tile(img, k, rows=None):
    """The badge's tile redrawn at k times: the row colours (tile_rows) blown up smoothly, the bevel's four edges as
    crisp bands one source pixel wide in their own colours."""
    img = img.convert("RGB")
    px, (w, h) = img.load(), img.size
    strip = Image.new("RGB", (1, h - 2))
    strip.putdata(rows or tile_rows(img))
    out = Image.new("RGB", (w * k, h * k))
    out.paste(strip.resize((w * k, (h - 2) * k), Image.BICUBIC), (0, k))
    d, W, H = ImageDraw.Draw(out), w * k, h * k
    d.rectangle((0, 0, W - 1, k - 1), fill=_median([px[x, 0] for x in range(w)]))
    d.rectangle((0, 0, k - 1, H - 1), fill=_median([px[0, y] for y in range(h)]))
    d.rectangle((W - k, k, W - 1, H - 1), fill=_median([px[w - 1, y] for y in range(1, h)]))
    d.rectangle((k, H - k, W - 1, H - 1), fill=_median([px[x, h - 1] for x in range(1, w)]))
    return out


def redraw_symbol_badge(img, k=8):
    """A tile-with-symbol badge at k times (RGBA, opaque): the tile redrawn, the symbol's brightness map blown up
    smoothly and cut again with a narrow soft edge, filled with the symbol's own colour. The cut is halfway between
    the symbol's darkness and its row's tile brightness, where the game's own anti-aliased edges sit, so thin rings
    lighter than black (the Stealth General's) stay whole."""
    img = img.convert("RGB")
    px, (w, h) = img.load(), img.size
    rows = tile_rows(img)
    tile = _tile(img, k, rows)
    v = Image.new("L", (w, h))
    v.putdata([_bright(px[x, y]) if 0 < x < w - 1 and 0 < y < h - 1 else 255 for y in range(h) for x in range(w)])
    big = v.resize((w * k, h * k), Image.BICUBIC).filter(ImageFilter.GaussianBlur(k / 5))
    inks = [px[x, y] for y in range(1, h - 1) for x in range(1, w - 1) if _bright(px[x, y]) < DARK]
    ink_level = sorted(_bright(c) for c in inks)[len(inks) // 2] if inks else 0
    levels = [round((ink_level + _bright(c)) / 2) for c in rows]
    cut = Image.new("L", (1, h))
    cut.putdata([levels[0]] + levels + [levels[-1]])
    diff = ImageChops.subtract(big, cut.resize((w * k, h * k), Image.BICUBIC), 1.0, 128)   # 128: on the cut
    band = 10
    mask = diff.point(lambda q: 255 if q <= 128 - band else 0 if q >= 128 + band
                      else round(255 * (128 + band - q) / (2 * band)))
    ink = Image.new("RGB", tile.size, _median(inks) if inks else (0, 0, 0))
    return Image.composite(ink, tile, mask).convert("RGBA")


def tile_with_crest(img, crest, k=8):
    """The badge's tile redrawn at k times with `crest` (RGBA) inside the bevel, as large as fits, not stretched,
    centred: how the game's base generals' badges look, with the crest's real resolution."""
    out = _tile(img, k).convert("RGBA")
    s = min((out.width - 2 * k) / crest.width, (out.height - 2 * k) / crest.height)
    c = crest.convert("RGBA").resize((max(1, round(crest.width * s)), max(1, round(crest.height * s))), Image.LANCZOS)
    out.alpha_composite(c, ((out.width - c.width) // 2, (out.height - c.height) // 2))
    return out


def crisp(img, k=8):
    """The badge blown up k times with its square pixels kept (RGBA)."""
    return img.convert("RGBA").resize((img.width * k, img.height * k), Image.NEAREST)


def hd_from(img, crest=None, k=8):
    """The HD badge from a 24x22 one: redrawn when it is a symbol badge, else on a redrawn tile when a crest is
    given, else crisp."""
    if is_symbol_badge(img):
        return redraw_symbol_badge(img, k)
    if crest is not None:
        return tile_with_crest(img, crest, k)
    return crisp(img, k)


def _picture(chaos, name, alpha=False):
    """A MappedImage by name, or None when Chaos has no such picture or its sheet is missing."""
    images = chaos.ini.get("MappedImage", {})
    if not name or name.lower() not in images:
        return None
    try:
        return chaos.picture(dict(cn._fields(images[name.lower()]["lines"])), alpha=alpha)
    except KeyError:
        return None


def badge_image(chaos, general):
    """The general's own badge from the game's lobby (its PlayerTemplate's SideIconImage: a 24x22 picture, blue for
    the USA, orange for China, green for the GLA, with the general's symbol), as a MappedImage name; None when Chaos
    gives none or has no such picture."""
    fields = dict(cn._fields(chaos.ini["PlayerTemplate"][general.template.lower()]["lines"]))
    image = ((fields.get("SideIconImage") or "").split() or [""])[0].lower()
    return image if image and image in chaos.ini["MappedImage"] else None


def side_logo(chaos, family):
    """The side's crest ("USA", "China" or "GLA") at the game's 388 px, RGBA with its transparency; None when the
    picture is missing."""
    return _picture(chaos, CRESTS.get(family), alpha=True)


def hd_badge(chaos, general, k=8):
    """The general's badge at k times (192x176 at 8), RGBA; None when it has none. A base general's crest badge gets
    its side's real crest (hd_from)."""
    src = _picture(chaos, badge_image(chaos, general))
    if src is None:
        return None
    crest = side_logo(chaos, BASE_SIDES[general.side]) if general.side in BASE_SIDES else None
    return hd_from(src, crest, k)
