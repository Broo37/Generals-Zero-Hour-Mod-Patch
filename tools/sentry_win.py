"""GLA04: the mission ends when the USA base is gone, also when one of its sentry guns stands off the map.

udr's "Player Win" waits until American_Air_Force owns no building at all (PLAYER_HAS_N_OR_FEWER_BUILDINGS 0; the
engine counts every object with KindOf STRUCTURE). udr's map buys Sentry Gun Defense on the Strategy Center "Sexy
Strat", and Chaos then lays a ring of ten AmericaPopoSentryGunStructure around it. That Strategy Center stands at the
west edge, so one gun of the ring lands past it (seen in a save at x = -11; the map starts at 0). Nothing can target or
hit an object off the map: the base is wiped out and the mission never ends.

`add` puts three lines at the end of the map's map.ini that take STRUCTURE off the gun, so the guns stop counting. They
still stand, shoot and die as before. Nothing else on GLA04 counts buildings.

map.ini is not in a save: the game reads it again from the map's own folder when a save is loaded, so a GLA04 save made
before the fix gets it as well."""
import re

GUN = "AmericaPopoSentryGunStructure"
MAPS = frozenset({"GLA04 Chaos Stealth Ver2"})   # udr's maps that need it; their play-as copies get it from the build
COMMENT = "; a Strategy Center's sentry gun past the map edge counted as a building, so the USA base was never \"destroyed\" (tools/sentry_win.py)"
LINES = (COMMENT, f"Object {GUN}", "  KindOf = -STRUCTURE", "End")


class SentryWinMismatch(Exception):
    """The map.ini already changes the gun in some other way."""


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
    if re.search(rf"(?im)^\s*Object[ \t]+{GUN}\b", text):
        raise SentryWinMismatch(f"map.ini already changes {GUN}")
    if text and not text.endswith("\n"):
        text += _newline(text)
    return text + block(text)
