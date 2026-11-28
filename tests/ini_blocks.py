"""Read top-level Weapon/Object blocks and their WeaponSets from INI text (ours and Chaos's), for comparisons."""
import functools
import re


def strip_comments(text):
    return "\n".join(re.split(r";|//", line, maxsplit=1)[0].rstrip() for line in text.splitlines())


def blocks(text, kind):
    """{name: [body lines]} for every top-level '<kind> <name>' block; a block ends at the first 'End' in column 0."""
    out, lines, i = {}, strip_comments(text).splitlines(), 0
    while i < len(lines):
        m = re.match(rf"{kind}\s+(\S+)\s*$", lines[i])
        if not m:
            i += 1
            continue
        j = i + 1
        while j < len(lines) and lines[j].rstrip() != "End":
            j += 1
        out[m.group(1)] = lines[i + 1:j]
        i = j + 1
    return out


def fields(lines):
    """[(key, value)] of 'key = value' lines, whitespace normalised, in order."""
    out = []
    for line in lines:
        if "=" in line:
            k, v = line.split("=", 1)
            out.append((k.strip(), " ".join(v.split())))
    return out


def weapon_sets(lines):
    """Each WeaponSet sub-block of an Object body, as its fields."""
    sets, cur = [], None
    for line in lines:
        t = line.strip()
        if t == "WeaponSet":
            cur = []
        elif t == "End" and cur is not None:
            sets.append(fields(cur))
            cur = None
        elif cur is not None:
            cur.append(line)
    return sets


@functools.lru_cache(maxsize=None)
def chaos_ini_text():
    """All of Chaos's INI files in one string (Weapon.ini, Object\\*.ini, ...)."""
    from tests.paths import CHAOS_INI_GIB
    from tools import bigfile
    names = [e[0] for e in bigfile.read_entries(CHAOS_INI_GIB) if e[0].lower().endswith(".ini")]
    return "\n".join(bigfile.read_file(CHAOS_INI_GIB, n).decode("latin-1") for n in names)


def renamed(sets, names):
    """WeaponSets with weapon names swapped by the {old: new} map."""
    out = []
    for ws in sets:
        out.append([(k, " ".join(names.get(t, t) for t in v.split()) if k == "Weapon" else v) for k, v in ws])
    return out
