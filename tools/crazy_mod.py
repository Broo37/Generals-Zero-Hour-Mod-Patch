"""Crazy Mod (2008-2010, by Jordan; v0.5 + 0.55 patch) as a build source for the Crazy super tanks: Lead Beam and
Gattlinglord on Kwai's Heavy Weapons Plant (design: docs/superpowers/specs/2026-12-18-crazy-super-tanks-design.md).

Private use only (Crazy Mod's readme): its archives sit in the git-ignored sources\\crazy-mod folder and nothing read
from them is ever committed. The reader keeps every top-level INI block as raw text, so copied blocks stay byte-equal
to Crazy's except for the lines this add-on changes.
"""
import collections
import os
import re

from tools import bigfile
from tools import cameo_names as cn

ARCHIVES = ("00CrazyMod55.big", "CrazyMod.big")     # the patch sorts first in the game, so it wins
EOL = "\r\n"


class CrazyMismatch(ValueError):
    """Crazy Mod's files are missing or not as this add-on expects: nothing is written."""


Block = collections.namedtuple("Block", "kind name text")

# top-level block kinds (EA INI.cpp theTypeTable) this mod's files use
KINDS = ("Object", "ChildObject", "Weapon", "Locomotor", "FXList", "ObjectCreationList", "ParticleSystem",
         "AudioEvent", "Armor", "DamageFX", "CommandSet", "CommandButton", "MappedImage", "Upgrade", "SpecialPower",
         "Science", "MusicTrack", "DialogEvent")
_HEAD = re.compile(r"^(" + "|".join(KINDS) + r")[ \t]+(\S+)", re.I)


def _code(line):
    return re.split(r";|//", line.rstrip("\r\n"), maxsplit=1)[0]


def split_blocks(text):
    """[Block] of an INI text: a header at column 0 starts a block, which runs to the last End before the next header
    (sub-blocks stay inside). ChildObject is stored as kind 'Object'."""
    lines = text.splitlines()
    heads = [i for i, line in enumerate(lines) if _HEAD.match(_code(line))]
    out = []
    for n, i in enumerate(heads):
        stop = heads[n + 1] if n + 1 < len(heads) else len(lines)
        ends = [j for j in range(i + 1, stop) if _code(lines[j]).strip().lower() == "end"]
        if not ends:
            continue
        m = _HEAD.match(_code(lines[i]))
        kind = "Object" if m.group(1).lower() == "childobject" else m.group(1)
        out.append(Block(kind, m.group(2), EOL.join(lines[i:ends[-1] + 1]) + EOL))
    return out


class Crazy:
    """Read-only view of Crazy Mod's two archives: files (first archive wins per path), top-level INI blocks and
    Generals.str labels."""

    def __init__(self, folder):
        paths = [os.path.join(folder, a) for a in ARCHIVES]
        missing = [a for a, p in zip(ARCHIVES, paths) if not os.path.isfile(p)]
        if missing:
            raise CrazyMismatch(f"Crazy Mod sources not found in {folder}: {missing}")
        self.folder = folder
        self.files = {}
        for p in paths:
            for name, _off, _size in bigfile.read_entries(p):
                self.files.setdefault(name.lower(), (p, name))
        self.blocks = {}
        for key in sorted(k for k in self.files if k.startswith("data\\ini\\") and k.endswith(".ini")):
            for b in split_blocks(self.read(key).decode("latin-1")):
                self.blocks.setdefault((b.kind.lower(), b.name.lower()), b)
        self.strings = cn.str_entries(self.read("data\\generals.str").decode("latin-1"))

    def read(self, path):
        hit = self.files.get(path.lower())
        if hit is None:
            raise CrazyMismatch(f"Crazy Mod has no {path}")
        return bigfile.read_file(*hit)
