# Play as Tao: udr's China Chaos Tank missions with the Nuke General - design

## Intent

The user wants a **fresh general experience** in a campaign they already like: udr's twelve "China0N Chaos Tank"
missions, built for Kwai (Tank General), played as **Tao (Nuke General)** instead (user, 2026-12-09: "i just want
fresh new general experience bro", "lets go tao bro", "looks good bro" to the outline).

Success: the user picks "China0N Chaos Tank - Tao" in the Skirmish map list. They start as Tao, with Tao's base,
army, buttons, rank tree and side-bar powers, and every power on the side bar works. Nothing of Kwai's ends up in
their hands. The mission plays the way udr wrote it.

## Goals

- Twelve new map folders `China01 Chaos Tank - Tao` ... `China12 Chaos Tank - Tao` in the user's Maps folder, next
  to udr's. Each holds the map, its preview `.tga`, its `.wak` and `map.ini`, like the Lend Lease Fix copies
  (`tools/mapcopy.write_copy`).
- In each copy:
  1. **The player's side** (the one side whose faction is `FactionChinaTankGeneral`) becomes
     `FactionChinaNukeGeneral`. That gives Tao's rank tree, side bar and general powers.
  2. **Every Kwai thing on the map becomes Tao's**, whoever owns it: placed objects, team unit lists, and every
     script parameter that names a Kwai object or button. Rule: `Tank_X` becomes `Nuke_X` when Chaos has `Nuke_X`,
     otherwise the stand-in below.
  3. **Rank-power locks and grants** in scripts aimed at the player's side use Tao's names where his power has a
     different name (table below).
  4. **map.ini** gets one block at the end that makes Tao's side-bar powers work (see "Dead side-bar buttons").
  5. **China10 only:** its ten "Score Degradation-N" scripts are switched off, like the user's No Opinion Drain
     copy (`build_china10_no_drain.stop_drain`). The user confirmed on 2026-12-07 that they want the meter frozen.

### Stand-ins (Kwai things Tao has no version of)

| Kwai's (Chaos name) | Shown as | Tao's stand-in | Why |
|---|---|---|---|
| `Tank_ChinaTankOriginalEmperor` | Emperor Overlord ($2800) | `Nuke_ChinaTankOverlord` | Tao's Overlord |
| `Tank_ChinaTankEmperor` | Object 279 ($3000) | `Nuke_ChinaTankOverlord` | Tao's biggest tank |
| `Tank_ChinaTankWarMaster` | War Master ($1500) | `Nuke_ChinaTankDevastator` | same tier ($1600) |
| `Tank_ChinaSentryTower` | Ramjet Turret ($1200) | `Nuke_ChinaGattlingCannon` | Tao's basic defense ($1000) |
| `Tank_Command_UpgradeChinaNuclearTanks` | Nuclear Tanks button | `Command_UpgradeChinaFusionReactors` | Fusion Reactors is Tao's tank speed upgrade (`LocomotorSetUpgrade` on Nuke_ tanks), as Nuclear Tanks is Kwai's |
| `Tank_Command_UpgradeChinaUraniumShells` | Uranium Shells button | `Command_UpgradeChinaWGUraniumShells` | Tao's shell damage upgrade |

The last two are the buttons Tao's Nuclear Research Plant uses. udr's scripts add Kwai's two upgrades to the power
plant at slots 7 and 9, because the missile silo that normally sells them is locked early on. Tao's power plant
command set has the same free slots (`Nuke_ChinaPowerPlantCommandSet`: 1, 13, 14 used).

Kwai's Industrial Plant (`Tank_ChinaIndustrialPlant`) appears once, owned by civilians in China06. Tao has none, so
it stays as udr placed it. It is the only allowed leftover.

### Rank powers with a different name for Tao

| udr's script names | becomes |
|---|---|
| `SCIENCE_ArtilleryBarrage1/2/3` | `Nuke_SCIENCE_ArtilleryBarrage1/2/3` |
| `SCIENCE_ChinaCarpetBomb` | `Nuke_SCIENCE_ChinaCarpetBomb` |

Only in `PLAYER_SCIENCE_AVAILABILITY`, `PLAYER_GRANT_SCIENCE` and `PLAYER_ACQUIRED_SCIENCE` lines whose player is
the player's side. Every other science name stays.

**Changed during the build (the user's call, 2026-12-09: "picked 2 bro").** udr's lock lines also hide powers Kwai
can't buy: `SCIENCE_CashHack1-3`, `SCIENCE_EmergencyRepair1-3` (Kwai's is `Early_SCIENCE_*`), `SCIENCE_ClusterMines`,
`SCIENCE_NeutronClusterMines` and `SCIENCE_ArtilleryTraining`. For Kwai those lines did nothing, so udr built and
played the missions without them. Tao can buy all of these, so kept as written they would hide his powers. The user
picked "skip only the locks that did nothing for Kwai":
- A player lock on a power that is not on Kwai's promotion screen but is on Tao's is set to `Available`.
- `SCIENCE_ArtilleryTraining` is not renamed (it was in the first version of the table above), so its locks keep
  pointing at a power Tao doesn't have and still do nothing.
- Locks on Kwai's own powers (Artillery Barrage, Carpet Bomb) carry over under Tao's names.
- Grants stay: China10 and China11 (Easy) give the player Cluster Mines on purpose ("JDG_Easy_Give_MineDrop").
- China03's GLA buys its Scorpion rocket upgrade when the player gets Red Guard Training, Cluster Mines or Black
  Napalm. That is a reaction, not a lock, and stays.

Consequences to state in the docs:
- The promotion screens are read from Chaos (`PurchaseScienceCommandSetRank1/3/8`), and the build stops if a
  rename ever names a power that isn't on Kwai's screen.
- Tao's own extras (`SCIENCE_NukeStrike`, `SCIENCE_TurboNukeCannon`, `SCIENCE_Devastator`, `SCIENCE_RedGuardTraining`)
  aren't in udr's lists, so they follow rank only. Kwai's extras (War Master, Tank Paradrop, V4 drop, ...) did the
  same.

### Dead side-bar buttons

Each of these maps gives the player a plain `ChinaCommandCenter`: off the map edge, and visible on China12. The side
bar picks its building by power type (`Player::findMostReadyShortcutSpecialPowerOfType`; see
`docs/lend-lease-fix.md` and engine-facts §3). With Tao, three side-bar powers share a type with a different power
on that plain Command Center (checked with `build_lend_lease_fix.side_bar_clashes` on Chaos v49):

| Tao's side-bar power | Plain CC power with the same type | Plain CC module |
|---|---|---|
| `Nuke_SuperweaponArtilleryBarrage` | `SuperweaponArtilleryBarrage` | `ModuleTag_17` |
| `Nuke_SuperweaponChinaCarpetBomb` | `Early_SuperweaponChinaCarpetBomb` | `ModuleTag_22` |
| `SuperweaponNukeStrike` | `SuperweaponNapalmStrike` | `ModuleTag_28` |

The copy's `map.ini` gets a block at the end that removes these three modules from `ChinaCommandCenter`. It is the
same proven fix as the Lend Lease copies. Tao can't buy the plain versions of these powers, so nobody loses one.
`ModuleTag_18` (Cluster Mines) stays: Tao's side bar uses that same power.

**Changed after the final review (2026-12-09).** The reviewer found a fourth clash that only shows once the player
owns a building handed over mid-mission. China09's `map.ini` gives udr's spy posts `Early_SuperweaponChinaCarpetBomb`
(the same type as Tao's side-bar Carpet Bomb), and his scripts hand the posts to the player. The executor's ruling,
in line with the user's "do what it did for Kwai" pick above: in the China09 copy the gift moves to Kwai's
`SuperweaponChinaCarpetBomb` (a type not on Tao's side bar), with its science and button. udr's gameplay stays the
same, and Tao's own Carpet Bomb stays separate. The build now checks the side bar against everything the player can
come to own (its start, script hand-overs, capturable buildings) and stops on any clash Kwai did not have. Details:
`docs/play-as-tao.md`, "China09's spy posts".

## Non-goals

- Rebalancing. A mission may be easier or harder as Tao; the user reports back after playing.
- Mission text, briefings, voice lines or the map preview that mention Kwai.
- Plain China objects (`ChinaPowerPlant`, `ChinaBunker`, the hidden `ChinaCommandCenter`, plain units created by
  script). Any China general gets these, and udr gives them to Kwai too.
- udr's China Chaos Artillery pack, other generals (Infantry), other campaigns. Keep the name mapping in one table,
  so another general later is a new table, not a rewrite.
- The Lend Lease fix: Tao has no Lend Lease.
- Changing Chaos or udr's originals.

## Anti-goals (failure even if it "works")

- A copy where any Kwai unit, building or button can end up in the player's hands: by start, by script hand-over
  (`TEAM_TRANSFER_TO_PLAYER`, `TEAM_MERGE_INTO_TEAM`, team on-create scripts), or by a script-made unit.
- A dead side-bar button.
- A map that fails to load (a `RemoveModule` of a missing tag throws `INI_INVALID_DATA`), or a placed object whose
  name Chaos doesn't have (the engine drops it silently).

## Approaches

| | Approach | Trade-off |
|---|---|---|
| **A (picked)** | Full swap in a copy of each map: faction, everything Kwai's, rank-power names, side-bar fix | Real Tao experience; needs a map writer that can change strings of any length |
| B | Change only the player's faction | Tao's powers, but the base udr hands you stays Kwai's and keeps building Kwai's units: not a fresh general |
| C | Add-on that makes Kwai's buildings act like Tao's | Changes Chaos everywhere (skirmish Kwai turns into Tao); against the "wait my call" rule |
| D | Strip udr's starting base, start with Tao's Command Center and a dozer | Changes the missions too much; the base udr hands you is part of each mission |

The user agreed to A after the outline ("looks good bro").

## Changed from the outline the user saw (Claude's calls)

- **Nuclear Tanks becomes Fusion Reactors, not Isotope Stability.** In Chaos, Isotope Stability only stops Tao's
  units exploding when they die. Fusion Reactors is the speed upgrade, like Nuclear Tanks.
- **Every Kwai thing becomes Tao's, not only the player's.** The outline said allies' and intro units stay as udr
  made them. But scripts hand units to the player in many ways:
  - China01's extra tanks come from side `ExtraTanksPlayer`.
  - China03's spare dozer arrives by a team merge.
  - China09's riders are handed over by their own on-create scripts.
  - China12's pilots come by a transfer.

  Swapping all of them means nothing of Kwai's can slip through a hand-over the build missed. Side effect: intro
  scenes and allied China units show Tao's tanks too. That fits "the campaign is Tao's now".

## Constraints and how the build checks them

- **Map writing:** a new module, `tools/mapswap.py` (Claude's call). It changes length-prefixed strings at known
  offsets and fixes the size of every chunk that holds them.
  - It doesn't touch `tools/mapwrite.py`: another chat has uncommitted changes there.
  - No new name-table entries are needed, because only values change.
  - Edits are applied from the end of the file backwards, so earlier offsets stay valid.
- **Before changing anything, refuse a map that isn't the expected one:**
  - It must have exactly one `FactionChinaTankGeneral` side.
  - It must have no `FactionChinaNukeGeneral` side (an already-swapped map is refused).
  - Its map.ini must not already change `ChinaCommandCenter` `ModuleTag_17`, `22` or `28`.
- **Refuse to build (`...Mismatch`) when Chaos changed:**
  - Every target name must exist in the installed Chaos (Object / CommandButton / Science).
  - The plain `ChinaCommandCenter` must still have `SuperweaponArtilleryBarrage`, `Early_SuperweaponChinaCarpetBomb`
    and `SuperweaponNapalmStrike` at tags 17, 22 and 28.
  - `side_bar_clashes` for Tao's side bar (`Nuke_SpecialPowerShortcutChina`) over `Nuke_ChinaCommandCenter` and the
    plain CC must be exactly the three above before the fix, and none after.
  - Tao's power plant slots 7 and 9 must still be free.
- **An unknown Kwai name stops the build:** any `Tank_` name with no `Nuke_` match and no stand-in, other than the
  China06 Industrial Plant. This covers the map and its `map.ini`. Today no map.ini names a Kwai thing; the build
  stops if one does later.
- **Only the planned strings change.** Tests re-read the copy with `tools/mapfile` and compare it to udr's map. They
  must match except for the planned strings and the China10 flags:
  - the same number of placed objects, at the same positions
  - the same teams, scripts (names, flags, order), waypoints and trigger areas
- **Tests read the real installed maps and Chaos** and skip when they aren't installed, like the other map tests.
  One test pins, per map, how many strings change and of which kind (faction, object, team unit, script parameter,
  science), so a udr or Chaos update shows up as a failing test.

## Files (Claude's calls)

- `build_play_as_tao.py`: the build. `COPIES` = 12 (source, copy) pairs; `SUFFIX = " - Tao"`; the name and science
  tables; `check_chaos`; `build`; `main` with `--maps`.
- `tools/mapswap.py`: string offsets in the sides (faction), teams (unit types), objects (template names) and
  scripts (parameters), and the splice with chunk-size fix-up.
- `tests/test_mapswap.py`, `tests/test_play_as_tao.py`.
- `docs/play-as-tao.md`: what it is, the stand-ins, the in-game checklist, the as-built notes.
- Skill notes (`.claude/skills/cnc-generals-modding/references/chaos-facts.md`) and memory, after the build.

## In-game checklist (for docs/play-as-tao.md)

1. `China01 Chaos Tank - Tao`, any difficulty:
   - The starting army is Tao's (R.A.D. Tanks where Kwai had Dragons).
   - The dozer builds Tao's buildings.
   - The power plant sells Fusion Reactors and Weapons Grade Uranium Shells.
2. Rank 3 or later, on any copy: buy Artillery Barrage, Carpet Bomb or Nuke Strike. The side-bar button shows a clock
   and fires.
3. China01's extra tanks and China09's riders join as Tao's units. China03's spare dozer builds Tao's buildings.
4. China10: the opinion meter stays put.
5. udr's originals still play as Kwai.

## Left to the builder

- Exact offsets and parsing for team dicts and object dicts (`tools/mapfile` already reads both). Dict string
  values are type 3 entries; find each value's offset.
- Whether a stand-in or `Nuke_` name changes any script's logic, for example a condition counting a unit type.
  Flag it if it does.
- Order of work: the drain switch-off (fixed-size flag bytes) first, then the string swaps.
