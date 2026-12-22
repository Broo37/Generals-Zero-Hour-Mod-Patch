# China Chaos Infantry

Copies of udr's twelve China Chaos Tank missions where **the player is the Infantry General** (Chaos's "China
Man-Spam", `FactionChinaInfantryGeneral`) instead of Kwai (2026-12-12/13, the user's pick: "infantry bro i mean"). Same
idea as the Tao copies (`docs/play-as-tao.md`): a fresh general in a campaign the user likes. udr's own maps are left
as they are, and still play as Kwai.

Build: `python -I build_play_as_infantry.py` writes twelve folders `China01 Chaos Infantry` ...
`China12 Chaos Infantry` into `Documents\Command and Conquer Generals Zero Hour Data\Maps`. `--maps <folder>`
builds somewhere else. The logic is shared with the Tao copies in `tools/play_as.py`; `build_play_as_infantry.py` is
the Infantry General's table.
Names: since 2026-12-15 the copies are named like udr's maps, after the general you play (the user: "the naming is
confusing ... gla01 chaos demolition, please correct the other map too"; Tao's word is "Nuke", the user's pick). Until
then they were `China0N Chaos Tank - Infantry`; those folders were moved to `Maps_backup_2026-12-15_old_names` (in
both Maps folders). Saves made on the old names don't need the old folders: each save file carries its own copy of the
map.
Tests: `tests/test_play_as_infantry.py`, `tests/test_play_as.py` (and the Tao tests, unchanged).
Design: `docs/superpowers/specs/2026-12-13-play-as-infantry-design.md`; plan:
`docs/superpowers/plans/2026-12-13-play-as-infantry.md`.

**Generals Vanguard** has its own Maps folder (`Documents\GeneralsX\GeneralsZH\Maps`), filled by the Chaos-for-Vanguard
build (`docs/vanguard-chaos-install.md`). The new copies reach Vanguard on its next build, or by copying the 12
folders there.

## What changes in each copy

The same steps as the Tao copies, with the Infantry General's names:

1. The player's side (the one side with `FactionChinaTankGeneral`) becomes `FactionChinaInfantryGeneral`: his rank
   tree, side bar and general powers.
2. **Every Kwai thing on the map becomes his, whoever owns it**: placed objects, team unit lists and every script
   parameter naming a Kwai object or button. `Tank_X` becomes `Infa_X` (23 of the 32 Kwai names udr's maps use have
   one), otherwise the stand-in below.
3. The rank-power locks and grants aimed at the player use his names (table below).
4. `map.ini` gets one block at the end that makes his side-bar Cash Hack work (below).
5. China10 only: the ten "Score Degradation-N" scripts are switched off, so the opinion meter stays put.
6. China09 only: the spy posts' carpet bomb moves to Kwai's carpet bomb (below).
7. China01 only: the spare nuke truck for the intro, as in the Tao copy (`docs/play-as-tao.md`, "China01's nuke
   truck"). A new army changes the parade fight, and Vanguard replays it the same way every match. The four scripts
   are named `PlayAsInfantry_...`.

Plain China things stay, as for Tao. Mission text, briefings and voice lines still talk about Kwai's war; the preview
is udr's. No rebalancing beyond the stand-ins.

### Stand-ins (Kwai things the Infantry General has no version of)

| Kwai's | Shown as | How many (maps) | Stand-in | Shown as |
|---|---|---|---|---|
| `Tank_ChinaTankBattleMaster` | Battlemaster ($1000) | 29 (02 03 07 09 10 11) | `ChinaTankBattleMaster` | plain China Battlemaster ($700), **the user's pick** |
| `Tank_ChinaTankOriginalEmperor` | Emperor Overlord ($2800) | 18 (07 08 10 11 12) | `Infa_ChinaTankOverlord_PlayerVersion` | Battle Fortress ($1500) |
| `Tank_ChinaTankEmperor` | Object 279 ($3000) | 6 (07 12) | `Infa_ChinaTankOverlord_PlayerVersion` | Battle Fortress |
| `Tank_ChinaTankWarMaster` | War Master ($1500) | 5 (01 08 09) | `Infa_ChinaTankOverlord_PlayerVersion` | Battle Fortress |
| `Tank_ChinaSentryTower` | Ramjet Turret ($1200) | 6 (05 09) | `Infa_ChinaGattlingCannon` | Fortified Gattling Cannon ($1000) |
| `Tank_Command_ConstructChinaVehicleHackerVan` | Hack Van button | 1 (06) | `Ifna_Command_ConstructChinaVehicleHackerVan` | his Hack Van button (Chaos spells it `Ifna_`) |
| `Tank_Command_UpgradeChinaNuclearTanks` | Nuclear Tanks button | 9 maps | `Command_UpgradeChinaChainGuns` | Chain Guns |
| `Tank_Command_UpgradeChinaUraniumShells` | Uranium Shells button | 9 maps | `Command_UpgradeChinaBlackNapalm` | Black Napalm |
| `Tank_ChinaIndustrialPlant` | Industrial Plant ($2000) | 1 (06) | `Infa_ChinaWarFactory` | his War Factory ($2000), **the user's pick** (2026-12-20) |

- The plain Battlemasters are the ones udr hands you; the Infantry General can't build more.
- The Battle Fortress is the empty one he builds himself. Chaos's AI version (`Infa_ChinaTankOverlord`) arrives with 7
  Tank Hunters inside; with 29 stand-ins that would be 200+ free soldiers. One table value to flip.
- None of his units react to Kwai's Nuclear Tanks or Uranium Shells, so udr's two power-plant buttons (slots 7 and 9,
  each where udr put it) sell his vehicle upgrades instead. Both are also on his war factory: the same upgrade either
  way.
- China06's civilian base (a Power Plant, a Propaganda Center and an Industrial Plant near the GLA Arms Dealer, all
  Kwai's on udr's map and all capturable) is all his. Until 2026-12-20 the Industrial Plant stayed Kwai's (a "leftover":
  he has no building like it), so capturing it gave Kwai's Reactive Armor, Advanced Autoloader and Chain Guns. The user
  picked his War Factory ("1 bro"): same $2000, it sells Chain Guns like Kwai's plant, and it builds his tanks. No
  script names that plant or counts the player's War Factories; udr's free Chain Guns and Black Napalm come from his
  own named `WarFactory`, not this one.

### Rank powers with another name

| udr's script names | becomes |
|---|---|
| `SCIENCE_ChinaCarpetBomb` | `Early_SCIENCE_ChinaCarpetBomb` |
| `SCIENCE_Frenzy1/2/3` | `Early_SCIENCE_Frenzy1/2/3` |
| `SCIENCE_TankParadrop1/2/3` | `Infa_SCIENCE_InfantryParadrop1/2/3` |

Only in the player's `PLAYER_SCIENCE_AVAILABILITY`, `PLAYER_GRANT_SCIENCE` and `PLAYER_ACQUIRED_SCIENCE` lines.
`SCIENCE_ArtilleryBarrage1-3` and `SCIENCE_EMPPulse` have the same name on both promotion screens and stay.

- **udr's locks on Kwai's own powers carry over**: Carpet Bomb (China06), Frenzy 2 and 3 (02 08 09) and Frenzy 3 (03), and Tank
  Paradrop, which becomes the Infantry Paradrop: hidden on China06, 08 and 10, as udr hid Kwai's.
- **Locks that did nothing for Kwai do nothing for him** (the user's option 2 from the Tao copies): a player lock on a
  power not on Kwai's promotion screen but on his is set to `Available`. That opens Cluster Mines, Neutron Mines,
  Napalm Strike and his own Carpet Bomb (hidden by udr on 02 03 04 05 10). udr's Cash Hack locks name plain
  `SCIENCE_CashHack*`; his is `Infa_SCIENCE_CashHack*`, so those locks do nothing.
- **A lock on a science the gift move renames keeps udr's value** (China09, below).
- udr's grants stay (China10 and China11 Easy give Cluster Mines). China03's GLA reaction to "player got Red Guard
  Training" names the plain science; his is `Infa_SCIENCE_RedGuardTraining`, so only the Cluster Mines and Black Napalm
  parts of that rule can fire. It is udr's reaction, not a lock.

## The side-bar fix

Same cause as `docs/lend-lease-fix.md`. With the Infantry General only one side-bar power shares a type with another
power on the hidden plain Command Center:

| His side-bar power | Plain Command Center power with the same type | Its module |
|---|---|---|
| `Infa_SuperweaponCashHack` | `SuperweaponCashHack` | `ModuleTag_20` |

Each copy's `map.ini` gets at the end (China11 had none, so its copy gets one with just this):

```ini
; Play as Infantry (build_play_as_infantry.py): the plain China Command Center loses the power that shares a type with the Infantry General's side-bar Cash Hack
Object ChinaCommandCenter
  RemoveModule ModuleTag_20
End
```

His other side-bar powers the plain Command Center also holds (Artillery Barrage, Cluster Mines, EMP, Carpet Bomb,
Napalm) are the very same powers, so they are no clash. Every plain China Command Center on a map loses Cash Hack,
also China03's ChinaOutpost and China08's intro scene; no udr script fires Cash Hack.

### Captured enemy Command Centers

The build checks his side bar against everything the player can come to own (start, script hand-overs, capturable
buildings) and stops on a clash Kwai did not have. Three remain, and the table accepts them (`ACCEPTED_CLASHES`):

| Map | Building you'd capture | Its power with the same type as his Frenzy |
|---|---|---|
| China05, China07 | GLA Command Center | `SuperweaponMineTrap` |
| China12 | USA Command Center | `SuperweaponSuperSpectreGunship` |

Chaos gives his Frenzy (`Early_SuperweaponFrenzy`) the type `EARLY_SPECIAL_FRENZY`, which it reuses for those two.
After you capture that Command Center, the side-bar Frenzy button may pick it and do nothing; the Frenzy button on
your own Command Center still works. Kwai already has the same kind of clash on these maps (Artillery Barrage, EMP and
Carpet Bomb on 05/07; Spy Satellite and Manticore Paradrop on 12). Taking the powers off the enemy's Command Centers
would change what the enemy can do, so the copies leave them. The build stops on any other new clash, and when an
accepted one stops happening.

### China09's spy posts

udr's `map.ini` gives the spy posts `Early_SuperweaponChinaCarpetBomb`, and his scripts grant the player its science
from the start, hidden. For Kwai that was a separate bomber; for the Infantry General it is **his own rank-power
Carpet Bomb**, so the grant would give it to him free from minute one. The copy moves the gift to Kwai's carpet bomb,
exactly as the Tao copy does:

| udr's | becomes | where |
|---|---|---|
| `Early_SuperweaponChinaCarpetBomb` | `SuperweaponChinaCarpetBomb` | the spy post's power in `map.ini` (a comment names udr's) |
| `Early_SCIENCE_ChinaCarpetBomb` | `SCIENCE_ChinaCarpetBomb` | the player's grant and its hidden lock (2 each; the locks stay `Hidden`) |
| `Early_Command_ChinaCarpetBomb` | `Command_ChinaCarpetBomb` | the button udr's scripts put on the spy post (2) |

The spy posts call their own bombers; his own Carpet Bomb is bought by rank and fires from the side bar. udr's
"player has Carpet Bomb" check looks for his own (`Early_SCIENCE_ChinaCarpetBomb`).

## Safety checks

- The build stops (`PlayAsMismatch`) when the installed Chaos changed what it relies on: a stand-in or science name
  missing or spelled differently; a rename not from Kwai's promotion screen to his; his power plant slots 7 or 9
  taken; `ModuleTag_20` no longer holding `SuperweaponCashHack`; his side-bar clashes not exactly the one above before
  the fix, or any left after it; the gift move no longer right.
- It stops before writing a copy with a side-bar clash Kwai did not have and the table doesn't accept, or when an
  accepted one no longer happens.
- It refuses a map with no Kwai side, two, or an Infantry General side (already swapped), and a `map.ini` that already
  changes `ModuleTag_20` or names a Kwai thing.
- A Kwai name with no twin and no stand-in stops the build and names the string.
- Only the planned strings change: the tests compare each copy with udr's map (objects and positions, teams, scripts
  with flags and order, waypoints, trigger areas), and pin per map how many strings change and of which kind.
- **After a Chaos update, rebuild.**

## In-game checklist

Start the game again so the new maps show in the list (Skirmish).

1. `China01 Chaos Infantry`, any difficulty: the starting army is his (his Dragon Tanks, a Battle Fortress where
   Kwai had the War Master), the dozer builds his buildings, the power plant sells Chain Guns and Black Napalm.
   _pending_
2. Rank high enough, on any copy: buy Cash Hack. The side-bar button shows a clock and fires. Same for Frenzy and
   Carpet Bomb. _pending_
3. `China07` or `China10`: the starting Battlemasters are plain Battlemasters; Emperor Overlords are Battle Fortresses.
   _pending_
4. `China06`, `08` or `10`: Infantry Paradrop stays hidden on the general points screen; Cluster Mines and Napalm
   Strike show once you reach their rank. _pending_
5. `China09`: take a spy post (kill its guards); its button calls bombers. His own Carpet Bomb is bought separately and
   fires from the side bar. _pending_
6. `China10`: the opinion meter stays put. _pending_
7. `China01` on Generals Vanguard: the intro plays to the end (nuke, flash, ruins, pan, control at your base).
   _pending_
8. The Tao copies and udr's originals play as before. _pending_
9. `China06 Chaos Infantry`: the civilian base in the corner near the GLA Arms Dealer shows his Power Plant,
   Propaganda Center and a **War Factory** (no Industrial Plant). Capture the War Factory with a soldier: it builds
   his tanks and sells Chain Guns. _pending_

## As built (2026-12-13)

Strings swapped per copy:

| Copy | Faction | Objects | Team units | Script params | Sciences renamed | Locks set to Available | Gift names |
|---|---|---|---|---|---|---|---|
| China01 | 1 | 47 | 0 | 6 | 0 | 0 | 0 |
| China02 | 1 | 13 | 4 | 7 | 2 | 3 | 0 |
| China03 | 1 | 18 | 24 | 6 | 1 | 2 | 0 |
| China04 | 1 | 7 | 8 | 9 | 0 | 4 | 0 |
| China05 | 1 | 26 | 0 | 6 | 0 | 1 | 0 |
| China06 | 1 | 15 | 0 | 2 | 4 | 4 | 0 |
| China07 | 1 | 29 | 0 | 2 | 0 | 0 | 0 |
| China08 | 1 | 12 | 0 | 6 | 7 | 0 | 0 |
| China09 | 1 | 102 | 3 | 5 | 5 | 0 | 6 |
| China10 | 1 | 24 | 0 | 6 | 3 | 4 | 0 |
| China11 | 1 | 32 | 4 | 6 | 0 | 2 | 0 |
| China12 | 1 | 41 | 0 | 0 | 0 | 0 | 0 |

China01 also has the 4 spare-truck scripts; China10 its 10 drain scripts off; China05, 07 and 12 their accepted clash.

The Tao build moved into `tools/play_as.py` on the same branch: the moved builder rebuilt all 12 Tao copies into a
scratch folder, and every file matches the copies in the user's Maps byte for byte.

2026-12-20, China06's Industrial Plant becomes his War Factory (China06 objects 14 to 15): all 24 Tao and Infantry
copies were rebuilt into a scratch folder. Only the two China06 `.map` files differ from the installed ones, by that one
string each, with positions, teams, waypoints and areas unchanged. The two files were copied into both Maps folders
(GenLauncher and Vanguard) and their SHA-256 checked.
