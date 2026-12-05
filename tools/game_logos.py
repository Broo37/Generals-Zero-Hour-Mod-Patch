"""The game's logos in HD, for any tool: each general's lobby badge at 8x and the sides' 388 px crests.

The game has the generals' badges (Chaos's SideIconImage) only at 24x22. Most are a coloured tile (a vertical colour
fade with a 1-pixel bevel) carrying a near-black symbol: those are redrawn, the tile rebuilt the way the game draws it
and the named symbol drawn from original geometry. The base generals' badges are the side's crest shrunk onto the tile: those
get the redrawn tile with the side's real 388 px crest. Anything else is blown up with its square pixels kept, so a
badge this code does not recognise is never mangled. The pictures are Chaos's and EA's art: made from the user's
install, never committed (docs/game-logos.md)."""
from PIL import Image, ImageDraw

from tools import cameo_names as cn
from tools.badge_symbols import SYMBOLS, symbol_mask

DARK = 40           # brightest channel below this: the symbol's ink
TILE = 90           # brightest channel at least this: a tile colour candidate
CHROMA = 0.12       # a tile pixel's colour (brightness aside) within this of the tile's own, as r, g, b shares

BASE_SIDES = {"America": "USA", "China": "China", "GLA": "GLA"}    # base Side -> its side family
BASE_IMAGES = {"USA": "gameinfoamrca", "China": "gameinfochina", "GLA": "gameinfogla"}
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


def redraw_symbol_badge(img, symbol, k):
    """Composite the named pictogram in the source ink colour over the sampled tile."""
    src = img.convert("RGB")
    interior = src.crop((1, 1, src.width - 1, src.height - 1))
    inks = [c for c in interior.get_flattened_data() if _bright(c) < DARK]
    tile = _tile(src, k)
    tile.paste(_median(inks) if inks else (0, 0, 0), (0, 0, *tile.size), symbol_mask(symbol, tile.size))
    return tile.convert("RGBA")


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
    """Return the named badge at k times its source dimensions, or None for missing art."""
    name = badge_image(chaos, general)
    src = _picture(chaos, name)
    if src is None:
        return None
    if src.size == (24, 22):
        if name in SYMBOLS:
            return redraw_symbol_badge(src, SYMBOLS[name], k)
        family = BASE_SIDES.get(general.side)
        if family and name == BASE_IMAGES[family]:
            crest = side_logo(chaos, family)
            if crest is not None:
                return tile_with_crest(src, crest, k)
    return crisp(src, k)
