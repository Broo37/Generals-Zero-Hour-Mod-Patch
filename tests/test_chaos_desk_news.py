import json
import os
import tempfile
import unittest

from tools import chaos_desk as cd


class NewsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.news = os.path.join(self.tmp.name, "whats_new.json")
        self.ticks = os.path.join(self.tmp.name, "desk", "news_ticks.json")

    def put(self, rows):
        with open(self.news, "w", encoding="utf-8") as f:
            json.dump(rows, f)

    def row(self, ident, day="2026-12-31", **more):
        return dict({"id": ident, "day": day, "title": "Thing " + ident, "try": "Do it", "right": "It works"}, **more)

    def test_no_file_is_an_empty_page(self):
        page = cd.news_page(cd.load_news(self.news), cd.load_news_ticks(self.ticks))
        self.assertEqual(page, {"count": 0, "open": 0, "good": 0, "problem": 0,
                                "kinds": {"comfort": 0, "play": 0, "look": 0, "fix": 0}, "groups": []})

    def test_a_row_carries_its_kind_and_the_page_counts_them(self):
        self.put([self.row("a", kind="comfort"), self.row("b", kind="comfort"), self.row("c", kind="fix"),
                  self.row("d", kind="nonsense"), self.row("e"), self.row("f", kind=7)])
        page = cd.news_page(cd.load_news(self.news), {})
        self.assertEqual(page["kinds"], {"comfort": 2, "play": 0, "look": 0, "fix": 1})
        self.assertEqual([r["kind"] for r in page["groups"][0]["rows"]], ["comfort", "comfort", "fix", "", "", ""])
        self.assertEqual(page["count"], 6)                                # a row of no kind still counts and shows

    def test_the_page_knows_the_same_kinds(self):
        import re
        with open(os.path.join(os.path.dirname(cd.NEWS_FILE), "ui", "app.js"), encoding="utf-8") as f:
            table = re.search(r"var NEWS_KINDS = (.+?);\n", f.read(), re.S).group(1)
        self.assertEqual(tuple(re.findall(r"\[\"(\w+)\", ", table)), cd.NEWS_KINDS)

    def test_every_thing_in_the_shipped_list_has_a_kind(self):
        rows = cd.load_news()
        self.assertGreater(len(rows), 50)
        self.assertEqual([r["id"] for r in rows if r["kind"] not in cd.NEWS_KINDS], [])

    def test_newest_day_first_and_the_files_order_inside_a_day(self):
        self.put([self.row("a", "2026-12-28"), self.row("b", "2026-12-31"), self.row("c", "2026-12-31")])
        page = cd.news_page(cd.load_news(self.news), {})
        self.assertEqual([g["day"] for g in page["groups"]], ["2026-12-31", "2026-12-28"])
        self.assertEqual([r["id"] for r in page["groups"][0]["rows"]], ["b", "c"])
        self.assertEqual((page["count"], page["open"]), (3, 3))

    def test_a_row_carries_its_words_its_setting_and_its_tick(self):
        self.put([self.row("a", setting="Capture bar")])
        cd.set_news_tick("a", "problem", "the bar is too small", self.ticks, now=lambda: 1800000000)
        row = cd.news_page(cd.load_news(self.news), cd.load_news_ticks(self.ticks))["groups"][0]["rows"][0]
        self.assertEqual(row, {"id": "a", "title": "Thing a", "try": "Do it", "right": "It works", "setting": "Capture bar",
                               "kind": "", "state": "problem", "note": "the bar is too small", "when": 1800000000})

    def test_counts_follow_the_ticks(self):
        self.put([self.row("a"), self.row("b"), self.row("c")])
        cd.set_news_tick("a", "good", "", self.ticks)
        cd.set_news_tick("b", "problem", "x", self.ticks)
        page = cd.news_page(cd.load_news(self.news), cd.load_news_ticks(self.ticks))
        self.assertEqual((page["count"], page["open"], page["good"], page["problem"]), (3, 1, 1, 1))

    def test_an_empty_state_takes_the_tick_away(self):
        cd.set_news_tick("a", "good", "", self.ticks)
        cd.set_news_tick("a", "", "", self.ticks)
        self.assertEqual(cd.load_news_ticks(self.ticks), {})

    def test_a_tick_of_a_thing_that_left_the_list_is_kept_but_not_counted(self):
        self.put([self.row("a")])
        cd.set_news_tick("gone", "good", "", self.ticks)
        page = cd.news_page(cd.load_news(self.news), cd.load_news_ticks(self.ticks))
        self.assertEqual((page["count"], page["good"]), (1, 0))
        self.assertIn("gone", cd.load_news_ticks(self.ticks))

    def test_an_unknown_state_is_refused(self):
        for state in ("done", None, 3):
            with self.assertRaises(cd.DeskError):
                cd.set_news_tick("a", state, "", self.ticks)
        with self.assertRaises(cd.DeskError):
            cd.set_news_tick("", "good", "", self.ticks)

    def test_a_long_note_is_cut(self):
        cd.set_news_tick("a", "problem", "x" * 900, self.ticks)
        self.assertEqual(len(cd.load_news_ticks(self.ticks)["a"]["note"]), cd.NEWS_NOTE_MAX)

    def test_broken_rows_and_doubles_are_left_out(self):
        self.put([self.row("a"), {"id": "b"}, "words", self.row("a"), self.row("c", day="yesterday"), self.row("d", title="")])
        self.assertEqual([r["id"] for r in cd.load_news(self.news)], ["a"])

    def test_a_broken_file_is_an_empty_list(self):
        with open(self.news, "w", encoding="utf-8") as f:
            f.write("{not json")
        self.assertEqual(cd.load_news(self.news), [])

    def test_a_broken_tick_file_is_kept_aside_on_the_next_tick(self):
        os.makedirs(os.path.dirname(self.ticks))
        with open(self.ticks, "w", encoding="utf-8") as f:
            f.write("{not json")
        self.assertEqual(cd.load_news_ticks(self.ticks), {})
        cd.set_news_tick("a", "good", "", self.ticks)
        self.assertTrue(os.path.isfile(self.ticks + ".bad"))
        self.assertEqual(cd.load_news_ticks(self.ticks)["a"]["state"], "good")


class ShippedNewsTests(unittest.TestCase):
    """The list that ships with Field Desk."""

    def test_every_row_is_readable_and_ids_are_unique(self):
        with open(cd.NEWS_FILE, encoding="utf-8") as f:
            raw = json.load(f)
        rows = cd.load_news()
        self.assertEqual(len(rows), len(raw))
        self.assertGreater(len(rows), 20)

    def test_every_named_setting_is_a_row_of_the_settings_page(self):
        here = os.path.dirname(cd.NEWS_FILE)
        with open(os.path.join(here, "ui", "app.js"), encoding="utf-8") as f:
            page = f.read()
        with open(os.path.join(here, "ui", "index.html"), encoding="utf-8") as f:
            page += f.read()
        for row in cd.load_news():
            if row["setting"]:
                self.assertIn('"' + row["setting"] + '"', page.replace(">" + row["setting"] + "<", '"' + row["setting"] + '"'),
                              row["id"])


if __name__ == "__main__":
    unittest.main()
