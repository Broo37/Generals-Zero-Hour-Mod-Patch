"""The range ring looks of our Vanguard build: the pictures and the layer list the game reads."""
import os
import tempfile
import unittest

from tools import vanguard_ring_looks as looks


class RingLooks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.made = looks.pieces()

    def test_every_layer_has_its_picture_and_every_picture_is_used(self):
        used = {layer[4] for layer in looks.LAYERS}
        self.assertEqual(used, set(self.made))
        self.assertEqual(used, set(looks.PICTURES), "a picture nobody uses, or a layer with no picture")

    def test_every_side_has_both_rings_in_both_looks(self):
        have = {(layer[0], layer[1], layer[2]) for layer in looks.LAYERS}
        for side in looks.SIDES:
            for look in looks.LOOKS:
                for ring in ("ground", "air"):
                    self.assertIn((side, look, ring), have)

    def test_lite_has_fewer_layers_than_busy(self):
        for side in looks.SIDES:
            count = {look: sum(1 for layer in looks.LAYERS if layer[0] == side and layer[1] == look) for look in looks.LOOKS}
            self.assertLess(count["lite"], count["busy"], side)

    def test_pictures_are_powers_of_two_the_game_loads(self):
        for name, (picture, _) in self.made.items():
            for side in picture.size:
                self.assertIn(side, (8, 16, 32, 64, 128, 256, 512, 1024), name)
            self.assertEqual(picture.mode, "RGBA", name)
            lo, hi = picture.getchannel("A").getextrema()
            self.assertEqual(lo, 0, f"{name}: no see-through part")
            self.assertGreater(hi, 200, f"{name}: nothing drawn")

    def test_layer_lines_are_what_the_game_reads(self):
        lines = [line for line in looks.layer_lines(self.made) if not line.startswith(";")]
        self.assertEqual(len(lines), len(looks.LAYERS))
        self.assertLessEqual(len(lines), 96, "the game keeps 96 layers (GXRingMath MAX_LAYERS)")
        for line in lines:
            words = line.split()
            self.assertEqual(len(words), 12, line)
            self.assertEqual(words[0], "layer")
            self.assertIn(words[1], looks.SIDES)
            self.assertIn(words[2], looks.LOOKS)
            self.assertIn(words[3], ("ground", "air"))
            self.assertIn(words[4], ("pattern", "marks"))
            self.assertLess(len(words[5]), 40, "the game cuts a picture name at 39 letters")
            self.assertTrue(words[5].startswith("GXRing_") and words[5].endswith(".tga"))
            offset, width, length, count, turn, spin = (float(word) for word in words[6:])
            self.assertTrue(-400 <= offset <= 400 and 0 < width <= 400 and 0 < length <= 4000, line)
            self.assertTrue(0 <= count <= 64 and count == int(count), line)
            if words[4] == "marks":
                self.assertGreaterEqual(count, 1, line)
            for word in words[6:]:
                self.assertNotIn("e", word, f"the game reads plain numbers only: {line}")

    def test_write_puts_tga_pictures_and_the_list_in_the_user_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            written = looks.write(folder, self.made)
            self.assertEqual(len(written), len(self.made) + 1)
            for path in written:
                self.assertTrue(os.path.isfile(path), path)
            self.assertEqual(sorted(os.listdir(folder)), ["GXRingLooks.txt", "Textures"])
            name = "usa_flag"
            picture = self.made[name][0]
            with open(os.path.join(folder, "Textures", looks.file_name(name)), "rb") as f:
                data = f.read()
            # turned: the upright picture's height is the file's width
            self.assertEqual(data[:3], bytes([0, 0, 2]))
            self.assertEqual(int.from_bytes(data[12:14], "little"), picture.size[1])
            self.assertEqual(int.from_bytes(data[14:16], "little"), picture.size[0])
            self.assertEqual(data[16:18], bytes([32, 8]))
            self.assertEqual(len(data), 18 + picture.size[0] * picture.size[1] * 4)
            with open(os.path.join(folder, "GXRingLooks.txt"), "rb") as f:
                text = f.read()
            self.assertLess(len(text), 24 * 1024 - 1, "the game reads 24 KB of it")
            text.decode("ascii")

    def test_turned_puts_the_outside_on_the_right_and_the_start_on_top(self):
        from PIL import Image
        upright = Image.new("RGBA", (4, 2), (0, 0, 0, 0))
        upright.putpixel((0, 0), (255, 0, 0, 255))          # top left: the outside, where the piece starts
        turned = looks.turned(upright)
        self.assertEqual(turned.size, (2, 4))
        self.assertEqual(turned.getpixel((1, 0)), (255, 0, 0, 255))

    def test_repeats_follow_the_games_sums(self):
        self.assertEqual(looks.repeats_of(100.0, 62.83, 0), 10)
        self.assertEqual(looks.repeats_of(100.0, 62.83, 4), 12)
        self.assertEqual(looks.repeats_of(100.0, 62.83, 8), 8)
        self.assertEqual(looks.repeats_of(250.0, looks.ONCE, 8), 8)
        self.assertEqual(looks.repeats_of(250.0, looks.ONCE, 0), 1)


if __name__ == "__main__":
    unittest.main()
