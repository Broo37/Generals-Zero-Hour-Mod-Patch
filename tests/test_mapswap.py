import struct
import unittest

from tests.paths import CHAOS_GIB, HAVE_CHAOS
from tests.test_mapwrite import MAPS
from tests.test_play_as_tao import HAVE_MAPS, SKIP
from tests.test_play_as_tao import load as load_china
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


def _first_with_string(actions):
    """(action, index of its first non-empty string param) of the first such action, or None."""
    for a in actions:
        for i, p in enumerate(a.params):
            if p.int_offset >= 0 and p.str_value:
                return a, i
    return None


def _values(a, skip=None):
    return [(p.ptype, p.int_value, p.real_value, p.str_value, p.coord) for k, p in enumerate(a.params) if k != skip]


@unittest.skipUnless(HAVE_MAPS, SKIP)
class InsertAfterTest(unittest.TestCase):
    """mapswap.action_bytes and insert_after, on udr's China01 (China03 for an else-action)."""

    @classmethod
    def setUpClass(cls):
        from tools import mapswap
        cls.ms = mapswap
        cls.buf = load_china("China01 Chaos Tank")
        scripts = list(mapfile.iter_scripts(cls.buf))
        cls.at = next(n for n, sc in enumerate(scripts) if len(sc.actions) >= 2 and _first_with_string(sc.actions[:1]))
        cls.script = scripts[cls.at]
        cls.a, cls.i = _first_with_string(cls.script.actions[:1])

    def test_action_bytes_is_the_chunk(self):
        b = self.ms.action_bytes(self.buf, self.a)
        start = self.a.type_offset - 10
        self.assertEqual(b, self.buf[start:start + len(b)])
        self.assertEqual(struct.unpack_from("<i", b, 6)[0], len(b) - 10)
        self.assertEqual(struct.unpack_from("<i", self.buf, start + 6)[0], len(b) - 10)

    def test_a_twin_lands_right_after_its_line(self):   # Review Focus 2
        twin = self.ms.action_bytes(self.buf, self.a, {self.i: "TwinValue"})
        self.assertEqual(struct.unpack_from("<i", twin, 6)[0], len(twin) - 10)
        out = self.ms.insert_after(self.buf, {self.a.type_offset: [twin]})
        self.ms.check_chunks(out)
        scripts = list(mapfile.iter_scripts(out))
        s = scripts[self.at]
        self.assertEqual([x.name for x in s.actions], [self.a.name] + [x.name for x in self.script.actions])
        self.assertEqual(_values(s.actions[0]), _values(self.a))
        self.assertEqual(s.actions[1].params[self.i].str_value, "TwinValue")
        self.assertEqual(_values(s.actions[1], self.i), _values(self.a, self.i))
        self.assertEqual([_values(x) for x in s.actions[2:]], [_values(x) for x in self.script.actions[1:]])
        self.assertEqual([_values(x) for x in s.else_actions], [_values(x) for x in self.script.else_actions])
        views = script_views(out)
        old = script_views(self.buf)
        self.assertEqual(views[:self.at] + views[self.at + 1:], old[:self.at] + old[self.at + 1:])

    def test_an_else_twin_stays_in_the_else_list(self):   # Review Focus 2
        buf = load_china("China03 Chaos Tank")
        scripts = list(mapfile.iter_scripts(buf))
        at = next(n for n, sc in enumerate(scripts) if _first_with_string(sc.else_actions))
        a, i = _first_with_string(scripts[at].else_actions)
        out = self.ms.insert_after(buf, {a.type_offset: [self.ms.action_bytes(buf, a, {i: "TwinValue"})]})
        self.ms.check_chunks(out)
        s, old = list(mapfile.iter_scripts(out))[at], scripts[at]
        self.assertEqual([_values(x) for x in s.actions], [_values(x) for x in old.actions])
        k = old.else_actions.index(a)
        self.assertEqual(len(s.else_actions), len(old.else_actions) + 1)
        self.assertEqual(s.else_actions[k + 1].params[i].str_value, "TwinValue")
        self.assertEqual(_values(s.else_actions[k + 1], i), _values(a, i))

    def test_nothing_to_insert_gives_the_same_bytes(self):
        self.assertEqual(self.ms.insert_after(self.buf, {}), bytes(self.buf))

    def test_only_after_an_action(self):
        with self.assertRaises(ValueError):
            self.ms.insert_after(self.buf, {self.a.type_offset + 1: [b""]})


if __name__ == "__main__":
    unittest.main()
