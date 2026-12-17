# Cameo Names Affects Line Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every upgrade bought once for the whole side gets an `Affects:` line in its tooltip listing (or counting) the units it changes, in Chaos's and Contra's Cameo Names, all 3 looks.

**Architecture:** A new module `tools/affects.py` finds, per upgrade button, the units each general with that button can have whose modules are `TriggeredBy` the upgrade (fallback: Chaos's `UpgradeCameoN` panel icons), and writes the line. `cameo_names.tooltip_texts` appends it after the existing Research line. Tactical gets a bullseye icon on Latin-1 `\xaa` in both tooltip fonts.

**Tech Stack:** Python 3 stdlib + Pillow/fontTools (already used), unittest.

**Spec:** `docs/superpowers/specs/2026-12-17-cameo-names-affects-line-design.md`

## Global Constraints

- Work only in the worktree `D:\PROJECTFILE\Project_AI\cnc-generals\.claude\worktrees\cameo-affects-line` (branch `worktree-cameo-affects-line`). New worktrees only under `<project>\.claude\worktrees\`.
- Search with `rg` or the Grep tool only; never `grep`/`egrep`/`fgrep`/`git grep`.
- Tests: `python -I -m unittest discover -s tests -t . -p "<file>"` (add `-k <name>` to filter); full suite without `-p`.
- `tools/cameo_names.py` and `build_cameo_names.py` use CRLF line ends: keep them (no bare LF). New files: LF.
- Line width: `cn.TIP_LINE_MAX` (58). Names A to Z joined by ", " after `"Affects: "` when the whole line is at most 58 characters; else counts in the order vehicle, aircraft, soldier, building, other: `"Affects: 6 vehicles, 1 aircraft, 1 soldier, 3 buildings"`; singular for 1, "aircraft" never takes an s.
- Upgrades: button `Command = PLAYER_UPGRADE`, its Upgrade's `Type` PLAYER (missing = PLAYER). Modules skipped: `SubObjectsUpgrade`, `ModelConditionUpgrade`, `CommandSetUpgrade` (case-insensitive).
- Icon: `tip_font.ICONS["Affects"] = ("\xaa", 0xF140)` (fa-bullseye).
- Keep Chaos's text as it is (chaos text policy). Nothing is installed, merged or pushed in this plan.
- Commits end with the attribution lines from the session's system reminder.

## Review Focus

- A button shared by generals whose lists differ: the line must join every general's units, never only the first general's (fixture: Up_Armor's Bike comes from GenB).
- A build stub whose variation, not the stub itself, carries the trigger: it counts, under the stub's shown name (fixture: Stub Tank).
- An upgrade with triggers only in skipped modules AND panel icons elsewhere: the panel fallback applies only when no object of any general qualifies by trigger (fixture: Jet's panel icon is ignored for Up_Armor).
- Contra's `adjust_tip` and Tactical's `iconize` see the new line: Tactical shows `\xaa Affects: ...`, and `_no_icons` still turns the Tactical text back into Modern's (test_tactical_same_ini_files).
- An upgrade button with no research time and an Affects line now gets a tooltip of its own (it had none): its `DescriptLabel` is patched like other tooltip buttons (fixture: Up_Panel).

---

### Task 1: The line text

**Files:**
- Create: `tools/affects.py`
- Test: `tests/test_affects.py`

**Interfaces:**
- Produces: `affects_line(names: dict[str, str]) -> str` — `names` maps a shown name to a kind word, one of `"vehicle"`, `"aircraft"`, `"soldier"`, `"building"`, `"other"`; returns `""` for an empty dict.

- [ ] **Step 1: Write the failing tests** in `tests/test_affects.py`, class `AffectsLineTests`:

```python
def test_empty(self):
    self.assertEqual(affects.affects_line({}), "")

def test_names_a_to_z(self):
    self.assertEqual(affects.affects_line({"Supply Center": "building", "Oil Derrick": "building"}),
                     "Affects: Oil Derrick, Supply Center")

def test_boundary(self):                      # "Affects: " is 9 characters
    self.assertEqual(affects.affects_line({"x" * 49: "vehicle"}), "Affects: " + "x" * 49)     # 58: names
    self.assertEqual(affects.affects_line({"x" * 50: "vehicle"}), "Affects: 1 vehicle")       # 59: count

def test_counts(self):
    names = {"Alpha Tank Destroyer": "vehicle", "Bravo Heavy Tank": "vehicle", "Charlie Gunship": "aircraft",
             "Delta Rifleman": "soldier", "Echo Gun Tower": "building"}
    self.assertEqual(affects.affects_line(names), "Affects: 2 vehicles, 1 aircraft, 1 soldier, 1 building")

def test_plurals(self):
    names = {f"Plane Number {i:02d}": "aircraft" for i in range(3)}
    names.update({f"Thing Number {i:02d}": "other" for i in range(2)})
    self.assertEqual(affects.affects_line(names), "Affects: 3 aircraft, 2 others")
```

- [ ] **Step 2: Run** `python -I -m unittest discover -s tests -t . -p "test_affects.py"` — Expected: ERROR, `cannot import name 'affects'`.
- [ ] **Step 3: Implement `affects_line`** in `tools/affects.py` (module docstring names the spec). Ruling already made in planning: the kind "other" (never seen in Chaos or Contra) is counted last as "other"/"others".
- [ ] **Step 4: Run** the same command — Expected: 5 tests OK.
- [ ] **Step 5: Commit** `tools/affects.py tests/test_affects.py` — "Cameo Names Affects line: the line text (names or counts by kind)".

### Task 2: Which units each upgrade reaches

**Files:**
- Modify: `tools/affects.py`
- Test: `tests/test_affects.py`, `tests/test_contra.py`

**Interfaces:**
- Consumes: `unit_lookup.generals(chaos)`, `unit_lookup.starts(chaos, g)`, `unit_lookup.buildable(chaos, g)` (dict keyed by object name), `unit_lookup._command_sets(chaos, obj)`, `unit_lookup._shown(chaos, d)`, `cn._fields`, `cn._first`, `cn._object_name`, `cn.KINDS`. A general whose walk raises `ValueError` is not caught (it fails the build loudly).
- Produces: `upgrade_reach(chaos) -> dict[str, dict[str, str]]` — key: lower-case button name of every shown `PLAYER_UPGRADE` button with a PLAYER upgrade in the command sets of what some general can have; value: `{shown name: kind word}`, `{}` when nothing is found. Kind word from the object's own-or-parent `KindOf` through `cn.KINDS` (STRUCTURE → "building", INFANTRY → "soldier", AIRCRAFT → "aircraft", VEHICLE → "vehicle", else "other").
- Rule (spec "Which units"): an object counts when it or one of its `BuildVariations` has, in its own lines plus its parent's (depth 5), a `TriggeredBy` naming the upgrade (any token, case-insensitive) under a module header (`Behavior|Draw|Body|ClientUpdate = Kind Tag`) whose kind is not skipped. Only when no object of any general counts that way for the button, an object counts when it or a variation has an `UpgradeCameo1`-`5` line naming the upgrade. Names come from `cn._object_name`; an object without a shown name is left out.
- Read each object's triggers and panel upgrades once (two dicts built up front), not once per button.

- [ ] **Step 1: Write the fixture and failing tests** in `tests/test_affects.py`, class `UpgradeReachTests`, using `_fake`, `_template`, `_button`, `_set`, `_object` from `tests/test_unit_lookup.py`. Fixture `REACH_INI` facts:
  - Generals: `GenA` (StartingBuilding `CCA`, StartingUnit `DozerA`) and `GenB` (`CCB`, `DozerB`); both playable.
  - `CCA` command set: `Up_Armor`, `Up_Panel`, `Up_Menu`, `Up_Drone`. `CCB` command set: `Up_Armor`. Each upgrade button has `TextLabel` and `ButtonImage = Pic` (shown); `Up_Drone` is `Command = OBJECT_UPGRADE` with `Upgrade Upgrade_Drone` `Type = OBJECT`; the others `PLAYER_UPGRADE` with `Upgrade_Armor`, `Upgrade_Panel`, `Upgrade_Menu` (no Type line). `Upgrade_Armor` `BuildTime = 20.0`.
  - `DozerA` builds `Tank`, `Jet`, `Soldier`, `Stub`, `Skin`; `DozerB` builds `Bike`.
  - `Tank` (VEHICLE): `ArmorUpgrade` TriggeredBy `Upgrade_Armor`. `Jet` (AIRCRAFT): `ModelConditionUpgrade` TriggeredBy `Upgrade_Armor` and `UpgradeCameo1 = Upgrade_Armor`. `Soldier` (INFANTRY): `CommandSetUpgrade` TriggeredBy `Upgrade_Menu`, `UpgradeCameo2 = Upgrade_Panel`. `Stub` (VEHICLE): `BuildVariations = VarA VarB`; `VarB`: `WeaponBonusUpgrade` TriggeredBy `Upgrade_Armor`. `Skin`: `ObjectReskin Skin Tank` with its own DisplayName. `Bike` (VEHICLE): `MaxHealthUpgrade` with `TriggeredBy = Upgrade_Other Upgrade_Armor`. `Shell` (not buildable): TriggeredBy `Upgrade_Armor`.
  - Shown names: Tank, Jet, Soldier, Stub Tank, Tank Skin, Bike, Shell.

```python
def test_reach(self):
    r = affects.upgrade_reach(self.chaos)
    self.assertEqual(r["up_armor"], {"Tank": "vehicle", "Tank Skin": "vehicle", "Stub Tank": "vehicle",
                                     "Bike": "vehicle"})      # GenB's Bike joins; Jet (looks only) and Shell do not
    self.assertEqual(r["up_panel"], {"Soldier": "soldier"})   # no trigger anywhere: the panel icon counts
    self.assertEqual(r["up_menu"], {})                        # a menu swap only
    self.assertNotIn("up_drone", r)                           # per-unit upgrade
```

  Real-mod tests (skip without the archives), class `UpgradeReachChaosTests` in `tests/test_affects.py` (reader built once in `setUpClass`), survey values 2026-12-17:

```python
def test_chaos(self):
    r, line = self.reach, lambda b: affects.affects_line(self.reach[b.lower()])
    self.assertEqual(len(r), 111)
    self.assertEqual(sum(1 for v in r.values() if not v), 1)
    self.assertEqual(line("Command_UpgradeAmericaSupplyLines"), "Affects: Oil Derrick, Supply Center")   # panel
    self.assertEqual(line("Command_UpgradeAmericaCompositeArmor"), "Affects: 7 vehicles")
    self.assertEqual(line("Command_UpgradeChinaChainGuns"), "Affects: 6 vehicles, 1 aircraft, 1 soldier, 3 buildings")
    self.assertEqual(line("Command_UpgradeChinaNationalism"), "Affects: 26 vehicles, 9 soldiers")
    self.assertEqual(r["command_upgradeamericadronepointdefence"], {})
    self.assertNotIn("command_constructamericavehiclebattledrone", r)            # OBJECT_UPGRADE
```

  And in `tests/test_contra.py` (its real-Contra class): `len(reach) == 89`, 5 empty, `Command_UpgradeAmericaSupplyLines` → `"Affects: Chinook, Supply Drop Zone, Vorta"`, `SupW_Command_UpgradeAmericaCompositeArmor` → `"Affects: Crusader, Tomahawk"`, `Tank_Command_UpgradeChinaNationalism` → `"Affects: 3 vehicles, 2 soldiers"`.
- [ ] **Step 2: Run** `-p "test_affects.py"` — Expected: the new tests ERROR (`no attribute 'upgrade_reach'`), Task 1's pass.
- [ ] **Step 3: Implement `upgrade_reach`** in `tools/affects.py` per the Interfaces block.
- [ ] **Step 4: Run** `-p "test_affects.py"` and `-p "test_contra.py" -k reach` — Expected: OK. A real-mod value that differs from the survey: find out why before changing the expectation, and ledger the ruling.
- [ ] **Step 5: Commit** — "Cameo Names Affects line: which units each upgrade reaches".

### Task 3: The line in the tooltips

**Files:**
- Modify: `tools/cameo_names.py` (`tooltip_texts`, ~line 1918; CRLF)
- Test: `tests/test_cameo_names.py` (`TooltipTextTests` ~1705, the real-Chaos tooltip pins ~3405-3418), `tests/test_contra.py`

**Interfaces:**
- Consumes: `affects.upgrade_reach`, `affects.affects_line` (import inside `tooltip_texts`: `from tools import affects`, because `affects` imports `unit_lookup`, which imports `cameo_names`).
- Produces: `tooltip_texts(chaos, entries, marked, iconize=None)` unchanged signature; for a button with `Command = PLAYER_UPGRADE` whose `affects_line` is not empty, that line is appended to `button_lines`' lines before `adjust_tip` and `iconize`.

- [ ] **Step 1: Write the failing tests.** In `tests/test_affects.py`, class `TooltipTests` on `REACH_INI` (add `DescriptLabel = TIP:Armor` / `TIP:Panel` / `TIP:Menu` to those buttons):

```python
def test_tooltips(self):
    e = lambda b: cn.Entry(b, b, "Upgrade", "Pic", {}, "")
    marked = {"tip:armor": "Armor.", "tip:panel": "Panel.", "tip:menu": "Menu."}
    tips = cn.tooltip_texts(self.chaos, [e("Up_Armor"), e("Up_Panel"), e("Up_Menu")], marked)
    self.assertEqual(tips["Up_Armor"][1], "Armor.\\nResearch 20s\\nAffects: Bike, Stub Tank, Tank, Tank Skin")
    self.assertEqual(tips["Up_Panel"][1], "Panel.\\nAffects: Soldier")     # no research time: the line alone
    self.assertNotIn("Up_Menu", tips)                                       # nothing to add
```

  In `tests/test_cameo_names.py`, change the two real-Chaos upgrade pins (they now end in an Affects line):

```python
self.assertEqual(tip("Command_UpgradeAmericaBunkerBusters", 2), ["Research 40s", "Affects: 3 aircraft"])
self.assertEqual(tip("Command_UpgradeCobaltBomb", 2), ["Research 120s", "Affects: Newclear Missile"])
self.assertEqual(tip("Command_UpgradeAmericaSupplyLines", 2), ["Research 30s", "Affects: Oil Derrick, Supply Center"])
```

  (move the first two out of the `for button, last in (...)` loop).
- [ ] **Step 2: Run** `-p "test_affects.py" -k Tooltip` — Expected: FAIL (no Affects line).
- [ ] **Step 3: Implement** the append in `tooltip_texts` (compute `reach` once per call).
- [ ] **Step 4: Run** `-p "test_affects.py"`, `-p "test_cameo_names.py"`, `-p "test_contra.py"` — Expected: OK. A pin that breaks only because an Affects line now follows, or because more upgrade buttons now have a tooltip (a count of tips), is updated to the new real value with a comment `# 2026-12-17 affects line`; any other failure is a bug to debug, not a pin to update.
- [ ] **Step 5: Commit** — "Cameo Names Affects line: in upgrade tooltips (Chaos + Contra)".

### Task 4: Tactical icon

**Files:**
- Modify: `tools/tip_font.py` (`ICONS`, `iconize`, docstrings "11" → the new count where they state it)
- Test: `tests/test_tip_font.py`, `tests/test_cameo_names.py` (`test_tactical_pins` ~3718)

**Interfaces:**
- Produces: `ICONS["Affects"] == ("\xaa", 0xF140)`; `iconize(line)` also puts `"\xaa "` before `Affects:` when the line starts with it (after leading spaces), number or not.

- [ ] **Step 1: Write the failing tests** in `tests/test_tip_font.py`:

```python
def test_affects(self):
    self.assertEqual(tf.ICONS["Affects"], ("\xaa", 0xF140))
    self.assertEqual(tf.iconize("Affects: Oil Derrick, Supply Center"), "\xaa Affects: Oil Derrick, Supply Center")
    self.assertEqual(tf.iconize("Affects: 7 vehicles"), "\xaa Affects: 7 vehicles")
    self.assertEqual(tf.iconize("It affects: all units"), "It affects: all units")
```

  And in `test_tactical_pins`: `tip("Command_UpgradeAmericaBunkerBusters").endswith("\xde Research 40s\\n\xaa Affects: 3 aircraft")`.
- [ ] **Step 2: Run** `-p "test_tip_font.py"` — Expected: FAIL (`KeyError: 'Affects'`).
- [ ] **Step 3: Implement** in `tools/tip_font.py`.
- [ ] **Step 4: Run** `-p "test_tip_font.py"` and `-p "test_cameo_names.py"` and `-p "test_contra.py"` — Expected: OK, including the font slot tests (they read `ICONS`) and `test_tactical_same_ini_files` (`_no_icons` reads `ICONS`).
- [ ] **Step 5: Commit** — "Cameo Names Affects line: Tactical bullseye icon (both tooltip fonts)".

### Task 5: Build, compare, preview, docs

**Files:**
- Modify: `docs/cameo-names-install.md`, `docs/contra-cameo-names-install.md`, `README.md`, `previews/cameo-names-affects-line.png`, the spec (as-built line)

- [ ] **Step 1: Full suite** `python -I -m unittest discover -s tests -t .` (about 12 minutes; run in the background, log to the scratchpad) — Expected: OK.
- [ ] **Step 2: Build** the 6 archives in the worktree: `python -I build_cameo_names.py --style modern|classic|tactical` and `python -I build_contra_cameo_names.py --style ...` — Expected: each writes to the worktree's `dist\`; Tactical also writes `CCNTipMono.otf` / `CCNTipCode.ttf`.
- [ ] **Step 3: Compare** each Modern archive with main's installed build (`D:\PROJECTFILE\Project_AI\cnc-generals\dist\!!ChaosCameoNames.gib`, `!!ContraCameoNames.gib`; main's code = 6212b82 = this branch's base) with a scratch script: every `.tga`, `CCN_CameoNames.ini` and `zz_CCN_Redraw.ini` byte for byte equal; in `Generals.str` only `CCN_TIP:` texts of PLAYER upgrade buttons differ or are new, and each differing one is the old text plus an `Affects:` line; in `CommandButton.ini` only `DescriptLabel` lines of those buttons differ or are new. Expected: exactly that; record the counts.
- [ ] **Step 4: Preview**: redraw `previews/cameo-names-affects-line.png` from the built Generals.str (real indent) for Supply Lines, Chain Guns, Composite Armor, Nationalism, Modern next to Tactical; look at it.
- [ ] **Step 5: Docs**: a "## Affects line (2026-12-17)" section in both install docs (what it does, the rule in one paragraph, as-built counts, sha256 prefixes and sizes of the 6 archives and 2 fonts, font reinstall needed); checks 47-48 in `docs/cameo-names-install.md` (47: Supply Lines tooltip ends "Affects: Oil Derrick, Supply Center"; 48: Tactical shows the bullseye before Affects on Chain Guns' "6 vehicles, 1 aircraft, 1 soldier, 3 buildings") and check 19 in `docs/contra-cameo-names-install.md` (a China general's Nationalism tooltip shows an Affects line); README bullets for both mods.
- [ ] **Step 6: Commit** — "Cameo Names Affects line: docs, checks 47-48 (Chaos) / 19 (Contra), preview, as built".
