"""Chaos for Vanguard: lay Shockwave Chaos v49 and the Chaos add-ons switched on in GenLauncher out as a
Generals Vanguard mod folder (Documents\\GeneralsX\\GeneralsZH\\Mods\\<name>).

How Vanguard reads a mod folder (verified in its source, GeneralsVanguard 083c673, 2026-12-09):
- ArchiveFileSystem::loadMods mounts every *.big under the folder (only .big, never .gib) with overwrite=TRUE,
  in filename order, each one in FRONT of what is already there: the LAST archive loaded wins a contested file.
  GenLauncher's game folder is the opposite (first archive in filename order wins), which is why Chaos and the
  add-ons use '!' prefixes. So each archive gets a number prefix that puts GenLauncher's winner last.
- Mod archives load after the game folder and Vanguard's own patch overlay, so the mod beats both.
- FileSystem::openFile reads a LOOSE file before any archive. Win32LocalFileSystem looks in the working folder
  (the mod folder, which the launcher starts the game from) and then in the game folder. A loose file left in
  the game folder (Data\\Scripts\\SkirmishScripts.scb on this PC) would beat Chaos's own; a loose copy of the
  mod's winning version in the mod folder is found first, so the builder writes one for every such clash.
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


def loose_files(game_dir, paths):
    """{relative path: bytes or source file} of loose files the mod folder needs, in its Data folder:
    - Chaos's own loose files (its movies), which GenLauncher puts in the game folder;
    - for each loose file in the game folder's Data that a mod archive also holds, the winning archive's copy,
      so the game folder's stray copy does not beat the mod."""
    chaos = os.path.join(game_dir, "GLM", CHAOS, CHAOS_VERSION)
    out = {}
    for root, _dirs, files in os.walk(os.path.join(chaos, "Data")):
        for f in files:
            full = os.path.join(root, f)
            out[os.path.relpath(full, chaos)] = full
    taken = {k.lower() for k in out}
    stray = []
    for root, _dirs, files in os.walk(os.path.join(game_dir, "Data")):
        for f in files:
            rel = os.path.relpath(os.path.join(root, f), game_dir)
            if rel.lower() not in taken:
                stray.append(rel)
    if stray:
        want = {s.lower(): s for s in stray}
        for p in genlauncher_order(paths):  # winner first
            for name, _off, _size in bigfile.read_entries(p):
                rel = want.pop(name.lower(), None)
                if rel is not None:
                    out[rel] = (p, name)
            if not want:
                break
    return out


def _sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _same(src, dst):
    return os.path.exists(dst) and os.path.getsize(dst) == os.path.getsize(src) and _sha1(dst) == _sha1(src)


def build(mod_dir, paths, loose, log=print):
    """Write the mod folder: numbered .big copies, the loose files, and a manifest. Only files this builder
    wrote before (V###_*.big and the Data files listed in the old manifest) are removed when no longer wanted."""
    os.makedirs(mod_dir, exist_ok=True)
    names = target_names(paths)
    wanted = {n.lower() for n in names.values()}
    for n in os.listdir(mod_dir):
        full = os.path.join(mod_dir, n)
        if os.path.isfile(full) and PREFIX.match(n) and n.lower() not in wanted:
            log(f"remove {n} (no longer switched on)")
            os.remove(full)
    old = os.path.join(mod_dir, MANIFEST)
    if os.path.exists(old):
        with open(old, encoding="utf-8") as f:
            for line in f:
                if line.startswith("loose ") and line[6:].strip().lower() not in {k.lower() for k in loose}:
                    stale = os.path.join(mod_dir, line[6:].strip())
                    if os.path.isfile(stale):
                        log(f"remove {line[6:].strip()}")
                        os.remove(stale)
    for src, name in sorted(names.items(), key=lambda kv: kv[1]):
        dst = os.path.join(mod_dir, name)
        if _same(src, dst):
            log(f"same   {name}")
            continue
        log(f"copy   {name}")
        shutil.copyfile(src, dst)
        if not _same(src, dst):
            raise VanguardMismatch(f"{dst}: copy does not match {src}")
    for rel, src in sorted(loose.items()):
        dst = os.path.join(mod_dir, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if isinstance(src, tuple):
            data = bigfile.read_file(*src)
            if os.path.exists(dst):
                with open(dst, "rb") as f:
                    if f.read() == data:
                        continue
            log(f"write  {rel} (from {os.path.basename(src[0])})")
            with open(dst, "wb") as f:
                f.write(data)
        elif not _same(src, dst):
            log(f"copy   {rel}")
            shutil.copyfile(src, dst)
    with open(old, "w", encoding="utf-8", newline="\r\n") as f:
        f.write("Shockwave Chaos for Generals Vanguard, written by build_vanguard_chaos.py.\n")
        f.write("The LAST archive in name order wins a file (the opposite of GenLauncher), so the numbers\n")
        f.write("run from GenLauncher's loser (V001) to its winner. Rebuild after a Chaos update or after\n")
        f.write("switching add-ons in GenLauncher. Delete this folder to remove it.\n\n")
        for src, name in sorted(names.items(), key=lambda kv: kv[1]):
            f.write(f"archive {name} <- {src}\n")
        for rel, src in sorted(loose.items()):
            f.write(f"loose {rel}\n")
    return names
