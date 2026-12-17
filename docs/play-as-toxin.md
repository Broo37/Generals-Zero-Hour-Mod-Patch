# GLA Chaos Toxin (Dr. Thrax)

Copies of udr's twelve GLA Chaos Stealth Ver2 missions where **the player is Dr. Thrax**, Chaos's Toxin General
(`FactionGLAToxinGeneral`, prefix `Chem_`), instead of Kassad, the Stealth General (2026-12-15, Claude's pick after the
user's "bro on next set lets do your recommendation"; the user wants every Chaos general playable on the campaign
maps). It is the fourth "pick your general" set, after Tao and Infantry on udr's China missions and Juhziz on these
(`docs/play-as-tao.md`, `docs/play-as-infantry.md`, `docs/play-as-demolition.md`). udr's own maps are left as they are
and still play as Kassad.

Build: `python -I build_play_as_toxin.py` writes twelve folders `GLA01 Chaos Toxin` ... `GLA12 Chaos Toxin` into
`Documents\Command and Conquer Generals Zero Hour Data\Maps`; `--maps <folder>` builds somewhere else. The logic is
shared in `tools/play_as.py`; `build_play_as_toxin.py` is Thrax's table.
Tests: `tests/test_play_as_toxin.py`, `tests/test_play_as.py` (and the Tao, Infantry and Demolition tests, unchanged).
Design: `docs/superpowers/specs/2026-12-15-play-as-toxin-design.md`; plan:
`docs/superpowers/plans/2026-12-15-play-as-toxin.md`.

**Generals Vanguard** has its own Maps folder (`Documents\GeneralsX\GeneralsZH\Maps`): the 12 folders are copied there
too.

## What changes in each copy

1. **Every Kassad side becomes Thrax's**: the player's, and the sides that become yours mid-mission (GLA08's GLA base,
   handed over whole; GLA11's POWs and late reinforcements). GLA09's enemy is the exception (below).
2. **Every Kassad thing on the map becomes Thrax's, whoever owns it**: placed objects, team unit lists and every script
   parameter naming a Kassad object or button. `Slth_X` becomes `Chem_X` (34 of the 42 Kassad names udr's maps use
   have one, the SCUD Storm included), otherwise the stand-in below, or stays where Thrax has nothing like it.
3. Kassad's Rebel Ambush locks and grants aimed at the player use Thrax's own Ambush (below).
4. `map.ini` gets one block at the end that makes Thrax's side-bar Ambush and Acid Strike work (GLA06: Acid Strike
   only, below).

The player is the first Kassad side in the map, and the build checks it is the map's human side. Plain GLA things stay
as udr placed them. Mission text, briefings, voice lines and previews still talk about Kassad's war. No rebalancing
beyond the stand-ins. Thrax has his own SCUD Storm, so udr's SCUD Storm locks work as they are (no extra lines, unlike
Juhziz's Karl Gerat).

### Stand-ins and leftovers (Kassad things Thrax has no version of)

| Kassad's | Shown as | Where | Becomes | Shown as |
|---|---|---|---|---|
| `Slth_GLAInfantryHijacker` | Hijacker ($600) | GLA10: 3 of yours + 1 placed; GLA12 your team; lists 05 10 12 | `GLAInfantryHijacker` | plain GLA Hijacker ($400): GLA10 hands you hijackers to steal vehicles, and Thrax has no unit that can |
| `Slth_GLAInfantryRocketSniper` | Rocket Sniper ($600) | GLA01: 2 in the allied opening base | `Chem_GLAInfantryTunnelDefender` | Toxin RPG Trooper ($300) |
| `Slth_GLAInfantryFundamentalist` | Fundamentalist ($800) | GLA05 checks ("infantry hunters" come at 6); lists 05 06 12 | `Chem_GLAInfantryToxinGrenadier` | Toxin Grenadier ($800), so udr's "too many fighters" checks still count something you build |

Leftovers stay Kassad's names: they only sit in build locks, button removals and lists that Thrax can't meet anyway:
the Underminer and its build button, the Machine Gun Site and the Advanced Biplane (GLA12 lists).

### Rank powers

| udr's script names | becomes |
|---|---|
| `SCIENCE_RebelAmbush1/2/3` | `Chem_SCIENCE_RebelAmbush1/2/3` (Thrax's own Ambush) |

Only in the player's `PLAYER_SCIENCE_AVAILABILITY`, `PLAYER_GRANT_SCIENCE` and `PLAYER_ACQUIRED_SCIENCE` lines. Anthrax
Bomb, Cash Bounty, Emergency Repair, Sneak Attack and Technical Training have the same names on both screens and stay,
so udr's locks on them hold for Thrax too.

- **udr's Ambush locks carry over**: the same levels stay hidden (01-05, 08-11). Level 2 is a step off both promotion
  screens (Kassad's `SCIENCE_RebelAmbush2`, Thrax's `Chem_SCIENCE_RebelAmbush2`), so the rename check accepts a science
  on the screen or a prerequisite of one, on both sides.
- **Locks that did nothing for Kassad do nothing for Thrax** (the user's option 2 from the Tao copies): udr's lock on
  the **Marauder** (01, 03, 11) is set to `Available`. Thrax has no Black Market Nuke, so GLA11's lock on it stays.

## GLA09: the enemy stays Kassad

As in the Demolition copies: `TheEnemy`, `TheEnemySub1`, `TheEnemySub2` and the intro side `example` are kept sides
(3 factions, 318 strings stay Kassad's). udr's build locks bind every player, so "Byebye scuddy" and "grant sneak
attack (H)" keep Kassad's names and get the same line with Thrax's name right after: 3 lines (SCUD Storm twice,
Airpad). The Underminer lines are leftovers and get none.

## The side-bar fix

Same cause as `docs/lend-lease-fix.md`: the side bar picks the building by the power's type. GLA03-09, 11 and 12 give
the player a hidden plain GLA Command Center (GLA01's belongs to the allied opening force; GLA02 and 10 have none). Two
of its powers share a type with Thrax's side bar:

| His side-bar power | Plain Command Center power with the same type | Its module |
|---|---|---|
| `Chem_SuperweaponRebelAmbush` (Ambush) | `SuperweaponRebelAmbush` | `ModuleTag_11` |
| `SuperweaponCropDustah` (Acid Strike, `SPECIAL_CHINA_CARPET_BOMB`) | `SuperweaponGLASturmtiger` (Sturmtiger Deployment) | `ModuleTag_12` |

Each copy's `map.ini` gets at the end:

```ini
; Play as Toxin (build_play_as_toxin.py): the plain GLA Command Center loses the powers that share a type with Thrax's side-bar Ambush and Acid Strike
Object GLACommandCenter
  RemoveModule ModuleTag_11
  RemoveModule ModuleTag_12
End
```

Every plain GLA Command Center on a map loses both powers; no script on the 12 maps fires the Sturmtiger, and none but
GLA06's fires the Rebel Ambush.

**GLA06's block removes only `ModuleTag_12`** (`MAP_CC_TAGS`): its enemy `Badguy02` fires Rebel Ambush from its plain
GLA Command Center ("Rebels Ready") and keeps it (the user's call on the Demolition copies: "i dont use the gla
ambush"). On GLA06 Thrax's side-bar Ambush button may do nothing; Acid Strike works.

### Chaos's own clash (every Toxin game)

Thrax's own Command Center (and his Command Truck) holds both Acid Strike and the Sturmtiger, one power type. That is
how Chaos ships him; the copies leave it (`OWN_CLASHES`). Checked in the engine source (GeneralsGameCode): the side bar
picks the building by type (`Player::findMostReadyShortcutSpecialPowerOfType`) but fires the button's exact power on it
(`Object::doSpecialPowerAtLocation` -> `getSpecialPowerModule(template)`), so Acid Strike fires. Its side-bar clock
can follow the Sturmtiger's: the readiness comes from the building's first module of that type.

### Captured enemy Command Centers

Accepted (`ACCEPTED_CLASHES`):

| Map | Building | Its power with the same type as his |
|---|---|---|
| GLA09 | captured Kassad Command Center | Rebel Ambush vs his Ambush; Sturmtiger vs his Acid Strike |
| GLA06 | your hidden plain GLA Command Center (Sturmtiger-only block) | Rebel Ambush vs his Ambush |

After such a capture the side-bar button may pick that building and do nothing; the button on your own Command Center
still works. The build stops on any other new clash, and when an accepted one stops happening.

## Safety checks

- The build stops (`PlayAsMismatch`) when the installed Chaos changed what it relies on: a stand-in or science name
  missing or spelled differently; a rename not from Kassad's screen (or a step to it) to Thrax's (or a step to it);
  `ModuleTag_11`/`ModuleTag_12` no longer holding the Rebel Ambush/Sturmtiger; his side-bar clashes before the fix not
  exactly the three above, or after it anything but Chaos's own; a per-map tag that is not one of the checked tags.
- It stops before writing a copy with a side-bar clash Kassad did not have and the table doesn't accept, or when an
  accepted one no longer happens.
- It refuses a map whose first Kassad side is not the human side, a map already swapped, a missing kept side, and a
  `map.ini` that already changes one of its tags or names a Kassad thing.
- Only the planned strings and lines change: the tests compare each copy with udr's map and pin per map how many
  strings change and of which kind (the Demolition copies' counts, apart from GLA11's single unlock).
- **After a Chaos update, rebuild.**

## In-game checklist

1. `GLA01 Chaos Toxin`, any difficulty: you are Thrax (Toxin workers, Toxin Rebels, his promotion screen). _pending_
2. GLA07 or GLA12 (udr locks none of the Ambush levels there; GLA01-05 and 08-11 hide some): once your rank allows,
   buy Ambush and Acid Strike; Acid Strike, Sturmtiger Deployment and Ambush fire from the side bar (Acid Strike's
   side-bar clock may show the Sturmtiger's). _pending_
3. GLA05: you can build Toxin Grenadiers; the US infantry hunters come once you have 6. _pending_
4. GLA06: the enemy's scripted ambush still happens; your side-bar Acid Strike works. _pending_
5. GLA08: when you reach the GLA base it becomes yours, with Thrax's buildings. _pending_
6. GLA09: the enemy is still Kassad; your SCUD Storm is locked and opens when udr's script says (Normal/Hard, after the
   Sneak Attack Command Center). _pending_
7. GLA10: your starting hijackers are plain GLA Hijackers and can steal vehicles. _pending_
8. `GLA01 Chaos Toxin` loads and plays on Generals Vanguard. _pending_

## As built (2026-12-15)

- Built with `python -I build_play_as_toxin.py` into GenLauncher's Maps folder: 12 copies; GLA06's block removes only
  `ModuleTag_12`, GLA09 keeps Kassad's 4 sides and gets 3 lock lines, every copy prints Chaos's own Acid Strike /
  Sturmtiger clash.
- Copied to Vanguard's Maps folder (`Documents\GeneralsX\GeneralsZH\Maps`); SHA-256 of every file equal in both.
- `python -I build_udr_diff.py --a "GLA01 Chaos Stealth Ver2" --b "GLA01 Chaos Toxin"` shows only the planned changes:
  the faction, 31 objects and 3 script parameters `Slth_` -> `Chem_` (the Underminer button removal stays Kassad's), the
  3 Ambush renames, the Marauder lock opened and the map.ini block.
- The Tao, Infantry and Demolition copies rebuild byte-identical with the changed builder (36 folders compared with
  the user's Maps).
