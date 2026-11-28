# Townes Mission Tweaks Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a Rail Artillery range cut (600 → 350) to the Townes mission and ship it together with the Thrax tweaks in one add-on, `!!!ChaosPrivateTweaks.gib`.

**Architecture:**
- New file `mods/townes-private/map_additions.ini` is appended to Chaos's `maps\GC_LaserGeneral\map.ini` using the existing `merge_map_ini`.
- `build_thrax.py` becomes `build_private.py`. It writes the Thrax map + map.ini and the Townes map.ini into one archive.

**Tech Stack:** Python 3.14 standard library, `unittest`.

**Spec:** `docs/superpowers/specs/2026-11-18-townes-mission-tweaks-design.md`

## Global Constraints

- Everything in the previous plan's constraints still applies: read-only access to Chaos's archives; `rg` only, never grep; run Python with `-I`; no git.
- Run tests with `python -I -m unittest discover -s tests -t .`
- Townes archive path: `maps\GC_LaserGeneral\map.ini`.
- Range value `350.0` goes on exactly `Lazr_ArtillaryRailgun`, `Lazr_ArtillaryRailgun_Infantry` and `Lazr_ArtillaryRailgun_Building`.
- Output: `dist\!!!ChaosPrivateTweaks.gib`. Add-on folder: `GLM\Shockwave Chaos Mod\Addons\Chaos Private Tweaks\1\`.

## Review Focus

1. Chaos's Townes map.ini must stay byte-for-byte first in our copy. (Task 2 build test.)
2. The old `dist\!!!ThraxPrivate.gib` and the installed `Thrax Private Tweaks` folder must not linger next to the new add-on, or two copies of the Thrax map would be loaded. (Task 2 install step.)

---

### Task 1: Townes INI additions

**Files:**
- Create: `mods/townes-private/map_additions.ini`
- Create: `tests/test_townes_ini.py`

- [ ] **Step 1:** Write `test_townes_ini.py`:
  - exactly 3 `Weapon` blocks, named as in Global Constraints;
  - each block has exactly one field, `AttackRange = 350.0`;
  - no `Object` blocks;
  - the number of `Weapon` openers equals the number of `End` lines.
- [ ] **Step 2:** Run the test. Expected: FAIL (file missing).
- [ ] **Step 3:** Write the INI with a header comment and the 3 blocks.
- [ ] **Step 4:** Run the test. Expected: OK.

### Task 2: One build for all missions

**Files:**
- Rename: `build_thrax.py` → `build_private.py`
- Modify: `tests/test_build.py`, `docs/thrax-private-install.md` (rename it to `docs/private-tweaks-install.md`)

**Interfaces:**
- `build(chaos_gib: str, out_path: str) -> None` keeps its signature and writes 3 entries.
- The default output is `dist\!!!ChaosPrivateTweaks.gib`.

- [ ] **Step 1:** Update `test_build.py` to import `build_private`:
  - the entry names equal `{Thrax map, Thrax map.ini, "maps\\GC_LaserGeneral\\map.ini"}`;
  - the Townes map.ini starts with Chaos's bytes and contains `Lazr_ArtillaryRailgun_Building`;
  - the existing Thrax assertions are kept.
- [ ] **Step 2:** Run it. Expected: FAIL (no `build_private`).
- [ ] **Step 3:** Do the rename and add the Townes entry. Delete `dist\!!!ThraxPrivate.gib`.
- [ ] **Step 4:** Run the full suite (expected all OK), then `python -I build_private.py`.
- [ ] **Step 5: Install** (one UAC prompt):
  - copy the new archive into the `Chaos Private Tweaks` add-on folder;
  - remove the `Thrax Private Tweaks` folder (our own earlier copy);
  - check the installed file's hash matches the build.
