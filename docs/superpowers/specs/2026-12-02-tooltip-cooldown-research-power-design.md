# Cameo Names: cooldown, research time and power in tooltips (short design)

## Intent

The user asked (2026-12-02) for new Cameo Names ideas. By itself the game's tooltip adds only the name, the cost
and "Requires: ..." (ControlBarPopupDescription.cpp `populateBuildTooltipLayout`). So numbers that are in Chaos's files
never reach the player: how long a power takes to come back, how long an upgrade takes, and what a building or unit
does to the power bar. The same power can differ by general (Napalm Strike 3:00 or 4:00, Artillery Barrage 5:00 or
10:00), which nobody can know without reading the INI files. User: "nice idea bro, go 1,2,3 bro, also please make
recheck if there is button that overlook bro".

## Approaches

- Ideas offered: **1** cooldown on power buttons, **2** power on buildings, **3** research time on upgrades, **4** seats
  on transports and garrisons. The user picked 1, 2 and 3. 4 is left for later: Chaos also uses the seat count for
  slots that aren't seats, like the Avenger's turret.
- Promotion screen (user: "Yes, where all agree"). Its text comes from the science, not the button, and one science
  text is shared by every general who has that power.
  - **A. Picked (my call):** edit the science's text in the Generals.str copy Cameo Names already carries.
  - **B.** Ship a copy of Chaos's Science.ini with one label per science. No gain, because the sciences themselves are
    shared by generals, and it adds one more Chaos file to override.
- Weapon buttons (212 switch-mode and fire buttons, found by the recheck): next round, with its own design (user).

## The lines (user's picks)

```
 Napalm Strike                    Bunker Busters           $1500
 (Chaos's text)                   (Chaos's text)
 Cooldown 3:00                    Research 40s

 Particle Cannon                  Chrono Soldier
 (Chaos's text)                   (Chaos's text)
 HP 7000 · Power -10 · Build 60s  HP 360 · Speed 25 · Power -2 · Build 30s
                                  Ground: Range 85 · Dmg 7 [70/s]
```

- **Cooldown** (the user's word, over "Recharge"): `SpecialPower` `ReloadTime`. It goes on every power button
  (`SPECIAL_POWER`, `..._FROM_SHORTCUT`, `SPECIAL_POWER_CONSTRUCT`, `..._CONSTRUCT_FROM_SHORTCUT`) whose power waits
  longer than 0 and that has a tooltip text: 407 buttons (409 as built, see below). Under a minute it shows seconds (`Cooldown 30s`,
  `Cooldown 7.5s`); from a minute up it shows m:ss (`Cooldown 1:00`, `Cooldown 5:10`, `Cooldown 10:00`).
- **Research:** `Upgrade` `BuildTime`, in seconds like `Build` (`Research 40s`, `Research 120s`, my call). It goes on
  every upgrade button (`PLAYER_UPGRADE`, `OBJECT_UPGRADE`) with a time above 0 and a tooltip text: 143 buttons. The
  52 menu switches (taunt menus etc.) have no time and get nothing.
- **Power** (the user's pick: top line): `EnergyProduction`, signed (`Power -10` uses power, `Power +5` makes it),
  between Speed and Build: `HP · Speed · Power · Build`. It shows for every build object with a value other than 0
  (122), units included, because the game counts units in the power bar too (Player.cpp `becomingTeamMember` →
  `Energy::objectEnteringInfluence`). Build stubs keep it only where every variation agrees, like the other fields.
  Found while planning: Chaos's own text already gives the power number on 105 of the 124 build tooltips with power
  ("Power Required: 4"), all correct except one (Laser general's Celebrus says 5; it uses 4). The 18 that make power
  (power plants, command trucks, windmill, Trump Tower) give no number. User, asked: show Power **everywhere**, so the
  numbers block always reads the same, even where it repeats Chaos's line.
- The time line goes last, indented like the text's last line, the same way as the numbers lines (`tip_text`). Each
  button gets its own `CCN_TIP:<button>` text and its `DescriptLabel` points at it, the same as build buttons today.

## Promotion screen

- For a `PURCHASE_SCIENCE` button the engine shows the science's `Description` text, not the button's. A power button
  always shows its own `DescriptLabel` text (`fireScienceButton`).
- A science's power is a power on a used button with `RequiredScience` = that science. Levels 2 and 3 have no power of
  their own; they take level 1's through `PrerequisiteSciences` (rank sciences skipped).
- A science's text gets `Cooldown m:ss` added in the Generals.str copy only when every science that uses that text
  leads to one cooldown. Of the 166 sciences shown, 113 get it. 5 differ by general and stay as they are (Carpet Bomb
  3:00 / 4:00, Leaflet Drop 3:30 / 5:10). 48 grant no power (unit unlocks, passive bonuses) and also stay as they are.
- 3 of those texts are also a button's `DescriptLabel` (Plague Fist, Sandworm, Super Spectre Gunship). The `CCN_TIP`
  texts are built from the text before the science edit, so no tooltip shows Cooldown twice. A button that is not
  repointed but shares an edited text must name the same power, or the edit is skipped (to check when built).

## Recheck of every shown button (2026-12-02)

| Buttons | Shown | After this round |
|---|---|---|
| Build | 746 | 744 had numbers already. Summon the Balrog has no tooltip text from Chaos, so it gets a tooltip with only its numbers (my call). 1 is hidden by Chaos. |
| Power | 434 | 407 Cooldown. 23 abilities with ReloadTime 0. GPS Scrambler ×2 names three powers (the final review found the engine reads the first, so they get Cooldown too: 409). 2 hidden. |
| Upgrade | 195 | 143 Research, 52 menu switches. |
| Promotion | 171 | 113 sciences with Cooldown. |
| Weapon switch / fire | 212 | Next round. |
| Sell, Stop, Guard, Evacuate, Overcharge... | ~20 | Nothing to show. Overcharge's own text already says how much power. |

## Non-goals

Weapon buttons (next round); seats; power bonuses from upgrades or Overcharge (`EnergyBonus`); slower building on
low power; a unit's weapon reload (that is in `Dmg [n/s]` already); any change to Chaos's own text.

## Expected (to check when built)

Napalm Strike `Cooldown 3:00` (Spec general's `Cooldown 4:00`); Spy Satellite `Cooldown 1:00`; Booby Trap
`Cooldown 7.5s`; Bunker Busters `Research 40s`; Cobalt Nuke `Research 120s`; Particle Cannon
`HP 7000 · Power -10 · Build 60s`; Command Truck `HP 900 · Speed 30 · Power +5 · Build 20s`; Chrono Soldier
`HP 360 · Speed 25 · Power -2 · Build 30s`; promotion screen A10 Strike levels 1-3 `Cooldown 4:00`, Carpet Bomb
unchanged. Tests for every rule above; install doc check 34.

## As built (2026-12-02)

- 1297 `CCN_TIP` texts: 745 build (744 + Summon the Balrog, numbers only, its `DescriptLabel` line added at the end
  of Chaos's file), 409 power, 143 upgrade. 124 build tooltips gained `Power`. 55 promotion texts gained `Cooldown`,
  used by 112 of the 166 shown sciences; none had to be held back for a shared button label.
- Final review (2026-12-02): Chaos's two GPS Scrambler buttons name three powers
  (`SuperweaponGPSScrambler SuperweaponGPSScramblerV2 SuperweaponGPSScramblerV3`) and the engine reads only the first
  (`INI::parseSpecialPowerTemplate`). The tool now does the same: both buttons show `Cooldown 4:00`, and the GPS
  Scrambler promotion text, which had wrongly got 3:00 from the Stealth general's science, is left out (4:00 / 3:00),
  so 112 sciences, not the recheck's 113.
- Found while building: Chaos's own power texts already give the time on 188 of the 464 tooltips with a Cooldown;
  179 agree, 9 are out of date and the line shows the real `ReloadTime` (B52 Cruise Missile 4:00 vs text 3:00, Black
  Market Nuke 6:00 vs 5:00, Tech Lab Ambush 3:00 vs 4:00, early Leaflet Drop 5:10 vs 3:30, Nuke general's Artillery
  Barrage 10:00 vs 5:00; button and shortcut each).
- Longest added line stays under 58 characters (test `test_no_tip_line_too_long`). 427 tests.
- Three looks rebuilt, 71,573,897 bytes each; not installed.
