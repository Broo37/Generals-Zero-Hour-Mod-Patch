# Shockwave Chaos v49: Generals Challenge, Easy vs Normal vs Hard

Source: the map scripts inside `!Shw_Challenge.gib`, decoded with our map reader on 2026-11-18.

How to read this:
- **Army pool** adds up the maximum size of every attack team the AI is allowed to build on that difficulty. It measures how much the AI *can* send, not what is on the field at once.
- **"Infinite money"** means a repeating script that refills the AI whenever it has more than a certain amount.

## Summary

| Map (general) | Your cash E / N / H | AI money | Infinite? | Biggest difficulty change |
|---|---|---|---|---|
| Thrax (Toxin) | 16k / 13k / 10k | 500k | yes (+50k/s) | first attack at 12 min / ~3 min / ~1 min; Scourges from wave 1 on Hard |
| Tao (Nuke) | 16k / 13k / 10k | 150k | yes (+5k every 5 s while over 3k) | N/H add air + Nuke Launchers at 7 min; Hard adds Gattling/siege at 10 min |
| Juhziz (Demo), 2 AIs | 18k / 16k / 13k | 200k / 350k / 500k, +300k each | yes (+10k/s, both AIs) | N/H get more demo-trap and ambush levels, plus a dirty nuke at ~6 min |
| Kwai (Tank) | 20k / 18k / 15k | 500k (+25k once when low) | no | army pool 27 / 77 / 127 teams: Hard is a tank flood |
| Kassad (Stealth), 2 AIs | 16k / 13k / 10k | 170k each | no | Anthrax bomb 25 / 10 / 8 min; Scud Storm 30 / 12 / 10 min |
| Townes (Laser) | 16k / 13k / 10k | refills +10k while over 10k | yes (turrets too) | particle cannons fire at 60 min on Easy, 12 min on N/H |
| Alexander (Superweapon) | 16k / 13k / 10k | 125k once | no | power timers: Easy Daisy Cutter 30 min; N/H A-10, Spectre, MOAB, Cruise Missile |
| Leang (boss) | 16k / 13k / 10k | 100k / 200k / 300k | no | attack clock ticks every 60 s / 40 s / 20 s, so Hard escalates 3x faster |
| Granger (Air) | 20k / 16k / 13k | 20k + 5k every 25 s per Supply Drop Zone | per drop zone | Hard gets bonus cash as his alert level rises, plus stealth fighters if you build aircraft |

## Per map

### Dr. Thrax (Toxin), `GC_ChemGeneral`
See the earlier full analysis. Our private add-on changes this map.

### General Tao (Nuke), `GC_NukeGeneral`
- **AI money:** $150,000 at start, then +$5,000 every 5 s while he has over $3,000. Effectively infinite.
- **Free stuff (all difficulties):** artillery barrage levels, neutron missile, and a long upgrade list (fusion reactors, uranium shells, neutron bombs, chain guns, chemical suits, aircraft armor).
- **Attacks:**
  - All difficulties: infantry at 2 min, tanks and strong infantry at 3 min.
  - Normal/Hard: air, strong tanks (Overlords) and Nuke Launchers at **7 min**.
  - Hard: Gattling tanks, mixed infantry/tank, mixed tank/air and Nuke Launcher siege at **10 min**.
- **Army pool:** 7 / 13 / 21 teams. Hard adds about 10 Gattlings and 7 Nuke Launchers.
- **Tips:**
  - Have anti-tank ready by 3 min.
  - Have anti-air ready by 7 min on Normal/Hard.
  - Nuke Launchers are long-range siege units, so hunt them before they set up.

### Dr. Juhziz (Demolition), `GC_DemolitionGeneral`
- **Two AI players.** Both refill +$10,000 every second while above $10,000, so their money is infinite.
- **Starting money:** Easy $200k, Normal $350k, Hard $500k, plus $300k each.
- **Your cash** is higher than usual: 18k / 16k / 13k.
- **Waves come one at a time.** Wave 2 only starts after wave 1 is dead, wave 3 after wave 2, and so on up to wave 7. **You control the pace:** don't wipe a wave until you're ready for the next one.
- **Hard** adds extra escalation attacks on a separate clock.
- **Army:** very infantry-heavy, with up to 96–132 Tunnel Defenders, lots of Rebels, Quad Cannons and Scorpions.
- **Normal/Hard:** higher demo-trap para-bombing and terrorist ambush levels, and a **dirty nuke timer at ~6 min**.
- **All difficulties:** Scud Storm delayed to ~13 min; mortar strikes every 4–5 min.
- **Tip:** bring strong anti-infantry and splash damage.

### General Kwai (Tank), `GC_TankGeneral`
- **Your cash** is the most generous here: 20k / 18k / 15k.
- **AI money:** $500k, plus a one-time $25k when he runs low. **No infinite money.**
- **Army pool explodes with difficulty:** 27 / 77 / 127 teams. Hard can field about 99 ATGM Hoppers, 69 Battlemasters, 63 Gattlings and 39 MiGs in total.
- **Sciences:** artillery barrage and emergency repair at level 1 / 2 / 3 per difficulty. Normal/Hard add Warmaster and **EMP Pulse**.
- **Normal/Hard upgrades:** neutron shells, chain guns, subliminal messaging, nationalism, aircraft armor.
- **Tips:**
  - Massed anti-tank.
  - Since his money isn't infinite, killing his supply line actually starves him on this map.

### Prince Kassad (Stealth), `GC_Stealth`
- **Two AI players**, each with $50k + $120k. No infinite money.
- **Superweapon timers:**
  - Anthrax bomb: Easy 25 min, Normal 10 min, Hard 8 min.
  - Scud Storm: Easy 30 min, Normal 12 min, Hard 10 min.
- **Normal/Hard base attacks are triggered by your base:**
  - when you own **2 or more power plants inside your inner base**, or
  - when your inner base is worth **$5,000 or more**.
- **Hard:**
  - Extra waves late on the attack clock.
  - **Hijackers** come if you have **4 or more heavy tanks** in the main combat area.
  - Lots of Leech tanks.
- **All difficulties:** GPS scrambler, sneak attack, barrel bombing every ~6–7 min, skydivers every ~5 min.
- **Tips:**
  - Keep tanks escorted by infantry on Hard so hijackers can't grab them.
  - Kill the Scud Storm before 10 min.

### General Townes (Laser), `GC_LaserGeneral`
- **Infinite money:** the general and his turret sub-players all refill +$10k while above their threshold.
- **Only 3 attack teams, the same on every difficulty:** 2 air teams (Auroras/Raptors/drones) and a Big Laser Tank team.
  - **The Big Laser Tank team only comes when YOU build a superweapon.**
- **3 particle cannons:**
  - Easy: the first one fires at 60 min.
  - Normal/Hard: about **12 min**.
- **Free from the start:** laser point defense (his units **shoot down your missiles**), focusing crystals, battle drones, Humvee laser pods.
- **Powers:** random paradrop, fuel-air bomb, leaflets and Spectre every 4–7 min after ~10–15 min.
- **Tips:**
  - Kill the particle cannons before 12 min on Normal/Hard.
  - Don't build a superweapon.
  - Prefer guns and artillery over missiles.

#### Townes details (for defensive play)

- **Particle cannon target order:** checked every time a cannon is ready, first match wins:
  1. your superweapon
  2. predefined map zones where you have $1,000+ of stuff
  3. your **tanks, if you own 2 or more**
  4. your base defenses
  5. airfield
  6. factories
  7. command center
- **Easy:** after the first shot, each cannon waits 60 min. **Normal/Hard:** each cannon fires every ~12 min.
- **A destroyed cannon** (`PCannon_1/2/3`) stops firing for good.
- **His attack teams rebuild** 20 s after dying on Normal/Hard, and 5 min after on Easy.
- **If his power goes out,** all his attack teams hunt you.

### Tao details (for defensive play)

- **Six neutron missile silos, the same on every difficulty.** The schedule starts right after the intro:
  - **Silo 1** fires at ~6 min at the **north side of your base**, then every ~6 min.
  - **Silos 2–6** come online every ~3 min after that, aimed at the west choke, east choke, the mountain and the south village.
- **Captured silos** are blown up by the script, so capturing one also removes it.
- **Siege teams** (Nuke Launcher + heavy artillery or Nuke Cannon) start at 7 min on Normal/Hard and at 10 min on Hard. They outrange most defenses.

### General Alexander (Superweapons), `GC_SuperWeaponsGeneral`
- **AI money:** $125k once. No infinite money.
- **Army pool:** about the same on every difficulty (37 / 41 / 41): CIA officers, Crusaders, Comanches, Marines.
- **The difference is her powers:**

| Power | Easy | Normal | Hard |
|---|---|---|---|
| A-10 strike | none | **2 min** | 7.5 min |
| Daisy Cutter | 30 min | 15 min | 7.5 min |
| MOAB | none | 15 min | 9.3 min |
| Spectre | none | 10 min | 13.7 min |
| Cruise missile | none | yes | 14 min |
| Particle cannon (first encounter) | 12 min | 12 min | 12 min |

- **Easy only:** the Comanche team comes only after you build a Tech Center.
- **Tip:** on Normal, expect an air strike almost immediately (2 min), so spread out your first buildings.

### General Leang (boss), `GC_ChinaBoss`
- **AI money:** $100k / $200k / $300k. No infinite money.
- **Attack clock:** +1 every **60 s on Easy, 40 s on Normal, 20 s on Hard**. Hard escalates three times as fast.
- **All difficulties:** Earthshaker superweapon, temple strikes every 6–7 min, Phoenix bombers, artillery, napalm.
- **Normal/Hard:** Hammer Cannon, Grinder mines, elite artillery training, Ravager armor, autoloaders, Stingray missiles.
- **Hard:** napalm level 3 and MOAB.
- **Normal/Hard ledge artillery** (Grinder, Hammer and Buritano cannons) keeps rebuilding **while the ledge player still owns a Propaganda Center**. Destroy that Propaganda Center to stop it.
- **MBT counter-team** comes once you have **8 or more tanks**.

### General Granger (Air), `GC_AirGeneral`
- **He reacts to you.** His alert level starts at 5.
  - It drops to 4 after you destroy his teams.
  - It drops to **1 when your units worth $1,600 or more get inside his inner base**.
  - It resets on Easy when you leave.
- **Hard:** he gets +$5k / +$10k / +$10k as his alert level drops, and builds **stealth fighters if you own aircraft**.
- **Income:** $5,000 every 25 s per **Supply Drop Zone**, plus a $20k start. **Destroying his Supply Drop Zones cuts his money.**
- **Army:** huge Ranger and Missile Defender pools on Normal/Hard (about 130 / 90), plus Comanches and gattling drones. Particle uplink cannon.
- **Tips:**
  - Build up quietly, then hit hard and fast.
  - Poking him slowly just raises his alert level.
