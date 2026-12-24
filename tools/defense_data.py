"""Defense Checklist: the plan per mission and difficulty, its task list for one general, and the lines the game shows.

A plan names roles, not buildings; resolve() turns them into one general's buildings (defense_generals).
"""
import collections

from tools import defense_generals

DIFFICULTIES = ("Easy", "Normal", "Hard")
FLAGS = {"Easy": (1, 0, 0), "Normal": (0, 1, 0), "Hard": (0, 0, 1)}  # a script's difficulty flags
MAX_LINE = 60  # every window line, corner label and caption

# name: as shown ("North gate"); centre (x, y) and radius in world units (the green ring's size is
# markers.ring_diameter(radius)); area: an existing map area, or None for a new 16-corner area "PRIV DP <name>" whose
# flat sides lie at half that ring size from the centre, so the whole ring counts. The build refuses two such areas
# that overlap.
Gate = collections.namedtuple("Gate", "key name centre radius area", defaults=(None,))
# gate: a Gate key; count 1..4; deadline: seconds after the truce (0 or less: before it ends); reason: short
# ("tanks"); fallback: the note for the gate when the general has no building for the role ("hunt Nurgle").
Task = collections.namedtuple("Task", "gate role count deadline reason fallback", defaults=("",))
# kind "Air" / "Tank" / "Infantry"; after: seconds after the truce; gate: a Gate key, or None when the attack's road is
# picked at random (the "attack now" caption then names no gate).
Attack = collections.namedtuple("Attack", "kind gate after")
Plan = collections.namedtuple("Plan", "enemy gates tasks attacks")
# One line of a general's task list: gate is the Gate itself.
Resolved = collections.namedtuple("Resolved", "gate building count deadline reasons")

PLANS: dict[str, dict[str, Plan]] = {}  # map path -> difficulty -> Plan

# ---------------------------------------------------------------- Dr. Thrax (GC_ChemGeneral)
# Gates and attack order from the user (2026-12-02): north first, then north-west, then east; Hand of Nurgle the
# hardest in the north, the Kirov (GLA Airship) in the north-west, an easy army in the east. Spots from the ground:
# - N: where the shortest ground route from all of Thrax's rally points and war factories (his hunters) enters
#   PlayerOuterPerimeter, about (775, 795); also the end of his middle 'Backdoor' path (W86 at (730, 1395)).
# - NW: his west 'Backdoor' path (W71..W79, ends at (366, 1457)) and his 'AcidTruckAttackPath' down the west edge
#   enter at (365, 895) and (55, 995), 325 apart: one gate between them.
# - E: the road over the bridge (KandaharBridge pair (1529, 269)-(1836, 457)), where his 'Center' and 'Flank' paths
#   and Team Rally 5 come in, enters at about (975, 345); the centre sits 200 out along it so no two rings overlap.
# Times: his wave clock is 'GC - EscalationTimer' (SkirmishGLA, held to the truce end), +1 every 12 s. First arrival =
# trigger + build + drive (Chaos BuildTime and Locomotor Speed, the team's fastest unit); deadline = first arrival
# - 60 s, rounded down to 30 s. Waves use their escalation-only branch (the base-value branches can fire sooner).
# 'Hand of Nurgles', 'GLA Maus Team' and 'Bombers' come at the truce end once the player owns a Tech Center (their
# condition '_SUB - Mega Buggy' also needs Thrax's Scud Storm, which he builds during the truce). The Kirov ('GLA
# Airship01') comes only once the player owns a superweapon: 60 s build + 1835 / 10 flight. Attacks: one per wave,
# the wave's first arrival on its clock.
# Gate centres sit off the raw crossings: the North and East crossings (775, 795) and (975, 345) are 492 apart, so
# 300-radius rings centred on them would overlap and one building would count for two gates. The centres moved out
# along each route; each crossing stays inside its ring.
_CHEM_GATES = (Gate("N", "North gate", (800, 820), 300),
               Gate("NW", "North-west gate", (210, 945), 300),
               Gate("E", "East gate", (1170, 290), 300))
_CHEM = "Dr. Thrax"
PLANS["maps\\GC_ChemGeneral\\GC_ChemGeneral.map"] = {
    "Easy": Plan(_CHEM, _CHEM_GATES, (
        Task("N", "anti_missile", 1, 0, "Nurgle", "hunt Nurgle"),  # Hand of Nurgles: 18 s + 1950 / 30 = 1:23
        Task("N", "anti_air", 1, 0, "bombers"),  # Bombers: 40 s + 1899 / 90 = 1:01
        Task("N", "anti_tank", 1, 0, "tanks"),  # GLA Maus Team: its quads, 2160 / 40 = 0:54
        Task("NW", "anti_air", 2, 180, "Kirov if you own a superweapon"),  # GLA Airship01: 60 + 184 = 4:04
        # No Easy team is routed east; the task stays because the user named the East gate. 12:30 is a fallback
        # deadline: the first Easy army's arrival (_FIRST_WAVE_E, escalation 60, 13:31 at the NW gate) minus 60 s,
        # rounded down to 30 s.
        Task("E", "anti_tank", 1, 750, "tanks"),
    ), (
        Attack("Tank", "NW", 810),  # _FIRST_WAVE_E: GC GLA Toxin Trucks E W1 (west Backdoor) 13:31
        Attack("Tank", "NW", 1520),  # _SECOND_WAVE_E (escalation 120): GC GLA Toxin & scorp E W2 25:22
        Attack("Tank", "N", 2210),  # _THIRD_WAVE_E (escalation 180): GC GLA Quads E W3 (middle Backdoor) 36:53
    )),
    "Normal": Plan(_CHEM, _CHEM_GATES, (
        Task("N", "anti_missile", 2, 0, "Nurgle", "hunt Nurgle"),
        Task("N", "anti_air", 2, 0, "bombers"),
        Task("N", "anti_tank", 2, 0, "tanks"),
        Task("NW", "anti_air", 3, 180, "Kirov if you own a superweapon"),
        Task("N", "anti_infantry", 2, 240, "infantry"),  # GC GLA Rebels N (_FIRST_WAVE_N, escalation 18) 5:04
        # Clock branch. A big base (35000 in PlayerArea) can release wave 3 (and its East teams) at the truce end;
        # the clock branch stands because the user's experience is that East attacks come last.
        Task("E", "anti_tank", 1, 360, "tanks"),  # GC GLA Toxin Trucks N W2 - 1 ('Center', escalation 30) 7:20
        Task("N", "detector", 1, 870, "stealth"),  # GLA D2H JKell - N (Jarmen Kell, _FORTH_WAVE_N) 15:38
    ), (
        Attack("Tank", "N", 260),  # _FIRST_WAVE_N: GC GLA Toxin Trucks N W1 - 2 4:24
        Attack("Tank", "N", 380),  # _SECOND_WAVE_N (escalation 30): GC GLA Toxin Trucks N W2 - 2 6:26
        Attack("Tank", "N", 590),  # _THIRD_WAVE_N (escalation 48): GC GLA Toxin Trucks N W3 - 4 9:56
        Attack("Tank", "E", 890),  # _FORTH_WAVE_N (escalation 72): GC GLA Bomb Trucks N W4 - 5 14:55
    )),
    "Hard": Plan(_CHEM, _CHEM_GATES, (
        Task("N", "anti_missile", 3, 0, "Nurgle", "hunt Nurgle"),
        Task("N", "anti_air", 3, 0, "bombers"),  # and Biplanes (_FORTH_WAVE_H) 8:57
        Task("N", "anti_tank", 3, 0, "tanks"),
        # Clock branch for both East tasks. A big base (10000 / 20000 / 30000 in PlayerArea) can release waves 1-3
        # at the truce end; the clock branch stands because the user's experience is that East attacks come last.
        Task("E", "anti_tank", 2, 30, "tanks"),  # GC GLA Toxin Trucks H W1 - 2 ('Center', escalation 6) 1:49
        Task("NW", "anti_air", 4, 180, "Kirov if you own a superweapon"),
        Task("N", "anti_infantry", 3, 210, "infantry"),  # GC Tunnel Defender N (_SECOND_WAVE_H, escalation 18) 4:47
        Task("E", "anti_infantry", 2, 210, "infantry"),  # GC GLA Rebels H2 ('Flank' from Team Rally 5) 4:56
        Task("N", "detector", 1, 660, "stealth"),  # GLA D2H JKell - H (Jarmen Kell, _FIFTH_WAVE_H) 12:02
    ), (
        Attack("Tank", "E", 100),  # _FIRST_WAVE_H (escalation 6): GC GLA Toxin Trucks H W1 - 2 1:49
        Attack("Tank", "NW", 250),  # _SECOND_WAVE_H (escalation 18): GC GLA Toxin Trucks H W2 - 1 4:19
        Attack("Tank", "E", 390),  # _THIRD_WAVE_H (escalation 30): GC GLA Bomb Trucks H W3 - 5 6:31
        Attack("Air", "N", 530),  # _FORTH_WAVE_H (escalation 42): Biplanes 8:57
        Attack("Tank", "E", 690),  # _FIFTH_WAVE_H (escalation 54): GC GLA Buggies H W5 - 2 11:31
    )),
}


# ---------------------------------------------------------------- General Tao (GC_NukeGeneral)
# The user picked this map for Phase 2 (2026-12-25) and agreed to the two gates from the map reading; they gave no
# attack directions of their own. The player's base is the south-west corner (Player_1_Start (807, 820)).
# - Every attack team's OnCreate script runs 'SEQ-SUB-Basic Attack': follow the waypoint path 'Center', then hunt.
#   'Center' forks at Waypoint 70 (1838, 2395) into five ends, and the engine takes a random link at a fork
#   (AIFollowWaypointPathState::getNextWaypoint, GameLogicRandomValue), so no attack has a gate of its own:
#   Waypoint 54 (759, 1367) and 76 (845, 1226) north of the base's north-east corner, Waypoint 57 (980, 984),
#   73 (1031, 757) and 61 (1108, 685) east of it (the corner of 'The Player's OuterPerimeter' is (834, 1094)).
# - Two gates on either side of that corner, 449 apart; radius 200 so the two counting areas do not overlap.
# Times: 'Build Delay Timer' (held to the truce end) starts the teams' build conditions: 180 s 'Attack_Basic
# Infantry'; 300 s 'Attack_Basic Tank' and 'Attack_Strong Infantry'; 600 s, Normal and Hard only, the air teams
# (Kirov, MiG Bombers), 'Attack_Strong Tank (Prop)' (Overlord, ECM, Inferno) and the Nuke Cannon siege teams; 720 s,
# Hard only, 'Attack_Strong Tank (Gatt)' (Devastators), the Helix team, more siege teams and the stealthed 'Random
# Convoy Truck'. First arrival (an estimate) = timer + the team's build time + about 3000 of road at its fastest
# unit's speed (Red Guard 25, Battlemaster 45, MiG Bomber 150, ECM Tank 40, Nuke Cannon 20, Helix 75); deadline =
# first arrival - 60 s, rounded down to 30 s. Nuke Cannons (range 450) and Heavy Artillery outrange base defenses:
# they get a clock line of their own ("Nuke Cannon attack in:") and no task. His six neutron missile silos are the
# strike warnings' business.
_NUKE_GATES = (Gate("N", "North gate", (790, 1180), 200),
               Gate("E", "East gate", (1030, 800), 200))
_NUKE = "General Tao"


def _nuke_plan(n, normal, hard):
    tasks = [Task(g, "anti_infantry", n, 240, "infantry") for g in ("N", "E")]  # 180 + 15 + 120 = 5:15
    tasks += [Task(g, "anti_tank", n, 330, "tanks") for g in ("N", "E")]  # 300 + 25 + 67 = 6:32
    attacks = [Attack("Infantry", None, 315), Attack("Tank", None, 390)]
    if normal:
        tasks += [Task(g, "anti_air", n, 570, "air") for g in ("N", "E")]  # MiG Bombers 600 + 20 + 20 = 10:40
        tasks += [Task(g, "anti_tank", 1, 630, "Overlords") for g in ("N", "E")]  # 600 + 30 + 75 = 11:45
        attacks += [Attack("Air", None, 640), Attack("Tank", None, 705),
                    Attack("Nuke Cannon", None, 770)]  # 600 + 20 + 150 = 12:50
    if hard:
        tasks += [Task(g, "detector", 1, 720, "stealth trucks") for g in ("N", "E")]  # Convoy Truck 720 + 35 + 75
        attacks += [Attack("Air", None, 780), Attack("Tank", None, 825)]  # Helix; Devastators
    return Plan(_NUKE, _NUKE_GATES, tuple(tasks), tuple(attacks))


PLANS["maps\\GC_NukeGeneral\\GC_NukeGeneral.map"] = {
    "Easy": _nuke_plan(1, False, False), "Normal": _nuke_plan(2, True, False), "Hard": _nuke_plan(3, True, True)}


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
    if a.gate is None:
        return f"{a.kind} attack now"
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
        if a.gate is not None and a.gate not in gates:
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
