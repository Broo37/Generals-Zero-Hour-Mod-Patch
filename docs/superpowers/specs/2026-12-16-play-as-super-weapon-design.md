# Play as Super Weapon: udr's USA Chaos Laser missions as Alexander (short design)

Approved by the user 2026-12-16 ("good to go bro", after the short design in chat; earlier "okay bro go" to Claude's
pick of Super Weapon as the next set).

## Intent

The user wants every Chaos general playable on the campaign maps (vault note "Chaos - Plain USA, China, GLA vs the
Generals"). Three picks had no set yet: USA Super Weapon, Armor and GLA Salvage. This is the sixth play-as set: udr's
Townes missions (`USA01 Chaos Laser - Unlocked` ...) copied so the player is General Alexander, the Super Weapon General
(`FactionAmericaSuperWeaponGeneral`, prefix `SupW_`). Copies are named after the general you play: `USA01 Chaos Super
Weapon` ... (the user's 2026-12-15 naming rule). udr's maps stay as they are.

Goals: the same result the Air Force set gives, for Alexander, on the same 11 missions. Non-goals: rebalancing, mission
text, USA10, udr's ICBM-only trigger lines (kept as udr wrote them, the user's "as usual" call on the Air Force set).
Anti-goals: any change to the Tao, Infantry, Demolition, Toxin or Air Force copies (their 59 folders must rebuild
byte-identical); any change to udr's folders or Chaos's files.

## Approaches

1. **Super Weapon on Townes's maps through the shared builder, no map.ini block (picked, Claude's pick, the user
   approved).** `TOWNES_SOURCE` (built for the Air Force set) plus Alexander's `General` table; no builder change. 39 of
   the 50 Laser names on the maps have a `SupW_` twin.
2. Same, with a map.ini block that takes the Carrier Airstrike off the plain USA Command Center on USA08/09: rejected.
   It would take it from every plain Command Center on those maps (allies' too, the user's scope rule), for a clash
   that only happens after the player captures one.
3. Armor or Salvage first: later sets (Armor's own table on the same source; Salvage lacks 15 core GLA things).

## Alexander's table (Claude's calls, from udr's maps and the installed Chaos v49)

- Source: `play_as.TOWNES_SOURCE` as it is (USA01-09, 11, 12; USA10's player is plain USA).
- Twins: 39 `Lazr_X` -> `SupW_X` (Chaos spells two `Supw_`: CIA Officer, SEAL; the builder matches in any case and writes
  Chaos's spelling). All 36 objects are things Alexander can build; the 3 others are Townes's A-10 levels ->
  `SupW_SCIENCE_A10ThunderboltMissileStrike1/2/3`. The Laser Crusader ($900) becomes his own Crusader ($800).
- Stand-ins:
  - `Lazr_AmericaTankPaladin` (Laser Paladin, $1100) -> `AmericaTankPaladin` (plain Paladin, $1200; Alexander has none;
    the Air Force precedent).
  - `Lazr_SCIENCE_Paradrop1/2/3` -> `SCIENCE_TurretParadrop1/2/3` (his Turret Paradrop; udr's lines are in switched-off
    scripts, the names follow anyway).
- Leftovers (kept as Townes's names: they sit only in conditions, lists and locks), the Air Force set's seven:
  `Lazr_AmericaParticleBombLauncher` (the ICBM), `Lazr_AmericaTankBigLaserTank`, `Lazr_AmericaVehicleIxDrone`,
  `Lazr_AmericaVehicleBattleDrone`, `Lazr_AmericaPDLTower`, `Lazr_AmericaPDLTowerReal`, `Lazr_CelebrusTurret`. udr's
  ICBM-only trigger lines never fire for him; the Particle Cannon ones do (`SupW_AmericaParticleCannonUplink`), as for
  Granger.
- Sciences, only in the player's science lines: `SCIENCE_SpectreGunshipSolo`, `...Solo2`, `...Solo3` ->
  `SCIENCE_SpectreGunship1/2/3`. Emergency Repair 1-3 keep their names: Alexander's promotion screen uses Townes's.
  Corrected after the final review: `SCIENCE_LeafletDrop` -> `Early_SCIENCE_LeafletDrop` too (his Leaflet Drop has
  the other name; USA01/USA04's switched-off locks name it).
- No unlocks, no idle sides (USA12's unused side is an Air Force side, not his), no kept sides.
- USA09's map.ini blocks move to `SupW_AmericaCommandCenter` / `SupW_AmericaWarFactory` (the Air Force set's
  `rename_ini_objects`). The drone gun grant shows nothing for him either (his Sentry Drone doesn't use it).

## Side bar

- `side_bar_clashes([AmericaCommandCenter, SupW_AmericaCommandCenter], side_bar=SupW_SpecialPowerShortcutUSA)`:
  - plain Command Center: Turret Paradrop vs Paradrop (`ModuleTag_22`), his A-10 vs the plain A-10 (`ModuleTag_26`),
    Hypersonic Cruise Missile vs Carrier Airstrike (`ModuleTag_Hornet01`, both SPECIAL_CARPET_BOMB). These are
    `cc_tags` / `expected_clashes` so `check_chaos` still pins Chaos; `no_fix` = all 11 maps, so no copy gets a block
    (the build prints "no side-bar block (AmericaCommandCenter keeps ...)").
  - his own Command Center holds the Carpet Bomb and the Hypersonic Cruise Missile, one type: Chaos's own clash in every
    Super Weapon game -> `own_clashes` (the Toxin precedent; the engine fires the button's own power).
- Townes already had the Paradrop and A-10 clashes with the plain Command Center, so the copies add only one:
  **accepted on USA08 and USA09** `("SuperweaponHyperSonicCruiseMissile", "AmericaCommandCenter",
  "SuperweaponCarrierAirstrike")`. Those maps place plain USA Command Centers (USA08: 4, on intro, reinforcement and
  endgame sides; USA09: 1 on "America") that the player could capture; after a capture the side-bar Cruise Missile
  button may pick it and do nothing, while the button on his own Command Center keeps working. USA08 fires udr's
  scripted A-10 stings from one of them (`Endgame_Command`), which a block would not have touched (it is not one of the
  removed tags) but which shows these buildings are in use.
- No capture clash with GLA Command Centers (Granger's HALO Drop was the Air Force set's).

## Builder additions

None in `tools/play_as.py`. `build_udr_diff._OURS` gets "Super Weapon", so the udr diff skips the copies.

## Dry run (scratch, 11 maps)

Strings swapped: faction 11, object 416, team_unit 131, param 306, science 6; no unlock, twin or lock lines; USA09's
map.ini moves its two Object blocks; new clashes only on USA08 and USA09 (the accepted one).

## Left to the builder

Test layout (mirror `tests/test_play_as_air_force.py`), the doc `docs/play-as-super-weapon.md`, pinned change counts
from the first green run, the vault note's campaign table, the install into both Maps folders (GenLauncher's and
Vanguard's), and the in-game checklist.
