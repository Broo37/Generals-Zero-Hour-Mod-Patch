"""Real-model renderer (2026-12-21 Cameo Names real-model art): draw a Chaos unit or building from its own W3D
model(s) and textures at the button-picture angle, as the shape reference Codex redraws a button picture from.
Reads the installed mod read-only (Chaos's archives first, then Zero Hour's, then the original Generals folder's);
anything missing stops with W3DMismatch instead of drawing a unit without a part.
Design: docs/superpowers/specs/2026-12-21-cameo-names-real-model-art-design.md."""
import collections
import dataclasses
import io
import math
import os
import re
import struct

import numpy as np
from PIL import Image, ImageDraw, ImageFont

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
BOX = 0x740                                            # W3dBoxStruct: version, attributes, "CONTAINER.NAME"[32], ...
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

    @classmethod
    def for_game(cls, chaos_dir, game_dir):
        """The folders cameo_names.Chaos reads: Chaos's, Zero Hour's, and the original Generals folder next to Zero
        Hour when there is one (the Battlemaster's NVBtmstr.dds is only in its Textures.big)."""
        generals = os.path.join(os.path.dirname(os.path.abspath(game_dir)), "Command and Conquer Generals")
        return cls([chaos_dir, game_dir] + ([generals] if os.path.isdir(generals) else []))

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
    vmat_ids: np.ndarray | None = None                           # vertex material per vertex, or one for all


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
                elif c2 == VERTEX_MATERIAL_IDS:
                    m["vmat_ids"] = _ints(data, b2, s2)
                elif c2 == TEXTURE_STAGE and "tex_ids" not in m:   # first stage only
                    m["tex_ids"] = None
                    for c3, b3, s3, _ in chunks(data, b2, b2 + s2):
                        if c3 == TEXTURE_IDS:
                            m["tex_ids"] = _ints(data, b3, s3)
                        elif c3 == STAGE_TEXCOORDS:
                            m["uv"] = np.frombuffer(data, "<f4", s3 // 4, b3).reshape(-1, 2).astype(np.float64)
    missing = {"key", "verts", "tris"} - m.keys()
    if missing:
        raise W3DMismatch(f"mesh {m.get('key', '?')} has no {', '.join(sorted(missing))}")
    return Mesh(**m)


def _quat(x, y, z, w):
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def _parse_hierarchy(data, body, size):
    """(world matrix (4 x 4) per pivot, parent pivot per pivot or None); pivots come parents first (W3dPivotStruct,
    60 bytes, quaternion x y z w)."""
    world, parents = [], []
    for cid, b, s, _ in chunks(data, body, body + size):
        if cid != PIVOTS:
            continue
        for i in range(0, s - s % 60, 60):              # trailing bytes short of a whole pivot hold no bone: skipped
            _name, parent, tx, ty, tz, _ex, _ey, _ez, qx, qy, qz, qw = struct.unpack_from("<16sI3f3f4f", data, b + i)
            local = np.eye(4)
            local[:3, :3], local[:3, 3] = _quat(qx, qy, qz, qw), (tx, ty, tz)
            if parent != 0xFFFFFFFF and parent >= len(world):
                raise W3DMismatch(f"pivot {len(world)} names parent {parent} that comes after it")
            world.append(local if parent == 0xFFFFFFFF else world[parent] @ local)
            parents.append(None if parent == 0xFFFFFFFF else parent)
    return world, parents


def _hierarchy_in(data):
    return next((_parse_hierarchy(data, b, s) for cid, b, s, _ in chunks(data) if cid == HIERARCHY), None)


def hide_show_entries(lines):
    """HideSubObject / ShowSubObject lines of one condition state as the engine keeps them (W3DModelDraw.cpp
    parseShowHideSubObject): [(name lower case, hide)] in order; a later line for a name already there changes it in
    place; a line starting with None clears the list."""
    out = []
    for line in lines:
        m = re.match(r"(?i)\s*(Hide|Show)SubObject\s*=(.*)", line)
        if not m:
            continue
        names = re.split(r";|//", m.group(2))[0].lower().split()
        if names[:1] == ["none"]:
            out.clear()
            continue
        for n in names:
            same = [e for e in out if e[0] == n]
            if same:
                same[0][1] = m.group(1).lower() == "hide"
            else:
                out.append([n, m.group(1).lower() == "hide"])
    return [tuple(e) for e in out]


def visible_subs(subs, hidden0, parents, hide_show):
    """Which of the sub-objects [(bone, "CONTAINER.NAME")] the game shows, starting from `hidden0` (HIDDEN attribute;
    boxes count as hidden) and applying `hide_show` in order (W3DModelDraw::doHideShowSubObjs): each name sets the first
    sub-object matching its full name, else the first matching the part after the dot, any case, and every sub-object
    on a bone below that one's bone (doHideShowBoneSubObjs; `parents` None = no hierarchy). Unknown names do nothing
    (they are often bone names)."""
    vis = [not h for h in hidden0]
    for name, hide in hide_show:
        idx = next((i for i, (_b, k) in enumerate(subs) if k.lower() == name), None)
        if idx is None:
            idx = next((i for i, (_b, k) in enumerate(subs) if k.split(".", 1)[-1].lower() == name), None)
        if idx is None:
            continue
        vis[idx] = not hide
        if parents is None:
            continue
        top = subs[idx][0]
        for i, (bone, key) in enumerate(subs):
            if bone >= len(parents):
                raise W3DMismatch(f"{key} on bone {bone}, hierarchy has {len(parents)}")
            p = bone
            while p not in (0, None):                        # walk up from the part's bone: is `top` above it?
                p = parents[p]
                if p == top:
                    vis[i] = not hide
                    break
    return vis


def load_model(files, name, hide_show=()):
    """The drawn parts of model `name` (Art\\W3D\\<name>.W3D): the HLOD's last (full detail) LOD array, each mesh
    placed by its bone (skins per vertex by their influence bones), after the Draw module's HideSubObject /
    ShowSubObject entries `hide_show` (hide_show_entries, visible_subs); hidden meshes, collision boxes and other
    geometry types skipped. A missing model or hierarchy, or a sub-object that is neither a mesh nor a box, raises
    W3DMismatch. (The game matches hide names over every LOD from the lowest; Chaos's own-art units have one.)"""
    data = files.read(f"Art\\W3D\\{name}.W3D")
    if data is None:
        raise W3DMismatch(f"model {name} not found (Art\\W3D\\{name}.W3D)")
    meshes, boxes, subs, hier_name = {}, set(), None, None
    for cid, b, s, _ in chunks(data):
        if cid == MESH:
            m = _parse_mesh(data, b, s)
            meshes[m.key] = m
        elif cid == BOX:
            boxes.add(_cstr(data[b + 8:b + 40]).upper())
        elif cid == HLOD:
            arrays = []
            for c2, b2, s2, _ in chunks(data, b, b + s):
                if c2 == HLOD_HEADER:
                    hier_name = _cstr(data[b2 + 24:b2 + 40])
                elif c2 == HLOD_LOD_ARRAY:
                    arrays.append([(struct.unpack_from("<I", data, b3)[0], _cstr(data[b3 + 4:b3 + 36]).upper())
                                   for c3, b3, _s3, _ in chunks(data, b2, b2 + s2) if c3 == HLOD_SUB_OBJECT])
            subs = arrays[-1] if arrays else []
    found = _hierarchy_in(data)
    if found is None and hier_name:
        hdata = files.read(f"Art\\W3D\\{hier_name}.W3D")
        found = _hierarchy_in(hdata) if hdata is not None else None
        if found is None:
            raise W3DMismatch(f"model {name}: hierarchy {hier_name} not found (Art\\W3D\\{hier_name}.W3D)")
    hier, parents = found if found is not None else (None, None)
    if subs is None:                                         # a plain mesh file: every mesh where it is
        subs = [(0, key) for key in meshes]
    # A sub-object that is no mesh or box: when nothing else in the file names it either (only the HLOD and maybe a
    # bone: NVSgCann_D1.TURRETEL, ABWarFact_A8.RECTANGLE01) the game makes no render object for it and draws nothing;
    # when another chunk does, it is something this reader cannot draw and would silently lose.
    others = [bytes(data[b:b + s]).upper() for cid, b, s, _ in chunks(data) if cid not in (MESH, BOX, HIERARCHY, HLOD)]
    unknown = [key for _b, key in subs if key not in meshes and key not in boxes
               and any(key.split(".", 1)[-1].encode("latin-1") in o for o in others)]
    if unknown:
        raise W3DMismatch(f"model {name}: sub-objects {', '.join(unknown)} are neither meshes nor boxes")
    subs = [(bone, key) for bone, key in subs if key in meshes or key in boxes]   # the game's sub-object list
    shown =visible_subs(subs, [key in boxes or bool(meshes[key].attr & HIDDEN) for _b, key in subs], parents,
                         hide_show)
    parts = []
    for (bone, key), visible in zip(subs, shown):
        m = meshes.get(key)
        if m is None or not visible:                         # boxes (pick boxes) are never drawn
            continue
        geometry = m.attr & GEOMETRY_MASK
        if m.attr & COLLISION_BOX or geometry not in (GEOMETRY_NORMAL, GEOMETRY_SKIN):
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


# ---------- drawing ----------
BACKGROUND = (204, 209, 217)                 # flat light grey behind the unit
SUN = np.array([-0.45, 0.55, 0.70]) / np.linalg.norm([-0.45, 0.55, 0.70])
AMBIENT, DIRECT = 0.55, 0.6
FILL = (0.90, 0.88)                          # the drawn unit fills 90 % of the width or 88 % of the height
UNTEXTURED = np.array([0.7, 0.7, 0.7])      # a mesh with no vertex material
DEST_BLEND, SRC_BLEND, ALPHA_TEST = 3, 7, 12  # W3dShaderStruct bytes
HOUSE_GAIN = 1.6


def texture(files, name):
    """RGBA (H, W, 4) uint8 of the texture a W3D mesh names: Art\\Textures\\<stem>.dds, else .tga (the game reads
    the .dds of a .tga name); cached in `files`. Neither, or unreadable: W3DMismatch."""
    key = name.lower()
    if key not in files._textures:
        stem = os.path.splitext(name)[0]
        for ext in (".dds", ".tga"):
            raw = files.read(f"Art\\Textures\\{stem}{ext}")
            if raw is None:
                continue
            try:
                with Image.open(io.BytesIO(raw)) as im:
                    files._textures[key] = np.asarray(im.convert("RGBA"), dtype=np.uint8)
            except OSError as e:
                raise W3DMismatch(f"texture {stem}{ext} can't be read: {e}") from e
            break
        else:
            raise W3DMismatch(f"texture {name} not found (Art\\Textures\\{stem}.dds / .tga)")
    return files._textures[key]


def _pick(ids, i):
    """A per-triangle id (one value = every triangle); no ids = 0."""
    if ids is None or not len(ids):
        return 0
    return int(ids[0] if len(ids) == 1 else ids[i])


def render(parts, team, files, size=(600, 480), ss=3, azimuth=35.0, elevation=45.0):
    """The parts drawn like a Chaos button picture: orthographic camera at `azimuth` / `elevation` degrees (front of
    the unit toward the bottom left), one sun + ambient light, HOUSECOLOR meshes tinted by `team` (RGB 0-255),
    `ss` x supersampled, then cropped to what is drawn and centred on BACKGROUND, RGB `size`. Glow / multiply
    triangles (DestBlend 1-3) are skipped, alpha-tested ones cut at 0.5. Nothing drawn: W3DMismatch."""
    if not parts:
        raise W3DMismatch("nothing to draw")
    W, H = size
    w, h = W * ss, H * ss
    a, e = math.radians(azimuth), math.radians(elevation)
    look = -np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    right = np.cross(look, [0.0, 0.0, 1.0])
    right /= np.linalg.norm(right)
    up = np.cross(right, look)

    def proj(v):
        return np.stack([v @ right, v @ up, v @ look], -1)

    P = proj(np.concatenate([p.verts for p in parts]))
    lo, hi = P.min(0), P.max(0)
    span = max((hi[0] - lo[0]) / (w * 0.86), (hi[1] - lo[1]) / (h * 0.80), 1e-9)
    cx, cy = (hi[0] + lo[0]) / 2, (hi[1] + lo[1]) / 2
    img = np.empty((h, w, 3))
    img[:] = np.array(BACKGROUND) / 255
    drawn = np.zeros((h, w), dtype=bool)
    zbuf = np.full((h, w), np.inf)
    teamc = np.array(team, dtype=np.float64) / 255
    for part in parts:
        m = part.mesh
        q = proj(part.verts)
        sx, sy, z = (q[:, 0] - cx) / span + w / 2, h / 2 - (q[:, 1] - cy) / span, q[:, 2]
        house = "HOUSECOLOR" in m.key
        palette = m.diffuse or [UNTEXTURED]
        for ti, (i0, i1, i2) in enumerate(m.tris):
            sid = _pick(m.shader_ids, ti)
            shader = m.shaders[sid] if sid < len(m.shaders) else bytes(16)   # no such shader: a plain opaque one
            dest, src = shader[DEST_BLEND], shader[SRC_BLEND]
            if dest in (1, 2, 3):                            # additive / multiply: glows, flashes, shadows
                continue
            cut = shader[ALPHA_TEST] == 1 or (src == 2 and dest == 5)
            xs, ys = sx[[i0, i1, i2]], sy[[i0, i1, i2]]
            x0, x1 = max(int(xs.min()), 0), min(int(xs.max()) + 1, w - 1)
            y0, y1 = max(int(ys.min()), 0), min(int(ys.max()) + 1, h - 1)
            den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
            if x0 > x1 or y0 > y1 or abs(den) < 1e-12:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            b0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / den
            b1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / den
            b2 = 1 - b0 - b1
            zz = b0 * z[i0] + b1 * z[i1] + b2 * z[i2]
            sub_z = zbuf[y0:y1 + 1, x0:x1 + 1]
            ok = (b0 >= -1e-6) & (b1 >= -1e-6) & (b2 >= -1e-6) & (zz < sub_z)
            if not ok.any():
                continue
            tid = _pick(m.tex_ids, ti)
            if m.uv is not None and tid < len(m.tex_names):
                tex = texture(files, m.tex_names[tid])
                th, tw = tex.shape[:2]
                uu = b0 * m.uv[i0, 0] + b1 * m.uv[i1, 0] + b2 * m.uv[i2, 0]
                vv = b0 * m.uv[i0, 1] + b1 * m.uv[i1, 1] + b2 * m.uv[i2, 1]
                px = (np.mod(uu, 1.0) * tw).astype(int).clip(0, tw - 1)
                py = (np.mod(1.0 - vv, 1.0) * th).astype(int).clip(0, th - 1)   # W3D V runs up
                col = tex[py, px].astype(np.float64) / 255
                rgb = col[..., :3]
                if cut:
                    ok &= col[..., 3] >= 0.5
            else:     # no texture: W3D's "none" id 0xFFFFFFFF (2 triangles of the Laser Uplink's ABSDILINK), no UVs, or an
                # id past the list. Flat colour of the triangle's vertex material (its 3 vertices share one; the first
                # vertex's is used), the first material when that id is past the list.
                k = _pick(m.vmat_ids, i0)
                rgb = np.broadcast_to(palette[k] if k < len(palette) else palette[0], zz.shape + (3,))
            if house:
                rgb = np.clip(rgb.mean(-1, keepdims=True) * teamc * HOUSE_GAIN, 0, 1)
            n = np.cross(part.verts[i1] - part.verts[i0], part.verts[i2] - part.verts[i0])
            nl = np.linalg.norm(n)
            shade = AMBIENT + DIRECT * abs(float(n @ SUN)) / nl if nl > 0 else AMBIENT + DIRECT / 2
            img[y0:y1 + 1, x0:x1 + 1][ok] = np.clip(rgb[ok] * shade, 0, 1)
            sub_z[ok] = zz[ok]
            drawn[y0:y1 + 1, x0:x1 + 1][ok] = True
    ys_, xs_ = np.nonzero(drawn)
    if not len(xs_):
        raise W3DMismatch("nothing drawn (every triangle is a glow, cut away or off the picture)")
    box = (int(xs_.min()), int(ys_.min()), int(xs_.max()) + 1, int(ys_.max()) + 1)
    crop = Image.fromarray(np.rint(img * 255).astype(np.uint8)).crop(box)
    mask = Image.fromarray(drawn.astype(np.uint8) * 255).crop(box)
    k = min(W * FILL[0] / crop.width, H * FILL[1] / crop.height)
    fit = (max(1, round(crop.width * k)), max(1, round(crop.height * k)))
    out = Image.new("RGB", (W, H), BACKGROUND)
    out.paste(crop.resize(fit, Image.LANCZOS), ((W - fit[0]) // 2, (H - fit[1]) // 2), mask.resize(fit, Image.LANCZOS))
    return out


# ---------- views sheet ----------
# (label, azimuth, elevation): which side faces the camera follows from render's camera direction
# (cos e cos a, cos e sin a, sin e) and the W3D axes (+X = the unit's front, +Y = its left); test_view_labels_follow_camera
# checks every label through render itself. 89, not 90: straight down makes render's camera maths degenerate.
VIEWS = [("front-left", 35, 45), ("back-left", 125, 45), ("back-right", 215, 45), ("front-right", 305, 45),
         ("left side, low", 90, 15), ("top", 35, 89)]
LABEL_H = 40                                                 # label strip above each view


def views_sheet(parts, team, files, size=(600, 480)):
    """The parts from every VIEWS angle (render), 3 columns x 2 rows, each under its label: more of the unit than the
    button angle shows, for the redraw briefs (render_unit.py --views). A view that draws nothing raises W3DMismatch
    naming it."""
    W, H = size
    sheet = Image.new("RGB", (3 * W, 2 * (H + LABEL_H)), BACKGROUND)
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=26)
    for i, (label, az, el) in enumerate(VIEWS):
        try:
            im = render(parts, team, files, size=size, azimuth=az, elevation=el)
        except W3DMismatch as e:
            raise W3DMismatch(f"view {label}: {e}") from e
        x, y = (i % 3) * W, (i // 3) * (H + LABEL_H)
        draw.text((x + 12, y + 6), label, font=font, fill=(40, 40, 40))
        sheet.paste(im, (x, y + LABEL_H))
    return sheet


# ---------- units ----------
TEAM_COLOURS = {"China": (220, 30, 30), "USA": (40, 90, 230), "GLA": (40, 170, 40)}
OTHER_COLOUR = (200, 200, 200)
_MODULE = re.compile(r"(?i)^(Draw|Behavior|Body|ClientUpdate|ClientBehavior)\s*=")


def object_draws(chaos, obj):
    """[(model, hide_show)] of each Draw module of Object `obj` as it shows by default: its DefaultConditionState,
    else its ConditionState = NONE, else its first state with a model; that state's HideSubObject / ShowSubObject
    entries (hide_show_entries); None / NONE models skipped (AmericaAirControl's 2nd module only has construction
    models and None). Unknown Object or no model: W3DMismatch."""
    block = chaos.ini["Object"].get(obj.lower())
    if block is None:
        raise W3DMismatch(f"Object {obj} not in Chaos's INI")
    modules, cur, state = [], None, None
    for line in block["lines"]:
        s = line.strip()
        head = _MODULE.match(s)
        if head:
            cur = [] if head.group(1).lower() == "draw" else None
            if cur is not None:
                modules.append(cur)
            state = {"name": None, "lines": []}
        elif cur is None:
            continue
        elif re.match(r"(?i)DefaultConditionState\b", s):
            state = {"name": "DEFAULT", "lines": []}
        elif re.match(r"(?i)(ConditionState|TransitionState)\s*=", s):
            state = {"name": " ".join(s.split("=", 1)[1].split()).upper(), "lines": []}
        elif re.match(r"(?i)Model\s*=", s) and s.split("=", 1)[1].split():
            cur.append((state, s.split("=", 1)[1].split()[0]))
        elif re.match(r"(?i)(Hide|Show)SubObject\s*=", s):
            state["lines"].append(s)
    draws = []
    for module in modules:
        pick = (next(((st, n) for st, n in module if st["name"] == "DEFAULT"), None)
                or next(((st, n) for st, n in module if st["name"] == "NONE"), None)
                or (module[0] if module else None))
        if pick and pick[1].lower() != "none":
            draws.append((pick[1], hide_show_entries(pick[0]["lines"])))
    if not draws:
        copy = f" of its own (a copy of {block['parent']}; copies are not followed)" if block.get("parent") else ""
        raise W3DMismatch(f"Object {obj} has no Draw model{copy}")
    return draws


def object_models(chaos, obj):
    """The model of each Draw module of Object `obj` as it shows by default (object_draws)."""
    return [model for model, _hs in object_draws(chaos, obj)]


def object_parts(chaos, obj, files, draws=None):
    """The parts the game draws of Object `obj` by default: each Draw module's model after its hide / show lines.
    `draws`: object_draws(chaos, obj) when the caller has it already."""
    draws = object_draws(chaos, obj) if draws is None else draws
    return [p for model, hide_show in draws for p in load_model(files, model, hide_show)]


def spawn_templates(chaos, obj):
    """Objects that Object `obj` spawns (SpawnBehavior SpawnTemplateName): part of its look in game (the SCUD
    Position's launcher truck) but not drawn by object_parts."""
    block = chaos.ini["Object"].get(obj.lower()) or {"lines": []}
    return [s.split("=", 1)[1].split()[0] for s in (ln.strip() for ln in block["lines"])
            if re.match(r"(?i)SpawnTemplateName\s*=", s) and s.split("=", 1)[1].split()]


def team_colour(chaos, obj):
    """The side's colour for HOUSECOLOR meshes, from the Object's Side (America / China / GLA in its name)."""
    side = cn._first(chaos.ini["Object"], obj, "Side") or ""
    for word, team in (("America", "USA"), ("China", "China"), ("GLA", "GLA")):
        if word.lower() in side.lower():
            return TEAM_COLOURS[team]
    return OTHER_COLOUR
