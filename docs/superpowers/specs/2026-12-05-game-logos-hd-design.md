# Game logos in HD: design

2026-12-05. A small change on top of the Unit Lookup badges (6f8a993).

## Intent

The user wants the game's logos sharp. The general badges on the Unit Lookup page come from Chaos's 24x22 lobby
badges (SideIconImage), and the phone blows them up about 2.5x, so they look soft. The user also expects the logos to
be useful beyond the page (their notes, Scout Report later), so the HD logos are made once, by shared code, for any
tool to use.

## What the game has (recon, 2026-12-05)

- **Side logos:** real HD exists. SAFactionLogoLg_US, SNFactionLogoLg_China and SUFactionLogoLg_GLA are 388 px crests
  with transparency, in Zero Hour's EnglishZH.big (`data\english\art\textures\`). Chaos.picture does not look there
  and drops transparency.
- **General badges:** only 24x22. The nearest bigger pictures are 40 px Generals Challenge medallions (some generals
  only) and 48 px white symbol outlines (12 of 15). Neither matches the badge.
- 12 badges are a coloured tile (a vertical colour fade with a 1-pixel bevel) with a near-black symbol: 83-96% of
  their inner pixels are tile colour or near-black. The three base generals' badges (USA, China, GLA) are the side's
  crest shrunk onto the tile instead: 41-59%.

## Approaches

1. **Crisp pixels:** the badge blown up with square pixels kept. Exact game pixels, blocky when big.
2. **Smoothed pixels:** an emulator-style pixel-art upscaler. Still jaggy.
3. **Redrawn edges:** the tile rebuilt the way the game draws it, and the symbol cut again with clean curves. Looks
   HD at any size; very fine detail is simplified (the biohazard's ring, the laser's sun).

The user picked **3** on 2026-12-05, after seeing all three side by side.

## Design

**`tools/game_logos.py`** (new, shared):

- `badge_image(chaos, general)` moves here from `tools/unit_lookup.py`, unchanged.
- `side_logo(chaos, side)`: the side's 388 px crest as RGBA ("USA", "China", "GLA"), None when the picture is
  missing. It reads its own sheets with transparency and looks in both `art\textures\` and
  `data\english\art\textures\`.
- `hd_badge(chaos, general)`: the general's badge at 8x (192x176) as RGBA, None when it has no badge:
  - **Symbol badge** (at least 75% of the inner pixels are near-black or near their row's tile colour): redrawn.
    - The tile: each row's median tile colour, blown up smoothly, plus the bevel's four edge colours as crisp bands one
      source pixel wide.
    - The symbol: the brightness map blown up smoothly, then cut at one level with a narrow soft edge, filled with the
      symbol's own median colour.
  - **Crest badge** (below 75%) of a base side whose crest exists: the redrawn tile with the side's HD crest centred
    inside the bevel.
  - **Anything else:** crisp pixels (approach 1), so a new Chaos badge never comes out mangled.

**Unit Lookup page:**

- **General badges:** HD, shrunk to 4x (96x88): enough for a 1.25em badge on a 3x phone screen.
- **Side pills:** the side's crest instead of the base general's badge, shrunk to 96 px tall, with transparency.
- **Size and format:** the page grows by about 100-150 KB at most. Lossless or lossy WebP is the builder's choice
  (smaller file wins, as long as nothing is visibly soft or blotchy).

**Export: `build_game_logos.py`** (new). It writes PNGs to `dist\logos\`:

- `badge-<Side>.png` per general, 192x176 (`badge-AmericaLaserGeneral.png`, `badge-America.png`).
- `crest-USA.png`, `crest-China.png`, `crest-GLA.png` at 388 px.

The pictures are Chaos's and EA's art, so they are built from the user's install and never committed (`dist\` is
git-ignored; the repo is public).

## Non-goals

- Wiring the logos into Scout Report. Another session has uncommitted work in those files; that comes later.
- Anything in the game itself.
- The Generals Challenge portraits (faces) and medallions.

## Anti-goals

- A badge that no longer looks like the game's. The redraw keeps the game's colours and shapes. Anything the
  symbol test does not recognise stays crisp game pixels.
- Chaos or EA pictures in the repo.

## Tests

- **Synthetic badges:** a tile with a black square symbol is redrawn: 8x size, symbol dark, tile keeps its colour,
  the edge has in-between values. A noisy badge falls back to crisp pixels (exact 8x8 blocks). A crest badge of a
  base side gets the crest.
- **Side logo:** read with transparency from the english path; None when missing.
- **Unit Lookup:** badges and side pills are the HD sizes.
- **On the real install:** all 15 generals get an HD badge. The 12 symbol badges are redrawn and the 3 base ones get
  their crest. All three sides have a crest. The export writes 18 files.

## Left to the builder

- The exact thresholds (dark below about 40, tile within about 60, the cut level and edge width) and the WebP format,
  checked by eye on a sheet of all 15.
- Where `side_logo`'s sheet reader lives, as long as `tools/cameo_names.py` keeps working as it does.
