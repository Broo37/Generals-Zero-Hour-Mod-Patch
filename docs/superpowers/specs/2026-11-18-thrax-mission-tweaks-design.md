# Thrax mission tweaks (Shockwave Chaos v49) — design

Date: 2026-11-18. Status: waiting for approval.

## Intent

A private tweak to the Dr. Thrax Generals Challenge mission (`maps\GC_ChemGeneral`) in Shockwave Chaos v49.
The user keeps losing their base to Thrax's Scourge rocket trucks, and Chaos gives Thrax effectively
infinite money. The goal is a Thrax fight the user can win by playing well, not a pushover.
The mod is for personal use only and will not be published.

## Goals

1. **Weaker Scourge on this mission.** Halve the rocket damage at all three salvage-crate levels.
   Range, health, speed and reload stay as they are.
2. **No infinite money for Thrax.** Switch off Chaos's `DOSH` script (+$50,000 every second while he has
   at least $10,000). Lower his starting money from $500,000 to $50,000.
3. **Player starts with $50,000** on Easy, Normal and Hard (now $16,000 / $13,000 / $10,000).
4. **China and GLA can shoot down missiles on this mission.** Give every general's China ECM Tank and GLA
   Quad Cannon a point-defense laser that targets big and small missiles, like the USA Avenger.

## Non-goals

- Changes outside this mission (skirmish, other missions, online). The user will decide on "everywhere" later.
- Hand of Nurgle stays unchanged. It was not the unit hurting the user.
- Thrax's attack waves, timings, target priorities and difficulty differences stay as Chaos made them.
- The two Chaos script bugs found earlier (`SCI - Enable Sciences N/H` flagged Easy-only, and the ambush timer
  that never fires) are not fixed.
- Chaos's own archives are not edited.

## Anti-goals

- Thrax running so dry that his attack waves stall and the mission becomes dull. If testing shows this, raise
  his $50,000 start.
- Anything that breaks when Chaos updates without an easy way to redo it.

## Approaches considered (where the changes live)

| Approach | Who it affects | Verdict |
|---|---|---|
| Edit Chaos's global unit files | the user's units everywhere | rejected: changes skirmish and all missions |
| **Mission settings file (`map.ini`) plus a patched copy of the map** | only this map, both sides | **chosen** |
| AI-only Scourge copy swapped into the map's team list | only Thrax's Scourges, even in the mirror match | kept for later: riskier, since the AI might fail to build the copy |

Known side effect, accepted: Chaos makes this map the final mission when the player picks Thrax (mirror
match). There the player's Scourges are weakened too, and Thrax's money rules apply to the AI only.

## The changes in detail

### 1. Scourge damage (`map.ini` Weapon overrides)

| Weapon | Primary now → new | Secondary (splash) now → new |
|---|---|---|
| `Chem_SCUDLauncherGun` | 125 → 63 | 25 → 13 |
| `Chem_SCUDLauncherGunPlusOne` (1 salvage crate) | 150 → 75 | 50 → 25 |
| `Chem_SCUDLauncherGunPlusTwo` (2 salvage crates) | 200 → 100 | 80 → 40 |

- The viral secondary weapons (`SCUDLauncherGunViral*`, 25 damage) and the toxic puddle are left alone.
- Only those two fields go in each block. Chaos's `maps\USAMC02New\map.ini` shows partial Weapon overrides work.

### 2 and 3. Money (patched copy of `GC_ChemGeneral.map`)

| Script | Change |
|---|---|
| `DOSH` | set inactive |
| `GLA - Give Starting Money` | `PLAYER_GIVE_MONEY` 500000 → 50000 |
| `Give Money - EASY` / `MEDIUM` / `HARD` | `PLAYER_SET_MONEY` 16000 / 13000 / 10000 → 50000 |

- Every edit is a fixed-size value (an on/off byte or a 32-bit number), so no chunk sizes change.
- The patcher finds scripts by name. Before writing, it checks that each expected old value is there, and it
  stops if anything differs, for example after a Chaos update.
- The output map may be written uncompressed. The game reads both.

### 4. Missile defense for China and GLA (`map.ini` Object overrides with `AddModule`)

- Targets: each general's ECM Tank (China) and Quad Cannon (GLA). The builder lists the exact object names
  from Chaos's INI.
- Thrax's Toxin Quad Cannon (`Chem_GLAVehicleQuadCannon`) is **left out**, so his Quads do not shoot down the
  player's missiles.
- Module: `PointDefenseLaserUpdate` with `PrimaryTargetTypes = BALLISTIC_MISSILE SMALL_MISSILE`, `ScanRange = 200`,
  using the Avenger's `AvengerPointDefenseLaserOne` (100 damage).
  - Result: Scourge rockets (100 health) die in 1 hit; Nurgle missiles (300 health) take 3.
- Use a new module tag name so it cannot clash with existing tags.

## Packaging

- A private GenLauncher add-on that depends on Shockwave Chaos Mod 49.
- It holds one small archive with:
  - `maps\GC_ChemGeneral\GC_ChemGeneral.map` (patched)
  - `maps\GC_ChemGeneral\map.ini`: Chaos's original contents plus our additions
- The archive name must load before `!Shw_Challenge` (planned: an `!!` prefix). This must be confirmed in game.
- The source files and the patch/build scripts live in this project folder, so the add-on can be rebuilt after a
  Chaos update.

## Testing

- **Offline:** dump the patched map and diff it against Chaos's map. Only the five script changes may differ.
- **In game, by the user** (Thrax mission, Hard):
  - Your starting cash shows $50,000.
  - A Scourge needs about twice as many volleys to destroy the same building.
  - An ECM Tank or Quad Cannon parked near a building zaps incoming Scourge rockets.
  - Thrax's production slows down later in the game.
- If the mission still loads Chaos's original values, the archive priority is wrong. Fix the name and retest.

## Left to the builder

- The exact ECM Tank and Quad Cannon object names for each general.
- The GenLauncher add-on folder layout and its yaml entry.
- The archive file name, as long as it wins over `!Shw_Challenge.gib`.
- The script language for the patcher (Python, reusing the existing map reader).

## Calls Claude made (check these)

- Halving damage, with range/health/reload unchanged.
- Accepting the mirror-match side effect.
- Reusing the Avenger laser weapon for the new missile defense (it will look like a red laser beam).
- Excluding Thrax's own Quad Cannons from missile defense.
- Leaving the Chaos script bugs and Hand of Nurgle as they are.
