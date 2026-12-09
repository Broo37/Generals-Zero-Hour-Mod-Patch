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
- The launcher refuses .big files in subfolders and archives ending in .BIG, and treats names starting with
  '!', '340_' or '500_' as patch archives: our names start with 'V' + a number.
"""
import hashlib
import os
import re
import shutil

from tools import bigfile

GAME_DIR = r"C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
CHAOS = "Shockwave Chaos Mod"
CHAOS_VERSION = "49"
YAML = os.path.join(GAME_DIR, ".GenLauncherFolder", "GenLauncherCfg.yaml")
MOD_NAME = "Shockwave Chaos"
PREFIX = re.compile(r"^V\d{3}_", re.IGNORECASE)  # names this builder writes; only these are ever removed
MANIFEST = "Chaos for Vanguard.txt"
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


def _sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _same(src, dst):
    return os.path.exists(dst) and os.path.getsize(dst) == os.path.getsize(src) and _sha1(dst) == _sha1(src)


def _pack(loose, dst):
    """Write Chaos's loose files as one archive, names with backslashes as in Chaos's own archives."""
    files = {}
    for rel, src in sorted(loose.items(), key=lambda kv: kv[0].lower()):
        with open(src, "rb") as f:
            files[rel.replace("/", "\\")] = f.read()
    bigfile.write_big(dst, files)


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


def build(mod_dir, paths, loose, log=print):
    """Write the mod folder: numbered .big copies, one last archive holding `loose` (if any), and a manifest.
    Only files this builder wrote (V###_*.big and the loose files an older build listed) are ever removed."""
    os.makedirs(mod_dir, exist_ok=True)
    names = target_names(paths)
    packed = f"V{len(names) + 1:03d}_{LOOSE_ARCHIVE}.big" if loose else None
    wanted = {n.lower() for n in names.values()} | ({packed.lower()} if packed else set())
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
    if packed:
        dst = os.path.join(mod_dir, packed)
        tmp = dst + ".tmp"
        _pack(loose, tmp)
        if _same(tmp, dst):
            os.remove(tmp)
            log(f"same   {packed} ({len(loose)} loose files)")
        else:
            os.replace(tmp, dst)
            log(f"write  {packed} ({len(loose)} loose files)")
    with open(os.path.join(mod_dir, MANIFEST), "w", encoding="utf-8", newline="\r\n") as f:
        f.write("Shockwave Chaos for Generals Vanguard, written by build_vanguard_chaos.py.\n")
        f.write("The LAST archive in name order wins a file (the opposite of GenLauncher), so the numbers\n")
        f.write("run from GenLauncher's loser (V001) to its winner. Chaos's loose files (movies) are packed\n")
        f.write("in the last archive, because the launcher refuses a mod folder with loose files. Rebuild\n")
        f.write("after a Chaos update or after switching add-ons in GenLauncher. Delete this folder to remove it.\n\n")
        for src, name in sorted(names.items(), key=lambda kv: kv[1]):
            f.write(f"archive {name} <- {src}\n")
        for rel, src in sorted(loose.items()):
            f.write(f"packed {rel} -> {packed} <- {src}\n")
    return names
