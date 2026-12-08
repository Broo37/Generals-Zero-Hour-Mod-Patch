"""Scout Report, part 5: why a mission is hard and what its second version changes, read from the mission script and
its map.ini (udr's China Chaos Artillery campaign, docs/superpowers/specs/2026-12-05-scout-report-china-artillery-
design.md). why_hard lists what the map gives the enemy (money, sciences, upgrades, units born veteran), the AI teams it
builds and what makes it build them, and the revenge scripts; version_diff compares a version map with the main map.
Every line names the scripts it comes from. Read only.

Engine facts used (TheSuperHackers/GeneralsGameCode): an AI team's production condition script that is not flagged
for the AI's difficulty, or is missing, counts as always false; its on/off switch is not checked; its delay makes it
checked every N seconds (Team.cpp TeamPrototype::evaluateProductionCondition).
"""
import collections
import re

from tools import cameo_names as cn
from tools import scout_report as sr

MONEY_ACTIONS = ("PLAYER_GIVE_MONEY", "PLAYER_SET_MONEY")
POWER_AT_SPOT = {"NAMED_USE_COMMANDBUTTON_ABILITY_AT_WAYPOINT": (0, 1, 2),     # (who, power, waypoint) param index
                 "NAMED_FIRE_SPECIAL_POWER_AT_WAYPOINT": (0, 1, 2),
                 "TEAM_USE_COMMANDBUTTON_ABILITY_AT_WAYPOINT": (0, 1, 2)}
POWER_AT_YOU = ("SKIRMISH_FIRE_SPECIAL_POWER_AT_MOST_COST",)                  # (player, power): your costliest spot
REVENGE_CONDITIONS = ("NAMED_ATTACKED_BY_PLAYER", "NAMED_DESTROYED", "NAMED_DYING", "NAMED_TOTALLY_DEAD",
                      "UNIT_HEALTH")
TECH_LOCKS = ("TECHTREE_MODIFY_BUILDABILITY_OBJECT", "PLAYER_SCIENCE_AVAILABILITY",
              "COMMANDBAR_REMOVE_BUTTON_OBJECTTYPE", "PLAYER_SCIENCE_PURCHASE_POINTS")
UPGRADE_ACTIONS = ("NAMED_USE_COMMANDBUTTON_ABILITY", "TEAM_PARTIAL_USE_COMMANDBUTTON",
                   "TEAM_USE_COMMANDBUTTON_ABILITY", "AI_PLAYER_BUILD_UPGRADE")
# which parameter names the object or team a use-button action works on (ScriptActions.cpp: TEAM_PARTIAL_USE_
# COMMANDBUTTON is (percentage, team, button), the others (object or team, button))
BUTTON_WHO = {"NAMED_USE_COMMANDBUTTON_ABILITY": 0, "TEAM_USE_COMMANDBUTTON_ABILITY": 0,
              "TEAM_PARTIAL_USE_COMMANDBUTTON": 1}
CMP = {0: "fewer than", 1: "at most", 2: "exactly", 3: "at least", 4: "more than", 5: "not"}
FLIP = {0: 4, 1: 3, 2: 2, 3: 1, 4: 0, 5: 5}     # "a < b" read from b's side: "b > a"
LEVELS = {"VETERAN": "Veteran", "ELITE": "Elite", "HEROIC": "Heroic"}
NAMES_SHOWN = 6             # names listed before "and N more"
TEAM_GROUPS = 8             # AI production lines before "and N more"
REVENGE_ROWS = 6
DIFF_NAMES = 12             # script names listed per Versions line
NUMBER = r"(\d+(?:[,.]\d+)*)"   # a number in a check's text ("2", "$7,250")


# ---------------------------------------------------------------- names a player reads

class Names:
    """Readable names from Chaos (catalog.chaos), or the raw names when there is no Chaos (tests)."""

    def __init__(self, catalog):
        self.catalog = catalog
        self.chaos = getattr(catalog, "chaos", None)

    def obj(self, template):
        return self.catalog.get(template).name if self.catalog else template

    def _string(self, label):
        return cn._clean(self.chaos.strings.get((label or "").lower(), "")) if self.chaos and label else ""

    def science(self, science):
        """"Rank 10" for SCIENCE_Rank10 (no display name in Chaos), else Chaos's name ("Cash Bounty 3"), else the
        science without SCIENCE_ and split ("Marauder Tank")."""
        m = re.match(r"(?i)^SCIENCE_Rank(\d+)$", science)
        if m:
            return f"Rank {m.group(1)}"
        if self.chaos:
            name = self._string(cn._first(self.chaos.ini["Science"], science, "DisplayName"))
            if name:
                return name
        rest = re.sub(r"(?i)^SCIENCE_", "", science)
        return re.sub(r"(?<=[a-z])(?=[A-Z0-9])", " ", rest)

    def button(self, button):
        """A command button's name ("AP Bullets"), else the button without Command_ ("UpgradeGLAAPBullets")."""
        if self.chaos:
            b = self.chaos.ini["CommandButton"].get(button.lower())
            if b:
                name = self._string(dict(cn._fields(b["lines"])).get("TextLabel"))
                if name:
                    return name
        return re.sub(r"(?i)^Command_", "", button)

    def upgrade(self, upgrade):
        if self.chaos:
            name = self._string(cn._first(self.chaos.ini["Upgrade"], upgrade, "DisplayName"))
            if name:
                return name
        return re.sub(r"(?i)^Upgrade_", "", upgrade)

    def power(self, power):
        """A special power by the button that fires it ("Anthrax Bomb"), else its own name."""
        if self.chaos:
            for b in self.chaos.ini["CommandButton"].values():
                d = dict(cn._fields(b["lines"]))
                if (d.get("SpecialPower") or "").lower() == power.lower():
                    name = self._string(d.get("TextLabel"))
                    if name:
                        return name
        return power


def listed(names, n=NAMES_SHOWN):
    """"A, B, C and 4 more" of names in order, each once."""
    names = list(dict.fromkeys(names))
    if len(names) <= n:
        return ", ".join(names)
    return ", ".join(names[:n]) + f" and {len(names) - n} more"


def scripts_text(names):
    names = list(dict.fromkeys(names))
    return f"(script{'s' if len(names) > 1 else ''} {listed(names, DIFF_NAMES)})"


def money_text(n):
    return f"−${-n:,.0f}" if n < 0 else f"${n:,.0f}"


def number(p):
    return p.int_value if p.int_value else p.real_value


def when_text(flags):
    d = sr.difficulty_text(flags)
    return f"{d} only" if d else "every difficulty"


# ---------------------------------------------------------------- one condition in plain words

# a general's own kinds carry a prefix (Spec_, Tank_, Slth_); a check naming the plain kind ("GLACommandCenter") counts
# only the plain kind and its reskins (ThingTemplate::isEquivalentTo), and Chaos's Slth_ kinds are whole objects of
# their own, not reskins (checked 2026-12-08)
PLAIN_BASE = {"FactionGLAStealthGeneral": ("FactionGLA", "gla", "GLA", "Stealth General")}


def _player_buildable(mission, names):
    """{template lower} of what the player's faction can build in Chaos, cached on the mission; empty without Chaos."""
    got = getattr(mission, "_player_buildable", None)
    if got is None:
        got = set()
        if names.chaos:
            got = {t.lower() for t in sr._buildable(names.chaos, mission.player.faction)}
        try:
            mission._player_buildable = got
        except AttributeError:
            pass
    return got


def plain_kind_note(tpl, side, mission, names):
    """What a check naming tpl means for the player: China generals keep the old words (any plain China kind,
    whoever the check is about); a Stealth General check about the player naming a plain GLA kind the general
    cannot build counts only the plain ones the map places for the player."""
    faction = mission.player.faction
    if faction.startswith("FactionChina"):
        if faction != "FactionChina" and tpl.lower().startswith("china"):
            return ", the plain China kind, most likely never yours"
        return ""
    base = PLAIN_BASE.get(faction)
    if not base or side != mission.player.name or not tpl.lower().startswith(base[1]):
        return ""
    if tpl.lower() in _player_buildable(mission, names):
        return ""
    placed = sum(1 for t in mission.things if t.side == mission.player.name and t.template.lower() == tpl.lower())
    if placed:
        return (f", the plain {base[2]} kind: only the {placed} the map gives you count{'s' if placed == 1 else ''}, "
                f"not the ones your {base[3]} builds")
    return f", the plain {base[2]} kind: your {base[3]} never builds it, so this never counts yours"

def condition_text(c, mission, names):
    """One script condition in plain words ("you built a Nuclear Missile Launcher"); unknown ones by their name."""
    p = [x.str_value for x in c.params]
    v = [number(x) for x in c.params]
    human = mission.player.name

    def who(side):
        return "you" if side == human else side

    def has(side):
        return "you have" if side == human else f"{side} has"

    def obj(tpl, side=None):
        name = names.obj(tpl)
        if name != tpl:
            name += f" ({tpl})"
        return name + plain_kind_note(tpl, side, mission, names)

    n = c.name
    if n == "CONDITION_TRUE":
        return "always"
    if n == "CONDITION_FALSE":
        return "never"
    if n == "BUILT_BY_PLAYER" and len(p) >= 2:
        return f"{who(p[1])} built {obj(p[0], p[1])}"
    if n == "PLAYER_HAS_OBJECT_COMPARISON" and len(p) >= 4:
        return f"{has(p[0])} {CMP.get(v[1], '?')} {v[2]:g} {obj(p[3], p[0])}"
    if n == "TIMER_EXPIRED" and p:
        return f"the timer “{p[0]}” runs out"
    if n == "COUNTER" and len(p) >= 3:
        return f"the count “{p[0]}” is {CMP.get(v[1], '?')} {v[2]:g}"
    if n == "FLAG" and len(p) >= 2:
        return f"the script's mark “{p[0]}” is {'on' if v[1] else 'off'}"
    if n == "NAMED_DESTROYED" and p:
        return f"“{p[0]}” is destroyed"
    if n == "NAMED_NOT_DESTROYED" and p:
        return f"“{p[0]}” still stands"
    if n == "NAMED_ATTACKED_BY_PLAYER" and p:
        return f"{who(p[1]) if len(p) > 1 else 'you'} attack “{p[0]}”"
    if n == "NAMED_OWNED_BY_PLAYER" and len(p) >= 2:
        return f"you own “{p[0]}”" if p[1] == human else f"{p[1]} owns “{p[0]}”"
    if n == "SKIRMISH_SPECIAL_POWER_READY" and len(p) >= 2:
        return f"{p[0]}'s {names.power(p[1])} is ready"
    if n == "TEAM_DESTROYED" and p:
        return f"team “{p[0]}” is wiped out"
    if n in ("TEAM_ENTERED_AREA_PARTIALLY", "TEAM_INSIDE_AREA_PARTIALLY", "TEAM_ENTERED_AREA_ENTIRELY",
             "TEAM_INSIDE_AREA_ENTIRELY") and len(p) >= 2:
        return f"team “{p[0]}” is in the area “{p[1]}”"
    if n == "PLAYER_HAS_CREDITS" and len(p) >= 3:
        # the game compares "amount <op> the player's money" (ScriptConditions::evaluatePlayerHasCredits), so
        # "7250, less than" means the player holds more than $7,250
        return f"{has(p[2])} {CMP.get(FLIP.get(v[1]), '?')} {money_text(v[0])}"
    if n in ("PLAYER_ALL_DESTROYED", "PLAYER_ALL_BUILDFACILITIES_DESTROYED") and p:
        return f"{who(p[0])} lost {'everything' if n == 'PLAYER_ALL_DESTROYED' else 'every building that builds'}"
    args = ", ".join(f"“{s}”" for s in p if s)
    return n.lower().replace("_", " ") + (f" ({args})" if args else "")


def conditions_text(script, mission, names):
    """A script's checks: each OR-branch's conditions joined by "and", the branches by "; or "."""
    branches = [" and ".join(condition_text(c, mission, names) for c in ors) for ors in script.conditions]
    return "; or ".join(b for b in branches if b) or "always"


def built_by_you(script, mission):
    """Whether some branch of the script turns true when the player builds or owns something (BUILT_BY_PLAYER, or the
    player owning at least one of a kind)."""
    for ors in script.conditions:
        for c in ors:
            p = [x.str_value for x in c.params]
            if c.name == "BUILT_BY_PLAYER" and len(p) >= 2 and p[1] == mission.player.name:
                return True
            if c.name == "PLAYER_HAS_OBJECT_COMPARISON" and len(p) >= 4 and p[0] == mission.player.name:
                cmp, n = number(c.params[1]), number(c.params[2])
                if (cmp in (2, 3) and n >= 1) or cmp == 4:
                    return True
    return False


# ---------------------------------------------------------------- what the enemy gets

def _owner(a, mission):
    """The side an action works for: a named object's side, a team's owner, or a side name in the first parameter."""
    if not a.params:
        return ""
    v = a.params[0].str_value
    if a.name.startswith("NAMED_"):
        return next((t.side for t in mission.things if t.name == v), "")
    if a.name.startswith("TEAM_"):
        v = next((x.str_value for x in a.params if x.str_value), "")
        team = mission.teams.get(v)
        return team.owner if team else ""
    return v


TEAM_MAKERS = ("CREATE_REINFORCEMENT_TEAM", "BUILD_TEAM", "RECRUIT_TEAM", "CREATE_NAMED_ON_TEAM_AT_WAYPOINT",
               "CREATE_UNNAMED_ON_TEAM_AT_WAYPOINT", "TEAM_MERGE_INTO_TEAM")   # actions that put units on a team


def _switches(mission):
    """Who starts which script, cached: "enable" {name: [scripts that switch it on]}, "disable" {name: [scripts that
    switch it off]}, "call" {name: [scripts that call it]}, "seq" {name: [scripts that run it as a sequential
    script]}, "make" {team: [scripts that put units on it]}."""
    named = getattr(mission, "_switched", None)
    if named is None:
        names = {t.name for t in mission.scripts}
        teams = set(getattr(mission, "teams", {}) or {})
        named = {k: collections.defaultdict(list) for k in ("enable", "disable", "call", "seq", "make")}
        for t in mission.scripts:
            for a in t.actions + t.else_actions:
                p = [x.str_value for x in a.params]
                if p and a.name == "ENABLE_SCRIPT":
                    named["enable"][p[0]].append(t)
                elif p and a.name == "DISABLE_SCRIPT":
                    named["disable"][p[0]].append(t)
                elif p and a.name == "CALL_SUBROUTINE":
                    named["call"][p[0]].append(t)
                elif "EXECUTE_SEQUENTIAL_SCRIPT" in a.name:
                    for v in p:
                        if v in names:
                            named["seq"][v].append(t)
                elif a.name in TEAM_MAKERS:
                    for v in p[1:] if a.name == "TEAM_MERGE_INTO_TEAM" else p:
                        if v in teams:
                            named["make"][v].append(t)
        try:
            mission._switched = named
        except AttributeError:
            pass
    return named


def _always_true(s):
    """Whether some branch of the script's check is only CONDITION_TRUE (an empty branch is never true)."""
    return any(ors and all(c.name == "CONDITION_TRUE" for c in ors) for ors in s.conditions)


def reach(s, mission):
    """(Easy, Normal, Hard): the difficulties a script can run on: its own difficulties, where something starts it.
    What starts a script: being switched on at the start (or by a script that runs; the same for a switched-off
    group); for a subroutine, a script that calls it or a team callback (teamOnCreateScript, teamOnDestroyedScript,
    ...: wherever that team can exist: placed on the map = every difficulty, else where a script that creates,
    builds, recruits or merges into it runs, or where its AI production check runs), only while the subroutine's own
    switch is on (switched off, it also needs a script that switches it on: the engine's executeScript skips a script
    that is off, and a callback naming a script that is not a subroutine does nothing); a script that runs it as a
    sequential script; being a team's AI production check (the game checks it whatever its switch). A script that a
    start script switches off (one whose check is always true, with no delay, on from the start or switched on by
    another start script, such as an Easy-only setup group) is off from the first frame on those difficulties, before
    any team callback (the engine runs those after all scripts of a frame), unless something switches it on again.
    Worked out for the whole map at once and cached."""
    table = getattr(mission, "_reach", None)
    if table is None:
        named = _switches(mission)
        teams = list((getattr(mission, "teams", {}) or {}).values())
        placed = {t.team for t in getattr(mission, "things", ())}
        by_name = {}
        for t in mission.scripts:
            by_name.setdefault(t.name, t)
        callbacks = collections.defaultdict(list)
        production = set()
        for tm in teams:
            for _key, name in getattr(tm, "callbacks", ()) or ():
                callbacks[name].append(tm)
            if tm.production:
                production.add(tm.production)
        table = {id(t): (False, False, False) for t in mission.scripts}
        none, every = (False, False, False), (True, True, True)

        def own(t):
            return tuple(bool(x) for x in t.difficulties)

        def union(*parts):
            return tuple(any(p[i] for p in parts) for i in range(3)) if parts else none

        def runs(scripts):
            return union(*[table[id(x)] for x in scripts])

        def team_reach(tm):
            if tm.name in placed:
                return every
            parts = [runs(named["make"].get(tm.name, ()))]
            prod = by_name.get(tm.production) if tm.production else None
            if prod is not None:
                parts.append(own(prod))
            return union(*parts)

        def both(a, b):
            return tuple(x and y for x, y in zip(a, b))

        # start scripts and their difficulties, first (their own switch-offs among themselves are left alone)
        start = {}
        changed = True
        while changed:
            changed = False
            for t in mission.scripts:
                if t.subroutine or t.delay or not _always_true(t):
                    continue
                on = every if t.active else union(*[start.get(id(e), none) for e in named["enable"].get(t.name, ())])
                if t.group and not getattr(t, "group_active", 1):
                    on = both(on, union(*[start.get(id(e), none) for e in named["enable"].get(t.group, ())]))
                new = both(own(t), on)
                if any(new) and new != start.get(id(t)):
                    start[id(t)], changed = new, True

        def off_at_start(name):
            return union(*[start[id(e)] for e in named["disable"].get(name, ()) if id(e) in start])

        changed = True
        while changed:
            changed = False
            for t in mission.scripts:
                enabled = runs(named["enable"].get(t.name, ()))
                if t.active:
                    off = none if id(t) in start else off_at_start(t.name)
                    own_switch = union(tuple(not x for x in off), enabled)
                else:
                    own_switch = enabled
                if t.subroutine:
                    # a call or a team callback (ScriptEngine::callSubroutine / runScript) goes through
                    # executeScript, which skips a script whose own switch is off; neither runs a non-subroutine
                    called = union(runs(named["call"].get(t.name, ())),
                                   *[team_reach(tm) for tm in callbacks.get(t.name, ())])
                    switch = tuple(a and b for a, b in zip(called, own_switch))
                else:
                    switch = own_switch
                    if t.group and not getattr(t, "group_active", 1):
                        group = runs(named["enable"].get(t.group, ()))
                        switch = tuple(a and b for a, b in zip(switch, group))
                began = union(switch, runs(named["seq"].get(t.name, ())),
                              every if t.name in production else none)
                new = tuple(a and b for a, b in zip(own(t), began))
                if new != table[id(t)]:
                    table[id(t)], changed = new, True
        try:
            mission._reach = table
        except AttributeError:
            pass
    return table.get(id(s), (False, False, False))


def ever_runs(s, mission):
    """Whether a script can run at all, on some difficulty (see reach)."""
    return any(reach(s, mission))


def _repeat_text(s, mission=None):
    """How often a script's actions run, in plain words. The game switches a one-shot script off after it runs; a
    script that can run and switches it on again makes it run again."""
    always = all(c.name == "CONDITION_TRUE" for ors in s.conditions for c in ors)
    if s.subroutine:
        return "each time another script calls it"
    if s.oneshot:
        rearmed = mission is not None and any(ever_runs(t, mission)
                                              for t in _switches(mission)["enable"].get(s.name, ()))
        if s.active:
            return "once, then again each time another script switches it back on" if rearmed else "once"
        return "once each time another script switches it on"
    if always:
        return f"again every {s.delay} seconds" if s.delay else "over and over, non-stop"
    limit = _flag_limit(s, mission)
    if limit:
        n, flag, setters = limit
        times = "once" if n == 1 else f"{n} times"
        back = (f"only {setters[0]}, which runs once, turns it back on" if n == 1
                else f"only {listed(setters, DIFF_NAMES)}, each running once, turn it back on")
        return (f"at most {times} in all, shared by every script that needs the script's mark “{flag}”: each one "
                f"turns it off, and {back}")
    return "each time its check is true (it can repeat)"


def _sets_flag(a, flag=None, on=True):
    return (a.name == "SET_FLAG" and len(a.params) >= 2 and (flag is None or a.params[0].str_value == flag)
            and bool(a.params[1].int_value) == on)


def _flag_limit(s, mission):
    """(at most how many times, flag, [setter script]) when every branch of the script's check needs a flag on that
    the script itself turns off, and every script that can turn it back on is a one-shot one that nothing starts
    again (not switched on by a script that can run, not a subroutine, a sequential script or a team callback); else
    None. The game switches a one-shot script off after it runs, so the flag comes back on at most once per such
    script, and every script needing it shares those times."""
    if mission is None or not s.conditions:
        return None
    needed = None
    for ors in s.conditions:
        here = {c.params[0].str_value for c in ors
                if c.name == "FLAG" and len(c.params) >= 2 and c.params[1].int_value}
        needed = here if needed is None else needed & here
    offs = {a.params[0].str_value for a in s.actions + s.else_actions if _sets_flag(a, on=False)}
    named = _switches(mission)
    callbacks = {name for tm in (getattr(mission, "teams", {}) or {}).values()
                 for _k, name in getattr(tm, "callbacks", ()) or ()}
    for flag in sorted((needed or set()) & offs):
        setters = [t for t in mission.scripts if ever_runs(t, mission)
                   and any(_sets_flag(a, flag) for a in t.actions + t.else_actions)]
        if setters and all(t.oneshot and not t.subroutine and t.name not in callbacks and not named["seq"].get(t.name)
                           and not any(ever_runs(e, mission) for e in named["enable"].get(t.name, ()))
                           for t in setters):
            return len(setters), flag, [t.name for t in setters]
    return None


def money(mission):
    """[(script, side, verb, amount, difficulties, repeat text)] of every money action of the map."""
    out = []
    for s in mission.scripts:
        for a in s.actions + s.else_actions:
            if a.name in MONEY_ACTIONS and len(a.params) >= 2:
                out.append((s, a.params[0].str_value, "gets" if a.name == "PLAYER_GIVE_MONEY" else "is set to",
                            number(a.params[1]), reach(s, mission), _repeat_text(s, mission)))
    return out


def _plural(verb, n):
    return verb if n == 1 else {"gets": "get", "loses": "lose", "is set to": "are set to"}.get(verb, verb)


def money_lines(mission):
    live = [m for m in money(mission) if ever_runs(m[0], mission)]
    enemy = [m for m in live if m[1] in mission.enemies]
    yours = [m for m in live if m[1] == mission.player.name]
    out = []
    if enemy:
        by = collections.OrderedDict()
        for s, side, verb, amount, flags, rep in enemy:
            if verb == "gets" and amount < 0:
                verb, amount = "loses", -amount
            by.setdefault((s.name, verb, amount, tuple(flags), rep), []).append(side)
        parts = [f"{', '.join(sides)} {_plural(verb, len(sides))} {money_text(amount)} ({when_text(flags)}, {rep}; "
                 f"script {name})"
                 for (name, verb, amount, flags, rep), sides in by.items()]
        out.append("💰 **Enemy money:** " + "; ".join(parts[:NAMES_SHOWN])
                   + (f"; and {len(parts) - NAMES_SHOWN} more" if len(parts) > NAMES_SHOWN else "") + ".")
    if yours:
        parts = [f"{money_text(abs(amount)) + ' taken' if verb == 'gets' and amount < 0 else money_text(amount)}"
                 f"{(' given' if amount >= 0 else '') if verb == 'gets' else ' set'} on {when_text(flags)} "
                 f"(script {s.name})" for s, _side, verb, amount, flags, _rep in yours]
        out.append("💵 **Your money:** " + "; ".join(parts) + ".")
    return out


def granted(mission):
    """{(side, science): [script]} of every PLAYER_GRANT_SCIENCE to an enemy side."""
    out = collections.OrderedDict()
    for s in mission.scripts:
        if not ever_runs(s, mission):
            continue
        for a in s.actions + s.else_actions:
            if a.name == "PLAYER_GRANT_SCIENCE" and len(a.params) >= 2 and a.params[0].str_value in mission.enemies:
                out.setdefault((a.params[0].str_value, a.params[1].str_value), []).append(s)
    return out


def science_lines(mission, names):
    by = collections.OrderedDict()
    for (side, sci), scripts in granted(mission).items():
        s = scripts[0]
        by.setdefault((s.name, reach(s, mission)), collections.OrderedDict()).setdefault(sci, []).append(side)
    out = []
    for (script, flags), scis in by.items():
        sides = list(dict.fromkeys(side for ss in scis.values() for side in ss))
        out.append(f"🎓 **Sciences for {', '.join(sides)}:** {listed([names.science(s) for s in scis], 12)} "
                   f"({when_text(flags)}; script {script}).")
    return out


SET_LINE = re.compile(r"(?i)^\s*CommandSet(?:Alt)?\s*=\s*(\S+)")
BUTTON_LINE = re.compile(r"^\s*\d+\s*=\s*(\S+)")


def _set_names(template, chaos, ini_objects, depth=0):
    """Every command set an object can show: the CommandSet line and the CommandSetUpgrade sets (CommandSet,
    CommandSetAlt) of its map.ini block, else of its Chaos block (and the block it is a reskin of)."""
    if template.lower() in ini_objects and depth == 0:
        found = [m.group(1) for m in map(SET_LINE.match, ini_objects[template.lower()][1]) if m]
        if found:
            return found
    b = chaos.ini["Object"].get(template.lower()) if chaos else None
    if not b:
        return []
    found = [m.group(1) for m in map(SET_LINE.match, b["lines"]) if m]
    if b.get("parent") and depth < 5:
        found += _set_names(b["parent"], chaos, ini_objects, depth + 1)
    return found


def _set_buttons(name, chaos, ini_sets):
    """The buttons of a command set: the map.ini's block of that name, else Chaos's."""
    if name.lower() in ini_sets:
        lines = ini_sets[name.lower()][1]
    else:
        b = chaos.ini["CommandSet"].get(name.lower()) if chaos else None
        lines = b["lines"] if b else []
    return {m.group(1).lower() for m in map(BUTTON_LINE.match, lines) if m}


def button_lands(a, button, mission, ini_text, chaos):
    """False when a NAMED_ / TEAM_ use-button action reaches only objects whose command sets all lack the button (the
    game presses a button only when the object's own command set has it,
    ScriptActions::doNamedUseCommandButtonAbility); True when it lands or nothing can be said (no Chaos, no object
    known)."""
    at = BUTTON_WHO.get(a.name)
    if not chaos or at is None or len(a.params) <= at or not a.params[at].str_value:
        return True
    who = a.params[at].str_value
    if a.name.startswith("NAMED_"):
        templates = [t.template for t in mission.things + list(getattr(mission, "later", [])) if t.name == who]
    else:
        team = mission.teams.get(who)
        templates = [t.template for t in mission.things if t.team == who] + [u for u, _n in (team.units if team else [])]
    ini_objects, ini_sets = ini_blocks(ini_text), ini_blocks(ini_text, ("commandset",))
    known = False
    for tpl in dict.fromkeys(templates):
        sets = _set_names(tpl, chaos, ini_objects)
        for name in sets:
            buttons = _set_buttons(name, chaos, ini_sets)
            known = known or bool(buttons)
            if button.lower() in buttons:
                return True
    return not known


def upgrade_lines(mission, names, ini_text=""):
    """Upgrades the enemy's scripts buy, per script; a button no reached object's command set has is left out (the
    game does not press it)."""
    by = collections.OrderedDict()
    for s in mission.scripts:
        if not ever_runs(s, mission):
            continue
        for a in s.actions + s.else_actions:
            if a.name not in UPGRADE_ACTIONS:
                continue
            side = _owner(a, mission) if a.name != "AI_PLAYER_BUILD_UPGRADE" else a.params[0].str_value
            if side not in mission.enemies:
                continue
            what = None
            for p in a.params:
                v = p.str_value
                if re.match(r"(?i)^Command_\w*Upgrade", v) and button_lands(a, v, mission, ini_text, names.chaos):
                    what = names.button(v)
                elif a.name == "AI_PLAYER_BUILD_UPGRADE" and v.lower().startswith("upgrade_"):
                    what = names.upgrade(v)
            if what:
                key = (s.name, reach(s, mission))
                by.setdefault(key, {"sides": [], "what": []})
                by[key]["sides"].append(side)
                by[key]["what"].append(what)
    return [f"🔧 **Upgrades bought for {', '.join(dict.fromkeys(g['sides']))}:** {listed(g['what'], 12)} "
            f"({when_text(flags)}; script {script})." for (script, flags), g in by.items()]


# map.ini top-level block kinds: udr writes AddModule and Behavior lines in column 0 too, so a block runs to the next
# line that starts one of these, not to the next "Word Name" line (the shared INI reader's rule)
TOP_LEVEL = re.compile(r"(?i)^(Object|ObjectReskin|ChildObject|CommandSet|CommandButton|Weapon|Upgrade|Science|Armor|"
                       r"Locomotor|SpecialPower|AIData|WaterTransparency|Weather|FXList|ObjectCreationList|"
                       r"ParticleSystem|MappedImage|Rank|PlayerTemplate|DamageFX|CrateData|Animation|AudioEvent|"
                       r"MultiplayerSettings|GameData|Bridge|Road|Terrain|WaterSet)\b(?:\s+(\S+))?\s*$")


def ini_blocks(text, kinds=("object", "objectreskin", "childobject")):
    """{name lower-case: (name, [line])} of the map.ini's Object blocks (or the blocks of the other kinds asked for,
    lower-case), comments and blank lines dropped, split at top-level kinds (TOP_LEVEL) in column 0; a later block of
    the same name wins, like the game."""
    out, cur = {}, None
    for raw in (text or "").splitlines():
        code = cn._strip(raw)
        m = TOP_LEVEL.match(code) if code[:1].strip() else None
        if m:
            cur = None
            if m.group(1).lower() in kinds and m.group(2):
                cur = (m.group(2), [])
                out[m.group(2).lower()] = cur
            continue
        if cur is not None and code.strip():
            cur[1].append(code.strip())
    return out


def born_veteran(ini_text):
    """{(level, science or ""): [template]} of map.ini Objects that add a VeterancyGainCreate (born at that level when
    the owner has the science), in file order."""
    out = collections.OrderedDict()
    for name, lines in ini_blocks(ini_text).values():
        inside, level, science = False, "", ""
        for s in lines:
            if re.match(r"(?i)^Behavior\s*=\s*VeterancyGainCreate\b", s):
                inside, level, science = True, "", ""
            elif inside and s.lower() == "end":
                if level:
                    out.setdefault((level.upper(), science), []).append(name)
                inside = False
            elif inside and "=" in s:
                k, v = (x.strip() for x in s.split("=", 1))
                if k.lower() == "startinglevel":
                    level = v.split()[0] if v.split() else ""
                elif k.lower() == "sciencerequired":
                    science = v.split()[0] if v.split() else ""
    return out


def veteran_lines(mission, ini_text, names):
    grants = granted(mission)
    out = []
    for (level, science), templates in born_veteran(ini_text).items():
        unique = list(dict.fromkeys(names.obj(t) for t in templates))
        kinds = f"{len(unique)} kinds ({listed(unique, NAMES_SHOWN)})"
        lv = LEVELS.get(level, level.title())
        if not science:
            out.append(f"🎖️ **Born {lv}:** {kinds} start {lv} for everyone (map.ini).")
            continue
        who = [(side, scripts) for (side, sci), scripts in grants.items() if sci.lower() == science.lower()]
        text = (f"🎖️ **Born {lv}:** {kinds} are born {lv} when their owner has "
                f"{names.science(science)} ({science}, map.ini). ")
        if who:
            sides = ", ".join(dict.fromkeys(side for side, _s in who))
            flags = reach(who[0][1][0], mission)
            text += (f"{sides} get{'s' if len(who) == 1 else ''} it ({when_text(flags)}; "
                     f"{scripts_text([s.name for _side, ss in who for s in ss])[1:-1]}), so every one of those they "
                     f"build is born {lv}; units already on the map at the start most likely are not.")
        else:
            text += "No script gives it to an enemy side, so most likely this never happens."
        out.append(text)
    return out


# ---------------------------------------------------------------- what makes the AI build

def team_lines(mission, names):
    """The AI's production teams of enemy sides, grouped by their production condition script."""
    by_script = {s.name: s for s in mission.scripts}
    groups = collections.OrderedDict()
    for t in mission.teams.values():
        if t.owner in mission.enemies and t.production and t.units:
            groups.setdefault((t.owner, t.production), []).append(t)
    lines = []
    for (owner, prod), teams in groups.items():
        s = by_script.get(prod)
        team_text = "; ".join(f"{t.name} ({_units(t, names)})" for t in teams[:4])
        if len(teams) > 4:
            team_text += f"; and {len(teams) - 4} more teams"
        alive = {t.max_alive for t in teams}
        extra = f", at most {next(iter(alive))} alive each" if len(alive) == 1 and next(iter(alive)) > 0 else ""
        if s is None:
            lines.append((1, f"🏭 **{owner} never builds** {team_text}: its build check “{prod.strip()}” is not in "
                             "the map "
                             "(the game counts a missing check as never)."))
            continue
        flags = tuple(s.difficulties)
        if flags == (0, 0, 0):
            lines.append((1, f"🏭 **{owner} never builds** {team_text}: its build check “{prod.strip()}” runs on "
                             "no "
                             f"difficulty (script {prod.strip()})."))
            continue
        cond = conditions_text(s, mission, names)
        hunters = sorted({t.on_create for t in teams if t.on_create and by_script.get(t.on_create)
                          and any("HUNT" in a.name for a in by_script[t.on_create].actions)})
        hunt = f" Once built they hunt you {scripts_text(hunters)}." if hunters else ""
        mine = built_by_you(s, mission)
        every = f", checked every {s.delay} s" if s.delay else ""
        never = sr.difficulty_text(tuple(1 - f for f in flags))
        text = (f"🏭 **{owner} builds** {team_text}{extra} when: {cond}{every}"
                + (f"; never on {never}" if never else "") + f" (script {prod.strip()})."
                + (" ⚠️ **What you build sets it off.**" if mine else "") + hunt)
        lines.append((0 if mine else 2 if cond == "always" else 1, text))
    lines.sort(key=lambda kv: kv[0])
    out = [t for _k, t in lines[:TEAM_GROUPS]]
    if len(lines) > TEAM_GROUPS:
        out.append(f"🏭 …and {len(lines) - TEAM_GROUPS} more AI build rules.")
    return out


def _units(team, names):
    c = collections.Counter()
    for tpl, n in team.units:
        c[names.obj(tpl)] += n
    return ", ".join(f"{k} ×{n}" if n > 1 else k for k, n in c.items())


# ---------------------------------------------------------------- revenge and last stands

def home(mission):
    """((x, y), words) of the spot distances are measured from: the player's Command Center on the map, else the
    note's start (an intro parade can make the biggest bunch of the player's things stand away from the base)."""
    w, h = mission.size
    for t in mission.player_things():
        if "commandcenter" in t.template.lower() and 0 <= t.x <= w and 0 <= t.y <= h:
            return (t.x, t.y), "your Command Center"
    sx, sy, _g = sr.start_point(mission)
    return (sx, sy), "your start"


def _strike_groups(powers, from_text, distances=True):
    """[((caster, power), (cell, distance or None))] -> [(powers text, where text)]: powers at one spot together
    ("GLA's Ambush ×3, Anthrax Bomb"), and spots that get the same powers together (the nearest distance given)."""
    by_spot = collections.OrderedDict()
    for what, spot in powers:
        by_spot.setdefault(spot, []).append(what)
    by_what = collections.OrderedDict()
    for spot, whats in by_spot.items():
        by_caster = collections.OrderedDict()
        for caster, power in whats:
            by_caster.setdefault(caster, collections.Counter())[power] += 1
        text = " and ".join(f"{caster}'s " + ", ".join(pw if n == 1 else f"{pw} ×{n}" for pw, n in c.items())
                            for caster, c in by_caster.items())
        by_what.setdefault(text, []).append(spot)
    out = []
    for what, spots in by_what.items():
        cells = collections.Counter(c for c, _d in spots)
        cell_text = ", ".join(c if n == 1 else f"{c} (×{n})" for c, n in cells.items())
        dists = [d for _c, d in spots if d is not None]
        if not dists or not distances:
            out.append((what, cell_text))
        elif len(spots) == 1:
            out.append((what, f"{cell_text}, about {dists[0]} from {from_text}"))
        else:
            out.append((what, f"{cell_text}, the nearest about {min(dists)} from {from_text}"))
    return out


def _caster(a, s, mission):
    """Who casts a power: the action's own player, named object's side or team's owner; the script's side only when
    the action names none the map knows."""
    return _owner(a, mission) or s.side


def _by_number(texts):
    """Texts that differ only in their numbers -> (the text with "N" where they differ, [the numbers of each text],
    whether every differing number is an "is exactly" value, so only one text can be true at a time)."""
    parts = [re.split(NUMBER, t) for t in texts]
    differ = [i for i in range(1, len(parts[0]), 2) if len({q[i] for q in parts}) > 1]
    shape = "".join("N" if i in differ else bit for i, bit in enumerate(parts[0]))
    values = ["/".join(q[i] for i in differ) for q in parts]
    exclusive = bool(differ) and all(parts[0][i - 1].endswith("is exactly ") for i in differ)
    return shape, values, exclusive


def revenge_lines(mission, names, start, from_text="your start"):
    """Scripts that answer an attack on (or the loss of) an enemy object, or anything else, with enemy powers fired
    at a spot, at your costliest spot, or every unit of an enemy side hunting you. A cast counts by who casts it
    (the action's own player, object or team), whatever side the script is filed under; construction buttons are
    not strikes. Scripts that differ only in the spot (and the numbers in their checks) make one line."""
    enemy_named = {t.name for t in mission.enemy_things() if t.name}
    groups = collections.OrderedDict()
    for s in mission.scripts:
        if not ever_runs(s, mission):
            continue
        trigger = [c for ors in s.conditions for c in ors
                   if c.name in REVENGE_CONDITIONS and c.params and c.params[0].str_value in enemy_named]
        powers, hunts = [], []
        for a in s.actions:
            p = [x.str_value for x in a.params]
            if a.name in POWER_AT_SPOT and len(p) >= 3:
                _w, pw, wp = POWER_AT_SPOT[a.name]
                if p[pw].lower().startswith("command_construct"):
                    continue
                caster = _caster(a, s, mission)
                if caster not in mission.enemies:
                    continue
                what = names.button(p[pw]) if p[pw].lower().startswith("command_") else names.power(p[pw])
                at = mission.waypoint(p[wp])
                if at:
                    spot = (sr.cell(at[0], at[1], mission.size), round(sr.distance(start, at)))
                else:
                    spot = (f"waypoint “{p[wp]}”", None)
                powers.append(((caster, what), spot))
            elif a.name in POWER_AT_YOU and len(p) >= 2 and _caster(a, s, mission) in mission.enemies:
                powers.append(((_caster(a, s, mission), names.power(p[1])), ("your costliest spot", None)))
            elif a.name == "PLAYER_HUNT" and p and p[0] in mission.enemies:
                hunts.append(p[0])
        if not (powers or hunts):
            continue
        when = conditions_text(s, mission, names)
        key = (bool(trigger), re.sub(NUMBER, "#", when), tuple(sorted({w for w, _sp in powers})),
               tuple(dict.fromkeys(hunts)), reach(s, mission), _repeat_text(s, mission))
        g = groups.setdefault(key, {"when": [], "powers": [], "scripts": [], "per": []})
        g["when"].append(when)
        g["powers"] += powers
        g["scripts"].append(s.name)
        g["per"].append(powers)
    out = []
    for (is_trigger, _shape, _pw, hunts, flags, rep), g in groups.items():
        did = [f"fires {what} at {where}" for what, where in _strike_groups(g["powers"], from_text)]
        if hunts:
            did.append(f"sends every unit of {', '.join(hunts)} to hunt you")
        lead = "💥 **Revenge:**" if is_trigger else "💥 **Strikes and hunts:**"
        scripts = f"script{'s' if len(g['scripts']) > 1 else ''} " + ", ".join(dict.fromkeys(g["scripts"]))
        if len(set(g["when"])) == 1:        # the same check: they all fire together
            out.append((0 if is_trigger else 1, f"{lead} when {g['when'][0]}, the game {' and '.join(did)} "
                                                f"({when_text(flags)}, {rep}; {scripts})."))
            continue
        # checks that differ in a number: each number with its own spots
        shape, values, exclusive = _by_number(g["when"])
        pairs = []
        for value, powers in zip(values, g["per"]):
            each = [f"fires {what} at {where}" for what, where in _strike_groups(powers, from_text, False)]
            if hunts:
                each.append(f"sends every unit of {', '.join(hunts)} to hunt you")
            pairs.append(f"{value} → {' and '.join(each)}")
        dists = [d for _w, (_c, d) in g["powers"] if d is not None]
        notes = ((["only one each time, as N is one number at a time"] if exclusive else [])
                 + ([f"the nearest about {min(dists)} from {from_text}"] if dists else []))
        out.append((0 if is_trigger else 1,
                    f"{lead} when {shape}, the game, by N: {'; '.join(pairs)} ("
                    + "".join(n + "; " for n in notes) + f"{when_text(flags)}, {rep}; {scripts})."))
    out.sort(key=lambda kv: kv[0])
    lines = [t for _k, t in out[:REVENGE_ROWS]]
    if len(out) > REVENGE_ROWS:
        lines.append(f"💥 …and {len(out) - REVENGE_ROWS} more strike or hunt scripts.")
    return lines


def why_hard(mission, ini_text, catalog):
    """[line] of the 🔥 Why It's Hard section (empty when nothing is found): enemy money, sciences, upgrades, units
    born veteran, AI build rules, revenge scripts; then your own money."""
    names = Names(catalog)
    spot, from_text = home(mission)
    money_part = money_lines(mission)
    enemy_money = [m for m in money_part if m.startswith("💰")]
    yours = [m for m in money_part if not m.startswith("💰")]
    found = (enemy_money + science_lines(mission, names) + upgrade_lines(mission, names, ini_text)
             + veteran_lines(mission, ini_text, names) + team_lines(mission, names)
             + revenge_lines(mission, names, spot, from_text))
    return found + yours if found else []


# ---------------------------------------------------------------- what a version changes

def _params(a):
    out = []
    for p in a.params:
        if p.coord:
            out.append("(%.0f,%.0f)" % tuple(p.coord[:2]))
        else:
            out.append(p.str_value or f"{number(p):g}")
    return tuple(out)


def _actions(actions):
    return [(a.name,) + _params(a) for a in actions]


def _keyed(scripts):
    out, seen = collections.OrderedDict(), collections.Counter()
    for s in scripts:
        k = (s.side, s.name)
        seen[k] += 1
        out[k if seen[k] == 1 else (s.side, f"{s.name} #{seen[k]}")] = s
    return out


def _flags_text(flags):
    return sr.difficulty_text(flags) or "Easy + Normal + Hard" if any(flags) else "no difficulty"


def script_changes(main, other):
    """([name only in main], [name only in other], [(name, [what differs])])."""
    a, b = _keyed(main.scripts), _keyed(other.scripts)
    only_a = [k[1] for k in a if k not in b]
    only_b = [k[1] for k in b if k not in a]
    changed = []
    for k, s in a.items():
        t = b.get(k)
        if t is None:
            continue
        what = []
        if bool(s.active) != bool(t.active):
            what.append("switched on at the start" if t.active else "switched off at the start")
        if tuple(s.difficulties) != tuple(t.difficulties):
            what.append(f"runs on {_flags_text(t.difficulties)} (was {_flags_text(s.difficulties)})")
        if [_actions(o) for o in s.conditions] != [_actions(o) for o in t.conditions]:
            what.append("other checks")
        sa, ta = _actions(s.actions + s.else_actions), _actions(t.actions + t.else_actions)
        if sa != ta:
            fewer = len([x for x in sa if x not in ta])
            more = len([x for x in ta if x not in sa])
            what.append("actions: " + ", ".join(x for x in (f"{fewer} gone" if fewer else "",
                                                             f"{more} new" if more else "") if x)
                        if fewer or more else "actions in another order")
        if what:
            changed.append((k[1], what))
    return only_a, only_b, changed


def _money_map(mission):
    return collections.OrderedDict(((s.side, s.name, side, verb), amount)
                                   for s, side, verb, amount, _f, _r in money(mission))


def _locks(mission):
    """{(side, script): [lock action]} of the tech-lock actions per script."""
    out = collections.OrderedDict()
    for s in mission.scripts:
        got = [x for x in _actions(s.actions) if x[0] in TECH_LOCKS]
        if got:
            out[(s.side, s.name)] = (s, got)
    return out


def _ini_objects(text):
    return ini_blocks(text)


def version_diff(main, main_ini, other, other_ini, catalog, label_main="the main map", label_other="this version"):
    """[line] of what a version map changes against the main map, read from both: scripts only in one, scripts whose
    switch, difficulties, checks or actions differ (names, capped), money amounts, enemy objects placed at the start,
    map.ini Object blocks and tech locks."""
    names = Names(catalog)
    out = []
    only_a, only_b, changed = script_changes(main, other)
    if only_b:
        out.append(f"➕ **Scripts only in {label_other}:** {listed(only_b, DIFF_NAMES)}.")
    if only_a:
        out.append(f"➖ **Scripts only in {label_main}:** {listed(only_a, DIFF_NAMES)}.")
    if changed:
        shown = "; ".join(f"{n} ({', '.join(w)})" for n, w in changed[:DIFF_NAMES])
        more = f"; and {len(changed) - DIFF_NAMES} more" if len(changed) > DIFF_NAMES else ""
        out.append(f"✏️ **Scripts changed ({len(changed)}):** {shown}{more}.")
    ma, mb = _money_map(main), _money_map(other)
    money_diff = []
    for k in list(ma) + [k for k in mb if k not in ma]:
        x, y = ma.get(k), mb.get(k)
        if x == y:
            continue
        _sside, script, side, verb = k
        old = money_text(x) if x is not None else "nothing"
        new = money_text(y) if y is not None else "nothing"
        money_diff.append(f"{side} {verb} {new} instead of {old} (script {script})")
    if money_diff:
        out.append("💰 **Money:** " + "; ".join(money_diff[:DIFF_NAMES]) + ".")
    team_diff = []
    for k, t in main.teams.items():
        u = other.teams.get(k)
        if u is None or t.owner not in main.enemies:
            continue
        a, b = collections.Counter(), collections.Counter()
        for tpl, n in t.units:
            a[names.obj(tpl)] += n
        for tpl, n in u.units:
            b[names.obj(tpl)] += n
        if a != b:
            team_diff.append(f"{k}: " + ", ".join([f"{x} +{b[x] - a[x]}" for x in b if b[x] > a[x]]
                                                   + [f"{x} −{a[x] - b[x]}" for x in a if a[x] > b[x]]))
        elif (t.production, t.max_alive) != (u.production, u.max_alive):
            team_diff.append(f"{k}: build check “{u.production}”, at most {u.max_alive} (was “{t.production}”, "
                             f"{t.max_alive})")
    if team_diff:
        out.append("🏭 **Enemy teams changed:** " + "; ".join(team_diff[:DIFF_NAMES]) + ".")
    ea = collections.Counter(names.obj(t.template) for t in main.enemy_things())
    eb = collections.Counter(names.obj(t.template) for t in other.enemy_things())
    plus = [f"{k} +{eb[k] - ea[k]}" for k in eb if eb[k] > ea[k]]
    minus = [f"{k} −{ea[k] - eb[k]}" for k in ea if ea[k] > eb[k]]
    if plus or minus:
        out.append(f"🧱 **Enemy at the start:** {listed(plus + minus, DIFF_NAMES)} (against {label_main}).")
    ia, ib = _ini_objects(main_ini), _ini_objects(other_ini)
    ini_a = [ia[k][0] for k in ia if k not in ib]
    ini_b = [ib[k][0] for k in ib if k not in ia]
    ini_c = [ia[k][0] for k in ia if k in ib and ia[k][1] != ib[k][1]]
    if (main_ini or "") and not other_ini:
        out.append(f"📄 **map.ini:** {label_other} has none.")
    parts = []
    if ini_a:
        parts.append(f"{len(ini_a)} unit changes only in {label_main} ({listed([names.obj(t) for t in ini_a])})")
    if ini_b:
        parts.append(f"{len(ini_b)} only in {label_other} ({listed([names.obj(t) for t in ini_b])})")
    if ini_c:
        parts.append(f"{len(ini_c)} changed ({listed([names.obj(t) for t in ini_c])})")
    if parts and other_ini:
        out.append("📄 **map.ini Object blocks:** " + "; ".join(parts) + ".")
    elif parts:
        out[-1] = out[-1][:-1] + f" ({len(ini_a)} unit changes of {label_main} gone)."
    la, lb = _locks(main), _locks(other)
    lock_lines = []
    for k in list(la) + [k for k in lb if k not in la]:
        a, b = la.get(k), lb.get(k)
        name = k[1]
        if a and not b:
            lock_lines.append(f"{name}: {len(a[1])} locks only in {label_main}")
        elif b and not a:
            lock_lines.append(f"{name}: {len(b[1])} locks only in {label_other}")
        else:
            sa, sb = a[0], b[0]
            what = []
            if bool(sa.active) != bool(sb.active):
                what.append(f"{'on' if sb.active else 'off'} at the start here, {'on' if sa.active else 'off'} in "
                            f"{label_main}")
            if tuple(sa.difficulties) != tuple(sb.difficulties):
                what.append(f"runs on {_flags_text(sb.difficulties)} (was {_flags_text(sa.difficulties)})")
            if a[1] != b[1]:
                what.append(f"{len(b[1])} locks (was {len(a[1])})")
            if what:
                lock_lines.append(f"{name} ({len(b[1])} locks): " + ", ".join(what))
    if lock_lines:
        out.append("🔒 **Tech locks:** " + "; ".join(lock_lines[:DIFF_NAMES]) + ".")
    return out
