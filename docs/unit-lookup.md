# Unit Lookup page

One offline web page for the phone, made from your installed Shockwave Chaos v49. Type part of a unit's or
building's name and see its numbers, who builds it, its armor, Chaos's own Strong/Weak lines and **which of your
units hurt it most**. Since 2026-12-09 every card also has a **📖 Full details** part (the Unit Wiki: every range,
weapon, armor value, production and body number), a **📏 Ranges explained** screen and a **📚 Browse** list of a
general's units; the build also writes an **Excel sheet** of every unit. It is a single file with no internet use, so it works with the phone in flight mode. Not a
GenLauncher add-on: nothing changes in the game.

Design: `docs/superpowers/specs/2026-12-03-unit-lookup-page-design.md`, Unit Wiki:
`docs/superpowers/specs/2026-12-09-unit-wiki-design.md`. Code: `tools/unit_lookup.py`, `tools/unit_wiki.py`,
`tools/unit_lookup_page.html`, `build_unit_lookup.py`; tests: `tests/test_unit_lookup.py`, `tests/test_unit_wiki.py`.

## Build

```powershell
cd D:\PROJECTFILE\Project_AI\cnc-generals
python -I -m unittest discover -s tests -t . -p test_unit_lookup.py
python -I -m unittest discover -s tests -t . -p test_unit_wiki.py
python -I build_unit_lookup.py
```

It writes `dist\unit-lookup.html` (about 2.9 MB, mostly the game's build, upgrade and ability button pictures) and `dist\unit-wiki.xlsx`
(the Excel sheet) and prints what it found, for example `15 generals, 735 cards (0 hidden build buttons skipped)` and
`735 rows`. Both files are full of Chaos's names and numbers, so it is never
committed. Chaos's archives are only read.

The build stops, writing nothing, when Chaos changes something it relies on: a general without a starting building, a
build button that points at an object that does not exist, or a damage type the page has no word for (add it to
`LABELS` in `tools/unit_lookup.py`, or for a weapon that does no harm to `NO_HARM_LABELS` in `tools/unit_wiki.py`;
the wiki stops with `WikiMismatch`), an aura kind with no word (`KIND_WORDS` in `tools/unit_wiki.py`), a build
variation that does not exist, an AIData.ini without `GuardOuterModifierHuman`, a weapon set or point defense that
names a weapon the INI does not have (not `NONE`), a range field (`VisionRange`, `ShroudClearingRange`, `AttackRange`,
`PrimaryDamageRadius`...) that is there but starts with no number (read as the game reads it, `sscanf "%f"`: Chaos's
`AttackRange = 175.0.` is 175), or an `AutoAcquireEnemiesWhenIdle` word the game does not know. An absent field takes
the game's default.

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
- **📚 Browse** (top right): every unit and building of a general, grouped Infantry, Vehicles, Aircraft, Buildings
  (and Other), by name. It starts on your general; the picker on the screen shows another. Tap a row to open its card;
  Back returns to the list where you left it.
- **📏 Ranges explained** (top right, and the link in every card's Ranges part): what each range does in a match, in
  plain words, with the INI field it comes from, and real examples picked at build time (longest weapon range, sees
  farthest, reveals farthest; each row opens its card).
- **Back never leaves the page**: it goes back over the page's own steps only. Opened from a home-screen icon straight
  onto a card, Back goes up one level instead (Full details closes, then the card goes to the list).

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
| 📖 Full details | Closed at first. Tap to open the Unit Wiki part below (Back or the phone's back button closes it before leaving the card); see the next table. |

### Full details (the Unit Wiki)

Every number is read from the INI field the game reads, for the unit as built, with parents (`ObjectReskin`) followed
as the Cameo Names reader does. A build stub the factory turns into one of several objects at random (the Black Market
Tank: one of 43 tanks) shows only what all of them share and says so; its weapons, armor and body are left out when
they differ. A unit that starts with one of several riders at random (the Fundamentalist: its `InitialPayload` is a
random build stub of three riders, each with its own weapon set) shows every weapon it may get, each marked "random 1
of 3". Links (outlined pills with `›`) open that
unit's or building's own card; Back returns.

| Part | What it is |
|---|---|
| 📏 Ranges | Its longest weapon range (weapons that fire on their own), **Sight** (`VisionRange`), **Reveals** (`ShroudClearingRange`; none given = its sight, Object.cpp), **Detects stealth** (the detector's `DetectionRange`, else its sight; "later" when an upgrade turns it on), **Shown to all** (`ShroudRevealToAllRange`). Auras: a heal aura (`AutoHealBehavior` with a `Radius`: who it heals from its `KindOf` / `ForbiddenKindOf`, HP a second counted in whole logic frames), propaganda (`PropagandaTowerBehavior`: friendly units, not buildings), point defense (`PointDefenseLaserUpdate`: its weapon's range and what it shoots at, `PrimaryTargetTypes`: missiles, or aircraft for the Gazer); the same aura twice shows once with ×2. Then **range notes**, plain lines made from the numbers: "Shoots farther than it reveals (500 vs 200): to target an enemy unit past 200, another unit or a scan must reveal it. You can still order it to fire at a spot on the ground out to 500.", "On its own it picks targets out to about N (sight × 2.2)…" when that is short of its range, or for a unit whose AI has no `Yes` in `AutoAcquireEnemiesWhenIdle` (the Tomahawk: `No NotWhileAttacking`) "Doesn't attack on its own, even when an enemy is in range: it waits for your orders.", "While stealthed it doesn't attack on its own." (no `Stealthed` there), "Can't hit anything closer than 100…" only when every weapon has a minimum range, else per weapon ("Its Tertiary weapon can't hit closer than 20: air units that close are safe from it." on the Trump Tower, whose gun still hits ground units that close), "Reveals farther than it shoots…", "Detects stealth units within 200." The sight and reveal notes count only the unit's own guns (a turret or crew looks with its own sight). |
| ⚔️ Weapons | Each weapon of the set it is built with, then its built-in turret's (row named "Turret ·", the Avenger's anti-air, the E-100's flak platform) and its crew's, the units a `SpawnBehavior` keeps replacing (row named "Stinger Soldier ×3 ·", an Angry Mob's members; harmful guns only). Dummy weapons that do nothing (a harmful type under 0.01 damage carrying no shot or OCL, like `DummyWeapon` and the E-100's 0-damage aim gun) and hold-fire button dummies that can aim at nothing (every `Anti…` field No) are left out. Per row: slot, Ground / Air tags, range ("anywhere" for a call-in), damage per shot, per second, damage type, minimum range and splash (`PrimaryDamageRadius`) when above 0, plus **Outer splash** ("25: 50 dmg") when `SecondaryDamageRadius` is wider: the hit reaches that far and targets outside the primary radius take `SecondaryDamage` (Weapon.cpp); "on order only" for a weapon it never picks itself (the Patriot's assist missile). Damage stays empty where the card's quick numbers use another source (stand-in weapons of damage 1, suicide blasts). |
| 🛡️ Armor | Every damage type some playable unit deals, with its percent: above 100% orange, 50% or less red, the 100% ones on one line. |
| 🏭 Production | Cost, build time, power, **Built at**, **Needs**, **Builds** (what its own build buttons make), **Upgrades** it researches (name and cost; Chaos's free taunt and build-list scroll buttons are left out), **Abilities** (its other named buttons, without Stop, Guard, Attack Move, Sell, Evacuate, Rally Point). Each building, unit, upgrade and ability shows its button's mini picture (the button's `ButtonImage`; none when it has none or Chaos has no `MappedImage` of that name). |
| 🚚 Body | Speed, crusher level and crushable level (it runs over an enemy whose crushable level is below its crusher level), whether anything on the field can run it over, stealth, seats / garrison / max at once. |

What the sight number means, checked in the released game source: a human player's idle unit attacks an enemy you
can see (not in fog) only within its sight × `GuardOuterModifierHuman` (AIData.ini, 2.2) and within its weapon range
(`AIUpdate::getNextMoodTarget`, `AI::getAdjustedVisionRangeForObject`); inside a building or transport it looks as far
as its longest weapon plus the building's radius. Only when its AI module's `AutoAcquireEnemiesWhenIdle` has `Yes`
(read like `INI::parseBitString32`: `NONE`, plain words, `+`/`-`; the default is none): without it an idle unit never
picks a target (about 100 armed Chaos units, much of the artillery), and without `Stealthed` it doesn't while
stealthed. Reveal limits which enemy *units* you can target (you click what you see); a weapon that hits ground units
can still be ordered to fire at a spot on the ground beyond its own reveal (a position is a ground target,
`CommandXlat.cpp` `canAnyForceAttack`, `WeaponSet.cpp`). The factor is read as the game reads it: `Data\INI\Default\AIData.ini`
then `Data\INI\AIData.ini`, each from the first archive that has it (Chaos keeps its Default AIData.ini in
`!Shw_scripts.gib`; GuardOuterModifierHuman is 2.2 there too). Not on the page: a guarding unit of yours uses
GuardInnerModifierHuman (1.8) around the guarded spot, and enemy AI units look out to sight × GuardOuterModifierAI (2.6
in Chaos) times their mood (alert 1.2, aggressive 1.5) and may chase what they find. Not verified: what the Enthusiastic bonus of
propaganda does (it is set in Chaos's GameData.ini); the page says so.

### The Excel sheet

`dist\unit-wiki.xlsx`, one row per card (735), the header row and name column frozen, filters on. Columns: name,
build button, side, generals, kind, cost, build time (s), power, HP, speed, sight, reveals, detects stealth, then for
the Primary, Secondary and Tertiary weapon its range (-1 = anywhere), min range, damage, per second, type,
ground/air, splash and outer splash ("25: 50 dmg") (its own guns; for a random rider unit only what its picks share),
**Other weapons** (its turret's and crew's guns and each random pick as text, "Turret Primary: Air, range 370,
damage 13, 75/s, Gattling, splash 1"), then one `Armor <type> %` column per damage type (empty for a random build stub whose
variations wear different armor). Sort or filter it, for example "Primary range > 225" for
every unit that outranges the Patriot's ground missile. Like the page it holds Chaos's numbers, so it stays in
`dist\`.

### What it does not know

- **As built.** No upgrades, no veterancy, no General's Powers, and only the armor a unit starts with (an armor
  upgrade is not counted). Full details and the Excel sheet follow the same rule.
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
| 10 | 📖 Full details opens below Fielded by and the phone's back button closes it before leaving the card | — |
| 11 | A link in Full details (Built at, Needs, Builds) opens that card; Back returns with Full details still open | — |
| 12 | 📚 Browse lists your general's units by kind; picking another general there works; Back returns | — |
| 13 | 📏 Ranges explained reads well; its example rows open their cards | — |
| 14 | `dist\unit-wiki.xlsx` opens in Excel (or the phone's sheet app) with filters on the header | — |
| 15 | Each building and unit name on a card (the factory pills under the name, Needs, and in Full details Built at, Needs, Builds) and each upgrade and ability in Full details starts with a small game picture; the War Factory on a Laser General card shows the Laser General's War Factory picture | Note the card |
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
- 2026-12-09, Unit Wiki: 📖 Full details on every card (ranges with sight, reveal, stealth detection and auras,
  range notes, every weapon, the full armor table, production with links, body), 📏 Ranges explained, 📚 Browse,
  and `dist\unit-wiki.xlsx` (735 rows). `dist\unit-lookup.html` 2,228,118 bytes. Checked in headless Chromium at 320
  and 360 wide (3x): search, card, Full details open/close by its button, by Back and by the phone's back button, a
  wiki link and Back, Browse (two generals, a row and Back), Ranges explained; no sideways scrolling on any of the 735
  cards with Full details open; no page errors. 934 tests pass. Awaiting phone checks 10-14.
- 2026-12-09, Unit Wiki audit: turret and crew guns listed (Avenger anti-air, E-100 flak, Stinger Sites, Angry Mob
  members), dummy weapons left out (the E-100 showed Range 250 from a 0-damage aim gun), the Black Market Tank no
  longer shows the Crusader's numbers, a mob's body is its members', heal auras name who they heal in HP a second
  (33 ms delays showed "every 0.0s"), point defense names its targets (the Gazer shoots aircraft), the AIData factor
  is read from Chaos's own archive, a missing ShroudClearingRange reveals as far as the sight. Sheet: "Other
  weapons" column. Rechecked in headless Chromium at 320 and 360 (3x).
