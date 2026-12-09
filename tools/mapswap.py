"""Find and replace strings in a decompressed map (the CkMp bytes of a .map), whatever the new string's length.

Four kinds of string can change: a side's faction (`playerFaction`), a team's unit types (`teamUnitType1..7`), a
placed object's template and a script parameter. Every chunk that holds a changed string gets its size fixed, so the
game reads the map exactly as before except for those strings. Only values change: no new names go into the map's
name table."""
import bisect
import struct
from dataclasses import dataclass

from tools import mapfile
from tools.mapfile import MapFile, Reader

TEAM_UNITS = tuple(f"teamUnitType{i}" for i in range(1, 8))
CHILDREN_AT_START = {"PlayerScriptsList", "ScriptList", "OrCondition", "ObjectsList"}


@dataclass(frozen=True)
class StrRef:
    """One changeable string. offset is where its u16 length sits. owner: the side for a faction, the team's owning
    side for a team unit, the object's originalOwner team for an object, the script's side for a param. For a param,
    action is the condition or action name and first its first parameter's string."""
    kind: str  # "faction" | "team_unit" | "object" | "param"
    offset: int
    value: str
    owner: str
    action: str = ""
    first: str = ""


def _dict_strings(m, r):
    """Read a Dict like MapFile.read_dict, keeping each string (type 3) entry's offset: [(key, value, offset)]."""
    out = []
    for _ in range(r.u16()):
        kt = r.i32()
        t = kt & 0xFF
        key = m.names.get((kt >> 8) & 0xFFFFFF, "?")
        if t == 0:
            r.p += 1
        elif t in (1, 2):
            r.p += 4
        elif t == 3:
            off = r.p
            out.append((key, r.astr(), off))
        elif t == 4:
            r.ustr()
        else:
            raise ValueError(f"unknown dict type {t}")
    return out


def _side_refs(m, ver, ds):
    """Factions and team unit types in the SidesList (laid out as mapfile._read_sides reads it)."""
    r, refs = Reader(m.buf, ds), []
    for _ in range(r.i32()):
        entries = _dict_strings(m, r)
        owner = {k: v for k, v, _o in entries}.get("playerName", "") or "(neutral)"
        refs += [StrRef("faction", o, v, owner) for k, v, o in entries if k == "playerFaction"]
        for _ in range(r.i32()):  # the side's AI build list
            r.astr()
            r.astr()
            r.p += 16 + 1 + 4
            if ver >= 3:
                r.astr()
                r.p += 4 + 3
    for _ in range(r.i32() if ver >= 2 else 0):
        entries = _dict_strings(m, r)
        owner = {k: v for k, v, _o in entries}.get("teamOwner", "") or "(neutral)"
        refs += [StrRef("team_unit", o, v, owner) for k, v, o in entries if k in TEAM_UNITS]
    return refs


def _object_refs(m, ds, de):
    refs = []
    for _n, _v, ods, _ode in m.chunks(ds, de):
        r = Reader(m.buf, ods + 20)  # x, y, z, angle, flags
        off = r.p
        template = r.astr()
        refs.append(StrRef("object", off, template, m.read_dict(r).get("originalOwner", "")))
    return refs


def _param_refs(buf):
    refs = []
    for s in mapfile.iter_scripts(buf):
        for a in [c for cl in s.conditions for c in cl] + s.actions + s.else_actions:
            first = a.params[0].str_value if a.params else ""
            refs += [StrRef("param", p.int_offset + 8, p.str_value, s.side, a.name, first)
                     for p in a.params if p.int_offset >= 0]
    return refs


def string_refs(buf):
    """Every changeable string in the map, in file order."""
    m = MapFile(buf)
    refs = []
    for name, ver, ds, de in m.chunks(m.body, len(buf)):
        if name == "SidesList":
            refs += _side_refs(m, ver, ds)
        elif name == "ObjectsList":
            refs += _object_refs(m, ds, de)
    return sorted(refs + _param_refs(buf), key=lambda ref: ref.offset)


def _children_start(m, name, ver, ds):
    """Where a container chunk's child chunks start, or None for a leaf."""
    if name in CHILDREN_AT_START:
        return ds
    r = Reader(m.buf, ds)
    if name == "SidesList":
        mapfile._read_sides(m, ver, r)
        return r.p
    if name == "ScriptGroup":
        r.astr()
        return r.p + (2 if ver >= 2 else 1)  # active, subroutine
    if name == "Script":
        for _ in range(4):  # name, comment, condition comment, action comment
            r.astr()
        return r.p + 6 + 4  # active, oneshot, easy, normal, hard, subroutine; delay
    return None


def _run_ends(buf, start, end, where):
    """Check that the chunks from start fill [start, end) exactly."""
    p = start
    while p < end:
        if p + 10 > end:
            raise ValueError(f"{where}: {end - p} stray bytes at {p}")
        size = struct.unpack_from("<i", buf, p + 6)[0]
        if size < 0 or p + 10 + size > end:
            raise ValueError(f"{where}: chunk at {p} (size {size}) runs past {end}")
        p += 10 + size


def _walk(m, start, end, out, check):
    if check:
        _run_ends(m.buf, start, end, "top level" if start == m.body else f"chunk ending at {end}")
    for name, ver, ds, de in m.chunks(start, end):
        cs = _children_start(m, name, ver, ds)
        out.append((ds - 10, ds, de))
        if cs is not None:
            _walk(m, cs, de, out, check)


def _all_chunks(m, check=False):
    """(header offset, data start, data end) of every chunk, nested ones included."""
    out = []
    _walk(m, m.body, len(m.buf), out, check)
    return out


def check_chunks(buf):
    """Raise ValueError unless the top-level chunks end at len(buf) and every container's children end at its end."""
    try:
        _all_chunks(MapFile(buf), check=True)
    except (struct.error, IndexError, UnicodeDecodeError) as e:
        raise ValueError(f"unreadable chunk: {e}") from e


def replace_strings(buf, edits):
    """Return buf with the string at each StrRef offset in edits replaced by its new value. Edits are spliced from
    the end backwards, and every chunk holding an edit grows or shrinks by the length change."""
    if not edits:
        return bytes(buf)
    known = {r.offset: r.value for r in string_refs(buf)}
    bad = sorted(set(edits) - set(known))
    if bad:
        raise ValueError(f"not a string offset: {bad[:5]}")
    new = {o: v.encode("latin-1") for o, v in edits.items()}
    if any(len(v) > 0xFFFF for v in new.values()):
        raise ValueError("a new string is longer than 65535 bytes")
    offsets = sorted(new)
    running, total = [0], 0
    for o in offsets:
        total += len(new[o]) - len(known[o])
        running.append(total)

    def growth(lo, hi):  # total length change of the edits at lo <= offset < hi
        return running[bisect.bisect_left(offsets, hi)] - running[bisect.bisect_left(offsets, lo)]

    out = bytearray(buf)
    for header, ds, de in _all_chunks(MapFile(buf)):
        d = growth(ds, de)
        if d:
            struct.pack_into("<i", out, header + 6, de - ds + d)
    for o in reversed(offsets):
        out[o:o + 2 + len(known[o])] = struct.pack("<H", len(new[o])) + new[o]
    return bytes(out)
