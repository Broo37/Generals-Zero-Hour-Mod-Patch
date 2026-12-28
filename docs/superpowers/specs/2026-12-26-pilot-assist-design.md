# Strike plan: jets that hit several targets in one order

Design, 2026-12-26. Item 5 of `docs/vanguard-borrow-list-3.md`. **The automatic version is built, 2026-12-26: fork `vanguard-0997` `9509ed0`, worked in a loaded save.**

From PilotAssist 0.1 by Shakbobi (github.com/Shakbobi/PilotAssist, `7bac0cb`, 25 December 2026, GPL-3.0 like our fork). Read in full,
not played. The author says it is an early version and was not tested with GenLauncher or other mods.

## The automatic version (this one gets built)

The user expected the planes to do it by themselves ("i think it is auto mode handled by the plane bro"), then: "hone the plan first for
automatic than go bro". PilotAssist's player marks every target; here the game does.

**For the player:** select jets, point at the enemy group, press **K**. A red circle flashes on the spot, a line says "Strike: 5 targets, 14 shots",
the jets go, each works through its own targets, then flies home to reload. The normal attack click stays: all jets on one target.

### Which enemies

Everything of an enemy within 150 of the mouse (`StrikeCircle` in `GXHud.ini`, 0 = the key is off) that the player sees now and these jets can hit.
No hidden or cloaked units, no mines, nothing inside a transport, nothing neutral. At most 40.

| First | What |
|---|---|
| 1 | The enemy under the mouse, also when the missiles cannot destroy it |
| 2 | What can shoot at aircraft |
| 3 | Vehicles, aircraft, armed buildings |
| 4 | Soldiers |
| 5 | Other buildings |

Inside a row the nearest to the mouse first.

### How many missiles

1. A target gets the missiles that destroy it: the health it has now against what that jet's weapon does to its armour. Fire and radiation after
   the hit are not counted.
2. Down the list. A target the missiles left cannot destroy is passed over, a smaller one behind it may still fit.
3. Missiles left after that go on the first target passed over. With every target covered they stay on the jet.
4. A target goes to the jet with the fewest targets so far, the nearest one of those; no single jet strong enough = several share it.
   So all jets fly at once instead of one doing all the work. Mixed jets are fine.

### Which jets

A jet that needs a runway, whose weapon has a magazine of 1 to 100, reloads at the base and does more than 1 damage. A jet with two such weapons
counts with the one that does most with a full magazine. A gun (more than 10 shots) gets half as many shots again, because it misses a part. That takes the Laser Stealth Fighter (60 shots) right, and leaves out both MiG Bombers (0.01 damage), the Spectre
(150 shots) and all Kirovs and helicopters.

### In the match

- The key sends the list of targets as an order (message 1964), so a replay plays it again. The match itself does the sharing.
- A jet goes to its next target when its missiles for this one are away or the target is dead, home when the list is done.
- Any new order of the player ends the jet's list. Jets still at the airfield take off first; empty ones are left alone.
- Missions, challenges and skirmish only. Not in photo mode or a unit's eyes.
- The save file stays as it is: after loading, a jet finishes the target it is on and goes home.

### Pieces

| File | Holds |
|---|---|
| `GameLogic/GXStrikePlanRule.h` (Core) | The order of targets and the sharing, no engine types; tested alone on GitHub |
| `GameLogic/GXStrikePlan.h`, `GXStrikePlan.inl` (in `JetAIUpdate.cpp`) | The order, which jets, the list of each jet |
| `GameClient/GXStrikeKey.h` (in `MetaEvent.cpp`) | The key: finds the enemies, circle, text, voice |
| `MessageStream`, `GameLogicDispatch`, `JetAIUpdate.h` | A few lines each |

No `ControlBar.h`, no button, no picture. Sharing and the jet's list are after PilotAssist (Shakbobi), who is named in the files.
Marking by hand is a second version, only if the user misses it.

## Kept for later: marking by hand (the first plan)

Today eight King Raptors that attack a tank all fire at that one tank. With this: select the jets, press K, mark targets, press Enter.
Each target gets as many missiles as it takes to destroy it, all jets go at the same time, then fly home.

| Do | What happens |
|---|---|
| Select jets of one type, K | The plan opens |
| Click an enemy | It gets the missiles that destroy it; again = one more |
| Drag a box | Every enemy in it, nearest first |
| Double-click an enemy | Every enemy of that type on the screen |
| U, I, B | All vehicles and aircraft, all infantry, all buildings on the screen |
| 0 to 9 over a target | Exactly that many missiles |
| Right click | On a target: one missile less. On open ground: stop planning |
| Enter or K | Launch |
| Esc | Stop planning |

Over each target: a missile and its count, red when the jets do not have enough. The ammo marks over the jets turn red for what the plan uses.

## Chaos's jets

Read from the installed Chaos v49 (31 buildable things with a jet's AI).

| Kind | Which | In the plan |
|---|---|---|
| Missile jets | Raptor, King Raptor, Black Widow, Stealth Fighter, King and Support Stealth Fighter, MiG, Nuclear MiG, Phoenix, Razor | Yes, 2 to 6 missiles each |
| One-bomb jets | Aurora, Hyper Sonic Aurora (2 bombs with its upgrade), Omega Aurora, F-16XXL, F/B-22, Tornado, and the Aurora that Chaos calls Alpha Humm-Vee inside its files | Yes, one bomb = one target |
| Laser Stealth Fighter | 60 small shots, plus a second pretend weapon that only draws the ammo marks | Yes, with a rule of our own (below) |
| Carpet bombers | EMP MiG Bomber, Nuclear MiG Bomber | No: their weapon is a pretend one with 0.01 damage, PilotAssist would ask for 99 bombs a target |
| Spectre Gunship, all Kirovs, helicopters | | No: they circle or hover, they do not make a pass |

## What we take and what we change

| Part | Take | Change |
|---|---|---|
| Sharing the missiles (`SplitStrike.cpp`) | Yes | Which jets and which weapon count: our own rule file |
| The jet working through its list (`JetAIUpdate`) | Yes, our file is nearly the same there | - |
| Marking with the mouse and keys (`SplitStrikeTranslator.cpp`) | Yes | The other modes of our build must be off first: aim circles, patrol clicks, photo mode, a unit's eyes |
| The numbers box | No | It copies the game's tooltip window, which our bar has restyled. Ours is a small plate in the bar's own look |
| The button and its icon | Later | K is enough for the first version. The button needs `ControlBar.h`, and a picture in an archive |
| Window title "PilotAssist", setup program | No | - |

8 of the 18 old files it touches do not take its changes by themselves (tried with `git apply --check`), and the two `MessageStream` files are in
another folder in our build. The changes in them are small and are placed by hand.

## Decisions (mine, the user can change them)

1. **Key K.** Free in Chaos and in our build. The letters on the buttons of Chaos's jets are A, B, C, G, R, S and T. While the plan is open U, I
   and B mark targets, so B is Ground Attack again as soon as the plan closes. Can be changed as `GXStrikePlanKey` in `CommandButtonHotKeys.ini`.
2. **`StrikePlan = 0` in `GXHud.ini`** switches it off.
3. **A weapon counts** when its jet needs a runway, goes home to reload, and the weapon does real damage. Only the weapon the jet would
   use on that target counts, not all slots together. That handles the Laser Stealth Fighter and leaves the carpet bombers and the Spectre out.
4. **Missiles, not guesses.** Damage from fire or radiation after the hit is not counted, so a MiG may get one missile more than needed.
   Enough is better than one too few.
5. **Not against other people.** Missions, challenges and skirmish only, like the played soldier.
6. **Saving in the middle:** the save file stays as it is. After loading, a jet finishes the target it is on and flies home; the rest of its list
   is forgotten. The missiles for those stay on the jet.
7. **The order goes into the replay** as a new message, 1964, after the played soldier's 1963.

## Order of work

1. The rule by itself, no game: `GXStrikePlanRule.h` (which weapon counts, missiles for a target, sharing them out) with a test on GitHub, like the
   foot rule. Test first. Cases: eight Raptors and five tanks; one bomb a jet; too few missiles; a target only some jets can hit; Laser Stealth Fighter;
   MiG Bomber refused.
2. The order and the jets: message 1964, `JetAIUpdate`, dispatch. Try on the hidden desktop with jets from a real airfield.
3. Marking and the plate: mouse, keys, counts over targets.
4. Hidden tests, 60 and 30 steps. Then the handover and rows in `docs/test-debt.md`.

Branch `strike-plan`, on top of the newest build with everything (`vanguard-0997` with the money box fix).

## Checks before it is called done

| Check | Good when |
|---|---|
| Four Raptors, four tanks | Four tanks hit in one go, missiles as announced, all jets land and reload |
| Two Auroras, three targets | Two hit, the third shows red |
| A target dies on the way | That jet goes on to its next target or home |
| A new move order in the middle | The plan ends for that jet |
| The airfield is destroyed in the middle | No crash, the jets do what they did before |
| Laser Stealth Fighter | The number is right, no 99 |
| Save and load in the middle | Loads; the jets finish their target and go home |
| Old features | Ctrl+J, photo mode, a unit's eyes, patrol and aim circles still work; Esc and right click close only the plan |

## Open points

- How well a jet turns to its next target when the targets stand far apart: only a run in the game shows it.
- Anti-air that shoots missiles down: the plan does not add missiles for it. If it turns out too few get through, one extra a target is a small change.
