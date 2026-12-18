# Crazy super tanks for Kwai (Lead Beam + Gattlinglord): design

Date: 2026-12-18. Status: approved by the user in chat ("sound right bro"), short design.

## Intent

The user wants two units from the abandoned 2008-2010 **Crazy Mod** (ModDB `cc-generals-crazy-mod`, by Jordan, v0.5 +
0.55 patch) in their private Shockwave Chaos v49 game, for **Kwai (Tank General)**, "tougher like Chaos". They play
defense-first and often play Kwai. Private use only: Crazy Mod's readme allows private use of anything; public use
needs the author's permission. Nothing from Crazy Mod is ever committed to the public repo.

## What gets built (as approved)

| | Lead Beam | Gattlinglord |
|---|---|---|
| Crazy name | `ChinaTankUberGattling` | `Tank_ChinaTankUberGattling` |
| What | huge gatling tank | Overlord body with a gatling cannon, takes Chaos's Overlord add-ons (bunker, gatling, speaker) |
| Cost / time | $3000 / 20 s (Crazy's, unchanged) | $3000 / 20 s |
| Health | 1750 (unchanged) | 1750 (unchanged) |
| Damage | unchanged (13.5 per 75 ms vs vehicles, 18.5 vs infantry) | unchanged (80 armor-piercing per 0.5 s) |
| Range | **200 → 290** | **225 → 290** |
| Limit | 1 at a time (Crazy's MaxSimultaneousOfType = 1, kept); **none since 2026-12-18** (user) | 1 at a time; **none since 2026-12-18** |
| Hero tag | Crazy's KindOf HERO (minimap crosshair); **removed 2026-12-18** (user) | same, **removed 2026-12-18** |
| Built at | Heavy Weapons Plant, slot 2 | Heavy Weapons Plant, slot 3 |

Benchmark: Chaos's Kwai Emperor ($3000, 1000 HP, 300 dmg / 9 s, range 290); JS-7 ($1800, 950 HP, range 250). Both
Crazy tanks already beat them on health and damage, so "tougher" = Emperor range. The user agreed.

- Only the human builds them: the plant is in no AI build list.
- Shows only while the Heavy Weapons Plant add-on is on (installed 2026-12-08, in-game checks still pending).

## Approaches considered

1. **Add the two units to the Heavy Weapons Plant add-on (chosen).** The plant already ships the only kept copy of
   `CommandSet.ini` and has free slots 2-12. Its doc already says "more units = one more line in UNITS".
2. A separate "Crazy Tanks" add-on. Rejected: it would need its own `CommandSet.ini` to place buttons. Only one copy
   of that file wins, so it would clash with the plant.
3. Kwai's War Factory instead of the plant. Rejected by the user's OK on the plant. It would also change a Chaos list
   the user uses every game.

## Engine facts this rests on (verified in EA source, 2026-12-18)

- The retail exe loads `Weapon`, `Locomotor`, `FXList`, `ObjectCreationList`, `DamageFX`, `Armor`, `ParticleSystem`
  and audio from **single files** (`GameEngine.cpp` `initSubsystem(... "Data\\INI\\Weapon.ini")`, `GameAudio.cpp`,
  `ParticleSys.cpp`). Only `Data\INI\Object\` is loaded as a whole folder.
- `INI::load` picks the parser by each block's keyword from one global table (`INI.cpp` `theTypeTable`: Weapon,
  Locomotor, FXList, ObjectCreationList, AudioEvent, ParticleSystem, Armor, Object ...), whatever file it is in.
  So **one new file in `Data\INI\Object\` can carry every new block**, and Chaos's Weapon.ini etc. are NOT copied
  (no freezing beyond what the plant already freezes).
- `Object\` loads after the weapon, locomotor, FX and OCL stores are created (`GameEngine.cpp` order). Lookups by
  name made while parsing (WeaponSet → weapon, LocomotorSet → locomotor) need the block earlier in our file. So the
  file order is: AudioEvent, ParticleSystem, FXList, ObjectCreationList, Locomotor, Weapon, Armor/DamageFX (if
  any), Object.
- CommandSets and CommandButtons still go in the plant's `CommandSet.ini` / `CommandButton.ini` copies (and Cameo
  Names' CommandButton.ini), as the plant does today. They are never put in the Object file: ControlBar loads later.

## The build

- **Source of Crazy Mod files:** the two archives, copied from the scratchpad to a durable, git-ignored folder
  `sources\crazy-mod\` in the main checkout (`CrazyMod.big` MD5 of the zip 5e0b7632..., `00CrazyMod55.big` 74921b93...).
  The patch archive wins over 0.5 for the same path (it sorts first in the game, as `00`). The build takes
  `--crazy <folder>` and checks both archives are there.
- **Closure walk:** start from the two objects and follow every name they reference: weapons, locomotors, FX lists,
  OCLs, particle systems, audio events, objects that OCLs/weapons create, armor, damage FX, command sets.
  - A name Chaos already defines: use Chaos's, don't copy.
  - A name only Crazy defines: copy Crazy's block into our Object file.
  - A name in neither: stop with a `...Mismatch` (nothing written).
  - Models (`.w3d`), textures (`.tga`/`.dds`), sound files (`.wav`) the copied blocks need: copy from Crazy's
    archives at the same path, unless Chaos/ZH has that file. Missing everywhere → stop.
- **Changes on the copies:** AttackRange 290 on each of the two tanks' weapons (only those whose range is 200/225
  now; each old value checked). VisionRange raised to 290 so they target what they can reach (Crazy has 150; my call).
  Everything else as Crazy has it.
- **Buttons and lists:** two new build buttons on the plant's lists (slots 2, 3; both the normal and the upgraded
  list). Lead Beam's own list (`ChinaTankLeadBeamCommandSet`) and the Gattlinglord's `Tank_ChinaTankUberGattDefaultCommandSet`
  are copied from Crazy into the plant's CommandSet.ini (every button they name exists in Chaos: checked). The
  Gattlinglord's three add-on lists are Chaos's own.
- **Names and pictures:** the two cameos come from Crazy (`LeadBeam` MappedImage and its sheet; the Gattlinglord
  uses Crazy's `SNEmpTank`, which may be a Chaos/ZH picture: the walk decides). Display names and tooltips use
  Crazy's text (`OBJECT:...`, `CONTROLBAR:...`), added to Cameo Names' and Tooltip Marks' Generals.str like the
  plant's labels. Then Cameo Names (3 looks) and Tooltip Marks are rebuilt, as the plant doc requires.
- Name clashes: every new block name and file path must be absent from Chaos/ZH, or the build stops.

## Goals, non-goals, anti-goals

- Goal: the user can build one Lead Beam and one Gattlinglord from the plant as Kwai, and they look, sound and
  fight as in Crazy Mod, with 290 range.
- Non-goals: other Crazy units, the Cookie General, AI use, other generals, multiplayer.
- Anti-goals: the game fails to start (a missing button or a broken block); Chaos's own lists or units change; any
  Crazy file lands in git.

## Left to the builder

- How the closure walk represents blocks (reuse `crazy_scan.py`-style parsing or `cameo_names.Chaos`).
- Whether the Lead Beam's MOLOTOV_COCKTAIL damage type and the Gattlinglord's Overlord add-on OCLs behave well in
  Chaos: report what the walk finds; ask the user only if a change of behaviour is needed.
- Tests: against the real installed Chaos and the real Crazy archives (skip with a clear message when
  `sources\crazy-mod\` is absent).
- In-game checklist for the user (skirmish as Kwai, build the plant, build each tank, fire at 290, the Gattlinglord's
  three add-ons, the second tank refused while one lives).
