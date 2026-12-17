# Cameo Names low-power badge: implementation plan

**Goal:** paint the top-right icon badge yellow, with a dark icon, on every Chaos / Contra picture of an object
that switches off when power runs low.

**Spec:** `docs/superpowers/specs/2026-12-16-cameo-names-low-power-design.md` (the user approved the preview and
plan on 2026-12-16 with "continue bro").

## Global constraints

- Colour (255, 214, 64), the user's pick "Yellow". Dark badges stay byte for byte (pinned fingerprints).
- All 3 looks; build buttons and redraws. Agreement rule as for can-hit and stealth. Badge only.
- Worktree `.claude\worktrees\cameo-low-power`. Nothing gets installed, merged or pushed without the user's go.

## Task 1: low_power + badge + key (one task: they share the picture key)

- Tests first (watch them fail): `LowPowerBadgeTests` (fingerprints of today's dark badges, yellow box with a dark
  icon, stays in its box, no icon = no badge, painters change only the badge), `LowPowerTests` (fake INI: plain,
  reskin, stub agree / disagree / missing), `LowPowerChaosTests` and `test_low_power_on_contra` (real anchors),
  `CollectTests.test_entry_carries_power`, `RedrawCollectTests.test_redraw_power_needs_agreement`, and
  `CameoBuildTests.test_badge_pixels` (the Gattling Cannon is yellow, the Fire Base is not).
- Code: `low_power(chaos, obj)`, `POWERED_BADGE`, `_badge(base, kind, power=None)`, the painters' `power=None`,
  `Entry.power` / `Redraw.power`, `collect` / `collect_redraws`, the 6-value `cell_key`, `build_files`, the build
  scripts' count line, and the Heavy Weapons Plant preview painter.
- `test_redraw_counts`: new value with the picture named (expected: one shared picture whose users disagree).

## Task 2: build, preview, docs

- Rebuild Chaos and Contra (3 looks each) in the worktree. Compare with a build of main: only the low-power
  pictures change, and the INI / text files stay byte for byte the same.
- `previews/cameo-names-low-power.png`; install-doc sections and checks (Chaos 44-46, Contra 18); README bullets.
- Full test suite green.
