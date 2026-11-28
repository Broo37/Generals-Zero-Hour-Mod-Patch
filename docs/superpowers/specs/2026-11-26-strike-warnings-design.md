# 30-second strike warnings with a red ring: design

Date: 2026-11-26. Status: built 2026-11-27 (not installed yet); approved by the user 2026-11-27 ("yes bro go on til done take decision for me"),
including Claude's calls listed in chat (Granger Hard cannon under the full rule, 4 base spots, no shield wait,
long clocks, no warning for dead power scripts). Size: project (all 9 Generals
Challenge maps; changes
`tools/patch_strikes.py`, adds a marker object, ring pictures and per-map strings to Chaos Private Tweaks).
Builds on: `docs/superpowers/specs/2026-11-23-superweapon-rule-design.md` (superweapon rule + powers aimed at shield
buildings, installed 2026-11-23, not yet played by the user) and the strike survey `docs/challenge-superweapons.md`.

## Intent

The user plays defense-first and keeps losing units and dozers to enemy superweapons and general's powers on the
challenge maps. They asked for a warning about 30 seconds before a strike so they can "spread my units, and rescue
the dozer etc.", and for a "marker which zone will be decimated". So the warning has to show the exact place the
strike will land, early enough to drive out of it.

## What the user sees

```
ENEMY SCUD STORM INCOMING - GET OUT OF THE RED RING        (caption, top of screen)
                                         Scud Storm launch 0:27   (countdown clock)
           .  .  .  .  .
       .                   .
     .     # Barracks        .        red ring on the ground = blast area
     .        o dozer  ---------->    units drive out
     .     # Power Plant     .
       .                   .
           .  .  .  .  .
+ siren sound, + radar ping on the ring
```

- **30 s before launch:** a caption naming the strike, an alarm sound, a radar ping at the target, a red ring on the
  ground at the target sized to the strike's blast area, and a 0:30 countdown clock.
- **At 0:00** the strike is ordered at the centre of the ring. The ring stays until the strike has landed
  (planes and missiles still need time to arrive), then disappears.
- **Superweapons also get a long clock** counting down to their next warning (the ~30-minute wait of the superweapon
  rule). Claude's call: Chaos's own superweapon charge clocks read "ready" for ~20 minutes before our rule fires, so
  the long clock is the only honest timer. Chaos's own charge clocks are left as they are.

## Goals

- Every enemy strike that can hurt the player's base gets the warning and the ring: all superweapon strikes of the
  superweapon rule, and every general's power that damages, disables or drops enemies (bombs, artillery, missiles,
  gunships, A-10s, paradrops, ambushes, sneak attacks/tunnels, mines, EMP, leaflets).
- The strike always lands at the centre of its ring.
- Works on all 9 challenge maps, in every difficulty, after the 20-minute truce.

## Non-goals

- udr's campaign maps and skirmish maps (only the 9 Generals Challenge maps).
- Harmless powers: spy scans, emergency repair, GPS scrambler.
- Enemy unit attacks (Scourge waves, Maus teams, etc.).
- How often and how hard things hit: the superweapon rule's timing, money, truce, fresh charge, Scourge and range
  changes stay as they are.
- The Range Rings Test add-on stays a separate spike.

## Anti-goals (a failure even if it technically works)

- A ring that lies: a strike landing outside its ring, or a ring left where nothing lands.
- A strike with no warning (except the listed leftovers, see "Leftovers"), or a warning with no strike that isn't
  explained by the firing building having been destroyed.
- Two warnings for one strike, or a warning loop when a power stays ready.

## Approaches

1. **Set spots (chosen by the user, "your pick bro", 2026-11-26).** Each strike's target is picked by our scripts
   30 s ahead from a fixed list of spots: spots around the player's start for base strikes, the existing far spots
   for the superweapon rule's later strikes. The ring is put on that spot and the strike is fired at it. Script-only,
   like everything built so far; the ring is always exact and tests can prove it.
   Cost the user accepted: powers stop aiming at the player's walls and toughest buildings (the 2026-11-23 shield
   rule), and the player can learn the spots over time.
2. **Spotter.** The enemy first fires a hidden spotter power at the real target (as aimed today), which leaves the
   ring there; 30 s later the real strike follows. Keeps today's aim but needs new powers, command buttons and objects
   in every map's settings, several engine behaviours only checkable in game, and a failed spotter means a strike
   with no ring. Rejected.
3. **Warning text only, no ring.** Cheapest, but gives no zone, which is the point of the request. Dropped.

## How it works

### Target spots

- **Base spots:** 4 per map, around the waypoint `Player_1_Start`. Constraints (checked by tests): 150-400 from
  `Player_1_Start`, at least 200 apart from each other, inside the map's playable area, not on a cliff or in water,
  at least 300 from any enemy building in the map's build lists and placements. Claude's call: 4 spots, taking turns
  in a fixed order, one shared turn counter per map for all base strikes (superweapons and powers together).
- **Far spots:** the 3 existing far spots per map from `tools/patch_strikes.py` (`SPOTS`), unchanged, used by the
  superweapon rule's strikes 3+.
- **Chaos's own fixed spots stay:** powers Chaos already fires at fixed waypoints (Alexander's A-10s at
  `A10Strike1/2`, his cruise missile at `PlayerBase-DropPoint-1`) keep those waypoints; they just get the warning
  and ring. Alexander's cannons 2-3 firing at a captured cannon 1 get the ring at cannon 1's placed position.
- Granger's "SW" scripts that aim at the player's superweapons (`GEN - Fire A10 SW`, `GEN - Fire MOAB SW`) move to
  the base spots like every other base strike (Claude's call: one rule for everything, and those targets can't be
  ringed ahead).

### The marker (ring)

- A new object type, defined in a new INI file shipped in the Chaos Private Tweaks archive (not in Chaos's files),
  using the decal trick proven by the Range Rings Test: `KindOf` includes `FS_FAKE`, `ShadowTexture` = a red ring
  picture, `ShadowSizeX/Y` = ring diameter. Engine fact (Drawable::friend_bindToObject): the decal shows to the local
  player when the object's team is allied or neutral to them, so the marker is created on a neutral team.
- No model, not selectable, can't be attacked or damaged, no vision/shroud clearing, no collision, no effect on
  any script condition the maps use (ownership counts, win/lose checks).
- One marker type per ring size; ring size = the strike's blast area read from Chaos's INI (the largest damage
  radius of the weapon(s) the power delivers; for strips like carpet bombs, half the strip length). The ring
  picture follows the spike's style in red, thick enough to read on desert and snow (the user found the spike's
  thickness fine).
- Each pending strike has its own uniquely named marker, so two warnings at once (a power and a superweapon) show
  two rings.

### Superweapons (our PRIV SW scripts)

Today: `Wait` (28-32 min random timer after the truce, once a building stands) → `Fire Base` (most valuable spot,
< 2 base strikes) or `Far k b` (spot k's turn, building b owned). New:

1. `Wait` sets the timer 30 s shorter than today (so strike spacing stays the same) and shows the long clock.
2. **Warn** (timer done + power charged + a building owned): picks the target (next base spot while fewer than
   2 base strikes, else the far spot whose turn it is), creates the marker there, shows caption + clock, plays the
   siren, pings the radar, starts a 30 s timer, switches the fire scripts on.
3. **Fire** (30 s timer done): one script per building, as today: the first owned, charged building fires at the
   marker's spot (`NAMED_FIRE_SPECIAL_POWER_AT_NAMED` at the marker, or `..._AT_WAYPOINT` for far spots).
   Counters (base strikes, far turn, base-spot turn) advance only on a real fire.
4. **Cleanup:** marker deleted and clock hidden a fixed time after the fire order (long enough for the strike to
   land; builder sets it per strike kind), then back to `Wait`.
5. **Cancel:** if no building can fire within 60 s of the 30 s timer ending (all destroyed), remove marker and
   clock and go back to `Wait`; counters unchanged.

### Granger's particle cannon on Hard (found by the builder check, 2026-11-26)

The 2026-11-23 survey said Granger has no superweapon. On **Hard** he does: `Set Timer` (Hard only, held by the
truce until 20:00) starts the 550 s timer `PARTY`; `Build` (Hard only) then orders the placed Sky Crane `w00t` to
construct `AirF_AmericaParticleCannonUplink` at waypoint `PARTY` (~29:10). Chaos's `USA Fire Particle Cannon`
(all difficulties, switched on at 24:00) fires it at the most valuable spot whenever it is ready, every ~4 min.

Claude's call: it gets the full superweapon rule plus warnings, like every other superweapon, because the user's
2026-11-23 rule was for every superweapon ("only 2 times on my base, then target other places", ~30 min apart).
- New group on Granger's map; Chaos's `USA Fire Particle Cannon` and `USA Particle Cannon AI` retired the usual way.
- 3 far spots for his map, picked by the existing far-spot rules.
- The cannon is built by script, so it has no name: our scripts check for it by type (the player owns at least one
  `AirF_AmericaParticleCannonUplink` on Granger's side) and fire it with Granger's team using the cannon's fire
  button on the named marker (only the cannon carries that button). The builder confirms that path in the engine
  source.
- To confirm in game: on Hard, a cannon appears at waypoint `PARTY` around minute 30.

### General's powers (Chaos's fire scripts)

Today: Chaos's script decides when; we rewrote its fire action to "use the button on the nearest shield building"
and added "player owns a shield building" to its conditions. New:

1. The shield condition is removed, and the `PRIV Shields` list goes away: powers fire when Chaos times them, as
   before the 2026-11-23 rule.
2. The fire action in Chaos's script is replaced by the **warn** actions (marker at the next base spot or Chaos's
   own fixed spot, caption, clock, siren, ping, 30 s timer, switch on our fire script). Chaos's other actions in
   that script (re-arm timers, taunts, flags) stay and run at warning time, 30 s earlier than today.
3. A guard condition is added to Chaos's script so it can't warn again while its strike is pending (its power stays
   "ready" during the 30 s, and many of these scripts loop on readiness).
4. **Our fire script** (30 s timer done): fires that power at the marker from the same source Chaos used:
   - powers fired today by a team button (`TEAM_ALL_USE_COMMANDBUTTON_ON_NEAREST_OBJECTTYPE`) → the team uses the
     same button on the named marker (`TEAM_USE_COMMANDBUTTON_ABILITY_ON_NAMED`);
   - powers fired today at the most valuable spot (`SKIRMISH_FIRE_SPECIAL_POWER_AT_MOST_COST`: Tao's nuke drop and
     cluster bomb, Juhziz's dirty nuke, Kwai's carpet bomb and cluster mines, Alexander's MOAB and cruise missile,
     Granger's MOAB, Leang's artillery/EMP/shockwave/napalm/grinder mines/Earthshaker power) → the named building
     that carries the power fires it at the marker (`NAMED_FIRE_SPECIAL_POWER_AT_NAMED`) when such a named building
     exists;
   - powers fired today at a waypoint → same source, same waypoint.
5. Cleanup and cancel as for superweapons.

Leang, left out of the 2026-11-23 power aiming (his 3 command centers share one team, so a team order fires all
three), comes in now where his powers can be fired from one named building.

### Leftovers

A power that has no button and no named building carrying it can't be fired at a chosen spot. It keeps Chaos's
aim and still gets the caption, siren and 30 s clock, with the caption saying "aimed at your base" and no ring. The
builder lists every such power in this document; expected to be few or none.

**Dead power scripts** (builder check, 2026-11-26): several "most valuable spot" scripts can never fire because
nothing on their map carries the power (the builder found Tao's nuke drop and cluster bomb, Juhziz's dirty nuke,
Kwai's carpet bomb and cluster mines, Alexander's MOAB and "Specter" cruise missile, Granger's MOAB; MOABs to be
checked against B3 carriers before dropping). These get no warning (a warning would be a false alarm), and a test
fails the build if a Chaos update ever makes one of them live.

**As built (2026-11-27):** Leftovers list is empty: every live damaging power has a team button or a named
carrier. No warning, by design (`DEAD_POWERS`, `HARMLESS`, `CINEMATIC` in `tools/patch_strikes.py`):
- dead (nothing on the map carries the power; checked against build lists, placements and team unit types): Tao's
  'Nuke Drop' and 'Cluster Bomb' scripts (Nuke_SuperweaponNukeDrop: no object has it), Juhziz's 'GLA Fire Dirty
  Nuke' (only a cinematic convoy truck), Kwai's 'TankGen_Cluster Mines_Fire' and 'TankGen_Carpet Bomb_Fire',
  Alexander's 'MOAB-Attack 2B' (B3 only) and 'Specter-Attack A' (CruiseMissileold only), Granger's 'GEN - Fire MOAB'
  (B3 only);
- never reachable in the timeline model: Alexander's 'A10-Attack 1/2', Granger's 'GEN - Fire MOAB SW';
- harmless: repairs, GPS scrambler, spy scans, rebel capture; intro cinematics on Tao's, Townes's, Alexander's and
  Leang's maps.
Ring size: superweapons cover their whole damage area (`SW_FOOTPRINT`, checked against Chaos's INI: Scud Storm 305, Karl Gerat 400, nuke 300, Earthshaker 350, particle cannons 171 radius); general's powers use the power's `RadiusCursorRadius` (its targeting circle), at least 100. A superweapon group whose buildings are all gone hides its long clock and waits for a rebuild. Turn counters advance when the warning starts (so two warnings at once get different spots), not on the fire.
A rewritten power script also waits while any other warning for the same power from the same source is pending
(Kassad has 10 sneak-attack scripts on one team).

### Text, sound, radar

- Strings live in a new `map.str` per map folder (no Chaos challenge map has one; the engine loads
  `<map folder>\map.str` when it exists, GameLogic.cpp). Labels prefixed `PRIV:`.
- Caption: `SHOW_MILITARY_CAPTION`, e.g. "ENEMY SCUD STORM INCOMING - GET OUT OF THE RED RING"; for far spots
  "ENEMY SCUD STORM INCOMING - LANDS AWAY FROM YOUR BASE". Clocks: `DISPLAY_COUNTDOWN_TIMER` on our timers, e.g.
  "Scud Storm launch" (30 s) and "Scud Storm" (long clock); `ENABLE_COUNTDOWN_TIMER_DISPLAY` once at start (Chaos
  only disables it in its end-of-game scripts).
- Sound: Chaos's own `AirRaidSiren` sound effect (already used on Tao's map).
- Radar: a radar event at the marker (`OBJECT_CREATE_RADAR_EVENT`), so the player can also jump to it.

## Constraints

- Chaos's archives are only read; everything ships in `!!!ChaosPrivateTweaks.gib`, built by `build_private.py`.
- Map edits use the existing tooling (`tools/mapfile.py`, `tools/mapwrite.py`); new script actions/conditions are
  added to `mapwrite.SPEC` with their engine IDs and parameter types (Coord3D parameters may need encoding support).
- Engine behaviour is checked in the public ZH source (TheSuperHackers/GeneralsGameCode), not assumed.
- `build_private.py` must fail with a clear message, writing nothing, if a map doesn't match what the patch expects
  (as `StrikesMismatch` does today).
- Existing suites keep passing; tests that pin the 2026-11-23 shield aiming are updated to the new rule.
- Install is a separate step the user triggers ("install"), done with the usual elevated copy and a hash check.

## Tests (automated, run against the installed Chaos files)

- Every live enemy fire action that targets the player (superweapon or power from the Goals list) is reachable only
  through a warn → fire pair, except the listed leftovers.
- In the timeline model (`tests/reach.py`), each fire comes 30 s after its warning, at the spot its warning marked.
- Every marker created is deleted again; every clock shown is hidden again; cancel paths reset cleanly.
- No Chaos power script can warn twice while a strike is pending.
- Superweapon spacing unchanged: earliest first strike still ≥ 28 min after the truce; 2 base strikes then far.
- Base spots meet their distance and terrain rules; marker names are unique per map.
- Every caption/clock label used in a map exists in that map's `map.str`; the marker INI parses and each ring size
  used has a matching marker type and picture.

## In-game check (the user, after install)

On any challenge map after 20:00: caption, siren, ping and clock show; the red ring appears at the target;
the strike lands inside the ring; the ring and clock go away after it lands. One check with two strikes close
together (two rings).

## Left to the builder

- Exact base spot coordinates (within the rules above) and the turn order.
- Ring sizes per strike, the ring picture, the marker object's exact fields.
- Cleanup delay per strike kind; caption wording polish; radar event type.
- Whether the work extends `tools/patch_strikes.py` or adds a new module run after it.
- Updating `docs/challenge-superweapons.md` and `docs/private-tweaks-install.md`.

## Addendum 2026-11-27: show the strike spots all game (small change)

Why: since powers no longer aim at the player's walls, the user wants to know ahead where strikes will land so they
can keep those spots clear or build walls/tough buildings on them ("so can get to know the location that will go
bombed"). Approved: option 1 of 4 (user, 2026-11-27, "okay bro pick 1"); the others were powers back on wall aiming
without a ring, a spotter for powers, or no change.

- From the start of the map (also during the truce, for planning), a small **amber bullseye** (dashed amber ring,
  150 across, with a dot in the middle) lies on each of the map's 4 base spots and on its far spots. It stays all
  game. When a strike is warned, the red ring appears around the same centre.
- Same decal trick as the red ring (neutral FS_FAKE object with the small flare model), but no smoke, and KindOf
  INERT: the engine skips inert objects when checking where you may build (BuildAssistant.cpp), so walls and
  buildings can go right on a spot.
- Claude's calls: far spots are marked too (they get bombed after the 2 base strikes); size 150 so 7 marks don't
  crowd the map (the user found many big rings crowded); amber so it doesn't look like a live warning.
- Built in `tools/markers.py` (spot marker INI block, `PRIV_StrikeSpot.tga`) and `tools/patch_strikes.py`
  (`PRIV Spot Markers`, a one-shot script at map start); tests check every spot gets a mark, the INI block and
  the picture.
