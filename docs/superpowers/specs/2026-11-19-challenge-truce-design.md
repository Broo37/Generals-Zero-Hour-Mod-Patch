# 20-minute truce on all 9 Generals Challenge maps — design

Status: draft for the user's approval (2026-11-19). Part of the private add-on
`!!!ChaosPrivateTweaks.gib` (see `docs/private-tweaks-install.md`).

## Why

The user plays defense-first and likes to read building and unit descriptions while
building up. On Thrax they got wiped early: Thrax's starting rebels go hunting as soon
as the player has more than 5 buildings in the outer base area, and on Normal/Hard the
first waves come after 1–4 minutes, earlier once the player's base is worth $10k–$15k.
They want a quiet start: no enemy attacks for the first **20 minutes**, on every
difficulty. After that, the mission plays as designed, at its normal pace.

## Goals

- From minute 0 to minute 20, no enemy unit, superweapon or general's power hurts the player.
- The first wave comes at about minute 20. Later waves keep their original spacing:
  they are shifted 20 minutes, not bunched together.
- During the truce the enemy builds his base but **no army units**, so there is no
  stockpile that attacks all at once at minute 20.
- Same 20 minutes on Easy, Normal and Hard, on all 9 maps. The length is one number in
  the build (`TRUCE_SECONDS = 1200`), so it can change to 15 or 25 without redoing anything.

## Non-goals

- No changes to wave contents, unit stats or difficulty after the truce.
- No on-screen countdown. Optional later: the engine has a countdown display.
- No global changes outside these 9 maps.

## Anti-goals (a failure even if it "works")

- A wave, nuke, particle cannon, artillery strike or air raid hits the player before
  minute 20.
- At minute 20 every wave comes at once, because the wave clocks kept running during the truce.
- The mission can't be won or lost properly afterwards, for example because a win or
  loss script was turned off.

## Approaches (user picked A on 2026-11-19)

- **A. Truce (picked).**
  - At the start, set the player and every enemy AI to *neutral* toward each other, with
    `PLAYER_RELATES_PLAYER(..., 1)` in both directions. These maps already call this
    action in their victory scenes.
  - Turn off enemy army production.
  - Pause each map's attack clocks.
  - At minute 20, set the relations back to *enemies* (`0`), and start the paused clocks
    and production again.
  - One mechanism for all 9 maps, plus a short list per map of what to pause.
- **B. Shift every attack number per map.** Rejected: the 9 maps use 9 different
  systems with hundreds of thresholds and hidden triggers (like the Thrax rebels).
  It is easy to miss one.

## How it works

Each map gets **two new scripts**, inserted at the top of the first script list:

1. **`PRIV Truce Start`** (active, once, `CONDITION_TRUE`):
   - for each enemy AI side E:
     - `PLAYER_RELATES_PLAYER(E, ThePlayer, 1)`
     - `PLAYER_RELATES_PLAYER(ThePlayer, E, 1)`
     - `PLAYER_DISABLE_UNIT_CONSTRUCTION(E)`
   - `SET_MILLISECOND_TIMER('PRIV Truce', 1200)`
2. **`PRIV Truce End`** (active, once, `TIMER_EXPIRED('PRIV Truce')`):
   - for each enemy E:
     - `PLAYER_RELATES_PLAYER(E, ThePlayer, 0)`
     - `PLAYER_RELATES_PLAYER(ThePlayer, E, 0)`
   - `PLAYER_ENABLE_UNIT_CONSTRUCTION(E)`, only on maps where nothing else switches
     production on later (see the per-map list);
   - `ENABLE_SCRIPT(h)` for every **held** script h of that map.

**Held scripts** are existing scripts whose active flag is set to 0 in the file, so
they don't run until Truce End turns them on. These are the scripts that start the
clocks behind attacks:
- periodic escalation counters;
- once-at-start scripts that set wave, power, superweapon or build-delay timers;
- start-of-game scripts that switch unit production on.

Holding one of these shifts everything that hangs off it by 20 minutes, which keeps the
spacing between waves.

The enemy AI sides per map are the sides that get the $30k in
`tools/patch_money.py`:
- Kassad: `AIOpponent` and `AIOpponent2`
- Juhziz: `AIOpponent` and `AIOpponentNorth`
- the other seven: one side each.

### Held scripts per map (from the 2026-11-19 recon; the plan checks each one)

| Map | Hold (turned on at minute 20) | Production at minute 20 |
|---|---|---|
| Thrax `GC_ChemGeneral` | `GC - EscalationTimer`; `SCI - Initial Delay E/N/H`; `Anthrax Bomb / NerveGasBomb / Scud Launcher / Rebel Ambush Upgrade Timer`; `Turn Building On (N)/(H)`; `Setup production restrictions (E)`; `MMC Fire Delay`; `GLA Fire SCUD Storm AI (E)/(NH)` | held scripts switch it on |
| Tao `GC_NukeGeneral` | `Nukes!_Set Delay Timer` (nukes fire at the player's base waypoints); `Build Delay Timer`; `Build Settings`; `Open_Disable_Timer`; `NukeGen_Start Crippler Sequence` (E) | held scripts switch it on |
| Kwai `GC_TankGeneral` | `TankGen_Super/Powers Delay Timers`; the root of the can-build delay chain; `Build_Air_Delay` root; `Spawn V4` | truce end |
| Granger `GC_AirGeneral` | `Escalation Incr`; `Set Timer` (PARTY, H); `USA Base Expansion Timers` | truce end |
| Juhziz `GC_DemolitionGeneral` | `ScudStorm Delay`; `Delay Timer E/N/H`; `IF INTRO_DONE is TRUE set TIMER to activate AIOpponent`; `Escalation Incr E/N/H`; `North Escalation Incr` | held scripts switch it on |
| Kassad `GC_Stealth` | `GC - EscalationTimer`; `First Encounter - Timer Set`; `General_Powers_Timer - EASY/NORM/HARD`; `Upgrade_Timer`; `AI Build Units`; `Artillery Capture - TIMER`; `SCUD TIMER - EASY/NORM/HARD` | held scripts switch it on |
| Townes `GC_LaserGeneral` | `Start_Cannons_Timer`, `Start_Cannons_Timer C` (particle cannons); `Timer` (F22); `Able to Build`; `Build Avengers`; `Start Building Teams` | held scripts switch it on |
| Alexander `GC_SuperWeaponsGeneral` | `First Encounter - Timer Set`; `Particle Cannon_Set Delay Timer`; `General_Powers_Timers - Easy/NORM/Hard`; `Build Settings`; `Arty01` | held scripts switch it on |
| Leang `GC_ChinaBoss` | `Setup ticker (E/N/H)`; `Initial Delay (E/N/H)`; `Escalation Incr E/N/H` | held scripts switch it on (`T 50 - START PRODUCTION`) |

The planning step re-reads each map and confirms every row. For each held script it
checks three things: it exists exactly once, it is active, and nothing else enables it
before minute 20. It also looks for anything missed: any script outside the hold list
that fires a power at a fixed waypoint, or spawns and sends units, in the first 20
minutes. A missed item is either held or, if it can't hurt the player while neutral,
noted.

## Building it

- Today's patcher only flips bytes in place. This needs a new **script inserter** in
  `tools/`. It builds the two Script chunks from bytes cloned out of the same map:
  - it copies the action and condition encodings, types and name keys, and the param
    types from existing uses of each action in that map;
  - it inserts the chunks at the top of the first ScriptList;
  - it fixes the size fields of every enclosing chunk.
- **Missing name.** `PLAYER_DISABLE_UNIT_CONSTRUCTION` is not in the name table of 4 maps
  (Thrax, Juhziz, Kassad, Townes). The inserter adds it to the table, using the action
  type number from a map that has it.
- **Order of patching.** The money patch and the hold flags (fixed-size edits) run
  first, then the insert.
- **Safety.** Expected values are checked before anything is written, and any mismatch
  aborts the build. This is the same rule as the money patch.
- **Tests (TDD, like before):**
  - after the insert, every map still parses with the same scripts plus exactly two new ones;
  - the new scripts read back with the intended actions and params;
  - every held script is inactive and named in an `ENABLE_SCRIPT` of `PRIV Truce End`;
  - every enemy side is set neutral at the start and enemy at the end;
  - only the intended bytes change outside the inserted region;
  - the money tests still pass.

## Risks and what the user should check in game

- **Engine behavior we can't test offline:**
  - enemy "fire at the richest target" powers may find no target while neutral (good);
  - enemy hunt teams created before minute 20 just stand still;
  - the game accepts a map with inserted scripts.
- **During the truce you can't attack the enemy either.** Your units ignore him and his
  defenses ignore you. You can scout his base freely. Don't fire your own superweapons
  at him during the truce: blast damage may still hit neutral units, and that would be
  a cheat anyway.
- Units already standing in your base at minute 20 (for example Kassad's early
  reinforcement teams) become hostile right there.
- In-game check per map: no attack before 20:00, and the first attack comes shortly after.

## Left to the builder

- The exact byte templates.
- Where in the first script list to insert.
- Test names.
- How the per-map hold table is laid out in code.
