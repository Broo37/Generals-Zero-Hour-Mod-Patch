"""A map without the heroic helicopters' hidden pilot blockers, which made the user's GLA07 lag (2026-12-29/30).

Chaos lets a Pilot enter a Comanche to hand over his rank: each of the five helicopter kinds below has a transport
with 100 seats for that. When the helicopter is Heroic, an ObjectCreationUpgrade (the same module tag in all five) runs
OCL_PilotNoCanEnterVehicleDummy, which puts 99 invisible AmericaPilotNoCanEnterDummyObject inside it so that no Pilot
fits any more. The game then checks every one of those against the others on every step: GLA07 has 10 Comanches, the
match diary showed 1000 blockers re-checked a step and about 6 of 7.8 ms of the step spent on them.

`add` puts a block at the end of the map's map.ini that removes that module from the five kinds on this map only. The
blockers are never made; a Pilot can enter a Heroic helicopter again, which is all they prevented. A match already
under way keeps the blockers it has (a save holds them); a new match has none.

All five kinds are named on every map that gets the block: the map may name only the enemy's kind, and the player
builds another."""
import re

from tools import mapfile

KINDS = ("AmericaVehicleComanche", "AirF_AmericaVehicleComanche", "Lazr_AmericaVehicleComanche",
         "SupW_AmericaVehicleComanche", "SupW_AmericaVehicleHeliTrain")
TAG = "ModuleTag_PilotEnter02"
OCL = "OCL_PilotNoCanEnterVehicleDummy"
DUMMY = "AmericaPilotNoCanEnterDummyObject"
COMMENT = "; a Heroic helicopter no longer carries 100 hidden pilot blockers, which slowed the game (tools/pilot_dummies.py)"
LINES = (COMMENT,) + tuple(line for kind in KINDS for line in (f"Object {kind}", f"  RemoveModule {TAG}", "End"))


class PilotDummiesMismatch(Exception):
    """The map.ini already changes one of the helicopter kinds."""


def _newline(text):
    return "\r\n" if text and "\r\n" in text else "\n"


def block(text):
    """The added lines, with the line endings of the map.ini text they go into."""
    nl = _newline(text)
    return nl + nl.join(LINES) + nl


def add(text):
    """map.ini text (None: the map has none) with the block at its end; text that has it already comes back as it is."""
    text = text or ""
    if block(text) in text:
        return text
    for kind in KINDS:
        if re.search(rf"(?im)^\s*Object[ \t]+{kind}(?![\w])", text):
            raise PilotDummiesMismatch(f"map.ini already changes {kind}")
    if not text:
        return block(text)
    if not text.endswith("\n"):
        text += _newline(text)
    return text + block(text)


def named(buf):
    """The helicopter kinds a decompressed map names: placed on it, in a team, or in a script."""
    found = {p.template for p in mapfile.placed(buf)}
    for team in mapfile.teams(buf).values():
        found.update(v for k, v in team.items() if k.startswith("teamUnitType"))
    for s in mapfile.iter_scripts(buf):
        for call in [c for clause in s.conditions for c in clause] + s.actions + s.else_actions:
            found.update(p.str_value for p in call.params)
    return found & set(KINDS)
