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
- a short in-game checklist.

## Build

```powershell
cd D:\PROJECTFILE\Project_AI\cnc-generals
python -I -m unittest discover -s tests -t . -p test_scout_report.py
python -I build_scout_report.py        # all; or name some: "China08 Chaos Tank" GC_ChemGeneral
```

Output in `dist\scout` (never committed: Chaos's names and udr's maps), the same layout as the vault's
`Game\Generals\` folder, so copy the three folders there:

- `China Chaos Tank\ChinaNN - Scout Report.md` and the index `China Chaos Tank - Scout Reports.md`;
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
  placed units.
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
