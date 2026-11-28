"""Read and write C&C Generals .big/.gib archives (BIGF format)."""
import struct


def read_entries(path):
    """Return [(name, offset, size)] for every file in the archive."""
    with open(path, "rb") as f:
        magic = f.read(4)
        if magic not in (b"BIGF", b"BIG4"):
            raise ValueError(f"{path}: not a BIG archive (magic={magic!r})")
        f.read(4)
        count, _header = struct.unpack(">II", f.read(8))
        entries = []
        for _ in range(count):
            offset, size = struct.unpack(">II", f.read(8))
            name = bytearray()
            while (c := f.read(1)) not in (b"\x00", b""):
                name += c
            entries.append((name.decode("latin-1"), offset, size))
        return entries


def read_file(path, name):
    """Return the bytes of one archived file; names match case-insensitively."""
    want = name.lower()
    for entry, offset, size in read_entries(path):
        if entry.lower() == want:
            with open(path, "rb") as f:
                f.seek(offset)
                return f.read(size)
    raise KeyError(name)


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
