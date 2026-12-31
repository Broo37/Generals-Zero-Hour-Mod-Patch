# Heroic helicopter lag: per-map fix

> **Status 2026-12-30, later the same day: undone, replaced by an engine fix.** The real cause is an engine bug, not
> the blockers themselves: a change of the map border (script action `MAP_SWITCH_BORDER`) puts every object back into
> the collision grid, sealed passengers too. GLA07 and GLA08 switch the border; GLA04 never does and ran fine with
> 2970 blockers. Our Vanguard build now keeps sealed passengers out of the grid (fork branch `rider-grid`, GXHud.ini
> `PassengersOffGrid`, always on). Seen in a loaded GLA07 save: after a border switch 1090 passengers in the grid and a
> step of about 8 ms without the fix, 33 and 1.1 ms with it. The 85 map files were put back with
> `python -I build_pilot_dummies.py --undo` (85 put back, 0 left), so Chaos's rule (no Pilot in a Heroic helicopter)
> holds on every map again. The tool stays as a stopgap for a game build without the engine fix.

## What was wrong (as understood when this was written)

In Chaos v49 a Comanche (plain, Air Force, Laser, Super Weapon) or the Super Weapon Heli Train that reaches Heroic rank
gets 99 hidden objects (`AmericaPilotNoCanEnterDummyObject`) put inside it. Their only job is to stop a Pilot from
entering a Heroic helicopter. The game checks every one of them for collisions on every step: 10 Heroic Comanches =
1000 objects. In the user's GLA07 match that made a game step take 7.8 to 11.8 ms (a clean map: 1.4 to 3 ms).

## The fix

A block at the end of the map's `map.ini` takes that one module off the five helicopter kinds, for that map only:

```ini
Object AmericaVehicleComanche
  RemoveModule ModuleTag_PilotEnter02
End
```

(and the same for `AirF_`, `Lazr_`, `SupW_AmericaVehicleComanche` and `SupW_AmericaVehicleHeliTrain`).

Side effect: on these maps a Pilot can enter a Heroic helicopter. Nothing else about the helicopter changes.

A save made before the fix still loads; the helicopters in it keep the blockers they already hold. A new match starts
clean.

## Installed 2026-12-30 (Vanguard Maps only)

- `python -I build_pilot_dummies.py --only <the 85 Chaos campaign folders>`: every folder named `GLA/USA/China NN Chaos ...`
  whose map names one of the five kinds. 75 had a map.ini, 10 got a new one.
- Left alone: `GLA04 Chaos Stealth Ver2 (PROBLEM)` (udr's untouched map), and the 25 maps from other authors that name
  these helicopters (Battle for Arthandir 1-6, [Coop] and [Mission] maps, Desert Gauntlet v2). `--list` shows them.
- GenLauncher's Maps folder: not touched (the user's call: Vanguard only).
- Old files: `Documents\GeneralsX\GeneralsZH\Maps_backup_2026-12-30_pilot_dummies_map_ini`.

Undo (puts every old map.ini back; a map.ini changed since is left alone and named):

```powershell
python -I build_pilot_dummies.py --undo
```

Run the builder again after a play-as set or a Soft copy is rebuilt: a rebuild writes that map's map.ini anew.

## Checked

- 22 tests (`tests/test_pilot_dummies.py`), against the installed Chaos data and the real GLA07 map.
- Seen in a loaded save (hidden game, staged build medals-join 1ba48c5):
  - control, the same block with a tag that does not exist: the map does not load (`Error parsing INI file ... map.ini`),
    so the game does read this block and does look the tag up;
  - the real block: saves 52 (GLA07 Chaos Toxin), 49, 50, 51 (GLA07, GLA08, GLA09 Chaos Stealth Ver2) load.
- Not seen yet: the effect itself. It needs a new match.

## The user's check

Start a NEW match of GLA07 Chaos Toxin (or GLA07 / GLA08 Stealth), play until the Comanches show up, then tell Claude.
The diary should show no `AmericaPilotNoCanEnterDummyObject` line under `[GXPART]` and a game step near 3 ms instead of 8.

## Open

- What makes the placed helicopters Heroic from the start was not found (no rank on them in the maps, no "born Heroic"
  module in Chaos).
- Why objects held inside a helicopter still count for collisions is an engine question; a fix there would cover every
  map and mod at once. Not built.
