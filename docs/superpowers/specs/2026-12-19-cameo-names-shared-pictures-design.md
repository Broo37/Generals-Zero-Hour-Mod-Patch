# Cameo Names: name the shared pictures that agree (2026-12-19)

## Intent

User, 2026-12-19: "please check sturmtiger unit bro, the picture when select unit is not touched by you". The
selected Sturmtiger shows Chaos's own portrait: no name.

Why: Cameo Names redraws a Chaos picture only when every object or upgrade that shows it agrees on one name and one
icon (`collect_redraws`: "no name rather than a wrong one"). `SUKingSturm_L` (portrait) and `SUKingSturm` (unit
picture) are shared by the Sturmtiger tank (`GLATankSturmtiger`, a vehicle) and the Salvage General's Sturmtiger
Emplacement (`Salv_SturmtigerBunker`, a building). The names and the icons differ, so both pictures are left alone.

Survey 2026-12-19 of the pictures left untouched (Chaos 100, Contra 127):

| Why left | Chaos | Contra |
|---|---|---|
| names differ (Battlemaster / Command Tank) | 76 | 49 |
| same name, icons differ (Spy Drone aircraft / vehicle; Contra's Defense Cores building / vehicle) | 13 | 65 |
| a use without a name (Worker, Toxin Mob) | 6 | 9 |
| only leading words agree (SCUD Launcher / SCUD Position) | 3 | 4 |
| one name is the start of the others (Sturmtiger / Sturmtiger Emplacement) | 2 | 0 |

## Approaches (user picked A, 2026-12-19)

- **A (picked): name the pictures whose users agree.** All users have a name, and either all names are the same or
  one name starts every other at a word boundary ("Sturmtiger" / "Sturmtiger Emplacement"): the picture gets that
  name. The kind icon only when every user agrees on it, else no icon. Chaos +15 pictures (the 2 Sturmtiger, 13
  same-name), Contra +65.
- B: only the Sturmtiger rule (2 pictures).
- C: a copy of the picture for the tank, so the tank gets its own name and tank icon. Needs a copy of Chaos's unit
  file (game data, frozen until rebuilt after each Chaos update). Rejected for that cost.

## What the user sees

The selected Sturmtiger (tank or Emplacement) shows "Sturmtiger" on its portrait, without the top-right kind icon.
The same for Chaos's Spy Drone, Roach, Cobra, Pak-43, Police Van, Convoy Truck, Demo Trap, and Contra's Defense
Cores, Little Bird, Mobile Stash, Aladdin, Propaganda Officer... The can-hit, stealth and low-power badges keep their
rule: drawn only when every user agrees. Preview: `previews/cameo-names-shared-pictures.png`.

Not changed: buttons, tooltips, pictures with names that differ, only-leading-words pictures ("SCUD" would say too
little), pictures with an unnamed use.

## Build notes (Claude's calls)

- `collect_redraws` in `tools/cameo_names.py`: the name and the kind are decided separately. Name: the one name every
  use agrees on, or the shortest name when every other starts with it plus a space. Kind: the one kind, else "" (no
  icon, as Chaos's unpaid upgrades already draw). Contra uses the same code.
- Tests: fixture cases (same name + two kinds; prefix at a word boundary; "Tank" / "Tankette" not a prefix; names
  differ; an unnamed use) and real anchors (Chaos `SUKingSturm_L` = "Sturmtiger", no icon; left Chaos 85, Contra 62).
  As built: Chaos 86 left (the build also reads the Heavy Weapons Plant overlay), Contra 63 (a skipped button's
  picture, `SURecycling`, also counts as an unnamed use).
- Build all 6 looks and compare with the installed builds: buttons, tooltips and every already-redrawn picture the
  same (positions in the redraw sheets may move); only the new cells added.
- In-game check: select a Sturmtiger (Salvage General's drop or Emplacement).
