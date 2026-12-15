"""What changed between two maps, section by section (the udr diff, 2026-12-15).

A map becomes a dump, {section: {key: [lines]}}: each item (a side, a team, a placed object, an AI build-list entry, a
script, map.ini) under a stable key with a few canonical text lines. compare() lists the keys added, removed and
changed between a base map and a newer one; report() writes that as Markdown, showing only the lines that differ for
a changed item. Used by build_udr_diff.py to show what udr changed on top of the MD_ map each of his maps is built on.
"""
import dataclasses
import difflib

from tools import mapfile, scout_mission

SECTIONS = ("sides", "teams", "objects", "build_lists", "scripts", "map_ini")


@dataclasses.dataclass
class Changes:
    """One section's differences: keys only in the newer map, keys only in the base, {key: (base lines, newer
    lines)} for keys in both whose lines differ, and {key: lines} of every added and removed key."""
    added: list = dataclasses.field(default_factory=list)
    removed: list = dataclasses.field(default_factory=list)
    changed: dict = dataclasses.field(default_factory=dict)
    lines: dict = dataclasses.field(default_factory=dict)


def compare(a, b):
    """{section: Changes} from base dump `a` to newer dump `b`, every section of SECTIONS present. Added and changed
    keys come in b's order, removed ones in a's."""
    out = {}
    for sec in SECTIONS:
        old, new = a.get(sec, {}), b.get(sec, {})
        c = Changes()
        for key, lines in new.items():
            if key not in old:
                c.added.append(key)
                c.lines[key] = lines
            elif old[key] != lines:
                c.changed[key] = (old[key], lines)
        c.removed = [key for key in old if key not in new]
        c.lines.update((key, old[key]) for key in c.removed)
        out[sec] = c
    return out


def _put(items, key, lines):
    """Add an item; a repeated key becomes "<key> #2", "#3", ... in file order."""
    k, n = key, 2
    while k in items:
        k, n = f"{key} #{n}", n + 1
    items[k] = lines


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


def dump(map_bytes, ini_text):
    """{section: {key: [lines]}} of a decompressed map and its map.ini text (None: the folder has none)."""
    out = {sec: {} for sec in SECTIONS}
    for side in scout_mission.sides_and_teams(mapfile.MapFile(map_bytes))[0]:
        _put(out["sides"], side.name, [f"faction={side.faction}", f"human={side.human}",
                                       f"allies={' '.join(side.allies)}", f"enemies={' '.join(side.enemies)}"])
    for name, d in mapfile.teams(map_bytes).items():
        _put(out["teams"], name, [f"{k}={d[k]}" for k in sorted(d)])
    for o in mapfile.placed(map_bytes):
        _put(out["objects"], f"{o.name}@({o.x:.1f}, {o.y:.1f})", [o.template, f"team={o.team}"])
    for b in mapfile.build_lists(map_bytes):
        _put(out["build_lists"], f"{b.side}@({b.x:.1f}, {b.y:.1f})", [b.template, f"name={b.name}", f"built={b.built}"])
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
            # past the ---/+++ header, every line starts with -, + or space, apart from the @@ hunk lines
            diff = [ln for ln in list(difflib.unified_diff(old, new, n=0, lineterm=""))[2:] if not ln.startswith("@@")]
            out += [f"### changed: {key}", "", *_block(diff)]
        for key in c.added:
            out += [f"### added: {key}", "", *_block("+" + ln for ln in c.lines[key])]
        for key in c.removed:
            out += [f"### removed: {key}", "", *_block("-" + ln for ln in c.lines[key])]
    return "\n".join(out)
