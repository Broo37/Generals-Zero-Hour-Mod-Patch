import struct
import unittest

from tests.paths import CHAOS_GIB, HAVE_CHAOS
from tests.test_mapwrite import MAPS
from tools import bigfile, mapfile


def action_view(a, edit=None):
    out = []
    for p in a.params:
        s = p.str_value
        if edit and p.int_offset >= 0 and edit(p):
            s = edit(p)
        out.append((p.ptype, p.int_value, p.real_value, s, p.coord))
    return (a.name, out)


def script_views(buf, edit=None):
    """Every script as plain values, offsets left out. edit(param) may return the string the param should read."""
    return [(s.side, s.name, s.group, s.active, s.oneshot, s.subroutine, s.delay, s.difficulties, s.group_active,
             s.group_subroutine, [[action_view(c, edit) for c in cl] for cl in s.conditions],
             [action_view(a, edit) for a in s.actions], [action_view(a, edit) for a in s.else_actions])
            for s in mapfile.iter_scripts(buf)]


def string_params(buf):
    return [p for s in mapfile.iter_scripts(buf)
            for a in s.actions + s.else_actions + [c for cl in s.conditions for c in cl]
            for p in a.params if p.int_offset >= 0]


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class MapSwapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import mapswap
        cls.ms = mapswap
        cls.orig = {p: mapfile.decompress_map(bigfile.read_file(CHAOS_GIB, p)) for p in MAPS}

    def refs(self, buf, kind):
        return [r for r in self.ms.string_refs(buf) if r.kind == kind]

    def test_no_edits_returns_the_same_bytes(self):
        for path, buf in self.orig.items():
            with self.subTest(map=path):
                self.assertEqual(self.ms.replace_strings(buf, {}), buf)
                self.ms.check_chunks(buf)

    def test_refs_read_back(self):
        kinds = set()
        for path, buf in self.orig.items():
            with self.subTest(map=path):
                for r in self.ms.string_refs(buf):
                    kinds.add(r.kind)
                    n = struct.unpack_from("<H", buf, r.offset)[0]
                    self.assertEqual(buf[r.offset + 2:r.offset + 2 + n].decode("latin-1"), r.value)
        self.assertEqual(kinds, {"faction", "team_unit", "object", "param"})

    def test_param_refs_name_their_script(self):
        for path, buf in self.orig.items():
            with self.subTest(map=path):
                by_offset = {r.offset: r for r in self.refs(buf, "param")}
                for s in mapfile.iter_scripts(buf):
                    for a in s.actions + s.else_actions + [c for cl in s.conditions for c in cl]:
                        first = a.params[0].str_value if a.params else ""
                        for p in a.params:
                            if p.int_offset < 0:
                                continue
                            r = by_offset[p.int_offset + 8]
                            self.assertEqual((r.value, r.owner, r.action, r.first), (p.str_value, s.side, a.name, first))
                self.assertEqual(len(by_offset), len(string_params(buf)))

    def test_longer_script_param(self):
        for path, buf in self.orig.items():
            with self.subTest(map=path):
                ref = next(r for r in self.refs(buf, "param") if r.value)
                out = self.ms.replace_strings(buf, {ref.offset: ref.value + "XYZ"})
                self.assertEqual(len(out), len(buf) + 3)
                self.ms.check_chunks(out)
                edit = lambda p: ref.value + "XYZ" if p.int_offset + 8 == ref.offset else None
                self.assertEqual(script_views(out), script_views(buf, edit))
                self.assertEqual(mapfile.placed(out), mapfile.placed(buf))
                self.assertEqual(mapfile.waypoints(out), mapfile.waypoints(buf))
                self.assertEqual(mapfile.polygons(out), mapfile.polygons(buf))

    def test_shorter_object_template(self):
        for path, buf in self.orig.items():
            with self.subTest(map=path):
                refs = self.refs(buf, "object")
                out = self.ms.replace_strings(buf, {refs[0].offset: "A"})
                self.ms.check_chunks(out)
                want = mapfile.placed(buf)
                want[0] = want[0]._replace(template="A")
                self.assertEqual(mapfile.placed(out), want)
                self.assertEqual(script_views(out), script_views(buf))
                self.assertEqual(mapfile.team_owners(out), mapfile.team_owners(buf))

    def test_faction_and_team_unit_in_one_call(self):
        for path, buf in self.orig.items():
            with self.subTest(map=path):
                before = self.ms.string_refs(buf)
                picks = [next(r for r in before if r.kind == "faction" and r.value)]
                picks += [r for r in before if r.kind == "team_unit"][:1]
                new = {r.offset: r.value + "_Swapped" for r in picks}
                out = self.ms.replace_strings(buf, new)
                self.ms.check_chunks(out)
                got = [(r.kind, r.value, r.owner) for r in self.ms.string_refs(out)]
                want = [(r.kind, new.get(r.offset, r.value), r.owner) for r in before]
                self.assertEqual(got, want)
                self.assertEqual(mapfile.side_names(out), mapfile.side_names(buf))
                self.assertEqual(mapfile.team_owners(out), mapfile.team_owners(buf))

    def test_every_param_at_once(self):
        for path, buf in self.orig.items():
            with self.subTest(map=path):
                refs = [r for r in self.refs(buf, "param") if r.value]
                out = self.ms.replace_strings(buf, {r.offset: r.value + "_" for r in refs})
                self.ms.check_chunks(out)
                self.assertEqual(len(out), len(buf) + len(refs))
                edit = lambda p: p.str_value + "_" if p.str_value else None
                self.assertEqual(script_views(out), script_views(buf, edit))

    def test_unknown_offset_raises(self):
        buf = self.orig[MAPS[0]]
        with self.assertRaises(ValueError):
            self.ms.replace_strings(buf, {5: "x"})

    def test_check_chunks_catches_a_bad_size(self):
        buf = self.orig[MAPS[0]]
        m = mapfile.MapFile(buf)
        ds, de = next((d, e) for n, _v, d, e in m.chunks(m.body, len(buf)) if n == "ObjectsList")
        bad = bytearray(buf)
        size = struct.unpack_from("<i", bad, ds + 6)[0]  # the first Object chunk's size
        struct.pack_into("<i", bad, ds + 6, size + 1)
        with self.assertRaises(ValueError):
            self.ms.check_chunks(bytes(bad))


if __name__ == "__main__":
    unittest.main()
