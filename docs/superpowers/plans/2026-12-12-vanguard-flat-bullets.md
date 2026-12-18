# Chaos for Vanguard: flat bullets - plan

Design: `docs/superpowers/specs/2026-12-12-vanguard-flat-bullets-design.md` (user: "yes bro go", 2026-12-12).
Branch / worktree: `vanguard-flat-bullets` in `.claude\worktrees\vanguard-flat-bullets`.

1. Tests first (`tests/test_vanguard_mod.py`): `FlatBulletTests` (flight path model; a bullet lob is flattened and
   the railgun and a mortar shell are not; flattened inside a moved unit file; a lob a slow weapon also fires stays;
   an inherited lob is refused; the manifest names the flat bullets) and `RealChaosTests.test_real_flat_bullets`
   (36 on the real mod, railgun kept, every changed line is a height line).
2. `tools/vanguard_mod.py`: `lob_heights`, `_weapons`, `_projectile_defs`, `_bullet_lob`, `flat_bullet_fix`,
   `flat_bullets_in`; `vanguard_fixes` reads every served INI file once, applies the flat bullets to the files as
   Vanguard will read them (moved copies included), then the number fix. The manifest lists the flat bullets.
3. `build_vanguard_chaos.py` prints them (dry run and build).
4. Full suite, then rebuild the mod folder (no admin) and run `tools\vanguard_load_check.ps1`.
5. Docs: `docs/vanguard-chaos-install.md` (table row, checklist item, as built). Memory. Commit on the branch;
   merge and push only when the user asks, after their in-game check.
