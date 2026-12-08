# Scout Report: GLA Chaos Stealth (design and worker brief)

2026-12-08. Extends the Scout Report (`docs/scout-report.md`, specs `2026-12-04-scout-report-design.md` and
`2026-12-05-scout-report-china-artillery-design.md`) to udr's **GLA Chaos Stealth** campaign, GLA01-12 (Ver2).

## Intent

The user asked (2026-12-08): "please do the same analysis on GLA stealth general map". "The same" means everything the
China Chaos Artillery notes got:

- **Full Scout Report** per mission, like the China Chaos Tank / Artillery notes (picture, enemy groups closest first,
  defense reach, routes, hidden traps, hand-written "How This Mission Plays", Your Answers, At a Glance row).
- **"🔥 Why It's Hard"** (automatic, `tools/scout_hard.py`).
- **"🏆 How to Beat It"** on every mission (5-9 hand-written steps, every step with its sources).
- A **Download** line on every note and a **ModDB** column in the index, pointing at udr's upload (below).
- No Versions part: each mission has one map.

Roles: a claude-personal worker builds it (code, notes, tests) until its plan's usage limit runs out, then Claude
finishes; Codex reviews; the vault copy is a separate small job afterwards. The builder never touches the vault.

## udr's upload

One download holds the whole campaign: "Shockwave Chaos Stealth commander GLA Original+ZH campaigns Ver2 (harder)",
https://www.moddb.com/mods/cc-shockwave/addons/shockwave-chaos-stealth-commander-gla-originalzh-campaigns-ver2-harder-and-bet
(uploader Udr, added May 9th, 2024; file `Shockwave_Chaos_Stealth_commander_GLA_Original_ZH_campaigns_Ver2_harder_and_better.rar`;
read 2026-12-08 in a browser, ModDB refuses plain fetches). A Ver1 upload exists too; the user's maps are Ver2. Word the
Download line like the Tank one: "... on ModDB, udr's upload (one download for the whole GLA Chaos Stealth campaign)".

## Missions

Maps folder: `C:\Users\admin\Documents\Command and Conquer Generals Zero Hour Data\Maps` (read only). Folders
`GLA01 Chaos Stealth Ver2` ... `GLA12 Chaos Stealth Ver2`, each with `<folder>.map`, `<folder>.tga` and a map.ini (named
`Map.ini` in GLA01, 02 and 12). All 12 parse with `tools.scout_mission.Mission` (checked 2026-12-08). Quirks:

- GLA05's folder also holds a stray `GLA06.tga`: ignore it, use the folder-named picture.
- GLA08 and GLA11 also hold a `map.str` (the map's own text strings: objective and caption texts). Use it to read what
  the mission tells the player; it is not in the other folders.
- GLA10's map.ini has a backup `map.ini.bak-2026-12-08` (another chat changed that map.ini today). Read the current
  `map.ini`; never write anything there.
- The `MD_GLA01` ... `MD_GLA12` folders are another pack: not part of this job.

| Mission | Player side (faction) | Enemy sides (faction) |
|---|---|---|
| GLA01 | Player (Stealth); a second human side EastSideForces (plain FactionGLA, 8 Technicals at H8) joins later | Chinese (FactionChinaChooseAGeneral) |
| GLA02 | Player (FactionGLAStealthGeneral) | BG01, BG02, BG02a (FactionAmericaArmorGeneral) |
| GLA03 | PlyrGLAChooseAGeneral (Stealth) | PlyrAmericaSpecialForces (FactionAmerica), PlyrChinaSecretPolice (FactionChina) |
| GLA04 | PLAYER (Stealth) | American_Air_Force (FactionAmericaAirForceGeneral), PlyrChinaRedArmy (FactionChinaRedArmy) |
| GLA05 | Player (Stealth) | Americans01, Americans02 (FactionAmerica) |
| GLA06 | Player (Stealth) | Badguy01 (China), Badguy02 / 02_5 / 02_51 (GLA), Convoy (China) |
| GLA07 | PLAYER (Stealth) | PlyrAmericaSpecialForces (FactionAmericaSpecialForces), plyrChina (FactionChina) |
| GLA08 | PlyrGLA (Stealth) | PlyrAmerica, USBase2 (FactionAmerica) |
| GLA09 | ThePlayer (Stealth) | TheEnemy, TheEnemySub1, TheEnemySub2 (FactionGLAStealthGeneral: a GLA enemy) |
| GLA10 | ThePlayer (Stealth) | AIOpponent, Raptors, SupplyPlanes, TransportAttackers, Battleship (FactionAmerica) |
| GLA11 | PlyrGLA (Stealth) | PlyrAmerica, Capturables (FactionAmerica) |
| GLA12 | ThePlayer (Stealth) | PlyrChina (FactionChina), AIOpponent, PlyrAmerica2 (FactionAmerica) |

The player's own Stealth General things are named `Slth_...` (`Slth_GLACommandCenter`, `Slth_GLAInfantryRebel`,
`Slth_GLATunnelNetwork`, ...). Several maps also place plain GLA kinds for the player (`GLACommandCenter`,
`GLABlackMarket`, `GLAInfantryHijacker`, `GLAPalace`): udr's checks that name plain GLA kinds may or may not count the
player's `Slth_` things; find out per check (the Tank notes found the same with plain China kinds). GLA01 has two
sides marked human: `Player` (Stealth General) comes first in the file, and the engine makes the first human side
the local player (`PlayerList::newGame` with no network game), so on GLA01 too you play the Stealth General (this
table first said EastSideForces, picked by "owns the most placed objects"; fixed 2026-12-08). Check Chaos v49 for
the general's display name and use it.

## Engine facts to respect

All verified earlier in this project in the engine source (TheSuperHackers/GeneralsGameCode, `GeneralsMD\...`; a copy
is at `C:\Users\admin\AppData\Local\Temp\claude\88c88bbb1a10cc66\7a06c0a3-c1b0-4708-86eb-2e04aacb1871\scratchpad\src\ghc`,
read it when a rule matters):

- `ScriptEngine::executeScript`: a script not flagged for the current difficulty does nothing.
- `Team.cpp TeamPrototype::evaluateProductionCondition`: an AI team's production condition script not flagged for the
  AI's difficulty, or missing, counts as always false; its on/off switch is NOT checked; a `delay` makes it be checked
  every N seconds.
- `SET_MILLISECOND_TIMER(name, N)` = N seconds; `SET_TIMER(name, N)` = N frames (30 per second).
- `PLAYER_HAS_CREDITS` with LESS_THAN N means the player has MORE than N (the parameter is compared to the money the
  other way round; ScriptConditions.cpp).
- Scripted upgrades go through `ProductionUpdate::queueUpgrade`: refused if the player cannot pay, else charged. So a
  script "giving" an upgrade costs that side money. `AI_PLAYER_BUILD_UPGRADE` does nothing for a human player.
- `doNamedUseCommandButtonAbility` presses only a button that is in the object's own command set; a gift through a
  button the object lacks does nothing (`scout_hard.button_lands`). `TEAM_PARTIAL_USE_COMMANDBUTTON` parameters are
  (percent, team, button) (`BUTTON_WHO`).
- `evaluateSkirmishPlayerIsOutsideArea` = no units in the area, counting every live object of the player, buildings
  included.
- `TECHTREE_MODIFY_BUILDABILITY_OBJECT` values are the engine's `BuildableStatus` (ThingTemplate.h): 0 = buildable
  (prerequisites still apply), 1 = buildable ignoring prerequisites, 2 = not buildable, 3 = only the AI builds it.
- GameData `DefaultStartingCash` is 10000 when no script sets the player's money.
- Script groups have their own on/off switch: `ScriptEngine::update` skips every script in a switched-off group, and
  `ENABLE_SCRIPT` / `DISABLE_SCRIPT` work on group names too. A subroutine script in such a group still runs when it is
  called by name. (`scout_hard.reach` already did this; the readers' dumps did not show it, see Results.)
- A script with a delay is first checked at a random frame in its first 2 seconds (`checkConditionsForTeamNames`), so a
  delay-0 script that sets the money runs before it (GLA11's toxin money check never sees the starting $10,000).
- Maps without a ThePlayer side make every side except neutral and PlyrCivilian the player's enemy;
  `SKIRMISH_FIRE_SPECIAL_POWER_AT_MOST_COST` aims at the human.

## What to build

1. **A fourth collection** in `build_scout_report.py`: folder "GLA Chaos Stealth", index "GLA Chaos Stealth - Scout
   Reports", about "udr's GLA Chaos Stealth (<display name>)". Titles "GLA01 Stealth" ... -> note "GLA01 Stealth -
   Scout Report.md", picture "GLA01 Stealth scout map.png" (the vault's `Scout Maps` folder holds every collection's
   pictures; names must not clash). `--set stealth` builds only this collection; a plain build skips it when its maps
   are missing, like the Artillery one.
2. **Player-faction awareness.** The code so far assumes the player is a China general: the "own" roster and Your
   Answers, the player's defense reach, the start and off-map lines, the wording ("Tank General"), the real-map test
   helpers (`_side_names`, `_power_drops`). Make each of them follow the mission's player faction, so GLA01 uses plain
   GLA and GLA02-12 the Stealth General (Chaos v49 command sets), and the China notes stay byte-identical (check
   with a rebuild of the Tank, Artillery and Challenge collections and a diff against `dist\scout` before your
   change; the build is deterministic since 1a2d5db).
3. **Why It's Hard** comes from `tools/scout_hard.py` as is; fix whatever reads wrong for a GLA player or for these
   enemies (USA powers and upgrades, China), with tests.
4. **Hand notes** (`tools/scout_notes.py`): How This Mission Plays lines, areas, targets and an At a Glance row per
   mission, then a `beat` list (5-9 steps) per mission. Method: the reader brief and dump tools in
   `C:\Users\admin\AppData\Local\Temp\cnc-artillery-worker\` (`reader-brief-artillery.md`, `scripts_peek.py`,
   `places.py`, `notes_to_py.py`, `beat-prompt.md`; written for the China maps, adapt them) and put new dumps and
   helpers in `C:\Users\admin\AppData\Local\Temp\cnc-gla-worker\`. Subagents per mission are fine. Accuracy over
   speed: check each mission's goal, lose checks, money and biggest dangers against the dump yourself before they go
   in. Rules for the steps are in `beat-prompt.md` items 2-4 (facts only, sources in parentheses at the end of every
   step, timings from script timers, numbers from Chaos's data, "most likely" when unsure, only what the player can
   build on that map).
5. **Download / ModDB** lines as above.
6. **Tests** in the project's style (unittest; synthetic missions for new detectors; real-map tests skip when the
   maps are missing), including the beat checks the Artillery notes have (5-9 steps, sources, no forbidden words, the
   real-map citation test: cited scripts exist, cited cells are inside the grid, cited unit names are known for the
   player's or an enemy's side). The full suite must pass: `py -3 -m unittest discover -s tests -t .` (about 4
   minutes, run it in the foreground).
7. **Build** into `dist\scout` (`GLA Chaos Stealth\` + pictures in `Scout Maps\`) and look at a few pictures (Read
   the PNG) and three notes end to end (GLA01, GLA06, GLA12).
8. **Docs**: a GLA section in `docs/scout-report.md`; a short results section at the end of this spec.

## Rules

- Text search: `rg` (ripgrep) or the Grep tool only. Never run `grep`, `egrep`, `fgrep` or `git grep` in any form (this
  machine is short on memory). Put this rule in every subagent prompt.
- Work only in `D:\PROJECTFILE\Project_AI\cnc-generals-gla-stealth` on branch `scout-gla-stealth`. Commit there in
  small logical steps. Never commit to main, never merge, never push.
- The Maps folder, the game folder and Chaos's archives: read only.
- Never touch or read the Obsidian vault.
- Keep udr's and Chaos's own names and spellings when quoting them.
- Note style: short plain words for a casual player whose first language is not English; no programming words
  ("flag", "boolean", "subroutine"): say "the script", "the game".
- Commit messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Results

- 2026-12-08: built (`--set stealth`), notes for GLA01-12 by twelve reader agents after claude-personal's 5-hour
  limit, How to Beat It steps checked against the dumps and the reach files; 806 tests (commit 9f5cd22).
- Codex review round 1 (`codex-review-1.txt` in the worker folder): seven findings, all checked against the map
  dumps and the engine source and fixed: strict first-human-side rule (`player_side`, two tests); GLA12 start A8
  (difficulty-named start waypoints used last, test); GLA10 lose check (captured gift buildings are `Slth_` kinds and
  do not count, the plain gift vehicles neither); GLA09 Easy timings (bike raid on Easy too, after about 59 minutes);
  GLA08 paradrop (Script 971: anything of yours in F3-G5 while the Limo is in A3-C7, fixed drop spot A4); GLA07
  (`NoLose` turns the lose check off about one second after the win); GLA03 backup win (terminal destroyed OR its
  garrison team wiped out). 808 tests OK.
- Claim audit (user: "use claude-ds too as worker"): three claude-ds workers (opus, high) checked every sentence
  before `## Evidence` of the 12 notes (`audit-brief.md`, logs `audit_glaNN.md` in the worker folder): GLA01 3,
  GLA02 4, GLA03 4, GLA04 8, GLA05 10, GLA06 7, GLA07 3, GLA08 6, GLA09 14, GLA10 5, GLA11 5, GLA12 9 sentences.
  Spot-checked against the dumps, the map file and the engine source; GLA11's Hummahawk range edit reverted (500).
  `scout_hard.reach`: called subroutines and team callbacks need the subroutine's own switch on (engine
  `executeScript`); no report output changed.
- Codex review round 2 (`codex-review-2.txt`): eleven findings, all verified and fixed (start-time switch-offs in
  `scout_hard.reach`, GLA01, 04, 05, 06, 08, 09, 10, 11, 12 note lines); 811 tests OK.
- Codex review round 3 (`codex-review-3.txt`): four findings (GLA02, GLA03, GLA05, GLA12), all verified and fixed;
  engine fact: PLAYER_DESTROYED_N_BUILDINGS_PLAYER is never true (not implemented).
- Codex review round 4 (`codex-review-4.txt`, last): one finding (GLA12 step 3, car bomb + POW rescue), fixed.
