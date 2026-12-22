# Dragon Ball: Ki Clash — Rules & Project Guide

Read this first before editing. Inspect the live HTML files for exact stats, banners, and stages, then run `python3 /Users/sirkunk/Downloads/audit_ki_clash.py` after every edit.

## Active Files (`/Users/sirkunk/Downloads/`)
- `dragon_ball_ki_clash.html` — live game (loads `./data.js?v=20261222a`, **0** embedded base64 images).
- `dragon_ball_ki_clash_wiki.html` — companion wiki (loads `./data.js?v=20261222a`, `STORAGE_KEY = 'db_ki_clash_tier_list_v9'`).
- `data.js` — external asset bundle (`window.KI_CLASH_ASSETS = { wallpapers, cutouts, ui, banners }`, ~22.58 MB). Must stay beside both HTMLs.
- `sync_wiki.py` — syncs live `ROSTER`, `PASSIVES`, `tagSwitch` (Duo Side B), `transform` chains, and `revive` forms (`133/133`) from game → wiki using **fixed absolute reference anchors**, `Z >= 1480`, and a macOS `jsc` fallback.
- `score_ki_clash.py` — fixed, absolute scoring engine (no roster averages/maxes).
- `audit_ki_clash.py` — read-only integrity check (counts, art mappings, `burn` objects, base64 leaks, FPS cap, cache-buster sync, tags, DR labels, tier parity, LR floor).
- `prev backups/` — **always** save all `.prev` backups here (never directly in `Downloads/`).

## Standing Snapshot
- **Roster:** `123` game fighters (`36 LR`, `42 SSR`, `30 SR`, `15 R` | `51 Off`, `34 Def`, `38 Sup`) | `133` wiki entries (`123` base + `7` Transformed/Revived + `3` Duo Sides), `6` `defaultTiers` tabs, `46` `CUSTOM_CARD_ART` mappings.
- **Series:** `DBS:38`, `Collab:23`, `DBZ:21`, `SDBH:20`, `GT:14`, `Super Hero:7`.
- **Banners (`data.js`):** `6` active (`hakai`, `sdbh`, `dbs_saga`, `lr_surge` **36 LRs**, `collab`, `buddy_summon`).
- **Wallpapers (`data.js`):** 11 active (`beerus`, `gogeta`, `bluegogeta`, `gogetaback`, `jotaro`, `frieza`, `chainedgoku`, `garou`, `vegitoblue`, `erentitan`, `blackrose`).
- **Fixed Reference Anchors (`sync_wiki.py`):** `REF_OFF = 2836.1`, `REF_DEF = 1422.6`, `REF_SUP = 1504.0`, `REF_OVR = 2212.6`.
- **JS Syntax Check:** `node` is not on Mac PATH; use macOS JavaScriptCore (`/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc`).

## Core Rules & Preferences
- **Backup Rule:** Store every `.prev` backup inside `/Users/sirkunk/Downloads/prev backups/`.
- **No Refresh / Upload Reminders:** Do **not** remind the user to hard-refresh (`Cmd+Shift+R`), clear cache, or re-upload HTML files to GitHub Pages.
- **No Hosting HTMLs in Chat:** Edit files directly in `/Users/sirkunk/Downloads/`; do not present them via `google:show_file`.
- **Keep `rules.md` Synced:** Remove stale notes and update counts, rules, or mechanics whenever editing the game, wiki, or `data.js`.
- **No Inline Base64 in HTMLs:** All banners and wallpapers live exclusively in `data.js` (`window.KI_CLASH_ASSETS`).
- **Cache-Bust Sync:** Whenever `data.js` changes, bump `?v=...` identically in **both** HTML files (currently `?v=20261222a`).
- **GitHub Pages Parity:** Keep all asset/script references relative (`./data.js?...`), zero `file://` or `/Users/` paths, and graceful error handling on optional GitHub Gist cloud sync (`https://api.github.com/gists`).
- **Mode:** On `PLAN` / open-ended questions, propose first. On explicit build directives, edit directly.

## Gameplay & UI Rules
- **Battle MVP Breakdown:** Always show **all 3 active fighters** with their **character portrait previews** (`cardArtSvg(char, true, { previewOnly: true })`), even for 0-action / 0-DMG units. Include team totals (`Total DMG`, `Heals`, `DR Mit`, `Crits`, turns), `% DMG share`, role tags, smart badges (`👑 MVP`, `HEALER`, `TANK`, `SUPPORT`), and per-unit stat chips (`C`, `Ult`, `Sk`, `H`, `DR`, `D`, `B`, `KO`). Credit `dodges` to the unit with guaranteed/highest dodge passive, `mit` to the last `shield` caster, and `heals` to both heal skills and lifesteal drain.
- **Auto-Battle & Endless Rift:** Auto-Battle must **pause on the MVP Breakdown** in Boss Ladder and all non-Endless modes. Only **Endless Rift** auto-advances/auto-retries, using an unscaled **`2400ms`** timer with a live countdown (`#resultAutoNote`) cancelled by clicking any modal button. Manual restarts (`!cfg.isAutoRetry`) always reset `state.autoRetriesLeft = 2`.
- **Bench Slot (3 Active + 1 Bench):** 4th slot adds **+20% HP and +20% DEF** and counts for Synergy tags/roles (no skills, passives, ATK, pooled Crit/Dodge/Heal/Ki, or Assist). All 21 wiki preset squads include synergistic `bench` slots.
- **Single Squad System (`MAX_TEAMS = 10`):** Redundant 5-slot `teamPresets` list is merged into `state.save.teams` (**10 named squads**). `#teamPresetsBar` now houses only the **`↙ Import from Wiki`** button, routing imports straight into `state.save.teams`.
- **Single Rarity Badge Rule:** Never stack an extra outer rarity `<span>` over `cardArtSvg()` (it already renders the rarity badge in `top-1 left-1`). Preview cards (`renderBattlePreviewCard`) must rely solely on `cardArtSvg`'s built-in badge.
- **Wiki Saved Squads & Export to Game:** Saved Squads are sorted descending by **rating tier / total points** (`rateTeam().total`). Each Saved Squad card and the Active Squad header include **Export to Game (`↗`)** (maps transformed/Side-B IDs to base `ROSTER` IDs, opens `dragon_ball_ki_clash.html?importSquad=...`, and saves `db_ki_clash_pending_import`) plus **Copy Code / `↙ Import Wiki`** for cross-browser paste.
- **Reload State Persistence (`kiClashUiState_v1`):** Save/restore tab, `collectionSub`, `selectedBanner`, search, and all 6 multi-select filter sets in `localStorage`.
- **Boss Ladder, Challenges & Endurance:** Boss Ladder covers **Stages 1–20**. Challenges feature **17** restricted fights grouped **Rarity** (`R`, `SR`, `SSR`) → **Series** (`No Collab`, `DBZ`, `GT`, `DBS`, `SDBH`, `Super Hero`, `Collab`) → **Tags** (`Wish-Born`, `Shadow Dragon`, `God Ki`, `Fusion`) → **Roles** (`Offense`, `Defense`, `Support`). **Challenge rules apply to BOTH the 3 active slots AND the 4th bench slot.** Endurance modes use symmetrical turn damage caps (`Iron Wall Sparring`, `Rift Titans`, `Cosmic Gauntlet`). Track `∞ Max DEF Stack` beside `Max ATK Stack`, and log both mitigated and pre-DR raw damage.
- **No SR Transformations:** Free-action (`0 Ki`) Transform is for **non-SR** fighters only; keep the `Base Form / ⚡ Transformed` preview toggle and standalone transformed wiki entries.
- **Duo Tag-Switching:** Keep card name, short name, and emblem as the duo name (`UI and UE` / `U&E`, `Bota Magetta` / `B&M`, `Oil & Macki` / `O&M`). Show active side only on the toggle/pill. Free-action (`0 Ki`) reversible switch shares HP, Reserve Ki, debuffs, and infinite stacks; Side B is listed in the wiki marked `⇄ DUO`.
- **Clean Moves:** Keep `gattouz` moves SFW (*Spider Thrust*, *Cream of the Crop*, *Live Reactions*).
- **Permanent UI Switcher:** Keep `#uiThemeDock` / `#uiThemeBtn` locked bottom-left with `!important` rules across all UI themes, keep `Home / Summon / Collection / Battle` nav intact, and keep wallpapers visible.
- **Continuous God Mode:** Password `SHENRON7`; auto-unlocks new fighters at `★5`, keeps `99,999+` Stones, and clears stages on load while active.

## Balance, Tiers, Tags & Wording
- **Buff / Nerf Scale (4 levels):** **Low** (slight stats/mults) · **Medium** (noticeable stats/mults) · **High** (kit changes + stats/mults, sparingly) · **Revamp** (full redesign incl. rarity).
- **Tier Cutoffs (`TIER_KEYS = ['Z', 'S+', 'S', 'A', 'B', 'C', 'D']`):**
  - **Overall / Offense / Defense / Support / SSR:** `Z >= 1480`, `S+ >= 1250`, `S >= 1100`, `A >= 900`, `B >= 720`, `C >= 560`, `D < 560`. (Keep base SSRs strictly `< 1250`.)
  - **LR Tab:** `Z >= 1480`, `S+ >= 1400`, `S >= 1220`, `A >= 1130`, `B >= 1000`, `C >= 850`, `D < 850`.
- **LR Wiki Tier Floor:** LRs must be `>= 1000` overall and never `C` or `D` in overall/LR tabs (specialized role tabs may differ). All LRs currently pass (`cell_max` is `1008.9`, Grade `A`).
- **Form / Side Isolation:** When tuning a transformed form or one half of a duo, leave the base/partner side untouched unless asked.
- **Standing Tag Rule:** Every transforming fighter (base and transformed) MUST include `"Transform"`; every alt-art fighter MUST include `"Alt Art"` in both game and wiki.
- **Burn Format:** Always write `burn` as `{ pct: 5, turns: N }` (never bare numbers).
- **Description Wording Standard (`desc` fields):** `cleanse debuffs` · `1 turn` / `2 turns` / `3 turns` · `(∞)` · `ignores DEF` · `Add. Atk` · `DR` · `Heal X%`.

## Art Invariants
- **Banner Art Rule (`16:9` Mandatory):** Composite summon banners at **`1920×1080` (`16:9`) WebP** from the user's **unaltered original supplied PNG card arts** (never AI-redrawn). Match double metallic bevel border, corner diamonds, bottom-center title stack, and distinct palette. Never add banners as wallpapers.
- **Wallpaper Art Rule (`16:9` Desktop / `9:16` Mobile + Sub-Screen Dimming):** Build paired **`1920×1080` WebP desktop** + **`1080×1920` WebP mobile** backgrounds from unaltered original PNG cutouts (darkened left 40–45% on desktop, cutout in right focal zone, NO text/borders). Every `.cosmos-bg.wp-*` rule must use consistent `background-size: cover, cover; background-position: center, center center;` on both mobile and desktop. On baked-character wallpapers (`wp-garou`, `wp-vegitoblue`, `wp-erentitan`, `wp-blackrose`, `wp-chainedgoku`), hide `.beerus-stage` cleanly (no dead `.beerus-stage img` filter rules), clear `heroImg`, and dim `.cosmos-bg.mode-sub` (`opacity: 0.22` desktop / `0.16` mobile, `filter: blur(1px)`, `transition: opacity 0.45s ease, filter 0.45s ease`) via `applyWallpaperState()` so every wallpaper fades uniformly on Summon, Collection, and Battle. Keep both game and wiki synced.
