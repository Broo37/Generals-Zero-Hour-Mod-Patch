# A Heavy Weapons Plant for every general: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 11 more generals get their own Heavy Weapons Plant (a renamed copy of their vehicle factory) that builds
their side's Crazy Mod units. Everything lives in the existing Heavy Weapons Plant add-on.

**Architecture:** `tools/heavy_weapons_plant.py` gets two tables:
- `PLANTS`: one row per general, Kwai first.
- `CRAZY_UNITS`: one row per Crazy unit.

Every list, button, label and picture is generated from those tables. `tools/crazy_mod.py` gets general block
fixes: a fix hook in the walk, SpecialPower blocks, sound and upgrade clean-ups, the built-in Doughball Wheels,
picture fields. The unit fixes become data instead of Kwai-only constants. Kwai's plant file stays byte-identical.
His Lead Beam changes only its 2 requirement lines.

**Tech Stack:** Python 3 (stdlib + Pillow), unittest against the real installed Chaos v49 and the Crazy Mod
archives in `sources\crazy-mod\`. Codex (via the `codex:codex-rescue` agent) draws the two pictures.

**Spec:** `docs/superpowers/specs/2026-12-18-heavy-weapons-plant-every-general-design.md` (approved 2026-12-19).

## Global Constraints

- **Never commit anything from Crazy Mod:** `sources\crazy-mod\` and `dist\` are git-ignored. Tests may name Crazy
  objects and labels but must not paste Crazy tooltip text.
- The repo is public: commit with the repo-local noreply identity and the attribution lines from the system prompt.
  No personal info.
- Work in the worktree `.claude\worktrees\hwp-every-general`, branch `hwp-every-general`. Never a folder next to
  the project.
- Search with `rg` or the Grep tool only, never grep. Shell = the PowerShell tool.
- Tests: `python -I -m unittest discover -s tests -t . -p <file>`. Full suite in the background, output to a file
  (about 13 min).
- Only slots **1-14** of a CommandSet show on screen (Chaos `ControlBar.wnd` has `ButtonCommand01`-`14`). Plant
  buttons go in 1-14 only, and units on a plant panel in 1-12.
- Plants: `$2000`, `30.0` s, `MaxSimultaneousOfType = 1`, DisplayName `OBJECT:PRIVHeavyWeaponsPlant` = "Heavy Weapons
  Plant". Requirements: Strategy Center / Propaganda Center / Palace of that general (Kwai keeps Industrial Plant).
- Units keep Crazy's numbers, except:
  - Kwai's two tanks keep range and vision 290.
  - No unit has a build limit or `KindOf HERO`.
  - The "Build Limit: 1" tooltip line is dropped.
- Builds stop (`PlantMismatch` / `CrazyMismatch`, nothing written) when Chaos or Crazy is not as expected. They
  never silently skip.
- Upgrade blocks can't be shipped: `TheUpgradeCenter` is created after `TheThingFactory`. Every upgrade name a
  copied block uses must exist in Chaos. SpecialPower blocks may ride in the Object file: the store is created
  before `TheThingFactory`.
- Picture cells: 120 x 96 at the top left of a 128 x 128 24-bit TGA; masters 600 x 480 PNG in `tools\pictures\`.
- Install = plant + Cameo Names (all 3 looks) + Tooltip Marks together. Vanguard: swap `V015`/`V016`/`V017` in
  place, then run the load check. If the user cancels the UAC prompt, don't retry; wait for "install bro".

## Review Focus

1. **A plant button the player can't see**: slot 15-18, or a map.ini that replaces a dozer list. The test is
   `test_only_visible_slots` (Task 2). The mission maps whose map.ini gives the dozers their own lists are listed
   in the install doc (Task 9). None of the user's play-as campaign copies does this (rg over both Maps, 2026-12-19).
2. **A unit greyed forever** because its requirement is a building its general can't build (the 2026-12-18
   Lead Beam bug). The test is `test_requirements_buildable_by_each_general` (Task 4).
3. **A copied block that names an upgrade Chaos lacks**, which crashes when the module is first checked
   (`Module.cpp` throws `INI_INVALID_DATA`). The test is `test_every_upgrade_name_exists` (Task 4).
4. **A button list naming a button some installed look lacks**, so the game won't start. Tests:
   `test_every_set_button_exists_the_retail_way` (all plants, Task 2), and the Cameo Names check over every look
   (Task 6).
5. **A hotkey clash** on a dozer page or a plant panel. Tests: `test_hotkeys_every_dozer_page` (Task 2) and
   `test_hotkeys_every_plant_panel` (Task 5).

---

### Task 1: USA and GLA plant pictures: Codex drafts for the user to pick

The user picks before Task 7 wires them in; Tasks 2-6 don't wait.

**Files:**
- Create (git-ignored): `dist\hwp-picture\usa_{A,B,C}.png`, `dist\hwp-picture\gla_{A,B,C}.png`,
  `dist\hwp-picture\codex-prompts-usa-gla.md`
- Create: `previews\hwp-plant-pictures-usa-gla.png` (all 6 drafts side by side, each cut to 120 x 96 and also shown
  at 2x, labelled `USA A` ... `GLA C`)

- [ ] **Step 1: Write the 6 prompts** into `codex-prompts-usa-gla.md`.
  - Reuse the shared first paragraph of `dist\hwp-picture\codex-prompts.md` (isometric 35°, sunny, olive grass,
    baked low-poly look, the subject reads at 60 x 48, 5:4, no text / logos / people). Change only its building
    sentence.
  - USA: "an American military vehicle plant: tan-and-grey concrete with dark-blue trim, flat roofs, a large roller
    door". Three different compositions (like A/B/C), each with one oversized heavy tank or gun barrel as the
    secondary focal point.
  - GLA: "a GLA desert arms workshop: sand-coloured patched walls, rusty corrugated metal roofs, scrap and tarps".
    Three compositions, each with a heavy armed truck or cannon as the focal point.
- [ ] **Step 2: Generate.** Dispatch `codex:codex-rescue` with the prompts. It uses Codex's built-in image
  generation, writes the 6 PNGs into `dist\hwp-picture\`, and must create no git worktree (rule: only under
  `.claude\worktrees\`). Expected: 6 files, each about 5:4.
- [ ] **Step 3: Write the preview sheet** with a scratch script (Pillow): the cell = a centre crop to 5:4 resized to
  120 x 96 with LANCZOS, as `heavy_weapons_plant.plant_picture` does.
- [ ] **Step 4: Show the user** the sheet (`previews\hwp-plant-pictures-usa-gla.png`). Ask: "which USA (A/B/C) and
  which GLA (A/B/C)?" Go on with Task 2 without waiting.
- [ ] **Step 5: Commit** only the preview PNG (no Crazy content in it).

```powershell
git add previews/hwp-plant-pictures-usa-gla.png
git commit -m "Heavy Weapons Plant every general: USA/GLA plant picture drafts for the user's pick"
```

### Task 2: One plant per general (the plants, no new units yet)

**Files:**
- Modify: `tools/heavy_weapons_plant.py` (tables + plant functions; the module constants stay as Kwai aliases)
- Modify: `tests/test_heavy_weapons_plant.py` (update the tests listed in step 5)
- Create: `tests/test_hwp_every_general.py`

**Interfaces:**
- Produces:
  - `Plant = namedtuple("Plant", "key prefix side object button factory factory_ini dozer_set slot replaces requires label tip picture units")`
    and `PLANTS: tuple[Plant, ...]` (rows below, Kwai first). `KWAI = PLANTS[0]`.
  - `plant_ini(plant) -> str`: Kwai → `PLANT_INI`, others → `f"Data\\INI\\Object\\PRIVHeavyWeaponsPlant_{key}.ini"`.
  - `twin_set(plant, factory_set: str) -> str`: `f"PRIV_{key}_HeavyWeaponsPlant" + suffix`, where suffix is
    the part after `WarFactory` / `ArmsDealer` (so Kwai's are `PRIV_Tank_HeavyWeaponsPlantCommandSet[Upgrade]`, as
    today). `PlantMismatch` if neither word is in it.
  - `factory_button(chaos, plant) -> str`: the one Chaos `DOZER_CONSTRUCT` button whose Object is `plant.factory`.
  - `dozer_slot(text, plant=KWAI) -> str` and `plant_object(text, plant=KWAI) -> str`: generalized. Kwai's output
    is unchanged.
  - `plant_sets(chaos)`, `command_set_ini(chaos, crazy=None)`, `command_buttons(chaos)`, `labels(strings, crazy=None)`,
    `mapped_images(chaos, crazy=None)`, `build_files(chaos, crazy=None)`: these cover every plant.

**The 12 rows.** In every row: `object = f"PRIV_{key}_HeavyWeaponsPlant"` and
`button = f"PRIV_{key}_Command_ConstructHeavyWeaponsPlant"`, except Kwai's, which keeps
`PRIV_Tank_ChinaHeavyWeaponsPlant` / `PRIV_Command_ConstructHeavyWeaponsPlant`. Label V =
`CONTROLBAR:PRIVConstructHeavyWeaponsPlant`, label Y = `CONTROLBAR:PRIVConstructHeavyWeaponsPlantY`.

| key | prefix | side | factory (file under `Data\INI\Object\`) | dozer_set | slot | replaces | requires | label | tip | picture |
|---|---|---|---|---|---|---|---|---|---|---|
| Tank | `Tank_` | China | `Tank_ChinaWarFactory` (China\Tank\Buildings\WarFactory.ini) | `Tank_ChinaDozerCommandSet` | 12 | – | `Tank_ChinaIndustrialPlant` | V | Kwai | Plant |
| USA | `` | USA | `AmericaWarFactory` (USA\Vanilla\Buildings\WarFactory.ini) | `AmericaDozerCommandSet` | 12 | – | `AmericaStrategyCenter` | V | Power | PlantUSA |
| AirF | `AirF_` | USA | `AirF_AmericaWarFactory` (USA\AirForce\Buildings\WarFactory.ini) | `AirF_AmericaDozerCommandSet` | 12 | – | `AirF_AmericaStrategyCenter` | V | Power | PlantUSA |
| SupW | `SupW_` | USA | `SupW_AmericaWarFactory` (USA\SuperWeapon\Buildings\WarFactory.ini) | `SupW_AmericaDozerCommandSet` | 12 | – | `SupW_AmericaStrategyCenter` | V | Power | PlantUSA |
| Lazr | `Lazr_` | USA | `Lazr_AmericaWarFactory` (USA\Laser\Buildings\WarFactory.ini) | `Lazr_AmericaDozerCommandSet` | 12 | – | `Lazr_AmericaStrategyCenter` | V | Power | PlantUSA |
| Armor | `Armor_` | USA | `Armor_AmericaWarFactory` (USA\Armor\Buildings\WarFactory.ini) | `Armor_AmericaDozerCommandSet` | 12 | – | `Armor_AmericaStrategyCenter` | V | Power | PlantUSA |
| China | `` | China | `ChinaWarFactory` (China\Vanilla\Buildings\WarFactory.ini) | `ChinaDozerCommandSet_Down` | 12 | – | `ChinaPropagandaCenter` | V | Power | Plant |
| Infa | `Infa_` | China | `Infa_ChinaWarFactory` (China\Infantry\Buildings\WarFactory.ini) | `Infa_ChinaDozerCommandSet` | 12 | – | `Infa_ChinaPropagandaCenter` | V | Power | Plant |
| Nuke | `Nuke_` | China | `Nuke_ChinaWarFactory` (China\Nuke\Buildings\WarFactory.ini) | `Nuke_ChinaDozerCommandSet_Down` | 11 | `Nuke_Command_ConstructChinaCommandCenter` | `Nuke_ChinaPropagandaCenter` | V | Power | Plant |
| GLA | `` | GLA | `GLAArmsDealer` (GLA\Vanilla\Buildings\ArmsDealer.ini) | `GLAWorkerCommandSet` | 11 | – | `GLAPalace` | Y | NoPower | PlantGLA |
| Demo | `Demo_` | GLA | `Demo_GLAArmsDealer` (GLA\Demo\Buildings\ArmsDealer.ini) | `Demo_GLAWorkerCommandSet` | 11 | – | `Demo_GLAPalace` | Y | NoPower | PlantGLA |
| Slth | `Slth_` | GLA | `Slth_GLAArmsDealer` (GLA\Stealth\Buildings\ArmsDealer.ini) | `Slth_GLAWorkerCommandSet` | 10 | – | `Slth_GLAPalace` | Y | NoPower | PlantGLA |

- **Tips:** Kwai = `CONTROLBAR:PRIVTooltipHeavyWeaponsPlant` (unchanged text). Power =
  `CONTROLBAR:PRIVTooltipHeavyWeaponsPlantPower` = `"Builds heavy weapons. \\n \\n Power Required: 1"`. NoPower =
  `CONTROLBAR:PRIVTooltipHeavyWeaponsPlantNoPower` = `"Builds heavy weapons."`.
- **Labels:** Y = `"Heav&y Weapons Plant"`; V keeps `"Hea&vy Weapons Plant"`.
- **Pictures (button, portrait):** Plant = (`PRIVHWP_Plant`, `PRIVHWP_Plant_L`), PlantUSA = (`PRIVHWP_PlantUSA`,
  `PRIVHWP_PlantUSA_L`), PlantGLA = (`PRIVHWP_PlantGLA`, `PRIVHWP_PlantGLA_L`). Until Task 7, PlantUSA / PlantGLA
  are copies of Chaos's `SACWeaponsfact`/`_L` and `SUArmsDealer`/`_L` MappedImage fields.
- **Units in this task:** Kwai `("V4", "LeadBeam", "Gattlinglord")` (unchanged); every other plant `()` until
  Task 4. The V4 row gains a `key` field ("V4") in place of `slot`; a unit's slot = its 1-based index in
  `plant.units`.

Rules the code enforces:
- **`dozer_slot`:** the slot must be ≤ 14. With `replaces`, the slot must hold exactly that button, which is then
  replaced. The build also checks that the button is still in `dozer_set` minus `_Down`. Without `replaces`, the
  slot must be empty.
- **`plant_object`:** keeps Kwai's line edits, but reads the old values from the text. Each field must occur
  exactly once, except `CommandSet` / `CommandSetAlt`: every such line, top level or inside a `CommandSetUpgrade`
  module, turns into its `twin_set`. The one Prerequisites `Object` line becomes `requires`.
- **Twin lists:** every distinct list the factory names (`CommandSet` and `CommandSetAlt` lines) gets a twin. The
  twin holds the plant's units plus slot 14 of Chaos's list, which must be `Command_Sell` or `Command_SellGLA`.
  China plants also keep slot 13, whose button name must contain `Mines`. Other slot-13 buttons are not kept,
  including plain USA's page buttons (`Command_ChinaButtonCommandSetOneDown` / `OneUp`). So the
  `PRIV_USA_..._Down` twin is never reached, but it exists, so the copied `CommandSetUpgrade` module names a real
  list.
- **Hotkeys:** the spec says V is taken on the Laser and Armor dozer pages, but those V's are in slots 15-18,
  which don't show. Counting only slots 1-14 (recon 2026-12-19), V is taken only on the 3 GLA worker pages. So
  Laser and Armor keep V, and only GLA / Demo / Slth get Y. The test below confirms it on Chaos's real lists.

- [ ] **Step 1: Write the failing tests** in `tests/test_hwp_every_general.py`, class `EveryPlantTests`
  (setUpClass builds `hwp.build_files(chaos)` once; skip unless Chaos and Crazy are present):
  - `test_rows`: `{p.key: (p.factory, p.dozer_set, p.slot, p.replaces, p.requires) for p in hwp.PLANTS}` equals
    the table above, and the key order is `Tank, USA, AirF, SupW, Lazr, Armor, China, Infa, Nuke, GLA, Demo, Slth`.
  - `test_dozer_slots`: for each plant, our parsed `dozer_set` == Chaos's + `{slot: p.button}`. For Nuke, Chaos's
    slot 11 was `Nuke_Command_ConstructChinaCommandCenter` and `Nuke_ChinaDozerCommandSet` still holds it.
  - `test_only_visible_slots`: every `p.slot <= 14`. `hwp.dozer_slot(text, p._replace(slot=15))` raises
    `PlantMismatch`.
  - `test_command_set_diff`: ndiff of Chaos's CommandSet.ini against ours (before our comment) shows exactly 11 `+`
    lines and 1 `-`/`+` pair (Nuke's slot 11).
  - `test_plant_objects`: for each plant, the text of `plant_ini(p)` minus the comment line, compared with Chaos's
    factory file. Changed: header, DisplayName → `OBJECT:PRIVHeavyWeaponsPlant`, BuildTime → `30.0`, the
    prerequisite → `requires`, every CommandSet → its twin, the 2 pictures. Added: `MaxSimultaneousOfType = 1`.
    BuildCost → `2000` (GLA: from `2500`). Nothing else changes.
  - `test_twin_sets`: kept slots per twin:
    - USA, AirF, SupW, Lazr, Armor: `{14: "Command_Sell"}`. The plain USA twins are
      `PRIV_USA_HeavyWeaponsPlantCommandSet` and `PRIV_USA_HeavyWeaponsPlantCommandSet_Down`.
    - GLA, Demo, Slth: `{14: "Command_SellGLA"}`.
    - China, Infa, Nuke normal lists: `{13: "Command_UpgradeChinaMines", 14: "Command_Sell"}`.
    - Upgraded lists: China / Infa `{13: "Command_UpgradeEMPMines", ...}`, Nuke `{13: "Command_UpgradeNeutronMines", ...}`.
    - Plain China has 4 twins: `PRIV_China_HeavyWeaponsPlantCommandSet`, `...CommandSetUpgrade`,
      `...CommandSet_BMProduction` (`{13: "Command_UpgradeChinaMines", 14: "Command_Sell"}`) and
      `...CommandSetUpgrade_BMProduction` (from a `CommandSetAlt` line; `{13: "Command_UpgradeEMPMines", 14: "Command_Sell"}`).
  - `test_plant_buttons`: each dozer button == `factory_button(chaos, p)`'s fields, with Object / TextLabel /
    DescriptLabel / ButtonImage set to ours.
  - `test_hotkeys_every_dozer_page`: on each `dozer_set`, slots 1-14, the hotkeys are distinct. The plant's
    hotkey is `v`, or `y` for GLA / Demo / Slth. Our two hotkeys aren't plain keys in Chaos's CommandMap (reuse
    `_hotkey` and the plain-key set from `test_heavy_weapons_plant.py`).
  - `test_plant_labels`: the 6 texts exactly as above.
  - `test_tip_power_matches_factory`: a tip with "Power Required: 1" exactly where the factory's
    `EnergyProduction` is `-1`; the GLA factories have `0`.
  - `test_names_unique`: no new Object / CommandSet / CommandButton / MappedImage / label / file path is in Chaos,
    and each occurs once in our files.
- [ ] **Step 2: Run them and watch them fail.**
  `python -I -m unittest discover -s tests -t . -p test_hwp_every_general.py`. Expected: errors on `hwp.PLANTS`.
- [ ] **Step 3: Implement the table and the functions above** in `tools/heavy_weapons_plant.py`.
  - Keep the old names as Kwai aliases: `PLANT = KWAI.object`, `PLANT_SET = twin_set(KWAI, "Tank_ChinaWarFactoryCommandSet")`,
    `PLANT_BUTTON`, `CHAOS_DOZER_SET`, `REQUIRES`, `DOZER_SLOT`, and so on.
  - `FACTORY_SETS` and `FACTORY_BUTTON` become derived (`twin_sets(chaos, plant)`, `factory_button`).
- [ ] **Step 4: Run** `test_hwp_every_general.py`. Expected: PASS.
- [ ] **Step 5: Update the Kwai-era tests** in `tests/test_heavy_weapons_plant.py` to the wider output, without
  touching Kwai's own assertions:
  - `test_paths`: plus 11 plant INI files.
  - `test_command_set_diff`: Kwai's line is one of the 12 changes.
  - `test_command_button_file_is_chaos_plus_buttons`: plus 11 plant buttons.
  - `test_other_sets_unchanged`: 12 dozer lists changed, plus all twins.
  - `test_labels`: plus 3 new labels.
  - `test_main_lists_each_file`.
- [ ] **Step 6: Run both files.**
  `python -I -m unittest discover -s tests -t . -p "test_h*.py"`. Expected: PASS.
- [ ] **Step 7: Check against the baseline.** Copy the current main build `dist\!!ChaosHeavyWeaponsPlant.gib` to
  `dist\backup\2026-12-19-hwp-baseline\` first. Then compare entry by entry:
  - `PRIVHeavyWeaponsPlant.ini`, `PRIVCrazyTanks.ini` and the Kwai picture files must be byte-equal.
  - CommandSet.ini / CommandButton.ini may differ only by the new lines.
- [ ] **Step 8: Commit.**
  `git commit -m "Heavy Weapons Plant every general: 11 more plants (no new units yet), Kwai's unchanged"`

### Task 3: Crazy block fixes for every unit (`tools/crazy_mod.py`)

**Files:**
- Modify: `tools/crazy_mod.py`
- Modify: `tests/test_crazy_mod.py` (new classes; the existing ones keep passing)

**Interfaces:**
- Produces:
  - `ORDER` gains `"specialpower"` before `"object"`. `_value_kind("SpecialPowerTemplate") == "specialpower"`.
  - `closure(crazy, chaos, roots=ROOTS, fix=None, powers=()) -> list[Block]`.
    - `fix(block) -> block` is applied to every visited block (after the drop rules) before its tokens are read.
    - `powers` are SpecialPower names added as roots.
  - `DROP_VALUES = ("NoSound", "MajorNukerVoiceFear")`: a line whose field `_value_kind` calls audio and whose
    whole value is one of these is commented out. It uses the same prefix as `DROP_LINES` today:
    `"; (Crazy super tanks: dropped, defined nowhere) "`.
  - `OCL_SWAPS = (("AmericaVehicleFanTruck", "OCL_AmericanPOWTruckDeathEffect", "OCL_AmericaSupplyTruckDeathEffect"),)`,
    applied in the drop pass.
  - `swap_prerequisites(block, mapping: dict[str, str]) -> Block`:
    - On each `Object =` line inside `Prerequisites`, every name becomes `mapping[name.lower()]` (the result split
      and de-duplicated in order). An unchanged value leaves the line byte-equal.
    - Each `Science =` line is commented with `"; (Heavy Weapons Plant: no promotion needed) "`.
    - `CrazyMismatch` when an old name isn't in the mapping.
  - `drop_unknown_upgrades(block, known: set[str]) -> Block`:
    - Removes a `Behavior` module (from its header to its first `End` line, which may carry trailing text such as
      `End Upgrade_AmericaHallfireDrone`) whose `TriggeredBy` names only unknown upgrades.
    - Removes unknown names from `ConflictsWith` (drops the line if it ends up empty).
    - Drops `UpgradeCameoN` lines naming an unknown upgrade.
    - A block with no unknown name comes back byte-equal.
  - `doughball_built_in(block) -> Block` (only `Cook_GLAVehicleBattleBus`; `CrazyMismatch` on anything else):
    - `SET_NORMAL CookieCrawlerLocomotor` → `CookieCrawlerLocomotorPlus25`.
    - The `SET_NORMAL_UPGRADED` line goes.
    - In the first Draw module, `UVBttlBusCK` / `UVBttlBusCK_D` / `UVBttlBusCK_D1` → `UVBttlBusCKU` /
      `UVBttlBusCKU_D` / `UVBttlBusCKU_D1` (each old name checked).
    - The `LocomotorSetUpgrade` and `ModelConditionUpgrade` modules that name `Cook_Upgrade_GLADoughballWheels` go.
  - `set_pictures(block, picture, portrait) -> Block`: the one `ButtonImage` and the one `SelectPortrait` line
    get the new values. `CrazyMismatch` unless each occurs exactly once.
  - `unlimit(blocks, objects=ROOTS)` and `unhero(blocks, objects=ROOTS)`: the same rules as today, for the given
    objects.
  - `ALLOWED_MISSING = ("texture.tga",)`: `assets()` doesn't stop for these names (Crazy's C.F.O. model names
    `texture.tga`, which exists nowhere).

- [ ] **Step 1: Write the failing tests** (real archives; skip without them):
  - `ClosureFixTest.test_fix_runs_before_tokens`: `closure(roots=("Cook_GLAInfantryJarmenKell",))` contains
    `Cook_GLAPalace`. With a `fix` that swaps `Cook_GLAPalace` → `GLAPalace` it contains no `Cook_GLA*` object at
    all.
  - `SpecialPowerTest`:
    - The Major Nuker's closure holds `SpecialPower NukeCannonStrike`, ordered before every Object.
    - `powers=("MRLSGroundAttack",)` adds that block.
    - The Object file of both parses (`cn.parse_ini`) with both under `SpecialPower`.
  - `DropValuesTest`: the closures of `Nuke_ChinaInfantryMajorNuker`, `Infa_ChinaVehiclePropagandaTruck`,
    `AmericaTankSuper` and the 3 Cookie vehicles no longer raise. No uncommented code line names `NoSound` in a
    sound field. Lines like `Deploy = NoSound` stay.
  - `OclSwapTest`: the Fan Truck's closure passes, and its `OCL = FINAL ...` line names
    `OCL_AmericaSupplyTruckDeathEffect`.
  - `SwapPrerequisitesTest`:
    - Buzzsaw, with `{"americawarfactory": "AmericaWarFactory AirF_AmericaWarFactory"}`: one Object line has the new
      value and the Science line is commented.
    - An unmapped name raises.
    - The Gattlinglord with an identity mapping is byte-equal.
  - `DropUnknownUpgradesTest` (`known` = Chaos's Upgrade names):
    - On the Battletank, the modules `ModuleTag_09` and `ModuleTag_19` are gone. `ModuleTag_08` stays without a
      `ConflictsWith` line. `UpgradeCameo2` and `UpgradeCameo5` are gone.
    - No code token starting `upgrade_` is outside `known`.
    - The Gattlinglord is byte-equal.
  - `DoughballTest`:
    - On the Crawler: `SET_NORMAL` names `CookieCrawlerLocomotorPlus25`; there is no `SET_NORMAL_UPGRADED`; the
      first Draw module names only `UVBttlBusCKU*` models; no `Cook_Upgrade_GLADoughballWheels` token is left.
    - A non-Crawler block raises.
  - `SetPicturesTest`: the Fan Truck gets `PRIVHWP_FanTruck` / `PRIVHWP_FanTruck_L`; a doubled `ButtonImage` raises.
  - `UnlimitTest.test_objects_param`: `unlimit(blocks, objects=("Nuke_ChinaVehicleGattlingNukeLauncher",))` comments
    its one `MaxSimultaneousOfType = 1`.
  - `AssetsTest.test_allowed_missing`: the C.F.O.'s assets don't raise. A made-up missing name still raises.
- [ ] **Step 2: Run them and watch them fail.**
  `python -I -m unittest discover -s tests -t . -p test_crazy_mod.py`
- [ ] **Step 3: Implement the interfaces above.** Kwai's existing tests (Closure / Toughen / Unlimit / Unhero /
  Assets) must still pass unchanged.
- [ ] **Step 4: Run** `test_crazy_mod.py`. Expected: PASS.
- [ ] **Step 5: Commit.**
  `git commit -m "crazy_mod: fix hook, SpecialPower blocks, sound/upgrade clean-ups, built-in Doughball Wheels"`

### Task 4: The unit table and the Crazy Object file for every unit

**Files:**
- Modify: `tools/heavy_weapons_plant.py`, `tools/crazy_mod.py` (COMMENT text: "Crazy Mod units for the Heavy
  Weapons Plants")
- Test: `tests/test_hwp_every_general.py` (class `CrazyUnitsTests`)

**Interfaces:**
- Consumes: the Task 2 tables and the Task 3 functions.
- Produces:
  - `CrazyUnit = namedtuple("CrazyUnit", "key object button text_label text_from tip_label tip_from picture picture_from limit tip_limit")`,
    and `CRAZY_UNITS` (17 rows below; Kwai's 2 first).
    - `button = f"PRIV_Command_Construct{key}"`.
    - The portrait is derived: `picture + "_L"`, copied from `picture_from + "_L"`, when `picture_from` is set;
      otherwise the portrait is `picture` itself.
  - `plants_of(unit_key) -> list[Plant]` (in `PLANTS` order).
  - `REQUIRE_SWAPS = {"GLAAirfield": "GLAArmsDealer"}`.
  - `unit_requirements(chaos, crazy, unit) -> dict[str, str]`:
    - For each Crazy `Object =` requirement, strip a known general prefix (`AirF_ SupW_ Lazr_ Armor_ Infa_ Nuke_
      Tank_ Spec_ Demo_ Slth_ Chem_ Salv_ Cook_`), apply `REQUIRE_SWAPS`, then join `p.prefix + base` over
      `plants_of(unit.key)` with spaces.
    - Every name must exist in Chaos, or `PlantMismatch`.
  - `crazy_unit_sets(chaos, crazy) -> tuple[list[Block], list[Block]]`:
    - The Crazy-only CommandSets the units' objects name, with every slot naming a `DROP_BUTTONS` button removed
      (`DROP_BUTTONS = ("Cook_Command_UpgradeGLADoughballWheels",)`).
    - The Crazy-only buttons those sets name.
    - `PlantMismatch` if a set names a button that is in neither Chaos nor Crazy.
  - `crazy_blocks(chaos, crazy) -> list[Block]`:
    - The closure over every unit object, with `powers` = the `SpecialPower` values of `crazy_unit_sets`' buttons.
    - Then `fix` = prerequisite swap (unit roots), `drop_unknown_upgrades` (every block), `doughball_built_in`
      (Crawler).
    - Then `toughen` (Kwai's two, as today), `set_pictures` per unit, `unlimit(objects=[u.object for u in
      CRAZY_UNITS if u.limit])`, and `unhero` (Kwai's two).
    - `build_files` writes it with `crazy_mod.object_ini` to `crazy_mod.OBJECT_INI`, plus `assets(...)`.

**The 17 rows** (`text_from` / `tip_from` = the Crazy label whose text we use; "ours" = a text in `OUR_TEXTS`,
Task 5; "=" = same key as the label):

| key | object | text_label (from) | tip_label (from) | picture (from) | limit | tip_limit |
|---|---|---|---|---|---|---|
| LeadBeam | `ChinaTankUberGattling` | `CONTROLBAR:ConstructChinaTankLeadBeam` (=) | `CONTROLBAR:ToolTipChinaBuildLeadBeam` (=) | `LeadBeam` (Crazy) | yes | yes |
| Gattlinglord | `Tank_ChinaTankUberGattling` | `CONTROLBAR:ConstructChinaTankGattlinglord` (=) | `CONTROLBAR:ToolTipChinaBuildGattlinglord` (=) | `PRIVHWP_Gattlinglord` (`SNEmpTank`) | yes | yes |
| Battletank | `AmericaTankSuper` | `CONTROLBAR:ConstructAmericaTankSuper` (=) | `CONTROLBAR:ToolTipUSABuildSuperTank` (=) | `PRIVHWP_Battletank` (`SAPaladin`) | no | yes |
| BuzzsawPaladin | `AmericaTankPaladinBuzzSaw` | `CONTROLBAR:ConstructAmericaTankBuzzsawPaladin` (=) | `CONTROLBAR:ToolTipUSABuildBuzzsawPaladin` (=) | `PRIVHWP_BuzzsawPaladin` (`SAPaladin`) | no | no |
| FanTruck | `AmericaVehicleFanTruck` | `CONTROLBAR:ConstructAmericaFanTruck` (=) | `CONTROLBAR:ToolTipUSABuildFanTruck` (=) | `PRIVHWP_FanTruck` (`SAPowTruck`) | no | no |
| NunchakuTank | `ChinaTankNunchaku` | `CONTROLBAR:PRIVConstructNunchakuTank` (ours) | `CONTROLBAR:PRIVToolTipNunchakuTank` (`CONTROLBAR:ToolTipChinaBuildGattlingTank`) | `PRIVHWP_NunchakuTank` (`SNGatlingTank`) | no | no |
| MRLS | `Infa_ChinaVehicleMRLS` | `CONTROLBAR:PRIVConstructMRLS` (ours) | `CONTROLBAR:ToolTipChinaBuildMRLS` (=) | `SNMLRS` (Crazy) | no | no |
| PropagandaTruck | `Infa_ChinaVehiclePropagandaTruck` | `CONTROLBAR:Infa_ConstructChinaVehiclePropagandaTruck` (=) | `CONTROLBAR:Infa_ToolTipChinaBuildPropagandaTruck` (=) | `NVPOWTruck` (Crazy) | yes | no |
| GattlingNukeCannon | `Nuke_ChinaVehicleGattlingNukeLauncher` | `CONTROLBAR:ConstructChinaVehicleGattlingNukeLauncher` (=) | `CONTROLBAR:ToolTipChinaBuildGattlingNukeLauncher` (=) | `SNGattNuke` (Crazy) | yes | yes |
| MajorNuker | `Nuke_ChinaInfantryMajorNuker` | `CONTROLBAR:ConstructMajorNuker` (=) | `CONTROLBAR:ToolTipChinaBuildMajorNuker` (=) | `MajorNuker` (Crazy) | yes | no |
| Terromahawk | `Demo_GLAJetTerromahawk` | `CONTROLBAR:ConstructGLAInfantryTerromahawk` (=) | `CONTROLBAR:ToolTipGLABuildTerromahawk` (=) | `PRIVHWP_Terromahawk` (`SUTerrorist`) | no | no |
| CombatCycleSquad | `Slth_GLAVehicleBikeSquad` | `CONTROLBAR:ConstructGLAVehicleCombatBikeSquad` (=) | `CONTROLBAR:ToolTipGLABuildBikeSquad` (=) | `SUBikeSquad` (Crazy) | no | no |
| AngryMob | `Slth_GLAInfantryAngryMobNexus` | `CONTROLBAR:ConstructGLAInfantryAngryMob` (Chaos's, same text; not added) | `CONTROLBAR:PRIVToolTipAngryMob` (`CONTROLBAR:ToolTipGLABuildAngryMob`) | `PRIVHWP_AngryMob` (`SUAngryMob`) | no | no |
| CFO | `Cook_GLAVehicleCFO` | `CONTROLBAR:PRIVConstructCFO` (ours) | `CONTROLBAR:PRIVToolTipCFO` (ours) | `CFO` (Crazy) | no | no |
| QuadCookie | `Cook_GLAVehicleQuadCannon` | `CONTROLBAR:ConstructGLAVehicleQuadCookie` (=) | `CONTROLBAR:PRIVToolTipQuadCookie` (`CONTROLBAR:ToolTipGLABuildQuadCannon`) | `PRIVHWP_QuadCookie` (`SUQuadCannon`) | no | no |
| CookieCrawler | `Cook_GLAVehicleBattleBus` | `CONTROLBAR:ConstructGLAVehicleCookieCrawler` (=) | `CONTROLBAR:ToolTipGLABuildCookieCrawler` (=) | `PRIVHWP_CookieCrawler` (`SUbattlebus`) | no | no |
| Jordan | `Cook_GLAInfantryJarmenKell` | `CONTROLBAR:PRIVConstructJordan` (ours) | `CONTROLBAR:PRIVToolTipJordan` (`CONTROLBAR:ToolTipGLABuildJarmenKell`) | `PRIVHWP_Jordan` (`SUJermanKell1`) | no | no |

**`plant.units`:**

| Plant | units |
|---|---|
| Tank | `("V4", "LeadBeam", "Gattlinglord")` |
| USA / AirF / SupW / Lazr / Armor | `("Battletank", "BuzzsawPaladin", "FanTruck")` |
| China | `("LeadBeam", "NunchakuTank")` |
| Infa | `("MRLS", "PropagandaTruck")` |
| Nuke | `("GattlingNukeCannon", "MajorNuker")` |
| GLA | `("CFO", "QuadCookie", "CookieCrawler", "Jordan")` |
| Demo | `("Terromahawk",)` |
| Slth | `("CombatCycleSquad", "AngryMob")` |

- [ ] **Step 1: Write the failing tests** in `CrazyUnitsTests`:
  - `test_units_per_plant`: the dict above.
  - `test_requirements`: `{u.key: [line values of the copied Prerequisites]}` equals:
    - LeadBeam `["Tank_ChinaWarFactory ChinaWarFactory", "Tank_ChinaPropagandaCenter ChinaPropagandaCenter"]`
    - Gattlinglord `["Tank_ChinaWarFactory", "Tank_ChinaPropagandaCenter"]`
    - Battletank, BuzzsawPaladin, FanTruck: each `["AmericaWarFactory AirF_AmericaWarFactory SupW_AmericaWarFactory Lazr_AmericaWarFactory Armor_AmericaWarFactory"]`
    - NunchakuTank `["ChinaWarFactory"]`
    - MRLS `["Infa_ChinaWarFactory"]`; PropagandaTruck `["Infa_ChinaWarFactory", "Infa_ChinaPropagandaCenter"]`
    - GattlingNukeCannon `["Nuke_ChinaWarFactory", "Nuke_ChinaPropagandaCenter"]`; MajorNuker `["Nuke_ChinaBarracks"]`
    - Terromahawk `[]`
    - CombatCycleSquad `["Slth_GLAArmsDealer"]`; AngryMob `["Slth_GLABarracks", "Slth_GLAPalace"]`
    - CFO `["GLAArmsDealer"]`; QuadCookie `["GLAArmsDealer"]`; CookieCrawler `["GLAArmsDealer", "GLAPalace"]`;
      Jordan `["GLAPalace"]`

    No uncommented `Science =` line is left in any unit.
  - `test_requirements_buildable_by_each_general` (Review Focus 2): for every plant and every unit in it, each
    requirement line holds a name that is the `Object` of a `DOZER_CONSTRUCT` button in one of that general's
    dozer or worker lists. Those are the CommandSets whose name starts with `p.prefix` plus the word for
    `p.side`: USA `AmericaDozer`, China `ChinaDozer`, GLA `GLAWorker`. Plain USA's prefix is empty, so
    `AirF_AmericaDozer...` doesn't count for it.
  - `test_object_file`: the Object file parses and holds every `CRAZY_UNITS` object, plus `SpecialPower
    NukeCannonStrike` and `MRLSGroundAttack` before the first Object. It holds no `Cook_GLAPalace`,
    `Cook_GLAArmsDealer`, `Cook_GLAInfantryWorker` or `Cook_GLACommandCenter`.
  - `test_no_limit_no_hero`: none of the 17 has `MaxSimultaneousOfType` or `HERO` in `KindOf`.
  - `test_every_upgrade_name_exists` (Review Focus 3): every value of `TriggeredBy`, `ConflictsWith`,
    `UpgradeToGrant`, `RemovesUpgrades` and `UpgradeCameo1-5` in the Object file is in Chaos's Upgrade names.
  - `test_cookie_crawler_built_in`: `SET_NORMAL CookieCrawlerLocomotorPlus25`, no `SET_NORMAL_UPGRADED`, and the
    archive ships `art\w3d\uvbttlbuscku.w3d`.
  - `test_kwai_tanks`: range and vision 290 kept (reuse `ToughenTest`'s checks). Between the baseline Object file
    (`dist\backup\2026-12-19-hwp-baseline\`, read at test time, skipped if absent) and ours, the Gattlinglord block
    is byte-equal and the Lead Beam block differs only in its 2 requirement lines.
  - Update `CrazyTanksPlantTests.test_tanks_need_only_kwai_buildings` in `test_heavy_weapons_plant.py`: it becomes
    "every requirement names a Kwai building or a plain China building", with the Lead Beam's two names each.
- [ ] **Step 2: Run them and watch them fail.**
- [ ] **Step 3: Implement** the table, `plants_of`, `unit_requirements`, `crazy_unit_sets` and `crazy_blocks`. Fill
  `plant.units`. Replace `for_kwai`, `repicture` and `PICTURE_FIELDS` with the data-driven calls (delete the old
  ones once their tests are moved).
- [ ] **Step 4: Run** `python -I -m unittest discover -s tests -t . -p "test_*crazy*.py"` and `-p "test_h*.py"`.
  Expected: PASS.
- [ ] **Step 5: Commit.**
  `git commit -m "Heavy Weapons Plant every general: 15 Crazy units for 11 plants (Object file, requirements)"`

### Task 5: The units on the panels: buttons, unit lists, pictures, labels

**Files:**
- Modify: `tools/heavy_weapons_plant.py`
- Test: `tests/test_hwp_every_general.py` (class `PanelTests`)

**Interfaces:**
- Consumes: `CRAZY_UNITS`, `plants_of` and `crazy_unit_sets` (Task 4).
- Produces:
  - `OUR_TEXTS: dict[str, str]`, exactly:
    - `"CONTROLBAR:PRIVConstructNunchakuTank": "&Nunchaku Tank"`
    - `"CONTROLBAR:PRIVConstructMRLS": "M.&R.L.S."` (`R`: Chaos's "E&MP Mines" takes `M` on the Infantry plant)
    - `"CONTROLBAR:PRIVConstructCFO": "&C.F.O."`
    - `"CONTROLBAR:PRIVToolTipCFO": "Hovering gunship with an autocannon and a twin-shot railgun. \\n \\n Strong vs. vehicles, infantry \\n Weak vs. anti-air"`
    - `"CONTROLBAR:PRIVConstructJordan": "&Jordan"`
  - `command_set_ini` appends `crazy_unit_sets(...)[0]`, plus Kwai's two existing Crazy lists through the same
    path. `command_buttons` appends one build button per `CRAZY_UNITS` row (fields as today's Crazy buttons) and
    `crazy_unit_sets(...)[1]` as Crazy wrote them.
  - `labels(strings, crazy=None)` adds:
    - each unit object's DisplayName label that Chaos lacks (Crazy's text);
    - `text_label` / `tip_label` from `text_from` / `tip_from` (Crazy's text), with `CRAZY_TIP_DROP` removed
      exactly once where `tip_limit`, else it must be absent;
    - `OUR_TEXTS`;
    - the TextLabel / DescriptLabel of every copied Crazy button (Crazy's text).

    A label Chaos already has is never added.
  - `mapped_images(chaos, crazy=None)` adds, per unit with `picture_from`, copies of Chaos's `picture_from` and
    `picture_from + "_L"` fields under `picture` / `picture + "_L"`. It adds Crazy's MappedImage blocks for
    Crazy-only pictures (unit pictures and copied buttons' `ButtonImage`, e.g. `SNMLRSGroundAttack`); their sheets
    go through `assets(pictures=...)`.

- [ ] **Step 1: Write the failing tests** in `PanelTests`:
  - `test_each_plant_panel`: for each plant and each twin, the unit slots are `{i + 1: unit.button}` in
    `plant.units` order (Kwai's: `PRIV_Command_ConstructV4Launcher`, `PRIV_Command_ConstructLeadBeam`,
    `PRIV_Command_ConstructGattlinglord`).
  - `test_unit_buttons`: each build button is `(UNIT_BUILD, MoneyWithdraw, object, text_label, picture, BUILD,
    tip_label)`.
  - `test_unit_lists_copied`: each Crazy-only list occurs once:
    - `AmericaVehicleFanTruckCommandSet`, `Infa_ChinaVehicleMRLSCommandSet`, `Infa_ChinaPropagandaTruckCommandSet`,
      `ChinaVehicleGattNukeCannonCommandSet`, `MajorNukerCommandSet`;
    - `Cook_GLAVehicleCFOCommandSet`, `Cook_GLAVehicleQuadCannon`, `Cook_GLAVehicleBattleBusCommandSet` (without
      slot 9), `Cook_GLAInfantryJordanCommandSet`;
    - Kwai's two.

    The buttons `Infa_Command_ChinaMRLSGroundAttack`, `Infa_Command_ActivateSpeakers` and
    `Command_MajorNukerFireNuclearStrikeBeacon` are in CommandButton.ini.
  - `test_special_power_buttons_resolve`: every `SpecialPower` a button names exists in Chaos's or our Object
    file's SpecialPower blocks.
  - `test_unit_labels`: the keys in the Task 4 table and the `OUR_TEXTS` texts exactly.
    - No unit tooltip contains "Build Limit".
    - Battletank, GattlingNukeCannon, LeadBeam and Gattlinglord had the line removed.
    - No added label key is in Chaos.
  - `test_unit_pictures`:
    - Copies are field-equal to Chaos's.
    - Each unit object's `ButtonImage` / `SelectPortrait` are the table's picture / portrait.
    - Each such picture is named by exactly one Object in the merged INI. This is Cameo Names' redraw rule: two
      objects on one picture lose their names.
    - The Crazy sheets are in the archive (`art\textures\sngattnuke.tga`, `snmlrs.tga`, `cfo.tga`, ...).
  - `test_hotkeys_every_plant_panel` (Review Focus 5): on every twin, the hotkeys are distinct. No hotkey in
    `OUR_TEXTS` or the plant labels is a plain CommandMap key. Crazy's own letters stay as Crazy wrote them, e.g.
    "Cooki&e Crawler": Chaos itself puts E on 25 build buttons, F on 36 and S on 23; only H and W are unused.
  - `test_every_set_button_exists_the_retail_way` (the existing test) passes on the new file.
- [ ] **Step 2: Run them and watch them fail.**
- [ ] **Step 3: Implement it.** `_crazy_sets`, `_crazy_pictures` and `CRAZY_PORTRAITS` become the general versions
  (delete the old ones).
- [ ] **Step 4: Run** `-p "test_h*.py"` and `-p test_crazy_mod.py`. Expected: PASS.
- [ ] **Step 5: Commit.**
  `git commit -m "Heavy Weapons Plant every general: unit buttons, lists, pictures and labels on every plant"`

### Task 6: Build script, preview, Cameo Names and Tooltip Marks

**Files:**
- Modify: `build_heavy_weapons_plant.py` (docstring, per-file source lines, preview wraps at 10 columns per row)
- Modify: `tests/test_heavy_weapons_plant.py` (`test_main_lists_each_file`, `test_preview_writes_png`)
- Modify, if they fail: `tests/test_cameo_names.py` (`HeavyWeaponsPlantLookTests` and the plant tests near lines
  3095-3400), `tests/test_tooltip_marks.py:168`

- [ ] **Step 1: Run** `python -I -m unittest discover -s tests -t . -p test_cameo_names.py` and
  `-p test_tooltip_marks.py`. Note every failure that comes from the wider overlay. A test that pinned Kwai-only
  counts is widened to "every plant / every unit". The check that "every list in the plant's CommandSet.ini names
  only buttons each look defines" must loop over all lists (Review Focus 4).
- [ ] **Step 2: Fix those tests and the build script.** Main output names each plant INI as "from Chaos's
  <factory file>", the Crazy Object file as "Crazy Mod units' blocks", and pictures from `tools\pictures\...`.
- [ ] **Step 3: Run** the 4 files (`test_h*`, `test_crazy_mod`, `test_cameo_names`, `test_tooltip_marks`).
  Expected: PASS.
- [ ] **Step 4: Build.** Run `python -I build_heavy_weapons_plant.py`, `python -I build_cameo_names.py --style modern`
  (then `classic` and `tactical`), `python -I build_tooltip_marks.py`, and
  `python -I build_heavy_weapons_plant.py --preview dist\hwp-every-general.png`. Look at the preview:
  - every button named;
  - no white or blank picture;
  - the C.F.O. shows "C.F.O.";
  - the Nunchaku shows "Nunchaku Tank";
  - Jordan shows "Jordan".

  The preview holds Crazy art: keep it in `dist\`, never commit it. (The Vanguard load check reads the live Mods
  folder only, so it runs at install, Task 9.)
- [ ] **Step 5: Commit.**
  `git commit -m "Heavy Weapons Plant every general: build output, preview, Cameo Names/Tooltip Marks tests"`

### Task 7: Wire the user's picked USA and GLA pictures

This needs the user's answer from Task 1.

**Files:**
- Create: `tools/pictures/heavy_weapons_plant_usa.png`, `tools/pictures/heavy_weapons_plant_gla.png` (600 x 480:
  the picked drafts, centre-cropped to 5:4 and resized with LANCZOS)
- Modify: `tools/heavy_weapons_plant.py`:
  - `PICTURE_SOURCES = {"Plant": ..., "PlantUSA": ..., "PlantGLA": ...}`
  - `texture(name) -> bytes` and `plant_picture(name) -> Image`; Kwai's calls default to "Plant".
  - Sheets: `Art\Textures\PRIVHWP_PlantUSA.tga`, `Art\Textures\PRIVHWP_PlantGLA.tga`.
  - The MappedImages for `PRIVHWP_PlantUSA`/`_L` and `PRIVHWP_PlantGLA`/`_L` point at our sheets with Kwai's
    fields (128 x 128, `Left:0 Top:0 Right:120 Bottom:96`).
- Test: `tests/test_hwp_every_general.py` (`PictureTests`)

- [ ] **Step 1: Write the failing tests:**
  - `test_usa_gla_textures`: the same checks as `test_texture` for both sheets (24-bit, bottom-left origin,
    128 x 128, cell = the resized master, black around it; masters 600 x 480).
  - `test_plant_pictures_use_our_sheets`: the 4 MappedImages' fields.
  - `test_refuses_a_texture_name_chaos_has` for both names.
- [ ] **Step 2: Run them and watch them fail.**
- [ ] **Step 3: Implement it** and add the two masters.
- [ ] **Step 4: Run** `-p "test_h*.py"` and `-p test_cameo_names.py`. Expected: PASS. Rebuild the plant, the 3
  Cameo Names looks and Tooltip Marks; redo the preview and check the USA and GLA plant buttons by eye.
- [ ] **Step 5: Commit** (the masters are our own Codex drawings, OK for the public repo).
  `git commit -m "Heavy Weapons Plant every general: USA and GLA plant pictures (the user's picks)"`

### Task 8: Full suite and whole-branch review

- [ ] **Step 1: Run the full suite in the background.**

```powershell
python -I -m unittest discover -s tests -t . *> "$env:TEMP\hwp-suite.txt"
```

Expected: everything passes except `test_real_layout`, which is known to fail because of the Starting Base test
add-on in Vanguard (another chat's). Read the last lines.
- [ ] **Step 2: Whole-branch review** by one fresh reviewer on the most capable model. Give it the spec, this plan
  and `git diff main...hwp-every-general`. Its prompt carries the rg-only and worktree rules. Ask for Critical /
  Important findings only, each with the input that breaks.
- [ ] **Step 3: Fix each finding** with a test that fails first. Rerun the affected files, then the full suite.
- [ ] **Step 4: Update the skill's notes** in the main checkout's `.claude\skills\cnc-generals-modding\references\engine-facts.md`:
  - only 14 command slots show;
  - `TheSpecialPowerStore` is created before `TheThingFactory`, and `TheUpgradeCenter` after;
  - an unknown upgrade name throws at first check.

  Commit and push that private skill repo (fetch first).
- [ ] **Step 5: Commit the fixes** on the branch.

### Task 9: Merge, install, checklist (after the user's go)

**Files:**
- Modify: `docs/heavy-weapons-plant-install.md`:
  - What it does: one row per plant.
  - Rebuild.
  - Side effects: Tao's page-2 Command Center is replaced. Mission maps whose map.ini gives the dozers their own
    lists show no plant button:
    - Desert Gauntlet v2;
    - United Factions 5 and 6;
    - Avis Interitus (P1, P2 Easy/Medium/Hard);
    - Bellum Calamitatis A/B;
    - TK-Part 01 / 05 / 08.

    The play-as campaign copies are not affected.
  - New checklist rows 14+, one per general (below).
  - Results.
- Modify: `README.md` (the plant row: "every general but Thrax, Leang, Salvage"); the design doc's status line.

- [ ] **Step 1: Merge.** On the user's "do as usual": `git fetch`, read `git log main` for other chats' commits,
  merge into local main with `--no-ff`, no push. Rebuild the 5 archives from main and check they're byte-identical
  to the branch builds.
- [ ] **Step 2: Install.** On "install bro":
  - Close the game and GenLauncher (gently, then force).
  - Back up the 5 installed files (plant, Cameo Names Modern / Classic / Tactical, Tooltip Marks under
    `<ZH>\GLM\Shockwave Chaos Mod\Addons\*\1\`) to `dist\backup\2026-12-19-before-every-general\`.
  - Copy with one elevated `Start-Process pwsh -Verb RunAs`, then compare SHA-256. If the UAC prompt is
    cancelled: stop and tell the user.
- [ ] **Step 3: Vanguard.**
  - Back up `V015_!!ChaosTooltipMarks.big`, `V016_!!ChaosHeavyWeaponsPlant.big` and
    `V017_!!ChaosCameoNamesTactical.big` to `dist\backup\2026-12-19-vanguard-before-every-general\`.
  - Copy the new Tooltip Marks, plant and Tactical archives over them under the same names.
  - Run `powershell -File tools\vanguard_load_check.ps1 -OutDir <scratch dir>`. Expected: "marker after N s;
    crash report: False".
- [ ] **Step 4: Write the checklist and the Results line** (sizes + SHA-256) in the install doc. Commit:
  `git commit -m "Heavy Weapons Plant every general: installed (GenLauncher + Vanguard)"`.
- [ ] **Step 5: Give the user the checklist**: skirmish, fresh game, $30k start, Cameo Names on. Per general:

| # | General | Check |
|---|---|---|
| 14 | Any USA general (try Granger and plain USA) | Dozer: "Heavy Weapons Plant", key V, greyed until a Strategy Center exists. The plant builds Battletank / Buzzsaw Paladin / Fan Truck, greyed until a War Factory exists. The Battletank's turrets and lasers work. |
| 15 | plain China | Plant on the dozer's **second page**, slot 12. Lead Beam + Nunchaku Tank. |
| 16 | Infantry | M.R.L.S. (key R, its ground-attack button works) + Propaganda Truck (no limit, speakers button). |
| 17 | Tao | Plant on the **second page**, where Command Center was (Command Center still on page 1). Gattling Nuke Cannon (no limit) + Major Nuker (walks out of the plant; strike beacon button). |
| 18 | plain GLA | Worker: key Y. C.F.O. **takes off** from the plant; Quad Cookie; Cookie Crawler is fast (110) with ball wheels; Jordan walks out. |
| 19 | Juhziz | Terromahawk **takes off** from the plant and drops 2 terrorists. |
| 20 | Kassad | Combat Cycle Squad (8 bikes) + Angry Mob walk out. |
| 21 | Kwai | Unchanged: V4, Lead Beam, Gattlinglord as before. |

- [ ] **Step 6: Memory.** Update `crazy-mod-port.md` and `MEMORY.md` with what was merged and installed and which
  checks are pending.
