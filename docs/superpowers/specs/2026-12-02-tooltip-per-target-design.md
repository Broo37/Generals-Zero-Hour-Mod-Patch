# Cameo Names: tooltip numbers per target, ground and air (short design)

## Intent

The user asked (2026-12-02) "if the unit that has chaingun like chinas one, is damage to shoot air unit is different
damage to shoot ground unit?". Yes: a China Gattling Tank fires a ground gun (15 a shot, range 150, `[38/s]`) and a
separate air gun (12 a shot, range 350, `[30/s]`), and the tooltip showed only the ground gun (a second weapon was a
non-goal of `2026-12-01-tooltip-damage-design.md`). User: "yes bro add the air gun too, redesign the word again bro".
Of the buildable units, 57 carry a separate air gun, 38 one gun for both, 18 an air gun only, 312 a ground gun only.

## Approaches

- **A.** Keep today's two lines and add `Air: Range 350 · Dmg 12 [30/s]` for the 57 only. Smallest change, but a
  plain `Dmg` never says what it shoots (a Stinger Site's could be its air damage).
- **B. One line per target for every armed unit (picked: "B bro i like it").** Every damage number says what it is
  for and matches the can-hit badge; all ~400 armed tooltips change.

## The layout

```
 HP 300 · Speed 40 · Build 8s
 Ground: Range 150 · Dmg 15 [38/s]
 Air: Range 350 · Dmg 12 [30/s]
```

- Top line: `HP · Speed · Build` (the unit), then one line per target, ground first; Range before Dmg as the user
  chose on 2026-12-01. Chaos's text and the `+ STRONG vs.` / `- WEAK vs.` lines above stay as they are.
- When both lines would read the same (same Range and Dmg), one line `Ground + Air:` (Missile Defender
  `Ground + Air: Range 175 · Dmg 40 [40/s]`; also two matching guns, the Tunnel Defender's rockets).
- A target the unit cannot hit when built has no line; an unarmed unit or building keeps only the top line
  (Airfield `HP 1500 · Build 30s`).

## Rules (my calls, from the existing damage rules)

- **Per target**, the gun is the first real attack of the set the unit is built with that hits that target; Range is
  its range, Dmg the existing rules run for that target only: a stand-in's job goes to a gun, shot payload, turret
  gun, aura or order-only gun that hits that target (the "gun for part of the targets" step is no longer needed);
  crews use each member's Dmg for that target; a suicide blast goes under the targets its weapon hits.
- **Crews** keep `×3` and show the members' Range when all kinds of member agree on it (Stinger Site
  `Ground: Range 225 · Dmg 40 [32/s] ×3`, `Air: Range 400 · Dmg 30 [24/s] ×3`); mixed kinds (Angry Mob) show no
  Range. Since the in-game feedback below, a crew is only spawned soldiers; starting passengers (the Battle Bus's)
  get an `Inside:` line instead.
- Range without a Dmg is kept (Hijacker Cannon `Ground + Air: Range 500`), as today.
- **The damage-1 rule gets tighter:** a 1-damage gun is not counted as itself when its shot creates objects
  (`FireOCL` / `ProjectileDetonationOCL`): the Flak Trooper's air cannon does its damage through randomly created
  flak bursts, so it shows `Air: Range 400` without a Dmg rather than a false `Dmg 1 [1/s]`.
- A line over 58 characters splits before `Dmg`, as today (none in the game).
- Build stubs keep each line only where every variation agrees, as today.

## Expected (to check when built)

Gattling Tank as above; Overlord `HP 1100 · Speed 20 · Build 20s` / `Ground: Range 175 · Dmg 80 [70/s]`; Avenger
`HP 300 · Speed 40 · Build 10s` / `Air: Range 290 · Dmg 30 [75/s]`; Gun Battery `Air: Range 420 · Dmg 115 [54/s]`;
ME262 `Air: Range 430 · Dmg 8 [120/s]` (its ground dummy has no range or damage, so no ground line).

## Non-goals

Guns a unit gets later (upgrades, other riders), a second gun for the same target (the Tank General's Gattling
Cannon's anti-armor gun), Gattling spin-up (2x, then 3x the fire rate), upgrades, splash, armor, enemy units.

## Left to the builder

Function shapes in `tools/cameo_names.py`, tests, the install doc's preview and checks, rebuilding the three looks;
the install needs UAC and the user's go.

## As built (2026-12-02, not yet rebuilt or installed)

- 743 of 744 build tooltips changed (742 objects; the one unchanged is the random Black Market Tank stub, `Build 20s`
  only). 382 objects have a `Ground:` line, 86 an `Air:` line, 59 a `Ground + Air:` line, 10 a Range without Dmg.
- Longest line 42 characters (`Ground + Air: Range 175 · Dmg 40 [40/s] ×4`, Battle Bus); none over 58, so no line
  splits before `Dmg` in the game (the Armor General's Marine squad, on no button, is now 52).
- Every example above comes out as written (Gattling, Overlord, Avenger, Gun Battery, ME262, Missile Defender,
  Tunnel Defender, Stinger Site, Battle Bus, Angry Mob, Hijacker Cannon, Flak Trooper, Airfield).
- Code: `_target(chaos, obj, t)` gives (Range, Dmg) per target (`HIT_AIR` / `HIT_GROUND`, `TARGETS`); `numbers()`
  keys `HP, Speed, Build, Ground Range, Ground Dmg, Air Range, Air Dmg`; `_attack_weapon` and `_crew_damage` are gone.
- Rulings: (1) (replaced by the feedback below: the user rejected it) a crew fills a target the unit's own guns give no Dmg for, with the crew's Range: the Humvee gains
  `Air: Range 175 · Dmg 40 [40/s] ×2` (its two Missile Defenders) and the Special Weapons General's Listening
  Outpost `Ground: Range 175 · Dmg 40 [40/s] ×2` beside its own `Air:` gun (the plain Listening Outpost has no gun
  of its own: one `Ground + Air: Range 175 · Dmg 40 [40/s] ×2` line); (2) a built-in turret gives the line for a target the unit's own set has no gun for: the GLA
  E100 gains `Air: Range 370 · Dmg 13 [75/s]` (flak platform), the Special Weapons Gattling Tank `Air: Range 350 ·
  Dmg 10 [25/s]`; (3) build stubs agree field by field per target; (4) a too-long line splits as `<Label>: Range R`
  / `Dmg …` (`<Label>:` alone without a Range); (5) the target indices are named `HIT_AIR` / `HIT_GROUND` because
  `AIR` / `GROUND` are the badge's colours.
- Known and left: spawner crews (Stinger, Mortar, AT, PakGun, MG Sites, Scud Position, Sturmtiger Bunker) now show
  per-target lines, but the badge still does not follow spawners, so those buildings have lines and no badge
  (pre-existing gap in `can_hit`). Range-only lines that were already there stay (Battle Dozer `Range 0`, Acid Truck
  and Nuke Convoy Truck `Range 1`, Guard Tower, Armor General's Medic).

## Feedback before install (2026-12-02): soldiers inside are named, not counted

- User, on the Humm-Vee's `Air: Range 175 · Dmg 40 [40/s] ×2` (its two Missile Defenders): "it not indicate the
  humvee damage but instead missile defenders ... i look at humvee not inside", then on the Battle Bus: "the damage
  if unit is different it will note be 40 right?" Right: the bus has no gun, carries up to 10 infantry, and does
  40 a shot only while its 4 starting RPG Troopers ride in it (Rebels: 5, ground only; empty: nothing).
- Offered: (1) own guns only plus one line naming the starting soldiers, (2) own guns only, nothing about them,
  (3) keep their damage marked `inside`. User: "okay bro your pick" = (1).
- **Rule now:** starting passengers (a contain's `InitialPayload`, firing out or not, a rider excluded) are not a
  crew. A vehicle shows only its own guns (and built-in turret), then `Inside: <Chaos's name> ×n` (one soldier: no
  `×1`; two kinds joined with ` + `; no line when a soldier has no name). Spawned soldiers (Stinger, Mortar, AT, MG,
  PakGun Sites, Scud Position, Sturmtiger Bunker, Mortar Pit, Angry Mob) stay a crew with their damage: they are
  part of the building and come back when killed. Build stubs show the line where all variations agree.
- 17 tooltips change: Humm-Vee (`Ground: Range 150 · Dmg 15 [56/s]`, `Inside: Missile Defender ×2`), Battle Bus x3
  (`Inside: RPG Trooper ×4`, Chaos's name for the Tunnel Defender), Balloon (`×6`), Listening Outposts (China, Nuke,
  Tank, Infantry `Attack Outpost ×3`; Special Weapons keeps its own `Air: Range 220 · Dmg 5 [150/s]` and gets
  `Inside: Grenadier Tank Hunter ×2`), Police Car (`Inside: Officer ×3` under its own gun), SWAT Van (`×8`), Troop
  Crawlers (Red Guard `×8`, Nuclear Red Guard `×8`, Conscript `×6`), Support Crawler (`Inside: MG Red Guard ×4`
  under its own guns), Anti-Air Car (`Inside: Ambassador`).
- The can-hit badge is unchanged: it still counts starting gunners who fire out (the Battle Bus can hit both as
  built).
