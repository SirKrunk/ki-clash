# Dragon Ball: Ki Clash — Rules & Project Guide

Read this first before editing. All project files have been consolidated into a single folder: **`/Users/sirkunk/Downloads/dragon ball game/`** (nothing lives directly in `/Users/sirkunk/Downloads/` anymore). Inspect the live HTML files there for exact stats, banners, and stages, then run `python3 "/Users/sirkunk/Downloads/dragon ball game/audit_ki_clash.py"` after every edit.

## Active Files (`/Users/sirkunk/Downloads/dragon ball game/`)
> **Folder Move Notice:** Every Dragon Ball: Ki Clash file (HTMLs, `data.js`, Python scripts, `assets/`, `prev backups/`, `.gitignore`, and `rules.md`) now lives together inside `/Users/sirkunk/Downloads/dragon ball game/`. Always search and edit inside this folder—do not look directly in `/Users/sirkunk/Downloads/`.

- `dragon_ball_ki_clash.html` — live game (loads `./data.js?v=20261222e`, **0** embedded base64 images).
- `dragon_ball_ki_clash_wiki.html` — companion wiki (loads `./data.js?v=20261222e`, `STORAGE_KEY = 'db_ki_clash_tier_list_v9'`).
- `data.js` — external WebP asset manifest (`window.KI_CLASH_ASSETS = { wallpapers, cutouts, ui, banners }`, **~9.2 KB** pointing to **115** `.webp` files in `./webp/`). Must stay beside both HTMLs and `webp/`.
- `sync_wiki.py` — syncs live `ROSTER`, `PASSIVES`, `tagSwitch` (Duo Side B), `transform` chains, and `revive` forms (`140/140`) from game → wiki using **fixed absolute reference anchors**, `Z >= 1480`, and a macOS `jsc` fallback.
- `score_ki_clash.py` — fixed, absolute scoring engine (no roster averages/maxes).
- `audit_ki_clash.py` — read-only integrity check (counts, art mappings, `burn` objects, base64 leaks, FPS cap, cache-buster sync, tags, DR labels, tier parity, LR floor).
- `prev backups/` — **always** save all `.prev` backups here (never directly in the project root folder or `Downloads/`).

## Standing Snapshot
- **Roster:** 140 playable fighters (4 UR, 43 LR, 48 SSR, 30 SR, 15 R | 59 Off, 38 Def, 43 Sup) / 158 wiki entries (including transformed/duo forms and all 4 UI/UE fusion branches).
- **Series:** `DBS:43`, `Collab:29`, `SDBH:25`, `DBZ:21`, `GT:14`, `Super Hero:7`, `Chilled:1`.
- **Banners:** `6` active in game (`hakai`, `sdbh`, `dbs_saga`, `lr_surge` **38 LRs**, `collab`, `buddy_summon`); `4` banner images in `data.js` (`buddy_summon`, `collab`, `dbs_saga`, `lr_surge` — `hakai` & `sdbh` art pending).
- **Wallpapers (`data.js`):** `11` keys (`beerus`, `blackrose`, `bluegogeta`, `chainedgoku`, `erentitan`, `frieza`, `garou`, `gogeta`, `gogetaback`, `jotaro`, `vegitoblue`).
- **Fixed Reference Anchors (`sync_wiki.py`):** `REF_OFF = 2836.1`, `REF_DEF = 1422.6`, `REF_SUP = 1504.0`, `REF_OVR = 2212.6`.
- **JS Syntax Check:** `node` is not on Mac PATH; use macOS JavaScriptCore (`/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc`).

## Core Rules & Preferences
- **Backup Rule:** Store every `.prev` backup inside `/Users/sirkunk/Downloads/dragon ball game/prev backups/`.
- **No Refresh / Upload Reminders:** Do **not** remind the user to hard-refresh (`Cmd+Shift+R`), clear cache, or re-upload HTML files to GitHub Pages.
- **No Hosting HTMLs in Chat:** Edit files directly in `/Users/sirkunk/Downloads/dragon ball game/`; do not present them via `google:show_file`.
- **Keep `rules.md` Synced:** Remove stale notes and update counts, rules, or mechanics whenever editing the game, wiki, or `data.js`.
- **No Inline Base64 in HTMLs or `data.js`:** All runtime images live as `.webp` files inside `./webp/` and are mapped by relative path in `data.js` (`window.KI_CLASH_ASSETS`).
- **Cache-Bust Sync:** Whenever `data.js` or any image in `./webp/` changes, bump `?v=...` identically in **both** HTML files and inside `data.js` (currently `?v=20261222e`).
- **GitHub Pages Parity:** Keep all asset/script references relative (`./data.js?...`), zero `file://` or `/Users/` paths, and graceful error handling on optional GitHub Gist cloud sync (`https://api.github.com/gists`).
- **Mode:** On `PLAN` / open-ended questions, propose first. On explicit build directives, edit directly.

## Gameplay & UI Rules
- **Banner Exclusivity (Collab LRs & Buddy Units):**
  - **Non-Buddy Collab LRs** (`c.series === "Collab" && c.rarity === "LR" && !isBuddy(c)`) appear on **`collab` and `lr_surge`** (never on `buddy_summon`, `hakai`, `dbs_saga`, or `sdbh`).
  - **Buddy characters** (`c.buddy || c.revive?.buddy`) are **Buddy Summon (`buddy_summon`) exclusive** for Buddy SSRs (`ue_vegeta_spinosaur`, `ui_goku_ceratosaur`). **Buddy LRs** appear on **both `buddy_summon` and `lr_surge`** (never on `collab`, `hakai`, `dbs_saga`, or `sdbh`).
  - Keep `collab` banner at `R: 0, SR: 75, SSR: 20, LR: 5` (non-Buddy Collab LRs, SSRs & SRs).
- **Summon Fake-Outs:** Dramatic fake-out decoy card backs (`fakeOut = true`) trigger **only for `LR` pulls** (never for `SSR`, `SR`, or `R`).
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
- **Continuous God Mode:** Password `SHENRON7`; grants `99,999` Stones on activation, auto-unlocks new fighters at `★5` and clears stages on load while active, and no longer clamps Stones on load/Cloud Sync pull (`cloudPull` trusts the remote `godMode` flag over a stale local `db_ki_clash_pre_godmode_backup`).

## Balance, Tiers, Tags & Wording
- **Buff / Nerf Scale (4 levels):** **Low** (slight stats/mults) · **Medium** (noticeable stats/mults) · **High** (kit changes + stats/mults, sparingly) · **Revamp** (full redesign incl. rarity).
- **Tier Cutoffs (`TIER_KEYS = ['Z', 'S+', 'S', 'A', 'B', 'C', 'D']`):**
  - **Overall / Defense / SSR (and `e.grades`):** `Z >= 1480`, `S+ >= 1250`, `S >= 1100`, `A >= 900`, `B >= 720`, `C >= 560`, `D < 560`. (Keep base SSRs strictly `< 1250`; transforming SSR anomalies scoring `>= 1250` carry a **`TF SSR`** badge in the wiki.)
  - **LR Tab:** `Z >= 1480`, `S+ >= 1400`, `S >= 1220`, `A >= 1130`, `B >= 1000`, `C >= 850`, `D < 850`.
  - **Offense Tab (max `1950`):** `Z >= 1620`, `S+ >= 1460`, `S >= 1300`, `A >= 1120`, `B >= 940`, `C >= 760`, `D < 760`.
  - **Support Tab (uncapped curve, `REF_SUP = 1504.0`):** `Z >= 1150`, `S+ >= 1020`, `S >= 880`, `A >= 740`, `B >= 620`, `C >= 500`, `D < 500`.
- **LR Wiki Tier Floor:** LRs must be `>= 1000` overall and never `C` or `D` in overall/LR tabs (specialized role tabs may differ). All LRs currently pass (`cell_max` is `1008.9`, Grade `A`).
- **Form / Side Isolation:** When tuning a transformed form or one half of a duo, leave the base/partner side untouched unless asked.
- **Standing Tag Rule:** Every transforming fighter (base and transformed) MUST include `"Transform"`; every alt-art fighter MUST include `"Alt Art"` in both game and wiki.
- **Burn Format:** Always write `burn` as `{ pct: 5, turns: N }` (never bare numbers).
- **Description Wording Standard (`desc` fields):** `cleanse debuffs` · `1 turn` / `2 turns` / `3 turns` · `(∞)` · `ignores DEF` · `Add. Atk` · `DR` · `Heal X%` (no trailing `!`).
- **Counter Mechanic (Damage Reflect):** Passive `counterPct` stacks additively across the active defending squad (like Crit/Dodge) and reflects that `%` of incoming damage (`dmg > 0`, non-follow-up hits only) back at the attacker. Does not trigger when an attack is dodged.
- **Dodge Mechanic (Multiplicative Pooling):** Passive `dodgePct` stacks multiplicatively across the active defending squad (`1 - Π(1 - dodge_i / 100)`) in both `computeTeamStats()` and combat runtime — diminishing returns, never hits 100% from pooling alone (guaranteed Dodge remains 100% unless nullified).
- **Grand Priest Tuning:** Base form `grand_priest` (`SUP 1511.6 (Z)`, `DEF 1433.7 (S+)`, `OVR 1259.3 (S+)`), Final Form `grand_priest_tf` (`OFF 1535.0 (Z)`, `DEF 1348.0 (S+)`, `SUP 953.8 (A)`, `OVR 1235.1 (S)`).
- **SSJ3 Kefla Tuning:** `kefla_ssj3_tf` buffed (`defMult: 1.28`, `DEF 187`, `32% Dodge`, `+5% DEF/turn (∞)`) → `DEF 1220.1 (S)`, `OFF 1828.4 (Z)`, `OVR 1542.1 (Z)`.
- **Full-Art Lightbox Viewers:** Both `dragon_ball_ki_clash.html` (`#gameArtLightbox`) and `dragon_ball_ki_clash_wiki.html` (`#artLightbox`) support clicking the character portrait in the detail modal to open the full uncropped artwork (`object-fit: contain`) with synced `Default` / `Alt Art #1` toggles (`angel_goku`, `ui_goku_ue_vegeta`). Wiki `ART_POS` covers all 21 tall/sparse-top cutouts (including `ssj4_kefla: '50% 42%'`).

## Art Invariants
- **WebP Conversion & External Asset Rule (Mandatory for All New Images):** Never embed base64 image data inside HTMLs or `data.js`. Convert every new PNG/JPEG into `.webp` using Pillow (`format="WEBP", quality=88, method=6`), preserving `RGBA` transparency (`convert("RGBA")` whenever the image has an alpha channel or palette transparency; otherwise `convert("RGB")`). Save files under `./webp/` using the exact matching layout:
  - **Wallpapers:** `./webp/wallpapers/<key>_desktop.webp?v=<YYYYMMDDx>` and `./webp/wallpapers/<key>_mobile.webp?v=<YYYYMMDDx>`
  - **Cutouts / Portraits:** `./webp/cutouts/<key_lower>.webp?v=<YYYYMMDDx>` (mapped to `<KEY_UPPER>_DATA_URI` in `KI_CLASH_ASSETS.cutouts`)
  - **Banners:** `./webp/banners/<banner_id>.webp?v=<YYYYMMDDx>` (mapped to `<banner_id>` in `KI_CLASH_ASSETS.banners`)
  - **UI:** `./webp/ui/<key_lower>.webp?v=<YYYYMMDDx>` (mapped to `<KEY_UPPER>_DATA_URI` in `KI_CLASH_ASSETS.ui`)
  Always keep `loading="lazy" decoding="async"` on card portrait `<img>` tags, bump `?v=` across `data.js` + both HTMLs, and run `audit_ki_clash.py` to verify all referenced WebP files exist on disk.
- **Banner Art Rule (`16:9` Mandatory):** Composite summon banners at **`1920×1080` (`16:9`) WebP** from the user's **unaltered original supplied PNG card arts** (never AI-redrawn). Match double metallic bevel border, corner diamonds, bottom-center title stack, and distinct palette. Never add banners as wallpapers.
  - **Banner Composition Standard (`build_banner.py`):** Every `1920×1080` (`16:9`) summon banner must use a custom themed energy-clash wallpaper (no characters, no text, no baked-in borders), unaltered original PNG cutouts (respecting requested relative height ratios, e.g., ~60% for smaller featured units), the house-style double metallic bevel border with corner diamonds, bold condensed display typography (`DIN Condensed Bold` / `Impact` fallback) with vertical gradient + dark stroke + subtle glow, and evenly spaced rarity rate pills (`R`, `SR`, `SSR`, `LR`). Run `python3 build_banner.py --banner <id>` to rebuild banners reproducibly.
- **Wallpaper Art Rule (`16:9` Desktop / `9:16` Mobile + Sub-Screen Dimming):** Build paired **`1920×1080` WebP desktop** + **`1080×1920` WebP mobile** backgrounds from unaltered original PNG cutouts (darkened left 40–45% on desktop, cutout in right focal zone, NO text/borders). Every `.cosmos-bg.wp-*` rule must use consistent `background-size: cover, cover; background-position: center, center center;` on both mobile and desktop. On baked-character wallpapers (`wp-garou`, `wp-vegitoblue`, `wp-erentitan`, `wp-blackrose`, `wp-chainedgoku`), hide `.beerus-stage` cleanly (no dead `.beerus-stage img` filter rules), clear `heroImg`, and dim `.cosmos-bg.mode-sub` (`opacity: 0.22` desktop / `0.16` mobile, `filter: blur(1px)`, `transition: opacity 0.45s ease, filter 0.45s ease`) via `applyWallpaperState()` so every wallpaper fades uniformly on Summon, Collection, and Battle. Keep both game and wiki synced.

## New Character Submission Format
- **Builder Tool:** `ki_clash_character_builder.html` (standalone offline helper beside the game — builds single or batched pipe lines + `Notes:` block).
- **One-Line Template (leave any blank — Gemini fills it in):**
  `Name | Rarity | Role | Series | Tags | Banner | Mechanic | Moves/Passive | Target Tier | Art`
- **Shorthand Allowed:** Missing trailing fields or empty slots (`| |`) are auto-designed to match the game's balance, wording standards (`cleanse debuffs`, `1 turn`/`2 turns`/`3 turns`, `(∞)`, `ignores DEF`, `Add. Atk`, `DR`, `Heal X%`), and existing banner/series pools.
- **Auto-Applied Rules:** `Transform` tag for transforming fighters, `Alt Art` tag for alt-art fighters, LR floor `>= 1000` overall (never `C`/`D`), and automatic `sync_wiki.py` + `audit_ki_clash.py` run after adding.
- **Valid Values:**
  - `Rarity`: `LR` | `SSR` | `SR` | `R`
  - `Role`: `Offense` | `Defense` | `Support`
  - `Series`: `DBS` | `DBZ` | `GT` | `SDBH` | `Super Hero` | `Collab`
  - `Banner`: `hakai` | `sdbh` | `dbs_saga` | `lr_surge` | `collab` | `buddy_summon`
  - `Mechanic` (optional): `None` | `Transform` | `Revive` | `Tag Switch` | `Alt Art` | `Buddy`
  - `Target Tier`: `Z` | `S+` | `S` | `A` | `B` | `C` | `D`

## Recent Additions
- **Partner + Enemy HP Transform (`ally_enemyHp`):** Transforms can require a specific ally on the active team **or** 4th bench (`reqAlly`, stored on `state.battle.player.benchId`) plus an enemy HP threshold (`enemyHpPct`). Smart Auto Team (`evaluateTeamScore`) grants a **`+420`** synergy bonus when the pair is together (e.g., `SSJ4 Kefla` + `Evil Kefla (Rosé)`).
- **Buddy Team Buffs:** `triggerBuddyProc` now supports `atkBuffPct`/`atkBuffTurns` (team-wide ATK buff, e.g., `Kaiba & Blue-Eyes White Dragon`) and `defBuffPct`/`defBuffTurns` (e.g., `Evil SSJ5 Kefla & Eevee`), and `transformUnit` copies `tf.buddy` onto transformed forms.

## Performance & Repo Hygiene
- **Battery Saver / Lite FX (`db_ki_clash_lite_fx`):** Settings toggle (`#liteFxToggleBtn`, auto-enabled on narrow touch screens if unset) disables `backdrop-filter`, `drop-shadow`/`blur`, `AuraCanvas` / Xmas snow, and CSS animations/transitions via `body.lite-fx` using `animation: none !important; transition: none !important;` (never `animation-play-state: paused`, which freezes `opacity: 0` entrance animations like `viewEnter`, `modalPop`, and `cardCascade`).
- **Wallpaper Only (Hide UI) Mode:** In `dragon_ball_ki_clash.html` Settings popover (`#wallpaperOnlyBtn`), hides all UI chrome and restores full-brightness wallpapers (`.cosmos-bg` / `.beerus-stage`). Exit via `#exitWallpaperOnlyBtn`, `Esc`, or double-click (session-only, never persisted across reload).
- **Wiki Header `↗ Game` Button:** Located in `.top-actions` directly to the left of `Cloud Sync` (`#btnOpenGame`). Exports the active squad when on the Team Builder tab with fighters loaded; otherwise opens `dragon_ball_ki_clash.html`.
- **Cloud Pull Backup Safety:** `cloudPull()` clears `db_ki_clash_pre_godmode_backup` whenever a non-God-Mode save is pulled so Restore Real Save cannot revert to a stale local snapshot.
- **Git Hygiene (`.gitignore`):** Excludes `prev backups/`, `*.prev`, `.DS_Store`, and `Pasted_Image_*.png` from GitHub Pages.
- **MVP Match History (`db_ki_clash_match_history_v1`, local-only):** Logs the last 10 battles (mode, stage/wave, win/loss, active 3 + bench, turns, MVP name & damage) in Settings → Match History (`<details id="matchHistoryDetails">`). Not pushed by `cloudPush()`.
- **Squad Bundle Export/Import (`?importSquad=`):** Supports both single-squad codes and `{ v: 2, type: "bundle", presets: [...] }` 10-slot Bench-aware preset bundles (`#exportBundleBtn`, labeled `Export All 10`).
- **Challenge Legal Fighter Filter:** Each of the 17 Challenge cards includes a `Filter` button (`data-chal-filter`) that opens Team Builder filtered to owned fighters passing `st.check(c)` (`state.activeChallengeFilterId`) with a `#teamChalFilterBanner` `Clear Filter` banner.


## Sync Status (2026-12-23 · `data.js?v=20261223j`)
- **Roster:** 140 playable fighters (4 UR, 43 LR, 48 SSR, 30 SR, 15 R | 59 Off, 38 Def, 43 Sup) / 158 wiki entries (including transformed/duo forms and all 4 UI/UE fusion branches).
- **Assets:** 115/115 WebP assets verified on disk (0 orphaned files, 0 embedded base64 in HTML), 11 wallpapers. All relative `./` paths verified case-exact for GitHub Pages.
- **Synergies (16 unique, synced Game & Wiki):** Added Saiyan Pride, Universe Survival, Grand Tour, Shadow Dragons, Time Patrol, Android Matrix, and Buu Saga. Game Team Builder pills are label-only and click to reveal bonuses.
- **Wiki Team Builder (`db_ki_clash_wiki_teams_v6`):** 32 preset squads (incl. Buddy units) under **Synergy / Carry / Stacking / Boss Killer / Custom**; 10-trait Kit Coverage (adds `revive` & `transform`); **Blend Forms** evaluation toggle (rewards stronger Transform/Duo/Revive/Buddy forms, penalizes weaker forms); **🎲 Random** button; **dynamic `ROSTER`-based HP/ATK/DEF stat bar caps**.
- **Balance Highlights:** Z-tier Supports added — **Grand Priest (Final Form)** (`1498.3 Z`), **Evil SSJ5 Kefla & Eevee** (`1493.5 Z`), **Aeos (Time Power Unleashed)** (`1485.1 Z`). Base **Grand Priest** (`1207.2 S`), **Aeos** (`1211.3 S`), **Dark Magician Girl** (`1212.5 S`), **SSJ4 Kefla** (`1213.5 S`, `SUP 1305.6`), **Kefla** base HP buffed (`1460 → 1550`).
- **Presentation & QoL:** Transform/Tag-Switch cut-in overlay, Crit slash & Dodge afterimage juice, modernized Summon Results pity bar & card backs, clean Bench thumbnail (name-based fallback, no saga badge), Collection `#colSearch` `×` clear + Reset button + `/` & `Esc` shortcuts, Game **📋 Copy Summary** button, floating back-to-top buttons, scroll paint optimizations (`content-visibility: auto`, lazy/async decoding).
- **Pros / Cons:** Removed `"No major structural weaknesses — strong all-rounder"` filler; empty `cons` hides the Cons panel cleanly. Deeper checks now flag missing Crit/Add. Atk/ATK stacking, `< 2.8x` Ult multipliers, and missing self Ki battery.

- **Tier Cutoffs (Overall):** Z+ ≥ 1580 · Z ≥ 1500 · S+ ≥ 1320 · S ≥ 1180 · A ≥ 1020 · B ≥ 950 · C ≥ 900 · D < 900 (SSR floor: C / 900; LR floor: B / 1000). **Sub-tiers** include `Z+` across Offense, Defense, and Support (role-filtered).
- **Balance & Combat (2026-12-23):** Base HP scaled `+30%` (nearest 10) across game & wiki; enemy/CPU `ignoreDef` capped at **60% DEF pierce** and CPU crits capped at **1.25×** (player 1.5×). All 4 UI/UE fusion branches (`ui_gogeta`, `ue_gogeta`, `ui_vegito`, `ue_vegito`) enabled (`ready: true`).
- **QoL & UI (2026-12-23):** `⇄ FUSES` slot badge + `Auto-Fuse: ON/OFF` toggle; `⇄` Swap with Bench button; Guts/Griffith `S x/5` (`BA`) & `B x/4` (`FEMTO`) pills; Turn-Start passive summary badge; Match History search + `★ Pin` (preserved past 15-log cap); MVP damage breakdown tooltip & click toggle; Collection `View: All / Owned / Missing` cycle; Challenge **First-Clear Only** filter + `PB Xt` best-turn tracking on Ladder & Challenges; global shortcuts (`/` quick search, `Esc` close modals, `1`–`3` select fighters, `Space` end turn); custom double-click armed confirms replacing native `window.confirm()`; live dynamic wiki header counts; restyled `ki_clash_character_builder.html` with 4-star Dragon Ball SVG logo, `UR`, `Z+`, and inline live tier preview.
- **Note on `score_ki_clash.py`:** Dry-run formula outputs raw un-normalized scores (e.g., `1178.6–4683.5` for LRs) rather than the calibrated wiki `overall` scale (`1008.9–1718.1`). Do not overwrite wiki scores with raw dry-run output without normalizing first.
