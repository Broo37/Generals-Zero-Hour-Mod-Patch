"""Read C&C Generals / Zero Hour .map files and locate script values by byte offset.

Map layout: optional `EAR\\0` + u32 size + RefPack data, then a `CkMp` table of
contents followed by chunks (u32 id, u16 version, i32 size). Scripts sit in
SidesList -> PlayerScriptsList -> ScriptList -> Script / ScriptGroup -> Script.
"""
import collections
import struct
from dataclasses import dataclass, field

COORD3D = 16


def refpack_decompress(data):
    flags = data[0]
    if data[1] != 0xFB:
        raise ValueError("bad refpack magic")
    pos = 2
    nb = 4 if flags & 0x80 else 3
    if flags & 0x01:
        pos += nb
    out_size = int.from_bytes(data[pos:pos + nb], "big")
    pos += nb
    out = bytearray()
    n = len(data)
    while pos < n:
        b0 = data[pos]
        if b0 < 0x80:
            b1 = data[pos + 1]
            pos += 2
            plain = b0 & 3
            clen = ((b0 >> 2) & 7) + 3
            off = ((b0 & 0x60) << 3) + b1 + 1
        elif b0 < 0xC0:
            b1, b2 = data[pos + 1], data[pos + 2]
            pos += 3
            plain = (b1 >> 6) & 3
            clen = (b0 & 0x3F) + 4
            off = ((b1 & 0x3F) << 8) + b2 + 1
        elif b0 < 0xE0:
            b1, b2, b3 = data[pos + 1], data[pos + 2], data[pos + 3]
            pos += 4
            plain = b0 & 3
            clen = ((b0 & 0x0C) << 6) + b3 + 5
            off = ((b0 & 0x10) << 12) + (b1 << 8) + b2 + 1
        elif b0 < 0xFC:
            pos += 1
            plain = ((b0 & 0x1F) << 2) + 4
            clen = 0
        else:
            pos += 1
            out += data[pos:pos + (b0 & 3)]
            break
        out += data[pos:pos + plain]
        pos += plain
        for _ in range(clen):
            out.append(out[-off])
    if len(out) != out_size:
        raise ValueError(f"decompressed {len(out)} bytes, header said {out_size}")
    return bytes(out)


def decompress_map(raw):
    """Return the raw CkMp bytes of a map, decompressing if needed."""
    if raw[:4] == b"EAR\x00":
        return refpack_decompress(raw[8:])
    if raw[:4] != b"CkMp":
        raise ValueError("not a map file")
    return bytes(raw)


class Reader:
    def __init__(self, buf, pos=0):
        self.b = buf
        self.p = pos

    def u8(self):
        v = self.b[self.p]
        self.p += 1
        return v

    def u16(self):
        v = struct.unpack_from("<H", self.b, self.p)[0]
        self.p += 2
        return v

    def i32(self):
        v = struct.unpack_from("<i", self.b, self.p)[0]
        self.p += 4
        return v

    def f32(self):
        v = struct.unpack_from("<f", self.b, self.p)[0]
        self.p += 4
        return v

    def astr(self):
        n = self.u16()
        s = self.b[self.p:self.p + n].decode("latin-1")
        self.p += n
        return s

    def ustr(self):
        n = self.u16()
        v = self.b[self.p:self.p + 2 * n].decode("utf-16-le", "replace")
        self.p += 2 * n
        return v


class MapFile:
    def __init__(self, buf):
        if buf[:4] != b"CkMp":
            raise ValueError("no CkMp table of contents")
        self.buf = buf
        r = Reader(buf, 4)
        self.names = {}
        for _ in range(r.i32()):
            n = r.u8()
            name = buf[r.p:r.p + n].decode("latin-1")
            r.p += n
            self.names[r.i32() & 0xFFFFFFFF] = name
        self.body = r.p

    def chunks(self, start, end):
        """Yield (name, version, data_start, data_end) for back-to-back chunks."""
        p = start
        while p + 10 <= end:
            cid, ver, size = struct.unpack_from("<IHi", self.buf, p)
            yield self.names.get(cid, f"?{cid}"), ver, p + 10, p + 10 + size
            p += 10 + size

    def read_dict(self, r):
        """Read a Dict; returns {key: value} for string entries (other types are skipped)."""
        out = {}
        for _ in range(r.u16()):
            kt = r.i32()
            t = kt & 0xFF
            key = self.names.get((kt >> 8) & 0xFFFFFF, "?")
            if t == 0:
                r.p += 1
            elif t in (1, 2):
                r.p += 4
            elif t == 3:
                out[key] = r.astr()
            elif t == 4:
                out[key] = r.ustr()
            else:
                raise ValueError(f"unknown dict type {t}")
        return out


@dataclass
class Param:
    ptype: int
    int_value: int
    int_offset: int
    real_value: float = 0.0
    str_value: str = ""
    coord: tuple = None  # (x, y, z) of a position param


@dataclass
class Action:
    name: str
    params: list = field(default_factory=list)
    type_offset: int = -1  # absolute offset of the action type i32; the name key i32 follows it
    type_value: int = 0
    key_value: int = 0


@dataclass
class Script:
    name: str
    active_offset: int
    active: int
    actions: list = field(default_factory=list)
    side: str = ""
    subroutine: int = 0
    oneshot: int = 0
    delay: int = 0
    else_actions: list = field(default_factory=list)  # ScriptActionFalse (ELSE branch)
    conditions: list = field(default_factory=list)  # one list of Condition entries (as Action) per OrCondition
    chunk_start: int = -1  # absolute offset of the Script chunk header
    chunk_end: int = -1
    group: str = ""  # name of the ScriptGroup holding it ("" for a loose script)
    group_active: int = 1
    group_subroutine: int = 0
    difficulties: tuple[int, int, int] = (1, 1, 1)  # the easy, normal and hard flags


def _read_action(m, ver, ds):
    r = Reader(m.buf, ds)
    type_offset = r.p
    otype = r.i32()
    key = struct.unpack_from("<i", m.buf, r.p)[0] if ver >= 2 else 0
    name = m.names.get((r.i32() >> 8) & 0xFFFFFF, "?") if ver >= 2 else f"#{otype}"
    params = []
    for _ in range(r.i32()):
        ptype = r.i32()
        if ptype == COORD3D:
            params.append(Param(ptype, 0, -1, coord=struct.unpack_from("<fff", m.buf, r.p)))
            r.p += 12
        else:
            off = r.p
            iv = r.i32()
            rv = r.f32()
            sv = r.astr()
            params.append(Param(ptype, iv, off, rv, sv))
    return Action(name, params, type_offset, otype, key)


def _read_script(m, ds, de, side):
    r = Reader(m.buf, ds)
    name = r.astr()
    for _ in range(3):
        r.astr()
    off = r.p
    script = Script(name, off, m.buf[off], side=side, subroutine=m.buf[off + 5], oneshot=m.buf[off + 1],
                    chunk_start=ds - 10, chunk_end=de, difficulties=tuple(m.buf[off + 2:off + 5]))
    r.p += 6  # active, oneshot, easy, normal, hard, subroutine
    script.delay = r.i32()  # delay seconds (Script v2)
    for cname, cver, cds, cde in m.chunks(r.p, de):
        if cname == "ScriptAction":
            script.actions.append(_read_action(m, cver, cds))
        elif cname == "ScriptActionFalse":
            script.else_actions.append(_read_action(m, cver, cds))
        elif cname == "OrCondition":
            script.conditions.append([_read_action(m, 2 if v >= 4 else 1, d) for n, v, d, _e in m.chunks(cds, cde)
                                      if n == "Condition"])
    return script


def _read_sides(m, ver, r):
    """Skip over the sides/build lists/teams; return side names in order."""
    names = []
    for _ in range(r.i32()):
        names.append(m.read_dict(r).get("playerName", "") or "(neutral)")
        for _ in range(r.i32()):
            r.astr()
            r.astr()
            r.p += 16 + 1 + 4
            if ver >= 3:
                r.astr()
                r.p += 4 + 3
    for _ in range(r.i32() if ver >= 2 else 0):
        m.read_dict(r)
    return names


def teams(buf):
    """Return {team name: the team's dict} from the SidesList team definitions (teamOwner, teamUnitType1..7, ...)."""
    m = MapFile(buf)
    for name, ver, ds, _de in m.chunks(m.body, len(buf)):
        if name != "SidesList":
            continue
        r = Reader(buf, ds)
        for _ in range(r.i32()):
            m.read_dict(r)
            for _ in range(r.i32()):
                r.astr()
                r.astr()
                r.p += 16 + 1 + 4
                if ver >= 3:
                    r.astr()
                    r.p += 4 + 3
        out = {}
        for _ in range(r.i32() if ver >= 2 else 0):
            d = m.read_dict(r)
            out[d.get("teamName", "")] = d
        return out
    return {}


def team_owners(buf):
    """Return {team name: owning side name} from the SidesList team definitions."""
    m = MapFile(buf)
    for name, ver, ds, _de in m.chunks(m.body, len(buf)):
        if name != "SidesList":
            continue
        r = Reader(buf, ds)
        for _ in range(r.i32()):
            m.read_dict(r)
            for _ in range(r.i32()):
                r.astr()
                r.astr()
                r.p += 16 + 1 + 4
                if ver >= 3:
                    r.astr()
                    r.p += 4 + 3
        out = {}
        for _ in range(r.i32() if ver >= 2 else 0):
            d = m.read_dict(r)
            out[d.get("teamName", "")] = d.get("teamOwner", "") or "(neutral)"
        return out
    return {}


def side_names(buf):
    """Return the side (player) names in file order; the empty first side is '(neutral)'."""
    m = MapFile(buf)
    for name, ver, ds, _de in m.chunks(m.body, len(buf)):
        if name == "SidesList":
            return _read_sides(m, ver, Reader(buf, ds))
    return []


def iter_scripts(buf):
    """Return every script in the map, in file order, each tagged with its owning side."""
    m = MapFile(buf)
    found = []
    for name, ver, ds, de in m.chunks(m.body, len(buf)):
        if name != "SidesList":
            continue
        r = Reader(buf, ds)
        sides = iter(_read_sides(m, ver, r))
        for cname, _cv, cds, cde in m.chunks(r.p, de):
            if cname != "PlayerScriptsList":
                continue
            for ln, _lv, lds, lde in m.chunks(cds, cde):
                if ln != "ScriptList":
                    continue
                side = next(sides, "?")
                for sn, sv, sds, sde in m.chunks(lds, lde):
                    if sn == "Script":
                        found.append(_read_script(m, sds, sde, side))
                    elif sn == "ScriptGroup":
                        g = Reader(buf, sds)
                        gname = g.astr()
                        gactive, gsub = buf[g.p], (buf[g.p + 1] if sv >= 2 else 0)
                        g.p += 2 if sv >= 2 else 1
                        for gn, _gv, gds, gde in m.chunks(g.p, sde):
                            if gn == "Script":
                                s = _read_script(m, gds, gde, side)
                                s.group, s.group_active, s.group_subroutine = gname, gactive, gsub
                                found.append(s)
    return found


def execution_order(scripts):
    """The order the engine evaluates scripts each frame (ScriptEngine::update): side by side, each side's loose
    scripts first, then the scripts of its active, non-subroutine groups. Scripts in other groups are left out."""
    sides = list(dict.fromkeys(s.side for s in scripts))
    out = []
    for side in sides:
        mine = [s for s in scripts if s.side == side]
        out += [s for s in mine if not s.group]
        out += [s for s in mine if s.group and s.group_active and not s.group_subroutine]
    return out


BuildEntry = collections.namedtuple("BuildEntry", "side name template x y built", defaults=(True,))
Placed = collections.namedtuple("Placed", "template name team x y")


def build_lists(buf):
    """Every side's AI build list entry: (side, script name the building gets, template, x, y, built), where built
    says the game puts it up at the start ("initially built"); the rest the AI builds later."""
    m = MapFile(buf)
    out = []
    for cname, ver, ds, _de in m.chunks(m.body, len(buf)):
        if cname != "SidesList":
            continue
        r = Reader(buf, ds)
        for _ in range(r.i32()):
            side = m.read_dict(r).get("playerName", "") or "(neutral)"
            for _ in range(r.i32()):
                name, template = r.astr(), r.astr()
                x, y = struct.unpack_from("<ff", buf, r.p)
                built = bool(buf[r.p + 16])
                r.p += 16 + 1 + 4  # position, angle, initially built, rebuilds
                if ver >= 3:
                    r.astr()
                    r.p += 4 + 3
                out.append(BuildEntry(side, name, template, x, y, built))
    return out


def placed(buf):
    """Every object placed on the map: (template, script name, owning team, x, y)."""
    m = MapFile(buf)
    out = []
    for cname, _ver, ds, de in m.chunks(m.body, len(buf)):
        if cname != "ObjectsList":
            continue
        for _oname, _over, ods, _ode in m.chunks(ds, de):
            x, y = struct.unpack_from("<ff", buf, ods)
            r = Reader(buf, ods + 20)  # x, y, z, angle, flags
            template = r.astr()
            props = m.read_dict(r)
            out.append(Placed(template, props.get("objectName", ""), props.get("originalOwner", ""), x, y))
    return out


def waypoints(buf):
    """{waypoint name: [(x, y), ...]} from the placed objects; a list because Chaos reuses some names."""
    m = MapFile(buf)
    out = {}
    for name, _ver, ds, de in m.chunks(m.body, len(buf)):
        if name != "ObjectsList":
            continue
        for _oname, _over, ods, _ode in m.chunks(ds, de):
            x, y = struct.unpack_from("<ff", buf, ods)
            r = Reader(buf, ods + 20)  # x, y, z, angle, flags
            if "Waypoint" in r.astr():
                props = m.read_dict(r)
                out.setdefault(props.get("waypointName", ""), []).append((x, y))
    return out


Polygon = collections.namedtuple("Polygon", "name id water points")


def _polygon_triggers(buf):
    """Every Polygon (name, id, is water, [(x, y), ...]) of the PolygonTriggers chunk."""
    m = MapFile(buf)
    out = []
    for name, ver, ds, _de in m.chunks(m.body, len(buf)):
        if name != "PolygonTriggers":
            continue
        r = Reader(buf, ds)
        for _ in range(r.i32()):
            pname = r.astr()
            if ver >= 4:
                r.astr()  # layer name
            pid = r.i32()
            water = False
            if ver >= 2:
                water = bool(r.u8())
            if ver >= 3:
                r.p += 1 + 4  # is river, river start
            count = r.i32()
            points = [struct.unpack_from("<ii", buf, r.p + 12 * i) for i in range(count)]  # x, y, z per point
            r.p += 12 * len(points)
            out.append(Polygon(pname, pid, water, points))
    return out


def polygons(buf):
    """{trigger area name: [(x, y), ...]} from the PolygonTriggers chunk."""
    return {p.name: p.points for p in _polygon_triggers(buf)}


def water_areas(buf):
    """Every water area of the map as a list of (x, y) points."""
    return [p.points for p in _polygon_triggers(buf) if p.water]


MAP_XY_FACTOR = 10.0  # world units per height-map cell
MAP_HEIGHT_SCALE = 0.625  # world units per height step


@dataclass
class HeightMap:
    width: int
    height: int
    border: int
    data: bytes

    def height_at(self, x, y):
        """Terrain height at world position (x, y); raises ValueError outside the grid."""
        i, j = int(x // MAP_XY_FACTOR) + self.border, int(y // MAP_XY_FACTOR) + self.border
        if not (0 <= i < self.width and 0 <= j < self.height):
            raise ValueError(f"({x}, {y}) is outside the height map")
        return self.data[j * self.width + i] * MAP_HEIGHT_SCALE

    def playable(self, x, y):
        """True inside the playable area (the grid without its border)."""
        return (0 <= x <= (self.width - 2 * self.border) * MAP_XY_FACTOR and
                0 <= y <= (self.height - 2 * self.border) * MAP_XY_FACTOR)


def heightmap(buf):
    """The map's HeightMapData chunk (version 4: width, height, border, boundaries, data size, data)."""
    m = MapFile(buf)
    for name, ver, ds, _de in m.chunks(m.body, len(buf)):
        if name != "HeightMapData":
            continue
        if ver < 4:
            raise ValueError(f"HeightMapData version {ver} not supported")
        width, height, border, nb = struct.unpack_from("<iiii", buf, ds)
        p = ds + 16 + 8 * nb
        size = struct.unpack_from("<i", buf, p)[0]
        return HeightMap(width, height, border, bytes(buf[p + 4:p + 4 + size]))
    raise ValueError("map has no HeightMapData")


def find_scripts(buf):
    """Return {script name: Script}; raises ValueError if a name appears twice."""
    found = {}
    for s in iter_scripts(buf):
        if s.name in found:
            raise ValueError(f"duplicate script name: {s.name!r}")
        found[s.name] = s
    return found
