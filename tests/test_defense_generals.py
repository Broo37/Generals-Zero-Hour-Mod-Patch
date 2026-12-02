import os
import re
import unittest

from tests.paths import CHAOS_GIB, GAME_DIR, HAVE_CHAOS_INI
from tools import bigfile
from tools import cameo_names as cn

CHAOS_DIR = os.path.dirname(CHAOS_GIB)
LONGEST_GATE = "North-west gate"


def _constructs(chaos, sets):
    """Lower-case Object names of the DOZER_CONSTRUCT buttons in those CommandSets."""
    CS, CB = chaos.ini["CommandSet"], chaos.ini["CommandButton"]
    out = set()
    for s in sets:
        for _k, button in cn._fields(CS.get(s, {"lines": []})["lines"]):
            d = dict(cn._fields(CB.get(button.lower(), {"lines": []})["lines"]))
            if d.get("Command") == "DOZER_CONSTRUCT" and d.get("Object"):
                out.add(d["Object"].lower())
    return out


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos v49 not installed")
class GeneralTableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import defense_generals as dg
        cls.dg = dg
        cls.chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)

    def test_twelve_generals(self):
        G = self.dg.GENERALS
        self.assertEqual([g.index for g in G], list(range(1, 13)))
        self.assertEqual(len({g.key for g in G}), 12)
        text = bigfile.read_file(CHAOS_GIB, "Data\\INI\\ChallengeMode.ini").decode("latin-1")
        personas = re.findall(r"^\s*GeneralPersona(\d+)\s*$(.*?)^\s*END\s*$", text, re.M | re.S | re.I)
        order = [re.search(r"PlayerTemplate\s*=\s*(\S+)", body).group(1)
                 for _n, body in sorted(personas, key=lambda p: int(p[0]))]
        self.assertEqual([g.template for g in G], order)

    def test_cc_and_dozer_exist(self):
        OB = self.chaos.ini["Object"]
        for g in self.dg.GENERALS:
            self.assertIn(g.cc.lower(), OB, g.key)
            self.assertIn(g.dozer.lower(), OB, g.key)
            self.assertTrue(g.cc.startswith(g.key + "_") and g.dozer.startswith(g.key + "_"), g.key)

    def test_roles_complete(self):
        for g in self.dg.GENERALS:
            self.assertEqual(set(g.roles), set(self.dg.ROLES), g.key)

    def test_buildings_exist_and_buildable(self):
        OB = self.chaos.ini["Object"]
        for g in self.dg.GENERALS:
            buildable = _constructs(self.chaos, self._sets(g.dozer))
            for role, b in g.roles.items():
                if b is None:
                    continue
                self.assertEqual(b.key, b.templates[0], (g.key, role))
                for t in b.templates:
                    self.assertIn(t.lower(), OB, (g.key, role, t))
                    self.assertIn("STRUCTURE", (cn._first(OB, t, "KindOf") or "").split(), (g.key, role, t))
                self.assertIn(b.templates[0].lower(), buildable, (g.key, role))

    def _sets(self, dozer):
        """The dozer's own CommandSet plus every CommandSet a CommandSetUpgrade switches it to."""
        OB = self.chaos.ini["Object"]
        out, o, depth = set(), OB.get(dozer.lower()), 0
        while o and depth < 5:
            for line in o["lines"]:
                m = re.match(r"\s*(CommandSet|CommandSetAlt)\s*=\s*(\S+)", line)
                if m:
                    out.add(m.group(2).lower())
            o, depth = OB.get((o["parent"] or "").lower()), depth + 1
        return out

    def test_names_are_chaos_text(self):
        OB = self.chaos.ini["Object"]
        for g in self.dg.GENERALS:
            for role, b in g.roles.items():
                if b is None:
                    continue
                label = cn._first(OB, b.templates[0], "DisplayName") or ""
                text = cn._clean(self.chaos.strings.get(label.lower(), ""))
                self.assertTrue(text, (g.key, role, label))
                self.assertIn(b.name, (text, re.sub(r"\s*\([^()]*\)$", "", text)), (g.key, role))
                self.assertTrue(b.name.isascii(), (g.key, role, b.name))

    def test_picks_fit_roles(self):
        """Each pick is a candidate that does its role: hits air, hits ground, detects, downs ballistic missiles."""
        fits = {"anti_air": lambda c: c["air"] in ("now", "later"),
                "anti_tank": lambda c: c["ground"] in ("now", "later"),
                "anti_infantry": lambda c: c["ground"] in ("now", "later"),
                "detector": lambda c: c["detector"],
                "anti_missile": lambda c: "AntiBallisticMissile" in c["anti_missile"].split()}
        for g in self.dg.GENERALS:
            cands = {c["template"].lower(): c for c in self.dg.candidates(self.chaos, g)}
            for role, b in g.roles.items():
                if b is not None:
                    self.assertIn(b.key.lower(), cands, (g.key, role))
                    self.assertTrue(fits[role](cands[b.key.lower()]), (g.key, role, cands[b.key.lower()]))

    def test_corner_label_fits(self):
        for g in self.dg.GENERALS:
            for role, b in g.roles.items():
                if b is not None:
                    label = f"{LONGEST_GATE}, {b.name} left:"
                    self.assertLessEqual(len(label), 60, (g.key, role, label))


if __name__ == "__main__":
    unittest.main()
