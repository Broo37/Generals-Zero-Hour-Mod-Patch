# USA Chaos Air Force (General Granger)

Copies of udr's USA Chaos Laser missions where **the player is General Granger**, Chaos's Air Force General
(`FactionAmericaAirForceGeneral`, prefix `AirF_`), instead of Townes, the Laser General (2026-12-16, Claude's pick
after the user's "bro on next set lets do your recommendation"; the user wants every Chaos general playable on the
campaign maps). It is the fifth "pick your general" set and the first on udr's USA missions, after Tao and Infantry on
the China missions and Juhziz and Thrax on the GLA ones (`docs/play-as-tao.md`, `docs/play-as-infantry.md`,
`docs/play-as-demolition.md`, `docs/play-as-toxin.md`). udr's own maps are left as they are and still play as Townes.

Build: `python -I build_play_as_air_force.py` writes eleven folders `USA01 Chaos Air Force` ... `USA12 Chaos Air
Force` (no USA10) into `Documents\Command and Conquer Generals Zero Hour Data\Maps`; `--maps <folder>` builds
somewhere else. The logic is shared in `tools/play_as.py` (`TOWNES_SOURCE` is udr's USA side of it);
`build_play_as_air_force.py` is Granger's table.
Tests: `tests/test_play_as_air_force.py`, `tests/test_play_as.py` (and the other play-as tests, unchanged).
Design: `docs/superpowers/specs/2026-12-16-play-as-air-force-design.md`; plan:
`docs/superpowers/plans/2026-12-16-play-as-air-force.md`.

**Generals Vanguard** has its own Maps folder (`Documents\GeneralsX\GeneralsZH\Maps`): the 11 folders are copied there
too.

**USA10 has no copy.** Its player is plain USA (`FactionAmerica`, the Burton mission), not Townes, so there is
nothing to swap: play udr's own `USA10 Chaos Laser - Unlocked`.

## What changes in each copy

1. **The player's Townes side becomes Granger's.** It is the map's only Townes side (USA05's is named
   `PlyrAmericaAirForce` but has Townes's faction).
2. **Every Townes thing on the map becomes Granger's, whoever owns it**: placed objects, team unit lists and every
   script parameter naming a Townes object or rank power. `Lazr_X` becomes `AirF_X` (38 of the 50 Townes names udr's
   maps use have one: every building, the Rangers, Burton, Comanche, Avenger, the Particle Cannon...), otherwise the
   stand-in below, or stays where Granger has nothing like it.
3. Townes's Spectre Gunship and Emergency Repair locks aimed at the player use Granger's names (below).
4. **USA09's map.ini** changes for Townes's buildings move to Granger's (below).
5. **No side-bar block**: Granger's side-bar powers share no type with the plain USA Command Center's powers, so the
   copies need none (the China and GLA sets each needed one).

Plain USA things stay as udr placed them. Mission text, briefings, voice lines and previews still talk about Townes's
war. No rebalancing beyond the stand-ins.

### Stand-ins and leftovers (Townes things Granger has no version of)

| Townes's | Shown as | Where | Becomes | Shown as |
|---|---|---|---|---|
| `Lazr_AmericaTankCrusader` | Laser Crusader ($900) | your starting tanks on 02-08 and 11, USA05's reinforcements; the intro tanks of USA01 and USA06; USA04/05 checks and lists | `AirForce_AmericaTankCrusader` | Granger's Sheridan ($850), his tank in the War Factory's Crusader slot |
| `Lazr_AmericaTankPaladin` | Laser Paladin ($1100) | USA04's two gift tanks; your starting tanks on 08, 11 and 12 | `AmericaTankPaladin` | plain Paladin ($1200): Granger has none, so udr's gift tanks stay as strong |
| `Lazr_SCIENCE_Paradrop1/2/3` | Paradrop 1-3 | USA01's player locks (in a switched-off script, below) | `SCIENCE_HALOdrop1/2/3` | Granger's HALO Drop: the lock lines name his drop, should udr ever switch them on |

Leftovers stay Townes's names: they only sit in conditions, attack priorities, object lists and USA01's build locks,
never placed or created: the ICBM (`Lazr_AmericaParticleBombLauncher`), the B.L.T., the Ixian Infiltrator, the Battle
Drone, both Aegis PDL Towers and the Advanced Laser Turret.

**One side effect: udr's ICBM triggers.** Some of udr's scripts wake the enemy when the player builds a superweapon.
Granger has no ICBM, so a line that looks only for the ICBM never fires for him; a line that also counts the
Particle Cannon still does (corrected after the final review, checked on udr's maps; `test_superweapon_triggers`):

| Map | udr's script | What wakes it for Townes | For Granger |
|---|---|---|---|
| USA04 | Script 8398: the two Scud Storms | attacking them, an ICBM or a Particle Cannon | the same, without the ICBM |
| USA05 | Super weapon Condition | an ICBM or a Particle Cannon (phase two) | a Particle Cannon |
| USA06 | If_Has_PC: the MiG raid | a Particle Cannon or an ICBM | a Particle Cannon |
| USA06 | !Activate scuds: the three Scud Storms | the Chinese Command Center and missile silo gone, or 3 ICBMs | only the Chinese base targets gone |
| USA07 | Script 5564: Scud Storm 2 | attacking the Scud Storms, or 3 ICBMs / Particle Cannons / China nukes | the same, without the ICBMs |
| USA07 | Script 1249: enemy base BG01 builds faster | 2 ICBMs (or 2 China nukes) | never by building (a China nuke only) |
| USA09 | Turn On | an ICBM and a cannon, or 2 Particle Cannons | 2 Particle Cannons |
| USA11 | karl on  !: the Karl Gerat | attacking it or the Scud Storm, or 2 Particle Cannons / ICBMs | the same, without the ICBMs |
| USA11 | ALL OUT !: the final hunt | 3 ICBMs, with the Karl Gerat and Scud Storm destroyed | never |
| USA12 | turn on karl, turn on Scud 2 | attacking or destroying the GLA superweapons, ICBMs, captured GLA superweapons | the same, without the ICBMs |

So USA06, 07, 11 and 12 are a little easier for Granger than for Townes (USA06's `!kill em boi!` also names only the
ICBM but does nothing).

### Rank powers

| udr's script names | becomes |
|---|---|
| `SCIENCE_SpectreGunshipSolo`, `...Solo2`, `...Solo3` | `SCIENCE_SpectreGunship1/2/3` (Granger's Spectre) |
| `SCIENCE_EmergencyRepair1/2/3` | `Early_SCIENCE_EmergencyRepair1/2/3` (Granger's Emergency Repair) |
| `Lazr_SCIENCE_A10ThunderboltMissileStrike1/2/3` | `AirF_SCIENCE_A10ThunderboltMissileStrike1/2/3` (twin) |
| `Lazr_SCIENCE_Paradrop1/2/3` | `SCIENCE_HALOdrop1/2/3` (stand-in, above) |

Only in the player's science lines. **These lines never run:** every one sits in a script udr switched off and no
script switches on (USA01 `Limit Player Rank`, USA04 `TechTree_Setup`, USA05 `Setup_CommandBar`, USA06
`Setup_CommandBars` and `Give_FAE_Science`; these are udr's "Unlocked" maps), so nothing is hidden at the start, for
Townes or for Granger (corrected after the final review; `test_udrs_science_locks_are_switched_off`). The renames keep
the lines pointing at Granger's powers should udr switch them on. Daisy Cutter, Leaflet
Drop, MOAB and Pathfinder have the same names on both screens and stay. Some of udr's lines name plain USA powers
(`SCIENCE_A10ThunderboltMissileStrike2/3`, `SCIENCE_Paradrop2/3`) that neither general has: they did nothing for
Townes and do nothing for Granger. **Granger's own extras** (Carpet Bomb, B-1 Lancer, Spy Drone, Pilot Training) carry
no udr lock and open with rank. No lock was opened (no udr lock names a power only Granger can buy).

## USA09's map.ini

udr's USA09 map.ini changes two of Townes's buildings. The copy moves both blocks to Granger's buildings and keeps
every other byte:

```ini
Object AirF_AmericaCommandCenter     ; was Lazr_AmericaCommandCenter: builds in 20 s
...
Object AirF_AmericaWarFactory        ; was Lazr_AmericaWarFactory: hands out the Sentry Drone Gun upgrade
```

(`rename_ini_objects`; the build stops if a block names a leftover, a stand-in that is not Granger's own, or a
building that already has a block.) The drone gun upgrade udr hands out (`Upgrade_AmericaSentryDroneGun`) is the plain
USA Sentry Drone's: Townes's and Granger's Sentry Drones don't use it, so it shows nothing for either; the copy keeps
udr's grant as it is. The other maps' map.ini files name no Townes thing and are copied as they are;
USA04 and USA12 have none.

## USA12's unused Air Force side

udr's USA12 has a side `PlyrAmericaAirForceGeneral` with Granger's faction: one team, nothing placed, no scripts, named
by no script line. The copy leaves it (`IDLE_SIDES`); the build checks it is still idle every time, so the "already
swapped" check still catches a copy built twice.

## Side bar: captured GLA Command Centers

Granger's HALO Drop has the power type `SPECIAL_AMBUSH`, the same as the GLA Rebel Ambush (Townes's Paradrop had
another type). Eight maps place a GLA Command Center the player can capture; once you capture one, the side-bar HALO
Drop button may pick it and do nothing (the side bar picks the building by type, then fires the button's own power
on it; checked in the engine source, see `docs/play-as-toxin.md`). The HALO Drop button on your own Command Center
still works. Taking the Rebel Ambush off GLA Command Centers would take it from the enemy too, so the copies accept
it (`ACCEPTED_CLASHES`):

| Map | Building |
|---|---|
| USA01, 02, 04, 06, 08, 09, 11 | the enemy's GLA Command Center |
| USA12 | the enemy's GLA Command Center, and a Toxin Command Center on the Civilian side |

The build stops on any other new clash, and when an accepted one stops happening.

## Safety checks

- The build stops (`PlayAsMismatch`) when the installed Chaos changed what it relies on: a stand-in or science name
  missing or spelled differently; a rename not from Townes's screen to Granger's; any side-bar clash between his side
  bar and the plain USA Command Center.
- It stops before writing a copy with a side-bar clash Townes did not have and the table doesn't accept, or when an
  accepted one no longer happens.
- It refuses a map whose first Townes side is not the human side, a map already swapped, an idle side that is not
  idle or not Granger's, and a `map.ini` that names a Townes thing it cannot move.
- Only the planned strings change: the tests compare each copy with udr's map and pin per map how many strings change
  and of which kind (faction 11, objects / team units / script parameters 853, science names 9).
- **After a Chaos update, rebuild.**

## In-game checklist

1. `USA01 Chaos Air Force`, any difficulty: you are Granger (Air Force buildings and units, his promotion screen).
   _pending_
2. USA01: the promotion screen offers Granger's powers (HALO Drop, A-10, Spectre, Carpet Bomb, B-1 Lancer...) as your
   rank allows; udr's lock lines are switched off, so nothing is hidden. _pending_
3. Any map: once your rank allows, HALO Drop, A-10, Spectre, Carpet Bomb and the Particle Cannon fire from the side
   bar. _pending_
4. USA04: your two gift tanks are plain Paladins; USA02: your starting tanks are Sheridans. _pending_
5. USA04: building a Particle Cannon starts the two enemy Scud Storms' countdowns, as udr scripted. _pending_
6. USA09: your Command Center builds in about 20 s (udr's drone gun grant shows nothing, for Townes too). _pending_
7. `USA12 Chaos Air Force` loads and plays (the unused Air Force side is harmless). _pending_
8. `USA01 Chaos Air Force` loads and plays on Generals Vanguard. _pending_

## As built (2026-12-16)

- Built with `python -I build_play_as_air_force.py` into GenLauncher's Maps folder: 11 copies; every copy prints "no
  side-bar block needed"; USA09 moves its two Object blocks; USA12 leaves its idle Air Force side; USA01, 02, 04, 06,
  08, 09, 11 and 12 print their accepted capture clashes.
- Copied to Vanguard's Maps folder (`Documents\GeneralsX\GeneralsZH\Maps`); SHA-256 of all 34 files equal in both.
- `python -I build_udr_diff.py --a "USA09 Chaos Laser - Unlocked" --b "USA09 Chaos Air Force"` shows only the planned
  changes: the faction, 12 objects, 13 teams and 2 scripts `Lazr_` -> `AirF_` (the ICBM stays Townes's), and the two
  map.ini Object names.
- The Tao, Infantry, Demolition and Toxin copies rebuild byte-identical with the changed builder (48 folders compared
  with the user's Maps).
