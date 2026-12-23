# China Chaos Nuke (Tao)

Copies of udr's twelve China Chaos Tank missions where **the player is Tao, the Nuke General**, instead of Kwai
(2026-12-09, the user's pick: "i just want fresh new general experience bro", "lets go tao bro"). udr's own maps are
left as they are, and still play as Kwai.

Build: `python -I build_play_as_tao.py` writes twelve folders `China01 Chaos Nuke` ... `China12 Chaos Nuke`
into `Documents\Command and Conquer Generals Zero Hour Data\Maps`. `--maps <folder>` builds somewhere else.
Since 2026-12-13 the logic lives in `tools/play_as.py`, shared with `build_play_as_infantry.py` (`docs/play-as-infantry.md`);
`build_play_as_tao.py` is Tao's table, and it still writes the same files byte for byte.
Names: since 2026-12-15 the copies are named like udr's maps, after the general you play (the user: "the naming is
confusing ... gla01 chaos demolition, please correct the other map too"; Tao's word is "Nuke", the user's pick). Until
then they were `China0N Chaos Tank - Tao`; those folders were moved to `Maps_backup_2026-12-15_old_names` (in both
Maps folders). Saves made on the old names don't need the old folders: each save file carries its own copy of the map.
Tests: `tests/test_play_as_tao.py`, `tests/test_mapswap.py`.
Design: `docs/superpowers/specs/2026-12-09-play-as-tao-design.md`; plan: `docs/superpowers/plans/2026-12-09-play-as-tao.md`.

## What changes in each copy

1. The player's side (the one side with `FactionChinaTankGeneral`; each map names it differently) becomes
   `FactionChinaNukeGeneral`. That gives Tao's rank tree, side bar and general powers.
2. **Every Kwai thing on the map becomes Tao's, whoever owns it**: placed objects, team unit lists and every script
   parameter that names a Kwai object or button. `Tank_X` becomes `Nuke_X`. Scripts hand units to the player in many
   ways (China01's extra tanks, China03's spare dozer by a team merge, China09's riders by their own on-create
   scripts, China12's pilots by a transfer), so swapping all of them keeps any Kwai unit from slipping through. Intro
   scenes and allied China units show Tao's tanks too.
3. The rank-power locks and grants aimed at the player use Tao's names (table below).
4. `map.ini` gets one block at the end that makes Tao's side-bar powers work (below).
5. China10 only: its ten "Score Degradation-N" scripts are switched off, like the No Opinion Drain copy
   (`build_china10_no_drain.stop_drain`), so the opinion meter stays put.
6. China09 only: the spy posts' carpet bomb moves to Kwai's carpet bomb (below), so it can't take over Tao's
   side-bar Carpet Bomb.

Plain China things (`ChinaPowerPlant`, `ChinaBunker`, the hidden `ChinaCommandCenter`, plain units a script makes) stay:
any China general gets those. Mission text, briefings and voice lines still talk about Kwai's war; the preview is
udr's. No rebalancing: a mission may play easier or harder as Tao.

### Stand-ins (Kwai things Tao has no version of)

| Kwai's | Shown as | Tao's stand-in | Why |
|---|---|---|---|
| `Tank_ChinaTankOriginalEmperor` | Emperor Overlord ($2800) | `Nuke_ChinaTankOverlord` | Tao's Overlord |
| `Tank_ChinaTankEmperor` | Object 279 ($3000) | `Nuke_ChinaTankOverlord` | Tao's biggest tank |
| `Tank_ChinaTankWarMaster` | War Master ($1500) | `Nuke_ChinaTankDevastator` | same tier ($1600) |
| `Tank_ChinaSentryTower` | Ramjet Turret ($1200) | `Nuke_ChinaGattlingCannon` | Tao's basic defense ($1000) |
| `Tank_Command_UpgradeChinaNuclearTanks` | Nuclear Tanks button | `Command_UpgradeChinaFusionReactors` | Tao's tank speed upgrade |
| `Tank_Command_UpgradeChinaUraniumShells` | Uranium Shells button | `Command_UpgradeChinaWGUraniumShells` | Tao's shell damage upgrade |
| `Tank_ChinaIndustrialPlant` | Industrial Plant ($2000) | `Nuke_ChinaNuclearResearchPlant` | Nuclear Research Plant ($1500): his tech building of the same kind (2026-12-20) |

udr's scripts put the two upgrade buttons on the power plant (slots 7 and 9), because the missile silo that normally
sells them is locked early on. Tao's power plant has the same slots free, so his power plant sells Fusion Reactors
and Weapons Grade Uranium Shells.

China06 has a small civilian base near the GLA Arms Dealer: a Power Plant, a Propaganda Center and an Industrial
Plant, all Kwai's on udr's map and all capturable. Until 2026-12-20 the Industrial Plant stayed Kwai's (it was listed
as a leftover Tao has no version of), so capturing it gave Tao Kwai's Reactive Armor, Advanced Autoloader and Chain
Guns. The user: "i played as tao but in the map still kwai's industrial plant". Tao's Nuclear Research Plant is the
same kind of building (needs the War Factory, sells his nuke upgrades, capturable), so the whole base is his now. No
script names that plant. Nothing Kwai's is left on any copy. WorldBuilder's object labels (for example
`Tank_ChinaTankDragon 2632`) still keep udr's text: they are names, not types, and no script uses them.

### Rank powers with another name for Tao

| udr's script names | becomes |
|---|---|
| `SCIENCE_ArtilleryBarrage1/2/3` | `Nuke_SCIENCE_ArtilleryBarrage1/2/3` |
| `SCIENCE_ChinaCarpetBomb` | `Nuke_SCIENCE_ChinaCarpetBomb` |

Only in `PLAYER_SCIENCE_AVAILABILITY`, `PLAYER_GRANT_SCIENCE` and `PLAYER_ACQUIRED_SCIENCE` lines whose player is the
player's side. The enemies' grants (China05's GLA sides, China10's AI, China12's enemies) stay.

**Locks that did nothing for Kwai do nothing for Tao** (the user's pick, 2026-12-09: "picked 2 bro"):
- udr's lock lines also hide Cash Hack 1-3, Emergency Repair 1-3, Cluster Mines, Neutron Mines and Artillery
  Training. Kwai can't buy any of these, so udr built and played the missions without those locks working. Tao can
  buy them all.
- In the copies, a player lock on a power that is not on Kwai's promotion screen but is on Tao's is set to
  `Available`. Artillery Training's locks are simply not renamed, so they still name a power Tao doesn't have.
- Locks on Kwai's own powers (Artillery Barrage, Carpet Bomb) carry over under Tao's names.
- udr's grants stay: China10 and China11 (Easy) give the player Cluster Mines.
- China03's GLA buys its Scorpion rocket upgrade when the player gets Red Guard Training, Cluster Mines or Black
  Napalm. That is udr's reaction rule, not a lock, and stays.
- Tao's own extras (Nuke Strike, Turbo Nuke Cannon, Devastator, Red Guard Training) aren't in udr's lists, so they
  follow rank only, as Kwai's extras did.

Two script checks name a swapped thing, and both keep working: China02's "the player built a Command Center" now
looks for Tao's, and China09's "the player has Carpet Bomb" looks for Tao's Carpet Bomb.

## The side-bar fix

Same cause as `docs/lend-lease-fix.md`: the side bar picks the building that fires a power by the power's **type**
(`Player::findMostReadyShortcutSpecialPowerOfType`), and each map gives the player a plain China Command Center (off
the map edge; on China12 a visible one). With Tao, three side-bar powers share a type with another power on it:

| Tao's side-bar power | Plain Command Center power with the same type | Its module |
|---|---|---|
| `Nuke_SuperweaponArtilleryBarrage` | `SuperweaponArtilleryBarrage` | `ModuleTag_17` |
| `Nuke_SuperweaponChinaCarpetBomb` | `Early_SuperweaponChinaCarpetBomb` | `ModuleTag_22` |
| `SuperweaponNukeStrike` | `SuperweaponNapalmStrike` | `ModuleTag_28` |

Each copy's `map.ini` gets this block at the end (in the file's own line endings; China11 had no `map.ini`, so its copy
gets one with just the block):

```ini
Object ChinaCommandCenter
  RemoveModule ModuleTag_17
  RemoveModule ModuleTag_22
  RemoveModule ModuleTag_28
End
```

Tao can't buy the plain versions of these powers, so nobody loses one. `ModuleTag_18` (Cluster Mines) stays: Tao's side
bar uses that same power.

The build checks every power on Tao's side bar against everything the player can come to own on each map: what it
starts with, what a script hands it (`TEAM_TRANSFER_TO_PLAYER`, `NAMED_TRANSFER_OWNERSHIP_PLAYER`, with those teams'
units) and the buildings it can capture (`KindOf CAPTURABLE`, with the `map.ini`'s changes). It stops on any clash
Kwai did not have on udr's map. Captured enemy Command Centers clash on China05, 07 and 12 for both generals; that is
udr's map, not the copy.

### China09's spy posts

udr's `map.ini` gives the three spy posts a carpet bomb (`Early_SuperweaponChinaCarpetBomb`), and his scripts hand the
posts to the player when their guards die. The player gets that power for free and hidden from the start
(`PLAYER_GRANT_SCIENCE Early_SCIENCE_ChinaCarpetBomb`), and the posts get its button. For Kwai this was a separate
bomber: his own Carpet Bomb has another type. Tao's side-bar Carpet Bomb shares the spy posts' type, so once Tao owns
a post and has bought his own Carpet Bomb, the side-bar button could pick the post and do nothing.

The copy moves the gift to Kwai's carpet bomb, a type no button on Tao's side bar has. It is the same bombers, the
same 3-minute timer and the same button picture:

| udr's | becomes | where |
|---|---|---|
| `Early_SuperweaponChinaCarpetBomb` | `SuperweaponChinaCarpetBomb` | the spy post's power in `map.ini` (a comment names udr's) |
| `Early_SCIENCE_ChinaCarpetBomb` | `SCIENCE_ChinaCarpetBomb` | the player's grant and its hidden lock (2 each) |
| `Early_Command_ChinaCarpetBomb` | `Command_ChinaCarpetBomb` | the button udr's scripts put on the spy post (2) |

So the spy posts call their own bombers, as they did for Kwai, and Tao's side-bar Carpet Bomb (bought at rank 5)
stays his own. Kwai's carpet bomb science turns on nothing else for Tao: only Kwai's buildings carry that power. udr's
"player has Carpet Bomb" check still looks for Tao's own Carpet Bomb. udr's two carpet-bomber chat lines listen for
`SuperweaponChinaCarpetBomb` by name, which is now the spy posts' power, so they go with the spy-post bombers.

## China01's nuke truck

udr's China01 intro waits for the GLA nuke truck (`INTROGLANukeTruck01`, a `CINE_ConvoyNuke` with 100 HP) to drive
into its blast area (`INTRONukeArea`). Only that (`INTRODetonation`) starts the nuke, the white flash, the ruins and the
pan back to the base. The truck drives through the parade fight. If it dies on the way, it only leaves wreckage, the
flash never comes, and the intro stops for good on its last shot (the close-up on the parade stand). Input stays off.

That is what happened on Generals Vanguard (2026-12-10), every time, with `China01 Chaos Nuke` and with a test
copy holding all three groups of swaps (infantry, buildings, tanks); any two of the groups played through, and so does
udr's original. Vanguard starts every match with the same random seed, so a copy plays its parade fight out the same way
each time. How it was found, with probe copies of the map:

1. The scripts keep running: a "win at 2.5 minutes" probe ended the match on time. The pan timer never ran out, and
   the log shows no ruins shot (no roads in view after about 59 s).
2. A probe giving DEFEAT when the truck dies before it is in the blast area gave DEFEAT.

What kills the truck is not known; the fix does not depend on it. The copy gets four once-only scripts, first on the
neutral side (`truck_fallback`, `TRUCK_SCRIPTS`):

| Script | When | Does |
|---|---|---|
| `PlayAsTao_TruckArrived` | udr's trigger: the truck enters the blast area | flag `PlayAsTao_TruckArrived` on |
| `PlayAsTao_TruckLateClock` | udr's last camera move starts (`INTROLookAtFrankAgainDelay` runs out) | 20 s timer `PlayAsTao_TruckLate` |
| `PlayAsTao_TruckLate` | that timer runs out and the truck never arrived | deletes the truck |
| `PlayAsTao_SpareTruck` | the truck is gone, never arrived, and the last camera move has started | a spare `CINE_ConvoyNuke` (`PlayAsTao_SpareNukeTruck`) at `INTROGLANukeTruckPathEnd` (inside the blast area) on the truck's team; udr's two lines making that team the enemy of the player and the civilians; the spare attacks the blast area; then udr's detonation lines byte for byte: panic sound off, the flash and end-of-parade timers, the music |

When the truck gets there, nothing new happens: udr's script runs as before. The flash and end-of-parade timers come
from the spare-truck script itself, so the scene plays to the end even if the spare dies too. The build stops
(`TaoMismatch`) unless udr's detonation, the lines that send the truck off, the last camera move's timer, the truck,
the waypoint inside the area, and the condition and action numbers are exactly as he wrote them. Only China01 gets
this (`TRUCK_MAPS`).

## Safety checks

- The build stops (`TaoMismatch`) when the installed Chaos changed what it relies on:
  - a stand-in or Tao science name is missing or spelled differently;
  - a renamed power is not on Kwai's promotion screen, or its Tao name not on Tao's (the screens are read from
    Chaos's `PurchaseScienceCommandSetRank1/3/8`);
  - Tao's power plant slots 7 or 9 are taken;
  - the plain Command Center's tags 17, 22 and 28 no longer hold those three powers (a `RemoveModule` of a missing
    tag stops the map loading);
  - Tao's side-bar clashes are not exactly those three before the fix, or any is left after it;
  - the spy posts' power no longer shares a type with Tao's side bar, Kwai's carpet bomb does, or the science and
    button names don't belong to the two powers.
- It stops before writing a copy that would give the player a side-bar clash Kwai did not have (see the side-bar fix).
- It refuses a map with no Kwai side, two Kwai sides, or a Tao side (already swapped), and a `map.ini` that already
  changes one of the three tags or names a Kwai thing.
- A Kwai name with no Tao twin and no stand-in stops the build and names the string. So does one that isn't a Chaos
  name at all.
- Only the planned strings change: the tests re-read each copy and compare it to udr's map (objects and positions,
  teams, scripts with their flags and order, waypoints, trigger areas). One test pins how many strings change per
  map and of which kind, so a udr or Chaos update shows up as a failing test.
- **After a Chaos update, rebuild.** The copies carry the swap as it was built.
- `tools/mapswap.py` changes strings of any length and fixes the size of every chunk that holds them. Edits are
  applied from the end of the file backwards.

## In-game checklist

Start the game again so the new maps show in the list (Skirmish).

1. `China01 Chaos Nuke`, any difficulty: the starting army is Tao's (R.A.D. Tanks where Kwai had Dragons), the
   dozer builds Tao's buildings, and the power plant sells Fusion Reactors and Weapons Grade Uranium Shells.
   _pending_
2. Rank 3 or later, on any copy: buy Artillery Barrage, Carpet Bomb or Nuke Strike. The side-bar button shows a clock
   and fires. _pending_
3. China01's extra tanks and China09's riders join as Tao's units. China03's spare dozer builds Tao's buildings.
   _pending_
4. `China10 Chaos Nuke`: the opinion meter stays put. _pending_
5. udr's originals still play as Kwai. _pending_
6. `China06 Chaos Nuke`: Cash Hack, Emergency Repair and Cluster Mines show on the general points screen once
   you reach their rank, while Artillery Barrage and Carpet Bomb stay hidden, as udr hid them for Kwai. _pending_
7. `China09 Chaos Nuke`: take a spy post (kill its guards). Select it: its carpet-bomb button calls bombers.
   Later buy Tao's own Carpet Bomb (rank 5): the side-bar button shows a clock and fires, also while the spy post's
   bomb is ready. _pending_
8. `China01 Chaos Nuke` on Generals Vanguard: the intro plays to the end. A nuke goes off at the parade, then
   the white flash, the ruins, the pan, and you get control at your base. **Passed 2026-12-11** (user: "the tao 1
   map is running well, I just finished it").
9. `China06 Chaos Nuke`: the civilian base in the corner near the GLA Arms Dealer shows Tao's Power Plant,
   Propaganda Center and a **Nuclear Research Plant** (no Industrial Plant). Capture it with a soldier: it sells
   Radiation Warheads, Isotope Stability, Fusion Reactors and the rest of his nuke upgrades.
   **Passed 2026-12-23** (user, on our Vanguard build; the game log shows a fresh start of this map).

## As built (2026-12-09)

Strings swapped per copy (from the build's output):

| Copy | Faction | Objects | Team units | Script params | Sciences renamed | Locks set to Available |
|---|---|---|---|---|---|---|
| China01 | 1 | 47 | 0 | 6 | 0 | 0 |
| China02 | 1 | 13 | 4 | 7 | 3 | 7 |
| China03 | 1 | 18 | 24 | 6 | 1 | 5 |
| China04 | 1 | 7 | 8 | 9 | 2 | 6 |
| China05 | 1 | 26 | 0 | 6 | 1 | 0 |
| China06 | 1 | 15 | 0 | 2 | 7 | 16 |
| China07 | 1 | 29 | 0 | 2 | 0 | 0 |
| China08 | 1 | 12 | 0 | 6 | 5 | 10 |
| China09 | 1 | 102 | 3 | 5 | 3 | 8 |
| China10 | 1 | 24 | 0 | 6 | 5 | 6 |
| China11 | 1 | 32 | 4 | 6 | 0 | 4 |
| China12 | 1 | 41 | 0 | 0 | 0 | 0 |

China10 also has its 10 drain scripts off. China09 also has its 6 spy-post gift names moved (final review fix, below).
Every `.tga` and `.wak` is byte-for-byte udr's, and every `map.ini` is udr's plus the block (China09's with the spy
post's power line moved). A dry run into a scratch Maps folder came first; udr's 12 source folders (39 files) hash
the same before and after the real build.

Final review (2026-12-09, a fresh reviewer on the whole branch): it found the China09 spy-post clash, and that the
side-bar test only looked at what the player starts with. Both are fixed above; China09's copy was rebuilt.

2026-12-20: China06's Industrial Plant became the Nuclear Research Plant (China06 objects 14 to 15). All 24 Tao and
Infantry copies were rebuilt into a scratch folder; only the two China06 `.map` files differ from the installed ones, by
that one string each. Both were copied into both Maps folders (GenLauncher and Vanguard), SHA-256 checked.

Tests: 1083 OK on the branch (63 in `test_play_as_tao.py`, 9 in `test_mapswap.py`, 1 new in `test_lend_lease_fix.py`,
1 new in `test_mapfile.py`). After the review fix's rebuild, only China09's copy changed (its `.map` and `map.ini`);
udr's 39 source files and the other 11 copies hash the same.
