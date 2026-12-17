# Play as Demolition: udr's GLA Chaos Stealth missions with Juhziz - design

## Intent

The third "pick your general" set, after the Tao and Infantry copies of udr's China missions (`docs/play-as-tao.md`,
`docs/play-as-infantry.md`). This time the source is udr's twelve **"GLA0N Chaos Stealth Ver2"** missions (ModDB, May
2024), built for Kassad (Chaos's Stealth General, `FactionGLAStealthGeneral`, prefix `Slth_`). The player becomes
**Juhziz**, Chaos's Demolition General (`FactionGLADemolitionGeneral`, prefix `Demo_`). User, 2026-12-13/14: "next we do
gla map for general juhziz explosion bro"; "yes bro you are right" (udr's Kassad set, not the MD_GLA pack; GLA09's
enemy stays Kassad; sides that become yours mid-mission become Juhziz's; the shared builder learns a "from" general);
"yes bro your pick bro" (approach 1 below); "b bro i think i dont use the gla ambush" (question 2 below: GLA06 keeps
the enemy's ambush). Question 1 got no answer, so it stays on Claude's pick until the user says otherwise.

Success: the user picks "GLA0N Chaos Stealth Ver2 - Demolition" in the Skirmish map list and starts as Juhziz: his base,
army, buttons, rank tree and side-bar powers, and every side-bar power works, apart from the captured-enemy-Command-
Center cases Kassad already has on udr's maps and the Ambush button on GLA06 (both below). Nothing of Kassad's ends up in their hands except where Juhziz
has nothing like it (stand-ins below). The missions play the way udr wrote them. On GLA09 they fight Kassad as Juhziz.

## Goals

- Twelve new map folders `GLA01 Chaos Stealth Ver2 - Demolition` ... `GLA12 Chaos Stealth Ver2 - Demolition` in the
  user's Maps folder, written like the China copies (`tools/mapcopy.write_copy`: map, preview `.tga`, `.wak`, `map.ini`).
- Each copy gets:
  1. Every side whose faction is Kassad's becomes Juhziz's (`FactionGLADemolitionGeneral`), except GLA09's enemy
     sides. That covers the player's side and the sides that become yours: GLA08 `GLABase` (handed over whole by
     `PLAYER_TRANSFER_OWNERSHIP_PLAYER`), GLA11 `POWs` and `Late_Reinforcements`.
  2. Every Kassad thing on the map, whoever owns it, except what GLA09's enemy owns: `Slth_X` becomes `Demo_X` when
     Chaos has it, otherwise the stand-in below, or stays as it is where Juhziz has nothing like it (leftovers below).
     Placed objects, team unit lists, script parameters. As on the China maps, this includes things on other sides:
     GLA01's allied opening force (`GLAOpening`), GLA02's base handed to you (`FTWSTH`), GLA10's Command Center you
     find (`GLACivilian`), and udr's shared scripts that are about you (the enemy's target lists, "player has N of X"
     checks, build locks, button removals).
  3. Rank-power names in the player's science lines (below); the user's option-2 rule on locks.
  4. `map.ini`: the side-bar block (below), on every copy but GLA06's.
  5. The Karl Gerät is locked and unlocked with udr's Scud Storm (question 1 below).
- The shared builder learns the "from" general, and the 24 Tao and Infantry copies it writes stay **byte for byte**
  what is in the user's Maps folder today.

Recon on Chaos v49 and udr's 12 maps (2026-12-14, scratch probes `gla_recon1..22.py`): 42 distinct Kassad names, 34
with a `Demo_` twin. With the tables below the swap changes 15 factions, 308 placed objects, 15 team units, 257 script
parameters and 19 stand-ins, leaves 13 leftovers, and keeps GLA09's enemy (3 factions, 318 strings). No string is
owned by both GLA09's enemy and someone else. No build list names a Kassad thing outside GLA09's enemy, so build lists
need no swap (the string swap doesn't reach them anyway).

### GLA09: the enemy stays Kassad

GLA09's enemy is Kassad himself: `TheEnemy`, `TheEnemySub1`, `TheEnemySub2` (254 placed objects, their teams, build
lists and scripts), plus the intro side `example`, whose scripts show "Kassad's powers" (they spawn the enemy's
terrorists and fire `Slth_SuperweaponGPSScrambler`; its own faction is `FactionAmericaLaserGeneral`). Juhziz's table
names these four as **kept sides** for GLA09.

Who owns a string (the rule the build uses on every map; only GLA09 has kept sides):

| String | Owner |
|---|---|
| a side's faction | that side |
| a placed object | the side that owns its team |
| a team's unit type | the team's owner |
| a script parameter | the side the same line names (a side name, or a team's owner); if the line names none, the script's side |

A string whose owner is a kept side stays. On GLA09 that keeps, for example, `ThePlayer`'s voice cue "enemy has a
supply stash in area 2" (it names `TheEnemySub1`). The build stops if one line names both a kept side and another
side.

**Build locks are for everyone (found while planning, 2026-12-14; Claude's call).** `TECHTREE_MODIFY_BUILDABILITY_OBJECT`
names no player: the engine sets the lock on the building type for every player (`ScriptActions::doModifyBuildableStatus`
→ `GameLogic::setBuildableStatusOverride`, verified in source). GLA09's `ThePlayer` scripts "Byebye scuddy" (locks
`Slth_GLAScudStorm`, `Slth_GLABuildingAirpad`, `Slth_GLAVehicleUnderminer`) and "grant sneak attack (H)" (opens
`Slth_GLAScudStorm` and `Slth_GLAVehicleUnderminer` again) therefore lock Kassad's enemy too. Its build list holds two
`Slth_GLAScudStorm`, not built at the start. Swapping those lines would let the enemy build both Scud Storms from the
first minute. So on a map with kept sides, such a line keeps udr's Kassad name, and the copy adds the same line with
Juhziz's name right after it, in the same script. On GLA09 that is 3 added lines (Scud Storm twice, Airpad). The
Underminer lines are leftovers and get no twin. On the other maps no Kassad thing stays, so the lines are swapped as
before.

### Stand-ins and leftovers (Kassad things Juhziz has no version of)

A stand-in where the thing is on the map or counted in a check; a leftover where it only sits in a list, lock or
button removal that Juhziz can't meet anyway (he can't build it, so the line does nothing for him either way).

| Kassad's (Chaos name) | Shown as | Where | Becomes | Why |
|---|---|---|---|---|
| `Slth_GLAInfantryHijacker` | Hijacker ($600) | GLA10: 3 of yours + 1 placed; GLA12: your team; lists 05 10 12 | `GLAInfantryHijacker` | plain GLA's Hijacker ($400): the same vehicle thief, like the plain Battlemasters for Infantry. GLA10 hands you hijackers to steal vehicles, and Juhziz has no unit that can |
| `Slth_GLAInfantryRocketSniper` | Rocket Sniper ($600) | GLA01: 2 in the allied opening base | `Demo_GLAInfantryTunnelDefender` | his RPG Trooper: rocket infantry |
| `Slth_GLAInfantryFundamentalist` | Fundamentalist ($800) | GLA05: the US "infantry hunters" come when you have 6 (also 3 or 2 in other checks); lists 05 06 12 | `Demo_GLAInfantryFanatic` | his elite anti-infantry soldier ($1337), so udr's "too many fighters" checks still count something |
| `Slth_GLAVehicleUnderminer` | Underminer ($4000) | build locks 03-06 08-10 | leftover | |
| `Slth_Command_ConstructGLATankUnderminer` | its build button | button removals 01 02 04 | leftover | |
| `Slth_GLAMachineGunSite` | Machine Gun Site | GLA12 list | leftover | |
| `Slth_GLAVehicleAdvancedBiplane` | Advanced Biplane | GLA12 list | leftover | |

On GLA09 the Hijackers, Rocket Sniper and Machine Gun Sites are the enemy's and stay Kassad's.

### Rank powers

Renames, only in the player's `PLAYER_SCIENCE_AVAILABILITY`, `PLAYER_GRANT_SCIENCE` and `PLAYER_ACQUIRED_SCIENCE` lines:

| udr's script names | becomes | Why |
|---|---|---|
| `SCIENCE_RebelAmbush1/2/3` | `SCIENCE_TerroristAmbush1/2/3` | the same power line: same promotion-screen slots (rank 3, 4-6), same side-bar slot and type (`SPECIAL_AMBUSH`) |

udr hides Rebel Ambush levels on 01-05 and 08-11 (level 1 only on 01 03 08 10 11; only level 3 on 05), so the copies hide the same
Terrorist Ambush levels. `SCIENCE_RebelAmbush2` is not on Kassad's screen (Chaos's button for it is missing, so Kassad
can never get levels 2 and 3), but it is the step between 1 and 3. Without its rename, Juhziz would get level 2 where
udr hid it. The rename check therefore accepts a science on the source screen **or a prerequisite of one** (Claude's
call).

- **Option 2 again** (the user's rule for Tao, 2026-12-09): a player lock on a power Kassad can't buy but Juhziz can is
  set to `Available`. Today that opens **Marauder** (udr hid it on 01 03 11) and the **Black Market Nuke** (hidden on
  11).
- udr's locks on `SCIENCE_AnthraxBomb` name a power Juhziz doesn't have, so they do nothing, as udr's locks on the
  plain GPS Scrambler did nothing for Kassad. Juhziz's Black Market Nuke is a rank-8 power and is not treated as the
  Anthrax Bomb (Claude's call).
- Cash Bounty, Emergency Repair, Sneak Attack and Technical Training have the same names on both screens, so their
  lines stay as they are and still apply.

### Side-bar fix

GLA03-09, 11 and 12 give the player a hidden plain `GLACommandCenter` (unnamed, no script names it, outside the
playable area; on GLA08 it comes with `GLABase`). GLA01's belongs to the allied opening force (capturable), and GLA02
and GLA10 have none. Juhziz's side-bar Ambush (`Demo_SuperweaponRebelAmbush`) shares its type with that building's
`SuperweaponRebelAmbush` (`ModuleTag_11`). This is the only clash with it; his other side-bar powers the plain CC also
holds are the same power. Each copy's `map.ini` except GLA06's gets a block at the end removing `ModuleTag_11` from
`GLACommandCenter` (the China fix, with GLA names; on GLA02 and GLA10 it does nothing). The plain CC keeps its other
modules, so whatever udr's scripts give the player through it (the plain GPS Scrambler on 09 and 10) stays.

Side effect: every plain GLA Command Center on the map loses Rebel Ambush. That covers GLA01's allied opening force
and GLA12's Jarmen squad (its build list). No script on those maps fires Rebel Ambush, and no script grants its science
to an AI side. Whether a campaign AI buys sciences on its own was not checked in the engine source. GLA06 is the
exception (question 2).

### Captured enemy Command Centers (as for Infantry)

The build stops on any side-bar clash the copy gives the player that Kassad did not have (`new_clashes`, over
everything the player can come to own, now also the sides handed over whole). The dry run found one kind, on
`AmericaCommandCenter`s the player can capture on **GLA08, GLA10 and GLA12** (also with GLA08's `GLABase` and GLA12's
`PlyrChina`, both handed over whole, counted in): Juhziz's Demo Trap bombing run
(`SuperweaponGLADemoParaBombing`, type `SPECIAL_CARPET_BOMB`) shares its type with the US Carrier Airstrike
(`SuperweaponCarrierAirstrike`). Kassad has the same kind of clash there already (his Underminer power against the
Daisy Cutter). Removing the US power would change what the enemy can do, so Juhziz's table **accepts these three**,
each named with its map. The build still stops on any other new clash, and on an accepted one that no longer happens.

Found while planning (2026-12-14; Claude's call, the same rule): on **GLA09** the player can capture Kassad's own
`Slth_GLACommandCenter`. It holds the plain `SuperweaponRebelAmbush`, so after a capture Juhziz's Ambush button may pick
it. Kassad has no clash there (it is his own power). Removing it would change the enemy, and the user doesn't use the
Ambush, so the table accepts `(Demo_SuperweaponRebelAmbush, Slth_GLACommandCenter, SuperweaponRebelAmbush)` on GLA09.
GLA01 hands the player a whole side too (`EastSideForces`, eight Technicals): counted, it adds no clash.

### Question 1: the Karl Gerät (A, Claude's pick; the user hasn't chosen)

udr keeps Kassad's Scud Storm out of most missions: he removes its build button on 01 02 04 05 and makes it
unbuildable on 03 06 08 09 10 (GLA09 gives it back on Normal and Hard once you take the enemy's Sneak Attack Command
Center). Juhziz's worker builds a second superweapon, the **Karl Gerät** (`Demo_GLAKarlGeratSuperweapon`, $5000,
5-minute reload, like the Scud Storm). udr's lines don't name it, so as it stands Juhziz could build it from GLA01 on.

- **A (Claude's pick):** next to each of udr's Scud Storm lines for the player, the copy adds the same line for the
  Karl Gerät (button `Demo_Command_ConstructGLAKarlGeratSuperweapon` off `Demo_GLAInfantryWorker`, or buildability of
  `Demo_GLAKarlGeratSuperweapon`), in the same script, so it is locked and unlocked exactly when the Scud Storm is.
  11 lines on 9 maps (01-06, 08, 09, 10). It keeps udr's "no superweapon yet" plan; it is the only part of this
  build that adds a script line.
- **B:** leave it open: Juhziz's full kit, in the spirit of option 2. No extra lines.

### Question 2: GLA06's enemy Rebel Ambush (B, the user's call)

GLA06's enemy `Badguy02` has a plain GLA Command Center, and its script "Rebels Ready" fires Rebel Ambush from it.

- A: the fix above applies on GLA06 too. Juhziz's Ambush works there; the enemy loses its scripted Rebel Ambush.
- **B (picked: "b bro i think i dont use the gla ambush"):** GLA06's copy gets no side-bar block, and its table
  accepts the clash `(Demo_SuperweaponRebelAmbush, GLACommandCenter, SuperweaponRebelAmbush)` on GLA06. The enemy
  keeps its ambush, as udr wrote it. Juhziz's side-bar Ambush button may do nothing on that map, because the side bar
  can pick the player's hidden plain CC. The user doesn't use the Ambush.
- Claude's call: the other copies keep the fix. No enemy fires Rebel Ambush there, so it costs nothing, and the button
  works if the user ever presses it.

## Non-goals

- Rebalancing beyond the stand-ins. A mission may play easier or harder; the user reports back.
- Mission text, briefings, voice lines, previews that mention Kassad.
- Plain GLA things (the hidden `GLACommandCenter`, plain units a script makes), apart from the side-bar block.
- Fixing Kassad's own captured-Command-Center clashes on udr's maps.
- The MD_GLA pack, another GLA general, or more Juhziz sets now (one more table later).
- Any change to udr's originals, Chaos, or the Tao and Infantry copies' content.

## Anti-goals (failure even if it "works")

- A Kassad unit, building or button reaching the player, other than the leftovers above (which can't reach him).
- GLA09's enemy turning into Juhziz.
- A dead side-bar button other than the accepted cases (captured Command Centers; the Ambush on GLA06).
- A map that fails to load (`RemoveModule` of a missing tag), or a placed object Chaos doesn't have.
- **Any byte of a Tao or Infantry copy changing** because the builder grew.

## Approaches

| | Approach | Trade-off |
|---|---|---|
| **1 (picked, "yes bro your pick bro")** | Grow the shared builder: the "from" general becomes a table too (Kwai on the China maps, Kassad on the GLA maps), plus a kept-sides list per map | One place to fix bugs; the next set is two tables. Touches a builder whose copies are in game: covered by rebuilding the 24 China copies and comparing bytes |
| 2 | A separate GLA builder that copies the China logic | Quicker to start, but two copies of the same rules to keep in step |

## How the shared builder grows (Claude's calls)

- A **source table** (the "from" general) next to the general table: Kwai's holds what is module-level today (`KWAI`,
  `SOURCES`, prefix `Tank_`, `Tank_ChinaCommandCenter` and `Tank_SpecialPowerShortcutChina` from `build_lend_lease_fix`
  for the clash comparison, the plain `ChinaCommandCenter`, `LEFTOVERS`, `GIFTS`, `DRAIN`, `TRUCK_MAPS`,
  `UPGRADE_SLOTS`). Kassad's: the 12 GLA source names, `FactionGLAStealthGeneral`, `Slth_`, `Slth_GLACommandCenter`,
  `Slth_SpecialPowerShortcutGLA`, the plain `GLACommandCenter`, no gifts, drain, truck or upgrade slots. The plain CC
  moves to the source table because the side-bar block names it.
- The general table gains its source, its kept sides per map (Juhziz: GLA09's four) and its leftovers (Juhziz: the four
  above); the Tao and Infantry tables point at Kwai's source and keep China06's Industrial Plant as their leftover.
- **The player's side:** the first side in file order with the source's faction that is not a kept side. The build
  checks it is the map's human side, the engine's rule (`tools/scout_mission.player_side`: the first named side marked
  human). The player's science lines are that side's. Checked on all 24 maps: it is the human side every time, and on
  the China maps it is the one Kwai side, as today.
- `may_own` also follows `PLAYER_TRANSFER_OWNERSHIP_PLAYER` (a whole side handed over: everything placed on its teams).
  No China map has one, so the China clash results can't change.
- The upgrade-slot check runs only for a source with upgrade slots. The `map.ini` "names a source thing" check uses the
  source prefix.
- For the Karl Gerät (question 1) and GLA09's lock twins: a helper that adds a copy of an existing script action right after it in the same script, fixing
  the chunk sizes the way `mapswap.replace_strings` does. It goes in `tools/mapswap.py` or `tools/play_as.py`, not
  `tools/mapwrite.py` (another chat has uncommitted changes there in the main checkout). The Karl Gerät names need
  `ensure_names`-style additions to the map's name table only if they are new to it.
- `build_play_as_tao.py` and `build_play_as_infantry.py` keep their commands, outputs and every name their tests use.
- `build_play_as_demolition.py`: Juhziz's table and `main`. Same `--maps` option.
- **Proof for Tao and Infantry:** before writing anything to Maps, build both sets with the grown builder into a
  scratch Maps folder (holding copies of udr's 12 China sources) and compare every file with the 24 folders in the
  user's Maps. They must match byte for byte.

## Juhziz's table

- Label `Demolition` (copies `... - Demolition`), faction `FactionGLADemolitionGeneral`, prefix `Demo_`, source Kassad.
- Stand-ins and leftovers: the table above. Science renames: Rebel Ambush 1/2/3 to Terrorist Ambush 1/2/3.
- Own CC `Demo_GLACommandCenter`; side bar `Demo_SpecialPowerShortcutGLA`.
- Plain-CC tags `{ModuleTag_11: SuperweaponRebelAmbush}`; the expected clash before the fix
  `(Demo_SuperweaponRebelAmbush, GLACommandCenter, SuperweaponRebelAmbush)`. Maps without the side-bar block: GLA06.
- Kept sides `{GLA09: TheEnemy, TheEnemySub1, TheEnemySub2, example}`.
- Accepted clashes: on GLA08, GLA10, GLA12 `(SuperweaponGLADemoParaBombing, AmericaCommandCenter,
  SuperweaponCarrierAirstrike)`; on GLA06 `(Demo_SuperweaponRebelAmbush, GLACommandCenter, SuperweaponRebelAmbush)`;
  on GLA09 `(Demo_SuperweaponRebelAmbush, Slth_GLACommandCenter, SuperweaponRebelAmbush)`.
- Karl Gerät: the 11 Scud Storm lines per map (the recon list: button removals on 01 02 04 05; buildability on 03, 06,
  08 twice, 09 "Byebye scuddy", 10; GLA09 "grant sneak attack (H)" setting it back), each with its Karl Gerät twin.
- Script-name prefix `PlayAsDemolition_` (no truck scripts on GLA maps).

## Safety checks (as for Tao and Infantry, with Juhziz's names)

- Refuse a map with no Kassad side, a player side that isn't the human side, a Juhziz side already (already swapped),
  a kept side that is missing (`example` is not Kassad's, so only presence is checked), a `map.ini` that already changes `GLACommandCenter` `ModuleTag_11` or
  names a Kassad thing.
- Stop (`PlayAsMismatch`) when Chaos changed what the build relies on: a stand-in or science name missing; a rename not
  from Kassad's screen (or a prerequisite on it) to Juhziz's; `ModuleTag_11` no longer `SuperweaponRebelAmbush`; his
  clashes before the fix not exactly the one above, or any left after it (on GLA06, which has no fix, it stays as an
  accepted clash); the Karl Gerät building or button gone from Juhziz's worker, or udr's Scud Storm lines not where
  the table expects them.
- An unknown Kassad name with no twin, stand-in or leftover entry stops the build. So does one line naming a kept side
  and another side.
- Stop before writing a copy with a new clash that isn't accepted, or when an accepted one no longer happens.
- Tests re-read each copy and compare it to udr's map (objects and positions, teams, scripts with flags and order,
  waypoints, trigger areas); one test pins per map how many strings change and of which kind, and that GLA09's enemy
  strings are untouched.
- udr's 12 GLA source folders and the 24 China copies hash the same before and after the real build.

## Files

- New: `build_play_as_demolition.py`, `tests/test_play_as_demolition.py`, `docs/play-as-demolition.md`.
- Changed: `tools/play_as.py` (source table, kept sides, owner rule, player side, hand-over, rename check), possibly
  `tools/mapswap.py` (the Karl Gerät helper), `build_play_as_tao.py` and `build_play_as_infantry.py` (point at Kwai's source),
  `tests/test_play_as.py` and `tests/test_mapswap.py` (new tests), skill notes `chaos-facts.md` and `engine-facts.md`,
  memory. `README.md` stays: it lists no mission copies (no Tao or Infantry row either).
- Not touched: `tools/mapwrite.py`, `tests/test_play_as_tao.py`, `tests/test_play_as_infantry.py` (they must pass as
  they are).

## In-game checklist (for docs/play-as-demolition.md)

1. `GLA01 Chaos Stealth Ver2 - Demolition`, any difficulty: your base and units are Juhziz's (Demo workers, his Command
   Center and build menus); the allied opening force fights with his units.
2. Rank 3, any copy where udr allows it except GLA06: buy Terrorist Ambush. The side-bar button shows a clock and
   fires. Same for the Demo Trap bombing run and, at rank 8, the Black Market Nuke. (On GLA06 the Ambush button may do
   nothing; the enemy still springs its rebel ambush there.)
3. GLA01-04: the Terrorist Ambush levels udr hid stay hidden; Marauder shows on 01, 03 and 11, and the Black Market
   Nuke on 11.
4. Karl Gerät: not buildable on 01-06 and 08-10; buildable on 07, 11 and 12; on GLA09 (Normal or Hard)
   it unlocks with the Scud Storm when you take the Sneak Attack Command Center.
5. GLA08: when you reach the GLA base it becomes yours, with Juhziz's buildings.
6. GLA09: the enemy is still Kassad (his units, buildings, GPS Scrambler in the intro); you are Juhziz. The enemy
   doesn't build a Scud Storm before you take the Sneak Attack Command Center (as in udr's map).
7. GLA10: your starting hijackers are plain GLA Hijackers and can steal vehicles.
8. GLA11: freed POWs and the late reinforcements are Juhziz's units.
9. udr's originals and the Tao and Infantry copies play as before. On Generals Vanguard the new maps show after its next
   build (or a manual copy), as for Infantry.

## Left to the builder

- The exact form of the source table and the wrappers, as long as the Tao and Infantry names and outputs stay.
- How the owner rule finds "the side a line names" (side and team parameters), as long as the probe's results hold:
  no mixed lines, 318 kept strings on GLA09.
- Whether a stand-in changes a script's logic beyond the GLA05 counts noted above. Flag it if one does.
