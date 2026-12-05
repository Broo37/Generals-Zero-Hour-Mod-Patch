"""Scout Report, part 3: the mission picture. The map's own preview picture (the .tga next to the .map) with hill
shading from the height map, north at the top like the in-game minimap (Radar.cpp turns world +y up), an 8 x 8 grid,
the enemy's objects by kind, the numbered groups, hidden traps, reinforcement arrival points, the enemy's routes,
supplies and tech buildings, and the player's start. See docs/superpowers/specs/2026-12-04-scout-report-design.md.
"""
import math
import os

from PIL import Image, ImageChops, ImageDraw, ImageFont

from tools import mapfile
from tools import scout_report as sr

MAP_PX = 1500                       # the map's longer side in pixels
LEFT, TOP, RIGHT = 34, 70, 18
LEGEND_ITEMS, LEGEND_COLUMN, LEGEND_ROW = 17, 300, 30   # legend entries, pixels per column and per row
FONTS = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")

RED, BLUE, ORANGE, PURPLE, PINK = (225, 35, 35), (70, 150, 255), (255, 120, 40), (200, 90, 255), (255, 175, 175)
YELLOW, GREY, GREEN, MAGENTA, CYAN = (255, 225, 0), (155, 155, 155), (70, 225, 95), (255, 60, 220), (60, 230, 230)
WIN_RING, KEEP_RING = (70, 255, 110), (80, 220, 255)       # the notes' targets: destroy to win / keep alive
ROUTE, PATROL = (255, 150, 0, 230), (255, 240, 140, 130)


def font(size, bold=False):
    """Segoe UI (bold) from the Windows fonts folder, else PIL's own font."""
    try:
        return ImageFont.truetype(os.path.join(FONTS, "segoeuib.ttf" if bold else "segoeui.ttf"), size)
    except OSError:
        return ImageFont.load_default()


class Frame:
    """World (x, y) to picture pixels: the playable area scaled so its longer side is MAP_PX, north up."""

    def __init__(self, size):
        self.w, self.h = size
        self.scale = MAP_PX / max(self.w, self.h)
        self.map_w, self.map_h = int(self.w * self.scale + 0.5), int(self.h * self.scale + 0.5)
        self.columns = max(2, min(4, self.map_w // LEGEND_COLUMN))
        legend = 22 + math.ceil(LEGEND_ITEMS / self.columns) * LEGEND_ROW
        self.width, self.height = LEFT + self.map_w + RIGHT, TOP + self.map_h + legend

    def px(self, x, y):
        return LEFT + x * self.scale, TOP + (self.h - y) * self.scale


def hillshade(hm):
    """An "L" picture of the playable height map lit from the north-west, north up (one pixel per cell)."""
    b = hm.border
    cols, rows = hm.width - 2 * b, hm.height - 2 * b
    h = lambda i, j: hm.data[(min(hm.height - 1, max(0, j)) * hm.width) + min(hm.width - 1, max(0, i))]
    k = mapfile.MAP_HEIGHT_SCALE / (2 * mapfile.MAP_XY_FACTOR)
    lx, ly, lz = -0.5, 0.5, 0.707                     # light from the north-west, 45 degrees up
    out = Image.new("L", (cols, rows))
    px = out.load()
    for j in range(rows):
        for i in range(cols):
            gi, gj = i + b, j + b
            dx = (h(gi + 1, gj) - h(gi - 1, gj)) * k
            dy = (h(gi, gj + 1) - h(gi, gj - 1)) * k
            n = math.sqrt(dx * dx + dy * dy + 1)
            shade = (-dx * lx - dy * ly + lz) / n / 1.0
            px[i, rows - 1 - j] = max(0, min(255, int(255 * (0.35 + 0.65 * shade))))
    return out


def background(mission, frame, preview):
    """The map area: the preview picture (or sand when there is none) shaded by the hills, water drawn in blue when
    there is no preview."""
    shade = hillshade(mission.heightmap).resize((frame.map_w, frame.map_h), Image.BILINEAR)
    if preview and os.path.exists(preview):
        base = Image.open(preview).convert("RGB").resize((frame.map_w, frame.map_h), Image.BICUBIC)
    else:
        base = Image.new("RGB", (frame.map_w, frame.map_h), (205, 190, 150))
        d = ImageDraw.Draw(base)
        for pts in mission.water:
            d.polygon([(x * frame.scale, (frame.h - y) * frame.scale) for x, y in pts], fill=(60, 90, 160))
    shaded = Image.composite(base, Image.new("RGB", base.size, (0, 0, 0)),
                             shade.point(lambda v: int(90 + 165 * v / 255)))
    return Image.blend(shaded, Image.new("RGB", base.size, (40, 40, 40)), 0.18)


def _square(d, x, y, r, fill, outline, width=2):
    d.rectangle([x - r, y - r, x + r, y + r], fill=fill, outline=outline, width=width)


def _circle(d, x, y, r, fill, outline=None, width=1):
    d.ellipse([x - r, y - r, x + r, y + r], fill=fill, outline=outline, width=width)


def _triangle(d, x, y, r, fill, outline):
    d.polygon([(x, y - r), (x + r, y + r * 0.8), (x - r, y + r * 0.8)], fill=fill, outline=outline)


def _star(d, x, y, r, fill, outline):
    pts = []
    for k in range(10):
        a = math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.45
        pts.append((x + rr * math.cos(a), y - rr * math.sin(a)))
    d.polygon(pts, fill=fill, outline=outline)


def _cross(d, x, y, r):
    for w, c in ((5, (0, 0, 0)), (3, YELLOW)):
        d.line([x - r, y - r, x + r, y + r], fill=c, width=w)
        d.line([x - r, y + r, x + r, y - r], fill=c, width=w)


def _diamond(d, x, y, r, fill):
    d.polygon([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], fill=fill, outline=(0, 0, 0))


def mark(d, info, x, y):
    """One enemy object's mark by its category; a hidden one has a white edge, one that can hit aircraft a blue
    ring."""
    edge = (255, 255, 255) if info.hidden or info.disguised else (0, 0, 0)
    cat = info.category
    if info.air is not None and cat in ("defense", "vehicle", "infantry", "building"):
        _circle(d, x, y, 11 if cat == "defense" else 9, None, BLUE, 3)
    if cat == "superweapon":
        _star(d, x, y, 16, YELLOW, (0, 0, 0))
    elif cat == "defense":
        _square(d, x, y, 7, RED if info.ground is not None else BLUE, edge)
    elif cat == "building":
        _square(d, x, y, 6, GREY, edge)
    elif cat == "aircraft":
        _triangle(d, x, y, 8, PURPLE, edge)
    elif cat == "vehicle":
        _circle(d, x, y, 5, ORANGE, edge, 2)
    elif cat == "infantry":
        _circle(d, x, y, 3, PINK, edge, 1)
    elif cat == "trap":
        _cross(d, x, y, 5)


def _arrow(d, a, b, color, size=9):
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    tip = ((a[0] + b[0]) / 2 + math.cos(ang) * size / 2, (a[1] + b[1]) / 2 + math.sin(ang) * size / 2)
    left = (tip[0] - size * math.cos(ang - 0.5), tip[1] - size * math.sin(ang - 0.5))
    right = (tip[0] - size * math.cos(ang + 0.5), tip[1] - size * math.sin(ang + 0.5))
    d.polygon([tip, left, right], fill=color)


EDGE = 20                   # how far inside the map edge a mark for something off the map is drawn


def on_map(frame, px, py):
    """(x, y, moved): picture pixels pulled inside the map by EDGE when they fall outside it (an object placed past
    the playable edge); moved says whether they were."""
    x = min(max(px, LEFT + EDGE), LEFT + frame.map_w - EDGE)
    y = min(max(py, TOP + EDGE), TOP + frame.map_h - EDGE)
    inside = LEFT <= px <= LEFT + frame.map_w and TOP <= py <= TOP + frame.map_h
    return (px, py, False) if inside else (x, y, True)


def _label_spot(cx, cy, r, taken, frame):
    """Where a group number goes: on its own ring's line, at the first of 16 points around it (from the top,
    clockwise) that is inside the map and clear of the numbers already placed; the ring's middle when none is."""
    for k in range(16):
        a = math.pi / 2 - k * math.pi / 8
        x, y = cx + r * math.cos(a), cy - r * math.sin(a)
        inside = LEFT + 14 <= x <= LEFT + frame.map_w - 14 and TOP + 14 <= y <= TOP + frame.map_h - 14
        if inside and all(math.hypot(x - tx, y - ty) > 28 for tx, ty in taken):
            return x, y
    return cx, cy


def draw(mission, scout, out_path, preview=None, title=""):
    """Write the picture of a scouted mission (scout: the dict build_scout gives) to out_path as PNG."""
    frame = Frame(mission.size)
    img = Image.new("RGB", (frame.width, frame.height), (24, 26, 30))
    img.paste(background(mission, frame, preview), (LEFT, TOP))
    over = Image.new("RGBA", img.size, (0, 0, 0, 0))      # everything on the map, cut to the map's edge at the end
    d = ImageDraw.Draw(over)
    ui = Image.new("RGBA", img.size, (0, 0, 0, 0))        # grid letters, title, legend
    du = ImageDraw.Draw(ui)
    catalog = scout["catalog"]

    # grid
    bold = font(17, bold=True)
    for k in range(sr.GRID + 1):
        x = LEFT + frame.map_w * k / sr.GRID
        y = TOP + frame.map_h * k / sr.GRID
        d.line([x, TOP, x, TOP + frame.map_h], fill=(255, 255, 255, 55), width=1)
        d.line([LEFT, y, LEFT + frame.map_w, y], fill=(255, 255, 255, 55), width=1)
        if k < sr.GRID:
            du.text((x + frame.map_w / sr.GRID / 2, TOP - 12), chr(ord("A") + k), font=bold, fill=(230, 230, 230),
                    anchor="mm")
            du.text((LEFT / 2, y + frame.map_h / sr.GRID / 2), str(k + 1), font=bold, fill=(230, 230, 230),
                    anchor="mm")

    # routes: patrol loops thin, other routes thick with arrows
    for r in mission.routes():
        color, width = (PATROL, 2) if r.loop else (ROUTE, 4)
        for a, b in r.segments:
            pa, pb = frame.px(*a), frame.px(*b)
            d.line([pa, pb], fill=color, width=width)
            if not r.loop:
                _arrow(d, pa, pb, color)

    # the hand-written notes' trigger areas: the win spot filled green, a lose zone (an enemy getting there loses the
    # mission) filled red, an alarm zone outlined red; their labels go on top of everything at the end
    area_labels = []
    for label, kind, pts in scout.get("areas", []):
        poly = [frame.px(x, y) for x, y in pts]
        if len(poly) < 3:
            continue
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        if kind == "win":
            d.polygon(poly, fill=(70, 255, 110, 150), outline=(0, 0, 0))
            cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
            _circle(d, cx, cy, 16, None, (70, 255, 110), 4)
            area_labels.append((cx, cy - 34, label, (120, 255, 140)))
        elif kind == "lose":
            d.polygon(poly, fill=(255, 40, 40, 110), outline=(255, 60, 60))
            d.line(poly + poly[:1], fill=(255, 60, 60, 255), width=3)
            area_labels.append((sum(xs) / len(xs), sum(ys) / len(ys), label, (255, 170, 110)))
        else:
            d.line(poly + poly[:1], fill=(255, 60, 60, 230), width=3)
            area_labels.append((min(xs) + 60, max(ys) - 16, label, (255, 120, 120)))

    # group rings
    for g in scout["groups"]:
        cx, cy = frame.px(*g.center)
        rr = (g.radius + 45) * frame.scale
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(255, 255, 255, 150), width=2)

    # useful spots, spawn points
    for name, _cell, x, y in scout["spots"]:
        px, py = frame.px(x, y)
        supply = "supply" in name.lower()
        _circle(d, px, py, 8, YELLOW if supply else CYAN, (0, 0, 0), 1)
        d.text((px, py), "$" if supply else "T", font=font(12, bold=True), fill=(0, 0, 0), anchor="mm")
    for p in scout["spawns"]:
        px, py = frame.px(p.x, p.y)
        _diamond(d, px, py, 10, MAGENTA)
        d.text((px, py), "R", font=font(12, bold=True), fill=(255, 255, 255), anchor="mm")

    # the player's own things and the start
    for t in mission.player_things():
        px, py = frame.px(t.x, t.y)
        _circle(d, px, py, 3, GREEN, (0, 0, 0), 1)
    sx, sy = frame.px(*scout["start"][:2])
    _star(d, sx, sy, 14, GREEN, (0, 0, 0))
    d.text((sx, sy + 24), "YOU" + (" ?" if scout["start"][2] else ""), font=font(18, bold=True),
           fill=(120, 255, 140), anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0))

    # enemy marks: traps under the rest, then the groups, then loose units
    for t in scout["traps"]:
        mark(d, catalog.get(t.template), *frame.px(t.x, t.y))
    order = {c: i for i, (c, _l) in enumerate(sr.CATEGORIES)}
    things = [t for g in scout["groups"] for t in g.things] + scout["loose"]
    for t in sorted(things, key=lambda t: -order[catalog.get(t.template).category]):
        mark(d, catalog.get(t.template), *frame.px(t.x, t.y))

    # the notes' targets on top of the enemy marks: a green ring = destroy (or capture) it to win, a cyan ring = keep
    # it alive; a black ring under each so it shows on any ground; the label under the ring (group numbers sit on
    # top of rings); a target just off the map (China10's Command Center) sits on the edge and says so
    for label, kind, x, y in scout.get("targets", []):
        px, py, off = on_map(frame, *frame.px(x, y))
        color = WIN_RING if kind == "win" else KEEP_RING
        _circle(d, px, py, 17, None, (0, 0, 0), 7)
        _circle(d, px, py, 17, None, color, 4)
        if label:
            area_labels.append((px, py + 34, label + (" (off the map)" if off else ""), color))

    # group numbers last, on top
    taken = []
    for g in scout["groups"]:
        cx, cy = frame.px(*g.center)
        x, y = _label_spot(cx, cy, (g.radius + 45) * frame.scale, taken, frame)
        taken.append((x, y))
        _circle(d, x, y, 13, (255, 255, 255), (0, 0, 0), 2)
        d.text((x, y), str(g.number), font=font(15, bold=True), fill=(0, 0, 0), anchor="mm")
    for x, y, label, color in area_labels:
        f = font(16, bold=True)
        x = min(max(x, LEFT + f.getlength(label) / 2 + 8), LEFT + frame.map_w - f.getlength(label) / 2 - 8)
        box = d.textbbox((x, y), label, font=f, anchor="mm")
        d.rounded_rectangle([box[0] - 6, box[1] - 4, box[2] + 6, box[3] + 4], 5, fill=(0, 0, 0, 200))
        d.text((x, y), label, font=f, fill=color, anchor="mm")

    # cut the map layer to the map, then title, north arrow, legend
    edge = Image.new("L", img.size, 0)
    ImageDraw.Draw(edge).rectangle([LEFT, TOP, LEFT + frame.map_w - 1, TOP + frame.map_h - 1], fill=255)
    over.putalpha(ImageChops.multiply(over.getchannel("A"), edge))
    du.text((LEFT, 18), title, font=font(22, bold=True), fill=(240, 240, 240), anchor="lm")
    nx, ny = LEFT + frame.map_w - 16, 22
    du.polygon([(nx, ny - 14), (nx + 9, ny + 8), (nx, ny + 3), (nx - 9, ny + 8)], fill=(240, 240, 240))
    du.text((nx - 22, ny), "N", font=font(18, bold=True), fill=(240, 240, 240), anchor="mm")
    _legend(du, frame)

    img = Image.alpha_composite(Image.alpha_composite(img.convert("RGBA"), over), ui).convert("RGB")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    img.save(out_path, optimize=True)
    return img.size


def _legend(d, frame):
    f = font(15)
    y0 = TOP + frame.map_h + 22
    col = (frame.width - LEFT) / frame.columns
    items = [
        (lambda x, y: _square(d, x, y, 7, RED, (0, 0, 0)), "Defense (hits ground)"),
        (lambda x, y: (_circle(d, x, y, 11, None, BLUE, 3), _square(d, x, y, 7, RED, (0, 0, 0))), "Blue ring: hits aircraft"),
        (lambda x, y: _square(d, x, y, 7, RED, (255, 255, 255)), "White edge: hidden"),
        (lambda x, y: _cross(d, x, y, 5), "Hidden trap"),
        (lambda x, y: _circle(d, x, y, 5, ORANGE, (0, 0, 0), 2), "Tank / vehicle"),
        (lambda x, y: _circle(d, x, y, 3, PINK, (0, 0, 0), 1), "Infantry"),
        (lambda x, y: _triangle(d, x, y, 8, PURPLE, (0, 0, 0)), "Aircraft"),
        (lambda x, y: _square(d, x, y, 6, GREY, (0, 0, 0)), "Other building"),
        (lambda x, y: _star(d, x, y, 12, YELLOW, (0, 0, 0)), "Superweapon"),
        (lambda x, y: _diamond(d, x, y, 10, MAGENTA), "Reinforcements arrive"),
        (lambda x, y: d.line([x - 14, y, x + 14, y], fill=ROUTE, width=4), "Enemy route"),
        (lambda x, y: d.line([x - 14, y, x + 14, y], fill=PATROL, width=2), "Enemy patrol"),
        (lambda x, y: _circle(d, x, y, 8, YELLOW, (0, 0, 0), 1), "$ supplies / T tech building"),
        (lambda x, y: _star(d, x, y, 11, GREEN, (0, 0, 0)), "You (green dots: your units)"),
        (lambda x, y: (_circle(d, x, y, 13, (255, 255, 255), (0, 0, 0), 2),
                       d.text((x, y), "1", font=font(15, bold=True), fill=(0, 0, 0), anchor="mm")),
         "Enemy group, 1 = closest"),
        (lambda x, y: (_circle(d, x, y, 11, None, (0, 0, 0), 6), _circle(d, x, y, 11, None, WIN_RING, 3)),
         "Green ring: destroy to win"),
        (lambda x, y: (_circle(d, x, y, 11, None, (0, 0, 0), 6), _circle(d, x, y, 11, None, KEEP_RING, 3)),
         "Cyan ring: keep it alive"),
    ]
    if len(items) != LEGEND_ITEMS:
        raise ValueError(f"legend has {len(items)} entries, LEGEND_ITEMS says {LEGEND_ITEMS}")
    for k, (icon, text) in enumerate(items):
        x = LEFT + 16 + (k % frame.columns) * col
        y = y0 + (k // frame.columns) * LEGEND_ROW
        icon(x, y)
        d.text((x + 22, y), text, font=f, fill=(225, 225, 225), anchor="lm")
