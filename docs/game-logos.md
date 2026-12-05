# Game logos in HD

Each general's lobby badge and each side's crest as sharp pictures, for your notes and for other tools (the Unit
Lookup page uses them; Scout Report may later). Made from your installed Shockwave Chaos v49 and Zero Hour.

Design: `docs/superpowers/specs/2026-12-05-game-logos-hd-design.md`. Code: `tools/game_logos.py`,
`build_game_logos.py`; tests: `tests/test_game_logos.py`.

## Build

```powershell
cd D:\PROJECTFILE\Project_AI\cnc-generals
python -I build_game_logos.py
```

It writes 18 PNG files to `dist\logos\`:

| File | What it is | Size |
|---|---|---|
| `badge-<Side>.png` | A general's badge, e.g. `badge-AmericaLaserGeneral.png`, `badge-GLAToxinGeneral.png`; the three base generals are `badge-America.png`, `badge-China.png`, `badge-GLA.png` | 192x176 |
| `crest-USA.png`, `crest-China.png`, `crest-GLA.png` | The side's crest, with a transparent background | 388 px, as the game has it |

The pictures are Chaos's and EA's art, so they are never committed (`dist\` is git-ignored; the repo is public).
**Rebuild after a Chaos update.** Chaos's and the game's archives are only read.

## Where the pictures come from

- **Crests.** Zero Hour has each side's crest at 388 px (`SAFactionLogoLg_US`, `SNFactionLogoLg_China` and
  `SUFactionLogoLg_GLA` in EnglishZH.big). They are used as they are.
- **Badges.** The game has the generals' badges (Chaos's `SideIconImage`) only at 24x22, so they are made bigger. A
  badge that is a coloured tile with a near-black symbol (12 of the 15) is redrawn: the tile's colour fade and bevel
  are rebuilt, and the symbol is cut again with clean curves. Very fine detail gets simplified: the biohazard's ring,
  the laser's sun.
- **The three base generals' badges** (USA, China, GLA) are the side's crest shrunk onto the tile. They get the
  redrawn tile with the real 388 px crest on it.
- **Any badge the code does not recognise** (say, a new one after a Chaos update) is blown up with its square pixels
  kept, so it is never mangled.

## Side effect on Cameo Names

The shared picture reader (`Chaos.picture` in `tools/cameo_names.py`) now also looks in Zero Hour's
`Data\English\Art\Textures`, so `EnglishZH.big` wins over the original Generals' `Textures.big` for the shell sheets
it shares with them, as in the game. Only one picture the tools use changes: the Air Control Center's Air
Superiority upgrade button (`OfficersClub`; Air Force, Super Weapon and Laser generals), which came out all black before and is the game's gold eagle medal now. It changes in game on the
next Cameo Names rebuild (check 37 in `docs/cameo-names-install.md`). A test pins it and the three crests to
`EnglishZH.big`; Generals' copies hold other pictures at the same places (its USA slot holds the GLA emblem).
