---
name: Unit Lookup
description: An offline phone card for Shockwave Chaos units, read mid-match; picture and name, then what of yours kills it.
colors:
  ground: "#171c15"
  card: "#26301f"
  line: "#3a4630"
  ink: "#dfe3d6"
  khaki: "#b9ad86"
  kill: "#ff7a1a"
  kill-ink: "#1b1206"
  kill-tint: "#33361d"
  kill-rule: "#6b4a22"
  land: "#a8cf6a"
  sky: "#7fb2e5"
  shrug: "#ec8676"
  picture-well: "#000000"
typography:
  display:
    fontFamily: "Rajdhani, Arial Narrow, sans-serif"
    fontSize: "30px"
    fontWeight: 700
    lineHeight: 1.05
  number:
    fontFamily: "Rajdhani, Arial Narrow, sans-serif"
    fontSize: "26px"
    fontWeight: 700
    lineHeight: 1.05
  number-sm:
    fontFamily: "Rajdhani, Arial Narrow, sans-serif"
    fontSize: "16px"
    fontWeight: 700
  title:
    fontFamily: "system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "18px"
    fontWeight: 700
    lineHeight: 1.2
  body:
    fontFamily: "system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.4
  label:
    fontFamily: "system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "13px"
    fontWeight: 600
    lineHeight: 1.3
  emoji:
    fontFamily: "Noto Color Emoji, Apple Color Emoji, Segoe UI Emoji, sans-serif"
    fontSize: "1.1em"
    fontWeight: 400
    lineHeight: 1
rounded:
  picture: "2px"
  tag: "3px"
  panel: "4px"
  pill: "13px"
spacing:
  xs: "4px"
  sm: "6px"
  md: "8px"
  inset: "10px"
  gutter: "12px"
  foot: "48px"
components:
  search-field:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.panel}"
    height: "46px"
    padding: "0 46px 0 38px"
  general-picker:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    rounded: "{rounded.panel}"
    height: "44px"
  result-row:
    textColor: "{colors.ink}"
    padding: "6px 4px"
    height: "62px"
  result-row-active:
    backgroundColor: "{colors.card}"
  unit-card:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    rounded: "{rounded.panel}"
    padding: "12px"
  kill-block:
    backgroundColor: "{colors.kill-tint}"
    textColor: "{colors.ink}"
    rounded: "{rounded.panel}"
  kill-band:
    backgroundColor: "{colors.kill}"
    textColor: "{colors.kill-ink}"
    typography: "{typography.title}"
    padding: "5px 10px 6px"
  kill-row:
    textColor: "{colors.ink}"
    typography: "{typography.number}"
    padding: "5px 8px 5px 10px"
    height: "52px"
  spec-cell:
    textColor: "{colors.ink}"
    typography: "{typography.number}"
    padding: "8px 12px 9px"
  pill-kind:
    backgroundColor: "{colors.line}"
    textColor: "{colors.ink}"
    rounded: "{rounded.pill}"
    padding: "2px 10px 2px 7px"
    height: "26px"
  pill-from:
    textColor: "{colors.ink}"
    rounded: "{rounded.pill}"
    padding: "2px 10px 2px 7px"
    height: "26px"
  tag-ground:
    textColor: "{colors.land}"
    rounded: "{rounded.tag}"
    padding: "3px 7px 4px"
  tag-air:
    textColor: "{colors.sky}"
    rounded: "{rounded.tag}"
    padding: "3px 7px 4px"
  chip-weak:
    textColor: "{colors.kill}"
    rounded: "{rounded.tag}"
    padding: "2px 8px"
  chip-shrug:
    textColor: "{colors.shrug}"
    rounded: "{rounded.tag}"
    padding: "2px 8px"
  chip-general:
    textColor: "{colors.ink}"
    rounded: "{rounded.tag}"
    padding: "2px 8px"
  button-pick:
    textColor: "{colors.ink}"
    rounded: "{rounded.panel}"
    height: "44px"
    padding: "0 14px"
  back-link:
    textColor: "{colors.khaki}"
    height: "44px"
    padding: "0 10px 0 2px"
---

# Design System: Unit Lookup

## Overview

**Creative North Star: "The Spotter's Recognition Card"**

The page is a Cold War vehicle recognition card from a field-manual spotter guide, held in one hand mid-match. Each card leads with the game's own build-button picture and the unit's name, then a single orange-framed block that answers what of yours kills it, then the specs in a ruled grid. Everything sits on field-green card stock: flat panels, thin rules, small corners, no shadows, no glow, no motion beyond a pressed row tinting.

Density is high but sorted by colour and face, not by size alone. Every number is set in a condensed bold display face so it separates from the words around it at a glance; every colour carries exactly one meaning, so a player can find "kill", "ground", "air" and "shrugs off" without reading. The mode is Operate: one dark theme, one column, thumb-sized targets, no decoration that does not answer a question.

The game's button pictures are content, not ornament. They are cut from the installed game archives at build time, embedded in the one offline file, and never committed.

**Key Characteristics:**
- Field-green ground with a lighter card panel and darker-than-card rules; one dark theme only.
- One signal colour (orange) reserved for killing it, plus the interaction signal (focus ring, caret, search underline, control hover).
- Rajdhani Bold for names and every number; the system sans for words.
- Flat: depth by tone steps and 1px rules, never shadows.
- Pictures on a black well at a fixed 5:4 ratio (60x48, 50x40, 150x120).
- A pressed row answers with a tint; nothing animates on entry.

## Colors

A muted field-green stock with pale ink and khaki labels, punctured by one hot signal orange and two cool target tags.

### Primary
- **Signal Orange** (kill): the colour of killing it. The Kill it with panel's 2px border and solid title band, its group subheads (Hit and run, Your defenses), the weak-spot chips and their 50% outline, the outlined Pick your general button. It doubles as the page's only interaction signal: focus rings, the text caret, the search field's underline, text selection (at 38%), and the hover colour of Back, Clear and the pick button.
- **Band Ink** (kill-ink): near-black brown text set on the solid orange band.
- **Kill Panel Olive** (kill-tint): the fill inside the kill block, a step warmer than the card so the block reads as one object.
- **Kill Rule Rust** (kill-rule): 1px dividers between kill rows and above group subheads, inside the orange panel only.

### Secondary
- **Land Green** (land): Ground target tags on weapon lines, with a 50% outline of itself.
- **Sky Blue** (sky): Air target tags on weapon lines, with a 50% outline of itself.

### Tertiary
- **Muted Red** (shrug): Shrugs off chips, armor the unit takes little or no damage from, with a 45% outline. Chosen over a brighter red for contrast on the card and so it never competes with the orange.

### Neutral
- **Field Ground** (ground): page background, sticky header fill, browser theme colour.
- **Card Stock** (card): the unit card panel, the search field and general picker fills, a result row's pressed and hover fill.
- **Rule Green** (line): 1px rules between rows, spec cells and card sections; the general chips' outline; scrollbar thumb.
- **Pale Ink** (ink): values, names and running text.
- **Khaki** (khaki): labels, units after numbers (/s, s, a trip), costs under kill rows, hints, placeholders, the Back link, secondary lines.
- **Picture Well** (picture-well): black behind every button picture, so a short-loading or letterboxed picture still reads as a picture slot.

### Named Rules
**The One Meaning Rule.** Each hue says one thing: orange is killing it (and where your finger is), land green is Ground, sky is Air, muted red is shrugs off, khaki is a label, ink is a value. A new element that needs colour takes one of these meanings or stays ink and khaki.

**The Badge, Not Colour Rule.** Generals and sides are marked by the game's own lobby badges, never by colouring text or surfaces. Each general's badge (Chaos's SideIconImage: a 24x22 tile, blue for the USA, orange for China, green for the GLA, with that general's symbol: a laser, a jet, a tank, a biohazard...) stands before its name in the picker, the result rows, the kill band's "as" and Fielded by; a card's side pill carries the side's crest (the game's 388 px faction logo: the USA's winged sword, China's dragon medal, the GLA's emblem). The game has the generals' badges only at 24x22, so they are redrawn sharp (tools/game_logos.py: the tile rebuilt from the game's colours; since 2026-12-06 each symbol is our own clean drawing in tools/badge_symbols.py, after the first re-cut came out blobby; the three base generals' badges are the side's real crest on the rebuilt tile), embedded at 96x88, shown 1.25em tall with 2px corners; their colours stay inside the picture, and orange and the target hues still never mark a side. No flag emoji (Windows shows them as the letters "US", "CN"); the phone's own general list shows text only, so it is grouped under USA, China and GLA. The user asked for flags, then for the game's own logos (2026-12-04); before that, sides carried no mark.

**The Emoji Label Rule.** Every label gets one emoji before it so it is found without reading: ⚔️ Kill it with, ✈️ Hit and run, 🏰 Your defenses, ❤️ HP, 💨 Speed, ⚡ Power, ⏱️ Build time, 📏 Range, 💥 Damage, ⏩ Per second, 👥 Inside, 🎯 Weak spot, 🛡️ Shrugs off, 💬 Chaos says, 🎖️ Fielded by, 🏷️ Build button, 🔒 Needs. The emoji is hidden from screen readers (the word says it) and set 1.1x the label size. Values, names and numbers never carry emoji. Emoji are the user's request (2026-12-04); the icons inside pills stay the drawn set.

**The Half-Strength Outline Rule.** Tags and chips are outlined, never filled: text in the full hue, a 1px border in the same hue at 45-50% opacity, transparent fill. The one filled shape is the kind pill, and its fill is a neutral tone step (rule green), not a colour.

## Typography

**Display Font:** Rajdhani Bold (with Arial Narrow, sans-serif), embedded as an 11 KB Latin-subset WOFF (OFL)
**Body Font:** the system sans (system-ui, -apple-system, Segoe UI, Roboto, sans-serif)
**Emoji Font:** the phone's own colour emoji (Noto Color Emoji on Android, with Apple Color Emoji and Segoe UI Emoji as fallbacks), weight 400, for the label emoji only (see The Emoji Label Rule)

**Character:** A squared, condensed technical face like stencilled spec plates for names and numbers, against the phone's own sans for everything that reads as words. The contrast of faces, not size alone, is what pulls the numbers out of the text.

### Hierarchy
- **Display** (700, 30px, 1.05; 26px under 360px wide): the unit's name on its card, balanced wrapping.
- **Number** (700, 26px, 1.05): spec values and kill-row damage; the card's cost uses the same face at 24px. A trailing unit (/s, s, x3, a trip) drops to 13px khaki body text beside it.
- **Number Small** (700, 16px): percentages inside armor chips.
- **Title** (700, 18px, 1.2): the Kill it with band heading, system sans on orange.
- **Body** (400, 16px, 1.4): running text and kill-row names; result-row names at 17px; the search field at 18px.
- **Label** (600, 13px): khaki section labels (Weak spot, Shrugs off, Chaos says, Fielded by, Inside); spec-cell labels are 12px regular khaki above the value. Sentence case throughout, never uppercase-tracked.

### Named Rules
**The Every Number Rule.** Every number on the page (cost, HP, range, damage, per second, percentages) is set in Rajdhani Bold. Words never are, except the unit's name.

**The Big Number, Small Unit Rule.** A value and its unit are split: the figure large in Rajdhani, the unit small in khaki body text after it.

## Layout

One column, capped at 640px and centred, with a 12px side gutter. A sticky header holds two stacked controls, the general picker and the search field, 8px apart, on the ground colour. The list view is a run of full-width rows; the card view is one panel with sections separated by 1px rules rather than gaps.

Inside the card: an identity block on a two-column grid (150px picture, then name, the identity pills, cost) with 12px padding and gap; the kill block inset 12px from the card edges; the spec values on a three-column grid of equal cells divided by rules; armor lines on a 104px label column (room for the emoji) beside wrapping chips. The rhythm is 12px at panel level, 10px inside the kill block, 8px and 6px between small items, 48px of foot space under the page.

Touch targets are at least 44px (picker, clear, back, pick button); result rows are 62px and kill rows 52px, and kill rows keep that height instead of shrinking to fit the fold. Under 360px wide the identity picture drops to 120x96, the name to 26px and spec-cell side padding to 8px. Nothing else changes with width.

## Elevation & Depth

Flat. There are no shadows, glows or blurs anywhere. Depth is a three-step tone ladder (ground, then card, then kill-tint inside the orange frame) plus 1px rules. The only overlay is the sticky header, which separates from scrolling content by its solid ground fill, not a shadow.

### Named Rules
**The Card Stock Rule.** Surfaces are printed card, not floating glass. Separate things with a tone step or a 1px rule; never lift them.

## Shapes

Small, near-square corners in three sizes: 4px on panels, fields and buttons; 3px on tags and chips; 2px on pictures. The identity pills are the one round shape (13px, fully round ends), so "what it is and where it comes from" never reads as a combat tag. The search field rounds only its top corners and sits on a 2px orange underline, like a form line on a card. Pictures keep a fixed 5:4 frame with cover cropping. Icons are 16px stroked SVG chevrons, magnifier and cross at 2px stroke with round caps, in currentColor; the pills carry the same family at 14px (soldier, tank, jet, building for the kind; a factory for where it is built).

## Components

### Search field
The page's primary action, a form line on the card.
- **Style:** card fill, 46px tall, 18px text, khaki placeholder, khaki magnifier inset at 12px, top corners 4px, 2px orange underline.
- **Clear:** a 44px khaki cross button appears inside the right edge once there is text; orange on hover.
- **Focus:** 2px orange outline, offset 0.

### General picker
- **Style:** card panel, 44px tall, 4px corners; a khaki "Me" label, then the picked general's badge and name in ink, a khaki chevron at the right. The native select stays on top (its own text transparent) and the flag and name are drawn under it, so the badge can show; the open list is the phone's own, text only, grouped under USA, China and GLA.
- **Focus:** 2px orange outline drawn inside (offset -2px).

### Result row
- **Style:** a full-width button on the ground, 60x48 picture, the name in ink at 17px (alias or cost in khaki only when needed to tell twins apart), up to two generals who field it in khaki at 14px on the right, each with its badge, then `+N`, a 1px rule below.
- **State:** card fill when pressed (and on hover with a mouse). No transition.

### Unit card
- **Corner Style:** 4px. **Background:** card. **Shadow Strategy:** none (see Elevation). **Border:** none; sections divide with 1px rule-green lines. **Internal Padding:** 12px.
- Opens with a Back link (khaki chevron and word, 44px tall, orange on hover), then the identity block (picture, name, identity pills, cost), the Build button and Needs pills, the kill block, the spec grid, armor, Chaos says and Fielded by.

### Identity pills
What it is and where it comes from, under the name.
- **Side pill:** filled with rule green, ink text at 14px semibold, the side's crest before the side (`USA`); one per side that builds it.
- **Kind pill:** the same fill, a khaki 14px kind icon (soldier, tank, jet, building) before the kind (`Infantry`). "Other" kinds have none.
- **From pills:** one per building it is built at (`Command Truck`, `Barracks`), transparent with a 45% khaki outline, ink text, the building's mini picture (below; a khaki factory icon when the building has no card). Up to three show; past three, two and a khaki Rajdhani `+N`.
- **Mini pictures:** every building or unit name in a pill, and every upgrade and ability chip, starts with the game's own button picture at 25x20 (5:4, cover, black behind): in a round pill its left corners round to 10px so it sits in the pill's round end (the pill's left padding drops to 3px); in a chip 2px corners, centred. The picture is the picked general's own building first (a War Factory's picture differs per general), then the other generals'. A name with no picture (a science, an object without a card, a button without a ButtonImage) shows none. The user asked for them on 2026-12-09.
- **Shape:** 26px tall, fully round ends; they wrap in the identity column.
- **Build button and Needs pills:** under the identity block, a khaki label with its emoji, then outlined pills like the From pills without an icon: the build button's own name; each thing it needs (with its mini picture), with a khaki `or` between alternatives and `+` between requirements (`Strategy Center + Particle Cannon`, `Palace or Command Truck`).

### Kill it with block (signature)
The answer to the card, the one loud object on the page.
- **Frame:** 2px orange border, 4px corners, kill-tint fill, inset 12px inside the card.
- **Band:** solid orange strip, "Kill it with" at 18px bold in band ink, "as", your general's badge and short name at 14px semibold on the right.
- **Rows:** 52px buttons, 50x40 picture, name at 16px, the damage figure at 26px Rajdhani with a khaki unit, khaki cost under it, a khaki chevron; rust rules between rows. Pressed tint is orange at 16% (10% on hover). Tapping a row opens that unit's own card.
- **Groups:** Hit and run and Your defenses subheads in orange body text at 15px over a rust rule.
- **No general picked:** a note and an outlined Pick your general button (2px orange border, ink text, 44px) that opens the picker.

### Spec grid
- **Style:** three equal cells per row divided by 1px rule lines; a 12px khaki label above a 26px Rajdhani value; a dash in khaki when a value is missing. Each weapon gets a target line above its own row of Range, Damage, Per second.

### Target tags
- **Style:** outlined tags, 3px corners, 14px bold: Ground in land green, Air in sky, each with a 50% border of its own hue; a khaki "+" between two tags.

### Full details fold (Unit Wiki, 2026-12-09)
- **Toggle:** a full-width 48px button under Fielded by, a 1px rule above, `📖 Full details` in ink bold, a khaki chevron that turns when open (`aria-expanded`). Closed by default; opening it is an address step, so Back and the phone's back button close it before leaving the card.
- **Parts:** 📏 Ranges, ⚔️ Weapons, 🛡️ Armor, 🏭 Production, 🚚 Body, each only when it has something: a 16px bold heading with its emoji over a 1px rule, then spec cells (three to a row, the Spec grid's look; a word value such as a damage type in 16px body text, numbers in Rajdhani), range notes as a plain bulleted list at 15px, and pill lines. A khaki "As built" note opens the fold; the Ranges heading carries an underlined khaki `Ranges explained` link.
- **Links:** outlined pills like the From pills with the card's mini picture before the name and a khaki `›` after it; tapping one opens that card. Upgrade and ability chips carry their button's mini picture too.
- **Weapon rows:** the khaki slot label names who fires when it is not the unit itself (`Turret · Primary`, `Stinger Soldier ×3 · Secondary`); a random build stub gets one plain line ("Built as one of 43 variations at random…") instead of numbers they don't share; a part with nothing to show is left out; the same aura twice is one line with ×2.
- **Armor:** chips only for types away from 100% (Weak spot orange above 100%, Shrugs off red at 50% or less, rule-green outline between); the 100% types on one khaki line after a Rajdhani `100%`.

### Header buttons and views
- **Browse / Ranges explained:** two 44x44 card-filled buttons with one emoji each (📚, 📏) beside the Me picker on the header's first row; the open one has a 2px orange bottom border (the interaction signal).
- **Views:** Back, a 26px Rajdhani heading with its emoji, then either the help text (16px bold subheads, a 13px khaki line naming the INI field, 15px body) with example result rows that show the number in Rajdhani instead of the generals, or a general picker (44px card-filled select) and result rows grouped under khaki 13px kind heads with a kind icon and a Rajdhani count.

### Chips
- **Weak spot:** orange text and 50% orange outline, damage type then the percentage in Rajdhani.
- **Shrugs off:** muted-red text and 45% outline, same layout.
- **General (Fielded by):** the general's badge and short name in ink, rule-green outline.
- **State:** none; chips are read-only. "Normal armor" in khaki replaces both lines when neither applies.

## Do's and Don'ts

### Do:
- **Do** keep orange for killing it and for the interaction signal (focus ring, caret, search underline, control hover) only.
- **Do** set every number in Rajdhani Bold and split its unit off small in khaki.
- **Do** separate surfaces with the ground, card, kill-tint tone steps and 1px rules.
- **Do** outline tags and chips in their hue at 45-50% opacity with a transparent fill.
- **Do** show the game's own button picture first, on a black well, at 5:4, with an empty alt because the name beside it says what it is.
- **Do** keep touch targets at 44px or more and kill rows at 52px.
- **Do** answer a press with a background tint and nothing else.

### Don't:
- **Don't** use shadows, glows, blurs or gradients on any surface.
- **Don't** colour-code sides or generals; the pictures carry faction colour.
- **Don't** add a second meaning to land green, sky or muted red, or use orange for decoration.
- **Don't** set words other than the unit's name in Rajdhani, or numbers in the system sans.
- **Don't** fill tags or chips with solid colour; the solid orange band is the only filled colour block (the kind pill's rule-green fill is a tone, not a colour).
- **Don't** animate entry or add transitions; the page is read in a glance and put down.
- **Don't** commit or link the game's pictures; they are cut from the installed archives at build time and embedded in the one offline file.
