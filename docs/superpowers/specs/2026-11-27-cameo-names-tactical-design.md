# Chaos Cameo Names: third look "Tactical" (short design)

Date: 2026-11-27. Builds on `2026-11-27-cameo-names-classic-design.md`. Size: small change (one more painter, one
more add-on). Approved by the user on 2026-11-27 ("yes bro i agree with you bro") after the previews
`previews/cameo-names-font3-candidates.png` and `previews/cameo-names-font3-candidates-2.png`.

## Why

The user wants a third font: "you dont have to match the cnc one but the best for our UI right now". Classic stays
as it is (Tiny5 at size 8: "i think 8 is still good").

## Goals

1. **A third look, "Tactical":**
   - Font **Rajdhani Bold** (SIL Open Font License, Indian Type Foundry, via Google Fonts). Names as Chaos writes
     them (upper and lower case).
   - Size 15 px: capital letters 10 px tall, the same as Modern's Arial Narrow Bold at 14 px.
   - White letters with a 1 px black outline on Modern's dark strip (black, alpha 165). Same icons and badge as the
     other looks.
   - **Wrap before shrink** (the user's agreed change to the preview): one line at full size when it fits (116 px);
     otherwise two balanced lines (Modern's split) at full size. Shrink only when a line still does not fit.
     On today's Chaos names: 655 one line, 228 two lines; 876 at full size, 7 shrink (smallest 11 px).
   - **No clipping:** letters stay at least 1 px from the left, right and bottom edges.
2. **A third add-on, "Chaos Cameo Names Tactical"** (`dist\!!ChaosCameoNamesTactical.gib`). Same buttons, names and
   INI files as the other two; only the pictures differ. Turn on only one of the three in GenLauncher.

## Non-goals and anti-goals

- No change to Modern or Classic, to the names, to the icons or to which buttons get them.
- Not the game's own "Generals" menu font: it is not on this PC (the game already falls back to Arial), and it is
  EA's font.
- Not capitals: in capitals the long names shrink too far.

## Approaches

Font, from five candidates on real buttons at real game size (88x70):
1. **Rajdhani Bold (chosen).** Squared, military shapes that match Zero Hour's angular panels. The biggest and
   clearest letters in game. Costs more two-line names.
2. Bahnschrift SemiBold SemiCondensed (comes with Windows): clean, but long names become tiny.
3. Chakra Petch Bold capitals / Rajdhani capitals: very military, but many more two-line names or tiny long names.
   Barlow and Saira Semi Condensed: like Bahnschrift, only smaller.

Delivery: a third add-on next to Modern and Classic (the user asked for a third font, not a replacement).

## Decided how

- `tools/cameo_names.py`: a Tactical painter next to `paint` and `paint_classic`, `PAINTERS["tactical"]`.
- `build_cameo_names.py --style tactical` writes `dist\!!ChaosCameoNamesTactical.gib`.
- `tools/fonts/Rajdhani-Bold.ttf` and its licence `tools/fonts/OFL-Rajdhani.txt` are kept in the project, so the build
  needs no download.
- Install as for Classic: new folder `Addons\Chaos Cameo Names Tactical\1\` plus a GenLauncherCfg.yaml entry (file
  backed up first, entry not selected), elevated copy, only when the user says go.

## Left to the builder

- Line spacing and strip height (capital height plus room for descenders), exact test cases, the preview.
