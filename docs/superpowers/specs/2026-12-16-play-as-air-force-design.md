# Play as Air Force: udr's USA Chaos Laser missions as Granger (short design)

Approved by the user 2026-12-16 ("go ahead bro", after the short design in chat; earlier "bro on next set lets do your
recommendation").

## Intent

The user wants every Chaos general playable on the campaign maps (vault note "Chaos - Plain USA, China, GLA vs the
Generals"). Four picks had no set yet: USA Super Weapon, Air Force, Armor and GLA Salvage. This is the fifth play-as set
and the first on the USA side: udr's Townes missions (`USA01 Chaos Laser - Unlocked` ...) copied so the player is
General Granger, the Air Force General (`FactionAmericaAirForceGeneral`, prefix `AirF_`). Copies are named after the
general you play: `USA01 Chaos Air Force` ... (the user's 2026-12-15 naming rule). udr's maps stay as they are.

Goals: the same result the Toxin set gives, for Granger, on 11 missions. Non-goals: rebalancing, mission text, USA10.
Anti-goals: any change to the Tao, Infantry, Demolition or Toxin copies (their 48 folders must rebuild
byte-identical); any change to udr's folders or Chaos's files.

## Approaches

1. **Air Force on Townes's maps through the shared builder (picked, Claude's pick, the user handed it over).** A new
   `Source` table for udr's USA Laser maps plus Granger's `General` table. 38 of the 50 Laser names on the maps have
   an `AirF_` twin, and Granger's side-bar powers share no type with the plain USA Command Center, so the copies need
   no side-bar block. The Townes table is reused later for Super Weapon and Armor.
2. Super Weapon on Townes's maps: 11 names missing, but 4 side-bar clashes with the plain Command Center. Later.
3. Salvage on Kassad's maps: 15 core GLA things have no `Salv_` version (Scorpion, Scud Storm, Rocket Buggy, Battle
   Bus...). Later.

## The Townes source (Claude's calls, from udr's maps and the installed Chaos v49)

- `TOWNES_SOURCE`: label "Townes", map word "Laser - Unlocked", faction `FactionAmericaLaserGeneral`, prefix `Lazr_`,
  own Command Center `Lazr_AmericaCommandCenter`, side bar `Lazr_SpecialPowerShortcutUSA`, plain Command Center
  `AmericaCommandCenter`; no gifts, drain, truck maps or upgrade slots.
- Maps: USA01-09, 11, 12. **USA10 is left out**: its human side is plain `FactionAmerica` (the Burton mission), not
  Townes, so there is nothing to swap; the user plays udr's own USA10.
- The human side of each map is its only Laser side (USA05's is named `PlyrAmericaAirForce`, a Laser side despite the
  name): no kept sides.
- udr's `map.str` files (USA08) are empty, so the copies don't need one (the copy step only takes files named after
  the map, plus map.ini).

## Granger's table

- Twins: 38 `Lazr_X` -> `AirF_X` (Chaos spells some `Airf_`; the builder already matches in any case and writes
  Chaos's spelling). Every twin is something Granger can build.
- Stand-ins:
  - `Lazr_AmericaTankCrusader` (Laser Crusader, $900, 10 maps) -> `AirForce_AmericaTankCrusader` (Granger's Sheridan,
    $850, his tank in the War Factory's Crusader slot).
  - `Lazr_AmericaTankPaladin` (Laser Paladin, $1100: starting and reinforcement tanks on USA04, 07, 08, 10-12) ->
    `AmericaTankPaladin` (plain Paladin, $1200; Granger has none, so the gift stays as strong; the precedent is Toxin's
    plain Hijacker).
  - `Lazr_SCIENCE_Paradrop1/2/3` -> `SCIENCE_HALOdrop1/2/3` (USA01's player locks keep locking Granger's drop).
    Corrected after the final review: every player science lock on udr's maps sits in a script udr switched off, so
    nothing is locked for Townes or Granger; the renames only keep the lines pointing at his powers.
- Leftovers (kept as Townes's names: they sit only in conditions, lists and locks): `Lazr_AmericaParticleBombLauncher`
  (the ICBM), `Lazr_AmericaTankBigLaserTank`, `Lazr_AmericaVehicleIxDrone`, `Lazr_AmericaVehicleBattleDrone`,
  `Lazr_AmericaPDLTower`, `Lazr_AmericaPDLTowerReal`, `Lazr_CelebrusTurret`.
  - Side effect: udr's "the player built a superweapon" scripts (enemy Scud Storm / Karl Gerat countdowns on USA04,
    06, 07, 09, 11, 12; USA06's MiG raid; USA07's build speed; USA11's hunt) check the ICBM or the Particle Cannon.
    With Granger only the Particle Cannon (`AirF_` twin) sets them off. Corrected after the final review: some of
    those lines check only the ICBM (USA06's Scud Storms, USA07's build speed, USA11's hunt, USA12's Karl Gerat and
    second Scud Storm), so building never sets them off for Granger; see docs/play-as-air-force.md.
- Sciences, only in the player's science lines: `SCIENCE_SpectreGunshipSolo`, `...Solo2`, `...Solo3` ->
  `SCIENCE_SpectreGunship1/2/3`; `SCIENCE_EmergencyRepair1/2/3` -> `Early_SCIENCE_EmergencyRepair1/2/3`. All are on the
  two promotion screens (`renamable_sciences`).
- No unlocks: no player lock on udr's maps names a power only Granger can buy. His own extras (Carpet Bomb, B-1
  Lancer, Spy Drone, Pilot Training) carry no udr lock and open with rank.

## Side bar

- `side_bar_clashes(chaos, [AmericaCommandCenter, AirF_AmericaCommandCenter], side_bar=AirF_SpecialPowerShortcutUSA)`
  is `[]`: `cc_tags` `{}`, `expected_clashes` `[]`, `own_clashes` `[]`, and `no_fix` = all 11 maps (no map.ini block).
- **Accepted clashes (Claude's call, found in the dry run after the approval):** Granger's HALO Drop
  (`SuperweaponHALOdrop`) has the type `SPECIAL_AMBUSH`, the same as the GLA Rebel Ambush. Each of these maps places a
  capturable GLA Command Center: once the player captures it, the side-bar HALO Drop button can pick that building and
  do nothing (Townes's Paradrop has another type, so he never had this). The HALO Drop button on Granger's own Command
  Center keeps working. Removing the Rebel Ambush from GLA Command Centers would take it from the enemy too, so the copy
  accepts the clash, as the Toxin set did on GLA09:
  - USA01, 02, 04, 06, 08, 09, 11: `("SuperweaponHALOdrop", "GLACommandCenter", "SuperweaponRebelAmbush")`;
  - USA12: that one and `("SuperweaponHALOdrop", "Chem_GLACommandCenter", "Chem_SuperweaponRebelAmbush")` (a Toxin
    Command Center on the Civilian side).

## Builder additions (tools/play_as.py, build_udr_diff.py)

1. `TOWNES_SOURCE` as above.
2. `General.idle_sides` (`{source map: {sides}}`): sides that already have the general's faction on udr's map and
   nothing on them. USA12 has `PlyrAmericaAirForceGeneral`: one team, no placed objects, no scripts, named by no script
   line. The "already swapped" check skips these sides; the build stops unless each one has his faction and is still
   idle (no placed object on its teams, no scripts, no script line naming it or one of its teams).
3. map.ini `Object` blocks of source things move to the general's: USA09's `Object Lazr_AmericaCommandCenter` (build
   time 20 s) and `Object Lazr_AmericaWarFactory` (udr's free Sentry Drone Gun upgrade) become
   `AirF_AmericaCommandCenter` and `AirF_AmericaWarFactory`. A header naming a leftover, or a general's object that
   already has a block, stops the build; the "names source things" check stays for everything else. The older 48
   copies have no such blocks, so they don't change.
4. The build's map.ini line says "no side-bar block needed" when the table has no tags (now it prints an empty list).
5. `build_udr_diff._OURS` gets "Air Force", so the udr diff skips the copies.

## Dry run (scratch, 11 maps)

Strings swapped: faction 11, object 416, team_unit 131, param 306, science 9; no twin or lock lines; USA09's map.ini
was the only one stopped (addition 3) and USA12 the only map refused (addition 2).

## Left to the builder

Test layout (mirror `tests/test_play_as_toxin.py`), the doc `docs/play-as-air-force.md`, pinned change counts from the
first green run, the vault note's campaign table, the install into both Maps folders (GenLauncher's and Vanguard's;
udr's USA maps are in both), and the in-game checklist.
