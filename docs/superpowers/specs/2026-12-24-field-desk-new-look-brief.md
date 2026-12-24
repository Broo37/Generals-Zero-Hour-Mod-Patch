# Field Desk: new look and menu (design brief, 2026-12-24)

Shaped in the field-desk-app chat with `/impeccable shape`; to be built by the `vanguard-mod-manager` chat on branch
`vanguard-mods-list` with `/impeccable` (new work, code-led) and `frontend-design`. This brief is the confirmed
direction, not code. Field Desk is its own surface: the project's `PRODUCT.md` / `DESIGN.md` describe the Unit Lookup
phone page and must not be overwritten for this.

## 1. Job and audience

One player (the repository's owner) on a Windows laptop, 2560 x 1600, opens Field Desk from the desktop shortcut
right before a play session. Mode: **Operate**. The job, in order of how often it happens:

1. See what will start (mod, add-ons, game build) and press **Play**.
2. Switch an add-on, **Build**, Play.
3. Change a game setting (graphics first), then Play.

## 2. What the user asked for (their words and picks)

- "i think i need new design menu", upgrade with frontend-design and impeccable.
- Goals, all four picked: feel like a game launcher; find things faster; Play in fewer steps; room to grow.
- "New look entirely": today's olive / khaki / brass look is a first draft, not something to polish.
- Reference: a game store launcher.
- From three sketches they picked **"The usual"**: a dark game-store launcher, big picture of the mod, Play bar at
  the bottom, settings behind a gear. Chosen on purpose over two own-world looks (Model kit, Big game box).
- Quality bar: **Steam**. Its finish (dense but tidy library, aligned grid, clear hierarchy) is the level to reach.
- Earlier the same day, still binding: settings are global and live apart from the mods ("this is right bro").

## 3. Selected direction

The category standard, played straight and at full craft: no irony, no smuggled quirk, no leftover olive.

- **Chosen sketch (the composition to build):** `.impeccable/mocks/decision/canon.html` in the main checkout,
  picture `previews/field-desk-look-3-the-usual.png`. Copy both onto the branch. The two looks not chosen
  (`field-desk-look-1-model-kit.png`, `-2-big-game-box.png`) are spent; nothing is borrowed from them.
- **Palette as sketched:** near-black blue-grey grounds (`#0d1014` bars, `#12161c` page, `#161b22` library,
  `#1c232d` / `#2a3442` panels and lines), text `#e6e9ee` / `#aab3c0` / `#8b95a3`, one action blue `#3b82f6`,
  green `#34c06b` only for "on". Dark is right for the scene: the window is open for under a minute before a dark,
  fullscreen game.
- **Type:** one workhorse sans in two or three weights (the sketch uses Roboto). It must work offline: bundle the
  font files with the app or use a system face; never load fonts from the internet.
- **Signature, kept small:** the picked mod's own picture fills the main panel, and the Play bar under it always
  says in one line what will start.

## 4. Layout and menu

- **Top bar:** the name, the pages, the game build line, and a **gear** that opens Settings. Today there is one page,
  **Library**. The bar is built so more pages can be added later (the sketch shows Maps and Saves only as examples of
  growth: **do not build them or show them yet**).
- **Library page:** left, the mod list ("Our mods" / "From Vanguard") with a small picture per mod; right, the picked
  mod: its picture, its name, one line of facts (version, add-ons on, archives, when built), then tabs **Add-ons**
  and **In this mod**. Add-ons keep their three groups (Button names: one at a time; Bottom bar: one at a time; On
  together), each add-on with its on / off state and its one-line note. The sketch's chips are a shorthand: the real
  list must show group, note and the "needs a newer game build" / "not installed" states.
- **Settings (behind the gear):** the page built today: left list Graphics / Game screen / Patches, rows on the
  right, in the new look. A clear way back to Library.
- **Bottom bar, on every page:** a large **Play**, the one-line summary ("Shockwave Chaos with 7 add-ons.
  Borderless, 2560 x 1600. Everything is built."), **Build** (enabled only when add-on changes wait), and the small
  "Vanguard's launcher" button (sound, keys, updates).

## 5. States that must be designed, not left to chance

Play disabled with its reason in the summary line (changes not built, last build did not finish, Fullscreen size the
monitor lacks, game already running); Build running with its log; "Close the game first."; a message after a
refused click; an add-on that is not installed or needs a newer build; Zero Hour picked (no add-ons, no "In this
mod"); a mod without a picture; the settings folder not found; a long mod name; ten or more mods in the list.

## 6. Scope and boundaries

- Page only: `tools/chaos_desk_app/ui/` (HTML, CSS, JS, pictures). No change to what any click saves; Python changes
  only if the page needs a new fact (for example a mod's picture path), with tests.
- Every row and function Field Desk has today stays reachable. Nothing is removed.
- Keyboard use, visible focus, readable contrast (body text at least 4.5 : 1 on its ground).
- Window is resizable: design for 1300 x 900 (today's window) up to the full laptop screen.
- No game picture is committed to the public repository: pictures are cut from the installed mod at run or build
  time into a local folder, as the Unit Lookup page does.

## 7. Decided by the user (2026-12-24, "yes bro" to the brief and these three proposals)

1. **Each mod's big picture** is the mod's own loading or menu picture, cut from its archives into a local cache; a
   plain panel with the mod's name when none is found. Still to check by the builder: what Chaos and plain Zero Hour
   actually ship. If nothing usable is there, show the user the candidates before choosing something else.
2. **Settings is a full page** (as built today), opened by the gear.
3. **Play sits in the bottom bar**, on every page.

## 8. How to build it

`/impeccable` new work, code-led (Operate mode), from the chosen sketch; read `reference/craft-floor.md` before the
first UI edit; check the real page with screenshots at 1300 x 900 and 2560 x 1600; end with the finish review. Write
Field Desk's own direction contract in a surface brief for `tools/chaos_desk_app/ui/index.html`
(`seed: none (pinned)`: "The usual", picked by the user from the decision page). Never start the game.
