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

It writes `dist\unit-lookup.html` (about 0.7 MB) and prints what it found, for example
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

- **Me** (top): your general, picked once. The page remembers it in two places: Chrome's saved data for the page
  (your last pick wins) and the page address (`#g=...`), which is why the home-screen icon opens with it when saved
  data is blocked. Once the page is open, the picker decides; changing it updates the address.
- **Search**: type part of a name; every word you type must match. It finds the unit's own name, its build button's
  name (when different) and the general that builds it (`laser` lists the Laser General's units). Buildings are
  included. Rows alike in name and general get the build button's name and the cost (`Worker (Assault Worker)
  $2500`). Tap a row to open its card; **‹ Back** (or the phone's back button) returns to the list with your search
  still typed.

### What a card shows

| Part | What it is |
|---|---|
| Name | The name the game shows on the unit itself, so what you see on an enemy. `Build button:` follows when the build bar names it differently (Chaos's "Angry Man" button builds the "Disgruntled Civilian"). |
| Who builds it | Each general that can build it, and from which building (`Salvage · Barracks`). |
| `$1200 · needs Air Field` | Cost and what it needs first (`or` between alternatives, `+` between requirements). |
| Numbers box | The same lines as the Cameo Names build tooltip: HP, Speed, Power, Build time, then Range and Damage per shot [per second] for each target it can hit. |
| **Your best** | Your general's 5 units that hurt it fastest: damage per second against its armor, as built, each named as its build button says (what you look for on your build bar). The soldiers a vehicle comes with count, each with its own weapon. Ties: cheaper first. "Nothing of yours can hit it." when none can (for example no anti-air against a jet). |
| **Hit and run** | Up to 3 units that hit once and go: jets that fly home to reload and suicide units, ranked by damage per trip against its armor. |
| **Your defenses** | Your 3 best buildings against it, by damage per second. |
| Takes extra / Shrugs off | Its armor: up to 3 damage types that do more than normal (over 100%) and up to 3 that do half or less, out of the types some playable unit deals; at equal percents, the types more units deal come first. `Crush` counts only when something can run it over. "Normal armor" when none stand out. |
| Chaos says | Chaos's own `Strong vs.` / `Weak vs.` lines from the build tooltip, as written. |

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
| 6 | In a match: look up an enemy unit you just saw; the Your best list makes sense | Note the unit and what you expected |

## Results

- 2026-12-03: built `dist\unit-lookup.html` (681,277 bytes): 15 generals, 735 cards, 0 hidden build buttons. Checked
  in a 360 x 800 browser: search, cards, Back, the remembered general, a Raptor under the Salvage General, "No unit
  matches.", no sideways scrolling on any of the 735 cards, no page errors. 560 tests pass. Awaiting phone checks 1-6.
