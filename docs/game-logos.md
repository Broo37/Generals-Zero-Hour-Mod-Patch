# Game logos in HD

Each general's lobby badge and each side's crest as sharp pictures, for your notes and for other tools (the Unit
Lookup page uses them; Scout Report may later). Made from your installed Shockwave Chaos v49 and Zero Hour.

Design: `docs/superpowers/specs/2026-12-05-game-logos-hd-design.md` (its badge method was replaced on 2026-12-06,
see below). Code: `tools/game_logos.py`, `tools/badge_symbols.py`, `build_game_logos.py`; tests:
`tests/test_game_logos.py`.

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
- **Badges.** The game has the generals' badges (Chaos's `SideIconImage`) only at 24x22, too small to blow up
  cleanly. So each of the 12 badges that is a coloured tile with a black symbol gets its symbol drawn fresh: a jet,
  an AK rifle, a tank, a radiation sign, a biohazard sign, a laser triangle with a sun, a target, and so on. The
  shapes are our own drawings, kept in `tools/badge_symbols.py`, and picked by the badge's picture name. The tile
  behind it (its colour fade and bevel) and the symbol's colour are read from your installed badge at build time,
  so the colours stay the game's. (Remade 2026-12-06 with Codex; the first version re-cut the tiny symbol and came
  out blobby.)
- **The three base generals' badges** (USA, China, GLA) are the side's crest shrunk onto the tile. They get the
  rebuilt tile with the real 388 px crest on it.
- **Any badge the code does not recognise** (a new picture name after a Chaos update, or a crest that is missing)
  is blown up with its square pixels kept, so it is never mangled. A badge Chaos redraws under the same picture
  name would still get our old symbol: check the logos after a Chaos update.

## Side effect on Cameo Names

The shared picture reader (`Chaos.picture` in `tools/cameo_names.py`) now also looks in Zero Hour's
`Data\English\Art\Textures`, so `EnglishZH.big` wins over the original Generals' `Textures.big` for the shell sheets
it shares with them, as in the game. Only one picture the tools use changes: the Air Control Center's Air
Superiority upgrade button (`OfficersClub`; Air Force, Super Weapon and Laser generals), which came out all black before and is the game's gold eagle medal now. It changes in game on the
next Cameo Names rebuild (check 37 in `docs/cameo-names-install.md`). A test pins it and the three crests to
`EnglishZH.big`; Generals' copies hold other pictures at the same places (its USA slot holds the GLA emblem).
