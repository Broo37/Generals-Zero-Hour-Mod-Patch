# USA12 soft copies (Laser, Air Force, Super Weapon, Armor)

A softer copy of udr's `USA12 Chaos Laser - Unlocked` (only read, never changed). The user asked for it on 2026-12-25 after
a 36-minute match: "please disable timer on rocket toxin count down also this map need delay like 15-30 min for me to
prevent destroyed by gla, the enemy is so dense and i got more timer, so punishing".

Build: `python -I build_usa12_soft.py` (writes the four copies into both Maps folders).

On 2026-12-26 the user said "go build usa12 bro", so the same copy was made from our three play-as maps: `USA12 Chaos Air
Force - Soft`, `USA12 Chaos Super Weapon - Soft`, `USA12 Chaos Armor - Soft`. Those maps keep udr's script names and timers,
so every change below is the same on all four. Run the build again after a play-as set is rebuilt. The delay is one number,
`HOLD` (1200 seconds).

## What udr's map does

Read from the map's scripts and the user's match diary (that Vanguard build ran 30 steps a second: frame / 30 = seconds).

| When | What |
|---|---|
| 30 s after the intro | "Start Enemy": both GLA bases may build units, get $200,000 each and the general's powers. First attack on the user's units: 3:17 |
| A Strategy Center is built | the first GLA base builds its Scud Storm, which fires every 5 minutes. First hit on the user: 10:53 |
| The player has two superweapons, or attacks or destroys one of the GLA's | the Karl gun and a second Scud Storm start their 5-minute countdowns |
| 10 min after a War Factory or Airfield | the later wave types join |
| 30 min after the intro, once units enter the GLA base | the toxin missile's 30-minute countdown; when it runs out the mission is lost |

The map also has a "no units for 10 minutes" script, but it is switched on for Hard only. A mission started from the
Skirmish menu runs as Medium.

## What the copy changes

| Change | How |
|---|---|
| No GLA attack team is built in the first 20 minutes after the intro | the timer "Start Production" holds 1200 s, not 30 |
| No Scud Storm, Karl gun, Rebel Ambush, Anthrax Bomb or Sneak Attack in that time, whatever the player builds or attacks | nine scripts also wait for that timer |
| The first Scud Storm or Karl shot comes at minute 25 at the earliest | their 5-minute countdowns can only start after the 20 minutes |
| The later wave types and the buildable Airships / Hands of Nurgle come at minute 30 at the earliest | their clocks start after the 20 minutes too |
| No toxin missile countdown, no launch, no defeat by it | the script that started it now only shows the four silos on the map |
| The GLA fires a Scud Storm at most once in 20 minutes, and the Karl gun at most once in 20 minutes (udr: every 5 minutes). Added 2026-12-25, the user: "on enemy give them cooldown 20 minute" | the Scud Storm script switches itself back on after 1200 s, not 10; "Fire Karl" starts its own 1200 s timer when it fires and waits for it |

Not changed: everything standing on the map (56 Demo Traps, 44 mortar sites, 38 Mega Marauders, the patrols), how hard
the GLA attacks once it starts, and the win: capture the two missile sites and the two toxin vats. Taking one of the two
Reinforcement Pads in the west (about 690,1900 and 790,1800) still brings udr's one-off attack group there, also early.
Entering the GLA base with an army before minute 20 uses up the call for its two guard teams, so those never come.

The Scud Storm cooldown is one for the whole GLA side: with two Scud Storms standing it is still one shot in 20 minutes.
The clocks the game shows for the enemy's Scud Storm and Karl gun still run their 5 minutes and then stand at "ready"
until the cooldown is over. The cooldown is one number, `COOLDOWN`.

`tests/test_usa12_soft.py` (17 tests for each of the four maps, 68 in all) plays the map's scripts second by second for a player who builds, attacks and destroys
everything the map asks about at second 0, on all three difficulties.

## In-game checklist (Vanguard, start from the Skirmish menu, after restarting the game; a new match, not a save)

1. The copy is in the list and loads.
2. No GLA team attacks the base before about minute 20.
3. A Strategy Center and two superweapons before minute 20 start no Scud Storm and no Karl countdown.
4. The GLA does attack after minute 20, and the first Scud Storm comes at minute 25 or later.
5. After minute 30, with units in the GLA base: no toxin missile clock on the screen.
6. The mission can still be won by capturing the two missile sites and the two toxin vats.
7. After a Scud Storm hit, the next one comes 20 minutes later or more; the same for the Karl gun.

Results: the Laser copy was built and installed 2026-12-25; on 2026-12-26 the user asked for the other generals ("go build
usa12 bro"), with no word on the single checks. The three other copies were built and installed 2026-12-26 (same files in
both Maps folders) and have not been played yet.
