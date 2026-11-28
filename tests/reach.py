"""When scripts can run in a patched map: a conservative timeline (earliest second each script can run)."""
from tests.test_mapwrite import values
from tools import mapfile

TIMER_SETTERS = {"SET_MILLISECOND_TIMER", "SET_RANDOM_MSEC_TIMER", "SET_TIMER", "SET_RANDOM_TIMER", "RESTART_TIMER"}
# Actions that only show or hide a timer on screen (ScriptActions::doDisplayCountdownTimer / doHideCountdownTimer)
DISPLAY_ONLY = {"DISPLAY_COUNTDOWN_TIMER", "HIDE_COUNTDOWN_TIMER"}
COUNTER = 4  # param type of a counter/timer name
ANY = "any"  # a counter that a script can raise or lower to any value
INF = float("inf")
END = "PRIV Truce End"
# Actions that fire a power or superweapon; command buttons can fire one at a waypoint, a path, the nearest object
# of a type, or a named object.
FIRE = ("FIRE_SPECIAL_POWER", "_ABILITY_AT_WAYPOINT", "_USING_WAYPOINT_PATH", "_ON_NEAREST_OBJECTTYPE",
        "_ABILITY_ON_NAMED")
# Comparison codes of a COUNTER clause: <, <=, ==, >=, >, !=
_CMP = {0: lambda a, b: a < b, 1: lambda a, b: a <= b, 2: lambda a, b: a == b, 3: lambda a, b: a >= b,
        4: lambda a, b: a > b, 5: lambda a, b: a != b}
TRUCE_SECONDS = 1200


def _counter_name(a):
    return next((p.str_value for p in a.params if p.ptype == COUNTER), None)


def _timer_seconds(a):
    """Shortest time from this action until its timer can expire: the seconds of a millisecond/random timer, the
    frames of a frame timer; any other timer action (restart, stop, add, subtract, ...) counts as 0."""
    reals = [p.real_value for p in a.params if p.ptype == 1]
    if a.name in ("SET_MILLISECOND_TIMER", "SET_RANDOM_MSEC_TIMER") and reals:
        return min(reals)
    ints = [p.int_value for p in a.params if p.ptype == 0]
    if a.name in ("SET_TIMER", "SET_RANDOM_TIMER") and ints:
        return min(ints) / 30.0
    return 0.0


def _lower(d, key, t):
    if t < d.get(key, INF):
        d[key] = t
        return True
    return False


class _Timeline:
    """Earliest second each timer can expire, each flag can turn true, and each counter can hold each value."""

    def __init__(self):
        self.timers, self.flags, self.counters = {}, {}, {}

    def condition(self, c):
        """Earliest second the condition can hold. Timers, true flags and counters start unset, false and 0, and
        only scripts change them; every other condition may hold at any time."""
        v = values(c)
        if c.name == "TIMER_EXPIRED":
            return self.timers.get(v[0], INF)
        if c.name == "FLAG" and len(v) > 1 and v[1]:
            return self.flags.get(v[0], INF)
        if c.name == "COUNTER" and len(v) > 2 and v[1] in _CMP:
            seen = self.counters.get(v[0], {0: 0.0})
            if isinstance(seen, tuple):
                return seen[1]
            return min((t for x, t in seen.items() if _CMP[v[1]](x, v[2])), default=INF)
        return 0.0

    def act(self, a, t):
        """Record what the action can do at second t; return True if that changes anything."""
        v, name = values(a), _counter_name(a)
        changed = False
        if name and "TIMER" in a.name and a.name not in DISPLAY_ONLY:
            changed |= _lower(self.timers, name, t + _timer_seconds(a))
        if name and (a.name in ("INCREMENT_COUNTER", "DECREMENT_COUNTER") or a.name in TIMER_SETTERS):
            cur = self.counters.get(name)
            if not isinstance(cur, tuple) or t < cur[1]:
                self.counters[name] = (ANY, t)
                changed = True
        elif name and a.name == "SET_COUNTER":
            value = next((p.int_value for p in a.params if p.ptype != COUNTER), None)
            seen = self.counters.setdefault(name, {0: 0.0})
            if not isinstance(seen, tuple):
                changed |= _lower(seen, value, t)
        if a.name == "SET_FLAG" and len(v) > 1 and v[1]:
            changed |= _lower(self.flags, v[0], t)
        return changed


def _targets(a):
    """Scripts this action switches on or calls: ENABLE_SCRIPT, CALL_SUBROUTINE, sequential scripts."""
    v = values(a)
    if a.name in ("ENABLE_SCRIPT", "CALL_SUBROUTINE") and v:
        return [v[0]]
    if "SEQUENTIAL" in a.name and len(v) > 1:
        return [v[1]]
    return []


def script_times(buf):
    """(scripts, {index: earliest second}) for every script that can run. A script can run once it is switched on
    (at the start if active, else when a script that can run switches it on or calls it) and its conditions can
    hold; its ELSE actions run whenever it is evaluated. Waits add up along a chain: a timer set at second t for L
    seconds expires at t + L at the earliest. Script evaluation delays, DISABLE_SCRIPT, the group-inactive flag and
    team OnCreate scripts are not modelled, which can only make times earlier."""
    scripts = mapfile.iter_scripts(buf)
    by = {}
    for i, s in enumerate(scripts):
        by.setdefault(s.name, []).append(i)
    live = {i: 0.0 for i, s in enumerate(scripts) if s.active and not s.subroutine}
    times, state = {}, _Timeline()
    changed = True
    while changed:
        changed = False
        for i, start in list(live.items()):
            s = scripts[i]
            when = min((max((state.condition(c) for c in clause), default=0.0) for clause in s.conditions),
                       default=0.0)
            steps = [(s.else_actions, start)]
            if when < INF:
                changed |= _lower(times, i, max(start, when))
                steps.append((s.actions, times[i]))
            for actions, t in steps:
                for a in actions:
                    changed |= state.act(a, t)
                    for name in _targets(a):
                        for j in by.get(name, []):
                            changed |= _lower(live, j, t)
    return scripts, times


def early_scripts(buf):
    """Scripts whose actions can run before 'PRIV Truce End' (second TRUCE_SECONDS)."""
    scripts, times = script_times(buf)
    return [scripts[i] for i in sorted(times) if times[i] < TRUCE_SECONDS and scripts[i].name != END]


def early_fire(buf):
    """(side, script, action) for every power-firing action that can run before the truce ends."""
    out = []
    for s in early_scripts(buf):
        for a in s.actions + s.else_actions:
            if any(k in a.name for k in FIRE):
                out.append((s.side, s.name, a.name))
    return out


def charged_shots(s, button_powers):
    """(action name, power) for each shot in script s that only goes off once the power is charged: the skirmish
    'fire at most cost' action, a command button that fires a power ({button: power}), or a named fire in a script
    that checks the power is ready. A named fire without that check ignores the charge."""
    ready = {values(c)[1] for clause in s.conditions for c in clause if c.name == "SKIRMISH_SPECIAL_POWER_READY"}
    for a in s.actions + s.else_actions:
        v = values(a)
        if a.name == "SKIRMISH_FIRE_SPECIAL_POWER_AT_MOST_COST":
            yield a.name, v[1]
        elif "COMMANDBUTTON" in a.name and any(k in a.name for k in FIRE):
            power = next((button_powers[x] for x in v if isinstance(x, str) and x in button_powers), None)
            if power:
                yield a.name, power
        elif a.name.startswith("NAMED_FIRE_SPECIAL_POWER") and v[1] in ready:
            yield a.name, v[1]
