"""Scripts for one warned strike (strike warnings, 2026-11-27).

A strike has a key (e.g. "SW Scud", "PW 3"). Its warning spawns a named neutral marker (the red ring) at the target,
pings the radar, sounds the siren, shows a caption and a 30 s clock, and switches on the fire scripts and Cancel.
While the caption is on screen the shared BUSY timer runs, so other captions can wait for it.
Fire: once the 30 s are up, one fire script per source fires the power at the marker, ends the warning and starts the
Clear timer. Clear deletes the marker after the strike has landed. Cancel ends a warning nothing could fire within
90 s. The caller writes the warn scripts' conditions and whatever else they do (counters, turns).
"""
import collections

from tools import markers, mapwrite

Source = collections.namedtuple("Source", "kind name team")  # kind: "named", "team" or "type" (team: for "type")
Spot = collections.namedtuple("Spot", "kind xyz waypoint")  # kind: "base", "far" or "fixed"; xyz or waypoint

NEUTRAL_TEAM = "team"
LEAD = 30.0  # seconds from warning to launch
GIVE_UP = 90.0  # seconds after the warning that Cancel ends a strike nothing fired
RADAR_UNDER_ATTACK = 3  # RadarEventType RADAR_EVENT_UNDER_ATTACK
CAPTION_MS = 8000
BUSY = "PRIV Caption Busy"  # one timer shared by every strike, running as long as its caption shows
SIREN = "AirRaidSiren"
GE, EQ = 3, 2


def names(key):
    return {"marker": f"PRIV Mark {key}", "launch": f"PRIV {key} Launch", "clear": f"PRIV {key} Clear",
            "give_up": f"PRIV {key} Give Up", "pending": f"PRIV {key} Pending",
            "clear_script": f"PRIV {key} Clear", "cancel_script": f"PRIV {key} Cancel"}


def warn_name(key, tag):
    return f"PRIV {key} Warn {tag}"


def fire_name(key, variant, j):
    return f"PRIV {key} Fire {variant} {j}"


def warn_actions(key, spot, diameter, fire_names):
    """What a warning does: ring, ping, siren, caption (and BUSY), 30 s clock, give-up timer, fire scripts and
    Cancel on."""
    n = names(key)
    if spot.waypoint:
        spawn = ("CREATE_NAMED_ON_TEAM_AT_WAYPOINT", [n["marker"], markers.marker_type(diameter), NEUTRAL_TEAM,
                                                      spot.waypoint])
    else:
        spawn = ("UNIT_SPAWN_NAMED_LOCATION_ORIENTATION", [n["marker"], markers.marker_type(diameter), NEUTRAL_TEAM,
                                                           tuple(float(v) for v in spot.xyz), 0.0])
    return [spawn,
            ("OBJECT_CREATE_RADAR_EVENT", [n["marker"], RADAR_UNDER_ATTACK]),
            ("PLAY_SOUND_EFFECT", [SIREN]),
            ("SHOW_MILITARY_CAPTION", [markers.caption_label(key, spot.kind), CAPTION_MS]),
            ("SET_MILLISECOND_TIMER", [BUSY, CAPTION_MS / 1000]),
            ("SET_MILLISECOND_TIMER", [n["launch"], LEAD]),
            ("DISPLAY_COUNTDOWN_TIMER", [n["launch"], markers.clock_label(key)]),
            ("SET_MILLISECOND_TIMER", [n["give_up"], GIVE_UP])] + \
        [("ENABLE_SCRIPT", [f]) for f in fire_names] + [("ENABLE_SCRIPT", [n["cancel_script"]])]


def owned(source, side):
    """The condition that the strike's source still stands (none for a team)."""
    if source.kind == "named":
        return [("NAMED_OWNED_BY_PLAYER", [source.name, side])]
    if source.kind == "type":
        return [("PLAYER_HAS_OBJECT_COMPARISON", [side, GE, 1, source.name])]
    return []


def _fire(source, power, button, marker):
    if source.kind == "named":
        return ("NAMED_FIRE_SPECIAL_POWER_AT_NAMED", [source.name, power, marker])
    team = source.team if source.kind == "type" else source.name
    return ("TEAM_USE_COMMANDBUTTON_ABILITY_ON_NAMED", [team, button, marker])


def fire_scripts(m, key, variant, side, power, button, sources, *, all_fires, pending_value, after_fire, clear_s):
    """One inactive one-shot fire script per source (named fire_name(key, variant, j)). pending_value: the Pending
    value this variant answers to, or None for any warning. all_fires: every fire script of the strike."""
    n = names(key)
    pend = ("COUNTER", [n["pending"], GE, 1]) if pending_value is None else ("COUNTER", [n["pending"], EQ, pending_value])
    out = []
    for j, src in enumerate(sources):
        me = fire_name(key, variant, j)
        acts = [_fire(src, power, button, n["marker"]),
                ("SET_COUNTER", [n["pending"], 0]),
                ("HIDE_COUNTDOWN_TIMER", [n["launch"]]),
                ("SET_MILLISECOND_TIMER", [n["clear"], clear_s]),
                ("ENABLE_SCRIPT", [n["clear_script"]])]
        acts += [("DISABLE_SCRIPT", [f]) for f in all_fires if f != me] + list(after_fire)
        out.append(mapwrite.encode_script(m, me, [("TIMER_EXPIRED", [n["launch"]]), pend] + owned(src, side), acts,
                                          oneshot=True, delay=0, active=False))
    return out


def cleanup_scripts(m, key, all_fires, *, on_cancel):
    """Clear (delete the marker when the Clear timer ends) and Cancel (end a warning nothing fired within 90 s)."""
    n = names(key)
    clear = mapwrite.encode_script(m, n["clear_script"], [("TIMER_EXPIRED", [n["clear"]])],
                                   [("NAMED_DELETE", [n["marker"]])], oneshot=True, delay=0, active=False)
    cancel = mapwrite.encode_script(
        m, n["cancel_script"], [("TIMER_EXPIRED", [n["give_up"]]), ("COUNTER", [n["pending"], GE, 1])],
        [("NAMED_DELETE", [n["marker"]]), ("HIDE_COUNTDOWN_TIMER", [n["launch"]]), ("SET_COUNTER", [n["pending"], 0])]
        + [("DISABLE_SCRIPT", [f]) for f in all_fires] + list(on_cancel), oneshot=True, delay=0, active=False)
    return [clear, cancel]


def strike_strings(key, power, kinds, *, long_clock):
    """{label: text} for a strike's captions (one per spot kind), its 30 s clock and, for superweapons, long clock."""
    out = {markers.caption_label(key, k): markers.caption_text(power, k) for k in kinds}
    out[markers.clock_label(key)] = markers.clock_text(power)
    if long_clock:
        out[markers.long_clock_label(key)] = markers.long_clock_text(power)
    return out
