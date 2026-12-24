---
version: 1
slug: "tools-chaos-desk-app-ui-index-html"
primary_target: "tools/chaos_desk_app/ui/index.html"
related_targets: ["tools/chaos_desk_app/ui/app.js","tools/chaos_desk_app/ui/style.css"]
---

# Field Desk launcher page

Scope: `tools/chaos_desk_app/ui/` (index.html, app.js, style.css, sample.js, fonts). Its own surface: PRODUCT.md and
DESIGN.md describe the Unit Lookup phone page and are not this page's authority.

Mode: Operate. Audience: one player on a Windows laptop (2560 x 1600), opening the window for under a minute before a
dark fullscreen game. Jobs in order: see what will start and press Play; switch an add-on, Build, Play; change a game
setting, Play.

Constraints: page only; every row and function stays; no change to what a click saves; fonts offline; no game picture
in the repository (cut into a local cache at run time); window 1300 x 900 up to the full screen; keyboard and visible
focus; body text 4.5:1.

Source of the direction: `docs/superpowers/specs/2026-12-24-field-desk-new-look-brief.md`; chosen sketch
`.impeccable/mocks/decision/canon.html` (picture `previews/field-desk-look-3-the-usual.png`).

Not built: Maps and Saves pages (examples of growth in the sketch only).

## Direction contract

**THESIS:** The game-store launcher played straight: the picked mod's own picture fills the panel and one bar at the
bottom always says what Play will start. It refuses the settings-sheet look, where a launcher reads as a form.

**OWN-WORLD:** Near-black blue-grey grounds (#0d1014 bars, #12161c page, #161b22 library, #1c232d / #2a3442 panels and
lines), text #e6e9ee / #aab3c0 / #8b95a3, one action blue #3b82f6, green #34c06b only for "on", amber only for
"waiting". Roboto in 400 / 500 / 700 / 900, bundled. 6px corners, hairline borders, no glow, no glass.

**STORY:** The player sees which mod, how many add-ons and which build will start, reads whether everything is built,
and presses Play; a change is one switch, Build, Play.

**FIRST VIEWPORT:** Top bar 56px (name, Library, build line, gear). Left library 264px with a small picture per mod.
Right: the mod's picture as a hero behind its 60px name and one line of facts, tabs Add-ons / In this mod, the add-on
list. Bottom bar 88px on every page: Play at the left edge of the content column, the summary line, Build, Vanguard's
launcher.

**FORM:** seed: none (pinned) "The usual": a dark game-store launcher, big picture of the mod, Play bar at the bottom,
settings behind a gear, picked by the user from the decision page.

**FINISH:** "unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance"

Open decision: DESIGN.md is not rewritten for this surface (it belongs to Unit Lookup); the system is recorded here and
in `docs/chaos-desk.md`.
