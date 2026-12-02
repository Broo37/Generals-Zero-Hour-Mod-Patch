# Defense Checklist (Phase 1) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** On GC_ChemGeneral (Dr. Thrax), all 3 difficulties and all 12 challenge generals, put a defense plan in the
Objectives window and live "left: N" counts in the top-left corner, inside Chaos Private Tweaks.

**Architecture:** Three new data/logic modules: a hand-checked 12-general building table, plan data with a per-general
resolve and the text, and a script generator that writes `PRIV DP` scripts, counters, areas and gate rings into a map.
`build_private.py` runs the generator last on every map that has a plan, behind `DEFENSE_PLAN = True`. The script
logic is tested with a small frame simulator of the engine's script rules, because the game cannot run in tests.

**Tech Stack:** Python 3.14 standard library + Pillow, unittest, the repo's own map reader/writer (`tools/mapfile.py`,
`tools/mapwrite.py`) and BIG archive tools.

**Spec:** `docs/superpowers/specs/2026-12-02-defense-checklist-design.md` (commit c499290). Read it first; section
numbers below ("spec 4") point into it.

## Global Constraints

- Text search: `rg` or the Grep tool only. Never `grep`, `egrep`, `fgrep` or `git grep`. Put this rule in every
  subagent prompt.
- Every new script, counter, timer, area and named object starts with `PRIV DP`, except the corner lines, which must
  sort: the top clock `PRIV 0 Clock` and task counters `PRIV 1 DP 01`, `PRIV 1 DP 02`, ... (two digits).
- Text: ASCII only, no plurals ("2 x Name"), every window line, corner label and caption at most 60 characters.
- Counting scripts run at most once a second (`delay=1`). Only the player's general's scripts are ever switched on.
- At most 3 task lines in the corner at once. A task that is done stays done.
- The checklist only reads: no action may change units, money, the AI, relations or the truce.
- Counters + timers per map, the map's own included: fewer than 256 (`MAX_COUNTERS`).
- Lives in Chaos Private Tweaks behind `DEFENSE_PLAN = True` in `build_private.py`; with `False` the archive is
  byte-for-byte what it is today, except for the `PRIV Caption Busy` timer in the strike warnings (Task 4).
- Map strings: labels `PRIV:DP_<map>_<difficulty>_<general>_<task>_<kind>` in each map's existing `map.str`.
- Commit only this plan's files. Never stage the Cameo Names chat's uncommitted work (`tools/cameo_names.py`,
  `tests/test_cameo_names.py`, `docs/cameo-names-install.md`, the tooltip specs/plans, its README hunk). The repo is
  public: no personal data in files or messages.
- Run tests with `python -I -m unittest discover -s tests -t .` (single module: `python -I -m unittest
  tests.test_x -v`).

## Review Focus

1. **Save, then load mid-mission:** corner lines come back at once; the Objectives window is empty until the next
   Done / truce end / attack caption, which then re-sends header, every plan line and every Done line so far, with
   the event caption last on screen. Pinned by `test_load_resends_plan` (Task 5).
2. **Defenses built before their task is active** (tasks 4+ wait for a free corner slot): the task finishes within
   about 1 s of showing, the free-slot count never leaves 0..3, and the corner never shows more than 3 task lines.
   Pinned by `test_prebuilt_tasks_finish_and_slots_stay_in_range` (Task 5).
3. **Two tasks done in the same second, or a task done during a strike warning:** every Done caption still shows,
   one at a time, none within 8 s of a strike caption or 6 s of another Done. Pinned by
   `test_done_captions_queue` and `test_done_waits_for_strike_caption` (Task 5).
4. **A general who cannot build a role** (no anti-missile building, say): the task is left out, its fallback note
   joins the gate's next task, and no gate is left empty. Pinned by `test_every_gate_keeps_a_task` and
   `test_fallback_note_joins_gate_task` (Task 3).
5. **Long Chaos building names** that push a plan line past 60 characters: the line splits into two window lines,
   never cut. Pinned by `test_long_line_splits` (Task 3).

---

### Task 1: Map writer: new script calls, inactive groups, difficulty read-back, new areas

**Files:**
- Modify: `tools/mapwrite.py` (SPEC, `encode_group`, new `add_polygons`)
- Modify: `tools/mapfile.py:171-229` (`Script.difficulties`, `_read_script`)
- Test: `tests/test_mapwrite.py`, `tests/test_mapfile.py`

**Interfaces:**
- Produces:
  - SPEC entries (engine numbers from EA's `Scripts.h`; internal names checked in `ScriptEngine.cpp`):
    `"DECREMENT_COUNTER": (16, [0, 4])` (value, counter), `"DISPLAY_COUNTER": (236, [4, 25])` (counter, label),
    `"HIDE_COUNTER": (237, [4])`, `"PLAYER_HAS_COMPARISON_UNIT_TYPE_IN_TRIGGER_AREA": (73, [11, 6, 0, 15, 9])`
    (side, comparison, count, object type or list, trigger area).
  - `encode_group(m, name, scripts, active=True) -> bytes` (active byte 0 when `active=False`).
  - `Script.difficulties: tuple[int, int, int]` (easy, normal, hard bytes) filled by `_read_script`.
  - `add_polygons(buf: bytes, areas: list[tuple[str, list[tuple[int, int]]]]) -> bytes`: appends each area to the
    PolygonTriggers chunk (version 4: name, layer `""`, id, water 0, river 0, riverStart 0, points as i32 x, y, 0),
    ids = highest existing id + 1, + 2, ...; updates the polygon count and the chunk size. Raises `ValueError` if a
    name already exists on the map.

- [ ] **Step 1: Write the failing tests**

`tests/test_mapwrite.py`:
- `test_new_calls_round_trip`: on the Chem map, `ensure_names` with the 4 names, encode a script with condition
  `PLAYER_HAS_COMPARISON_UNIT_TYPE_IN_TRIGGER_AREA ["ThePlayer", 2, 1, "Chem_GLAStingerSite", "PlayerArea"]` and
  actions `DISPLAY_COUNTER ["PRIV 1 DP 01", "PRIV:x"]`, `HIDE_COUNTER ["PRIV 1 DP 01"]`,
  `DECREMENT_COUNTER [1, "PRIV DP Free"]`; insert; read back with `mapfile.iter_scripts`: names, `type_value` and
  param types equal SPEC, string and int values equal what was written.
- `test_inactive_group`: `encode_group(m, "G", [s], active=False)` inserted → the script reads back with
  `group == "G"`, `group_active == 0`.
- `test_add_polygons_round_trip`: add `("PRIV DP North gate", octagon)` to the Chem map → `mapfile.polygons(out)`
  equals the old dict plus the new entry; every old area unchanged; all ids unique (read ids with a local reader).
- `test_add_polygons_rejects_existing`: adding `"PlayerArea"` raises `ValueError`.

`tests/test_mapfile.py`:
- `test_difficulty_flags`: encode three scripts with `difficulties=(1,0,0)`, `(0,1,0)`, `(0,0,1)`, insert, read back
  the same tuples; every script on the unpatched Chem map has a 3-tuple of 0/1.

- [ ] **Step 2: Run them to see them fail**

Run: `python -I -m unittest tests.test_mapwrite tests.test_mapfile -v`
Expected: FAIL (`KeyError: 'DISPLAY_COUNTER'`, unexpected keyword `active`, no `add_polygons`, no `difficulties`).

- [ ] **Step 3: Implement the four changes listed under Interfaces**

`_read_script` reads easy/normal/hard from `m.buf[off + 2 : off + 5]`. `test_spec_matches_maps` already checks
the new SPEC numbers against any Chaos map that uses them.

- [ ] **Step 4: Run the tests and the full suite**

Run: `python -I -m unittest discover -s tests -t .`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add tools/mapwrite.py tools/mapfile.py tests/test_mapwrite.py tests/test_mapfile.py
git commit -m "Map writer: counter lines, area counts, inactive groups and new trigger areas"
```

---

### Task 2: General table (12 challenge generals)

**Files:**
- Create: `tools/defense_generals.py`
- Test: `tests/test_defense_generals.py`

**Interfaces:**
- Consumes: `tools.cameo_names.Chaos(chaos_dir, game_dir)` (`.ini["Object"]`, `.ini["CommandSet"]`,
  `.ini["CommandButton"]`, `.ini["PlayerTemplate"]`, `.strings`), `cameo_names.can_hit(chaos, obj)`,
  `cameo_names._first`, `cameo_names._clean`. Read-only use; do not edit `cameo_names.py`.
- Produces:
  - `ROLES = ("anti_air", "anti_tank", "anti_infantry", "detector", "anti_missile")`
  - `Building = namedtuple("Building", "key name templates")`: `key` = first template, `name` = Chaos's display
    text, `templates` = every Object template that counts (upgraded copies included).
  - `General = namedtuple("General", "index key template cc dozer roles")`: `index` 1..12, `key` the template prefix,
    `roles` = `{role: Building or None}` with all 5 roles. One Building may stand in for several roles.
  - `GENERALS: tuple[General, ...]` in ChallengeMode.ini order:

    | index | key | template | cc | dozer |
    |---|---|---|---|---|
    | 1 | AirF | FactionAmericaAirForceGeneral | AirF_AmericaCommandCenter | AirF_AmericaVehicleDozer |
    | 2 | Chem | FactionGLAToxinGeneral | Chem_GLACommandCenter | Chem_GLAInfantryWorker |
    | 3 | Nuke | FactionChinaNukeGeneral | Nuke_ChinaCommandCenter | Nuke_ChinaVehicleDozer |
    | 4 | SupW | FactionAmericaSuperWeaponGeneral | SupW_AmericaCommandCenter | SupW_AmericaVehicleDozer |
    | 5 | Tank | FactionChinaTankGeneral | Tank_ChinaCommandCenter | Tank_ChinaVehicleDozer |
    | 6 | Lazr | FactionAmericaLaserGeneral | Lazr_AmericaCommandCenter | Lazr_AmericaVehicleDozer |
    | 7 | Slth | FactionGLAStealthGeneral | Slth_GLACommandCenter | Slth_GLAInfantryWorker |
    | 8 | Infa | FactionChinaInfantryGeneral | Infa_ChinaCommandCenter | Infa_ChinaVehicleDozer |
    | 9 | Demo | FactionGLADemolitionGeneral | Demo_GLACommandCenter | Demo_GLAInfantryWorker |
    | 10 | Spec | FactionChinaSpecialWeaponsGeneral | Spec_ChinaCommandCenter | Spec_ChinaVehicleDozer |
    | 11 | Salv | FactionGLASalvageGeneral | Salv_GLACommandCenter | Salv_GLAInfantryWorker |
    | 12 | Armor | FactionAmericaArmorGeneral | Armor_AmericaCommandCenter | Armor_AmericaVehicleDozer |

  - `candidates(chaos, general) -> list[dict]`: the dozer's buildable structures that carry a weapon or a stealth
    detector, each `{"template", "name", "air", "ground", "damage_type", "anti_missile", "detector"}`.
    `python -I -m tools.defense_generals` prints them per general.

- [ ] **Step 1: Write the failing tests** (skip unless `HAVE_CHAOS_INI`; build one `Chaos` in `setUpClass`)

- `test_twelve_generals`: indexes 1..12, keys unique, templates equal the ChallengeMode.ini order (read from
  `!Shw_Challenge.gib` `Data\INI\ChallengeMode.ini`).
- `test_cc_and_dozer_exist`: both are Objects in Chaos.
- `test_roles_complete`: each `roles` has exactly the keys of `ROLES`.
- `test_buildings_exist_and_buildable`: every template of every Building is an Object with KindOf `STRUCTURE`;
  `templates[0]` is the Object of a `DOZER_CONSTRUCT` button in the dozer's CommandSet (or a CommandSet it switches
  to by upgrade).
- `test_names_are_chaos_text`: `name` equals `_clean(text of templates[0]'s DisplayName)`, or that text with a
  trailing `" (...)"` removed; ASCII.
- `test_corner_label_fits`: for the longest gate name used in plans (`"North-west gate"`),
  `f"North-west gate, {name} left:"` is at most 60 characters.

- [ ] **Step 2: Run to see them fail**

Run: `python -I -m unittest tests.test_defense_generals -v`
Expected: FAIL (`ModuleNotFoundError: tools.defense_generals`).

- [ ] **Step 3: Write `candidates` and the printer, run it, pick by hand, write `GENERALS`**

Run: `python -I -m tools.defense_generals > %TEMP%\dp_candidates.txt` and read it. Pick per role the general's usual
basic defense, available without a General's promotion where one exists:
- `anti_air`: hits air. `anti_tank`: hits ground, armour-piercing or explosive damage. `anti_infantry`: hits
  ground, small-arms, flame, poison or gattling damage. `detector`: stealth detector. `anti_missile`: shoots down
  missiles (for example Chaos's Point Defense Laser).
- None where the general has no such building. `detector` may stand in with an attacking building that also
  detects.
- Copy-name rule (Chaos text policy): Chaos's spelling; drop only a trailing parenthesised part, and only if the
  corner label would pass 60 characters.

- [ ] **Step 4: Run the tests**

Run: `python -I -m unittest tests.test_defense_generals -v`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add tools/defense_generals.py tests/test_defense_generals.py
git commit -m "Defense Checklist: the 12 challenge generals' defense buildings"
```

---

### Task 3: Plan data, per-general resolve and the text

**Files:**
- Create: `tools/defense_data.py`
- Test: `tests/test_defense_data.py`

**Interfaces:**
- Consumes: `defense_generals.ROLES`, `Building`, `General`, `GENERALS` (Task 2).
- Produces:
  - `DIFFICULTIES = ("Easy", "Normal", "Hard")`; flag tuple of difficulty `d` = `(1,0,0)`, `(0,1,0)`, `(0,0,1)`.
  - `Gate = namedtuple("Gate", "key name centre radius area", defaults=(None,))`: `name` as shown ("North gate"),
    `centre` (x, y) world units, `radius` world units, `area` = an existing map area name or None (then a new
    8-corner area `PRIV DP <name>` of that radius is written).
  - `Task = namedtuple("Task", "gate role count deadline reason fallback", defaults=("",))`: `gate` a Gate key,
    `count` 1..4, `deadline` seconds after the truce (0 or less = before the truce ends), `reason` short
    ("tanks"), `fallback` = note used when the general has no building for `role` ("hunt Nurgle").
  - `Attack = namedtuple("Attack", "kind gate after")`: kind "Air" / "Tank" / "Infantry", seconds after the truce.
  - `Plan = namedtuple("Plan", "enemy gates tasks attacks")`.
  - `PLANS: dict[str, dict[str, Plan]]` (map path → difficulty → Plan). Empty `{}` until Task 6.
  - `Resolved = namedtuple("Resolved", "gate building count deadline reasons")` (`gate` a Gate, `reasons` a tuple).
  - `resolve(plan, general) -> list[Resolved]`: map each task's role to `general.roles[role]`; a None role drops the
    task and appends its `fallback` to the reasons of the first remaining task at the same gate; tasks at one gate
    naming the same building merge at the first one's position (counts added, reasons joined without repeats, the
    earliest deadline kept).
  - Text (exact copy):
    - `deadline_text(s)`: `"by truce end"` if `s <= 0`, else `f"truce + {s // 60}:{s % 60:02d}"`.
    - `head_text(plan, difficulty)`: `f"Defense plan ({plan.enemy}, {difficulty})"`.
    - `SEE_TEXT = "Defense plan: see Objectives (button by the minimap)"`.
    - `window_lines(i, r) -> list[str]`: `[f"{i}. {gate}: {n} x {name} ({' + '.join(reasons)}, {deadline})"]`;
      when that passes 60: `[f"{i}. {gate}: {n} x {name}", f"   ({reasons}, {deadline})"]`; `ValueError` if
      either part still passes 60.
    - `left_text(r)`: `f"{gate}, {name} left:"`. `done_text(r)`: `f"Done: {gate}, {n} x {name}"`.
    - `TRUCE_CLOCK = "Truce ends:"`, `TRUCE_NOW = "Truce over"`, `clock_text(a)`: `f"{a.kind} attack in:"`,
      `now_text(a, plan)`: `f"{a.kind} attack now: {gate name}"`.
  - `check_plan(plan) -> list[str]`: problems (empty = fine): unknown gate or role, count outside 1..4, deadlines
    out of task order, attacks out of time order, a resolved line that is not ASCII or passes 60, a general left
    with an empty gate, a general with the same building twice at one gate.

- [ ] **Step 1: Write the failing tests** (fixture: a 2-gate plan and 2 fake Generals built in the test)

- `test_merge_same_building`: anti_tank 2 + anti_air 3 at one gate, both roles → "Gattling Cannon" → one Resolved,
  count 5, reasons `("tanks", "air")`, earliest deadline.
- `test_tasks_count_only_their_building`: different buildings at one gate stay two lines in plan order.
- `test_fallback_note_joins_gate_task`: role None with fallback "hunt Nurgle" → next task at that gate has reasons
  ending in "hunt Nurgle"; no Resolved for the dropped task.
- `test_every_gate_keeps_a_task`: `check_plan` reports a gate whose only role is None for a general.
- `test_deadline_text`: `0 → "by truce end"`, `-30 → "by truce end"`, `125 → "truce + 2:05"`.
- `test_long_line_splits`: a 30-character building name gives 2 lines, the second starting with 3 spaces, each at
  most 60; a 60-character name raises `ValueError`.
- `test_check_plan_catches`: count 0, count 5, unknown role, deadlines 300 then 120, non-ASCII reason "é" — each
  gives one problem.
- `test_real_plans_clean`: `check_plan` is empty for every plan in `PLANS` (passes trivially until Task 6).

- [ ] **Step 2: Run to see them fail**

Run: `python -I -m unittest tests.test_defense_data -v`
Expected: FAIL (`ModuleNotFoundError`).

- [ ] **Step 3: Implement `tools/defense_data.py` as in Interfaces**

- [ ] **Step 4: Run the tests**

Run: `python -I -m unittest tests.test_defense_data -v`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add tools/defense_data.py tests/test_defense_data.py
git commit -m "Defense Checklist: plan data, per-general merge and the plan text"
```

---

### Task 4: Green gate ring and the shared caption-busy timer

**Files:**
- Modify: `tools/markers.py` (gate ring), `tools/warn.py` (`BUSY` in `warn_actions`)
- Test: `tests/test_markers.py`, `tests/test_warn.py` (update the expected action lists)

**Interfaces:**
- Produces:
  - `markers.GATE_TEXTURE = "PRIV_GateRing"`, `markers.GATE_COLOR = (70, 230, 110, 150)`.
  - `markers.gate_tga() -> bytes`: 512x512 RGBA TGA, same `EDGE` and `RING_WIDTH` as `ring_tga` (share one
    `_ring_tga(color)` helper; `ring_tga()` output must stay byte-identical).
  - `markers.gate_type(diameter) -> str`: `f"PRIVGateRing{diameter}"`.
  - `markers.gate_ini(diameters) -> str`: one Object per diameter in the `_SPOT` style (no smoke particle), comment
    line "Chaos Private Tweaks defense plan: green ring of {d} at a gate with open tasks".
  - `warn.BUSY = "PRIV Caption Busy"`; `warn_actions` adds `("SET_MILLISECOND_TIMER", [BUSY, CAPTION_MS / 1000])`
    right after its `SHOW_MILITARY_CAPTION`.

- [ ] **Step 1: Write the failing tests**

- `test_gate_ring_picture`: size (512, 512), mode RGBA, a pixel on the ring has `GATE_COLOR`'s RGB, the centre is
  transparent; `ring_tga()` sha256 unchanged from before the refactor (record it first).
- `test_gate_ini`: `gate_ini([600, 600, 650])` defines exactly `PRIVGateRing600` and `PRIVGateRing650`, each with
  `ShadowTexture = PRIV_GateRing`, KindOf containing `INERT`, no `ParticleSysBone`.
- `test_warn_sets_busy` (test_warn): the action after the caption is the BUSY timer at 8.0 s.

- [ ] **Step 2: Run to see them fail**

Run: `python -I -m unittest tests.test_markers tests.test_warn -v`
Expected: FAIL.

- [ ] **Step 3: Implement**

- [ ] **Step 4: Run the full suite** (strike tests that compare whole action lists need the BUSY line added)

Run: `python -I -m unittest discover -s tests -t .`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add tools/markers.py tools/warn.py tests/test_markers.py tests/test_warn.py
git commit -m "Defense Checklist: green gate ring; strike captions mark the caption line busy"
```

---

### Task 5: Script generator and the frame simulator

**Files:**
- Create: `tools/defense_scripts.py`, `tests/script_sim.py`
- Test: `tests/test_defense_scripts.py`

**Interfaces:**
- Consumes: Tasks 1-4; `patch_truce.TIMER` ("PRIV Truce"), `TRUCE_SECONDS`, `PLAYER`, `PLAYER_BY_MAP`;
  `warn.BUSY`, `warn.NEUTRAL_TEAM`, `warn.GE`, `warn.EQ`; `markers.ring_diameter`, `gate_type`;
  `mapfile.heightmap(buf).height_at`.
- Produces:
  - `class DefenseMismatch(Exception)`.
  - Names: `GENERAL = "PRIV DP General"`, `NEXT = "PRIV DP Next"`, `FREE = "PRIV DP Free"`, `SAY = "PRIV DP Say"`,
    `EVENT = "PRIV DP Event"`, `PEND_TRUCE = "PRIV DP Pend Truce"`, `PEND_ATTACK = "PRIV DP Pend Attack"`,
    `STAGE = "PRIV DP Stage"`, `CLOCK = "PRIV 0 Clock"`, `task_counter(i) = f"PRIV 1 DP {i:02d}"`,
    `gate_counter(j) = f"PRIV DP Gate {j}"`, `ring_name(j) = f"PRIV DP Ring {j}"`, `area_name(gate)` = `gate.area`
    or `f"PRIV DP {gate.name}"`, `list_name(b) = f"PRIV DP List {b.key}"`, `group_name(g, d) =
    f"PRIV DP {g.key} {d[0]}"`. `EVENT_TRUCE = 90`, event of attack a = `100 + a`, event of task i = `i`.
  - `label(path, d, gen, task, kind) -> str`: `f"PRIV:DP_{map}_{D}_{gen}_{task}_{kind}"`, where map = the map's
    folder without `GC_` ("ChemGeneral"), D = the difficulty's initial or "All" when `d` is None, gen = general key
    or "All", task "T01".., "Plan", "Truce", "A1"..; kind Line, Line2, Left, Done, Head, See, Clock, Now. Head and
    attack labels use gen "All"; See and the truce labels use D and gen "All".
  - `defense_strings(path, plans=None) -> dict[str, str]` (`{}` for a map with no plan).
  - `patch_defense(path, buf, plans=None) -> bytes` (unchanged `buf` for a map with no plan).
  - `counters_used(buf) -> set[str]`: every COUNTER-type (4) param value in every condition and action.
  - `gate_diameters(path, plans=None) -> set[int]`.

**Scripts written** (`plans` defaults to `defense_data.PLANS`; player side from `PLAYER_BY_MAP`). Loose scripts go
in one `insert_scripts` call at the start of the first ScriptList, so they run before the map's own and before the
truce scripts. "d-only" = `difficulties` of d alone; "D" = its initial.

| Script | Flags | Condition | Actions |
|---|---|---|---|
| `PRIV DP Start` | once, all | true | BUSY timer 0.0; CLOCK timer `TRUCE_SECONDS`; DISPLAY_COUNTDOWN_TIMER CLOCK truce-clock label; OBJECTLIST_ADDOBJECTTYPE for each multi-template building in any of the map's plans |
| `PRIV DP Find <key> <D>` (12 x 3) | once, d-only | (GENERAL == 0 and player has >= 1 cc) OR (GENERAL == 0 and player has >= 1 dozer) | GENERAL = index; NEXT = 1; FREE = 3; each gate counter = that general's open tasks there; spawn `ring_name(j)` (`gate_type(ring_diameter(radius))`, NEUTRAL_TEAM, (x, y, terrain z), 0.0) at each gate with tasks; captions (10000 ms): Head, every Line/Line2, See last; ENABLE_SCRIPT `group_name` |
| `PRIV DP Truce <D>` | once, d-only | TIMER_EXPIRED `PRIV Truce` | PEND_TRUCE = 1; if attacks: CLOCK = attack 1 `after`, HIDE + DISPLAY CLOCK with A1 Clock label, STAGE = 1; else HIDE CLOCK |
| `PRIV DP Attack <a> <D>` | once, d-only | TIMER_EXPIRED CLOCK and STAGE == a | PEND_ATTACK = a; next attack: CLOCK = its `after` minus this one's, HIDE + DISPLAY with its label, STAGE = a + 1; last: HIDE CLOCK, STAGE = 99 |
| `PRIV DP Ring Off <j>` | once, all | GENERAL >= 1 and gate j counter == 0 | NAMED_DELETE `ring_name(j)` |

Group `group_name(g, d)`, inactive, every script d-only, in this order:

| Script | Flags | Condition | Actions |
|---|---|---|---|
| `... T<ii> On` | once | NEXT == i and FREE >= 1 | task counter = N; DISPLAY_COUNTER Left label; DECREMENT FREE 1; INCREMENT NEXT 1; ENABLE every `Left k` and `Done` of the task |
| `... T<ii> Left <k>` (k = 0..N-1) | repeat, delay 1, off | area count == k | task counter = N - k |
| `... T<ii> Done` | once, delay 1, off | area count >= N | HIDE_COUNTER; task counter = -1; DISABLE every `Left k`; INCREMENT FREE 1; DECREMENT gate counter 1 |
| `... Say T<ii>` | once | task counter == -1 and SAY == 0 and BUSY expired | SAY = 1; EVENT = i; task counter = -2 |
| `... Say Truce` | once | PEND_TRUCE == 1 and SAY == 0 and BUSY expired | SAY = 1; EVENT = 90; PEND_TRUCE = 0 |
| `... Say A<a>` | once | PEND_ATTACK == a and SAY == 0 and BUSY expired | SAY = 1; EVENT = 100 + a; PEND_ATTACK = 0 |
| `... Resend` | repeat | SAY == 1 | captions (6000 ms): Head, every Line/Line2 |
| `... Resend T<ii>` | repeat | SAY == 1 and task counter == -2 | caption Done |
| `... Event T<ii>` / `Truce` / `A<a>` | once | SAY == 1 and EVENT == e | caption (6000 ms): Done / Truce Now / A<a> Now; BUSY timer 6.0; SAY = 0 |

"area count" = `PLAYER_HAS_COMPARISON_UNIT_TYPE_IN_TRIGGER_AREA [player, EQ or GE, k, templates[0] or
list_name, area_name(gate)]`. New areas: `add_polygons` with 8 corners at `radius` around `centre` (rounded ints).
`patch_defense` raises `DefenseMismatch` (listing every problem, before changing anything) if: a `PRIV DP` script
already exists, a `gate.area` is not on the map, `check_plan` reports anything, or `len(counters_used(out)) >= 256`.

**`tests/script_sim.py`:** `Sim(buf, difficulty, owned, counts)` runs only scripts named `PRIV DP*` with the
engine's rules: per side's ScriptList, loose scripts then active groups, in file order; difficulty flags; once-only;
`delay` seconds = re-evaluate every `delay * 30` frames (no random offset); timers count down 1 per frame and
TIMER_EXPIRED needs a started timer below 1. `owned(template) -> int`, `counts(type_or_list, area) -> int` are test
callbacks. It models exactly the conditions and actions in the tables above (any other name raises). State it
exposes: `counters`, `screen` (last caption), `window` (Objectives list: append, skip labels already in it),
`corner` (displayed names → labels, sorted by name), `objects` (spawned, minus deleted). Methods: `frame()`,
`run(seconds)`, `set_timer(name, seconds)` (tests start `PRIV Truce` themselves), `load()` (empties `window` only).

- [ ] **Step 1: Write the failing tests** (Chem map from Chaos; a fixture plan: gates N (new area) and E
  (`PlayerOuterPerimeter`), 4 tasks, 2 attacks; two fixture generals with different buildings)

Static:
- `test_names`: every new script, group and area name starts with `PRIV DP`; new counters are the named constants,
  `PRIV 0 Clock` or `PRIV 1 DP nn`.
- `test_find_scripts_first`: the loose `PRIV DP` scripts are the first scripts of the first ScriptList, ahead of
  `PRIV Truce Start` and the map's own.
- `test_difficulty_flags`: every Find/Truce/Attack script and every grouped script has its own difficulty's flag
  only; `PRIV DP Start` and `Ring Off` have all three; every group is inactive.
- `test_counting_scripts_per_task`: N `Left` scripts + 1 `Done` per resolved task, all `delay == 1`.
- `test_enable_targets_exist`: every ENABLE_SCRIPT / DISABLE_SCRIPT target is a script or group on the map.
- `test_corner_order`: `CLOCK < task_counter(1) < ... < task_counter(n)` < every `PRIV <key> Launch` name
  displayed by the strike scripts on that map.
- `test_strings_cover_labels`: every caption, DISPLAY_COUNTER and DISPLAY_COUNTDOWN_TIMER label starting
  `PRIV:DP_` is in `defense_strings`; every text ASCII and at most 60.
- `test_budget`: `len(counters_used(out)) < 256`; patching twice raises `DefenseMismatch`; a missing `gate.area`
  raises it and leaves nothing written.
- `test_no_plan_no_change`: a map without a plan comes back identical.

Simulated (Normal unless said; `owned` has the general's cc):
- `test_start_shows_plan`: after 1 frame `window` = Head, Lines..., See; `screen` = See; `corner` = CLOCK + first 3
  tasks, values N; ring objects at both gates.
- `test_count_and_cancel`: count 1 of task 1 → counter N-1 within 31 frames; back to 0 → N.
- `test_done_activates_next`: task 1 reaches N → its line leaves the corner, task 4 shows, gate counter drops.
- `test_prebuilt_tasks_finish_and_slots_stay_in_range`: every task already at N → all done within 10 s; at every
  frame end FREE is 0..3 and the corner holds at most 3 task lines.
- `test_done_captions_queue`: tasks 1 and 2 done in the same frame → both Done captions reach `screen`, at least
  180 frames apart.
- `test_done_waits_for_strike_caption`: `set_timer(BUSY, 8)` then finish task 1 → its Done caption shows only after
  240 frames.
- `test_load_resends_plan`: finish task 1, `load()`, finish task 2 → `window` = Head, Lines, Done 1, Done 2 (in that
  order) and `screen` = Done 2.
- `test_clock_runs_through_attacks`: `set_timer("PRIV Truce", 10)` → after 10 s `screen` = "Truce over" label and
  CLOCK shows the A1 label; after attack 1's time `screen` = A1 Now, CLOCK shows A2; after attack 2, CLOCK gone.
- `test_ring_goes_when_gate_done`: E's ring stays until E's last task is done, then is deleted; N's ring stays.
- `test_found_by_dozer`: `owned` has only the dozer → the same plan starts.
- `test_other_difficulty_silent`: a Hard sim never runs Normal scripts (plan lines are Hard's).

- [ ] **Step 2: Run to see them fail**

Run: `python -I -m unittest tests.test_defense_scripts -v`
Expected: FAIL (`ModuleNotFoundError`).

- [ ] **Step 3: Write `tests/script_sim.py`, then `tools/defense_scripts.py` per the tables**

- [ ] **Step 4: Run the tests and the full suite**

Run: `python -I -m unittest discover -s tests -t .`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add tools/defense_scripts.py tests/script_sim.py tests/test_defense_scripts.py
git commit -m "Defense Checklist: map scripts for plan captions, live counts, Done captions and the top clock"
```

---

### Task 6: Dr. Thrax's plan (GC_ChemGeneral, 3 difficulties)

**Files:**
- Modify: `tools/defense_data.py` (`PLANS["maps\\GC_ChemGeneral\\GC_ChemGeneral.map"]`)
- Test: `tests/test_defense_data.py` (`test_real_plans_clean` now has a plan to check), new `test_chem_plan_shape`

**Interfaces:**
- Consumes: Task 3 types; `mapfile.waypoints`, `polygons`, `heightmap`, `iter_scripts`, `team_owners`;
  `patch_truce.HOLD` / `SHIFT` for which enemy clocks start at truce end.

Fixed by the user (spec 6.1); the map reading may not change these:
- Gates in attack order: `N` "North gate", `NW` "North-west gate", `E` "East gate".
- North: the Hand of Nurgle (missiles) is the hardest. North-west: the Kirov is the hardest. East: "easy army".

Starting task list (counts Easy / Normal / Hard by spec 6.4):

| # | Gate | Role | Count E/N/H | Reason | Fallback |
|---|---|---|---|---|---|
| 1 | N | anti_missile | 1 / 2 / 3 | Nurgle | hunt Nurgle |
| 2 | N | anti_tank | 1 / 2 / 3 | tanks | |
| 3 | NW | anti_air | 2 / 3 / 4 | Kirov | |
| 4 | E | anti_tank | 1 / 1 / 2 | tanks | |

The map reading adds a task only where Thrax's teams for that gate carry it (anti_infantry for infantry, detector
for stealth, a second anti_air if planes come with the North attack); the table stays within 4 to 8 tasks.

- [ ] **Step 1: Draw the map** — a PNG in the session scratchpad (not the repo): shaded heightmap,
  `PlayerArea`, `PlayerOuterPerimeter`, `GLAInnerPerimeter`, `GLAOuterPerimeter`, `Player_1_Start`, every waypoint
  path Thrax's attack scripts use. +y is north (checked in game, checklist item 7).
- [ ] **Step 2: Pick gate centres** where the ground route from Thrax's base enters `PlayerOuterPerimeter` in the
  N, NW and E directions (passable = playable and not a cliff). Use an existing area when it covers the gate;
  else radius 300.
- [ ] **Step 3: Read the attack times** per difficulty from Thrax's attack and production scripts (counting from
  the truce end for scripts in `patch_truce.HOLD`/`SHIFT`); deadlines = first arrival at the gate minus 60 s;
  `attacks` = only those on a clock, with kind and gate.
- [ ] **Step 4: Write the test `test_chem_plan_shape`**: 3 difficulties; gate keys `("N", "NW", "E")` in that
  order; first task at N; every NW task is anti_air or follows one; counts per difficulty never lower on a harder
  difficulty; `check_plan` empty for each.
- [ ] **Step 5: Fill `PLANS`, run** `python -I -m unittest tests.test_defense_data tests.test_defense_scripts -v`
  **and print each general's lines** (`python -I -c` over `resolve` + `window_lines`) to read them once.
  Expected: all pass; every line reads as a sensible order.
- [ ] **Step 6: Commit**

```bash
git add tools/defense_data.py tests/test_defense_data.py
git commit -m "Defense Checklist: Dr. Thrax's plan (North, North-west, East)"
```

---

### Task 7: Build it into Private Tweaks, document, install

**Files:**
- Modify: `build_private.py`, `tests/test_build.py`, `docs/private-tweaks-install.md`, `README.md` (Private
  Tweaks row only)

**Interfaces:**
- Consumes: `patch_defense`, `defense_strings`, `gate_diameters`, `DefenseMismatch`, `markers.gate_ini`,
  `gate_tga`, `GATE_TEXTURE`.
- Produces: `build_private.DEFENSE_PLAN = True`, `build_private.GATE_TGA = "Art\\Textures\\PRIV_GateRing.tga"`.

- [ ] **Step 1: Update `tests/test_build.py` (failing)**
  - `test_entries`: plus `GATE_TGA` when `DEFENSE_PLAN`.
  - `test_strings_cover_every_label`: also collect `DISPLAY_COUNTER` labels (param 1).
  - `test_marker_types_exist`: spawned-name prefixes include `"PRIV DP Ring "`; gate types defined in `MARKER_INI`.
  - `test_counter_budget`: every built map `len(counters_used(buf)) < 256`.
  - `test_defense_on_chem`: the built Chem map has `PRIV DP Start` and 36 `PRIV DP Find` scripts; the other 8 maps
    have none.
  - `test_switch_off`: with `DEFENSE_PLAN = False` (patch the module attribute) the Chem map has no `PRIV DP`
    script and no `GATE_TGA` entry.
- [ ] **Step 2: Run** `python -I -m unittest tests.test_build -v` — Expected: FAIL.
- [ ] **Step 3: Implement in `build_private.py`**: after `patch_strikes`, when `DEFENSE_PLAN`:
  `files[path] = patch_defense(path, files[path])`; merge `defense_strings(path)` into the strike strings before
  `map_str`; collect `gate_diameters`; append `gate_ini` to `MARKER_INI` and add `GATE_TGA`; catch
  `DefenseMismatch` in `main()` like the others; print `"  defense plan: GC_ChemGeneral"`; docstring line.
- [ ] **Step 4: Run the full suite and build**

Run: `python -I -m unittest discover -s tests -t .` then `python -I build_private.py`
Expected: all pass; "Wrote ...\dist\!!!ChaosPrivateTweaks.gib".

- [ ] **Step 5: Docs.** `docs/private-tweaks-install.md`: a "Defense plan (Phase 1: Dr. Thrax)" section with what
  the player sees, the plan per difficulty and the reason for each task, the 12 generals' buildings, how to change
  a plan, and the 10-item in-game checklist from spec 8 plus a Results heading. README: one sentence in the Private
  Tweaks row. Stage only our README hunk (write the hunk to a patch file, `git apply --cached`).
- [ ] **Step 6: Commit**

```bash
git add build_private.py tests/test_build.py docs/private-tweaks-install.md
git apply --cached <our README hunk patch>
git commit -m "Private Tweaks: Defense Checklist on Dr. Thrax's mission"
```

- [ ] **Step 7: Install (ask the user first: it closes the game and GenLauncher).** Copy the new archive over
  `<game>\GLM\Shockwave Chaos Mod\Addons\Chaos Private Tweaks\1\!!!ChaosPrivateTweaks.gib` (keep a dated backup),
  check the sha256 matches `dist\`, update the memory notes, and hand the user the checklist.

---

## After Phase 1

The user's in-game test settles the window width, line length, gate names, the ring and the north direction. Then
Phase 2 (the other 8 maps) gets its own plan, after asking the user per map where the attacks come from (spec 6.1).
