# Cameo Names render views: a 6-view sheet per unit (short design)

Date: 2026-12-21. Follow-up to `2026-12-21-cameo-names-real-model-art-design.md` (merged + pushed adbe589).

## Why

User: "on render, is only one side of unit available bro?" and, after a scratch demo of six angles, "add view so it
will add more knowledge about unit bro, for more info to generate the unit icon/image". `render_unit.py` draws only
the button angle (front-left, 45 degrees down), so Codex never saw a unit's back or far side and guessed them (the
Walking Stuka's far rocket frames, the Command Tank's rear grille). More views = more knowledge for the next redraw.

## Goals / non-goals / anti-goals

- Goal: `render_unit.py ... --views` also writes `<name>_views.png`: 6 labelled views of the same parts the button
  picture uses (the game's hidden parts already left out). Works with named Objects and with `--own-art`.
- Goal: future Codex redraw briefs pass that sheet as an extra reference picture (Codex takes 5 references: render,
  views sheet, installed picture, shared picture, 1 style picture).
- Non-goals: animation or soldier poses (still the T-pose), changing the button-angle picture, redrawing anything
  now, any change to the game or the add-on builds.
- Anti-goal: a label that names the wrong side (the scratch demo had two swapped): Codex would draw the back as the
  front. Labels must be checked against the camera code by a test.

## Approaches

- A. Views sheet (`--views`, 6 views in one PNG) — **picked by the user** ("Add a views sheet"): one file per unit,
  easy to hand to Codex within its 5-reference limit.
- B. `--angle <deg>` only: one picture at any angle; more files, the user or Claude must know which angles matter.
- C. Not now: keep the one angle.

## The design (approved 2026-12-21: "Approve, plan it")

- Views, 3 x 2, each 600 x 480 on the usual grey, label above each (Pillow's built-in font, no Windows font):
  `front-left` (azimuth 35, elevation 45 = the button angle), `back-left` (125, 45), `back-right` (215, 45),
  `front-right` (305, 45), `left side, low` (90, 15), `top` (35, 89; 90 makes the camera maths degenerate).
- Which side faces the camera follows from `render`'s camera (camera direction (cos e cos a, cos e sin a, sin e))
  and the W3D axes (+X = the unit's front, +Y = its left: the Command Tank's barrel is at +X). A test checks every
  label against that geometry; the existing Command Tank test already pins the barrel at +X.
- Each view is framed on its own (centred, 90 % x 88 %), so sizes are not comparable between views; fine for shape.
- Cost: 6 renders per unit (about 15 s), all 17 own-art units about 4 minutes; one python at a time.
- Docs: `docs/cameo-names-install.md` "Real-model pictures" tool line gains `--views` and the brief rule; README
  sentence mentions the sheet.

## Left to the builder

Where the view table and the sheet function live (`tools/w3d_render.py` next to `render` is the natural home), the
label strip height and font size, test names.
