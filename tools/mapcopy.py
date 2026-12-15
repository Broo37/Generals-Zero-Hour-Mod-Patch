"""Write a changed copy of a mission folder in the user's Maps folder: Maps\\<source>\\ is only read, Maps\\<copy>\\ gets
the map, its sidecar files (the .tga preview, the .wak wave file) under the copy's name, and map.ini.

The game finds a map as Maps\\<folder>\\<folder>.map, so every file named after the source folder is renamed; other
files (backups, udr's stray "China12 Chaos Tanka.map") are left behind.

A source the user moved out of Maps (so only the fixed copy of a mission shows in the game) is read from its backup
folder next to Maps: `source_folder`."""
import os
import shutil

# Backup folders next to Maps that hold source maps the user moved out of the game's list (2026-12-15: udr's China
# Chaos Tank originals 01-03, 05, 07, 09-12, whose Lend Lease Fix / No Opinion Drain copies stay in Maps)
BACKUPS = ("Maps_backup_2026-12-15_china_tank_originals",)


def source_folder(maps, name):
    """Maps\\<name>, else the first BACKUPS folder next to Maps that holds <name>; Maps\\<name> when neither has it
    (so a missing map is still reported under Maps)."""
    top = os.path.dirname(os.path.normpath(os.path.abspath(maps)))
    for root in (maps,) + tuple(os.path.join(top, b) for b in BACKUPS):
        if os.path.isdir(os.path.join(root, name)):
            return os.path.join(root, name)
    return os.path.join(maps, name)


def map_ini_path(folder):
    """The folder's map.ini, whatever its case (China12 has Map.ini), or None."""
    return next((os.path.join(folder, f) for f in sorted(os.listdir(folder)) if f.lower() == "map.ini"), None)


def read_map_ini(folder):
    """map.ini as text with its own line endings kept (latin-1, so every byte comes back the same), or None."""
    path = map_ini_path(folder)
    if not path:
        return None
    with open(path, encoding="latin-1", newline="") as f:
        return f.read()


def write_copy(maps, src_name, out_name, map_bytes, ini_text):
    """Write Maps\\<out_name>\\ from Maps\\<src_name>\\ (or its backup, source_folder) and return its path. map_bytes
    None copies the source map as it is; ini_text None writes no map.ini."""
    src = source_folder(maps, src_name)
    dst = os.path.join(maps, out_name)
    os.makedirs(dst, exist_ok=True)
    for fn in sorted(os.listdir(src)):
        stem, ext = os.path.splitext(fn)
        if stem.lower() != src_name.lower():
            continue
        target = os.path.join(dst, out_name + ext.lower())
        if ext.lower() == ".map" and map_bytes is not None:
            with open(target, "wb") as f:
                f.write(map_bytes)
        else:
            shutil.copyfile(os.path.join(src, fn), target)
    if ini_text is not None:
        with open(os.path.join(dst, "map.ini"), "w", encoding="latin-1", newline="") as f:
            f.write(ini_text)
    return dst
