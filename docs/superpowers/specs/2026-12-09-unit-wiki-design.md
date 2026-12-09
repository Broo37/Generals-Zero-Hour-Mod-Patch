# Unit Wiki on the Unit Lookup page: design

Date: 2026-12-09. Status: approved by the user ("okay bro i agree with your opinion lets go. lets dive in"); the
calls marked *(my call)* were made by Claude after the user said "dive in".

## The ask, in the user's words

> "on our unit lookup, can you also make like wiki for every unit that already we make? please add sight range and
> map reveal range too bro, also what is in range number that affect game play, use claude-personal as worker then
> claude-ds then codex as reviewer. i see you make this as html, after adding my request is it good if we have
> database?"

Then, after Claude's answer (no database; the page stays one offline file; an Excel sheet of every unit as an extra):
"okay bro i agree with your opinion lets go. lets dive in".

## Why

The Unit Lookup page (`docs/unit-lookup.md`) is a quick mid-match card: who kills it, HP, range, weak spots. The
user wants to *learn* the units too: everything about each unit in one place, wiki style, with the range numbers
that decide fights. Example from Chaos v49, read 2026-12-09: the Tomahawk shoots 500 but sees 180 and reveals 200,
so it only uses its full range when something else reveals the target. Cards do not show that today.

## Goals

1. **A wiki entry for every card** (all 735 objects some general builds): every number Chaos has for it, as built.
2. **Sight range** (`VisionRange`) and **map reveal range** (`ShroudClearingRange`) on every entry.
3. **Every range that changes a fight**, shown per unit and explained once in plain words.
4. **Browse like a wiki**: walk all units by general and kind, and tap from one entry to related ones.
5. **An Excel sheet of every unit** for sorting and filtering ("every unit that outranges my Patriot").

## Non-goals

- **No database.** Chaos's own INI files are the source; the build reads them every time. The page must open from one
  file on an Android phone in flight mode, so no server, no SQLite/WASM loader, no network requests. *(user agreed)*
- No upgrades, veterancy or General's Powers in the numbers (same "as built" rule as the cards); say so on the page.
- No change to the game. No change to the quick card's top part (Kill it with, Hit and run, Your defenses, number
  boxes, armor chips, Chaos says, Fielded by): the wiki is added below it, so the mid-match look stays the same.

## Anti-goals (a failure even if it "works")

- A wall of text on the phone. Follow `DESIGN.md` (Recognition Card look, emoji before labels, coloured number boxes,
  Ground/Air tags). Long parts fold.
- Wrong numbers. A number that is not what the game uses is worse than no number. Every new number is read from the
  exact INI field the engine reads, with inheritance (`ObjectReskin` / parent) handled the way the existing readers do
  (`tools/cameo_names.py` `_first`, `_as_built`), and checked against the engine source where its meaning is unclear.
- Guessing silently. If Chaos changes something the build relies on, the build stops with a `...Mismatch` error, as
  the existing code does.

## What gets built

### 1. Full details on every card *(my call: a fold, not a separate page)*

Below "Fielded by", a **📖 Full details** button opens the wiki part of the card (closed by default; Back / the
phone's back button closes it before leaving the card). Parts, each only when it has something:

| Part | Content |
|---|---|
| 📏 Ranges | Per weapon: range, and minimum range when above 0 ("can't hit closer than 100"). **Sight** (`VisionRange`): how far it looks for enemies to attack on its own. **Reveals** (`ShroudClearingRange`): how much fog it lifts for you. **Detects stealth** within N (its stealth detector's range) when it has one. Other radii that change play when present (a heal or repair aura, a propaganda/speed aura, a weapon's splash radius): the builder confirms which modules Chaos uses and shows the ones that apply. Then **range notes**, plain lines made from the numbers, e.g. "Shoots farther than it sees (500 vs 180): it only fires that far at targets something else reveals"; "Can't hit anything closer than 150: keep units near it"; "Detects stealth units within 250". |
| ⚔️ Weapons | Every weapon in its starting weapon set: slot, Ground/Air tag, range, damage per shot, damage type (the page's own words, `LABELS`), damage per second, splash radius. Reuse the existing tooltip-number code in `tools/cameo_names.py` (`numbers`, `weapon_lines`, `_weapon`) instead of a second reader. |
| 🛡️ Armor | The full table: every damage type some playable unit deals, with its percent (today's chips show only the top 3 each way). |
| 🏭 Production | Cost, build time, power, built at (links), needs (links), **builds** (what its own build buttons make, as links: a War Factory lists its vehicles), upgrades on its buttons (name, cost), abilities on its buttons (names). |
| 🚚 Body | Speed, crush level and whether it can be crushed, starts stealthed / stealth when still, seats or garrison (reuse `stealth_levels` and the seats code from Cameo Names). |

Links: any unit or building named in the wiki that has its own card opens that card (same routing as the Kill it with
rows today; Back returns).

### 2. 📏 Ranges explained *(my call: one help screen, linked from the top bar and from every Ranges part)*

A short plain-language screen: what weapon range, minimum range, sight, reveal, stealth detection and aura radii each
do in a match, why "shoots farther than it sees" matters (spotters, radar, scouting), and a few real Chaos examples
picked at build time from the data (longest-range units, biggest sight, biggest reveal). The meanings must match the
engine: `VisionRange` is the object's "sees this far" range that its AI uses to find targets on its own
(`AI::getAdjustedVisionRangeForObject`, adjusted by stance/mood); `ShroudClearingRange` is "for shroud ONLY", the fog
it lifts for its owner (`ThingTemplate.h`). Verify each claim in the engine source (TheSuperHackers/GeneralsGameCode)
before writing it; say "not verified" on the page rather than guess.

### 3. Browse *(my call)*

A **Browse** view next to search: pick a general (defaults to "Me") and see all its cards grouped by kind (Infantry,
Vehicles, Aircraft, Buildings), each row as today's result rows; tap to open. No new data needed beyond `by` and
`kind`.

### 4. Excel sheet *(my call, offered and accepted)*

`build_unit_lookup.py` also writes `dist\unit-wiki.xlsx` (openpyxl 3.1.5 is installed): one row per card, frozen
header, filters on, columns: name, build button name, side, generals, kind, cost, build time, power, HP, speed,
sight, reveals, detects, then per weapon slot range / minimum range / damage / per second / type / Ground-Air, then
one column per damage type with the armor percent. Like the page, it holds Chaos's numbers, so it lives in `dist\`
and is never committed.

## Constraints

- One offline HTML file, Android Chrome, flight mode. Today's page is 1,899,011 bytes; keep it under about 3 MB.
- Read-only on Chaos and game archives. Never commit Chaos or EA data or pictures (the repo is public; `dist\` is
  git-ignored).
- Python 3.14 + Pillow + openpyxl only. `tools/*.py` and `build_*.py` are CRLF; tests, docs and the HTML template are
  LF (`.gitattributes` has `* -text`, so write the bytes yourself).
- Tests: `python -I -m unittest discover -s tests -t .` (whole suite) and `-p test_unit_lookup.py` (one file).
  `python -I -m unittest tests.x` does not work under `-I`. TDD: fake-INI tests for each reader plus real-install
  tests (for example Tomahawk: weapon 500, sight 180, reveals 200).
- Search with `rg` or the Grep tool only, never grep / egrep / fgrep / git grep.
- Work only in the worktree `D:\PROJECTFILE\Project_AI\cnc-generals\.claude\worktrees\unit-wiki` (branch
  `unit-wiki`). Never create a worktree anywhere else. Never touch the main checkout (other sessions have uncommitted
  files there). Commit on the branch; do not push or merge.
- Docs to update: `docs/unit-lookup.md` (what a card shows, Full details, Ranges explained, Browse, Excel, phone
  checklist rows, a Results line), `DESIGN.md` and `.impeccable/surfaces/tools-unit-lookup-page-html.md` for the
  new parts.

## Who builds it (the user's order)

1. **claude-personal** builds: writes the plan (`docs/superpowers/plans/2026-12-09-unit-wiki.md`), then implements
   it with TDD, builds the page and the sheet, checks the page at 320 and 360 wide.
2. **claude-ds** audits and fixes: every new number against Chaos's INI and the engine source, edge cases (no weapon,
   several weapon sets, inherited fields, buildings), the page at phone width; fixes with tests.
3. **Codex** reviews the whole branch; Claude sorts the findings and has the real ones fixed.

## Left to the builder

The exact data shape (keep the JSON compact: numbers, indexes), the HTML/CSS of the new parts within `DESIGN.md`,
how the range notes are worded (plain, short, game terms first), which aura modules Chaos actually uses.
