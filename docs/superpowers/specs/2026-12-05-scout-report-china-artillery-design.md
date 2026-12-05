# Scout Report: China Chaos Artillery (design and worker brief)

2026-12-05. Extends the Scout Report (`docs/scout-report.md`, spec `2026-12-04-scout-report-design.md`) to udr's
**China Chaos Artillery General** campaign, China 01-12.

## Intent

The user played udr's China 01 Chaos Artillery General mission and got crushed early ("swarmed by 1 scud", "money
doesnt keep up with destroyed defense"), and was confused and angry because China01 of the China Chaos Tank campaign
was easy. A read of the map showed why (see "China 01, already read" below). The user now wants every mission of the
Artillery campaign analysed and put into their Obsidian vault the same way as the China Chaos Tank Scout Reports.

User's choices (2026-12-05):

- **Full Scout Report** per mission, like the China Chaos Tank notes (picture, enemy groups closest first, defense
  reach, routes, hidden traps, hand-written "How This Mission Plays", Your Answers), **plus a new "Why It's Hard"
  section**: what udr gives the enemy (money, ranks, sciences, upgrades, born-veteran units), what sets off its waves
  (including things the player builds), last-stand traps, money.
- **One note per mission, with a "Versions" part** for missions that come in two versions (Easy / Hard, Locked /
  Unlocked): what changes between them and what that means for the player.
- Roles: a claude-ds worker builds it (code, notes, tests), Codex reviews, the personal account copies the result into
  the vault. The builder never touches the vault.

## Missions

Maps folder: `C:\Users\admin\Documents\Command and Conquer Generals Zero Hour Data\Maps` (read only). Every folder holds
`<folder>.map`, `<folder>.tga` and `map.ini` (China 11 has no map.ini). China 12's folder also holds a stray
`MD_CHI12a.map` (a Nuke General map from another pack): ignore it, use the folder-named map. The player's faction is
`FactionChinaSpecialWeaponsGeneral` on every main map; its own buildings and units are named `Spec_...` (for example
`Spec_ChinaWarFactory`, `Spec_ChinaTankBattleMaster`). Check Chaos v49 for the general's display name (udr calls it the
Artillery General).

| Mission | Main map (picture and automatic part) | Version(s) |
|---|---|---|
| 01 | China 01 Chaos Artility General - Fully Unlocked (udr's spelling) | China 01 Chaos Artillery General - Soft (ours, see below) |
| 02 | China 02 Chaos Artillery General - Fully Unlocked HARD | ... - Fully Unlocked EASY |
| 03 | China 03 Chaos Artillery General - Fully Unlocked | ... - Fully Unlocked - Easy |
| 04 | China 04 Chaos Artillery General - Hard & Locked | ... - Easy & Unlocked |
| 05 | China 05 Chaos Artillery General | ... - Easy Mode |
| 06 | China 06 Chaos Artillery General - Hard & Locked | ... - Easy & Unlocked |
| 07 | China 07 Chaos Artillery General | ... - Easy |
| 08 | China 08 Chaos Artillery General | ... - Easy |
| 09 | China 09 Chaos Artillery General | ... - Easy |
| 10 | China 10 Chaos Artillery General | none (its map.ini carries our radar fix, backup `map.ini.bak-2026-12-01`) |
| 11 | China 11 Chaos Artillery General | none |
| 12 | China 12 Chaos Artillery General | none |

All 22 maps parse with `tools.scout_mission.Mission` (checked 2026-12-05).

## China 01, already read (2026-12-05, from the map file, not checked in a match)

Use these; check them against the dump, but do not spend a reader on China 01 from scratch.

- Script "add power ups" (GLA_1, every difficulty, runs at the start): GLA_1 gets $75,000, SCIENCE_Rank10,
  SCIENCE_TechnicalTraining, SCIENCE_CashBounty3, SCIENCE_MarauderTank, SCIENCE_ScudLauncher; its Black Market buys
  KVSK rifle, AP bullets, AP rockets, camouflage, buggy ammo, extra salvage, junk repair, worker shoes; its Palace buys
  Fortified Structures, Anthrax Beta, Arm the Mob, Toxin Shells; camo netting for the whole team.
- map.ini adds `VeterancyGainCreate StartingLevel = HEROIC, ScienceRequired = SCIENCE_TechnicalTraining` to about 50
  GLA units (Scud Launcher, Marauder, Quad Cannon, Toxin Truck, Rebels, aircraft...). GLA_1 has that science, so every
  one of those built later is born Heroic (Chaos GameData: HERO rate of fire 160%, damage 130%). Objects placed on the
  map exist before the script grants the science, so most likely they are not.
- The GLA has a full base: Command Center, Palace, Barracks, 2 Arms Dealers, Black Market, 3 Airpads, 35
  GLAMissileStation (Chaos "Flak Station", anti-air), 11 Demo_GLAATSite, 7 mortar sites, 12 demo traps, 10 Mega
  Marauders (1800 HP, $5000), 7 Airships, 13 Angry Mobs, 4 Jarmen Kell. The Tank campaign's China01 has no GLA base,
  no money, no production.
- Waves: AI teams "!tank team" (2 Marauders, 2 Quad Cannons, Rocket Buggy, Scud Launcher, Toxin Truck), "!inf team"
  and "!air team" (priority 20, max 1 alive each, on-create and enemy-sighted script "!fuck em !" = hunt) are built
  when their production condition "!player built shit trigger" is true: the player built `Spec_ChinaNuclearMissileLauncher`,
  or `Spec_ChinaPropagandaCenter` AND `Spec_ChinaInternetCenter`. Script "build up" switches on GLA base and unit
  construction on the same build. The tank team holds the map's only Scud Launcher (Chaos: range 550, 300 damage,
  10 s reload). "!Buiild workers" keeps 2 workers.
- Script "big red button": the first time the player attacks the nuke bunker (BigNuke), the GLA Command Center fires
  Ambush, Anthrax Bomb, Skydiver Bomb and Sneak Attack at waypoint "!fuck you vrig", which sits about 85 units from the
  player's Command Center, and PLAYER_HUNT(GLA_1) sends every GLA unit.
- Win: BigNuke destroyed (or owned by the player). Player money: $20,000 Easy, $15,000 Normal (EasySetup /
  MediumSetup, enabled from the intro), none set on Hard. TechSetup is off ("Fully Unlocked").
- The Soft version (`build_artillery01_soft.py`, the user's call): "big red button" and "build up" off, the wave
  condition script flagged for no difficulty (so the waves never start), no Scud in the tank team. Everything else as
  udr made it.

## Engine facts to respect

- `Team.cpp TeamPrototype::evaluateProductionCondition` (TheSuperHackers/GeneralsGameCode): an AI team's production
  condition script that is not flagged for the AI player's difficulty counts as always false; a missing script counts
  as always false; the script's on/off switch is NOT checked; a `delay` on the script makes it be checked every N
  seconds. So report waves per difficulty and ignore the switch for production conditions.
- `SET_MILLISECOND_TIMER(name, N)` = N seconds; `SET_TIMER(name, N)` = N frames (30 per second).
- Earlier verified (memory of this project): maps without a ThePlayer side make every side except neutral and
  PlyrCivilian the player's enemy; `SKIRMISH_FIRE_SPECIAL_POWER_AT_MOST_COST` aims at the human.

## What to build

1. **A third collection** in `build_scout_report.py`: folder "China Chaos Artillery", index "China Chaos Artillery -
   Scout Reports", about "udr's China Chaos Artillery (Artillery General)" (or the display name you find). Titles must
   not clash with the Tank notes or pictures (the vault's `Scout Maps` folder holds every picture): for example
   "China 01 Artillery" -> note "China 01 Artillery - Scout Report.md", picture "China 01 Artillery scout map.png".
   `short()` and `china_job()` assume "ChinaNN Chaos Tank" names; add what the Artillery folders need. The command
   line must be able to build just this collection.
2. **General-aware wording**: text that says "Tank General" for the "own" answers must name the mission's own general.
3. **"🔥 Why It's Hard"** (automatic, from the main map's scripts and map.ini; every item names its scripts):
   enemy money (give / set, repeating or not, per difficulty); sciences granted to enemy sides (readable names);
   upgrades enemy scripts buy (command buttons `Command_Upgrade...`); born-veteran units from map.ini
   `VeterancyGainCreate` (level, required science, and whether an enemy side gets that science); AI production teams
   and what their production condition checks, in plain words where recognisable (BUILT_BY_PLAYER, object counts,
   timers, flags, always), flagging a condition the player's own building sets off; last-stand / revenge scripts
   (conditions like NAMED_ATTACKED_BY_PLAYER / NAMED_DESTROYED on an enemy object whose actions fire powers or command
   buttons at a spot, or PLAYER_HUNT), with the spot's grid cell and how close it is to the player's start. Leave the
   section out when nothing is found.
4. **"📦 Versions"**: per version map, an automatic diff against the main map: scripts only in one; scripts whose
   switch, difficulty flags, conditions or actions differ (names, capped list); money amounts; enemy placed objects
   by template count; map.ini Object blocks only in one or changed; tech locks (TECHTREE_MODIFY_BUILDABILITY_OBJECT,
   PLAYER_SCIENCE_AVAILABILITY, COMMANDBAR_REMOVE_BUTTON...). Plus 1-3 hand lines per version saying what it means
   for the player.
5. **Hand notes** (`tools/scout_notes.py`): How This Mission Plays lines, areas, targets and an At a Glance row per
   mission (main map), and the version hand lines. Method: the reader brief and dump tools in
   `C:\Users\admin\AppData\Local\Temp\cnc-artillery-worker\` (written for the Tank campaign; adapt: Artillery General,
   `Spec_` names, plain China names in udr's checks most likely never count the player's things, "Fully Unlocked"
   usually means the TechSetup script is off). One reader per mission is fine. Accuracy over speed: check each
   mission's goal, lose check and biggest dangers against the dump yourself before they go in. The Tank campaign's
   China01-12 lines in `scout_notes.NOTES` are a cross-check only: udr changed these maps, never copy a claim unverified.
6. **At a Glance** table for the Artillery index.
7. **Docs**: a section in `docs/scout-report.md`; a short results section at the end of this spec.
8. **Tests** in the project's style (unittest; synthetic missions for the new detectors; real-map tests skip when the
   maps are missing). The full suite must pass: `py -3 -m unittest discover -s tests -t .` (about 4 minutes).
9. **Build** the collection into `dist\scout` (`China Chaos Artillery\` + its pictures in `Scout Maps\`) and look at
   a few pictures (Read the PNG) to check they are right.

## Rules

- Text search: `rg` (ripgrep) or the Grep tool only. Never run `grep`, `egrep`, `fgrep` or `git grep` in any form (this
  machine is short on memory).
- Work only in `D:\PROJECTFILE\Project_AI\cnc-generals-artillery` on branch `scout-china-artillery`. Commit there in
  logical steps. Never commit to main, never merge, never push.
- The Maps folder, the game folder and Chaos's archives: read only.
- Never touch the Obsidian vault.
- Keep udr's and Chaos's own names and spellings ("Artility", script names) when quoting them.
- Note style: short plain words for a casual player whose first language is not English; no programming words
  ("flag", "boolean", "subroutine"): say "the script", "the game".
- Commit messages end with:
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`

## Results (2026-12-05)

- Built: `dist\scout\China Chaos Artillery\China NN Artillery - Scout Report.md` (China 01-12), the index `China Chaos
  Artillery - Scout Reports.md` with the At a Glance table, and `dist\scout\Scout Maps\China NN Artillery scout
  map.png`. `--set artillery` builds only this collection.
- Why It's Hard and Versions are automatic (`tools/scout_hard.py`); the hand lines (How This Mission Plays, Glance,
  Versions) for China 02-12 came from eleven reader agents with exact evidence lines. Claude checked the goal, the lose
  check, the money, the team build checks and the main dangers against the dumps; China 01 was written by Claude.
- Fixed on the way: the team build check is found by its exact name (udr's names end in spaces); "player has credits"
  reads the game's way round (China 09's lines were wrong); udr's map.ini blocks are read at top-level kinds only (the
  born-Heroic lines were missing); scripts that never run are left out; the start leaves out the film's `CINE_` units
  (China 01's start moves A7 → B4, also in the Tank China01 note).
- Tests: 67 scout tests; full suite 739 OK. Not checked in a real match yet: born Heroic for units placed at the
  start, the Soft copy's effect, and the reader agents' open points (listed in the worker's report).
- 2026-12-05 (review fixes, from Codex's review): China 02's extra waves come when you hold MORE than $999 (the other
  credit lines were checked: China 07 and 09 were right); strikes count by who casts them, not the side a script is
  filed under (China 09's four casts and China 12's Particle Cannon and choke-zone casts now show), construction
  buttons left out; one-shot strikes that a reset chain switches back on say they repeat (China 07, 12); a script
  runs only on the difficulties where something that switches it on runs (China 10's B2-B4 ambushes: Normal only),
  and strike lines that differ only in the spot are one line; a plain build skips the Artillery collection when its
  maps are missing, and every asked-for map is checked before anything is written. 72 scout tests, full suite
  744 OK.
- 2026-12-05 (second review): a script also starts from a team callback (every `*Script` key of a team: on create,
  on destroyed, ...; on the difficulties where the team can exist: placed = all, else where a script creates,
  builds, recruits or merges into it, or where its production check runs), from a sequential-script action, and as
  a production check; China 03's Stronghold hunt line is back. Merged strike lines keep each number with its spot
  ("by N: 2 → A8; 3 → C8; 4 → A7", "only one each time"). The build checks each Challenge map against the
  archive's index before writing. Strike and hunt lines of all 12 notes compared with dd7069b: none gone; changes
  are the caster's name, the repeat wording, China 10's grouping and the lines the caster fix added (China 09, 12).
  Elsewhere China 06's "Cash Advance" gift is gone (its two scripts only switch each other on, so neither can
  start) and China 10's player money is per difficulty. 75 scout tests, full suite 747 OK.
- 2026-12-06: notes copied into the vault by claude-personal (13 notes, 12 pictures, link in the Game contents
  page). On the user's ask each note gets a Download line linking udr's ModDB page and the index a ModDB column
  (pages read from the ShockWave addons list in a browser; China 10-12 share one upload). 78 scout tests.
- 2026-12-06 (later): on the user's ask ("guide to beat the map that not soften mode") each note gets "🏆 How to
  Beat It" between Why It's Hard and Versions: 5-9 steps for the main map (`beat` in `tools/scout_notes.py`),
  drafted by twelve reader agents from the dumps, the Artillery roster and Chaos lookups, each step checked by
  Claude; every step names its sources, and a real-map test checks the cited scripts, cells and unit names.
  Hand lines corrected: China 04 and 06 (not every general power is hidden), China 05 (the Carpet Bomb is given
  to the plain China Air Field, so most likely never yours), China 12 (the choke-zone strike most likely comes
  once; one unit, not three, wakes the fake base's Jarmen Kell). 82 scout tests.
- 2026-12-06 (Codex review of ec011a1 / 339beb7): seven findings fixed. China 11's win counts only the last wave 6
  pair (teams with teamOnUnitDestroyedScript "Wave 6 Team Member Destroyed"; 8 / 15 / 18 is its whole size). Upgrade
  gifts checked against the object's command set (`scout_hard.button_lands`, also used for the enemy's "Upgrades
  bought"): China 06's / 11's Chain Guns, Black Napalm and Neutron Shells and China 12's Buggy Ammo, Booby Traps,
  Elite Guard, TOW and Supply Lines do nothing. China 09: Rebel Ambush above $20,000, Anthrax and the Nuke teams
  above $30,000. China 12: GLA_StartBuildingInfantry03 (US production gone or GLA base breached) unlocks stronger
  raids; Hard money = start money + $3,600. China 04: off-map buildings deleted by a script that can run are left
  out (`scout_report.deleted_by_name`; Tank China04/06/09 lines change the same way) and Mission_Fail_No_Units is a
  second loss route. China 12: `_repeat_text` says "at most once in all" when the needed flag comes back only from
  never re-armed one-shot scripts. China 10: Last Ditch Effort also fires at 12 or fewer GLA buildings. China 01:
  Hard money most likely $10,000 (GameData DefaultStartingCash, Multiplayer.ini default). 85 scout tests.
- 2026-12-06 (Codex re-check of 6e60987, engine source read): `button_lands` read TEAM_PARTIAL_USE_COMMANDBUTTON's
  first parameter (a percentage) as the team, so blank-team placements decided it and China 03/04/05/08 lost their
  Camo Netting lines; now `BUTTON_WHO` gives each action's own layout (regression test). China 04: Mission_Fail_No_Units
  is !evaluateSkirmishPlayerHasUnitsInArea, buildings included, so only "nothing of yours left" loses; the keep-units
  advice is gone. Scripted upgrades go through ProductionUpdate::queueUpgrade (refused if unaffordable, else charged,
  then researched; a deleted building loses it) and AI_PLAYER_BUILD_UPGRADE does nothing for a human: China 06 (Easy
  $7,500 / Normal $2,500 / Hard $0 after capture + System Hack; System Hack most likely finishes, 55 s of a ~63 s
  intro), China 08 (buy capture yourself), China 09 (capture $1,000; Chain Guns refused as already owned; Hard
  $9,000), China 11 (paid from start money that the intro replaces), China 12 (Hard $10,000 + $3,600 - radar $500 -
  capture $1,000 = $12,100, real-map test). China 04's System Hack (55 s) most likely never finishes before the intro
  deletes its Internet Cafe (~35 s); its note never promised it. 86 scout tests.
- 2026-12-06 (China10 Tank): How to Beat It for China10 Chaos Tank and the Tank campaign's ModDB page on every
  Tank note (claude-ds stopped at its usage limit before tests and commit; Claude finished them). The Rebel
  Ambush line fixed (the firing Command Center is on the map at H1). Team hunt sentence made stable. 89 scout
  tests.
