"""Read and write C&C Generals .big/.gib archives (BIGF format)."""
import functools
import struct

_MORE = 1 << 16  # bytes to read on when the header-size field falls short of the file table
_MAX_TABLE = 16 << 20  # a header-size field above this is not believed


def read_entries(path):
    """Return [(name, offset, size)] for every file in the archive."""
    with open(path, "rb") as f:
        return list(_index(f, path)[0])


def read_file(path, name):
    """Return the bytes of one archived file; names match case-insensitively (the first of equal names wins)."""
    with open(path, "rb") as f:
        hit = _index(f, path)[1].get(name.lower())
        if hit is None:
            raise KeyError(name)
        f.seek(hit[0])
        return f.read(hit[1])


def read_files(path, names):
    """{name: bytes} for several archived files, opening the archive and reading its table once."""
    with open(path, "rb") as f:
        index = _index(f, path)[1]
        out = {}
        for name in names:
            hit = index.get(name.lower())
            if hit is None:
                raise KeyError(name)
            f.seek(hit[0])
            out[name] = f.read(hit[1])
        return out


def _index(f, path):
    """Read the file table in one go; parsing is cached on the table's bytes, so a rewritten archive is re-parsed."""
    head = f.read(16)
    if head[:4] not in (b"BIGF", b"BIG4"):
        raise ValueError(f"{path}: not a BIG archive (magic={head[:4]!r})")
    if len(head) < 16:
        raise ValueError(f"{path}: header cut short")
    count, header = struct.unpack_from(">II", head, 8)
    table = f.read(header - 16 if 16 < header <= _MAX_TABLE else _MORE)
    while (parsed := _parse_table(count, table)) is None:
        more = f.read(_MORE)
        if not more:
            raise ValueError(f"{path}: file table cut short")
        table += more
    return parsed


@functools.lru_cache(maxsize=32)
def _parse_table(count, table):
    """((name, offset, size), ...) and {lower-case name: (offset, size)}, or None if `table` ends too early."""
    entries = []
    pos = 0
    for _ in range(count):
        end = table.find(b"\x00", pos + 8)
        if end < 0:
            return None
        offset, size = struct.unpack_from(">II", table, pos)
        entries.append((table[pos + 8:end].decode("latin-1"), offset, size))
        pos = end + 1
    by_name = {}
    for name, offset, size in entries:
        by_name.setdefault(name.lower(), (offset, size))
    return tuple(entries), by_name


def write_big(path, files):
    """Write {name: bytes} as a BIGF archive."""
    items = list(files.items())
    encoded = [name.encode("latin-1") for name, _ in items]
    header = 16 + sum(8 + len(n) + 1 for n in encoded)
    out = bytearray()
    offset = header
    table = bytearray()
    for (name, data), raw_name in zip(items, encoded):
        table += struct.pack(">II", offset, len(data)) + raw_name + b"\x00"
        offset += len(data)
    out += b"BIGF" + struct.pack("<I", offset) + struct.pack(">II", len(items), header) + table
    for _, data in items:
        out += data
    with open(path, "wb") as f:
        f.write(out)
