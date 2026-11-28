import unittest

from tests.paths import CHAOS_GIB, HAVE_CHAOS
from tools import bigfile, mapfile

HUMANS = ("'ThePlayer'", "'<Local Player>'")


def money_actions(buf):
    """Yield (script, action, target string) for every money action in an active script."""
    for s in mapfile.iter_scripts(buf):
        if not s.active:
            continue
        for a in s.actions:
            if a.name in ("PLAYER_SET_MONEY", "PLAYER_GIVE_MONEY"):
                yield s, a


def target_of(buf, a):
    """Read the player-name string of param 0 (it sits right after int+float)."""
    off = a.params[0].int_offset + 8
    n = int.from_bytes(buf[off:off + 2], "little")
    return "'" + buf[off + 2:off + 2 + n].decode("latin-1") + "'"


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class PatchMoneyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import patch_money
        cls.pm = patch_money
        cls.orig, cls.out = {}, {}
        for path in patch_money.MAPS:
            cls.orig[path] = mapfile.decompress_map(bigfile.read_file(CHAOS_GIB, path))
            cls.out[path] = patch_money.patch_map(path, cls.orig[path])

    def test_all_nine_maps(self):
        self.assertEqual(len(self.pm.MAPS), 9)

    def test_money_invariant(self):
        for path, buf in self.out.items():
            for s, a in money_actions(buf):
                who = target_of(buf, a)
                value = a.params[1].int_value
                with self.subTest(map=path, script=s.name, target=who):
                    if who in HUMANS:
                        self.assertEqual((a.name, value), ("PLAYER_SET_MONEY", 50000))
                    elif a.name == "PLAYER_SET_MONEY":
                        self.assertEqual(value, 30000)
                    elif s.name == "USA Supply Drop - Cash Cheat":
                        self.assertEqual(value, 500)
                    else:
                        self.assertEqual(value, 0)

    def test_every_enemy_gets_a_set(self):
        expected = {"GC_ChemGeneral": {"'SkirmishGLA'"}, "GC_NukeGeneral": {"'AIOpponent'"},
                    "GC_DemolitionGeneral": {"'AIOpponent'", "'AIOpponentNorth'"}, "GC_TankGeneral": {"'AIOpponent'"},
                    "GC_Stealth": {"'AIOpponent'", "'AIOpponent2'"}, "GC_LaserGeneral": {"'PlyrAmericaLaserGeneral'"},
                    "GC_SuperWeaponsGeneral": {"'AIOpponent'"}, "GC_ChinaBoss": {"'PlyrBossGeneral'"},
                    "GC_AirGeneral": {"'AirGen_Grainger'"}}
        for path, buf in self.out.items():
            got = {target_of(buf, a) for s, a in money_actions(buf) if a.name == "PLAYER_SET_MONEY"} - set(HUMANS)
            self.assertEqual(got, expected[path.split("\\")[1]], path)

    def test_enemy_set_runs_from_a_real_script(self):
        # A SET inside a subroutine only runs if something calls it (Kassad's 'Set - FLAG_GAME_ON' is never called),
        # so every enemy must get its $30k from an active, non-subroutine script.
        for path, buf in self.out.items():
            enemies = {target_of(buf, a) for s, a in money_actions(buf) if a.name == "PLAYER_SET_MONEY"} - set(HUMANS)
            direct = {target_of(buf, a) for s, a in money_actions(buf)
                      if a.name == "PLAYER_SET_MONEY" and not s.subroutine and a.params[1].int_value == 30000}
            self.assertEqual(enemies - direct, set(), path)

    def test_byte_scope_and_structure(self):
        for path in self.pm.MAPS:
            o, n = self.orig[path], self.out[path]
            allowed = self.pm.allowed_offsets(path, o)
            changed = {i for i, (x, y) in enumerate(zip(o, n)) if x != y}
            with self.subTest(map=path):
                self.assertEqual(len(o), len(n))
                self.assertTrue(changed)
                self.assertLessEqual(changed, allowed)
                self.assertEqual(len(mapfile.iter_scripts(o)), len(mapfile.iter_scripts(n)))

    def test_converted_actions_use_maps_own_set(self):
        for path, buf in self.out.items():
            sets = {(a.type_value, a.key_value) for s in mapfile.iter_scripts(self.orig[path])
                    for a in s.actions if a.name == "PLAYER_SET_MONEY"}
            for s, a in money_actions(buf):
                if a.name == "PLAYER_SET_MONEY":
                    self.assertIn((a.type_value, a.key_value), sets, f"{path} {s.name}")

    def test_rejects_already_patched(self):
        for path, buf in self.out.items():
            with self.subTest(map=path), self.assertRaises(self.pm.PatchMismatch):
                self.pm.patch_map(path, buf)

    def test_ledge_refill_untouched(self):
        path = "maps\\GC_ChinaBoss\\GC_ChinaBoss.map"
        before = [s for s in mapfile.iter_scripts(self.orig[path]) if s.side == "PlyrLedgeArtillery" and s.name == "Unlimited Cash"]
        after = [s for s in mapfile.iter_scripts(self.out[path]) if s.side == "PlyrLedgeArtillery" and s.name == "Unlimited Cash"]
        self.assertEqual(len(before), 1)
        self.assertEqual((after[0].active, after[0].actions[0].params[1].int_value),
                         (before[0].active, before[0].actions[0].params[1].int_value))


if __name__ == "__main__":
    unittest.main()
