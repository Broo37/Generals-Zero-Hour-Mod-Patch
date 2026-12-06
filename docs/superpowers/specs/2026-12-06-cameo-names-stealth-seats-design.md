# Cameo Names: stealth badge + Seats / Garrison / Max (design)

2026-12-06. Round for Chaos Cameo Names and Contra Cameo Names (all three looks). Status: approved by the user 2026-12-06 ("Approve, plan it").

## Why

The user plays Chaos defense-first and asked for the next Cameo Names ideas; from a list of six they picked
"Stealth badges" and "Seats and limits" (AskUserQuestion, 2026-12-06). In Chaos it is hard to tell which units can
see stealthed units and which can hide, and how many soldiers fit in a transport or building or how many of a hero
you may build means looking it up. The button picture and its tooltip should answer that at a glance, the way the
can-hit badge and the tooltip numbers already do.

## What the user decided

- Stealth badge: **eye** = can see stealthed units, **ghost** = can hide itself; **filled = now, outlined = after an
  upgrade** (the can-hit badge's style). Place: **"C: 2x2 block"** - beside the can-hit tiles, one block top left
  (air | eye over ground | ghost), from the mockup of 3 places on real Chaos buttons.
- **Badge only**: no tooltip words about stealth (no detection range, no "not while attacking").
- Tooltip: `Seats 8` (transports), `Garrison 10` (buildings), `Max 1` (heroes etc.) in the tooltip top line.
- Tactical look: **add icons** for the three new words (people = Seats, fort = Garrison, lock = Max).
- Calls I made and showed the user (no objection): see "Rules" below, rows marked *(call)*.

## Goals, non-goals, anti-goals

- Goals: every button that already gets the can-hit badge or tooltip numbers also gets the stealth tiles / the new
  fields where they apply, in Chaos and Contra, Modern, Classic and Tactical.
- Non-goals: Unit Lookup page; tooltip words about stealth; when stealth breaks (moving, attacking); detection range;
  per-line colors (the game draws a tooltip in one color); superweapon limits.
- Anti-goals: a badge or number that is wrong for some general's version (each general's own object decides);
  noise on units with nothing to show (no dim placeholder eye/ghost); a top line the game wraps at a random spot.

## Approaches

1. **Extend Cameo Names itself (picked; the only sensible way).** The stealth tiles join the can-hit badge drawing,
   so they appear wherever that badge appears; Seats / Garrison / Max join `numbers()`; Contra inherits both
   because `Contra` subclasses the Chaos reader and uses the same drawing and number code.
2. A separate add-on - ruled out: it would ship the same button pictures as Cameo Names, and of two add-ons with
   the same file path one silently loses.
3. Tooltip words only - the user picked the badge (and "badge only").

## Rules

Levels are "now", "later" or "off", read from the object's own modules or else its parent's (`cn.modules`), per
general's object. A build stub (BuildVariations) shows a level/field only where every variation agrees (as now).

**Eye (sees stealth)** - `Behavior = StealthDetectorUpdate`:
- present, `InitiallyDisabled` not Yes -> now; `InitiallyDisabled = Yes` -> later (Chaos: the 5 Strategy Centers,
  switched on by a battle plan); absent -> off.
- Only a detector that can reveal units counts (final review 2026-12-06): one whose `ExtraRequiredKindOf` /
  `ExtraForbiddenKindOf` limit it to mines, demo traps or obstacles (every Dozer and Worker, Colonel Burton) gives
  no eye; aircraft-only and infantry-only detectors keep it (user: "Keep eye"). The best level over the detectors
  that count wins.

**Ghost (can hide)** - `Behavior = StealthUpdate`:
- `UseRiderStealth = Yes` (the 8 Combat Cycles): the level of the rider it starts with (its RiderChangeContain `InitialPayload`); no starting rider -> the object's own rules below, as the engine's
  `calcStealthOwner` falls back to the object (Contra's Stealth General Rebel; corrected in the final review).
- `GrantedBySpecialPower = Yes` -> later (stealth only from a General's Power). *(call)*
- else `InnateStealth` (engine default **Yes**, verified in TheSuperHackers StealthUpdate.cpp,
  `StealthUpdateModuleData` constructor `m_innateStealth = true`) Yes -> now. Disguise units (`DisguisesAsTeam`,
  Bomb Truck style) count: a detector is what reveals them. *(call)* `RequiredStatus` /
  `StealthForbiddenConditions` are ignored: the ghost says "can hide", not when. *(call)*
- `InnateStealth = No` with a `Behavior = StealthUpgrade` -> later (e.g. the Rebel's camo); without one -> off.
- no StealthUpdate -> off.

**Seats / Garrison** - the object's `*Contain` modules (`cn.contains`):
- `TransportContain`, `HelixContain`, `InternetHackContain` -> `Seats N` (N = `Slots`; Internet Cafe 8 hackers).
- `GarrisonContain` -> `Garrison N` (N = `ContainMax`).
- `TunnelContain` -> `Seats N shared` (N = `MaxTunnelCapacity` from GameData.ini, read the way
  `tools/zoom_out.py` reads `MaxCameraHeight`). *(call)*
- Only a contain that real passengers can enter counts: `AllowInsideKindOf` empty or naming INFANTRY or VEHICLE
  (can_hit's rule); a slot that holds only a built-in turret / add-on does not.
- Left out: `OverlordContain` (the Overlord's 1 slot is its add-on; the Comanche's 100), `RiderChangeContain` (the
  bike's rider), `HealContain` (Barracks 10, Field Hospital 4: healing, not carrying). *(call)*
- Any other contain kind on a button object: the build stops with a Mismatch error (so a new kind gets a decision).

**Max** - `MaxSimultaneousOfType`: a number N -> `Max N`; `DeterminedBySuperweaponRestriction` -> nothing (it
depends on the game's "limit superweapons" setting). *(call)*

## Look

Picture (CELL 120 x 96, drawn the same in all three looks, next to the existing `attack_badge`):
- Tiles: 15 px, the can-hit tile style - now = filled tile in the colour with a dark icon, later = outlined tile with
  the icon in the colour; off = not drawn. Eye on the top row, ghost on the bottom row, always (learnable by place).
- With can-hit tiles: block `(1, 1, 36, 36)`, can-hit column at x = 3 (as now), stealth column at x = 19.
  Without can-hit tiles (cannot attack, e.g. Radar Van): block `(1, 1, 20, 36)`, eye/ghost at x = 3.
- Colours / icons as in the approved mockup: eye green (120, 225, 110), an eye outline with a pupil; ghost violet
  (190, 145, 255), a dome with a wavy hem and two eye holes; icons 11 px, drawn 4x and scaled down.

Tooltip (our own lines only, after the existing numbers):
- Top line order: `HP . Speed . Power . Build . Seats/Garrison . Max`
  (e.g. `HP 400 . Speed 60 . Build 10s . Seats 5`, `HP 200 . Speed 25 . Build 30s . Max 1`).
- If that line is longer than `TIP_LINE_MAX` (58), Seats/Garrison and Max go on a line of their own right after it.
- Contra keeps `without=("Power",)`; the new fields appear there too.
- Tactical: `tip_font.ICONS` gets "Seats" (fa-users U+F0C0), "Garrison" (fa-fort-awesome U+F286), "Max" (fa-lock
  U+F023), each on a Latin-1 character unused in Chaos's and Contra's text (the existing unused-character check);
  both fonts have those glyphs (checked 2026-12-06: Comic Shanns Mono NF Propo and Google Sans Code NF Propo).
  `iconize` then puts them in front ("[people] Seats 5"); the 682 px tooltip width test must still pass.

## Expected results (Chaos 49, from the 2026-12-06 survey; test anchors)

| Button | Badge | Tooltip adds |
|---|---|---|
| Colonel Burton (Air Force General) | ghost now (his detector finds only mines and traps: no eye; corrected in the final review) | Max 1 |
| Jarmen Kell (Toxin General) / (Stealth General) | ghost now / eye now + ghost now | Max 1 |
| Rebel (GLA) | ghost later | - |
| Stealth Fighter (USA) | ghost now | - |
| Patriot Missile System (USA) | eye now | - |
| Strategy Center (USA) | eye later | - |
| Radar Van (GLA) / (Demolition) / (Toxin) | eye now + ghost later / eye now / eye now + ghost later (a build stub of the GLA van; corrected 2026-12-06) | - |
| Helix / Transport Helix (Tank) / Star Lifter (Armor) | - | Seats 5 / Seats 10 / Seats 12 |
| Bunker (China) / Fire Base (USA) | - | Garrison 5 / Garrison 4 |
| Internet Cafe (China) / Tunnel Network (GLA) | - | Seats 8 + Max 1 / Seats 10 shared (corrected 2026-12-06) |
| Combat Cycle, Overlord, Barracks, Comanche, Laser General's Raptor | (their own rules) | no Seats |
| E-100, Maus / Freedom Cannon / Particle Cannon | - | Max 3 / Max 5 / nothing |

Survey totals: 95 detectors, about 150 hiders (about 110 from the start, 24 after an upgrade), 50 transports, 14
helicopter-type carriers, 21 garrisons, 62 Max limits among 743 objects behind Chaos buttons. Contra: same rules,
its own counts measured by the build.

## Left to the builder

- How the levels travel (an Entry field next to `hit`, or a wider `hit`), and every place `hit` reaches today (build
  buttons, unit panel portrait redraws, Contra's select-all buttons).
- Exact icon drawing, as long as it matches the mockup at 11 px; the three Latin-1 characters.
- Tests against the real installed Chaos and Contra (the table above), the Mismatch errors, a preview PNG of the
  three looks in `previews/`, the install docs (new in-game checks after check 37), README bullets, memory.

## As built (2026-12-06)

Branch `cameo-stealth-seats` (worktree `.claude\worktrees\cameo-stealth-seats`), plan
`docs/superpowers/plans/2026-12-06-cameo-names-stealth-seats.md`. Not installed, not merged.

- Code: `stealth_levels` / `_stealth_pair` (Task 1); `_tile`, `stealth_mask`, `attack_badge(base, hit, stealth)`,
  `Entry.stealth`, `Redraw.stealth`, 5-part `cell_key` (Task 2); `capacity`, `Chaos.ini_files`, `Chaos.game_data`,
  `numbers_lines(..., capacity=False)` with `button_lines` and `Contra.adjust_tip` passing `capacity=True` (Task 3);
  `tip_font.ICONS` Seats `\xa2` U+F0C0, Garrison `\xa5` U+F286, Max `\xa7` U+F023 (Task 4).
- Calls made while building (ledger rulings): the Internet Center's contain lets only `MONEY_HACKER` in, so hackers
  count as passengers beside infantry and vehicles (a survey of all 733 button objects found no other real-passenger
  allow list, no unknown contain kind and no `MaxSimultaneousOfType = 0`); a GameData field is looked up in
  `GameData.ini`, then the Default one; the can-hit badge's pixels are pinned unchanged by fingerprint tests; 8 redraw
  pictures whose users disagree on stealth keep name and icon without tiles.
- Final review (fresh reviewer, 2026-12-06): no eye for detectors limited to mines / demo traps (every Dozer and
  Worker, Colonel Burton; aircraft- and infantry-only seers keep it, user: "Keep eye"); `UseRiderStealth` without a
  starting rider falls back to the object's own rules (Contra's Stealth Rebel). Deferred minors: build stubs take
  Max from their variations (the engine reads the stub's own; Contra's 26 `*_GC_Limit` stubs show no Max), stale
  "11 icon characters" comments, no test for Contra's capacity path, the width test pattern, `game_data` keeping a
  file's first assignment.
- Chaos v49: 1,779 buttons on 1,151 pictures (was 1,132), 361 with a can-hit badge, 142 with a stealth badge; 915
  redraws, 560 new cells (was 552); 146 tooltips gain fields (78 Seats, 22 Garrison, 63 Max), none needs its own
  line; `MaxTunnelCapacity` 10. sha256: Modern `E93796000285EF4D`, Classic `E8F7E93D04EC85F2`, Tactical
  `5F1D34A4CA2DF948`, `!!!!!!ChaosTipFont.gib` `5CD4483FD0C6FC19` (unchanged), `CCNTipMono.otf` 125,356 bytes.
- Contra: 1,469 buttons on 983 pictures, 296 with a can-hit badge, 128 with a stealth badge; 147 tooltips gain fields
  (68 Seats, 24 Garrison, 65 Max); `MaxTunnelCapacity` 16. sha256: Modern `DBB33EDD43EA6510`, Classic
  `EE05893757845230`, Tactical `C5A6BFD4858680C7`, `CCNTipCode.ttf` 19,248 bytes.
- Tooltip diff against the previous builds: only the new fields were added, nothing else changed. 778 tests pass.
  Preview: `previews/cameo-names-stealth-seats.png`.
