# Thrax Mission Tweaks Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a private GenLauncher add-on for Shockwave Chaos v49. On the Dr. Thrax challenge map it halves Scourge damage, removes Thrax's infinite money, sets starting money to $50,000, and gives China ECM Tanks and GLA Quads a missile-killing laser.

**Architecture:**
- A Python build script reads Chaos's `!Shw_Challenge.gib` (read-only) and takes out `GC_ChemGeneral.map` and `map.ini`.
- It byte-patches five fixed-size script values in the map and writes it uncompressed.
- It appends our INI overrides to Chaos's `map.ini`.
- It packs both into `dist\!!!ThraxPrivate.gib`, which loads before `!Shw_Challenge` because its name sorts first.

**Tech Stack:** Python 3.14 standard library only. Tests use `unittest`, since pytest is not installed.

**Spec:** `docs/superpowers/specs/2026-11-18-thrax-mission-tweaks-design.md`

## Global Constraints

- Never write to Chaos's own files. Read `GLM\Shockwave Chaos Mod\49\*.gib` only.
- Changes apply to the Thrax mission only (`maps\GC_ChemGeneral\`). No global INI changes. The user said "on everywhere wait my call".
- Search text with `rg` or the Grep tool only, never `grep`/`egrep`/`fgrep`/`git grep`. Put this rule in every subagent prompt.
- Run Python that reads extracted game files with `python -I`.
- This folder is not a git repo, so there are no commit steps. Do not `git init` unless the user asks.
- Game folder (Z): `C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour`
- Chaos challenge archive: `Z\GLM\Shockwave Chaos Mod\49\!Shw_Challenge.gib`. Archive paths inside it: `maps\GC_ChemGeneral\GC_ChemGeneral.map`, `maps\GC_ChemGeneral\map.ini`.
- Output archive name: `!!!ThraxPrivate.gib`. Add-on folder: `Z\GLM\Shockwave Chaos Mod\Addons\Thrax Private Tweaks\1\`.
- Existing working reader code to copy from (scratchpad, may be wiped): `C:\Users\admin\AppData\Local\Temp\claude\88c88bbb1a10cc66\5d5f94d3-825f-46aa-8e25-8adb933cee88\scratchpad\tools\mapdump.py` and `bigextract.py`.
  - The map format is described in their docstrings and code: `EAR\0` + u32 + RefPack, a `CkMp` TOC, chunk header `<IHi`, Script v2, Condition v4, Action v2 with name keys.

## Review Focus

1. **Chaos updates the map:** a script is renamed or a value differs. The build must stop with a message naming the script and the found vs expected value, and write nothing. (Task 3 test.)
2. **The build is run on an already-patched map:** money already 50000, DOSH already off. It must stop with the same clear mismatch message, never double-patch. (Task 3 test.)
3. **Chaos's original `map.ini` text is lost or reordered** when we append. The output must start with Chaos's exact bytes, then ours. (Task 4 test.)
4. **Our archive loses to Chaos's:** the mission plays with $10k cash, so the name sorted wrong. This is caught only in game (Task 6 checklist).
5. **The game refuses an uncompressed map, or the laser has no beam origin** on the ECM/Quad models (they lack the Avenger's `LazerSpot01` bone). Both are caught in game (Task 6).
   - Fallback for the map: add a literal-only RefPack encoder. Control bytes 0xE0–0xFB carry 4–112 literal bytes each; 0xFC–0xFF end the stream with 0–3 literals.

---

### Task 1: BIG archive read/write

**Files:**
- Create: `tools/bigfile.py`
- Test: `tests/test_bigfile.py`

**Interfaces:**
- Produces:
  - `read_entries(path: str) -> list[tuple[str, int, int]]` returns (name, offset, size).
  - `read_file(path: str, name: str) -> bytes` matches names case-insensitively and raises `KeyError` if missing.
  - `write_big(path: str, files: dict[str, bytes]) -> None`

- [ ] **Step 1: Write failing tests**
  - `test_roundtrip`: `write_big` to a temp dir with `{"maps\\a\\x.map": b"abc", "maps\\a\\map.ini": b"\r\nhi"}`. Then `read_entries` returns both names, and `read_file` returns the exact bytes.
  - `test_header`: written file starts with `b"BIGF"`; bytes 4–8 (LE) equal the file length; bytes 8–12 (BE) equal 2; bytes 12–16 (BE) equal the offset of the first file's data.
  - `test_reads_chaos_archive`: skip if the Chaos gib is missing. `read_file(chaos_gib, "maps\\GC_ChemGeneral\\map.ini")` starts with `b";---"`.
- [ ] **Step 2:** Run `python -I -m unittest tests.test_bigfile -v` from the project root. Expected: FAIL (ImportError).
- [ ] **Step 3: Implement** the three functions. Format: magic `BIGF`, LE u32 archive size, BE u32 count, BE u32 header size (= first data offset); then per entry a BE u32 offset, BE u32 size and a NUL-terminated latin-1 name; then the data in entry order.
- [ ] **Step 4:** Rerun. Expected: 3 tests OK.

### Task 2: Map reader with byte offsets

**Files:**
- Create: `tools/mapfile.py`, copying `refpack_decompress`, `load_map`, `Reader` and `MapFile` from scratchpad `mapdump.py`.
- Test: `tests/test_mapfile.py`

**Interfaces:**
- Produces:
  - `decompress_map(raw: bytes) -> bytes`, which leaves raw `CkMp` bytes unchanged.
  - `find_scripts(buf: bytes) -> dict[str, Script]`
  - `@dataclass Script: name: str; active_offset: int; active: int; actions: list[Action]`
  - `@dataclass Action: name: str; params: list[Param]`
  - `@dataclass Param: ptype: int; int_value: int; int_offset: int`, where `int_offset` is the absolute offset of the param's i32 in `buf`. Coord params use `int_offset=-1`.
  - It raises `ValueError` if a script name appears twice.

- [ ] **Step 1: Write failing tests.** Skip if the Chaos gib is missing. Load the map with `bigfile.read_file` + `decompress_map`, then check:
  - `scripts["DOSH"].active == 1`
  - `scripts["DOSH"].actions[0].name == "PLAYER_GIVE_MONEY"` and its `params[1].int_value == 50000`
  - `scripts["GLA - Give Starting Money"].actions[0].params[1].int_value == 500000`
  - `scripts["Give Money - EASY"]` / `MEDIUM` / `HARD`: `actions[0].name == "PLAYER_SET_MONEY"` and `params[1].int_value` == 16000 / 13000 / 10000
  - For each Param above, `struct.unpack_from("<i", buf, p.int_offset)[0] == p.int_value`
  - `buf[scripts["DOSH"].active_offset] == 1`
- [ ] **Step 2:** Run `python -I -m unittest tests.test_mapfile -v`. Expected: FAIL.
- [ ] **Step 3: Implement.** Walk SidesList → PlayerScriptsList → ScriptList → Script/ScriptGroup as `mapdump.dump_sides` does. Record `active_offset` as the reader position right after the four strings. Record each non-coord param's offset right after reading its type. Collect only `ScriptAction` actions, not `ScriptActionFalse`.
- [ ] **Step 4:** Rerun. Expected: OK.

### Task 3: Thrax map patcher

**Files:**
- Create: `tools/patch_thrax.py`
- Test: `tests/test_patch_thrax.py`

**Interfaces:**
- Consumes: `find_scripts`, `decompress_map` (Task 2)
- Produces:
  - `class PatchMismatch(Exception)`
  - `patch_map(buf: bytes) -> bytes`, which takes a decompressed map and returns an uncompressed patched copy of the same length.
  - `PATCHES` holds these exact values:

| Script | Target | Expected | New |
|---|---|---|---|
| `DOSH` | active byte | 1 | 0 |
| `GLA - Give Starting Money` | action 0 `PLAYER_GIVE_MONEY` param 1 | 500000 | 50000 |
| `Give Money - EASY` | action 0 `PLAYER_SET_MONEY` param 1 | 16000 | 50000 |
| `Give Money - MEDIUM` | same | 13000 | 50000 |
| `Give Money - HARD` | same | 10000 | 50000 |

- [ ] **Step 1: Write failing tests** (skip if the Chaos gib is missing):
  - `test_values_after_patch`: re-run `find_scripts` on the output. DOSH active == 0; the four money params == 50000.
  - `test_only_target_bytes_change`: every byte offset where input and output differ lies inside the 4 money int ranges or the DOSH active byte. Output length == input length.
  - `test_still_parses`: `MapFile` chunk walk over the output gives the same script count as the input (381).
  - `test_rejects_already_patched`: `patch_map(patch_map(buf))` raises `PatchMismatch`, and the message contains `"GLA - Give Starting Money"` and `"500000"`.
  - `test_rejects_missing_script`: replace the bytes `b"DOSH"` in the buffer with `b"DOSX"`. `patch_map` raises `PatchMismatch` mentioning `"DOSH"`.
- [ ] **Step 2:** Run `python -I -m unittest tests.test_patch_thrax -v`. Expected: FAIL.
- [ ] **Step 3: Implement.** Check every patch first and collect all mismatches into one `PatchMismatch`. Only then apply them to a `bytearray`.
- [ ] **Step 4:** Rerun. Expected: 5 tests OK.

### Task 4: Mission INI additions

**Files:**
- Create: `mods/thrax-private/map_additions.ini`
- Create: `tools/mapini.py`
- Test: `tests/test_mapini.py`

**Interfaces:**
- Produces: `merge_map_ini(chaos_ini: bytes, additions: bytes) -> bytes`. It returns `chaos_ini` + `b"\r\n\r\n"` + `additions`, with additions converted to CRLF.

`map_additions.ini` contents:
- **Header:** `; ==== Thrax Private Tweaks (added on top of Chaos map.ini) ====`
- **Scourge damage:** three partial Weapon blocks, each with only `PrimaryDamage` and `SecondaryDamage`:
  - `Chem_SCUDLauncherGun` 63.0 / 13.0
  - `Chem_SCUDLauncherGunPlusOne` 75.0 / 25.0
  - `Chem_SCUDLauncherGunPlusTwo` 100.0 / 40.0
- **New weapon `PrivAntiMissileLaser`:** copy every field of Chaos `Weapon AvengerPointDefenseLaserOne` (Weapon.ini lines 1145–1161) except `LaserBoneName`:
  - PrimaryDamage 100.0, PrimaryDamageRadius 0.0, AttackRange 100.0
  - DamageType LASER, DeathType LASERED, WeaponSpeed 999999.0, DelayBetweenShots 333
  - ClipSize 0, ClipReloadTime 0, AcceptableAimDelta 180
  - AntiSmallMissile Yes, AntiProjectile Yes
  - LaserName AvengerPointDefenseLaserBeam, FireFX WeaponFX_AvengerPointDefenseLaser
- **Laser on units:** for each of these 9 objects, add one block:
  - ECM Tanks: `ChinaTankECM`, `Infa_ChinaTankECM`, `Nuke_ChinaTankECM`, `Spec_ChinaTankECM`, `Tank_ChinaTankECM`
  - Quads: `GLAVehicleQuadCannon`, `Demo_GLAVehicleQuadCannon`, `Slth_GLAVehicleQuadCannon`, `Salv_GLAVehicleQuadTank`
  - Leave out `Chem_GLAVehicleQuadCannon` and `CINE_GLAVehicleQuadCannon`.
  - The block uses the same `AddModule` syntax as Chaos's own map.ini (line 123):

```ini
Object ChinaTankECM
  AddModule
    Behavior = PointDefenseLaserUpdate ModuleTag_PrivAntiMissile
      WeaponTemplate        = PrivAntiMissileLaser
      PrimaryTargetTypes    = BALLISTIC_MISSILE SMALL_MISSILE
      ScanRate              = 0
      ScanRange             = 200.0
      PredictTargetVelocityFactor = 1.0
    End
  End
End
```

- [ ] **Step 1: Write failing tests:**
  - `test_merge_keeps_chaos_first`: `merge_map_ini(b"A\r\n", b"B\nC")` == `b"A\r\n\r\n\r\nB\r\nC"`.
  - `test_additions_content`: with the file read as text:
    - `rg`-style regex finds exactly these Object names, and `Chem_GLAVehicleQuadCannon` is absent;
    - each of the 3 Scourge weapons has the exact damage pair above;
    - `LaserBoneName` is absent;
    - every `Object`/`Weapon`/`AddModule`/`Behavior` opener has a matching `End`, so the count of openers equals the count of `End` lines.
- [ ] **Step 2:** Run `python -I -m unittest tests.test_mapini -v`. Expected: FAIL.
- [ ] **Step 3:** Write the INI file and `merge_map_ini`.
- [ ] **Step 4:** Rerun. Expected: OK.

### Task 5: Build script

**Files:**
- Create: `build_thrax.py`
- Test: `tests/test_build.py`

**Interfaces:**
- Consumes: Tasks 1–4
- Produces: `build(chaos_gib: str, out_path: str) -> None`
  - Its CLI is `python -I build_thrax.py [--out dist\!!!ThraxPrivate.gib]`.
  - It prints the five patched values and the output path.
  - On `PatchMismatch` it exits with code 1 and writes nothing.

- [ ] **Step 1: Write failing test** `test_build_end_to_end` (skip if the Chaos gib is missing). Build into a temp dir, then:
  - the archive has exactly the 2 entries `maps\GC_ChemGeneral\GC_ChemGeneral.map` and `maps\GC_ChemGeneral\map.ini`;
  - `find_scripts` on the map entry shows DOSH active 0;
  - the map.ini entry starts with Chaos's original bytes and contains `PrivAntiMissileLaser`.
- [ ] **Step 2:** Run `python -I -m unittest tests.test_build -v`. Expected: FAIL.
- [ ] **Step 3: Implement** `build`. The map is stored uncompressed (raw `CkMp`).
- [ ] **Step 4:** Run the full suite with `python -I -m unittest discover -s tests -v`. Expected: all OK. Then run `python -I build_thrax.py`. Expected: prints the 5 values and `dist\!!!ThraxPrivate.gib`.

### Task 6: Install and test in game

**Files:**
- Create: `Z\GLM\Shockwave Chaos Mod\Addons\Thrax Private Tweaks\1\!!!ThraxPrivate.gib`, copied from `dist\`. This needs permission to write under Program Files.
- Create: `docs/thrax-private-install.md` with these steps for the user.

- [ ] **Step 1:** Copy the archive into the add-on folder.
- [ ] **Step 2: Register it in GenLauncher.**
  - First choice: the user adds it with GenLauncher's own add-on UI.
  - Fallback: GenLauncher closed, back up `Z\.GenLauncherFolder\GenLauncherCfg.yaml`, then add an entry copying the existing `Ctrl Bar Pro` entry with `Name: Thrax Private Tweaks`, `Version: 1`, `DependenceName: Shockwave Chaos Mod`.
- [ ] **Step 3: User checklist** (Generals Challenge → Thrax, Hard):
  1. Your cash shows $50,000 at the start. If it shows $10,000, Chaos's map is still winning: rename the archive and retest.
  2. The map loads at all. If it doesn't, apply the Review Focus #5 RefPack fallback.
  3. A Scourge needs about twice as many volleys to destroy the same building.
  4. An ECM Tank or Quad near a building zaps Scourge rockets, and a beam is visible.
  5. Later in the game, Thrax's attacks thin out but don't stop completely.
- [ ] **Step 4:** Record the results in `docs/thrax-private-install.md`, along with anything to tune (for example Thrax's $50k start).
