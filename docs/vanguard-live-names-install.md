# Cameo Names Live (Generals Vanguard only)

The fourth look of Chaos Cameo Names. In the other three looks every button picture is repainted with its name and
badges (about 75 MB of picture sheets). In Live the pictures stay as they are and **our own Generals Vanguard build
draws the name and the badges itself**, at screen size, so they are sharp at any button size.

Design: `docs/superpowers/specs/2026-12-24-vanguard-live-names-design.md`. Plan:
`docs/superpowers/plans/2026-12-24-vanguard-live-names.md`.

## What it needs

- **Our own Vanguard build with live names** (fork `Broo37/GeneralsVanguard`, branch `live-names`, in `try-all`).
  On GenLauncher's game, on Vanguard's stock build, or on an older build of ours, this look shows **plain pictures
  with no names**: use Tactical there.
- `fonts\Rajdhani-Bold.ttf` beside the game's exe (the build looks for it there; without it names are drawn in Arial
  bold). The file is in the fork at `resources\fonts\`.
- Only one Cameo Names look at a time (Modern, Classic, Tactical or Live): they ship the same file paths.

## What is in it

`dist\!!ChaosCameoNamesLive.gib`, about 6.5 MB:

| File | What |
|---|---|
| `Data\GXButtonNames.txt` | The list the game reads: 1,815 buttons, 1,577 units and buildings, 119 upgrades. One row each: name, icon kind, can-hit and stealth tiles, low-power flag |
| `Art\Textures\GXBadges.tga` + its INI | The badge pictures (kind icon, yellow low-power version, can-hit / stealth blocks), drawn at twice their old size |
| `Data\Generals.str` | Tactical's tooltips, byte for byte |
| `Data\INI\CommandButton.ini` | Chaos's, with each button's tooltip pointer, the Heavy Weapons Plant's buttons, and the 36 buttons that have their own picture |
| `Art\Textures\CCN_OwnArtLive.tga` + its INI | Those own pictures at 240 x 192 |
| `Data\INI\MappedImages\HandCreated\zz_CCN_HDCameos.ini` | 192 Chaos pictures that are still the plain game's, pointed at Vanguard's HD versions (`GeneralsXPatch\!!GXCameoHD.big`). The other 195 with the same name are Chaos's own repaints and stay Chaos's |

Next to it, as for Tactical: `!!!!!!ChaosTipFont.gib` (the tooltip box) and the tooltip font `CCNTipMono.otf`
(already installed for Tactical).

## Build

```powershell
python -I build_cameo_names.py --style live
```

Rebuild after a Chaos update, after a change to the Heavy Weapons Plant add-on, and after a Vanguard update that
changes its HD pictures.

## Settings (the player's)

`Documents\GeneralsX\GeneralsZH\GXNames.ini`, read at the start of each match. All lines are optional:

```ini
Names = On        ; Off: no names
Badges = On       ; Off: no badges
NameSize = 100    ; percent, 60 to 160
NameFont =        ; a font face name; empty = Rajdhani Bold
```

## Differences from Tactical

- Names are in build queues, passenger and garrison slots, on the portrait and on the upgrade pictures beside it by
  what the slot shows (the unit, the upgrade), so two units that share a picture each get their own name. The GLA
  Vehicle Crew needs no picture copy for it any more.
- The yellow low-power badge is yellow **only while your power is short**; otherwise it is the plain icon.
- A power with levels shows the name of the level you own.
- A mod without a list still gets names: the game falls back to its own text for the button, unit or upgrade.

## In-game checklist

Play any Chaos mission or skirmish on our Vanguard build with the Live look on.

| # | Look at | Expect |
|---|---|---|
| L1 | A factory's build buttons | Name on a dark strip at the bottom, sharp; kind icon top right; can-hit block top left |
| L2 | A long name (e.g. "Burton's Special Equipment") | Two lines, nothing cut off |
| L3 | Build queue while training | Each slot shows the unit's name; an empty slot shows nothing |
| L4 | A loaded transport and a garrisoned building | Each passenger slot shows that unit's name |
| L5 | Select a unit | Portrait has its name; the upgrade pictures beside it have theirs (grey when not bought) |
| L6 | General's Powers screen and the side strip | Names on the powers; a power with levels shows the level you own |
| L7 | Run short of power | Powered buildings' and superweapons' icons turn yellow; back to plain when power is back |
| L8 | Stop, Guard, Attack Move, Sell | Named as in Tactical |
| L9 | The Options / Idle Worker / General's star buttons | No name |
| L10 | A plain-game picture (e.g. Nuke launch button, RPG Trooper portrait) | Sharper than before (HD) |
| L11 | `Names = Off` in GXNames.ini, new match | No names, badges still there |
| L12 | Frame rate on a busy save (USA08) | No drop against Tactical |
| L13 | A dozer's build buttons | A building that uses power shows a yellow number (like -4) where its house icon was; a power plant a green one (like +5); a building that uses none keeps the house |
| L14 | Have less spare power than a building needs | That building's number sits on a red box; build a power plant and it goes back to yellow |
| L15 | Run short of power | Powered buildings' numbers sit on the yellow box |

Results go here once played.

## As built

- Name size: 0.117 points per pixel of button height (Tactical's 15 px on a 96 px picture), one line if it fits the
  button width minus 4 px, else two balanced lines, shrinking down to 6 points.
- The strip: black at 165 of 255 (120 when the button is disabled); white text, grey (165) when disabled.
- Drawn after the picture and before the veterancy overlay, the build clock, the border and the hotkey plate.
- The list, the settings and the badge pictures are read again when the control bar resets (a new match, a loaded
  save).
- Nothing in it is read by the simulation; the build's simulation source id is the base's.
