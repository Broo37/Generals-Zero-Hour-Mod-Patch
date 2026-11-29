"""Engine fixes byte-patched into GenLauncher's modded.exe (tools/patch_exe.py), checked on the installed exe.
Every test starts from the original bytes, so they pass both before and after the patched exe is installed."""
import hashlib
import os
import re
import struct
import unittest

from tests.paths import GAME_DIR
from tools import patch_exe

MODDED = os.path.join(GAME_DIR, "modded.exe")
HAVE_MODDED = os.path.exists(MODDED)


def short_jump(buf, va, opcodes):
    """Target of the 2-byte short jump at `va`, checking its opcode is one of `opcodes`."""
    off = patch_exe.file_offset(buf, va)
    assert buf[off] in opcodes, f"{va:#x}: opcode {buf[off]:#04x}"
    return va + 2 + struct.unpack_from("<b", buf, off + 1)[0]


def at(buf, va, n):
    off = patch_exe.file_offset(buf, va)
    return buf[off:off + n]


@unittest.skipUnless(HAVE_MODDED, "GenLauncher's modded.exe not installed")
class PatchExeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.orig = patch_exe.original(open(MODDED, "rb").read())
        cls.out = patch_exe.apply(cls.orig)

    def test_original_is_genlaunchers_exe(self):
        self.assertEqual(hashlib.sha256(self.orig).hexdigest().upper(), patch_exe.EXPECTED_SHA256)

    def test_only_the_listed_bytes_change(self):
        self.assertEqual(len(self.out), len(self.orig))
        allowed = set()
        for edits in patch_exe.PATCHES.values():
            for e in edits:
                self.assertEqual(len(e.old), len(e.new))
                start = patch_exe.file_offset(self.orig, e.where)
                allowed |= set(range(start, start + len(e.old)))
        changed = {i for i, (a, b) in enumerate(zip(self.orig, self.out)) if a != b}
        self.assertTrue(changed)
        self.assertLessEqual(changed, allowed)

    def test_overlord_draws_check_both_envelopes(self):
        self.assertEqual(sorted(patch_exe.DRAWS), ["tank", "truck"])
        for name, d in patch_exe.DRAWS.items():
            with self.subTest(draw=name):
                buf = self.out
                # ECX = the vehicle's envelope, loaded just before the site (unchanged)
                self.assertEqual(at(buf, d.site - 3, 3), bytes.fromhex("8B4868"))  # mov ecx,[eax+68h]
                self.assertEqual(short_jump(buf, d.site, (0xEB,)), d.cave)  # jmp short cave
                self.assertEqual(at(buf, d.cave, 5), bytes.fromhex("8B4668 85C0"))  # mov eax,[esi+68h]; test eax,eax
                self.assertEqual(short_jump(buf, d.cave + 5, (0x74,)), d.skip)  # je skip   (rider has none)
                self.assertEqual(short_jump(buf, d.cave + 7, (0xE3,)), d.skip)  # jecxz skip (vehicle has none)
                self.assertEqual(short_jump(buf, d.cave + 9, (0xEB,)), d.copy)  # jmp copy
                self.assertEqual(at(buf, d.copy, 3), bytes.fromhex("8B5108"))  # copy starts: mov edx,[ecx+8]
                self.assertEqual(at(buf, d.skip, 3), bytes.fromhex("8BCEE8"))  # mov ecx,esi; call: ECX reloaded
                # the original check, now behind the jump, and the padding the cave took
                self.assertEqual(at(self.orig, d.site, 7)[:5], bytes.fromhex("8B4668 85C0"))
                self.assertEqual(short_jump(self.orig, d.site + 5, (0x74,)), d.skip)
                self.assertEqual(at(self.orig, d.cave, 13), b"\x90" * 13)

    def test_4gb_flag_only_when_asked(self):
        def laa(buf):
            return bool(struct.unpack_from("<H", buf, patch_exe.file_offset(buf, "characteristics"))[0] & 0x20)

        self.assertFalse(laa(self.orig))
        self.assertTrue(laa(self.out))
        self.assertTrue(laa(patch_exe.apply(self.orig, ["4gb"])))
        self.assertFalse(laa(patch_exe.apply(self.orig, ["overlord"])))
        self.assertEqual(patch_exe.applied(patch_exe.apply(self.orig, ["overlord"])), ["overlord"])
        self.assertEqual(patch_exe.applied(self.out), ["overlord", "4gb"])
        self.assertEqual(patch_exe.applied(self.orig), [])

    def test_refuses_another_exe(self):
        other = bytearray(self.orig)
        other[0x1000] ^= 0xFF  # a byte none of our edits touches
        with self.assertRaises(patch_exe.PatchError):
            patch_exe.apply(bytes(other))
        site = patch_exe.file_offset(self.orig, patch_exe.DRAWS["truck"].site)
        other = bytearray(self.orig)
        other[site] = 0xCC  # an edit spot holding neither the old nor the new bytes
        with self.assertRaises(patch_exe.PatchError):
            patch_exe.original(bytes(other))
        with self.assertRaises(patch_exe.PatchError):
            patch_exe.apply(self.orig, ["nope"])

    def test_patching_again_and_undo(self):
        self.assertEqual(patch_exe.apply(self.out), self.out)
        self.assertEqual(patch_exe.original(self.out), self.orig)
        self.assertEqual(patch_exe.apply(self.out, ["overlord"]), patch_exe.apply(self.orig, ["overlord"]))

    def test_nothing_jumps_into_the_replaced_bytes(self):
        # bytes behind the site's new 2-byte jump, and the cave: a direct branch landing there would break
        guarded = set()
        for d in patch_exe.DRAWS.values():
            guarded |= set(range(d.site + 2, d.site + 7)) | set(range(d.cave, d.cave + 13))
        text_va, text = patch_exe.text_section(self.orig)
        hits = []
        for m in re.finditer(rb"[\xE8\xE9]", text):  # call / jmp rel32
            p = m.start()
            if p + 5 <= len(text) and text_va + p + 5 + struct.unpack_from("<i", text, p + 1)[0] in guarded:
                hits.append(text_va + p)
        for m in re.finditer(rb"\x0F[\x80-\x8F]", text):  # jcc rel32
            p = m.start()
            if p + 6 <= len(text) and text_va + p + 6 + struct.unpack_from("<i", text, p + 2)[0] in guarded:
                hits.append(text_va + p)
        lo, hi = min(guarded) - 130 - text_va, max(guarded) + 130 - text_va  # short jumps reach +-128
        for p in range(lo, hi):
            b = text[p]
            if (b in (0xEB, 0xE3) or 0x70 <= b <= 0x7F) and text_va + p + 2 + struct.unpack_from("<b", text, p + 1)[0] in guarded:
                # our own site jumps land in the cave on purpose; the original exe has no such jumps
                hits.append(text_va + p)
        self.assertEqual(hits, [])


if __name__ == "__main__":
    unittest.main()
