# Generals Zero Hour Mod Patch

Fan-made add-ons for two Command & Conquer Generals: Zero Hour mods:
**[C&C: Shockwave Chaos](https://www.moddb.com/mods/cc-shockwave-chaos)**, the enhancement of
**[C&C: Shockwave](https://www.moddb.com/mods/cc-shockwave)**, and **[Contra](https://www.moddb.com/mods/contra)**.
Each add-on is a small `.gib` archive that GenLauncher loads next to its mod; the mod's own files are never changed.
(This repository was called "Shockwave Chaos Mod Patch" until Contra joined.)

![Button names in the three looks](previews/cameo-names-tactical-final.png)

![Unit panel, upgrade and build-queue pictures named in the three looks](previews/cameo-names-panel.png)

> Not affiliated with EA, the Shockwave team, the Shockwave Chaos team or the Contra team. You need Zero Hour, Shockwave and
> Shockwave Chaos installed; everything here is built and tested against the Chaos version GenLauncher installs as
> `49`. This repository holds no game files: the build scripts read your installed Chaos and write the add-ons into
> `dist\` (not included). The pictures in `previews\` are made from Chaos's button art.

## At a glance

| Add-on | In one line |
|---|---|
| [Chaos Cameo Names](docs/cameo-names-install.md) | The name and an icon on every button picture, and each unit's numbers (HP, Range, Dmg, Cooldown...) in its tooltip. Three looks: Modern, Classic, Tactical |
| [Cameo Names Live](docs/vanguard-live-names-install.md) | A fourth look for our own Vanguard build only: the game draws the names and badges itself, sharp at any size; 6.5 MB instead of 75 MB of pictures; 192 plain-game pictures in HD. Built, not played yet |
| [Chaos Tooltip Marks](docs/tooltip-marks-install.md) | `+ STRONG vs.` / `- WEAK vs.` so those tooltip lines stand out |
| [Chaos Private Tweaks](docs/private-tweaks-install.md) | Generals Challenge missions only: money, a truce, strike warnings, a defense checklist |
| [Chaos Avenger Reach](docs/avenger-reach-install.md) | Avengers shoot down missiles out to 180 instead of 100 |
| [Chaos Heavy Weapons Plant](docs/heavy-weapons-plant-install.md) | Every general but Thrax, Leang and the Salvage General: a new building with Crazy Mod units of his side (Kwai's also V4 Launchers, range 800; private Crazy Mod source needed to build); also gives Tao's and plain China's dozers Kwai's tidy two-page menu; the China plants show a big V4 missile in the roof, like their button picture; the USA plants a Fan Truck on the crane pad, the GLA plants a SCUD Launcher under the shed; the Fan Truck unit pushes 3x harder, from range 300, and only throws enemies; the USA plants also build the Typhoon Truck, a Fan Truck copy that throws enemies away from it in an arc |
| [Chaos Zoom Out](docs/zoom-out-install.md) | Test: the camera rises to 450 instead of 390 |
| [Overlord Fix](docs/exe-patch-install.md#overlord-fix-add-on-overlordfixasi) | Fixes the Overlord drawing crash; works with GenTool |
| [Chaos for Vanguard](docs/vanguard-chaos-install.md) | Not an add-on: copies Chaos 49 + the add-ons on in GenLauncher into Generals Vanguard's Mods folder, in Vanguard's (reversed) load order, Chaos's own movies packed in one more archive, and a last archive that stops Vanguard's built-in community patch from hiding Chaos's units and rules, fixes the one Chaos number Vanguard can't read, plays Chaos's intro video, and flattens the 36 bullet lobs Vanguard's 60 ticks would draw flying into the sky (the Railgun Artillery keeps its arc). It also copies GenLauncher's maps Vanguard lacks or holds different (our mission copies) into Vanguard's Maps, backing up anything it replaces. `tools\vanguard_load_check.ps1` checks a build loads, with no window. Needs the 3 loose AI script files moved out of the game folder's `Data\Scripts` (done here 2026-12-09). In game 2026-12-09: intro video and a GLA Stealth mission played; more checks open |
| [Our own Vanguard build](docs/vanguard-exe-fix.md) | Not an add-on: an offline build of Generals Vanguard where side-bar buttons fire their own power, with an option to show the player HUD in mission maps, a MODS list on the main menu, a second column when the powers side bar is full, and build tooltips with a colour per part and colour pictures (in-game checks open) |
| [Field Desk](docs/chaos-desk.md) | Not an add-on: a small launcher window of our own (Python + pywebview) for our own Vanguard build. Picks the mod, shows what is in it, switches Chaos's add-ons (Apply rebuilds the Chaos-for-Vanguard package) and Vanguard's optional patches, and plays. Changes nothing while the game runs (checks by the user open) |
| [Unit Lookup page](docs/unit-lookup.md) | An offline phone page with any unit's numbers |
| [Contra Cameo Names](docs/contra-cameo-names-install.md) | Chaos Cameo Names on Contra, drawn on its HD Cameos pictures |

Click a section below to open it. New here? Open **What you need**, then **Build & install**.

<details>
<summary><b>Chaos add-ons</b></summary>

For **[C&C: Shockwave Chaos](https://www.moddb.com/mods/cc-shockwave-chaos)** 49. Each add-on's own page has the
exact install steps and an in-game checklist.

### Chaos Cameo Names

Details: [cameo-names-install.md](docs/cameo-names-install.md)

- **Names:** the name on every button picture (build bar, unit orders, skills, upgrades, General's Powers, power
  shortcut strip) and on the selected unit's big picture, its upgrade pictures, build queues and transport passengers.
- **Icons:** house / soldier / tank / jet on build buttons, star = General's Power, lightning = superweapon, up arrow =
  paid upgrade.
- **Three looks**, one add-on each (turn on only one): **Modern** (Arial Narrow Bold), **Classic** (Tiny5 pixel
  capitals, old C&C style), **Tactical** (Rajdhani Bold, long names wrap).
- **Live** (our own Generals Vanguard build only): a fourth look where the game draws the names and badges itself.
  Details: [vanguard-live-names-install.md](docs/vanguard-live-names-install.md).
- **Tooltip numbers:** every build tooltip ends with that unit's own numbers: HP, Speed, Power, Build time, then one
  line per target it can hit (`Ground:`, `Air:` or `Ground + Air:`, each with Range and Damage per shot [per second])
  and the soldiers a vehicle comes with (`Inside: Missile Defender ×2`), with Tooltip Marks' marks included.
- **Cooldown and Research:** power buttons and the General's Powers screen show how long a power takes to come back
  (`Cooldown 3:00`), upgrade buttons how long they take (`Research 40s`).
- **Weapon buttons:** weapon switch / fire buttons show the weapon they pick
  (`Ground: Range 350 · Dmg 35 » 53 [30 » 45/s]`, `»` = when fully upgraded; flares and flash-bangs `Range 175` only).
- **Tactical tooltip font:** Tactical's tooltips draw in its own Comic Shanns font with icons before those words (heart
  HP, clock Build, crosshair Range, bomb Dmg, a real `→` arrow; installed for your user).
- **Can-hit badge:** a small jet-over-tank badge top left shows what a unit can hit (filled = now, outlined = later,
  e.g. after an upgrade or with passengers; no badge = cannot attack).
- **Stealth badge and Seats:** beside it, a green eye = sees stealthed units, a violet ghost = can hide (filled = now,
  outlined = later); tooltips end with `Seats 10` (transports), `Garrison 5` (buildings) or `Max 1` (heroes and other
  limited units).
- **Low-power badge:** the top-right icon badge turns yellow on what switches off when your power runs low (Gattling
  Cannon, Patriot, Particle Cannon...).
- **Affects line:** upgrade tooltips end with the units they improve, `Affects: Oil Derrick, Supply Center`, or
  counts when the names are too long (`Affects: 6 vehicles, 1 aircraft, 1 soldier, 3 buildings`).
- **Shared pictures:** a picture several units share gets a name when they agree on it (the Sturmtiger tank and the
  Sturmtiger Emplacement show `Sturmtiger`), without the kind icon when they don't agree on that; the GLA Vehicle
  Crew gets its own named copy of the Fundamentalist's picture.
- **Own build pictures:** 36 build buttons (20 units) that showed another unit's picture get their own: 18 drawn
  with Codex (Flak Trooper, Command Tank, Cruise Missile Silo, a mech-legged Walking Stuka...) and 2 Chaos
  pictures no build button showed. Only the build menu changes; the build queue and the selected unit keep Chaos's
  art. Since 2026-12-21, 13 of the Codex pictures are redrawn from the unit's real game model, so they show the
  unit as it is in game (the Air Support Center is the real office building with its radio mast): `render_unit.py`
  draws any Chaos unit or building from its 3D model and textures as the reference picture (`--views` adds a
  6-view sheet: back, far side, low side, top).

### Chaos Tooltip Marks

Details: [tooltip-marks-install.md](docs/tooltip-marks-install.md)

`+ STRONG vs.` / `- WEAK vs.` at the start of the Strong/Weak lines in button tooltips, so they stand out (the game
draws tooltips in one color, so marks instead of colors).

### Chaos Private Tweaks

Details: [private-tweaks-install.md](docs/private-tweaks-install.md)

Generals Challenge missions only: money, a 20-minute truce, a superweapon rule, 30-second strike warnings with a red
ring, weapon changes on Dr. Thrax and General Townes, and a defense checklist (what to build, where and by when) on
Dr. Thrax's mission.

### Chaos Avenger Reach

Details: [avenger-reach-install.md](docs/avenger-reach-install.md)

Every Avenger (normal, Laser General's, Superweapon General's) shoots down missiles out to 180 instead of 100, and the
circle under it is drawn to match. Every game mode, enemy AI Avengers included.

### Chaos Heavy Weapons Plant

Details: [heavy-weapons-plant-install.md](docs/heavy-weapons-plant-install.md)

The Tank General's (Kwai's) dozer can build a Heavy Weapons Plant ($2000, 30 s, needs the Industrial Plant, one per
player) that builds V4 Launchers, which outrange the GLA SCUD Launchers, and two super tanks from Crazy Mod (Lead Beam,
Gattlinglord: $3000, 1750 HP, range 290, no build limit; built from Crazy's archives in the git-ignored
`sources\crazy-mod\`, private use only). Since 2026-12-19 every other general but Thrax, Leang and the Salvage
General has one too ($2000, 30 s, one per player), building Crazy Mod units of his side: the USA generals the
Battletank, Buzzsaw Paladin and Fan Truck (since 2026-12-22 its wind pushes 3x harder, reaches 300 and throws only
enemies; since 2026-12-24 also the Typhoon Truck, a copy that throws them away from it in an arc); plain China the Lead Beam and Nunchaku Tank; Infantry the M.R.L.S. and
Propaganda Truck; Tao the Gattling Nuke Cannon and Major Nuker; plain GLA the C.F.O., Quad Cookie, Cookie Crawler and
Jordan; Juhziz the Terromahawk; Kassad the Combat Cycle Squad and Angry Mob. The plants have their own button pictures
(drawn with Codex: China, USA, GLA). Their text lives in Cameo Names and Tooltip
Marks, so turn one of those on too. It carries copies of Chaos's whole button-list files, so install it together
with the Cameo Names built with it (an older Cameo Names and this add-on together stop the game from starting).
Since that copy is the only button-list file the game reads, it also tidies Tao's and plain China's dozer menus into
Kwai's two pages (buildings, then base defenses, with Kwai's flip button); with the add-on off, Chaos's old order
comes back.

### Chaos Zoom Out

Details: [zoom-out-install.md](docs/zoom-out-install.md)

Test: the camera can rise to 450 instead of Chaos's 390, so about 1.3x more ground fits on screen. Every match opens
at that height, and scrolling in works as before.

### Overlord Fix (`OverlordFix.asi`)

Details: [exe-patch-install.md](docs/exe-patch-install.md#overlord-fix-add-on-overlordfixasi)

Not a GenLauncher add-on: a small file for the game's `MSS` folder that fixes the Overlord tank/truck drawing crash
(Avenger turret, Warhog pods...) in memory when the game starts, before GenTool loads. The exe file stays as it is, so
it works with GenTool. Logs to `%TEMP%\OverlordFix.log`. Built by `build_overlord_asi.py`.

### Unit Lookup page

Details: [unit-lookup.md](docs/unit-lookup.md)

Not an add-on: one offline web page for the phone (`dist\unit-lookup.html`). Type a unit's or building's name and see
its numbers, who builds it, its armor, Chaos's Strong/Weak lines and your general's 5 units that hurt it most. Built by
`build_unit_lookup.py`.

### Experiments

| Name | What it is | Details |
|---|---|---|
| Chaos Range Rings Test | Rings on the ground around buildable defenses at the edge of their reach. | [spike_range_rings.py](spike_range_rings.py) |
| Engine Fix (`modded.exe`) | Not an add-on: GenLauncher's game exe with 37 bytes changed. The same Overlord fix plus 4 GB of memory. With GenTool (GenLauncher's default) a changed exe gives a black screen, so use the Overlord Fix above instead. Built by `build_exe_patch.py`. | [exe-patch-install.md](docs/exe-patch-install.md) |

</details>

<details>
<summary><b>Contra add-ons</b></summary>

For **[Contra](https://www.moddb.com/mods/contra)** X 10.0.2 Beta 2 Patch 1, the same way as the Chaos add-ons: each
add-on is a `.gib` that GenLauncher loads next to Contra, and Contra's own files are never changed.

### Contra Cameo Names

Details: [contra-cameo-names-install.md](docs/contra-cameo-names-install.md)

- **Chaos Cameo Names on Contra**, drawn on the pictures of Contra's **HD Cameos** add-on: names and icons on every
  button, the can-hit badge, names on the unit panel, queues and passengers.
- **Tooltip numbers:** the top line, `Ground:` / `Air:` lines, `Inside:`, Cooldown, Research and the Strong/Weak marks.
- **Contra's own lines get the real number:** where Contra's text already says `Countdown Timer` or `Power Required`,
  that line gets the real number instead of a second line (14 countdowns and 8 power lines were out of date, e.g.
  A-10 Strike 5:45 -> 5:00).
- **Select-all buttons:** the side strip's "select all" buttons get the unit's icon, badge and numbers.
- **Three looks:** Modern, Classic, Tactical (turn on only one).
- **Tactical tooltip font:** Tactical's tooltips draw in its own Google Sans Code font with the same icons as Chaos's
  Tactical (heart HP, clock Build, crosshair Range, bomb Dmg, a real `→` arrow; installed for your user).
- **Stealth badge and Seats:** the same eye / ghost tiles and `Seats` / `Garrison` / `Max` as Chaos's, from Contra's
  own units (`Seats 8 · Max 1` and so on).
- **Low-power badge:** the same yellow top-right badge on what switches off at low power, from Contra's own units
  (also the Propaganda Center, Scientific Laboratory and Cloning Vats).
- **Affects line:** the same `Affects:` line on upgrade tooltips, from Contra's own units.
- **Shared pictures:** the same naming of shared pictures whose units agree (the Defense Cores, Little Bird...).

</details>

<details>
<summary><b>What you need</b></summary>

The built add-ons are not in this repository (they carry copies of the mods' files). Build them on a PC with the
tools under **Build & install**, then copy the `.gib` files, and the font for the Tactical look, to the PC that plays.

### To play

| What | Tested with | Why |
|---|---|---|
| Windows | 11, 64-bit | everything |
| C&C Generals: Zero Hour | 1.04, the EA app copy ("Command & Conquer: Generals and Zero Hour") | everything |
| GenLauncher | with its Vulkan option on (DXVK 2.4) | installs and starts the mods and turns the add-ons on |
| GenTool | 8.9 (GenLauncher installs and updates it) | GenLauncher's default; Overlord Fix works with it |
| C&C: Shockwave + C&C: Shockwave Chaos | Shockwave 1.201 GenLauncher Fix 1, Chaos 49 (both from GenLauncher) | the Chaos add-ons |
| Chaos's **Ctrl Bar Pro** add-on | from GenLauncher, on | everything is tested with it on; the Tactical look's tooltip box is its copy |
| Contra + Contra's **HD Cameos** add-on | Contra 10.0.2 Beta 2 Patch 1 (from GenLauncher), HD Cameos on | Contra Cameo Names; its names are drawn on the HD Cameos pictures |
| The Tactical tooltip font | `CCNTipMono.otf` (Chaos), `CCNTipCode.ttf` (Contra), built next to the add-on | Tactical look only: install it for your user (no admin); without it the icons show as `¤ ¦ ¨` letters. Modern and Classic need no font |
| Admin rights (a UAC click) | | copying files into the game folder under `C:\Program Files` |

Nothing else to install for playing: no Python, no extra runtime. Recommended on the same setup (Vulkan on): this line
in `<game>\dxvk.conf` stopped a fog-of-war crash in long matches and after several alt-tabs in full screen:

```ini
d3d9.textureMemory = 0
```

### Tested on

| Part | |
|---|---|
| Laptop | Lenovo Legion 5 Pro 16ACH6H |
| CPU | AMD Ryzen 7 5800H (8 cores, 16 threads) |
| Graphics | NVIDIA GeForce RTX 3060 Laptop GPU (6 GB) + AMD Radeon graphics (built in) |
| Memory | 32 GB DDR4-3200 (2 x 16 GB) |
| Storage | 2 x 1 TB NVMe SSD |
| Screen | 16 inch, 2560 x 1600, 165 Hz; the game runs full screen at 2560 x 1600 |
| System | Windows 11 Pro 25H2 |
| Game | Zero Hour 1.04 (EA app), GenLauncher with Vulkan (DXVK 2.4), GenTool 8.9 |

Sizes in the add-ons are picked for that 2560 x 1600 screen; the Tactical tooltip text stays the same size on smaller
screens, so it looks larger there.

</details>

<details>
<summary><b>Build & install</b></summary>

### Build

Windows, Python 3.14 (tested 3.14.3), [Pillow](https://pypi.org/project/pillow/) (for Cameo Names; tested 12.3),
[fontTools](https://pypi.org/project/fonttools/) (for the Tactical look's tooltip font; tested 4.69),
[numpy](https://pypi.org/project/numpy/) (for the real-model renderer; tested 2.5). The builds read
the installed mods, so the PC that builds needs the game and the mods from **What you need** too: Chaos's Ctrl Bar Pro
for Chaos's Tactical look; Contra's HD Cameos for Contra Cameo Names (`--hd ""` uses Contra's normal pictures) and
Contra's Control Bar Pro for its Tactical look. The Modern look draws with `C:\Windows\Fonts\ARIALNB.TTF` (Arial
Narrow Bold). The scripts expect the default EA install folder
(`C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\...`); `--chaos` and `--game` point them elsewhere.

Run these from the repository folder:

```powershell
python -I -m unittest discover -s tests -t .
python -I build_cameo_names.py                    # Modern; add --style classic or --style tactical
python -I build_tooltip_marks.py
python -I build_private.py
python -I build_avenger_reach.py
python -I build_heavy_weapons_plant.py
python -I build_zoom_out.py
python -I build_overlord_asi.py
python -I build_unit_lookup.py                    # the phone page, dist\unit-lookup.html
python -I build_contra_cameo_names.py             # Contra; add --style classic or --style tactical
```

Rebuild after every Chaos or Contra update: the add-ons carry copies of the mod's files (button list, game text,
mission maps, weapons), and an old copy hides the mod's changes. The builds and tests stop when the mod changes
something they rely on.

### Install

- **Chaos:** copy the built `.gib` into `<game>\GLM\Shockwave Chaos Mod\Addons\<add-on name>\1\` and turn the add-on on
  in GenLauncher.
- **Contra:** copy the built `.gib` into `<game>\GLM\Contra\Addons\<add-on name>\1\` and turn it on in GenLauncher.
- **Tactical look:** also install its tooltip font for your user (`CCNTipMono.otf` for Chaos, `CCNTipCode.ttf` for
  Contra; no admin needed).

Each add-on's Details page (under **Chaos add-ons** and **Contra add-ons**) has the exact steps and an in-game
checklist.

In multiplayer, everyone in the game needs the same Cameo Names, Private Tweaks, Avenger Reach, Heavy Weapons Plant,
Zoom Out and Contra Cameo Names add-ons (they change game files); Tooltip Marks changes only text.

</details>

<details>
<summary><b>Credits</b></summary>

- [C&C: Shockwave](https://www.moddb.com/mods/cc-shockwave) and
  [C&C: Shockwave Chaos](https://www.moddb.com/mods/cc-shockwave-chaos) and their authors: everything here builds on
  their work.
- [Contra](https://www.moddb.com/mods/contra) and its team, including the HD Cameos add-on whose pictures Contra
  Cameo Names draws on.
- Fonts under the SIL Open Font License: Tiny5 ([OFL.txt](tools/fonts/OFL.txt)) and Rajdhani Bold by
  Indian Type Foundry ([OFL-Rajdhani.txt](tools/fonts/OFL-Rajdhani.txt)). The Modern look uses Arial
  Narrow Bold from Windows (not included).
- Tactical tooltip fonts, both in their Nerd Fonts builds with the icons: Comic Shanns Mono (MIT,
  [ComicShannsMono-LICENSE.md](tools/fonts/ComicShannsMono-LICENSE.md)) and Google Sans Code (SIL Open Font
  License, [GoogleSansCode-OFL.txt](tools/fonts/GoogleSansCode-OFL.txt)); the icon sets' licenses are in
  [ComicShannsMono-README.md](tools/fonts/ComicShannsMono-README.md) and
  [GoogleSansCode-README.md](tools/fonts/GoogleSansCode-README.md).
- How the engine works was read from TheSuperHackers'
  [GeneralsGameCode](https://github.com/TheSuperHackers/GeneralsGameCode).
- Built with [Claude Code](https://claude.com/claude-code).

</details>
