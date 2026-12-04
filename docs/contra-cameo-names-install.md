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
| Contra Cameo Names Tactical | `!!ContraCameoNamesTactical.gib` | Rajdhani Bold names; long names go on two lines |

It changes no gameplay. Contra's files are never changed: the add-on brings its own pictures, a copy of Contra's
`CommandButton.ini` with only `ButtonImage` and `DescriptLabel` lines changed, and Contra's `Generals.str` with the marks,
corrected lines and one tooltip text per button that gets lines.

**Online:** everyone in the match needs the same add-on, because it changes an INI file. Otherwise turn it off.

Design: `docs/superpowers/specs/2026-12-03-contra-cameo-names-design.md`. Code: `tools/contra.py` (Contra reader and
the line corrections), `tools/cameo_names.py`, `build_contra_cameo_names.py`. Tests: `tests/test_contra.py`.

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
4. **Turn them on** in GenLauncher: select **Contra**, turn on one look (Classic is yours) and keep **HD Cameos** on.
   Contra's **Control Bar Pro** can stay on: it changes the bar, not the button pictures.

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

## Results

- 2026-12-03: built and installed (all three looks, off in GenLauncher). The user turned Tactical on: "i choose
  cameo tactical and its really good".
- 2026-12-04: caught up with main (weapon-button lines, Chaos's Tactical tooltip font code); 677 tests pass and
  Chaos's looks are byte-identical to main's. This build is not installed yet: Tactical's text now carries the
  tooltip icons' characters, which need Contra's own tooltip font (next round) to draw as icons.
