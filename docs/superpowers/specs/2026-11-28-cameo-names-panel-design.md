# Cameo Names: unit panel, build queue and passengers (short design)

Asked by the user 2026-11-28 (screenshot of the bottom-right unit panel: "can you give the name too and the small image
too (upgraded)?", then "your pick bro, also please find the other image that have not text too"). Small change.

## Why

Cameo Names puts the name on every command button, but the same units and upgrades still appear without names in
other parts of the screen: the big picture of the selected unit, the small upgrade pictures under it, a factory's
build queue, and the units inside a transport or bunker. The user wants those named too, in the same look.

## Goals

- The selected unit's big picture shows the unit's name.
- The small upgrade pictures under it show the upgrade's name (they light up once bought, as now).
- Build queue entries and transport / bunker passenger buttons show the unit's (or upgrade's) name.
- In all three looks (Modern, Classic, Tactical), with the same icons as the buttons: house / soldier / tank / jet for
  units, up arrow for paid upgrades.

## Non-goals and anti-goals

- No copy of any Chaos gameplay file. Repointing each unit's picture would mean copying 676 Chaos Object INI files
  (20 MB), which would quietly undo Chaos balance changes after an update. Anti-goal.
- Never a wrong name: a picture Chaos shares between differently named units (33 portraits, for example Humm-Vee /
  Advanced Humm-Vee, Battlemaster / Command Tank) stays as Chaos drew it.
- General portraits, flags, medallions, score and load screens are not unit pictures; out of scope.
- No change to the command buttons themselves (they keep their own named pictures).

## Facts found (2026-11-28)

- Engine source (TheSuperHackers GeneralsGameCode, `Core/.../ControlBar.cpp`, `ControlBarCommand.cpp`): unit panel
  big picture = Object `SelectPortrait`; panel upgrade pictures = Object `UpgradeCameo1`-`5` -> Upgrade `ButtonImage`;
  build queue = Object `ButtonImage` (units) or Upgrade `ButtonImage` (upgrades); passenger / garrison buttons =
  Object `ButtonImage`.
- `INIMappedImage.cpp`: a MappedImage defined again updates the existing picture's fields (later file wins).
  `Image.cpp` `ImageCollection::load` reads the user folder, then `MappedImages\TextureSize_<n>`, then
  `MappedImages\HandCreated` last. `INI::loadDirectory` reads every archive's files in a folder, sorted by name
  ignoring case. MappedImages are loaded without the INI checksum (no Xfer), so redefining them adds nothing online.
- Chaos v49: 483 named portraits (most 120 x 96, the size of our cells), 478 unit pictures (Object `ButtonImage`,
  457 of them already a named build-button picture), 107 upgrade pictures. Shared with different names: 33 portraits,
  33 unit pictures, 5 upgrade pictures. Portraits are defined in Chaos's `TextureSize_512\S?UserInterface512.INI` and
  `HandCreated\HandCreatedMappedImages.INI`.

## Approaches

1. **Repoint per unit / upgrade** (copy Object INIs and Upgrade.ini with new picture names): exact names everywhere,
   but copies 676 gameplay files plus Upgrade.ini (prices, build times). Rejected (anti-goal above).
2. **Redraw the pictures by name** (picked, the user said "your pick"): define Chaos's own picture names again in a
   file the game reads last, pointing at named copies on our sheets. No gameplay file copied; shared pictures stay
   unnamed. My call after the source check: upgrades use this too instead of patching Upgrade.ini as first proposed
   (no gameplay file at all; costs the 5 shared upgrade pictures their name).

## How (decided)

- Every picture shown as a portrait, unit picture or upgrade picture by an object or upgrade the player can have
  (buildable, or with a command bar; upgrades listed in `UpgradeCameo1-5` or bought by a button) is collected with the
  name it would show there. It gets a named copy only if all its uses agree on one non-empty name and one icon.
- Names: unit = its DisplayName from Chaos's Generals.str; upgrade = its DisplayName. Icons as the buttons do.
  179 of these differ from the build button's name, mostly Chaos jokes ("Bush Wookie" for Bullshit Sniper, "Cold
  Fissusion Reactor"); they stay as Chaos wrote them (user, 2026-11-29: "if that the jokes, we adapt to jokes").
  Slips are tidied as on the buttons (see the 2026-11-20 design).
- Where a named copy for the same picture + name + icon already exists (a button's), reuse that cell; otherwise paint
  a new cell with the active look's painter.
- Redefinitions go to `Data\INI\MappedImages\HandCreated\zz_CCN_Redraw.ini` (HandCreated is read last; "zz" sorts
  after Chaos's file), each block with all five fields (Texture, TextureWidth, TextureHeight, Coords, Status = NONE).
- Same add-on archives and folders as today (one per look); same rebuild rule after a Chaos update.

## Left to the builder

Sheet names / numbering for the new cells, function names, test layout, install doc wording and new in-game checks
(unit panel, upgrade pictures before/after buying, build queue, passengers, an unnamed shared portrait such as the
Humm-Vee). Install waits for the user's go (UAC prompt).
