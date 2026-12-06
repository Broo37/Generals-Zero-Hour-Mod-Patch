# Cameo Names: stealth badge + Seats / Garrison / Max Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Button pictures get eye / ghost stealth tiles beside the can-hit tiles, and build tooltips get
`Seats N` / `Garrison N` / `Max N` (with Tactical icons), in Chaos and Contra Cameo Names.

**Architecture:** Two new readers in `tools/cameo_names.py` (`stealth_levels`, `capacity`) beside `can_hit` /
`numbers`; the stealth levels travel next to `hit` (new `stealth` field on `Entry` and `Redraw`, in `cell_key`, into
the painters and `attack_badge`); `numbers_lines` gains an opt-in `capacity` flag that only the tooltip callers set,
so the Unit Lookup page (which refuses unknown words) is untouched. `Contra` subclasses `Chaos`, so it inherits all of it.

**Tech Stack:** Python 3.14, Pillow 12.3, fontTools 4.69, unittest against the installed Chaos 49 and Contra.

**Spec:** `docs/superpowers/specs/2026-12-06-cameo-names-stealth-seats-design.md` (approved 2026-12-06).

## Global Constraints

- Levels are "now", "later", "off"; a stealth pair is `(detect, hide)`; `None` when both are "off".
- Colours: eye `(120, 225, 110)`, ghost `(190, 145, 255)`; tiles 15 px (`_TILE`), icons 11 px drawn 4x.
- Block with can-hit tiles: `(1, 1, 36, 36)`, stealth column x = 19; without can-hit tiles `(1, 1, 20, 36)`, x = 3.
  Eye row y = 3, ghost row y = 19. "off" stealth tiles are not drawn.
- Today's can-hit badge must stay pixel-identical when `stealth` is None (fingerprints in Task 2).
- Tooltip field order: `HP . Speed . Power . Build . Seats/Garrison . Max`; over `TIP_LINE_MAX` (58) the capacity
  fields go on their own line right after the top line.
- Tactical icons: `"Seats": ("\xa2", 0xF0C0)`, `"Garrison": ("\xa5", 0xF286)`, `"Max": ("\xa7", 0xF023)`.
- Work on `main`, uncommitted (like the tip-font round); nothing is installed; never touch other sessions' files
  (`docs/zoom-out-install.md`, `.impeccable/`, `docs/chaos-map-scan-2026-11-30.txt`). New/changed docs are LF:
  the Write tool saves CRLF here, so run `sed -i 's/\r$//' <file>` after writing one.
- Run tests as `python -I -m unittest discover -s tests -t . -p "<file>" -k <Class>`; whole suite in the background
  (over 120 s).

## Review Focus

1. A mod update adds a carrier kind Cameo Names has not ruled on -> the build must stop (`ValueError`), not guess
   (Task 3 `test_unknown_contain_kind_stops`).
2. A unit that cannot attack but sees/hides (Radar Van) -> stealth tiles alone in the narrow block, nothing on the
   right (Task 2 `test_stealth_without_hit_narrow_block`).
3. A portrait shared by objects that disagree on stealth -> no stealth tiles on that redraw (Task 2
   `test_redraw_stealth_needs_agreement`).
4. The Unit Lookup page must not see the new words (`stats()` raises on them) -> `numbers_lines` default unchanged
   (Task 3 `test_default_lines_have_no_capacity`).
5. A long top line -> capacity on its own line, never a game wrap (Task 3 `test_capacity_moves_to_its_own_line`).

---

### Task 1: `stealth_levels` - who sees stealth, who hides

**Files:**
- Modify: `tools/cameo_names.py` (new function right after `can_hit`)
- Test: `tests/test_cameo_names.py` (new classes `StealthLevelsTests`, `StealthChaosTests`), `tests/test_contra.py`
  (new test in the existing real-Contra class)

**Interfaces:**
- Produces: `stealth_levels(chaos, obj) -> tuple[str, str] | None` - `(detect, hide)`; None when both "off", when
  the object is missing, or when a build stub's variations disagree.

- [ ] **Step 1: Write the failing tests**

`StealthLevelsTests` uses `_fake_units(STEALTH_INI)`, a module constant holding these Objects (KindOf etc. only as
far as the tests need; each `Behavior = <Module> ModuleTag_x` block closed by `End`):
`Radar` (StealthDetectorUpdate), `Center` (StealthDetectorUpdate with `InitiallyDisabled = Yes`), `Ninja`
(StealthUpdate, no InnateStealth line), `Camo` (StealthUpdate `InnateStealth = No` + `Behavior = StealthUpgrade`),
`Plainclothes` (StealthUpdate `InnateStealth = No`, no upgrade), `Cloaked` (StealthUpdate `InnateStealth = No`,
`GrantedBySpecialPower = Yes`), `Disguiser` (StealthUpdate `DisguisesAsTeam = Yes`), `Spy` (StealthDetectorUpdate +
StealthUpdate), `NinjaBike` (StealthUpdate `UseRiderStealth = Yes`, RiderChangeContain `InitialPayload = Ninja 1`),
`EmptyBike` (StealthUpdate `UseRiderStealth = Yes`, no contain), `SpyReskin` (`ObjectReskin SpyReskin Spy`),
`SpyStub` (`BuildVariations = Spy SpyReskin`), `MixedStub` (`BuildVariations = Spy Radar`).

```python
def test_rules(self):
    lv = lambda o: cn.stealth_levels(self.chaos, o)
    self.assertEqual(lv("Radar"), ("now", "off"))
    self.assertEqual(lv("Center"), ("later", "off"))        # switched on later (Chaos: battle plan)
    self.assertEqual(lv("Ninja"), ("off", "now"))           # InnateStealth defaults to Yes (StealthUpdate.cpp)
    self.assertEqual(lv("Camo"), ("off", "later"))
    self.assertIsNone(lv("Plainclothes"))
    self.assertEqual(lv("Cloaked"), ("off", "later"))       # only from a General's Power
    self.assertEqual(lv("Disguiser"), ("off", "now"))       # a detector reveals a disguise
    self.assertEqual(lv("Spy"), ("now", "now"))
    self.assertEqual(lv("NinjaBike"), ("off", "now"))       # its starting rider's ghost
    self.assertIsNone(lv("EmptyBike"))
    self.assertEqual(lv("SpyReskin"), ("now", "now"))
    self.assertEqual(lv("SpyStub"), ("now", "now"))
    self.assertIsNone(lv("MixedStub"))                      # variations disagree
    self.assertIsNone(lv("NoSuchObject"))
    self.assertIsNone(lv("Tank"))                           # FAKE_UNITS_INI's tank: neither
```

`StealthChaosTests` (`@unittest.skipUnless(HAVE_CHAOS, ...)`, `cn.Chaos(CHAOS_DIR, GAME_DIR)` in `setUpClass`):

```python
def test_chaos_anchors(self):        # 2026-12-06 survey, spec "Expected results"
    for obj, want in (("AirF_AmericaInfantryColonelBurton", ("now", "now")),
                      ("Chem_GLAInfantryJarmenKell", ("off", "now")), ("Slth_GLAInfantryJarmenKell", ("now", "now")),
                      ("GLAInfantryRebel", ("off", "later")), ("AmericaJetStealthFighter", ("off", "now")),
                      ("AmericaPatriotBattery", ("now", "off")), ("AmericaStrategyCenter", ("later", "off")),
                      ("GLAVehicleRadarVan", ("now", "later")), ("Demo_GLAVehicleRadarVan", ("now", "off")),
                      ("Chem_GLAVehicleRadarVan", None)):
        self.assertEqual(cn.stealth_levels(self.chaos, obj), want, obj)
```

In `tests/test_contra.py`'s real-Contra class (the one with `HAVE_CONTRA` that builds `Contra(...)` once), add
`test_stealth_levels_on_contra`: `AirF_AmericaInfantryColonelBurton` -> ("now", "now"), `AirF_AmericaStrategyCenter`
-> ("later", "off"), `AirF_AmericaJetF35` -> ("off", "now"), `AirF_AmericaVehicleChinook` -> None.

- [ ] **Step 2: Run them to verify they fail**

Run: `python -I -m unittest discover -s tests -t . -p "test_cameo_names.py" -k Stealth`
Expected: ERROR, `module 'tools.cameo_names' has no attribute 'stealth_levels'` (same for the Contra test).

- [ ] **Step 3: Implement `stealth_levels(chaos, obj)` in `tools/cameo_names.py`**

Read modules with `modules(chaos, o, "StealthDetectorUpdate" / "StealthUpdate" / "StealthUpgrade")` (own or parent).
Rules exactly as the spec's "Rules" section, in this order for the ghost: UseRiderStealth -> the rider's ghost (rider
= first word of the RiderChangeContain `InitialPayload` from `contains`, its level from `stealth_levels(chaos,
rider)`, one level deep); GrantedBySpecialPower -> later; InnateStealth (default Yes) -> now; InnateStealth No +
StealthUpgrade -> later; else off. Stub handling as in `can_hit` (a set of per-variation results; one value wins).
Field values compare by first word, case-insensitive (`"Yes"`, `"yes"`).

- [ ] **Step 4: Run them to verify they pass**

Run: `python -I -m unittest discover -s tests -t . -p "test_cameo_names.py" -k Stealth`, then the same with
`-p "test_contra.py" -k stealth`. Expected: OK.

---

### Task 2: the stealth tiles on the pictures

**Files:**
- Modify: `tools/cameo_names.py` - `attack_badge`, `paint`, `paint_classic`, `paint_tactical`, `Entry`, `Redraw`,
  `collect`, `collect_redraws`, `cell_key`, `build_files`
- Modify: `build_cameo_names.py:80-88`, `build_contra_cameo_names.py:83-90` (counts line)
- Test: `tests/test_cameo_names.py` (`AttackBadgeTests`, `CollectTests`, `RedrawCollectTests`)

**Interfaces:**
- Consumes: `stealth_levels(chaos, obj)` (Task 1).
- Produces: `attack_badge(base, hit, stealth=None) -> Image`; every painter
  `painter(img, name, kind, hit=None, stealth=None) -> Image (RGB)`; `Entry.stealth`, `Redraw.stealth` (last field,
  default None); `cell_key(x) -> (picture_lower, name, kind, hit, stealth)`.

- [ ] **Step 1: Write the failing tests** (in `AttackBadgeTests`; `self.base()` is the gray CELL picture; add
  `import hashlib` to the test file's imports)

```python
FINGERPRINTS = {   # sha256(attack_badge(gray CELL, hit).tobytes())[:16], recorded 2026-12-06 before this round
    ("now", "now"): "8f9f1ebcaadc3db8", ("now", "later"): "cf068025bec13087", ("now", "off"): "d35a577a1099ab19",
    ("later", "now"): "6fb28f759207c684", ("later", "later"): "96120a870415544d",
    ("later", "off"): "61ca34d57c585aa9", ("off", "now"): "1887740ae38c12c9", ("off", "later"): "76784c007fcb4247"}

def test_can_hit_badge_unchanged(self):
    for hit, digest in self.FINGERPRINTS.items():
        for stealth in ((), (None,)):
            out = cn.attack_badge(self.base(), hit, *stealth)
            self.assertEqual(hashlib.sha256(out.tobytes()).hexdigest()[:16], digest, (hit, stealth))

def stile(self, img, col, row):     # 15 x 15 tile at x = 3 + 16 * col, y = 3 + 16 * row
    return [img.getpixel((x, y)) for x in range(3 + 16 * col, 18 + 16 * col) for y in range(3 + 16 * row, 18 + 16 * row)]

def test_stealth_beside_can_hit(self):
    out = cn.attack_badge(self.base(), ("off", "now"), ("now", "now"))
    eye, ghost = self.stile(out, 1, 0), self.stile(out, 1, 1)
    self.assertGreater(sum(1 for r, g, b, _a in eye if g > r + 60 and g > b + 60), 100)      # green tile
    self.assertGreater(sum(1 for r, g, b, _a in ghost if b > g + 60 and r > g + 20), 100)    # violet tile
    for t in (eye, ghost):
        self.assertGreater(sum(1 for p in t if max(p[:3]) < 40), 10)                       # dark icon
    bb = ImageChops.difference(out.convert("RGB"), self.base().convert("RGB")).getbbox()
    self.assertTrue(bb[0] >= 1 and bb[1] >= 1 and bb[2] <= 37 and bb[3] <= 37, bb)

def test_stealth_later_outlined_off_not_drawn(self):
    out = cn.attack_badge(self.base(), ("now", "now"), ("off", "later"))
    eye, ghost = self.stile(out, 1, 0), self.stile(out, 1, 1)
    self.assertEqual(sum(1 for r, g, b, _a in eye if g > r + 60), 0)                         # off: no eye
    self.assertGreater(sum(1 for r, g, b, _a in ghost if b > g + 60), 20)                    # outline + icon
    self.assertEqual(sum(1 for p in ghost if max(p[:3]) < 40), 0)                           # not filled

def test_stealth_without_hit_narrow_block(self):
    out = cn.attack_badge(self.base(), None, ("now", "later"))
    self.assertGreater(sum(1 for r, g, b, _a in self.stile(out, 0, 0) if g > r + 60), 100)  # eye in column 1
    bb = ImageChops.difference(out.convert("RGB"), self.base().convert("RGB")).getbbox()
    self.assertTrue(bb[2] <= 21 and bb[3] <= 37, bb)

def test_painters_draw_stealth(self):
    img = Image.new("RGB", (60, 48), (128, 128, 128))
    for style, painter in cn.PAINTERS.items():
        bb = ImageChops.difference(painter(img, "Tank", "Vehicle", ("off", "now")),
                                   painter(img, "Tank", "Vehicle", ("off", "now"), ("now", "off"))).getbbox()
        self.assertTrue(bb and bb[0] >= 19 and bb[2] <= 37 and bb[3] <= 37, (style, bb))
```

In `CollectTests`, with a fake that has a used CommandSet building `Radar` (copy how the class builds its fakes):
`test_entry_carries_stealth` - the Radar build button's Entry has `stealth == ("now", "off")`, a non-build button's
is None; `cell_key(entry)[4] == entry.stealth`. In `RedrawCollectTests`: `test_redraw_stealth_needs_agreement` -
two objects sharing one SelectPortrait, one a detector and one not -> that Redraw's `stealth` is None; a portrait
used by one detector only -> `("now", "off")`.

- [ ] **Step 2: Run them to verify they fail**

Run: `python -I -m unittest discover -s tests -t . -p "test_cameo_names.py" -k AttackBadge`
Expected: `test_can_hit_badge_unchanged` PASSES already (it pins today's output; with `(None,)` it errors on the
extra argument until Step 3), the stealth tests fail/error. Then `-k Collect` fails on the missing field.

- [ ] **Step 3: Implement**

- `STEALTH_EYE, STEALTH_GHOST = (120, 225, 110), (190, 145, 255)`; `stealth_mask(kind, size) -> Image ("L")` for
  `kind` in ("eye", "ghost"), drawn at 44 px and resized with LANCZOS - the approved mockup's shapes:

```python
def _eye_44():
    m = Image.new("L", (44, 44), 0); d = ImageDraw.Draw(m)
    d.ellipse((1, 9, 42, 34), outline=255, width=5); d.ellipse((14, 14, 29, 29), fill=255)
    return m

def _ghost_44():
    m = Image.new("L", (44, 44), 0); d = ImageDraw.Draw(m)
    d.ellipse((6, 1, 37, 30), fill=255); d.rectangle((6, 15, 37, 38), fill=255)
    for x in (6, 17, 28):
        d.polygon([(x, 43), (x + 5, 35), (x + 10, 43)], fill=255)
    d.polygon([(6, 38), (6, 44), (11, 38)], fill=255)
    d.ellipse((13, 12, 19, 21), fill=0); d.ellipse((24, 12, 30, 21), fill=0)
    return m
```

- Move the can-hit tile drawing into `_tile(base, x, y, level, colour, mask)` (now = filled tile + `ON_TILE` icon,
  later = outline + coloured icon, off = `DIM` icon, as today) so both badges share it; stealth tiles skip "off".
- `attack_badge(base, hit, stealth=None)`: nothing to draw -> base unchanged; block per Global Constraints.
- Painters take `stealth=None` and pass it on; `Entry`/`Redraw` get `stealth` (default None); `collect` sets it
  with `stealth_levels(chaos, obj) if obj else None`; `collect_redraws` collects `stealth_of[p]` beside `hit_of[p]`
  with the same one-value rule; `cell_key` adds it; `build_files` paints with `e.stealth`.
- Both build scripts: the counts line also prints `{sum(1 for k in pictures if k[4])} with a stealth badge`.

- [ ] **Step 4: Run them to verify they pass**

Run: `python -I -m unittest discover -s tests -t . -p "test_cameo_names.py"` (whole file: other tests build cells
and keys). Expected: OK.

---

### Task 3: Seats / Garrison / Max in the tooltip

**Files:**
- Modify: `tools/cameo_names.py` - new `capacity`, `Chaos.__init__` keeps `self.ini_files`, new `Chaos.game_data`,
  `numbers_lines`, `button_lines`
- Modify: `tools/contra.py` - `Contra.__init__` keeps `self.ini_files`; `adjust_tip` passes `capacity=True`
- Test: `tests/test_cameo_names.py` (new `CapacityTests`, `CapacityChaosTests`), `tests/test_contra.py`

**Interfaces:**
- Produces: `capacity(chaos, obj) -> dict[str, str]` (ordered, keys from `CAPACITY_KEYS = ("Seats", "Garrison",
  "Max")`, e.g. `{"Seats": "10"}`, `{"Seats": "10 shared"}`, `{"Max": "1"}`); `Chaos.game_data(field) -> str | None`
  (the field's value in the GameData.ini the game reads: `data\ini\gamedata.ini`, else `data\ini\default\gamedata.ini`,
  comment-stripped like `zoom_out._code`); `numbers_lines(chaos, obj, without=(), capacity=False)`.

- [ ] **Step 1: Write the failing tests**

`CapacityTests` with `_fake_units(CAPACITY_INI)`: objects `Hauler` (TransportContain `Slots = 8`), `Chopper`
(HelixContain `Slots = 5`), `TurretJet` (HelixContain `Slots = 1`, `AllowInsideKindOf = PORTABLE_STRUCTURE`),
`Cafe` (InternetHackContain `Slots = 8`), `Fort` (GarrisonContain `ContainMax = 10`, `MaxSimultaneousOfType = 1`),
`Hole` (TunnelContain), `Hospital` (HealContain `Slots = 10`), `Hero` (`MaxSimultaneousOfType = 1`), `Nuke`
(`MaxSimultaneousOfType = DeterminedBySuperweaponRestriction`), `Odd2` (a `CaveContain` block), `Big` (MaxHealth
12345, Locomotor speed 120, `EnergyProduction = -10`, `BuildTime = 22.5`, GarrisonContain `ContainMax = 10`,
`MaxSimultaneousOfType = 1`), `Van` (MaxHealth 400, speed 70, `BuildTime = 15`, TransportContain `Slots = 10`);
`setUpClass` also sets `cls.chaos.game_data = lambda field: {"MaxTunnelCapacity": "10"}.get(field)`. Reuse
FAKE_UNITS_INI's own locomotor / body shapes for `Big` and `Van`.

```python
def test_capacity(self):
    cap = lambda o: cn.capacity(self.chaos, o)
    self.assertEqual(cap("Hauler"), {"Seats": "8"})
    self.assertEqual(cap("Chopper"), {"Seats": "5"})
    self.assertEqual(cap("TurretJet"), {})                  # a turret slot, no passengers
    self.assertEqual(cap("Cafe"), {"Seats": "8"})
    self.assertEqual(cap("Fort"), {"Garrison": "10", "Max": "1"})
    self.assertEqual(cap("Hole"), {"Seats": "10 shared"})
    self.assertEqual(cap("Hospital"), {})                   # healing, not carrying
    self.assertEqual(cap("Hero"), {"Max": "1"})
    self.assertEqual(cap("Nuke"), {})                       # depends on the superweapon setting
    for obj in ("Bike", "Spotter", "ShieldDozer", "Tank"):  # rider, Overlord-style slots, nothing
        self.assertEqual(cap(obj), {}, obj)

def test_unknown_contain_kind_stops(self):
    with self.assertRaisesRegex(ValueError, "CaveContain"):
        cn.capacity(self.chaos, "Odd2")

def test_default_lines_have_no_capacity(self):          # Unit Lookup reads these and refuses unknown words
    self.assertEqual(cn.numbers_lines(self.chaos, "Van"), ["HP 400 \xb7 Speed 70 \xb7 Build 15s"])

def test_capacity_on_the_top_line(self):
    self.assertEqual(cn.numbers_lines(self.chaos, "Van", capacity=True),
                     ["HP 400 \xb7 Speed 70 \xb7 Build 15s \xb7 Seats 10"])

def test_capacity_moves_to_its_own_line(self):
    self.assertEqual(cn.numbers_lines(self.chaos, "Big", capacity=True),
                     ["HP 12345 \xb7 Speed 120 \xb7 Power -10 \xb7 Build 22.5s", "Garrison 10 \xb7 Max 1"])

def test_capacity_alone(self):                           # nothing else to show: capacity is the first line
    self.assertEqual(cn.numbers_lines(self.chaos, "Hero", capacity=True), ["Max 1"])
```

`CapacityChaosTests` (real Chaos):

```python
def test_chaos_capacity(self):
    cap = lambda o: cn.capacity(self.chaos, o)
    for obj, want in (("ChinaVehicleHelix", {"Seats": "5"}), ("Tank_ChinaVehicleHelix", {"Seats": "10"}),
                      ("Armor_AmericaVehicleStarLifter", {"Seats": "12"}), ("ChinaBunker", {"Garrison": "5"}),
                      ("AmericaFireBase", {"Garrison": "4"}), ("ChinaInternetCenter", {"Seats": "8"}),
                      ("GLAVehicleBattleBus", {"Seats": "10"}), ("Demo_GLAVehicleBattleBus", {"Seats": "6"}),
                      ("AmericaInfantryColonelBurton", {"Max": "1"}), ("GLATankE100", {"Max": "3"}),
                      ("MAUS", {"Max": "3"}), ("AmericaFieldGun", {"Max": "5"}),
                      ("AmericaParticleCannonUplink", {}), ("GLAVehicleCombatBike", {}), ("ChinaTankOverlord", {}),
                      ("AmericaBarracks", {}), ("AmericaVehicleComanche", {}), ("Lazr_AmericaJetRaptor", {})):
        self.assertEqual(cap(obj), want, obj)
    n = self.chaos.game_data("MaxTunnelCapacity")
    self.assertRegex(n, r"^\d+$")
    self.assertEqual(cap("GLATunnelNetwork"), {"Seats": f"{n} shared"})

def test_tooltip_lines(self):
    CB = self.chaos.ini["CommandButton"]
    d = lambda b: dict(cn._fields(CB[b.lower()]["lines"]))
    self.assertEqual(cn.button_lines(self.chaos, d("Command_ConstructGLAVehicleBattleBus"))[0],
                     "HP 400 \xb7 Speed 70 \xb7 Build 15s \xb7 Seats 10")
    self.assertTrue(cn.button_lines(self.chaos, d("Command_ConstructAmericaInfantryColonelBurton"))[0]
                    .endswith(" \xb7 Max 1"))
```

In `tests/test_contra.py` (real Contra): `capacity` of `AirF_AmericaVehicleChinook` == `{"Seats": "8"}`,
`AirF_AmericaVehicleAPC` == `{"Seats": "4"}`, `AirF_AmericaInfantryColonelBurton` == `{"Max": "1"}`,
`AirF_AmericaFireBase` == `{}`; and `contra.game_data("MaxTunnelCapacity")` matches `^\d+$`.

- [ ] **Step 2: Run them to verify they fail**

Run: `python -I -m unittest discover -s tests -t . -p "test_cameo_names.py" -k Capacity`
Expected: ERROR, no attribute `capacity` / unexpected keyword `capacity`.

- [ ] **Step 3: Implement**

- `capacity`: walk `contains(chaos, o)`; kinds `TransportContain`, `HelixContain`, `InternetHackContain` -> Seats
  (`Slots`), `GarrisonContain` -> Garrison (`ContainMax`), `TunnelContain` -> `f"{chaos.game_data('MaxTunnelCapacity')}
  shared"` (ValueError if None); `OverlordContain`, `RiderChangeContain`, `HealContain` ignored; any other kind ->
  `ValueError(f"{o}: contain kind {kind} has no Seats rule (2026-12-06 design): decide one")`. A Seats/Garrison
  contain counts only when `AllowInsideKindOf` is empty or names INFANTRY or VEHICLE, and N is a number > 0; the
  first counting contain wins. Max from `_first(OB, o, "MaxSimultaneousOfType")` when its first word is a number.
  Build stubs: keep the keys every variation gives the same value for (like `numbers`).
- `numbers_lines(..., capacity=False)`: with `capacity=True`, `" \xb7 ".join` the capacity fields onto the top line
  if the result is at most `TIP_LINE_MAX`, else put them on their own line right after it (first line if there is no
  top line). Default False changes nothing.
- `button_lines`: `numbers_lines(chaos, unit, capacity=True)`; `Contra.adjust_tip`: `cn.numbers_lines(self, unit,
  without=("Power",), capacity=True)`.
- `Chaos.__init__` and `Contra.__init__` keep their `files` map as `self.ini_files`; `Chaos.game_data(field)` reads
  from it with `bigfile.read_file`.

- [ ] **Step 4: Run them to verify they pass, then the suites they touch**

Run: `-p "test_cameo_names.py"`, `-p "test_contra.py"`, `-p "test_unit_lookup.py"`. Expected: OK. Any existing
tooltip-text assertion that now gains Seats/Max: update it only after checking the value against that object's INI
block (Slots / ContainMax / MaxSimultaneousOfType), never by copying the new output.

---

### Task 4: Tactical icons for the three words

**Files:**
- Modify: `tools/tip_font.py:42-60` (`ICONS`, `_WORDS`)
- Test: `tests/test_tip_font.py` (`IconizeTests`)

**Interfaces:**
- Consumes: the capacity lines of Task 3.
- Produces: `iconize` puts `\xa2` / `\xa5` / `\xa7` before Seats / Garrison / Max; both fonts draw them
  (`build_font` maps every `ICONS` entry, so `test_slots` / `test_code_slots` cover them unchanged).

- [ ] **Step 1: Write the failing test**

```python
def test_capacity_fields(self):
    self.assertEqual(tf.iconize("HP 400 \xb7 Speed 70 \xb7 Build 15s \xb7 Seats 10"),
                     "\xac HP 400 \xb7 \xaf Speed 70 \xb7 \xb4 Build 15s \xb7 \xa2 Seats 10")
    self.assertEqual(tf.iconize("Garrison 10 \xb7 Max 1"), "\xa5 Garrison 10 \xb7 \xa7 Max 1")
    self.assertEqual(tf.iconize("Seats 10 shared"), "\xa2 Seats 10 shared")
    self.assertEqual(tf.iconize("Max speed is low."), "Max speed is low.")      # no number: unchanged
```

- [ ] **Step 2: Run it to verify it fails**

Run: `python -I -m unittest discover -s tests -t . -p "test_tip_font.py" -k Iconize` - Expected: FAIL.

- [ ] **Step 3: Add the three `ICONS` entries (Global Constraints) and the words to `_WORDS`**

- [ ] **Step 4: Run `-p "test_tip_font.py"` (all of it: slots, sizes, widths)** - Expected: OK.

---

### Task 5: build, preview, docs

**Files:**
- Create: `previews/cameo-names-stealth-seats.png`
- Modify: `docs/cameo-names-install.md`, `docs/contra-cameo-names-install.md`, `README.md`,
  `docs/superpowers/specs/2026-12-06-cameo-names-stealth-seats-design.md` ("As built" section)

- [ ] **Step 1: Full suite** - `python -I -m unittest discover -s tests -t .` in the background; Expected: OK (690+
  tests; the Tactical width tests in `CameoBuildTests` and `test_contra.py` must stay green: no line over the box).
- [ ] **Step 2: Build all six add-ons** - back up `dist\*.gib` of Cameo Names and Contra Cameo Names to
  `dist\backup\*.2026-12-06-before-stealth.gib`, then `python -I build_cameo_names.py` with `--style` modern /
  classic / tactical and `python -I build_contra_cameo_names.py` the same; record each run's counts line (pictures
  with a stealth badge) and SHA-256.
- [ ] **Step 3: Preview** - a scratch script (scratchpad, `-I`, `sys.path.insert`) paints Colonel Burton (Air
  Force), Rebel, Patriot Missile System and Radar Van with each of `cn.PAINTERS` (rows = looks), plus the iconized
  tooltip top line of the Battle Bus under it, into `previews/cameo-names-stealth-seats.png`; Read it and check the
  tiles against the mockup.
- [ ] **Step 4: Docs** - each install doc: what the badge and fields mean, the calls table (from the spec), the
  as-built counts, new in-game checks numbered after the doc's last one (Chaos: after check 37): eye/ghost on
  Colonel Burton's and the Rebel's buttons (outlined ghost), Strategy Center outlined eye, Battle Bus `Seats 10`,
  Bunker `Garrison 5`, Burton `Max 1`, Tactical icons in front of those words, nothing wraps. README: one bullet each
  under Chaos Cameo Names and Contra Cameo Names. Spec: "As built" with counts and hashes. LF line endings.
- [ ] **Step 5: Hand back** - no install, no commit: report counts, hashes, preview, test totals; the user decides.
