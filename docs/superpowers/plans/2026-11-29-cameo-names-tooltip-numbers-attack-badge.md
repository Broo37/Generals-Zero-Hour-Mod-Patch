# Cameo Names: tooltip numbers + "what it can hit" badge Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every Chaos build tooltip gets a line with its own unit's numbers (`HP 1100 · Range 175 · Speed 20 · Build 20s`), and every picture of something that can attack gets a jet-over-tank badge top left (filled = can hit now, outlined = later, dim = no), in all three Cameo Names looks.

**Architecture:** All new code goes in `tools/cameo_names.py` (the add-on's one module, as today), in a new section "numbers and what a unit can hit" that reads Chaos's Object, Weapon and Locomotor blocks already parsed by `parse_ini`. Part 1 adds `Data\Generals.str` (Tooltip Marks' marked copy plus one `CCN_TIP:<button>` text per build button) to the archive and repoints each build button's `DescriptLabel`. Part 2 adds a `hit` field to collected buttons and redrawn pictures, makes it part of the cell key, and draws the badge in every painter.

**Tech Stack:** Python 3 (stdlib + Pillow), unittest, the repo's `tools/bigfile.py` and `tools/tooltip_marks.py`.

**Spec:** `docs/superpowers/specs/2026-11-29-cameo-names-tooltip-numbers-attack-badge-design.md` (read its "Plan-time findings" section: crew from birth, car-bomb sets dropped first, LF line ends).

## Global Constraints

- Search with `rg` or the Grep tool only; never `grep`, `egrep`, `fgrep` or `git grep`. Put this rule in every subagent prompt.
- Run Python as `python -I`. Tests: `python -I -m unittest discover -s tests -t .` (whole suite, about 3 min); one class: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k <ClassName>`.
- Chaos's and the game's archives are only read, never written. Installing into Program Files is not part of this plan (needs UAC and the user's go).
- Commit only on the feature branch, never push, never commit `dist/` or personal info. End each commit message with the session's attribution lines.
- Chaos's text stays as Chaos wrote it (keep jokes and spelling): our Generals.str is Tooltip Marks' output byte for byte, with entries only appended.
- Generals.str is Latin-1 only: the separator is `" \xb7 "` (middle dot). Encode with `latin-1`.
- Numbers line: `HP · Range · Speed · Build`, whole numbers (round half up), Build with one decimal when not whole and an `s` (`Build 7.5s`), a field left out when it cannot be read.
- Badge colours and sizes (CELL 120 x 96): box black alpha 150, radius 4.5, (1, 1) to (20, 36); tiles 15 px at (3, 3) air and (3, 19) ground, radius 2.5; silhouettes 11 px at tile + 2 (`icon_mask("Aircraft")` / `icon_mask("Vehicle")`); air (94, 200, 255), ground (242, 169, 59), silhouette on a lit tile (10, 10, 12), off silhouette (86, 86, 92); outline 1.3 px; drawn 4x and scaled down with LANCZOS.
- Harmless damage types (weapon does not count): `STATUS, HAZARD_CLEANUP, HEALING, DEPLOY, DISARM, SURRENDER, HACK` and every `SUBDUAL_*`. No damage threshold.

## Review Focus

- A button defined twice in CommandButton.ini: every copy's `DescriptLabel` is repointed, like `ButtonImage` today (test in Task 3).
- A reskin of a reskin (`ObjectReskin TankD TankB`, `TankB` a reskin of `Tank`): numbers and badge come through the whole chain; a reskin's own `WeaponSet` replaces all inherited ones (tests in Tasks 1, 2, 5).
- A weapon named in another case than its `Weapon` block (`Weapon = PRIMARY flak`): still read (tests in Tasks 1, 5).
- `SET_NORMAL` naming a missing Locomotor, or a value that is not a number: only that field is left out (test in Task 2).
- A build button whose object is missing or has no readable number: it keeps Chaos's label and gets no entry, so no "MISSING" tooltip (test in Task 3).

---

### Setup (before Task 1)

- [ ] The tidy and RPD-fix work is still uncommitted on `main` and touches the same files. Only with the user's yes, commit it on `main` first (not pushed): `tools/cameo_names.py`, `tests/test_cameo_names.py`, `tools/tooltip_marks.py`, `tests/test_tooltip_marks.py`, the changed docs, `README.md`, `previews/cameo-names-tidy.png`. Leave the exe-patch files (`build_exe_patch.py`, `tools/patch_exe.py`, `tests/test_patch_exe.py`, their docs) untouched and uncommitted. Commit the new spec and this plan in the same go.
- [ ] `git switch -c tooltip-numbers-attack-badge` in this folder (no worktree: `dist\`, the install scripts and the scratchpad paths all point here).
- [ ] Baseline: run the whole suite, expect 259 tests OK.

---

### Task 1: Weapon sets, the real-attack rule, crews

**Files:**
- Modify: `tools/cameo_names.py` (new section `# ---------------- numbers and what a unit can hit (2026-11-29)` just before `# ---- Chaos pictures redrawn in place`)
- Test: `tests/test_cameo_names.py` (new `FAKE_UNITS_INI`, class `WeaponTests`)

**Interfaces:**
- Consumes: `_fields(lines)`, `_first(blocks, name, key)`, `parse_ini`, `chaos.ini` (dict of kind -> {name_lower: block}).
- Produces:
  - `WeaponSet = collections.namedtuple("WeaponSet", "conditions weapons")`: `conditions` a frozenset of upper-case words (`Conditions = None` -> empty); `weapons` a dict `{slot: weapon}` for slots `PRIMARY` / `SECONDARY` / `TERTIARY`, without `NONE` weapons and without a slot the set never fires on its own (`AutoChooseSources = <slot> NONE`).
  - `NO_HARM = frozenset({"STATUS", "HAZARD_CLEANUP", "HEALING", "DEPLOY", "DISARM", "SURRENDER", "HACK"})` (plus every `SUBDUAL_*`).
  - `weapon_sets(chaos, obj: str) -> list[WeaponSet]`
  - `hits(chaos, weapon: str) -> tuple[bool, bool]` as `(air, ground)`
  - `contains(chaos, obj: str) -> list[tuple[str, dict]]` as `[(module name, {field: value})]`
  - `now_set(chaos, obj: str) -> WeaponSet | None`

- [ ] **Step 1: Write the fake INI and the failing tests**

Add after `CleanTests`. The same fake INI serves Tasks 1, 2, 3 and 5.

```python
FAKE_UNITS_INI = """
Weapon Gun
  AttackRange = 175.0
  DamageType = ARMOR_PIERCING
End
Weapon Flak
  AttackRange = 290.0
  PrimaryDamage = 0.0001
  DamageType = SMALL_ARMS
  AntiAirborneVehicle = Yes
  AntiGround = No
End
Weapon Marker
  AttackRange = 200.0
  DamageType = STATUS
End
Weapon Cleaner
  AttackRange = 100.0
  DamageType = HAZARD_CLEANUP
End
Weapon Emp
  AttackRange = 150.0
  DamageType = SUBDUAL_VEHICLE
  AntiAirborneVehicle = Yes
End
Weapon ParaGun
  AttackRange = 120.0
  AntiAirborneInfantry = Yes
  AntiGround = No
End
Weapon Boom
  AttackRange = 5.0
End
Weapon Spear
  AttackRange = 37.5
End
Locomotor TankLoco
  Speed = 20
End
Locomotor SwimLoco
  Speed = 99
End

Object Tank
  KindOf = VEHICLE SELECTABLE
  BuildTime = 20.0
  Locomotor = SET_WANDER SwimLoco
  Locomotor = SET_NORMAL TankLoco SwimLoco
  Body = ActiveBody ModuleTag_Body
    MaxHealth = 1100.0
    InitialHealth = 1100.0
  End
  WeaponSet
    Conditions = None
    Weapon = PRIMARY Gun
  End
  WeaponSet
    Conditions = PLAYER_UPGRADE
    Weapon = PRIMARY Gun
    Weapon = SECONDARY Flak
  End
  WeaponSet
    Conditions = CARBOMB
    Weapon = PRIMARY Boom
  End
End
Object Spotter
  KindOf = VEHICLE SELECTABLE
  BuildTime = 10.0
  Body = ActiveBody ModuleTag_Body
    MaxHealth = 300.0
  End
  WeaponSet
    Conditions = None
    Weapon = PRIMARY Marker
    Weapon = SECONDARY Flak
  End
  Behavior = OverlordContain ModuleTag_Turret
    Slots = 1
    AllowInsideKindOf = PORTABLE_STRUCTURE
    PassengersAllowedToFire = Yes
    PayloadTemplateName = SpotterTurret
  End
End
Object SpotterTurret
  KindOf = PORTABLE_STRUCTURE
  WeaponSet
    Conditions = None
    Weapon = PRIMARY Flak
  End
End
Object Medic
  KindOf = VEHICLE SELECTABLE
  WeaponSet
    Conditions = None
    Weapon = PRIMARY Cleaner
  End
End
Object Fake
  KindOf = STRUCTURE
  WeaponSet
    Conditions = None
    Weapon = PRIMARY Boom
    AutoChooseSources = PRIMARY NONE
  End
End
Object Truck
  KindOf = VEHICLE SELECTABLE
  WeaponSet
    Conditions = CARBOMB
    Weapon = PRIMARY Boom
  End
End
Object Bus
  KindOf = VEHICLE SELECTABLE
  Behavior = TransportContain ModuleTag_Bus
    Slots = 8
    PassengersAllowedToFire = Yes
  End
End
Object Soldier
  KindOf = INFANTRY SELECTABLE
  WeaponSet
    Conditions = None
    Weapon = PRIMARY Gun
  End
End
Object AASoldier
  KindOf = INFANTRY SELECTABLE
  WeaponSet
    Conditions = None
    Weapon = PRIMARY flak
  End
End
Object GunBus
  KindOf = VEHICLE SELECTABLE
  Behavior = TransportContain ModuleTag_Bus
    Slots = 8
    PassengersAllowedToFire = Yes
    InitialPayload = AASoldier 1
  End
End
Object Crawler
  KindOf = VEHICLE SELECTABLE
  Behavior = TransportContain ModuleTag_Bus
    Slots = 8
    InitialPayload = Soldier 2
  End
End
Object Bunker
  KindOf = STRUCTURE
  Behavior = GarrisonContain ModuleTag_Garrison
    ContainMax = 5
  End
End
Object Bike
  KindOf = VEHICLE SELECTABLE
  WeaponSet
    Conditions = None
  End
  WeaponSet
    Conditions = WEAPON_RIDER1
    Weapon = PRIMARY Gun
  End
  WeaponSet
    Conditions = WEAPON_RIDER2
    Weapon = PRIMARY Flak
  End
  Behavior = RiderChangeContain ModuleTag_Riders
    Rider1 = Soldier RIDER1 WEAPON_RIDER1 STATUS_RIDER1 BikeCommandSet SET_NORMAL
    Rider2 = AASoldier RIDER2 WEAPON_RIDER2 STATUS_RIDER2 BikeCommandSet SET_NORMAL
    InitialPayload = Soldier 1
  End
End
Object Para
  KindOf = INFANTRY SELECTABLE
  WeaponSet
    Conditions = None
    Weapon = PRIMARY ParaGun
  End
End
Object Jammer
  KindOf = VEHICLE SELECTABLE
  WeaponSet
    Conditions = None
    Weapon = PRIMARY Emp
  End
End
Object Spearman
  KindOf = INFANTRY SELECTABLE
  WeaponSet
    Conditions = None
    Weapon = PRIMARY Spear
  End
End
ObjectReskin TankB Tank
  BuildTime = 7.5
End
ObjectReskin TankC Tank
  WeaponSet
    Conditions = None
    Weapon = PRIMARY Flak
  End
End
ObjectReskin TankD TankB
Object Stub
  KindOf = VEHICLE SELECTABLE
  BuildTime = 12.0
  BuildVariations = Tank TankB
End
Object MixStub
  KindOf = VEHICLE SELECTABLE
  BuildTime = 12.0
  BuildVariations = Tank Spotter
End
Object GhostStub
  KindOf = VEHICLE SELECTABLE
  BuildVariations = Tank Missing
End
Object LostLoco
  KindOf = VEHICLE SELECTABLE
  BuildTime = 5
  Locomotor = SET_NORMAL NoSuchLoco
End
Object Plain
  KindOf = STRUCTURE
End
Object Odd
  KindOf = STRUCTURE
  BuildTime = 30
  Body = StructureBody ModuleTag_Body
    MaxHealth = lots
  End
End
"""


def _fake_units(extra=""):
    chaos = cn.Chaos.__new__(cn.Chaos)          # real Chaos methods on a tiny INI instead of the archives
    chaos.ini, chaos.strings = cn.parse_ini([FAKE_UNITS_INI + extra]), {}
    return chaos


class WeaponTests(unittest.TestCase):
    """Reading weapon sets, the real-attack rule and crews (2026-11-29 design, part 2)."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake_units()

    def sets(self, obj):
        return [(sorted(s.conditions), s.weapons) for s in cn.weapon_sets(self.chaos, obj)]

    def test_weapon_sets_in_order_car_bomb_dropped(self):
        self.assertEqual(self.sets("Tank"), [([], {"PRIMARY": "Gun"}),
                                             (["PLAYER_UPGRADE"], {"PRIMARY": "Gun", "SECONDARY": "Flak"})])
        self.assertEqual(self.sets("Truck"), [])          # only a car-bomb set: nothing left (plan-time finding 2)

    def test_never_auto_slot_dropped(self):
        self.assertEqual(self.sets("Fake"), [([], {})])   # Chaos's fake buildings: SuicideWeapon, AutoChoose NONE

    def test_reskin_chain_inherits_own_sets_replace(self):
        self.assertEqual(self.sets("TankD"), self.sets("Tank"))            # reskin of a reskin
        self.assertEqual(self.sets("TankC"), [([], {"PRIMARY": "Flak"})])  # own WeaponSet replaces all inherited

    def test_hits(self):
        self.assertEqual(cn.hits(self.chaos, "Gun"), (False, True))    # AntiGround unset: Yes (Weapon.cpp default)
        self.assertEqual(cn.hits(self.chaos, "Flak"), (True, False))   # tiny damage still counts
        self.assertEqual(cn.hits(self.chaos, "flak"), (True, False))   # names ignore case
        for w in ("Marker", "Cleaner", "Emp", "ParaGun", "NoSuchWeapon"):
            self.assertEqual(cn.hits(self.chaos, w), (False, False), w)

    def test_contains(self):
        mods = cn.contains(self.chaos, "GunBus")
        self.assertEqual([m for m, _f in mods], ["TransportContain"])
        self.assertEqual(mods[0][1]["InitialPayload"], "AASoldier 1")
        self.assertEqual([m for m, _f in cn.contains(self.chaos, "Bunker")], ["GarrisonContain"])
        self.assertEqual(cn.contains(self.chaos, "Tank"), [])

    def test_now_set(self):
        self.assertEqual(cn.now_set(self.chaos, "Tank").weapons, {"PRIMARY": "Gun"})
        self.assertEqual(cn.now_set(self.chaos, "Bike").weapons, {"PRIMARY": "Gun"})   # born with its Rider1
        self.assertIsNone(cn.now_set(self.chaos, "Truck"))
```

- [ ] **Step 2: Run it to see it fail**

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k WeaponTests`
Expected: 6 errors, `AttributeError: module 'tools.cameo_names' has no attribute 'weapon_sets'` (and the others).

- [ ] **Step 3: Confirm the engine defaults**

Read the `WeaponTemplate` constructor in `GeneralsMD/Code/GameEngine/Source/GameLogic/Object/Weapon.cpp` of github.com/electronicarts/CnC_Generals_Zero_Hour (WebFetch). Expected: the anti mask defaults to ground only (`m_antiMask = WEAPON_ANTI_GROUND`) and the damage type to `DAMAGE_EXPLOSION`. Cite both in the code comment. If the source says otherwise, stop and rule (the tests above assume these defaults).

- [ ] **Step 4: Implement `WeaponSet`, `NO_HARM`, `weapon_sets`, `hits`, `contains`, `now_set`**

- `weapon_sets`: walk the object's own lines (`chaos.ini["Object"][obj.lower()]["lines"]`); a line that is exactly `WeaponSet` (any case) opens a set, the next `End` line closes it; read `Conditions`, `Weapon = <slot> <name>`, `AutoChooseSources = <slot> <sources...>` (first source `NONE` means never). An object with no `WeaponSet` of its own uses its parent's, recursively, depth 5 at most (ThingTemplate clears copied sets at a reskin's first own `WeaponSet`). Drop sets whose conditions include `CARBOMB` after that choice. Missing object: `[]`.
- `hits`: the `Weapon` block by lower-case name; missing: `(False, False)`. `DamageType` (default `EXPLOSION`) in `NO_HARM` or starting with `SUBDUAL_`: `(False, False)`. Air = `AntiAirborneVehicle` (default No) is Yes; ground = `AntiGround` (default Yes) is Yes; compare the first word, lower-case, to `yes`.
- `contains`: modules of the object's own lines, else its parent's (depth 5): from a `Behavior = <Name>Contain <tag>` line (`\w*Contain` ends the module name) to the next `End` line; fields via `_fields`.
- `now_set`: active flags = for each `RiderChangeContain` with `InitialPayload = X ...`, the third word of the `Rider<N> = X ...` field whose first word is X (case-insensitive), upper-case. Return the set whose conditions equal the active flags, else the set with no conditions, else the first set, else `None`.

- [ ] **Step 5: Run the class again**

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k WeaponTests`
Expected: `Ran 6 tests ... OK`

- [ ] **Step 6: Commit**

```bash
git add tools/cameo_names.py tests/test_cameo_names.py
git commit -m "Cameo Names: read weapon sets, the real-attack rule and crews"
```

---

### Task 2: The numbers line

**Files:**
- Modify: `tools/cameo_names.py` (same section)
- Test: `tests/test_cameo_names.py` (classes `NumbersTests`, `ChaosUnitTests`)

**Interfaces:**
- Consumes: `now_set`, `hits` (Task 1), `_first`.
- Produces:
  - `DOT = " \xb7 "`
  - `numbers(chaos, obj: str) -> dict[str, str]`: keys in order among `"HP"`, `"Range"`, `"Speed"`, `"Build"`; values formatted (`"1100"`, `"7.5s"`).
  - `numbers_line(chaos, obj: str) -> str`: `"HP 1100 · Range 175 · Speed 20 · Build 20s"`, or `""` when nothing can be read.

- [ ] **Step 1: Write the failing tests**

```python
class NumbersTests(unittest.TestCase):
    """Part 1: the numbers line of a build button's object."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake_units()

    def line(self, obj):
        return cn.numbers_line(self.chaos, obj)

    def test_all_four_numbers(self):
        self.assertEqual(self.line("Tank"), "HP 1100 \xb7 Range 175 \xb7 Speed 20 \xb7 Build 20s")   # SET_NORMAL's first

    def test_range_skips_a_weapon_that_does_no_harm(self):
        # Chaos's Avenger: its PRIMARY only marks targets, its SECONDARY anti-air stand-in has the range
        self.assertEqual(self.line("Spotter"), "HP 300 \xb7 Range 290 \xb7 Build 10s")

    def test_no_range_without_a_real_attack(self):
        for obj in ("Medic", "Truck", "Fake"):
            self.assertNotIn("Range", self.line(obj), obj)

    def test_rider_vehicle_range_from_its_rider_set(self):
        self.assertEqual(cn.numbers(self.chaos, "Bike"), {"Range": "175"})

    def test_build_keeps_one_decimal(self):
        self.assertEqual(self.line("TankB"), "HP 1100 \xb7 Range 175 \xb7 Speed 20 \xb7 Build 7.5s")

    def test_whole_numbers_round_half_up(self):
        self.assertEqual(cn.numbers(self.chaos, "Spearman"), {"Range": "38"})     # AttackRange 37.5

    def test_reskin_of_reskin(self):
        self.assertEqual(self.line("TankD"), self.line("TankB"))

    def test_stub_takes_numbers_its_variations_agree_on(self):
        self.assertEqual(self.line("Stub"), "HP 1100 \xb7 Range 175 \xb7 Speed 20 \xb7 Build 12s")   # its own Build
        self.assertEqual(self.line("MixStub"), "Build 12s")
        self.assertEqual(self.line("GhostStub"), "")                                # a variation is missing

    def test_unreadable_or_missing_numbers_left_out(self):
        self.assertEqual(self.line("Odd"), "Build 30s")                             # MaxHealth = lots
        self.assertEqual(self.line("LostLoco"), "Build 5s")                         # SET_NORMAL names no Locomotor
        self.assertEqual(self.line("Plain"), "")
        self.assertEqual(self.line("NoSuchObject"), "")


@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class ChaosUnitTests(unittest.TestCase):
    """Numbers and badges on the real Chaos v49 objects."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)

    def test_numbers_on_chaos(self):
        line = lambda obj: cn.numbers_line(self.chaos, obj)
        self.assertEqual(line("ChinaTankOverlord"), "HP 1100 \xb7 Range 175 \xb7 Speed 20 \xb7 Build 20s")
        self.assertEqual(line("AmericaTankAvenger"), "HP 300 \xb7 Range 290 \xb7 Speed 40 \xb7 Build 10s")
        self.assertEqual(line("AmericaAirfield"), "HP 1500 \xb7 Build 30s")
        self.assertEqual(line("AirF_AmericaAirfield"), "HP 2500 \xb7 Build 30s")   # shares the Airfield's text
        self.assertEqual(line("AmericaVehicleMedic"), "HP 240 \xb7 Speed 60 \xb7 Build 10s")
        self.assertEqual(line("ChinaGunBattery"), "HP 3000 \xb7 Range 420 \xb7 Build 30s")
        for obj in ("AmericaVehicleCommandTruck", "FakeGLACommandCenter", "ChinaVehicleSupplyTruck",
                    "Armor_AmericaVehicleSupplyTruck"):                            # the last: only a car-bomb set
            self.assertNotIn("Range", line(obj), obj)
```

- [ ] **Step 2: Run them to see them fail**

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k NumbersTests -k ChaosUnitTests`
Expected: errors, `no attribute 'numbers_line'` / `'numbers'`.

- [ ] **Step 3: Implement `DOT`, `numbers`, `numbers_line`**

- HP: `_first(OB, obj, "MaxHealth")` (in Chaos v49 `MaxHealth` appears only inside `Body` modules: 2,784 times, checked).
- Range: in `now_set`, the first of `PRIMARY`, `SECONDARY`, `TERTIARY` whose weapon `hits` anything; its `AttackRange` (`_first(chaos.ini["Weapon"], weapon, "AttackRange")`).
- Speed: the first name of the object's own `Locomotor = SET_NORMAL <name> ...` field, else its parent's (depth 5); that Locomotor block's `Speed`.
- Build: `_first(OB, obj, "BuildTime")` (a stub's own value).
- A stub (`BuildVariations` not empty) takes HP, Range and Speed only if every variation gives the same value (a variation with no value counts as a different value).
- A value is `float(value.split()[0])`; on `ValueError` or a missing value the field is left out. Whole numbers: `str(int(x + 0.5))`. Build: `f"{x:.0f}s"` if whole, else `f"{x:.1f}s"`.

- [ ] **Step 4: Run them to see them pass**

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k NumbersTests -k ChaosUnitTests`
Expected: `Ran 10 tests ... OK`

- [ ] **Step 5: Commit**

```bash
git add tools/cameo_names.py tests/test_cameo_names.py
git commit -m "Cameo Names: the numbers line (HP, Range, Speed, Build) of a build button's object"
```

---

### Task 3: Tooltip texts and the DescriptLabel patch

**Files:**
- Modify: `tools/cameo_names.py` (`patch_buttons`, `Chaos.__init__`, new functions in the same section)
- Test: `tests/test_cameo_names.py` (`PatchButtonsTests`, new `TooltipTextTests`)

**Interfaces:**
- Consumes: `numbers_line` (Task 2), `BUILD`, `Entry`, `_fields`.
- Produces:
  - `str_entries(text: str) -> dict[str, str]`: `{label lower-case: quoted text}` with the regex `Chaos.__init__` uses today; `Chaos.__init__` calls it.
  - `TIP_PREFIX = "CCN_TIP:"`
  - `tip_text(text: str, line: str) -> str`: `text + "\\n" + <leading spaces of the text's last line> + line` (the last line is what follows the last `\n` escape, or the whole text).
  - `append_tips(text: str, tips: dict[str, str]) -> str`: the text ending in a line end, then per tip a blank line, the label, the quoted text and `END`, each line ended by the file's own line end (`"\r\n"` if the text holds one, else `"\n"`).
  - `tooltip_texts(chaos, entries, marked: dict[str, str]) -> dict[str, tuple[str, str]]`: `{button: (TIP_PREFIX + button, tip_text(marked text, numbers line))}` for entries whose CommandButton has `Command` in `BUILD`, an `Object`, a `DescriptLabel` whose lower-case label is in `marked`, and a non-empty numbers line.
  - `patch_buttons(ini: bytes, values: dict[str, str], field: str = "ButtonImage") -> bytes`: as today for any field; the KeyError message names the field.

- [ ] **Step 1: Write the failing tests**

In `PatchButtonsTests`:

```python
    def test_patch_other_field_every_copy(self):
        ini = (b"CommandButton B\r\n  DescriptLabel = CONTROLBAR:Old ; c\r\nEnd\r\n"
               b"CommandButton B\r\n  DescriptLabel   = CONTROLBAR:Old2\r\nEnd\r\n")
        out = cn.patch_buttons(ini, {"B": "CCN_TIP:B"}, "DescriptLabel")
        self.assertEqual(out, ini.replace(b"CONTROLBAR:Old2", b"CCN_TIP:B").replace(b"CONTROLBAR:Old ", b"CCN_TIP:B "))

    def test_patch_other_field_missing_raises(self):
        with self.assertRaises(KeyError):
            cn.patch_buttons(INI, {"Other": "CCN_TIP:Other"}, "DescriptLabel")
```

New class after `NumbersTests`:

```python
FAKE_TIP_BUTTONS = """
CommandButton Cmd_Tank
  Command = UNIT_BUILD
  Object = Tank
  DescriptLabel = CONTROLBAR:TipTank
End
CommandButton Cmd_TankB
  Command = UNIT_BUILD
  Object = TankB
  DescriptLabel = CONTROLBAR:TipTank
End
CommandButton Cmd_Plain
  Command = DOZER_CONSTRUCT
  Object = Plain
  DescriptLabel = CONTROLBAR:TipPlain
End
CommandButton Cmd_Ghost
  Command = UNIT_BUILD
  Object = NoSuchObject
  DescriptLabel = CONTROLBAR:TipTank
End
CommandButton Cmd_NoText
  Command = UNIT_BUILD
  Object = Tank
  DescriptLabel = CONTROLBAR:Missing
End
CommandButton Cmd_Stop
  Command = STOP
  DescriptLabel = CONTROLBAR:TipTank
End
"""


class TooltipTextTests(unittest.TestCase):
    """Part 1: one Generals.str text per build button (approach C)."""

    def test_str_entries(self):
        text = 'A:One\n"First \\n line"\nEND\n\nB:Two\n"Second"\nEND'
        self.assertEqual(cn.str_entries(text), {"a:one": "First \\n line", "b:two": "Second"})

    def test_tip_text_indents_like_the_last_line(self):
        self.assertEqual(cn.tip_text("Tank.\\n\\n + STRONG vs. X\\n - WEAK vs. Y", "HP 1"),
                         "Tank.\\n\\n + STRONG vs. X\\n - WEAK vs. Y\\n HP 1")
        self.assertEqual(cn.tip_text("Tank.\\nWeak vs. Y", "HP 1"), "Tank.\\nWeak vs. Y\\nHP 1")
        self.assertEqual(cn.tip_text("Tank.", "HP 1"), "Tank.\\nHP 1")

    def test_append_tips_in_the_files_own_format(self):
        lf = 'A:One\n"First"\nEND'                       # Chaos v49: LF, no final newline
        self.assertEqual(cn.append_tips(lf, {"CCN_TIP:B": "Two \xb7 2"}), lf + '\n\nCCN_TIP:B\n"Two \xb7 2"\nEND\n')
        crlf = 'A:One\r\n"First"\r\nEND\r\n'
        self.assertEqual(cn.append_tips(crlf, {"CCN_TIP:B": "Two"}), crlf + '\r\nCCN_TIP:B\r\n"Two"\r\nEND\r\n')

    def test_appended_entries_read_back(self):
        out = cn.append_tips('A:One\n"First"\nEND', {"CCN_TIP:B": "Two", "CCN_TIP:C": "Three"})
        self.assertEqual(cn.str_entries(out), {"a:one": "First", "ccn_tip:b": "Two", "ccn_tip:c": "Three"})

    def test_one_text_per_build_button(self):
        # Cmd_TankB shares Cmd_Tank's Chaos text but gets its own numbers (the Airfield / Air Force Airfield case);
        # no number (Cmd_Plain), a missing object (Cmd_Ghost), a missing text (Cmd_NoText) or a non-build button
        # (Cmd_Stop): no entry, the button keeps Chaos's label
        chaos = _fake_units(FAKE_TIP_BUTTONS)
        entries = [cn.Entry(b, "N", "Vehicle", "Pic", {}, "")
                   for b in ("Cmd_Tank", "Cmd_TankB", "Cmd_Plain", "Cmd_Ghost", "Cmd_NoText", "Cmd_Stop")]
        marked = {"controlbar:tiptank": "Tank.\\n - WEAK vs. Y", "controlbar:tipplain": "Plain."}
        self.assertEqual(cn.tooltip_texts(chaos, entries, marked), {
            "Cmd_Tank": ("CCN_TIP:Cmd_Tank",
                         "Tank.\\n - WEAK vs. Y\\n HP 1100 \xb7 Range 175 \xb7 Speed 20 \xb7 Build 20s"),
            "Cmd_TankB": ("CCN_TIP:Cmd_TankB",
                          "Tank.\\n - WEAK vs. Y\\n HP 1100 \xb7 Range 175 \xb7 Speed 20 \xb7 Build 7.5s")})
```

- [ ] **Step 2: Run them to see them fail**

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k PatchButtonsTests -k TooltipTextTests`
Expected: the 4 old patch tests pass; the new ones fail or error (`patch_buttons() takes 2 positional arguments`, `no attribute 'str_entries'` ...).

- [ ] **Step 3: Implement**

`patch_buttons` builds its value regex from `field` (the `_IMAGE_LINE` pattern with `ButtonImage` replaced by the escaped field name; value stops at `;` or `//`). `Chaos.__init__` sets `self.strings = str_entries(strs)`. The other functions as in Interfaces.

- [ ] **Step 4: Run them to see them pass, then the whole file**

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k PatchButtonsTests -k TooltipTextTests`
Expected: `Ran 11 tests ... OK`
Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py`
Expected: OK (nothing else changed behaviour).

- [ ] **Step 5: Commit**

```bash
git add tools/cameo_names.py tests/test_cameo_names.py
git commit -m "Cameo Names: one tooltip text per build button, DescriptLabel patch"
```

---

### Task 4: Ship Generals.str with the add-on (part 1 complete)

**Files:**
- Modify: `tools/cameo_names.py` (`Chaos`, `build_files`), `build_cameo_names.py` (docstring, summary line)
- Modify: `docs/cameo-names-install.md`, `docs/tooltip-marks-install.md`, `README.md`
- Test: `tests/test_cameo_names.py` (`CameoBuildTests`)

**Interfaces:**
- Consumes: `tooltip_marks.source_archive`, `tooltip_marks.build_files`, `tooltip_marks.STR_NAME`, `str_entries`, `tooltip_texts`, `append_tips`, `patch_buttons(..., "DescriptLabel")` (Task 3).
- Produces: `Chaos.chaos_dir` (str) and `Chaos.generals_str() -> bytes` (the raw `Data\Generals.str` of `tooltip_marks.source_archive(self.chaos_dir)`); every built archive holds `Data\Generals.str`. `build_files` keeps its return value.

- [ ] **Step 1: Write the failing build tests**

In `CameoBuildTests`: add `STR = "Data\\Generals.str"`; in `setUpClass` add

```python
        cls.str_bytes = bigfile.read_file(cls.out, cls.STR)
        cls.tips = cn.str_entries(cls.str_bytes.decode("latin-1"))
        cls.descript = {b["name"]: dict(fields(b["lines"])).get("DescriptLabel")
                        for b in cn.parse_ini([cls.ours.decode("latin-1")])["CommandButton"].values()}
        cls.chaos_strings = cn.Chaos(CHAOS_DIR, GAME_DIR).strings
```

Change `test_archive_entries` to expect `self.STR` too; add `self.STR` to the file tuples of `test_classic_same_ini_files` and `test_tactical_same_ini_files`. Replace `test_buttons_file_only_images_changed` with:

```python
    def test_buttons_file_only_images_and_tooltips_changed(self):
        a, b = self.chaos.splitlines(keepends=True), self.ours.splitlines(keepends=True)
        self.assertEqual(len(a), len(b))
        for x, y in ((x, y) for x, y in zip(a, b) if x != y):
            for field, prefix in ((rb"ButtonImage", b"CCN_"), (rb"DescriptLabel", b"CCN_TIP:")):
                mx, my = (re.match(rb"^(\s*" + field + rb"\s*=\s*)(\S+)(.*)$", line, re.S) for line in (x, y))
                if mx and my:
                    self.assertEqual((mx.group(1), mx.group(3)), (my.group(1), my.group(3)))
                    self.assertTrue(my.group(2).startswith(prefix), y)
                    break
            else:
                self.fail((x, y))
        for e in self.entries:
            self.assertTrue(self.button_image[e.button].startswith("CCN_"), e.button)
```

and add:

```python
    def test_every_build_tooltip_resolves(self):
        # no "MISSING" tooltip from us: every label Chaos could show, and every CCN_TIP label, is in our copy
        for button, label in self.descript.items():
            if label and (label.lower() in self.chaos_strings or label.startswith(cn.TIP_PREFIX)):
                self.assertIn(label.lower(), self.tips, button)

    def test_tooltip_numbers_are_the_buttons_own(self):
        tip = lambda b: self.tips[self.descript[b].lower()].rsplit("\\n", 1)[1].strip()
        self.assertEqual(tip("Command_ConstructAmericaAirfield"), "HP 1500 \xb7 Build 30s")
        self.assertEqual(tip("AirF_Command_ConstructAmericaAirfield"), "HP 2500 \xb7 Build 30s")
        self.assertEqual(tip("Command_ConstructChinaTankOverlord"), "HP 1100 \xb7 Range 175 \xb7 Speed 20 \xb7 Build 20s")
        self.assertEqual(tip("Command_ConstructAmericaVehicleAvenger"), "HP 300 \xb7 Range 290 \xb7 Speed 40 \xb7 Build 10s")

    def test_marks_kept_entries_only_appended(self):
        from tools import tooltip_marks as tm
        marked = tm.build_files(bigfile.read_file(tm.source_archive(CHAOS_DIR), tm.STR_NAME))[0][tm.STR_NAME]
        self.assertTrue(self.str_bytes.startswith(marked))
        self.assertEqual(self.str_bytes.count(tm.STRONG.encode()), marked.count(tm.STRONG.encode()))

    def test_tip_labels_new_and_one_per_button(self):
        ours = sorted(k for k in self.tips if k.startswith("ccn_tip:"))
        self.assertFalse([k for k in self.chaos_strings if k.startswith("ccn_tip:")])
        self.assertEqual(ours, sorted(v.lower() for v in self.descript.values() if v and v.startswith(cn.TIP_PREFIX)))
        # pinned from the first build (Chaos v49, 2026-11-29): every build button but one, whose DescriptLabel has
        # no text in Chaos (the planning prototype gave 744 too)
        self.assertEqual(len(ours), 744)

    def test_load_order(self):
        # the game keeps the first copy in lower-case name order: ours over Tooltip Marks' and Chaos's Generals.str
        for out in self.bcn.OUTS.values():
            name = os.path.basename(out).lower()
            self.assertLess(name, "!!chaostooltipmarks.gib")
            self.assertLess(name, "!shw_ini.gib")
```

- [ ] **Step 2: Run them to see them fail**

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k CameoBuildTests`
Expected: `test_archive_entries`, the classic/tactical same-files tests and the new tests fail (`Data\Generals.str` not in the archive: KeyError in `setUpClass` is acceptable as the failure).

- [ ] **Step 3: Implement**

`Chaos.__init__` stores `self.chaos_dir = chaos_dir`; `generals_str()` as in Interfaces. In `build_files`, after the picture files:

```python
    str_files, _counts = tooltip_marks.build_files(chaos.generals_str())
    marked = str_files[tooltip_marks.STR_NAME].decode("latin-1")
    tips = tooltip_texts(chaos, entries, str_entries(marked))
    files[tooltip_marks.STR_NAME] = append_tips(marked, dict(tips.values())).encode("latin-1")
```

and the CommandButton file becomes the ButtonImage patch, then `patch_buttons(that, {b: label for b, (label, _t) in tips.items()}, "DescriptLabel")`. `build_cameo_names.py` prints `f"  {n} build tooltips with numbers"` (n = labels starting `ccn_tip:` in the written archive's Generals.str) and its docstring says the add-on also carries Chaos's Generals.str (Tooltip Marks' marks + a numbers line per build button).

- [ ] **Step 4: Run, pin, run again**

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k CameoBuildTests`
Expected: OK. If the count is not 744, list the build buttons without an entry and why (no Chaos text, no readable number). Ledger the reason, pin the build's count, run again: OK.

- [ ] **Step 5: Whole suite**

Run: `python -I -m unittest discover -s tests -t . > <scratchpad>\suite_t4.txt 2>&1`, read the tail.
Expected: `OK`, 259 + the new tests.

- [ ] **Step 6: Docs**

- `docs/cameo-names-install.md`: a section "Numbers in build tooltips (2026-11-29)": what the line shows and what it leaves out (base values only; a number Chaos does not give is left out), that the archive now carries `Data\Generals.str` (Chaos's text + Tooltip Marks' marks + one `CCN_TIP:` text per build button), that with Tooltip Marks also on Cameo Names' copy wins (marks included), and that after a Chaos update both files must be rebuilt. Add `Data\Generals.str` to "What is inside".
- `docs/tooltip-marks-install.md`: one line saying a Cameo Names look carries the marks too, so Tooltip Marks is only needed without Cameo Names.
- `README.md`: one sentence in the Cameo Names entry.

- [ ] **Step 7: Commit**

```bash
git add tools/cameo_names.py build_cameo_names.py tests/test_cameo_names.py docs/cameo-names-install.md docs/tooltip-marks-install.md README.md
git commit -m "Cameo Names: numbers in build tooltips (own Generals.str, DescriptLabel repointed)"
```

---

### Task 5: What a unit can hit

**Files:**
- Modify: `tools/cameo_names.py` (same section)
- Test: `tests/test_cameo_names.py` (new `CanHitTests`, `ChaosUnitTests`)

**Interfaces:**
- Consumes: `weapon_sets`, `hits`, `contains`, `now_set` (Task 1).
- Produces: `can_hit(chaos, obj: str) -> tuple[str, str] | None`: `(air, ground)`, each `"now"`, `"later"` or `"off"`; `None` if both are off.

- [ ] **Step 1: Write the failing tests**

```python
class CanHitTests(unittest.TestCase):
    """Part 2: what a unit can hit, now or later (2026-11-29 design + plan-time findings)."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake_units()

    def hit(self, obj):
        return cn.can_hit(self.chaos, obj)

    def test_now_and_later(self):
        self.assertEqual(self.hit("Tank"), ("later", "now"))       # air only after the upgrade; car bomb ignored

    def test_marker_ignored_turret_adds_no_ground(self):
        self.assertEqual(self.hit("Spotter"), ("now", "off"))      # Chaos's Avenger: air only

    def test_unarmed_get_no_badge(self):
        for obj in ("Medic", "Fake", "Truck", "Crawler", "Para", "Jammer", "Plain", "NoSuchObject"):
            self.assertIsNone(self.hit(obj), obj)

    def test_passengers_that_fire_out(self):
        self.assertEqual(self.hit("Bus"), ("later", "later"))
        self.assertEqual(self.hit("Bunker"), ("later", "later"))   # garrison
        self.assertEqual(self.hit("GunBus"), ("now", "later"))     # comes with an anti-air soldier inside

    def test_rider_vehicle(self):
        self.assertEqual(self.hit("Bike"), ("later", "now"))       # its rider's gun now, another rider's flak later

    def test_reskins(self):
        self.assertEqual(self.hit("TankD"), ("later", "now"))
        self.assertEqual(self.hit("TankC"), ("now", "off"))

    def test_stubs(self):
        self.assertEqual(self.hit("Stub"), ("later", "now"))
        self.assertIsNone(self.hit("MixStub"))                     # variations disagree
        self.assertIsNone(self.hit("GhostStub"))                   # a variation is missing
```

In `ChaosUnitTests`:

```python
    def test_can_hit_on_chaos(self):
        expect = {"AmericaTankAvenger": ("now", "off"), "AmericaInfantryRanger": ("off", "now"),
                  "AmericaInfantryMissileDefender": ("now", "now"), "ChinaGunBattery": ("now", "off"),
                  "ChinaTankOverlord": ("later", "now"), "ChinaBunker": ("later", "later"),
                  "GLAVehicleBattleBus": ("now", "now"), "AmericaVehicleHumvee": ("now", "now"),
                  "ChinaVehicleTroopCrawler": ("off", "later"), "AmericaTankPaladin": ("off", "now")}
        for obj, hit in expect.items():
            self.assertEqual(cn.can_hit(self.chaos, obj), hit, obj)
        for obj in ("AmericaVehicleMedic", "AmericaVehicleCommandTruck", "FakeGLACommandCenter",
                    "ChinaVehicleSupplyTruck", "Armor_AmericaVehicleSupplyTruck", "AmericaVehicleDozer",
                    "ChinaVehicleDozer", "GLAVehicleBlackMarketTank", "AmericaPowerPlant"):
            self.assertIsNone(cn.can_hit(self.chaos, obj), obj)

    def test_can_hit_counts(self):
        # pinned from the first build (Chaos v49, 2026-11-29), over the objects of every build button of a used
        # command set; the planning prototype gave these numbers
        CB, OB = self.chaos.ini["CommandButton"], self.chaos.ini["Object"]
        in_sets = cn._in_used_sets(self.chaos)
        objs = {d.get("Object", "").lower() for k, b in CB.items() if k in in_sets
                for d in [dict(fields(b["lines"]))] if d.get("Command") in cn.BUILD} & set(OB)
        counts = collections.Counter(("Building" if self.chaos.kind(o) == "Building" else "Unit",
                                      cn.can_hit(self.chaos, o)) for o in objs)
        self.assertEqual(counts, {
            ("Unit", ("off", "now")): 252, ("Unit", ("now", "now")): 110, ("Unit", ("later", "now")): 32,
            ("Unit", ("later", "later")): 9, ("Unit", ("off", "later")): 9, ("Unit", ("now", "off")): 6,
            ("Unit", None): 80,
            ("Building", None): 176, ("Building", ("off", "now")): 19, ("Building", ("now", "off")): 15,
            ("Building", ("later", "later")): 14, ("Building", ("later", "now")): 11, ("Building", ("now", "now")): 10,
            ("Building", ("now", "later")): 1})
```

- [ ] **Step 2: Run them to see them fail**

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k CanHitTests -k ChaosUnitTests`
Expected: errors, `no attribute 'can_hit'`.

- [ ] **Step 3: Implement `can_hit`**

- A stub (`BuildVariations` not empty): the value every variation gives (`None` included), else `None`. Variations use the rule below, not the stub rule again.
- Own weapons: the counted weapons (`hits` not `(False, False)`) of `now_set` give "now" per tile; those of every other set from `weapon_sets` give "later".
- Crew, for each module of `contains`. The module lets passengers fire if `PassengersAllowedToFire` is Yes or the module is `GarrisonContain`.
  - `PayloadTemplateName = X`: merge `can_hit(X)` (its now as now, its later as later).
  - `InitialPayload = X n` in a module that lets passengers fire (not `RiderChangeContain`, whose rider is handled by `now_set`): merge `can_hit(X)` the same way.
  - The module lets passengers fire and does not hold only its turret: air and ground later. A module holds only its turret when it has a `PayloadTemplateName` and no `INFANTRY` in `AllowInsideKindOf`.
  - Crew lookups go two levels deep at most (a depth argument with a default).
- Per tile: "now" if any now, else "later" if any later, else "off".

- [ ] **Step 4: Run them, compare the counts, pin**

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k CanHitTests -k ChaosUnitTests`
Expected: OK. If `test_can_hit_counts` differs from the prototype's numbers, list the objects that differ and why. Ledger each as a ruling, then pin the build's numbers with the reason in the comment. Do not pin a number you cannot explain.

- [ ] **Step 5: Commit**

```bash
git add tools/cameo_names.py tests/test_cameo_names.py
git commit -m "Cameo Names: what a unit can hit, now or later (real attacks, crews, stubs)"
```

---

### Task 6: Draw the badge in all three looks

**Files:**
- Modify: `tools/cameo_names.py` (painting section: constants, `attack_badge`, `paint`, `paint_classic`, `paint_tactical`)
- Test: `tests/test_cameo_names.py` (new `AttackBadgeTests`)

**Interfaces:**
- Consumes: `icon_mask`, `CELL`.
- Produces:
  - `AIR, GROUND, ON_TILE, DIM = (94, 200, 255), (242, 169, 59), (10, 10, 12), (86, 86, 92)`
  - `ATTACK_BOX = (1, 1, 20, 36)` (left, top, right, bottom of the rounded box)
  - `attack_badge(base: Image (RGBA, CELL), hit: tuple[str, str] | None) -> Image (RGBA)`; `base` unchanged when `hit` is `None`.
  - `paint(img, name, kind, hit=None)`, `paint_classic(img, name, kind, hit=None)`, `paint_tactical(img, name, kind, hit=None)`: call `attack_badge` right after `_badge`.

- [ ] **Step 1: Write the failing tests**

```python
class AttackBadgeTests(unittest.TestCase):
    """Part 2: sky over ground, top left (user's pick F4, 2026-11-29)."""
    GRAY = (128, 128, 128, 255)

    def base(self):
        return Image.new("RGBA", cn.CELL, self.GRAY)

    def tile(self, img, row):               # row 0 = air tile, 1 = ground tile
        return [img.getpixel((x, y)) for x in range(3, 18) for y in range(3 + 16 * row, 18 + 16 * row)]

    def test_no_hit_no_change(self):
        self.assertEqual(cn.attack_badge(self.base(), None).tobytes(), self.base().tobytes())

    def test_stays_in_its_box(self):
        for hit in itertools.product(("now", "later", "off"), repeat=2):
            if hit != ("off", "off"):
                out = cn.attack_badge(self.base(), hit)
                bb = ImageChops.difference(out.convert("RGB"), self.base().convert("RGB")).getbbox()
                self.assertTrue(bb[0] >= 1 and bb[1] >= 1 and bb[2] <= 21 and bb[3] <= 37, (hit, bb))

    def test_now_tiles_filled_with_a_dark_silhouette(self):
        out = cn.attack_badge(self.base(), ("now", "now"))
        air, ground = self.tile(out, 0), self.tile(out, 1)
        self.assertGreater(sum(1 for r, g, b, _a in air if b > r + 60), 100)        # sky blue tile
        self.assertGreater(sum(1 for r, g, b, _a in ground if r > b + 100), 100)    # amber tile
        for t in (air, ground):
            self.assertGreater(sum(1 for p in t if max(p[:3]) < 40), 25)            # near-black jet / tank

    def test_later_tile_outlined(self):
        air = self.tile(cn.attack_badge(self.base(), ("later", "off")), 0)
        self.assertGreater(sum(1 for r, g, b, _a in air if b > r + 60), 20)         # outline + coloured jet
        self.assertEqual(sum(1 for p in air if max(p[:3]) < 40), 0)                 # not filled

    def test_off_tile_dim(self):
        ground = self.tile(cn.attack_badge(self.base(), ("now", "off")), 1)
        self.assertTrue(all(max(p[:3]) - min(p[:3]) <= 12 for p in ground))        # no colour
        self.assertTrue(any(p[0] >= 75 for p in ground))                            # dim tank on the dark box

    def test_painters_draw_it(self):
        img = Image.new("RGB", (60, 48), (128, 128, 128))
        for style, painter in cn.PAINTERS.items():
            bb = ImageChops.difference(painter(img, "Tank", "Vehicle"),
                                       painter(img, "Tank", "Vehicle", ("off", "now"))).getbbox()
            self.assertTrue(bb and bb[2] <= 21 and bb[3] <= 37, (style, bb))
```

- [ ] **Step 2: Run them to see them fail**

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k AttackBadgeTests`
Expected: errors, `no attribute 'attack_badge'`.

- [ ] **Step 3: Implement**

Draw as in Global Constraints, on a transparent 4x layer per tile (filled: `rounded_rectangle((0, 0, 4*15-1, 4*15-1), radius=10, fill)`; later: inset 2, `width=5`, outline only), scaled to 15 px with LANCZOS and composited at (3, 3) / (3, 19). Then the silhouette `icon_mask(kind, 11)` is pasted at tile + 2 in `ON_TILE` (now), the tile colour (later) or `DIM` (off). The box is drawn first, black alpha 150, `rounded_rectangle(ATTACK_BOX, radius=4.5)`.

- [ ] **Step 4: Run them to see them pass; whole file**

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k AttackBadgeTests`
Expected: `Ran 6 tests ... OK`
Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py`
Expected: OK (painters without `hit` unchanged, so every pixel pin holds).

- [ ] **Step 5: Commit**

```bash
git add tools/cameo_names.py tests/test_cameo_names.py
git commit -m "Cameo Names: draw the sky-over-ground badge in all three looks"
```

---

### Task 7: Badges on build buttons and redrawn pictures

**Files:**
- Modify: `tools/cameo_names.py` (`Entry`, `collect`, `Redraw`, `collect_redraws`, `build_files`), `build_cameo_names.py` (`main`)
- Test: `tests/test_cameo_names.py` (`FAKE_INI`, `CollectTests`, `FAKE_REDRAW_INI`, `RedrawCollectTests`, `CameoBuildTests`)

**Interfaces:**
- Consumes: `can_hit` (Task 5), the painters' `hit` (Task 6).
- Produces:
  - `Entry = collections.namedtuple("Entry", "button name kind picture md side hit", defaults=(None,))`: `hit = can_hit(chaos, obj)` for build buttons, else `None`.
  - `Redraw = collections.namedtuple("Redraw", "picture name kind md where hit", defaults=(None,))`: the one `hit` every portrait / unit use agrees on, else `None` (name and icon keep today's rule). Upgrade, skipped-button and other uses carry no hit.
  - Cell key everywhere: `(picture.lower(), name, kind, hit)`.

- [ ] **Step 1: Write the failing tests**

- `FAKE_INI`: add a block `Weapon TGun` with `AttackRange = 100.0`, and to `Object Tank` a `WeaponSet` with `Conditions = None` and `Weapon = PRIMARY TGun`. In `CollectTests.setUpClass` add `cls.hits = {e.button: e.hit for e in entries}`, and:

```python
    def test_build_button_carries_what_it_can_hit(self):
        self.assertEqual(self.hits["Cmd_BuildTank"], ("off", "now"))
        self.assertEqual({b for b, h in self.hits.items() if h}, {"Cmd_BuildTank"})
```

- `FAKE_REDRAW_INI`: add a block `Weapon RGun` with `AttackRange = 100.0`, and a `WeaponSet` (`Conditions = None`, `Weapon = PRIMARY RGun`) to `Object Tank` and `Object Twin1` (not `Twin2`). In `RedrawCollectTests`, change `test_queue_upgrade_from_button` to compare `self.by_pic["PicQueue"][1:5]`, and add:

```python
    def test_portrait_and_unit_picture_carry_what_it_can_hit(self):
        self.assertEqual(self.by_pic["PicTank_L"].hit, ("off", "now"))
        self.assertEqual(self.by_pic["PicTank"].hit, ("off", "now"))

    def test_badge_disagreement_keeps_name_and_icon(self):
        # the Ranger portrait case: one user armed, one not -> name and icon, no badge
        self.assertEqual(self.by_pic["PicTwin_L"][1:3], ("Twin", "Infantry"))
        self.assertIsNone(self.by_pic["PicTwin_L"].hit)

    def test_upgrade_pictures_have_no_badge(self):
        self.assertIsNone(self.by_pic["PicArmor"].hit)
```

- `CameoBuildTests`: make `test_shared_picture_gets_one_per_name_and_kind` key on `(e.name, e.kind, e.hit)`; make `test_redraw_reuses_button_cells` and `test_redraw_counts` use 4-part keys (`r.hit` / `e.hit`); leave the count tuple as it is for now. Add:

```python
    def test_badge_pixels(self):
        ranger = self._cut("Command_ConstructAmericaInfantryRanger")
        air = [ranger.getpixel((x, y)) for x in range(3, 18) for y in range(3, 18)]
        ground = [ranger.getpixel((x, y)) for x in range(3, 18) for y in range(19, 34)]
        self.assertGreater(sum(1 for r, g, b in ground if r > b + 100 and r > 150), 100)   # lit amber tile
        self.assertFalse([p for p in air if p[2] > 150 and p[2] > p[0] + 60])             # no lit sky tile
        dozer = self._cut("Command_ConstructAmericaDozer")                                  # no badge at all
        md = next(e.md for e in self.entries if e.button == "Command_ConstructAmericaDozer")
        plain = cn.Chaos(CHAOS_DIR, GAME_DIR).picture(md).convert("RGBA").resize(cn.CELL, Image.LANCZOS).convert("RGB")
        for x in range(0, 22):
            for y in range(0, 38):
                self.assertTrue(all(abs(a - b) <= 2 for a, b in zip(dozer.getpixel((x, y)), plain.getpixel((x, y)))),
                                (x, y))

    def test_badge_never_on_the_name(self):
        # the badged name with the most lines in each look: its strip starts below the badge box
        gray = Image.new("RGB", (60, 48), (128, 128, 128))
        names = {e.name for e in self.entries if e.hit} | {r.name for r in self.redraws if r.hit}
        lines = {"modern": lambda n: len(cn.fit(ImageDraw.Draw(Image.new("RGB", cn.CELL)), n, cn.CELL[0] - 4,
                                                round(cn.CELL[1] * cn.TEXT))[1]),
                 "classic": lambda n: len(cn.classic_lines(n)), "tactical": lambda n: len(cn.tactical_fit(n)[1])}
        for style, painter in cn.PAINTERS.items():
            name = max(sorted(names), key=lines[style])
            plain, badged = painter(gray, name, "Vehicle"), painter(gray, name, "Vehicle", ("now", "now"))
            strip = min(y for y in range(cn.CELL[1]) if plain.getpixel((10, y)) != (128, 128, 128))
            bb = ImageChops.difference(plain, badged).getbbox()
            self.assertLess(bb[3], strip, (style, name))
```

- [ ] **Step 2: Run them to see them fail**

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k CollectTests -k RedrawCollectTests -k CameoBuildTests`
Expected: the new tests fail or error (`Entry` has no `hit`); the changed tests fail on unpacking.

- [ ] **Step 3: Implement**

`collect` sets `hit=can_hit(chaos, obj)` for build buttons. In `collect_redraws`, `add()` takes `hit=None` and records it per picture for the `portrait` and `unit` uses only; a redrawn picture's `hit` is the single recorded value, else `None`. `build_files` uses 4-part keys for `button_keys`, `first`, `keys`, `pos` and the redraw blocks, and calls `painter(chaos.picture(e.md), e.name, e.kind, e.hit)`; `names[k]` keeps `image_name(first[k].picture, k[1], taken)`. `build_cameo_names.main` uses 4-part keys and adds `f"; {n} with a can-hit badge"` to the pictures line.

- [ ] **Step 4: Run, re-pin `test_redraw_counts`, run again**

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py`
Expected: only `test_redraw_counts` may fail, on `len(new)`. `len(self.redraws)`, `len(self.left)` and the uses must stay 915 / 101 / {446, 433, 102}: badge disagreement keeps the name. Explain the new cell count (a picture whose button and redraw disagree on the badge, e.g. a stub button over its variation's picture), then pin it with a 2026-11-29 comment. Run again: OK.

- [ ] **Step 5: Whole suite**

Run: `python -I -m unittest discover -s tests -t . > <scratchpad>\suite_t7.txt 2>&1`, read the tail.
Expected: `OK`.

- [ ] **Step 6: Commit**

```bash
git add tools/cameo_names.py build_cameo_names.py tests/test_cameo_names.py
git commit -m "Cameo Names: badge on build buttons, portraits, queue and passenger pictures"
```

---

### Task 8: Docs, preview, build

**Files:**
- Modify: `docs/cameo-names-install.md`, `README.md`
- Create: `previews/cameo-names-badge.png`

**Interfaces:**
- Consumes: the built archives.
- Produces: the three looks in `dist\` (not committed), the doc and preview.

- [ ] **Step 1: Build all three looks**

Run each of the commands below and read its summary lines:

```powershell
python -I build_cameo_names.py
python -I build_cameo_names.py --style classic
python -I build_cameo_names.py --style tactical
```

Expected: the same button / picture counts in all three, "N build tooltips with numbers" equal to the Task 4 pin, a badge count, and no error. Note the sheet count and archive size.

- [ ] **Step 2: Preview**

With a throwaway script in the scratchpad (not committed), cut these build buttons from the Tactical archive at 120 x 96 and 75 x 60, captioned with what the badge says: Ranger, Missile Defender, Gun Battery, Avenger, Overlord, Battle Bus, China Bunker, Troop Crawler, Dozer, Ambulance. Save as `previews/cameo-names-badge.png`. Look at it. Every badge must read as the in-game checklist says, and none may touch the name.

- [ ] **Step 3: Install doc and README**

`docs/cameo-names-install.md`:
- A section "What it can hit badge (2026-11-29)": what the two tiles mean (top = aircraft, bottom = ground; filled = now, outlined = after an upgrade, a rider swap or with passengers, dim = no). It covers where the badge shows and where not (upgrade pictures; a shared picture whose units disagree keeps its name without a badge), and the crew rule.
- The list of harmless damage types the rule ignores, with one Chaos example each (STATUS: Avenger's target designator; HAZARD_CLEANUP: Ambulance; SUBDUAL_VEHICLE: Jarmen Kell's vehicle-pilot shot; ...).
- Updated "What is inside" numbers (sheets, pictures).
- An in-game checklist from the spec's "In game" list (with the plan-time finding: Battle Bus and Humvee filled both).
- A Results entry for 2026-11-29 with the build counts and archive hashes, marked "built, not installed".

`README.md`: one sentence for the badge in the Cameo Names entry.

- [ ] **Step 4: Final suite**

Run: `python -I -m unittest discover -s tests -t . > <scratchpad>\suite_final.txt 2>&1`, read the tail.
Expected: `OK`.

- [ ] **Step 5: Commit**

```bash
git add docs/cameo-names-install.md README.md previews/cameo-names-badge.png
git commit -m "Cameo Names: install doc, README and preview for tooltip numbers and the can-hit badge"
```
