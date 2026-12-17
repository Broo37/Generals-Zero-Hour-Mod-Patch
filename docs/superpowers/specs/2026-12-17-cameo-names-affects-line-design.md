# Cameo Names: upgrade "Affects" line (design, 2026-12-17)

## Intent

An upgrade's tooltip says what it does in Chaos's words ("Chain Guns: Gattling weapons fire faster"), but not
which of your units get it. The user has to know Chaos's roster by heart. The Affects line names them, so the user
can judge an upgrade before paying for it.

The user picked three ideas on 2026-12-16: the low-power badge (done, installed and pushed 2026-12-17), this
Affects line, and power level numbers. After the push the user said "push bro and continue". From the preview
questions they picked **B: names, or counts when long**, and an **icon for "Affects" in the Tactical look**.

## What the user sees

- An upgrade button's tooltip gets one more line, under "Research 30 s" (or on its own when there is no
  research time): `Affects: Oil Derrick, Supply Center`.
- When all the names fit on one tooltip line (58 characters, `TIP_LINE_MAX`), they are listed A to Z. Otherwise
  the line counts them by kind, in the order vehicles, aircraft, soldiers, buildings:
  `Affects: 6 vehicles, 1 aircraft, 1 soldier, 3 buildings`. Singular for 1; "aircraft" stays the same.
- In the Tactical look the line starts with a new icon (fa-bullseye) before the word, like Research and Seats.
- No line on upgrades where nothing is found (Chaos: Battle Drone Laser Point Defense; Contra: Inflammable
  Acids and the four "Select ... Robots / ... Technology Path" choices, which only switch menus).
- In all 3 looks, for Chaos and Contra.

## Which upgrades

Only upgrades bought once for the whole side: button `Command = PLAYER_UPGRADE`, Upgrade `Type = PLAYER` (the
engine's default). Per-unit upgrades (`OBJECT_UPGRADE`, e.g. a Battle Drone on one Humvee) only change the unit
that buys them, so they get no line. Survey 2026-12-17: Chaos 111 buttons, Contra 89.

## Which units (the rule)

For each general (unit_lookup.generals) whose command sets show the button: the objects that general can have
(unit_lookup.starts + buildable; a build stub together with its BuildVariations) that

1. have a module with `TriggeredBy` naming the upgrade, the object's own lines or its parent's, except
   `SubObjectsUpgrade` and `ModelConditionUpgrade` (looks only) and `CommandSetUpgrade` (menu swaps: e.g. the
   Barracks losing its Capture Building button); or, when no object of any general qualifies that way,
2. name the upgrade in an `UpgradeCameo1`-`5` line, Chaos's own icons on the unit panel. This catches upgrades the
   engine applies itself or through projectiles: Nationalism, Fanaticism (Patriotism), Supply Lines, Bunker
   Busters, Toxin Shells, Cobalt Bomb.

Names are the objects' shown names (`_object_name`), once each. A button that several generals share has one
tooltip, so its list joins all of them (Advanced Training: 72 units over the USA generals). Survey: Chaos 95
upgrades by rule 1, 15 by rule 2, 1 none, 54 fit as names; Contra 66 / 18 / 5, 53 fit.

## Approaches considered (long lists)

- A: names A to Z as far as one line goes, then "+N more". Rejected: A-to-Z picks random-looking first names
  ("Airpad, Anti-Tank Redoubt, Arms Dealer +67 more" for Flex Tape!).
- B (picked): names when they all fit, else counts by kind. Always shows the whole reach.
- C: two lines of names, then "+N more". Taller and still cut on the big ones.

## Build notes (Claude's calls)

- A new module `tools/affects.py` (it needs `tools/unit_lookup.py`, which imports `tools/cameo_names.py`):
  `upgrade_reach(chaos)` → {button lower-case: {name: kind word}}, computed once per build; `affects_line(names)`
  → the text or "". `tooltip_texts` imports it inside the function and appends the line after `button_lines`'
  lines (which do not know the button's name), before Contra's `adjust_tip` and Tactical's `iconize`.
- The trigger scan reads each object's lines once (its own plus its parent's, depth 5).
- Icon: Latin-1 `\xaa` (unused in Chaos's and Contra's text, checked 2026-12-17) draws fa-bullseye (U+F140) in
  both Tactical fonts. `iconize` puts it before "Affects" at the start of a line (the word has no number after
  it, so the existing field rule does not catch it). The fonts change, so they are reinstalled per user.
- Tooltip length: one more line of at most 58 characters; build tooltips are already longer.
- Tests: rule fixtures (trigger, cosmetic and menu modules skipped, parent, variations, panel fallback only when
  no trigger anywhere, none), the line text (fits, counts, singular, aircraft), real Chaos anchors (Supply Lines
  = "Oil Derrick, Supply Center"; Composite Armor = "7 vehicles"; Chain Guns counts) and a Contra anchor.

## As built (2026-12-17, branch worktree-cameo-affects-line)

- Names lines stop at **55** characters (`affects.LINE_MAX` = `TIP_LINE_MAX` - 3), not 58: with the bullseye and the
  tooltip's 1-space indent, Contra's Upgrade ECM Power names line (58 characters) measured 678 px against the
  box's 672 in Contra's Tactical font. One rule for all looks. Result: Chaos 109 lines (53 names, 56 counts),
  Contra 84 (51 names, 33 counts).
- Final review (user: "Leave them out"): `GrantScienceUpgrade` is skipped too. A building that only hands out
  the upgrade's science (Command Center, Command Truck / Bus, Factory) is not a unit the upgrade improves. Chaos
  Neutron Bomb now has no line; MOAB "2 vehicles, 1 building"; Anthrax Beta "Bomb Truck, Leech, Toxin Tractor";
  Contra Recycling "Karkadann"; Anthrax Beta "Temple, Toxin Tractor".
- The reach is read from Chaos **without** the Heavy Weapons Plant overlay (`Chaos.without_overlay()`), so Chaos's
  own tooltips stay the same whether the plant add-on is on or off (rule of 2026-12-08). Cost: with the plant on,
  Subliminal Messaging and Tank AutoLoader do not count the plant / V4 Launcher.
