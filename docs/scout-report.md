# Scout Report: enemy base notes for campaign and Generals Challenge missions

One Obsidian note and one picture per mission, read from the mission map and Chaos v49's own numbers:

- udr's **China Chaos Tank** campaign, China01-12 (played as the Tank General);
- the 9 **Generals Challenge** maps of Shockwave Chaos v49 (read out of `!Shw_Challenge.gib`). The player can pick any
  general there, so the answers come once per playable general (15), each in its own box that opens on a click.

Nothing is installed and no game file changes. Design: `docs/superpowers/specs/2026-12-04-scout-report-design.md`.

The China index note opens with an **At a Glance** table: per mission what wins it and up to three things worth
knowing first, shortened by hand from that mission's How This Mission Plays lines (`scout_notes.GLANCE`).

Each note has:

- the picture: north up like the minimap, 8x8 grid (letters left to right, numbers top to bottom), enemy objects by
  kind, numbered groups (1 = closest to your start), hidden traps, reinforcement spots, enemy routes and patrols,
  supplies and tech buildings, your start; hand-note areas: green = where you must go to win, red fill = an enemy
  getting there loses the mission, red outline = going in sets off the enemy; hand-note targets: green ring = destroy
  (or capture) it to win, cyan ring = keep it alive (also on a civilian side, which the picture otherwise leaves out:
  China02's goal buildings, China10's statues; one past the map edge is drawn at the edge, "off the map");
- an "Off the map" line when the map places buildings of yours past the playable edge (every China Chaos Tank map
  hides a plain Command Center there): most likely out of reach, so a lose check waiting for all your buildings to be
  gone most likely never fires;
- How This Mission Plays: hand-written lines with the script names they come from (China01-12 read from each script;
  Generals Challenge from the 2026-11-18 script read in `docs/challenge-maps-analysis.md`, the Private Tweaks add-on's
  own changes and the user's Thrax report);
- Enemy at the Start: counts by kind, longest-reach defense, superweapons, hidden units, and what the AI's build list
  adds later;
- Groups, Closest First: per group what it has, what it hits, its range; China: which of your ground units shoot
  farther than its defenses; Challenge: its longest reach;
- Hidden Traps by grid cell;
- Enemy Moves: reinforcement spots (teams, units added up, difficulty), routes ("ends near you") and patrol loops;
- Your Answers: Chaos's "Your best" against the enemy's most common kinds (as on the Unit Lookup page) and your
  longest ground reach; Challenge: one folded box per general (Obsidian `> [!tip]-` callout), each also saying which
  of its ground units shoot farther than the base's longest-reach defense;
- Worth Taking: supplies and tech buildings nobody at war owns;
- a short in-game checklist: the traps box only when the note has traps, the pink R box only when it has
  reinforcement spots.

## Build

```powershell
cd D:\PROJECTFILE\Project_AI\cnc-generals
python -I -m unittest discover -s tests -t . -p test_scout_report.py
python -I build_scout_report.py        # all; or name some: "China08 Chaos Tank" GC_ChemGeneral
python -I build_scout_report.py --set artillery   # one collection only: tank, challenge, artillery or stealth (repeatable)
```

Every map asked for (main and version maps) is checked before anything is written; a missing one stops the build
with the list. A plain build on a Maps folder without the whole Artillery or GLA Stealth pack skips that collection
and says so.

Output in `dist\scout` (never committed: Chaos's names and udr's maps), the same layout as the vault's
`Game\Generals\` folder, so copy the five folders there:

- `China Chaos Tank\ChinaNN - Scout Report.md` and the index `China Chaos Tank - Scout Reports.md`;
- `China Chaos Artillery\China NN Artillery - Scout Report.md` and the index `China Chaos Artillery - Scout Reports.md`;
- `GLA Chaos Stealth\GLANN Stealth - Scout Report.md` and the index `GLA Chaos Stealth - Scout Reports.md`;
- `Generals Challenge\GC <Name> - Scout Report.md` and the index `Generals Challenge - Scout Reports.md`;
- `Scout Maps\<title> scout map.png`: every picture in one folder (Obsidian finds `![[name.png]]` anywhere).

Code: `tools/scout_mission.py` (reads a map: placed objects, the AI build lists, sides, teams, scripts),
`tools/scout_report.py` (groups, numbers, note text), `tools/scout_picture.py` (the picture), `tools/scout_notes.py`
(hand-written mission notes and their trigger areas), `build_scout_report.py`. Tests: `tests/test_scout_report.py`.

## How the map is read

- Enemy sides: the sides the map names as enemies of the player (either way) plus their allies that are not the
  player's allies too (Townes's base turrets are sides of their own that only name Townes as an ally); civilians and
  film sides left out.
- Enemy objects: placed objects plus the AI build lists' "initially built" entries (the Generals Challenge bases, and
  parts of China08-12, exist only there). Entries the AI builds later are listed, not drawn.
- Your start: the `Player_1_Start` waypoint when the map has one (Generals Challenge), else the biggest bunch of your
  placed units on the map, leaving out the intro film's units (`CINE_...` kinds; China 01's parade had pulled the
  start to A7, now B4 at the base, for the Tank and the Artillery China 01), things past the map edge and crates
  (GLA12 Stealth).
- Defenses: buildings with a gun and a base-defense tag (`FS_BASE_DEFENSE` or `TECH_BASE_DEFENSE`, so the Missile
  Artillery Platform counts); a building's weapon shorter than 20 (a bunker's self-destruct) is not a gun.
- Generals Challenge maps have no preview picture: the background is drawn from the height map and the water.

## Limits

- It shows the enemy as the mission starts. What dies, what the enemy builds later beyond its build list, and *when*
  the script sends reinforcements are not tracked by the automatic part (the hand-written lines give the timing).
- Numbers are Chaos's own. A mission's `map.ini` can change an enemy kind; the note says when it does, but the numbers
  stay Chaos's. The Generals Challenge notes read Chaos's maps, not the Private Tweaks copies; the hand-written lines
  say what the add-on changes (money, the 20-minute truce, strike timing).
- "Your best" and "shoots farther" use everything the general builds (China: the Tank General; Challenge: each box's
  general); a mission may not let you build all of it.
- Hand-written notes were read from the scripts, not checked in a real match. China07-12 were read by six reader
  agents with exact evidence lines; Claude spot-checked the key claims (win and lose checks, timers, the credit
  comparison against the game source).

## China Chaos Artillery (the third collection)

udr's China Chaos Artillery campaign (China 01-12, played as Chaos's Artillery General,
`FactionChinaSpecialWeaponsGeneral`, which Chaos v49 calls "China Scumbag Artillery"). The maps live in folders like
`China 05 Chaos Artillery General`; where udr made a second map ("Fully Unlocked EASY", "Easy & Unlocked", "Easy
Mode", "Easy"; China 01 also has our own "Soft" copy), the main map is the one without those words. China 10-12 have
one map each. The list is `ARTILLERY` in `build_scout_report.py`.

Each note has a **Download** line under its Mission line, a link to udr's page on ModDB (C&C: ShockWave mod
addons; one upload holds China 10, 11 and 12), and the index has a ModDB column. The addresses are `ARTILLERY_PAGES`
in `build_scout_report.py`, copied from the addons list on 2026-12-06.

These notes have three extra parts, after How This Mission Plays (code: `tools/scout_hard.py` for the automatic
ones):

- **🔥 Why It's Hard** (automatic, from the scripts and the map.ini): money given to or set for the enemy (amount,
  once or repeating, which difficulty), sciences, upgrades bought, kinds born Heroic (udr's map.ini
  `VeterancyGainCreate StartingLevel = HEROIC` behind a science the enemy is given), the AI teams and what sets them
  off (marked when it is something *you* build), revenge scripts (attacking a building fires powers at your base or
  sends everyone to hunt, with the distance to your Command Center), and your own money per difficulty. Only scripts
  that can run count: a script that starts switched off and that nothing turns on, or a part that nothing calls, is
  left out.
- **🏆 How to Beat It** (hand-written, `tools/scout_notes.py`, key `beat`; between Why It's Hard and Versions): a
  numbered plan of 5-9 steps for the main map, never the Easy / Soft one, in the order the player meets them:
  opening, where and when the attacks come, what not to build or do, money, which groups to break first, each
  superweapon or strike, and the finish. It uses only what the Artillery General can build on that map after its
  locks. Each step ends with its sources (scripts, groups, cells, `roster`, `catalog`); times come from script
  timers, numbers from Chaos v49. The real-map test checks that every cited script exists in the main map, every
  cell is on the grid and every unit name is one the catalog knows for the player's side or the enemy's. The Tank
  and Challenge notes have no such part.
- **📦 Versions**: for each second map, 1-3 hand lines (in `tools/scout_notes.py`, key `versions`) and an automatic
  list of what the map file changes against the main map: scripts added, gone or changed (switch, difficulty,
  checks, actions), money, enemy teams, enemy objects at the start, map.ini blocks and tech locks.

How some things are read (checked against the game's code, TheSuperHackers GeneralsGameCode):

- An AI team is built when its build check script is true. The game finds that script by its exact name, trailing
  spaces included (udr's names have them, e.g. `!stinger 2 condition build `), checks its difficulty but not its on /
  off switch; a missing check, or one that runs on no difficulty, means the team is never built.
- "Player has credits" compares *the player's money* to the number: comparison "less than N" is true when the player
  has *more* than N. The note says it the right way round.
- udr's map.ini puts `AddModule` and `Behavior` lines at the start of the line, so the map.ini is cut into blocks only
  at top-level kinds (`Object`, `Weapon`, ...), not at every unindented line.
- A script "presses" an upgrade button (NAMED_ / TEAM_USE_COMMANDBUTTON_ABILITY) only on an object whose own command
  set has that button (ScriptActions::doNamedUseCommandButtonAbility). Upgrades bought for the enemy leave out a button
  no reached object's command set (map.ini first, then Chaos, CommandSetUpgrade sets too) has. TEAM_PARTIAL_USE_
  COMMANDBUTTON is (percentage, team, button); the other two are (object or team, button).
- A scripted upgrade is bought, not given: it goes through ProductionUpdate::queueUpgrade, which refuses a player
  upgrade the player cannot pay for and otherwise takes its Chaos price, then researches for its build time (a
  building deleted meanwhile loses it). AI_PLAYER_BUILD_UPGRADE does nothing for the human player (no AI). Only
  PLAYER_GRANT_SCIENCE / PLAYER_GRANT_UPGRADE are free. The hand lines give the price and the money left.
- A strike that needs a script mark (flag) it turns off itself, where every script that turns the mark back on runs
  once and nothing switches it on again, comes "at most once in all" (shared by every script needing that mark), not
  "can repeat" (China 12's choke zones).
- The "Off the map" line leaves out a building that a script that can run deletes by name (China 04 Artillery's intro
  deletes its off-map Internet Cafe and Power Plant; the Tank China04, 06 and 09 lines lost such buildings too).

## GLA Chaos Stealth (the fourth collection)

udr's GLA Chaos Stealth campaign (GLA01-12, "Ver2 (harder)"), played as Chaos's Stealth General
(`FactionGLAStealthGeneral`, which Chaos v49 calls "GLA Sneaki"; its own things are `Slth_...`). The maps live in
folders like `GLA06 Chaos Stealth Ver2`, one map each (no Versions). The list is `STEALTH_SET` / `stealth_job` in
`build_scout_report.py`; `--set stealth` builds only this collection. Each note has a Download line to udr's one ModDB
upload of the whole campaign, the index a ModDB column, and every note has Why It's Hard and How to Beat It ("a plan
for this map").

How some things are read here (checked against the game's code):

- **Which side is you:** with no network game the engine makes the first side marked human, in file order, the local
  player (`PlayerList::newGame`). GLA01 has two human sides: `Player` (Stealth General) and, later in the file,
  `EastSideForces` (plain GLA, 8 Technicals at H8 that join you when you walk into G7-H8). The tool first picked the
  side owning the most placed objects (EastSideForces); now it follows the engine (`scout_mission.player_side`):
  the first human side whatever its name or faction (a film side marked human would win), and with no human side the
  first named side. All 54 real maps have the player as their first human side.
- **Plain and Stealth kinds:** Chaos's `Slth_` kinds are whole objects of their own, so a script check that names a
  plain GLA kind (`GLABarracks`, `GLASupplyStash`, `GLAInfantryRebel`) does not count the Stealth General's things.
  Many of udr's enemy reactions therefore never come (GLA02, GLA09), and some lose checks count only the plain units or
  buildings the map hands you (GLA10, GLA11). The notes say which.
- **Script groups:** a group of scripts has its own on/off switch, and the engine skips every script in a switched-off
  group until an `ENABLE_SCRIPT` names the group. `scout_hard.reach` already did this for Why It's Hard; the hand notes
  were checked against it too (GLA05's Hard bunker "cascade", GLA06's side-zone convoy alarms, GLA10's Task Force B
  and GLA11's free-troop respawns and empty-vehicle setups never run).
- **Tech locks:** `TECHTREE_MODIFY_BUILDABILITY_OBJECT` 0 means buildable (prerequisites still apply), 1 buildable
  ignoring them, 2 locked, 3 only the AI (GLA09: taking the sneak attack Command Center unlocks your SCUD Storm and
  Underminer on Normal and Hard).
- **A check that is never true:** `PLAYER_DESTROYED_N_BUILDINGS_PLAYER` was never written in the game's code
  (`ScriptConditions::evaluatePlayerDestroyedNOrMoreBuildings` returns false, "implement me"), so GLA12's "kill any
  north-base building" wake never happens (China 05 Artillery uses it only for voice lines).
- **Delayed scripts** are first checked at a random moment in their first 2 seconds, so GLA11's toxin money check
  never sees the starting money that a delay-0 script sets to $0 first.
- **Your start** leaves out things past the map edge and crates: GLA12's only placed things of yours are an off-map
  Command Center and Black Market and a crate (the army comes by script), so its start is a guess from a start
  waypoint, and one named for a single difficulty (`EASY_...`, `HARD_...`) is used only when no other is left: A8
  (`Spawn_Starting_CombatBike`), not B8 (`EASY_Starting_Bonus_Team`). On the China 07 Tank and Artillery maps the intro army waits just past the edge, so their star moved
  onto the map (China 07 Artillery's groups 22 and 23 swapped numbers; no hand line cites them).

## Results

- 2026-12-04 (night): built for China06-12 (28 tests; full suite 608 OK). Not yet checked in game.
- 2026-12-04 (day): pictures moved to one `Scout Maps` folder; AI build lists read (China08, 09, 10 and 12 had enemy
  buildings only there); all 9 Generals Challenge maps added; hand-written notes for China07-12 and the 9 Challenge
  maps; 41 scout tests. Not yet checked in game.
- 2026-12-04 (later): Your Answers for every playable general on the Challenge maps, folded per general. The map.ini
  line fixed: China12's said the Strategy Center changes snow and water settings (the map's nameless Weather and
  WaterTransparency blocks ran into it), now `RemoveModule SpyTag_1`; module changes are listed, each field once, in
  a fixed order (two builds are byte-identical). 44 scout tests, full suite 638 OK. Not yet checked in game.
- 2026-12-04 (afternoon): China01-05 added (five reader agents, key claims spot-checked); win / keep-alive target
  rings; the "Off the map" line (China03's and China10's "keep it alive" lines rewritten: their Command Center stands
  off the map). 46 scout tests. Not yet checked in game.
- 2026-12-04 (evening): At a Glance table (to win, worth knowing) for China01-12 at the top of the China index, on the
  user's ask. 48 scout tests, full suite 646 OK.
- 2026-12-05: China Chaos Artillery (China 01-12) added, with Why It's Hard and Versions; the start leaves out film
  units. 67 scout tests, full suite 739 OK. Not yet checked in game.
- 2026-12-05/06: two Codex review rounds fixed (see the spec); copied into the vault. 2026-12-06: each Artillery note
  links udr's ModDB page (Download line), the index has a ModDB column, on the user's ask. 78 scout tests.
- 2026-12-06: How to Beat It for each Artillery main map, on the user's ask (twelve reader agents with evidence,
  every step checked by Claude against the dumps). Hand lines fixed on the way: China 04's and China 06's general
  powers are not all hidden; China 05's Carpet Bomb most likely never reaches you; China 12's choke-zone strike
  most likely comes once, and any one unit (not three) wakes the fake base's Jarmen Kell. 82 scout tests. Not
  checked in a real match yet.
- 2026-12-06 (later): Codex review of How to Beat It, seven findings fixed: China 11 counts only the last wave 6 pair
  (8 / 15 / 18 = every unit of it); script upgrade gifts checked against command sets (China 06's and 11's Chain
  Guns, Black Napalm and Neutron Shells do nothing, China 12's Buggy Ammo, Booby Traps, TOW and Supply Lines too);
  China 09's $20,000 (Rebel Ambush) and $30,000 thresholds; China 12's stronger GLA raids once the US production is
  gone; China 04's off-map line and second loss route; China 12's choke strikes at most once (automatic line too);
  China 10's rush at 12 buildings. Hard start money: most likely $10,000 (Chaos's default; China 12 adds $3,600).
  85 scout tests.
- 2026-12-06 (second re-check): the enemy upgrade filter read TEAM_PARTIAL_USE_COMMANDBUTTON's percentage as the team
  (China 03, 04, 05, 08 lost Camo Netting; fixed, with a test); China 04's Mission_Fail_No_Units counts buildings too;
  scripted upgrades are paid: China 06 Hard most likely starts with $0, China 09 Hard $9,000, China 12 Hard $12,100
  (test), China 11's cost nothing in the end (money set after the intro), China 08's capture order does nothing.
  86 scout tests.
- 2026-12-06 (China10 Tank): on the user's ask ("do the same for chaos tank general map 10") China10's Tank note
  gets How to Beat It ("a plan for this map" when a mission has one map) and every Tank note a Download line to
  udr's one ModDB upload of the whole Tank campaign, the Tank index a ModDB column. China10's old line "the Rebel
  Ambush most likely never happens" was wrong: the GLA Command Center STRUCTURE-AIOpponent-CC stands at H1.
  The hunt sentence of the AI team lines names every hunting create script in sorted order (it picked one by set
  order, so two builds could differ). 89 scout tests.
- 2026-12-08: GLA Chaos Stealth (GLA01-12) added on the user's ask: claude-personal started, twelve reader agents
  wrote the notes (with evidence), every How to Beat It step checked against the dumps and the reach files (what
  really runs). Codex review round 1, all verified and fixed: the player rule is the engine's strict one (test);
  GLA12's start is A8, not an Easy-only waypoint (test); GLA10's lose check counts only the listed Stealth units, not
  the captured gift buildings (Stealth kinds) or the plain gift vehicles; GLA09's bike raid comes on Easy too, slower;
  GLA08's Limo paradrop lands at the fixed spot A4 and any unit in F3-G5 sets it off; GLA07's lose check stays on
  about one second after the win; GLA03's backup win also takes killing the terminal's guards. A test checks every
  `group N at XN` a note names. 105 scout tests, full suite 808 OK. Not checked in a real match yet.
- 2026-12-08 (claim audit): on the user's ask, three claude-ds workers checked every sentence of the 12 GLA notes
  against the dumps (78 sentences changed; Claude spot-checked them, read RocketTeam1's placement from the map and
  reverted one wrong edit: Chaos's Hummahawk fires the Tomavee missile, which GLA11's map.ini leaves at 500). Found
  on the way: a called subroutine, or a team callback, runs only while the subroutine's own switch is on, and a
  callback naming a script that is not a subroutine does nothing (`ScriptEngine::executeScript` / `runScript`);
  `scout_hard.reach` now does the same (two tests; no report changes). Scripted hunts with a command button need
  the button in the unit's own command set too (GLA09's bike riders use a Ranger capture button). 107 scout tests.
- 2026-12-08 (Codex round 2): eleven findings, all checked against the dumps, Chaos's INI and the engine source and
  fixed. `scout_hard.reach`: a script that a start script switches off (always-true check, no delay, on from the
  start or switched on by one, such as GLA10's Easy-only setup group) stays off on those difficulties unless
  something switches it on again (test; no report changes). Notes: GLA01's Glance (clearing Base 1 opens the map,
  the B6 base comes from A5-C7); GLA04's Carpet Bomb most likely never fires (the plain US Command Center has none in
  Chaos) and the outpost crate never drops (`Object Object ChineeseSpyPost` names a template called Object); GLA05's
  rescue needs fewer than 5 plain Rebels or Rangers; GLA06's Convoy Hunters need Badguy02's unit building, which
  starts only once you are seen in its build area; GLA08's ResponseTeam2 alarm also sends ResponseTeam1; GLA09's GPS
  base on Easy wakes at $2,000 of units in E2-G4; GLA10's Glance (one squad frees the cannon); GLA11's lose checks
  list their exact kinds (a captured Missile Artillery Platform never counts); GLA12's wake also counts a Particle
  Cannon, about 4:24 after it is built. 108 scout tests, full suite 811 OK.
- 2026-12-08 (Codex round 3): four findings, all verified and fixed: GLA12's building-kill wake is a check the engine
  never makes true; GLA02's Vehicle Patrol comes back every 2 minutes while fewer than 2 are out, until $30,000;
  GLA03's Glance and step 4 add the airport trigger for the tank teams and Cluster Mines; GLA05's Glance gives both
  win branches. 108 scout tests.
- 2026-12-08 (Codex round 4, the last): one finding, fixed: GLA12's step 3 now says the car bomb's death wakes the
  north base only together with the POW rescue (in either order). Full suite 811 OK.
- 2026-12-08 (vault copy check): GLA10 said "No reinforcement teams in the script." and then asked to check the pink
  R spots. The checklist now asks about traps and pink R spots only when the note shows them; 23 notes across all
  four collections lose a box that did not apply, nothing else changes. Full suite 812 OK.
