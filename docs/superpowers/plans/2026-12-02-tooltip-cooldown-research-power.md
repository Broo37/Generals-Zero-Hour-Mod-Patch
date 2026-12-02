# Cameo Names: Cooldown, Research and Power in Tooltips Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Power buttons and promotion-screen powers say `Cooldown 3:00`. Upgrade buttons say `Research 40s`. Build tooltips get `Power -10` / `Power +5` in their top line. A build button that Chaos left without a text gets a tooltip with only its numbers.

**Architecture:** All of it lives in `tools/cameo_names.py`, which already gives each build button its own `CCN_TIP:<button>` text in the add-on's `Generals.str` copy and points the button's `DescriptLabel` at it. That mechanism widens from build buttons to power and upgrade buttons through one function, `button_lines`. Promotion-screen texts belong to sciences, not buttons, so they are edited in place in the same `Generals.str` copy. A button with no `DescriptLabel` line gets one added to the `CommandButton.ini` copy.

**Tech Stack:** Python 3.14 standard library + Pillow, `unittest`.

**Spec:** `docs/superpowers/specs/2026-12-02-tooltip-cooldown-research-power-design.md`

## Global Constraints

- `tools/cameo_names.py` stays CRLF. After every edit, the CRLF line count must still equal the total line count. `tests/test_cameo_names.py`, `build_cameo_names.py` and the docs stay LF.
- Searches use `rg` or the Grep tool, never `grep` / `egrep` / `fgrep` / `git grep`.
- Tooltip text is Latin-1 only. Fields are joined with `DOT` (`" \xb7 "`). Lines may be at most `TIP_LINE_MAX` (58) characters.
- Chaos's own words are never changed. We only append lines under them, indented like the text's last line (`tip_text`).
- Words and formats are the user's picks: `Cooldown` (not Recharge); `Research` in seconds like `Build`; `Power` signed, in the top line `HP · Speed · Power · Build`, on every object whose `EnergyProduction` is not 0.
- No commit and no push unless the user asks. Never commit `dist/`. No install until the user says "install".
- Full suite: `python -I -m unittest discover -s tests -t .` (~150 s). Filtered: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k <filter>`.

## Review Focus

- **A top line that gets too long with Power added.** Expected: no tooltip line passes 58 characters. Pinned by `test_no_tip_line_too_long` (Task 5).
- **A science text that a shown, non-repointed button also uses as its DescriptLabel** (Plague Fist, Sandworm, Super Spectre Gunship). Expected: that button's tooltip is unchanged and never shows a Cooldown. Pinned by `test_plain_labels_unchanged` (Task 3).
- **The same label twice in Chaos's Generals.str.** Expected: every copy is edited the same way, so whichever copy the game keeps shows the line. Pinned in `test_edit_entries` (Task 3).
- **A power or upgrade button that already had numbers through a shared text** (several generals share one tooltip text with different cooldowns, like Napalm Strike 3:00 / 4:00). Expected: each button shows its own value. Pinned by the real-data checks in Task 2.
- **A value with a comment after it** (`ReloadTime = 180000 ; 3 min`, `EnergyProduction = -10 ; uses ten`). Expected: read as the number. Pinned by the comments in the Task 1 and Task 2 fixtures.

---

### Task 1: Power in the top line

**Files:**
- Modify: `tools/cameo_names.py` (`_unit_numbers` ~1052, `TOP_LINE` ~1064, `numbers` ~1068, docstring of `numbers_lines` ~1100)
- Test: `tests/test_cameo_names.py` (new `PowerTests` after `NumbersTests`; `ChaosUnitTests.test_numbers_on_chaos`; `CameoBuildTests.test_tooltip_numbers_are_the_buttons_own`)

**Interfaces:**
- Produces: `TOP_LINE == ("HP", "Speed", "Power", "Build")`. `numbers(chaos, obj)` may now hold `"Power": "+5"` / `"-10"`. `_secs(x: float) -> str` (`8.0 -> "8s"`, `7.5 -> "7.5s"`) is the Build format, factored out of `numbers` for Task 2.

- [ ] **Step 1: Write the failing tests**

```python
POWER_INI = """
Object Reactor
  MaxHealth = 800
  BuildTime = 10.0
  EnergyProduction = 5
End
Object Uplink
  MaxHealth = 7000
  BuildTime = 60.0
  EnergyProduction = -10 ; uses ten
End
Object Shed
  MaxHealth = 100
  BuildTime = 5.0
  EnergyProduction = 0
End
ObjectReskin PoweredTank Tank
  EnergyProduction = -2
End
Object MixedStub
  BuildVariations = Reactor Uplink
  BuildTime = 12.0
End
Object TwinStub
  BuildVariations = Uplink Uplink
  BuildTime = 12.0
End
"""


class PowerTests(unittest.TestCase):
    """2026-12-02 design: Power in the top line, signed, wherever EnergyProduction is not 0 (units too)."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake_units(POWER_INI)

    def lines(self, obj):
        return cn.numbers_lines(self.chaos, obj)

    def test_power_signed_between_speed_and_build(self):
        self.assertEqual(self.lines("Reactor"), ["HP 800 \xb7 Power +5 \xb7 Build 10s"])
        self.assertEqual(self.lines("Uplink"), ["HP 7000 \xb7 Power -10 \xb7 Build 60s"])
        self.assertEqual(self.lines("PoweredTank"),
                         ["HP 1100 \xb7 Speed 20 \xb7 Power -2 \xb7 Build 20s", "Ground: Range 175"])

    def test_zero_power_left_out(self):
        self.assertEqual(self.lines("Shed"), ["HP 100 \xb7 Build 5s"])

    def test_stub_power_where_variations_agree(self):
        self.assertEqual(self.lines("MixedStub"), ["Build 12s"])
        self.assertEqual(self.lines("TwinStub"), ["HP 7000 \xb7 Power -10 \xb7 Build 12s"])
```

In `ChaosUnitTests.test_numbers_on_chaos` add:

```python
        self.assertEqual(lines("AmericaParticleCannonUplink"), ["HP 7000 \xb7 Power -10 \xb7 Build 60s"])
        self.assertEqual(lines("AmericaVehicleCommandTruck")[0], "HP 900 \xb7 Speed 30 \xb7 Power +5 \xb7 Build 20s")
        self.assertEqual(lines("AmericaInfantryChronoSoldier")[0], "HP 360 \xb7 Speed 25 \xb7 Power -2 \xb7 Build 30s")
```

In `CameoBuildTests.test_tooltip_numbers_are_the_buttons_own`, the Airfield pins become `["Power Required: 1", "HP 1500 \xb7 Power -1 \xb7 Build 30s"]` and `["HP 2500 \xb7 Power -1 \xb7 Build 30s"]`.

- [ ] **Step 2: Run them and see them fail**

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k PowerTests -k test_numbers_on_chaos`
Expected: FAIL. `Power` is missing from the top line.

- [ ] **Step 3: Implement**

`_unit_numbers` sets `out["Power"]` to `_number(_first(OB, obj, "EnergyProduction"))`, or `None` when that is 0 or unreadable. `TOP_LINE` becomes `("HP", "Speed", "Power", "Build")`. `numbers` formats Power as `f"{int(x):+d}"` and Build with the new `_secs`. Update the docstrings of `numbers` and `numbers_lines` (the top line now reads "HP 300 · Speed 40 · Power -2 · Build 8s").

- [ ] **Step 4: Run them and see them pass**

Run the Step 2 command, then `-k NumbersTests -k InsideTests -k DamageTests`.
Expected: all OK. Existing pins of objects with power are in Step 1. If any other pin breaks, its object must have a non-zero `EnergyProduction`. Check that in Chaos and update the pin.

- [ ] **Step 5: No commit** (the user commits when asked).

---

### Task 2: Cooldown on power buttons, Research on upgrade buttons

**Files:**
- Modify: `tools/cameo_names.py` (new `POWER_COMMANDS`, `cooldown_text`, `button_lines` before `TIP_PREFIX` ~1187; `tooltip_texts` ~1208)
- Modify: `build_cameo_names.py` (module docstring, the "build tooltips with numbers" print)
- Test: `tests/test_cameo_names.py` (`TooltipTextTests`, `CameoBuildTests`)

**Interfaces:**
- Consumes: `_secs` (Task 1).
- Produces:
  - `POWER_COMMANDS = ("SPECIAL_POWER", "SPECIAL_POWER_FROM_SHORTCUT", "SPECIAL_POWER_CONSTRUCT", "SPECIAL_POWER_CONSTRUCT_FROM_SHORTCUT")`.
  - `cooldown_text(ms) -> str | None`: `None` for `None` or ms ≤ 0. Under 60 s it is `"Cooldown " + _secs(s)`. From 60 s on it is `m:ss` of the rounded whole seconds.
  - `button_lines(chaos, d: dict) -> list[str]`, where `d` is one CommandButton's `dict(_fields(...))`:
    - build: `numbers_lines` of its Object;
    - power: `[cooldown_text(ReloadTime)]`;
    - upgrade: `[f"Research {_secs(BuildTime)}"]` when BuildTime > 0;
    - anything else: `[]`.
  - `tooltip_texts` keeps its signature and covers every button whose `button_lines` is not empty.

- [ ] **Step 1: Write the failing tests**

```python
TIME_BUTTONS = """
CommandButton Cmd_Napalm
  Command = SPECIAL_POWER_FROM_SHORTCUT
  SpecialPower = NapalmPower
  DescriptLabel = CONTROLBAR:TipPower
End
CommandButton Cmd_Trap
  Command = SPECIAL_POWER
  SpecialPower = TrapPower
  DescriptLabel = CONTROLBAR:TipPower
End
CommandButton Cmd_Cleanup
  Command = SPECIAL_POWER
  SpecialPower = CleanupPower
  DescriptLabel = CONTROLBAR:TipPower
End
CommandButton Cmd_Scrambler
  Command = SPECIAL_POWER
  SpecialPower = NoSuchPower
  DescriptLabel = CONTROLBAR:TipPower
End
CommandButton Cmd_Busters
  Command = PLAYER_UPGRADE
  Upgrade = Upgrade_Busters
  DescriptLabel = CONTROLBAR:TipUpgrade
End
CommandButton Cmd_TauntMenu
  Command = OBJECT_UPGRADE
  Upgrade = Upgrade_Menu
  DescriptLabel = CONTROLBAR:TipUpgrade
End
SpecialPower NapalmPower
  ReloadTime = 180000 ; 3 min
End
SpecialPower TrapPower
  ReloadTime = 7500
End
SpecialPower CleanupPower
  ReloadTime = 0
End
Upgrade Upgrade_Busters
  BuildTime = 40.0
End
Upgrade Upgrade_Menu
  BuildTime = 0.0
End
"""

    def test_cooldown_text(self):
        self.assertEqual([cn.cooldown_text(ms) for ms in (7500, 30000, 59000, 60000, 180000, 310000, 600000)],
                         ["Cooldown 7.5s", "Cooldown 30s", "Cooldown 59s", "Cooldown 1:00", "Cooldown 3:00",
                          "Cooldown 5:10", "Cooldown 10:00"])
        for ms in (None, 0, -5):
            self.assertIsNone(cn.cooldown_text(ms))

    def test_one_text_per_power_and_upgrade_button(self):
        # no wait (Cmd_Cleanup), no power (Cmd_Scrambler, Chaos's GPS Scrambler) or no time (a menu switch): no entry
        chaos = _fake_units(TIME_BUTTONS)
        entries = [cn.Entry(b, "N", "", "Pic", {}, "") for b in
                   ("Cmd_Napalm", "Cmd_Trap", "Cmd_Cleanup", "Cmd_Scrambler", "Cmd_Busters", "Cmd_TauntMenu")]
        marked = {"controlbar:tippower": "Burns.", "controlbar:tipupgrade": "Pierces.\\n + STRONG vs. Bunkers"}
        self.assertEqual(cn.tooltip_texts(chaos, entries, marked), {
            "Cmd_Napalm": ("CCN_TIP:Cmd_Napalm", "Burns.\\nCooldown 3:00"),
            "Cmd_Trap": ("CCN_TIP:Cmd_Trap", "Burns.\\nCooldown 7.5s"),
            "Cmd_Busters": ("CCN_TIP:Cmd_Busters", "Pierces.\\n + STRONG vs. Bunkers\\n Research 40s")})
```

In `CameoBuildTests.test_tooltip_numbers_are_the_buttons_own` add (last line of each tooltip):

```python
        for button, last in (("Command_ShortcutNapalmStrike", "Cooldown 3:00"),
                             ("Spec_Command_ShortcutNapalmStrike", "Cooldown 4:00"),   # same power, other general
                             ("Command_SpySatelliteScan", "Cooldown 1:00"),
                             ("Command_ChinaInfantryOfficerTrapAttack", "Cooldown 7.5s"),
                             ("Command_A10ThunderboltMissileStrike", "Cooldown 4:00"),
                             ("Command_UpgradeAmericaBunkerBusters", "Research 40s"),
                             ("Command_UpgradeCobaltBomb", "Research 120s")):
            self.assertEqual(tip(button, 1), [last], button)
```

In `test_tip_labels_new_and_one_per_button`, the count becomes `744 + 407 + 143` (build, power, upgrade buttons from the 2026-12-02 recheck). In `test_marks_kept_entries_only_appended`, the pinned 488 STRONG count stays for build buttons only: filter `tipped` to buttons whose Chaos `Command` is in `cn.BUILD`.

- [ ] **Step 2: Run them and see them fail**

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k test_cooldown_text -k test_one_text_per_power`
Expected: FAIL with `AttributeError: module 'tools.cameo_names' has no attribute 'cooldown_text'`.

- [ ] **Step 3: Implement**

Add `POWER_COMMANDS`, `cooldown_text` and `button_lines` as in Interfaces. Read ReloadTime with `_number(_first(chaos.ini["SpecialPower"], power, "ReloadTime"))` and BuildTime with `_number(_first(chaos.ini["Upgrade"], upgrade, "BuildTime"))`. A missing template reads as `None`, so the button gets no line.

`tooltip_texts` replaces its build-only condition with `lines = button_lines(chaos, d)`. It still skips a button whose `DescriptLabel` text is not in `marked`. Fix its docstring.

`build_cameo_names.py`:
- the docstring says "one text per build, power and upgrade button";
- the print becomes `f"  {n} tooltips with numbers or times"`.

- [ ] **Step 4: Run them and see them pass**

Run the Step 2 command, then `-k TooltipTextTests -k CameoBuildTests` (the build tests take ~60 s).
Expected: OK. If the 1294 count is off, list the power and upgrade buttons the build tipped and compare them with the recheck (`audit_buttons.py` in the session scratchpad) before changing the pin.

- [ ] **Step 5: No commit.**

---

### Task 3: Cooldown on the promotion screen

**Files:**
- Modify: `tools/cameo_names.py` (new `RANK_SCIENCE`, `science_cooldowns` and `edit_entries` next to `append_tips`; `build_files` ~1376-1385)
- Test: `tests/test_cameo_names.py` (new `ScienceTests` after `TooltipTextTests`; `CameoBuildTests`)

**Interfaces:**
- Consumes: `POWER_COMMANDS`, `cooldown_text` (Task 2); `tip_text`, `str_entries`, `_in_used_sets`.
- Produces:
  - `RANK_SCIENCE = re.compile(r"^science_(chaos)?rank\d+$", re.I)`.
  - `science_cooldowns(chaos) -> dict[str, str]`: `{Science Description label, lower-case: "Cooldown m:ss"}`.
  - `edit_entries(text: str, new: dict[str, str]) -> str`: the Generals.str text with the quoted text of each label in `new` (lower-case keys) replaced, every copy of it, every other byte unchanged. Raises `KeyError` naming the labels it did not find.

The rule (spec, "Promotion screen"):

1. A power counts when it sits on a used power button (`_in_used_sets`, `POWER_COMMANDS`) and its ReloadTime is above 0. That power belongs to its `RequiredScience`.
2. A science's cooldowns are its own powers' ReloadTimes. If it has no powers, they are the union over its `PrerequisiteSciences`, minus `RANK_SCIENCE` names, at most 5 deep. This is how levels 2 and 3 get level 1's power.
3. A shown science is one named in a used `PURCHASE_SCIENCE` button's `Science` field. For each shown science, take its `Description` label L. Collect the cooldowns of every Science block whose Description is L. When exactly one value is left, `out[L.lower()] = cooldown_text(value)`.

- [ ] **Step 1: Write the failing tests**

```python
SCIENCE_INI = """
Science SCIENCE_Rank3
End
Science SCIENCE_Strike1
  PrerequisiteSciences = SCIENCE_Rank3
  Description = CONTROLBAR:TipStrike
End
Science SCIENCE_Strike2
  PrerequisiteSciences = SCIENCE_Strike1 SCIENCE_Rank3
  Description = CONTROLBAR:TipStrike2
End
Science AirF_SCIENCE_Strike1
  Description = CONTROLBAR:TipStrike
End
Science SCIENCE_Bomb
  Description = CONTROLBAR:TipBomb
End
Science SCIENCE_Unlock
  Description = CONTROLBAR:TipUnlock
End
SpecialPower StrikePower
  RequiredScience = SCIENCE_Strike1
  ReloadTime = 240000
End
SpecialPower AirF_StrikePower
  RequiredScience = AirF_SCIENCE_Strike1
  ReloadTime = 240000
End
SpecialPower BombPower
  RequiredScience = SCIENCE_Bomb
  ReloadTime = 180000
End
SpecialPower AirF_BombPower
  RequiredScience = SCIENCE_Bomb
  ReloadTime = 240000
End
SpecialPower UnusedPower
  RequiredScience = SCIENCE_Unlock
  ReloadTime = 60000
End
""" + "".join(f"CommandButton Cmd_{n}\n  Command = SPECIAL_POWER\n  SpecialPower = {p}\nEnd\n" for n, p in
              (("Strike", "StrikePower"), ("AirFStrike", "AirF_StrikePower"), ("Bomb", "BombPower"),
               ("AirFBomb", "AirF_BombPower"))) + "".join(
    f"CommandButton Cmd_Buy{n}\n  Command = PURCHASE_SCIENCE\n  Science = {s}\nEnd\n" for n, s in
    (("Strike1", "SCIENCE_Strike1"), ("Strike2", "SCIENCE_Strike2"), ("AirFStrike", "AirF_SCIENCE_Strike1"),
     ("Bomb", "SCIENCE_Bomb"), ("Unlock", "SCIENCE_Unlock"))) + """
CommandSet SciSet
  1 = Cmd_Strike
  2 = Cmd_AirFStrike
  3 = Cmd_Bomb
  4 = Cmd_AirFBomb
  5 = Cmd_BuyStrike1
  6 = Cmd_BuyStrike2
  7 = Cmd_BuyAirFStrike
  8 = Cmd_BuyBomb
  9 = Cmd_BuyUnlock
End
PlayerTemplate FactionSci
  PurchaseScienceCommandSet = SciSet
End
"""


class ScienceTests(unittest.TestCase):
    """2026-12-02 design: the promotion screen shows a science's text, shared by every general who has that power."""

    def test_science_cooldowns(self):
        # Strike: both generals 4:00, level 2 through its level 1; Bomb: 3:00 / 4:00, left out; Unlock: its power
        # is on no used button
        self.assertEqual(cn.science_cooldowns(_fake_units(SCIENCE_INI)),
                         {"controlbar:tipstrike": "Cooldown 4:00", "controlbar:tipstrike2": "Cooldown 4:00"})

    def test_edit_entries(self):
        text = 'A:One\n"First"\nEND\n\nB:Two\n"Second \\n line"\nEND\n\nB:Two\n"Second \\n line"\nEND'
        self.assertEqual(cn.edit_entries(text, {"b:two": "New"}),
                         'A:One\n"First"\nEND\n\nB:Two\n"New"\nEND\n\nB:Two\n"New"\nEND')    # every copy
        with self.assertRaises(KeyError):
            cn.edit_entries(text, {"c:three": "x"})
```

On real Chaos (in `ChaosUnitTests`):

```python
    def test_science_cooldowns_on_chaos(self):
        out = cn.science_cooldowns(self.chaos)
        self.assertEqual(out["controlbar:tooltipusasciencea10strike"], "Cooldown 4:00")          # 6 sciences agree
        self.assertEqual(out["controlbar:spec_tooltipchinasciencenapalmstrike2and3"], "Cooldown 4:00")   # levels 2-3
        self.assertNotIn("controlbar:tooltipchinasciencecarpetbomb", out)                         # 3:00 / 4:00
```

In `CameoBuildTests`:

```python
    def test_plain_labels_unchanged(self):
        # every text except our CCN_TIP texts and the edited science texts is the marked text, byte for byte; an
        # edited science text is the marked text plus one "Cooldown" line; no button that keeps Chaos's label
        # (PURCHASE_SCIENCE buttons aside, whose label the game never shows) points at an edited text
        from tools import tooltip_marks as tm
        marked = cn.str_entries(tm.build_files(bigfile.read_file(tm.source_archive(CHAOS_DIR), tm.STR_NAME))[0]
                                [tm.STR_NAME].decode("latin-1"))
        edited = {k for k in marked if self.tips[k] != marked[k]}
        for k in edited:
            self.assertRegex(self.tips[k][len(marked[k]):], r"^\\n *Cooldown (\d+(\.\d)?s|\d+:\d\d)$", k)
        self.assertEqual(len(edited), EDITED)       # pin from the first build, see Step 4
        commands = {b["name"]: dict(fields(b["lines"])).get("Command")
                    for b in cn.parse_ini([self.chaos.decode("latin-1")])["CommandButton"].values()}
        shown = {e.button for e in self.entries}
        for button, label in self.descript.items():
            if button in shown and label and not label.startswith(cn.TIP_PREFIX) \
                    and commands.get(button) != "PURCHASE_SCIENCE":
                self.assertNotIn(label.lower(), edited, button)
```

`test_marks_kept_entries_only_appended` loses its `self.str_bytes.startswith(marked)` line, because `test_plain_labels_unchanged` now covers the file's own entries.

- [ ] **Step 2: Run them and see them fail**

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k ScienceTests -k test_science_cooldowns_on_chaos`
Expected: FAIL with `AttributeError: ... 'science_cooldowns'`.

- [ ] **Step 3: Implement**

Add `RANK_SCIENCE`, `science_cooldowns` and `edit_entries` per Interfaces and the rule. `edit_entries` matches labels the way `str_entries` does: a label line, then a quoted text.

In `build_files`, after `tips`:

```python
    CB = chaos.ini["CommandButton"]
    texts = str_entries(marked)
    plain = set()                                  # labels a shown button keeps (the game shows them as they are)
    for e in entries:
        d = dict(_fields(CB[e.button.lower()]["lines"]))
        if e.button not in tips and d.get("Command") != "PURCHASE_SCIENCE":
            plain.add((d.get("DescriptLabel") or "").lower())
    science = {label: tip_text(texts[label], [line]) for label, line in science_cooldowns(chaos).items()
               if label in texts and label not in plain}
    files[tooltip_marks.STR_NAME] = append_tips(edit_entries(marked, science), dict(tips.values())).encode("latin-1")
```

Update the comment above it: the file is the marked copy, with the promotion-screen texts getting a Cooldown line, plus one text per button.

- [ ] **Step 4: Run them and see them pass**

Run the Step 2 command, then `-k CameoBuildTests`.
Expected: OK, except `EDITED` on the first run. Set it to the number of edited labels the failure prints. Before pinning it, check it against the recheck: 113 of the 166 shown sciences get a cooldown, and several of them share one label (A10 Strike levels 1-3 all use one text). So the number of labels is below 113. Write that reasoning in the pin's comment.

- [ ] **Step 5: No commit.**

---

### Task 4: A tooltip for a build button Chaos left without text

**Files:**
- Modify: `tools/cameo_names.py` (new `add_field` after `patch_buttons` ~397; `tooltip_texts`; `build_files`)
- Test: `tests/test_cameo_names.py` (`PatchButtonsTests`, `TooltipTextTests`, `CameoBuildTests`)

**Interfaces:**
- Consumes: `button_lines` (Task 2).
- Produces:
  - `add_field(ini: bytes, values: dict[str, str], field: str) -> bytes`: for each button in `values`, inserts `"  <field> = <value>"` with the End line's own line end, right before that button's `End` / `END` line. Every other byte is unchanged. Raises `KeyError` if a button is missing or already has that field.
  - `tooltip_texts`: a button with no `DescriptLabel` field at all gets `"\\n".join(lines)` as its text, with no Chaos text above it. A `DescriptLabel` whose text is missing still gets nothing (`Cmd_NoText` stays).

- [ ] **Step 1: Write the failing tests**

```python
    # PatchButtonsTests (INI is the CRLF fixture at the top of the file: Nuke_Build has no DescriptLabel)
    def test_add_field_before_end(self):
        out = cn.add_field(INI, {"Nuke_Build": "CCN_TIP:Nuke_Build"}, "DescriptLabel")
        self.assertEqual(out, INI.replace(b"CONTROLBAR:X\r\nEnd\r\n",
                                          b"CONTROLBAR:X\r\n  DescriptLabel = CCN_TIP:Nuke_Build\r\nEnd\r\n", 1))

    def test_add_field_refuses_missing_or_present(self):
        with self.assertRaises(KeyError):
            cn.add_field(INI, {"Nope": "x"}, "DescriptLabel")
        with self.assertRaises(KeyError):
            cn.add_field(INI, {"Other": "x"}, "ButtonImage")

```python
    # TooltipTextTests
    def test_button_without_text_gets_its_numbers_only(self):
        chaos = _fake_units(FAKE_TIP_BUTTONS + "CommandButton Cmd_Silent\n  Command = UNIT_BUILD\n  Object = Tank\nEnd\n")
        entries = [cn.Entry("Cmd_Silent", "N", "Vehicle", "Pic", {}, "")]
        self.assertEqual(cn.tooltip_texts(chaos, entries, {}),
                         {"Cmd_Silent": ("CCN_TIP:Cmd_Silent", "HP 1100 \xb7 Speed 20 \xb7 Build 20s\\nGround: Range 175")})
```

In `CameoBuildTests`:
- `test_buttons_file_only_images_and_tooltips_changed` first drops our one added line (`  DescriptLabel = CCN_TIP:Command_SummonBalrog`, asserted present exactly once) and then compares line by line as today.
- `test_marks_kept_entries_only_appended` handles a button with no Chaos label: its tip must be its numbers lines alone, 1 to 4 lines.
- `test_tip_labels_new_and_one_per_button` count becomes `744 + 407 + 143 + 1`.
- `test_tooltip_numbers_are_the_buttons_own` adds `self.assertEqual(self.tips["ccn_tip:command_summonbalrog"], BALROG)`, where `BALROG` is the `"\\n"`-joined `cn.numbers_lines(chaos, "MordorBalrog")`. Pin it from the first run after checking it against `MordorBalrog`'s MaxHealth, BuildTime and weapon in Chaos.

- [ ] **Step 2: Run them and see them fail**

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k test_add_field -k test_button_without_text`
Expected: FAIL with `AttributeError: ... 'add_field'`.

- [ ] **Step 3: Implement**

Write `add_field` per Interfaces. It can reuse `patch_buttons`' header and End scanning, matching `End` case-insensitively. In `build_files`, split the tips: buttons whose Chaos block has a `DescriptLabel` line go through `patch_buttons(..., "DescriptLabel")` as today; the rest go through `add_field(..., "DescriptLabel")`.

- [ ] **Step 4: Run them and see them pass**

Run the Step 2 command, then `-k PatchButtonsTests -k TooltipTextTests -k CameoBuildTests`.
Expected: OK.

- [ ] **Step 5: No commit.**

---

### Task 5: Line length, docs, rebuild and full check

**Files:**
- Test: `tests/test_cameo_names.py` (`CameoBuildTests`)
- Modify: `docs/cameo-names-install.md`, `README.md` (Cameo Names row), the spec (new "As built" section)
- Build: `dist\!!ChaosCameoNames*.gib` (never committed)

- [ ] **Step 1: Pin the line length**

```python
    def test_no_tip_line_too_long(self):
        # the lines we add (numbers, Cooldown, Research) fit one tooltip line at the user's 2560x1600
        for label, text in self.tips.items():
            if label.startswith("ccn_tip:"):
                for line in text.split("\\n")[-4:]:
                    if line.strip().startswith(("HP ", "Ground", "Air", "Inside", "Cooldown", "Research", "Build")):
                        self.assertLessEqual(len(line.strip()), cn.TIP_LINE_MAX, (label, line))
```

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k test_no_tip_line_too_long`
Expected: OK.

- [ ] **Step 2: Full suite**

Run: `python -I -m unittest discover -s tests -t .`
Expected: `OK`, 413 + the new tests. Then check that `tools/cameo_names.py` is still all CRLF.

- [ ] **Step 3: Back up, rebuild the three looks, compare**

1. Copy the three `dist` gibs to `dist\backup\*.2026-12-02-before-cooldown.gib`.
2. Run `python -I build_cameo_names.py`, then the same with `--style classic` and `--style tactical`.
3. Diff the new `Data\Generals.str` against the backup's. These are the only changes allowed:
   - build tooltips whose object has power (top line);
   - one new `CCN_TIP` per power and upgrade button, plus Summon the Balrog's;
   - the edited promotion texts.
4. Record the sizes and sha256 of the three gibs.

- [ ] **Step 4: Docs**

`docs/cameo-names-install.md`:
- Numbers section:
  - add `Power` to the HP/Speed/Build bullet (signed; units too; it repeats Chaos's "Power Required" on purpose, user 2026-12-02);
  - update the Airfield example to `HP 1500 · Power -1 · Build 30s`.
- New subsection "Cooldown and research (2026-12-02)":
  - power buttons `Cooldown 3:00` (under a minute `Cooldown 7.5s`);
  - promotion screen where every general agrees (Carpet Bomb and Leaflet Drop left out);
  - upgrades `Research 40s`;
  - Summon the Balrog's numbers-only tooltip;
  - weapon buttons are the next round.
- "How:" bullet: the new counts.
- Checklist row 34: Napalm Strike `Cooldown 3:00` on the strip; promotion screen A10 Strike `Cooldown 4:00`; Bunker Busters `Research 40s`; Particle Cannon `HP 7000 · Power -10 · Build 60s`; Power Plant `Power +5`; no line wraps.
- Results bullet: built, not installed; the test count, sizes and hashes.

README Cameo Names row: mention cooldowns, research times and power.

Spec: an "As built" section with the counts from Step 3.

- [ ] **Step 5: Report to the user and stop**

Report the summary and the example tooltips, then ask before installing. Install only when the user says "install", using the session's `install_damage.ps1`, which closes the game and GenLauncher. No commit.
