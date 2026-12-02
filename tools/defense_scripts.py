"""Defense Checklist: the scripts, trigger areas and strings written into a challenge map (Chaos Private Tweaks).

Loose scripts go first in the first ScriptList, ahead of the truce and the map's own:
  PRIV DP Start            (once)  BUSY expired, the top clock shows the truce, ObjectTypes lists
  PRIV DP Find <gen> <D>   (once)  finds the player's general, sets the slots and gate counters, spawns the gate
                                   rings, sends the plan captions and switches on that general's group
  PRIV DP Truce <D>        (once)  at truce end: pends the "Truce over" caption, top clock to the first attack
  PRIV DP Attack <a> <D>   (once)  when the clock runs out: pends "<kind> attack now", clock to the next attack
  PRIV DP Ring Off <j>     (once)  deletes a gate's ring when its last task is done
Group "PRIV DP <gen> <D>" (off until Find): per task On (takes a corner slot), Left k / Done (counting, once a
second), then the caption queue: Say (waits for SAY and BUSY), Resend (header, plan lines and Done lines, so a loaded
game gets them back), Event (the event's caption, last on screen).
"""
import math

from tools import defense_data as dd
from tools import defense_generals as dg
from tools import mapfile, mapwrite, markers, warn
from tools.patch_truce import PLAYER, PLAYER_BY_MAP, TIMER as TRUCE_TIMER, TRUCE_SECONDS


class DefenseMismatch(Exception):
    pass


GENERAL = "PRIV DP General"  # the player's general's index, 0 until found
NEXT = "PRIV DP Next"  # the next task waiting for a corner slot
FREE = "PRIV DP Free"  # free corner slots (3 task lines at most)
SAY = "PRIV DP Say"  # 1 while an event's captions go out
EVENT = "PRIV DP Event"  # which event: task i, EVENT_TRUCE, or 100 + attack
PEND_TRUCE = "PRIV DP Pend Truce"
PEND_ATTACK = "PRIV DP Pend Attack"
STAGE = "PRIV DP Stage"  # the attack the top clock counts down to; 99 after the last
CLOCK = "PRIV 0 Clock"  # first in the corner list
EVENT_TRUCE = 90
MAX_COUNTERS = 256
SLOTS = 3
PLAN_MS, EVENT_MS = 10000, 6000
CAPTION_GAP = EVENT_MS / 1000  # seconds BUSY runs after an event caption
EQ, GE = warn.EQ, warn.GE


def task_counter(i):
    return f"PRIV 1 DP {i:02d}"


def gate_counter(j):
    return f"PRIV DP Gate {j}"


def ring_name(j):
    return f"PRIV DP Ring {j}"


def area_name(gate):
    return gate.area or f"PRIV DP {gate.name}"


def list_name(b):
    return f"PRIV DP List {b.key}"


def group_name(g, d):
    return f"PRIV DP {g.key} {d[0]}"


def label(path, d, gen, task, kind):
    """String label PRIV:DP_<map>_<D>_<gen>_<task>_<kind>; d None and gen None give "All"."""
    folder = path.split("\\")[1].removeprefix("GC_")
    return f"PRIV:DP_{folder}_{d[0] if d else 'All'}_{gen or 'All'}_{task}_{kind}"


def _plans(path, plans):
    return (dd.PLANS if plans is None else plans).get(path, {})


def _gates(plan_by_d):
    """Every gate of the map's plans, in first-seen order: {key: (j, Gate)}."""
    out = {}
    for plan in plan_by_d.values():
        for g in plan.gates:
            out.setdefault(g.key, (len(out) + 1, g))
    return out


def _tid(i):
    return f"T{i:02d}"


def _texts(path, plan_by_d):
    """{label: text} for every string, built from defense_data's lines."""
    out = {label(path, None, None, "Plan", "See"): dd.SEE_TEXT,
           label(path, None, None, "Truce", "Clock"): dd.TRUCE_CLOCK,
           label(path, None, None, "Truce", "Now"): dd.TRUCE_NOW}
    for d, plan in plan_by_d.items():
        out[label(path, d, None, "Plan", "Head")] = dd.head_text(plan, d)
        for a, att in enumerate(plan.attacks, 1):
            out[label(path, d, None, f"A{a}", "Clock")] = dd.clock_text(att)
            out[label(path, d, None, f"A{a}", "Now")] = dd.now_text(att, plan)
        for g in dg.GENERALS:
            for i, r in enumerate(dd.resolve(plan, g), 1):
                lines = dd.window_lines(i, r)
                out[label(path, d, g.key, _tid(i), "Line")] = lines[0]
                if len(lines) == 2:
                    out[label(path, d, g.key, _tid(i), "Line2")] = lines[1]
                out[label(path, d, g.key, _tid(i), "Left")] = dd.left_text(r)
                out[label(path, d, g.key, _tid(i), "Done")] = dd.done_text(r)
    return out


def defense_strings(path, plans=None):
    plan_by_d = _plans(path, plans)
    return _texts(path, plan_by_d) if plan_by_d else {}


def gate_diameters(path, plans=None):
    return {markers.ring_diameter(g.radius) for _j, g in _gates(_plans(path, plans)).values()}


def counters_used(buf):
    """Every counter and timer name (param type 4) in the map's conditions and actions."""
    out = set()
    for s in mapfile.iter_scripts(buf):
        for a in [c for clause in s.conditions for c in clause] + s.actions + s.else_actions:
            out |= {p.str_value for p in a.params if p.ptype == 4 and p.str_value}
    return out


# ---------------------------------------------------------------- scripts

def _set(counter, value):
    return ("SET_COUNTER", [counter, value])


def _is(counter, cmp, value):
    return ("COUNTER", [counter, cmp, value])


def _caption(lab, ms):
    return ("SHOW_MILITARY_CAPTION", [lab, ms])


def _kind(b):
    return b.templates[0] if len(b.templates) == 1 else list_name(b)


def _line_labels(path, d, g, resolved):
    out = []
    for i, r in enumerate(resolved, 1):
        out.append(label(path, d, g.key, _tid(i), "Line"))
        if len(dd.window_lines(i, r)) == 2:
            out.append(label(path, d, g.key, _tid(i), "Line2"))
    return out


def _find(m, path, d, plan, g, gates, hm, player):
    resolved = dd.resolve(plan, g)
    acts = [_set(GENERAL, g.index), _set(NEXT, 1), _set(FREE, SLOTS)]
    for key, (j, gate) in gates.items():
        n = sum(1 for r in resolved if r.gate.key == key)
        if not n:
            continue
        x, y = gate.centre
        acts += [_set(gate_counter(j), n),
                 ("UNIT_SPAWN_NAMED_LOCATION_ORIENTATION",
                  [ring_name(j), markers.gate_type(markers.ring_diameter(gate.radius)), warn.NEUTRAL_TEAM,
                   (float(x), float(y), float(hm.height_at(x, y))), 0.0])]
    acts += [_caption(lab, PLAN_MS) for lab in [label(path, d, None, "Plan", "Head")]
             + _line_labels(path, d, g, resolved) + [label(path, None, None, "Plan", "See")]]
    acts.append(("ENABLE_SCRIPT", [group_name(g, d)]))
    have = [("PLAYER_HAS_OBJECT_COMPARISON", [player, GE, 1, t]) for t in (g.cc, g.dozer)]
    return mapwrite.encode_script(m, f"PRIV DP Find {g.key} {d[0]}", [[_is(GENERAL, EQ, 0), h] for h in have], acts,
                                  oneshot=True, delay=0, difficulties=dd.FLAGS[d])


def _clock_to(lab, seconds, stage):
    return [("SET_MILLISECOND_TIMER", [CLOCK, float(seconds)]), ("HIDE_COUNTDOWN_TIMER", [CLOCK]),
            ("DISPLAY_COUNTDOWN_TIMER", [CLOCK, lab]), _set(STAGE, stage)]


def _clock_scripts(m, path, d, plan):
    flags = dd.FLAGS[d]
    att = plan.attacks
    acts = [_set(PEND_TRUCE, 1)]
    acts += _clock_to(label(path, d, None, "A1", "Clock"), att[0].after, 1) if att else \
        [("HIDE_COUNTDOWN_TIMER", [CLOCK])]
    out = [mapwrite.encode_script(m, f"PRIV DP Truce {d[0]}", [("TIMER_EXPIRED", [TRUCE_TIMER])], acts,
                                  oneshot=True, delay=0, difficulties=flags)]
    for a, this in enumerate(att, 1):
        acts = [_set(PEND_ATTACK, a)]
        if a < len(att):
            acts += _clock_to(label(path, d, None, f"A{a + 1}", "Clock"), att[a].after - this.after, a + 1)
        else:
            acts += [("HIDE_COUNTDOWN_TIMER", [CLOCK]), _set(STAGE, 99)]
        out.append(mapwrite.encode_script(m, f"PRIV DP Attack {a} {d[0]}",
                                          [("TIMER_EXPIRED", [CLOCK]), _is(STAGE, EQ, a)], acts,
                                          oneshot=True, delay=0, difficulties=flags))
    return out


def _group(m, path, d, plan, g, gates, player):
    flags, grp = dd.FLAGS[d], group_name(g, d)
    resolved = dd.resolve(plan, g)

    def script(name, conds, acts, oneshot=True, delay=0, active=True):
        return mapwrite.encode_script(m, f"{grp} {name}", conds, acts, oneshot=oneshot, delay=delay, active=active,
                                      difficulties=flags)

    out = []
    for i, r in enumerate(resolved, 1):
        t, n, tc = _tid(i), r.count, task_counter(i)
        kind, area = _kind(r.building), area_name(r.gate)
        lefts = [f"{grp} {t} Left {k}" for k in range(n)]
        out.append(script(f"{t} On", [_is(NEXT, EQ, i), _is(FREE, GE, 1)],
                          [_set(tc, n), ("DISPLAY_COUNTER", [tc, label(path, d, g.key, t, "Left")]),
                           ("DECREMENT_COUNTER", [1, FREE]), ("INCREMENT_COUNTER", [1, NEXT])]
                          + [("ENABLE_SCRIPT", [s]) for s in lefts + [f"{grp} {t} Done"]]))
        for k in range(n):
            out.append(script(f"{t} Left {k}",
                              [("PLAYER_HAS_COMPARISON_UNIT_TYPE_IN_TRIGGER_AREA", [player, EQ, k, kind, area])],
                              [_set(tc, n - k)], oneshot=False, delay=1, active=False))
        out.append(script(f"{t} Done", [("PLAYER_HAS_COMPARISON_UNIT_TYPE_IN_TRIGGER_AREA", [player, GE, n, kind, area])],
                          [("HIDE_COUNTER", [tc]), _set(tc, -1)] + [("DISABLE_SCRIPT", [s]) for s in lefts]
                          + [("INCREMENT_COUNTER", [1, FREE]),
                             ("DECREMENT_COUNTER", [1, gate_counter(gates[r.gate.key][0])])],
                          delay=1, active=False))
    free = [_is(SAY, EQ, 0), ("TIMER_EXPIRED", [warn.BUSY])]
    for i in range(1, len(resolved) + 1):
        out.append(script(f"Say {_tid(i)}", [_is(task_counter(i), EQ, -1)] + free,
                          [_set(SAY, 1), _set(EVENT, i), _set(task_counter(i), -2)]))
    out.append(script("Say Truce", [_is(PEND_TRUCE, EQ, 1)] + free,
                      [_set(SAY, 1), _set(EVENT, EVENT_TRUCE), _set(PEND_TRUCE, 0)]))
    for a in range(1, len(plan.attacks) + 1):
        out.append(script(f"Say A{a}", [_is(PEND_ATTACK, EQ, a)] + free,
                          [_set(SAY, 1), _set(EVENT, 100 + a), _set(PEND_ATTACK, 0)]))
    out.append(script("Resend", [_is(SAY, EQ, 1)],
                      [_caption(lab, EVENT_MS) for lab in [label(path, d, None, "Plan", "Head")]
                       + _line_labels(path, d, g, resolved)], oneshot=False))
    for i in range(1, len(resolved) + 1):
        out.append(script(f"Resend {_tid(i)}", [_is(SAY, EQ, 1), _is(task_counter(i), EQ, -2)],
                          [_caption(label(path, d, g.key, _tid(i), "Done"), EVENT_MS)], oneshot=False))
    events = [(_tid(i), i, label(path, d, g.key, _tid(i), "Done")) for i in range(1, len(resolved) + 1)]
    events.append(("Truce", EVENT_TRUCE, label(path, None, None, "Truce", "Now")))
    events += [(f"A{a}", 100 + a, label(path, d, None, f"A{a}", "Now")) for a in range(1, len(plan.attacks) + 1)]
    for name, e, lab in events:
        out.append(script(f"Event {name}", [_is(SAY, EQ, 1), _is(EVENT, EQ, e)],
                          [_caption(lab, EVENT_MS), ("SET_MILLISECOND_TIMER", [warn.BUSY, CAPTION_GAP]),
                           _set(SAY, 0)]))
    return mapwrite.encode_group(m, grp, out, active=False)


CORNERS = 16


def _corners(gate):
    """A new gate's counting area: CORNERS corners (corner k at angle 2 pi k / CORNERS) whose flat sides lie at half
    the green ring picture's size from the centre, so the whole drawn ring is inside it."""
    cx, cy = gate.centre
    reach = markers.ring_diameter(gate.radius) / 2 / math.cos(math.pi / CORNERS)
    return [(round(cx + reach * math.cos(2 * math.pi * k / CORNERS)),
             round(cy + reach * math.sin(2 * math.pi * k / CORNERS))) for k in range(CORNERS)]


def _overlap(a, b):
    """True if two convex polygons share an inner point (separating axis test; touching sides do not count)."""
    for poly in (a, b):
        for k in range(len(poly)):
            (x1, y1), (x2, y2) = poly[k], poly[(k + 1) % len(poly)]
            nx, ny = y2 - y1, x1 - x2
            pa = [nx * x + ny * y for x, y in a]
            pb = [nx * x + ny * y for x, y in b]
            if max(pa) <= min(pb) or max(pb) <= min(pa):
                return False
    return True


def _problems(path, buf, plan_by_d):
    problems = []
    if any(s.name.startswith("PRIV DP") for s in mapfile.iter_scripts(buf)):
        problems.append("the defense plan scripts are already there")
    areas = mapfile.polygons(buf)
    seen = {}
    for d, plan in plan_by_d.items():
        if d not in dd.FLAGS:
            problems.append(f"unknown difficulty {d!r}")
        problems += [f"{d}: {p}" for p in dd.check_plan(plan)]
        for g in plan.gates:
            if seen.setdefault(g.key, g) != g:
                problems.append(f"{d}: gate {g.key!r} differs from the same gate in another difficulty")
            if g.area is not None and g.area not in areas:
                problems.append(f"{d}: gate {g.key!r}: the map has no area {g.area!r}")
            elif g.area is None and area_name(g) in areas:
                problems.append(f"{d}: gate {g.key!r}: area {area_name(g)!r} is already on the map")
    new = [g for g in seen.values() if g.area is None]
    for k, g in enumerate(new):
        for h in new[k + 1:]:
            if _overlap(_corners(g), _corners(h)):
                problems.append(f"gates {g.key!r} ({g.name}) and {h.key!r} ({h.name}): the counting areas overlap, "
                                "one building would count for both")
    return problems


def patch_defense(path, buf, plans=None):
    """Return the map with the defense plan's scripts and areas added (buf itself for a map with no plan). Raises
    DefenseMismatch, listing every problem, before changing anything."""
    plan_by_d = _plans(path, plans)
    if not plan_by_d:
        return buf
    problems = _problems(path, buf, plan_by_d)
    if problems:
        raise DefenseMismatch(f"{path} does not match the defense plan:\n  " + "\n  ".join(problems))
    player = PLAYER_BY_MAP.get(path, PLAYER)
    gates = _gates(plan_by_d)
    hm = mapfile.heightmap(buf)
    out, m = mapwrite.ensure_names(buf, list(mapwrite.SPEC) + ["ScriptGroup"])
    multi = {}
    for plan in plan_by_d.values():
        for g in dg.GENERALS:
            for r in dd.resolve(plan, g):
                if len(r.building.templates) > 1:
                    multi.setdefault(r.building.key, r.building)
    start = mapwrite.encode_script(
        m, "PRIV DP Start", [("CONDITION_TRUE", [])],
        [("SET_MILLISECOND_TIMER", [warn.BUSY, 0.0]), ("SET_MILLISECOND_TIMER", [CLOCK, float(TRUCE_SECONDS)]),
         ("DISPLAY_COUNTDOWN_TIMER", [CLOCK, label(path, None, None, "Truce", "Clock")])]
        + [("OBJECTLIST_ADDOBJECTTYPE", [list_name(b), t]) for b in multi.values() for t in b.templates],
        oneshot=True, delay=0)
    loose, groups = [start], []
    for d, plan in plan_by_d.items():
        loose += [_find(m, path, d, plan, g, gates, hm, player) for g in dg.GENERALS]
    for d, plan in plan_by_d.items():
        loose += _clock_scripts(m, path, d, plan)
    loose += [mapwrite.encode_script(m, f"PRIV DP Ring Off {j}", [_is(GENERAL, GE, 1), _is(gate_counter(j), EQ, 0)],
                                     [("NAMED_DELETE", [ring_name(j)])], oneshot=True, delay=0)
              for j, _g in gates.values()]
    for d, plan in plan_by_d.items():
        groups += [_group(m, path, d, plan, g, gates, player) for g in dg.GENERALS]
    out = mapwrite.insert_scripts(out, loose + groups)
    new = [(area_name(g), _corners(g)) for _j, g in gates.values() if g.area is None]
    if new:
        out = mapwrite.add_polygons(out, new)
    used = len(counters_used(out))
    if used >= MAX_COUNTERS:
        raise DefenseMismatch(f"{path}: {used} counters and timers, the engine has {MAX_COUNTERS}")
    return out
