"""Scout Report, part 4: hand-written notes per mission, read from each mission's script by Claude (not checked in a
real match), and the script's trigger areas worth drawing on the picture. Keyed by the mission's short name
("China06"). Every line names what in the script it comes from, so it can be checked again after a map update.
"""
import collections

Area = collections.namedtuple("Area", "polygon label kind")
# kind: "win" (green fill: where you must go), "lose" (red fill: an enemy getting there loses the mission) or "alarm"
# (red outline: going in sets off the enemy)

NOTES = {
    "China06": {
        "lines": [
            "🎯 **Goal:** walk your Black Lotus onto the west end of the train bridge (D1, green WIN mark). That "
            "starts the ending and wins; the rest of the base does not have to die (script End_TriggerEvent: one "
            "Black Lotus in area \"Black Lotus Goes Here\").",
            "🧱 **The WIN spot sits among the Stinger Sites at D1-D2** (they hit ground too, Range 225): clear them "
            "before the Black Lotus walks in.",
            "⚠️ **Keep the Black Lotus alive:** the lose check is \"no Black Lotus and no China Barracks\", and it "
            "counts only the original China Barracks, not your Tank General one, so losing her most likely ends "
            "the mission (script Lose Condition).",
            "🚨 **Alarm zone (red outline, A1-D3):** while any of your units is inside, every GLA patrol and the "
            "\"surprise\" Scorpions, Quad Cannons and Technicals hunt you; when you all leave, they go back to their "
            "patrols (scripts GLA_Bridge Alarm_*).",
            "🚂 **Trains bring waves:** a civilian train comes 30-120 seconds after the last one left. Every time it "
            "stops at Side City station (H5), a GLA team gets off 8 seconds later and walks to you by the F5 road or "
            "the back door at D8; the teams grow over four trains (the biggest comes twice), then start over. "
            "Capital City station (C1) drops a team only on the first train (scripts Civ_Spawn_Train, Civ_Train_@ "
            "... Station, GLA_SideCity_Team 1-4, GLA_CapitalCity_Team 1).",
            "💰 **Money:** on Normal and Hard the GLA starts with nothing, and its garrison teams (Rebels and RPG "
            "Troopers in buildings) appear only on those two. When your cash drops below 300 the game pings the "
            "north and south supply spots (scripts Initial Cash_*, ON_Spawn_Initial Garrison Teams, Audio_Funds "
            "Low).",
            "🤖 The GLA's \"build attack units when you have more than 4 tanks\" rule counts the original China tanks, "
            "not your Tank General ones, so it likely never fires (script GLA_Create Player Unit Object List).",
        ],
        "areas": [Area("Black Lotus Goes Here", "WIN: Black Lotus here", "win"),
                  Area("Player Near Bridge", "Alarm zone", "alarm")],
    },
    "China07": {
        "lines": [
            '🎯 **Goal:** destroy every production building of all three GLA bases (the Outpost around F7, the '
            'City Base in the middle band, the Main Base in the north) **and** the Scud Storm at E1. Only when '
            'all of that is gone does the ending start and win; the check counts production buildings only, so '
            'defenses left standing do not block it (scripts Win_Condition, ENDING ENABLED, ENDVictory).',
            '⚠️ **The lose check is gentle:** you lose only when you have nothing left at all, no unit and no '
            'building. Your two starting dozers (B7) are real Tank General dozers, so building works normally '
            '(scripts The ON Switch, ON_Lose Condition, INTROReturnToPlayerControl).',
            '☢️ **Scud Storm clock (E1):** its timer starts hidden and frozen at 15:00. Three minutes after the '
            'Outpost wakes, EVA reports the Scud Storm, the timer shows and starts 3 seconds later, so the first '
            'strike comes about 18 minutes after the Outpost wakes (roughly 20 minutes into the mission). It '
            'fires only while you hold **more than $5,000**, aimed where it does the most damage, and again every'
            ' time it reloads (scripts Setup Scud Storm, User Enters Outpost Area, Enable Scud Storm, Resume Scud'
            ' Countdown, Use Scud Storm, Pause for Scud Reset, Reset Scud Storm).',
            '🚨 **The Outpost (D5-H8) wakes within a minute:** when any unit of yours enters its area, when you '
            'shoot its Defenders, or 60 seconds after you get control, whatever comes first. Then the Outpost '
            'Defenders (up to 1 Marauder, 3 Rocket Buggies, 4 Scorpions) hunt you, the Outpost may build units '
            'and buildings, and the City Base and Scud Storm clocks start (scripts INTROReturnToPlayerControl, '
            'User Enters Outpost Area).',
            '🏙️ **City Base alarm (band A4-H6):** the City Base gets $50,000 at the start; the script switches on'
            ' its unit building 10 minutes after the Outpost wakes, or at once when any unit of yours enters the '
            'City Base area. Its teams on the map are Rebels, Terrorists, Angry Mobs, Scorpions, Quad Cannons, '
            'Rocket Buggies, Technicals, Toxin and Bomb Trucks (scripts User Enters City Area, User Enters '
            'Outpost Area, Give GLA City Base +50K).',
            '🏰 **Main Base alarm (A1-H4, the whole north):** the Main Base gets **$250,000** at the start. The '
            'script lets it build units and new buildings 20 minutes after the mission starts (the intro counts),'
            ' or at once when any unit of yours enters the Main Base area, so scouting north of row 4 wakes it '
            'early. Its teams add Hijackers, Marauders, RPG troopers and a Scud Launcher (scripts Set '
            'Variables/Counters, User Enters Main Area, Give GLA Main Base +250000K).',
            '🔭 **Jarmen Kell sits in the city at D4:** he hides in the nearest building and uses his '
            'vehicle-snipe shot. 30 seconds after he hits one of your units he steps out, re-arms and hides in '
            'the nearest building again (a few seconds in the open), over and over. The game plays a warning when'
            ' you get near (B3-H5) and another line inside C3-F4 (scripts Jarmen Kell 1.0_Uses Vehicle Snipe, '
            '1.1_Garrisons Nearest, 1.2_Kell Vehicle Snipes, 1.3_Exit Garrison, Audio_XO_Jarmen Kell Warning, '
            'Audio_XO_Jarmen Kell in Area).',
            '🎬 **The start is a fight:** the intro kills two of your Overlord tanks by script and sets the '
            'Outpost Raiders (Scorpions, Rocket Buggies, a Marauder) hunting your convoy; you get control about a'
            ' minute in. The 4 Scud Launchers (C8-D7) and the Jarmen Kell at D6 near your start are intro props '
            'the script removes. When every raider is dead, objective 1 shows and your two dozers drive from B7 '
            'toward D7 (scripts INTROOverlordDeath01, INTROOverlordDeath02, INTROSetOffTheMadness, '
            'INTROCameraMove06, INTROKillPointMan, INTROReturnToPlayerControl, Text_Objective 1, Player_Dozers '
            'Move).',
            "🗺️ **When the Main Base's production buildings are all gone** the whole map is revealed and "
            'objective 2 shows. No difficulty changes anything here: every script is the same on Easy, Normal and'
            ' Hard (script Main Base_All Destroyed-->Reveal Map; all 97 scripts are d=111).',
        ],
        "areas": [Area('GLA City Base', 'City Base wakes', 'alarm'),
                  Area('GLA Main Base', 'Main Base wakes', 'alarm')],
    },
    "China08": {
        "lines": [
            "🎯 **Goal: wipe out the GLA's production buildings.** You win the moment the main GLA side has no "
            'building left that can make units (its base at C2-F2 starts with a Command Center, 2 Barracks and 4 '
            'Arms Dealers, and it may build more). '
            'There is no spot to walk to, and the town garrisons, Demo Traps and leftover defenses do not count '
            '(script Win Condition).',
            '⚠️ **You lose only when you have nothing left:** the lose check waits until every unit and building '
            'of yours is gone, so losing your base is not the end while anything survives (script Lose '
            'Condition).',
            '⏱️ **Attack teams from minute 3 (Easy: minute 5):** right after the intro the GLA starts building '
            'with 100,000 cash. First come small teams (2 Scorpions, 2 Quad Cannons, Technicals, a Rocket Buggy, '
            'Tunnel Defenders, Rebels). At 12 minutes those stop and bigger ones take over (4 Technicals, 3 '
            'Scorpions, ...). At 20 minutes the biggest arrive (up to 4 Scorpions + 2 Quads, or 3 Quads + 2 '
            'Marauders), and nothing ever switches that last level off. They come down the middle (D3-D7 to your '
            'base at B8), round the east through the town (F2-F5, H5, G7, E8, C7) and, on Normal and Hard only, '
            'down the west side (C4-B4-B7). On Hard one more team per level takes the middle road (scripts Set '
            'Timers, Start Building Teams, Attack Wave 1-3 Condition, Attack Wave 1 Condition - EASY, Level 1-3 '
            'Attack 1-7).',
            '🏚️ **Town garrisons (C6, E5, F5):** right after the intro, three squads of 4 Tunnel Defenders move '
            'into the office at C6, the house at E5 and the townhouse at F5. Once all of a squad is forced out, '
            'it hunts you. Driving into the town (C5-E6 or F4-G5) only flashes and reveals those 3 buildings. '
            'Freeing the town (the 7 "Occupy" tanks dead + the 3 buildings empty) only plays a voice line; you do'
            ' not need it to win (scripts Create Garrison Teams, Garrison Building 1-3 then Hunt, City Occupied '
            'Audio, City has been freed).',
            '💣 **Demo Traps depend on difficulty:** Hard keeps all 24, including ones right by your start (B6, '
            'C7, D8) and on the east road (G7, H5, H6). Normal removes those six. Easy also removes the six at '
            'the GLA base edge (D3, D4, F3, F4). The ones in town at C6, D6, E6 and G5 stay on every level. '
            'Destroying a trap brings a hint about your Listening Outposts: 2 of them drive into your base (B8) '
            'about 34 seconds after the intro (scripts JDG_Remove_Town_DemoTraps, JDG_Remove_GLABase_Defenses, '
            'Demo Trap Hint - E/N/H, Briefing 1-3 Audio, Bring in Listening Posts).',
            '💰 **Money and Easy-only help:** you start with 30,000 (Easy), 18,000 (Normal) or 10,000 (Hard); the '
            'GLA gets 100,000 on every level. Only on Easy the GLA stops rebuilding its base, for good, once any '
            'unit of yours sets foot in the base area (A2-H4), and walking in reveals the base; on Normal and '
            'Hard it keeps rebuilding. Easy deletes the Stinger Sites called "Stinger 1" to "Stinger 4", Normal '
            'only "Stinger 1" and "2", Hard keeps all 11 (scripts Set Money - E/N/H, '
            'JDG_Easy_TurnOff_BaseRebuild, Reveal GLA Base, Delete Stingers (E), Delete Stingers (N)).',
            '🔒 **Your toolbox is trimmed:** no Nuclear Missile silo on your Dozer; the Uranium Shells and Nuclear'
            ' Tanks upgrades sit on your Power Plant instead. Tank Drop, Artillery Barrage, V4 drop, EMP, Cash '
            "Hack, Frenzy 2-3 and Emergency Repair 2-3 are hidden from your general's powers (scripts Remove them"
            ' nukers, Limit China Technology).',
            '🎁 **Free stuff:** right after the intro Jarmen Kell (not your enemy) pops up at H7, snipes the crews'
            ' out of 2 Quad Cannons and 2 Scorpions parked there, and vanishes. The game also gives you the '
            'building-capture upgrade: the US War Factory and Power Plant at E8 and the Barracks at F8 switch on '
            'once they are yours (their Avenger, Paladin, Tomahawk, Microwave, ambulance, drone, Burton and '
            'Pathfinder buttons are removed) (scripts Spawn GLA Start Teams, Kell Snipe, Give Infantry Capture, '
            'Enable War Factory, Enable Power Plant, Enable Barracks, Remove buttons from War factory, Remove '
            'buttons from Barracks).',
            '🤖 **Template traps:** the GLA\'s "shoot this first" list names the plain China units and buildings '
            '(ChinaTankBattleMaster, ChinaBarracks, ...), not your Tank_ ones, so that order most likely does '
            'nothing; only its "tech buildings: 0" part fits, meant to make GLA teams ignore Oil Derricks and '
            'Artillery Platforms. The "base is built" voice waits for a plain ChinaWarFactory and the derrick tip'
            ' for plain Red Guards, so you will likely never hear them (scripts Define_Units, Set_GLA_Priorities,'
            ' JDG_GLA_Ignore_TechBuildings, Base has been built, Red Guard Derrick Audio).',
        ],
        "areas": [],
    },
    "China09": {
        "lines": [
            '🎯 **Goal: wipe out the four GLA bases.** The game wins when none of the four GLA sides has a Command'
            ' Center, Barracks, Arms Dealer or Supply Stash left (bases: top-left A1-C3, top-right F1-H3, '
            'bottom-left B6-D8, bottom-right F6-H8). Stinger Sites, palaces and the rest do not have to die '
            '(script Win Start).',
            '⚠️ **Lose one nuclear building and you lose:** if the Reactor (E5) or EITHER of the two Storage '
            'Bunkers (E5, F5) is destroyed, the mission is lost 2 seconds later; losing everything you own also '
            'loses. The three flash at the start and belong to a friendly side, not to you (scripts Lose (Bunkers'
            ' and Reactor Lost) Start 1-3, Lose (KIA) Start, Lose Final).',
            '📈 **The GLA attacks harder as the clock runs:** each of the four bases starts with $30,000 and a '
            'huge supply pile (100,000; bottom-right 2 x 50,000) and builds attack teams from the end of the '
            'intro. Each base starts at step 1, goes to step 2 and 3 during the countdown (top-left at minutes 4 '
            'and 8, top-right 3 and 6, bottom-left 5 and 10, bottom-right 6 and 10), to step 4 when your '
            'reinforcements come, and to step 5 (biggest teams) later: bottom-left 4.5 min, top-left 6.5 min, '
            'top-right 9.5 min, bottom-right 13.5 min after the countdown ends (scripts BG1-BG4 Attack Level 1-5 '
            'Set, Post Reinforcement Timers Start, BG1-BG4 Build Units On, BG1-BG4 Start Cash, Supply Pile '
            'Size(s)).',
            '🚁 **Hold out 12 minutes for help:** an on-screen 12-minute countdown starts after the intro (voice '
            'warnings at 10 minutes left on Easy/Normal and at 5 minutes left). At zero, Helixes fly in from the '
            'south edge (E8-F8) and drop 4 Battlemasters, 5 Tank Hunters and a dozer at your base on every '
            'difficulty, plus 2 Gattling Tanks and a second dozer on Easy/Normal; the Helixes themselves '
            '(Gattling or Propaganda upgrade) become yours too (scripts Reinforcement Timer Start, Send In the '
            'Reinforcements (H), Send In the Reinforcements (E N), Spawn Buzz Dusty Cooky n Riders (E), Spawn '
            'Buzz Dusty Cooky n Riders (N), Reinforcements Upgrade, Helix Transfers).',
            '🕵️ **Spy Posts give the Carpet Bomb (red outlines A4-B6, G5-H7, A7-B8):** when any of your units '
            'enters the area around a Chinese Spy Post (A5, H6, A8), a GLA squad (Rebels, Tunnel Defenders, '
            "sometimes a Terrorist) appears close by (A3, H7, A8) and attacks the post's five guards, who become "
            'yours. Kill the squad and the post most likely becomes yours as well; the Carpet Bomb button sits on'
            ' the Spy Post. Owning a post brings spy-hunter teams from the two northern bases (from step 2). The '
            'game reveals the posts 3 minutes in (scripts Spawn Spy Fighters 01-03, TS Spy Fighters 01-03, Spy '
            'Fighters 01-03 Destroyed, Set Skillset & limit Science level, C BG01 Anti-Spy B-E, C BG02 Anti-Spy '
            'B-E, Reveal Spyposts).',
            '🎚️ **Difficulty:** on Hard, 11 hidden Demo Traps stay in place (C2, C3, C7, D7, D8, E8, F1, F7, G8; '
            'Easy and Normal delete them after the intro), and you get no $12,000 cash from the script, no 3 '
            'extra helicopters and no 10-minute warning. Easy also gets an extra China Bunker at D5 (scripts '
            'Delete Demo Traps, Give player money, Send In the Reinforcements (H), Reinforce in 10m '
            '(MisCHI02xBrf07b), JDG_Easy_Give_Bunker).',
            '🤖 **The GLA\'s "answer what you build" rules count plain China things:** its anti-infantry (6+ '
            'infantry), anti-tank (4+ tanks) and anti-factory teams count only the original China units and '
            'buildings, so your Tank General infantry, tanks and factories most likely do not count (the bunker '
            'crews and spy-post guards are plain China and do). What does set teams off: having power (anti-power'
            ' teams, from step 2), the placed plain China Bunkers (anti-defense teams), and the four placed Nuke '
            'Cannons while 3 or more live (anti-artillery teams, from step 3) (scripts Armor List Create, '
            'Infantry List Create, Factory List Create, Artillery List Create, Defenses List Create, C BG01-BG04 '
            'Anti-...).',
            "🛡️ **No teams aimed at the reactor:** the GLA's capture-the-reactor and destroy-the-reactor teams "
            'are built only when YOU own a reactor or storage bunker, but those three belong to the separate '
            'friendly side, so these teams most likely never come. Careful anyway: the other teams still shoot '
            'them (last on their list), and one anti-power plan puts the reactor first (scripts C BG01-BG04 Obj '
            'Capture A-D, C BG01-BG04 Obj Destroy D-E, Objective Structures List Create, Power B Priority '
            'Create).',
            '🚜 **Lost dozers are most likely not replaced:** on Easy/Normal the script sends a new dozer by Helix'
            ' (from E8) when you lose a dozer, but it watches the plain China dozer, while the helicopters bring '
            'Tank General dozers (Tank_ChinaVehicleDozer), so keep yours safe (script Reinforce Dozer).',
        ],
        "areas": [Area('Spy 01 Reveal Area', 'Spy post: GLA ambush', 'alarm'),
                  Area('Spy 02 Reveal Area', 'Spy post: GLA ambush', 'alarm'),
                  Area('Spy 03 Reveal Area', 'Spy post: GLA ambush', 'alarm')],
    },
    "China10": {
        "lines": [
            '🎯 **Goal: topple all six GLA victory statues.** Five stand in the town at C6, E5, E7, F6 and G5, the'
            ' sixth up north at E1 next to the houses the Rebels hold (E1-F2). The sixth statue down starts the '
            'ending and wins; nothing else has to die. All six are shown on the map from the start and pinged on '
            'the radar every minute (scripts Victory Condition, STATUE-00 ... STATUE-05 Destroyed, Show '
            'Buildings, Ping-Statue-00 ... 05).',
            '⏳ **The opinion meter is your clock:** "International Opinion" starts at 40 and keeps falling by '
            'itself: 1 point every 7 s at 40-49, every 9 s in the 30s, every 12 s in the 20s, slower below that '
            '(every 60 s under 5). At 0 you lose. Only statues push it up: +15 each (+25 more on Easy, +7 more on'
            ' Normal), +10 extra for the north one, and on Easy +45 once the five town statues are down. A high '
            'meter drains faster (every 3 s at 70+). With no statue down it runs dry in roughly 13 minutes '
            '(scripts When INTRO_DONE is TRUE, Set Degradation Rate>40 ... <5, Score Degradation-7, STATUE-00 ...'
            ' 05 Destroyed, Lose Condition-IO<=0-01 ... 03).',
            '⚠️ **Keep your old Command Center at A7 alive:** the second lose check is "you own nothing from the '
            'China list", and that list holds only the plain China kinds (ChinaCommandCenter, ChinaBarracks, '
            'ChinaTankBattleMaster, ...), not your Tank General ones. Your only plain piece is the original '
            'Command Center at A7 (on Easy also the 5 free Battle Masters), so if it falls the mission most '
            'likely ends even with your army alive (scripts Lose Condition-All destroyed, Set China Dead '
            'Criteria, EASY-Extra Units).',
            '🫥 **Invisible Stinger Sites on the way in:** right at the start the GLA throws camo netting over 7 '
            'Stinger Sites at C6 (two), C7, D7, E6, F6 and G5, along the roads into town and next to the statues.'
            ' Take a Listening Outpost along (you start with two). On Easy only one at C6 and one at C7 are left '
            '(scripts Camouflage Stinger Sites, EASY-Remove Stinger Sites).',
            '🚨 **Alarm zones (red outlines):** whenever any of your units is in the north band (B1-H3, which '
            'holds the north statue at E1) or the west band (A2-C6), the GLA gathers a response team (up to 4 '
            'Scorpions; in the north also 3 Angry Mobs once your units there are worth $2000+) that attacks the '
            'zone, then drives back to its pool at E1-F2 and comes again next time. The first time that team is '
            'wiped out, a backup (2 Scorpions, a Marauder, 3 Technicals) takes its place (scripts '
            'Respond-Initial-Cond-01-A, Respond-Initial-Cond-02-A, Respond-Initial-Cond-01-B, '
            'SEQ-SUB-Deploy-TEAM-Task-A/B, ReturnToPool-TEAM-Task-A, Deploy-Emergency-Task-A/B).',
            '📈 **Each statue makes the GLA hit back harder:** a count goes up by one per statue (it starts at 0 '
            'on Hard, -1 on Normal, -3 on Easy). At 2 the third GLA side is ordered to build Squad-02 (2 Quad '
            'Cannons, a Scud Launcher, 2 Scorpions); at 3 Squad-03 (7 bikes) plus a Technical transport with '
            'Rebels and Terrorists from C1 down to your base (around B7); at 4 Squad-04 and the Assault-01 group '
            'parked at D2 drives at you; at 5 the big Squad-05 (4 Scorpions, 9 bikes, 2 Quad Cannons) and '
            'Assault-02 (also at D2) hunt you. So it starts with your 2nd statue on Hard, the 3rd on Normal, the '
            '5th on Easy. Squads drive the squad routes and hunt you 10 s after they spot you (scripts Controlled'
            ' >= 2 ... 5 Regions, EASY/NORM/HARD-Set COUNTER-Regions Controlled, Initial Spawn Transport-01, '
            'Launch TEAM-Assault-01, Launch TEAM-Assault-02, SUB-OnEnemySighted-Squad-02).',
            '⏱️ **Five-minute countdown:** once the five town statues (C6, E5, E7, F6, G5) are down, a message '
            'pops up and a 5-minute timer starts; when it ends, or earlier if the main GLA is down to 12 '
            'buildings, all three GLA sides send their unassigned units to hunt you. Topple the north statue (E1)'
            ' before the last town one and you win before this matters (scripts Destroyed 5 Statues, All Statues '
            'Destroyed, Last Ditch Effort).',
            '💰 **Difficulty:** you get $30,000 on Easy, $15,000 on Normal, $10,000 on Hard. Easy also gives 5 '
            'Battle Masters and 2 Hackers, removes the GLA demo-trap team, 5 of the 7 camo Stinger Sites and the '
            'GLA Workers, and stops the GLA rebuilding; Normal removes the demo-trap team too, so those traps '
            'stay only on Hard. The north houses (E1-F2) get 2 Rebels on Easy, 11 small Rebel/Tunnel Defender '
            'teams on Normal, 21 on Hard; the Assault groups at D2 are 2 bikes each on Easy, 5-6 vehicles on '
            'Normal, 8 on Hard. No Airfield or Nuclear Missile for you, the paradrop, artillery, napalm, carpet '
            'bomb and cash hack powers are hidden, and Cluster Mines come free (scripts EASY/NORM/HARD-Set Player'
            ' Money, EASY-Extra Units, EASY/NORM-Remove Demo Traps, EASY-Remove Stinger Sites, EASY-Remove '
            'Workers, EASY-Prevent Rebuilding, EASY/NORM/HARD-Spawn Garrison, EASY/NORM/HARD-Spawn '
            'TEAM-Assault-01/02, Set Abilities - ThePlayer).',
            '🤖 **Most likely never happens:** the Rebel Ambush (first after 4-5 min, on Hard after 1-2 min, then '
            'again every 20-27 min on Normal, every 4-6 min on Hard) is fired from a GLA Command Center named '
            'STRUCTURE-AIOpponent-CC, which is not on this map. Task Force C (attacks your base once you have 3 '
            'China buildings in A6-F8) and the Marauder "Dragon Hunters" (go after your Dragon Tanks) count only '
            'the plain China kinds, not your Tank ones, so they most likely never move (scripts Set RebelAmbush, '
            'HARD-Set RebelAmbush, EASY/NORM/HARD-LaunchAmbush-A, Respond-Initial-Cond-01-C, Hunt-DragonHunters).',
        ],
        "areas": [Area('AREA-Perimeter-A', 'North alarm: Scorpions', 'alarm'),
                  Area('AREA-Perimeter-B', 'West alarm: Scorpions', 'alarm')],
    },
    "China11": {
        "lines": [
            '🎯 **Goal: stop six GLA convoys, there is no base to kill.** The GLA only sends waves from the south '
            'and west edges (A6, A8, C8, E8). You win after wave 6, the last one: once the script has counted 8 '
            '(Easy), 15 (Normal) or 18 (Hard) wave 6 kills, the victory starts 10 seconds later and four allied '
            'China columns (Emperors, Nuke Cannons, Inferno Cannons) roll in for show. Most likely only kills in '
            "wave 6's last two groups count (see Unsure) (scripts Wave 6 Complete (e)/(n)/(h), Winning Condition "
            '1, END_Start_, END_Final_, Wave 6 Team Member Destroyed).',
            '⚠️ **One leaker loses the mission:** if even one GLA unit (tank, truck, bike or soldier) reaches an '
            'escape zone, C2-D3 (end of waves 1 and 6), F3-F5 (waves 2, 4, 5) or F6-F7 (wave 3), the mission is '
            'lost 11 seconds later. Losing everything you own also loses (scripts Losing Condition 1, 3, 4, '
            'Losing Condition 2, Lose Mission & Finale).',
            '⏱️ **The waves run on a fixed clock** that starts when the opening film ends and does not wait for '
            'you: wave 1 at 1:50 (11 groups until 5:20), wave 2 at 7:10 (5 groups until 8:50), wave 3 at 10:10, '
            'wave 4 at 15:00 (until 17:05), wave 5 at 18:40 (until 20:50), wave 6 at 23:40 (two columns at once, '
            '5 pairs until 25:45). Each wave comes once. 20-30 seconds before each a siren sounds; for waves 1-5 '
            'radar pings also trace its road, again every 20 seconds (scripts Timer Starts, Timer 2-6 Starts, '
            'Wave 1-6 Warning Begins, Wave 1-6 Start and their a-j follow-ups, Path 1-5 Warning 1, Restart '
            'Warning 1-5).',
            '🛣️ **Where they drive:** wave 1 starts at A6 and passes right by your base (A5, B4-B5) to C3-D3; '
            'waves 2 (from C8), 4 (from E8) and 5 (from A8) all squeeze through D5-E5 and E4 to F3; wave 3 runs '
            'A8, B7, C7, the oil depot E7, F6; wave 6 comes as two columns, A6, B7-B4, C4, D3 and C8, D6, D4, D2.'
            ' Wave 3 opens with 4 Quad Cannons that wait about 10 seconds at each of three spots in A7-A8 and B7 '
            'before driving on; its next group starts once they reach the third spot (scripts Wave 1 Team 1-11, '
            'Wave 2 Team 1-5, Wave 3 Team 1a/1b, Wave 4 Team 1-5, Wave 5 Team 1-5, Wave 6a/6b Team 1-5).',
            '🚀 **Scud Storm strike at 15:00:** as wave 4 starts, the script orders the four Scud Storms at H7-H8 '
            'to fire at D6, D7 and E7 (the town park and the oil depot). Keep your units out of there at that '
            'moment. 30 seconds later the storms are deleted, so there is nothing to hunt (scripts Scud Attack, '
            'Scud Attack C).',
            '💥 **The oil depot (E7-F7) blows up as a chain:** destroy an oil tank, the refinery or the tanker '
            'truck there and the rest explode within 1-7 seconds; the script then hits the "Fire Destruction '
            'Area" (E6-F7, script group "Fire Blocks Path 3") with 5000 damage, meant to burn whatever stands on '
            "wave 3's road to F6. It works once: time it on a wave 3 group and keep your own units out (scripts "
            'Blow up the Oil Factory, Blow up Oil Tank 1-6, Blow up Oil Tanker, Explosion 1-8, Fire Destruction).',
            '🚌 **A lone Scud Launcher waits at C8 from the start** (script name "Wave 2 Battle Bus"): at about '
            "7:35 wave 2's infantry group with Jarmen Kell is told to board it, and then the launcher itself "
            "drives wave 2's road to F3. If it gets there you lose, so kill it early. At 7:10 the game also warns"
            ' that Jarmen Kell rides in one of the waves (scripts Wave 2 Team 2, Wave 2 Team 2a, Wave 2 Start, '
            'Wave 2a Start).',
            '💰 **Difficulty:** you get $25,000 on Easy, $18,000 on Normal, $10,000 on Hard. Easy and Normal also '
            'get Cluster Mines and see the seven Tech Artillery Platforms (B4, B7, C7, D3, E5, E6, E8) from the '
            'start; capturing one reveals a wide circle around it on every level. Hard swaps several groups for '
            'fast Combat and Rocket Bikes, the likeliest leakers; Easy groups are smaller (scripts Beginning '
            'Money & Start Radar (e)/(n)/(h), JDG_Easy_Give_MineDrop, Reveal Artillery Positions, Artillery '
            'Reveal 1-7, Wave 1b Start (h), Wave 3a Start(h), Wave 5a Start(h)).',
            '🔧 **The tech limits mostly miss you:** the script takes the Nuke Silo button off your Tank Dozer, '
            'but its other limits (War Factory, Speaker Tower, Black Lotus, Propaganda Center upgrades) are set '
            'on the plain China Dozer, Barracks and Propaganda Center, not your Tank_ ones, so they most likely '
            'do not apply. Your Power Plant gets Uranium Shells and Nuclear Tanks buttons. The free starting '
            'upgrades (Neutron Shells, Chain Guns, Helix armor, infantry capture) use the plain China button '
            'names, so they may not take on your Tank General army: check before counting on capture (scripts '
            'Limit Tech, Upgrade Nuke Launcher to Neutron Shells, Upgrade infantry to have capture).',
        ],
        "areas": [Area('Path 1 Escape Area', 'LOSE: escape, waves 1+6', 'lose'),
                  Area('Path 2, 4 & 5 Escape Area', 'LOSE: escape, waves 2,4,5', 'lose'),
                  Area('Path 3 Escape Area', 'LOSE: escape, wave 3', 'lose')],
    },
    "China12": {
        "lines": [
            '🎯 **Goal: wipe out both bases.** You win only when the GLA base (south-west, inside A5-E8) and the '
            'US base (north-west, inside A1-C4) both count as dead; then the ending film plays and you win. GLA: '
            'no Arms Dealer, Barracks, Black Market, Command Center, Palace, Scud Storm or Supply Stash left. US:'
            ' no Airfield, Command Center (A3), Supply Drop Zone, Particle Cannon (A1), Power Plant, Strategy '
            'Center or Supply Center, and all three Barracks and three War Factories gone. Capturing a US '
            'building counts like destroying it (your Red Guard get the capture upgrade at the start), and each '
            'kind only has to be cleared once: one rebuilt later does not undo it (scripts CINE_ENDSetup, '
            'FLAG_GLA_Base_Destroyed, FLAG_US_Base_Destroyed, GLABase_*_LOST, USABase_*_LOST, '
            'Player_Captured_US_*, EXPO_GivePlayerRadar C).',
            '⚠️ **Lose check:** the mission is lost only when everything you own is destroyed; there is no hero '
            'or building you must keep alive (scripts LoseCondition, INIT_GLA_Base_Alive).',
            '🧱 **The decoy GLA base must die too, and Jarmen Kell guards it:** the GLA check also needs the fake '
            'Arms Dealer, Barracks, Black Market, Command Center and Supply Stash gone; they stand in the '
            'south-east, on your side of the map (around H8, area F6-H8). The fake Command Center is '
            'booby-trapped, and so is the Repair Bay at E3: expect a blast if you capture or enter them. On '
            'Normal/Hard, as soon as one of your units enters F6-H8 the map around G7 opens and 10 s later Jarmen'
            ' Kell starts hunting your vehicles with his crew-killing snipe (on Easy he is deleted). The hint '
            'shown then is about the 37 crewless US vehicles on the map (Paladins, Tomahawks, Microwave tanks, '
            'Avengers, Crusaders, Humvees) that your infantry can climb into (scripts GLABase_*_LOST, '
            'BoobyTrap_CommandCenter, BoobyTrap_RepairBay, INTRO_JarmenKell_TimerExpired, '
            'FakeBase_JarmenKell_Script, EASY_DeleteJarmenKell, HINT_CaptureNeutralVehicles_TimerExpired, '
            'Make_Sniped_US_Vehicles).',
            '⚡ **Particle Cannon (A1) on a clock:** 15 min (Easy) / 5 min (Normal) / 2 min (Hard) after you get '
            'control, a 3-minute countdown appears on screen and the US sees the whole map; the first shot comes '
            'at about 18 / 8 / 5 min, aimed where your stuff is worth the most, and it fires again every time it '
            'is ready until you kill it (scripts ENEMYUSA_TurnOff_PCannon_Timers, '
            'EXPO_ReturnControl_TimerExpired, INTRO_ParticleCannons_TimerExpired_EASY/_MED/_HARD, '
            'INTRO_ParticleCannon_FIRE).',
            '🚀 **What lets the GLA build again (Scud Storm):** at the start the GLA may not build. When any unit '
            'of yours steps onto the bridge zones at E7-E8 or C5-C6, it may build again 20 s later (Easy: 10 '
            'min); killing the US Particle Cannon or the last US Airfield allows it at once. The script group is '
            'named after its Scud Storm, which the script fires at your most valuable spot whenever it is ready. '
            'And once the GLA base is dead, the US drops a MOAB on your most valuable spot whenever one is ready,'
            ' checked again every 100-300 s (Normal/Hard) (scripts INIT_GLA_Base_Alive, '
            'PLAYER_HasCrossedBridge_EnableSCUD(_Easy), ENEMYGLA_ScudStorm_ENABLE_TimerExpired, '
            'ENEMYGLA_ScudStorm_FIRE, USABase_AirFields_LOST, USABase_ParticleCannons_LOST, Use MOAB).',
            '🌊 **Attack waves on a stop-go timer:** the US starts building attack teams 2 min after you get '
            'control, the GLA at 3 min (each side has 50 million cash, so they never run dry). Then one shared '
            "timer switches both sides' unit building on and off: Easy 3 min on, then 30 s on every 5½ min; "
            'Normal 1 min on / 3 min off / 1 min on / 5 min off; Hard 30 s on, then 2 min off / 2 min on / 2 min '
            'off / 1 min on, over and over. Each team walks a set road toward your base (G2-G3, H4) and then '
            'hunts you (scripts USA_StartBuilding_TimerExpired, GLA_StartBuildingVehilce01_TimerExpired, '
            'Stop_Building_* / Start_Building_*, GLA_*_Script, USA_*_Script, INIT_USA_Funds, INIT_GLA_Funds).',
            '🛡️ **Guards appear right after the intro:** GLA guard teams at B6, C6, D7 plus a tunnel guard team '
            '(Quad Cannons, Marauders, a Scud) at A6; US guard teams at B4, C2, A2; six Scud launchers in the US '
            "base (A2, B1, B2, B4, C1). The GLA's own Scuds and the US-base Scuds are set to Anthrax warheads. On"
            ' Normal/Hard the guard towers at C1, C2 and C3 are also filled with nine stealth GLA infantry each '
            '(with a Sniper or Jarmen Kell) (scripts GLABASE_Spawn_Guards, GLA_TunnelGuarders_Spawn, '
            'SPAWN_USBase_GuardTeams01/02, US_Spawn_Scuds, USBase_Scuds_Script, ENEMYGLA_ScudGuarders_Script, '
            'US_GuardTower0*_Team_Script).',
            '🤖 **Many punishments most likely never come:** the script\'s list of "your units" holds plain China '
            'ones (ChinaTankBattleMaster, ChinaTankOverlord, ChinaVehicleDozer, ...), not your Tank_ ones, and '
            'the nuke checks count the plain China Nuke Silo (ChinaNuclearMissileLauncher). So these most likely '
            'never fire: the US Leaflet + Spectre / A10 / MOAB strikes on units standing in the choke zones '
            '(Normal/Hard), both bases\' "base breached" rally, the US Hold the Line plan, the GLA nuke-hunter '
            'bikes, Sneak Attack, Rebel Ambush and the "approaching the base" voice hints (scripts '
            'PLAYER_Define_Trap_Units, Check_For_Player_ChokeZONE*, Attack_ChokeZone*_NOW, '
            'GLA_Base_Breached_True, US_Base_Breached_True, Strat_Goto_HoldTheLine_TimerExpired, '
            'GLA_NukeKiller_Team_ConditionTrue, Use Sneak Attack, Use_Rebel_Ambush, PLAYER_Approching_*).',
            '💰 **Difficulty and money:** on Easy you keep bonus forces (four Emperor tanks, two ECM tanks, two '
            'Helix, three supply trucks, a Propaganda Center, an Airfield with four MiGs at G1 and an oil derrick'
            ' at H1), your cash is set to 30,000 and the 23 hidden demo traps are removed. Normal deletes the '
            'bonus and sets 15,000; Hard deletes it and gives no top-up beyond 3,600 at the start (scripts '
            'Remove_Easy_Bonus_Units, Easy_Cash, Med_Cash, Remove_DemoTraps_EASY, EXPO_GivePlayerRadar C).',
        ],
        "areas": [Area('FakeBase_JarmenKell_Area', 'Jarmen Kell + decoys', 'alarm'),
                  Area('ChokeZone_07', 'Bridge: GLA rebuilds', 'alarm'),
                  Area('ChokeZone_02', 'Bridge: GLA rebuilds', 'alarm')],
    },
}

# Generals Challenge (keyed by map folder): from the 2026-11-18 script read (docs/challenge-maps-analysis.md), the
# Private Tweaks add-on's own changes (docs/private-tweaks-install.md), the user's own report on Thrax, and checks of
# the maps on 2026-12-04 (build lists, named objects, trigger areas).
_TWEAKS = ("🕊️ **With your Private Tweaks add-on:** you start with $50,000, the enemy with $30,000 and no refills, and "
           "nobody fights for the first 20 minutes (he builds his base, no army). His attack clocks start at 20:00, "
           "so add 20 minutes to the times below; superweapons first strike about 48-52 minutes in, each with a "
           "30-second warning and a red ring (Private Tweaks).")
_SCRIPT = "script read 2026-11-18"
NOTES.update({
    "GC_ChemGeneral": {"lines": [
        _TWEAKS,
        f"⏱️ **First attack (script times):** about 1 minute in on Hard, 3 on Normal, 12 on Easy; Hard sends "
        f"Scourges from the first wave ({_SCRIPT}).",
        "🧭 **Where from:** north first, then north-west, then east (your own report). North brings the worst, the "
        "Hand of Nurgle, a missile launcher that outranges most defenses (shoot its missiles down or hunt it); the "
        "north-west Kirov comes only if you own a superweapon; east is the easy army (Defense Checklist).",
        "☣️ **His superweapons are built later, not standing at the start:** a Toxin Scud Storm at E2 and a Karl "
        "Gerät at G1 wait in his build list (map build list).",
        "📖 More: [[Dr. Thrax - what sets off his attacks]]. Your Defense Checklist (Objectives window) runs on this "
        "map.",
    ], "areas": []},
    "GC_NukeGeneral": {"lines": [
        _TWEAKS,
        f"☢️ **Six neutron missile silos:** E2, B2, C2, G3 (two) and G1. By the script the first fires about 6 "
        f"minutes in at the north side of your base, then every ~6 minutes; the others come online every ~3 minutes "
        f"after that, aimed at the west choke, the east choke, the mountain and the south village. A captured silo "
        f"is blown up by the script ({_SCRIPT}; silo spots from the map).",
        f"⏱️ **Attacks (script times):** infantry at 2 minutes, tanks and strong infantry at 3; Normal and Hard add "
        f"air, Overlords and Nuke Launchers at 7; Hard adds Gattlings and a Nuke Launcher siege at 10. Have anti-tank "
        f"ready by 3 and anti-air by 7 ({_SCRIPT}).",
        f"🎯 **Siege teams outrange most defenses** (a Nuke Launcher with heavy artillery or a Nuke Cannon): hunt "
        f"them before they set up ({_SCRIPT}).",
    ], "areas": []},
    "GC_DemolitionGeneral": {"lines": [
        _TWEAKS,
        f"🌊 **Waves come one at a time:** wave 2 starts only after wave 1 is dead, and so on up to wave 7, so you "
        f"set the pace: do not wipe a wave until you are ready for the next. Hard adds extra attacks on a clock of "
        f"their own ({_SCRIPT}).",
        f"👥 **Two GLA bases and a mostly infantry army:** up to 96-132 Tunnel Defenders, lots of Rebels, Quad "
        f"Cannons and Scorpions. Bring anti-infantry and splash damage ({_SCRIPT}).",
        f"💣 **Traps everywhere** (see Hidden Traps). Normal and Hard raise his demo-trap para-bombing and "
        f"terrorist ambushes; mortar strikes come every 4-5 minutes ({_SCRIPT}).",
        "☢️ **Superweapons are built later:** a Scud Storm at G7 and a Karl Gerät at H6 (map build list). His "
        "dirty nuke can never fire, nothing on the map carries it (Private Tweaks). With the add-on his production "
        "stays off past 20:00 until his own clock turns it on (Private Tweaks).",
    ], "areas": []},
    "GC_TankGeneral": {"lines": [
        _TWEAKS,
        f"🛢️ **His money is not endless** (no refill script, a one-time top-up when he runs low; $30,000 with the "
        f"add-on): killing his supply line starves him ({_SCRIPT}).",
        f"🚜 **Hard is a tank flood:** he may build 27 / 77 / 127 attack teams (Easy / Normal / Hard); on Hard that "
        f"is about 69 Battle Masters, 63 Gattlings and 39 MiGs in total. Mass anti-tank ({_SCRIPT}).",
        "☢️ **Nuke silo at H2 from the start:** it starts charging when you own a superweapon or park $15,000 of "
        "units near his base; with the add-on not before 20:00 (Private Tweaks).",
        f"⚡ Normal and Hard give him EMP Pulse and stronger artillery and repair, plus neutron shells, chain guns "
        f"and nationalism ({_SCRIPT}). His cluster mines and carpet bomb can never fire (Private Tweaks).",
    ], "areas": []},
    "GC_Stealth": {"lines": [
        _TWEAKS,
        "🏠 **Normal and Hard: your own base calls his first waves.** The first comes as soon as your inner base "
        "(red outline around your start) holds $5,000 of stuff, the second when it holds 2 power plants; otherwise "
        "each still comes later on his escalation clock (scripts _FIRST_WAVE_N, _SECOND_WAVE_N).",
        f"☣️ **Superweapons (script times):** Anthrax bomb at 25 / 10 / 8 minutes and the Scud Storm at A3 at 30 / "
        f"12 / 10 minutes (Easy / Normal / Hard). Kill the Scud Storm early ({_SCRIPT}).",
        f"🚗 **Hard:** Hijackers come when you have 4 or more heavy tanks in the main fight area, so keep tanks "
        f"escorted by infantry; lots of Leech tanks; extra late waves ({_SCRIPT}).",
        f"🥷 **Two GLA bases, sneaky powers:** GPS scrambler, sneak attacks, barrel bombing every ~6-7 minutes and "
        f"skydivers every ~5 minutes on every difficulty ({_SCRIPT}).",
    ], "areas": [Area("PlayerBase-InnerPerimeter", "Your inner base: $5k = waves", "alarm")]},
    "GC_LaserGeneral": {"lines": [
        _TWEAKS,
        f"🔆 **Three particle cannons** at D4, D3 and E4 (PCannon_1-3). By the script Easy's first fires at 60 "
        f"minutes, Normal and Hard about 12, then every ~12; a destroyed one stops for good. Targets in order: your "
        f"superweapon, places with $1,000+ of your stuff, your tanks (if 2 or more), defenses, airfield, factories, "
        f"command center ({_SCRIPT}).",
        f"🛡️ **His units shoot down your missiles** (laser point defense from the start): prefer guns and artillery "
        f"({_SCRIPT}).",
        f"✈️ **Only 3 attack teams, the same on every difficulty:** 2 air teams (Auroras, Raptors, drones) and a Big "
        f"Laser Tank team that comes only when YOU build a superweapon. They rebuild 20 s after dying (5 minutes on "
        f"Easy), and if his power goes out every team hunts you ({_SCRIPT}).",
        "🗼 **Turrets everywhere:** his 10 turret sides hold most of his defenses and keep the truce too. With the "
        "add-on his Rail Artillery has to come within about 350 to hit your buildings (Private Tweaks).",
    ], "areas": []},
    "GC_SuperWeaponsGeneral": {"lines": [
        _TWEAKS,
        f"⚡ **Her powers are the danger and grow with difficulty** (script times, Easy / Normal / Hard): A-10 "
        f"strike none / 2 / 7.5 minutes, Daisy Cutter 30 / 15 / 7.5, Spectre none / 10 / 13.7, particle cannon 12 "
        f"on all. On Normal an air strike comes almost at once: spread your first buildings ({_SCRIPT}). Her MOAB "
        f"and cruise missile can never fire (Private Tweaks).",
        "🔆 **Particle cannons** at G8, H3 and F1 (map).",
        f"🪖 **Her army is about the same on every difficulty:** CIA officers, Crusaders, Comanches, Marines; on Easy "
        f"the Comanche team comes only after you build a Tech Center ({_SCRIPT}).",
    ], "areas": []},
    "GC_AirGeneral": {"lines": [
        _TWEAKS,
        f"📶 **He reacts to you:** his alert level starts at 5, drops to 4 when you destroy his teams and to 1 when "
        f"units of yours worth $1,600+ get inside his inner base (on Easy it resets when you leave). Build up "
        f"quietly, then hit hard and fast; poking him slowly only raises his guard ({_SCRIPT}).",
        f"💵 **His 5 Supply Drop Zones are his income** (E1, F2, E3, G3, H3): each pays him every 25 s ($500 with "
        f"the add-on). Destroy them to cut his money ({_SCRIPT}; spots from the map).",
        f"🛩️ **Normal and Hard:** huge Ranger and Missile Defender pools (about 130 / 90), Comanches and gattling "
        f"drones. Hard: extra cash as his alert drops, and stealth fighters if you own aircraft ({_SCRIPT}).",
        "🔆 **Hard:** he builds a Particle Cannon with his Sky Crane around minute 30 (Private Tweaks).",
    ], "areas": []},
    "GC_ChinaBoss": {"lines": [
        _TWEAKS,
        f"⏩ **Hard escalates 3 times as fast:** his attack clock ticks every 60 / 40 / 20 seconds (Easy / Normal / "
        f"Hard) ({_SCRIPT}).",
        f"🏯 **Two superweapons at C1** (Chaos calls them Temple of Gaia), plus temple strikes every 6-7 minutes, "
        f"Phoenix bombers, artillery and napalm on every difficulty ({_SCRIPT}; spots from the map).",
        f"🧨 **Normal and Hard:** Hammer Cannon, Grinder mines, elite artillery, Ravager armor and Stingray "
        f"missiles; Hard adds napalm level 3 and the MOAB. His ledge artillery (Grinder, Hammer and Buritano "
        f"cannons) sets up at B7, right next to your start ({_SCRIPT}; waypoint Ledge Artillery Setup Point).",
        f"🚜 **Own 8 tanks and a Battle Master counter-team comes** ({_SCRIPT}). On Hard his production used to "
        f"switch off for good once you own a Strategy Center, Propaganda Center or Palace; the add-on pauses that "
        f"switch until 20:00 (Private Tweaks).",
    ], "areas": []},
})


def for_mission(short_name):
    """{"lines": [...], "areas": [Area]} of a mission, empty lists when there are no notes."""
    got = NOTES.get(short_name, {})
    return {"lines": list(got.get("lines", [])), "areas": list(got.get("areas", []))}
