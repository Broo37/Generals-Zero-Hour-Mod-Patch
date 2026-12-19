# Tidy dozer menus: Tao and plain China (design)

Date: 2026-12-19. Status: **approved by the user in chat, 2026-12-19** ("your pick bro" on the layouts below and on
plain China's Listening Post).

## Intent

The user: "can we rearrange the menu of dozer for building? i see the kwai is neat if we compare to tao for me its
not good ordered and mix with defenses". Then: "check for each faction each general bro also the plain faction".

Kwai's dozer has two pages: buildings on one, base defenses on the other, and a "Chinese Base Defenses" /
"Chinese Structures" button to flip. The survey of all 15 dozer/worker menus (Chaos v49, 2026-12-19) found that 13
already work that way. **Tao (`Nuke_`) and plain China** still use Chaos's older "Scroll down" list: page 1 holds 3
defenses, and page 2 repeats 6 of page 1's buttons. This change gives those two the Kwai split.

| Side | General | Menu today | Small oddity (left alone) |
|---|---|---|---|
| USA | plain USA, Air Force, Armor, Laser, Super Weapon | split | Air Support Center only on the defense page (Air Force, Laser, Super Weapon); Armor's Trump Tower on both pages; Laser's Battle Drone on both |
| China | Infantry, Artillery (Leang), Tank (Kwai) | split | Artillery's Repair Station on both pages |
| China | **plain China, Nuke (Tao)** | **scroll list** | this change |
| GLA | plain GLA, Toxin, Demolition, Stealth, Salvage | split | Salvage's Phosphorus Demo Trap on both pages |

## Goals, non-goals, anti-goals

- **Goals:** Tao's and plain China's menus get a buildings page and a base defenses page, in Kwai's spots where
  they have the same building. No repeated buttons, except plain China's Listening Post (the user's pick, below).
- **Non-goals:** the other 13 menus and their small oddities (Chaos's own choices; the user took my pick to leave
  them); Contra; costs, objects, strings or any new button.
- **Anti-goals:**
  - the computer player loses a defense it really builds;
  - the game does not start (a list naming a missing button, or one defined twice);
  - the Heavy Weapons Plant buttons break;
  - hotkey letters change.

## Constraints (verified 2026-12-19)

- **Slots 1-14 show; 15-18 never do.** Chaos's `Window\ControlBar.wnd` (`!Shw_wnd.gib`) has `ButtonCommand01`-`14`
  in 2 rows of 7, filled column by column: slot 1 top-left, slot 2 under it, slot 13 top-right, slot 14 under it.
  So odd slots are the top row and even slots the bottom row.
- **The computer's dozer only builds what its current list holds.** `BuildAssistant::isPossibleToMakeUnit` scans all
  18 slots of the object's current CommandSet. `AISkirmishPlayer` checks it through `canMakeUnit`, and
  `buildObjectNow` checks it again for any dozer-built object (TheSuperHackers/GeneralsGameCode). The computer never
  presses the page button, so page 1, slots 15-18 included, is all it can build. That's why Chaos fills 15-18 on
  page 1 (its "Needed for AI" slots).
- **The page flip.** Both dozers (`Nuke_ChinaVehicleDozer`, `ChinaVehicleDozer`) swap lists on
  `Upgrade_GLAWorkerFakeCommandSet` / `Upgrade_GLAWorkerRealCommandSet`. Those are the same two upgrades that Kwai's
  `Command_ChinaSwitchToBaseDefenses` / `Command_ChinaSwitchToStructures` grant. So Kwai's two buttons work on these
  dozers without any object change.
- **Hotkeys:** when two buttons on a page share a letter, `HotKeyManager::addHotKey` keeps the first one in slot
  order. The other one still works by clicking. Hidden slots have no window, so they have no hotkey.
- **Only one add-on may ship `Data\INI\CommandSet.ini`**, and the Heavy Weapons Plant add-on already does
  (`engine-facts.md` section 2). So the tidy lives in that add-on: with the plant add-on off, Chaos's order comes back.
- **What the computer builds.** Scanned 2026-12-19: Chaos's `SkirmishScripts.scb` per player script list,
  `AIData.ini`, and the build list of every `.map` in Chaos's and Zero Hour's archives and in the user's Maps.
  - **Tao:** Fallout Bunker, Speaker Tower, Gattling Cannon, Nuclear Research Plant and Nuclear Warfare Bunker
    (`GC_NukeGeneral` build list). **Gun Battery and Nuke Site: no use found anywhere.** Listening Post and Tank
    Bunker are not on page 1 today, so the computer already can't build them.
  - **Plain China:** Bunker, Speaker Tower, Gattling Cannon, Flame Tower and **Listening Post** (plain China's own
    skirmish script list). Gun Battery and Mine Dispenser appear in udr's GLA07 build lists, but they are not on
    page 1 today either, so nothing changes there.

## Approaches

- **A (chosen; the only one that works everywhere):** rewrite the four lists inside the plant add-on's
  CommandSet.ini copy, and reuse Kwai's two switch buttons.
- B: a separate add-on that ships CommandSet.ini. Rejected: the engine keeps only one copy, so either the plant's
  buttons or the tidy would silently lose.
- C: `map.ini` CommandSet overrides. Rejected: they only work on maps we copy, so skirmish and Chaos's challenge
  maps would keep the old menu.
- Inside A, Tao's own "Scroll down / up" buttons vs Kwai's switch buttons: **Kwai's**, so the button looks and reads
  like Kwai's (my call). The cost is the N clash on Tao's buildings page. Kwai's buildings page already has the
  same clash.

## The layout (approved)

Slot numbers; `-` = empty. On Tao's and plain China's page 1, slot 12 stays empty for their Heavy Weapons Plant
(see Integration).

**Tao, page 1 (`Nuke_ChinaDozerCommandSet`)**

| Slot | Button | Slot | Button |
|---|---|---|---|
| 1 | `Nuke_Command_ConstructChinaPowerPlant` | 2 | `Nuke_Command_ConstructChinaInternetCenter` |
| 3 | `Nuke_Command_ConstructChinaBarracks` | 4 | `Nuke_Command_ConstructChinaAirfield` |
| 5 | `Nuke_Command_ConstructChinaSupplyCenter` | 6 | `Nuke_Command_ConstructChinaPropagandaCenter` |
| 7 | `Nuke_Command_ConstructChinaWarFactory` | 8 | `Nuke_Command_ConstructChinaNuclearResearchPlant` |
| 9 | `Nuke_Command_ConstructChinaCommandCenter` | 10 | `Nuke_Command_ConstructChinaNuclearMissileLauncher` |
| 11 | `Nuke_Command_ConstructChinaNuclearWarBunker` | 12 | - (plant) |
| 13 | `Command_ChinaSwitchToBaseDefenses` | 14 | `Command_DisarmMinesAtPosition` |
| 15 | `Nuke_Command_ConstructChinaBunker` (hidden) | 16 | `Nuke_Command_ConstructChinaSpeakerTower` (hidden) |
| 17 | `Nuke_Command_ConstructChinaGattlingCannon` (hidden) | 18 | `Nuke_Command_ConstructChinaGunBattery` (hidden) |

**Tao, page 2 (`Nuke_ChinaDozerCommandSet_Down`)**

| Slot | Button | Slot | Button |
|---|---|---|---|
| 1 | `Nuke_Command_ConstructChinaBunker` | 2 | `Nuke_Command_ConstructChinaGattlingCannon` |
| 3 | `Nuke_Command_ConstructChinaSpeakerTower` | 4 | `Tank_Command_ConstructChinaBunker` |
| 5 | `Nuke_Command_ConstructChinaNukeSite` | 6 | `Command_ConstructChinaListeningPostTower` |
| 7 | `Nuke_Command_ConstructChinaGunBattery` | 8-12 | - |
| 13 | `Command_ChinaSwitchToStructures` | 14 | `Command_DisarmMinesAtPosition` |

**Plain China, page 1 (`ChinaDozerCommandSet`)**

| Slot | Button | Slot | Button |
|---|---|---|---|
| 1 | `Command_ConstructChinaPowerPlant` | 2 | `Command_ConstructChinaInternetCenter` |
| 3 | `Command_ConstructChinaBarracks` | 4 | `Command_ConstructChinaAirfield` |
| 5 | `Command_ConstructChinaSupplyCenter` | 6 | `Command_ConstructChinaPropagandaCenter` |
| 7 | `Command_ConstructChinaWarFactory` | 8 | - |
| 9 | `Command_ConstructChinaCommandCenter` | 10 | `Command_ConstructChinaNuclearMissileLauncher` |
| 11 | `Command_ConstructChinaListeningPostTower` | 12 | - (plant) |
| 13 | `Command_ChinaSwitchToBaseDefenses` | 14 | `Command_DisarmMinesAtPosition` |
| 15 | `Command_ConstructChinaBunker` (hidden) | 16 | `Command_ConstructChinaSpeakerTower` (hidden) |
| 17 | `Command_ConstructChinaGattlingCannon` (hidden) | 18 | `Command_ConstructChinaFlameTowerScriptedOnly` (hidden, Chaos's own) |

**Plain China, page 2 (`ChinaDozerCommandSet_Down`)**

| Slot | Button | Slot | Button |
|---|---|---|---|
| 1 | `Command_ConstructChinaBunker` | 2 | `Command_ConstructChinaGattlingCannon` |
| 3 | `Command_ConstructChinaSpeakerTower` | 4 | `Tank_Command_ConstructChinaBunker` |
| 5 | `Command_ConstructChinaFlameTower` | 6 | `Command_ConstructChinaListeningPostTower` |
| 7 | `Command_ConstructChinaGunBattery` | 8 | `Command_ConstructChinaMineDispenser` |
| 9-12 | - | | |
| 13 | `Command_ChinaSwitchToStructures` | 14 | `Command_DisarmMinesAtPosition` |

Where the layout comes from:
- Page 1 uses Kwai's slots for every building the two share (1-7, 9, 10). Tao's tech buildings take Kwai's Industrial
  Plant slot (8) and Radar Jammer slot (11).
- Page 2 uses Kwai's Gattling (2), Speaker Tower (3), Tank Bunker (4) and Gun Battery (7) slots, and the Bunker (1)
  and Listening Post (6) slots of Infantry and Artillery.
- **Plain China's Listening Post** is on both pages (the user's pick, option 1 of 2). Plain China's computer builds
  5 defenses, but only 4 hidden slots are free. Slot 11 is where Kwai keeps his Radar Jammer. Option 2 (defense page
  only) would have stopped computer China from building Listening Posts, which spot stealth units.

### What the computer can build, before and after

| | Before (page 1) | After (page 1) |
|---|---|---|
| Tao | every building + Fallout Bunker, Speaker Tower, Gattling, Gun Battery, Nuke Site | the same **minus Nuke Site** (no use found anywhere) |
| plain China | every building + Bunker, Speaker Tower, Gattling, Flame Tower, Listening Post | **the same** |

### Hotkeys (letters unchanged; first in slot order wins)

| Page | Shared letter | Key goes to | The other one (by click) |
|---|---|---|---|
| Tao 1 | N | Nuclear Research Pla&nt | Chinese Base Defe&nses (same as Kwai's page 1) |
| Tao 2 | K / T / L | Fallout Bun&ker / Speaker &Tower / &Listening Post | Tank Bunker / Nuke Site / Clear Mines |
| plain China 1 | L | &Listening Post | C&lear Mines |
| plain China 2 | K / N / L | Bun&ker / Mi&ne Dispenser / &Listening Post | Tank Bunker / Chinese Structures / Clear Mines |

Before the change, Tao's page 2 sent K to the Nuclear Warfare Bunker (it now sits on page 1 with its own K). Plain
China's page 2 had no N clash, because the old scroll button used O.

## Integration with the every-general plants (branch `hwp-every-general`, another chat, not merged)

That branch puts Tao's plant on `Nuke_ChinaDozerCommandSet_Down` slot 11 (in place of the repeated Command Center),
and plain China's on `ChinaDozerCommandSet_Down` slot 12. With the tidy:
- the tidy runs on Chaos's CommandSet.ini text **before** the plants' buttons go in;
- Tao's plant row becomes `Nuke_ChinaDozerCommandSet` 12 (no `replaces`);
- plain China's becomes `ChinaDozerCommandSet` 12;
- both then sit in Kwai's spot, and the letter V is free on both pages.

My call on the order: that branch merges first, then this branch merges main and moves the two rows. If this branch
lands first, the other branch's own checks stop its build loudly (`PlantMismatch`: page 2 slot 11 no longer holds
Command Center), so the rows can't silently land on the wrong page.

## Build checks (the build stops with a `...Mismatch` otherwise)

- Each of the four lists is in Chaos's CommandSet.ini once and holds exactly Chaos v49's buttons, slot by slot (the
  "before" lists are written in the code).
- After: the same buttons as before, in the new slots. The only swap is the scroll buttons → Kwai's switch buttons.
  - Every button the player can press is in slots 1-14.
  - Slots 15-18 are used only on page 1, and only for buttons that are also on page 2.
- Kwai's two switch buttons still grant `Upgrade_GLAWorkerFakeCommandSet` / `Upgrade_GLAWorkerRealCommandSet`, and
  both dozers still swap lists on those upgrades.
- The computer's reach (page 1's buildable objects) after = before, minus `Nuke_ChinaNukeSite` for Tao.

## Left to the builder

- Code: a new `tools/dozer_tidy.py` (the two layouts as tables), applied in
  `heavy_weapons_plant.command_set_ini` before the plant's own edits.
- Keep each block's own line endings.
- Tests against the real installed Chaos.
- Rebuild the plant add-on and, if their tests show a change, the Cameo Names looks (they read the plant's lists).
- Install for GenLauncher and Vanguard.
- Docs: a section in `docs/heavy-weapons-plant-install.md` with in-game checks, plus a README line.

## In-game check (the user)

- **Skirmish as Tao, then as plain China**, with the plant add-on on:
  - page 1 shows only buildings, page 2 only defenses;
  - the flip button works both ways;
  - every building can be placed.
- **A skirmish against computer Tao and computer plain China:** they still put up their bunkers, gattlings and
  speaker towers (and plain China its Listening Post).
