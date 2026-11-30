"""The Overlord crash fix as a Miles Sound System add-on (OverlordFix.asi), for this setup where the patched modded.exe
can't be used: GenTool blacks the screen when the exe file differs from GenLauncher's (2026-11-29).

Miles (mss32.dll) LoadLibrary's every *.asi in the game's MSS folder at audio start-up, about a second before the game
loads d3d8.dll (GenTool). Once GenTool runs it guards the game code: it hooks VirtualProtect, VirtualProtectEx and
NtProtectVirtualMemory and refuses changes (seen 2026-11-30). So this DLL edits BEFORE GenTool starts, in the open:
  1. pins itself and starts a thread;
  2. if d3d8.dll is already loaded, it is too late: logs that and changes nothing;
  3. checks the running exe (PE timestamp, image size and every byte it will touch) and, only if all match, writes
     patch_exe's "overlord" edits into memory: each nop-padding cave first, then the 2-byte `jmp short cave` at the site
     as one 16-bit store, so the draw code is never seen half-written (the 5 bytes after that jump are dead code and
     stay as they are);
  4. waits for d3d8.dll to load and DELAY_MS more, then re-reads the edits and logs whether they are still in place;
  5. logs each step to %TEMP%\\OverlordFix.log (a new log each game start).
The exe file on disk is never changed. Hand-assembled 32-bit x86: there is no C compiler on this machine.
"""
import collections
import struct

from tools import patch_exe

Entry = collections.namedtuple("Entry", "rva old new")  # check `old` at exe base + rva, then write `new` there (may be b"")

DLL_NAME = "OverlordFix.asi"
LOG_NAME = "OverlordFix.log"
WAIT_MODULE = "d3d8.dll"  # GenTool: patch only while it is not loaded yet, re-check after it has started
DELAY_MS = 60_000  # re-check this long after it loaded
POLL_MS = 250
POLLS = 2400  # stop waiting for it after 10 minutes

IMAGE_BASE = 0x6F400000
TEXT_RVA, RDATA_RVA, RELOC_RVA, IMAGE_SIZE = 0x1000, 0x2000, 0x3000, 0x4000
FILE_ALIGN = 0x200

IMPORTS = {
    "KERNEL32.dll": ["CloseHandle", "CreateFileA", "CreateThread", "DisableThreadLibraryCalls", "FlushInstructionCache",
                     "GetLocalTime", "GetModuleHandleA", "GetModuleHandleExA", "GetTempPathA", "Sleep", "VirtualProtect",
                     "WriteFile", "lstrcatA"],
    "USER32.dll": ["wsprintfA"],
}


def overlord_entries(exe):
    """Entries for GenLauncher's modded.exe (`exe` = its bytes, patched or not): two header checks, then per draw the
    cave and the site's jump. PatchError if `exe` is any other file."""
    orig = patch_exe.original(exe)
    pe = struct.unpack_from("<I", orig, 0x3C)[0]
    base = struct.unpack_from("<I", orig, pe + 24 + 28)[0]
    out = [Entry(pe + 8, orig[pe + 8:pe + 12], b""),  # TimeDateStamp
           Entry(pe + 80, orig[pe + 80:pe + 84], b"")]  # SizeOfImage
    edits = patch_exe.PATCHES["overlord"]
    for site, cave in zip(edits[0::2], edits[1::2]):
        assert site.new[0] == 0xEB and site.new[2:] == b"\x90" * 5 and cave.old == b"\x90" * len(cave.old)
        out.append(Entry(cave.where - base, cave.old, cave.new))
        out.append(Entry(site.where - base, site.old, site.new[:2]))
    return out


def table(entries):
    out = b""
    for e in entries:
        assert e.rva and e.old and (len(e.new) in (0, 2) or len(e.new) == len(e.old)), e
        out += struct.pack("<III", e.rva, len(e.old), len(e.new)) + e.old + e.new
    return out + b"\0" * 4


class Asm:
    def __init__(self):
        self.code = bytearray()
        self.labels = {}
        self.fixups = []  # (offset, "rel32" | "abs32", symbol)

    def emit(self, *parts):
        for p in parts:
            self.code += bytes.fromhex(p) if isinstance(p, str) else p

    def label(self, name):
        assert name not in self.labels, name
        self.labels[name] = len(self.code)

    def _ref(self, kind, sym):
        self.fixups.append((len(self.code), kind, sym))
        self.code += b"\0" * 4

    def jcc(self, cc, target):  # cc = short-form opcode ("74" je, "75" jne); always assembled as the near form
        self.emit(bytes([0x0F, int(cc, 16) + 0x10]))
        self._ref("rel32", target)

    def jmp(self, target):
        self.emit("E9")
        self._ref("rel32", target)

    def call(self, target):
        self.emit("E8")
        self._ref("rel32", target)

    def call_imp(self, name):
        self.emit("FF 15")
        self._ref("abs32", "imp:" + name)

    def push_abs(self, sym):
        self.emit("68")
        self._ref("abs32", sym)

    def mov_esi_abs(self, sym):
        self.emit("BE")
        self._ref("abs32", sym)


def u32(v):
    return struct.pack("<I", v & 0xFFFFFFFF)


def _code(polls, delay_ms):
    a = Asm()
    # BOOL WINAPI DllMain(HINSTANCE hinst, DWORD reason, LPVOID reserved)
    a.label("DllMain")
    a.emit("83 7C 24 08 01")  # cmp dword [esp+8], 1      DLL_PROCESS_ATTACH?
    a.jcc("75", "dm_true")
    a.emit("53", "8B 5C 24 08")  # push ebx; mov ebx, [esp+8]   hinst
    a.emit("53")
    a.call_imp("DisableThreadLibraryCalls")
    a.emit("6A 00", "89 E0", "50", "53", "6A 05")  # GetModuleHandleExA(PIN | FROM_ADDRESS, hinst, &slot)
    a.call_imp("GetModuleHandleExA")
    a.emit("58")
    a.emit("6A 00", "6A 00", "6A 00")  # CreateThread(NULL, 0, Worker, NULL, 0, NULL)
    a.push_abs("Worker")
    a.emit("6A 00", "6A 00")
    a.call_imp("CreateThread")
    a.emit("85 C0")
    a.jcc("74", "dm_nothread")
    a.emit("50")
    a.call_imp("CloseHandle")
    a.label("dm_nothread")
    a.emit("5B")
    a.label("dm_true")
    a.emit("B8 01 00 00 00", "C2 0C 00")  # return TRUE

    # DWORD WINAPI Worker(LPVOID)
    a.label("Worker")
    a.emit("53", "56", "57")
    a.push_abs("msg_loaded")
    a.emit("6A 01")
    a.call("Log")
    a.push_abs("wait_name")
    a.call_imp("GetModuleHandleA")
    a.emit("85 C0")
    a.jcc("75", "w_late")  # GenTool already guards the game code: an edit now would be refused
    a.emit("6A 00")
    a.call_imp("GetModuleHandleA")
    a.emit("89 C3")  # mov ebx, eax        exe base
    # pass 1: every entry's old bytes must match, else change nothing
    a.mov_esi_abs("table")
    a.label("w_check")
    a.emit("8B 06", "85 C0")  # mov eax, [esi]; test eax, eax   (rva 0 ends the table)
    a.jcc("74", "w_apply")
    a.emit("8D 3C 03", "8B 4E 04", "8B 56 08", "83 C6 0C")  # edi = base+rva; ecx = len old; edx = len new; esi -> old
    a.emit("F3 A6")  # repe cmpsb
    a.jcc("75", "w_mismatch")
    a.emit("01 D6")  # add esi, edx         skip new bytes
    a.jmp("w_check")
    # pass 2: write
    a.label("w_apply")
    a.mov_esi_abs("table")
    a.label("w_next")
    a.emit("8B 06", "85 C0")
    a.jcc("74", "w_done")
    a.emit("8D 3C 03", "8B 4E 08", "8B 56 04", "8D 74 16 0C")  # edi = dest; ecx = len new; esi -> new bytes
    a.emit("85 C9")
    a.jcc("74", "w_next")  # check-only entry
    a.emit("51", "6A 00", "89 E0", "50", "6A 40", "51", "57")  # keep len; VirtualProtect(edi, len, RWX, &slot)
    a.call_imp("VirtualProtect")
    a.emit("85 C0")
    a.jcc("74", "w_vpfail")
    a.emit("8B 4C 24 04", "83 F9 02")  # mov ecx, len; cmp ecx, 2
    a.jcc("75", "w_bytes")
    a.emit("66 8B 06", "66 89 07", "83 C6 02")  # one 16-bit store; esi += 2
    a.jmp("w_restore")
    a.label("w_bytes")
    a.emit("57", "F3 A4", "5F")  # push edi; rep movsb; pop edi
    a.label("w_restore")
    a.emit("89 E0", "50", "FF 74 24 04", "FF 74 24 0C", "57")  # VirtualProtect(edi, len, old, &slot)
    a.call_imp("VirtualProtect")
    a.emit("83 C4 08")
    a.jmp("w_next")
    a.label("w_vpfail")
    a.emit("83 C4 08")
    a.push_abs("msg_vpfail")
    a.emit("6A 00")
    a.call("Log")
    a.jmp("w_exit")
    a.label("w_done")
    a.emit("6A 00", "6A 00", "6A FF")  # FlushInstructionCache(current process, NULL, 0)
    a.call_imp("FlushInstructionCache")
    a.push_abs("msg_applied")
    a.emit("6A 00")
    a.call("Log")
    # re-check: once wait_module has loaded and had delay_ms to start, are the new bytes still there?
    a.emit("BE", u32(polls))  # mov esi, polls
    a.label("v_poll")
    a.push_abs("wait_name")
    a.call_imp("GetModuleHandleA")
    a.emit("85 C0")
    a.jcc("75", "v_found")
    a.emit("68", u32(POLL_MS))
    a.call_imp("Sleep")
    a.emit("4E")  # dec esi
    a.jcc("75", "v_poll")
    a.push_abs("msg_noguard")
    a.emit("6A 00")
    a.call("Log")
    a.jmp("w_exit")
    a.label("v_found")
    a.emit("68", u32(delay_ms))
    a.call_imp("Sleep")
    a.mov_esi_abs("table")
    a.label("v_next")
    a.emit("8B 06", "85 C0")
    a.jcc("74", "v_kept")
    a.emit("8D 3C 03", "8B 4E 08", "8B 56 04", "8D 74 16 0C")  # edi = dest; ecx = len new; esi -> new bytes
    a.emit("85 C9")
    a.jcc("74", "v_next")  # check-only entry
    a.emit("F3 A6")  # repe cmpsb         memory still holds the new bytes? (esi ends on the next entry)
    a.jcc("75", "v_undone")
    a.jmp("v_next")
    a.label("v_kept")
    a.push_abs("msg_kept")
    a.emit("6A 00")
    a.call("Log")
    a.jmp("w_exit")
    a.label("v_undone")
    a.push_abs("msg_undone")
    a.emit("6A 00")
    a.call("Log")
    a.jmp("w_exit")
    a.label("w_late")
    a.push_abs("msg_late")
    a.emit("6A 00")
    a.call("Log")
    a.jmp("w_exit")
    a.label("w_mismatch")
    a.push_abs("msg_mismatch")
    a.emit("6A 00")
    a.call("Log")
    a.label("w_exit")
    a.emit("5F", "5E", "5B", "31 C0", "C2 04 00")

    # void WINAPI Log(int new_file, const char *msg): "<local time>  <msg>" to %TEMP%\<log name>
    a.label("Log")
    a.emit("55", "89 E5", "81 EC", u32(0x300), "53")  # path [ebp-300h], SYSTEMTIME [ebp-1F0h], line [ebp-1E0h]
    a.emit("C6 85", u32(-0x300), "00")
    a.emit("8D 85", u32(-0x300), "50", "68", u32(240))
    a.call_imp("GetTempPathA")
    a.push_abs("log_name")
    a.emit("8D 85", u32(-0x300), "50")
    a.call_imp("lstrcatA")
    a.emit("8D 85", u32(-0x1F0), "50")
    a.call_imp("GetLocalTime")
    a.emit("FF 75 0C")  # msg
    for field in (12, 10, 8, 6, 2, 0):  # second, minute, hour, day, month, year
        a.emit("0F B7 85", u32(-0x1F0 + field), "50")
    a.push_abs("fmt")
    a.emit("8D 85", u32(-0x1E0), "50")
    a.call_imp("wsprintfA")
    a.emit("83 C4 24", "89 C3")  # cdecl: drop 9 args; ebx = length
    a.emit("B8", u32(4), "B9", u32(4), "83 7D 08 00")  # OPEN_ALWAYS + FILE_APPEND_DATA, or for a new file
    a.jcc("74", "log_open")
    a.emit("B8", u32(2), "B9", u32(0x40000000))  # CREATE_ALWAYS + GENERIC_WRITE
    a.label("log_open")
    a.emit("6A 00", "68", u32(0x80), "50", "6A 00", "6A 03", "51", "8D 85", u32(-0x300), "50")
    a.call_imp("CreateFileA")
    a.emit("83 F8 FF")
    a.jcc("74", "log_out")
    a.emit("50", "6A 00", "8D 8D", u32(-0x1F0), "51", "53", "8D 8D", u32(-0x1E0), "51", "50")
    a.call_imp("WriteFile")
    a.call_imp("CloseHandle")
    a.label("log_out")
    a.emit("5B", "89 EC", "5D", "C2 08 00")
    return a


class _Data:
    def __init__(self, rva):
        self.rva = rva
        self.buf = bytearray()
        self.sym = {}

    def put(self, name, data, align=4):
        while len(self.buf) % align:
            self.buf += b"\0"
        if name:
            self.sym[name] = self.rva + len(self.buf)
        self.buf += data


def _rdata(entries, wait_module, delay_ms, log_name, polls):
    d = _Data(RDATA_RVA)
    # import address tables first (data directory 12), then descriptors, lookup tables, hint/names, dll names
    names = {}
    pos = sum(4 * (len(f) + 1) for f in IMPORTS.values())
    iat_size = pos
    desc_at = pos
    pos += 20 * (len(IMPORTS) + 1)
    ilt_at = pos
    pos += iat_size
    for fns in IMPORTS.values():
        for f in fns:
            names[f] = pos
            pos += 2 + len(f) + 1 + (len(f) + 1) % 2
    dll_at = {}
    for dll in IMPORTS:
        dll_at[dll] = pos
        pos += len(dll) + 1
    thunks = b""
    descs = b""
    off = 0
    for dll, fns in IMPORTS.items():
        for f in fns:
            d.sym["imp:" + f] = RDATA_RVA + off + 4 * fns.index(f)
        descs += struct.pack("<IIIII", RDATA_RVA + ilt_at + off, 0, 0, RDATA_RVA + dll_at[dll], RDATA_RVA + off)
        thunks += b"".join(u32(RDATA_RVA + names[f]) for f in fns) + u32(0)
        off += 4 * (len(fns) + 1)
    d.put(None, thunks)
    d.put(None, descs + b"\0" * 20)
    d.put(None, thunks)
    for fns in IMPORTS.values():
        for f in fns:
            d.put(None, b"\0\0" + f.encode() + b"\0" + b"\0" * ((len(f) + 1) % 2), align=2)
    for dll in IMPORTS:
        d.put(None, dll.encode() + b"\0", align=1)
    assert len(d.buf) == pos
    dirs = {"import": (RDATA_RVA + desc_at, 20 * (len(IMPORTS) + 1)), "iat": (RDATA_RVA, iat_size)}

    edits = sum(1 for e in entries if e.new)
    msgs = {
        "msg_loaded": f"OverlordFix loaded; patching before {wait_module} starts",
        "msg_late": f"{wait_module} was already running, too late to patch; game left unchanged",
        "msg_mismatch": "game exe is not the one this fix is for (or is already fixed); game left unchanged",
        "msg_vpfail": "could not unlock game code; stopped",
        "msg_applied": f"Overlord fix applied ({edits} edits)",
        "msg_noguard": f"{wait_module} not loaded after {polls * POLL_MS // 1000} s; fix stays on, not re-checked",
        "msg_kept": f"re-checked {delay_ms // 1000} s after {wait_module} loaded: fix still in place",
        "msg_undone": f"re-checked {delay_ms // 1000} s after {wait_module} loaded: fix NOT in place any more "
                      "(something put the old code back)",
        "fmt": "%04d-%02d-%02d %02d:%02d:%02d  %s\r\n",
        "wait_name": wait_module,
        "log_name": log_name,
    }
    for name, text in msgs.items():
        d.put(name, text.encode("ascii") + b"\0")
    d.put("table", table(entries))
    return d, dirs


def _align(n, a):
    return (n + a - 1) // a * a


def build(entries, wait_module=WAIT_MODULE, delay_ms=DELAY_MS, log_name=LOG_NAME, polls=POLLS):
    """The DLL's bytes."""
    a = _code(polls, delay_ms)
    d, dirs = _rdata(entries, wait_module, delay_ms, log_name, polls)
    sym = {k: IMAGE_BASE + TEXT_RVA + v for k, v in a.labels.items()}
    sym.update({k: IMAGE_BASE + v for k, v in d.sym.items()})
    code = a.code
    relocs = []
    for off, kind, s in a.fixups:
        if kind == "rel32":
            struct.pack_into("<i", code, off, a.labels[s] - (off + 4))
        else:
            struct.pack_into("<I", code, off, sym[s])
            relocs.append(TEXT_RVA + off)
    assert len(code) <= 0x1000 and len(d.buf) <= 0x1000
    entries16 = [0x3000 | (r - TEXT_RVA) for r in sorted(relocs)]
    if len(entries16) % 2:
        entries16.append(0)
    reloc = struct.pack("<II", TEXT_RVA, 8 + 2 * len(entries16)) + b"".join(struct.pack("<H", e) for e in entries16)

    sections = [(b".text", TEXT_RVA, bytes(code), 0x60000020),
                (b".rdata", RDATA_RVA, bytes(d.buf), 0x40000040),
                (b".reloc", RELOC_RVA, reloc, 0x42000040)]
    raw_at = FILE_ALIGN
    shdrs = b""
    body = b""
    for name, rva, data, flags in sections:
        raw_size = _align(len(data), FILE_ALIGN)
        shdrs += struct.pack("<8sIIIIIIHHI", name, len(data), rva, raw_size, raw_at, 0, 0, 0, 0, flags)
        body += data + b"\0" * (raw_size - len(data))
        raw_at += raw_size
    datadirs = [(0, 0)] * 16
    datadirs[1] = dirs["import"]
    datadirs[5] = (RELOC_RVA, len(reloc))
    datadirs[12] = dirs["iat"]
    opt = struct.pack("<HBBIIIIIIIIIHHHHHHIIIIHHIIIIII", 0x10B, 14, 0,
                      _align(len(code), FILE_ALIGN), _align(len(d.buf), FILE_ALIGN) + _align(len(reloc), FILE_ALIGN), 0,
                      TEXT_RVA + a.labels["DllMain"], TEXT_RVA, RDATA_RVA, IMAGE_BASE, 0x1000, FILE_ALIGN,
                      6, 0, 0, 0, 6, 0, 0, IMAGE_SIZE, FILE_ALIGN, 0, 2, 0x0140,
                      0x100000, 0x1000, 0x100000, 0x1000, 0, 16)
    opt += b"".join(struct.pack("<II", *dd) for dd in datadirs)
    coff = struct.pack("<HHIIIHH", 0x14C, len(sections), 0, 0, 0, len(opt), 0x2102)
    head = bytearray(b"MZ" + b"\0" * 0x3A + struct.pack("<I", 0x40)) + b"PE\0\0" + coff + opt + shdrs
    assert len(head) <= FILE_ALIGN
    return bytes(head + b"\0" * (FILE_ALIGN - len(head)) + body)
