"""Real-model renderer (2026-12-21 Cameo Names real-model art): draw a Chaos unit or building from its own W3D
model(s) and textures at the button-picture angle, as the shape reference Codex redraws a button picture from.
Reads the installed mod read-only (Chaos's archives first, then Zero Hour's, then the original Generals folder's);
anything missing stops with W3DMismatch instead of drawing a unit without a part.
Design: docs/superpowers/specs/2026-12-21-cameo-names-real-model-art-design.md."""
import collections
import dataclasses
import struct

import numpy as np

from tools import bigfile
from tools import cameo_names as cn


class W3DMismatch(ValueError):
    """A model, its hierarchy or a texture is missing, or a W3D file is not as this reader expects."""


# W3D chunk ids (WW3D2 w3d_file.h)
MESH, VERTICES, INFLUENCES, MESH_HEADER3, TRIANGLES = 0x00, 0x02, 0x0E, 0x1F, 0x20
SHADERS, VERTEX_MATERIALS, VERTEX_MATERIAL_INFO, TEXTURES, TEXTURE_NAME = 0x29, 0x2A, 0x2D, 0x30, 0x32
MATERIAL_PASS, VERTEX_MATERIAL_IDS, SHADER_IDS, TEXTURE_STAGE, TEXTURE_IDS, STAGE_TEXCOORDS = \
    0x38, 0x39, 0x3A, 0x48, 0x49, 0x4A
HIERARCHY, PIVOTS, HLOD, HLOD_HEADER, HLOD_LOD_ARRAY, HLOD_SUB_OBJECT = 0x100, 0x102, 0x700, 0x701, 0x702, 0x704
HIDDEN, COLLISION_BOX = 0x1000, 0x1                    # mesh attributes: smoke, flags, muzzle flashes; boxes
GEOMETRY_MASK, GEOMETRY_NORMAL, GEOMETRY_SKIN = 0x00FF0000, 0x0, 0x00020000


def chunks(data, off=0, end=None):
    """(id, body start, body size, holds sub-chunks) of each chunk on one level from `off` to `end`; W3DMismatch when
    a chunk runs past `end`."""
    end = len(data) if end is None else end
    while off + 8 <= end:
        cid, size = struct.unpack_from("<II", data, off)
        holds, size = bool(size & 0x80000000), size & 0x7FFFFFFF
        body = off + 8
        if body + size > end:
            raise W3DMismatch(f"W3D chunk 0x{cid:X} at {off} runs past its parent ({body + size} > {end})")
        yield cid, body, size, holds
        off = body + size


def _cstr(raw):
    return raw.split(b"\0")[0].decode("latin-1")


class ArtFiles:
    """Art files the game would read: archive by archive in `dirs` (each folder's .gib/.big sorted by name), the
    first archive holding a path wins (cameo_names._archives)."""

    def __init__(self, dirs):
        self._arch = cn._archives(dirs)
        self._textures = {}                                  # texture cache (render)

    @classmethod
    def for_chaos(cls, chaos):
        return cls(chaos._dirs)

    def read(self, path):
        key = path.lower()
        for archive, index in self._arch:
            if key in index:
                return bigfile.read_file(archive, index[key])
        return None


@dataclasses.dataclass
class Mesh:
    key: str                         # "CONTAINER.MESH", upper case (the HLOD's sub-object name)
    attr: int
    verts: np.ndarray                # (N, 3) in its bone's space
    tris: np.ndarray                 # (M, 3) vertex indices
    infl: np.ndarray | None = None   # (N,) bone per vertex (skins)
    shaders: list = dataclasses.field(default_factory=list)      # 16 bytes each (W3dShaderStruct)
    diffuse: list = dataclasses.field(default_factory=list)      # RGB 0-1 per vertex material
    tex_names: list = dataclasses.field(default_factory=list)
    shader_ids: np.ndarray | None = None                         # per triangle, or one for all
    tex_ids: np.ndarray | None = None                            # per triangle, or one for all (first stage)
    uv: np.ndarray | None = None                                 # (N, 2), first stage


Part = collections.namedtuple("Part", "mesh verts")              # verts: (N, 3) in model space


def _ints(data, body, size):
    return np.frombuffer(data, "<u4", size // 4, body).astype(np.int64)


def _parse_mesh(data, body, size):
    m = {"shaders": [], "diffuse": [], "tex_names": []}
    for cid, b, s, _ in chunks(data, body, body + size):
        if cid == MESH_HEADER3:
            m["attr"] = struct.unpack_from("<I", data, b + 4)[0]
            m["key"] = (_cstr(data[b + 24:b + 40]) + "." + _cstr(data[b + 8:b + 24])).upper()
        elif cid == VERTICES:
            m["verts"] = np.frombuffer(data, "<f4", s // 4, b).reshape(-1, 3).astype(np.float64)
        elif cid == TRIANGLES:                               # W3dTriStruct: 3 indices, attributes, normal, dist
            m["tris"] = np.frombuffer(data, "<u4", s // 4, b).reshape(-1, 8)[:, :3].astype(np.int64)
        elif cid == INFLUENCES:                              # W3dVertInfStruct: bone index + 6 bytes
            m["infl"] = np.frombuffer(data, "<u2", s // 2, b).reshape(-1, 4)[:, 0].astype(np.int64)
        elif cid == SHADERS:
            m["shaders"] = [bytes(data[b + i:b + i + 16]) for i in range(0, s, 16)]
        elif cid == VERTEX_MATERIALS:
            for _c, b2, s2, _ in chunks(data, b, b + s):
                for c3, b3, _s3, _ in chunks(data, b2, b2 + s2):
                    if c3 == VERTEX_MATERIAL_INFO:            # attributes, ambient RGBx, diffuse RGBx, ...
                        m["diffuse"].append(np.frombuffer(data, "u1", 3, b3 + 8).astype(np.float64) / 255)
        elif cid == TEXTURES:
            for _c, b2, s2, _ in chunks(data, b, b + s):
                for c3, b3, s3, _ in chunks(data, b2, b2 + s2):
                    if c3 == TEXTURE_NAME:
                        m["tex_names"].append(_cstr(data[b3:b3 + s3]))
        elif cid == MATERIAL_PASS and "shader_ids" not in m:  # first pass only
            m["shader_ids"] = None
            for c2, b2, s2, _ in chunks(data, b, b + s):
                if c2 == SHADER_IDS:
                    m["shader_ids"] = _ints(data, b2, s2)
                elif c2 == TEXTURE_STAGE and "tex_ids" not in m:   # first stage only
                    m["tex_ids"] = None
                    for c3, b3, s3, _ in chunks(data, b2, b2 + s2):
                        if c3 == TEXTURE_IDS:
                            m["tex_ids"] = _ints(data, b3, s3)
                        elif c3 == STAGE_TEXCOORDS:
                            m["uv"] = np.frombuffer(data, "<f4", s3 // 4, b3).reshape(-1, 2).astype(np.float64)
    if not {"key", "verts", "tris"} <= m.keys():
        return None
    return Mesh(**m)


def _quat(x, y, z, w):
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def _parse_hierarchy(data, body, size):
    """World matrix (4 x 4) per pivot; pivots come parents first (W3dPivotStruct, 60 bytes, quaternion x y z w)."""
    world = []
    for cid, b, s, _ in chunks(data, body, body + size):
        if cid != PIVOTS:
            continue
        for i in range(0, s - s % 60, 60):
            _name, parent, tx, ty, tz, _ex, _ey, _ez, qx, qy, qz, qw = struct.unpack_from("<16sI3f3f4f", data, b + i)
            local = np.eye(4)
            local[:3, :3], local[:3, 3] = _quat(qx, qy, qz, qw), (tx, ty, tz)
            if parent != 0xFFFFFFFF and parent >= len(world):
                raise W3DMismatch(f"pivot {len(world)} names parent {parent} that comes after it")
            world.append(local if parent == 0xFFFFFFFF else world[parent] @ local)
    return world


def _hierarchy_in(data):
    return next((_parse_hierarchy(data, b, s) for cid, b, s, _ in chunks(data) if cid == HIERARCHY), None)


def load_model(files, name):
    """The drawn parts of model `name` (Art\\W3D\\<name>.W3D): the HLOD's last (full detail) LOD array, each mesh
    placed by its bone (skins per vertex by their influence bones); hidden meshes, collision boxes and other geometry
    types skipped. A missing model or hierarchy raises W3DMismatch."""
    data = files.read(f"Art\\W3D\\{name}.W3D")
    if data is None:
        raise W3DMismatch(f"model {name} not found (Art\\W3D\\{name}.W3D)")
    meshes, subs, hier_name = {}, None, None
    for cid, b, s, _ in chunks(data):
        if cid == MESH:
            m = _parse_mesh(data, b, s)
            if m is not None:
                meshes[m.key] = m
        elif cid == HLOD:
            arrays = []
            for c2, b2, s2, _ in chunks(data, b, b + s):
                if c2 == HLOD_HEADER:
                    hier_name = _cstr(data[b2 + 24:b2 + 40])
                elif c2 == HLOD_LOD_ARRAY:
                    arrays.append([(struct.unpack_from("<I", data, b3)[0], _cstr(data[b3 + 4:b3 + 36]).upper())
                                   for c3, b3, _s3, _ in chunks(data, b2, b2 + s2) if c3 == HLOD_SUB_OBJECT])
            subs = arrays[-1] if arrays else []
    hier = _hierarchy_in(data)
    if hier is None and hier_name:
        hdata = files.read(f"Art\\W3D\\{hier_name}.W3D")
        hier = _hierarchy_in(hdata) if hdata is not None else None
        if hier is None:
            raise W3DMismatch(f"model {name}: hierarchy {hier_name} not found (Art\\W3D\\{hier_name}.W3D)")
    if subs is None:                                         # a plain mesh file: every mesh where it is
        subs = [(0, key) for key in meshes]
    parts = []
    for bone, key in subs:
        m = meshes.get(key)
        if m is None:                                        # boxes, aggregates, proxies: not meshes
            continue
        geometry = m.attr & GEOMETRY_MASK
        if m.attr & (HIDDEN | COLLISION_BOX) or geometry not in (GEOMETRY_NORMAL, GEOMETRY_SKIN):
            continue
        if geometry == GEOMETRY_SKIN:
            if hier is None or m.infl is None or len(m.infl) != len(m.verts) or m.infl.max(initial=0) >= len(hier):
                raise W3DMismatch(f"model {name}: skin {key} has no usable bones")
            mats = np.stack([hier[i] for i in m.infl])       # (N, 4, 4)
            verts = np.einsum("nij,nj->ni", mats[:, :3, :3], m.verts) + mats[:, :3, 3]
        elif hier is not None:
            if bone >= len(hier):
                raise W3DMismatch(f"model {name}: {key} on bone {bone}, hierarchy has {len(hier)}")
            verts = m.verts @ hier[bone][:3, :3].T + hier[bone][:3, 3]
        else:
            verts = m.verts
        parts.append(Part(m, verts))
    return parts
