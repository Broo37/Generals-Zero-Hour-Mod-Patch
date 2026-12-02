"""Warning, fire, clear and cancel scripts for one warned strike (tools/warn.py)."""
import unittest

from tests.paths import CHAOS_GIB, HAVE_CHAOS, MAP_NAME
from tests.test_mapwrite import values
from tools import bigfile, mapfile, mapwrite

GE, EQ = 3, 2


def calls(s):
    return [(a.name, values(a)) for a in s.actions]


def conds(s):
    return [[(c.name, values(c)) for c in cl] for cl in s.conditions]


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class WarnTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import warn
        cls.w = warn
        cls.base, cls.m = mapwrite.ensure_names(mapfile.decompress_map(bigfile.read_file(CHAOS_GIB, MAP_NAME)),
                                                list(mapwrite.SPEC))

    def read(self, chunks):
        out = mapwrite.insert_scripts(self.base, chunks)
        return {s.name: s for s in mapfile.iter_scripts(out)[:len(chunks)]}

    def test_names(self):
        n = self.w.names("SW Scud")
        self.assertEqual(n, {"marker": "PRIV Mark SW Scud", "launch": "PRIV SW Scud Launch",
                             "clear": "PRIV SW Scud Clear", "give_up": "PRIV SW Scud Give Up",
                             "pending": "PRIV SW Scud Pending", "clear_script": "PRIV SW Scud Clear",
                             "cancel_script": "PRIV SW Scud Cancel"})
        self.assertEqual(self.w.warn_name("SW Scud", "Base 2"), "PRIV SW Scud Warn Base 2")
        self.assertEqual(self.w.fire_name("SW Scud", "Far", 1), "PRIV SW Scud Fire Far 1")

    def test_warn_actions_spawn_and_announce(self):
        spot = self.w.Spot("base", (500.0, 600.0, 31.25), None)
        acts = self.w.warn_actions("SW Scud", spot, 250, ["PRIV SW Scud Fire Base 0"])
        self.assertEqual(acts, [
            ("UNIT_SPAWN_NAMED_LOCATION_ORIENTATION",
             ["PRIV Mark SW Scud", "PRIVStrikeMarker250", "team", (500.0, 600.0, 31.25), 0.0]),
            ("OBJECT_CREATE_RADAR_EVENT", ["PRIV Mark SW Scud", 3]),
            ("PLAY_SOUND_EFFECT", ["AirRaidSiren"]),
            ("SHOW_MILITARY_CAPTION", ["PRIV:SWScudBase", 8000]),
            ("SET_MILLISECOND_TIMER", ["PRIV Caption Busy", 8.0]),
            ("SET_MILLISECOND_TIMER", ["PRIV SW Scud Launch", 30.0]),
            ("DISPLAY_COUNTDOWN_TIMER", ["PRIV SW Scud Launch", "PRIV:SWScudClock"]),
            ("SET_MILLISECOND_TIMER", ["PRIV SW Scud Give Up", 90.0]),
            ("ENABLE_SCRIPT", ["PRIV SW Scud Fire Base 0"]),
            ("ENABLE_SCRIPT", ["PRIV SW Scud Cancel"]),
        ])
        # the actions encode against the real map
        s = self.read([mapwrite.encode_script(self.m, "PRIV T", [("CONDITION_TRUE", [])], acts, oneshot=True,
                                              delay=0)])["PRIV T"]
        self.assertEqual(s.actions[0].params[3].coord, (500.0, 600.0, 31.25))

    def test_warn_sets_busy(self):
        # one timer for every strike: while it runs, a strike caption is on screen
        self.assertEqual(self.w.BUSY, "PRIV Caption Busy")
        for key, spot in (("SW Scud", self.w.Spot("base", (500.0, 600.0, 31.25), None)),
                          ("PW 2", self.w.Spot("far", None, "Waypoint 6"))):
            acts = self.w.warn_actions(key, spot, 300, [])
            caption = [name for name, _ in acts].index("SHOW_MILITARY_CAPTION")
            self.assertEqual(acts[caption + 1], ("SET_MILLISECOND_TIMER", [self.w.BUSY, 8.0]))

    def test_waypoint_spot_uses_create_at_waypoint(self):
        acts = self.w.warn_actions("PW 2", self.w.Spot("far", None, "Waypoint 6"), 300, [])
        self.assertEqual(acts[0], ("CREATE_NAMED_ON_TEAM_AT_WAYPOINT",
                                   ["PRIV Mark PW 2", "PRIVStrikeMarker300", "team", "Waypoint 6"]))
        self.assertEqual(acts[3], ("SHOW_MILITARY_CAPTION", ["PRIV:PW2Far", 8000]))

    def test_fire_scripts_per_source(self):
        srcs = [self.w.Source("named", "Nuke1", None), self.w.Source("team", "teamAIOpponent", None),
                self.w.Source("type", "AirF_AmericaParticleCannonUplink", "teamAirGen_Grainger")]
        allf = [self.w.fire_name("K", "Base", j) for j in range(3)] + ["PRIV K Fire Far 0"]
        chunks = self.w.fire_scripts(self.m, "K", "Base", "AIOpponent", "SuperweaponNeutronMissile",
                                     "Nuke_Command_NeutronMissile", srcs, all_fires=allf, pending_value=1,
                                     after_fire=[("ENABLE_SCRIPT", ["PRIV K Wait"])], clear_s=30.0)
        got = self.read(chunks)
        self.assertEqual(sorted(got), sorted(allf[:3]))
        base = [("TIMER_EXPIRED", ["PRIV K Launch"]), ("COUNTER", ["PRIV K Pending", EQ, 1])]
        f0, f1, f2 = (got[n] for n in allf[:3])
        self.assertEqual(conds(f0), [base + [("NAMED_OWNED_BY_PLAYER", ["Nuke1", "AIOpponent"])]])
        self.assertEqual(conds(f1), [base])
        self.assertEqual(conds(f2), [base + [("PLAYER_HAS_OBJECT_COMPARISON",
                                              ["AIOpponent", GE, 1, "AirF_AmericaParticleCannonUplink"])]])
        self.assertEqual(calls(f0)[0], ("NAMED_FIRE_SPECIAL_POWER_AT_NAMED",
                                        ["Nuke1", "SuperweaponNeutronMissile", "PRIV Mark K"]))
        self.assertEqual(calls(f1)[0], ("TEAM_USE_COMMANDBUTTON_ABILITY_ON_NAMED",
                                        ["teamAIOpponent", "Nuke_Command_NeutronMissile", "PRIV Mark K"]))
        self.assertEqual(calls(f2)[0], ("TEAM_USE_COMMANDBUTTON_ABILITY_ON_NAMED",
                                        ["teamAirGen_Grainger", "Nuke_Command_NeutronMissile", "PRIV Mark K"]))
        for name, s in got.items():
            self.assertEqual((s.active, s.oneshot), (0, 1))
            disabled = {v[0] for n, v in calls(s) if n == "DISABLE_SCRIPT"}
            self.assertEqual(disabled, set(allf) - {name})
            self.assertEqual(calls(s)[-1], ("ENABLE_SCRIPT", ["PRIV K Wait"]))

    def test_fire_always_resets(self):
        # Review Focus 4: whatever happens to the source, the launch timer alone ends the warning
        chunks = self.w.fire_scripts(self.m, "PW 0", "Power", "AIOpponent", "SuperweaponEMPPulse", "Command_EMPPulse",
                                     [self.w.Source("team", "teamAIOpponent", None)], all_fires=["PRIV PW 0 Fire Power 0"],
                                     pending_value=None, after_fire=[], clear_s=60.0)
        s = self.read(chunks)["PRIV PW 0 Fire Power 0"]
        self.assertEqual(conds(s), [[("TIMER_EXPIRED", ["PRIV PW 0 Launch"]), ("COUNTER", ["PRIV PW 0 Pending", GE, 1])]])
        self.assertEqual(calls(s)[1:], [("SET_COUNTER", ["PRIV PW 0 Pending", 0]),
                                        ("HIDE_COUNTDOWN_TIMER", ["PRIV PW 0 Launch"]),
                                        ("SET_MILLISECOND_TIMER", ["PRIV PW 0 Clear", 60.0]),
                                        ("ENABLE_SCRIPT", ["PRIV PW 0 Clear"])])

    def test_cleanup_and_cancel(self):
        # Review Focus 2: the ring and clock go away after the strike, or after 90 s if nothing could fire
        got = self.read(self.w.cleanup_scripts(self.m, "SW Scud", ["PRIV SW Scud Fire Base 0", "PRIV SW Scud Fire Far 0"],
                                               on_cancel=[("ENABLE_SCRIPT", ["PRIV SW Scud Wait"])]))
        clear, cancel = got["PRIV SW Scud Clear"], got["PRIV SW Scud Cancel"]
        self.assertEqual((clear.active, clear.oneshot, cancel.active, cancel.oneshot), (0, 1, 0, 1))
        self.assertEqual(conds(clear), [[("TIMER_EXPIRED", ["PRIV SW Scud Clear"])]])
        self.assertEqual(calls(clear), [("NAMED_DELETE", ["PRIV Mark SW Scud"])])
        self.assertEqual(conds(cancel), [[("TIMER_EXPIRED", ["PRIV SW Scud Give Up"]),
                                          ("COUNTER", ["PRIV SW Scud Pending", GE, 1])]])
        self.assertEqual(calls(cancel), [("NAMED_DELETE", ["PRIV Mark SW Scud"]),
                                         ("HIDE_COUNTDOWN_TIMER", ["PRIV SW Scud Launch"]),
                                         ("SET_COUNTER", ["PRIV SW Scud Pending", 0]),
                                         ("DISABLE_SCRIPT", ["PRIV SW Scud Fire Base 0"]),
                                         ("DISABLE_SCRIPT", ["PRIV SW Scud Fire Far 0"]),
                                         ("ENABLE_SCRIPT", ["PRIV SW Scud Wait"])])

    def test_strings(self):
        s = self.w.strike_strings("SW Scud", "SuperweaponScudStorm", ["base", "far"], long_clock=True)
        self.assertEqual(s, {"PRIV:SWScudBase": "ENEMY SCUD STORM INCOMING - GET OUT OF THE RED RING",
                             "PRIV:SWScudFar": "ENEMY SCUD STORM INCOMING - LANDS AWAY FROM YOUR BASE",
                             "PRIV:SWScudClock": "Scud Storm launch: ", "PRIV:SWScudLong": "Scud Storm: "})


if __name__ == "__main__":
    unittest.main()
