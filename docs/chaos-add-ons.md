# Chaos add-ons

[Home](../README.md) | **Chaos add-ons** | [Contra add-ons](contra-add-ons.md) |
[What you need](what-you-need.md) | [Build & install](build-and-install.md) | [Credits](credits.md)

---

For **[C&C: Shockwave Chaos](https://www.moddb.com/mods/cc-shockwave-chaos)** 49. Each add-on's own page has the
exact install steps and an in-game checklist.

## Chaos Cameo Names

Details: [cameo-names-install.md](cameo-names-install.md)

- **Names:** the name on every button picture (build bar, unit orders, skills, upgrades, General's Powers, power
  shortcut strip) and on the selected unit's big picture, its upgrade pictures, build queues and transport passengers.
- **Icons:** house / soldier / tank / jet on build buttons, star = General's Power, lightning = superweapon, up arrow =
  paid upgrade.
- **Three looks**, one add-on each (turn on only one): **Modern** (Arial Narrow Bold), **Classic** (Tiny5 pixel
  capitals, old C&C style), **Tactical** (Rajdhani Bold, long names wrap).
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

## Chaos Tooltip Marks

Details: [tooltip-marks-install.md](tooltip-marks-install.md)

`+ STRONG vs.` / `- WEAK vs.` at the start of the Strong/Weak lines in button tooltips, so they stand out (the game
draws tooltips in one color, so marks instead of colors).

## Chaos Private Tweaks

Details: [private-tweaks-install.md](private-tweaks-install.md)

Generals Challenge missions only: money, a 20-minute truce, a superweapon rule, 30-second strike warnings with a red
ring, weapon changes on Dr. Thrax and General Townes, and a defense checklist (what to build, where and by when) on
Dr. Thrax's mission.

## Chaos Avenger Reach

Details: [avenger-reach-install.md](avenger-reach-install.md)

Every Avenger (normal, Laser General's, Superweapon General's) shoots down missiles out to 180 instead of 100, and the
circle under it is drawn to match. Every game mode, enemy AI Avengers included.

## Chaos Zoom Out

Details: [zoom-out-install.md](zoom-out-install.md)

Test: the camera can rise to 450 instead of Chaos's 390, so about 1.3x more ground fits on screen. Every match opens
at that height, and scrolling in works as before.

## Overlord Fix (`OverlordFix.asi`)

Details: [exe-patch-install.md](exe-patch-install.md#overlord-fix-add-on-overlordfixasi)

Not a GenLauncher add-on: a small file for the game's `MSS` folder that fixes the Overlord tank/truck drawing crash
(Avenger turret, Warhog pods...) in memory when the game starts, before GenTool loads. The exe file stays as it is, so
it works with GenTool. Logs to `%TEMP%\OverlordFix.log`. Built by `build_overlord_asi.py`.

## Unit Lookup page

Details: [unit-lookup.md](unit-lookup.md)

Not an add-on: one offline web page for the phone (`dist\unit-lookup.html`). Type a unit's or building's name and see
its numbers, who builds it, its armor, Chaos's Strong/Weak lines and your general's 5 units that hurt it most. Built by
`build_unit_lookup.py`.

## Experiments

| Name | What it is | Details |
|---|---|---|
| Chaos Range Rings Test | Rings on the ground around buildable defenses at the edge of their reach. | [spike_range_rings.py](../spike_range_rings.py) |
| Engine Fix (`modded.exe`) | Not an add-on: GenLauncher's game exe with 37 bytes changed. The same Overlord fix plus 4 GB of memory. With GenTool (GenLauncher's default) a changed exe gives a black screen, so use the Overlord Fix above instead. Built by `build_exe_patch.py`. | [exe-patch-install.md](exe-patch-install.md) |
