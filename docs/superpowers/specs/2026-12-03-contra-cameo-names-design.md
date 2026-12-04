# Contra Cameo Names (design)

## Intent

The user plays Shockwave Chaos with Cameo Names (Classic look) every match: named button pictures, kind icons, the
can-hit badge and numbers in the tooltips. On 2026-12-03 they said they're also interested in **Contra** and asked for
the same thing there: "lets make cameo names and use contra hd cameos". Contra X is already installed in GenLauncher
(`GLM\Contra\10.0.2 Beta 2 Patch 1`, with the add-ons HD Cameos, Control Bar Pro, Funny General Portraits and New
Music in `GLM\Contra\Addons`).

"Use Contra HD cameos" means drawing our names on the pictures Contra's **HD Cameos** add-on uses. That add-on ships
no art: its 6 MappedImage INIs point the buttons at 120 x 96 pictures that are already in Contra's texture sheets.
120 x 96 is exactly the cell Cameo Names draws (`CELL`), so the names land on sharp pictures with no upscaling (Chaos's
are 60 x 48, doubled).

## Goals

- The three looks of Chaos Cameo Names as three Contra add-ons (turn on only one): Modern, **Classic** (the user's),
  Tactical.
- Every Chaos Cameo Names feature, on Contra's data:
  - the name and kind icon on every button picture;
  - the can-hit badge;
  - names on the unit panel portrait, upgrade pictures, build queue and passengers (the redraws);
  - the tooltip numbers: top line `HP · Speed · Power · Build`, one `Ground:` / `Air:` line each, and `Inside:`;
  - `Cooldown` on power buttons and the promotion screen, `Research` on upgrades;
  - the `+ STRONG vs.` / `- WEAK vs.` marks;
  - the weapon-button lines, if that round (`2026-12-03-tooltip-weapon-buttons-design.md`) is on main when this is
    built.
- Pictures come from HD Cameos' definitions (on top of Contra's own).
- **Contra's own number lines are corrected, not repeated** (the user's pick, 2026-12-03, "Correct Contra's line"):
  - Where Contra's text already says `Countdown Timer: m:ss` or `Power Required: N`, the number in that line becomes
    the real one from Contra's INI, and that button gets no second Cooldown line and no Power field in our top line.
  - Our Cooldown or Power only goes where Contra's text says nothing.
  - Example: A-10 Strike's text says `Countdown Timer: 5:45`, but its power `SuperweaponA10ThunderboltMissileStrike`
    has `ReloadTime 300000`, so the line becomes `Countdown Timer: 5:00`.

## Non-goals

- Contra versions of the other add-ons (Zoom Out, Avenger Reach, a stand-alone Tooltip Marks, Private Tweaks). They
  come later, if asked.
- A build for Contra's Leikeze hotkeys. GenLauncher has the Original English hotkeys on (no Leikeze patch selected),
  so the Original file is the one we build for.
- Online play. Like the Chaos version it changes game files (`CommandButton.ini`), so everyone in a match would need
  it.

## Anti-goals

- Any change to the Chaos add-ons. Chaos's tests must still pass, and the three Chaos looks must rebuild
  byte-identical to `dist\` (same hashes).
- Stepping on the weapon-buttons round, which session `chaos-cameo-mod` is building uncommitted in `tools/cameo_names.py`
  right now.
- A wrong number shown as if it were right. Where the INI can't confirm Contra's number, Contra's line stays exactly as
  written. Known cases: 8 `Power Required` lines the INI can't confirm (builder check, 2026-12-03). 6 are SupW "core"
  vehicles whose number belongs to the building they unpack into; 2 are defense-node upgrades. (An earlier count of
  "27 superweapons" came from wrongly reading challenge-map `map.ini` files; see Reader.)
- Changing Contra's wording. The Chaos text policy applies: keep Contra's spelling and style, change only the numbers
  above and add the marks.
- Needing HD Cameos turned on. Our named pictures are our own, so the add-on works with HD Cameos on or off. With it
  off, unnamed pictures stay low-res; that's fine.

## What was found (constraints)

- **Archives.** Contra's mod folder holds `!!ContraXBeta2_Patch1.gib`, `!ContraXBeta2_GameData.gib`,
  `!ContraXBeta2_INI.gib`, `!ContraXBeta2_HotkeysOriginal_English.gib`, `...Textures.gib`, `...W3D.gib`,
  `...Window.gib`, `...Maps.gib` and others. HD Cameos is `Addons\HD Cameos\10.0.2 Beta 2 Patch 1\!!ContraXBeta2_CameosHD.gib`.
- **Which copy the game keeps.** When two archives hold the same path, the game keeps the first archive's copy by
  name. That's why the Chaos add-on is called `!!...`: it sorts before `!Shw_ini.gib`. So for Contra the order is:
  - HD Cameos, then `Patch1`, `GameData`, `INI`, and Zero Hour's `INIZH.big` last.
  - `Patch1` replaces `CommandButton.ini`, `CommandSet.ini`, `Weapon.ini`, `Science.ini`, `SpecialPower.ini` and two
    MappedImage files.
- **`Data\INI\Default\*.ini`.** Contra ships these (CommandButton, Science, SpecialPower, Upgrade, PlayerTemplate,
  GameData, ...).
  - The engine reads `Default\X.ini` before `X.ini`, so the main file wins.
  - The Chaos reader parses all INI paths sorted by name, which would put `default\...` after `commandbutton.ini`.
    The Contra reader must read `Default` first. Confirm the order against TheSuperHackers' GeneralsGameCode for each
    kind it reads.
- **Game text.** It's `Data\Generals.str` in `!ContraXBeta2_HotkeysOriginal_English.gib`, the only copy in the mod
  folder; Patch1 has none. 5,821 labels.
- **Text after values.** Some Contra values have trailing text without a comment mark, e.g.
  `ReloadTime = 180000 (3:00 min)`. Read the first token, like the engine does.
- **Challenge-map settings.** `!!ContraXBeta2_Patch1.gib` also holds `Maps\GC_*\map.ini` (GC_AmericaBoss,
  GC_ChemGeneral, GC_ChinaBoss, GC_LaserGeneral, GC_NukeGeneral). The game reads those only on that map.
  - Read as global INI, they turn 62 objects (e.g. `Boss_ChinaNuclearMissileLauncher`) and `Nuke_ChinaDozerCommandSet`
    into one-line stubs.
  - **The reader takes only `Data\INI\...` files.**
- **Size.** 1,923 buttons; 1,561 sit in a command set that something uses (counted with `Data\INI` only). By command
  (counted before the map.ini fix, so the build rows are a little low, e.g. `DOZER_CONSTRUCT` is really 267):

  | Command | Buttons |
  |---|---|
  | `UNIT_BUILD` | 506 |
  | `DOZER_CONSTRUCT` | 252 |
  | `PURCHASE_SCIENCE` | 184 |
  | `SPECIAL_POWER` | 121 |
  | `PLAYER_UPGRADE` | 117 |
  | `SPECIAL_POWER_FROM_SHORTCUT` | 109 |
  | `OBJECT_UPGRADE` | 55 |
  | `SELECT_ALL_UNITS_OF_TYPE` | 53 (Contra-only) |
  | `FIRE_WEAPON` | 51 |
  | `SWITCH_WEAPON` | 48 |

- **What Contra's text already says:**
  - Strong/Weak lines: 459 / 345, same wording as Chaos (`Strong vs. infantry`), plus some like
    `Strong vs. Everything`.
  - `Can not fire at aircraft`: 37 units.
  - `Power Required: N`: 142 build buttons. 126 match `-EnergyProduction` once `BuildVariations` is followed; 8 are
    wrong; 8 can't be confirmed (see Anti-goals). The wrong ones:

    | Building | Contra says | INI |
    |---|---|---|
    | Boss America Particle Cannon (+2 GC stand-ins) | 8 | 4 |
    | Boss China Nuke silo (+2 GC stand-ins) | 15 | 10 |
    | Boss Nuclear Storm | 100 | 30 |
    | SupW Lightning AIDE | 2 | 1 |

  - `Power Supplied: N`: power plants.
  - `Countdown Timer: m:ss`: 173 power buttons. 159 are right and 14 are out of date, e.g.:

    | Power | Contra says | INI |
    |---|---|---|
    | A-10 Strike | 5:45 | 5:00 |
    | Frenzy | 4:30 | 4:00 |
    | Sneak Attack | 3:00 | 4:00 |
    | Cluster Bomb | 7:00 | 5:00 |
    | Strategic Bombing | 6:00 | 5:00 |
    | Para drops | 4:00 | 4:30 |

  - The builder check found that the countdowns on superweapon build buttons and fire-weapon buttons all match.
  - Upgrade effects in %: 56.
- **What Contra's text never says:**
  - HP, Speed, Range, Damage, Build time.
  - Research time (3 of 172 upgrade texts).
  - Any countdown on the promotion screen (0 of 228 science texts).
- **HD Cameos:**
  - It redefines 623 pictures in `TextureSize_512\S?UserInterface512.INI` and friends.
  - Our redraws go to `MappedImages\HandCreated\zz_CCN_Redraw.ini`. HandCreated is read last and `zz` sorts last
    (`2026-11-28-cameo-names-panel-design.md`), so our redraws win over HD Cameos and over Control Bar Pro's
    HandCreated files.
- **Our archive's name.** It must sort before `!!ContraXBeta2_Patch1.gib`, so that our `CommandButton.ini` is the copy
  the game keeps: `!!ContraCameoNames.gib` (`C` before `X`). Verify this in game the same way it was done for Chaos.
- **Tooltip Marks.** `tooltip_marks` raises on Strong/Weak wording it doesn't cover. Contra's variants need covering,
  or the raise is right and a mark rule gets added.
- **Install.** Like Chaos:
  - the `.gib` goes to `GLM\Contra\Addons\<name>\1\`;
  - plus two `GenLauncherCfg.yaml` entries copied from a Chaos add-on, with `DependenceName: Contra` and both `Name:`
    lines changed;
  - back up the yaml first.
- **Beta.** Contra is a beta and gets patches. As with Chaos, builds and tests stop when Contra changes something
  they rely on.

## Approaches

- **A. Picked (the user: "go your pick").** A Contra reader with the same six things the `Chaos` reader gives Cameo
  Names: `ini`, `strings`, `kind()`, `picture()`, `generals_str()`, `command_button_ini()`. It is passed to the same
  `build_files`.
  - Chaos-only special cases are switched off or made data-driven for Contra.
  - One drawing and tooltip code serves both mods, so later Cameo Names rounds reach Contra with a rebuild.
  - Built on its own branch in a git worktree, merged after the weapon-buttons round lands. The edits inside
    `tools/cameo_names.py` are kept small, so the rebase stays easy.
- **B. A copy of Cameo Names for Contra.** No clash with the session working now, but two copies drift, and every
  later improvement gets copied by hand.
- **C. Make Cameo Names mod-neutral everywhere** (rename Chaos to Mod, mod profiles, restructure). Cleanest in the
  long run, but it touches about 250 Chaos mentions and 2,700 lines of tests, clashes with the work in progress, and
  shows nothing new in game.

## The design

### Reader

- `Contra(contra_dir, hd_cameos_gib, game_dir)`, with the six members above.
- **INI:** every `Data\INI\...` `.ini` path from HD Cameos, Patch1, GameData, INI and `INIZH.big`; first archive
  wins per path. Not `Maps\GC_*\map.ini`, which is challenge-map only, and not `Data\English\*.ini`.
  Parse order is `Default\` files first, then the rest by name (later wins, like `parse_ini` today).
- **Strings:** `Data\Generals.str` from `!ContraXBeta2_HotkeysOriginal_English.gib`. `generals_str()` returns the same
  raw text (the source of the marks).
- **`command_button_ini()`:** the `Data\INI\CommandButton.ini` the game keeps (Patch1's). Our add-on carries an edited
  copy of it, exactly like Chaos.
- **Pictures:** looked up in Contra's archives first, then Zero Hour's, then Generals', as for Chaos.
- **Values with trailing text** (`180000 (3:00 min)`) are read by their first token wherever Cameo Names turns a value
  into a number. If that changes Chaos's results, it must not; the Chaos hashes check this.

### Contra's own lines

Each button's tooltip is already its own `CCN_TIP:<button>` copy of the text plus our lines, so a correction never
leaks into another button.

- **`Countdown Timer: m:ss`** on a power button:
  - When the button's power has a `ReloadTime` above 0, write that time in Contra's `m:ss` format (`0:30`, `5:00`,
    `10:00`) and add no Cooldown line.
  - When there's no usable `ReloadTime`, leave the line as is.
- **`Power Required: N` / `Power Supplied: N`** on a build button:
  - When the object's `EnergyProduction` is known and not 0 (following `BuildVariations`, the same way the top line
    does), write its size (`Power Required` for use, `Power Supplied` for production) and leave Power out of our top
    line.
  - Otherwise leave Contra's line alone and leave Power out of the top line.
- **Everything else** (Strong/Weak, effects in %, `Can not fire at aircraft`) stays as Contra wrote it. The marks are
  added as for Chaos.
- **Promotion screen:** it has no Contra countdowns, so Cooldown is added as for Chaos, where all generals sharing a
  science text agree.

### Contra's select-all buttons (the user's pick, 2026-12-03: "Like build buttons")

- Contra's side strip has 53 `SELECT_ALL_UNITS_OF_TYPE` buttons, e.g. `AirF_SelectAurorasFromShortcut`, which selects
  all Aurora Bombers. They are new to Cameo Names.
- **"Select all <unit>" buttons (about 38).** They are treated like that unit's build button:
  - the unit's kind icon and can-hit badge on the picture (the same cell as the build button when picture, name, icon
    and badge match);
  - their own `CCN_TIP:<button>` tooltip, with the numbers, the marks and the corrected Contra lines.
  - Without that, they would keep Contra's uncorrected shared text while the build button gets the corrected copy.
- **The 15 `*_SelectSpecialPowersFromShortcut` buttons** (Contra's tilde Special Powers menu) select a hidden
  `*SpecialPowersHolderObject`. They get only their name, with no icon, badge or numbers, because the holder's
  numbers mean nothing to a player. Their label is `Special Powers &``, which `_clean` makes "Special Powers"; check
  how the stray backtick shows.
- **Telling the two apart** (my call): a select-all button counts as a unit when its `Object` is also built by a build
  button in use. Otherwise it is name-only. The holder objects have no build button.
  - Final review (2026-12-03): GLA's Alshain is a starting unit (`StartingUnit2`) with no build button, so it also
    counts when a PlayerTemplate starts with it and it can be selected (KindOf `SELECTABLE`, not `NO_SELECT`). The
    holders start too, but are `NO_SELECT`, so they stay name-only.

### Add-ons and build

| Look | Archive | GenLauncher add-on |
|---|---|---|
| Modern | `dist\!!ContraCameoNames.gib` | Contra Cameo Names |
| Classic | `dist\!!ContraCameoNamesClassic.gib` | Contra Cameo Names Classic |
| Tactical | `dist\!!ContraCameoNamesTactical.gib` | Contra Cameo Names Tactical |

- `build_contra_cameo_names.py [--style modern|classic|tactical] [--out] [--contra <Contra folder>] [--hd <HD Cameos gib>] [--game <ZH folder>]`,
  with the same summary print as `build_cameo_names.py`, plus the number of corrected Contra lines.
- Generated INI title comments say "Contra Cameo Names".
- README: a Contra section with the add-on row and a credit to the Contra team. Docs: `docs/contra-cameo-names-install.md`,
  with install steps and an in-game checklist:
  - names on HD pictures;
  - panel and queue names with HD Cameos on;
  - A-10 Strike's tooltip says `Countdown Timer: 5:00`;
  - a Boss General Particle Cannon says `Power Required: 4`;
  - a select-all button on the side strip has the icon, badge and numbers, and the tilde menu button only its name;
  - top line and badge on a unit;
  - Classic look;
  - works with Contra's Control Bar Pro.

### Tests

- Unit tests on small INI and str snippets:
  - archive priority, `Default` order and first-token values;
  - countdown and power correction: right, wrong, unconfirmable, shared, under a minute;
  - top line without Power when Contra's line has it.
- A build test against the installed Contra that stops on changes, like the Chaos ones.
- Chaos's suite stays green and the Chaos looks rebuild byte-identical.

## Left to the builder

- Where the reader lives (`tools/contra.py`, or a class next to `Chaos`) and how Chaos-only special cases are gated.
- How the corrected count is reported.
- Exact parse of Contra quirks beyond the ones listed, as found while building.

## As built (2026-12-03, branch `worktree-contra-cameo-names`)

- **Where it lives.** The reader is `tools/contra.py`: `Contra(cameo_names.Chaos)`, which inherits `kind()` and
  `picture()`. Contra-only behavior is switched on by reader attributes the Chaos class lacks: `TITLE`,
  `SELECT_ALL_AS_UNITS`, `INLINE_STRONG_WEAK_OK` and `adjust_tip()`. Cameo Names reads each with
  `getattr(..., default)`, so Chaos runs the old path.
- **Chaos unchanged.** The three Chaos looks rebuilt byte-identical: Modern CDDAF511, Classic D8EFDBDC,
  Tactical 868ABF89.
- **Corrected count.** It is `Contra.corrections`, counted per button whose text changed, and the build script prints
  it.
- **Contra quirk found while building.** 9 Strong/Weak sit inside a sentence ("Armed with lasers. Strong vs.
  vehicles and infantry."). They stay unmarked (marks go at line starts, as for Chaos), and `tooltip_marks` allows
  them for Contra only. A Strong/Weak at a line start that the marks miss still stops the build.
- **Contra quirk found in the final review.** The Super Power Plant says `Power supplied: 60` (small s), so the
  countdown and power lines are matched in any case and keep Contra's spelling. A test on the installed Contra checks
  that no tooltip states power or countdown twice.
- **Build** (all three looks, 64,612,975 bytes each, SHA-256 prefix: Modern 0C9E4A9C, Classic 464F5355,
  Tactical 788F700C):
  - 1,469 buttons -> 969 named pictures on 20 sheets, 290 with a badge;
  - 961 pictures named in place, 128 shared pictures left as drawn;
  - 964 tooltip texts;
  - 22 Contra lines corrected (14 Countdown Timer, 8 Power);
  - 92 AI-only or script buttons skipped (no name or picture).
- **Tests.** 536 pass, 35 of them new in `tests/test_contra.py`, `tests/test_cameo_names.py` and
  `tests/test_tooltip_marks.py`.
- **Caught up with main (2026-12-04, rebased onto `a0eebf5`).** Main had the weapon-button round and Chaos's Tactical
  tooltip font. `button_lines` keeps both: weapon lines first, then build and select-all buttons through
  `unit_object`. `tooltip_texts` runs `adjust_tip` before the icons go on our lines. Chaos's three looks and
  `!!!!!!ChaosTipFont.gib` are byte-identical to main's (A150079B / 5EA65E93 / 3EDD4800 / 5CD4483F). Contra: 1,009
  tooltip texts (45 weapon buttons more); Modern and Classic 64,619,698 bytes (4B9CD991, 670D632A), Tactical
  64,626,236 (F3599104): its text carries the tooltip icons' characters, drawn by
  `docs/superpowers/specs/2026-12-04-contra-tip-font-design.md`. 677 tests pass.
- **Not yet:** reinstalling this build (with the tooltip font round) and the in-game checks.
