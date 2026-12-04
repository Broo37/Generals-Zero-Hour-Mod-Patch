# Product

<!-- impeccable:product-schema 1 -->

This record covers the Unit Lookup page, the project's only web surface. The rest of the project is game add-ons
(`.gib` archives and an `.asi` file) with no web interface.

## Platform

web

## Users

One player: the repository's owner, playing C&C Generals Zero Hour with the Shockwave Chaos v49 mod on a Windows
laptop, in fullscreen, mostly against the AI (Generals Challenge missions, skirmish). Mid-match they pick up their
Android phone, look something up, and put it down again; the phone is held in the hand, not on a stand.

The job: an enemy unit just appeared on the map. Name it, see what it is, and see which of their own general's units
beat it, in a few seconds, then get back to the game. A second job is checking their own units the same way.

Reported problems with the first version (2026-12-03): everything is one color, the numbers blend into the words, and
there is too much text to find the line they need.

## Product Purpose

One offline web page, a single HTML file built from the player's installed Chaos v49 files, opened on the phone while
playing so the player never has to alt-tab out of the fullscreen game (alt-tab in fullscreen has crashed the game).
Type part of a unit's or building's name, tap it, and read its card. Success: the answer to "what is this and what of
mine beats it" in one glance at a phone held in the hand.

## Positioning

It is made from the player's own installed Chaos files by the same readers that write the in-game Cameo Names
tooltips, so its numbers match the game's tooltips exactly, and its "Your best" list is ranked for the general the
player picked (damage per second against the target's armor), not generic advice from a wiki.

## Operating Context

- Phone in hand, a quick look mid-match, then back to the keyboard and mouse.
- Android, Chrome, the file opened from the Files app; works with no network.
- The general is picked once and remembered (saved data, or the page address from a home-screen icon).
- Rebuilt with `python -I build_unit_lookup.py` after every Chaos update and copied to the phone again.

## Capabilities and Constraints

- Build: Python 3.14, standard library plus Pillow (already used by Cameo Names). `build_unit_lookup.py` reads Chaos
  through `tools/cameo_names.py` and `tools/unit_lookup.py` and fills the template `tools/unit_lookup_page.html`,
  writing `dist\unit-lookup.html`. Every number is computed at build time; the page only searches and shows.
- One self-contained file: no network requests, no external fonts, scripts or images; data embedded as JSON; text is
  set with `textContent` only (Chaos text is never treated as HTML).
- Pictures: the game's own button pictures (the art on the build bar), one per card. All 735 cards have one; 444 are
  distinct, most 60 x 48 pixels (some 120 x 96). Embedding them grows the page from about 0.7 MB to about 1.7 MB,
  which the player accepted.
- Card content (decided in the first version's design, 2026-12-03): the unit's own name plus its build button's name
  when different; who builds it (general and building); cost and what it needs; the tooltip numbers (HP, Speed, Power,
  Build time, then Range and Damage per shot [per second] for each target it can hit); Your best (5 units, damage per
  second as built), Hit and run (3, damage per trip), Your defenses (3); Takes extra / Shrugs off (armor); Chaos says
  (Chaos's own Strong vs. / Weak vs. lines).
- 15 playable generals, named Chaos's way plus the usual short name, e.g. "China Matryoshka-Tank (Tank)".
- Chaos's data (names, numbers, pictures) is never committed: `dist/` is git-ignored and the repository is public.
- Not in this version: iPhone (would need private hosting, e.g. Cloudflare Pages behind Cloudflare Access), per-map
  lists, upgrades and veterancy in the numbers.

## Brand Commitments

- Chaos's own names and spellings are kept as written, jokes included ("<<ANGRY M0B>>", "Gattling"); only stray dots,
  symbols and line-break codes are tidied.
- Not affiliated with EA, the Shockwave team or the Shockwave Chaos team.

## Evidence on Hand

- Real data: every card is built from the installed Chaos v49 (15 generals, 735 cards).
- The game's button pictures, read from Chaos and the game archives at build time.
- No testimonials, users beyond the owner, or published numbers exist; none may be invented.

## Product Principles

1. The answer comes first: what beats this unit must be found in one glance, before anything else on the card.
2. One source of truth: the page never disagrees with the game's own tooltips.
3. Recognition before reading: the player should know the unit by its in-game picture before reading its name.
4. Works anywhere with no network, from one file.

## Accessibility & Inclusion

Read at a glance on a phone held in one hand, mid-match: the key facts must stand out from the rest of the text without
careful reading.
