# udr diff: what udr changed on top of the base mission (design)

Date 2026-12-15. Approved in chat ("ok bro") after the user said "yes bro if it will make you easier bro" to the idea.

## Why

Every udr per-general map the user plays is built on a map of the older MD_ pack (the original EA campaign remade
for Chaos, plain factions): same terrain, 98-100% the same waypoints, every base script still there; udr adds 0-20
scripts and changes factions, objects and values. Knowing exactly what udr changed makes our work on his maps
quicker and safer: easier copies (which scripts are his extra difficulty), scout notes ("what udr made harder"),
play-as sets (his general-specific locks and buttons stand out) and bug hunts (EA's design or udr's edit?). The tool is
mainly for Claude; the user reads the outcome in chat.

## Goals

- Compare any two maps and list the differences, section by section: sides (faction, human flag, allies, enemies),
  teams (owner, unit lists, other fields), placed objects, AI build lists, scripts (added, removed, changed, with old ->
  new values) and map.ini lines.
- A fixed pair table: each of the 56 udr maps in the user's Maps folder with its MD_ base.
- One Markdown report per udr map plus an index, written to a git-ignored folder (`dist\udr-diff\`).
- Show only what changed, readable: a changed script shows its changed lines, not the whole script.

## Non-goals and anti-goals

- No map is changed; the tool only reads. No game or add-on change.
- Not a full dump of a map, not a GUI.
- udr's map content does not go into the public repo: reports stay in `dist\` (git-ignored); tests assert on a few
  facts only.

## Constraints

- Base maps live in two of the user's backup folders (both next to `Maps` in `Documents\Command and Conquer Generals
  Zero Hour Data\`): `Maps_backup_2026-12-15_md_pack` (MD_CHI01-12, MD_GLA01-12, MD_USA08-12 + Reborn copies) and
  `Maps_backup_2026-11-25_old_udr_USA01-07` (MD_USA01-07). The tool searches `Maps`, then those two, by folder name.
- Python, reusing `tools/mapfile.py` (scripts, placed objects, build lists, teams), `tools/scout_mission.py`
  (sides) and `tools/mapcopy.py` (map.ini). Tests run against the real maps and skip when they are missing, like the
  other map tests.

## Approaches

1. **Keyed compare (picked, Claude's call; the user left the how to Claude).** Turn each map into sections of keyed
   items (script by side + group + name, team by name, object by position, ...), each item a few canonical text
   lines; report added / removed / changed keys, and for a changed item only its differing lines (difflib). Short,
   readable output; works for any two maps.
2. Whole-map text dump + one unified diff. Least code, but an object whose type udr swapped, or a script that moved,
   shows as scattered line noise; long reports.
3. On-demand only, no saved reports. Cheapest, but every later task re-runs and re-reads it; saved reports can be read
   with Grep.

## The design

- `tools/map_diff.py`:
  - `dump(map_bytes, ini_text) -> {section: {key: [lines]}}`, sections in this order: `sides`, `teams`, `objects`,
    `build_lists`, `scripts`, `map_ini`.
  - Keys: sides and teams by name; placed objects by position rounded to 0.1 plus their script name (a type swap stays
    the same key; a second object at the same key gets `#2`, `#3`); build-list entries by side + position; scripts by
    side + group + name (`#2` for a repeated name); map.ini as one item compared line by line.
  - A script's lines: one flags line (active, one-shot, subroutine, easy/normal/hard, delay), then `IF` lines (one per
    OR clause, conditions joined by AND), `THEN` lines and `ELSE` lines, one per action, `NAME(param, ...)` with
    strings quoted, numbers as written, positions as (x, y, z) to 0.1.
  - `compare(a, b) -> {section: Changes(added, removed, changed)}`; `report(changes, a_name, b_name) -> str` Markdown:
    a summary at the top (side faction changes, counts per section, the names of added scripts), then per section the
    added and removed keys and, for each changed key, its `-` / `+` lines.
- `build_udr_diff.py`:
  - The pair table: every folder in `Maps` named `China NN ...`, `ChinaNN ...`, `GLANN ...` or `USANN ...` with
    " Chaos " that is not one of our copies (`... Chaos Nuke/Infantry/Demolition`, or ending `- Tao`, `- Infantry`,
    `- Demolition`, `- Lend Lease Fix`, `- No Opinion Drain`, `- Soft`, `- Warned`), paired with `MD_CHI|MD_GLA|MD_USA`
    + its number. 56 pairs today. A missing base or a udr map whose waypoints overlap its base by less than 90% stops
    the build with a `...Mismatch` naming it.
  - `python -I build_udr_diff.py` writes `dist\udr-diff\<udr map>.md` for every pair and `dist\udr-diff\index.md`
    (one line per map: added / removed / changed scripts, faction changes); `--a <folder> --b <folder>` compares any
    two map folders (e.g. one of our copies against its udr source) and prints the report.

## Left to the builder

Exact line formats, the order of keys inside a section (file order of the newer map, then removed ones), how params
of each type print, and the test list (at least: a map against itself is empty; China01 Chaos Tank vs MD_CHI01 adds
only "TechSetup C" and changes Player from FactionChinaChooseAGeneral to FactionChinaTankGeneral; GLA12 Chaos Stealth
Ver2 vs MD_GLA12 adds "Build Upgrades", "Display POW message 3 C", "GO TRUMP GO", "SICK EM BOI !", "Script 17861";
the pair table finds 56 bases).
