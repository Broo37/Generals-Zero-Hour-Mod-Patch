# GLA Chaos Demolition (Juhziz)

Copies of udr's twelve GLA Chaos Stealth Ver2 missions where **the player is Juhziz**, Chaos's Demolition General
(`FactionGLADemolitionGeneral`), instead of Kassad, the Stealth General (2026-12-13/14, the user's pick: "next we do
gla map for general juhziz explosion bro"). It is the third "pick your general" set, after the Tao and Infantry copies
of udr's China missions (`docs/play-as-tao.md`, `docs/play-as-infantry.md`). udr's own maps are left as they are and
still play as Kassad.

Build: `python -I build_play_as_demolition.py` writes twelve folders `GLA01 Chaos Demolition` ...
`GLA12 Chaos Demolition` into `Documents\Command and Conquer Generals Zero Hour Data\Maps`. `--maps
<folder>` builds somewhere else. The logic is shared with the Tao and Infantry copies in `tools/play_as.py`, which
now holds a table for the "from" general too (Kwai or Kassad); `build_play_as_demolition.py` is Juhziz's table.
Names: since 2026-12-15 the copies are named like udr's maps, after the general you play (the user: "the naming is
confusing ... gla01 chaos demolition, please correct the other map too"; Tao's word is "Nuke", the user's pick). Until
then they were `GLA0N Chaos Stealth Ver2 - Demolition`; those folders were moved to `Maps_backup_2026-12-15_old_names`
(in both Maps folders). Saves made on the old names don't need the old folders: each save file carries its own copy of
the map.
Tests: `tests/test_play_as_demolition.py`, `tests/test_play_as.py`, `tests/test_mapswap.py` (and the Tao and Infantry
tests, unchanged).
Design: `docs/superpowers/specs/2026-12-14-play-as-demolition-design.md`; plan:
`docs/superpowers/plans/2026-12-14-play-as-demolition.md`.

**Generals Vanguard** has its own Maps folder (`Documents\GeneralsX\GeneralsZH\Maps`), filled by the Chaos-for-Vanguard
build (`docs/vanguard-chaos-install.md`). The new copies reach Vanguard on its next build, or by copying the 12
folders there.

## What changes in each copy

1. **Every Kassad side becomes Juhziz's** (`FactionGLAStealthGeneral` to `FactionGLADemolitionGeneral`): the player's,
   and the sides that become yours mid-mission (GLA08's GLA base, handed over whole; GLA11's POWs and late
   reinforcements). GLA09's enemy is the exception (below).
2. **Every Kassad thing on the map becomes Juhziz's, whoever owns it**: placed objects, team unit lists and every
   script parameter naming a Kassad object or button. That includes things on other sides that are about you: GLA01's
   allied opening force, GLA02's base handed to you, GLA10's Command Center you find, and udr's shared scripts (the
   enemy's target lists, "player has N of X" checks, build locks, button removals). `Slth_X` becomes `Demo_X` (34 of
   the 42 Kassad names udr's maps use have one), otherwise the stand-in below, or stays where Juhziz has nothing like
   it (leftovers below).
3. The Rebel Ambush locks and grants aimed at the player use Terrorist Ambush (below).
4. **The Karl Gerat follows udr's Scud Storm**: next to each of udr's Scud Storm lines, the same line for the Karl
   Gerat (below).
5. `map.ini` gets one block at the end that makes Juhziz's side-bar Terrorist Ambush work, on every copy but GLA06's
   (below).

The player is the first Kassad side in the map, and the build checks it is the map's human side (the engine's rule).
Plain GLA things stay as udr placed them. Mission text, briefings, voice lines and previews still talk about Kassad's
war. No rebalancing beyond the stand-ins.

### Stand-ins and leftovers (Kassad things Juhziz has no version of)

| Kassad's | Shown as | Where | Becomes | Shown as |
|---|---|---|---|---|
| `Slth_GLAInfantryHijacker` | Hijacker ($600) | GLA10: 3 of yours + 1 placed; GLA12 your team; lists 05 10 12 | `GLAInfantryHijacker` | plain GLA Hijacker ($400): GLA10 hands you hijackers to steal vehicles, and Juhziz has no unit that can |
| `Slth_GLAInfantryRocketSniper` | Rocket Sniper ($600) | GLA01: 2 in the allied opening base | `Demo_GLAInfantryTunnelDefender` | his RPG Trooper |
| `Slth_GLAInfantryFundamentalist` | Fundamentalist ($800) | GLA05 checks ("infantry hunters" come at 6); lists 05 06 12 | `Demo_GLAInfantryFanatic` | his Fanatic ($1337), so udr's "too many fighters" checks still count something |

Leftovers stay Kassad's names: they only sit in build locks, button removals and lists that Juhziz can't meet anyway:
the Underminer and its build button, the Machine Gun Site and the Advanced Biplane (GLA12 lists).

### Rank powers with another name

| udr's script names | becomes |
|---|---|
| `SCIENCE_RebelAmbush1/2/3` | `SCIENCE_TerroristAmbush1/2/3` (the same power line, same slots, same side-bar type) |

Only in the player's `PLAYER_SCIENCE_AVAILABILITY`, `PLAYER_GRANT_SCIENCE` and `PLAYER_ACQUIRED_SCIENCE` lines.
Cash Bounty, Emergency Repair, Sneak Attack and Technical Training have the same names on both screens and stay.

- **udr's Rebel Ambush locks carry over**: the same Terrorist Ambush levels stay hidden (01-05, 08-11). Rebel Ambush 2
  is not on Kassad's promotion screen, but it is the step between levels 1 and 3, so it is renamed too (the rename
  check accepts a science on the screen or a prerequisite of one).
- **Locks that did nothing for Kassad do nothing for Juhziz** (the user's option 2 from the Tao copies): a player lock
  on a power Kassad can't buy but Juhziz can is set to `Available`. That opens the **Marauder** (udr hid it on 01, 03,
  11) and the **Black Market Nuke** (hidden on 11).
- udr's locks on the Anthrax Bomb name a power Juhziz doesn't have, so they do nothing.

## GLA09: the enemy stays Kassad

GLA09's enemy is Kassad himself: `TheEnemy`, `TheEnemySub1`, `TheEnemySub2`, plus the intro side `example` that shows
his powers (a US side whose scripts spawn his terrorists and fire his GPS Scrambler). These four are **kept sides**:
every string they own stays Kassad's (3 factions, 318 strings). A string's owner is its side (a faction), its team's
owner (a placed object, a team's unit type), or the side or team its script line names, else the script's side. The
build stops if one line names a kept side and another side.

**Build locks bind every player.** `TECHTREE_MODIFY_BUILDABILITY_OBJECT` names no player: the engine sets the lock on
the building type itself (`ScriptActions::doModifyBuildableStatus` -> `GameLogic::setBuildableStatusOverride`).
GLA09's "Byebye scuddy" (locks the Scud Storm, Airpad and Underminer) and "grant sneak attack (H)" (opens the Scud
Storm and Underminer again) therefore also hold back Kassad's enemy, whose build list has two Scud Storms. So on GLA09
those lines keep udr's Kassad names, and the copy adds the same line with Juhziz's name right after each: 3 lines
(Scud Storm twice, Airpad). The Underminer lines are leftovers and get none.

## The Karl Gerat

udr keeps Kassad's Scud Storm out of most missions. Juhziz's worker builds a second superweapon, the Karl Gerat
(`Demo_GLAKarlGeratSuperweapon`, $5000), which udr's lines don't name. Next to each Scud Storm line (button removal
`Demo_Command_ConstructGLAScudStorm` off the worker, or buildability of `Demo_GLAScudStorm`), the copy adds the same
line for the Karl Gerat, in the same script, so it is locked and unlocked exactly when the Scud Storm is (Claude's
pick A; the user can say "karl open" for B, leaving it open):

| Map | udr's Scud Storm lines |
|---|---|
| GLA01, 02, 04, 05 | button removed from the worker (1 each) |
| GLA03, 06, 10 | not buildable (1 each) |
| GLA08 | not buildable (2: the map's start and when you reach the GLA base) |
| GLA09 | not buildable at the start; buildable again on Normal and Hard once you take the Sneak Attack Command Center |
| GLA07, 11, 12 | none: the Karl Gerat is buildable, like the Scud Storm |

11 lines on 9 maps; the build stops if a map's count changes. Other lines that name the Scud Storm are udr's mission
logic, not locks, and get no Karl Gerat line: GLA12's object lists ("GLA Structure List", "Superweapon List", "GLA
Dead Criteria") and its "player built a superweapon" check named Kassad's Scud Storm and now name Juhziz's. So on
GLA12 (Normal and Hard) building the Karl Gerat does not start udr's "superweapon built" timer, one of the triggers
that wake the US enemy and bring it 3 backup dozers; building the Scud Storm still does, and the enemy still wakes on
the others (destroying its buildings, entering its inner perimeter, losing its second US base, the POW rescue).

## The side-bar fix

Same cause as `docs/lend-lease-fix.md`. GLA03-09, 11 and 12 give the player a hidden plain GLA Command Center
(GLA01's belongs to the allied opening force; GLA02 and 10 have none). One of its powers shares a type with Juhziz's
side bar:

| His side-bar power | Plain Command Center power with the same type | Its module |
|---|---|---|
| `Demo_SuperweaponRebelAmbush` (Terrorist Ambush) | `SuperweaponRebelAmbush` | `ModuleTag_11` |

Each copy's `map.ini` except GLA06's gets at the end:

```ini
; Play as Demolition (build_play_as_demolition.py): the plain GLA Command Center loses the power that shares a type with Juhziz's side-bar Terrorist Ambush
Object GLACommandCenter
  RemoveModule ModuleTag_11
End
```

His other side-bar powers the plain Command Center also holds are the very same powers. Every plain GLA Command Center
on a map loses Rebel Ambush, also GLA01's allied opening force and GLA12's Jarmen squad; no script on those maps fires
it.

**GLA06 has no block** (the user's call: "b bro i think i dont use the gla ambush"): its enemy `Badguy02` fires Rebel
Ambush from its plain GLA Command Center ("Rebels Ready"), and keeps it. On GLA06 Juhziz's side-bar Ambush button may
do nothing, because the side bar can pick the player's hidden plain Command Center.

### Captured enemy Command Centers

The build checks his side bar against everything the player can come to own (start, script hand-overs, whole sides
handed over, capturable buildings) and stops on a clash Kassad did not have. The table accepts these
(`ACCEPTED_CLASHES`):

| Map | Building | Its power with the same type as his |
|---|---|---|
| GLA08, GLA10, GLA12 | captured USA Command Center | Carrier Airstrike vs his Demo Trap bombing run (`SuperweaponGLADemoParaBombing`) |
| GLA09 | captured Kassad Command Center | the plain Rebel Ambush vs his Terrorist Ambush |
| GLA06 | your hidden plain GLA Command Center (no block) | Rebel Ambush vs his Terrorist Ambush |

After such a capture the side-bar button may pick that building and do nothing; the button on your own Command Center
still works. Kassad has the same kind of clash on these maps already. Taking the powers off the enemy would change what
the enemy can do. The build stops on any other new clash, and when an accepted one stops happening.

## Safety checks

- The build stops (`PlayAsMismatch`) when the installed Chaos changed what it relies on: a stand-in, science or Karl
  Gerat name missing or spelled differently; a rename not from Kassad's screen (or a step to it) to Juhziz's; the Karl
  Gerat button gone from Juhziz's worker or building something else; `ModuleTag_11` no longer holding
  `SuperweaponRebelAmbush`; his side-bar clashes not exactly the one above before the fix, or any left after it.
- It stops before writing a copy with a side-bar clash Kassad did not have and the table doesn't accept, when an
  accepted one no longer happens, or when a map's Karl Gerat line count is not the table's.
- It refuses a map whose first Kassad side is not the human side, a map with no Kassad side or a Juhziz side already
  (already swapped), a missing kept side, and a `map.ini` that already changes `ModuleTag_11` or names a Kassad thing.
- A Kassad name with no twin, stand-in or leftover entry stops the build and names the string; so does a lock or button
  line naming the Scud Storm where the build does not add a Karl Gerat line.
- Only the planned strings and lines change: the tests compare each copy with udr's map (objects and positions, teams,
  scripts with flags and order, waypoints, trigger areas), pin per map how many strings change and of which kind, and
  check GLA09's enemy strings are untouched.
- **After a Chaos update, rebuild.**

## In-game checklist

Start the game again so the new maps show in the list (Skirmish).

1. `GLA01 Chaos Demolition`, any difficulty: your base and units are Juhziz's (Demo workers, his
   Command Center and build menus); the allied opening force fights with his units. _pending_
2. Rank 3, any copy where udr allows it except GLA06: buy Terrorist Ambush. The side-bar button shows a clock and
   fires. Same for the Demo Trap bombing run and, at rank 8, the Black Market Nuke. (On GLA06 the Ambush button may do
   nothing; the enemy still springs its rebel ambush there.) _pending_
3. GLA01-04: the Terrorist Ambush levels udr hid stay hidden; Marauder shows on 01, 03 and 11, and the Black Market
   Nuke on 11. _pending_
4. Karl Gerat: not buildable on 01-06 and 08-10; buildable on 07, 11 and 12; on GLA09 (Normal or Hard) it unlocks with
   the Scud Storm when you take the Sneak Attack Command Center. _pending_
5. GLA08: when you reach the GLA base it becomes yours, with Juhziz's buildings. _pending_
6. GLA09: the enemy is still Kassad (his units, buildings, GPS Scrambler in the intro); you are Juhziz. The enemy
   doesn't build a Scud Storm before you take the Sneak Attack Command Center (as in udr's map). _pending_
7. GLA10: your starting hijackers are plain GLA Hijackers and can steal vehicles. _pending_
8. GLA11: freed POWs and the late reinforcements are Juhziz's units. _pending_
9. udr's originals and the Tao and Infantry copies play as before. On Generals Vanguard the new maps show after its
   next build (or a manual copy). _pending_

## As built (2026-12-14)

Strings swapped and lines added per copy:

| Copy | Factions | Objects | Team units | Script params | Sciences renamed | Locks set to Available | Karl Gerat lines | GLA09 lock lines |
|---|---|---|---|---|---|---|---|---|
| GLA01 | 1 | 31 | 0 | 3 | 3 | 1 | 1 | 0 |
| GLA02 | 1 | 25 | 1 | 3 | 2 | 0 | 1 | 0 |
| GLA03 | 1 | 8 | 0 | 9 | 3 | 1 | 1 | 0 |
| GLA04 | 1 | 17 | 0 | 3 | 2 | 0 | 1 | 0 |
| GLA05 | 1 | 23 | 0 | 95 | 2 | 0 | 1 | 0 |
| GLA06 | 1 | 67 | 0 | 43 | 0 | 0 | 1 | 0 |
| GLA07 | 1 | 30 | 0 | 0 | 0 | 0 | 0 | 0 |
| GLA08 | 2 | 19 | 0 | 4 | 3 | 0 | 2 | 0 |
| GLA09 | 1 | 11 | 0 | 0 | 4 | 0 | 2 | 3 |
| GLA10 | 1 | 48 | 0 | 44 | 6 | 0 | 1 | 0 |
| GLA11 | 3 | 24 | 0 | 0 | 3 | 2 | 0 | 0 |
| GLA12 | 1 | 11 | 15 | 62 | 0 | 0 | 0 | 0 |

GLA06 has no side-bar block; GLA06, 08, 09, 10 and 12 have their accepted clash.

The shared builder grew a "from" general table on the same branch. Before writing to Maps, the grown builder rebuilt
all 24 Tao and Infantry copies into a scratch folder, and every file (76) matches the copies in the user's Maps byte
for byte. udr's 12 GLA folders, the 12 China sources and the 24 copies hashed the same before and after the real
build.
