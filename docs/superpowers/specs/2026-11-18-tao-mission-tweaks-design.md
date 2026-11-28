# Tao mission tweaks (Shockwave Chaos v49): design

Date: 2026-11-18. Status: approved and built 2026-11-20 (user: "okay bro now lets go tao"), then put on hold the
same day before install (user wants to play Tao with the truce only first). Switch: `TAO_RANGE` in `build_private.py`.
Same approach as `2026-11-18-townes-mission-tweaks-design.md`.

## Intent

On Tao's challenge map (`maps\GC_NukeGeneral`), the user plays Easy as Granger (Air General). They can destroy the nuke silos, and they use Raptors against Nuke Launchers. The problem is that **siege units shell their defenses from far away**. The goal is to make defenses able to fight back on this mission only.

## Goal

**Range 350** for every long-range siege weapon on this map. Damage, reload and minimum range stay the same.

| Weapon | Unit(s) | Range now |
|---|---|---|
| `Nuke_NukeCannonGun` | Nuke Launcher; also Tao's Nuke Site | 450 |
| `Crazy_Nuke_NukeCannonGun` | Nuke Launcher; also Nuke Site | 500 |
| `NukeCannonAirburstMissileWeapon` | Nuke Launcher (also the plain China one) | 500 (min 200) |
| `NukeCannonAirburstMissileWeaponUpgraded` | Nuke Launcher | 500 (min 200) |
| `RadCannonGun`, `RadCannonBarrageGun`, `RadCannonGunUpgraded`, `RadCannonBarrageGunUpgraded` | Rad Cannon (`Nuke_ChinaVehicleHeavyArty`) | 500 |
| `MegaDeathGattlingNukeGunOfDOOOOOOM` | Nuke Gattling Cannon | 500 |
| `SiegeCannonGun`, `SiegeCannonGunAuto` | Inferno Cannon (`Nuke_ChinaVehicleInfernoCannon`) | 500 |

## Non-goals

- **Unchanged:** nuke silos, Tao's money, attack teams and timing, free upgrades, and the player's money.
- **No changes outside this mission.** The user plays Tao elsewhere, and those games must stay normal.

## Known side effect

Chaos makes this map the final mission (Mission09) when the player picks Tao. In that mirror match the player's own Tao siege units also get range 350. Same trade-off the user accepted for Townes.

## Approach

- A mission `map.ini` holding Chaos's original contents plus our additions.
- (Updated 2026-11-20, learned on Townes:) the game ignores a map.ini `Weapon` block whose name already exists, so
  the additions are 11 renamed copies (`Priv<name>`, only `AttackRange = 350.0` changed) plus an `Object` override
  for each of the 5 units (Nuke Launcher, Rad Cannon, Nuke Gattling Cannon, Inferno Cannon, Nuke Site) that repeats
  all of Chaos's WeaponSets pointing at the copies.
- No map script changes.
- Added to the existing "Chaos Private Tweaks" add-on.

## Testing

- **Offline:**
  - A test checks that exactly the 11 copies are present and each differs from Chaos's weapon only in range 350.
  - It checks each unit's WeaponSets match Chaos's with the names swapped, and that no other Tao unit uses them.
  - The build test checks the archive holds Tao's map.ini and that it starts with Chaos's bytes.
- **In game** (Tao): siege units have to come within about 350 to hit buildings.

## Calls Claude made (check these)

- Range 350, the same as the Townes Rail Artillery.
- Also shortening Tao's Nuke Site emplacement, because it shares the Nuke Launcher's gun.
