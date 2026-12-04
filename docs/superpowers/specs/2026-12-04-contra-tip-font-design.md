# Contra Cameo Names Tactical: Google Sans Code tooltip font with icons (short design)

## Intent

User (2026-12-04): "use font google sans nerd font for symbol and tooltip font bro" (zip
`D:\Downloads\Compressed\GoogleSansCode.zip`), then: "because you already made same mod for chaos i growly comfort
with symbol bro also there is info abaout dmg etc but the contra write it with arial so it looks bland." The user
plays Contra Cameo Names in the Tactical look ("really good"). Goal: Contra's Tactical tooltips get the same icons as
Chaos's Tactical tooltips (`docs/superpowers/specs/2026-12-03-tactical-tip-font-design.md`), drawn in Google Sans
Code instead of Contra's plain font. Approved as proposed: "approved bro".

## What is true in Contra (checked 2026-12-04)

- **The tooltip box** the game shows comes from Contra's Control Bar Pro add-on (on for the user):
  `!!ContraXBeta2_ControlBarPro.gib`, `Window\ControlBarPopupDescription.wnd`, 512 wide at 1920x1080 (682 px at the
  user's 2560). Like Chaos's, its three text boxes name `"Arial"` 8 and the `LabelSmall` header template;
  `tip_font.popup_wnd` accepts it as is.
- **Today's font is GenArial 8:** Contra's `Data\English\HeaderTemplate.ini` (`!ContraXBeta2_INI.gib`) sets
  `LabelSmall` to `"GenArial"` 8 (Contra's own Arial copy, loaded by its `Language.ini` `LocalFontFile`), and the
  template wins over the box's Arial. Contra's `ResolutionFontAdjustment` is 0.7, as in Chaos, so size 7 is 14 on the
  user's screen (`tip_font.POINT`).
- **Archive order:** `!!ContraCameoNamesTactical.gib` sorts before `!!ContraXBeta2_ControlBarPro.gib` (`c` < `x`) and
  Contra's `!ContraXBeta2_Window.gib`, so the box can sit **inside the Tactical archive**: no second file. (Chaos
  needed `!!!!!!ChaosTipFont.gib` because its Ctrl Bar Pro has five `!`.)
- **Text:** Contra's `Generals.str` is plain ASCII (no character from 0x80 up), so the 11 icon characters are free.
  Since the rebase onto main `a0eebf5`, the shared `build_files` already writes them into Contra's Tactical text, so
  without this font they would show as `¤ ¦ ¨` letters.
- **The font:** `GoogleSansCodeNerdFontPropo-Regular.ttf` (Google Sans Code 7.001 + Nerd Fonts 3.5.1, SIL OFL 1.1,
  installable, TrueType outlines: no CFF table) has every glyph in `tip_font.ICONS`, `→`, `·`, `×` and all of
  Latin-1. Its letters are 0.60 em wide (Comic Shanns 0.55): about 9% wider.

## Approaches

- **Picked: our own font "CCN Tip Code"**, a cut-down, renamed copy of Google Sans Code NF Propo with the Chaos icon
  set on the same 11 characters, installed for the user like CCN Tip Mono. Contra's Tactical archive carries the
  tooltip box naming it.
- Reuse CCN Tip Mono (Comic Shanns) for Contra: no new font, but not the font the user asked for.
- `Language.ini` `LocalFontFile` plus the `.ttf` loose in the add-on folder (GenLauncher links it): no install step,
  but a copy of Contra's whole `Language.ini` and a second linked file. Kept as the fallback for both mods if Chaos's
  check 36 shows the game does not see a per-user font.
- Plain Google Sans Code without icons: drops the symbols the user wants.

## Rules

- **Contra's Tactical look only.** Chaos keeps CCN Tip Mono, and its three looks and `!!!!!!ChaosTipFont.gib` stay
  byte-identical to main. Contra's Modern and Classic stay byte-identical to the rebased branch (Task 6 build).
- **The same icons on the same characters**, icon + word, as Chaos's Tactical (`tip_font.ICONS`, `iconize`,
  `mark_icons`); only our own lines change, never Contra's words ("Power Required: 1", "Countdown Timer: 5:00").
- **Font "CCN Tip Code", file `CCNTipCode.ttf`, size 7, Regular** (my call: the box's Arial is not bold either). Cut
  down to ASCII, Latin-1 and the icon glyphs; every family / full / unique / PostScript / typographic family name
  renamed (name IDs 1, 3, 4, 6, 16; the source has no 17); the subfamily stays "Regular"; OFL copyright and license
  records kept. The source `.ttf`, its `OFL.txt` and its Nerd Fonts `README.md` (the icon sets' licenses: Font
  Awesome is CC BY 4.0) go in `tools/fonts/`, as Comic Shanns' did.
- **The box:** `popup_wnd` of Contra's Control Bar Pro copy, naming `"CCN Tip Code"` at `POINT` with
  `HEADERTEMPLATE = "[NONE]"`, stored as `Window\ControlBarPopupDescription.wnd` in `!!ContraCameoNamesTactical.gib`.
  The build stops if Control Bar Pro's archive is missing.
- **Nothing of ours wraps:** every one of our lines in Contra's Tactical tooltips fits the 682 px box in CCN Tip Code
  at 19 px (checked from the font's own widths, as the Chaos test does).
- **Install:** `dist\CCNTipCode.ttf` per user (HKCU, no UAC) plus the Tactical archive, same steps as CCN Tip Mono.

## Left to the builder

How `tip_font` takes a second font (parameters or a small per-font record), the TrueType renaming (no CFF), how the
Contra build adds the box to its files, test and file names.

## Non-goals

Chaos's font; Contra's Modern and Classic; the icons on button pictures (they stay drawn as now); any other window's
font (messages, timers, menus); Contra's own text; a Unicode string file.

## Checks

A new in-game check in `docs/contra-cameo-names-install.md`, like Chaos's 36: with Contra Tactical on, tooltips draw
in Google Sans Code with the icons and `→`, the `·` shows, nothing is a box or a `¤ ¦ ¨` letter, and no line of ours
wraps.

## As built (2026-12-04, branch `worktree-contra-cameo-names`)

- **Code.** `tools/tip_font.py` gained `CODE_FAMILY` / `CODE_POSTSCRIPT` / `CODE_SOURCE` / `CODE_FILE`, a `family`
  parameter on `popup_wnd` and `family` / `postscript` / `extra` / `origin` on `build_font` (Chaos's values are the
  defaults, so Chaos's call is unchanged). `build_contra_cameo_names.py` gained `ctrl_bar_pro_path` and reads the box
  first for Tactical, so a missing Control Bar Pro stops the build before it writes anything.
- **Builder's calls.** `build_font` also drops the `BASE` table: Google Sans Code NF's is cut short (fontTools cannot
  read it), GDI never reads it and Comic Shanns has none. The cut-down TrueType font stores no glyph names, so the
  test compares outlines and widths instead of names. No stand-in characters were needed (`extra` is empty): Google
  Sans Code has `·`, `×` and every other Latin-1 character.
- **Font.** `CCNTipCode.ttf` 18,940 bytes (ASCII, Latin-1 and the 11 icon glyphs), name records 1, 3, 4, 6 and 16
  renamed, subfamily `Regular`, weight 400, OFL records 0 and 13 kept.
- **Widest line.** 667 of the 672 px the game wraps at: the Boss General's Angry Mob `Ground:` line (1,466 of our
  lines checked). Chaos's widest in Comic Shanns is 586; in-game check 14 names this one. Final review: two of
  Contra's own Strong sentences that carry our ▲ now wrap where they fit in GenArial today (MiG 588 -> 693 px, 5
  tooltips; Spider Web 601 -> 682); accepted (Contra's words, the user's size), named in check 14 as expected.
- **Hashes.** Contra Modern `4B9CD991` and Classic `670D632A` (64,619,698 bytes) as before; Tactical 64,639,055
  bytes `14C8C54D`. Chaos Modern `A150079B`, Classic `5EA65E93`, Tactical `3EDD4800`, `!!!!!!ChaosTipFont.gib`
  `5CD4483F`: byte-identical to main. Chaos's CCN Tip Mono equals main's build table for table (timestamp aside).
- **Tests.** 686 pass (677 before; 9 new in `tests/test_tip_font.py` and `tests/test_contra.py`).
- **Not yet:** installing (Tactical archive + the font for the user) and in-game check 14.
