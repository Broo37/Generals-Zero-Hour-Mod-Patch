# Chaos Cameo Names: Classic style + power and upgrade icons (short design)

Date: 2026-11-27. Builds on `2026-11-20-cameo-names-design.md`. Size: small change (same add-on, same buttons).
Approved by the user in pieces on 2026-11-27 (Classic + band, two add-ons, star/lightning, no clipping, Tiny5,
upgrade arrow).

## Why

The user saw Shockwave Chaos cameos with names in the old Red Alert 1 / Tiberian Dawn caption style (YouTube
"C&C Shockwave Chaos: The Most Sane and Balanced Generals Mod", channel Scorched Earth) and loves that look. They want
to **choose** between it and our current look. They also want to tell General's Powers, superweapons and upgrades
apart at a glance, so those buttons get their own icon.

## Goals

1. **A second look, "Classic"** (previews: `previews/cameo-names-classic-spike-3.png` for layout and band,
   `previews/cameo-names-font-compare-2.png` row "Tiny5" for the letters):
   - Font **Tiny5** (SIL Open Font License, github.com/Gissio/font_Tiny5, via Google Fonts), default instance, at
     its pixel size 8 (capital letters 5 px tall), drawn without smoothing; names in capitals.
     **One letter size only.** Chosen over the hand-drawn RA1 letter sheet (needed hand-made punctuation, fan-made
     from Westwood art), Micro 5 ("too condensed, hard on the eyes") and Bytesized (4 px, hardest to read).
   - White letters with a 1 px black shadow on the right (as in the original RA1 "HEAVY TANK" cameo), on a
     see-through dark band (black, alpha 150) behind the caption lines.
   - Laid out on the old 60 x 48 grid and drawn at 2x into our 120 x 96 picture, so the pixels stay sharp.
   - 1 px margin left and right (**no clipping**: the user saw MOTHER OF ALL / SPY SATELLITE cut at the edges);
     caption ends 1 px above the bottom; lines 6 px apart; centred.
   - Word wrap; a word wider than a line breaks after its hyphen (ANTI- / INFANTRY) or at a hand-picked syllable
     (in Tiny5 only these are too wide: COUNTER-MEASURES, COMMUNI-CATIONS, FUNDAMEN-TALIST, DE-CONSTRUCTION,
     FLAME-THROWER, SHARP-SHOOTER); a word that fits is never broken; an automatic cut with "-" only as a safety net
     for future names.
2. **Two add-ons, pick one in GenLauncher:** "Chaos Cameo Names" (current look) and "Chaos Cameo Names Classic".
   Same buttons and names; only the pictures differ.
3. **New icons, in both looks**, top right like the build icons:
   - **Star** = General's Power: every `PURCHASE_SCIENCE` button, and every button whose SpecialPower has a
     `RequiredScience` (side strip, Command Center).
   - **Lightning bolt** = superweapon: buttons whose SpecialPower belongs to a building with `KindOf FS_SUPERWEAPON`
     (ICBM, Laser/Particle Cannon, Nuclear Missile, SCUD Storm, Cannon Barrage, Soyuz Missile, ...: 26 buttons).
   - **Up arrow** = paid upgrade: `PLAYER_UPGRADE` / `OBJECT_UPGRADE` buttons whose Upgrade has `BuildCost` > 0
     (147 buttons; one more paid upgrade gets a higher-ranked icon). Free ones (Chaos's menu tricks such as "Scroll down in the build list", Eject, Self Destruct:
     47) get none.
   - Build buttons keep house / soldier / tank / jet. Unit skills, weapon fire/switch buttons, orders, and building
     powers (Spy Satellite, Intelligence, Radar Scan) keep no icon: they sit on the selected unit's own bar, and
     ~550 more icons would crowd every bar and dilute the star and lightning.

## Non-goals and anti-goals

- No in-game switch (the game has none for pictures). No change to which buttons get names or to the wording.
- Not: mixing letter sizes in Classic, clipped letters, or any gameplay change.
- About 8 of the longest names (e.g. SELF SUSTAINED NUCLEAR REACTION WARHEADS) need 4-5 lines and their band covers
  most of the picture; accepted (rare upgrade buttons) rather than a narrower font.

## Approaches (for "choose between")

1. **Two add-ons, turn on one (chosen).** The user switches in GenLauncher, no rebuild.
2. One add-on rebuilt per style: switching needs Claude and a reinstall. Ruled out.
3. A switch inside the game: impossible, button pictures come from INI/texture files only.

## Decided how

- `tools/cameo_names.py` gets a style choice: `paint()` (current) and a classic painter; the icon set gains
  "General" (star), "Superweapon" (lightning) and "Upgrade" (up arrow). The picture key stays (picture, name, kind),
  so a picture used by buttons with different icons splits into separate pictures.
- The power strip borrows the General's Powers button picture at your level (ControlBar.cpp), so the star must be on
  the `PURCHASE_SCIENCE` pictures: covered by rule 3.
- Icon precedence when a button fits more than one rule: build kind, then lightning, then star, then arrow.
- `build_cameo_names.py --style modern|classic`; outputs `dist\!!ChaosCameoNames.gib` and
  `dist\!!ChaosCameoNamesClassic.gib`. Same internal file names in both, so **never turn both on** (the first one
  loaded would win, confusingly); the install notes say so.
- Tiny5.ttf and its OFL.txt are kept in the project (`tools/fonts/`), so the build needs no download.
- Install: new folder `Addons\Chaos Cameo Names Classic\1\` plus a GenLauncherCfg.yaml entry (back the file up
  first), copied with an elevated copy as before; old builds go to `dist\backup\`.

## Left to the builder

- Exact test cases (layout margins and wrapping for every Chaos name, icon classification on a small fake INI,
  both styles building), the band's exact alpha if it reads poorly in game, and sheet packing (more pictures).
