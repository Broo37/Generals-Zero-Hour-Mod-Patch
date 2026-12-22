"""Heavy Weapons Plant missile look (2026-12-21, docs/superpowers/specs/2026-12-21-heavy-weapons-plant-missile-design.md):
the China plants show the V4's missile standing nose-up in the War Factory's main hall roof, like the plant's button
picture. The missile is a copy of Chaos's Art\\W3D\\AVTmhwk_M.w3d made at build time: every internal name AVTMHWK_M ->
PRIVHWMSL (the same length, so the file keeps its size and the game never mixes it up with the flying missile), its
animation chunk left out (a building never plays it), 2.3x bigger, turned nose-up and moved into the roof bay. The
turn and the move go on the pivots under the root: the engine ignores the root pivot's own transform (EA htree.cpp
HTreeClass::Base_Update sets Pivot[0].Transform = root) and reads only each pivot's translation and quaternion
(HTreeClass::read_pivots)."""
import math
import re
import struct

import numpy as np

from tools import w3d_render as wr


class MissileMismatch(ValueError):
    """Chaos's V4 missile model is not as this build expects: nothing is written."""


SOURCE = "Art\\W3D\\AVTmhwk_M.w3d"
SOURCE_SIZE = 18091
OLD_NAME = b"AVTMHWK_M"
MODEL = "PRIVHWMSL"
MODEL_PATH = "Art\\W3D\\PRIVHWMSL.w3d"
NAME_COUNT = 15             # hierarchy, 6 mesh containers, HLOD name + its hierarchy name, 6 HLOD sub-objects
SCALE = 2.3                 # size C, the user's pick (previews/heavy-weapons-plant-missile-sizes.png)
SPOT = (-4.0, -27.0)        # the War Factory's main hall roof bay (NBWarFact model space; hall top 45)
BOTTOM = 28.0               # the missile's bottom, inside the bay

PIVOT_COUNT, MESH_COUNT = 7, 6
MESH, VERTICES, MESH_HEADER, HIERARCHY, PIVOTS, ANIMATION = 0x00, 0x02, 0x1F, 0x100, 0x102, 0x200
PIVOT_SIZE = 60             # W3dPivotStruct: name[16], parent, translation (+20), euler (+32), quaternion x y z w (+44)
HEADER_BOUNDS = 76          # W3dMeshHeader3Struct: Min (+76), Max (+88), SphCenter (+100), SphRadius (+112)
NOSE_UP = (0.0, -math.sqrt(0.5), 0.0, math.sqrt(0.5))       # -90 degrees about Y: +X (the nose) -> +Z
ROOT = 0


def chaos_source(chaos):
    """The V4 missile model as the game reads it (Chaos's archives, then Zero Hour's)."""
    data = wr.ArtFiles.for_chaos(chaos).read(SOURCE)
    if data is None:
        raise MissileMismatch(f"{SOURCE} not found in Chaos or Zero Hour")
    return bytes(data)


def _walk(data, off=0, end=None):
    """(id, body start, body size) of every chunk, depth first."""
    for cid, body, size, holds in wr.chunks(data, off, end):
        yield cid, body, size
        if holds:
            yield from _walk(data, body, body + size)


def _qmul(a, b):
    """Quaternion product a * b (x, y, z, w): the turn b, then a."""
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz)


def _check(data):
    if len(data) != SOURCE_SIZE:
        raise MissileMismatch(f"{SOURCE}: {len(data)} bytes, expected {SOURCE_SIZE}")
    names = len(re.findall(b"(?i)" + OLD_NAME, data))
    if names != NAME_COUNT + 2:
        raise MissileMismatch(f"{SOURCE}: {names} names {OLD_NAME.decode()}, expected {NAME_COUNT + 2}")
    top = [cid for cid, _b, _s, _h in wr.chunks(data)]
    pivots = sum(size // PIVOT_SIZE for cid, _b, size in _walk(data) if cid == PIVOTS)
    if (top.count(ANIMATION), top.count(HIERARCHY), top.count(MESH), pivots) != (1, 1, MESH_COUNT, PIVOT_COUNT):
        raise MissileMismatch(f"{SOURCE}: chunks {[hex(c) for c in top]}, {pivots} pivots: not the expected layout")


def _scaled(data, scale=SCALE):
    """The model x `scale`: vertices, pivot translations, mesh header bounds (a uniform scale keeps the normals).
    Shared with tools/hwp_parked.py (2026-12-22)."""
    out = bytearray(data)
    for cid, body, size in _walk(out):
        if cid == VERTICES:
            v = np.frombuffer(out, "<f4", size // 4, body) * scale
            out[body:body + size] = v.astype("<f4").tobytes()
        elif cid == MESH_HEADER:
            b = struct.unpack_from("<10f", out, body + HEADER_BOUNDS)
            struct.pack_into("<10f", out, body + HEADER_BOUNDS, *(x * scale for x in b))
        elif cid == PIVOTS:
            for p in range(body, body + size - size % PIVOT_SIZE, PIVOT_SIZE):
                t = struct.unpack_from("<3f", out, p + 20)
                struct.pack_into("<3f", out, p + 20, *(x * scale for x in t))
    return out


def _turned(data, move, turn=NOSE_UP):
    """The model turned by the quaternion `turn` (x, y, z, w; the missile's: nose-up), then moved by `move`: every
    pivot whose parent is the root gets the turn before its own rotation and its translation turned plus `move`; the
    root pivot stays as it is. Shared with tools/hwp_parked.py (2026-12-22)."""
    out = bytearray(data)
    rot = wr._quat(*turn)
    for cid, body, size in _walk(out):
        if cid != PIVOTS:
            continue
        for p in range(body, body + size - size % PIVOT_SIZE, PIVOT_SIZE):
            if struct.unpack_from("<i", out, p + 16)[0] != ROOT:
                continue
            t = np.array(struct.unpack_from("<3f", out, p + 20))
            q = struct.unpack_from("<4f", out, p + 44)
            struct.pack_into("<3f", out, p + 20, *(rot @ t + move))
            struct.pack_into("<4f", out, p + 44, *_qmul(turn, q))
    return out


class _One:
    """w3d_render's file reader over one model file, served at `path`."""

    def __init__(self, data, path=MODEL_PATH):
        self.data, self.path = bytes(data), path

    def read(self, path):
        return self.data if path.lower() == self.path.lower() else None


MODULE_TAG = "ModuleTag_PRIVHWPMissile"
# A second Draw on the plant: the missile by default, nothing while the plant is built (the War Factory rises with
# ADJUST_HEIGHT_BY_CONSTRUCTION_PERCENT), sold or rubble. Selling sinks the plant with PARTIALLY_CONSTRUCTED +
# ACTIVELY_BEING_CONSTRUCTED, then keeps it a moment with SOLD alone (EA BuildAssistant.cpp): without the SOLD state
# the missile would pop back up then. When the collapse ends, StructureCollapseUpdate clears RUBBLE and sets
# POST_COLLAPSE for the last frames before the object goes (final review 2026-12-21: it flashed back). The best state
# is EA's SparseMatchFinder pick (most matching flags, then the fewest extra ones), so damaged, snow and night plants
# fall back to the default: the missile.
# (the NONE states are shared with the USA / GLA plants' parked vehicles, tools/hwp_parked.py, 2026-12-22)
NONE_STATES = (
    "    ConditionState = AWAITING_CONSTRUCTION PARTIALLY_CONSTRUCTED ACTIVELY_BEING_CONSTRUCTED",
    "      Model = NONE",
    "    End",
    "    ConditionState = SOLD",
    "      Model = NONE",
    "    End",
    "    ConditionState = RUBBLE",
    "      Model = NONE",
    "    End",
    "    ConditionState = POST_COLLAPSE",
    "      Model = NONE",
    "    End",
)
DRAW_LINES = (
    f"  Draw = W3DModelDraw {MODULE_TAG}",
    "    OkToChangeModelColor = Yes",
    "    DefaultConditionState",
    f"      Model = {MODEL}",
    "    End",
    *NONE_STATES,
    "  End",
)

# SPOT and BOTTOM were measured on this body: the China War Factory's (all 4 China factories use it, 2026-12-21)
BODY_MODEL = "NBWarFact"


def check_body(text):
    """None when the Object's first W3DModelDraw shows BODY_MODEL in its DefaultConditionState; MissileMismatch
    otherwise (another body would float or bury the missile)."""
    draw = re.search(r"(?mi)^[ \t]*Draw[ \t]*=[ \t]*W3DModelDraw\b", text)
    state = draw and re.compile(r"(?mi)^[ \t]*DefaultConditionState\b").search(text, draw.end())
    model = state and re.compile(r"(?mi)^[ \t]*Model[ \t]*=[ \t]*(\S+)").search(text, state.end())
    if not model or model.group(1).lower() != BODY_MODEL.lower():
        raise MissileMismatch(f"the factory's body is {model.group(1) if model else 'not found'}, not {BODY_MODEL}: "
                              f"the missile's SPOT / BOTTOM were measured on {BODY_MODEL}")


def draw_block(eol):
    """The missile's Draw module, each line ending in `eol`."""
    return "".join(line + eol for line in DRAW_LINES)


def insert_module(text, tag, block, error=MissileMismatch):
    """An Object file's text (one Object block, as heavy_weapons_plant.plant_object makes it) with the Draw module
    `block(eol)` before the Object's final column-0 End (the last line that is not blank or only a comment), in that
    line's line ending. `error` when that line is not End or the text already has `tag`. Shared with
    tools/hwp_parked.py (2026-12-22)."""
    if tag in text:
        raise error(f"the Object already has {tag}")
    lines = text.splitlines(keepends=True)
    for i in range(len(lines) - 1, -1, -1):
        code = re.split(r";|//", lines[i].rstrip("\r\n"), maxsplit=1)[0]
        if not code.strip():
            continue
        if code.rstrip() != "End":
            break
        eol = lines[i][len(lines[i].rstrip("\r\n")):] or "\r\n"
        return "".join(lines[:i]) + block(eol) + "".join(lines[i:])
    raise error("no final 'End' line closing the Object")


def add_draw(text):
    """An Object file's text with the missile's Draw module before its final End (insert_module). MissileMismatch
    when that line is not End or the text already has the module."""
    return insert_module(text, MODULE_TAG, draw_block)


def missile_model(data):
    """The plant's missile model from Chaos's AVTmhwk_M.w3d bytes `data` (see the module text). MissileMismatch when
    `data` is not the model this build expects."""
    data = bytes(data)
    _check(data)
    kept = b"".join(data[body - 8:body + size] for cid, body, size, _h in wr.chunks(data) if cid != ANIMATION)
    renamed, n = re.subn(b"(?i)" + OLD_NAME, MODEL.encode("latin-1"), kept)
    if n != NAME_COUNT:
        raise MissileMismatch(f"{SOURCE}: {n} names outside the animation, expected {NAME_COUNT}")
    scaled = _scaled(renamed)
    v = np.vstack([p.verts for p in wr.load_model(_One(_turned(scaled, np.zeros(3))), MODEL)])
    lo, hi = v.min(0), v.max(0)
    move = np.array([SPOT[0] - (lo[0] + hi[0]) / 2, SPOT[1] - (lo[1] + hi[1]) / 2, BOTTOM - lo[2]])
    return bytes(_turned(scaled, move))
