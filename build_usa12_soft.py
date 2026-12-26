"""A soft copy of udr's USA12 ("USA12 Chaos Laser - Unlocked"), the user's call 2026-12-25: "please disable timer on rocket
toxin count down also this map need delay like 15-30 min for me to prevent destroyed by gla".

What the copy changes (everything else is udr's):

1. The GLA stays home for HOLD seconds (20 minutes) after the intro. A solo-map AI starts with unit building off
   (AIPlayer::AIPlayer); udr's "Start Enemy" switches it on, with $200,000 for each GLA side, the general's powers and
   the second base's building, when the timer "Start Production" runs out. That timer now holds 1200 s, not 30.
2. The scripts in HELD also wait for that timer (it stays expired once it ran out): the first base's building, which
   brings the Scud Storm (udr starts it when the player has a Strategy Center), the general's powers, the Karl gun and
   second Scud Storm countdowns (udr's trip wires: two superweapons of the player's, or attacking the GLA's), and the
   clock that brings the later wave types 10 minutes after a War Factory or Airfield.
3. Two clocks that ran from the intro run from the end of the hold: Airships and Hands of Nurgle can be built 10 minutes
   after it, and Hard's own "no units yet" clock no longer switches units on at minute 10.
4. The toxin missile countdown is gone: its script keeps showing the four silos on the map, and no longer sets the
   clocks, the on-screen timer or the speech. Every later step (warnings, launch, defeat) waits for one of those clocks,
   and a timer that never started never expires (ScriptEngine::evaluateTimer).

5. The GLA's Scud Storm and Karl gun fire at most once in COOLDOWN seconds (20 minutes; the user's call 2026-12-25: "on
   enemy give them cooldown 20 minute"). udr fires each as soon as it has reloaded (5 minutes). The Scud Storm script
   switches itself back on with a timer, which now holds 1200 s, not 10; "Fire Karl" starts a timer of its own when it
   fires and waits until that timer is at 0 or below (a timer nobody started reads 0, so the first shot is not held).

The mission is won as before: capture the two missile sites and the two toxin vats.

Each change checks the old value first, so a map that is not this mission (or is already a soft copy) is refused.

usage: python -I build_usa12_soft.py [--maps <Maps folder> ...]
Reads Maps\\<source>\\ (only read) and writes Maps\\<copy>\\ in each Maps folder.
"""
import argparse
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import mapcopy, mapfile, mapswap, mapwrite  # noqa: E402

DOCS = os.path.join(os.path.expanduser("~"), "Documents")
MAPS_DIRS = (os.path.join(DOCS, "GeneralsX", "GeneralsZH", "Maps"),                       # Generals Vanguard
             os.path.join(DOCS, "Command and Conquer Generals Zero Hour Data", "Maps"))
SUFFIX = " - Soft"
# udr's map, and our three play-as copies of it (the user's call 2026-12-26: "go build usa12 bro"). The play-as copies
# keep udr's script names and timers, so all four get exactly the same changes. Run it again after a play-as rebuild.
COPIES = (("USA12 Chaos Laser - Unlocked", "USA12 Chaos Laser" + SUFFIX),) + tuple(
    (src, src + SUFFIX) for src in ("USA12 Chaos Air Force", "USA12 Chaos Super Weapon", "USA12 Chaos Armor"))

HOLD = 1200.0                                   # seconds after the intro; the user asked for 15-30 minutes
HOLD_TIMER = "Start Production"
COOLDOWN = 1200.0                               # seconds between two Scud Storm shots, and between two Karl gun shots
KARL_SCRIPT, KARL_TIMER = "Fire Karl", "Karl Cooldown"
KARL_FIRE = ("SKIRMISH_FIRE_SPECIAL_POWER_AT_MOST_COST", ["Toxin_GLA", "SuperweaponKarlGerat"])
LESS_EQUAL = 1

# (script, timer it sets, old seconds, new seconds)
CLOCKS = (
    ("Set Production Timer", HOLD_TIMER, 30.0, HOLD),
    ("!Upgrades when intro is done", "!Can build shitty stuff !", 600.0, HOLD + 600.0),
    ("JDG_Allow_BuildingUnits_EASY", "JDG_Allow_BuildingUnits_EASY_TIMER", 600.0, HOLD + 600.0),    # runs on Hard only
    ("Attack with Scud Storm", "Scud Storm Re-enable", 10.0, COOLDOWN),
)

HELD = ("Start Building", "JMC_GLA_StartBuilding_MEDIUM_TimerExpired", "JDG_GLA_StartBuilding_EASY_TimerExpired",
        "Start timer for scud attacks", "Use Rebel Ambush", "Use Anthrax Bomb", "Use Sneak Attack",
        "turn on karl", "turn on Scud 2")

MISSILE_SCRIPT = "Set 30 minutes till Missile Launch"
MISSILE_ACTIONS = ["SET_MILLISECOND_TIMER"] * 4 + ["MAP_REVEAL_PERMANENTLY_AT_WAYPOINT"] * 4 + [
    "DISPLAY_COUNTDOWN_TIMER", "SPEECH_PLAY"]


def _one(buf, name):
    found = [s for s in mapfile.iter_scripts(buf) if s.name == name]
    if len(found) != 1:
        raise ValueError(f"expected one script {name!r}, found {len(found)}")
    return found[0]


def _waits_for_hold(clause):
    return any(c.name == "TIMER_EXPIRED" and c.params[0].str_value == HOLD_TIMER for c in clause)


def soften(buf):
    """Return (the soft copy of the decompressed map, list of change lines). Raises ValueError on a map that is not
    udr's USA12 or a play-as copy of it."""
    out = bytearray(buf)
    changes = []

    for name, timer, old, new in CLOCKS:
        sets = [a for a in _one(buf, name).actions if a.name == "SET_MILLISECOND_TIMER"
                and a.params[0].str_value == timer]
        if len(sets) != 1 or sets[0].params[1].real_value != old:
            raise ValueError(f"script {name!r} does not set {timer!r} to {old:g} once")
        struct.pack_into("<f", out, sets[0].params[1].int_offset + 4, new)
        changes.append(f"script {name!r}: {timer!r} {old:g} s -> {new:g} s")
    out = bytes(out)

    for name in HELD:
        s = _one(out, name)
        if not s.conditions or any(_waits_for_hold(clause) for clause in s.conditions):
            raise ValueError(f"script {name!r} has no conditions, or already waits for {HOLD_TIMER!r}")
        wait = mapwrite.encode_call(mapfile.MapFile(out), "Condition", "TIMER_EXPIRED", [HOLD_TIMER])
        out = mapwrite.rewrite_script(out, s, add_condition=wait)
        changes.append(f"script {name!r} also waits for {HOLD_TIMER!r}")

    s = _one(out, MISSILE_SCRIPT)
    if [a.name for a in s.actions] != MISSILE_ACTIONS:
        raise ValueError(f"script {MISSILE_SCRIPT!r} does {[a.name for a in s.actions]}")
    out = mapwrite.rewrite_script(out, s, replace={
        i: [] for i, name in enumerate(MISSILE_ACTIONS) if name != "MAP_REVEAL_PERMANENTLY_AT_WAYPOINT"})
    changes.append(f"script {MISSILE_SCRIPT!r} only shows the four silos: no clock, no launch")

    s = _one(out, KARL_SCRIPT)
    if ([(a.name, [p.str_value for p in a.params]) for a in s.actions] != [KARL_FIRE] or len(s.conditions) != 1
            or any(KARL_TIMER in [p.str_value for p in x.params] for t in mapfile.iter_scripts(out)
                   for x in [c for clause in t.conditions for c in clause] + t.actions + t.else_actions)):
        raise ValueError(f"script {KARL_SCRIPT!r} is not udr's, or the map already uses {KARL_TIMER!r}")
    m = mapfile.MapFile(out)
    out = mapwrite.rewrite_script(
        out, s, add_condition=mapwrite.encode_call(m, "Condition", "COUNTER", [KARL_TIMER, LESS_EQUAL, 0]),
        replace={0: [mapwrite.encode_call(m, "ScriptAction", *KARL_FIRE),
                     mapwrite.encode_call(m, "ScriptAction", "SET_MILLISECOND_TIMER", [KARL_TIMER, COOLDOWN])]})
    changes.append(f"script {KARL_SCRIPT!r}: at most one shot in {COOLDOWN:g} s")

    mapswap.check_chunks(out)
    return out, changes


def build(maps, src_name, out_name):
    src = mapcopy.source_folder(maps, src_name)
    with open(os.path.join(src, src_name + ".map"), "rb") as f:
        buf = mapfile.decompress_map(f.read())
    new, changes = soften(buf)
    dst = mapcopy.write_copy(maps, src_name, out_name, new, mapcopy.read_map_ini(src))  # uncompressed; the game reads both
    for line in changes:
        print(" -", line)
    print("wrote", dst)
    return dst


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--maps", action="append")
    args = ap.parse_args(argv)
    for maps in args.maps or MAPS_DIRS:
        for src_name, out_name in COPIES:
            build(maps, src_name, out_name)


if __name__ == "__main__":
    main()
