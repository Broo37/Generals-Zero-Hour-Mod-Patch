"""Write a changed copy of a mission folder in the user's Maps folder: Maps\\<source>\\ is only read, Maps\\<copy>\\ gets
the map, its sidecar files (the .tga preview, the .wak wave file) under the copy's name, and map.ini.

The game finds a map as Maps\\<folder>\\<folder>.map, so every file named after the source folder is renamed; other
files (backups, udr's stray "China12 Chaos Tanka.map") are left behind."""
import os
import shutil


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
    """Write Maps\\<out_name>\\ from Maps\\<src_name>\\ and return its path. map_bytes None copies the source map as it
    is; ini_text None writes no map.ini."""
    src = os.path.join(maps, src_name)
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
