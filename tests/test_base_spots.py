"""Base spots for warned strikes (tools/base_spots.py): 4 spots around the player's start on every challenge map."""
import itertools
import math
import unittest

from tests.paths import CHAOS_GIB, HAVE_CHAOS
from tests.test_mapwrite import MAPS
from tools import bigfile, mapfile


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class BaseSpotsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import base_spots
        cls.bs = base_spots
        cls.maps = {p: mapfile.decompress_map(bigfile.read_file(CHAOS_GIB, p)) for p in MAPS}

    def test_base_spots_rules(self):
        for path, buf in self.maps.items():
            with self.subTest(map=path):
                spots = self.bs.pick_base_spots(path, buf)
                self.assertEqual(len(spots), 4)
                (sx, sy), = mapfile.waypoints(buf)["Player_1_Start"]
                hm = mapfile.heightmap(buf)
                start_h = hm.height_at(sx, sy)
                enemy = self.bs.enemy_points(path, buf)
                water = mapfile.water_areas(buf)
                for x, y in spots:
                    self.assertTrue(150 <= math.dist((x, y), (sx, sy)) <= 400)
                    self.assertTrue(hm.playable(x - 50, y - 50) and hm.playable(x + 50, y + 50))
                    self.assertFalse(any(self.bs.inside((x, y), area) for area in water))
                    for px, py in [(x, y), (x + 30, y), (x - 30, y), (x, y + 30), (x, y - 30)]:
                        self.assertLessEqual(abs(hm.height_at(px, py) - start_h), 20.0)
                    if enemy:
                        self.assertGreaterEqual(min(math.dist((x, y), q) for q in enemy), 300)
                for a, b in itertools.combinations(spots, 2):
                    self.assertGreaterEqual(math.dist(a, b), 200)
                self.assertEqual(spots, self.bs.pick_base_spots(path, buf))  # deterministic

    def test_inside(self):
        square = [(0, 0), (100, 0), (100, 100), (0, 100)]
        self.assertTrue(self.bs.inside((50, 50), square))
        self.assertFalse(self.bs.inside((150, 50), square))


if __name__ == "__main__":
    unittest.main()
