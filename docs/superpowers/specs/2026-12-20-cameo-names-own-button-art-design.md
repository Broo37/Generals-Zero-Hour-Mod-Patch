# Cameo Names: own build-button pictures for look-alike units (2026-12-20)

User, after the Vehicle Crew round: "is there any unit sharing same pic but different unit? i think you can
generate with codex bro to make it different". Picks: "Build menu only (Recommended)", "Chaos art first
(Recommended)"; then "use astra 6.3 bro" (the Codex model).

**After the first preview (2026-12-20):** "keep the jarmen kell for meme" (pick "Keep the meme one"): the
Demolition Jarmen Kell stays on Chaos's shared "Ricardmen Kellos" picture, so **20 units / 36 buttons** change
(2 Chaos pictures, 18 Codex). "make some redraw add meme component like chaos": Walking Stuka, Frog Rocket
Launcher, Fire Drill and Mega Man Cannon get meme versions (puns on their names; no real people or famous
characters), the user picks first or meme version per unit from `previews/cameo-names-own-art-meme.png`. The first
18 drawings are kept in the main checkout's `dist\own-art\v1-2026-12-20\` ("please save what already has been
drawn").

**Final picks (2026-12-20, meme preview):** Walking Stuka: meme (mechanical legs); Frog Rocket Launcher: first
version (a centered-frog meme 2 was drawn because meme 1's frog sat under the top-left badges; the user kept the
first); Fire Drill: meme (evacuating workers); Mega Man Cannon: meme (human cannonballs). The other 14 Codex
pictures: first version. So the repo pictures are the 14 first versions + 4 meme/first picks = 18 Codex pictures,
plus Chaos `SUFanatic` (Fanatic) and `SRBrdm` (Roach). Lesson for later art: keep the top-left 30 x 35 % (can-hit
and stealth badges) and the top-right corner (kind icon) free of the subject.

**As built (2026-12-20):** see `docs/cameo-names-install.md`, "Own build-button pictures"; built cells in
`previews/cameo-names-own-art-built.png`. The "35 buttons" first written here was a miscount: the list has 36.

## Intent

In Chaos, 22 build-button pictures are each used by two or more **different** units (names that the shared-pictures
rule, `_agreed_name`, does not join): Camel and Walking Stuka, Particle Cannon and Laser Uplink Cannon, Battlemaster
and Command Tank, and so on. Cameo Names already writes each button's own name on its copy, but the art is the same,
so a glance at the menu cannot tell them apart. Goal: every different unit on the build menus gets its own picture,
with Cameo Names' name, icon and badges drawn on it like on every other picture.

Only one pair shares a menu today (Air Force defense page: Air Support Center and Sentinel Tower, both the Listening
Post picture); the others sit in different menus of one general (GLA: Flak Trooper at the Barracks, Stinger Site at
the Worker) or in different generals' menus (Camel: Demolition; Walking Stuka: Special Weapons). The user asked for
all of them.

## Goals, non-goals, anti-goals

- Goal: the 21 buttons below get a picture no other differently named build button uses (Chaos, all 3 looks,
  GenLauncher and Vanguard Tactical).
- Non-goal: the selected-unit portrait and the unit picture (build queue, passengers). They keep Chaos's shared art
  (user's pick "Build menu only"; those would need copies of up to 93 Chaos unit files). So a Walking Stuka being
  built shows the Camel in the build queue, as today.
- Non-goal: Contra (its own round later, if the user wants it). Upgrades, powers and general's-powers buttons that
  share art (only the two superweapon pairs below are in this list).
- Anti-goals: no text, letters, numbers or logos inside the new art (Cameo Names draws the name; text under it
  would clash); no art that hides the unit behind the bottom name strip (the Classic look's name can take 3 lines,
  about the lower 40 %: the plant picture was chosen for staying visible there); no change to Chaos's game data
  (only Cameo Names' own `CommandButton.ini` copy, which it already ships, points the 21 buttons at new cells).

## The list

The unit the shared picture was drawn for (by the picture's name; for a tie the unit found in more generals'
menus) keeps Chaos's picture. The others get new art:

| Shared Chaos picture | Keeps it | Gets its own picture | From |
|---|---|---|---|
| `SUStinger`, `SUToxinStingerSite`, `Demo_StingerSite` | Stinger Site | Flak Trooper (GLA, Stealth, Salvage, Toxin, Demolition: 5 buttons, one picture) | Codex |
| `SAHummer` | Humm-Vee | Advanced Humm-vee (Super Weapon) | Codex |
| `SAICBM` | ICBM (Laser) | Cruise Missile Silo (5 USA generals' defense pages) | Codex |
| `SAUplink` | Particle Cannon | Laser Uplink Cannon (Laser) | Codex |
| `SNBattlemaster` | Battlemaster | Command Tank (China and 4 China generals' Command Centers) | Codex |
| `SNInferno` | Inferno Cannon | Immolator Cannon (Special Weapons) | Codex |
| `SNListeningPost` | Listening Post | Air Support Center (Air Force, Laser, Super Weapon) | Codex |
| `SNListeningPost` | Listening Post | Sentinel Tower (Air Force) | Codex |
| `SNTankHunter` | Tank Hunter | Ramjet Tank Hunter (Tank) | Codex |
| `SSChemBunk_L` | Chemical Bunker | Nuclear Warfare Bunker (Nuke) | Codex |
| `SSFakeStructureDetonation` | Cannon Barrage (Karl Gerat) | Fire Drill (Underminer power and its shortcut) | Codex |
| `SSHideBomb` | Demo Trap | Phosphorus Demo Trap (Salvage) | Codex |
| `SUAngryMob` | Angry Mob | Angry Man (Salvage) | Codex |
| `SUAngryMob` | Angry Mob | Fanatic (Demolition) | Chaos `SUFanatic` (its own unit picture) |
| `SUCamel` | Camel | Walking Stuka (Special Weapons) | Codex |
| `SULatrun` | Latrun | Frog Rocket Launcher (Stealth) | Codex |
| `SUMortarSite` | Heavy Mortar | Mega Man Cannon (GLA, Toxin, Demolition, Salvage) | Codex |
| `SURecoillesRifleman` | Recoilless Rifleman | Anti-Tank Redoubt (Demolition) | Codex |
| `SURicardmenKellos_L` | Jarmen Kell | ~~Demolition Jarmen Kell~~ dropped: keeps the meme picture (user) | (was Chaos `SUDemoJarmenKell`, unused) |
| `SURoach` | Flying Roach | Roach (Demolition, a BRDM) | Chaos `SRBrdm` (unused in Chaos) |
| `SUScudLauncher` | SCUD Launcher | SCUD Position (GLA) | Codex |

Left as is: `SSEarthShaker`, "Fire Marker Cannon" and "Marker Cannon", which are one power (its button and its
shortcut). Not used: the Sentinel Tower's own unit picture `SAFence` (the Wall button uses it) and the Angry Man's
`Demo_AngryMob` (Demolition's Angry Mob button uses it): either would make a new look-alike pair.

18 Codex pictures, 3 Chaos pictures. The preview may swap who keeps Chaos's picture in any row.

## Approaches

- **A (picked): Chaos's art first, Codex for the rest.** 3 buttons take a Chaos picture that already shows that
  unit and that no other build button uses; Codex draws the other 18.
- B: Codex draws all 21. One style for every new picture, but Chaos's own matching art goes unused.
- C: a tint or small marker on one button of each pair instead of new art. Dropped: the user wants the pictures
  themselves to differ.
- Scope alternative (not picked): also the selected-unit and build-queue pictures: 69 shared pictures, about 200
  units, copies of up to 93 Chaos unit files (like the Vehicle Crew's `TankCrew.ini`).

## The art (Codex)

- Drawn by Codex's image generation tool with the model **gpt-6.3-astra** (user: "use astra 6.3 bro"), through the
  Codex plugin, the way the plant pictures were (`docs/heavy-weapons-plant-install.md`). If that model slug is not
  available, stop and ask (no silent fallback to another model).
- Each brief gives Codex: the unit's name, side and general, what it is and does in Chaos (its Chaos tooltip text
  and weapons), the Chaos picture it currently shares (so the new one is clearly different), and 3-4 Chaos build
  pictures as the style reference (painted 3D-render look, the unit large in frame, outdoor sky/ground background,
  GLA desert, China green/grey, USA clean).
- Format: 600 x 480 (5:4), PNG, no text or logos, the unit's main shape in the upper 60 % so the Classic look's
  name strip does not hide it.
- One picture per unit first. Codex writes into the git-ignored `dist\own-art\` folder; prompts saved beside them.
- Preview: `previews/cameo-names-own-art.png`, one row per changed button: Chaos's shared picture, then the new
  picture as built in Modern / Classic / Tactical. The user approves it or names rows to redraw or swap; only
  approved pictures go into the repo as `tools\pictures\ccn_<unit>.png`.

## Build notes (what changes)

- `tools/cameo_names.py`: a table `OWN_BUTTON_PICTURES = {button: (shared Chaos picture, new picture)}`; the new
  picture is a Chaos MappedImage name (`SUFanatic`, `SUDemoJarmenKell`, `SRBrdm`) or a key of a repo picture under
  `tools\pictures\`. For repo pictures, the build adds an in-memory overlay (a sheet and a MappedImage each, through
  `Chaos.add_overlay`) so the cell is cut and drawn like any Chaos picture; that overlay is not shipped: Cameo Names
  ships only its cells and its `CommandButton.ini` copy, as today. `collect()` uses the new picture for those
  buttons; everything else (name, icon, can-hit, stealth, low-power badges, tooltips) is unchanged.
- Stops the build (a `ButtonPictureMismatch`) when a listed button is gone, no longer uses the expected shared
  picture (a Chaos update), when a Chaos picture in the table is missing, or when a new picture is already used by
  a differently named build button.
- `build_cameo_names.py`: no new archive files beyond the new cells (sheets and `CCN_CameoNames.ini` grow).
- Heavy Weapons Plant buttons, the Vehicle Crew copy, redraws (portraits / unit pictures / upgrades), Contra and
  the tip fonts: unchanged.

## Tests

- Every listed button's `ButtonImage` in our `CommandButton.ini` is a cell cut from its new picture (pixels match
  the source scaled to the cell before the name is drawn, or the cell key carries the new picture).
- After the change, the only build-button picture still used by differently named buttons is `SSEarthShaker`
  (pinned).
- The 3 Chaos pictures exist and no other build button uses them; each repo picture is 600 x 480.
- A Chaos change to one listed button (other picture, button gone) stops the build with `ButtonPictureMismatch`.
- Pins move: the cell count grows (the 36 buttons' new cells; buttons with the same new picture, name, icon and
  badges share one cell; the exact number is pinned from the build with a comment). Redraw counts unchanged.
- Compare with the installed build: every old cell the same pixels except the 21 changed buttons' cells.

## The 36 buttons (Chaos v49, survey 2026-12-20)

- Flak Trooper: `Command_ConstructGLAInfantryFlakTrooper`, `Slth_`, `Salv_`, `Chem_`, `Demo_Command_ConstructGLAInfantryFlakTrooper`
- Advanced Humm-vee: `SupW_Command_ConstructAmericaVehicleBetaHumvee`
- Cruise Missile Silo: `Command_ConstructAmericaCruiseMissileSilo`, `Airf_`, `Armor_`, `Lazr_`, `SupW_Command_ConstructAmericaCruiseMissileSilo`
- Laser Uplink Cannon: `Lazr_Command_ConstructAmericaParticleCannonUplink`
- Command Tank: `Command_ConstructChinaTankCommandTank`, `Infa_`, `Nuke_`, `Spec_`, `Tank_Command_ConstructChinaTankCommandTank`
- Immolator Cannon: `Spec_Command_ConstructChinaVehicleFirestormCannon`
- Air Support Center: `Command_ConstructAmericaAirControlCenter`
- Sentinel Tower: `Command_ConstructAirF_AmericaGuardTower`
- Ramjet Tank Hunter: `Tank_Command_ConstructChinaInfantryTankHunter`
- Nuclear Warfare Bunker: `Nuke_Command_ConstructChinaNuclearWarBunker`
- Fire Drill: `Command_UnderminerSuperweaponAttack`, `Command_UnderminerSuperweaponAttackFromShortcut`
- Phosphorus Demo Trap: `Salv_Command_ConstructGLADemoTrap`
- Angry Man: `Command_Crazy_ConstructGLAAngryMan`
- Fanatic: `Command_Crazy_Demo_ConstructGLAInfantryFanatic`
- Walking Stuka: `Command_Construct_ChinaVehicleWalkingStuka`
- Frog Rocket Launcher: `Slth_Command_ConstructGLAVehicleScudLauncher`
- Mega Man Cannon: `Command_ConstructGLAKarlGeratSuperweapon`, `Chem_`, `Demo_`, `Salv_Command_ConstructGLAKarlGeratSuperweapon`
- Anti-Tank Redoubt: `Demo_Command_ConstructGLAATSite`
- ~~Demolition Jarmen Kell: `Demo_Command_ConstructGLAInfantryJarmenKell`~~ (dropped, keeps the meme picture)
- Roach: `Demo_Command_ConstructGLAVehicleBRDM1`
- SCUD Position: `Command_ConstructGLASCUDPosition`

## Left to the builder

Cell naming of the new pictures (`CCN_` + picture name, as today); the exact Codex prompt wording; how many style
references per brief.
