"""Chaos for Vanguard: lay Shockwave Chaos v49 and the Chaos add-ons switched on in GenLauncher out as a
Generals Vanguard mod folder (Documents\\GeneralsX\\GeneralsZH\\Mods\\<name>).

How Vanguard reads a mod folder (verified in its source, GeneralsVanguard 083c673, 2026-12-09):
- ArchiveFileSystem::loadMods mounts every *.big under the folder (only .big, never .gib) with overwrite=TRUE,
  in filename order, each one in FRONT of what is already there: the LAST archive loaded wins a contested file.
  GenLauncher's game folder is the opposite (first archive in filename order wins), which is why Chaos and the
  add-ons use '!' prefixes. So each archive gets a number prefix that puts GenLauncher's winner last.
- Mod archives load after the game folder and Vanguard's own patch overlay, so the mod beats both.
- FileSystem::openFile reads a LOOSE file before any archive. Win32LocalFileSystem looks in the working folder
  (the mod folder, which the launcher starts the game from) and then in the game folder.
- The launcher (0.9.93) lists a mod folder holding .big files AND loose files as "cannot start: it holds loose
  files but no game", and refuses PLAY while a loose file in the game folder would cover a mod archive's file
  ("Move them out of <game folder>"). So the mod folder gets no loose files at all: Chaos's own loose files
  (its movies; Vanguard opens movies through TheFileSystem, so an archive works) go into one last archive, and
  the ones the game folder already holds identically are left out. Loose files in the game folder that a mod
  archive also holds (Data\\Scripts\\*.scb + Scripts.ini on this PC) have to be moved out by hand.
- Vanguard always mounts its community patch (GeneralsXPatch\\500_900_CommunityPatch_CoreINI.big). It blanks the 44
  retail Data\\INI\\Object\\*.ini (0 bytes) and ships every object again in its own subfolders. When a -mod archive
  supplies a non-empty file at one of those blanked paths, INI::loadFileDirectory loads only the TOP LEVEL of
  Data\\INI\\Object (meant for retail-layout mods). Chaos supplies all 44 (mostly ';blank' stubs) and keeps 747 object
  files in subfolders, so its units vanished. vanguard_fixes() writes one last archive that empties those 44 (real
  content moves to a new name), empties or restores (the base game's copy) every patch file Chaos does not have, and
  sets again the GameData values Vanguard read before it mounted the mod (GameEngine::init loads GameData first).
- The launcher refuses .big files in subfolders and archives ending in .BIG, and treats names starting with
  '!', '340_' or '500_' as patch archives: our names start with 'V' + a number.
"""
import hashlib
import math
import os
import re
import shutil

from tools import bigfile, tip_font

GAME_DIR = r"C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
CHAOS = "Shockwave Chaos Mod"
CHAOS_VERSION = "49"
YAML = os.path.join(GAME_DIR, ".GenLauncherFolder", "GenLauncherCfg.yaml")
MOD_NAME = "Shockwave Chaos"
PREFIX = re.compile(r"^V\d{3}_", re.IGNORECASE)  # names this builder writes; only these are ever removed
MANIFEST = "Chaos for Vanguard.txt"
OWN_BASE = r"C:\dev\comrade-base"  # our own copy of what Vanguard keeps beside its exe (tools\vanguard_exe\stage.ps1)


def overlay_dir_of(own=OWN_BASE, local=os.environ.get("LOCALAPPDATA", "")):
    """The patch archives the game mounts: our own copy, or the installed Vanguard's where there is no copy."""
    ours = os.path.join(own, "GeneralsXPatch")
    return ours if os.path.isdir(ours) else os.path.join(local, "Programs", "GeneralsVanguard", "GeneralsXPatch")


OVERLAY_DIR = overlay_dir_of()
PATCH_ARCHIVE = re.compile(r"^500_.*\.big$", re.IGNORECASE)  # the community patch's rules; '!' and '340_' are art/UI
FIXES_ARCHIVE = "VanguardFixes"  # numbered after every other archive, so it wins
OBJECT_DIR = "data\\ini\\object\\"
MOVED_SUFFIX = "_ChaosForVanguard"
GAMEDATA_FIX = "Data\\INI\\Weather\\ChaosGameData.ini"  # GameEngine::init loads Data\\INI\\Weather after the mod
# GameData fields Vanguard's launcher sets per device in SagePatch.ini (GlobalData s_SagePatchFieldParseTable)
SAGEPATCH_FIELDS = {"maxcameraheight", "mincameraheight", "enforcemaxcameraheight", "keyboardscrollspeedfactor",
                    "terraindrawdistancescale", "shellmapsoundvolumescale"}
VIDEO_INI = "Data\\INI\\Video.ini"
# (slot Vanguard plays at start, slot Chaos plays its intro in): Intro.cpp plays only the EA logo movie; the sizzle
# movie needs the GX_INTRO=1 environment variable
INTRO_SLOTS = (("EALogoMovie", "Sizzle"), ("EALogoMovie640", "Sizzle640"))
# Whole-number fields that retail read with sscanf("%u"), which wraps a too-long number modulo 2^32. Vanguard reads
# whole numbers as 64 bits (std::from_chars, INIScanNumber.h) and stops loading on more.
WRAP_UNSIGNED = {"recentertime"}  # TurretAI: Chaos's HellStorm has 32 nines = 4294967295 in retail, "never"
GENLAUNCHER_MAPS = os.path.join(os.path.expanduser("~"), "Documents", "Command and Conquer Generals Zero Hour Data",
                                "Maps")
LOOSE_ARCHIVE = "ChaosLooseFiles"  # its number puts it last, so it wins, as loose files do in GenLauncher


class VanguardMismatch(Exception):
    """The installed files are not laid out the way this builder expects."""


def vanguard_mods_dir():
    """Vanguard's Mods folder. 0.9.76 renamed Documents\\GeneralsX to Documents\\GeneralsVanguard; the rename
    failed on this PC (gxlaunch.log), so use whichever holds GeneralsZH, the new name first."""
    docs = os.path.join(os.path.expanduser("~"), "Documents")
    for top in ("GeneralsVanguard", "GeneralsX"):
        zh = os.path.join(docs, top, "GeneralsZH")
        if os.path.isdir(zh):
            return os.path.join(zh, "Mods")
    raise VanguardMismatch("no Documents\\GeneralsVanguard\\GeneralsZH or Documents\\GeneralsX\\GeneralsZH: "
                           "start Vanguard once first")


def selected_addons(yaml_text, mod=CHAOS):
    """Names of the add-ons switched on in GenLauncher for `mod`. In GenLauncherCfg.yaml each entry starts at
    column 0 with '- IsSelected:'; the entry's own Name/DependenceName are indented two spaces (the nested
    ModificationVersions block is indented further and is not the on/off switch)."""
    out, section, entry = [], None, None

    def close():
        if section == "Addons" and entry and entry.get("selected") and entry.get("dep") == mod:
            out.append(entry["name"])

    for line in yaml_text.splitlines():
        m = re.match(r"^(\w+):", line)
        if m:
            close()
            section, entry = m.group(1), None
            continue
        m = re.match(r"^- IsSelected: (\w+)", line)
        if m:
            close()
            entry = {"selected": m.group(1).lower() == "true"}
            continue
        if entry is None:
            continue
        m = re.match(r"^  Name: (.*)$", line)
        if m:
            entry["name"] = m.group(1).strip()
        m = re.match(r"^  DependenceName: (.*)$", line)
        if m:
            entry["dep"] = m.group(1).strip().strip("'\"")
    close()
    return out


def chaos_archives(game_dir=GAME_DIR, addons=()):
    """Paths of Chaos's .gib archives and those of each named add-on (its one version folder)."""
    base = os.path.join(game_dir, "GLM", CHAOS)
    chaos = os.path.join(base, CHAOS_VERSION)
    paths = sorted(os.path.join(chaos, n) for n in os.listdir(chaos) if n.lower().endswith(".gib"))
    if len(paths) < 10:
        raise VanguardMismatch(f"{chaos}: expected Chaos v{CHAOS_VERSION}'s archives, found {len(paths)}")
    for name in addons:
        folder = os.path.join(base, "Addons", name)
        versions = [v for v in os.listdir(folder) if os.path.isdir(os.path.join(folder, v))]
        if len(versions) != 1:
            raise VanguardMismatch(f"{folder}: expected one version folder, found {versions}")
        vdir = os.path.join(folder, versions[0])
        gibs = [os.path.join(vdir, n) for n in os.listdir(vdir) if n.lower().endswith((".gib", ".big"))]
        if not gibs:
            raise VanguardMismatch(f"{vdir}: no archive")
        paths += sorted(gibs)
    return paths


def _stem(path):
    return os.path.splitext(os.path.basename(path))[0]


def genlauncher_order(paths):
    """Archives from GenLauncher's winner (first in the game folder's filename order) to its loser."""
    stems = [_stem(p).lower() for p in paths]
    if len(set(stems)) != len(stems):
        raise VanguardMismatch(f"two archives share a name: {sorted(stems)}")
    return sorted(paths, key=lambda p: _stem(p).lower() + ".big")


def target_names(paths):
    """{source path: name in the mod folder}. Vanguard's mod folder lets the LAST name win, so GenLauncher's
    winner gets the highest number."""
    order = genlauncher_order(paths)
    n = len(order)
    return {p: f"V{n - i:03d}_{_stem(p)}.big" for i, p in enumerate(order)}


def chaos_loose_files(game_dir):
    """{relative path: source file} of Chaos's loose files (its movies, which GenLauncher puts in the game folder)
    that the game folder does not already hold. One the game folder holds with other content would beat ours
    and make the launcher refuse the mod, so it stops the build."""
    chaos = os.path.join(game_dir, "GLM", CHAOS, CHAOS_VERSION)
    out = {}
    for root, _dirs, files in os.walk(os.path.join(chaos, "Data")):
        for f in files:
            src = os.path.join(root, f)
            rel = os.path.relpath(src, chaos)
            there = os.path.join(game_dir, rel)
            if not os.path.isfile(there):
                out[rel] = src
            elif not _same(src, there):
                raise VanguardMismatch(f"{there} differs from Chaos's {rel}; the game folder's copy would win")
    return out


def game_folder_clashes(game_dir, paths, loose=()):
    """Relative paths of loose files in the game folder that one of the archives (or `loose`) also holds: the
    game would read the game folder's file, and the launcher refuses PLAY until they are moved out."""
    names = {n.lower() for n in loose}
    for p in paths:
        names.update(e[0].replace("/", "\\").lower() for e in bigfile.read_entries(p))
    out = []
    for root, dirs, files in os.walk(game_dir):
        if root == game_dir:
            dirs[:] = [d for d in dirs if d.upper() != "GLM" and not d.startswith(".")]
        for f in files:
            rel = os.path.relpath(os.path.join(root, f), game_dir)
            if rel.lower() in names:
                out.append(rel)
    return sorted(out)


def mod_archives(mod_dir):
    """The .big files at the top of a mod folder, in Vanguard's load order."""
    return [os.path.join(mod_dir, n) for n in sorted(os.listdir(mod_dir), key=str.lower)
            if n.lower().endswith(".big") and os.path.isfile(os.path.join(mod_dir, n))]


def stray_files(mod_dir):
    """Files in the mod folder besides top-level .big and .txt ones: any of them makes the launcher list the
    mod as "cannot start: it holds loose files but no game"."""
    out = []
    for root, _dirs, files in os.walk(mod_dir):
        for f in files:
            rel = os.path.relpath(os.path.join(root, f), mod_dir)
            if os.sep in rel or not f.lower().endswith((".big", ".txt")):
                out.append(rel)
    return sorted(out)


def _winners(paths):
    """{lower-case name: (archive, name, size)}: who serves each file. `paths` in load order, the LAST one wins
    (Vanguard's mod folder)."""
    out = {}
    for p in paths:
        for name, _off, size in bigfile.read_entries(p):
            out[name.lower().replace("/", "\\")] = (p, name, size)
    return out


def _archives_in(folder):
    if not os.path.isdir(folder):
        return []
    return [os.path.join(folder, n) for n in sorted(os.listdir(folder), key=str.lower)
            if n.lower().endswith(".big") and os.path.isfile(os.path.join(folder, n))]


def _first_holders(archives):
    """{lower-case name: (archive, name)} of the first archive holding each file (game-folder rule: first wins)."""
    out = {}
    for p in archives:
        for n, _off, _size in bigfile.read_entries(p):
            out.setdefault(n.lower().replace("/", "\\"), (p, n))
    return out


def _read(holders, name):
    hit = holders.get(name.lower())
    return bigfile.read_file(*hit) if hit else None


def _base_archives(game_dir):
    """The base game's archives as GenLauncher's game sees them: Zero Hour's folder, then base Generals'."""
    return _archives_in(game_dir) + _archives_in(os.path.join(os.path.dirname(game_dir), "Command and Conquer Generals"))


def _meaningful(data):
    """Does an INI file define anything (not only comments and blanks)?"""
    for line in data.decode("latin-1").splitlines():
        if line.split(";")[0].split("//")[0].strip():
            return True
    return False


def top_level_only_triggers(paths, overlay_dir=OVERLAY_DIR):
    """Top-level Data\\INI\\Object files the mod serves non-empty at a path an overlay archive blanks (0 bytes):
    any one makes Vanguard load only the top level of Data\\INI\\Object (INI.cpp modProvidesMonolithicObjectIni)."""
    blanked = set()
    for p in _archives_in(overlay_dir):
        for name, _off, size in bigfile.read_entries(p):
            if size == 0:
                blanked.add(name.lower().replace("/", "\\"))
    out = []
    for low, (_p, name, size) in _winners(paths).items():
        rest = low[len(OBJECT_DIR):]
        if low.startswith(OBJECT_DIR) and "\\" not in rest and rest.endswith(".ini") and size > 0 and low in blanked:
            out.append(name)
    return sorted(out, key=str.lower)


def _gamedata(texts):
    """[(key, raw line)] of the GameData blocks in `texts`, in order."""
    out = []
    for text in texts:
        inside = False
        for raw in text.decode("latin-1").splitlines():
            line = raw.split(";")[0].split("//")[0].strip()
            if not line:
                continue
            if not inside:
                inside = line.split()[0] == "GameData"
            elif line == "End":
                inside = False
            elif "=" in line:
                out.append((line.split("=", 1)[0].strip().lower(), line))
    return out


def _canon(raw_line):
    """A GameData line's value with spelling differences removed: case, 50.0% = 50%, 100f = 100."""
    value = raw_line.split(";")[0].split("//")[0].split("=", 1)[1]
    out = []
    for tok in value.lower().split():
        m = re.fullmatch(r"([-+]?\d*\.?\d+)(%|f)?", tok)
        out.append(f"{float(m.group(1)):g}{'%' if m.group(2) == '%' else ''}" if m else tok)
    return " ".join(out)


def _gamedata_fix(before, chaos):
    """A GameData block with Chaos's lines for every field whose value differs from what Vanguard read."""
    def values(pairs):
        d = {}
        for key, raw in pairs:
            d.setdefault(key, []).append(_canon(raw))
        return d

    old, new = values(before), values(chaos)
    keys = [k for k in new if k not in SAGEPATCH_FIELDS and sorted(set(new[k])) != sorted(set(old.get(k, [])))]
    if not keys:
        return None
    lines = ["; Chaos for Vanguard (build_vanguard_chaos.py): Vanguard reads Data\\INI\\GameData.ini before it mounts a",
             "; mod, so it used the community patch's values. Chaos's own lines for the fields that differ are set again",
             "; here, because Data\\INI\\Weather loads after the mod. Camera fields stay Vanguard's (SagePatch.ini).",
             "GameData"]
    lines += [f"  {raw}" for key, raw in chaos if key in keys]
    lines.append("End")
    return ("\r\n".join(lines) + "\r\n").encode("latin-1")


_VIDEO_BLOCK = re.compile(rb"(?ms)^Video[ \t]+(\w+)[^\r\n]*\r?\n(.*?)^End\b")
_FILENAME = re.compile(rb"(?mi)^([ \t]*Filename[ \t]*=[ \t]*)([^\s;]+)")


def _intro_fix(video_ini):
    """Video.ini with Chaos's intro moved from the sizzle slot to the EA logo slot (which Vanguard plays) and the
    sizzle slot set to none (so GX_INTRO=1 doesn't play it twice), or None when there is nothing to move."""
    blocks = {m.group(1).lower(): m for m in _VIDEO_BLOCK.finditer(video_ini)}
    edits = []
    for logo, sizzle in INTRO_SLOTS:
        a, b = blocks.get(logo.lower().encode()), blocks.get(sizzle.lower().encode())
        fa = a and _FILENAME.search(video_ini, a.start(2), a.end(2))
        fb = b and _FILENAME.search(video_ini, b.start(2), b.end(2))
        if fa and fb and fa.group(2).lower() == b"none" and fb.group(2).lower() != b"none":
            edits += [(fa.start(2), fa.end(2), fb.group(2)), (fb.start(2), fb.end(2), b"none")]
    if not edits:
        return None
    for start, end, value in sorted(edits, reverse=True):
        video_ini = video_ini[:start] + value + video_ini[end:]
    return video_ini


POPUP_WND = "Window\\ControlBarPopupDescription.wnd"
LANGUAGE_INI = "Data\\English\\Language.ini"  # GlobalLanguage::init reads Data\\<registry language>\\Language
TOOLTIP_TEXTS = ("StaticTextName", "StaticTextCost", "StaticTextDescription")  # the boxes Vanguard sets the font of
_WND_NAME = re.compile(rb'NAME = "ControlBarPopupDescription\.wnd:(\w+)";')
_WND_FONT = re.compile(rb'FONT = NAME: "([^"\r\n]+)", SIZE: \d+, BOLD: \d+;\s*HEADERTEMPLATE = "([^"\r\n]*)";')
_UNICODE_FONT = re.compile(rb'(?mi)^[ \t]*UnicodeFontName[ \t]*=[ \t]*("[^"\r\n]*"|[^\s;]+)')


def _tooltip_font_fix(wnd, language):
    """Language.ini with UnicodeFontName set to the font the tooltip box's three text boxes name, or None when they
    keep a header template (Ctrl Bar Pro's and Chaos's take LabelSmall's Comic Sans MS) or UnicodeFontName is that font
    already. Vanguard draws the build tooltip's name, cost and description in UnicodeFontName at 12 points, whatever
    their FONT says (ControlBar.cpp overrideTooltipGadgetFont, GeneralsX issue 153), so the Tactical look's CCN Tip
    Mono, whose icons sit on Latin-1 letters, only shows through this setting."""
    names = list(_WND_NAME.finditer(wnd))
    found = {}
    for i, m in enumerate(names):
        if m.group(1).decode("latin-1") in TOOLTIP_TEXTS:
            end = names[i + 1].start() if i + 1 < len(names) else len(wnd)
            font = _WND_FONT.search(wnd, m.end(), end)
            found[m.group(1).decode("latin-1")] = (font.group(1), font.group(2)) if font else None
    if sorted(found) != sorted(TOOLTIP_TEXTS) or None in found.values():
        raise VanguardMismatch(f"{POPUP_WND}: expected a FONT and HEADERTEMPLATE in each of {TOOLTIP_TEXTS}, "
                               f"found {found}")
    own = sorted({font for font, template in found.values() if template == b"[NONE]"})
    if not own:
        return None
    if len(own) != 1 or len(set(found.values())) != 1:
        raise VanguardMismatch(f"{POPUP_WND}: its text boxes draw different fonts {found}; Vanguard draws one")
    fonts = own
    m = _UNICODE_FONT.search(language)
    if m is None:
        raise VanguardMismatch(f"{LANGUAGE_INI} has no UnicodeFontName line: Vanguard would draw the tooltip in "
                               f"Arial Unicode MS; add the line for {fonts[0].decode('latin-1')} first")
    if m.group(1).strip(b'"') == fonts[0]:
        return None
    return language[:m.start(1)] + b'"' + fonts[0] + b'"' + language[m.end(1):]


_LANGUAGE_OPEN = re.compile(rb"(?mi)^[ \t]*Language\b[^\r\n]*(\r?\n)")


def caption_font_path():
    """Where the caption font file lives: next to Mods, because the launcher refuses a mod folder with loose files."""
    return os.path.join(os.path.dirname(vanguard_mods_dir()), "Fonts", tip_font.CAPTION_FILE)


def _caption_font_fix(language, path):
    """Language.ini that also loads the font file at `path` (LocalFontFile: GlobalLanguage::init hands it to Windows'
    AddFontResource while the game runs). Vanguard draws "Building: 65%" in a hardcoded "Arial Unicode MS", then Arial,
    and never looks at DrawableCaptionFont (Drawable.cpp ResolveDrawableCaptionFont), so the only way in is a font
    with that name."""
    if re.search(r'[\s="]', path) or not path.isascii():
        raise VanguardMismatch(f"{path}: LocalFontFile cannot name a path with spaces, '=', quotes or accents")
    m = _LANGUAGE_OPEN.search(language)
    if m is None:
        raise VanguardMismatch(f"{LANGUAGE_INI} has no Language block to add the caption font to")
    return language[:m.end()] + b"  LocalFontFile = " + path.encode("ascii") + m.group(1) + language[m.end():]


def write_caption_font(log=print):
    """Write the caption font file, only when the font changed. Each build of it carries a new time stamp, so the
    bytes always differ; and once the game has loaded the file, Windows keeps it locked until the user signs out."""
    path, data = caption_font_path(), tip_font.build_caption_font()
    if os.path.exists(path):
        with open(path, "rb") as f:
            if tip_font.same_font(f.read(), data):
                log(f"same   {path}")
                return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        with open(path, "wb") as f:
            f.write(data)
    except PermissionError:
        raise VanguardMismatch(f"{path}: the caption font changed but Windows still holds the old file. Close the "
                               f"game; if it is closed, sign out of Windows and in again, then build again") from None
    log(f"write  {path}")
    return path


_TOKEN = re.compile(rb"[^\s=:,;]+")
_INT_PREFIX = re.compile(rb"-?\d+")
_REAL_PREFIX = re.compile(rb"-?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
_SUSPECT = re.compile(rb"\d{19}|[eE][-+]?\d\d")  # only lines with these can hold a number out of range
_INT64 = (-(1 << 63), (1 << 63) - 1)
_FLOAT_MAX = 3.4028234663852886e38


def _number_trouble(token):
    """'real' when Vanguard cannot read token's number even as a Real (beyond a float), 'int' when only not as a whole
    number (beyond 64 bits), else None. INIScanNumber.h: fast_float and std::from_chars refuse out-of-range values,
    reading the longest number at the start of the token, after dropping a leading '+'."""
    t = token[1:] if token[:1] == b"+" else token
    m = _REAL_PREFIX.match(t)
    if m and (abs(float(m.group())) > _FLOAT_MAX or 0 < abs(float(m.group())) < 1e-45):
        return "real"
    m = _INT_PREFIX.match(t)
    if m and not _INT64[0] <= int(m.group()) <= _INT64[1]:
        return "int"
    return None


def _number_fix(name, data):
    """data with every too-long whole number in a WRAP_UNSIGNED field written as retail read it (modulo 2^32), or
    None when nothing needs it. Any other number Vanguard cannot read raises VanguardMismatch: decide its value first."""
    if not _SUSPECT.search(data):
        return None
    out, changed = [], False
    for no, line in enumerate(data.splitlines(keepends=True), 1):
        code = line.split(b";", 1)[0]
        if not _SUSPECT.search(code):
            out.append(line)
            continue
        key = code.split(b"=", 1)[0].strip().lower().decode("latin-1") if b"=" in code else ""

        def fix(m):
            nonlocal changed
            token = m.group()
            trouble = _number_trouble(token)
            if trouble is None:
                return token
            if trouble == "int" and key in WRAP_UNSIGNED:
                t = token.lstrip(b"+")
                digits = _INT_PREFIX.match(t).group()
                changed = True
                return str(int(digits) % (1 << 32)).encode() + t[len(digits):]
            raise VanguardMismatch(f"{name} line {no}: {token.decode('latin-1')} is a number Vanguard cannot read "
                                   f"(field '{key}'); work out what retail read and add a rule")
        out.append(_TOKEN.sub(fix, code) + line[len(code):])
    return b"".join(out) if changed else None


# Flat bullets. Vanguard runs 60 logic ticks a second (generals-stderr.log "[GXFPS] ... tick=60"), retail 30. INI speeds
# are per second and become per tick (INI::parseVelocityReal), so at 60 a projectile covers half as much per tick.
# DumbProjectileBehavior::calcFlightPath cuts its flight, a Bezier curve whose two middle control points stand
# FirstHeight and SecondHeight above the higher end (or the highest ground between), into ceil(length / speed per
# tick) points (BezierSegment::getSegmentPoints, t = i/(n-1)) and moves one point per tick. Chaos fires most bullets
# as invisible projectiles lobbed 300 above both ends at WeaponSpeed 9999: at 30 ticks a shot is 2 points, the gun and
# the target, so the lob never shows; at 60 it is 3 or 4, one or two of them about 200 up, and Vanguard draws the
# bullet flying into the sky and back down (seen 2026-12-11: a Rebel shooting a Battlemaster). The damage is not
# affected. Such projectiles get FirstHeight and SecondHeight 0, so they fly straight, as GenLauncher draws them.
TICKS_GENLAUNCHER, TICKS_VANGUARD = 30, 60
SHORT_SHOT = 60.0  # distance of the test shot (or the weapon's range, if shorter)
SHOT_STEP = 25.0  # longer test shots, up to the weapon's range
MUZZLE_Z, TARGET_Z = 10.0, 5.0  # flat ground: a gun barrel's height, a tank's middle
SKY = 40.0  # a drawn point this far above the higher end is "in the sky"
# lobs that are bullets by the rule but stay: Railgun Artillery's beam, whose arc GenLauncher draws too at its 600
# range, and the player likes it (2026-12-11)
KEEP_ARCS = {"lazr_railgunbeam"}
FLAT_NOTE = "; Chaos for Vanguard: flat bullet, was "
_OBJ_HEADER = re.compile(r"^[ \t]*(Object|ChildObject|ObjectReskin)[ \t]+([^\s;]+)(?:[ \t]+([^\s;]+))?", re.I)
_WEAPON_HEADER = re.compile(r"^[ \t]*Weapon[ \t]+([^\s;=]+)[ \t]*(?:;.*)?$", re.I)
_DUMB = re.compile(r"^[ \t]*Behavior[ \t]*=[ \t]*DumbProjectileBehavior\b", re.I)
_HEIGHT = re.compile(r"^([ \t]*(?:First|Second)Height[ \t]*=[ \t]*)([^\s;]+)", re.I)
_NUMBER = re.compile(r"[-+]?\d*\.?\d+")


def lob_heights(distance, lob, speed_per_tick):
    """Heights of the points a DumbProjectile is drawn at, one per logic tick, for a shot `distance` long over flat
    ground: the first at the gun, the last at the target. lob = (FirstHeight, SecondHeight, FirstPercentIndent,
    SecondPercentIndent as a fraction)."""
    first, second, in1, in2 = lob
    top = max(MUZZLE_Z, TARGET_Z)
    ctrl = ((0.0, MUZZLE_Z), (distance * in1, top + first), (distance * in2, top + second), (distance, TARGET_Z))

    def at(t):
        u = 1 - t
        return tuple(u ** 3 * a + 3 * u * u * t * b + 3 * u * t * t * c + t ** 3 * d for a, b, c, d in zip(*ctrl))

    curve = [at(i / 256) for i in range(257)]
    length = sum(math.dist(a, b) for a, b in zip(curve, curve[1:]))
    n = max(1, math.ceil(length / speed_per_tick)) if speed_per_tick > 0 else 1
    return [at(i / (n - 1))[1] for i in range(n)] if n > 1 else [MUZZLE_Z]


def _code(line):
    return line.split(";")[0].split("//")[0].strip()


def _number(value, default):
    m = _NUMBER.match(value.strip()) if value else None
    return float(m.group()) if m else default


def _weapons(texts):
    """[{field lower: value}] of every Weapon block in `texts` ({name: latin-1 text})."""
    out = []
    for text in texts.values():
        fields = None
        for line in text.splitlines():
            code = _code(line)
            if fields is None:
                if code and _WEAPON_HEADER.match(line.split(";")[0]):
                    fields = {}
            elif code.lower() == "end":
                out.append(fields)
                fields = None
            elif "=" in code:
                key, value = code.split("=", 1)
                fields[key.strip().lower()] = value.strip()
    return out


def _projectile_defs(texts):
    """{object name lower: [(file, name, parent, (start, end) of its DumbProjectileBehavior block or None,
    {field lower: value} of that block)]}: every Object / ChildObject / ObjectReskin in `texts` ({name: latin-1 text}).
    An object runs to the next object header (some Chaos files put a nested End in column 0)."""
    out = {}
    for file, text in texts.items():
        heads = []
        pos = 0
        for line in text.splitlines(keepends=True):
            m = _OBJ_HEADER.match(line.split(";")[0])
            if m and "=" not in line.split(";")[0]:
                heads.append((pos, m))
            pos += len(line)
        for i, (start, m) in enumerate(heads):
            end = heads[i + 1][0] if i + 1 < len(heads) else len(text)
            block, fields, pos, inside = None, {}, start, None
            for line in text[start:end].splitlines(keepends=True):
                if inside is None and block is None and _DUMB.match(line):
                    inside = pos
                elif inside is not None:
                    code = _code(line)
                    if code.lower() == "end":
                        block, inside = (inside, pos + len(line)), None
                    elif "=" in code:
                        key, value = code.split("=", 1)
                        fields[key.strip().lower()] = value.strip()
                pos += len(line)
            name, parent = m.group(2), m.group(3) if m.group(1).lower() != "object" else None
            out.setdefault(name.lower(), []).append((file, name, parent, block, fields))
    return out


def _lob(fields):
    pct = lambda v: _number((v or "0").rstrip("%"), 0.0) / 100  # noqa: E731
    return (_number(fields.get("firstheight"), 0.0), _number(fields.get("secondheight"), 0.0),
            pct(fields.get("firstpercentindent")), pct(fields.get("secondpercentindent")))


def _bullet_lob(weapon, lob):
    """(hidden, sky) for `weapon` firing `lob`: hidden = 30 ticks draw a short shot (SHORT_SHOT, or the weapon's range
    if shorter) at the gun and the target only; sky = at some distance up to the weapon's range (every SHOT_STEP) 30
    ticks hide the lob but 60 draw a point in the sky."""
    rng = _number(weapon.get("attackrange"), 0.0)
    short = min(SHORT_SHOT, rng) if rng > 0 else SHORT_SHOT
    top = _number(weapon.get("weaponspeed"), 999999.0 * TICKS_GENLAUNCHER)
    scaled = (weapon.get("scaleweaponspeed") or "no").lower().startswith("y")
    low, slow = _number(weapon.get("minimumattackrange"), 0.0), _number(weapon.get("minweaponspeed"), 0.0)

    def speed(distance):  # DumbProjectileBehavior::projectileFireAtObjectOrPosition, ScaleWeaponSpeed
        if scaled and rng > low:
            return (distance - low) / (rng - low) * (top - slow) + slow
        return top

    def hidden_at(distance):
        return len(lob_heights(distance, lob, speed(distance) / TICKS_GENLAUNCHER)) <= 2

    def sky_at(distance):
        middle = lob_heights(distance, lob, speed(distance) / TICKS_VANGUARD)[1:-1]
        return max(middle, default=0.0) > max(MUZZLE_Z, TARGET_Z) + SKY

    if not hidden_at(short):
        return False, False
    distance = short
    while distance <= max(rng, short) and hidden_at(distance):
        if sky_at(distance):
            return True, True
        distance += SHOT_STEP
    return True, False


def flat_bullet_fix(files):
    """{file name: new bytes} that flatten every bullet lob 30 ticks never draw but 60 draw in the sky.
    files = {name lower: (name, bytes)}: every INI file as Vanguard will read it (the fixes included). A projectile is
    a bullet when every weapon firing it hides its lob at 30 ticks on a short shot, and it is flattened when a weapon
    shows it in the sky at 60 on a shot 30 still draw flat (_bullet_lob), unless KEEP_ARCS names it. Objects are looked
    for under Data\\INI only (a map.ini can't be changed here); weapons everywhere."""
    texts = {name: data.decode("latin-1") for name, data in files.values() if data}
    data_ini = {n: t for n, t in texts.items() if n.lower().startswith("data\\ini\\")}
    defs = _projectile_defs(data_ini)
    fired = {}
    for weapon in _weapons(texts):
        proj = (weapon.get("projectileobject") or "").split()[0:1]
        if proj and proj[0].lower() in defs:
            fired.setdefault(proj[0].lower(), []).append(weapon)
    edits = {}  # file: [(start, end) of a DumbProjectileBehavior block]
    for low, weapons in sorted(fired.items()):
        if low in KEEP_ARCS:
            continue
        file, name, parent, block, fields = defs[low][-1]
        own = block is not None
        seen = {low}
        while block is None and parent and parent.lower() in defs and parent.lower() not in seen:
            seen.add(parent.lower())
            _f, _n, parent, block, fields = defs[parent.lower()][-1]
        if block is None:
            continue
        lob = _lob(fields)
        if lob[0] == 0 and lob[1] == 0:
            continue
        checks = [_bullet_lob(w, lob) for w in weapons]
        if not (all(h for h, _s in checks) and any(s for _h, s in checks)):
            continue
        if len(defs[low]) != 1:
            raise VanguardMismatch(f"{name} is defined {len(defs[low])} times ({[d[0] for d in defs[low]]}): "
                                   f"decide which to flatten first")
        if not own:
            raise VanguardMismatch(f"{name} inherits its lob from {sorted(seen - {low})}: flattening that would change "
                                   f"every object built on it; decide by hand first")
        edits.setdefault(file, []).append(block)
    out = {}
    for file, blocks in edits.items():
        text = texts[file]
        for start, end in sorted(blocks, reverse=True):
            lines = text[start:end].splitlines(keepends=True)
            for i, line in enumerate(lines):
                m = _HEIGHT.match(line)
                if m and _number(m.group(2), 0.0) != 0:
                    lines[i] = line[:m.end(1)] + "0 " + FLAT_NOTE + m.group(2) + line[m.end(2):]
            text = text[:start] + "".join(lines) + text[end:]
        out[file] = text.encode("latin-1")
    return out


def flat_bullets_in(fixes):
    """Names of the projectiles flat_bullet_fix flattened in `fixes`, sorted."""
    out = set()
    note = FLAT_NOTE.encode("latin-1")
    for data in fixes.values():
        if note not in data:
            continue
        text = data.decode("latin-1")
        for found in _projectile_defs({"": text}).values():
            for _f, name, _p, block, _fields in found:
                if block and FLAT_NOTE in text[block[0]:block[1]]:
                    out.add(name)
    return sorted(out, key=str.lower)


def describe_fixes(fixes, paths):
    """{'emptied', 'moved', 'edited' (a Chaos file, changed), 'restored' (the base game's copy of a community patch
    file Chaos lacks), 'gamedata'}: lists of fix names, sorted."""
    chaos = _winners(paths)
    out = {k: [] for k in ("emptied", "moved", "edited", "restored", "gamedata")}
    for n in sorted(fixes, key=str.lower):
        if n == GAMEDATA_FIX:
            kind = "gamedata"
        elif not fixes[n]:
            kind = "emptied"
        elif n.lower().endswith(MOVED_SUFFIX.lower() + ".ini"):
            kind = "moved"
        elif n.lower().replace("/", "\\") in chaos:
            kind = "edited"
        else:
            kind = "restored"
        out[kind].append(n)
    return out


def vanguard_fixes(game_dir, overlay_dir, paths):
    """{name: bytes} for one last archive that makes Vanguard load Chaos the way GenLauncher's game does:
    - every top-level Data\\INI\\Object file that makes Vanguard skip the subfolders becomes empty; real content
      moves to <name>_ChaosForVanguard.ini, which sorts right after it, so the load order stays the same;
    - every file of the community patch archive that Chaos does not have becomes the base game's copy, or empty
      when the base game has none (the patch's split objects would define Chaos's objects a second time);
    - GameData lines Chaos sets differently from what Vanguard read before the mod (GAMEDATA_FIX);
    - Chaos's intro moved to the movie slot Vanguard plays at start (_intro_fix);
    - the tooltip font an add-on's tooltip box names, as UnicodeFontName (_tooltip_font_fix), and with the Tactical look's
      font the same letters for "Building: 65%" (_caption_font_fix);
    - bullet lobs Vanguard's 60 ticks would draw in the sky, flattened (flat_bullet_fix);
    - numbers Vanguard cannot read, written as retail read them (_number_fix)."""
    order = sorted(paths, key=lambda p: target_names(paths)[p])  # Vanguard's load order of our copies
    chaos = _winners(order)
    fixes = {}
    for name in top_level_only_triggers(order, overlay_dir):
        fixes[name] = b""
        archive, real, _size = chaos[name.lower()]
        data = bigfile.read_file(archive, real)
        if _meaningful(data):
            fixes[name[:-4] + MOVED_SUFFIX + ".ini"] = data
    tops = sorted({n.lower() for n in chaos if n.startswith(OBJECT_DIR) and "\\" not in n[len(OBJECT_DIR):]}
                  | {n.lower() for n in fixes if n.lower().startswith(OBJECT_DIR)})
    for name in fixes:
        if name.lower().endswith(MOVED_SUFFIX.lower() + ".ini"):
            old = name[:-len(MOVED_SUFFIX) - 4] + ".ini"
            i, j = tops.index(old.lower()), tops.index(name.lower())
            if j != i + 1:
                raise VanguardMismatch(f"{name} would load after {tops[i + 1]}, not right after {old}")
    base = _first_holders(_base_archives(game_dir))
    overlay = _archives_in(overlay_dir)
    done = {k.lower() for k in fixes}
    for p in overlay:
        if not PATCH_ARCHIVE.match(os.path.basename(p)):
            continue
        for name, _off, _size in bigfile.read_entries(p):
            low = name.lower().replace("/", "\\")
            if low in chaos or low in done:
                continue
            original = _read(base, low)
            fixes[name.replace("/", "\\")] = original if original is not None else b""
            done.add(low)
    # GameData as Vanguard read it: game folder + overlay in filename order (first wins), before the mod
    early = sorted(_archives_in(game_dir) + overlay, key=lambda p: os.path.basename(p).lower())
    early += _archives_in(os.path.join(os.path.dirname(game_dir), "Command and Conquer Generals"))
    files = ("Data\\INI\\Default\\GameData.ini", "Data\\INI\\GameData.ini")
    early = _first_holders(early)
    before = _gamedata([d for d in (_read(early, f) for f in files) if d])
    mine = []
    for f in files:
        hit = chaos.get(f.lower())
        if hit:
            mine.append(bigfile.read_file(hit[0], hit[1]))
    block = _gamedata_fix(before, _gamedata(mine))
    if block:
        if GAMEDATA_FIX.lower() in chaos or GAMEDATA_FIX.lower() in base or GAMEDATA_FIX.lower() in early:
            raise VanguardMismatch(f"{GAMEDATA_FIX} is already taken")
        fixes[GAMEDATA_FIX] = block
    hit = chaos.get(VIDEO_INI.lower())
    if hit:
        video = _intro_fix(bigfile.read_file(hit[0], hit[1]))
        if video is not None:
            fixes[hit[1].replace("/", "\\")] = video
    box, lang = chaos.get(POPUP_WND.lower()), chaos.get(LANGUAGE_INI.lower())
    if box and lang:
        language = _tooltip_font_fix(bigfile.read_file(box[0], box[1]), bigfile.read_file(lang[0], lang[1]))
        if language is not None:
            if tip_font.FAMILY.encode() in language:
                language = _caption_font_fix(language, caption_font_path())
            fixes[lang[1].replace("/", "\\")] = language
    # every INI file the mod serves (map.ini files included)
    served = {}
    by_archive = {}
    for low, (archive, real, size) in chaos.items():
        if low.endswith(".ini") and size:
            by_archive.setdefault(archive, []).append(real)
    for archive, names in by_archive.items():
        for real, data in bigfile.read_files(archive, names).items():
            served[real.replace("/", "\\")] = (archive, data)
    # bullets Vanguard's 60 ticks would draw in the sky, in the files as Vanguard will read them
    current = {name.lower(): (name, data) for name, (_archive, data) in served.items()}
    current.update((name.lower(), (name, data)) for name, data in fixes.items() if name.lower().endswith(".ini"))
    fixes.update(flat_bullet_fix(current))
    # numbers Vanguard cannot read
    fixed = {k.lower() for k in fixes}
    for real, (archive, data) in served.items():
        if real.lower() not in fixed:
            new = _number_fix(f"{os.path.basename(archive)}:{real}", data)
            if new is not None:
                fixes[real] = new
    for name in list(fixes):
        new = _number_fix(name, fixes[name]) if fixes[name] else None
        if new is not None:
            fixes[name] = new
    return fixes


def _sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _same(src, dst):
    return os.path.exists(dst) and os.path.getsize(dst) == os.path.getsize(src) and _sha1(dst) == _sha1(src)


def _write_archive(dst, files, log, what):
    """Write {name: bytes} as an archive at dst, only when it changed."""
    tmp = dst + ".tmp"
    bigfile.write_big(tmp, dict(sorted(files.items(), key=lambda kv: kv[0].lower())))
    if _same(tmp, dst):
        os.remove(tmp)
        log(f"same   {os.path.basename(dst)} ({what})")
    else:
        os.replace(tmp, dst)
        log(f"write  {os.path.basename(dst)} ({what})")


def _loose_bytes(loose):
    """Chaos's loose files as {archive name: bytes}, names with backslashes as in Chaos's own archives."""
    out = {}
    for rel, src in loose.items():
        with open(src, "rb") as f:
            out[rel.replace("/", "\\")] = f.read()
    return out


def _remove_old_loose(mod_dir, log):
    """Builds before 2026-12-09 wrote loose files (listed as 'loose <path>' in the manifest). Remove those, then
    any folder they leave empty; files the builder did not list stay."""
    manifest = os.path.join(mod_dir, MANIFEST)
    if not os.path.exists(manifest):
        return
    with open(manifest, encoding="utf-8") as f:
        old = [line[6:].strip() for line in f if line.startswith("loose ")]
    for rel in old:
        full = os.path.join(mod_dir, rel)
        if os.path.isfile(full):
            log(f"remove {rel} (loose files are now packed)")
            os.remove(full)
    for root, _dirs, _files in sorted(os.walk(mod_dir), key=lambda t: -len(t[0])):
        if root != mod_dir and not os.listdir(root):
            os.rmdir(root)


EMOJI_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pictures", "emoji")  # Noto Emoji, LICENSE.txt
EMOJI_NAMES = ("Cost", "Strong", "Weak", "HP", "Speed", "Build", "Range", "Dmg", "Power", "Cooldown", "Research",
               "Seats", "Garrison", "Max", "Affects", "Requires")   # mapped as CCNEmoji_<Name> (GXTooltipParts.h)
EMOJI_ARCHIVE = "TooltipEmoji"
EMOJI_NOTE = "Colour pictures for the tooltips (our own Vanguard build only)"
EMOJI_TEXTURE = "Art\\Textures\\CCNEmoji.tga"
EMOJI_INI = "Data\\INI\\MappedImages\\TextureSize_512\\CCNEmoji.ini"
EMOJI_PNG = 72      # the size Noto Emoji ships its pictures in
EMOJI_CELL = 64     # one picture's cell on the sheet, four to a row
EMOJI_SHEET = 256


HUD_EMOJI_NAMES = ("HudIncome", "HudPower", "HudCash", "HudXP")     # the player HUD's picture look (GXSpectatorHud.inl)
HUD_EMOJI_TEXTURE = "Art\\Textures\\CCNEmojiHud.tga"
HUD_EMOJI_INI = "Data\\INI\\MappedImages\\TextureSize_512\\CCNEmojiHud.ini"


# The tooltip card's own pictures (GXTooltipDraw.h): the stopwatch (Noto Emoji), the four kind marks and the crown
# (drawn here, white so the game can tint them).
CARD_EMOJI_NAMES = ("Time", "KindVehicle", "KindAircraft", "KindInfantry", "KindBuilding", "Crown")
CARD_EMOJI_TEXTURE = "Art\\Textures\\CCNEmojiCard.tga"
CARD_EMOJI_INI = "Data\\INI\\MappedImages\\TextureSize_512\\CCNEmojiCard.ini"


def _emoji_sheet(folder, names, texture, width, height):
    """(tga bytes, ini bytes) of one sheet: `names` four to a row in 64-pixel cells, see-through around each."""
    from PIL import Image
    sheet = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    ini = []
    for i, name in enumerate(names):
        path = os.path.join(folder, name + ".png")
        if not os.path.isfile(path):
            raise VanguardMismatch(f"{path}: tooltip picture missing")
        with Image.open(path) as png:
            if png.size != (EMOJI_PNG, EMOJI_PNG):
                raise VanguardMismatch(f"{path}: {png.size[0]}x{png.size[1]}, expected {EMOJI_PNG}x{EMOJI_PNG}")
            small = png.convert("RGBA").resize((EMOJI_CELL - 4, EMOJI_CELL - 4), Image.LANCZOS)
        x, y = (i % 4) * EMOJI_CELL, (i // 4) * EMOJI_CELL
        sheet.paste(small, (x + 2, y + 2))      # a see-through edge, so a neighbour never bleeds in when scaled
        ini += [f"MappedImage CCNEmoji_{name}", f"  Texture = {os.path.basename(texture)}",
                f"  TextureWidth = {width}", f"  TextureHeight = {height}",
                f"  Coords = Left:{x} Top:{y} Right:{x + EMOJI_CELL} Bottom:{y + EMOJI_CELL}", "  Status = NONE", "End", ""]
    header = (bytes([0, 0, 2]) + bytes(9) + width.to_bytes(2, "little") + height.to_bytes(2, "little")
              + bytes([32, 8]))
    rows = [sheet.crop((0, y, width, y + 1)).tobytes("raw", "BGRA") for y in range(height - 1, -1, -1)]
    return header + b"".join(rows), "\r\n".join(ini).encode("ascii")


def emoji_files(folder=EMOJI_DIR):
    """{archive name: bytes} of the pictures our own Vanguard build draws: the tooltip sheet (256x256, where the
    Tactical look has an icon letter) and the player HUD's sheet (256x64), each a 32-bit TGA with see-through, bottom
    row first, and its mapped-image names. Every other exe never asks for them."""
    tip = _emoji_sheet(folder, EMOJI_NAMES, EMOJI_TEXTURE, EMOJI_SHEET, EMOJI_SHEET)
    hud = _emoji_sheet(folder, HUD_EMOJI_NAMES, HUD_EMOJI_TEXTURE, EMOJI_SHEET, EMOJI_CELL)
    card = _emoji_sheet(folder, CARD_EMOJI_NAMES, CARD_EMOJI_TEXTURE, EMOJI_SHEET, 2 * EMOJI_CELL)
    return {EMOJI_TEXTURE: tip[0], EMOJI_INI: tip[1], HUD_EMOJI_TEXTURE: hud[0], HUD_EMOJI_INI: hud[1],
            CARD_EMOJI_TEXTURE: card[0], CARD_EMOJI_INI: card[1]}

def extra_names(paths, loose, fixes, emoji=None):
    """{"emoji": name, "loose": name, "fixes": name} of the archives after the copies: the tooltip pictures, the loose
    files, then the Vanguard fixes last."""
    out, n = {}, len(paths)
    if emoji:
        n += 1
        out["emoji"] = f"V{n:03d}_{EMOJI_ARCHIVE}.big"
    if loose:
        n += 1
        out["loose"] = f"V{n:03d}_{LOOSE_ARCHIVE}.big"
    if fixes:
        n += 1
        out["fixes"] = f"V{n:03d}_{FIXES_ARCHIVE}.big"
    return out


MOD_LIST = "gxmodlist.txt"  # read by our own Vanguard build's MODS list (GXModList.h): archive | group | name
MOD_LIST_FIELD_MAX = 96     # the engine cuts a longer field
# the optional fourth field: what the archive changes, shown under its row
MOD_NOTE = "The mod itself: generals, units, maps, sounds and menus"
LOOSE_NOTE = "Chaos's intro video and its generals' videos"
FIXES_NOTE = "Lets Vanguard load Chaos's units and rules; straight bullets; fonts"
ADDON_NOTES = {  # by GenLauncher add-on folder name, lower case
    "chaos avenger reach": "Avengers shoot down missiles out to 180 instead of 100",
    "chaos cameo names": "Names and icons on the buttons, unit numbers in tooltips",
    "chaos cameo names classic": "Names and icons on the buttons, unit numbers in tooltips (Classic look)",
    "chaos cameo names tactical": "Names and icons on the buttons, unit numbers in tooltips (Tactical look)",
    "chaos heavy weapons plant": "New building with Crazy Mod tanks and V4 Launchers; tidy China dozer menus",
    "chaos private tweaks": "Generals Challenge only: money, a truce, strike warnings, a defense checklist",
    "chaos range rings test": "Test: range rings around defenses",
    "chaos tooltip marks": "Tooltips: the + STRONG vs. and - WEAK vs. lines stand out",
    "chaos zoom out": "Camera rises to 450 (on Vanguard, Options.ini sets this instead)",
    "ctrl bar pro": "The look of the bottom control bar",
}


def _mod_list_field(text, what):
    if not text or len(text) > MOD_LIST_FIELD_MAX or not text.isascii() or not text.isprintable() or "|" in text:
        raise VanguardMismatch(f"{what}: {text!r} cannot go in {MOD_LIST} (1-{MOD_LIST_FIELD_MAX} plain ASCII "
                               f"characters, no '|')")
    return text


def mod_list_lines(paths, loose, fixes, emoji=None):
    """Lines of gxmodlist.txt, one per archive build() writes: '<archive> | <group> | <name>', and where one is known
    share one name (the list folds them into one row), an add-on's archives carry its GenLauncher folder name, and
    an archive from anywhere else its own file name."""
    mod, addons, other = [], [], []
    for src, name in sorted(target_names(paths).items(), key=lambda kv: kv[1]):
        parts = os.path.normpath(src).split(os.sep)
        if len(parts) >= 3 and parts[-3].lower() == CHAOS.lower() and parts[-2] == CHAOS_VERSION:
            mod.append((name, "Mod", f"{MOD_NAME} {CHAOS_VERSION}", MOD_NOTE))
        elif len(parts) >= 5 and parts[-4].lower() == "addons" and parts[-5].lower() == CHAOS.lower():
            addons.append((name, "Add-ons", parts[-3], ADDON_NOTES.get(parts[-3].lower(), "")))
        else:
            other.append((name, "Other", _stem(src), ""))
    extra = extra_names(paths, loose, fixes, emoji)
    if "emoji" in extra:
        addons.append((extra["emoji"], "Add-ons", "Tooltip pictures", EMOJI_NOTE))
    last = []
    if "loose" in extra:
        last.append((extra["loose"], "Fixes", "Chaos's intro and videos", LOOSE_NOTE))
    if "fixes" in extra:
        last.append((extra["fixes"], "Fixes", "Chaos for Vanguard fixes", FIXES_NOTE))
    return ["; written by build_vanguard_chaos.py for the MODS list: archive | group | name | what it changes"] + [
        _mod_list_line(*row) for row in mod + addons + other + last]


def _mod_list_line(archive, group, name, note):
    """One line of gxmodlist.txt; the note (what the archive changes) is left out when there is none."""
    fields = (archive, group, name) + ((note,) if note else ())
    return " | ".join(_mod_list_field(field, archive) for field in fields)


def _lines_for_folder(mod_dir, lines):
    """`lines` for the archives that really are in `mod_dir`. A folder built before an add-on was switched carries other
    numbers than a fresh build would give, so each archive is matched by its name after the V### number; an archive
    this builder has no name for gets no line (the list then shows its file name), and a line without its archive
    is left out."""
    known = {}
    for line in lines[1:]:
        archive, group, name, note = ([f.strip() for f in line.split("|")] + [""])[:4]
        known.setdefault(PREFIX.sub("", archive).lower(), (group, name, note))
    if not os.path.isdir(mod_dir):
        return lines
    out = [lines[0]]
    order = {group: i for i, group in enumerate(dict.fromkeys(row[0] for row in known.values()))}
    found = [(n, known[PREFIX.sub("", n).lower()]) for n in sorted(os.listdir(mod_dir), key=str.lower)
             if n.lower().endswith(".big") and PREFIX.sub("", n).lower() in known]
    for archive, (group, name, note) in sorted(found, key=lambda item: order[item[1][0]]):
        out.append(_mod_list_line(archive, group, name, note))
    return out


def write_mod_list(mod_dir, paths, loose, fixes, log=print, emoji=None):
    """Write gxmodlist.txt into the mod folder (a .txt, which the launcher accepts there), naming the archives that
    are in it now. Touches nothing else."""
    path = os.path.join(mod_dir, MOD_LIST)
    data = "\r\n".join(_lines_for_folder(mod_dir, mod_list_lines(paths, loose, fixes, emoji))).encode("ascii") + b"\r\n"
    os.makedirs(mod_dir, exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    log(f"write  {MOD_LIST}")
    return path


def build(mod_dir, paths, loose, fixes=None, log=print, emoji=None):
    """Write the mod folder: numbered .big copies, then one archive holding `loose` and one holding `fixes` (each
    only if not empty), and a manifest. Only files this builder wrote (V###_*.big and the loose files an older
    build listed) are ever removed."""
    os.makedirs(mod_dir, exist_ok=True)
    names = target_names(paths)
    extra = extra_names(paths, loose, fixes, emoji)
    wanted = {n.lower() for n in names.values()} | {n.lower() for n in extra.values()}
    for n in os.listdir(mod_dir):
        full = os.path.join(mod_dir, n)
        if os.path.isfile(full) and PREFIX.match(n) and n.lower() not in wanted:
            log(f"remove {n} (no longer wanted)")
            os.remove(full)
    _remove_old_loose(mod_dir, log)
    for src, name in sorted(names.items(), key=lambda kv: kv[1]):
        dst = os.path.join(mod_dir, name)
        if _same(src, dst):
            log(f"same   {name}")
            continue
        log(f"copy   {name}")
        shutil.copyfile(src, dst)
        if not _same(src, dst):
            raise VanguardMismatch(f"{dst}: copy does not match {src}")
    if emoji:
        _write_archive(os.path.join(mod_dir, extra["emoji"]), emoji, log, f"{len(EMOJI_NAMES)} tooltip pictures")
    if loose:
        _write_archive(os.path.join(mod_dir, extra["loose"]), _loose_bytes(loose), log, f"{len(loose)} loose files")
    if fixes:
        _write_archive(os.path.join(mod_dir, extra["fixes"]), fixes, log, f"{len(fixes)} Vanguard fixes")
    with open(os.path.join(mod_dir, MANIFEST), "w", encoding="utf-8", newline="\r\n") as f:
        f.write("Shockwave Chaos for Generals Vanguard, written by build_vanguard_chaos.py.\n")
        f.write("The LAST archive in name order wins a file (the opposite of GenLauncher), so the numbers\n")
        f.write("run from GenLauncher's loser (V001) to its winner. Chaos's loose files (movies) are packed\n")
        f.write("in one more archive, because the launcher refuses a mod folder with loose files. The last\n")
        f.write("archive holds the fixes that make Vanguard load Chaos's units (see docs/vanguard-chaos-install.md).\n")
        f.write("Rebuild after a Chaos update or after switching add-ons in GenLauncher. Delete this folder to remove it.\n\n")
        for src, name in sorted(names.items(), key=lambda kv: kv[1]):
            f.write(f"archive {name} <- {src}\n")
        if emoji:
            f.write(f"emoji {extra['emoji']}: {len(EMOJI_NAMES)} pictures for our own Vanguard build's tooltips\n")
        for rel, src in sorted(loose.items()):
            f.write(f"packed {rel} -> {extra['loose']} <- {src}\n")
        if fixes:
            kinds = describe_fixes(fixes, paths)
            f.write(f"fixes {extra['fixes']}: {len(kinds['emptied'])} files emptied, {len(kinds['moved'])} moved, "
                    f"{len(kinds['edited'])} edited, {len(kinds['restored'])} restored from the base game\n")
            for kind in ("moved", "edited", "restored"):
                for n in kinds[kind]:
                    f.write(f"{kind} {n}\n")
            flat = flat_bullets_in(fixes)
            if flat:
                f.write(f"flat bullets ({len(flat)}): {', '.join(flat)}\n")
            if GAMEDATA_FIX in fixes:
                f.write(f"gamedata {GAMEDATA_FIX}:\n")
                for line in fixes[GAMEDATA_FIX].decode("latin-1").splitlines():
                    if not line.startswith(";"):
                        f.write(f"  {line}\n")
    write_mod_list(mod_dir, paths, loose, fixes, log, emoji)
    return names


def vanguard_maps_dir():
    """Vanguard's own Maps folder, next to its Mods folder."""
    return os.path.join(os.path.dirname(vanguard_mods_dir()), "Maps")


def sync_maps(src, dst, backup, dry_run=False):
    """Bring GenLauncher's maps (src) into Vanguard's (dst): every file inside a map folder of src that dst lacks or
    holds different is copied. Our changed mission copies are written into GenLauncher's Maps, so this keeps
    Vanguard in step; it also restores files Vanguard's own first import left out (nested folders whose names
    hold square brackets lost their .map files). Nothing in dst is deleted: a file about to be replaced is first
    moved to the same place under `backup`, and maps only Vanguard has stay. Files directly in Maps (each game's own
    MapCache.ini) are left alone. Returns {"added": [...], "replaced": [...]}, relative paths, sorted."""
    done = {"added": [], "replaced": []}
    for top in sorted(os.listdir(src), key=str.lower):
        if not os.path.isdir(os.path.join(src, top)):
            continue
        for root, dirs, files in os.walk(os.path.join(src, top)):
            dirs.sort(key=str.lower)
            for name in sorted(files, key=str.lower):
                rel = os.path.relpath(os.path.join(root, name), src)
                there = os.path.join(dst, rel)
                if not os.path.exists(there):
                    done["added"].append(rel)
                elif not _same(os.path.join(src, rel), there):
                    done["replaced"].append(rel)
    if dry_run:
        return done
    for rel in done["replaced"]:
        keep = os.path.join(backup, rel)
        os.makedirs(os.path.dirname(keep), exist_ok=True)
        shutil.move(os.path.join(dst, rel), keep)
    for rel in done["added"] + done["replaced"]:
        there = os.path.join(dst, rel)
        os.makedirs(os.path.dirname(there), exist_ok=True)
        shutil.copy2(os.path.join(src, rel), there)
        if not _same(os.path.join(src, rel), there):
            raise VanguardMismatch(f"{there}: copy does not match {os.path.join(src, rel)}")
    return done


def map_folders(rels):
    """{top map folder: number of files} for the paths sync_maps returns."""
    out = {}
    for rel in rels:
        top = rel.split(os.sep, 1)[0]
        out[top] = out.get(top, 0) + 1
    return out
