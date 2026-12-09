---
version: 1
slug: "tools-unit-lookup-page-html"
primary_target: "tools/unit_lookup_page.html"
related_targets: ["tools/unit_lookup.py"]
---

## Scope

Unit Lookup phone page: `tools/unit_lookup_page.html` (template), data from `tools/unit_lookup.py`, built by `build_unit_lookup.py` into `dist/unit-lookup.html`. Mode: Operate. One player, Android phone in hand mid-match: type a few letters, tap the picture, read what kills it.

Constraints: one offline file, no network; text goes in through textContent; Chaos data never committed; pictures are the game's own build-button pictures (WebP, about 1.7 MB accepted).

## Direction contract

THESIS: Know the enemy on sight. Each card is a vehicle recognition card: the game's button picture and name first, then which of your units kills it, then the specs. It refuses the wiki infobox (label/value table, blue links) and the one-color stat paragraph the page had.

OWN-WORLD: Field-green card stock (#171c15 ground, #26301f card, #3a4630 rules), pale ink #dfe3d6, khaki #b9ad86 labels. Signal orange #ff7a1a only for killing it (the kill block, the weak spot). Weapon lines say what they hit as outlined tags: Ground in land green #a8cf6a, Air in sky #7fb2e5 (sand was tried and read as one more khaki label). Armor it shrugs off in muted red #ec8676 (#e0705f fell just under 4.5:1 on the card). Rajdhani Bold (embedded Latin subset) for names and every number; the system sans for words. Flat panels, 4px corners, no shadows or glows. The kill block is a full orange-bordered panel under a solid orange title band.

STORY: The player sees an enemy unit, types three letters, taps the picture they recognise, and reads the top row of Kill it with: which of their units, how much damage a second, what it costs. Tapping that row opens that unit's own card. Specs and armor confirm. Chaos's own lines and who fields it close the card.

FIRST VIEWPORT (390x844): a sticky header holds the Me picker and the search field (orange underline). The card opens with a 150x120 picture on the left; to its right, the name in 30px Rajdhani, then side + kind, building and cost. Directly below sits the Kill it with block: up to five Your best rows, then the Hit and run and Your defenses groups (up to three rows each), every row a 50x40 picture, the name, the damage number at 26px Rajdhani with a small khaki unit, and the cost. On a full kill list the block ends at the fold and the spec grid follows; on shorter lists the spec grid's first row reaches the fold. Kill rows keep their 52px height rather than shrink to fit. Primary action: the search field, then a result row.

FORM: Cold War vehicle recognition card / field-manual spotter guide, position 1 on my ordered list (the pick card), seed:d40c7dfc7366e62e. Signature interaction: a kill row opens that unit's own card (chain recognition). Motion grammar: none on entry; rows answer a press with a tint only.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance

## Unit Wiki (2026-12-09)

User's ask: a wiki entry for every unit, with sight and map-reveal range and every range that matters. The quick card's top stays as it was; the wiki is a fold under Fielded by, so the recognition-card thesis holds mid-match and the wiki-infobox look only appears when asked for.

- **📖 Full details**: a full-width 48px toggle with a chevron on a line rule; opens a fold of parts (📏 Ranges, ⚔️ Weapons, 🛡️ Armor, 🏭 Production, 🚚 Body), each a 16px bold heading with its emoji, then the same spec cells (three to a row) and outlined pills/chips as the card. Links are outlined pills with a khaki `›`. The fold is an address step (`w=1`), so Back closes it first.
- **📏 Ranges explained** and **📚 Browse**: two 44px emoji buttons on the header's first row beside the Me picker; the current one gets a 2px orange underline (interaction signal). They open a view in the main column: Back, a 26px Rajdhani heading, then text (Ranges) or result rows grouped by kind with khaki group heads (Browse).
- Weapon rows say who fires when it is not the unit (`Turret · Primary`, `Stinger Soldier ×3 · Secondary`); dummy 0-damage weapons are left out; a random build stub (Black Market Tank) shows one plain line instead of a variation's numbers (2026-12-09 audit, screenshots `.impeccable/review/ds-*.png`).
- Armor in Full details: chips only for types away from 100% (orange above, red at 50% or less); the 100% types sit on one khaki line, so the part is not a wall of chips.
- Checked 2026-12-09 at 320 and 360 wide (3x): no sideways scroll on any of the 735 cards with Full details open, no page errors. Screenshots: `.impeccable/review/wiki-*.png` (local only).

## Open

- Sides: no faction colors on text or surfaces; since 2026-12-04 (user's ask: flags first, then the game's logos) each general carries its own lobby badge from Chaos and a card's side pill the side's crest; since 2026-12-05 the badges are HD (redrawn by tools/game_logos.py, user's ask). Emoji before every label, also the user's ask; pill icons stay drawn SVG.
