# Generals Challenge: superweapons and general's powers per general

> **Since 2026-11-27 (Chaos Private Tweaks):** every superweapon follows the 30-minute rule (Granger's Hard cannon
> included) and every strike below is announced 30 s ahead with a red ring at set spots; see
> . The tables describe Chaos's own timing and aim, before our changes.

Checked 2026-11-23 on the 9 Chaos v49 challenge maps as built by Chaos Private Tweaks (20-minute truce and fresh
charge included; Thrax's Mega Man Cannon already under the new rule). Times are game time and the **earliest** a
strike can come; in a real game it can be later.

## Superweapons

| General | Superweapon | First hit | Then | Aims at |
|---|---|---|---|---|
| **Thrax** | Scud Storm | ~25 min | every 5 min (Easy: every 60) | your most valuable spot; the script also orders a shot at your start position |
| | Mega Man Cannon | ~50 min | every ~30 min | your base 2 times, then far spots (new rule, 2026-11-23) |
| **Tao** | 6 nuke silos | ~26–28 min | each silo every ~6 min | silo 1: north edge of your base; silos 2–5: fixed spots (chokepoints, mountain, village); secret nuke: your most valuable spot |
| **Juhziz** | Scud Storm | ~25 min | every 5 min (Easy: every 30) | your most valuable spot |
| | Karl Gerät | ~25 min | every ~5 min | 4 fixed points inside your base, then your most valuable spot |
| **Kwai** | Nuke silo | only if you own a superweapon or park $10–15k of units near his base | every 6 min | your most valuable spot |
| **Kassad** | Scud Storm | only after you discover it | every 5 min | your most valuable spot |
| **Townes** | 3 particle cannons | ~32 min | each every 4 min | your superweapon, then set spots, tanks, defenses, airfield, factories, command center |
| **Alexander** | Particle cannon | Normal/Hard ~32 min, Easy ~50 min | every 4 min | a fixed point in your base (Normal/Hard), or your most valuable spot |
| **Leang** | Temples (Earthshaker) | ~34 min | every 6–7 min | your most valuable spot |
| **Granger** | Particle cannon (**Hard only**) | ~29 min it gets built | every 4 min (Chaos) | your most valuable spot. Found 2026-11-26: on Hard his Sky Crane builds the cannon at waypoint PARTY ~550 s after the truce; Easy/Normal have none |

## General's powers that also hit your base

All aim at your most valuable spot unless said otherwise.

| General | Powers | Starts | Repeats every |
|---|---|---|---|
| **Kassad** (worst) | anthrax bomb, barrel bombs, skydivers, all aimed at your start position; tunnel sneak attacks pop up inside your base | ~21–31 min | 5–7 min |
| **Tao** | nuke drop, carpet bomb, cluster bomb, cluster mines, artillery | ~33 min | 3–10 min |
| **Alexander** | cruise missile, MOAB / Daisy Cutter, Spectre, A-10 (Hard) | ~24–34 min | 3–6 min |
| **Granger** | A-10, Spectre, MOAB, HALO, carpet bomb | ~24–26 min | 4–7 min |
| **Kwai** | carpet bomb, cluster mines, EMP (+ artillery and paradrop on Easy) | ~23 min | 3–6 min |
| **Leang** | artillery, napalm, grinder mines | ~24 min | 4–5 min |
| **Thrax** | anthrax bomb, nerve gas, Anthrax Omega (Hard) | ~40–46 min | 5–7 min |
| **Juhziz** | paradrop (Normal/Hard), dirty nuke and ambush (Hard) | ~34–36 min | once each |

## Worst for a defense-first base

- **Kassad:** most of his strikes go straight at your start position.
- **Juhziz:** his Karl Gerät shells fixed spots inside your base every 5 minutes.
- **Tao:** a silo hits your base's north edge, plus nuke drops every 3 minutes.

## How this was found

Every script on each built map that fires a special power was listed with its difficulty, earliest time (the
timeline model in `tests/reach.py`), re-arm timers, target and the power's Chaos charge time. Intro cinematics,
self-repairs, map reveals and powers that need a rank only earned in combat are left out.
