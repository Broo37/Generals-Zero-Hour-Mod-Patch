# Contra Cameo Names: install and test

Add-on for **Contra X 10.0.2 Beta 2 Patch 1**. It is Chaos Cameo Names' work on Contra:
- **Button pictures** show the button's name and a kind icon (house / soldier / tank / jet on build buttons,
  **star** on General's Powers, **lightning** on superweapons, **up arrow** on paid upgrades).
- **Badge:** a jet-over-tank badge top left shows what a unit can hit.
- **Outside the command bar:** the selected unit's big picture, its upgrade pictures, build queues and passengers
  are named too.
- **Pictures:** names are drawn on the pictures of Contra's own **HD Cameos** add-on (120 x 96, twice the normal
  size), so they are sharp.

Tooltips get Cameo Names' numbers:
- `HP · Speed · Power · Build` on top;
- one `Ground:` / `Air:` line with Range and Damage per shot [per second];
- `Inside:`;
- `Cooldown` on powers and the promotion screen;
- `Research` on upgrades;
- the `+ STRONG vs.` / `- WEAK vs.` marks.

Two things are Contra-only:
- **Contra's own number lines are corrected, not repeated** (your pick, 2026-12-03).
  - Where Contra's text already says `Countdown Timer: m:ss` or `Power Required: N` / `Power Supplied: N`, that line
    gets the real number from Contra's settings, and no second Cooldown line or top-line Power is added.
  - 14 countdowns and 8 power lines were out of date. For example, A-10 Strike said 5:45 (real 5:00), Frenzy 4:30
    (real 4:00), the Boss General's Particle Cannon `Power Required: 8` (real 4) and Nuclear Storm 100 (real 30).
  - A line the settings can't confirm stays as Contra wrote it. Contra's own spelling stays too (the Super Power
    Plant says `Power supplied: 60`).
- **The side strip's "select all" buttons** (e.g. all Aurora Bombers, or GLA's starting hero Alshain) look and read
  like the unit's build button: icon, badge and numbers. The tilde **Special Powers** menu buttons show only their
  name.

Three looks, one add-on each. **Turn on only one** (they replace the same files):

| Add-on | Archive | Look |
|---|---|---|
| Contra Cameo Names | `!!ContraCameoNames.gib` | Arial Narrow Bold names on a dark strip |
| Contra Cameo Names Classic | `!!ContraCameoNamesClassic.gib` | Tiny5 pixel capitals (old C&C cameo style) on a dark band |
| Contra Cameo Names Tactical | `!!ContraCameoNamesTactical.gib` | Rajdhani Bold names; long names go on two lines; tooltips in its own Google Sans Code font with icons |

It changes no gameplay. Contra's files are never changed: the add-on brings its own pictures, a copy of Contra's
`CommandButton.ini` with only `ButtonImage` and `DescriptLabel` lines changed, and Contra's `Generals.str` with the marks,
corrected lines and one tooltip text per button that gets lines.

**Online:** everyone in the match needs the same add-on, because it changes an INI file. Otherwise turn it off.

Design: `docs/superpowers/specs/2026-12-03-contra-cameo-names-design.md`. Code: `tools/contra.py` (Contra reader and
the line corrections), `tools/cameo_names.py`, `build_contra_cameo_names.py`. Tests: `tests/test_contra.py`.

## Tactical tooltip font (2026-12-04)

The Tactical look only: its tooltips draw in **CCN Tip Code** size 7, our own cut-down copy of Google Sans Code Nerd
Font Propo (SIL OFL, `tools/fonts/`), with the same icons as Chaos's Tactical tooltips. User: "use font google sans
nerd font for symbol and tooltip font bro", "because you already made same mod for chaos i growly comfort with symbol
bro also there is info abaout dmg etc but the contra write it with arial so it looks bland". Design:
`docs/superpowers/specs/2026-12-04-contra-tip-font-design.md`.

- Generals.str holds one byte per character, so the font draws icons on 11 Latin-1 characters Contra's text never
  uses (it is plain ASCII; the build stops if that changes): `¤` → (upgrade arrow), `¦` ▲ STRONG, `¨` ▼ WEAK, `¬`
  heart HP, `¯` gauge Speed, `´` clock Build, `¶` crosshair Range, `¸` bomb Dmg, `Þ` flask Research, `þ` hourglass
  Cooldown, `Ð` lightning Power.
- Only our lines change, icon + word (the Laser General's Crusader: `♥ HP 440 · ◔ Speed 30 · ◷ Build 8s` and
  `Ground: ⌖ Range 170 · 💣 Dmg 90 [35/s]`; `⧗ Cooldown`, `⚗ Research`); Contra's words stay ("Power Required: 4",
  "Countdown Timer: 5:00"). Widest of our lines 667 of the 672 px the game wraps at (the box's 682 less 10): the Boss
  General's Angry Mob `Ground: 💣 Dmg 10 [150/s] ×4 + 105 [53/s] ×3 + 20 [150/s] ×3`. Google Sans Code is wider than
  Comic Shanns (Chaos's widest is 586), and wider than GenArial: two of Contra's own Strong sentences that carry our ▲
  now wrap onto a second line where they fit today: the MiG's `▲ STRONG vs. buildings, lightly armored vehicles and
  infantry` (588 px today, 693 now; 5 tooltips) and Spider Web's `▲ STRONG vs. all types of targets at short and
  medium ranges.` (601, 682). Contra's longer sentences wrap a little more often too.
- Today's tooltips are **GenArial 8**: each text box names Arial 8 but also the `LabelSmall` header template, which
  Contra's `HeaderTemplate.ini` sets to GenArial 8 (Contra's own Arial copy), and the template wins.
- The font switch is Contra's Control Bar Pro tooltip box (`Window\ControlBarPopupDescription.wnd`) with its three
  text boxes set to `"CCN Tip Code"` size 14 and no header template, stored **inside** `!!ContraCameoNamesTactical.gib`:
  `!!ContraC...` sorts before Control Bar Pro's `!!ContraXBeta2_ControlBarPro`, so ours is the copy the game keeps.
  Size 14 is 7 already scaled for a screen 2229 px wide or more (a box's own size is not scaled). With Tactical on,
  the box keeps Control Bar Pro's layout even if Control Bar Pro is off. The build stops if Control Bar Pro's archive
  is missing.
- The game asks Windows for the font by name: install `CCNTipCode.ttf` for your user (Install, step 5). Without it
  Windows draws a stand-in font and the icons show as `¤ ¦ ¨...`.
- Modern and Classic are unchanged, byte for byte. Chaos keeps its own CCN Tip Mono; both fonts can be installed at
  once.

## Stealth badge and Seats / Garrison / Max (2026-12-06)

Chaos Cameo Names' 2026-12-06 round, on Contra too (same code, Contra's own objects decide). Design:
`docs/superpowers/specs/2026-12-06-cameo-names-stealth-seats-design.md`; details in
[cameo-names-install.md](cameo-names-install.md#stealth-badge-and-seats--garrison--max-2026-12-06).

- **Stealth badge:** beside the can-hit badge, a green **eye** (sees stealthed units) over a violet **ghost** (can
  hide); filled = now, outlined = later (after an upgrade or a battle plan). Air Force General's Colonel Burton: a
  filled ghost (his detector only finds mines and traps, so no eye, the same for engineers and dozers); the Strategy
  Center: outlined eye; the F-35 and the Stealth General's Rebel: ghost. A unit that cannot attack gets the eye /
  ghost column alone.
- **Seats / Garrison / Max** at the end of the top line: Chinook `Seats 8`, APC `Seats 4`, Burton `Max 1`; a
  Tunnel Network `Seats 16 shared` (Contra's `MaxTunnelCapacity`). Contra's Fire Base holds only its add-on
  turret (an Overlord-style slot), so it shows no `Garrison`. Power stays out of the top line where Contra's text
  already says it, as before.
- **Tactical:** people / fort / lock icons before the three words; **install the new `CCNTipCode.ttf` again** with
  the Tactical archive, or they show as `¢ ¥ §`.

## Low-power badge (2026-12-16)

Chaos Cameo Names' 2026-12-16 round, on Contra too (same code, Contra's own objects decide). Design:
`docs/superpowers/specs/2026-12-16-cameo-names-low-power-design.md`; details in
[cameo-names-install.md](cameo-names-install.md#low-power-badge-2026-12-16).

- The **top-right icon badge** turns **yellow with a dark icon** on everything that switches off when your power
  runs low (`KindOf` `POWERED`): Gatling Cannon, Patriot, Particle Cannon, Nuclear Missile, and in Contra also
  the Propaganda Center, Scientific Laboratory, Cloning Vats and ECM Tower. Everything else keeps the dark badge.
- As built 2026-12-16: 1469 buttons -> 983 named pictures, **41 with a low-power badge** (38 names). Compared with
  a build of main: Generals.str, CommandButton.ini and CCN_CameoNames.ini the same; every changed picture (127
  button and redraw entries) differs only inside the top-right badge box. Modern 64,623,848 bytes (`2B071367...`),
  Classic 64,623,848 (`F872CA60...`), Tactical 64,643,519 (`EDF8411B...`); `CCNTipCode.ttf` unchanged.
  Installed 2026-12-17 with Chaos's (one UAC, hashes checked); backups `dist\backup\*.2026-12-17-before-lowpower.gib`.
  Check 18 pending.

## Affects line (2026-12-17)

Chaos Cameo Names' 2026-12-17 round, on Contra too (same code, Contra's own objects decide). Design:
`docs/superpowers/specs/2026-12-17-cameo-names-affects-line-design.md`; details in
[cameo-names-install.md](cameo-names-install.md#affects-line-2026-12-17).

- An upgrade's tooltip ends with `Affects:` and the units it improves: names A to Z when they fit 55 characters
  (`Affects: Chinook, Supply Drop Zone, Vorta`), else counts by kind (`Affects: 3 vehicles, 2 soldiers`); a
  bullseye icon before it in Tactical. No line on Inflammable Acids and the four "Select ... Path / Robots"
  choices (they only switch menus).
- As built 2026-12-17: **84** upgrade tooltips gained the line (51 names, 33 counts). Compared with the installed
  low-power builds: pictures and image INI the same, `CommandButton.ini` the same, in `Generals.str` only those 84
  tooltips, each the old text plus the line. Modern 64,626,716 bytes (`28BA784F...`), Classic 64,626,716
  (`0AAF4D57...`), Tactical 64,646,555 (`B667F1BA...`). A Command Truck or Factory that only hands out the
  upgrade's science is left out (Recycling: `Affects: Karkadann`; Anthrax Beta: `Temple, Toxin Tractor`).
- **The Tactical font changed**: `CCNTipCode.ttf` 19,388 bytes (`B77AE378...`) must be installed again (close the
  game first), or the icon shows as `ª`.
- Installed 2026-12-17 with Chaos's (one UAC, hashes checked) and `CCNTipCode.ttf` reinstalled for the user;
  backups `dist\backup\*.2026-12-17-before-affects.*`. Check 19 pending.

## Shared pictures that agree (2026-12-19)

Chaos Cameo Names' 2026-12-19 round, on Contra too (same code). Details in
[cameo-names-install.md](cameo-names-install.md#shared-pictures-that-agree-2026-12-19).

- A picture several units share is now named when they all agree on the name, without the kind icon when they
  disagree on it. In Contra that is **65 more pictures** (1,026 redraws, 63 left): mostly the Super Weapon General's
  Defense Cores (AIDE, Lightning AIDE, Fire Base, Ion, Patriot), which show as a building and as a vehicle, plus
  Little Bird, Mobile Stash, Aladdin, Propaganda Officer, Battleship...
- As built 2026-12-19: every one of the 1,944 old pictures has the same pixels; `Generals.str`, `CommandButton.ini`
  and `CCN_CameoNames.ini` the same; only the 65 pictures added. Modern 67,784,009 bytes (`E5B15044...`), Classic
  67,784,009 (`66EDB865...`), Tactical 67,803,848 (`DE5658F9...`); `CCNTipCode.ttf` only its build time differs (no
  reinstall).
- Installed 2026-12-19 with Chaos's (one UAC, hashes checked); backups `dist\backup\*.2026-12-19-before-shared.*`.
  Check 20 pending.

## Rebuild (for example after a Contra update)

```powershell
python -I -m unittest discover -s tests -t .
python -I build_contra_cameo_names.py                    # Modern; add --style classic or --style tactical
```

- **Input:** the build reads Contra from `<game>\GLM\Contra\10.0.2 Beta 2 Patch 1` and the HD Cameos pictures from
  `<game>\GLM\Contra\Addons\HD Cameos\10.0.2 Beta 2 Patch 1\!!ContraXBeta2_CameosHD.gib`. `--contra` and `--hd`
  point elsewhere; `--hd ""` uses Contra's normal pictures.
- **Contra patches:** a new Contra version needs a rebuild, because the add-on carries copies of Contra files and an
  old copy hides Contra's changes. The tests in `tests/test_contra.py` stop when Contra changes something they rely
  on.
- **Output** of the 2026-12-04 build (after catching up with main: weapon switch / fire buttons now get their
  weapon's line too):
  - 1,469 buttons -> 969 named pictures on 20 sheets, 290 with a badge;
  - 961 Contra pictures named in place, 128 shared pictures left as drawn;
  - 1,009 tooltips with numbers, times or corrected lines (964 before the weapon buttons);
  - 22 Contra lines corrected;
  - 92 AI-only or script buttons skipped (no name or no picture).

## Install

1. **Close the game and GenLauncher.**
2. **Copy the archives** into Contra's add-on folders (one folder per look, each with a `1` folder inside):
   - `dist\!!ContraCameoNames.gib` -> `<game>\GLM\Contra\Addons\Contra Cameo Names\1\`
   - `dist\!!ContraCameoNamesClassic.gib` -> `<game>\GLM\Contra\Addons\Contra Cameo Names Classic\1\`
   - `dist\!!ContraCameoNamesTactical.gib` -> `<game>\GLM\Contra\Addons\Contra Cameo Names Tactical\1\`
3. **Add the GenLauncher entries.** Back up `<game>\.GenLauncherFolder\GenLauncherCfg.yaml` first. For each look,
   add the two items GenLauncher keeps per add-on, copied from the "Chaos Cameo Names" ones:
   - both `Name:` lines become the add-on's name;
   - `DependenceName: Contra`;
   - outer `IsSelected: false`.
4. **Turn them on** in GenLauncher: select **Contra**, turn on one look (you play Tactical) and keep **HD Cameos** on.
   Contra's **Control Bar Pro** can stay on: it changes the bar, not the button pictures.
5. **Tactical's tooltip font** (2026-12-04): install `dist\CCNTipCode.ttf` for your user (no UAC): right-click it,
   **Install**, or in PowerShell:

   ```powershell
   $dst = "$env:LOCALAPPDATA\Microsoft\Windows\Fonts\CCNTipCode.ttf"
   New-Item -ItemType Directory -Force (Split-Path $dst) | Out-Null
   Copy-Item dist\CCNTipCode.ttf $dst -Force
   New-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts' -Name 'CCN Tip Code (TrueType)' `
       -Value $dst -PropertyType String -Force | Out-Null
   Add-Type -Namespace CCN -Name Gdi -MemberDefinition `
       '[DllImport("gdi32.dll", CharSet = CharSet.Unicode)] public static extern int AddFontResourceW(string f);'
   [void][CCN.Gdi]::AddFontResourceW($dst)
   ```

   The registry line keeps it after a restart; the last line makes it usable now. Replacing it later: close the game
   first. The tooltip box is already inside the Tactical archive: nothing else to copy.

## In-game checklist

| # | Check | If not |
|---|---|---|
| 1 | Build bar: names and icons on sharp HD pictures (USA, China, GLA) | Check the add-on is on |
| 2 | Select a unit: its big picture and upgrade pictures show names; a factory's queue and a transport's passengers too | Tell Claude |
| 3 | Power strip A-10 Strike tooltip ends with `Countdown Timer: 5:00` (not 5:45) and has no `Cooldown` line | Our `Generals.str` isn't loaded |
| 4 | Boss General's Particle Cannon build tooltip says `Power Required: 4`, and its top line has no `Power`; the Superweapon General's Super Power Plant says `Power supplied: 60` once (no top-line `Power`) | Note the button |
| 5 | A building whose text says nothing about power shows `Power` in its top line | Note the button |
| 6 | Side strip "select all" button (e.g. Air Force General's Aurora Bombers, or a GLA general's Alshain): icon, badge and the unit's numbers in its tooltip | Note the button |
| 7 | The tilde Special Powers menu button shows "Special Powers" (no stray `` ` ``), no icon, no numbers | Tell Claude what it shows |
| 8 | A unit's tooltip: top line plus `Ground:` / `Air:` lines; the badge matches ("Can not fire at aircraft" units: no filled air side) | Note the unit |
| 9 | Promotion screen: a power shows `Cooldown m:ss` | Note the general and power |
| 10 | Tooltips keep the `+ STRONG vs.` / `- WEAK vs.` marks; no tooltip shows `MISSING` | Note the button |
| 11 | The Classic look: pixel capitals on a dark band, nothing cut | Note the button |
| 12 | Works with Contra's Control Bar Pro on | Tell Claude |
| 13 | The game runs as smoothly as before (20 sheets) | Tell Claude: sheets can be made smaller |
| 14 | Tactical on: tooltips draw in Google Sans Code (CCN Tip Code 7) with icons: Laser General's Crusader `♥ HP 440 · ◔ Speed 30 · ◷ Build 8s` and `Ground: ⌖ Range 170 · 💣 Dmg 90 [35/s]`, its STRONG / WEAK lines start with ▲ / ▼; a weapon button with an upgrade shows `→`; a power `⧗ Cooldown`, an upgrade `⚗ Research`; A-10 Strike still says `Countdown Timer: 5:00`; the `·` dots show; nothing is a box or a `¤ ¦ ¨` letter; no line of ours wraps, not even the Boss General's Angry Mob `Ground: 💣 Dmg 10 ...` line (the widest, 667 of 672 px). Expected to wrap: the MiG's and Spider Web's long `▲ STRONG vs. ...` sentences (Contra's words, see "Tactical tooltip font") | `¤ ¦ ¨` letters in a plain font: look for "CCN Tip Code" in Windows Settings > Personalization > Fonts. Not there: the font is not installed for your user (Install, step 5). There: the box did not win, tell Claude. (Both cases look like Arial, so the font list tells them apart.) |
| 15 | Stealth badge: the Air Force General's Colonel Burton shows a filled violet ghost beside the can-hit tiles and no eye; the Strategy Center an outlined eye alone in the corner; the F-35 and the Stealth General's Rebel a filled ghost | Note the button and what shows |
| 16 | Tooltip top lines: the Air Force General's Chinook ends with `· Seats 8`, its APC `· Seats 4`, Colonel Burton `· Max 1`, a Tunnel Network `· Seats 16 shared`; nothing wraps | Note the button and the line |
| 17 | Tactical on, after installing the new `CCNTipCode.ttf`: people / fort / lock icons before `Seats` / `Garrison` / `Max`; no `¢ ¥ §` letters | Letters: the new font is not installed (close the game, install it again) |
| 18 | Low-power badge: a China general's Propaganda Center and Gatling Cannon build buttons have a **yellow** house top right; the Super Weapon General's Fire Base keeps the dark one | Note the button and its colour |
| 19 | Affects line: the Tank General's Nationalism tooltip ends with `Affects: 3 vehicles, 2 soldiers` (a bullseye before it in Tactical, after installing the new `CCNTipCode.ttf`); nothing wraps | Note the button and the last lines |
| 20 | Shared pictures: as the Super Weapon General, select an AIDE Defense Core (building or vehicle): its big picture says `AIDE Defense Core`, no icon top right | Note which one and what shows |

## Results

- 2026-12-03: built and installed (all three looks, off in GenLauncher). The user turned Tactical on: "i choose
  cameo tactical and its really good".
- 2026-12-04: caught up with main (weapon-button lines, Chaos's Tactical tooltip font code); 677 tests pass and
  Chaos's looks are byte-identical to main's. This build is not installed yet: Tactical's text now carries the
  tooltip icons' characters, which need Contra's own tooltip font (next round) to draw as icons.
- 2026-12-04, Tactical tooltip font: "use font google sans nerd font for symbol and tooltip font bro", "approved bro".
  CCN Tip Code from Google Sans Code NF Propo, the Chaos icons, the box inside the Tactical archive. Modern and
  Classic unchanged (`4B9CD991`, `670D632A`); Tactical 64,639,055 bytes (`14C8C54D`); `CCNTipCode.ttf` 18,940 bytes
  (its hash changes with every build: a timestamp). Chaos's looks still byte-identical to main. 686 tests pass.
  Installed 2026-12-04 ("install bro"): all three looks into their `1\` folders (hashes checked) and the font for the
  user (a new process finds "CCN Tip Code" by name); Tactical is the look on. Check 14 passed 2026-12-05 ("contra
  look great too bri"): the box inside the Tactical archive wins and the game finds the per-user font.

- 2026-12-06, stealth badge + Seats / Garrison / Max (Chaos's round, same picks). Built in the worktree
  `.claude\worktrees\cameo-stealth-seats`, not installed yet: 1,469 buttons on 983 pictures, 296 with a can-hit badge,
  128 with a stealth badge (after the final review's fixes: no eye for mine / trap-only detectors, the Stealth
  General's Rebel keeps its ghost). 147 tooltips gain the new fields (68 Seats, 24 Garrison, 65 Max), all on the top
  line; against the installed Modern and Tactical archives every other tooltip is unchanged. Modern 64,623,848 bytes
  (`DBB33EDD`), Classic 64,623,848 (`EE058937`), Tactical 64,643,519 (`C5A6BFD4`); `CCNTipCode.ttf` 19,248 bytes (3 new
  icons: install it again with Tactical). 778 tests pass. Installed 2026-12-07 with Chaos's ("continue to install
  bro"): rebuilt in main with the same archive hashes, all three looks copied with one UAC (hashes checked), the new
  `CCNTipCode.ttf` installed for the user; backups `dist\backup\*.2026-12-07-before-stealth.*`. Checks 15-17 pending.
