"""Chaos Tooltip Marks: start every "Strong vs" / "Weak vs" line of Chaos's button tooltips with "+ STRONG vs." /
"- WEAK vs.", so the two most useful lines stand out.

The marks are plain text on purpose: the engine draws a tooltip's whole description in one color, and reads
Generals.str one byte per letter (GameText.cpp translateCopy, *inbuf & 0x00FF), so only Latin-1 characters exist
there (no colors, no emoji). Everything except the marks stays byte for byte as Chaos wrote it, save one stray
quote that hid the Rebel RPD upgrade's Strong/Weak lines (user's call, 2026-11-28).
"""
import collections
import glob
import os
import re

from tools import bigfile

STRONG = "+ STRONG vs."
WEAK = "- WEAK vs."
STR_NAME = "Data\\Generals.str"

# A line start: the string's opening quote, or a \n escape (backslash + n) followed by spaces. "Strong vs" /
# "Weak vs" there, with or without its dot, becomes the mark; group 1 (quote or \n, spacing) stays. A stray quote
# just before the words is dropped: the engine ends a string at its first unescaped quote (GameText.cpp
# readToEndOfQuote), so Chaos's Rebel RPD upgrade tooltip (\n "Strong vs. ...) never showed its Strong/Weak lines.
_LINE = re.compile(r'((?:\\n|")[ ]*)(?:"[ ]*)?(Strong|Weak) vs\.?')
_ANY = re.compile(r"(?i)\b(strong|weak)\s+v(?:s|ersus)\b")
_MARK = {"Strong": STRONG, "Weak": WEAK}


def _sub(text):
    counts = collections.Counter({"Strong": 0, "Weak": 0})

    def repl(m):
        counts[m.group(2)] += 1
        return m.group(1) + _MARK[m.group(2)]
    return _LINE.sub(repl, text), counts


def mark(text):
    """Chaos's Generals.str text (decoded as Latin-1) with every Strong vs / Weak vs line marked."""
    return _sub(text)[0]


def _ours(text, m):
    word = m.group(0)
    return ((word == "STRONG vs" and text[m.start() - 2:m.start()] == "+ ")
            or (word == "WEAK vs" and text[m.start() - 2:m.start()] == "- "))


def _inline(text, start):
    """True if the words at `start` sit inside a sentence: text other than spaces since the line's start (the
    string's opening quote or a \\n escape)."""
    before = text[:start]
    escape, quote = before.rfind("\\n"), before.rfind('"')
    cut = max(escape + 2 if escape >= 0 else 0, quote + 1)
    return before[cut:].strip() != ""


def leftovers(text, inline_ok=False):
    """A short snippet for every strong/weak vs (any case, also "versus") that is not one of our marks; with
    `inline_ok`, one inside a sentence is fine (Contra: "Armed with lasers. Strong vs. vehicles and infantry.")."""
    return [text[max(0, m.start() - 20):m.end() + 20] for m in _ANY.finditer(text)
            if not _ours(text, m) and not (inline_ok and _inline(text, m.start()))]


def build_files(raw, inline_ok=False):
    """({STR_NAME: marked bytes}, Counter of marked lines). Raises ValueError if a line is left unmarked (new wording
    in a Chaos update) or nothing was marked. `inline_ok` lets a Strong/Weak inside a sentence stay unmarked (Contra,
    2026-12-03: marks go at line starts only)."""
    marked, counts = _sub(raw.decode("latin-1"))
    left = leftovers(marked, inline_ok)
    if left:
        raise ValueError("Strong/Weak vs text the marks do not cover (new wording?):\n  "
                         + "\n  ".join(repr(s) for s in left))
    if not sum(counts.values()):
        raise ValueError("no 'Strong vs' / 'Weak vs' line found in Generals.str: has Chaos changed its wording?")
    return {STR_NAME: marked.encode("latin-1")}, counts


def source_archive(chaos_dir, name=STR_NAME):
    """The Chaos archive whose copy of `name` (default Generals.str) the game reads: the first .gib holding it in load
    order. The game sorts archive names lower-case (FileSystem.cpp toPathKeyChar; retail _stricmp), so "!Shw_ini"
    comes before "!ShwAudio", and the first archive loaded keeps a file."""
    for path in sorted(glob.glob(os.path.join(chaos_dir, "*.gib")), key=lambda p: os.path.basename(p).lower()):
        if any(n.lower() == name.lower() for n, _off, _size in bigfile.read_entries(path)):
            return path
    raise FileNotFoundError(f"no archive in {chaos_dir} holds {name}")
