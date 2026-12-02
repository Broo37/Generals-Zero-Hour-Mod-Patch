"""A frame-by-frame model of the engine running a map's `PRIV DP` scripts (Defense Checklist tests).

It follows ScriptEngine::update: side by side, each ScriptList's loose scripts in file order, then its active,
non-subroutine groups' scripts in file order. A script runs only if it is active, not a subroutine and flagged for
the difficulty. A script with a delay is evaluated once every delay * 30 frames (no random first offset). A once-only
script switches itself off when its conditions hold. Timers count down one per frame; TIMER_EXPIRED needs a started
timer below 1. Only the conditions and actions the Defense Checklist writes are modelled: any other name raises, so
the generator cannot drift from what this checks.
"""
from tools import defense_data, mapfile

PREFIX = "PRIV DP"
FPS = 30
COMPARE = {0: lambda a, b: a < b, 1: lambda a, b: a <= b, 2: lambda a, b: a == b, 3: lambda a, b: a >= b,
           4: lambda a, b: a > b, 5: lambda a, b: a != b}


def _values(a):
    out = []
    for p in a.params:
        if p.coord is not None:
            out.append(p.coord)
        elif p.str_value:
            out.append(p.str_value)
        else:
            out.append(p.real_value if p.ptype in (1, 17) else p.int_value)
    return out


class _Script:
    def __init__(self, s, level):
        self.name, self.active, self.oneshot, self.delay = s.name, bool(s.active), bool(s.oneshot), s.delay
        self.runs = bool(s.difficulties[level]) and not s.subroutine
        self.conditions = [[(c.name, _values(c)) for c in clause] for clause in s.conditions]
        self.actions = [(a.name, _values(a)) for a in s.actions]
        if s.else_actions:
            raise NotImplementedError(f"{s.name}: ELSE actions are not modelled")
        self.next_eval = 0


class Sim:
    def __init__(self, buf, difficulty, owned, counts):
        """owned(template) -> how many the player owns; counts(type or list name, area) -> how many of the player's
        objects of that type (or in that list) stand in the area."""
        level = defense_data.DIFFICULTIES.index(difficulty)
        self.owned, self.counts = owned, counts
        self.lists = []  # per ScriptList: (loose scripts, [group names])
        self.scripts, self.groups = {}, {}  # name -> _Script; group name -> {"active", "scripts"}
        sides = {}
        for s in mapfile.iter_scripts(buf):
            loose, groups = sides.setdefault(s.side, ([], []))
            if s.group:
                if not s.group.startswith(PREFIX):
                    continue
                if s.group not in self.groups:
                    self.groups[s.group] = {"active": bool(s.group_active) and not s.group_subroutine,
                                            "scripts": [], "subroutine": bool(s.group_subroutine)}
                    groups.append(s.group)
                target = self.groups[s.group]["scripts"]
            elif s.name.startswith(PREFIX):
                target = loose
            else:
                continue
            if s.name in self.scripts:
                raise ValueError(f"duplicate script {s.name!r}")
            self.scripts[s.name] = _Script(s, level)
            target.append(self.scripts[s.name])
        self.lists = list(sides.values())
        self.frame_no = 0
        self.counters, self.timers = {}, {}
        self.screen, self.window, self.screens = None, [], []  # screens: (frame, label) each time the caption changes
        self._corner, self.objects, self.object_lists = {}, {}, {}
        self.ran = []  # (frame, script name) of every script whose actions ran

    # ---------------------------------------------------------------- state

    @property
    def corner(self):
        """Displayed counter/timer names -> labels, in the engine's drawing order (byte order of the name)."""
        return dict(sorted(self._corner.items(), key=lambda kv: kv[0].encode("latin-1")))

    def set_timer(self, name, seconds):
        self.timers[name] = int(round(seconds * FPS))

    def load(self, keep_objectives=False):
        """A saved game loaded: everything is kept, and the Objectives list too if the game saves it (EA's
        GameClient::xfer may; unconfirmed for Chaos), else it is empty."""
        if not keep_objectives:
            self.window = []

    # ---------------------------------------------------------------- running

    def run(self, seconds):
        for _ in range(int(round(seconds * FPS))):
            self.frame()

    def frame(self):
        self.frame_no += 1
        for loose, groups in self.lists:
            for s in loose:
                self._execute(s)
            for g in groups:
                group = self.groups[g]
                if group["active"] and not group["subroutine"]:
                    for s in group["scripts"]:
                        self._execute(s)
        for name in self.timers:
            self.timers[name] = max(self.timers[name] - 1, 0)
        if self.screen is not None and (not self.screens or self.screens[-1][1] != self.screen):
            self.screens.append((self.frame_no, self.screen))

    def _execute(self, s):
        if not s.active or not s.runs:
            return
        if s.delay > 0:
            if self.frame_no < s.next_eval:
                return
            s.next_eval = self.frame_no + s.delay * FPS
        if not any(all(self._condition(n, v) for n, v in clause) for clause in s.conditions):
            return
        if s.oneshot:
            s.active = False
        self.ran.append((self.frame_no, s.name))
        for n, v in s.actions:
            self._action(n, v)

    def _condition(self, name, v):
        if name == "CONDITION_TRUE":
            return True
        if name == "COUNTER":
            return COMPARE[v[1]](self.counters.get(v[0], 0), v[2])
        if name == "TIMER_EXPIRED":
            return v[0] in self.timers and self.timers[v[0]] < 1
        if name == "PLAYER_HAS_OBJECT_COMPARISON":
            return COMPARE[v[1]](self.owned(v[3]), v[2])
        if name == "PLAYER_HAS_COMPARISON_UNIT_TYPE_IN_TRIGGER_AREA":
            return COMPARE[v[1]](self.counts(v[3], v[4]), v[2])
        raise NotImplementedError(f"condition {name} is not modelled")

    def _action(self, name, v):
        if name == "SET_COUNTER":
            self.counters[v[0]] = v[1]
        elif name == "INCREMENT_COUNTER":
            self.counters[v[1]] = self.counters.get(v[1], 0) + v[0]
        elif name == "DECREMENT_COUNTER":
            self.counters[v[1]] = self.counters.get(v[1], 0) - v[0]
        elif name == "SET_MILLISECOND_TIMER":
            self.set_timer(v[0], v[1])
        elif name in ("DISPLAY_COUNTER", "DISPLAY_COUNTDOWN_TIMER"):
            self._corner[v[0]] = v[1]
        elif name in ("HIDE_COUNTER", "HIDE_COUNTDOWN_TIMER"):
            self._corner.pop(v[0], None)
        elif name == "SHOW_MILITARY_CAPTION":
            self.screen = v[0]
            if v[0] not in self.window:
                self.window.append(v[0])
        elif name in ("ENABLE_SCRIPT", "DISABLE_SCRIPT"):
            on = name == "ENABLE_SCRIPT"
            if v[0] in self.scripts:
                self.scripts[v[0]].active = on
            elif v[0] in self.groups:
                self.groups[v[0]]["active"] = on
            else:
                raise KeyError(f"{name}: no script or group {v[0]!r}")
        elif name == "UNIT_SPAWN_NAMED_LOCATION_ORIENTATION":
            self.objects[v[0]] = (v[1], v[3])
        elif name == "NAMED_DELETE":
            self.objects.pop(v[0], None)
        elif name == "OBJECTLIST_ADDOBJECTTYPE":
            self.object_lists.setdefault(v[0], []).append(v[1])
        else:
            raise NotImplementedError(f"action {name} is not modelled")
