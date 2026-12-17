# USA Chaos Armor (the Armor General)

Copies of udr's USA Chaos Laser missions where **the player is the Armor General** (`FactionAmericaArmorGeneral`,
prefix `Armor_`; Chaos's taunts call him Ironside) instead of Townes, the Laser General.
- **Why:** the user wants every Chaos general playable on the campaign maps.
- **When and who decided:** 2026-12-17, Claude's pick after the Super Weapon set. The user said "okay bro and go next
  sets bro", then "keep mammoth bro and go".
- **Where it fits:** the seventh "pick your general" set, and the third on udr's USA missions, after Granger
  (`docs/play-as-air-force.md`) and Alexander (`docs/play-as-super-weapon.md`). The China and GLA sets are
  `docs/play-as-tao.md`, `docs/play-as-infantry.md`, `docs/play-as-demolition.md` and `docs/play-as-toxin.md`.
- udr's own maps are left as they are and still play as Townes.

**Build:** `python -I build_play_as_armor.py` writes eleven folders, `USA01 Chaos Armor` ... `USA12 Chaos Armor` (no
USA10), into `Documents\Command and Conquer Generals Zero Hour Data\Maps`. `--maps <folder>` builds somewhere else.
- The logic is shared in `tools/play_as.py`, unchanged for this set. `TOWNES_SOURCE` is udr's USA side of it.
- `build_play_as_armor.py` is his table.

**Tests:** `tests/test_play_as_armor.py`, `tests/test_play_as.py` (and the other play-as tests, unchanged).

**Design:** `docs/superpowers/specs/2026-12-17-play-as-armor-design.md`. **Plan:**
`docs/superpowers/plans/2026-12-17-play-as-armor.md`.

**Generals Vanguard** has its own Maps folder (`Documents\GeneralsX\GeneralsZH\Maps`). The 11 folders are copied
there too.

**USA10 has no copy.** Its player is plain USA (`FactionAmerica`, the Burton mission), not Townes, so there is nothing
to swap. Play udr's own `USA10 Chaos Laser - Unlocked`.

## What changes in each copy

1. **The player's Townes side becomes his.** It is the map's only Townes side. (USA05's side is named
   `PlyrAmericaAirForce` but has Townes's faction.)
2. **Every Townes thing on the map becomes his, whoever owns it.** That covers placed objects, team unit lists, and
   every script parameter naming a Townes object or rank power.
   - `Lazr_X` becomes `Armor_X`. 32 of the 50 Townes names on udr's maps have one, and 30 of those are things he can
     build: every building, the Rangers, Colonel Burton, the Avenger (his is shown as Gladiator), and these, which
     change what you get:
     - **his Wraith** replaces the Laser Crusader ($1000, where Townes's was $900). You get it as your starting tanks
       on 02-08 and 11, in USA05's reinforcements, and as the intro tanks of USA01 and USA06.
     - **his Mammoth** replaces the Laser Paladin ($2000, where Townes's was $1100). You get it as USA04's two gift
       tanks, as your starting tanks on 08, 11 and 12, in USA08's Phase 3 team, and in USA11's Pathfinder
       reinforcement team (below). The user's call: "keep mammoth". The plain Paladin would have kept udr's balance
       closer.
     - **his superweapon, the Missile Silo** ($5000, the `Armor_` version of the Particle Cannon), replaces Townes's
       Laser Uplink Cannon.
     - **his Phalanx** replaces the Patriot.
   - Otherwise the name becomes the stand-in below, or stays where he has nothing like it. No copy names one of the two
     twins he can't build.
3. **Rank-power lock lines** (rank powers, below): Townes's Railgun Artillery science becomes his Mammoth Mattress
   science, and 5 of udr's hidden A-10 lock lines turn to Available.
4. **USA09's map.ini** changes for Townes's buildings move to his (below).
5. **No side-bar block** in any map.ini (below): every Command Center keeps all its powers.

Plain USA things stay as udr placed them. Mission text, briefings, voice lines and previews still talk about Townes's
war. There is no rebalancing beyond the twins and stand-ins.

### Stand-ins and leftovers (Townes things he has no version of)

| Townes's | Shown as | Where | Becomes | Shown as |
|---|---|---|---|---|
| `Lazr_AmericaVehicleTomahawk` | Railgun Artillery ($1600) | USA04's teamThePlayer (4) and TransportInfantry (2), USA11's player team (2) | `Armor_ArmericaVehicleHowitzer` | his Mammoth Mattress ($2000). Chaos's `Armor_AmericaVehicleTomahawk` is an old plain Tomahawk that no command set builds |
| `Lazr_AmericaVehicleComanche` | OP Laser Comanche ($1500) | USA05 (10, yours), USA03 (4, yours), USA01 (2, ChinookPlayer), USA09's player team (3) | `Armor_AmericaVehicleLittleBird` | his Missile Bird ($2000), his attack helicopter |
| `Lazr_AmericaFireBase` | Laser Designator Base ($1000) | yours on USA02 and USA06 | `AmericaFireBase` | plain Fire Base ($1000): same price and kind of building |
| `Lazr_AmericaInfantryChronoSoldier` | (no display name in Chaos) | 4 of yours on USA07 | `AmericaInfantryChronoSoldier` | plain Chrono Soldier |
| `Lazr_AmericaInfantryPathfinder` | Pathfinder ("Bush Wookie") | yours on USA06/07; teams on USA05, 06, 09, 11 | `AmericaInfantryPathfinder` | plain Pathfinder |
| `Lazr_SCIENCE_Paradrop1/2/3` | Para Drop 1-3 | USA01's player locks (in a switched-off script) | `SCIENCE_CrusaderParadrop1/2/3` | his SWAT ParaDrop |
| `Lazr_SCIENCE_A10ThunderboltMissileStrike1/2/3` | UCAV Air Strike 1-3 | USA01's player locks (switched off) | `SCIENCE_A10ThunderboltMissileStrike1/2/3` | his Freedom Strike (the plain A-10) |

**Leftovers** stay Townes's names. They only sit in conditions, attack priorities, object lists and USA01's build
locks, never placed or created:
- the ICBM (`Lazr_AmericaParticleBombLauncher`), the B.L.T., the Ixian Infiltrator and the Battle Drone;
- both Aegis PDL Towers and the Advanced Laser Turret;
- `Lazr_AmericaVehicleDualM198`: Chaos's `Armor_` version is an empty stub with no weapons;
- `Lazr_AmericaJetStealthFighter`: one object list on USA07.

### Side effects on udr's mission logic

- **USA11's GLA Rebel Ambush** fires when you have a War Factory, a Barracks, and a Fire Base or a Patriot. On the copy
  those are his War Factory and Barracks, plus the plain Fire Base or his Phalanx. He can't build a Fire Base, so the
  ambush comes once you have a Phalanx (`test_usa11_ambush_keeps_its_patriot_route`).
- **USA04's HillBase AI** counts your Comanches and Railgun Artillery. On the copy it counts your Missile Birds and
  Mammoth Mattresses, which he can build, so its logic still works.
- **USA11's Pathfinder reinforcements:** udr sends a C-130 with `DZ_Airport_PathfindersReinforce_Team` while you have
  2 or fewer Pathfinders. That team is plain Pathfinders, a Missile Defender, a Ranger, an Avenger, and a Paladin that
  is now his Mammoth. The copy counts the plain Pathfinder, which he can't build, so he always counts as lacking
  Pathfinders, and that team is the one he gets whenever udr's reinforcement chain reaches that check. Townes stops
  getting it once he has 3 (`test_usa11_pathfinder_reinforcements_count_plain_pathfinders`, found by the final
  review).

**udr's ICBM triggers** behave as they do for Granger and Alexander (`test_superweapon_triggers`). Some of udr's
scripts wake the enemy when the player builds a superweapon. He has no ICBM, so a line that looks only for the ICBM
never fires for him. A line that also counts the "Particle Cannon" (for him, the Missile Silo) still does. These lines
are kept as udr wrote them (the user's call on the Air Force set):

| Map | udr's script | What wakes it for Townes | For the Armor General |
|---|---|---|---|
| USA04 | Script 8398: the two Scud Storms | attacking them, an ICBM or a Particle Cannon | the same, with a Missile Silo and without the ICBM |
| USA05 | Super weapon Condition | an ICBM or a Particle Cannon (phase two) | a Missile Silo |
| USA06 | If_Has_PC: the MiG raid | a Particle Cannon or an ICBM | a Missile Silo |
| USA06 | !Activate scuds: the three Scud Storms | the Chinese Command Center and missile silo gone, or 3 ICBMs | only the Chinese base targets gone |
| USA07 | Script 5564: Scud Storm 2 | attacking the Scud Storms, or 3 ICBMs / Particle Cannons / China nukes | the same, with Missile Silos and without the ICBMs |
| USA07 | Script 1249: enemy base BG01 builds faster | 2 ICBMs (or 2 China nukes) | never by building (a China nuke only) |
| USA09 | Turn On | an ICBM and a cannon, or 2 Particle Cannons | 2 Missile Silos |
| USA11 | karl on  !: the Karl Gerat | attacking it or the Scud Storm, or 2 Particle Cannons / ICBMs | the same, with Missile Silos and without the ICBMs |
| USA11 | ALL OUT !: the final hunt | 3 ICBMs, with the Karl Gerat and Scud Storm destroyed | never |
| USA12 | turn on karl, turn on Scud 2 | attacking or destroying the GLA superweapons, ICBMs, captured GLA superweapons | the same, without the ICBMs |

So USA06, 07, 11 and 12 are a little easier for him than for Townes.

### Rank powers

- **One science rename** (`SCIENCES`): Townes's `SCIENCE_USALaserArtillary` (Railgun Artillery) becomes his
  `SCIENCE_Howitzer` (Mammoth Mattress), the science the Railgun's stand-in needs. It is in USA01's `Limit Player
  Rank` only. Added after the final review; `test_railgun_science_follows_the_stand_in` pins the pairing in Chaos.
- With the Para Drop and UCAV Air Strike stand-ins above, 7 science names are renamed, all on USA01.
- **Leaflet Drop, Fuel Air Bomb (Daisy Cutter) and Emergency Aid** have the same names on both promotion screens and
  stay.
- **Townes's Spectre Gunship (Solo 1-3), Pathfinder and Mega Mech (Mech Ambush)** are not on his promotion screen,
  and he has nothing like them. Their names stay as udr wrote them. `test_no_townes_science_left_where_he_has_his_own` fails if any
  other Townes-only science is left in the player's lines.
- **5 lines opened** (the Tao-set rule: a player lock on a power the source general can't buy but this general can goes
  to Available). These are udr's hidden plain A-10 levels 2 and 3, which are his Freedom Strike 2 and 3:

  | Map | udr's script | Lines |
  |---|---|---|
  | USA01 | Limit Player Rank | Freedom Strike 2, 3 |
  | USA04 | TechTree_Setup | Freedom Strike 2, 3 |
  | USA05 | Setup_CommandBar | Freedom Strike 3 |

- **These lines never run.** Every lock line sits in a script udr switched off and no script switches on (these are
  udr's "Unlocked" maps). Nothing is hidden at the start, for Townes or for him
  (`test_unlocks_are_the_plain_a10_in_switched_off_scripts`).
- **His own extras** (Mammoth, Mammoth Mattress, Tank Destroyer, ADMG Grenade Barrage, B52 Cruise Missile Strike)
  carry no udr lock and open with rank.

## USA09's map.ini

udr's USA09 map.ini changes two of Townes's buildings. The copy moves both blocks to his buildings and keeps every
other byte:

```ini
Object Armor_AmericaCommandCenter    ; was Lazr_AmericaCommandCenter: builds in 20 s
...
Object Armor_AmericaWarFactory       ; was Lazr_AmericaWarFactory: hands out the Sentry Drone Gun upgrade
```

- The move uses `rename_ini_objects`, from the Air Force set.
- udr's map.ini also removes the Strategy Center's spy tag. The copy keeps that line as it is.
- The drone gun upgrade udr hands out (`Upgrade_AmericaSentryDroneGun`) belongs to the plain USA Sentry Drone. It shows
  nothing for Townes either, and the copy keeps udr's grant as it is.
- The other maps' map.ini files name no Townes thing and are copied as they are.

## Side bar: no block, accepted capture clashes

The side bar picks a building by power type, then fires the button's own power on it. Its clock comes from that
building's first module of the type (checked in the engine source, see `docs/play-as-toxin.md`). Two of his side-bar
powers share a type with powers on buildings he could capture:

| His side-bar power | Shares a type with | Where (placed on udr's maps) |
|---|---|---|
| B52 Cruise Missile Strike | the plain USA Command Center's Carrier Airstrike (`ModuleTag_Hornet01`) | USA08 (4, on intro, reinforcement and endgame sides), USA09 (1, "America") |
| ADMG Grenade Barrage | the GLA Command Center's Skydiver Bomb | USA01, 02, 04, 06, 08, 09, 11, 12 |
| ADMG Grenade Barrage | the China Command Center's Artillery Barrage | USA06, 07 |
| ADMG Grenade Barrage | Thrax's GLA Command Center's Skydiver Bomb (`Chem_GLACommandCenter`, on the Civilian side) | USA12 |

- **When it matters:** only after the player captures one of these buildings. After that, the side-bar button of that
  type may pick it and do nothing, and its clock may show that building's. The button on his own Command Center keeps
  working.
- **Why no block:** a map.ini block would take the power from every such building on the map, allies' and enemies'
  too. So the copies have no block and accept the clashes per map (`ACCEPTED_CLASHES`, like Granger's HALO Drop).
- The build prints "no side-bar block (AmericaCommandCenter keeps ...)" and each accepted clash.
- **No own clash:** his own Command Center holds no two powers of one type.

## Safety checks

- **Chaos changed:** the build stops (`PlayAsMismatch`) when the installed Chaos changed what it relies on:
  - a stand-in name missing or spelled differently;
  - his side-bar clash with the plain USA Command Center no longer the B-52 one above (and the tag holding it);
  - a new clash with his own Command Center.
- **Unplanned clash:** it stops before writing a copy with a side-bar clash Townes did not have and the table doesn't
  accept, or when an accepted one no longer happens.
- **Wrong map:** it refuses a map whose first Townes side is not the human side, a map already swapped, and a `map.ini`
  that names a Townes thing it cannot move. That includes a stand-in that isn't his own, like the plain Fire Base.
- **Only the planned strings change:** the tests compare each copy with udr's map and pin, per map, how many strings
  change and of which kind:
  - faction 11;
  - objects, team units and script parameters 848;
  - unlocks 5;
  - science renames 1.
- **After a Chaos update, rebuild.**

## In-game checklist

1. `USA01 Chaos Armor`, any difficulty: you are the Armor General (his buildings, units and promotion screen).
   _pending_
2. Any map: once your rank allows, Freedom Strike, ADMG Grenade Barrage, SWAT ParaDrop, B52 Cruise Missile Strike and
   Fuel Air Bomb fire from the side bar. _pending_
3. USA02: your starting tanks are Wraiths. USA04: your two gift tanks are Mammoths. _pending_
4. USA05: your helicopters are Missile Birds. _pending_
5. USA04: building a Missile Silo starts the two enemy Scud Storms' countdowns, as udr scripted for the Particle
   Cannon. _pending_
6. USA11: once you have a War Factory, a Barracks and a Phalanx, the GLA Rebel Ambush comes. _pending_
7. USA09: your Command Center builds in about 20 s. _pending_
8. `USA12 Chaos Armor` loads and plays, and `USA01 Chaos Armor` loads and plays on Generals Vanguard. _pending_

## As built (2026-12-17)

- **Build:** `python -I build_play_as_armor.py` wrote 11 copies into GenLauncher's Maps folder.
  - Every copy printed "no side-bar block (AmericaCommandCenter keeps ModuleTag_Hornet01 SuperweaponCarrierAirstrike)".
  - USA09 moved its two Object blocks.
  - The accepted clashes printed on USA01, 02, 04, 06, 07, 08, 09, 11 and 12.
- **Vanguard:** copied to Vanguard's Maps folder (`Documents\GeneralsX\GeneralsZH\Maps`). SHA-256 of all 34 files is
  equal in both folders.
- **udr diff:** `python -I build_udr_diff.py --a "USA09 Chaos Laser - Unlocked" --b "USA09 Chaos Armor"` shows only
  the planned changes:
  - the faction;
  - 13 teams, 12 objects and 2 scripts: `Lazr_` -> `Armor_` names, with the plain Pathfinder as the stand-in. The ICBM
    stays Townes's;
  - the two map.ini Object names.
- **USA05's udr diff:** the faction, 10 Missile Birds among 56 objects, 10 teams and 26 scripts. Its one change that
  is not a name is the planned unlock: `SCIENCE_A10ThunderboltMissileStrike3` Hidden -> Available.
- **Tests:** `tools/` is unchanged, so the 70 older copies are untouched. The full suite ran 1410 tests OK.
- **Final review** (one fresh Opus reviewer): ready to merge, nothing Critical or Important. Two of its Minors were
  re-graded Important and fixed:
  - Townes's Railgun Artillery science was left in USA01's player locks, although its stand-in needs his
    `SCIENCE_Howitzer`. Added to `SCIENCES` (science renames 0 -> 1) and rebuilt. Only `USA01 Chaos Armor.map`
    changed; copied to Vanguard again (34 files equal).
  - USA11's Pathfinder reinforcements were missing from this doc. Added to the side effects, and the Mammoth list
    now names USA08's Phase 3 team and USA11's reinforcement team.
