# Defense Checklist on the Generals Challenge missions: design

Date: 2026-12-02. Status: reviewed by a builder check (questions answered by the user the same day); waiting for the
user's approval. Part of Chaos Private Tweaks.

## Why

The user, 2026-12-02:

- "i forgot the timer when must build base, defense, attacking, and going attacked"
- "i need 20 minute and more to build my base because my skill issue" (why the 20-minute truce exists)
- The idea: "there is list that what must i build for defense and the list will update, like must build missiles
  Patriot Missile System (Standard USA) at north/south/etc, 2 more to go, 1 to go."
- "can you utilize the general own feature like objectives maybe bro? its same button group as spanner button that
  select idle bulldozer/worker"

Decisions the user made in the conversation:

- Challenge missions only. Skirmish is left out ("it will too many edit if we include skirmish too").
- Claude works out each mission's list (option A), rather than the user writing their own plan.
- Show it both ways: the full plan in the Objectives window, and live counts in the top-left corner.
- Design first, then build.

So the goal is to make the 20-minute build-up count. The player always knows what defense to build next, where, how
many are still missing, and by when the attack it is for arrives.

## Goals

- On each of the 9 challenge missions, from the start of the match, the Objectives window (the button next to the
  idle-worker spanner by the minimap) holds a defense plan. Each line says where, what (the building of the general
  being played), how many, by when, and which attack it is for.
- The top-left corner shows live lines, "North gate, Patriot Missile System left: 2", that count down as the player
  builds. A line goes away when its task is done. At most 3 task lines show at once.
- When a task is done, a short caption shows and a "Done: ..." line is added to the Objectives window.
- A clock sits at the top of the corner list (the user's timing worry): "Truce ends: m:ss" during the truce, then
  "<kind> attack in: m:ss" counting down to the next attack that runs on a clock.
- All 12 challenge generals, all 3 difficulties.

## Non-goals

- Skirmish maps.
- Advice on when to attack, economy, or base buildings (power, barracks). Defense only.
- Colored text or new windows. The user knows these need exe changes.
- Bringing a task back when its defenses are destroyed later. A task that was done stays done.

## Anti-goals (failure even if it technically works)

- Wiping the mission's own opening caption off the screen, or making its briefing hard to find.
- Wrong advice for the map: a gate the enemy never uses, or a building the player's general cannot build.
- Clutter: more than 3 task lines in the corner at once.
- A noticeable FPS cost. The user worries about FPS, so the counting scripts run at most once a second.
- Changing the game. The checklist only reads what the player owns; it never changes units, money, the AI or the
  truce.

## What the player sees

The example below uses a made-up mission. The real lines come from each mission's plan (section 6).

```text
Objectives window (button next to the spanner)
  Defense plan (Dr. Thrax, Normal)
  1. North gate: 2 x Fire Base (tanks, truce + 2:00)
  2. North gate: 4 x Patriot Missile System (tanks + air, truce + 2:00)
  3. Base centre: 2 x Patriot Missile System (air, truce + 7:00)
  Done: North gate, 2 x Fire Base

Top left of the screen, during the truce
  Truce ends: 12:41
  North gate, Patriot Missile System left: 4
  Base centre, Patriot Missile System left: 2

Top left of the screen, after the truce
  Air attack in: 4:12
  Base centre, Patriot Missile System left: 2
```

The game shows no match clock, so deadlines are given as time after the truce ("truce + 7:00"). The top clock
counts down to the truce end, then to each attack in turn.

## Engine facts this rests on

Verified on 2026-12-02 in EA's Zero Hour source (`electronicarts/CnC_Generals_Zero_Hour`, GeneralsMD).

1. **Objectives window.** In a single-player game the communicator button (`ControlBar.wnd:PopupCommunicator`,
   `ControlBarCallback.cpp`) opens `Diplomacy.wnd`, which shows `ListboxSolo`. That list is `theBriefingList`
   (`Diplomacy.cpp` `UpdateDiplomacyBriefingText`). Every military caption (`InGameUI::militarySubtitle`, the
   `SHOW_MILITARY_CAPTION` action) and every popup message adds its string label to the list. A label that is
   already in the list is skipped. The list is cleared only when a new game starts (`InGameUI::reset`). Each line is
   the label's text from the string file, so it is fixed and cannot show a live number. Lines alternate between two
   message colors.
2. **Captions in one frame.** `militarySubtitle` removes the caption already on screen first. Several captions sent
   in the same frame all go into the window, in order, but only the last one stays on screen.
3. **Corner lines.** `DISPLAY_COUNTER (counter, label)` adds a named-timer line drawn as `"<label text> <value>"`
   (`InGameUI.cpp`, `"%s %d"`). `HIDE_COUNTER` removes it. These lines share the list with countdown clocks such as
   the strike warnings. They are kept in a `std::map<AsciiString, ...>` (`InGameUI.h` `NamedTimerMap`), so they are
   drawn in plain byte order of the counter name. The list only shows once `ENABLE_COUNTDOWN_TIMER_DISPLAY` has run,
   which the strike warnings already send at the start.
4. **Counting in an area.** `PLAYER_HAS_COMPARISON_UNIT_TYPE_IN_TRIGGER_AREA (player, comparison, count, object type,
   trigger area)` counts the player's objects whose template is in the type or in an ObjectTypes list
   (`objectTypesFromParam`), and that are inside the polygon. It skips dead and INERT objects. **A building counts
   from the moment the dozer starts it**, since a building under construction is not dead, and cancelling it removes
   it from the count. The result is cached until objects are created or deleted or the player's teams move.
5. **Limit.** Counters and timers share `MAX_COUNTERS = 256` per game (`ScriptEngine.h`), including the map's own.
   The 9 challenge maps use 30 to 67 each today, and they hide the corner clocks only in their win and lose scripts
   (found by the builder check).
6. **Difficulty.** Each script carries Easy, Normal and Hard flags (`tools/mapwrite.encode_script`, `difficulties`).
7. **Generals.** Chaos's `Data\INI\ChallengeMode.ini` (in `!Shw_Challenge.gib`) lists 12 generals. Each has its own
   player template, and with it its own Command Center:

   | Campaign | Player template |
   |---|---|
   | CHALLENGE_0 | FactionAmericaAirForceGeneral |
   | CHALLENGE_1 | FactionGLAToxinGeneral |
   | CHALLENGE_2 | FactionChinaNukeGeneral |
   | CHALLENGE_3 | FactionAmericaSuperWeaponGeneral |
   | CHALLENGE_4 | FactionChinaTankGeneral |
   | CHALLENGE_5 | FactionAmericaLaserGeneral |
   | CHALLENGE_6 | FactionGLAStealthGeneral |
   | CHALLENGE_7 | FactionChinaInfantryGeneral |
   | CHALLENGE_8 | FactionGLADemolitionGeneral |
   | CHALLENGE_Leang | FactionChinaSpecialWeaponsGeneral |
   | CHALLENGE_Deathstrike | FactionGLASalvageGeneral |
   | CHALLENGE_Ironside | FactionAmericaArmorGeneral |

8. **Areas the maps already have.** Several challenge maps already name areas at the player's entrances. For example,
   GC_DemolitionGeneral has `Front`, `Flank` and `Backdoor`; GC_AirGeneral has `East Door` and `West Door`;
   GC_TankGeneral has `Flank_Player` and `Backdoor_Player`. Most also have player perimeter areas.
   `tools/mapfile.polygons` reads them. Nothing writes new ones yet.
9. **Save and load.** A save keeps the corner lines (`InGameUI::xfer` writes every named timer and counter line and
   adds them back on load), and script counters, flags and objects are saved as usual. The Objectives list is not
   saved anywhere, and it is emptied when a game starts or loads. So after loading, the window is empty until our
   scripts send the plan again (section 4). The user saves and loads in every challenge mission because of crash risk
   ("i always do save and load"), so this matters.

   *Note, 2026-12-02 (final review):* EA's `GameClient::xfer` saves and restores the briefing list from snapshot
   version 2 on, so the list may survive a load (Chaos v49 is unchecked). The resend (section 4) covers both cases and
   the in-game check (item 9) decides which one happens.

## Approaches

How to show it:

1. **Both: Objectives window for the full plan, live corner lines for counts (picked by the user).** It uses the
   game's own window as the user asked, and gives the live "2 to go, 1 to go". The cost is two sets of text per task.
2. **Objectives window only.** Nothing extra on screen. Progress could only show as "Done" lines added at the bottom,
   because a window line cannot change. Not picked: there is no live count.
3. **Corner only.** Live counts, but there is no full plan to read and there is only room for a few lines. Not picked.

What goes in the plan:

- **A. Claude works it out from each mission's scripts and tunes it after the user's matches (picked by the user).**
- B. The user writes their own plan per mission. Not picked.

Where it lives:

- **Inside Chaos Private Tweaks (Claude's call).** The checklist has to be written into the same 9 map files that
  Private Tweaks already changes (truce, strike warnings). The game keeps only one copy of a map, so a second add-on
  carrying these maps would undo Private Tweaks or be undone by it. It gets a switch in `build_private.py`,
  `DEFENSE_PLAN = True`, like `TAO_RANGE`.
- A separate add-on: ruled out by the above.

## Design

### 1. Plan data

One plan per mission and difficulty, kept as data in the repo (for example `tools/defense_plans.py`). The plan is
role-based so that one plan serves all 12 generals:

- **gates:** the places the plan talks about. Each has the name shown to the player ("North gate", "Base centre")
  and an area: an existing map area, or a new area given as a centre point and radius (section 3).
- **tasks**, in the order they should be done: gate, role, count, deadline (time after the truce, m:ss), and a short
  reason ("tanks", "air", "stealth").
- **roles:** `anti_air`, `anti_tank`, `anti_infantry`, `detector` (for stealth attacks, such as Kassad's), and
  `anti_missile` (a defense that shoots down missiles, such as Chaos's Point Defense Laser tower, for missile siege
  like Dr. Thrax's Hand of Nurgle). For a general with no such building the task is left out and the reason of the
  gate's other tasks says how to deal with it instead (for example "Nurgle outranges defenses: hunt it").
- **attacks:** the attacks the top clock counts down to: kind ("Air", "Tank", "Infantry") and time after the truce.
  Only attacks that run on a clock. Attacks with no clock (Juhziz's next wave starts when the last one dies, Kassad's
  base attacks start when the player's base reaches a value, Townes's laser tanks come only if the player builds a
  superweapon) use their earliest possible time as the task deadline, say what starts them in the reason, and get no
  clock.

About 4 to 8 tasks per difficulty. The data is checked by tests (section 8).

**Resolved per general when the add-on is built (Claude's call, from the builder check).** For each of the 12
generals, each task's role becomes the one building named for that role (section 2). Tasks at the same gate that end
up naming the same building merge into one task: the counts are added, the reasons joined ("tanks + air"), and the
earliest deadline kept. **A task counts only the building it names.** That way one building never finishes two lines,
and the player never sees the same building listed twice for one gate. So each general gets its own task list per
mission and difficulty, and the map carries all 12.

### 2. General table

For each of the 12 generals:

- the Command Center template, used to tell which general the player is;
- for each role, the one defense building the text names and the task counts (the usual pick). If Chaos has that
  building under more than one template for the same general (for example an upgraded copy), all of them count.

A tool derives a first version from Chaos's INIs. It starts from the general's dozer/worker build list, takes the
structures that carry a weapon, and sorts them by what they can hit. Cameo Names' "can hit air/ground" logic in
`tools/cameo_names.py` can be reused for that. Claude then checks the table by hand and stores it in the repo. A test
fails if a template in it no longer exists in Chaos.

Names come from Chaos's own text (`Data\Generals.str`), with Chaos's spelling (see the Chaos text policy). If a
general has no building for a role, the table says which other role stands in, or the task is left out for that
general. The text must never name a building the general cannot build.

Because tasks are resolved per general (section 1), each general has its own counting scripts. Only the player's
general's scripts are switched on, so the other 11 sets cost nothing while the game runs.

### 3. Gates (counting areas)

- Reuse a map's own area when it covers the gate well.
- Otherwise add a new polygon named `PRIV DP <gate>`: 16 corners (8 at first; changed in the final review,
  2026-12-02), flat sides at half the green ring's size from the gate point so the whole ring counts, and the
  build refuses two new areas that overlap. This needs a
  PolygonTriggers writer in `tools/mapwrite.py`; the reader is in `tools/mapfile.py`.
- Gate names are compass words as the player sees them on the minimap with the default camera. Before naming the
  gates on all maps, confirm on one map in game which map direction shows as north.
- **Claude's call:** a faint green ring on the ground at each gate while it still has open tasks, so "North gate" has
  a clear place. It is a new marker like the strike rings (`tools/markers.py`), in a different color, sized to the
  counting area, and deleted once the gate's tasks are all done.

### 4. Scripts added to each map

All new scripts, counters and areas are named starting with `PRIV DP`.

- **Which general (once, at the start).** 12 scripts. Each checks "the player owns at least 1 of general g's Command
  Center", then sets counter `PRIV DP General` to g and switches on g's plan scripts. That the Command Center exists
  on the first frame must be checked on the maps; if it does not, the general's dozer type is used instead.
- **ObjectTypes lists (once, at the start).** Only for a named building that has more than one template (section 2).
- **Plan captions (once, per general and difficulty).** In one frame: a header caption ("Defense plan (Dr. Thrax,
  Normal)"), one caption per task line, and a last caption, "Defense plan: see Objectives (button by the minimap)".
  These fire at the start, before the mission's own opening captions, so the mission's captions replace ours on
  screen and never the other way round. Our scripts go before the map's own in script order.
- **Counting (every 1 s, per task of the player's general).** For k = 0 .. N-1: "count of the named building in the
  gate area == k" sets the task's counter to N - k. "count >= N" marks the task done. The scripts are switched off
  once the task is done.
- **Showing.** When a task becomes active: `DISPLAY_COUNTER` with its label. The first 3 tasks are active from the
  start. Each task that finishes activates the next waiting one, tracked by counter `PRIV DP Next`.
- **Done.** `HIDE_COUNTER`, a "Done: North gate, 2 x Patriot Missile System" caption, the task's scripts off, the next
  task activated, and the gate ring removed if that was the gate's last open task.
- **Done captions never cover a strike warning (Claude's call).** A strike warning's caption stays on screen for 8 s
  (`tools/warn.py` `CAPTION_MS`), and a new caption would replace it. So a "Done" caption waits until no strike
  warning has started in the last 8 s. The counter line is still hidden and the next task still shows at once.
- **Sending the plan again after a load (Claude's call; the user reloads in every mission).** Any caption replaces the
  one on screen, so the plan can only be re-sent at moments when we show a caption anyway. There are three such
  moments:
  - a task is done;
  - the truce ends ("Truce over");
  - a clocked attack is due ("Air attack now: North-west").

  At each of them, in one frame, the scripts send the header, every plan line and every "Done" line so far, then the
  event's own caption last. The window skips lines it already has, so in a game that was not reloaded nothing
  changes. After a load, the window fills up again at the next such moment. The attack-due caption is new; it is
  also simply a useful warning. It follows the same strike-warning rule as "Done" captions.
- **Difficulty.** Each difficulty's plan is written into the map with only that difficulty's flag set.
- **Top clock.** During the truce: a countdown `PRIV 0 Clock`, started with the truce timer (`PRIV Truce`,
  `tools/patch_truce.py`) and set to the same length, shown as "Truce ends:". At truce end it is restarted for the
  first clocked attack in the plan, shown as "<kind> attack in:". When it runs out, it moves on to the next clocked
  attack, and is hidden after the last one.
- **Order in the corner.** Names are chosen so byte order gives the top clock first, then the tasks in plan order
  (`PRIV 1 DP 01` ...), then the strike clocks (`PRIV <key> Launch`, `tools/warn.py`). Check that no strike key sorts
  before `1`.
- **Budget.** A test adds up the map's own counters and timers, the truce and strike ones, and ours, and requires
  fewer than 256.

### 5. Text

- One `map.str` per map, as `build_private.py` already ships for the strike warnings. Labels follow the pattern
  `PRIV:DP_<map>_<difficulty>_<general>_<task>_<kind>`.
- **ASCII only.** The game font may lack symbols such as ✓, so "Done:" is used instead.
- Building names are never made plural; the text uses "2 x Patriot Missile System".
- Lines stay under about 60 characters. The window's width and whether it wraps are checked in game on the first map.

### 6. How the plans are worked out

For each map and difficulty:

1. **Base and gates.** Start from the player's start position and the map's player perimeter areas. Follow every enemy
   attack team's route (waypoint paths in its move and attack actions). Where a route enters the player's outer
   perimeter is a gate. Entries closer than about 400 apart merge into one gate, giving 1 to 3 gates per map. Air
   raids that fly straight at the base use the gate "Base centre".
   Many teams have no route: they hunt. On GC_ChemGeneral, Dr. Thrax is a skirmish-style AI with 21 hunt orders and
   only 2 waypoint routes, and his attack priorities put base defenses first (found by the builder check). Kassad,
   Tao, Granger and Townes also hunt a lot. For hunting teams, the gate is where the ground route from the enemy base
   to the player's base enters the player's outer perimeter (Claude works this out from the map's terrain and
   passable ground). The Phase 1 test checks it.
   **The user's own experience comes first.** For GC_ChemGeneral the user said (2026-12-02): attacks come "from north
   first, then north west, then from east". On the north the hardest is the Hand of Nurgle; on the north-west it is
   the Kirov; the east is "easy army". So the Phase 1 plan has three gates, North, North-west and East, in that order
   of attack. The North tasks include `anti_missile` where the general has one. The North-west tasks are anti-air,
   with more than the usual count, because the Kirov is the hardest air unit there. The East gets the lightest plan.
   The map reading still sets the exact gate spots, the units and the times. Before Phase 2, ask the user the same
   question for each map they have played.
2. **Threats per gate.** Read the teams' units: aircraft give an air threat; tanks and vehicles, tanks; infantry,
   infantry; stealth units also need a detector. Long-range siege units such as Nuke Launchers and artillery outrange
   defenses, so they get a note in the reason, not a build task.
3. **Times.** Each attack's own clock, counted from the end of the truce, per difficulty (`tools/patch_truce.py`
   holds the enemy clocks until 20:00; `docs/challenge-maps-analysis.md` has the schedules). The deadline is the first
   arrival minus 1 minute, written as time after the truce. Attacks with no clock: see section 1.
4. **Counts.** Rule of thumb: Easy 1, Normal 2, Hard 3 per threat per gate, plus 1 where the army pool in
   `docs/challenge-maps-analysis.md` is large; never more than 4.
5. **Write it down.** Each plan and the reason for each task go in a "Defense plan" section of
   `docs/private-tweaks-install.md`, so the user can say what to change after a match.

The user is expected to tune the plans after playing them.

### 7. Build order

- **Phase 1:** everything in sections 1 to 5, plus the plan for one map, GC_ChemGeneral (Dr. Thrax, a mission the user
  plays and finds hard), on all 3 difficulties for all 12 generals. Then the user tests it in game. That test settles
  the window text and line length, the gate names and the ring before 8 more plans are written.
- **Phase 2:** plans for the other 8 maps.

### 8. Tests

- Plan data: every gate's area exists on its map or is generated; every task's role resolves for all 12 generals;
  counts are 1 to 4 before merging; deadlines are in task order; every line is ASCII and at most 60 characters.
- Per-general merge: no general's task list names the same building twice at one gate.
- General table: every template exists in Chaos v49 and can be built by that general; every named building's text
  exists in `Generals.str`.
- Polygon writer: an area written into a map is read back unchanged by `tools/mapfile.polygons`, and the map's other
  areas are untouched.
- Script generation: names, difficulty flags, byte order of the corner lines, and script counts per task.
- Budget: fewer than 256 counters and timers per map.
- `build_private.py` still builds, and the full suite passes.

In-game checklist (Phase 1, GC_ChemGeneral):

1. The Objectives window shows the plan at the start, with the buildings of the general being played.
2. The mission's own opening captions still show.
3. The corner shows "Truce ends" and the first 3 task lines; after the truce the top clock counts down to the next
   attack, and that attack arrives about when the clock runs out.
4. Starting a defense in the gate area lowers its number by 1, and cancelling it brings the number back.
5. When a task is done: the line goes away, the "Done" caption shows, the next task appears, and the window gets a
   "Done" line.
6. The gate ring shows where to build and goes away when the gate's tasks are done.
7. The compass names match the minimap.
8. There is no FPS change that can be felt.
9. Save, then load: the corner lines are still there, and the Objectives window either still shows the plan or gets
   it back at the next task done, truce end or attack. Note which of the two happened.
10. The gates match where Dr. Thrax actually attacks (North first, then North-west, then East).

## Who decided what

- **The user decided:** challenge missions only; Claude works out the plans; both the window and the corner; design
  first. The user also gave Dr. Thrax's attack directions (North with the Hand of Nurgle first, then North-west with
  the Kirov, then an easy army from the East) and said they save and load in every mission.
- **Claude's calls (the user can overrule):**
  - lives inside Chaos Private Tweaks behind a switch;
  - role-based plans with a 12-general table;
  - each task counts only the building it names; same-building tasks at a gate merge into one line;
  - at most 3 task lines in the corner;
  - done stays done;
  - "Done" captions wait while a strike warning caption is on screen;
  - the plan is re-sent at every "Done", at truce end and at each attack-due caption, so a load gets it back;
  - a new "<kind> attack now: <gate>" caption when a clocked attack is due;
  - an `anti_missile` role (for the Hand of Nurgle) where the general has such a building;
  - green gate rings;
  - a top clock: truce end, then each clocked attack in turn;
  - deadlines written as time after the truce ("truce + 7:00"), because the game shows no match clock;
  - attacks with no clock use their earliest possible time;
  - gates for hunting AIs come from the ground route between the bases;
  - "Done:" text instead of a ✓ symbol;
  - "2 x Name" instead of plurals;
  - counts by the Easy 1 / Normal 2 / Hard 3 rule;
  - deadline 1 minute before the first attack;
  - GC_ChemGeneral first.
- **Left to the builder:** file and function layout; the exact script structure, as long as the behaviour in section 4
  holds; how the general table is derived before the hand check; polygon shape details; label names inside the
  pattern.

## Known limits and risks

- A defense counts from the moment the dozer starts it, not when it is finished (engine fact 4).
- After a load, the Objectives window either still shows the plan or stays empty until the next task done, truce end
  or attack (engine fact 9). The corner lines are back at once.
- A defense built just outside a gate's area does not count. The ring is there to prevent that.
- The window may cut or wrap long lines; Phase 1 checks this.
- The plans are a first guess and will need tuning to the user's style.
- Script load: each task adds N + 1 counting scripts, each run once a second, so an 8-task map adds about 30 cheap
  checks a second.
