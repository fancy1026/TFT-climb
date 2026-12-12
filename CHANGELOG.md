# Changelog

## The game client in Chinese - 2026-12-12

The harness plays with the TFT client in English or Simplified Chinese (same as TFT Harness v0.4.0): the screen's
Chinese is read into English names, and the overlay and the model's text are in Chinese. Names come from
`tools/fetch_names_zh.py` at install. The climb's own agents and reviews stay in English.

## Set 19 update - 2026-12-11

Found in a full climb cycle on Juggernaut Ashe (learned from a strong player's Set 19 game, one Normal game, every
after-game step).

- Agents: when Antigravity's quota runs out, the agents and the player switch to `agy_fallback_model` (Codex by
  default) until it resets, with the stage digest handed over.
- Strong players' games: searches name the current set, skip videos titled with another set or patch, and keep only
  uploads from the set's first patch on. One game is enough to learn a comp (`MIN_GAMES = 1`). Normal-queue climbs
  learn the comp first, like Ranked.
- Chinese-client videos: champion names in a Chinese shop are read (`data/sources/champ-names-zh.json`).
- Harness: buys get a bench slot only when their landing is seen and merges when the 2-star badge shows; automatic
  levelling stops at a reroll comp's roll level; Beach Pop's breakpoints (3/5/7) are corrected; Salvager clears the
  unit's items and automatic combines skip items with no use on the holder; level 7->8 costs 60 XP.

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
