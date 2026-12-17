"""Cameo Names: the "Affects:" line on upgrade tooltips
(docs/superpowers/specs/2026-12-17-cameo-names-affects-line-design.md).

An upgrade bought once for the whole side (button PLAYER_UPGRADE, Upgrade Type PLAYER) names the units it changes:
their names A to Z when the whole line fits (LINE_MAX, 55 characters), else counts by kind (the user's
pick B, 2026-12-17): "Affects: 6 vehicles, 1 aircraft, 1 soldier, 3 buildings".
"""
import collections
import re

from tools import cameo_names as cn
from tools import unit_lookup as ul

PREFIX = "Affects: "
# a names line's most characters: one tooltip line (cn.TIP_LINE_MAX) less Tactical's icon + space and the 1-space
# indent the tooltip gives our lines, so it fits the box in Contra's wider Tactical font too (build review 2026-12-17)
LINE_MAX = cn.TIP_LINE_MAX - 3
# modules whose TriggeredBy does not change what a unit does: looks only, a menu swap (the Barracks losing its
# Capture Building button once bought), or a science handed out by the building that carries the upgrade (the
# Command Center for Neutron Bomb; final review 2026-12-17, user: "Leave them out")
SKIPPED_MODULES = frozenset({"subobjectsupgrade", "modelconditionupgrade", "commandsetupgrade",
                             "grantscienceupgrade"})
_MODULE = re.compile(r"^\s*(?:Behavior|Draw|Body|ClientUpdate)\s*=\s*(\w+)", re.I)
_TRIGGER = re.compile(r"^\s*TriggeredBy\s*=\s*([^;]*)", re.I)
_PANEL = re.compile(r"UpgradeCameo[1-5]")
_WORDS = {"Building": "building", "Infantry": "soldier", "Aircraft": "aircraft", "Vehicle": "vehicle"}
# the order of the counts, and each kind word's plural ("aircraft" never takes an s)
KIND_ORDER = (("vehicle", "vehicles"), ("aircraft", "aircraft"), ("soldier", "soldiers"), ("building", "buildings"),
              ("other", "others"))


def affects_line(names):
    """The line for {shown name: kind word} ("vehicle", "aircraft", "soldier", "building", "other"), or "" for none:
    every name A to Z when the line is at most LINE_MAX characters, else the count of each kind in KIND_ORDER,
    singular for 1."""
    if not names:
        return ""
    line = PREFIX + ", ".join(sorted(names))
    if len(line) <= LINE_MAX:
        return line
    count = collections.Counter(names.values())
    return PREFIX + ", ".join(f"{count[one]} {one if count[one] == 1 else many}"
                              for one, many in KIND_ORDER if count[one])


def _lines(OB, obj, depth=0):
    """An object's own lines followed by its parent's (ObjectReskin / ChildObject), 5 deep at most."""
    b = OB.get((obj or "").lower())
    if not b:
        return []
    return b["lines"] + (_lines(OB, b["parent"], depth + 1) if b["parent"] and depth < 5 else [])


def _scan(chaos):
    """({object lower-case: upgrades lower-case its counted modules are TriggeredBy}, {object lower-case: upgrades
    its UpgradeCameo1-5 lines name}), each object's lines read once."""
    OB = chaos.ini["Object"]
    triggers, panel = {}, {}
    for key in OB:
        lines, kind, trig = _lines(OB, key), None, set()
        for line in lines:
            m = _MODULE.match(line)
            if m:
                kind = m.group(1).lower()
                continue
            t = _TRIGGER.match(line)
            if t and kind is not None and kind not in SKIPPED_MODULES:
                trig |= {u.lower() for u in t.group(1).split()}
        triggers[key] = trig
        panel[key] = {v.split()[0].lower() for k, v in cn._fields(lines) if _PANEL.fullmatch(k) and v.split()}
    return triggers, panel


def _kind_word(chaos, obj):
    kind_of = (cn._first(chaos.ini["Object"], obj, "KindOf") or "").upper().split()
    return next((_WORDS[label] for flag, label in cn.KINDS if flag in kind_of), "other")


def upgrade_reach(chaos):
    """{button lower-case: {shown name: kind word}} for every shown PLAYER_UPGRADE button whose upgrade is Type PLAYER
    (the default) in the command sets of what some general can have (unit_lookup's walk; a general it cannot walk
    raises). The units: what the generals showing the button can have whose object, or one of its BuildVariations,
    has a counted module TriggeredBy the upgrade; when none has, those whose unit panel shows it (UpgradeCameo1-5:
    Nationalism, Supply Lines, Bunker Busters). {} when neither finds one."""
    OB, CB, CS, UP = (chaos.ini[k] for k in ("Object", "CommandButton", "CommandSet", "Upgrade"))
    triggers, panel = _scan(chaos)
    haves, upgrade_of, shown_by = [], {}, collections.defaultdict(set)
    for g in ul.generals(chaos):
        have = list(dict.fromkeys(ul.starts(chaos, g) + list(ul.buildable(chaos, g))))
        haves.append(have)
        for o in have:
            for set_name in ul._command_sets(chaos, o):
                for _slot, button in cn._fields((CS.get(set_name.lower()) or {"lines": []})["lines"]):
                    b = CB.get(button.split()[0].lower()) if button.split() else None
                    d = dict(cn._fields(b["lines"])) if b else {}
                    up = (d.get("Upgrade") or "").split()
                    if (d.get("Command") == "PLAYER_UPGRADE" and up and ul._shown(chaos, d)
                            and (cn._first(UP, up[0], "Type") or "PLAYER").upper() == "PLAYER"):
                        upgrade_of[b["name"].lower()] = up[0].lower()
                        shown_by[b["name"].lower()].add(len(haves) - 1)
    out = {}
    for button, up in upgrade_of.items():
        objs = list(dict.fromkeys(o for i in sorted(shown_by[button]) for o in haves[i]))
        group = {o: [o] + (cn._first(OB, o, "BuildVariations") or "").split() for o in objs}
        hit = [o for o in objs if any(up in triggers.get(x.lower(), ()) for x in group[o])]
        if not hit:
            hit = [o for o in objs if any(up in panel.get(x.lower(), ()) for x in group[o])]
        names = {}
        for o in hit:
            name = cn._object_name(chaos, o)
            if name:
                names[name] = _kind_word(chaos, o)
        out[button] = names
    return out
