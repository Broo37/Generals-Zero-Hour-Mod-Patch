# Unit Lookup Page Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `build_unit_lookup.py` writes `dist\unit-lookup.html`, one offline page where the user types a Chaos v49 unit's
name on their Android phone and sees its numbers, builders, armor, Chaos's Strong/Weak lines and which of their own
general's units beat it.

**Architecture:** Python computes everything; the page only searches and shows. `tools/cameo_names.py` gets a
structured form of its per-target damage (`target_hits`), so the tooltip text and the page's ranking come from one
place. `tools/unit_lookup.py` holds the general walk, armor, ranking, card data and the page writer; the HTML, CSS and
JavaScript live in the template `tools/unit_lookup_page.html`, which gets the data as one embedded JSON block.

**Tech Stack:** Python 3.14 standard library, unittest, the repo's own readers (`tools.cameo_names`, `tools.bigfile`);
plain HTML/CSS/JavaScript, no libraries.

**Spec:** `docs/superpowers/specs/2026-12-03-unit-lookup-page-design.md` (read it with this plan).

## Before Task 1

- The weapon-buttons round of Cameo Names (another session; uncommitted in the main working tree on 2026-12-03,
  `docs/superpowers/plans/2026-12-03-tooltip-weapon-buttons.md`) must be committed on `main` first. Check with
  `git status --short tools/cameo_names.py` in the main folder: empty means committed. If it is not, stop and tell the
  user.
- Then create the branch `unit-lookup` from `main` in its own worktree (superpowers:using-git-worktrees). All tasks run
  there. No push and no merge without the user.

## Global Constraints

- Output `dist\unit-lookup.html` (git-ignored). Nothing Chaos-made is committed; the repo gets only the script, tests
  and docs.
- "Opens on an Android phone in Chrome with no internet: no external scripts, fonts, pictures or requests."
- "Numbers that disagree with the in-game tooltips" are an anti-goal: the page uses the tooltips' own functions, and
  every Cameo Names tooltip (build, power, upgrade, weapon button) stays byte for byte the same.
- Chaos's names, jokes and spelling as written (only `cameo_names._clean` tidying).
- Numbers are the unit as built: no upgrades, veterancy, splash, stealth or range in the ranking.
- Page: "dark background, large text, thumb-sized rows, system fonts only, works from 320 px wide. Plain JavaScript,
  no libraries. Target size under 1 MB."
- Tests: `python -I -m unittest discover -s tests -t .` (real-Chaos tests skip when Chaos is not installed:
  `tests.paths.HAVE_CHAOS`).
- Line endings: the repo stores bytes as they are (`* -text`). `tools/cameo_names.py` and `build_*.py` are CRLF,
  tests and docs LF. Edit with the Edit tool; never rewrite a whole file through Python `open()`. New files:
  `tools/*.py` and `build_unit_lookup.py` CRLF, `tests/*.py`, docs and the HTML template LF.
- Searching: use `rg` or the Grep tool, never `grep`/`egrep`/`fgrep`/`git grep` (machine rule; put it in every
  subagent prompt).

## Review Focus

- Two different objects with the same shown name (a "Crusader" of two generals): both appear in the results and
  both cards open; nothing is keyed by name. Test in Task 4 (`test_same_name_two_cards`).
- Names and Chaos lines with `&`, quotes, `<` or Latin-1 marks (`×`, `·`): shown as text, never as HTML; the page
  sets `textContent` only. Test in Task 5 (`test_data_is_text_safe`) + browser check in Task 6.
- Saved page data blocked on the phone: the page still works and the general can be picked again (every storage read
  and write in try/catch, the choice also in the address `#g=`). Phone test in Task 1, browser check in Task 6.
- A target nothing of the picked general can hit (a jet vs a general with no anti-air): the card says "Nothing of
  yours can hit it" instead of an empty heading, because that is the most important thing to know. Test in Task 4
  (`test_nothing_can_hit`) and template text in Task 5.
- A Chaos update with a new damage type, a playable general without a StartingBuilding, or a reached build button
  whose object is missing: the build stops with the name in the message. Tests in Tasks 3 and 4.

---

### Task 1: Phone check page (throwaway)

**Files:**
- Create: `dist\phone-test.html` (git-ignored, never committed)

**Interfaces:**
- Produces: the answer to "on the user's phone, opened from the Files app in Chrome, does saved page data survive
  closing and reopening? does `#g=` in the address survive?" Write it in the ledger
  `.superpowers/sdd/2026-12-03-unit-lookup/progress.md`. Task 5 keeps both ways either way; the answer only goes in
  the doc (Task 6).

- [ ] **Step 1: Write `dist\phone-test.html`**

  One self-contained page: a `<select>` of three names, a text box that filters a list of five words as you type,
  and a status line saying "saved data: works / blocked" (a try/catch write + read of `localStorage`) and "address:
  <location.href>". Picking a name saves it to `localStorage` and sets `location.hash = "g=" + name`; on load the
  page shows which source (hash, saved data, none) gave the remembered name. Dark background, 20 px text.

- [ ] **Step 2: Hand it to the user**

  Tell the user the full path and what to do: copy it to the phone, open it from the Files app with Chrome, pick a
  name, close Chrome fully, open the file again the same way, and say what the status line shows. Do not wait for
  the answer: continue with Task 2, and record the answer in the ledger when it comes.

### Task 2: One source for damage numbers (`target_hits`)

**Files:**
- Modify: `tools/cameo_names.py` (`_shot_payload`, `_stand_in_job`, `_crew_target`, `_blast`, `_target`,
  `_dmg_text`; around lines 860-1080)
- Test: `tests/test_cameo_names.py` (new class `TargetHitsTests` after `DamageTests`)

**Interfaces:**
- Produces (all in `tools/cameo_names.py`):
  - `Hit = collections.namedtuple("Hit", "shot per_second per_trip kind count")`: `shot` float, damage per shot as
    the tooltip rounds it from (a suicide unit: its blast); `per_second` int or None, exactly the tooltip's `[x/s]`;
    `per_trip` float or None, set only when `per_second` is None: `shot × max(1, ClipSize)` for a weapon, the blast
    for a suicide unit; `kind` the damage type, upper case; `count` the head count (crews), else 1.
  - `damage_kind(chaos, weapon) -> str`: the weapon's `DamageType` (last line wins, `_weapon`), first word, upper;
    `"EXPLOSION"` when missing (engine default).
  - `target_hits(chaos, obj, t, crew=True, turret=True) -> tuple[float | None, list[Hit]]`: same branches and same
    Range as today's `_target`, giving `[]` where `_target` gives Dmg None.
  - `hits_text(hits: list[Hit]) -> str | None`: the Dmg text; `_target` becomes `rng, hits = target_hits(...);
    return rng, hits_text(hits)`.
  - `_per_second(chaos, weapon, dmg) -> int | None`; `_dmg_text` keeps its signature and output and uses it.
  - `_shot_payload_parts(chaos, weapon) -> list[tuple[str, float]]` and `_blast_parts(chaos, obj) -> list[tuple[str,
    float]]`: the (weapon, harm) pairs today's sums add up (`_blast_parts`: the active death weapons plus the
    SlowDeathBehavior group with the largest total, first on a tie); `_shot_payload` and `_blast` stay as their sums.
  - `_main_kind(chaos, parts) -> str`: `damage_kind` of the part with the largest harm (first on a tie), `"EXPLOSION"`
    for no parts. The kind of a carried payload and of a blast.
  - `_stand_in_job` returns `(weapon, damage, kind)` (kind: `_main_kind` of the payload parts for a carried shot,
    else `damage_kind` of the weapon).

- [ ] **Step 1: Snapshot today's tooltips on real Chaos (before any change)**

  Run from the worktree (writes into the git-ignored ledger folder):

  ```bash
  mkdir -p .superpowers/sdd/2026-12-03-unit-lookup
  python -I - before <<'EOF'
  import sys
  sys.path.insert(0, ".")
  from build_cameo_names import CHAOS_DIR, GAME_DIR
  from tools import cameo_names as cn
  ch = cn.Chaos(CHAOS_DIR, GAME_DIR)
  entries, _ = cn.collect(ch)
  users = cn.button_users(ch)
  with open(f".superpowers/sdd/2026-12-03-unit-lookup/tooltips-{sys.argv[1]}.txt", "w", encoding="utf-8") as f:
      for e in entries:
          d = dict(cn._fields(ch.ini["CommandButton"][e.button.lower()]["lines"]))
          f.write(e.button + "\t" + " | ".join(cn.button_lines(ch, d, users.get(e.button.lower(), ()))) + "\n")
  EOF
  ```
  Expected: `tooltips-before.txt` with one line per button (about 1,780).

- [ ] **Step 2: Write the failing tests** (`TargetHitsTests`, `chaos = _fake_units(DAMAGE_INI + FLAME_INI)` where the
  module-level `FLAME_INI = "Weapon Flamer\n  PrimaryDamage = 20.0\n  DelayBetweenShots = 500\n  DamageType = FLAME\nEnd\n"
  + _armed("UFlamer", "Flamer")`; Task 4 imports it with `DAMAGE_INI`, `_armed` and `_fake_units`, names only, no
  TestCase classes)

  ```python
  H = cn.Hit
  def test_gun(self):
      self.assertEqual(cn.target_hits(self.chaos, "UCannon", cn.HIT_GROUND), (150.0, [H(60.0, 30, None, "EXPLOSION", 1)]))
      self.assertEqual(cn.target_hits(self.chaos, "UFlamer", cn.HIT_GROUND)[1], [H(20.0, 40, None, "FLAME", 1)])
  def test_per_trip_when_no_per_second(self):
      self.assertEqual(cn.target_hits(self.chaos, "UJet", cn.HIT_GROUND)[1], [H(100.0, None, 400.0, "EXPLOSION", 1)])
      self.assertEqual(cn.target_hits(self.chaos, "UOnce", cn.HIT_GROUND)[1], [H(40.0, None, 40.0, "EXPLOSION", 1)])
  def test_blast(self):
      b = cn._blast(self.chaos, "Bomber")
      self.assertEqual(cn.target_hits(self.chaos, "Bomber", cn.HIT_GROUND)[1], [H(b, None, b, "EXPLOSION", 1)])
  def test_crew_counts(self):
      self.assertEqual(cn.target_hits(self.chaos, "Site", cn.HIT_GROUND)[1], [H(60.0, 30, None, "EXPLOSION", 3)])
      self.assertEqual(cn.target_hits(self.chaos, "Squad", cn.HIT_GROUND)[1],
                       [H(60.0, 30, None, "EXPLOSION", 4), H(5.0, 38, None, "EXPLOSION", 1)])
  def test_nothing(self):
      self.assertEqual(cn.target_hits(self.chaos, "UCannon", cn.HIT_AIR)[1], [])
  def test_main_kind(self):
      self.assertEqual(cn._main_kind(self.chaos, [("Shard", 8.0), ("Flamer", 20.0)]), "FLAME")
      self.assertEqual(cn._main_kind(self.chaos, []), "EXPLOSION")
  def test_text_matches_damage(self):   # every fixture object, both targets: hits_text == today's damage()
      for name in self.chaos.ini["Object"]:
          for t in (cn.HIT_GROUND, cn.HIT_AIR):
              self.assertEqual(cn.hits_text(cn.target_hits(self.chaos, name, t)[1]), cn.damage(self.chaos, name, t), name)
  ```

- [ ] **Step 3: Run them to see them fail**

  Run: `python -I -m unittest tests.test_cameo_names.TargetHitsTests -v`
  Expected: errors, `module 'tools.cameo_names' has no attribute 'Hit'`.

- [ ] **Step 4: Implement the interfaces above in `tools/cameo_names.py`**

  `hits_text` reproduces today's formatting exactly: each hit's own text is `_shot(shot)` plus `f" [{per_second}/s]"`
  when `per_second`; hits with the same text merge (first-seen order, counts added); one group of count 1 is its text
  alone, otherwise `" + ".join(f"{text} \xd7{n}")`; `[]` is None. `_crew_target` builds its Dmg from the members'
  `target_hits(..., crew=False)` with each member's hits multiplied by its count, Range rule unchanged. The damage-1
  branch keeps its "only when it has a per second" rule (`per_second` not None).

- [ ] **Step 5: Run the whole suite**

  Run: `python -I -m unittest discover -s tests -t .`
  Expected: OK (all old Cameo Names tests pass unchanged, the new ones pass).

- [ ] **Step 6: Snapshot again and compare**

  Run Step 1's command with `after` instead of `before`, then
  `cmp .superpowers/sdd/2026-12-03-unit-lookup/tooltips-before.txt .superpowers/sdd/2026-12-03-unit-lookup/tooltips-after.txt`.
  Expected: no output (identical).

- [ ] **Step 7: Commit**

  ```bash
  git add tools/cameo_names.py tests/test_cameo_names.py
  git commit -m "Cameo Names: per-target damage as data (target_hits), same tooltip text"
  ```

### Task 3: Generals, who builds what, and what it needs

**Files:**
- Create: `tools/unit_lookup.py` (CRLF; module docstring points at the spec)
- Test: `tests/test_unit_lookup.py` (LF)

**Interfaces:**
- Consumes: `cn.Chaos`, `cn.parse_ini`, `cn._fields`, `cn._first`, `cn._clean`, `cn._object_name`, `cn.BUILD`.
- Produces (in `tools/unit_lookup.py`):
  - `General = namedtuple("General", "template side label short")`; `generals(chaos) -> list[General]`: the
    PlayerTemplates with `PlayableSide = Yes`, in INI order. `label` = Chaos's DisplayName text (`_clean`) with a
    final `" General"` dropped, then `f" ({short})"`; `short = short_name(side)`.
  - `short_name(side: str) -> str`: `"America"` → `"USA"`, `"China"` → `"China"`, `"GLA"` → `"GLA"`; otherwise the
    prefix America/China/GLA and the suffix General dropped and CamelCase split: `"ChinaTankGeneral"` → `"Tank"`,
    `"AmericaSuperWeaponGeneral"` → `"Super Weapon"`, `"ChinaSpecialWeaponsGeneral"` → `"Special Weapons"`.
  - `Build = namedtuple("Build", "obj button builder")`; `buildable(chaos, general) -> dict[str, list[Build]]`: key
    the made object's INI name; the walk of the spec's "Who can build what" (start `StartingBuilding` and every
    `StartingUnitN`; any field whose key starts with `CommandSet`, in the object's lines or its modules; a button
    counts when its `Command` is in `cn.BUILD`, it has an `Object`, and it has a name and a picture as `cn.collect`
    requires). Raises `ValueError` naming the general when it has no `StartingBuilding`, and naming the button when
    its `Object` is not in the INI.
  - `needs_text(chaos, obj) -> str | None`: `Prerequisites` as shown: each `Object =` line one requirement, its
    names alternatives joined with `" or "` (by `cn._object_name`; an alternative with no name left out), each
    `Science =` line the science's DisplayName text; requirements joined with `" + "`; None when nothing is left.

- [ ] **Step 1: Write the failing tests** with a fake INI in the test file (`chaos = cn.Chaos.__new__(cn.Chaos)`,
  `chaos.ini = cn.parse_ini([WALK_INI])`, `chaos.strings = {...}`, as `_fake_units` does). The INI holds: playable
  `FactionChinaTankGeneral` (Side ChinaTankGeneral, StartingBuilding TankCC, StartingUnit0 TankDozer) and `FactionGLA`
  (Side GLA, StartingBuilding GLACC, StartingUnit0 GLAWorker); unplayable `FactionCivilian`; TankCC and GLACC have no
  CommandSet; the dozer builds TankFactory; TankFactory builds TankA, SharedTruck, StubObj (`BuildVariations = TankA`)
  and, through a button with no name string, HiddenThing; GLAWorker builds GLABarracks, which builds SharedTruck;
  TankA has a `Behavior = CommandSetUpgrade` module whose `CommandSet` holds a button building Drone. Every button has
  `ButtonImage = Pic` (one `MappedImage Pic` block) and a TextLabel string, except HiddenThing's. TankA's
  `Prerequisites` are `Object = TankFactory OtherFactory` and `Science = SCIENCE_X`; TankFactory, OtherFactory and
  `Science SCIENCE_X` have DisplayName strings "Tank Factory", "Other Factory", "Science X"; the two templates'
  DisplayName strings are "China Matryoshka-Tank General" and "GLA GLA General".

  ```python
  def test_generals(self):
      self.assertEqual([(g.side, g.label, g.short) for g in ul.generals(self.chaos)],
                       [("ChinaTankGeneral", "China Matryoshka-Tank (Tank)", "Tank"), ("GLA", "GLA GLA (GLA)", "GLA")])
  def test_short_name(self):
      for side, want in (("America", "USA"), ("ChinaTankGeneral", "Tank"), ("AmericaSuperWeaponGeneral", "Super Weapon"),
                         ("ChinaSpecialWeaponsGeneral", "Special Weapons"), ("GLAToxinGeneral", "Toxin")):
          self.assertEqual(ul.short_name(side), want)
  def test_walk(self):
      tank, gla = ul.generals(self.chaos)
      self.assertEqual(sorted(ul.buildable(self.chaos, tank)), ["Drone", "SharedTruck", "StubObj", "TankA", "TankFactory"])
      self.assertEqual(sorted(ul.buildable(self.chaos, gla)), ["GLABarracks", "SharedTruck"])
      self.assertEqual([b.builder for b in ul.buildable(self.chaos, gla)["SharedTruck"]], ["GLABarracks"])
  def test_needs(self):
      self.assertEqual(ul.needs_text(self.chaos, "TankA"), "Tank Factory or Other Factory + Science X")
      self.assertIsNone(ul.needs_text(self.chaos, "SharedTruck"))
  def test_missing_start_raises(self): ...   # a playable template without StartingBuilding -> ValueError naming it
  def test_missing_object_raises(self): ...  # a reached button whose Object is not in the INI -> ValueError naming it
  ```
  Plus a real-Chaos class (`@unittest.skipUnless(HAVE_CHAOS, ...)`): 15 generals; `Salv_GLAInfantryAngryMan` is
  buildable by `GLASalvageGeneral` only, from `Salv_GLABarracks`, and its `needs_text` names the Palace.

- [ ] **Step 2: Run to see them fail**

  Run: `python -I -m unittest tests.test_unit_lookup -v`
  Expected: `ModuleNotFoundError: No module named 'tools.unit_lookup'`.

- [ ] **Step 3: Implement the interfaces above in `tools/unit_lookup.py`**

- [ ] **Step 4: Run to see them pass**

  Run: `python -I -m unittest tests.test_unit_lookup -v`
  Expected: OK.

- [ ] **Step 5: Commit**

  ```bash
  git add tools/unit_lookup.py tests/test_unit_lookup.py
  git commit -m "Unit Lookup: playable generals, who builds what, what it needs"
  ```

### Task 4: Armor and the ranking

**Files:**
- Modify: `tools/unit_lookup.py`
- Test: `tests/test_unit_lookup.py`

**Interfaces:**
- Consumes: `cn.target_hits`, `cn.Hit`, `cn.HIT_AIR`, `cn.HIT_GROUND`, `cn.TARGETS`, `cn._first`, Task 3's
  `buildable`; in the tests, `from tests.test_cameo_names import DAMAGE_INI, FLAME_INI, _armed, _fake_units` and
  attackers made with `ul.attacker(chaos, "UCannon", "Cannon")` (also UFlamer, UJet, UAirBurst).
- Produces:
  - `LABELS: dict[str, str]`: damage type → short word. At least: EXPLOSION "Explosive", ARMOR_PIERCING "AP",
    SMALL_ARMS "Guns", GATTLING "Gattling", FLAME "Flame", POISON "Poison", COMANCHE_VULCAN "Vulcan",
    INFANTRY_MISSILE "Missile", SNIPER "Sniper", JET_MISSILES "Jet missile", PARTICLE_BEAM "Beam", LASER "Laser",
    AURORA_BOMB "Aurora bomb", MOLOTOV_COCKTAIL "Molotov", MELEE "Melee", RADIATION "Radiation",
    STEALTHJET_MISSILES "Stealth missile", MICROWAVE "Microwave", LAND_MINE "Mine", UNRESISTABLE "Unresistable",
    KILL_GARRISONED "Garrison clear", CRUSH "Crush". A dealt type missing from LABELS raises `ValueError` naming it.
  - `armor_table(chaos, obj) -> dict[str, float]`: the Armor of the object's ArmorSet with `Conditions = None` or no
    Conditions (own, else parent; a build stub: its first variation), as `{TYPE: coefficient}` (`"20%"` → 0.2) plus
    `"DEFAULT"` when given; `{}` without armor.
  - `coefficient(table, kind) -> float`: `table.get(kind, table.get("DEFAULT", 1.0))`.
  - `target_class(chaos, obj) -> int`: `cn.HIT_AIR` when KindOf has AIRCRAFT, else `cn.HIT_GROUND`.
  - `Attacker = namedtuple("Attacker", "obj name cost hits")`, `hits = {cn.HIT_GROUND: [Hit], cn.HIT_AIR: [Hit]}`
    (a build stub: its first variation's); `attacker(chaos, obj, name) -> Attacker`.
  - `Pick = namedtuple("Pick", "obj name value cost")`; `rank(attackers, table, t) -> tuple[list[Pick],
    list[Pick]]`: per attacker, `per_second = Σ h.per_second·h.count·coefficient(table, h.kind)` over hits with a
    per second, `per_trip = Σ h.per_trip·h.count·coefficient(...)` over the others. `per_second > 0` → first list,
    else `per_trip > 0` → second list. `value = int(score + 0.5)`; each list sorted by score high to low, then cost,
    then name. Full lists: the caller slices (units `[:5]` and `[:3]`, defenses first list `[:3]`).
  - `armor_lines(table, dealt: set[str], crushable: bool) -> tuple[list[tuple[str, int]], list[tuple[str, int]]]`:
    for each type in `dealt` (plus CRUSH when `crushable`) its `coefficient(table, type)` as a whole percent; "Takes
    extra" up to 3 `(label, percent)` above 100 highest first, "Shrugs off" up to 3 at or below 50 lowest first, ties
    by label; both empty means the card shows "Normal armor".
  - `crushable(chaos, obj, top_crusher: int) -> bool`: the object's `CrushableLevel` (engine default 255, can't be
    crushed; check `ThingTemplate.cpp` in TheSuperHackers' GeneralsGameCode) is below `top_crusher`, the highest
    `CrusherLevel` of any object some playable general can build (engine default 0).

- [ ] **Step 1: Write the failing tests** (fake INI: armors `Tough` with `Armor = DEFAULT 50%` and `Armor = SNIPER
  170%`, `Soft` with `Armor = FLAME 200%`; a jet target with KindOf AIRCRAFT; attackers reuse Task 2's weapon shapes)

  ```python
  def test_armor_table_and_coefficient(self):
      t = ul.armor_table(self.chaos, "ToughGuy")
      self.assertEqual((ul.coefficient(t, "SNIPER"), ul.coefficient(t, "FLAME")), (1.7, 0.5))
      self.assertEqual(ul.coefficient(ul.armor_table(self.chaos, "Naked"), "FLAME"), 1.0)
  def test_rank_orders_by_armor(self):     # a flamer beats a bigger cannon on Soft armor
      main, trip = ul.rank([self.cannon, self.flamer, self.jet], ul.armor_table(self.chaos, "SoftGuy"), cn.HIT_GROUND)
      self.assertEqual([p.obj for p in main], ["UFlamer", "UCannon"])
      self.assertEqual([(p.obj, p.value) for p in trip], [("UJet", 400)])
  def test_air_target_needs_air_hits(self):
      main, _ = ul.rank([self.cannon, self.airgun], {}, cn.HIT_AIR)
      self.assertEqual([p.obj for p in main], ["UAirBurst"])
  def test_tie_cheaper_first(self): ...    # two equal scores: lower cost first
  def test_nothing_can_hit(self):
      self.assertEqual(ul.rank([self.cannon], {}, cn.HIT_AIR), ([], []))
  def test_armor_lines(self):
      self.assertEqual(ul.armor_lines(ul.armor_table(self.chaos, "ToughGuy"), {"SNIPER", "FLAME", "GATTLING"}, False),
                       ([("Sniper", 170)], [("Flame", 50), ("Gattling", 50)]))
      self.assertEqual(ul.armor_lines({}, {"FLAME"}, False), ([], []))
  def test_unknown_damage_type_raises(self): ...   # a dealt type not in LABELS
  def test_same_name_two_cards(self): ...  # Review Focus: two objects named alike stay two Attackers/keys
  ```
  Real-Chaos test: Disgruntled Civilian's `armor_lines` has `("Sniper", 170)` in Takes extra and its first Shrugs off
  entry is at 10 % or less (its armor: Beam 5 %, Missile 6 %, AP 10 %); for every general and a sample of 20 targets, every Pick's object is in that general's
  `buildable`, scores never rise down a list, and an AIRCRAFT target's picks all have air hits.

- [ ] **Step 2: Run to see them fail**

  Run: `python -I -m unittest tests.test_unit_lookup -v`
  Expected: the new tests fail with `AttributeError` on `ul.armor_table` etc.

- [ ] **Step 3: Implement the interfaces above**

- [ ] **Step 4: Run to see them pass**

  Run: `python -I -m unittest tests.test_unit_lookup -v`
  Expected: OK.

- [ ] **Step 5: Commit**

  ```bash
  git add tools/unit_lookup.py tests/test_unit_lookup.py
  git commit -m "Unit Lookup: armor lines and the Your best / Hit and run ranking"
  ```

### Task 5: Cards, the page and the build script

**Files:**
- Modify: `tools/unit_lookup.py`
- Create: `tools/unit_lookup_page.html` (LF; the whole page with one marker line where the JSON goes)
- Create: `build_unit_lookup.py` (CRLF; same `--chaos` / `--game` defaults as `build_cameo_names.py`, plus `--out`
  default `dist\unit-lookup.html`)
- Test: `tests/test_unit_lookup.py`

**Interfaces:**
- Consumes: Tasks 3 and 4; `cn.numbers_lines`, `cn.str_entries`, `Chaos.generals_str()` (Chaos's original
  Generals.str, not Tooltip Marks' copy).
- Produces:
  - `chaos_says(text: str) -> list[str]`: from one Generals.str tooltip text, the lines (split at the `\n` escapes,
    stripped) that start with `Strong vs` or `Weak vs` (any case, dot or not), as Chaos wrote them.
  - `build_data(chaos) -> dict`: JSON-ready data: the generals (template, side, label, short) and one card per
    object reached by any general (id unique per object; name = the build button's name as `cn.collect` shows it, the
    first button reaching the object; kind; builders per general with building names joined by " or ", cost, needs; `numbers_lines`; armor lines; Chaos says; for each general the index of its shared "Your best" /
    "Hit and run" / defenses lists, which are shared between cards with the same armor table and target class).
    Counts for the build printout: generals, cards, skipped hidden buttons.
  - `page_html(data) -> str`: the template with the data as `json.dumps(data, ensure_ascii=True)` with every `</`
    written `<\/`, inside `<script type="application/json" id="data">`.
  - `build_unit_lookup.py` `build(chaos_dir, game_dir, out_path) -> dict` (the counts), `main()` printing the counts,
    the file size and the full output path.
- Page behaviour (spec "The page"): general picker (label; remembered in `localStorage` key `unitLookup.general`
  and in the address `#g=<side>`, address first, each storage call in try/catch); search box (every typed word in
  the name or a builder's short name, case-insensitive, rows show name + builders' short names, earlier match first,
  then name, at most 50 rows, "No unit matches" when none, a hint when empty); tapping a row sets `#g=<side>&u=<id>`
  so the phone's back button returns to the list with the search text still there; the card as in the spec sketch,
  "Your best" heading with the picked general's short name, "Nothing of yours can hit it" when both lists are empty,
  "Pick your general at the top" when none is picked, "Fastest damage, as built" under the heading, "Normal armor"
  when both armor lines are empty. Every text goes in through `textContent`. Dark theme, system fonts, 18 px base
  text, rows at least 44 px high, no horizontal scroll at 320 px.

- [ ] **Step 1: Write the failing tests**

  ```python
  def test_chaos_says(self):
      text = r"Hyper-Sonic Bomber.\n Armed with a precision bomb.\n \n Strong vs. Structures \n Weak vs. Fighters, Anti-Air Units"
      self.assertEqual(ul.chaos_says(text), ["Strong vs. Structures", "Weak vs. Fighters, Anti-Air Units"])
      self.assertEqual(ul.chaos_says("Just a unit."), [])
  def test_page_is_offline(self):
      html = ul.page_html(ul.build_data(self.chaos))
      self.assertNotRegex(html, r"(?i)(https?:)?//[a-z0-9.-]+\.[a-z]{2,}/")   # no external address
      self.assertNotRegex(html, r"(?i)<(link|img|iframe)\b")
  def test_data_is_text_safe(self):   # Review Focus: a name with < & " survives as data
      html = ul.page_html({"generals": [], "cards": [{"name": '<b>"x"&</script>'}]})
      self.assertNotIn("</script>\"", html)
      block = re.search(r'id="data">(.*?)</script>', html, re.S).group(1)
      self.assertEqual(json.loads(block)["cards"][0]["name"], '<b>"x"&</script>')
  def test_every_card_has_a_unique_id_and_a_name(self): ...
  ```
  Real-Chaos test: `build_data` on real Chaos has 15 generals, the Disgruntled Civilian card's builders are
  `GLASalvageGeneral` only with cost 2500, its numbers lines equal `cn.numbers_lines(chaos,
  "Salv_GLAInfantryAngryMan")`, and the HTML is under 1,000,000 bytes.

- [ ] **Step 2: Run to see them fail**

  Run: `python -I -m unittest tests.test_unit_lookup -v`
  Expected: the new tests fail with `AttributeError` on `ul.chaos_says` etc.

- [ ] **Step 3: Implement `chaos_says`, `build_data`, `page_html`, the template and `build_unit_lookup.py`**

- [ ] **Step 4: Run the whole suite**

  Run: `python -I -m unittest discover -s tests -t .`
  Expected: OK.

- [ ] **Step 5: Build it for real**

  Run: `python -I build_unit_lookup.py`
  Expected: prints 15 generals, about 740 cards, the size (under 1 MB) and the path of `dist\unit-lookup.html`.

- [ ] **Step 6: Commit**

  ```bash
  git add tools/unit_lookup.py tools/unit_lookup_page.html build_unit_lookup.py tests/test_unit_lookup.py
  git commit -m "Unit Lookup: cards, the offline page and its build script"
  ```

### Task 6: Browser check, docs and hand-over

**Files:**
- Create: `docs/unit-lookup.md` (LF)
- Modify: `README.md` (one row under the add-ons table, "Unit Lookup page", not an add-on; a build line in the Build
  block)

**Interfaces:**
- Consumes: `dist\unit-lookup.html` from Task 5; the phone answer from Task 1's ledger.

- [ ] **Step 1: Check the page in a phone-sized browser**

  Open `dist\unit-lookup.html` with the Playwright browser tools at 360 x 800. Check, with a screenshot each: pick
  "Tank"; type `crus` and see Crusader and Laser Crusader; open Crusader and see its numbers, "Your best" with up to
  5 rows, armor lines and Chaos says; back returns to the list with `crus` still typed; reload keeps the general; a
  jet's card (Raptor) under a general with no anti-air reachable shows its lists or "Nothing of yours can hit it";
  type `zzzz` and see "No unit matches"; no horizontal scrollbar; no console errors.
  Expected: all pass. Fix anything that does not in `tools/unit_lookup_page.html` or `tools/unit_lookup.py`, rerun
  the suite, commit.

- [ ] **Step 2: Write `docs/unit-lookup.md` and the README row**

  How to build (`python -I build_unit_lookup.py`), how to get the file onto the phone (copy it, open from Files with
  Chrome, add to home screen; copy again after each rebuild), what the card shows, its limits (as built, no splash /
  stealth / range in the order, base armor only), what Task 1 found about remembering the general, and that iPhone
  needs hosting later (Cloudflare Pages is public unless Cloudflare Access is put in front). Rebuild after every
  Chaos update.

- [ ] **Step 3: Run the whole suite**

  Run: `python -I -m unittest discover -s tests -t .`
  Expected: OK.

- [ ] **Step 4: Commit**

  ```bash
  git add docs/unit-lookup.md README.md
  git commit -m "Unit Lookup: guide and README row"
  ```

- [ ] **Step 5: Hand the page to the user**

  Give the full path of `dist\unit-lookup.html` and the phone steps; ask them to try it in a match. Merge and push
  only when they say so.
