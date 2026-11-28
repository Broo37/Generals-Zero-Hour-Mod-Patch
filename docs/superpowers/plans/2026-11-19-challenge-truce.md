# Challenge Truce Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a 20-minute truce to all 9 Generals Challenge maps in `!!!ChaosPrivateTweaks.gib`.

**Architecture:** A new writer module encodes Script chunks and inserts them at the top of a
map's first ScriptList. It adds missing name-table entries and fixes the size fields of
the enclosing chunks. A truce patch module holds per-map data and does two things:
it switches the held scripts off with fixed-size edits, and it inserts three scripts:
`PRIV Truce Start`, `PRIV Truce Keep` and `PRIV Truce End`. `build_private.py` runs the
money patch first, then the truce patch.

**Tech Stack:** Python 3 standard library, unittest (`python -I -m unittest discover -s tests -t .`).

**Spec:** `docs/superpowers/specs/2026-11-19-challenge-truce-design.md`

## Global Constraints

- Truce length: `TRUCE_SECONDS = 1200`, the same on every difficulty.
- Relations: `1` = neutral at the start, `0` = enemies at the end, set in both
  directions for every enemy side.
- Enemy sides are exactly those in `tests/test_patch_money.py::test_every_enemy_gets_a_set`.
- Changes reach only the 9 challenge maps; Chaos's archive is only read.
- A mismatch with the expected map content aborts the build before anything is written.
- Not a git repo: no commits. The ledger lives in `.superpowers/sdd/2026-11-19-challenge-truce/progress.md`.

## Ruling made while planning (differs from the spec's table)

- A repeating **`PRIV Truce Keep`** script (every 1 s, condition true) re-applies
  `PLAYER_DISABLE_UNIT_CONSTRUCTION` and the neutral relations for every enemy. Why: on
  several maps, scripts that are not held switch production back on during the first 20
  minutes (Granger's `Turn Everything On`, Kwai's can-build chain). End disables Keep,
  then enables construction for every enemy on **every** map. This is safe because no
  map keeps production off at the start: Leang's only disable is the overbuild guard.
  So the spec's "Production at minute 20" column becomes "truce end" for all 9 maps,
  and the hold list drops scripts whose only job is switching production on.

## Review Focus

1. A held script that some other, non-held script enables before minute 20. The hold
   then leaks and that attack comes early.
2. Fixed-target powers (`NAMED_FIRE_SPECIAL_POWER_AT_WAYPOINT`) on timers that the
   hold list doesn't cover.
3. Inserted chunk bytes the engine would reject: wrong version, wrong param type, or a
   name-table id clash.
4. Script ordering in the first frame: Start must run before Keep and End.
5. Breaking the money patch: offsets change after the insert, so money must be patched first.

---

### Task 1: Read conditions and full params in `tools/mapfile.py`

**Files:** Modify `tools/mapfile.py`; Test `tests/test_mapfile.py`

**Produces:**
- `Param.real_value: float = 0.0` and `Param.str_value: str = ""`
- `Script.conditions: list[list[Action]]`, one list per OrCondition, holding Condition entries
- `Script.oneshot`, `Script.delay`
- `Script.chunk_start`, `Script.chunk_end`: the absolute range of the chunk header and data

Steps:
- [ ] Write `test_conditions_and_params`. On Thrax, `GC - EscalationTimer` must have:
  - conditions `[[FLAG]]`;
  - `delay == 12`;
  - action 0 is `INCREMENT_COUNTER`, and its params include `str_value == '_ESCALATION'`.
- [ ] Run it and check it fails.
- [ ] Implement. Run the full suite: GREEN.

### Task 2: Script writer `tools/mapwrite.py`

**Produces:**
- `encode_script(m: MapFile, name: str, conditions: list[tuple[str, list]], actions: list[tuple[str, list]], *, oneshot: bool, delay: int) -> bytes`
  - It returns a whole Script chunk: header plus data.
  - A param value is a `str` (string), `int` (int field) or `float` (real field).
  - The param types come from `SPEC`.
- `insert_scripts(buf: bytes, chunks: list[bytes], new_names: list[str]) -> bytes`
  - It adds the missing names to the name table, then inserts the chunks at the start of
    the first ScriptList.
  - It adds `len` to the size fields of the ScriptList, PlayerScriptsList and SidesList chunks.
- `ensure_names(buf, names) -> (buf, MapFile)`
  - It appends the missing names with id = max id + 1 and updates the count at offset 4.
- `SPEC`: a table of (type number, param types) for each name:
  - Conditions: `CONDITION_TRUE` (3, []), `TIMER_EXPIRED` (4, [4]).
  - Actions:
    - `PLAYER_RELATES_PLAYER` (86, [11, 11, 19])
    - `PLAYER_DISABLE_UNIT_CONSTRUCTION` (64, [11])
    - `PLAYER_ENABLE_UNIT_CONSTRUCTION` (67, [11])
    - `SET_MILLISECOND_TIMER` (20, [4, 1])
    - `ENABLE_SCRIPT` (8, [2])
    - `DISABLE_SCRIPT` (9, [2])
- Encoding: name key = `(toc_id << 8) | 3`; chunk versions: Script 2, OrCondition 1,
  Condition 4, ScriptAction 2.
- Script flags: active 1, all three difficulties 1, subroutine 0, empty comments.

Tests (`tests/test_mapwrite.py`, every map):
- [ ] `test_spec_matches_maps`: every SPEC entry that already appears in a map has the
  same type number and param types.
- [ ] `test_insert_round_trip`: after inserting a test script with each action, the map
  holds the original scripts in the same order with the same names and actions, plus the
  new script first. It reads back with the given names, values, `oneshot` and `delay`,
  and the chunk walk ends exactly at the end of the file.
- [ ] `test_missing_name_added`: on Thrax, `PLAYER_DISABLE_UNIT_CONSTRUCTION` is added
  to the name table once, and its id is unique.
- [ ] RED → implement → GREEN, then run the full suite.

### Task 3: Truce patch `tools/patch_truce.py`

**Produces:**
- `TRUCE_SECONDS = 1200`
- `ENEMIES: dict[path, list[side]]`
- `HOLD: dict[path, list[(side, script)]]`
- `class TruceMismatch(Exception)`
- `patch_truce(path: str, buf: bytes) -> bytes`: checks first and raises
  `TruceMismatch` listing every problem.

The three inserted scripts:
- **Start** (once, `CONDITION_TRUE`):
  - relations set to 1 in both directions for every enemy;
  - `SET_MILLISECOND_TIMER('PRIV Truce', 1200.0)`.
- **Keep** (repeating, delay 1, `CONDITION_TRUE`):
  - relations set to 1 for every enemy;
  - `PLAYER_DISABLE_UNIT_CONSTRUCTION(E)` for every enemy.
- **End** (once, `TIMER_EXPIRED('PRIV Truce')`):
  - `DISABLE_SCRIPT('PRIV Truce Keep')`;
  - relations set to 0 in both directions;
  - `PLAYER_ENABLE_UNIT_CONSTRUCTION(E)`;
  - `ENABLE_SCRIPT(h)` for each held script.

HOLD content: the spec table minus the production-only scripts. The implementer
confirms each entry in the dump and records any it drops or adds as a ruling.

Tests (`tests/test_patch_truce.py`, every map, built on top of the money-patched map):
- [ ] `test_truce_scripts_first`: the first three scripts of the map are Start, Keep and
  End, with the conditions and actions above.
- [ ] `test_enemies_neutral_then_enemy`: for every enemy, Start sets 1 in both
  directions, End sets 0 in both directions, and Keep disables construction.
- [ ] `test_held_scripts_off_and_reenabled`: each held script is active in the
  original, inactive in the output, and named exactly once by an `ENABLE_SCRIPT` in End.
- [ ] `test_no_leak`: no script outside the truce trio does `ENABLE_SCRIPT` on a held
  script unless that script is itself held or only enabled from held scripts. Check one
  level deep.
- [ ] `test_money_kept`: the money invariant from `test_patch_money` still holds on the output.
- [ ] `test_rejects_already_patched`: patching the output again raises `TruceMismatch`.
- [ ] RED → implement → GREEN, then run the full suite.

### Task 4: Build, docs, install

- [ ] `build_private.build` calls `patch_truce` after `patch_map`. Add a check to
  `test_build`: every built map has `PRIV Truce Start` as its first script.
- [ ] Rebuild, dump the 9 built maps, and eyeball the three scripts plus the held flags.
- [ ] Add a truce section to `docs/private-tweaks-install.md`.
- [ ] Install via UAC, then check the hash.
