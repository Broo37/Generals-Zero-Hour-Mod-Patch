"""Contra Cameo Names: Cameo Names on Contra X (10.0.2 Beta 2 Patch 1), drawn on the pictures of Contra's HD Cameos
add-on (docs/superpowers/specs/2026-12-03-contra-cameo-names-design.md).

`Contra` gives Cameo Names' build_files the same members as its Chaos reader (ini, strings, kind, picture,
generals_str, command_button_ini), read from Contra's archives the way the game reads them:
- the game keeps the copy of a file from the first archive by lower-case name (FileSystem.cpp; "!!" before "!"), so
  HD Cameos' and Patch 1's INI files replace Contra's main ones, and Zero Hour's INIZH.big comes last;
- only Data\\INI files count: Patch 1 also carries challenge maps' own map.ini, which the game reads for that map
  alone (read as global INI it turns 62 Boss objects into one-line stubs);
- Data\\INI\\Default\\X.ini is read before Data\\INI\\X.ini, so the main file wins.
Contra's and the game's archives are only read, never written.
"""
import collections
import os
import re

from tools import bigfile
from tools import cameo_names as cn
from tools import tooltip_marks

INI_DIR = "data\\ini\\"
DEFAULT_DIR = INI_DIR + "default\\"
COMMAND_BUTTON_INI = "Data\\INI\\CommandButton.ini"


# Contra's own number lines (user's pick 2026-12-03, "Correct Contra's line"): where its text already states a power's
# countdown or a building's power, that line gets the real number and no second line is added
# any case: Contra writes "Power supplied: 60" on the Super Power Plant; its own spelling is kept
COUNTDOWN = re.compile(r"Countdown Timer:\s*(\d+):(\d\d)", re.I)
POWER_LINE = re.compile(r"Power (Required|Supplied):\s*(\d+)", re.I)


def countdown_text(ms):
    """A ReloadTime in Contra's countdown format, always m:ss ("0:30", "5:00", "10:00")."""
    whole = int(ms / 1000 + 0.5)
    return f"{whole // 60}:{whole % 60:02d}"


def _swap_number(text, m, group, value):
    return text[:m.start(group)] + value + text[m.end(group):]


def fix_countdown(text, ms):
    """(text, Contra states a countdown): its one "Countdown Timer: m:ss" set to the power's real ReloadTime. Two or
    more (a normal and an upgraded time), or no usable ReloadTime, leave the text as written."""
    found = list(COUNTDOWN.finditer(text))
    if len(found) != 1 or not ms or ms <= 0:
        return text, bool(found)
    m = found[0]
    return text[:m.start(1)] + countdown_text(ms) + text[m.end(2):], True


def fix_power(text, power):
    """(text, Contra states power): its one "Power Required: N" / "Power Supplied: N" set to the size of the object's
    signed power ("-4" / "+5", as numbers() gives it), only when the word agrees with the sign (Required uses power,
    Supplied makes it). None (0, unknown, variations disagreeing) or several lines leave the text as written."""
    found = list(POWER_LINE.finditer(text))
    if len(found) != 1 or power is None:
        return text, bool(found)
    m, n, word = found[0], int(power), found[0].group(1).lower()
    if (word == "required" and n < 0) or (word == "supplied" and n > 0):
        return _swap_number(text, m, 2, str(abs(n))), True
    return text, True


def ini_archives(contra_dir, hd_gib, game_dir):
    """The archives that hold Contra's INI files, in the order the game keeps a file from: every .gib of Contra's
    folder and the HD Cameos gib, by lower-case name, then Zero Hour's INIZH.big."""
    gibs = [os.path.join(contra_dir, f) for f in os.listdir(contra_dir) if f.lower().endswith(".gib")]
    if hd_gib:
        gibs.append(hd_gib)
    return sorted(gibs, key=lambda p: os.path.basename(p).lower()) + [os.path.join(game_dir, "INIZH.big")]


def ini_load_order(keys):
    """Lower-case Data\\INI paths in parse order: Data\\INI\\Default\\ files first, then the rest, each sorted."""
    return sorted(keys, key=lambda k: (not k.startswith(DEFAULT_DIR), k))


class Contra(cn.Chaos):
    """Read-only view of Contra on top of Zero Hour, with HD Cameos' picture definitions when `hd_gib` is given.
    kind() and picture() are Chaos's: pictures come from Contra's archives, then Zero Hour's, then Generals'."""

    TITLE = "Contra Cameo Names"    # the generated INI files' title comment
    SELECT_ALL_AS_UNITS = True      # side strip "select all <unit>" buttons: the unit's icon, badge and numbers
    INLINE_STRONG_WEAK_OK = True    # 9 Strong/Weak inside a sentence stay unmarked (marks go at line starts)

    def __init__(self, contra_dir, hd_gib, game_dir):
        self.contra_dir, self.hd_gib = contra_dir, hd_gib
        self._ini_archives = ini_archives(contra_dir, hd_gib, game_dir)
        files = {}
        for arc in self._ini_archives:
            for name, _offset, _size in bigfile.read_entries(arc):
                key = name.lower()
                if key.startswith(INI_DIR) and key.endswith(".ini") and key not in files:
                    files[key] = (arc, name)
        self.ini_files = files
        self.ini = cn.parse_ini(bigfile.read_file(a, n).decode("latin-1")
                                for a, n in (files[k] for k in ini_load_order(files)))
        self.strings = cn.str_entries(self.generals_str().decode("latin-1"))
        generals = os.path.join(os.path.dirname(os.path.abspath(game_dir)), "Command and Conquer Generals")
        self._dirs = (contra_dir, game_dir) + ((generals,) if os.path.isdir(generals) else ())
        self._arch, self._sheets = None, {}
        self.corrections = collections.Counter()

    def adjust_tip(self, d, text, lines):
        """(text, lines) for a button with CommandButton fields `d`, its tooltip text (None: no DescriptLabel) and
        Cameo Names' lines for it. A power button whose text states a countdown gets it corrected and no Cooldown
        line; a unit's button (build or select-all) whose text states power gets it corrected and no Power in the top
        line. Each changed text counts in self.corrections."""
        if text is None:
            return text, lines
        power = cn._power(d)
        if power:
            new, stated = fix_countdown(text, cn._number(cn._first(self.ini["SpecialPower"], power, "ReloadTime")))
            if not stated:
                return text, lines
            if new != text:
                self.corrections["Countdown Timer"] += 1
            return new, [line for line in lines if not line.startswith("Cooldown ")]
        unit = cn.unit_object(self, d)
        if unit:
            new, stated = fix_power(text, cn.numbers(self, unit).get("Power"))
            if not stated:
                return text, lines
            if new != text:
                self.corrections["Power"] += 1
            return new, cn.numbers_lines(self, unit, without=("Power",), capacity=True)
        return text, lines

    def command_button_ini(self):
        """The Data\\INI\\CommandButton.ini the game keeps (Patch 1's)."""
        for arc in self._ini_archives:
            if any(n.lower() == COMMAND_BUTTON_INI.lower() for n, _o, _s in bigfile.read_entries(arc)):
                return bigfile.read_file(arc, COMMAND_BUTTON_INI)
        raise FileNotFoundError(f"no Contra archive holds {COMMAND_BUTTON_INI}")

    def generals_str(self):
        """Raw Data\\Generals.str of the Contra archive the game reads it from (the Original English hotkeys)."""
        return bigfile.read_file(tooltip_marks.source_archive(self.contra_dir), tooltip_marks.STR_NAME)
