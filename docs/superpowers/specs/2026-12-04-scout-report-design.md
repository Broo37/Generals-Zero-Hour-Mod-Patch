# Scout Report: design (short)

2026-12-04. Built overnight on the user's go-ahead ("okay bro try go A. please create bro i will sleep til 06:00").

## Intent

The user plays udr's China Chaos Tank campaign (Tank General, missions China01-12; on China06 now). The missions
are "like campaign so we start small, be ready and attack current enemy big base little by little". They want to know
how strong the enemy base is and where it is before attacking, so they can prepare and take it apart piece by piece.

## Approaches (the user picked A)

- **A. Scout report outside the game (picked).** Per mission, an Obsidian note plus a picture of the map: where each
  enemy group sits and what it is good against, the hidden traps, what the script sends. Nothing installed, no risk to
  saves, covers every mission at once. Does not update as things die.
- B. Live counts inside the game ("GLA: Stinger 19, Traps 27" going down). Needs edits to each of udr's maps; works
  only from a fresh mission start, not a save.
- C. A now, B later if live numbers turn out to be wanted.

## Goals

- Per mission (China06-12 by default): the enemy at the start, split into groups numbered closest to the player's
  start first (attack order), each group's kinds, counts, what they hit (ground / air), range, hidden or disguised.
- Hidden traps by grid cell; superweapons called out.
- From the script: reinforcement arrival spots with their teams and difficulties; enemy routes (one-way, with
  arrows; "ends near you") and patrol loops.
- The player's answers: Chaos's own "Your best" ranking (Unit Lookup page) against the most common enemy kinds, and
  which of the player's ground units shoot farther than each group's defenses.
- A picture north-up like the minimap, with an 8x8 grid the note refers to.
- Hand-written "How this mission plays" notes where Claude read the script (China06 so far), with trigger areas
  (win spot, alarm zone) drawn.

## Non-goals and anti-goals

- No game files touched, nothing installed. The maps and Chaos's archives are only read.
- Not a live tracker (that is approach B).
- The report must not mislead: every note says it is read from the map, not checked in a real match; hand-written
  lines name the script they come from.

## Decisions (Claude's calls, overnight)

- Output: `dist\scout` (never committed: Chaos's names and udr's maps), copied into the vault at
  `Game/Generals/China Chaos Tank/`; an index note links the missions; `🎮 Game.md` links the index.
- Enemy sides: the sides the map states as enemies of the human Tank General side (either direction), less civilian
  factions and film sides (`CINE_`, `INTRO_`, `End_`, `Ending`, `Finale`).
- Hidden: a StealthUpdate whose InnateStealth is not No (engine default Yes, StealthUpdate.cpp); disguised:
  DisguisesAsTeam.
- Groups: single link at 220 world units, then cut by two-means until each part is within 300 of its middle (about
  half a screen); traps are not grouped (own marks and list); one or two loose units get no number.
- Picture: the map's own preview `.tga` (it covers the playable area; checked against the water outlines) shaded by
  the height map; north up because the radar turns world +y up (Radar.cpp).
- "Your best" leaves aircraft out against an enemy that hits aircraft.

## Second round (2026-12-04, user awake)

The user: "can you make the png in one folder? also please scout all generals challenge map too bro i like it. and
continue chine07-12". Asked which general they play in Generals Challenge: "for now just analysis regardless my
general bro."

- Pictures: one folder, `Game/Generals/Scout Maps/` (Claude's call; Obsidian embeds find a picture by name).
- Generals Challenge: the 9 `GC_*` maps from Chaos's `!Shw_Challenge.gib` (not the 19 campaign/mini maps in it), in
  `Game/Generals/Generals Challenge/` with their own index; analysis only (no player units).
- Found on the way, fixed for every map: the AI build lists hold most Challenge bases and part of China08-12's (now
  read); allies of the enemy count as enemy (Townes's turret sides); `Player_1_Start` is the start; tech base
  defenses count as defenses, a bunker's self-destruct is not a gun.
- Hand-written notes: China07-12 by six reader agents (one per mission, exact evidence lines, Claude spot-checked);
  Generals Challenge from the 2026-11-18 analysis plus what the installed Private Tweaks add-on changes (money,
  20-minute truce, strike rule), since the add-on rewrites much of it. A "lose" area kind (red fill) for China11's
  escape zones.

## Third round: answers on the Challenge maps (2026-12-04)

The user: "yes bro commit and add your best units", after saying earlier "for now just analysis regardless my
general". Claude's call: answers for every playable general (Chaos v49 has 15), each in an Obsidian callout that is
closed until clicked (`> [!tip]- <general>`), in Chaos's own order with the Unit Lookup page's labels. Each box: the
Your best table against the enemy's most common armed kinds, the longest ground reach, and which units shoot farther
than the base's longest-reach defense. The groups keep their general-free "Longest reach" line (15 generals per group
would bury them). China notes unchanged.

## Fourth round: China01-05 (2026-12-04)

The user: "do china 01-05". Same pipeline as China07-12 (one reader agent per mission, Claude checks the win, lose and
money lines against the dump). Found on the way, Claude's calls:

- Some goals are invisible on the picture because they belong to a civilian side (China02's Convention Center and
  garages, China10's statues): hand notes can now name targets, drawn as rings (green = destroy to win, cyan = keep
  alive), found by script name on any side or by a template the player owns.
- Every China Chaos Tank map places a plain Command Center for the player past the playable edge (some also a Power
  Plant, Airfield, War Factory, Internet Center). The note says so in one hedged line ("most likely out of everyone's
  reach"); lines telling the player to keep that Command Center alive were rewritten. Not checked in game.

## Fifth round: At a Glance (2026-12-04)

The user, after Claude's reply summed up China01-05 in a "To win / Worth knowing" table: "on the table of worth
knowing, please write to obsidian and list the rest of china map too". Claude's calls: the table goes at the top of
the China index note (not into each mission note), one row per mission with up to three tips, written by hand from
each mission's own lines (`scout_notes.GLANCE`), so the hedges ("most likely") carry over. Generals Challenge index
unchanged.

## Left open

- In-game check of each note (its checklist).
