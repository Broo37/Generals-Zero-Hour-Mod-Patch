"""What changed between two maps, section by section (the udr diff, 2026-12-15).

A map becomes a dump, {section: {key: [lines]}}: each item (a side, a team, a placed object or waypoint, an AI
build-list entry, a trigger area, a waypoint's links, a script, map.ini) under a stable key with canonical text lines
that hold every value the map stores for it (bar per-save ids). compare() lists the keys added, removed and changed
between a base map and a newer one; report() writes that as Markdown, showing only the lines that differ for a changed
item. Used by build_udr_diff.py to show what udr changed on top of the MD_ map each of his maps is built on.
"""
import collections
import dataclasses
import difflib
import re
import struct

from tools import mapfile, scout_mission

SECTIONS = ("sides", "teams", "objects", "build_lists", "areas", "paths", "scripts", "map_ini")
_REPEAT = re.compile(r" #\d+$")
_SIDE_FIRST = (("playerFaction", "faction"), ("playerIsHuman", "human"), ("playerAllies", "allies"),
               ("playerEnemies", "enemies"))
_PER_SAVE = ("uniqueID", "waypointID")  # ids WorldBuilder renumbers on every save: not udr's changes


@dataclasses.dataclass
class Changes:
    """One section's differences: keys only in the newer map, keys only in the base, {key: (base lines, newer
    lines)} for items in both whose lines differ, {key: lines} of every added and removed key, and {newer key: base
    key} where a changed item's key differs between the maps (repeated names, "X #2", paired by content)."""
    added: list = dataclasses.field(default_factory=list)
    removed: list = dataclasses.field(default_factory=list)
    changed: dict = dataclasses.field(default_factory=dict)
    lines: dict = dataclasses.field(default_factory=dict)
    was: dict = dataclasses.field(default_factory=dict)


def _alike(a, b):
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def _pair(old, new):
    """{newer key: base key}: items of the same name ("X", "X #2", ...) pair up identical first, then the most alike
    (file order breaks ties); a name on both sides once pairs whatever its lines."""
    groups_old, groups_new = collections.defaultdict(list), collections.defaultdict(list)
    for k in old:
        groups_old[_REPEAT.sub("", k)].append(k)
    for k in new:
        groups_new[_REPEAT.sub("", k)].append(k)
    out = {}
    for name, nk in groups_new.items():
        ok = list(groups_old.get(name, []))
        nk = list(nk)
        for n in list(nk):
            same = next((o for o in ok if old[o] == new[n]), None)
            if same is not None:
                out[n] = same
                ok.remove(same)
                nk.remove(n)
        while ok and nk:
            _score, n, o = max(((_alike(old[o], new[n]), -i, -j), n, o)
                               for i, n in enumerate(nk) for j, o in enumerate(ok))
            out[n] = o
            ok.remove(o)
            nk.remove(n)
    return out


def compare(a, b):
    """{section: Changes} from base dump `a` to newer dump `b`, every section of SECTIONS present. Added and changed
    keys come in b's order, removed ones in a's."""
    out = {}
    for sec in SECTIONS:
        old, new = a.get(sec, {}), b.get(sec, {})
        pairs, c = _pair(old, new), Changes()
        for key, lines in new.items():
            o = pairs.get(key)
            if o is None:
                c.added.append(key)
                c.lines[key] = lines
            elif old[o] != lines:
                c.changed[key] = (old[o], lines)
                if o != key:
                    c.was[key] = o
        used = set(pairs.values())
        c.removed = [key for key in old if key not in used]
        c.lines.update((key, old[key]) for key in c.removed)
        out[sec] = c
    return out


def _put(items, key, lines):
    """Add an item; a repeated key becomes "<key> #2", "#3", ... in file order."""
    k, n = key, 2
    while k in items:
        k, n = f"{key} #{n}", n + 1
    items[k] = lines


def _value(v):
    return f"{v:g}" if isinstance(v, float) else str(v)


def _dict_lines(d, skip=()):
    return [f"{k}={_value(d[k])}" for k in sorted(d) if k not in skip]


def _param(p):
    """A script parameter as text: its string in quotes, else its number, a position as (x, y, z) to 0.1."""
    if p.coord:
        return "({:.1f}, {:.1f}, {:.1f})".format(*p.coord)
    if p.str_value:
        return f'"{p.str_value}"'
    if p.int_value == 0 and p.real_value:
        return f"{p.real_value:g}"
    return str(p.int_value)


def _action(a):
    return f"{a.name}({', '.join(_param(p) for p in a.params)})"


def _script_lines(s):
    e, n, h = s.difficulties
    flags = (f"flags active={s.active} oneshot={s.oneshot} subroutine={s.subroutine} difficulty={e}/{n}/{h} "
             f"delay={s.delay}")
    if s.group:
        flags += f" group_active={s.group_active} group_subroutine={s.group_subroutine}"
    return ([flags] + ["IF " + " AND ".join(_action(c) for c in clause) for clause in s.conditions]
            + ["THEN " + _action(a) for a in s.actions] + ["ELSE " + _action(a) for a in s.else_actions])


def _sides_list(m, out):
    """Sides, AI build-list entries and teams from the SidesList chunk, every stored value kept."""
    buf = m.buf
    for name, ver, ds, _de in m.chunks(m.body, len(buf)):
        if name != "SidesList":
            continue
        r = mapfile.Reader(buf, ds)
        for _ in range(r.i32()):
            d = scout_mission.read_dict(m, r)
            side = d.get("playerName") or "(neutral)"
            first = [f"{label}={_value(d.get(k, ''))}" for k, label in _SIDE_FIRST]
            _put(out["sides"], side, first + _dict_lines(d, ("playerName",) + tuple(k for k, _l in _SIDE_FIRST)))
            for _ in range(r.i32()):
                bname, template = r.astr(), r.astr()
                x, y = struct.unpack_from("<ff", buf, r.p)
                built, rebuilds = bool(buf[r.p + 16]), struct.unpack_from("<i", buf, r.p + 17)[0]
                r.p += 16 + 1 + 4  # position, angle, initially built, rebuilds
                lines = [template, f"name={bname}", f"built={built}", f"rebuilds={rebuilds}"]
                if ver >= 3:
                    script = r.astr()
                    health = struct.unpack_from("<i", buf, r.p)[0]
                    whiner, unsellable, repairable = (bool(b) for b in buf[r.p + 4:r.p + 7])
                    r.p += 4 + 3
                    lines += [f"script={script}", f"health={health}", f"whiner={whiner}",
                              f"unsellable={unsellable}", f"repairable={repairable}"]
                _put(out["build_lists"], f"{side}@({x:.1f}, {y:.1f})", lines)
        for _ in range(r.i32() if ver >= 2 else 0):
            d = scout_mission.read_dict(m, r)
            _put(out["teams"], d.get("teamName", ""), _dict_lines(d))
        return


def _objects(m, out):
    """Placed objects and waypoints (key: script or waypoint name @ position); returns {waypoint id: name}."""
    buf, ids = m.buf, {}
    for cname, _ver, ds, de in m.chunks(m.body, len(buf)):
        if cname != "ObjectsList":
            continue
        for _oname, _over, ods, _ode in m.chunks(ds, de):
            x, y = struct.unpack_from("<ff", buf, ods)
            r = mapfile.Reader(buf, ods + 20)  # x, y, z, angle, flags
            template = r.astr()
            d = scout_mission.read_dict(m, r)
            name = d.get("objectName") or d.get("waypointName") or ""
            if "waypointID" in d:
                ids[d["waypointID"]] = d.get("waypointName", "")
            _put(out["objects"], f"{name}@({x:.1f}, {y:.1f})", [template] + _dict_lines(d, _PER_SAVE))
    return ids


def _paths(m, ids, out):
    """{waypoint name: ["-> next waypoint", ...]} from the WaypointsList chunk (links between waypoint ids)."""
    buf, links = m.buf, collections.defaultdict(list)
    for cname, _ver, ds, _de in m.chunks(m.body, len(buf)):
        if cname != "WaypointsList":
            continue
        r = mapfile.Reader(buf, ds)
        for _ in range(r.i32()):
            a, b = struct.unpack_from("<ii", buf, r.p)
            r.p += 8
            links[ids.get(a, f"#{a}")].append("-> " + ids.get(b, f"#{b}"))
    for name in sorted(links):
        out["paths"][name] = sorted(links[name])


def dump(map_bytes, ini_text):
    """{section: {key: [lines]}} of a decompressed map and its map.ini text (None: the folder has none)."""
    out = {sec: {} for sec in SECTIONS}
    m = mapfile.MapFile(map_bytes)
    _sides_list(m, out)
    _paths(m, _objects(m, out), out)
    for p in mapfile._polygon_triggers(map_bytes):
        _put(out["areas"], p.name, [f"water={p.water}"] + [f"({x}, {y})" for x, y in p.points])
    for s in mapfile.iter_scripts(map_bytes):
        _put(out["scripts"], f"{s.side}: {s.group}/{s.name}" if s.group else f"{s.side}: {s.name}", _script_lines(s))
    if ini_text is not None:
        out["map_ini"]["map.ini"] = [ln.strip() for ln in ini_text.splitlines() if ln.strip()]
    return out


def _factions(lines):
    return next((ln.split("=", 1)[1] for ln in lines if ln.startswith("faction=")), "")


def summary(changes):
    """The report's top lines: side faction changes, a count line per section, the added scripts."""
    lines = []
    for key, (old, new) in changes["sides"].changed.items():
        if _factions(old) != _factions(new):
            lines.append(f"- Side {key}: {_factions(old) or '(none)'} -> {_factions(new) or '(none)'}")
    for sec in SECTIONS:
        c = changes[sec]
        if c.added or c.removed or c.changed:
            lines.append(f"- {sec}: +{len(c.added)} -{len(c.removed)} ~{len(c.changed)}")
    if changes["scripts"].added:
        lines.append("- Added scripts:")
        lines += [f"  - {key}" for key in changes["scripts"].added]
    return lines or ["- No differences."]


# map.ini blocks a changed line is shown "near": top-level blocks, and blocks inside them
_INI_TOP = frozenset("""object objectreskin childobject commandset commandbutton aidata weapon upgrade specialpower
    science locomotor armor objectcreationlist fxlist mappedimage playertemplate audioevent multisound cratedata
    gamedata rank particlesystem damagefx experiencelevel""".split())
_INI_INNER = frozenset("""sideinfo skirmishbuildlist structure prerequisites weaponset armorset conditionstate
    defaultconditionstate turret behavior body draw clientupdate""".split())


def _word(line):
    return re.split(r"[\s=]+", line, maxsplit=1)[0].lower()


def _near(lines):
    """"<top block> > <inner block>" of the nearest block lines at the end of `lines` (the lines before a hunk)."""
    inner = None
    for line in reversed(lines):
        w = _word(line)
        if w in _INI_TOP:
            return f"{line} > {inner}" if inner else line
        if inner is None and w in _INI_INNER:
            inner = line
    return inner or "(top of the file)"


def _hunks(old, new, near):
    """The differing lines of a changed item, one "@@" line before each run of changes ("@@ near: <block>" with
    near), then its "-" base lines and "+" newer lines."""
    out = []
    for group in difflib.SequenceMatcher(None, old, new, autojunk=False).get_grouped_opcodes(0):
        out.append(f"@@ near: {_near(new[:group[0][3]])}" if near else "@@")
        for tag, i1, i2, j1, j2 in group:
            if tag in ("replace", "delete"):
                out += ["-" + ln for ln in old[i1:i2]]
            if tag in ("replace", "insert"):
                out += ["+" + ln for ln in new[j1:j2]]
    return out


def _block(lines):
    return ["```diff", *lines, "```", ""]


def report(changes, a_name, b_name):
    """Markdown: what `b_name` (the newer map) changed compared with `a_name` (the base)."""
    out = [f"# {b_name} vs {a_name}", "", *summary(changes), ""]
    for sec in SECTIONS:
        c = changes[sec]
        if not (c.added or c.removed or c.changed):
            continue
        out += [f"## {sec}", ""]
        for key, (old, new) in c.changed.items():
            was = f" (base: {c.was[key]})" if key in c.was else ""
            out += [f"### changed: {key}{was}", "", *_block(_hunks(old, new, sec == "map_ini"))]
        for key in c.added:
            out += [f"### added: {key}", "", *_block("+" + ln for ln in c.lines[key])]
        for key in c.removed:
            out += [f"### removed: {key}", "", *_block("-" + ln for ln in c.lines[key])]
    return "\n".join(out)
