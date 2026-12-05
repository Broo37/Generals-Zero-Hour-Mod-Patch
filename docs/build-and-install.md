# Build & install

[Home](../README.md) | [Chaos add-ons](chaos-add-ons.md) | [Contra add-ons](contra-add-ons.md) |
[What you need](what-you-need.md) | **Build & install** | [Credits](credits.md)

---

## Build

Windows, Python 3.14 (tested 3.14.3), [Pillow](https://pypi.org/project/pillow/) (for Cameo Names; tested 12.3),
[fontTools](https://pypi.org/project/fonttools/) (for the Tactical look's tooltip font; tested 4.69). The builds read
the installed mods, so the PC that builds needs the game and the mods from [To play](what-you-need.md#to-play) too:
Chaos's Ctrl Bar Pro for Chaos's Tactical look; Contra's HD Cameos for Contra Cameo Names (`--hd ""` uses Contra's
normal pictures) and Contra's Control Bar Pro for its Tactical look. The Modern look draws with
`C:\Windows\Fonts\ARIALNB.TTF` (Arial Narrow Bold). The scripts expect the default EA install folder
(`C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\...`); `--chaos` and `--game` point them elsewhere.

Run these from the repository folder:

```powershell
python -I -m unittest discover -s tests -t .
python -I build_cameo_names.py                    # Modern; add --style classic or --style tactical
python -I build_tooltip_marks.py
python -I build_private.py
python -I build_avenger_reach.py
python -I build_zoom_out.py
python -I build_overlord_asi.py
python -I build_unit_lookup.py                    # the phone page, dist\unit-lookup.html
python -I build_contra_cameo_names.py             # Contra; add --style classic or --style tactical
```

Rebuild after every Chaos or Contra update: the add-ons carry copies of the mod's files (button list, game text,
mission maps, weapons), and an old copy hides the mod's changes. The builds and tests stop when the mod changes
something they rely on.

## Install

- **Chaos:** copy the built `.gib` into `<game>\GLM\Shockwave Chaos Mod\Addons\<add-on name>\1\` and turn the add-on on
  in GenLauncher.
- **Contra:** copy the built `.gib` into `<game>\GLM\Contra\Addons\<add-on name>\1\` and turn it on in GenLauncher.
- **Tactical look:** also install its tooltip font for your user (`CCNTipMono.otf` for Chaos, `CCNTipCode.ttf` for
  Contra; no admin needed).

Each add-on's page has the exact steps and an in-game checklist: see [Chaos add-ons](chaos-add-ons.md) and
[Contra add-ons](contra-add-ons.md).

In multiplayer, everyone in the game needs the same Cameo Names, Private Tweaks, Avenger Reach, Zoom Out and Contra
Cameo Names add-ons (they change game files); Tooltip Marks changes only text.
