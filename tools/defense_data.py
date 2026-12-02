"""Defense Checklist: the plan per mission and difficulty, its task list for one general, and the lines the game shows.

A plan names roles, not buildings; resolve() turns them into one general's buildings (defense_generals).
"""
import collections

from tools import defense_generals

DIFFICULTIES = ("Easy", "Normal", "Hard")
FLAGS = {"Easy": (1, 0, 0), "Normal": (0, 1, 0), "Hard": (0, 0, 1)}  # a script's difficulty flags
MAX_LINE = 60  # every window line, corner label and caption

# name: as shown ("North gate"); centre (x, y) and radius in world units; area: an existing map area, or None for a
# new 8-corner area "PRIV DP <name>" of that radius.
Gate = collections.namedtuple("Gate", "key name centre radius area", defaults=(None,))
# gate: a Gate key; count 1..4; deadline: seconds after the truce (0 or less: before it ends); reason: short
# ("tanks"); fallback: the note for the gate when the general has no building for the role ("hunt Nurgle").
Task = collections.namedtuple("Task", "gate role count deadline reason fallback", defaults=("",))
# kind "Air" / "Tank" / "Infantry"; after: seconds after the truce.
Attack = collections.namedtuple("Attack", "kind gate after")
Plan = collections.namedtuple("Plan", "enemy gates tasks attacks")
# One line of a general's task list: gate is the Gate itself.
Resolved = collections.namedtuple("Resolved", "gate building count deadline reasons")

PLANS: dict[str, dict[str, Plan]] = {}  # map path -> difficulty -> Plan


def resolve(plan, general):
    """The plan's task list for one general. A task whose role the general has no building for is dropped and leaves
    its fallback note on the gate's first line; tasks at a gate that name the same building merge into the first."""
    gates = {g.key: g for g in plan.gates}
    lines, notes = {}, []
    for t in plan.tasks:
        building = general.roles[t.role]
        if building is None:
            notes.append((t.gate, t.fallback))
            continue
        at = (t.gate, building.key)
        if at not in lines:
            lines[at] = Resolved(gates[t.gate], building, t.count, t.deadline, (t.reason,))
            continue
        r = lines[at]
        lines[at] = r._replace(count=r.count + t.count, deadline=min(r.deadline, t.deadline),
                               reasons=_with(r.reasons, t.reason))
    out = list(lines.values())
    for gate, note in notes:
        i = next((i for i, r in enumerate(out) if r.gate.key == gate), None)
        if i is not None and note:
            out[i] = out[i]._replace(reasons=_with(out[i].reasons, note))
    return out


def _with(reasons, reason):
    return reasons if reason in reasons else reasons + (reason,)


# ---------------------------------------------------------------- text

SEE_TEXT = "Defense plan: see Objectives (button by the minimap)"
TRUCE_CLOCK = "Truce ends:"
TRUCE_NOW = "Truce over"


def deadline_text(s):
    return "by truce end" if s <= 0 else f"truce + {s // 60}:{s % 60:02d}"


def head_text(plan, difficulty):
    return f"Defense plan ({plan.enemy}, {difficulty})"


def window_lines(i, r):
    """Line i of the Objectives window: one string, or two when one would pass MAX_LINE. ValueError if even the two
    do not fit."""
    what = f"{i}. {r.gate.name}: {r.count} x {r.building.name}"
    why = f"{' + '.join(r.reasons)}, {deadline_text(r.deadline)}"
    one = f"{what} ({why})"
    if len(one) <= MAX_LINE:
        return [one]
    two = [what, f"   ({why})"]
    for line in two:
        if len(line) > MAX_LINE:
            raise ValueError(f"line passes {MAX_LINE} characters: {line!r}")
    return two


def left_text(r):
    return f"{r.gate.name}, {r.building.name} left:"


def done_text(r):
    return f"Done: {r.gate.name}, {r.count} x {r.building.name}"


def clock_text(a):
    return f"{a.kind} attack in:"


def now_text(a, plan):
    gate = next(g for g in plan.gates if g.key == a.gate)
    return f"{a.kind} attack now: {gate.name}"


# ---------------------------------------------------------------- checks

def check_plan(plan, generals=None):
    """Problems with a plan, an empty list if it is fine. The plan itself is checked first; only a sound plan is then
    resolved for every general (default: all of defense_generals.GENERALS) and its lines checked."""
    problems = _check_data(plan)
    if problems:
        return problems
    for general in defense_generals.GENERALS if generals is None else generals:
        problems += [f"{general.key}: {p}" for p in _check_general(plan, general)]
    return problems


def _check_data(plan):
    problems = []
    gates = {g.key for g in plan.gates}
    for n, t in enumerate(plan.tasks, 1):
        if t.gate not in gates:
            problems.append(f"task {n}: unknown gate {t.gate!r}")
        if t.role not in defense_generals.ROLES:
            problems.append(f"task {n}: unknown role {t.role!r}")
        if not 1 <= t.count <= 4:
            problems.append(f"task {n}: count {t.count} is not 1 to 4")
        if n > 1 and t.deadline < plan.tasks[n - 2].deadline:
            problems.append(f"task {n}: deadline {t.deadline} is before the task above it")
        problems += [f"task {n}: not ASCII: {s!r}" for s in (t.reason, t.fallback) if not s.isascii()]
    for n, a in enumerate(plan.attacks, 1):
        if a.gate not in gates:
            problems.append(f"attack {n}: unknown gate {a.gate!r}")
        if n > 1 and a.after < plan.attacks[n - 2].after:
            problems.append(f"attack {n}: time {a.after} is before the attack above it")
    if problems:
        return problems  # the texts below need known gates
    texts = [head_text(plan, max(DIFFICULTIES, key=len))]
    for a in plan.attacks:
        texts += [clock_text(a), now_text(a, plan)]
    return _bad_lines(texts)


def _check_general(plan, general):
    resolved = resolve(plan, general)
    problems = [f"{g.name} has no task" for g in plan.gates if all(r.gate.key != g.key for r in resolved)]
    seen = set()
    for i, r in enumerate(resolved, 1):
        at = (r.gate.name, r.building.name)
        if at in seen:
            problems.append(f"{r.gate.name} lists {r.building.name} twice")
        seen.add(at)
        try:
            texts = window_lines(i, r)
        except ValueError as e:
            problems.append(str(e))
            texts = []
        problems += _bad_lines(texts + [left_text(r), done_text(r)])
    return problems


def _bad_lines(texts):
    problems = []
    for s in texts:
        if not s.isascii():
            problems.append(f"line is not ASCII: {s!r}")
        if len(s) > MAX_LINE:
            problems.append(f"line passes {MAX_LINE} characters: {s!r}")
    return problems
