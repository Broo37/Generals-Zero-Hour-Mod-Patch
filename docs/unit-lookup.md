# Unit Lookup page

One offline web page for the phone, made from your installed Shockwave Chaos v49. Type part of a unit's or
building's name and see its numbers, who builds it, its armor, Chaos's own Strong/Weak lines and **which of your
units hurt it most**. It is a single file with no internet use, so it works with the phone in flight mode. Not a
GenLauncher add-on: nothing changes in the game.

Design: `docs/superpowers/specs/2026-12-03-unit-lookup-page-design.md`. Code: `tools/unit_lookup.py`,
`tools/unit_lookup_page.html`, `build_unit_lookup.py`; tests: `tests/test_unit_lookup.py`.

## Build

```powershell
cd D:\PROJECTFILE\Project_AI\cnc-generals
python -I -m unittest discover -s tests -t . -p test_unit_lookup.py
python -I build_unit_lookup.py
```

It writes `dist\unit-lookup.html` (about 1.8 MB, mostly the game's build-button pictures) and prints what it found, for example
`15 generals, 735 cards (0 hidden build buttons skipped)`. The file is full of Chaos's names and numbers, so it is never
committed. Chaos's archives are only read.

The build stops, writing nothing, when Chaos changes something it relies on: a general without a starting building, a
build button that points at an object that does not exist, or a damage type the page has no word for (add it to
`LABELS` in `tools/unit_lookup.py`).

**Rebuild after every Chaos update** and copy the new file to the phone again: an old page shows old numbers.

## Get it onto the phone (Android)

1. Copy `dist\unit-lookup.html` to the phone (USB cable, or any way you move files), for example into `Download`.
2. Open it from the Files app with **Chrome**.
3. Pick your general at the top. Then, in Chrome's menu, **Add to Home screen** (or add a bookmark if Chrome does not
   offer it for a file). The icon opens the page with your general already picked.
4. After each rebuild, copy the file again over the old one.

iPhone: opening a saved web page file is unreliable there, so the page would have to be hosted, for example on
Cloudflare Pages. Not done yet. A Cloudflare Pages site is public to anyone who finds the address unless Cloudflare
Access is put in front of it, and the page is made of the Chaos team's work, so keep it private.

## Using it

- **Me** (top): your general, picked once, shown with its own badge from the game's lobby (blue
  for the USA, orange for China, green for the GLA, with the general's symbol), redrawn sharp from the game's
  tiny original (see `docs/game-logos.md`). The phone's own list of generals
  shows text only, so it is grouped under USA, China and GLA. The page remembers it in two places: Chrome's saved data for the page
  (your last pick wins) and the page address (`#g=...`), which is why the home-screen icon opens with it when saved
  data is blocked. Once the page is open, the picker decides; changing it updates the address.
- **Search**: type part of a name; every word you type must match. It finds the unit's own name, its build button's
  name (when different) and the general that builds it (`laser` lists the Laser General's units). Buildings are
  included. Each row shows the unit's build-button picture, its name and up to two generals that build it, each with its
  badge (`China, Tank +3`). Rows alike in name and general get the build button's name and the cost (`Worker (Assault Worker)
  $2500`). Up to 50 rows show; type more letters when the list says so. The **×** in the search box clears it. Tap a
  row to open its card; **Back** (or the phone's back button) returns to the list with your search still typed.

### What a card shows

From top to bottom (the look is described in `DESIGN.md`). Each label has a small emoji in front of it (⚔️ Kill it with, ❤️ HP, 🎯 Weak spot, ...) so you can find it without reading.

| Part | What it is |
|---|---|
| Picture and name | The unit's build-button picture and the name the game shows on the unit itself, so what you see on an enemy. Under it, as pills: its side with the side's crest (`USA`) and its kind with a soldier, tank, jet or building icon (`Infantry`), both filled, and each building it comes from (outlined, factory icon: `Command Truck` and `Barracks` for a Ranger), then its cost. Below, more pills: `Build button` when the build bar names it differently (Chaos's "Angry Man" button builds the "Disgruntled Civilian"); `Needs`, what it needs first (`or` between alternatives, `+` between requirements: `Strategy Center + Particle Cannon` for the Executioner). |
| **Kill it with** (orange) | Your general's 5 units that hurt it fastest: damage per second against its armor, as built, each named as its build button says (what you look for on your build bar). The soldiers a vehicle comes with count, each with its own weapon. Ties: cheaper first. **Tap a row to open that unit's own card**; Back returns. |
| Hit and run | Up to 3 units that hit once and go: jets that fly home to reload and suicide units, ranked by damage per trip against its armor. |
| Your defenses | Your 3 best buildings against it, by damage per second. "No unit of yours can hit it. Your defenses can:" or "Nothing of yours can hit it." when that is so (for example no anti-air against a jet). |
| Number boxes | The same numbers as the Cameo Names build tooltip: HP, Speed, Power, Build time, then for each target it can hit (a green **Ground** or blue **Air** tag) its Range, Damage per shot (`×3` for a squad of three) and damage Per second. `Inside` names the soldiers it comes with. An Angry Mob shows **HP each** of its members (its holder object is never hit). |
| Weak spot / Shrugs off | Its armor: up to 3 damage types that do more than normal (over 100%, orange) and up to 3 that do half or less (red), out of the types some playable unit deals; at equal percents, the types more units deal come first. `Crush` counts only when something can run it over. "Normal armor" when none stand out. |
| Chaos says | Chaos's own `Strong vs.` / `Weak vs.` lines from the build tooltip, as written. |
| Fielded by | Every general that can build it, with its badge. |

### What it does not know

- **As built.** No upgrades, no veterancy, and only the armor a unit starts with (an armor upgrade is not counted).
- **The order is damage only.** Splash, stealth, range, speed, and whether your unit can reach the target are not in
  the order. A slow unit may top the list against a fast one it will never catch. Read the list as "what hurts it",
  then use your head.
- **Not in the lists:** General's Powers and the aircraft they call in, and units no general can build.
- **Angry Mob:** the mob's holder object cannot be hit itself (you shoot the mob members), so its card is ranked
  against the first mob member's armor.
- **Same name, different unit:** two generals' versions of a unit can share a name (three Raptors). The row shows
  which general builds each one.

## Remembering the general on the phone

The throwaway phone test (`dist\phone-test.html`) checked whether Chrome keeps the page's saved data when the page is
opened as a file. Result: _pending, fill in after the phone test_. If saved data is blocked, the general still comes
back through the address, so open the page from the home-screen icon or bookmark made after picking your general.

## Phone checklist

| # | Check | If it fails |
|---|---|---|
| 1 | The page opens in Chrome from the Files app with flight mode on | Note what Chrome shows |
| 2 | After closing Chrome and opening the page again, your general is still picked | Use the home-screen icon (step 3 above); tell Claude |
| 3 | Typing `crus` shows Crusader and Laser Crusader as you type | — |
| 4 | A card reads without zooming or scrolling sideways | Note the unit |
| 5 | The phone's back button goes from a card back to the list, search still typed | — |
| 6 | In a match: look up an enemy unit you just saw; the Kill it with list makes sense | Note the unit and what you expected |
| 7 | Pictures show on the list and the cards; numbers and colors read at a glance in your hand | Note what is hard to read |
| 8 | Tapping a Kill it with row opens that unit's card; Back returns to the first card | — |
| 9 | The generals' badges show on the general picker, the list rows, the kill bar and Fielded by, and the side badges on the side pills; the phone's list of generals is grouped under USA, China and GLA; the emoji before each label show as pictures, not boxes | Note which ones show as boxes |

## Results

- 2026-12-03: built `dist\unit-lookup.html` (681,277 bytes): 15 generals, 735 cards, 0 hidden build buttons. Checked
  in a 360 x 800 browser: search, cards, Back, the remembered general, a Raptor under the Salvage General, "No unit
  matches.", no sideways scrolling on any of the 735 cards, no page errors. 560 tests pass. Awaiting phone checks 1-6.
- 2026-12-03, new look (Recognition Card, picked on the design page): build-button pictures on rows and cards, the
  orange Kill it with block, numbers in boxes, colored Ground / Air tags and armor chips, Rajdhani for names and
  numbers (embedded, offline). `dist\unit-lookup.html` 1,843,555 bytes. Checked at 320, 360, 390 and 412 wide: no
  sideways scrolling on any of the 735 cards, every card has its picture, no page errors. Awaiting phone checks 1-8.
- 2026-12-04, pills and emoji: side and kind pills, one pill per building a unit comes from, Build button and Needs
  pills, flags on the general picker, the list rows and Fielded by, an emoji before each label. `dist\unit-lookup.html`
  1,854,372 bytes. Checked at 320 and 412 wide: no sideways scrolling on any of the 735 cards, all 15 generals fit the
  picker, no page errors. 574 tests pass. Awaiting phone checks 1-9.
- 2026-12-04, game badges: Windows showed the flag emoji as the letters `US` and `CN`. The page now uses Chaos's own
  lobby badges instead: each general's before its name, the side's on the side pill; the phone's list of generals is
  grouped by side. `dist\unit-lookup.html` 1,873,599 bytes. Checked at 320 wide: no sideways scrolling on any of
  the 735 cards, every card shows its side badge, no page errors. 578 tests pass.
- 2026-12-05, HD logos: the generals' badges redrawn sharp at 96x88 (the game has them only at 24x22) and the
  sides' 388 px crests on the side pills, made by `tools/game_logos.py` (also `build_game_logos.py`, see
  `docs/game-logos.md`). `dist\unit-lookup.html` 1,897,431 bytes. Checked at 320 wide on a 3x screen: badges and
  crests sharp, no sideways scrolling on any of the 735 cards, every card's badges load, no page errors. 709 tests
  pass.
- 2026-12-06, logos remade: the 12 symbol badges came out blobby, so Codex (GPT-6.2-Astra) redrew each symbol as
  a clean drawing (`tools/badge_symbols.py`) on the rebuilt tile; the base badges and crests are unchanged.
  `dist\unit-lookup.html` 1,899,011 bytes. 709 tests pass.
