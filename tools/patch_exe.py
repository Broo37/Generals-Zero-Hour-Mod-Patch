"""Engine fixes byte-patched into GenLauncher's modded.exe (design: docs/superpowers/specs/2026-11-29-exe-patch-design.md).

overlord  W3DOverlordTankDraw / W3DOverlordTruckDraw copy the vehicle's colour-tint envelope to its rider without
          checking that the vehicle has one (EA's W3DOverlordAircraftDraw does check): crash 2026-11-28 14:02. Each
          draw's `mov eax,[esi+68h] / test eax,eax / je skip` jumps instead into the nop padding after the same
          function, which repeats it and adds `jecxz skip` (ECX = the vehicle's envelope) before going on to the copy.
4gb       IMAGE_FILE_LARGE_ADDRESS_AWARE, so the 32-bit game may use 4 GB on 64-bit Windows (room for dxvk.conf's
          d3d9.textureMemory = 0).

Only GenLauncher's modded.exe (EXPECTED_SHA256) is accepted. A file that already carries some of these edits is
turned back into the original first, so patching is repeatable and `original()` is an undo.
"""
import collections
import hashlib
import struct

EXPECTED_SHA256 = "4EA7E86BAFFBC94946F6E2F89F698812159B34B89876822DE329AF19BC28C887"

Edit = collections.namedtuple("Edit", "where old new")  # where: an exe address, or "characteristics" (PE header)
Draw = collections.namedtuple("Draw", "site cave skip copy")


class PatchError(Exception):
    pass


# addresses read from modded.exe with Capstone, 2026-11-29 (spec table)
DRAWS = {
    "tank": Draw(site=0x7C048D, cave=0x7C0503, skip=0x7C04EE, copy=0x7C0494),
    "truck": Draw(site=0x7C21FD, cave=0x7C2273, skip=0x7C225E, copy=0x7C2204),
}
_LOAD_TEST = bytes.fromhex("8B4668 85C0")  # mov eax,[esi+68h] (rider's envelope); test eax,eax
_NOPS = 13  # nop padding after each draw function


def _rel8(next_ip, target):
    r = target - next_ip
    if not -128 <= r <= 127:
        raise ValueError(f"short jump from {next_ip:#x} to {target:#x} out of reach")
    return struct.pack("<b", r)


def _overlord(d):
    old_site = _LOAD_TEST + b"\x74" + _rel8(d.site + 7, d.skip)  # je skip
    new_site = b"\xEB" + _rel8(d.site + 2, d.cave) + b"\x90" * 5  # jmp short cave
    new_cave = (_LOAD_TEST
                + b"\x74" + _rel8(d.cave + 7, d.skip)  # je skip     rider has no envelope
                + b"\xE3" + _rel8(d.cave + 9, d.skip)  # jecxz skip  vehicle has no envelope (the crash)
                + b"\xEB" + _rel8(d.cave + 11, d.copy))  # jmp copy
    new_cave += b"\x90" * (_NOPS - len(new_cave))
    return [Edit(d.site, old_site, new_site), Edit(d.cave, b"\x90" * _NOPS, new_cave)]


PATCHES = {
    "overlord": _overlord(DRAWS["tank"]) + _overlord(DRAWS["truck"]),
    "4gb": [Edit("characteristics", struct.pack("<H", 0x010F), struct.pack("<H", 0x012F))],
}


def _pe(data):
    if data[:2] != b"MZ" or len(data) < 0x40:
        raise PatchError("not an exe")
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe:pe + 4] != b"PE\x00\x00":
        raise PatchError("not a PE exe")
    return pe


def _sections(data):
    pe = _pe(data)
    count = struct.unpack_from("<H", data, pe + 6)[0]
    opt = struct.unpack_from("<H", data, pe + 20)[0]
    base = struct.unpack_from("<I", data, pe + 24 + 28)[0]
    out = []
    for i in range(count):
        o = pe + 24 + opt + 40 * i
        vsize, va, rsize, raw = struct.unpack_from("<IIII", data, o + 8)
        out.append((data[o:o + 8].rstrip(b"\x00").decode("latin-1"), base + va, min(vsize, rsize), raw))
    return out


def file_offset(data, where):
    """File offset of an exe address, or of the PE header's Characteristics field."""
    if where == "characteristics":
        return _pe(data) + 22
    for _name, va, size, raw in _sections(data):
        if va <= where < va + size:
            return raw + where - va
    raise PatchError(f"{where:#x} is in no section")


def text_section(data):
    """(address, bytes) of the code section."""
    name, va, size, raw = _sections(data)[0]
    if name != ".text":
        raise PatchError(f"first section is {name!r}, not .text")
    return va, data[raw:raw + size]


def original(data):
    """GenLauncher's modded.exe as it was before our edits; PatchError if `data` is any other file."""
    buf = bytearray(data)
    for name, edits in PATCHES.items():
        for e in edits:
            off = file_offset(data, e.where)
            cur = bytes(data[off:off + len(e.old)])
            if cur == e.new:
                buf[off:off + len(e.old)] = e.old
            elif cur != e.old:
                raise PatchError(f"{name} at {e.where if isinstance(e.where, str) else hex(e.where)}: "
                                 f"unexpected bytes {cur.hex(' ')}")
    got = hashlib.sha256(buf).hexdigest().upper()
    if got != EXPECTED_SHA256:
        raise PatchError(f"not GenLauncher's modded.exe (sha256 {got[:16]}..., expected {EXPECTED_SHA256[:16]}...)")
    return bytes(buf)


def apply(data, names=("overlord", "4gb")):
    """The original exe with the named patches (and only those)."""
    unknown = set(names) - set(PATCHES)
    if unknown:
        raise PatchError(f"unknown patch {sorted(unknown)}; known: {list(PATCHES)}")
    buf = bytearray(original(data))
    for name, edits in PATCHES.items():
        if name in names:
            for e in edits:
                off = file_offset(buf, e.where)
                buf[off:off + len(e.new)] = e.new
    return bytes(buf)


def applied(data):
    """Names of the patches whose edits are all present in `data` (no hash check)."""
    out = []
    for name, edits in PATCHES.items():
        if all(data[(o := file_offset(data, e.where)):o + len(e.new)] == e.new for e in edits):
            out.append(name)
    return out
