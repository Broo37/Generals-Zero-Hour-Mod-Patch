# Townes mission tweaks (Shockwave Chaos v49): design

Date: 2026-11-18. Status: **approved** (user: "just edit the artillery bro, the laser can keep it").
Builds on `2026-11-18-thrax-mission-tweaks-design.md`.

## Intent

The user plays defense-first (usually as Tao, Granger, Thrax or Kwai). On Townes's challenge map (`maps\GC_LaserGeneral`), Rail Artillery outranges every base defense and destroys them from out of reach ("my defense is useless"). The goal is to make a defensive base viable on this mission, privately, without touching anything else.

## Goal

**Rail Artillery range 600 → 350** on this map only:
- Weapons: `Lazr_ArtillaryRailgun`, `Lazr_ArtillaryRailgun_Infantry`, `Lazr_ArtillaryRailgun_Building`.
- Damage, reload and minimum range (150) stay the same.
- Only `Lazr_AmericaVehicleTomahawk` (Laser General) uses these weapons.

## Non-goals

- **Townes's missile-killing lasers stay.** The user asked to keep them.
- **Townes's money stays as Chaos made it.** The user asked for the artillery change only. Switching off his +$10k refill remains an option for later.
- **Unchanged:** particle cannons, Microwave Tank, attack teams, the 80 Patriots / 20 Fire Bases, and the player's money.
- **No changes outside this mission.**

## Known side effect (accepted)

Chaos makes this map the final mission (Mission09) when the player picks Townes. In that mirror match, the player's own Rail Artillery also has range 350. The user accepted this.

## Approach

- **Unit change:** a mission `map.ini` holding Chaos's original contents plus three Weapon override blocks that set only `AttackRange = 350.0`.
- **No map script changes:** the `.map` file is not shipped for this mission.
- **One add-on for all missions:**
  - The build produces a single archive, `!!!ChaosPrivateTweaks.gib`, holding the Thrax map + map.ini and the Townes map.ini.
  - Add-on folder: `GLM\Shockwave Chaos Mod\Addons\Chaos Private Tweaks\1\`.
  - The old `Thrax Private Tweaks` folder is removed. The user never registered it.

## Testing

- **Offline:**
  - The Townes additions test checks the 3 range values and that nothing else is set.
  - The build test checks the archive holds exactly 3 files and that Townes's map.ini starts with Chaos's bytes.
  - The Thrax tests keep passing.
- **In game** (Townes, Normal/Hard): Rail Artillery must come within about 350 to hit buildings, so a Fire Base (300) nearly reaches it.

## Calls Claude made (check these)

- Range 350, just beyond a Fire Base's 300. Tune after a test game.
- One merged add-on named "Chaos Private Tweaks".
