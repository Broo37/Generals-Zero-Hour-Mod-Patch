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

    @unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
    def test_reads_chaos_archive(self):
        self.assertTrue(bigfile.read_file(CHAOS_GIB, INI_NAME).startswith(b";---"))


if __name__ == "__main__":
    unittest.main()
