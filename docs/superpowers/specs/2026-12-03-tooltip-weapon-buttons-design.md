# Cameo Names: the weapon a weapon button picks, in its tooltip (short design)

## Intent

The 2026-12-02 recheck found 212 shown weapon buttons (103 `SWITCH_WEAPON`, 109 `FIRE_WEAPON`) whose tooltips show
only Chaos's text, e.g. "Switches to HE Missiles.". Which weapon that is, how far it reaches and how hard it hits is
in Chaos's files only. User (2026-12-03): "go next round bro, weapon buttons". The point is to compare a unit's
weapons before switching (HE vs EMP rockets, Anthrax Beta vs Gamma) the way the build tooltips already let you
compare units.

## The line (user's picks)

```
Switches to EMP Rockets.                       Use Flash-Bang grenades.
Ground: Range 350 · Dmg 35 » 53 [30 » 45/s]    Range 175
```

- The same shape as a build tooltip's target line: `Ground:` / `Air:` / `Ground + Air:`, Range, Dmg per shot
  [per second], the same readers (`AttackRange`, `PrimaryDamage`, `_dmg_text`).
- Upgrades (user: "can you add changed like 35 -> 53 with mini arrow", then picked "» with spaces"): a number that
  changes from the unit when built to the unit fully upgraded shows both, `35 » 53`, per field (Range, per shot, per
  second). `»` is Latin-1 0xBB; Generals.str cannot hold a real arrow (the engine reads it byte by byte).
- Odd weapons (user: "Range only"): a weapon button that does not fire a plain attack (Flash-Bang, ECM-style
  disable, Jarmen Kell's snipes, flares, mine shells) shows `Range 175` alone.

## Approaches

- **A. Picked: one text per button**, `CCN_TIP:<button>`, exactly as power and upgrade buttons got in the last round.
  One button is often used by several units; its text shows only what all of them agree on (the build-stub rule
  and the user's "where all agree" for the promotion screen).
- **B. A copy of the button per unit**, so each unit's button shows its own weapon (the MBT's HE Shells would show
  Dmg 300, the E100's 2020). Ruled out: Chaos's AI script (`SkirmishScripts.scb`) presses weapon buttons by name
  (Ranger Flash-Bang, Dragon Tank fire wall...), so renamed copies could change how the AI plays; and 30 of the shared
  cases share the whole command set too (Tomahawk and the Armor general's Tomahawk), so the unit files would have to
  be carried as well.
- **C. Add the line to Chaos's shared text in place** (as the promotion screen). Ruled out: one text such as "Fire at
  a target location." is shared by buttons that fire very different weapons.

## Rules

- **Buttons:** every shown `SWITCH_WEAPON` / `FIRE_WEAPON` button. Its weapon is the one in its `WeaponSlot` in each
  unit whose command set holds the button (`CommandSet` fields, upgrade command sets included), cutscene and minigame
  units (`CINE_...`, `Minigame...`) left out.
- **When built and fully upgraded:** the start is the slot's weapon in the set the unit is built with (`now_set`: the
  plain set, or a rider vehicle's starting rider's); when that slot is empty (the button needs an upgrade first), the
  first set that has it. Fully upgraded is the set with the same other conditions and the most upgrade flags
  (`PLAYER_UPGRADE`, `CRATEUPGRADE_ONE` / `_TWO`; level two over level one). Veterancy (`HERO`, `VETERAN`, `ELITE`) is
  not an upgrade and is never shown, as in the build tooltips. An upgrade that turns the weapon into a different kind
  or target shows the start alone. An upgrade can also lower a number (the Plasma Tomahawk's upgrade swaps in the
  fuel-air missile: `Dmg 200 » 150`); shown as it is.
- **Plain attack** (hits ground or air, damage above Chaos's placeholder 1 and below the suicide 10000): the full line.
- **Range only** for any other weapon when all of these hold:
  - it can aim at something: not every `Anti...` field is No (Chaos's hold-fire dummies);
  - it does something: damage above 1, or the shot creates objects (`FireOCL`, `ProjectileDetonationOCL`), or its
    shell creates objects or fires when it lands (`CreateObjectDie`, `FireWeaponWhenDeadBehavior`: siege soldier's
    flare and mine shells; the ECM tank's hold-fire dummy shell does neither);
  - it is not a suicide (damage below 10000: "Detonate now" buttons);
  - the button aims (`NEED_TARGET_...`) or switches weapon (`SWITCH_WEAPON`): not camouflage, airship drops, crates;
  - its range rounds to 1 or more and is below 100000 (the carrier's "anywhere" 1000000 and the radio jammer left out).
- **Several units:** each field (target, Range, Dmg) only where every unit agrees; nothing when none does, or when one
  unit's weapon gets no line at all.
- A Range that rounds to 0 is left out (Battle Dozer's building weapon: `Ground: Dmg 400 [200/s]`).
- A button without Chaos text gets its line alone, as Summon the Balrog (Battle Dozer's two switches, mine trap).
- The line goes last, indented like the text's last line (`tip_text`); a line over 58 characters puts Dmg on its own
  line (as the build tooltips). Chaos's own text is never changed.

## Expected on Chaos v49 (scratch run, to pin when built)

- 133 of the 212 buttons get a line: 105 plain attacks (28 with an arrow, 9 with only the parts their units agree
  on), 19 Range only (1 with an arrow: Jarmen Kell's vehicle snipe `Range 300 » 400`). 3 of them have no Chaos text.
- Left as they are: 66 dummies, suicides, drops and buttons with no weapon in that slot; 13 shared buttons whose units
  agree on nothing (MBT HE / AP shells, generic Attack Ground, the two ECM tanks' disable: Range 200 vs 300).
- Longest line 53 characters: Laser general's Burton `Ground: Range 225 » 300 · Dmg 150 » 220 [125 » 183/s]`.
- Pins: Lockdown MRLS EMP `Ground: Range 350 · Dmg 35 » 53 [30 » 45/s]`; Air Force Burton minigun
  `Ground: Range 225 » 300 · Dmg 10 » 13 [150 » 195/s]`; Scourge Anthrax Beta `Ground: Range 450 · Dmg 125 » 200
  [22 » 36/s]` (crate level two); Ranger Flash-Bang `Range 175`; Tomahawk `Ground + Air: Range 500 · Dmg 150`
  (two generals agree on these only); siege soldier flare `Range 360`; MBT HE Shells and ECM-tank hold fire unchanged.

## Non-goals

A copy of a button per unit (B); the damage of what a drop or flare calls in; veterancy; splash, armor and
bonuses; arrows in the build tooltips (unchanged; could come later); any change to Chaos's text.

Tests for every rule above; install doc check 35 (also: `»` shows, not a box).

## As built (2026-12-03)

- 135 of the 212 buttons get a line: 27 with an arrow, 19 Range only.
- 7 more than the scratch run's 133 are buttons with no `WeaponSlot` line, which the scratch run read as "no slot";
  the engine's default is the primary weapon (`ControlBar.cpp`, `m_weaponSlot = PRIMARY_WEAPON`): Nuke Cannon fire
  `Ground: Dmg 450`, Railgun `Ground: Range 600 · Dmg 120 [15/s]`, Katyusha `Ground: Range 500 · Dmg 40 » 60
  [29 » 44/s]`, Shenlong (two) `Ground: Range 140 · Dmg 1.2`, Grinder ground attack `Range 400`, stealth rocket
  sniper `Ground: Range 460 · Dmg 80 [14/s]`.
- The final review took 5 off and changed 2, each pinned by a test:
  - a weapon that reaches anywhere (100000 or more) gets no line at all, not only no Range: the Tech Airport's
    paratrooper and air-strike call-ins had shown `Ground: Dmg 10` (the stand-in shot);
  - an upgrade set counts only when the unit can get it: `PLAYER_UPGRADE` needs a `WeaponSetUpgrade` module (the
    engine's only setter), the crate levels `KindOf WEAPON_SALVAGER` (`SalvageCrateCollide.cpp`). The Enforcer's two
    buttons lose their downgrade arrows (`Range 220 » 165`, `Range 175 » 110`) from a set it never gets;
  - a vehicle that carries a button through a rider (a `RiderN` line's command set) is a user, with that rider's
    weapon set. Jarmen Kell's vehicle snipe (300 » 400 on foot, 300 on a combat bike) and the Exo Suit's chain gun and
    grenade switches (five riders, five guns) now agree on nothing and keep Chaos's text.
- 3 have no Chaos text and get the line alone: Battle Dozer's building weapon (its `DescriptLabel` added), SA-11
  Gadfly deploy, Seismic Tank deploy.
- 1432 `CCN_TIP` texts in all (745 build, 409 power, 143 upgrade, 135 weapon). Diff against the installed build:
  0 existing texts changed, 135 added, `CommandButton.ini` one line longer. Longest weapon line 53 characters.
- Each look 71,592,076 bytes (sha256 Modern `A150079B...`, Classic `5EA65E93...`, Tactical `0BF46CE3...`).
