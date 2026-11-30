"""The Overlord crash fix as a Miles add-on (tools/overlord_asi.py): what it writes, how the DLL is put together, and
that Windows really loads it and it patches (or leaves alone) a running 32-bit process."""
import os
import shutil
import struct
import subprocess
import tempfile
import unittest

from tests.paths import GAME_DIR
from tools import overlord_asi, patch_exe

MODDED = os.path.join(GAME_DIR, "modded.exe")
HAVE_MODDED = os.path.exists(MODDED)
PS32 = r"C:\Windows\SysWOW64\WindowsPowerShell\v1.0\powershell.exe"
PS32_EXE = PS32  # the host process whose own image the integration tests patch (its DOS-stub text only)


def _sections(dll):
    pe = struct.unpack_from("<I", dll, 0x3C)[0]
    optsz = struct.unpack_from("<H", dll, pe + 20)[0]
    count = struct.unpack_from("<H", dll, pe + 6)[0]
    out = {}
    for i in range(count):
        o = pe + 24 + optsz + 40 * i
        vsize, va, rsize, raw = struct.unpack_from("<IIII", dll, o + 8)
        out[dll[o:o + 8].rstrip(b"\0").decode()] = (va, vsize, raw, struct.unpack_from("<I", dll, o + 36)[0])
    return pe, out


def _read(dll, secs, rva, n):
    for va, vsize, raw, _ in secs.values():
        if va <= rva < va + vsize:
            return dll[raw + rva - va:raw + rva - va + n]
    raise AssertionError(f"rva {rva:#x} in no section")


@unittest.skipUnless(HAVE_MODDED, "GenLauncher's modded.exe not installed")
class EntryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(MODDED, "rb") as f:
            cls.orig = patch_exe.original(f.read())
        cls.entries = overlord_asi.overlord_entries(cls.orig)

    def test_header_checks_come_first(self):
        pe = struct.unpack_from("<I", self.orig, 0x3C)[0]
        self.assertEqual(self.entries[0], overlord_asi.Entry(pe + 8, self.orig[pe + 8:pe + 12], b""))
        self.assertEqual(self.entries[1], overlord_asi.Entry(pe + 80, self.orig[pe + 80:pe + 84], b""))
        self.assertEqual(struct.unpack_from("<I", self.orig, pe + 8)[0], 0x43544274)

    def test_cave_is_written_before_its_site(self):
        rvas = [e.rva + 0x400000 for e in self.entries[2:]]
        d = patch_exe.DRAWS
        self.assertEqual(rvas, [d["tank"].cave, d["tank"].site, d["truck"].cave, d["truck"].site])

    def test_site_writes_only_the_jump(self):
        for e in self.entries[3::2]:
            self.assertEqual(len(e.old), 7)
            self.assertEqual(e.new[0], 0xEB)
            self.assertEqual(len(e.new), 2)

    def test_memory_result_runs_the_same_code_as_the_patched_exe(self):
        """Writing the entries into the original gives patch_exe's overlord exe, except the 5 dead bytes after each
        site's jump (left as the old `test eax,eax / je`)."""
        buf = bytearray(self.orig)
        for e in self.entries:
            off = patch_exe.file_offset(self.orig, e.rva + 0x400000) if e.rva > 0x1000 else e.rva
            self.assertEqual(bytes(buf[off:off + len(e.old)]), e.old)
            buf[off:off + len(e.new)] = e.new
        want = patch_exe.apply(self.orig, ["overlord"])
        dead = set()
        for d in patch_exe.DRAWS.values():
            off = patch_exe.file_offset(self.orig, d.site)
            dead |= set(range(off + 2, off + 7))
        diff = {i for i in range(len(buf)) if buf[i] != want[i]}
        self.assertTrue(diff)
        self.assertLessEqual(diff, dead)

    def test_other_exe_is_refused(self):
        with self.assertRaises(patch_exe.PatchError):
            overlord_asi.overlord_entries(self.orig[:-1] + b"\1")


class DllLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = [overlord_asi.Entry(0x80, b"PE\0\0", b""), overlord_asi.Entry(0x1234, b"\x90" * 3, b"\xCC" * 3)]
        cls.dll = overlord_asi.build(cls.entries)
        cls.pe, cls.secs = _sections(cls.dll)

    def test_is_a_32bit_dll(self):
        machine, _, _, _, _, _, chars = struct.unpack_from("<HHIIIHH", self.dll, self.pe + 4)
        self.assertEqual(machine, 0x14C)
        self.assertTrue(chars & 0x2000)
        self.assertEqual(struct.unpack_from("<H", self.dll, self.pe + 24)[0], 0x10B)

    def test_sections_and_entry(self):
        self.assertEqual(list(self.secs), [".text", ".rdata", ".reloc"])
        self.assertEqual(self.secs[".text"][3], 0x60000020)  # code, read + execute, not writable
        self.assertEqual(self.secs[".rdata"][3], 0x40000040)
        entry = struct.unpack_from("<I", self.dll, self.pe + 24 + 16)[0]
        self.assertEqual(entry, overlord_asi.TEXT_RVA)

    def test_imports(self):
        imp_rva = struct.unpack_from("<I", self.dll, self.pe + 24 + 104)[0]
        got = {}
        o = imp_rva
        while True:
            ilt, _, _, name, iat = struct.unpack("<IIIII", _read(self.dll, self.secs, o, 20))
            if not name:
                break
            dll = _read(self.dll, self.secs, name, 32).split(b"\0")[0].decode()
            fns = []
            for i in range(64):
                t = struct.unpack("<I", _read(self.dll, self.secs, ilt + 4 * i, 4))[0]
                self.assertEqual(t, struct.unpack("<I", _read(self.dll, self.secs, iat + 4 * i, 4))[0])
                if not t:
                    break
                fns.append(_read(self.dll, self.secs, t + 2, 64).split(b"\0")[0].decode())
            got[dll] = fns
            o += 20
        self.assertEqual(got, overlord_asi.IMPORTS)

    def test_every_relocation_holds_an_address_inside_the_dll(self):
        rva, size = struct.unpack_from("<II", self.dll, self.pe + 24 + 96 + 5 * 8)
        block = _read(self.dll, self.secs, rva, size)
        page, bsize = struct.unpack_from("<II", block, 0)
        self.assertEqual(bsize, size)
        n = 0
        for (e,) in struct.iter_unpack("<H", block[8:]):
            if e == 0:
                continue
            self.assertEqual(e >> 12, 3)
            val = struct.unpack("<I", _read(self.dll, self.secs, page + (e & 0xFFF), 4))[0]
            self.assertTrue(overlord_asi.IMAGE_BASE <= val < overlord_asi.IMAGE_BASE + overlord_asi.IMAGE_SIZE, hex(val))
            n += 1
        code = overlord_asi._code(overlord_asi.POLLS, overlord_asi.DELAY_MS)
        self.assertEqual(n, sum(1 for _, kind, _ in code.fixups if kind == "abs32"))

    def test_table_is_in_the_dll(self):
        self.assertIn(overlord_asi.table(self.entries), self.dll)


SCRIPT = r"""
param([string]$Dll, [string]$Log, [string]$Spots, [string]$Guard = '', [string]$Undo = '')
Add-Type -Namespace T -Name K -MemberDefinition @'
[DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Ansi)] public static extern IntPtr LoadLibraryA(string p);
[DllImport("kernel32.dll", CharSet=CharSet.Ansi)] public static extern IntPtr GetModuleHandleA(string p);
[DllImport("kernel32.dll", SetLastError=true)] public static extern bool VirtualProtect(IntPtr a, UIntPtr n, uint p, out uint old);
'@
"BITS " + ([IntPtr]::Size * 8)
$logPath = Join-Path ([IO.Path]::GetTempPath()) $Log
function Wait-Log([string]$pattern) {
  for ($i = 0; $i -lt 100; $i++) {
    if ((Test-Path $logPath) -and ((Get-Content $logPath -Raw) -match $pattern)) { return $true }
    Start-Sleep -Milliseconds 100
  }
  return $false
}
if ($Guard) { "GUARD_BEFORE " + [int]([T.K]::GetModuleHandleA($Guard) -ne [IntPtr]::Zero) }
$h = [T.K]::LoadLibraryA($Dll)
if ($h -eq [IntPtr]::Zero) { "LOADFAIL " + [Runtime.InteropServices.Marshal]::GetLastWin32Error(); exit }
"LOADEDAT {0:x}" -f $h.ToInt64()
$base = [Diagnostics.Process]::GetCurrentProcess().MainModule.BaseAddress
if ((Wait-Log 'applied|unchanged|stopped') -and ((Get-Content $logPath -Raw) -match 'applied')) {
  if ($Undo) {  # put old bytes back, as something in the game might
    $rva, $hex = $Undo.Split(':')
    $bytes = [byte[]](0..($hex.Length / 2 - 1) | ForEach-Object { [Convert]::ToByte($hex.Substring($_ * 2, 2), 16) })
    $at = [IntPtr]($base.ToInt64() + [int]$rva)
    $old = [uint32]0
    [void][T.K]::VirtualProtect($at, [UIntPtr]::new($bytes.Length), 0x40, [ref]$old)
    [Runtime.InteropServices.Marshal]::Copy($bytes, 0, $at, $bytes.Length)
    [void][T.K]::VirtualProtect($at, [UIntPtr]::new($bytes.Length), $old, [ref]$old)
  }
  if ($Guard) { [void][T.K]::LoadLibraryA($Guard) }
  [void](Wait-Log 'in place|not re-checked')
}
foreach ($s in $Spots.Split(',')) {
  $rva, $n = $s.Split(':')
  $b = foreach ($k in 0..([int]$n - 1)) { '{0:x2}' -f [Runtime.InteropServices.Marshal]::ReadByte($base, [int]$rva + $k) }
  "AT $rva " + ($b -join '')
}
if (Test-Path $logPath) { Get-Content $logPath | ForEach-Object { "LOG $_" }; Remove-Item $logPath }
"""


@unittest.skipUnless(os.path.exists(PS32), "no 32-bit Windows PowerShell")
class LoadTests(unittest.TestCase):
    """Load a test build into 32-bit PowerShell. Its table targets the DOS-stub text of powershell.exe's own image, which
    nothing runs. GUARD stands in for GenTool's d3d8.dll: not loaded at first, the script loads it after the patch (no
    delay), so the re-check runs; kernel32.dll stands in for a GenTool that is already running."""

    GUARD = "d3d9.dll"

    @classmethod
    def setUpClass(cls):
        with open(PS32_EXE, "rb") as f:
            cls.host = f.read()
        assert cls.host[0x4E:0x5B] == b"This program ", cls.host[0x4E:0x5B]
        pe = struct.unpack_from("<I", cls.host, 0x3C)[0]
        cls.checks = [overlord_asi.Entry(pe + 8, cls.host[pe + 8:pe + 12], b""),
                      overlord_asi.Entry(pe + 80, cls.host[pe + 80:pe + 84], b"")]
        cls.tmp = tempfile.mkdtemp(prefix="overlord_asi_")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def run_host(self, entries, tag, wait_module=GUARD, load_guard=True, undo="", polls=overlord_asi.POLLS):
        log = f"OverlordFix-test-{os.getpid()}-{tag}.log"
        dll = os.path.join(self.tmp, f"test-{tag}.asi")
        with open(dll, "wb") as f:
            f.write(overlord_asi.build(entries, wait_module=wait_module, delay_ms=0, log_name=log, polls=polls))
        script = os.path.join(self.tmp, "host.ps1")
        with open(script, "w", encoding="utf-8") as f:
            f.write(SCRIPT)
        cmd = [PS32, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script, "-Dll", dll, "-Log", log,
               "-Spots", "78:13,96:2"]
        if load_guard:
            cmd += ["-Guard", wait_module]
        if undo:
            cmd += ["-Undo", undo]
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        lines = out.stdout.splitlines()
        self.assertIn("BITS 32", lines, out.stdout + out.stderr)
        if load_guard and wait_module == self.GUARD:
            self.assertIn("GUARD_BEFORE 0", lines, "the stand-in guard must not be loaded before the test loads it")
        self.assertFalse([ln for ln in lines if ln.startswith("LOADFAIL")], out.stdout)
        loaded = [int(ln.split()[1], 16) for ln in lines if ln.startswith("LOADEDAT ")]
        self.assertEqual(len(loaded), 1, out.stdout)
        self.assertNotEqual(loaded[0], overlord_asi.IMAGE_BASE, "not moved by ASLR, so its relocations went untested")
        at = {ln.split()[1]: bytes.fromhex(ln.split()[2]) for ln in lines if ln.startswith("AT ")}
        log_lines = [ln[4:] for ln in lines if ln.startswith("LOG ")]
        return at, log_lines

    def edits(self, second_old=None):
        return self.checks + [overlord_asi.Entry(0x4E, self.host[0x4E:0x5B], b"OVERLORD-TEST"),
                              overlord_asi.Entry(0x60, second_old or self.host[0x60:0x62], b"OK")]

    def test_patches_before_the_guard_loads_and_rechecks_after(self):
        at, log = self.run_host(self.edits(), "match")
        self.assertEqual(at["78"], b"OVERLORD-TEST")
        self.assertEqual(at["96"], b"OK")
        self.assertEqual(len(log), 3, log)
        self.assertRegex(log[0], r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d  OverlordFix loaded; patching before d3d9\.dll starts$")
        self.assertTrue(log[1].endswith("Overlord fix applied (2 edits)"), log)
        self.assertTrue(log[2].endswith("re-checked 0 s after d3d9.dll loaded: fix still in place"), log)

    def test_recheck_sees_old_code_put_back(self):
        at, log = self.run_host(self.edits(), "undone", undo="78:" + self.host[0x4E:0x5B].hex())
        self.assertEqual(at["78"], self.host[0x4E:0x5B])
        self.assertEqual(at["96"], b"OK")
        self.assertTrue(log[1].endswith("Overlord fix applied (2 edits)"), log)
        self.assertTrue(log[-1].endswith("fix NOT in place any more (something put the old code back)"), log)

    def test_too_late_once_the_guard_runs(self):
        at, log = self.run_host(self.edits(), "late", wait_module="kernel32.dll", load_guard=False)
        self.assertEqual(at["78"], self.host[0x4E:0x5B])
        self.assertEqual(at["96"], self.host[0x60:0x62])
        self.assertEqual(len(log), 2, log)
        self.assertTrue(log[1].endswith("kernel32.dll was already running, too late to patch; game left unchanged"), log)

    def test_no_recheck_when_the_guard_never_loads(self):
        at, log = self.run_host(self.edits(), "noguard", load_guard=False, polls=2)
        self.assertEqual(at["78"], b"OVERLORD-TEST")
        self.assertTrue(log[-1].endswith("d3d9.dll not loaded after 0 s; fix stays on, not re-checked"), log)

    def test_leaves_a_different_process_alone(self):
        at, log = self.run_host(self.edits(second_old=b"XX"), "differ", load_guard=False)
        self.assertEqual(at["78"], self.host[0x4E:0x5B])
        self.assertEqual(at["96"], self.host[0x60:0x62])
        self.assertTrue(log[-1].endswith("game left unchanged"), log)


if __name__ == "__main__":
    unittest.main()
