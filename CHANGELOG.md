# Changelog

## Set 19 (patch 19.1, "Prismatic Tour") - 2026-12-10

### The harness (same as TFT Harness v0.3.0)
- Game data comes from MetaTFT's lookup, since Community Dragon has no TFT data past Set 18.
- Added: reusable items (Heartsteel Bias Selectors), special shop cards (Mystical Instruments), objects that sell
  for XP (Bard's meeps), team slots from the trait text, and units the game fields at combat start.
- Removed: Wisps, BFF riders, Alpha Mark, Elder Dragon and Riftbeast rules and their prompt text.
- Fixes from Set 19 Normal games: buys and merges are recorded only from what is seen, item gives are re-read after
  a failed drop, and several bench, trait and loot reads were fixed.
- Details: [TFT Harness changelog](https://github.com/fancy1026/tft-harness/blob/main/CHANGELOG.md).

### The climb
- Antigravity (`agy:<model>`) can run the agents (Reviewer, Strategist, Editor, Judge) and the player, as well as
  Claude Code and Codex.
- A Normal queue climb (`"queue": "normal"`) plays the configured comp without strong players' games.
- The default comp is Illbeats Draven.
- The expert's rules carry the set they apply to: Set 18 mechanic rules (Wisps, Elder Dragon, Coven) are left out
  in Set 19. The post-game readers (digest, metrics, rounds, round cases, stage review) no longer expect Wisps.
- The gate (`agent/check.py`) runs offline and faster.
