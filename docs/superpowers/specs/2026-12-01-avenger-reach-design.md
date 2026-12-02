# Chaos Avenger Reach: longer anti-missile lasers and a matching circle (short design)

## Intent

In the 2026-12-01 Generals Challenge match against Thrax (user as Granger, Medium), Hand of Nurgle missiles wrecked
the user's base although Avengers stood near it. Each Avenger has two anti-missile lasers that reach only 100, so a
missile is shot down only if it passes within about 70 of the Avenger's side, and a salvo gets through. The user
asked for "all avenger reach 180" (every game mode, not only the Thrax map) and "tweak the range circle of avenger
too", so the circle under the Avenger shows the new reach.

## Goals

- Every Avenger in every game mode (skirmish, campaign, Generals Challenge) shoots down missiles out to 180 instead
  of 100: Chaos's normal, Laser and Superweapon Avengers (the Air Force General's build button makes the normal one).
- The circle drawn under the Avenger grows from 196 to 360 wide, Chaos's own "2x weapon range" rule (its Point
  Defense Laser tower: range 250, circle 500).
- A separate add-on with its own GenLauncher tick box, so it can be turned off for online games.

## Non-goals

- Laser damage, fire rate or the missiles' HP (the Nurgle missile keeps 300 HP and still dies to 2 volleys).
- The Avenger's anti-air laser, its target designator, or the Range number in its tooltip (290, from the anti-air
  weapon; unchanged).
- Scud Storm missiles: they cannot be shot down by any laser (not BALLISTIC_MISSILE, 10000 HP) and stay so.

## Anti-goals

- Changing anything else in Chaos's files: every byte outside the four numbers stays Chaos's.
- A build that silently does nothing after a Chaos update: if a number is not where and what we expect, the build
  stops and writes nothing.

## Constraints (facts found 2026-12-01)

- Lasers: `Weapon AvengerPointDefenseLaserOne` / `...Two` in Chaos's `Data\INI\Weapon.ini` (`!Shw_ini.gib`),
  `AttackRange = 100.0` each. Users: `Object\USA\Vanilla|Laser|SuperWeapon\Vehicles\Avenger.ini`, each with two
  `PointDefenseLaserUpdate` modules at `ScanRange = 200.0`. The engine expects ScanRange above AttackRange
  (PointDefenseLaserUpdate.cpp), so 180 needs no object change.
- Circle: `FireWeaponUpdate` fires `AvengerPointDefenseLaserDecalWeapon` every 33 ms, whose OCL makes
  `Object AvengerPointDefenseLaserDecal` (`Data\INI\Object\System.ini`): `ShadowTexture = SCC_PDLDecal`,
  `ShadowSizeX = 196`, `ShadowSizeY = 196`. Only the Avenger uses this object (the PDL tower has its own).
- Outside a map's `map.ini`, the game refuses a second definition of an existing Weapon (Weapon.cpp
  `parseWeaponTemplateDefinition` returns without reading the block) and only asserts on a duplicate Object. So
  the add-on must carry full copies of Chaos's two files, as Tooltip Marks does with `Generals.str`: an archive named
  `!!...` sorts before every Chaos archive, so the game keeps our copy.
- No other add-on (Cameo Names x3, Private Tweaks, Range Rings Test, Tooltip Marks, Ctrl Bar Pro) carries either
  file, and no map.ini in Chaos or our add-ons overrides these weapons or the circle object.
- A changed Weapon.ini means a mismatch online against players without the add-on.

## Approaches

1. **Separate add-on `!!ChaosAvengerReach.gib` (picked by the user, "okay bro").** Own tick box; off for online
   games; Private Tweaks stays a Generals Challenge-only add-on.
2. Inside Private Tweaks. One tick box fewer, but Private Tweaks would then change every game and would have to be
   off online.
3. Only the Thrax map's `map.ini` (my first proposal). Rejected by the user: they want every Avenger, everywhere.

## Design

- `Data\INI\Weapon.ini`: Chaos's file, read from the first Chaos archive in load order that holds it (today
  `!Shw_ini.gib`), with `AttackRange` 100 -> 180 in the two laser blocks only.
- `Data\INI\Object\System.ini`: same source rule, with `ShadowSizeX` and `ShadowSizeY` 196 -> 360 in the
  `AvengerPointDefenseLaserDecal` block only.
- Each change: exactly one such line in the named block, holding the expected old value; otherwise the build stops
  with the block name and what it found. The rest of the file is byte for byte Chaos's (line endings, spacing,
  comments).
- The build also checks that every object using the two lasers scans further than 180 (today 200), and stops if not.
- Archive `dist\!!ChaosAvengerReach.gib`, installed to `GLM\Shockwave Chaos Mod\Addons\Chaos Avenger Reach\1\`,
  turned on in GenLauncher like the other add-ons.
- Enemy AI Avengers (Townes, Alexander, an AI Granger) get the longer reach too; the user chose "all avenger".

## Left to the builder

File names of the tool, build script, tests and install doc (follow the Tooltip Marks layout); how the shared
"first archive holding a file" lookup is reused; the install doc's in-game checklist.
