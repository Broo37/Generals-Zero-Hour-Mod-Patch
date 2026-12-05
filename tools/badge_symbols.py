"""Original monochrome pictograms for the 12 specialist lobby badges.

All dimensions are design units on a 192 by 176 artboard. Cutouts reveal the sampled tile.
"""
from math import cos, radians, sin

from PIL import Image, ImageDraw


def polar(x, y, radius, angle):
    angle = radians(angle)
    return x + radius * cos(angle), y + radius * sin(angle)


class Stencil:
    """Draw above export resolution so sloping edges and small counters survive reduction."""

    def __init__(self, size):
        self.scale = max(4, (size[0] + 191) // 192 * 4)
        self.image = Image.new("L", (192 * self.scale, 176 * self.scale))
        self.draw = ImageDraw.Draw(self.image)

    def coords(self, points):
        return [(round(x * self.scale), round(y * self.scale)) for x, y in points]

    def polygon(self, points, fill=255):
        self.draw.polygon(self.coords(points), fill=fill)

    def disc(self, x, y, radius, fill=255):
        self.draw.ellipse(self.coords([(x-radius, y-radius), (x+radius, y+radius)]), fill=fill)

    def ring(self, x, y, radius, width):
        self.draw.ellipse(self.coords([(x-radius, y-radius), (x+radius, y+radius)]),
                          outline=255, width=round(width * self.scale))

    def stroke(self, points, width, fill=255):
        self.draw.line(self.coords(points), fill=fill, width=round(width * self.scale), joint="curve")


def air_force(s):
    # Mirror a swept wing, engine shoulder and tailplane across the fuselage.
    right = [(96, 18), (99, 29), (101, 58), (105, 71), (145, 106), (145, 115),
             (108, 100), (104, 104), (102, 120), (121, 136), (122, 142), (101, 136),
             (99, 145), (96, 149)]
    s.polygon(right + [(192-x, y) for x, y in reversed(right[1:-1])])


def armor(s):
    # Eight broad gear teeth framing a recessed hexagonal hub.
    teeth = [polar(96, 88, r, angle+offset) for angle in range(0, 360, 45)
             for r, offset in [(57, -22.5), (57, -13), (70, -9), (70, 9), (57, 13)]]
    s.polygon(teeth)
    s.disc(96, 88, 42, 0)
    s.disc(96, 88, 36)
    s.polygon([polar(96, 88, 17, a) for a in range(0, 360, 60)], 0)


def super_weapon(s):
    # A three-point shield with a large circular opening.
    s.polygon([(33, 21), (61, 42), (79, 37), (96, 18), (113, 37), (131, 42), (159, 21),
               (157, 72), (151, 97), (138, 121), (119, 141), (96, 158),
               (73, 141), (54, 121), (41, 97), (35, 72)])
    s.disc(96, 83, 33, 0)


def laser(s):
    s.polygon([(96, 16), (169, 155), (23, 155)])
    # Eight rays and a central sun cut through the triangle.
    for a in range(0, 360, 45):
        s.polygon([polar(96, 108, 17, a-8), polar(96, 108, 32, a), polar(96, 108, 17, a+8)], 0)
    s.disc(96, 108, 18, 0)


def tank(s):
    # Low turret and a left-facing barrel over a continuous tracked chassis.
    s.polygon([(63, 91), (83, 78), (94, 77), (99, 66), (128, 66), (133, 73), (147, 74),
               (152, 86), (145, 94), (72, 96)])
    s.polygon([(17, 86), (71, 86), (89, 82), (89, 92), (19, 93), (14, 91)])
    s.polygon([(38, 101), (61, 98), (72, 94), (151, 94), (167, 103), (162, 109),
               (149, 127), (62, 127), (45, 119), (32, 109)])
    s.stroke([(49, 109), (63, 120), (147, 120), (157, 108)], 4, 0)
    for x in (70, 87, 104, 121, 138):
        s.disc(x, 110, 5, 0)


def infantry(s):
    # Draw a side-on rifle, then angle the entire silhouette muzzle-up.
    def part(points, fill=255):
        angle = radians(38)
        s.polygon([(96+x*cos(angle)-y*sin(angle), 85+x*sin(angle)+y*cos(angle))
                   for x, y in points], fill)
    part([(-94, -6), (-66, -6), (-65, -13), (-61, -13), (-59, -6), (-41, -6),
          (-39, -10), (1, -10), (5, -14), (22, -14), (24, -9), (40, -9), (41, 3),
          (-32, 3), (-40, -1), (-93, -1)])
    part([(35, -7), (54, -5), (88, -9), (92, 10), (85, 13), (59, 5), (45, 6), (36, 2)])
    part([(20, 1), (31, 1), (37, 17), (27, 19)])
    part([(-7, 1), (9, 1), (7, 12), (2, 23), (-7, 33), (-21, 39), (-27, 31), (-17, 23), (-10, 13)])
    part([(8, 2), (23, 2), (27, 11), (19, 14), (8, 11)])
    part([(12, 3), (21, 3), (22, 9), (16, 10), (12, 8)], 0)


def nuke(s):
    s.ring(96, 88, 70, 6)
    for middle in (-90, 30, 150):
        angles = range(middle-30, middle+31, 2)
        s.polygon([polar(96, 88, 50, a) for a in angles] +
                  [polar(96, 88, 15, a) for a in reversed(angles)])
    s.disc(96, 88, 9)


def special_weapons(s):
    # Fan of light behind a rising burst, enclosed in a medallion.
    s.disc(96, 88, 69)
    for a in (-164, -139, -109, -71, -41, -16):
        s.polygon([polar(96, 103, 17, a), polar(96, 88, 60, a-8),
                   polar(96, 88, 61, a), polar(96, 88, 60, a+8)], 0)


def toxin(s):
    # Three offset crescents meet around one aperture. The inner ring shows
    # through the lobes, while a small gap at each tip opens to the tile.
    for a in (-90, 30, 150):
        s.disc(*polar(96, 90, 30, a), 41)
    for a in (-90, 30, 150):
        s.disc(*polar(96, 90, 46, a), 32, 0)
        s.stroke([polar(96, 90, 66, a), polar(96, 90, 80, a)], 6, 0)
    s.ring(96, 90, 39, 6)
    s.disc(96, 90, 10, 0)
    for a in (-90, 30, 150):
        s.stroke([polar(96, 90, 8, a), polar(96, 90, 19, a)], 4, 0)


def demolition(s):
    # Three faces of a blasting box, with a raised T-handle and loose wire.
    s.stroke([(64, 116), (46, 119), (36, 129), (36, 138), (43, 143), (50, 142)], 4)
    s.polygon([(55, 79), (102, 58), (150, 79), (150, 128), (104, 155), (55, 131)])
    s.stroke([(59, 81), (103, 102), (146, 81)], 4, 0)
    s.stroke([(103, 102), (104, 150)], 4, 0)
    s.polygon([(91, 38), (100, 35), (100, 74), (91, 78)])
    s.polygon([(72, 36), (117, 16), (123, 19), (123, 26), (77, 47), (71, 44)])


def stealth(s):
    for radius, width in [(69, 5), (51, 6), (32, 6)]:
        s.ring(96, 88, radius, width)
    for a in range(0, 360, 90):
        s.stroke([polar(96, 88, 58, a), polar(96, 88, 76, a)], 5)
    s.disc(96, 88, 7)


def salvage(s):
    # Stagger the masonry joints. A raised central brick crowns the wall.
    s.polygon([(34, 37), (71, 37), (77, 25), (115, 25), (121, 37), (158, 37),
               (158, 66), (34, 66)])
    for left, right in [(34, 68), (77, 115), (124, 158)]:
        s.polygon([(left+2, 75), (right, 75), (right, 106), (right-2, 108),
                   (left, 108), (left, 77)])
    s.polygon([(34, 117), (158, 117), (158, 146), (34, 146)])


SYMBOLS = {
    "gameinfoairforce": air_force, "gameinfoarmor": armor,
    "gameinfosuperweapon": super_weapon, "gameinfolaser": laser,
    "gameinfotank": tank, "gameinfoinfantry": infantry, "gameinfonuke": nuke,
    "gameinfospecialweapons": special_weapons, "gameinfotoxins": toxin,
    "gameinfodemolition": demolition, "gameinfostealth": stealth, "gameinfosalvage": salvage,
}


def symbol_mask(symbol, size):
    stencil = Stencil(size)
    symbol(stencil)
    return stencil.image.resize(size, Image.Resampling.LANCZOS)
