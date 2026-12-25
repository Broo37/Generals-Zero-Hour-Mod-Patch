# Field Desk Settings Page Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move the global settings (Graphics, Game screen, Vanguard patches) off the mod's sheet onto their own
Settings page, with a Mods / Settings switch at the top of the window.

**Architecture:** Page only. `index.html` gets two page containers and the switch; `app.js` keeps which page and
which settings section is open in two variables and shows / hides containers; the draw functions and every Api call
stay as they are. No Python change.

**Tech Stack:** plain HTML/CSS/JS in `tools/chaos_desk_app/ui/`.

**Spec:** `docs/superpowers/specs/2026-12-24-field-desk-settings-page-design.md` (written in the main checkout; copy
it and this plan onto branch `vanguard-mods-list` in Task 1 and commit them there).

**Where:** worktree `.claude\worktrees\vanguard-mods-list`, on top of a962c3a or later. No new worktree; any worktree
ever needed goes under `<project>\.claude\worktrees\` only. Search with `rg`, never `grep`.

## Global Constraints

- No change to `tools/chaos_desk.py`, `tools/chaos_desk_app/app.py`, the state's shape, or any saved file.
- Every existing element id that `app.js` draws into keeps its id (only its parent changes).
- Never start the game or press Play / Apply in the real window; ask the user first.
- Tests: `python -I -u -m unittest discover -s tests -t . -p "test_chaos_desk*.py"`; expected 120 OK, unchanged.
- Commit messages start with `Field Desk:` and end with the session's attribution lines; no push.

## Review Focus

1. The half-second state poll redraws the page: the open page and section must survive it (no jump back to Mods).
2. Picking another mod while on Settings is impossible (the list is on Mods), but the state can still change the mod
   (a mod folder vanished): Settings must keep drawing.
3. `state.graphics` is `null` (settings folder not found): the Graphics section says so instead of an empty panel.
4. An error message from a click on Settings shows on Settings (the message bar is shared, above both pages).
5. Keyboard: Tab reaches the page switch and the section list; the pressed one is announced (`aria-pressed`).

---

### Task 1: Two pages

**Files:**
- Modify: `tools/chaos_desk_app/ui/index.html`, `ui/app.js`, `ui/style.css`, `ui/sample.js` (only if a sample state
  is needed for Review Focus 3), `docs/chaos-desk.md`
- Create: `previews/field-desk-settings-page.png`; the spec and this plan under `docs/superpowers/`

**Interfaces:**
- Consumes: the existing draw functions and state. Produces nothing for Python.

Structure (ids in backticks are new; everything else keeps its id):

- Header: after `<h1>`, a `<div class="pages">` with two buttons `page-mods` ("Mods") and `page-settings`
  ("Settings"), `aria-pressed` on the open one. `page-mods` carries a dot (`<span class="dot" id="mods-dot">`) shown
  while `state.pending` is true and the Settings page is open.
- `<main>` holds two containers: `mods-page` (the existing `<nav class="mods">` and a sheet with the title,
  `chaos-only` and `contents`) and `settings-page` (a `<nav class="sections">` with buttons `section-graphics`
  "Graphics", `section-screen` "Game screen", `section-patches` "Patches"; and a sheet with three containers
  `settings-graphics`, `settings-screen`, `settings-patches`).
- `settings-graphics` = the existing `graphics-box` content, caption "Vanguard's own settings"; when
  `state.graphics` is `null`, the line "The game's settings folder was not found."
- `settings-screen` = everything now between the "Game screen" heading and `contents` (hud, hud-bar, example,
  picture, rings, strike-seconds, hotkeys, hotkey-corner, zoom-height, recorder, font, fonts, names, name-size),
  caption "Our build's extras".
- `settings-patches` = the "Vanguard patches" heading and `patches`.
- The two `<p class="owner">` lines are removed.
- Footer: button `settings` keeps its id and its click (opens Vanguard's launcher); its text becomes "Vanguard's
  launcher" and the caption "Sound, keys, updates".
- `app.js`: `var page = "mods", section = "graphics";` set by the buttons; one function `showPage()` sets `hidden`
  on the containers and `aria-pressed` on the buttons, called from the click handlers and at the end of the state
  draw. Nothing else in the draw functions changes.

- [ ] **Step 1: Copy the spec and this plan into the worktree's `docs/superpowers/`.**
- [ ] **Step 2: Restructure `index.html`, add `showPage()` and the styles** (the switch and the section list in the
  page's olive / khaki / brass look; the pressed button clearly marked; visible focus).
- [ ] **Step 3: Open `ui/index.html` in a browser** with the sample data: plain, `?state=pending`, `?state=fullscreen`,
  `?state=upscaled`. Expected: opens on Mods with only the mod list, Add-ons and "In this mod"; Settings shows
  Graphics; the section list switches to Game screen and Patches; a click on a setting keeps page and section; with
  `?state=pending` on Settings the Mods button shows the dot; Tab reaches the switch and the section list; no console
  error. Leave the page open on Settings for five seconds: it does not jump to Mods.
- [ ] **Step 4: Save a screenshot** of the Settings page to `previews/field-desk-settings-page.png`.
- [ ] **Step 5: `docs/chaos-desk.md`**: a section "Mods and Settings pages (2026-12-24)" (what is on which page, the
  renamed footer button, "page checked with sample data only") with the spec's four user checks; fix older lines
  that place a box "under Ours / From Vanguard".
- [ ] **Step 6: Run the launcher tests.** Expected: 120 OK.
- [ ] **Step 7: Commit** `Field Desk: settings on their own page, apart from the mods`.

After the commit: tell the user it is built and not seen in the real window, and give them the four checks.
