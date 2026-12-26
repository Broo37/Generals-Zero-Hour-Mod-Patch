"""Add new scripts and trigger areas to a decompressed C&C Generals / Zero Hour map.

New Script chunks go at the start of the first ScriptList (the first side's scripts); a ScriptGroup can go at
the end of the last ScriptList, which the engine runs after everything else.
Missing condition/action names are appended to the CkMp name table. The size fields of
the enclosing ScriptList, PlayerScriptsList and SidesList chunks are fixed up. New trigger areas are appended
to the PolygonTriggers chunk.
"""
import struct

from tools.mapfile import MapFile, Reader, _polygon_triggers, _read_sides

# name -> (engine type number, param types). Checked against every challenge map by tests.
SPEC = {
    "CONDITION_TRUE": (3, []),
    "TIMER_EXPIRED": (4, [4]),
    "PLAYER_RELATES_PLAYER": (86, [11, 11, 19]),
    "PLAYER_DISABLE_UNIT_CONSTRUCTION": (64, [11]),
    "PLAYER_ENABLE_UNIT_CONSTRUCTION": (67, [11]),
    "SET_MILLISECOND_TIMER": (20, [4, 1]),
    "ENABLE_SCRIPT": (8, [2]),
    "DISABLE_SCRIPT": (9, [2]),
    # Thrax's cannon rules (tools.patch_truce.CANNON)
    "COUNTER": (1, [4, 6, 0]),                                  # condition: counter, comparison, value
    "PLAYER_HAS_OBJECT_COMPARISON": (57, [11, 6, 0, 15]),       # condition: player, comparison, count, object type
    "SKIRMISH_SPECIAL_POWER_READY": (84, [11, 30]),             # condition: player, special power
    "NAMED_OWNED_BY_PLAYER": (30, [14, 11]),                    # condition: named object, player
    "SET_RANDOM_MSEC_TIMER": (148, [4, 1, 1]),                  # timer, min seconds, max seconds
    "INCREMENT_COUNTER": (15, [0, 4]),                          # value, counter
    "SET_COUNTER": (2, [4, 0]),                                 # counter, value
    "SKIRMISH_FIRE_SPECIAL_POWER_AT_MOST_COST": (251, [11, 30]),  # player, special power
    "NAMED_FIRE_SPECIAL_POWER_AT_WAYPOINT": (168, [14, 30, 7]),   # named object, special power, waypoint
    # general's powers aimed at the player's shield buildings (tools.patch_strikes)
    "OBJECTLIST_ADDOBJECTTYPE": (287, [47, 15]),                  # object list, object type
    "TEAM_ALL_USE_COMMANDBUTTON_ON_NEAREST_OBJECTTYPE": (268, [3, 41, 15]),  # team, command button, object type/list
    # strike warnings (tools.warn, 2026-11-27); numbers from Chaos/ZH maps, ENABLE_COUNTDOWN_TIMER_DISPLAY from the
    # engine enum (right before DISABLE_COUNTDOWN_TIMER_DISPLAY = 163)
    "UNIT_SPAWN_NAMED_LOCATION_ORIENTATION": (309, [14, 15, 3, 16, 17]),  # name, object type, team, position, angle
    "CREATE_NAMED_ON_TEAM_AT_WAYPOINT": (40, [14, 15, 3, 7]),            # name, object type, team, waypoint
    "NAMED_FIRE_SPECIAL_POWER_AT_NAMED": (169, [14, 30, 14]),            # named object, special power, target
    "TEAM_USE_COMMANDBUTTON_ABILITY_ON_NAMED": (238, [3, 41, 14]),       # team, command button, target
    "SHOW_MILITARY_CAPTION": (139, [10, 0]),                             # string label, milliseconds
    "DISPLAY_COUNTDOWN_TIMER": (160, [4, 25]),                           # timer, string label
    "HIDE_COUNTDOWN_TIMER": (161, [4]),                                  # timer
    "ENABLE_COUNTDOWN_TIMER_DISPLAY": (162, []),
    "PLAY_SOUND_EFFECT": (7, [12]),                                      # sound
    "OBJECT_CREATE_RADAR_EVENT": (213, [14, 29]),                        # named object, radar event type
    "NAMED_DELETE": (71, [14]),                                          # named object
    # Defense Checklist (2026-12-02); numbers from the engine enum (Scripts.h), names from ScriptEngine.cpp
    "DECREMENT_COUNTER": (16, [0, 4]),                                   # value, counter
    "DISPLAY_COUNTER": (236, [4, 25]),                                   # counter, string label
    "HIDE_COUNTER": (237, [4]),                                          # counter
    # condition: side, comparison, count, object type or list, trigger area
    "PLAYER_HAS_COMPARISON_UNIT_TYPE_IN_TRIGGER_AREA": (73, [11, 6, 0, 15, 9]),
    # China 01 Artillery warnings (build_artillery01_warned.py, 2026-12-06); numbers from Scripts.h, param types
    # from ScriptEngine.cpp (TheSuperHackers/GeneralsGameCode)
    "RADAR_CREATE_EVENT": (87, [16, 29]),                                # position, radar event type
    "NAMED_USE_COMMANDBUTTON_ABILITY_AT_WAYPOINT": (199, [14, 33, 7]),   # named object, command button, waypoint
    "PLAYER_SET_MONEY": (154, [11, 0]),                                  # player, amount
    "PLAYER_GIVE_MONEY": (155, [11, 0]),                                 # player, amount
}
REAL = 1  # param type of a float value (seconds)
COORD3D = 16  # param type of a position: an (x, y, z) tuple of floats
ANGLE = 17  # param type of an angle: a float, like REAL
FLOATS = (REAL, ANGLE)
VERSIONS = {"Script": 2, "OrCondition": 1, "Condition": 4, "ScriptAction": 2, "ScriptGroup": 2}


def _astr(s):
    b = s.encode("latin-1")
    return struct.pack("<H", len(b)) + b


def ensure_names(buf, names):
    """Return (buf, MapFile) with every name present in the name table (new ids = max id + 1, ...)."""
    m = MapFile(buf)
    have = set(m.names.values())
    missing = [n for n in dict.fromkeys(names) if n not in have]
    if not missing:
        return buf, m
    next_id = max(m.names) + 1
    extra = b""
    for n in missing:
        b = n.encode("latin-1")
        extra += bytes([len(b)]) + b + struct.pack("<i", next_id)
        next_id += 1
    count = struct.unpack_from("<i", buf, 4)[0] + len(missing)
    out = buf[:4] + struct.pack("<i", count) + buf[8:m.body] + extra + buf[m.body:]
    return out, MapFile(out)


def _chunk(m, name, data):
    ids = {v: k for k, v in m.names.items()}
    return struct.pack("<IHi", ids[name], VERSIONS[name], len(data)) + data


def _call(m, name, values):
    """Encode a Condition/ScriptAction body: type, name key, params."""
    ids = {v: k for k, v in m.names.items()}
    otype, ptypes = SPEC[name]
    if len(values) != len(ptypes):
        raise ValueError(f"{name} takes {len(ptypes)} params, got {len(values)}")
    out = struct.pack("<iii", otype, (ids[name] << 8) | 3, len(values))
    for ptype, v in zip(ptypes, values):
        if ptype == COORD3D:
            if not (isinstance(v, tuple) and len(v) == 3 and all(isinstance(x, float) for x in v)):
                raise ValueError(f"{name}: position param got {v!r}; it takes an (x, y, z) tuple of floats")
            out += struct.pack("<ifff", ptype, *v)
            continue
        if (ptype in FLOATS) != isinstance(v, float):
            raise ValueError(f"{name}: param type {ptype} got {v!r}; REAL/angle params take a float, others never do")
        if isinstance(v, str):
            iv, rv, sv = 0, 0.0, v
        elif isinstance(v, float):
            iv, rv, sv = 0, v, ""
        else:
            iv, rv, sv = int(v), 0.0, ""
        out += struct.pack("<iif", ptype, iv, rv) + _astr(sv)
    return out


def encode_call(m, kind, name, values):
    """A whole Condition or ScriptAction chunk (kind) for one call."""
    return _chunk(m, kind, _call(m, name, values))


def encode_script(m, name, conditions, actions, *, oneshot, delay, active=True, difficulties=(1, 1, 1)):
    """Return a whole Script chunk. conditions is one AND-clause of (name, [values]) items, or a list of such clauses
    (ORed). An inactive script waits for an ENABLE_SCRIPT; difficulties are the (easy, normal, hard) flags."""
    clauses = conditions if conditions and isinstance(conditions[0], list) else [conditions]
    data = _astr(name) + _astr("") * 3
    data += bytes([1 if active else 0, 1 if oneshot else 0, *(1 if d else 0 for d in difficulties), 0])
    data += struct.pack("<i", delay)
    for clause in clauses:
        data += _chunk(m, "OrCondition", b"".join(encode_call(m, "Condition", n, v) for n, v in clause))
    data += b"".join(encode_call(m, "ScriptAction", n, v) for n, v in actions)
    return _chunk(m, "Script", data)


def _containers(m, pos):
    """Header offsets of the SidesList, PlayerScriptsList, ScriptList and ScriptGroup chunks holding offset pos."""
    for name, ver, ds, de in m.chunks(m.body, len(m.buf)):
        if name != "SidesList" or not ds <= pos < de:
            continue
        out = [ds - 10]
        r = Reader(m.buf, ds)
        _read_sides(m, ver, r)
        for cname, _cv, cds, cde in m.chunks(r.p, de):
            if cname == "PlayerScriptsList" and cds <= pos < cde:
                out.append(cds - 10)
                for ln, _lv, lds, lde in m.chunks(cds, cde):
                    if ln == "ScriptList" and lds <= pos < lde:
                        out.append(lds - 10)
                        out += [gds - 10 for gn, _gv, gds, gde in m.chunks(lds, lde)
                                if gn == "ScriptGroup" and gds <= pos < gde]
        return out
    raise ValueError(f"offset {pos} is not inside the scripts")


def rewrite_script(buf, script, add_condition=None, replace=None, replace_else=None):
    """Return the map with one script rewritten in place: add_condition (a Condition chunk) appended to every
    OrCondition clause, replace = {action index: [ScriptAction chunks]} swapping actions (an empty list drops
    one), and replace_else the same for the ELSE actions. The sizes of the chunks around the script are fixed;
    nothing else moves."""
    m = MapFile(buf)
    start, end = script.chunk_start, script.chunk_end
    cid, ver = struct.unpack_from("<IH", buf, start)
    r = Reader(buf, start + 10)
    for _ in range(4):
        r.astr()
    r.p += 6 + 4  # active, oneshot, easy, normal, hard, subroutine; delay
    parts, count = [buf[start + 10:r.p]], {"ScriptAction": 0, "ScriptActionFalse": 0}
    swaps = {"ScriptAction": replace or {}, "ScriptActionFalse": replace_else or {}}
    for name, _cver, cds, cde in m.chunks(r.p, end):
        raw = buf[cds - 10:cde]
        if name == "OrCondition" and add_condition is not None:
            body = buf[cds:cde] + add_condition
            raw = buf[cds - 10:cds - 4] + struct.pack("<i", len(body)) + body
        elif name in swaps:
            if count[name] in swaps[name]:
                raw = b"".join(swaps[name][count[name]])
            count[name] += 1
        parts.append(raw)
    data = b"".join(parts)
    new = struct.pack("<IHi", cid, ver, len(data)) + data
    out = bytearray(buf[:start] + new + buf[end:])
    delta = len(new) - (end - start)
    for h in _containers(m, start):
        size = struct.unpack_from("<i", out, h + 6)[0]
        struct.pack_into("<i", out, h + 6, size + delta)
    return bytes(out)


def _script_list(m, last):
    """Return (header offsets of SidesList, PlayerScriptsList, ScriptList, insert position). The position is the
    data start of the first ScriptList, or, with last=True, the end of the last ScriptList."""
    for name, ver, ds, de in m.chunks(m.body, len(m.buf)):
        if name != "SidesList":
            continue
        r = Reader(m.buf, ds)
        _read_sides(m, ver, r)
        for cname, _cv, cds, cde in m.chunks(r.p, de):
            if cname != "PlayerScriptsList":
                continue
            lists = [(lds, lde) for ln, _lv, lds, lde in m.chunks(cds, cde) if ln == "ScriptList"]
            if not lists:
                break
            if not last:
                return [ds - 10, cds - 10, lists[0][0] - 10], lists[0][0]
            lds, lde = lists[-1]
            return [ds - 10, cds - 10, lds - 10], lde
    raise ValueError("map has no ScriptList")


def encode_group(m, name, scripts, active=True):
    """Return a non-subroutine ScriptGroup chunk holding whole Script chunks. The engine never runs the scripts
    of an inactive group until the group is switched on."""
    return _chunk(m, "ScriptGroup", _astr(name) + bytes([1 if active else 0, 0]) + b"".join(scripts))


def insert_scripts(buf, chunks, last=False):
    """Insert whole chunks (Script from encode_script, ScriptGroup from encode_group) at the start of the first
    ScriptList, or with last=True at the end of the last ScriptList. The engine runs a side's loose scripts before
    its groups, so only a group inserted last runs after everything else."""
    m = MapFile(buf)
    headers, at = _script_list(m, last)
    blob = b"".join(chunks)
    out = bytearray(buf[:at] + blob + buf[at:])
    for h in headers:
        size = struct.unpack_from("<i", out, h + 6)[0]
        struct.pack_into("<i", out, h + 6, size + len(blob))
    return bytes(out)


def add_polygons(buf, areas):
    """Return the map with new trigger areas (not water, no layer) appended to the PolygonTriggers chunk. areas is a
    list of (name, [(x, y), ...]); ids count up from the highest one on the map. Raises ValueError for a name the
    map already has."""
    m = MapFile(buf)
    for cname, ver, ds, de in m.chunks(m.body, len(buf)):
        if cname == "PolygonTriggers":
            break
    else:
        raise ValueError("map has no PolygonTriggers")
    if ver != 4:
        raise ValueError(f"PolygonTriggers version {ver} not supported")
    old = _polygon_triggers(buf)
    taken, top = {p.name for p in old}, max((p.id for p in old), default=0)
    blob = b""
    for new_id, (name, points) in enumerate(areas, top + 1):
        if name in taken:
            raise ValueError(f"trigger area {name!r} already exists")
        taken.add(name)
        blob += _astr(name) + _astr("") + struct.pack("<iBBii", new_id, 0, 0, 0, len(points))  # water, river, start
        blob += b"".join(struct.pack("<iii", x, y, 0) for x, y in points)
    out = bytearray(buf[:de] + blob + buf[de:])
    struct.pack_into("<i", out, ds - 4, de - ds + len(blob))
    struct.pack_into("<i", out, ds, len(old) + len(areas))
    return bytes(out)
