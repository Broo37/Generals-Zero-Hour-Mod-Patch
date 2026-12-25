# Faction girls: a chibi aide who tells you what happens (design)

Date: 2026-12-25. For our own Vanguard build (fork `Broo37/GeneralsVanguard`) and Field Desk. Ideas 3 and 4 of the
user's list of 2026-12-25.

## What the user asked for

- "danger notification -> add anime girl pic base on notification"
- "eva commentary with anime girl notification example when we build building there is good comment"
- "i need set with different faces and different anime girl per faction, i think make it chibi and cute"; three girls,
  one per faction; the pictures can be made by Codex.
- Shown three card designs, the user took the mix: A for danger, C for everyday news, B for special moments
  ("okay bro sounds right, if i want change let be after this work").

Why: fun and warmth. The warnings we built work; the user wants them to have a face and a voice in text, and wants
good moments to be noticed too, not only bad ones.

## Goals

1. The played side's girl appears with a fitting face and one short line when something worth telling happens.
2. Danger keeps the place and the speed it has today. The girl is added to the strike box, never in its way.
3. Everyday news does not cover the fight.
4. One set of pictures serves all three designs.
5. Everything can be switched off in Field Desk, and the game works the same without any picture.

## Not goals

- No new voice lines or sounds. EVA's own voice stays as it is.
- No girl per general (three girls only), no animation beyond a slide or fade, no lip movement.
- No change to which dangers are warned about (that is the strike warnings' own job).
- Nothing for multiplayer balance: this is drawing only and changes no game data.

## What would make it a failure

- A warning that comes later, or is harder to read, than today.
- A girl who talks so often that the player stops looking (see "How often").
- A picture of hers in the public repository, or a copy of somebody else's mascot. The girls are our own designs.

## Approaches

1. **Drawn by our build, pictures from the user-data folder (chosen).** The HUD code of our build already draws the
   strike box and the user's own picture from `Textures\` in the user-data folder, and the game already tells its
   code about every moment (the EVA events, the strike warnings, the attack alerts). The card is one more thing
   that code draws. Works on every map and with every mod; nothing in the mod folder changes.
2. A mod add-on (window file + map scripts). Cannot know about most moments without the engine's help, would need a
   copy of Chaos's control bar files, and would work for Chaos only.
3. A separate program drawing over the game. Breaks in fullscreen, costs frames, cannot know what happens in a match.

Approach 1 is the only one that reaches every moment at no cost to the mod. The how was left to me by the user.

## The three designs

| Design | Used for | Where | How long |
|---|---|---|---|
| A, speech card | danger | where the strike box is today: her face at the left, the headline, her line, the old "and N more - press SPACE" line | as long as the strike box shows today |
| C, side note | everyday news | a stack at the right edge under the game clock, newest on top, at most 3 | about 4 s each, then fades |
| B, buddy | special moments | her whole body on the HUD above the portrait box, speech bubble to her left | about 5 s |

Colours as in the previews (`previews/vanguard-girl-card-1..3`, not committed): red danger, amber under attack,
green good news.

Without a picture for the moment the same card is drawn without a face (A and C) and B is skipped.

## Moments

| Moment | Design | Face | Source in the game |
|---|---|---|---|
| Enemy power fired at a spot | A | panicking | strike warnings |
| Enemy superweapon ready soon | A | worried | strike warnings |
| Base or units under attack (a new front) | C, amber | worried | attack alerts |
| Building lost, unit lost | C, amber | angry | EVA events |
| Low power, not enough money | C, amber | worried | EVA events |
| Money stolen, building or vehicle stolen | C, amber | angry | EVA events |
| Building finished | C, green | happy | construction finished, local player |
| Upgrade finished | C, green | happy | EVA event |
| Match start | B | calm | first seconds of a match |
| General's rank up | B | happy | EVA event |
| Own superweapon ready | B | happy | EVA events |
| Victory | B | happy | the game's own end of a match |

Five faces per girl: calm, happy, worried, panicking, angry.

## How often

- Danger (A) always shows at once and pushes B off the screen.
- C: the same kind of note not again within 20 s; several finished buildings inside 3 s become one note
  ("3 buildings ready"); at most 3 notes at a time, older ones leave first.
- B: at most once per 60 s, never while an A card shows; a B that cannot show becomes a C note.
- A switch for "good news" alone, so the user can keep danger faces and drop the chatter.

## Whose girl

The girl of the local player's base side: America, China, GLA (a general belongs to its base side). Another side
(a mod's own faction) has no girl: cards without a face.

## Her lines

- Each moment has a few short lines; one is picked at random, not the same twice in a row.
- Built-in lines in plain English come with the build, so it works with no file.
- `GXGirl.ini` in the user-data folder may replace them: one line of text per moment and side, several allowed.
  The user (or a later round) can write each girl's own way of talking there without a new build.
- The headline of an A card stays what the strike box says today.

## Pictures

- One file per girl and face: `Textures\GXGirl_<side>_<face>.tga` in the user-data folder, square, 512, with a
  transparent background, whole body. A and C draw a crop of the head (the crop box is the same for every picture:
  the pictures are made to one template, head in the upper part).
- Field Desk gets a row "Faction girls": on/off, "good news" on/off, and "Choose folder": it copies and converts the
  pictures of a folder the user picks (named `<side>_<face>.png`) into the game's folder, like the HUD picture row.
  Refused while the game runs, like every other change.
- The pictures live outside the repository and are never committed. Previews with them are not committed either.

## Making the pictures (with Codex, the user's choice of model)

1. One character sheet per girl first: chibi, cute, our own design, dressed for her side (USA, China, GLA), front
   view, flat colours, thick outline. The user approves each sheet before any face is made.
2. Each face is made from the approved sheet, same pose template, then cut out to a transparent background and
   checked next to the sheet (hair, outfit, colours).
3. 3 girls x 5 faces = 15 pictures. A face that drifts is made again, not accepted.

## Order of work

1. The card in the game with one stand-in girl and two faces (happy, panicking): A, C and B, the moments table, the
   limits, the Field Desk row. Seen in a match by the user.
2. Three character sheets, approved by the user.
3. The 15 pictures.
4. Her own lines per girl, if the user wants them different.

Each stage ends with something the user can look at.

## Tests

- The game side keeps its sums in a header that uses nothing of the game (which design and face for a moment, the
  limits, side to girl, reading `GXGirl.ini`, the crop box), with a fork-only test like the others.
- Field Desk: the row, the folder import (names, missing faces, wrong size), refusal while the game runs.
- The flight recorder notes each card (`girl.card <design> <moment>`), so a played match can be read afterwards.

## Left to the builder

Exact sizes and positions at other screen sizes, the slide or fade, the bubble's shape, the wording of the built-in
lines, how the head crop is tuned once real pictures exist.

## Calls made by me, not by the user

- Five faces and the moments table above.
- The limits under "How often".
- Unit lost and building lost as amber notes with the angry face.
- A side that is not USA, China or GLA gets cards without a face.
- No new sound.