"""Softer copy of udr's "China 01 Chaos Artility General - Fully Unlocked" mission (the user's call, 2026-12-05).

In the copy:
  - "big red button" is off: hitting the nuke bunker no longer fires Ambush, Anthrax Bomb, Skydiver Bomb and Sneak
    Attack next to the player's Command Center, nor sends every GLA unit to hunt.
  - The GLA's attack waves (tank, infantry and air teams) never start: their build condition "!player built shit
    trigger" (player built Propaganda + Internet Center, or the Nuclear Missile Launcher) is flagged for no difficulty.
    Team.cpp TeamPrototype::evaluateProductionCondition counts a condition not flagged for the AI's difficulty as
    always false; it does not look at the script's on/off switch, which is why the flags are cleared instead.
  - "build up" is off: that same build no longer switches on GLA base and unit construction.
  - The tank wave has no Scud Launcher (min and max count 0), in case the waves are ever turned back on.
Everything else stays as udr made it (the GLA's $75,000, Rank 10, heroic births, Cash Bounty 3, upgrades, base).
Every change is a same-size byte flip; each one checks the old value first, so a map that is not the expected one
(or is already softened) is refused.

usage: python -I build_artillery01_soft.py [--maps <Maps folder>]
Reads Maps\\<SRC_NAME>\\ (only read) and writes Maps\\<OUT_NAME>\\ (map, map.ini, preview), which the game lists under
the folder's name after its next start.
"""
import argparse
import os
import shutil
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import mapfile  # noqa: E402
from tools.mapfile import MapFile, Reader  # noqa: E402

MAPS_DIR = os.path.join(os.path.expanduser("~"), "Documents", "Command and Conquer Generals Zero Hour Data", "Maps")
SRC_NAME = "China 01 Chaos Artility General - Fully Unlocked"   # udr's spelling
OUT_NAME = "China 01 Chaos Artillery General - Soft"
GLA = "GLA_1"
SCRIPTS_OFF = ("big red button", "build up")
TRIGGER = "!player built shit trigger"
WAVE_TEAM = "!tank team"
SCUD = "GLAVehicleScudLauncher"


def _dict_offsets(m, r):
    """Read a Dict at r; return {key: (value, offset of the value)}."""
    out = {}
    for _ in range(r.u16()):
        kt = r.i32()
        t, key, at = kt & 0xFF, m.names.get((kt >> 8) & 0xFFFFFF, "?"), r.p
        if t == 0:
            out[key] = (m.buf[r.p], at)
            r.p += 1
        elif t == 1:
            out[key] = (struct.unpack_from("<i", m.buf, r.p)[0], at)
            r.p += 4
        elif t == 2:
            out[key] = (struct.unpack_from("<f", m.buf, r.p)[0], at)
            r.p += 4
        elif t == 3:
            out[key] = (r.astr(), at)
        elif t == 4:
            out[key] = (r.ustr(), at)
        else:
            raise ValueError(f"unknown dict type {t}")
    return out


def _team(m, name):
    """The team's Dict as {key: (value, offset)}."""
    for cname, ver, ds, _de in m.chunks(m.body, len(m.buf)):
        if cname != "SidesList":
            continue
        r = Reader(m.buf, ds)
        for _ in range(r.i32()):
            _dict_offsets(m, r)
            for _ in range(r.i32()):                      # AI build list entries
                r.astr()
                r.astr()
                r.p += 16 + 1 + 4
                if ver >= 3:
                    r.astr()
                    r.p += 4 + 3
        for _ in range(r.i32() if ver >= 2 else 0):
            d = _dict_offsets(m, r)
            if d.get("teamName", ("",))[0] == name:
                return d
    raise ValueError(f"team {name!r} not found")


def _script(scripts, name):
    found = [s for s in scripts if s.side == GLA and s.name == name]
    if len(found) != 1:
        raise ValueError(f"expected one {GLA} script {name!r}, found {len(found)}")
    return found[0]


def soften(buf):
    """Return (softened copy of the decompressed map, list of change lines). Raises ValueError on a map that does
    not look like udr's original."""
    out = bytearray(buf)
    changes = []
    scripts = mapfile.iter_scripts(buf)
    for name in SCRIPTS_OFF:
        s = _script(scripts, name)
        if s.active != 1:
            raise ValueError(f"script {name!r} is already off")
        out[s.active_offset] = 0
        changes.append(f"script {name!r} off")
    s = _script(scripts, TRIGGER)
    if tuple(s.difficulties) != (1, 1, 1):
        raise ValueError(f"script {TRIGGER!r} flags are {tuple(s.difficulties)}, not Easy+Normal+Hard")
    out[s.active_offset + 2:s.active_offset + 5] = b"\0\0\0"
    changes.append(f"script {TRIGGER!r} flagged for no difficulty (waves never start)")
    team = _team(MapFile(buf), WAVE_TEAM)
    slots = [i for i in range(1, 8) if team.get(f"teamUnitType{i}", ("",))[0] == SCUD
             and team.get(f"teamUnitMaxCount{i}", (0,))[0] > 0]
    if len(slots) != 1:
        raise ValueError(f"expected one {SCUD} slot in {WAVE_TEAM!r}, found {len(slots)}")
    for key in (f"teamUnitMinCount{slots[0]}", f"teamUnitMaxCount{slots[0]}"):
        struct.pack_into("<i", out, team[key][1], 0)
    changes.append(f"{SCUD} removed from {WAVE_TEAM!r}")
    return bytes(out), changes


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--maps", default=MAPS_DIR)
    args = ap.parse_args(argv)
    src = os.path.join(args.maps, SRC_NAME)
    dst = os.path.join(args.maps, OUT_NAME)
    with open(os.path.join(src, SRC_NAME + ".map"), "rb") as f:
        buf = mapfile.decompress_map(f.read())
    new, changes = soften(buf)
    os.makedirs(dst, exist_ok=True)
    with open(os.path.join(dst, OUT_NAME + ".map"), "wb") as f:
        f.write(new)                                      # uncompressed CkMp; the game reads both kinds
    shutil.copyfile(os.path.join(src, "map.ini"), os.path.join(dst, "map.ini"))
    shutil.copyfile(os.path.join(src, SRC_NAME + ".tga"), os.path.join(dst, OUT_NAME + ".tga"))
    for line in changes:
        print(" -", line)
    print("wrote", dst)


if __name__ == "__main__":
    main()
