# Superweapon rule on all challenge maps: design

Date: 2026-11-23. Status: waiting for approval. Size: project (8 maps; extends the Thrax cannon rule in
`tools/patch_truce.py`). Survey it builds on: `docs/challenge-superweapons.md`.

## Intent

The user turtles and keeps losing the base to superweapons. They want the challenge to be attacking the enemy's
superweapons, not rebuilding after them. Their rule, first built for Thrax's Mega Man Cannon and now wanted for
every superweapon: "only 2 times on my base, then target other places", with about 30 minutes between strikes.

## The rule (per general, per kind of superweapon)

- After the truce, every strike waits about 30 minutes (28–32, random like Chaos's own timers). Where Chaos already
  waits longer, its longer wait stays (Thrax's Scud Storm on Easy: 60 minutes).
- Strikes 1 and 2 go to the player's most valuable spot (in practice the base), as Chaos's AI aims.
- From strike 3 on, strikes go to 3 far spots in turn, never the base.
- Several buildings of one kind count together: Tao's 6 silos, Townes's 3 cannons, Alexander's 3 cannons and
  Leang's 2 temples each make one strike per ~30 min between them, and 2 base strikes in total.
- The 2-strike count lasts the whole game, also when a superweapon is destroyed and rebuilt.

| General | Superweapon | Now | After |
|---|---|---|---|
| Thrax | Scud Storm | every 5 min (Easy 60) | rule (Easy keeps 60) |
| Thrax | Mega Man Cannon | already done | unchanged |
| Tao | 6 nuke silos | each every ~6 min; silo 1 at your base, secret nuke (Hard) at your most valuable spot | rule, all silos together |
| Juhziz | Scud Storm | every 5 min (Easy 30) | rule |
| Juhziz | Karl Gerät | every ~5 min at 4 points in your base | rule |
| Kwai | nuke silo | after its trigger (you own a superweapon / park $15k near him) | rule, still only after that trigger |
| Kassad | Scud Storm | after its trigger (launch timer / you discover it) | rule, still only after that trigger |
| Townes | 3 particle cannons | each every 4 min, priority targets | rule, all cannons together |
| Alexander | 3 particle cannons | each every 4 min | rule, all cannons together; cannons 2–3 still fire at cannon 1 if you capture it (Chaos) |
| Leang | 2 Temples of Gaia | both every 6–7 min | rule, both together |
| Granger | none (no cannon is ever built) | — | — |

## Non-goals

- General's powers (bombs, airstrikes, paradrops) stay as Chaos made them.
- Truce, fresh charge, money, Scourge and cannon strength stay as they are.

## Approaches

1. **Pause the superweapons' countdowns between strikes and leave Chaos's fire scripts alone.** Keeps Chaos's
   targeting, but there is no way to make Chaos's scripts aim elsewhere after 2 strikes, and Tao's silos fire at
   fixed spots without waiting for a charge.
2. **Change Chaos's timer numbers in place.** Fixes the spacing only; the base keeps getting hit.
3. **Replace Chaos's fire scripts with ours (chosen).** The same machinery as Thrax's cannon, generalised: Chaos's
   own fire scripts are switched off for good, and ours do the waiting, the 2 base strikes and the far strikes.
   Chaos's start-up scripts (countdown starts, triggers, reveals) keep running, so a superweapon still only fires
   once Chaos would let it charge.

## How it is built (Claude's calls)

- `CANNON` in `tools/patch_truce.py` becomes a list of superweapon groups per map: side, the named buildings, the
  power, Chaos's fire scripts to switch off, waits per difficulty, far spots.
- "Off for good": Chaos's fire scripts start switched off and one character of their name is changed (same length,
  so nothing else in the map moves). Chaos's own loops then can't switch them back on; a switch-on that finds no
  script does nothing. To confirm in game.
- Our scripts per group: Wait (timer, once a building exists) → Fire Base (charged, timer done, fewer than 2 base
  strikes: fire at the most valuable spot) or Fire Far (2 base strikes made: one script per spot and building, the
  first owned building fires at the spot whose turn it is). Each fire switches the others off and Wait back on.
- Far spots: 3 waypoints per map, picked by a script and checked by tests: unique names, at least 1200 from the
  player's start and at least 500 from every enemy building in the map's build lists and placements, spread apart.
- Tests per group: Chaos's fire scripts can never run; ours have the right conditions, targets and waits; the
  earliest strike is at least 28 min after the truce; the far spots keep their distances.

## Part 2: general's powers aim at your toughest buildings (user, 2026-11-23)

"On other general powers can it attack my hard structure? Please find buildings that have high HP and make the
general power attack them."

- **Shield buildings** ("PRIV Shields"): every player-buildable structure with 3000+ health in Chaos except
  Command Centers (user: a strike on the HQ wrecks what is built around it), i.e. superweapons (Particle Cannon,
  Nuclear Missile, Missile Silo, Marker Cannon, SCUD Storm 7000; Mega Man Cannon 5000), Internet Cafe (4000),
  Gun Battery (3000), Radar Dome (3000), Palace (3000); plus every wall and barricade, whatever its health (user:
  "include the wall too, I play vs Thrax they attack the wall I make").
- **Powers:** every general's power that today aims at your most valuable spot, your start position or your
  Command Center (bombs, artillery, airstrikes, paradrops, mines, ambushes, sneak attacks) instead aims at the
  shield building nearest to the enemy's command center. **If you have none, the power waits** until you build one
  (user's choice, option 2). When, how often and how strong stay as Chaos made them.
- **How:** Chaos already does this once (Kassad's Easy anthrax bomb: "use the anthrax button on the nearest Command
  Center" from his command center's team). In each power's fire script, Chaos's fire action is replaced by "use
  the power button on the nearest shield building" from the team holding the enemy's command center, and every
  condition clause gets "the player owns at least 1 shield building" (so with none, the script waits and its
  timers and switch-ons wait with it). Needs a new map edit: rewrite one script in place (one condition added,
  one action swapped) and fix the sizes of the chunks around it.
- **To confirm in game:** that the button action fires the AI's power from his command center.

Status: approved 2026-11-23 in chat (walls included, Command Centers out, wait when there is no shield).
Built 2026-11-23 (tools/patch_strikes.py). Changes from this design, found while building:
- "Off for good" adds a never-true condition to Chaos's fire scripts instead of renaming them (the engine's
  handling of a switch-on for a missing name was not verified; a script that exists but can't fire is safe).
  Their ELSE branches run instead, so fire actions there are dropped (Townes's 'BPC_5' fires in its ELSE).
- Leang's powers are left out: the team order fires from every member carrying the power (engine source:
  AIGroup::groupDoCommandButtonAtObject loops over all members, no readiness check), and he has 3 command centers.
- Powers with no command button carrying them (MOAB, SupW cruise missile, nuke drop, ...) keep Chaos's aim.

## Known limits

- A far strike can still hit the player's units or buildings if they are at that spot.
- Strikes are counted by our scripts; a strike Chaos fires some other way (for example Alexander's cannons at a
  captured cannon 1) is not counted.
