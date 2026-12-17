# USA Chaos Super Weapon (General Alexander)

Copies of udr's USA Chaos Laser missions where **the player is General Alexander**, Chaos's Super Weapon General
(`FactionAmericaSuperWeaponGeneral`, prefix `SupW_`), instead of Townes, the Laser General (2026-12-16, Claude's pick
after the Air Force set; the user: "okay bro go", "good to go bro"; the user wants every Chaos general playable on the
campaign maps). It is the sixth "pick your general" set and the second on udr's USA missions, after Granger
(`docs/play-as-air-force.md`); the China and GLA sets are `docs/play-as-tao.md`, `docs/play-as-infantry.md`,
`docs/play-as-demolition.md` and `docs/play-as-toxin.md`. udr's own maps are left as they are and still play as Townes.

Build: `python -I build_play_as_super_weapon.py` writes eleven folders `USA01 Chaos Super Weapon` ... `USA12 Chaos
Super Weapon` (no USA10) into `Documents\Command and Conquer Generals Zero Hour Data\Maps`; `--maps <folder>` builds
somewhere else. The logic is shared in `tools/play_as.py` (unchanged for this set; `TOWNES_SOURCE` is udr's USA side of
it); `build_play_as_super_weapon.py` is Alexander's table.
Tests: `tests/test_play_as_super_weapon.py`, `tests/test_play_as.py` (and the other play-as tests, unchanged).
Design: `docs/superpowers/specs/2026-12-16-play-as-super-weapon-design.md`; plan:
`docs/superpowers/plans/2026-12-16-play-as-super-weapon.md`.

**Generals Vanguard** has its own Maps folder (`Documents\GeneralsX\GeneralsZH\Maps`): the 11 folders are copied there
too.

**USA10 has no copy.** Its player is plain USA (`FactionAmerica`, the Burton mission), not Townes, so there is
nothing to swap: play udr's own `USA10 Chaos Laser - Unlocked`.

## What changes in each copy

1. **The player's Townes side becomes Alexander's.** It is the map's only Townes side (USA05's is named
   `PlyrAmericaAirForce` but has Townes's faction).
2. **Every Townes thing on the map becomes Alexander's, whoever owns it**: placed objects, team unit lists and every
   script parameter naming a Townes object or rank power. `Lazr_X` becomes `SupW_X` (39 of the 50 Townes names udr's
   maps use have one: every building, the Rangers, Burton, Comanche, Avenger, the Particle Cannon, and **his own
   Crusader** ($800, where Townes's was $900: your starting tanks on 02-08 and 11, USA05's reinforcements, the intro
   tanks of USA01 and USA06)), otherwise the stand-in below, or stays where Alexander has nothing like it. Every twin
   is something he can build.
3. Townes's Spectre Gunship and Leaflet Drop lines aimed at the player use Alexander's names (below).
4. **USA09's map.ini** changes for Townes's buildings move to Alexander's (below).
5. **No side-bar block** in any map.ini (below): every plain USA Command Center keeps all its powers.

Plain USA things stay as udr placed them. Mission text, briefings, voice lines and previews still talk about Townes's
war. No rebalancing beyond the stand-ins.

### Stand-ins and leftovers (Townes things Alexander has no version of)

| Townes's | Shown as | Where | Becomes | Shown as |
|---|---|---|---|---|
| `Lazr_AmericaTankPaladin` | Laser Paladin ($1100) | USA04's two gift tanks; your starting tanks on 08, 11 and 12 | `AmericaTankPaladin` | plain Paladin ($1200): Alexander has none, so udr's gift tanks stay as strong |
| `Lazr_SCIENCE_Paradrop1/2/3` | Paradrop 1-3 | USA01's player locks (in a switched-off script, below) | `SCIENCE_TurretParadrop1/2/3` | his Turret Paradrop: the lock lines name his drop, should udr ever switch them on |

Leftovers stay Townes's names: they only sit in conditions, attack priorities, object lists and USA01's build locks,
never placed or created: the ICBM (`Lazr_AmericaParticleBombLauncher`), the B.L.T., the Ixian Infiltrator, the Battle
Drone, both Aegis PDL Towers and the Advanced Laser Turret.

**One side effect: udr's ICBM triggers** (the same as for Granger, `test_superweapon_triggers`). Some of udr's scripts
wake the enemy when the player builds a superweapon. Alexander has no ICBM, so a line that looks only for the ICBM
never fires for him; a line that also counts the Particle Cannon still does. Kept as udr wrote them (the user's call on
the Air Force set):

| Map | udr's script | What wakes it for Townes | For Alexander |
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

So USA06, 07, 11 and 12 are a little easier for Alexander than for Townes.

### Rank powers

| udr's script names | becomes |
|---|---|
| `SCIENCE_SpectreGunshipSolo`, `...Solo2`, `...Solo3` | `SCIENCE_SpectreGunship1/2/3` (Alexander's Spectre) |
| `SCIENCE_LeafletDrop` | `Early_SCIENCE_LeafletDrop` (Alexander's Leaflet Drop; added after the final review) |
| `Lazr_SCIENCE_A10ThunderboltMissileStrike1/2/3` | `SupW_SCIENCE_A10ThunderboltMissileStrike1/2/3` (twin) |
| `Lazr_SCIENCE_Paradrop1/2/3` | `SCIENCE_TurretParadrop1/2/3` (stand-in, above) |

Only in the player's science lines. **These lines never run:** every one sits in a script udr switched off and no
script switches on (USA01 `Limit Player Rank`, USA04 `TechTree_Setup`, USA05 `Setup_CommandBar`, USA06
`Setup_CommandBars` and `Give_FAE_Science`; these are udr's "Unlocked" maps), so nothing is hidden at the start, for
Townes or for Alexander. The renames keep the lines pointing at his powers should udr switch them on. Emergency
Repair, Daisy Cutter, MOAB and Pathfinder have the same names on both screens and stay; Townes's Mech Ambush and Laser
Artillery stay too, as udr wrote them (neither is on Alexander's promotion screen;
`test_no_townes_science_left_where_he_has_his_own` fails if any other Townes-only science is left in the player's
lines). **Alexander's own
extras** (Hypersonic Cruise Missile, Spy Drone, Shatterer, Enforcer...) carry no udr lock and open with rank. No lock
was opened (no udr lock names a power only Alexander can buy).

## USA09's map.ini

udr's USA09 map.ini changes two of Townes's buildings. The copy moves both blocks to Alexander's buildings and keeps
every other byte:

```ini
Object SupW_AmericaCommandCenter     ; was Lazr_AmericaCommandCenter: builds in 20 s
...
Object SupW_AmericaWarFactory        ; was Lazr_AmericaWarFactory: hands out the Sentry Drone Gun upgrade
```

(`rename_ini_objects`, from the Air Force set.) The drone gun upgrade udr hands out (`Upgrade_AmericaSentryDroneGun`)
is the plain USA Sentry Drone's: Townes's and Alexander's Sentry Drones don't use it, so it shows nothing for either;
the copy keeps udr's grant as it is. The other maps' map.ini files name no Townes thing and are copied as they are.

## Side bar: no block, one accepted clash

The side bar picks a building by power type, then fires the button's own power on it (checked in the engine source,
see `docs/play-as-toxin.md`). Three of Alexander's side-bar powers share a type with a power of the plain USA Command
Center:

| His side-bar power | Plain Command Center's | Townes had it? |
|---|---|---|
| Turret Paradrop | Paradrop (`ModuleTag_22`) | yes (his Paradrop) |
| A-10 Strike | A-10 Strike (`ModuleTag_26`) | yes (his A-10) |
| Hypersonic Cruise Missile | Carrier Airstrike (`ModuleTag_Hornet01`) | no |

It only matters when the player owns a plain USA Command Center. Only USA08 (four: the MOAB intro scene's, the intro
base's, the paradrop reinforcements' and the endgame side's `Endgame_Command`) and USA09 (one, on the "America" side)
place any, and the player could only get one by capturing it. After that, the side-bar Cruise Missile button may pick it and do nothing; the button on his own Command Center
still works. A map.ini block would take the Carrier Airstrike from every plain Command Center on the map, allies'
too (USA08 also fires udr's scripted A-10 strikes from its endgame Command Center), so the copies have no block and
accept the clash on USA08 and USA09 (`ACCEPTED_CLASHES`). The build prints "no side-bar block (AmericaCommandCenter
keeps ...)".

**Chaos's own clash:** Alexander's Command Center holds both the Carpet Bomb and the Hypersonic Cruise Missile, one
type, in every Super Weapon game (`OWN_CLASHES`, like Thrax's Acid Strike and Sturmtiger); the engine fires the
button's own power on it. Its side-bar clock can follow the Carpet Bomb's (which he can't buy): the readiness comes
from the building's first module of that type, and the Carpet Bomb comes first
(`test_own_clash_clock_follows_the_carpet_bomb`).

No captured-GLA clash this time (Granger's HALO Drop had one).

## Safety checks

- The build stops (`PlayAsMismatch`) when the installed Chaos changed what it relies on: a stand-in or science name
  missing or spelled differently; a rename not from Townes's screen to Alexander's; his side-bar clashes with the plain
  USA Command Center no longer the three above (and the tags holding them), or his own clash not the only one left.
- It stops before writing a copy with a side-bar clash Townes did not have and the table doesn't accept, or when an
  accepted one no longer happens.
- It refuses a map whose first Townes side is not the human side, a map already swapped, and a `map.ini` that names a
  Townes thing it cannot move.
- Only the planned strings change: the tests compare each copy with udr's map and pin per map how many strings change
  and of which kind (faction 11, objects / team units / script parameters 853, science names 8).
- **After a Chaos update, rebuild.**

## In-game checklist

1. `USA01 Chaos Super Weapon`, any difficulty: you are Alexander (his buildings, units and promotion screen).
   _pending_
2. Any map: once your rank allows, Turret Paradrop, A-10, Spectre, Hypersonic Cruise Missile, Daisy Cutter and the
   Particle Cannon fire from the side bar (the Cruise Missile's side-bar clock may show the Carpet Bomb's, Chaos's
   own). _pending_
3. USA02: your starting tanks are his Crusaders; USA04: your two gift tanks are plain Paladins. _pending_
4. USA04: building a Particle Cannon starts the two enemy Scud Storms' countdowns, as udr scripted. _pending_
5. USA08: udr's scripted A-10 strikes (fired from the endgame side's Command Center) still come. _pending_
6. USA09: your Command Center builds in about 20 s (udr's drone gun grant shows nothing, for Townes too). _pending_
7. `USA12 Chaos Super Weapon` loads and plays. _pending_
8. `USA01 Chaos Super Weapon` loads and plays on Generals Vanguard. _pending_

## As built (2026-12-16)

- Built with `python -I build_play_as_super_weapon.py` into GenLauncher's Maps folder: 11 copies; every copy prints
  "no side-bar block (AmericaCommandCenter keeps ...)" and Chaos's own Carpet Bomb clash; USA09 moves its two Object
  blocks; USA08 and USA09 print the accepted Cruise Missile clash.
- Copied to Vanguard's Maps folder (`Documents\GeneralsX\GeneralsZH\Maps`); SHA-256 of all 34 files equal in both.
- `python -I build_udr_diff.py --a "USA09 Chaos Laser - Unlocked" --b "USA09 Chaos Super Weapon"` shows only the
  planned changes: the faction, 12 objects, 13 teams and 2 scripts `Lazr_` -> `SupW_` (the ICBM stays Townes's), and
  the two map.ini Object names.
- `tools/` unchanged, so the 59 older copies are untouched; full suite 1359 tests OK.
- Final review (one fresh Opus reviewer): the doc said Leaflet Drop has the same name on both screens, but Alexander's
  is `Early_SCIENCE_LeafletDrop`. Added to `SCIENCES` (science renames 6 -> 8: USA01 4, USA04 3), rebuilt; only the
  USA01 and USA04 `.map` files changed, copied to Vanguard again (34 files equal). Also added the side-bar clock note
  to the own clash and checklist item 2. Full suite 1361 tests OK.
