# Challenge Money Rules Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** On all 9 challenge maps the player starts with $50k, each enemy AI with exactly $30k, enemy refills are off, and Granger's drop-zone cash is $500 per 25 s. Everything ships in `!!!ChaosPrivateTweaks.gib`.

**Architecture:**
- `tools/mapfile.py` gains side-aware script iteration and action type/key offsets.
- A new `tools/patch_money.py` holds one checked patch table per map, with three fixed-size operations:
  - switch a script off
  - change an int param
  - turn a GIVE into a SET (type id + name key copied from an existing `PLAYER_SET_MONEY` in the same map)
- It replaces `tools/patch_thrax.py`.
- `build_private.py` patches and ships all 9 maps.

**Tech Stack:** Python 3.14 standard library, `unittest`.

**Spec:** `docs/superpowers/specs/2026-11-18-challenge-money-design.md`

## Global Constraints

- Read Chaos's archives only; `rg` only, never grep; run Python with `-I`; no git.
- Run tests with `python -I -m unittest discover -s tests -t .`
- Human player names: `ThePlayer`, `<Local Player>`. Every other money target is an enemy AI. `<This Player>` means the script's owning side.
- Values: player `50000`, enemy start `30000`, Granger drop `500`.
- The Thrax mission's Scourge/laser INI and Townes's Rail Artillery INI are unchanged.

## Patch tables (side | script | operation)

Notation:
- `off` = active flag 1→0
- `#i=v` = action i, param 1: old → new
- `#i→SET v` = action i becomes `PLAYER_SET_MONEY` with value v

| Map | Edits |
|---|---|
| GC_ChemGeneral | SkirmishGLA `GLA - Give Starting Money` #0→SET 30000 (was GIVE 500000); `DOSH` off; ThePlayer `Give Money - EASY/MEDIUM/HARD` #0 16000/13000/10000→50000 |
| GC_NukeGeneral | AIOpponent `Grant +50k Starting Funds` #0→SET 30000 (was GIVE 50000); `Give AI Extra $` #0 100000→0; `Give AI Streaming $` off; ThePlayer `Give Player $_EASY/_NORM/_HARD` #0 16000/13000/10000→50000 |
| GC_DemolitionGeneral | (neutral) `Mission Cash Setup EASY/NORMAL/HARD` #0 200000/350000/500000→30000 and #1 18000/16000/13000→50000; AIOpponent `Setup Both AI DOSH` #0 300000→0 and #1→SET 30000 (was GIVE 300000, AIOpponentNorth); `DOSH` off; `MOAR DOSH` off |
| GC_TankGeneral | ThePlayer `Give_Player $_EASY/_NORM/_HARD` #0 20000/18000/15000→50000; AIOpponent `Give_AI Starting Resources` #0 500000→30000; `Give_AI Emergency Resources_Set` off |
| GC_Stealth | (neutral) `Set - FLAG_GAME_ON` #1 and #2 50000→30000; `Give AI Extra $` #0 and #1 120000→0; `Player_Staring Cash - EASY/MEDIUM/HARD` #0 16000/13000/10000→50000 |
| GC_LaserGeneral | PlyrAmericaLaserGeneral `Upgrades` #2→SET 30000 (was GIVE 7500); `If Player Has No Money` and `… A1, A2, A3, B1, B3, C1, C2, C3, D1, D2` off; `Setup Docks E` #2, `Setup Docks N` #0, `Setup Docks H` #2: 16000/13000/10000→50000 |
| GC_SuperWeaponsGeneral | (neutral) `Give AI Extra $` #0→SET 30000 (was GIVE 125000); `Player_Staring Cash - EASY/MEDIUM/HARD` #0 16000/13000/10000→50000 |
| GC_ChinaBoss | ThePlayer `Setup supply money (E)/(N)/(H)` #0 100000/200000/300000→30000 and #1 16000/13000/10000→50000; PlyrBossGeneral `Unlimited Cash` off |
| GC_AirGeneral | AirGen_Grainger `USA Give AI money to cover bug` #0→SET 30000 (was GIVE 20000); `USA Supply Drop - Cash Cheat` #0 5000→500; `USA AI Bonus Defcon 5/4/2` off; ThePlayer `Give Player $_EASY/_MEDIUM/_HARD` #0 20000/16000/13000→50000 |

## Review Focus

1. **Duplicate script names across sides** (Leang `Unlimited Cash` exists on PlyrBossGeneral and PlyrLedgeArtillery). Lookups must use side + name and require exactly one match. (Task 1 test.)
2. **A GIVE turned into SET** must copy that map's own SET type id and name key, never a hard-coded or cross-map number. (Task 2 test.)
3. **Order independence:** where an enemy has both a SET and a GIVE at start, the GIVE becomes 0, so any execution order ends at 30000. (Task 2 invariant test.)
4. **A Chaos update or an already-patched input** stops the whole build with nothing written. (Task 2 / Task 3 tests.)
5. **The uncompressed-map risk now applies to 9 maps.** It's still checked in game; the Thrax test covers it first.

---

### Task 1: Side-aware map reader

**Files:**
- Modify: `tools/mapfile.py`
- Test: `tests/test_mapfile.py` (add tests)

**Interfaces:**
- `Script` gains `side: str`. Sides use `playerName`; an empty name becomes `"(neutral)"`, matching the dumps.
- `Action` gains:
  - `type_offset: int`
  - `type_value: int`
  - `key_value: int` (raw i32 at `type_offset + 4`)
- New `iter_scripts(buf) -> list[Script]`.
- `find_scripts` keeps its behavior, built on `iter_scripts`.

- [ ] **Step 1:** Add the tests:
  - `test_sides`: the Leang map yields two `Unlimited Cash` scripts with sides `PlyrBossGeneral` and `PlyrLedgeArtillery`;
  - the Thrax `DOSH` side is `SkirmishGLA`;
  - `test_action_type_offsets`: for a Thrax SET action, `struct.unpack_from("<ii", buf, a.type_offset) == (a.type_value, a.key_value)`.
- [ ] **Step 2:** Run the tests. Expected: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run the tests. Expected: OK, and the old tests still pass.

### Task 2: Money patcher for 9 maps

**Files:**
- Create: `tools/patch_money.py`
- Create: `tests/test_patch_money.py`
- Delete: `tools/patch_thrax.py`, `tests/test_patch_thrax.py`

**Interfaces:**
- `class PatchMismatch(Exception)`
- `MAPS: dict[str, list[Op]]`, keyed by archive path (for example `maps\GC_ChemGeneral\GC_ChemGeneral.map`)
- `patch_map(path: str, buf: bytes) -> bytes`

- [ ] **Step 1:** Write the tests, for every map in `MAPS` (skip if the Chaos archive is missing):
  - **(a) Invariant over all active scripts** after the patch:
    - every human SET = 50000;
    - every enemy SET = 30000;
    - every enemy GIVE = 0, except Granger's `USA Supply Drop - Cash Cheat` = 500.
  - **(b) Byte scope:** only bytes inside the table's targets changed, the length is the same, and the script count is the same.
  - **(c) Already patched:** `patch_map(path, patch_map(path, buf))` raises `PatchMismatch`.
  - **(d) Converted actions** have the same `(type_value, key_value)` as an original SET action in that map.
  - **Plus:** Leang `Unlimited Cash` on PlyrLedgeArtillery stays exactly as Chaos had it.
- [ ] **Step 2:** Run the tests. Expected: FAIL.
- [ ] **Step 3:** Implement. Check every op first and collect all problems, then apply.
- [ ] **Step 4:** Run the tests. Expected: OK.

### Task 3: Build all maps

**Files:**
- Modify: `build_private.py`, `tests/test_build.py`, `docs/private-tweaks-install.md`

- [ ] **Step 1:** Update `test_build`:
  - the archive has 9 maps + 2 map.ini = 11 entries;
  - each map's invariant from Task 2 holds;
  - the mismatch case writes nothing.
- [ ] **Step 2:** Run it. Expected: FAIL.
- [ ] **Step 3:** Implement. Print a per-map summary.
- [ ] **Step 4:** Run the full suite, then `python -I build_private.py`. Expected: all OK.
- [ ] **Step 5:** Final review by a fresh reviewer, then install with one UAC prompt and a hash check.
