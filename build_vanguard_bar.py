"""Chaos Vanguard Bar: Generals Vanguard's own bottom bar (its sharp Control Bar Pro) while playing Shockwave Chaos.

For our Vanguard build only. Vanguard ships Control Bar Pro for plain Zero Hour in its patch folder, with 4096-wide
bar art, but a mod's files beat the patch folder's, so with Chaos the bar is Chaos's own, or the 2048-wide Shockwave
edition of Control Bar Pro when that add-on is on. This add-on carries Vanguard's bar files into the mod so they win:

- the bar layouts (Window\\ControlBar.wnd, the three powers side bars, the promotion screen, the diplomacy box),
  which name the same windows as Chaos's own (checked here, the build stops when they stop matching);
- Vanguard's list of bar themes (ControlBarScheme.ini), plus a theme for the three Chaos generals plain Zero Hour
  does not have: each gets its faction's theme.

The bar art and its picture lists stay in Vanguard's patch folder, where no Chaos file contests them. So this add-on
does nothing useful under GenLauncher, and it replaces "Ctrl Bar Pro": never switch both on.

    python -I build_vanguard_bar.py          -> dist\\!!!!!ChaosVanguardBar.gib
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import bigfile  # noqa: E402

GAME_DIR = r"C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
CHAOS_DIR = os.path.join(GAME_DIR, "GLM", "Shockwave Chaos Mod", "49")
VANGUARD_BAR = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "GeneralsVanguard", "GeneralsXPatch",
                            "340_ControlBarProZH.big")
OUT = os.path.join("dist", "!!!!!ChaosVanguardBar.gib")

SCHEME = "Data\\INI\\ControlBarScheme.ini"
LAYOUTS = (
    "Window\\ControlBar.wnd",
    "Window\\GenPowersShortcutBarUS.wnd",
    "Window\\GenPowersShortcutBarChina.wnd",
    "Window\\GenPowersShortcutBarGLA.wnd",
    "Window\\GeneralsExpPoints.wnd",
    "Window\\Diplomacy.wnd",
)
# a Chaos general plain Zero Hour does not have -> the side whose theme it takes
NEW_SIDES = {
    "AmericaArmorGeneral": "America",
    "ChinaSpecialWeaponsGeneral": "China",
    "GLASalvageGeneral": "GLA",
}


class VanguardBarMismatch(Exception):
    """Vanguard's or Chaos's files are not what this add-on was written against."""


_BLOCK = re.compile(r"^ControlBarScheme[ \t]+(\S+)[^\n]*\n.*?^End[ \t]*\r?\n", re.M | re.S)
_SIDE = re.compile(r"^([ \t]*Side[ \t]+)(\S+)", re.M)
_NAME = re.compile(r'NAME = "([^"]+)"')


def scheme_sides(text):
    """{side: scheme name} of a ControlBarScheme.ini."""
    out = {}
    for block in _BLOCK.finditer(text):
        side = _SIDE.search(block.group(0))
        if side:
            out[side.group(2)] = block.group(1)
    return out


def add_sides(text, new_sides):
    """`text` plus one theme per new side: a copy of its faction's theme under the new side's name."""
    have = scheme_sides(text)
    added = []
    for side, like in new_sides.items():
        if side in have:
            raise VanguardBarMismatch(f"Vanguard's bar themes already have {side}: drop it from NEW_SIDES")
        if like not in have:
            raise VanguardBarMismatch(f"Vanguard's bar themes have no {like} theme to copy for {side}")
        block = next(b.group(0) for b in _BLOCK.finditer(text) if b.group(1) == have[like])
        copy = block.replace(f"ControlBarScheme {have[like]}", f"ControlBarScheme {side}8x6", 1)
        copy, count = _SIDE.subn(lambda m: m.group(1) + side, copy, count=1)
        if count != 1 or copy == block:
            raise VanguardBarMismatch(f"could not rename the {like} theme for {side}")
        added.append(copy)
    newline = "\r\n" if "\r\n" in text else "\n"
    return text.rstrip("\r\n") + newline + newline + newline.join(added)


def window_names(wnd_bytes):
    """The named windows of a .wnd layout (the empty name some editors leave behind is not one)."""
    return {n for n in _NAME.findall(wnd_bytes.decode("latin-1")) if not n.endswith(":")}


def chaos_file(name, chaos_dir=CHAOS_DIR):
    """Chaos's own copy of a file: from the first of its archives, in name order, that holds it."""
    for archive in sorted(os.listdir(chaos_dir)):
        if archive.lower().endswith((".gib", ".big")):
            try:
                return bigfile.read_file(os.path.join(chaos_dir, archive), name)
            except KeyError:
                continue
    raise VanguardBarMismatch(f"no Chaos archive holds {name}")


def build_files(vanguard_bar=VANGUARD_BAR, chaos_dir=CHAOS_DIR):
    """{archive path: bytes} of the add-on."""
    if not os.path.isfile(vanguard_bar):
        raise VanguardBarMismatch(f"Vanguard's bar archive is missing: {vanguard_bar}")
    try:
        got = bigfile.read_files(vanguard_bar, (SCHEME,) + LAYOUTS)
    except KeyError as e:
        raise VanguardBarMismatch(f"Vanguard's bar archive has no {e.args[0]}") from None

    files = {}
    for name in LAYOUTS:
        ours, chaos = window_names(got[name]), window_names(chaos_file(name, chaos_dir))
        missing = sorted(chaos - ours)
        # Chaos's own bar keeps one plain backdrop window that Control Bar Pro replaces with its own art
        missing = [n for n in missing if n != "ControlBar.wnd:CenterBackground"]
        if missing:
            raise VanguardBarMismatch(f"{name}: Chaos uses windows Vanguard's layout lacks: {missing[:6]}")
        files[name] = got[name]

    scheme = got[SCHEME].decode("latin-1")
    chaos_sides = set(scheme_sides(chaos_file(SCHEME, chaos_dir).decode("latin-1")))
    scheme = add_sides(scheme, NEW_SIDES)
    left_out = sorted(chaos_sides - set(scheme_sides(scheme)))
    if left_out:
        raise VanguardBarMismatch(f"Chaos sides with no bar theme: {left_out}")
    files[SCHEME] = scheme.encode("latin-1")
    return files


def main():
    files = build_files()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bigfile.write_big(OUT, files)
    print(f"{OUT}: {len(files)} files, {os.path.getsize(OUT):,} bytes")


if __name__ == "__main__":
    main()
