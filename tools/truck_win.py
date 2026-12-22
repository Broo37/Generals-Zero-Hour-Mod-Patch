"""USA07: the mission ends when the GLA's buildings are gone, not only when its Command Trucks are too.

udr's "Win 01" waits until BG01 and BG02 own no faction building (the engine counts objects with KindOf STRUCTURE +
MP_COUNT_FOR_VICTORY). Chaos gives every Command Truck a hidden helper object, AmericaCommandTruckStructure, with both
kinds and an armor nothing can hurt, and udr's map gives BG01 nine GLA Command Trucks. So each truck still alive counts
as a building, and a truck that drove off the map edge (seen in a save at x = -76) can't be targeted at all: the GLA is
wiped out and the mission never ends.

`add` puts three lines at the end of the map's map.ini that take MP_COUNT_FOR_VICTORY off the helper. Nothing else on
USA07 counts buildings (the player's defeat does not), and the truck itself keeps everything it has.

map.ini is not in a save: the game reads it again from the map's own folder when a save is loaded, so a USA07 save made
before the fix gets it as well."""
import re

HELPER = "AmericaCommandTruckStructure"
MAPS = frozenset({"USA07 Chaos Laser - Unlocked"})   # udr's maps that need it; their play-as copies get it from the build
COMMENT = "; Command Trucks carry a hidden helper that counts as a building, so the GLA was never \"destroyed\" (tools/truck_win.py)"
LINES = (COMMENT, f"Object {HELPER}", "  KindOf = -MP_COUNT_FOR_VICTORY", "End")


class TruckWinMismatch(Exception):
    """The map.ini already changes the helper in some other way."""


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
    if re.search(rf"(?im)^\s*Object[ \t]+{HELPER}\b", text):
        raise TruckWinMismatch(f"map.ini already changes {HELPER}")
    if text and not text.endswith("\n"):
        text += _newline(text)
    return text + block(text)
