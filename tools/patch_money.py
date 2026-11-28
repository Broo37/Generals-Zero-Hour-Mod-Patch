"""Money rules for all 9 Generals Challenge maps (Shockwave Chaos v49).

Player starts with $50,000, each enemy AI with exactly $30,000, enemy refills are off,
and Granger's drop-zone cash is $500. Every edit is fixed-size; all expected values are
checked before anything is written, and any mismatch aborts the patch.
"""
import struct
from dataclasses import dataclass

from tools.mapfile import iter_scripts


class PatchMismatch(Exception):
    pass


@dataclass(frozen=True)
class Off:
    """Switch a script off (active flag 1 -> 0)."""
    side: str
    script: str


@dataclass(frozen=True)
class Param:
    """Change param 1 (the amount) of one money action."""
    side: str
    script: str
    action: int
    action_name: str
    expected: int
    new: int


@dataclass(frozen=True)
class ToSet:
    """Turn a PLAYER_GIVE_MONEY action into PLAYER_SET_MONEY with a new amount."""
    side: str
    script: str
    action: int
    expected: int
    new: int


P, E, S = 50000, 30000, "PLAYER_SET_MONEY"
G = "PLAYER_GIVE_MONEY"


def _players(side, names_values, action=0):
    return [Param(side, n, action, S, v, P) for n, v in names_values]


MAPS = {
    "maps\\GC_ChemGeneral\\GC_ChemGeneral.map": [
        ToSet("SkirmishGLA", "GLA - Give Starting Money", 0, 500000, E),
        Off("SkirmishGLA", "DOSH"),
        *_players("ThePlayer", [("Give Money - EASY", 16000), ("Give Money - MEDIUM", 13000), ("Give Money - HARD", 10000)]),
    ],
    "maps\\GC_NukeGeneral\\GC_NukeGeneral.map": [
        ToSet("AIOpponent", "Grant +50k Starting Funds", 0, 50000, E),
        Param("AIOpponent", "Give AI Extra $", 0, G, 100000, 0),
        Off("AIOpponent", "Give AI Streaming $"),
        *_players("ThePlayer", [("Give Player $_EASY", 16000), ("Give Player $_NORM", 13000), ("Give Player $_HARD", 10000)]),
    ],
    "maps\\GC_DemolitionGeneral\\GC_DemolitionGeneral.map": [
        Param("(neutral)", "Mission Cash Setup EASY", 0, S, 200000, E),
        Param("(neutral)", "Mission Cash Setup NORMAL", 0, S, 350000, E),
        Param("(neutral)", "Mission Cash Setup HARD", 0, S, 500000, E),
        *_players("(neutral)", [("Mission Cash Setup EASY", 18000), ("Mission Cash Setup NORMAL", 16000),
                                ("Mission Cash Setup HARD", 13000)], action=1),
        Param("AIOpponent", "Setup Both AI DOSH", 0, G, 300000, 0),
        ToSet("AIOpponent", "Setup Both AI DOSH", 1, 300000, E),
        Off("AIOpponent", "DOSH"),
        Off("AIOpponent", "MOAR DOSH"),
    ],
    "maps\\GC_TankGeneral\\GC_TankGeneral.map": [
        *_players("ThePlayer", [("Give_Player $_EASY", 20000), ("Give_Player $_NORM", 18000), ("Give_Player $_HARD", 15000)]),
        Param("AIOpponent", "Give_AI Starting Resources", 0, S, 500000, E),
        Off("AIOpponent", "Give_AI Emergency Resources_Set"),
    ],
    "maps\\GC_Stealth\\GC_Stealth.map": [
        Param("(neutral)", "Set - FLAG_GAME_ON", 1, S, 50000, E),
        Param("(neutral)", "Set - FLAG_GAME_ON", 2, S, 50000, E),
        # 'Set - FLAG_GAME_ON' is a subroutine nothing calls, so the real start money is this one-time gift:
        ToSet("(neutral)", "Give AI Extra $", 0, 120000, E),
        ToSet("(neutral)", "Give AI Extra $", 1, 120000, E),
        *_players("(neutral)", [("Player_Staring Cash - EASY", 16000), ("Player_Staring Cash - MEDIUM", 13000),
                                ("Player_Staring Cash - HARD", 10000)]),
    ],
    "maps\\GC_LaserGeneral\\GC_LaserGeneral.map": [
        ToSet("PlyrAmericaLaserGeneral", "Upgrades", 2, 7500, E),
        Off("PlyrAmericaLaserGeneral", "If Player Has No Money"),
        *[Off("PlyrAmericaLaserGeneral", f"If Player Has No Money {t}")
          for t in ("A1", "A2", "A3", "B1", "B3", "C1", "C2", "C3", "D1", "D2")],
        Param("PlyrAmericaLaserGeneral", "Setup Docks E", 2, S, 16000, P),
        Param("PlyrAmericaLaserGeneral", "Setup Docks N", 0, S, 13000, P),
        Param("PlyrAmericaLaserGeneral", "Setup Docks H", 2, S, 10000, P),
    ],
    "maps\\GC_SuperWeaponsGeneral\\GC_SuperWeaponsGeneral.map": [
        ToSet("(neutral)", "Give AI Extra $", 0, 125000, E),
        *_players("(neutral)", [("Player_Staring Cash - EASY", 16000), ("Player_Staring Cash - MEDIUM", 13000),
                                ("Player_Staring Cash - HARD", 10000)]),
    ],
    "maps\\GC_ChinaBoss\\GC_ChinaBoss.map": [
        Param("ThePlayer", "Setup supply money (E)", 0, S, 100000, E),
        Param("ThePlayer", "Setup supply money (N)", 0, S, 200000, E),
        Param("ThePlayer", "Setup supply money (H)", 0, S, 300000, E),
        *_players("ThePlayer", [("Setup supply money (E)", 16000), ("Setup supply money (N)", 13000),
                                ("Setup supply money (H)", 10000)], action=1),
        Off("PlyrBossGeneral", "Unlimited Cash"),
    ],
    "maps\\GC_AirGeneral\\GC_AirGeneral.map": [
        ToSet("AirGen_Grainger", "USA Give AI money to cover bug", 0, 20000, E),
        Param("AirGen_Grainger", "USA Supply Drop - Cash Cheat", 0, G, 5000, 500),
        Off("AirGen_Grainger", "USA AI Bonus Defcon 5"),
        Off("AirGen_Grainger", "USA AI Bonus Defcon 4"),
        Off("AirGen_Grainger", "USA AI Bonus Defcon 2"),
        *_players("ThePlayer", [("Give Player $_EASY", 20000), ("Give Player $_MEDIUM", 16000), ("Give Player $_HARD", 13000)]),
    ],
}


def _plan(path, buf):
    """Check every op; return (edits, problems, allowed byte offsets). An edit is (fmt, offset, value)."""
    ops = MAPS[path]
    scripts = iter_scripts(buf)
    by_key = {}
    for s in scripts:
        by_key.setdefault((s.side, s.name), []).append(s)
    set_ref = next(((a.type_value, a.key_value) for s in scripts for a in s.actions if a.name == S), None)
    edits, problems, allowed = [], [], set()
    for op in ops:
        found = by_key.get((op.side, op.script), [])
        if len(found) != 1:
            problems.append(f"{op.side} / {op.script!r}: found {len(found)} scripts, expected 1")
            continue
        s = found[0]
        if isinstance(op, Off):
            if s.active != 1:
                problems.append(f"{op.side} / {op.script!r}: active flag is {s.active}, expected 1")
            else:
                edits.append(("B", s.active_offset, 0))
                allowed.add(s.active_offset)
            continue
        want = op.action_name if isinstance(op, Param) else G
        a = s.actions[op.action] if op.action < len(s.actions) else None
        if a is None or a.name != want or len(a.params) < 2:
            problems.append(f"{op.side} / {op.script!r}: action #{op.action} is not {want}")
            continue
        if a.params[1].int_value != op.expected:
            problems.append(f"{op.side} / {op.script!r}: action #{op.action} amount is {a.params[1].int_value}, expected {op.expected}")
            continue
        edits.append(("<i", a.params[1].int_offset, op.new))
        allowed.update(range(a.params[1].int_offset, a.params[1].int_offset + 4))
        if isinstance(op, ToSet):
            if set_ref is None:
                problems.append(f"{path}: no PLAYER_SET_MONEY action to copy the type from")
                continue
            edits.append(("<ii", a.type_offset, set_ref))
            allowed.update(range(a.type_offset, a.type_offset + 8))
    return edits, problems, allowed


def allowed_offsets(path, buf):
    """Byte offsets the patch for this map is allowed to change (for tests)."""
    return _plan(path, buf)[2]


def patch_map(path, buf):
    """Return a patched, uncompressed copy of a decompressed map (same length)."""
    if path not in MAPS:
        raise KeyError(path)
    edits, problems, _ = _plan(path, buf)
    if problems:
        raise PatchMismatch(f"{path} does not match what the patch expects:\n  " + "\n  ".join(problems))
    out = bytearray(buf)
    for fmt, off, value in edits:
        if fmt == "<ii":
            struct.pack_into(fmt, out, off, *value)
        else:
            struct.pack_into(fmt, out, off, value)
    return bytes(out)
