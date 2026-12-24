# Vanguard live button names: design

Date: 2026-12-24. Status: approach approved by the user in chat; this is the written form.

## Intent

The user plays Shockwave Chaos on our own Generals Vanguard build. Names, kind icons and badges on unit,
building, upgrade and power buttons come today from the add-on "Chaos Cameo Names Tactical": 75 MB of redrawn
120x96 pictures with everything painted in. The user wants "a cleaner solution", and asked to make the mod
better where that comes for free.

On Vanguard we own the game code, so the game draws the name and badges on top of the button's normal picture
while it draws the bar.

## Goals

1. Every button that shows a name today shows the same name, drawn by the game at screen size.
2. The kind icon, can-hit badge, stealth tiles and low-power badge keep their meaning and place.
3. The picture archive shrinks from 75 MB to the few pictures that are our own art.
4. A mod we never built a list for still gets names (the game's own text).
5. Names and badges can each be switched off in a settings file, and the name size can be changed there.
6. The user's font-file choice (`GXFont.ini`) applies to button names.
7. Stock pictures that Vanguard has in HD (240x192) show in HD under Chaos, where Chaos did not repaint them.

## Non-goals

- Upscaling Chaos's own ~600 pictures. The user moved that to a separate later project (2026-12-24).
- Any change to tooltips. The tooltip text the Cameo Names add-on ships (numbers, damage, Affects lines) stays
  byte for byte.
- GenLauncher or the retail game. They keep the picture add-ons.
- The Field Desk row for the new settings. That launcher belongs to the vanguard-mod-manager chat; this design
  only defines the file it would write.
- Contra and other mods get fallback names only. A tuned list for them is later work.

## Anti-goals

- A button showing the wrong unit's name. Several UI places show a picture that is not the button's own command
  (build queue, passengers, garrison). A wrong name is worse than no name.
- Names on buttons that are not things: Options, Communicator, Idle Worker, Beacon, promotion button, empty
  passenger slots, the observer's player list.
- A frame-rate cost the user can feel. The user watches FPS closely.
- Changing simulation code. Everything here is client-side drawing; the build's source id must not move because
  of this feature.

## Constraints

- Engine: fork `Broo37/GeneralsVanguard`, one branch per change off the 0.9.96 source commit `95560b4`, merged
  into `try-all` for test builds. Fork commits carry no AI attribution lines and no personal names.
- Another chat is changing `GXSpectatorHud.*`, `GXOwnLook.h`, `GXFactionTheme.h`, `GXTooltip*.h`,
  `ControlBar.cpp/.h` (second column). `W3DPushButton.cpp`, `GadgetPushButton.cpp/.h`, `Gadget.h` and the
  `ControlBarCommand*.cpp` files were untouched in the last 40 commits on `try-all`. Edits to `ControlBar.cpp`
  stay small and local so merges stay easy.
- `Core/GameEngine/Include/Common` is inside the simulation source digest: no new fields there.
- Text drop shadows do nothing in this engine (`W3DDisplayString::draw` ignores them), so legibility needs a dark
  plate behind the text.
- The mod's archives beat `GeneralsXPatch`; inside the mod folder the last archive in name order wins.
- cnc-generals builds read the installed Chaos and never edit it. `dist\` is not committed.

## Approaches considered

| | A. List only | B. Game text only | C. List, with game text as fallback |
|---|---|---|---|
| Name source | a small file our builder writes | the game's own strings | list first, then game strings |
| Keeps tuned names and badges | yes | no | yes |
| Works on an unbuilt mod | no | yes | yes, plain names |
| Engine work | medium | large (badges computed live) | medium plus a little |

Picked: **C** (user: "i approved the design"). A leaves other mods nameless; B throws away the name tidying and
the badge rules already checked in game.

## How it works

### The list file

`Data\GXButtonNames.txt` inside the mod archive, UTF-8, read once per match start by the game. One line per
entry, tab-separated, `#` starts a comment line:

```
B	<CommandButton name>	<short name>	<kind>	<air>	<ground>	<detect>	<hide>	<power>
T	<ThingTemplate name>	<short name>	<kind>	<air>	<ground>	<detect>	<hide>	<power>
U	<Upgrade name>	<short name>
```

- `kind`: one of the icon kinds `tools/cameo_names.py` already uses, or empty.
- `air`, `ground`: `now`, `later`, `off` or empty (the can-hit badge).
- `detect`, `hide`: the stealth tile levels as the builder has them today, or empty.
- `power`: `1` when the thing needs power, else empty.
- `B` rows cover what `collect()` covers today (command bar, General's Powers, power strip). `T` rows are the
  same names keyed by the object, for places that picture an object without its build button (queue,
  passengers, garrison, portrait). `U` rows the same for upgrades.
- A power with science levels has one button per level; each level's button gets its own `B` row, as today.

### What a button knows

Each push button gets a small "name source": a kind (none, button, thing, upgrade) and a pointer. It lives in
`PushButtonData` (`Core\GameEngine\Include\GameClient\Gadget.h`), with a setter and getter beside the hotkey
label's in `GadgetPushButton.cpp/.h`.

| Place | Name source set to |
|---|---|
| `ControlBar::setControlCommand` | the CommandButton; none for `NonCommand_*` buttons and exit commands |
| `copyImagesFrom` call sites (power levels) | the level's CommandButton |
| Build queue (`populateBuildQueue`) | the unit's ThingTemplate or the UpgradeTemplate; none when the slot is reset |
| Passengers and garrison (`populateInvDataCallback`, `populateButtonProc`) | the passenger's ThingTemplate; none for an empty slot |
| Observer player list | untouched, so none |

### Drawing

In `W3DGadgetPushButtonImageDrawOne`, right after the picture is drawn and before the veterancy overlay, clock
and highlight: a dark strip along the bottom and the name centred in it, then the badges in the top corners.
The hotkey plate is still drawn last, on top. A disabled button dims the strip and text the way the picture is
dimmed.

- Name lookup: the list row for the source; if none, the game's own text (CommandButton text label with the
  hotkey mark removed, `ThingTemplate::getDisplayName()`, the upgrade's display name). Empty or `MISSING:` text
  draws nothing.
- Fit: one line at full size if it fits the button width less 4 px; else two balanced lines at the largest size
  at which both fit; the same rule as `tactical_fit` today. Size comes from the button's height, like the hotkey
  badge does, times the `NameSize` setting.
- Font: the game's bold UI face through `TheFontLibrary->getFont`, so `GXFont.ini` replaces it.
- Cost: one cached `DisplayString` per (name, font size); a row is looked up through a hash table; nothing is
  allocated per frame.
- Badges are small pictures from one sheet the add-on ships (`GXBadges.tga` + a MappedImages INI): the kind icon
  top right, can-hit and stealth tiles top left, as on the Tactical pictures.
- Low-power badge: yellow only while the local player is short of power; otherwise the plain kind icon. (Today
  it is painted on every powered building all the time.)

### Portrait and its five upgrade pictures

`CameoWindow` and `UnitUpgrade1..5` are set directly with `winSetEnabledImage`. `setPortraitByObject` sets the
name source there too (the disguise-aware ThingTemplate, each UpgradeTemplate). This is the second engine step,
after the command bar works.

### Settings

`GXNames.ini` in the user data folder (`Documents\GeneralsX\GeneralsZH`), read once at match start, parsed like
`GXFont.ini`:

```
Names = On          ; Off: no names
Badges = On         ; Off: no badges
NameSize = 100      ; percent, 60 to 160
```

No file means all defaults. Unknown keys are ignored.

### The add-on archive

`build_cameo_names.py` gains a fourth look, `live`, written to `dist\!!ChaosCameoNamesLive.gib`:

- `Data\GXButtonNames.txt` and the badge sheet with its MappedImages INI.
- `Data\Generals.str`: exactly what the Tactical look ships today.
- `Data\INI\CommandButton.ini`: Chaos's, with only the changes that are not name pictures: the Heavy Weapons
  Plant overlay and the 36 own-art buttons.
- The own pictures (Vehicle Crew, own button art, real-model redraws) as today.
- The Tactical tooltip box and font, as today.
- No redrawn name sheets.

It installs as its own add-on folder next to the other three looks; only one look may be on, as today. On a game
build without this feature the buttons simply show plain pictures.

### HD pictures (last step)

Vanguard's `GeneralsXPatch\!!GXCameoHD.big` holds 718 stock pictures at 240x192, but Chaos ships the same
MappedImages INI paths, so they never load under Chaos. 279 of Chaos's 882 distinct button pictures share a name
with an HD one. The builder compares each such Chaos picture with the HD one scaled down; where they match
within a threshold it writes a MappedImage row pointing that name at Vanguard's HD sheet, into its own INI file
in the live archive. Pictures Chaos repainted stay as they are. The count that passes is reported by the build.

## Order of work

1. Engine: name source, list reader, drawing on command-type buttons, settings file. Test build.
2. Builder: the `live` look and its tests. Install, user checks in game.
3. Engine: portrait and upgrade pictures; live low-power badge.
4. Builder: HD rows.

Each step ends with something the user can see in game.

## Checks

- Builder: unit tests against the installed Chaos, as the other looks have: every `collect()` entry has a `B`
  row; `T` and `U` rows agree with the `B` names; the `.str` equals the Tactical look's; no path clash with
  other add-ons.
- Engine: the list parser and the fit rule are pure functions in a header with no engine includes, so a small
  host test can run them. The silent load check must pass, and the source id must be unchanged by this branch.
- In game (the user): command bar, build queue, passengers, garrison, powers side bar, promotion screen,
  portrait; a power with levels; a disabled button; names off; badges off; a bigger `NameSize`; FPS on the
  USA08 save.

## Left to the builder

- Exact strip height, paddings and badge sizes: match `paint_tactical` proportions; the preview
  `previews\vanguard-live-names-1-compare.png` is the reference.
- What to do when the hotkey plate sits in a bottom corner and covers part of the name (today's pictures have
  the same overlap).
- The match threshold for the HD comparison.
- Whether `GXNames.ini` needs a line in `GXUserDataMigrate.cpp`.

## My calls, not the user's

- Name size as in the preview, scaled with the button, adjustable by `NameSize`.
- Tab-separated text for the list (easy to diff and to read in a crash report).
- The live look is a fourth look of the existing builder, not a new builder.

## After the builder check (2026-12-24)

A fresh reviewer read this design against the code. What changed:

- **A row with an empty name means "draw no name".** Under Chaos the builder writes a row for every button in a
  used command set and for every object and upgrade that has a display name, so the game-text fallback is only
  reached on a mod with no list at all. Buttons the picture looks leave plain today (shared pictures whose users
  disagree, test labels, "-- Capture to..." sentences) get an empty-name row. (My call.)
- **`T` and `U` rows carry the object's or upgrade's own display name**, tidied as the unit panel is today
  (`_object_name`), not the name of whichever button builds it. The check is "every `B` row of a build button
  whose object has one name agrees with its `T` row"; the 36 own-art buttons are exempt. (My call.)
- **Font: Rajdhani Bold, as the Tactical look and the preview use**, shipped with our build's `fonts` folder;
  a font set in `GXFont.ini` replaces it. Arial Bold is the last fallback. `GXNames.ini` gets a fourth key,
  `NameFont = <face>`. (My call; the engine's plain bold UI face is wider and would wrap more names.)
- **Install on Vanguard** is unchanged from the wording above: the add-on folder in Chaos's `Addons` folder is
  what Field Desk lists and what `tools/vanguard_mod.py` copies into the mod folder; the live look takes the
  Tactical look's place in the exclusive LOOKS group.
- **Power levels:** `CommandButton::copyImagesFrom` changes the shared shortcut button and has no window, and
  `ControlBar.h` is inside the source id, so the level link is a side table in the new client header (shortcut
  button -> the level's button), filled at the two call sites.
- **Portrait:** `CameoWindow` is drawn by `W3DCameoMovieDraw`, not the push-button code. The strip-and-name
  drawing is one shared function, called from both.
- **HD rows** go in `Data\INI\MappedImages\HandCreated\`, which loads after `TextureSize_512` and overwrites.
- **Tests:** there is no host-test harness for the GX headers; the plan adds a small one (a standalone C++ file
  compiled in CI or locally) for the list parser and the fit rule.
