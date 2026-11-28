# Generals Challenge money rules (Shockwave Chaos v49): design

Date: 2026-11-18. Status: waiting for approval. Extends the "Chaos Private Tweaks" add-on. Tao's siege-range design is **on hold** and is not part of this.

## Intent

The user wants every Generals Challenge mission to start from an even, limited economy: the enemy no longer starts rich or gets topped up by script, and the player has a comfortable bank to build a defense-first base.

## Rules (all 9 missions, every difficulty)

1. **The player starts with $50,000.** Every `PLAYER_SET_MONEY` on the human player (`ThePlayer` / `<Local Player>`) becomes 50000.
2. **Each enemy AI player starts with $30,000.**
   - On maps with two enemy AIs (Juhziz, Kassad), each gets $30k.
   - Every one-time starting `PLAYER_SET_MONEY` / `PLAYER_GIVE_MONEY` to an enemy AI is set so the enemy ends at exactly $30k:
     - use one "set money 30000";
     - set any extra one-time gifts to 0, or switch them off.
   - Where an enemy only has a "give" and no "set" (Townes, Alexander, Tao, Granger), turn that action into "set money 30000". Both the action type id and its name key are fixed-size, and `PLAYER_SET_MONEY` already exists in every map's name table.
3. **No enemy refills.** Switch off every repeating or conditional script that gives an enemy money:
   - Thrax `DOSH`
   - Tao's +$5k every 5 s
   - Juhziz's +$10k/s on both AIs
   - Kwai's `Give_AI Emergency Resources_Set` / `_Reset` loop: +$25k each cycle while he has ≥ $2k, which is effectively endless
   - Leang's `Unlimited Cash` (PlyrBossGeneral side, every 5 s: +$10k whenever below $10k)
   - Townes's `If Player Has No Money` and its ten turret-player copies
   - Granger's Hard-only bonus cash at alert levels
4. **Granger's Supply Drop Zone income** (`USA Supply Drop - Cash Cheat`) stays, cut from **$5,000 to $500** per 25 s per zone. Confirmed by the user ("on granger i mean supply drop").

Difficulty still differs through attack timing, wave size and superweapon timers. Only money is flattened.

## Non-goals

- No unit, timer or wave changes (Tao's siege ranges are on hold).
- Already-inactive money scripts stay as they are (Kassad's and Alexander's +$25k, Leang's refill).
- Supply piles (`WAREHOUSE_SET_VALUE`) stay unchanged.
- Thrax's other tweaks (Scourge, missile lasers) and Townes's Rail Artillery range stay as built.

## Approach

- Same as Thrax: a byte-patched copy of each map, where every edit is fixed-size:
  - an active flag
  - a 32-bit param
  - an action's type id + name key
- Each map gets its own patch table, checked against the expected old values before anything is written. Any mismatch stops the whole build.
- **Thrax:** the existing table changes. Thrax's start goes 500000 → 30000 (was → 50000). The player stays at 50000 and DOSH stays off.
- **The add-on now ships all 9 `.map` files** plus the two map.ini files already built (Thrax, Townes).

## Testing

- **Offline, per map:**
  - after patching, every enemy start amount reads 30000;
  - every player amount reads 50000;
  - every listed refill script is inactive;
  - Granger's drop-zone script gives 500;
  - only the planned bytes differ from Chaos's map;
  - the script count is unchanged.
- **In game, on any mission:**
  - you start with $50,000;
  - the enemy keeps attacking early but runs thinner later;
  - no mission stalls in the first minutes.

## Calls Claude made (check these)

- The same $30k on every difficulty.
- $30k per enemy AI on the two-AI maps.
- Turning Townes's, Alexander's, Tao's and Granger's "give" into "set", so the starting amount is exact.
