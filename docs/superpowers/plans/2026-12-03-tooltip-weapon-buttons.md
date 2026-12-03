# Cameo Names: Weapon Buttons in Tooltips Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every shown weapon switch / fire button ends its tooltip with the weapon it picks:
`Ground: Range 350 · Dmg 35 » 53 [30 » 45/s]` (`»` = what the full upgrades change), or `Range 175` for odd weapons.

**Architecture:** All in `tools/cameo_names.py`. Each button already gets its own `CCN_TIP:<button>` text through
`button_lines` → `tooltip_texts` → `build_files`; weapon buttons join through one new branch in `button_lines`. Unlike
build, power and upgrade buttons, a weapon button's numbers depend on the units that carry it, so `tooltip_texts`
first maps every button to its units (`button_users`), and the line keeps only what all those units agree on.

**Tech Stack:** Python 3.14 standard library + Pillow, `unittest`.

**Spec:** `docs/superpowers/specs/2026-12-03-tooltip-weapon-buttons-design.md`

## Global Constraints

- `tools/cameo_names.py` stays CRLF: after every edit its CRLF count equals its line count. `tests/test_cameo_names.py`
  and the docs stay LF; `build_cameo_names.py` stays CRLF.
- Searches use `rg` or the Grep tool, never `grep` / `egrep` / `fgrep` / `git grep`. Bash heredocs eat `\\`: write code
  with backslashes through the Edit tool.
- Tooltip text is Latin-1 only. Fields join with `DOT` (`" \xb7 "`); the arrow is `ARROW = " \xbb "` (the user's pick
  "» with spaces"). A line may be at most `TIP_LINE_MAX` (58) characters.
- Chaos's own words are never changed; our line goes under them, indented like the text's last line (`tip_text`).
- Reuse the readers the build tooltips use: `_weapon`, `_number`, `_primary_damage`, `hits`, `_dmg_text`,
  `_creates_objects`, `modules`, `weapon_sets`, `now_set`, `PLACEHOLDER_DAMAGE` (1.0), `KILL_DAMAGE` (10000.0).
- No commit, push or install unless the user asks. Never commit `dist/`.
- Full suite: `python -I -m unittest discover -s tests -t .` (~180 s). Filtered:
  `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k <filter>`.

## Review Focus

- **A shared button where one unit's weapon gets no line** (a dummy or a suicide next to real guns). Expected: the
  button gets nothing, never the others' numbers alone. Pinned in `test_weapon_lines_agree` (Task 2).
- **An upgrade that lowers a number or changes the weapon's kind or target.** Expected: a lower number shows as it is
  (`200 » 150`); a kind or target change shows the start alone. Pinned in `test_weapon_lines_upgrades` (Task 2).
- **A line longer than 58 characters with arrows** (`Ground + Air:` and four-digit numbers). Expected: Dmg moves to a
  line of its own, as in the build tooltips. Pinned in `test_weapon_lines_long_line` (Task 2).
- **A Chaos text that is empty** (`Nada` = `""`). Expected: our line alone, no blank first line. Pinned in
  `test_weapon_button_texts` (Task 3).
- **`»` drawn as a box by the game font.** Not testable in code; install doc check 35 asks for it (Task 4).

---

### Task 1: Which units carry a button, and which weapon its slot holds

**Files:**
- Modify: `tools/cameo_names.py` (new block after `button_lines`, ~1265)
- Test: `tests/test_cameo_names.py` (new `WEAPON_BUTTONS_INI` + `WeaponButtonTests` after `TooltipTextTests`)

**Interfaces:**
- Produces: `WEAPON_COMMANDS = ("SWITCH_WEAPON", "FIRE_WEAPON")`; `UPGRADE_FLAGS = ("PLAYER_UPGRADE",
  "CRATEUPGRADE_ONE", "CRATEUPGRADE_TWO")`; `VETERANCY = frozenset({"HERO", "VETERAN", "ELITE"})`;
  `button_users(chaos) -> dict[str, list[str]]` ({button lower-case: sorted object names});
  `slot_weapons(chaos, obj: str, slot: str) -> tuple[str | None, str | None]` ((when built, fully upgraded)).

- [ ] **Step 1: Write the failing tests**

`WEAPON_BUTTONS_INI` (appended to `FAKE_UNITS_INI` through `_fake_units`) holds, besides what Task 2 needs:
- `CommandButton`s `Cmd_Emp` (`DescriptLabel = CONTROLBAR:TipEmp`), `Cmd_EmpNada` (`DescriptLabel = Nada`) and
  `Cmd_EmpBare` (no `DescriptLabel`), all `Command = SWITCH_WEAPON`, `WeaponSlot = PRIMARY`; `CommandSet SetA` with
  `1 = Cmd_Emp`, `2 = Cmd_EmpNada`, `3 = Cmd_EmpBare`; `Object Mrls` (`CommandSet = SetA`), `Object CINE_Mrls`
  (`CommandSet = SetA`), `Object Mrls2` (no WeaponSet) whose `CommandSet = SetA` sits inside a `Behavior =
  CommandSetUpgrade ModuleTag_X ... End` block.
- `Object Mrls` WeaponSets in this order: none → `PRIMARY EmpRocket`; `PLAYER_UPGRADE` → `PRIMARY EmpRocketUp`;
  `HERO PLAYER_UPGRADE` → `PRIMARY EmpRocketHero`.
- `Object Scud`: none → `Warhead`; `CRATEUPGRADE_ONE` → `WarheadPlus1`; `CRATEUPGRADE_TWO` → `WarheadPlus2`.
- `Object Buggy`: none → `R1`; `CRATEUPGRADE_TWO` → `R2`; `PLAYER_UPGRADE CRATEUPGRADE_ONE` → `R3`.
- `Object Ranger`: none → `PRIMARY Rifle`; `PLAYER_UPGRADE` → `PRIMARY Rifle`, `SECONDARY FlashBang`.
- `Object Mortar`: none → `SECONDARY MineGun` with `AutoChooseSources = SECONDARY NONE`.

```python
class WeaponButtonTests(unittest.TestCase):
    """2026-12-03 weapon-button design: the weapon a switch / fire button picks, per unit that carries it."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = _fake_units(WEAPON_BUTTONS_INI)

    def test_button_users(self):
        # cutscene units left out; a CommandSet named in an upgrade module counts too
        self.assertEqual(cn.button_users(self.chaos)["cmd_emp"], ["Mrls", "Mrls2"])

    def test_slot_weapons(self):
        self.assertEqual(cn.slot_weapons(self.chaos, "Mrls", "PRIMARY"), ("EmpRocket", "EmpRocketUp"))   # HERO never
        self.assertEqual(cn.slot_weapons(self.chaos, "Scud", "PRIMARY"), ("Warhead", "WarheadPlus2"))  # crate 2 > 1
        self.assertEqual(cn.slot_weapons(self.chaos, "Buggy", "PRIMARY"), ("R1", "R3"))          # most upgrade flags
        self.assertEqual(cn.slot_weapons(self.chaos, "Ranger", "SECONDARY"), ("FlashBang", "FlashBang"))  # needs upgrade
        self.assertEqual(cn.slot_weapons(self.chaos, "Mortar", "SECONDARY"), ("MineGun", "MineGun"))  # fired on order
        self.assertEqual(cn.slot_weapons(self.chaos, "Mrls", "TERTIARY"), (None, None))
        self.assertEqual(cn.slot_weapons(self.chaos, "NoSuchUnit", "PRIMARY"), (None, None))
```

- [ ] **Step 2: Run to verify they fail**

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k WeaponButtonTests`
Expected: ERROR, `module 'tools.cameo_names' has no attribute 'button_users'` / `'slot_weapons'`.

- [ ] **Step 3: Implement `button_users` and `slot_weapons` in `tools/cameo_names.py`**

`button_users`: `CommandSet` buttons as in `_in_used_sets`; an object counts for every first word of its fields
whose key starts with `CommandSet`; names starting with `CINE_` or `Minigame` (any case) are left out.
`slot_weapons`: sets = `weapon_sets` without any set whose conditions meet `VETERANCY`; a set's slot weapon is
`weapons.get(slot)` or else `ordered.get(slot)`. Start = the slot of `now_set` if it has one, else the first such set
(in file order) that has it. Full = among sets whose conditions minus `UPGRADE_FLAGS` equal the start set's and that
have the slot, the one with the highest `(number of UPGRADE_FLAGS, "CRATEUPGRADE_TWO" in conditions)`; first in file
order on a tie.

- [ ] **Step 4: Run to verify they pass**

Run: the Step 2 command. Expected: OK (2 tests). Check the CRLF count of `tools/cameo_names.py`.

---

### Task 2: The weapon line

**Files:**
- Modify: `tools/cameo_names.py` (after Task 1's block)
- Test: `tests/test_cameo_names.py` (`WEAPON_BUTTONS_INI`, `WeaponButtonTests`)

**Interfaces:**
- Consumes: Task 1's `slot_weapons`, `WEAPON_COMMANDS`.
- Produces: `ARROW = " \xbb "`; `arrow(a, b) -> str | None`;
  `WeaponLine = collections.namedtuple("WeaponLine", "kind label range shot per_second")` (kind `"attack"` or
  `"range"`; label `"Ground"`, `"Air"`, `"Ground + Air"` or None; range an int or None; shot and per_second strings
  or None); `weapon_info(chaos, weapon: str, aims: bool) -> WeaponLine | None`;
  `weapon_lines(chaos, d: dict, users: list[str]) -> list[str]` (`d` = the button's fields).

- [ ] **Step 1: Write the failing tests**

Fixture weapons (in `WEAPON_BUTTONS_INI`), each with `AttackRange` and `PrimaryDamage` as given, `DelayBetweenShots =
1000` for the attacks (so per second = damage), `DamageType` EXPLOSION unless said: `EmpRocket` 350 / 35 (write
`AttackRange = 350.0 ; far` to pin a comment); `EmpRocketUp` 350 / 53; `Minigun` 225 / 10 and `MinigunUp` 300 / 13;
`Tw1` and `Tw2` 500 / 150 with `AntiAirborneVehicle = Yes`, `Tw2` with `DelayBetweenShots = 2000`; `Plasma` 500 / 200
and `FuelAir` 500 / 150 with `DelayBetweenShots = 3000`; `Flame` 175 / 12 and `FlameAir` 175 / 12 with `AntiGround
= No`, `AntiAirborneVehicle = Yes`; `FlashBang` 175 / 35 `SURRENDER` with `ProjectileObject = FlashShell`;
`HoldDummy` 250 / 200 `ARMOR_PIERCING` with every `Anti...` field No; `SupportDummy` 210 / 0.001 `STATUS`,
`AntiAirborneVehicle = Yes`, `ProjectileObject = DummyShell`; `MineGun` 360 / 0.0 with `ProjectileObject =
MineShell`; `Suicide` 1 / 999999; `Launch` 1000000 / 0 `DEPLOY` with `FireOCL = OCL_Planes`; `Blade` 0 / 400 with
`DelayBetweenShots = 2000`; `Big1` 1225 / 1500 and `Big2` 1300 / 2200, both `AntiAirborneVehicle = Yes`. Objects
`MineShell` (`Behavior = CreateObjectDie ModuleTag_Mines ... End`), `FlashShell` and `DummyShell` (only `Behavior =
DestroyDie ModuleTag_Die ... End`). Objects `Gun_<weapon>` with one plain WeaponSet `PRIMARY <weapon>` and, where a
test needs an upgrade, a `PLAYER_UPGRADE` set with the upgraded weapon (`Gun_Emp`: EmpRocket → EmpRocketUp,
`Gun_Minigun`, `Gun_Plasma`: Plasma → FuelAir, `Gun_Flame`: Flame → FlameAir, `Gun_Big`: Big1 → Big2).

```python
    def line(self, users, command="SWITCH_WEAPON", options="", slot="PRIMARY"):
        d = {"Command": command, "WeaponSlot": slot, "Options": options}
        return cn.weapon_lines(self.chaos, d, users)

    def test_arrow(self):
        self.assertEqual([cn.arrow(35, 53), cn.arrow(350, 350), cn.arrow(None, 5), cn.arrow(5, None),
                          cn.arrow(None, None)], ["35 \xbb 53", "350", None, "5", None])

    def test_weapon_lines_attack(self):
        self.assertEqual(self.line(["Gun_Emp"]), ["Ground: Range 350 \xb7 Dmg 35 \xbb 53 [35 \xbb 53/s]"])
        self.assertEqual(self.line(["Gun_Minigun"]), ["Ground: Range 225 \xbb 300 \xb7 Dmg 10 \xbb 13 [10 \xbb 13/s]"])
        self.assertEqual(self.line(["Gun_Blade"]), ["Ground: Dmg 400 [200/s]"])        # Range rounds to 0: left out

    def test_weapon_lines_upgrades(self):
        self.assertEqual(self.line(["Gun_Plasma"]), ["Ground: Range 500 \xb7 Dmg 200 \xbb 150 [200 \xbb 50/s]"])
        self.assertEqual(self.line(["Gun_Flame"]), ["Ground: Range 175 \xb7 Dmg 12 [12/s]"])   # target changes: start

    def test_weapon_lines_range_only(self):
        self.assertEqual(self.line(["Gun_FlashBang"]), ["Range 175"])                     # SWITCH_WEAPON aims
        self.assertEqual(self.line(["Gun_MineGun"], "FIRE_WEAPON", "NEED_TARGET_POS"), ["Range 360"])  # shell lands
        self.assertEqual(self.line(["Gun_MineGun"], "FIRE_WEAPON", "OK_FOR_MULTI_SELECT"), [])     # does not aim
        for w in ("HoldDummy", "SupportDummy", "Suicide", "Launch"):     # cannot aim / does nothing / suicide / anywhere
            self.assertEqual(self.line(["Gun_" + w], "FIRE_WEAPON", "NEED_TARGET_ENEMY_OBJECT"), [], w)

    def test_weapon_lines_agree(self):
        self.assertEqual(self.line(["Gun_Tw1", "Gun_Tw2"]), ["Ground + Air: Range 500 \xb7 Dmg 150"])  # /s differs
        self.assertEqual(self.line(["Gun_Emp", "Gun_FlashBang"]), [])                    # kinds differ
        self.assertEqual(self.line(["Gun_Emp", "Gun_HoldDummy"]), [])                    # one unit gets no line
        self.assertEqual(self.line(["Gun_Emp", "Mrls"], slot="TERTIARY"), [])            # nobody has the slot
        self.assertEqual(self.line([]), [])

    def test_weapon_lines_long_line(self):
        self.assertEqual(self.line(["Gun_Big"]), ["Ground + Air: Range 1225 \xbb 1300",
                                                 "Dmg 1500 \xbb 2200 [1500 \xbb 2200/s]"])
```

- [ ] **Step 2: Run to verify they fail**

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k WeaponButtonTests`
Expected: the Task 1 tests pass; the new ones ERROR on the missing `arrow` / `weapon_lines`.

- [ ] **Step 3: Implement `arrow`, `weapon_info` and `weapon_lines`**

`arrow(a, b)`: None when `a` is None; `str(a)` when `b` is None or equal; else `f"{a}{ARROW}{b}"`.

`weapon_info(chaos, weapon, aims)`: range = `AttackRange` rounded (`int(x + 0.5)`), None when missing, rounding to 0,
or 100000 and above. Damage = `_primary_damage`. An attack when `hits` gives ground or air and `PLACEHOLDER_DAMAGE <
damage < KILL_DAMAGE`: label from `hits` (both → `"Ground + Air"`), shot and per_second split from `_dmg_text`
(`"35 [30/s]"` → `"35"`, `"30"`; no brackets → per_second None). Else Range only when all hold: `aims`; it can aim (not
every `Anti...` field reads No, `AntiGround` defaulting to Yes and the others to No: `AntiGround`, `AntiAirborneVehicle`,
`AntiAirborneInfantry`, `AntiSmallMissile`, `AntiProjectile`, `AntiBallisticMissile`, `AntiMine`, `AntiParachute`); it
does something (`damage > PLACEHOLDER_DAMAGE`, or `_creates_objects`, or the first word of its `ProjectileObject` has a
`CreateObjectDie` or `FireWeaponWhenDeadBehavior` module); `damage < KILL_DAMAGE`; range not None. Else None.

`weapon_lines(chaos, d, users)`: slot = `d["WeaponSlot"]` upper-case, `"PRIMARY"` when missing; aims = `SWITCH_WEAPON`
or any `NEED_TARGET...` word in `Options`. Per unit with a start weapon (`slot_weapons`): start info; [] at once when it
is None. Full info replaces itself with the start's when it is None or its kind or label differs. The unit's fields:
kind, label, then `arrow` of range, shot and per_second. Across units each field is kept only where all agree; []
when no unit, when the kinds differ, or when neither range nor shot is left. The line: `"<label>: "` (when a label) +
`DOT`-joined `Range <range>` and `Dmg <shot>` + `" [<per_second>/s]"` (when one). Over `TIP_LINE_MAX` with a Dmg part:
two lines, as `numbers_lines` does.

- [ ] **Step 4: Run to verify they pass**

Run: the Step 2 command. Expected: OK (8 tests). Check the CRLF count.

---

### Task 3: Into the tooltips, pinned on Chaos v49

**Files:**
- Modify: `tools/cameo_names.py` (`button_lines` ~1250, `tooltip_texts` ~1349, `TIP_PREFIX` comment)
- Test: `tests/test_cameo_names.py` (`TooltipTextTests`, `ChaosUnitTests`, `CameoBuildTests`)

**Interfaces:**
- Consumes: Task 1 `button_users`, Task 2 `weapon_lines`.
- Produces: `button_lines(chaos, d, users=()) -> list[str]` (weapon commands → `weapon_lines(chaos, d, list(users))`);
  `tooltip_texts` unchanged in signature.

- [ ] **Step 1: Write the failing tests**

```python
    # TooltipTextTests; the three buttons are in Task 1's fixture (SetA, carried by Mrls)
    def test_weapon_button_texts(self):
        chaos = _fake_units(WEAPON_BUTTONS_INI)
        entries = [cn.Entry(b, "N", "", "Pic", {}, "") for b in ("Cmd_Emp", "Cmd_EmpNada", "Cmd_EmpBare")]
        line = "Ground: Range 350 \xb7 Dmg 35 \xbb 53 [35 \xbb 53/s]"
        self.assertEqual(cn.tooltip_texts(chaos, entries, {"controlbar:tipemp": "Rockets.", "nada": ""}), {
            "Cmd_Emp": ("CCN_TIP:Cmd_Emp", "Rockets.\\n" + line),
            "Cmd_EmpNada": ("CCN_TIP:Cmd_EmpNada", line),           # empty Chaos text: no blank first line
            "Cmd_EmpBare": ("CCN_TIP:Cmd_EmpBare", line)})
```

`ChaosUnitTests.test_weapon_lines_on_chaos` (real Chaos; `users = cn.button_users(self.chaos)`; for each button
`cn.weapon_lines(self.chaos, fields, users[button])`), the spec's pins:
`command_americamrlsemprockets` `["Ground: Range 350 · Dmg 35 » 53 [30 » 45/s]"]`;
`airf_command_americaswitchtomachinegun` `["Ground: Range 225 » 300 · Dmg 10 » 13 [150 » 195/s]"]`;
`chem_command_glaanthraxbetawarhead` `["Ground: Range 450 · Dmg 125 » 200 [22 » 36/s]"]`;
`command_americaplasmatomahawkgroundattack` `["Ground + Air: Range 500 · Dmg 200 » 150 [24 » 9/s]"]`;
`command_americatomahawkgroundattack` `["Ground + Air: Range 500 · Dmg 150"]`;
`command_americarangerswitchtoflagbanggrenades` `["Range 175"]`; `command_chinasiegesoldierflareattack`
`["Range 360"]`; `command_glainfantryjarmenkellsnipevehicleattack` `["Range 300 » 400"]`;
`command_battledozerbuildingweapon` `["Ground: Dmg 400 [200/s]"]`; and `[]` for `command_mbtheshells`,
`command_setecmtanktoholdfiremode`, `command_cameleoncamoflauge`, `command_bombtruckdetonatenow`,
`command_chinatankecmdisablevehicle`, `command_genericgroundattack`, `command_aircraftcarrierfire`.

`CameoBuildTests`:
- `test_tooltip_numbers_are_the_buttons_own`: add `("Command_AmericaMRLSEmpRockets", "Ground: Range 350 · Dmg 35 »
  53 [30 » 45/s]")` and `("Command_AmericaRangerSwitchToFlagBangGrenades", "Range 175")` to the `tip(button, 1)`
  loop (exact button names from Chaos's file).
- `test_tip_labels_new_and_one_per_button`: `744 + 409 + 143 + 1 + 133` (+ 133 weapon buttons, comment).
- `test_buttons_file_only_images_and_tooltips_changed`: two added `DescriptLabel` lines (Summon the Balrog and the
  Battle Dozer's building-weapon switch), each deleted before the line-by-line comparison.
- `test_marks_kept_entries_only_appended`: a button whose Chaos text is missing or empty gets its lines alone.
- `test_no_tip_line_too_long`: the regex also matches `Range \d`.

- [ ] **Step 2: Run to verify they fail**

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k test_weapon_button_texts -k test_weapon_lines_on_chaos -k CameoBuildTests`
Expected: `test_weapon_button_texts` fails (no weapon entries); `test_weapon_lines_on_chaos` passes already (Task 2
code: it pins the real data, read its output); the count test fails `1297 != 1430`.

- [ ] **Step 3: Wire it in**

`button_lines` takes `users` and sends `WEAPON_COMMANDS` to `weapon_lines`. `tooltip_texts` computes
`button_users(chaos)` once and passes each entry's units; a marked text that is empty or only spaces counts as no
text (lines alone). Docstrings and the `TIP_PREFIX` comment name weapon buttons. `build_files` needs no change (its
`add_field` step already covers any tipped button without a `DescriptLabel`).

- [ ] **Step 4: Run to verify they pass**

Run: the Step 2 command, then the whole file `-p test_cameo_names.py`. Expected: OK. If 133 is off, list the weapon
buttons the build tipped and compare with the spec's groups (scratch `weapon_proto.py`) before changing the pin.

---

### Task 4: Docs, rebuild, record

**Files:**
- Modify: `docs/cameo-names-install.md`, `README.md`, the spec (new "As built" section), `build_cameo_names.py`
  (docstring / print wording only)

- [ ] **Step 1: Back up and rebuild**

Copy the three installed looks (`dist\!!ChaosCameoNames*.gib`, = the installed `ed341d1` build) to
`dist\backup\*.2026-12-03-before-weapons.gib`. Run `python -I build_cameo_names.py`, then `--style classic` and
`--style tactical`. Expected: `1430 tooltips with numbers or times`. Record sizes and sha256 (first 8).

- [ ] **Step 2: Docs**

Install doc: new section "## Weapon buttons in tooltips (2026-12-03)" (the two sample lines, the arrow, Range only,
shared buttons, what is left as is, `»` is Latin-1), the "How:" counts (1430: 745 build, 409 power, 143 upgrade, 133
weapon), check 35 (Lockdown MRLS EMP `Ground: Range 350 · Dmg 35 » 53 [30 » 45/s]`; Ranger Flash-Bang `Range 175`;
Scourge Anthrax Beta `Dmg 125 » 200`; MBT HE Shells unchanged; `»` shows, not a box; no line wrapped), Results
bullet (user quotes, counts, tests, sizes, hashes, backups, not installed). README Cameo Names row: weapon buttons.
Spec "As built": real counts and anything found while building.

- [ ] **Step 3: Full suite**

Run: `python -I -m unittest discover -s tests -t .`. Expected: OK, 427 + new tests.
