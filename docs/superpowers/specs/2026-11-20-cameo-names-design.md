# Chaos Cameo Names: design

Date: 2026-11-20. Status: approved 2026-11-20 (user picked the "smallest" size in
`previews/cameo-names-preview-3.png`: "smallest is good bro"). Size: small project (one new add-on, built by a script).

## Intent

The user is new to Shockwave Chaos's many units and wants to tell them apart at a glance while building. Each unit
and building button picture (cameo) shows the unit's **name** along the bottom and a small **kind icon** in the top
right. The user picked the look from two previews (`previews/cameo-names-preview.png`, style B, and
`previews/cameo-names-preview-2.png` with icons) and approved the wording in `previews/cameo-names-list.xlsx`.

## Goals

- All 641 build buttons in the list (every general, units and buildings) get a picture with name + icon.
- Look (style B, "smallest" size): every picture is drawn at 120 x 96 (twice the usual 60 x 48), then a dark strip
  with the name in white (Arial Narrow Bold, black outline, font 15% of the picture height) goes along the bottom.
  A name goes on two lines when one line would need a font under 80% of that size. The text is Chaos's own name
  (from `Data\Generals.str`), without the hotkey marker `&`.
- Kind icon in the top right on a small dark badge (icon 13% of the picture height): building = house,
  infantry = soldier, vehicle = tank, aircraft = jet. The 4 entries that are none of these (Executioner, Balrog,
  salvage crate car) get no icon.
- Units that share a picture in Chaos (66 entries) each get their own copy, so each shows its own name.
- A separate add-on, **Chaos Cameo Names**, switched on or off in GenLauncher, on in every game mode.

## Non-goals and anti-goals

- No gameplay change of any kind. Only which picture a build button shows changes.
- Chaos's own picture files stay untouched; the production queue and other screens keep Chaos's pictures.
- Not part of Chaos Private Tweaks: either add-on works without the other.

## Approaches

1. **Paint onto Chaos's picture sheets in place.** Shared pictures could only carry one name, every other screen
   that uses the picture would show the name too, and doubling all 85 sheets would add a lot of texture memory.
2. **New pictures in our own sheets (chosen).** Each named picture goes into new 1024 x 1024 sheets of ours; a new
   picture-list file names them; a copy of Chaos's button file points the 641 build buttons at them. Shared
   pictures get separate copies for free, memory grows by only the new sheets (about 7 x 3 MB), and Chaos's files
   stay as they are.
3. **Let the game draw the text.** The game's build buttons don't draw text; it would need a custom game exe.

## How it is built (Claude's calls)

- A build script (like `build_private.py`) reads Chaos's archives every time, so a Chaos update needs only a
  rebuild. It writes `dist\!!ChaosCameoNames.gib` holding:
  - `Art\Textures\CCN_Cameos_NN.tga`: 24-bit TGA sheets like Chaos's, each picture 120 x 96 with a 1 px gap.
  - `Data\INI\MappedImages\TextureSize_512\CCN_CameoNames.ini`: one picture entry per new picture.
  - `Data\INI\CommandButton.ini`: Chaos's file with only the `ButtonImage` line of each listed build button changed.
    The `!!` name makes this copy win over Chaos's.
- Install like the other add-on: copy to `<game>\GLM\Shockwave Chaos Mod\Addons\Chaos Cameo Names\1\`, register in
  GenLauncher if it isn't listed (back up its settings file first), then turn it on.

## Testing

- **Offline:** the button file equals Chaos's except the `ButtonImage` of the listed buttons; every new picture
  entry points inside its sheet; every listed button has its name and kind; the archive holds exactly the expected
  files.
- **In game:** names and icons show on build buttons for a few generals; no button lost its picture; the game runs
  as smoothly as before.

## Known limits

- A Chaos update that changes `CommandButton.ini` needs a rebuild of this add-on, or the old copy would hide the
  update. The rebuild is one command.
- Long names cover more of the picture (two lines, about a third of its height).

## Part 2: names on every unit and building button, and the General's Powers screen

Date: 2026-11-23. Status: approved 2026-11-23 ("your judgement is right bro, lets go build it"). Size: small change
to this add-on.

### Intent

The user asked to put the names on each unit's own buttons too ("like attack, maybe skill name"): when a unit or
building is selected, every button on its command bar shows its name, so the user can read what a button does
without hovering. Claude proposed adding the General's Powers screen (where promotion points are spent) and the user
agreed.

### Goals

- Every button in a command set that some object uses gets a named picture, not just build buttons: orders
  (Attack Move, Guard, Stop, Sell, Exit...), skills and powers, weapon fire/switch buttons, and upgrades.
- Every General's Powers button (`PURCHASE_SCIENCE` in the PlayerTemplate science command sets) gets one too. Its
  name comes from the science's `DisplayName`, the same text the game's tooltip shows.
- Same look as the build buttons (120 x 96, name strip at the "smallest" size) but **no kind icon**: house, soldier,
  tank and jet don't fit a skill or an upgrade.
- Names are Chaos's own text, jokes included ("STAHP" on Stop).
- 2026-11-29 (user: "on chaos own mistake just correct the stray dot or symbol"): Chaos's slips are tidied, its
  spelling is not ("Camoflauge" stays). A stray end dot goes ("Taunts.", "Scout Car."; "B.L.T." keeps its dots), a
  space before a colon goes ("Military Doctrine : War Wolf"), a leftover test label before "|" goes ("Rider 2 Test |
  Anti-Infantry Gun" shows "Anti-Infantry Gun"), and the line-break code `\n` becomes a space ("Crate \n Drop").
- Fix: Chaos ends 60 command sets with `END` in capitals. The game reads that as the end of the block (Chaos works),
  but our reader didn't, so 74 GLA worker build buttons (Thrax, Demo, ...) were missed. Blocks now end on any case.

### Non-goals

- ~~The power shortcut strip (`SPECIAL_POWER_FROM_SHORTCUT` buttons): drawn too small for readable text.~~
  Reversed 2026-11-26 at the user's request: with Ctrl Bar Pro the strip buttons are 75 x 60 vs 88 x 70 on the
  command bar, so the same pictures read fine. The PlayerTemplates' `SpecialPowerShortcutCommandSet` sets are now in.
- Buttons without a name or a picture in Chaos stay as they are (they are hidden or unused).

### Approaches

1. **Extend this add-on (chosen).** It already carries the copy of `CommandButton.ini`; the new buttons are more
   `ButtonImage` lines in the same copy and more pictures on more sheets of ours.
2. **A second add-on.** Ruled out: two add-ons can't both replace `CommandButton.ini`; the one loaded first would
   hide the other's changes.

### Known limits

- About 1,100 named pictures on about 15 sheets (about 45 MB of 24-bit sheets, up from 6 sheets). The game loads a
  sheet only when one of its pictures is drawn.
