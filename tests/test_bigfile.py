import os
import struct
import tempfile
import unittest

from tests.paths import CHAOS_GIB, HAVE_CHAOS, INI_NAME
from tools import bigfile


class BigFileTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "t.big")
        self.files = {"maps\\a\\x.map": b"abc", "maps\\a\\map.ini": b"\r\nhi"}

    def tearDown(self):
        self.tmp.cleanup()

    def test_roundtrip(self):
        bigfile.write_big(self.path, self.files)
        names = [e[0] for e in bigfile.read_entries(self.path)]
        self.assertEqual(sorted(names), sorted(self.files))
        for name, data in self.files.items():
            self.assertEqual(bigfile.read_file(self.path, name), data)
        self.assertEqual(bigfile.read_file(self.path, "MAPS\\A\\X.MAP"), b"abc")
        with self.assertRaises(KeyError):
            bigfile.read_file(self.path, "nope")

    def test_header(self):
        bigfile.write_big(self.path, self.files)
        raw = open(self.path, "rb").read()
        self.assertEqual(raw[:4], b"BIGF")
        self.assertEqual(struct.unpack_from("<I", raw, 4)[0], len(raw))
        count, header = struct.unpack_from(">II", raw, 8)
        self.assertEqual(count, 2)
        first_offset = struct.unpack_from(">I", raw, 16)[0]
        self.assertEqual(header, first_offset)

    def test_rewritten_archive_is_read_again(self):
        # same size and (often) same timestamp: whatever bigfile keeps between calls must not go stale
        bigfile.write_big(self.path, {"a\\one.ini": b"1"})
        self.assertEqual([e[0] for e in bigfile.read_entries(self.path)], ["a\\one.ini"])
        bigfile.write_big(self.path, {"b\\two.ini": b"2"})
        self.assertEqual([e[0] for e in bigfile.read_entries(self.path)], ["b\\two.ini"])
        self.assertEqual(bigfile.read_file(self.path, "b\\two.ini"), b"2")
        with self.assertRaises(KeyError):
            bigfile.read_file(self.path, "a\\one.ini")

    def test_changing_the_returned_list_changes_nothing(self):
        bigfile.write_big(self.path, self.files)
        bigfile.read_entries(self.path).clear()
        self.assertEqual(len(bigfile.read_entries(self.path)), 2)

    def test_first_of_two_same_names_wins(self):
        bigfile.write_big(self.path, {"a\\x.ini": b"first", "A\\X.INI": b"second"})
        self.assertEqual(bigfile.read_file(self.path, "a\\X.ini"), b"first")

    def test_too_small_header_field_still_reads(self):
        bigfile.write_big(self.path, self.files)
        raw = bytearray(open(self.path, "rb").read())
        struct.pack_into(">I", raw, 12, 20)  # header size says the file table ends 4 bytes in
        open(self.path, "wb").write(raw)
        self.assertEqual(sorted(e[0] for e in bigfile.read_entries(self.path)), sorted(self.files))
        self.assertEqual(bigfile.read_file(self.path, "maps\\a\\x.map"), b"abc")

    def test_cut_off_file_table_is_an_error(self):
        bigfile.write_big(self.path, self.files)
        raw = open(self.path, "rb").read()
        _count, header = struct.unpack_from(">II", raw, 8)
        open(self.path, "wb").write(raw[:header - 3])  # last name loses its end and its 0 byte
        with self.assertRaises(ValueError):
            bigfile.read_entries(self.path)

    @unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
    def test_reads_chaos_archive(self):
        self.assertTrue(bigfile.read_file(CHAOS_GIB, INI_NAME).startswith(b";---"))


if __name__ == "__main__":
    unittest.main()
