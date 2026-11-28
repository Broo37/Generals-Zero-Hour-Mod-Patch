"""Set spots inside the player's base where warned enemy strikes land (strike warnings, 2026-11-27).

Four spots around the waypoint Player_1_Start: on flat, dry, playable ground near the start's height and away from
enemy buildings, spread apart. The pick is deterministic, so every build of the same map gives the same spots.
"""
import math
import re

from tools import mapfile
from tools.patch_truce import ENEMIES

RADII = (250.0, 300.0, 200.0, 350.0)
ANGLES = tuple(i * 22.5 for i in range(16))
EDGE_MARGIN = 50.0
MAX_RISE = 20.0  # height difference to the start, at the spot and 30 around it
PROBE = 30.0
ENEMY_GAP = 300.0
MIN_SPACING = 200.0
COUNT = 4


def inside(p, area):
    """Even-odd point-in-polygon test."""
    x, y = p
    hit = False
    for (x1, y1), (x2, y2) in zip(area, area[1:] + area[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def enemy_points(path, buf):
    """Positions of the enemy sides' buildings: build-list entries (traps left out) and placed structures (traps,
    mines and walls left out)."""
    enemies = set(ENEMIES[path])
    owners = mapfile.team_owners(buf)
    entries = mapfile.build_lists(buf)
    structures = {e.template for e in entries}
    out = [(e.x, e.y) for e in entries if e.side in enemies and "trap" not in e.template.lower()]
    out += [(o.x, o.y) for o in mapfile.placed(buf) if owners.get(o.team) in enemies
            and o.template in structures and not re.search("trap|mine|wall", o.template, re.I)]
    return out


def _passes(p, hm, start_h, water, enemy):
    x, y = p
    if not (hm.playable(x - EDGE_MARGIN, y - EDGE_MARGIN) and hm.playable(x + EDGE_MARGIN, y + EDGE_MARGIN)):
        return False
    if any(inside(p, area) for area in water):
        return False
    probes = [(x, y), (x + PROBE, y), (x - PROBE, y), (x, y + PROBE), (x, y - PROBE)]
    if any(abs(hm.height_at(*q) - start_h) > MAX_RISE for q in probes):
        return False
    return all(math.dist(p, q) >= ENEMY_GAP for q in enemy)


def pick_base_spots(path, buf):
    """The 4 base spots of a map, as ((x, y), ...). Raises ValueError if the map has too few good spots."""
    (sx, sy), = mapfile.waypoints(buf)["Player_1_Start"]
    hm = mapfile.heightmap(buf)
    start_h = hm.height_at(sx, sy)
    water, enemy = mapfile.water_areas(buf), enemy_points(path, buf)
    cands = []
    for r in RADII:
        for a in ANGLES:
            p = (round(sx + r * math.cos(math.radians(a)), 1), round(sy + r * math.sin(math.radians(a)), 1))
            if _passes(p, hm, start_h, water, enemy):
                cands.append(p)
    if len(cands) < COUNT:
        raise ValueError(f"{path}: only {len(cands)} good base spots")
    picked = [cands[0]]
    while len(picked) < COUNT:
        best = max(cands, key=lambda c: min(math.dist(c, q) for q in picked))
        picked.append(best)
    spacing = min(math.dist(a, b) for i, a in enumerate(picked) for b in picked[i + 1:])
    if spacing < MIN_SPACING:
        raise ValueError(f"{path}: base spots only {spacing:.0f} apart")
    return tuple(picked)
