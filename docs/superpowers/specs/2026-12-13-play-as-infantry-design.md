# Play as Infantry: udr's China Chaos Tank missions with the Infantry General - design

## Intent

Same wish as the Tao copies (`docs/play-as-tao.md`): a **fresh general experience** in udr's twelve "China0N Chaos
Tank" missions, which udr built for Kwai (Tank General). This time the player is **the Infantry General** (Chaos's
"China Man-Spam", `FactionChinaInfantryGeneral`, object prefix `Infa_`). User, 2026-12-12/13: "how about we make the
china map with china army general?", "infantry bro i mean", "1 bro" (plain Battlemasters), "1 bro" (shared builder).

Success: the user picks "China0N Chaos Tank - Infantry" in the Skirmish map list. They start as the Infantry
General, with his base, army, buttons, rank tree and side-bar powers, and every side-bar power works, apart from the
captured-enemy-Command-Center cases Kwai already has on udr's maps (below). Nothing of Kwai's ends up in their hands
except the plain Battlemasters the user picked. The mission plays the way udr wrote it.

## Goals

- Twelve new map folders `China01 Chaos Tank - Infantry` ... `China12 Chaos Tank - Infantry` in the user's Maps
  folder, written like the Tao copies (`tools/mapcopy.write_copy`: map, preview `.tga`, `.wak`, `map.ini`).
- Each copy gets every change the Tao copies get, with the Infantry General's names:
  1. The player's side (the one `FactionChinaTankGeneral` side) becomes `FactionChinaInfantryGeneral`.
  2. Every Kwai thing on the map, whoever owns it: `Tank_X` becomes `Infa_X` when Chaos has it, otherwise the
     stand-in below. Placed objects, team unit lists, script parameters.
  3. Rank-power names in the player's science lines (table below); the user's option-2 rule on locks.
  4. `map.ini`: the side-bar block (below), and China09's spy-post gift moved to Kwai's carpet bomb.
  5. China10: the ten opinion-drain scripts off (the user's 2026-12-07 call).
  6. China01: the spare nuke truck for the intro (`docs/play-as-tao.md`, "China01's nuke truck"). A new army changes
     the parade fight, and Vanguard's fixed seed replays it the same way every match.
- The Tao build moves into a shared builder, and the twelve Tao copies it writes stay **byte for byte** what is in
  the user's Maps folder today.

Recon on Chaos v49 and udr's 12 maps (2026-12-13, scratch probes): udr's maps use 32 distinct Kwai names; 23 have an
`Infa_` twin. A dry run with the tables below, through the Tao build's own functions, swapped every map with no
`Tank_` name left but China06's Industrial Plant, and found only the clashes listed below.

### Stand-ins (Kwai things the Infantry General has no version of)

| Kwai's (Chaos name) | Shown as | Count (maps) | Stand-in | Why |
|---|---|---|---|---|
| `Tank_ChinaTankBattleMaster` | Battlemaster ($1000) | 29 (02 03 07 09 10 11) | `ChinaTankBattleMaster` | **The user's pick (1)**: plain China's Battlemaster ($700), closest to udr's fights; he can't build more |
| `Tank_ChinaTankOriginalEmperor` | Emperor Overlord ($2800) | 18 (07 08 10 11 12) | `Infa_ChinaTankOverlord_PlayerVersion` | his Overlord, "Battle Fortress" ($1500) |
| `Tank_ChinaTankEmperor` | Object 279 ($3000) | 6 (07 12) | `Infa_ChinaTankOverlord_PlayerVersion` | his biggest tank |
| `Tank_ChinaTankWarMaster` | War Master ($1500) | 5 (01 08 09) | `Infa_ChinaTankOverlord_PlayerVersion` | same price |
| `Tank_ChinaSentryTower` | Ramjet Turret ($1200) | 6 (05 09) | `Infa_ChinaGattlingCannon` | "Fortified Gattling Cannon" ($1000), as for Tao |
| `Tank_Command_ConstructChinaVehicleHackerVan` | Hack Van button | 1 (06) | `Ifna_Command_ConstructChinaVehicleHackerVan` | his own Hack Van button; Chaos spells its prefix `Ifna_` |
| `Tank_Command_UpgradeChinaNuclearTanks` | Nuclear Tanks button | 9 maps | `Command_UpgradeChinaChainGuns` | no `Infa_` unit reacts to Nuclear Tanks or Uranium Shells; Chain Guns and Black Napalm are his vehicle upgrades |
| `Tank_Command_UpgradeChinaUraniumShells` | Uranium Shells button | 9 maps | `Command_UpgradeChinaBlackNapalm` | as above |

- **Battle Fortress, the empty one (Claude's call).** Chaos has two: `Infa_ChinaTankOverlord_PlayerVersion` (what the
  player builds, 8 empty seats) and `Infa_ChinaTankOverlord` (the AI's, which arrives with 7 Tank Hunters inside,
  `OCL_InfaBattleFortressInfantry`). With 29 stand-ins the AI's version would hand out 200+ free soldiers, so the copy
  uses the player's. One table value to flip if the user wants the loaded ones.
- udr's scripts add the two upgrade buttons to the power plant at slots 7 and 9. `Infa_ChinaPowerPlantCommandSet` has
  them free (1, 13, 14 used). Both upgrades are also on his war factory; buying at either place is the same upgrade.
- The one leftover stays China06's civilian Industrial Plant (`Tank_ChinaIndustrialPlant`), as for Tao.

### Rank powers with another name

| udr's script names | becomes |
|---|---|
| `SCIENCE_ChinaCarpetBomb` | `Early_SCIENCE_ChinaCarpetBomb` |
| `SCIENCE_Frenzy1/2/3` | `Early_SCIENCE_Frenzy1/2/3` |
| `SCIENCE_TankParadrop1/2/3` | `Infa_SCIENCE_InfantryParadrop1/2/3` |

Only in the player's `PLAYER_SCIENCE_AVAILABILITY`, `PLAYER_GRANT_SCIENCE` and `PLAYER_ACQUIRED_SCIENCE` lines, as
for Tao. `SCIENCE_ArtilleryBarrage1-3` and `SCIENCE_EMPPulse` have the same name on both promotion screens, so their
lines stay as they are and still apply.

- **Tank Paradrop locks become Infantry Paradrop locks** (told to the user 2026-12-12, no objection): udr hid Kwai's
  paradrop on China06, 08 and 10, so the copies hide the Infantry General's paradrop there.
- **Option 2 again** (the user's rule for Tao, 2026-12-09): a player lock on a power that is not on Kwai's promotion
  screen but is on the Infantry General's is set to `Available`. Today that opens Cluster Mines, Neutron Mines, Napalm
  Strike and his own Carpet Bomb (`Early_SCIENCE_ChinaCarpetBomb`, hidden by udr on 02 03 04 05 10).
  udr's locks on `SCIENCE_CashHack1-3` name a power he doesn't have (his is `Infa_SCIENCE_CashHack*`), so they do
  nothing, as they did for Kwai.
- **New rule: a lock on a science the gift move renames keeps udr's availability** (Claude's call). On China09 the
  dry run set udr's hidden lock on the spy-post science to `Available` after moving it to Kwai's science. That would
  do nothing (Kwai's science isn't on his screen), but the lock belongs to the gift and moves with it unchanged. For
  Tao this changes nothing (`Early_SCIENCE_ChinaCarpetBomb` is not on Tao's screen).
- China03's GLA reaction to "player got Red Guard Training" names plain `SCIENCE_RedGuardTraining`; his own is
  `Infa_SCIENCE_RedGuardTraining`, so only the Cluster Mines and Black Napalm parts of that rule can fire. It is udr's
  reaction rule, not a lock, and stays (as for Tao).

### Side-bar fix

Only one clash with the hidden plain Command Center this time (checked with `side_bar_clashes` on Chaos v49):

| His side-bar power | Plain CC power with the same type | Plain CC module |
|---|---|---|
| `Infa_SuperweaponCashHack` | `SuperweaponCashHack` | `ModuleTag_20` |

Each copy's `map.ini` gets a block at the end removing `ModuleTag_20` from `ChinaCommandCenter`. His other side-bar
powers that the plain CC also holds (Artillery Barrage, Cluster Mines, EMP, Carpet Bomb, Napalm) are the same power,
not just the same type, so they are no clash. Side effect: every plain China Command Center on the map loses Cash
Hack, also China03's ChinaOutpost and China08's intro scene. No udr script fires Cash Hack.

### China09's spy posts

udr's `map.ini` gives the spy posts `Early_SuperweaponChinaCarpetBomb` and his scripts grant the player its science
from the start, hidden. For Kwai that was a separate bomber. For the Infantry General it is **his own rank-power
Carpet Bomb**: the grant would give it to him free from minute one, on his Command Center and side bar. The copy moves
the gift to Kwai's `SuperweaponChinaCarpetBomb` exactly as the Tao copy does (`GIFTS`, unchanged): the spy posts call
their own bombers, and his own Carpet Bomb is bought by rank.

### Captured enemy Command Centers (Claude's call)

The build stops on any side-bar clash the copy gives the player that Kwai did not have on udr's map (`new_clashes`,
over everything the player can come to own). The dry run found three, all on enemy Command Centers the player can
capture, all with his Frenzy (`Early_SuperweaponFrenzy`, type `EARLY_SPECIAL_FRENZY`, which Chaos reuses):

| Map | Captured building | Its power with Frenzy's type |
|---|---|---|
| China05, China07 | `GLACommandCenter` | `SuperweaponMineTrap` |
| China12 | `AmericaCommandCenter` | `SuperweaponSuperSpectreGunship` |

Kwai has the same kind of clash on those maps already (Artillery Barrage, EMP and Carpet Bomb on 05/07; Spy Satellite
and Manticore Paradrop on 12): after a capture, a side-bar button may pick the captured building and do nothing,
while the button on his own Command Center still works. Removing these powers from the enemy's Command Centers would
change what the enemy can do. So the copies **accept these three**, each named in the Infantry table with its map;
the build still stops on any other new clash, and on an accepted one that no longer happens (Chaos changed).

## Non-goals

- Rebalancing beyond the stand-ins. A mission may play easier or harder; the user reports back.
- Mission text, briefings, voice lines, previews that mention Kwai.
- Plain China things (`ChinaPowerPlant`, the hidden `ChinaCommandCenter`, plain units a script makes).
- Fixing Kwai's own captured-Command-Center clashes on udr's maps.
- Special Weapons or another general now (one more table later).
- Any change to udr's originals, Chaos, or the Tao copies' content.

## Anti-goals (failure even if it "works")

- A Kwai unit, building or button reaching the player, other than the plain Battlemasters and China06's civilian
  Industrial Plant.
- A dead side-bar button other than the accepted captured-Command-Center cases.
- A map that fails to load (`RemoveModule` of a missing tag), or a placed object Chaos doesn't have.
- **Any byte of a Tao copy changing** because the build moved.

## Approaches

| | Approach | Trade-off |
|---|---|---|
| **1 (picked, "1 bro")** | One shared builder, one table per general. Tao's table is what `build_play_as_tao.py` has today; the Infantry table is new | Later fixes happen once; another general is one table. Touches a builder already tested in game: covered by rebuilding the Tao copies and comparing bytes |
| 2 | Copy the 557-line Tao builder into an Infantry one and change the names | Tao untouched, but every later fix twice (the truck fix would have been two edits) |

## How the shared builder works (Claude's calls)

- `tools/play_as.py` (new) holds the logic of today's `build_play_as_tao.py`: the name swap, the science and lock
  rules, the gift move, `may_own` / `new_clashes`, `fix_map_ini`, the China01 truck scripts, `check_chaos`, `build`,
  `main`. Each takes the general's table. One error class, `PlayAsMismatch`.
- Facts about udr's maps and Kwai stay shared: `KWAI`, `SOURCES`, the plain `CC`, `LEFTOVERS`, `GIFTS`, `DRAIN`,
  `TRUCK_MAPS` and the truck names/numbers, `UPGRADE_SLOTS`, `HAND_OVERS`.
- A general's table holds: the label (`"Tao"`, `"Infantry"`; the copy suffix is `" - " + label`), faction, object
  prefix, stand-ins, science renames, power plant, own Command Center, side-bar command set, plain-CC tags to remove
  with their powers, the expected clashes before the fix, the map.ini comment line, the script-name prefix
  (`PlayAsTao_` / `PlayAsInfantry_`; the truck scripts, flag, timer and spare truck are named from it), and the
  accepted new clashes per map (Tao: none).
- `build_play_as_tao.py` keeps working as now: same command, same output, and every name `tests/test_play_as_tao.py`
  and `tests/test_lend_lease_fix.py` use (`TaoMismatch` is `PlayAsMismatch`). The Tao tests are not edited.
- `build_play_as_infantry.py`: the Infantry table and `main`. Same `--maps` option.
- **Proof for Tao:** before writing anything to Maps, build the Tao copies with the moved builder into a scratch Maps
  folder (holding copies of udr's 12 sources) and compare every file with the twelve `... - Tao` folders in the
  user's Maps. They must match byte for byte. Checked on 2026-12-13 with today's builder, before the move: all 12
  rebuilt copies match the user's Maps byte for byte, so any difference after the move comes from the move.

## Safety checks (as for Tao, with the Infantry General's names)

- Refuse a map with no Kwai side, two, or an Infantry General side (already swapped); a `map.ini` that already changes
  `ChinaCommandCenter` `ModuleTag_20` or names a Kwai thing.
- Stop (`PlayAsMismatch`) when Chaos changed what the build relies on: a stand-in or science name missing; a rename
  not from Kwai's screen to his; power plant slots 7 or 9 taken; `ModuleTag_20` no longer `SuperweaponCashHack`; his
  clashes before the fix not exactly the one above, or any left after it; the gift move no longer right.
- An unknown Kwai name with no twin and no stand-in stops the build.
- Stop before writing a copy with a new clash that isn't accepted, or when an accepted one no longer happens.
- Tests re-read each copy and compare it to udr's map (objects and positions, teams, scripts with flags and order,
  waypoints, trigger areas); one test pins per map how many strings change and of which kind.
- udr's 12 source folders hash the same before and after the real build.

## Files

- New: `tools/play_as.py`, `build_play_as_infantry.py`, `tests/test_play_as_infantry.py`, `docs/play-as-infantry.md`.
- Changed: `build_play_as_tao.py` (the Tao table plus thin wrappers), `docs/play-as-tao.md` (one line: the build
  lives in `tools/play_as.py` now), `README.md` table, skill note `chaos-facts.md`, memory.
- Not touched: `tools/mapwrite.py` (another chat has uncommitted changes there in the main checkout),
  `tests/test_play_as_tao.py`.

## In-game checklist (for docs/play-as-infantry.md)

1. `China01 Chaos Tank - Infantry`, any difficulty: the starting army is his (Dragon Tanks where Kwai had Dragons,
   Battle Fortress where Kwai had the War Master), the dozer builds his buildings, the power plant sells Chain Guns
   and Black Napalm.
2. Rank high enough, any copy: buy Cash Hack. The side-bar button shows a clock and fires. Same for Frenzy and Carpet
   Bomb.
3. China07 or China10: the starting Battlemasters are plain Battlemasters; Emperor Overlords are Battle Fortresses.
4. China06, 08 or 10: Infantry Paradrop stays hidden on the promotion screen; Cluster Mines and Napalm Strike show.
5. China09: take a spy post; its button calls bombers. His own Carpet Bomb is bought separately and fires from the
   side bar.
6. China10: the opinion meter stays put.
7. China01 on Generals Vanguard: the intro plays to the end (nuke, flash, ruins, pan, control).
8. The Tao copies and udr's originals play as before.

## Left to the builder

- The exact form of the table (dataclass or dict) and the wrappers' bodies, as long as the Tao names and outputs stay.
- Where shared constants live, as long as `build_play_as_tao.X` still works for every name the tests use.
- Whether a stand-in changes a script's logic (a condition counting a unit type). Flag it if one does.
