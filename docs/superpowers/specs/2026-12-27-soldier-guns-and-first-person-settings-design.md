# Soldier guns and the First Person settings page (2026-12-27)

The user: "go soldier guns bro, on first person mode please make it new menu settings, with first to enable it and the rest is
the other granular settings". Step 3 of first person. Driving tanks is not part of it.

## Where to find it
Options (main menu, or Esc in a match) → **FIRST PERSON**, top right. Accept saves to `GXHud.ini` and counts at once.
Defaults fills in the normal values, Cancel and Esc close without a change.

## The settings (`GXFirstPersonRule.h`)
| Row | Line in GXHud.ini | Normal | Needs |
|---|---|---|---|
| **First person** (all of it) | `UnitEyes` | on | - |
| Play the soldier yourself | `PlaySoldier` | on | First person |
| Play at once | `PlaySoldierAtOnce` | off | Play |
| Always run | `SoldierAlwaysRuns` | off | Play |
| Gun in the hands | `SoldierGun` | on | First person |
| Gun moves along | `SoldierGunMoves` | on | Gun |
| Kick and fire | `SoldierGunKicks` | on | Gun |
| Sniper scope | `SniperScope` | on | Gun |
| Size of the gun | `SoldierGunSize` | 100 % (60-140) | Gun |
| Cross in the middle | `SoldierCross` | on | Play |
| Health and shots | `SoldierHealth` | on | Play |
| Help with the keys | `FirstPersonHelp` | on | First person |
| Mouse up looks down | `MouseUpsideDown` | off | First person |
| Look closer stays on | `CloserStays` | off | First person |
| Mouse speed | `FirstPersonMouse` | 100 % (20-300) | First person |
| Width of the view | `FirstPersonWidth` | 75 degrees (60-110) | First person |

A row whose need is off is grey. Off for the first row: Ctrl+E only says where to switch it on.

## The guns
- 11 own models with hands (`scripts/gxguns/make_guns.py` writes `GXGunModels.h`): carbine, AK, machine gun, minigun, sniper
  rifle, launcher, flame/toxin sprayer, laser rifle, shotgun, pistol, bottle. No model of the game or of another mod.
- `GXGunRule.h` picks one from the weapon's own names and numbers, so any mod works. Checked by hand against all 159 infantry
  weapons of Chaos. No gun: hammers, mine hooks, suicide bombs, spotters.
- Moves: up at the start, in front of the eye with the right button, kick + fire at a shot, down for a reload, swings with the
  walk and the turn. Minigun barrels turn; the rocket is gone from the tube until the next one is in.
- Sniper rifles look through a black scope (15 degrees), other guns 35 degrees, units without a gun 20 as before.
- Drawn in `W3DSoldierGun.cpp` after the world, with its own camera, in the nearest 2 % of the depth. Drawing only: nothing
  the match reads changes, so the simulation is the same as without it.

## Not in it
Driving tanks, a gun seen from behind, hand movements for a reload, sounds.
