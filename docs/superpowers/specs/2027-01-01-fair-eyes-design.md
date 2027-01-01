# Fair eyes: enemy units pick only targets their side can see

Asked 2027-01-01 ("do the fair eyes bro as mode in field desk bro"), step 2 of the enemy AI analysis of the same day.

**Why.** The user plays nearly only solo missions and wants a fair enemy. Reading the engine and the Chaos data found one
real cheat: `AIUpdateInterface::getNextMoodTarget` asks the fog of war only for people, so the computer's units pick
targets through it. No health, damage or money cheats were found.

**What it does.** Row "Fair eyes" on Field Desk's Game screen, `FairEyes` in `GXHud.ini`, off without the line. On:
- idle units, turrets, attack-moves, guards and tunnel guards of a computer player at war with a person pick only what
  that player's side sees (one visible cell of the target is enough);
- a unit may pick whoever hit it in the last 10 seconds, as people's units fight back;
- scripted attacks and hunts, computer players on your side, and LAN or online matches (and their replays) stay as they were.

**Approaches.** (1, picked) one more filter in the target searches, read only. (2) the game's own fog filter: rejected, it
keeps a cache and takes the local player's fog pictures, so asking it for the computer would change what is drawn.
(3) shorter sight for the enemy: rejected, it weakens units and is not fair eyes.

**Risk.** Defenders can get too passive against long-range units. Off by default; hidden test compares both ways, then the
user's own match decides.

**Code.** Fork branch `fair-eyes` from `comrade-and-conquest` 84b5b96: `Common/GXFairEyes.h` (rule, `tests/gx/fair_eyes_test.cpp`),
`AI::gxFairEyes`, `PartitionFilterGXSeen`. The log says `[GXFAIR]` once and then once a minute.
