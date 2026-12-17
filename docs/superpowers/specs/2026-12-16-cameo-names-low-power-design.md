# Cameo Names: low-power badge (design, 2026-12-16)

## Intent

The user plays defense first. A defense that needs power stops shooting when the base runs low on power, and
nothing on the build button says which ones do. The low-power badge shows it before you build.

The user picked three ideas on 2026-12-16 ("what cameo mod that can we do more bro?"): the low-power badge, an
upgrade "Affects" line and power level numbers. This design covers the low-power badge only. The user's words:
"on low power lets plan and do preview first bro, execution is wait for me". After the preview and plan came
"continue bro".

## The rule (verified in source)

`Player::onPowerBrownOutChange` calls `iterateObjects(doPowerDisable)` (GeneralsMD Player.cpp). When the player's
power is not enough, every object with `KindOf` POWERED gets `DISABLED_UNDERPOWERED`, and the game draws its
"Disabled" icon over it (Drawable::drawDisabled). Defenses stop, and superweapon timers pause
(setDisabled → pauseAllSpecialPowers). Nothing else switches off.

So the badge shows on an object exactly when its `KindOf` holds POWERED. A build stub follows its BuildVariations,
and the variations must agree (same rule as can-hit and stealth). No upgrade changes KindOf, so there is no
"later" level.

## What the user sees

- The top-right icon badge (house, soldier, tank or jet) on a POWERED object's picture is filled **yellow**
  (255, 214, 64) with a dark icon, in the style of a "now" tile. Every other badge stays dark with a white icon.
- User's idea (2026-12-16): "house icon on top-right give the color ... for low power". They first said sky
  blue. Claude pointed out that sky blue is already the "can hit aircraft" tile colour, and the user picked
  "Yellow (Recommended)".
- This applies in all 3 looks (Modern, Classic, Tactical), on button pictures and on redraws (selected-unit
  portrait, unit picture in the build queue), but only where every use agrees.
- Badge only: no tooltip words (same as the stealth round's "Badge only" pick).
- Preview: `previews/cameo-names-low-power.png` (Classic rows today / yellow, plus Modern and Tactical).

## Expected results (survey 2026-12-16)

- Chaos: 61 POWERED build buttons, 37 names (56 buildings, 4 soldiers, 1 vehicle). Every one has a kind icon.
  Anchors: Gattling Cannon yes, Patriot Missile System yes, Particle Cannon yes, Chrono Soldier yes, Fire Base
  no, power plants no.
- Contra: 80 POWERED build buttons, 38 names (75 buildings, 6 vehicles). Anchors: Propaganda Center yes,
  Gatling Cannon yes.

## Approaches considered

- A: a plug tile in the corner above the name. Rejected: its height moves with the name length, and it touches
  the can-hit block on 3-line names.
- B: a plug tile as a third row of the top-left badge block. This was Claude's first pick.
- C: a bolt tile. Rejected: the bolt already marks superweapon power buttons (top right).
- D (picked by the user): colour the existing top-right icon badge. It adds no new tile, keeps a fixed place,
  and works for units too.

## Build notes (Claude's calls)

- `low_power(chaos, obj)` returns True / False, or None when the object is missing or the variations disagree.
  Only True paints.
- `Entry` and `Redraw` gain a `power` field (default None). `cell_key` becomes a 6-tuple, so a picture shared
  by a powered and an unpowered use gets separate cells or, for redraws, no yellow.
- `_badge(base, kind, power=False)`: same box as today. When powered, it is opaque yellow (drawn at 4x and
  scaled down) with the icon in `ON_TILE`.
- Each build script's count line adds "N with a low-power badge".
- Contra uses the same code (no Contra-specific change expected).
