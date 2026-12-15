"""What changed between two maps, section by section (the udr diff, 2026-12-15).

A map becomes a dump, {section: {key: [lines]}}: each item (a side, a team, a placed object, an AI build-list entry, a
script, map.ini) under a stable key with a few canonical text lines. compare() lists the keys added, removed and
changed between a base map and a newer one; report() writes that as Markdown, showing only the lines that differ for
a changed item. Used by build_udr_diff.py to show what udr changed on top of the MD_ map each of his maps is built on.
"""
import dataclasses
import difflib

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
