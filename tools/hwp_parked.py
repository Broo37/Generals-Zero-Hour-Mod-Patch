"""Heavy Weapons Plant parked vehicles (2026-12-22, docs/superpowers/specs/2026-12-22-heavy-weapons-plant-parked-design.md):
the USA plants show Crazy Mod's Fan Truck, 1.4x, parked sideways on the War Factory's crane pad; the GLA plants show
the game's SCUD Launcher, real size, sideways under the Arms Dealer's open shed (the user's picks B and E on
previews/heavy-weapons-plant-usa-gla-final.png). Like the China plants' roof missile (tools/hwp_missile.py), each is a
copy of the vehicle's model made at build time and shown by one more Draw module on the plant: renamed (only the name
fields, the same length: the SCUD's texture is named after its model and keeps its name), its animation chunk left
out, scaled, turned about the up axis and moved onto its spot, with the turn and the move on the root's child pivots
(the engine ignores the root pivot's own transform)."""
import collections
import math
import re

import numpy as np

from tools import hwp_missile as hm
from tools import w3d_render as wr


class ParkedMismatch(ValueError):
    """A parked vehicle's source model, or a plant's factory, is not as this build expects: nothing is written."""


# side; source model, its size; its internal name and ours (the same length); our model's path; the name fields that
# hold the name, pivots, meshes, top-level animation chunks the source has; scale; turn about the up axis (degrees,
# + = +X toward +Y); where the vehicle's box centre goes on the factory's ground plan, and its bottom's height; the
# factory body both were measured on; the Draw module's show / hide lines (the vehicle's own default ones);
# whether the source is Crazy Mod's (else the game's)
Parked = collections.namedtuple("Parked", "side source source_size old_name model path name_count pivots meshes "
                                          "animations scale turn spot bottom body show_hide from_crazy")
FAN = Parked("USA", "Art\\W3D\\AVFanTruck.w3d", 49937, "AVFANTRUCK", "PRIVHWFANT", "Art\\W3D\\PRIVHWFANT.w3d", 27, 18,
             12, 1, 1.4, -90.0, (36.0, 24.2), 0.8, "ABWarFact", (), True)      # bottom: the crane pad's top
SCUD = Parked("GLA", "Art\\W3D\\UVScudLchr.w3d", 137220, "UVSCUDLCHR", "PRIVHWSCUD", "Art\\W3D\\PRIVHWSCUD.w3d", 55,
              49, 26, 0, 1.0, 90.0, (29.6, 27.2), 0.0, "UBArmDeal",            # the shed has no floor slab
              ("ShowSubObject = TURRET", "HideSubObject = TURRETUP01 TURRETUP02"), False)
PARKED = {"USA": FAN, "GLA": SCUD}

HIER_HEADER, HLOD_HEADER, HLOD_SUB = 0x101, 0x701, 0x704
# (chunk, offset in its body, size) of each name field the rename touches: the hierarchy's name, each mesh's
# container name, the HLOD's name and its hierarchy's name, each HLOD sub-object's "CONTAINER.MESH"
NAME_FIELDS = ((HIER_HEADER, 4, 16), (hm.MESH_HEADER, 24, 16), (HLOD_HEADER, 8, 16), (HLOD_HEADER, 24, 16),
               (HLOD_SUB, 4, 32))
# a W3DModelDraw hides sub-objects named HEADLIGHT... except at NIGHT (EA W3DModelDraw::replaceModelConditionState /
# hideAllHeadlights): the beams stay out of the box the vehicle is placed by
LIGHTS = "HEADLIGHT"


def source(parked, chaos, crazy):
    """The vehicle's model as the game reads it: Crazy Mod's (the copy the plant ships for the unit) or the game's
    (Chaos's archives, then Zero Hour's)."""
    data = crazy.read(parked.source) if parked.from_crazy else wr.ArtFiles.for_chaos(chaos).read(parked.source)
    if data is None:
        raise ParkedMismatch(f"{parked.source} not found in Chaos or Zero Hour")
    return bytes(data)


def _fields(data):
    """(start, size) of every name field (NAME_FIELDS) in the model."""
    for cid, body, _size in hm._walk(data):
        for fid, off, n in NAME_FIELDS:
            if cid == fid:
                yield body + off, n


def _name_count(data, name):
    return sum(1 for at, n in _fields(data) if re.search(b"(?i)" + name.encode(), data[at:at + n]))


def _check(parked, data):
    if len(data) != parked.source_size:
        raise ParkedMismatch(f"{parked.source}: {len(data)} bytes, expected {parked.source_size}")
    top = [cid for cid, _b, _s, _h in wr.chunks(data)]
    pivots = sum(size // hm.PIVOT_SIZE for cid, _b, size in hm._walk(data) if cid == hm.PIVOTS)
    got = (top.count(hm.HIERARCHY), top.count(hm.MESH), top.count(hm.ANIMATION), pivots)
    if got != (1, parked.meshes, parked.animations, parked.pivots):
        raise ParkedMismatch(f"{parked.source}: hierarchies, meshes, animations, pivots {got}, expected "
                             f"{(1, parked.meshes, parked.animations, parked.pivots)}")
    names = _name_count(data, parked.old_name)
    if names != parked.name_count:
        raise ParkedMismatch(f"{parked.source}: {names} name fields hold {parked.old_name}, expected "
                             f"{parked.name_count}")


def _renamed(parked, data):
    """The name fields' old name -> ours (case-blind; the same length, so each field keeps its size)."""
    out, old, new = bytearray(data), parked.old_name.encode(), parked.model.encode()
    for at, n in list(_fields(out)):
        out[at:at + n] = re.sub(b"(?i)" + old, new, bytes(out[at:at + n]))
    return bytes(out)


def _z_turn(deg):
    """The quaternion (x, y, z, w) of a turn by `deg` degrees about the up axis."""
    a = math.radians(deg) / 2
    return (0.0, 0.0, math.sin(a), math.cos(a))


def shown_parts(parked, data):
    """The parts of our model `data` the plant shows by day: the Draw module's show / hide lines applied, the HEADLIGHT
    beams left out."""
    hide_show = wr.hide_show_entries(parked.show_hide)
    return [p for p in wr.load_model(hm._One(data, parked.path), parked.model, hide_show) if LIGHTS not in p.mesh.key]


def parked_model(parked, data):
    """Our model from the vehicle's source model bytes `data` (see the module text). ParkedMismatch when `data` is not
    the model this build expects."""
    data = bytes(data)
    _check(parked, data)
    kept = b"".join(data[body - 8:body + size] for cid, body, size, _h in wr.chunks(data) if cid != hm.ANIMATION)
    scaled = hm._scaled(_renamed(parked, kept), parked.scale)
    turn = _z_turn(parked.turn)
    v = np.vstack([p.verts for p in shown_parts(parked, hm._turned(scaled, np.zeros(3), turn))])
    lo, hi = v.min(0), v.max(0)
    move = np.array([parked.spot[0] - (lo[0] + hi[0]) / 2, parked.spot[1] - (lo[1] + hi[1]) / 2,
                     parked.bottom - lo[2]])
    return bytes(hm._turned(scaled, move, turn))
