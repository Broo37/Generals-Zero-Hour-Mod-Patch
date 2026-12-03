# Unit Lookup page: one offline HTML page of every Chaos unit, for the phone (design)

## Intent

The user wants to look up any Chaos v49 unit while playing: type its name, see its HP, damage, range, armor, who
builds it, and what beats it. They read it on their Android phone next to the laptop, so they never alt-tab out of
fullscreen (they play fullscreen for edge scrolling, and alt-tabbing used to crash the game). The idea started on
2026-12-03 when one question ("what is Disgruntled Civilian on China04 Chaos Tank") took about 15 tool calls; the
page answers such questions instantly.

An Electron app was turned down first (150-300 MB of RAM next to the game on a laptop that is short on memory, and its
JavaScript would repeat our Python readers). The user picked a page written by a Python script instead.

## Goals

- One self-contained file, `dist\unit-lookup.html`, written by `build_unit_lookup.py` from the installed Chaos v49 and
  Zero Hour (same `--chaos` / `--game` defaults as the other builds).
- Opens on an Android phone in Chrome with no internet: no external scripts, fonts, pictures or requests.
- Type part of a name, see matching units and buildings as you type, tap one to see its card.
- Each card answers: what is it, who builds it, its numbers, what its armor is weak and strong against, which of
  **your** general's units beat it, and what Chaos's own tooltip says it is weak/strong against.
- The numbers match the in-game build tooltips of Cameo Names (same code computes them).

## Non-goals (this version)

- iPhone. The iPhone Files app shows an HTML file without running its scripts, so the search would not work. The
  user's idea for later: host the same file on Cloudflare ("maybe we can host it for iphone in cloudflare"). A
  Cloudflare Pages site is public unless Cloudflare Access is put in front of it; that is the user's call then.
- Unit pictures (they would make the file several MB, and in game the user sees the enemy's 3D model, not its button
  picture).
- Per-map enemy lists and AI attack times (`docs/challenge-maps-analysis.md` material): maybe later.
- Things no build button makes: General's Power aircraft (A-10, MOAB plane), crate units, map-only civilians.
- Upgrades and veterancy: every number is the unit as built, like the tooltips. Upgrade armor (ArmorSet with
  `PLAYER_UPGRADE`) is not shown.
- Splash damage, stealth/detection and range in the "Your best" ranking (see Ranking).

## Anti-goals

- Numbers that disagree with the in-game tooltips. Where the page and the tooltip read the same field, they must use
  the same function.
- Anything Chaos-made in the public repo. The page is full of Chaos's names and numbers, so it is written to `dist\`
  (git-ignored), like the add-ons. The repo gets only the script, tests and docs.
- A page that needs the laptop (no local server, no hosting in this version).

## Approaches

- **A. Python works everything out, the page only searches and shows (picked, user: "OK bro go").** The build
  reuses `tools/cameo_names.py` (INI, Generals.str names, numbers lines, weapons), adds the new readers in
  `tools/unit_lookup.py`, precomputes every card and every general's ranking, and writes one HTML file with the data
  as JSON inside and a small plain-JavaScript search and card view. All logic is in Python under the existing
  unittest suite.
- **B. The page computes rankings in JavaScript** from raw weapon/armor tables. Smaller file, but the weapon and
  armor rules would exist twice and the JavaScript copy would sit outside the tests (the same reason Electron was
  dropped).
- **C. One plain page per unit, no JavaScript.** The only kind an iPhone opens offline, but about 740 files to copy,
  no type-to-search, and each card would have to list all 15 generals' picks.

## What the user decided

- **Counters = C + B + A** ("agree with you bro"): the main answer is a "Your best" list of the user's own general's
  units that hurt this target most; under it, smaller, the armor lines ("Takes extra" / "Shrugs off") and Chaos's
  own "Weak vs." line.
- **Android first**, Cloudflare for iPhone maybe later.
- **Jets that fly home and suicide units** get a separate "Hit and run" list ranked by damage in one trip ("B bro"),
  rather than being left out or given an estimated per-second number.
- Accepted without changes (my proposals, played back 2026-12-03): pick your general once and the phone remembers
  it; Chaos's general names with the usual name after them; type-to-search includes buildings; your defenses get
  their own short line; no pictures; no per-map lists; rebuild after a Chaos update.

## The page

```
┌──────────────────────────────────────┐
│ Me: China Matryoshka-Tank (Tank)  ▼  │   general picker, remembered
│ Find: crus                           │   search box
├──────────────────────────────────────┤
│ Crusader           USA               │   results while typing
│ Laser Crusader     Laser             │
└──────────────────────────────────────┘
               tap a row
┌────────────────────────────────────────────┐
│ Disgruntled Civilian                       │   name (Chaos's, tidied)
│ Salvage · Barracks · $2500 · Palace or ... │   who builds it, cost, needs
│ HP 1500 · Speed 20 · Build 20s             │   = tooltip numbers lines
│ Ground: Range 100 · Dmg 25 [14/s]          │
├────────────────────────────────────────────┤
│ Your best (Tank General):                  │   C: top 5 units + cost
│   ...                                      │
│ Hit and run: ...                           │   top 3 jets / suicide units
│ Your defenses: ...                         │   top 3 defenses
│ Takes extra: Sniper 170% · ...             │   B: armor, smaller
│ Shrugs off: Beam 5% · Missile 6% · AP 10%  │
│ Chaos says: Weak vs. ...                   │   A: Chaos's lines, smaller
└────────────────────────────────────────────┘
```

(Disgruntled Civilian's real values: `Salv_GLAInfantryAngryMan`, armor `Crazy_ANGRYMANARMOR`: Sniper 170%, Crush
200%, Particle Beam 5%, Infantry Missile 6%, Armor Piercing 10%; cost 2500, Prerequisites `Object =
Salv_GLAPalace AmericaCommandTruckStructure`.)

### Picker and search

- The picker lists the 15 playable generals (PlayerTemplates with `PlayableSide = Yes`; Civilian and Observer are
  not). Label: Chaos's DisplayName from Generals.str, then the usual name in brackets, derived from the `Side`
  (prefix America/China/GLA and the word General dropped, CamelCase split: `ChinaTankGeneral` -> "Tank",
  `AmericaSuperWeaponGeneral` -> "Super Weapon"; the three base sides show "USA", "China", "GLA"). Chaos's joke
  names stay as written (repo policy: keep Chaos's jokes and spelling).
- The chosen general is remembered on the phone (see Risks for how). Before one is picked, the cards show no
  "Your best" lines and say "pick your general at the top".
- Search: case-insensitive; every word typed must appear in the unit's name or in one of its builders' names
  ("laser cru" finds Laser Crusader). Results show while typing, sorted by how early the match starts, then by name.
  Each row: name, then the short name of its builder general(s). Empty search shows nothing (or a short hint).
- Tapping a row opens its card; the phone's back button returns to the list with the search text kept.

### One card per unit

- A **unit** here is one object a build button makes: infantry, vehicle, aircraft or building. Two objects with the
  same name (Crusader for one general, a different Crusader object for another) are two cards; the builder line
  tells them apart. One object several generals can build is one card listing all of them.
- **Name:** the build button's name as Cameo Names shows it (`_clean` of the button's label).
- **Built by:** for each general that can build it: the general's short name, the building (or dozer) whose command
  set holds the button, the cost (`BuildCost`), and what it needs (`Prerequisites`: each `Object =` line is one
  requirement whose names are alternatives, shown by their in-game names joined with " or "; `Science =` shown as the
  science's name). When the button sits in several of one general's buildings, list them joined with " or ".
- **Numbers:** exactly `cameo_names.numbers_lines(chaos, obj)` (HP, Speed, Power, Build, one line per target with
  Range and Dmg, Inside).
- **Your best**, **Your defenses**: see Ranking. Shown only when a general is picked.
- **Takes extra / Shrugs off** (armor, smaller text): from the object's ArmorSet without conditions (`Conditions =
  None` or none given). "Takes extra" = up to 3 damage types above 100%, highest first; "Shrugs off" = up to 3 at or
  below 50%, lowest first. Only damage types that some playable unit or defense actually deals count (so Hazard
  cleanup, Kill pilot, Hack, Penalty and the like never show), and Crush only when something in the game can run this
  unit over. A unit with no armor or nothing outside 51-100% shows "Normal armor".
- **Chaos says** (smaller text): the `Strong vs.` and `Weak vs.` lines of the unit's build button tooltip, from
  Chaos's original Generals.str (not Tooltip Marks' marked copy), text as Chaos wrote it. Left out when the tooltip
  has neither.

## Who can build what (the general walk)

The object's `Side` does not tell: Disgruntled Civilian is `Side = GLA` but only GLA Salvage builds it. So for each
playable general, walk from its PlayerTemplate's `StartingBuilding` and `StartingUnit0..` (command center and dozer):
an object's `CommandSet` lists buttons; a build button (`Command` in cameo_names' `BUILD`) adds its `Object`; repeat
for the new objects until nothing new is found. A build stub with `BuildVariations` counts as built by the same
general, and its card uses the stub (numbers already handle stubs). An object reached this way is "buildable by that
general"; the building it was found in is its builder. Units with alternative CommandSets (`CommandSet` fields under
upgrade or condition modules) count too: any `CommandSet` value that appears in the object's lines.

Every reached object gets a card, even one that has no attack. A button Chaos hides (no name in Generals.str or no
picture, Cameo Names' "skipped" list, e.g. `Command_HiddenConstructAmericaJetAircraftCarrierRaptor`) gives no card
and is not an error; the build prints how many were skipped.

No enemy is missed by starting only from playable generals: Chaos v49 has 17 PlayerTemplates, the 15 playable
generals plus Civilian and Observer (checked 2026-12-03), and the Generals Challenge AI plays these same generals.

## Ranking ("Your best")

For the picked general and one target card:

1. **Candidates:** every non-building unit the general can build (from the walk) that has a real attack against the
   target's class. Class: air if the target's KindOf has `AIRCRAFT`, otherwise ground (cameo_names' targets, same
   rule as the can-hit badge and the `Ground:` / `Air:` lines).
2. **Weapon:** the weapon the tooltip shows for that class (`_target(chaos, obj, t)`), with its numeric damage per
   second (the same frame-rounded value the tooltip prints in `[x/s]`, crews multiplied by their count) and its
   `DamageType` (engine default `EXPLOSION` when the weapon gives none). A crew of mixed kinds scores each member
   with its own weapon and damage type, and the scores add up (my call).
3. **Score:** damage per second × the target's armor coefficient for that damage type (ArmorSet without conditions;
   an `Armor = DEFAULT x%` line sets every type first, then named lines override; unlisted types are 100%; no armor
   at all is 100% for everything). A score of 0 drops the candidate.
4. **Show:** top 5, highest score first, each as `Name · 54/s · $900` (score rounded, cost from `BuildCost`). Ties:
   cheaper first, then name.
5. **Your defenses:** the same rule over the general's buildings that attack, top 3, same format.
6. **Hit and run** (user's pick B, 2026-12-03: "B bro"): 39 of the 383 armed build units have no per-second number
   in their tooltip, because they deal their damage in one go: 25 jets that fly home to reload (weapon
   `AutoReloadsClip = RETURN_TO_BASE` or `No`: Raptor, MiG, Aurora, Stealth Fighter...), 14 suicide units
   (Terrorist, Bomb Truck, Demo Trap, Chicken...), and any weapon with no time between shots. They are not in the
   list above; they get their own list under it, up to 3, scored by **damage in one trip** × the same armor
   coefficient: the tooltip's damage per shot × the shots fired before going home (`ClipSize` when above 0,
   otherwise 1), or the suicide blast as the tooltip shows it. Shown as `Name · 600 a trip · $1400`, same tie rule.
   The line is left out when nothing qualifies. Defenses never fall in this group.

Why this rule: it is the honest core of "what kills it fastest" that the files give for sure. It leaves out splash,
range, speed, stealth and cost-efficiency; a cheap unit with a lower score is still visible with its cost next to it.

## Building it

- `tools/unit_lookup.py`: the general walk, armor reading, card data, ranking, and the page writer (data as one JSON
  object embedded in a `<script type="application/json">` block; the HTML, CSS and JavaScript as a template string in
  the module or a small template file under `tools/`).
- Reuse from `tools/cameo_names.py`: `Chaos`, `_fields`, `_first`, `_clean`, `numbers_lines`, `_target` and the
  weapon/crew helpers. Where the ranking needs a number the tooltip only has as text (damage per second, damage type
  of the chosen weapon), split the existing function so both the tooltip text and the page get the number from one
  place; the tooltips' output must stay byte for byte the same (the existing Cameo Names tests guard that).
- `build_unit_lookup.py`: `--chaos`, `--game`, `--out` (default `dist\unit-lookup.html`); prints the file size, the
  counts (generals, cards, cards with a ranking) and the full path to copy to the phone.
- Stops with a clear error when Chaos changes something it relies on (a playable general with no StartingBuilding,
  a card with no name, a damage type label missing), like the other builds.
- Tests in `tests/test_unit_lookup.py`, small INI snippets like the existing tests plus a few real-Chaos checks
  (Disgruntled Civilian's builder is GLA Salvage only, its armor lines, a known ranking order).
- `docs/unit-lookup.md`: how to build, how to get the file onto the phone, what the card shows and its limits. README
  row (not an add-on: "Unit Lookup page").
- The page: dark background, large text, thumb-sized rows, system fonts only, works from 320 px wide. Plain
  JavaScript, no libraries. Target size under 1 MB.

## When and where it is built

Another session is building the weapon-buttons round of Cameo Names in the main working tree right now
(uncommitted changes in `tools/cameo_names.py`, which already pull the per-second number out of `_dmg_text`), and a
Contra Cameo Names design touches the same module. So (my call): Unit Lookup starts after the weapon-buttons round is
committed, on its own branch from `main` (in a separate worktree, so neither session's files get mixed), and reuses
that round's number split instead of making a second one. The weapon-button tooltips must also stay byte for byte
the same.

## Getting it onto the phone

The build prints the path. The user copies `unit-lookup.html` to the phone (USB, Google Drive or sending it to
themselves in a chat app), opens it from the phone's Files app with Chrome, and may add it to the home screen.
After each rebuild the file is copied again.

## Risks

- **Remembering the general on a file opened from Android's Files app.** Chrome opens such files through a
  `content://` address, where saved page data may not survive. Plan: keep the choice in the page's address too (a
  `#` part such as `#g=ChinaTankGeneral`) and in saved page data, each read and write wrapped so a failure just means
  picking again. The first plan step is a tiny test page on the user's phone to see what works before the real page
  depends on it.
- **The ranking misleads in edge cases** (a long-range artillery unit vs a fast plane, splash vs infantry crowds).
  The card says "fastest damage, as built" so the user knows what the order means.

## Left to the builder

- The damage-type label table (my default: short words such as "AP" for ARMOR_PIERCING, "Missile" for
  INFANTRY_MISSILE, "Guns" for SMALL_ARMS, "Beam" for PARTICLE_BEAM; any type without a label is a build error so a
  new one is noticed).
- The exact search sort and result limit, the card's typography and colors, the JSON shape (rankings depend only on
  the target's armor and air/ground class, so cards that share both can share one list, which keeps the file small).
- How "something can run this unit over" is decided (CrusherLevel / CrushableLevel in the engine).
