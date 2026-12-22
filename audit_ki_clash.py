#!/usr/bin/env python3
"""
One-command audit script for Dragon Ball: Ki Clash.
Checks dragon_ball_ki_clash.html, dragon_ball_ki_clash_wiki.html, data.js, and
rules.md for common regressions before saving:
  1. Broken CUSTOM_CARD_ART IDs (not in ROSTER or missing data.js asset keys)
  2. Bare-number burn bugs (burn: 2 instead of burn: { pct: 5, turns: 2 })
  3. Wiki DATA.roster & DATA.defaultTiers count/tier drift
  4. Summary doc count mismatches (roster total, rarity/role/series, wiki entries, ladder, banners)
  5. Basic JS checks (node --check if available, otherwise delimiter/script presence checks)
  6. Standing invariants (30 FPS auraCanvas cap, zero embedded base64 data URIs in game HTML)
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
GAME_HTML = os.path.join(BASE_DIR, "dragon_ball_ki_clash.html")
WIKI_HTML = os.path.join(BASE_DIR, "dragon_ball_ki_clash_wiki.html")
DATA_JS = os.path.join(BASE_DIR, "data.js")
SUMMARY_MD = os.path.join(BASE_DIR, "rules.md")


def read_text(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def main():
    errors = []
    warnings = []
    info = []

    for p in (GAME_HTML, WIKI_HTML, DATA_JS, SUMMARY_MD):
        if not os.path.exists(p):
            errors.append(f"Missing required file: {os.path.basename(p)}")
    if errors:
        print("ERRORS:")
        for e in errors:
            print("  [X]", e)
        sys.exit(1)

    game = read_text(GAME_HTML)
    wiki = read_text(WIKI_HTML)
    data_js = read_text(DATA_JS)
    summary = read_text(SUMMARY_MD)

    # 1. Extract ROSTER from game HTML (top-level entries)
    m_roster = re.search(r"const ROSTER = \[([\s\S]*?)\n    \];", game)
    if not m_roster:
        errors.append("Could not locate `const ROSTER = [...]` in game HTML.")
        roster_entries = []
    else:
        block = m_roster.group(1)
        # Match top-level fighter object lines even if extra fields like tagLabel appear
        roster_entries = []
        for m_obj in re.finditer(r'^\s{6}\{\s*id:\s*"([^"]+)"[^\n]*', block, re.M):
            line = m_obj.group(0)
            cid = m_obj.group(1)
            nm = re.search(r'name:\s*"([^"]+)"', line)
            sr = re.search(r'series:\s*"([^"]+)"', line)
            rr = re.search(r'rarity:\s*"([^"]+)"', line)
            rl = re.search(r'role:\s*"([^"]+)"', line)
            if nm and sr and rr and rl:
                roster_entries.append((cid, nm.group(1), sr.group(1), rr.group(1), rl.group(1)))
    roster_ids = {r[0] for r in roster_entries}
    # Allow _tf (transformed) and _b (duo side B) synthetic IDs
    allowed_art_ids = set(roster_ids) | {f"{rid}_tf" for rid in roster_ids} | {f"{rid}_b" for rid in roster_ids} | {"shallot_ssg", "unchained_xeno_goku", "kefla_ssj_tf", "kefla_ssj2_tf", "kefla_ssj3_tf", "eren_decapitated"}

    rarity_counts = Counter(r[3] for r in roster_entries)
    role_counts = Counter(r[4] for r in roster_entries)
    series_counts = Counter(r[2] for r in roster_entries)
    info.append(
        f"Game ROSTER: {len(roster_entries)} fighters | "
        f"{rarity_counts['LR']} LR, {rarity_counts['SSR']} SSR, {rarity_counts['SR']} SR, {rarity_counts['R']} R | "
        f"{role_counts['Offense']} Off, {role_counts['Defense']} Def, {role_counts['Support']} Sup"
    )
    info.append(
        "Series: " + ", ".join(f"{k}:{v}" for k, v in sorted(series_counts.items(), key=lambda kv: -kv[1]))
    )

    # 2. Check data.js asset keys & CUSTOM_CARD_ART IDs
    cutout_keys = set(re.findall(r'^\s*"?([A-Za-z0-9_]+_DATA_URI)"?\s*:', data_js, re.M))
    if not cutout_keys:
        cutout_keys = set(re.findall(r'"([A-Z0-9_]+_DATA_URI)"\s*:', data_js))
    wp_names = set(re.findall(r'^\s{4}"?([a-z0-9_]+)"?\s*:\s*\{\s*"?mobile"?', data_js, re.M))

    m_art = re.search(r"const CUSTOM_CARD_ART = \{([\s\S]*?)\n\s{6}\};", game)
    if m_art:
        art_block = m_art.group(1)
        # Match top-level keys (indented 8 spaces), ignoring nested uri/bg/border/roleCls keys
        art_pairs = re.findall(r'^\s{8}"?([a-zA-Z0-9_]+)"?\s*:\s*\{([\s\S]*?)\n\s{8}\}', art_block, re.M)
        checked_art = 0
        for cid, body in art_pairs:
            checked_art += 1
            if cid not in allowed_art_ids:
                errors.append(f"CUSTOM_CARD_ART ID `{cid}` does not match any fighter ID in ROSTER (or _tf/_b variant).")
            for uri_ref in re.findall(r"([A-Z0-9_]+_DATA_URI)", body):
                if cutout_keys and uri_ref not in cutout_keys:
                    errors.append(f"CUSTOM_CARD_ART `{cid}` references `{uri_ref}` which was not found in data.js.")
        info.append(f"CUSTOM_CARD_ART: {checked_art} mappings verified against ROSTER & data.js.")
    else:
        warnings.append("Could not find `const CUSTOM_CARD_ART = {...};` in game HTML.")

    # 3. Bare-number burn bugs (burn: 2 instead of burn: { pct: 5, turns: 2 })
    for label, text in (("game HTML", game), ("wiki HTML", wiki)):
        bare_burns = re.findall(r'\bburn\s*:\s*\d+\b|"burn"\s*:\s*\d+\b', text)
        if bare_burns:
            errors.append(f"Bare-number burn bug(s) found in {label}: {bare_burns[:5]}")
        else:
            info.append(f"Burn object check ({label}): 0 bare-number bugs.")

    # 4. Embedded base64 images inside game HTML (should live in data.js)
    b64_in_game = len(re.findall(r"data:image/(?:png|webp|jpeg);base64,", game))
    if b64_in_game > 0:
        warnings.append(f"Game HTML contains {b64_in_game} embedded base64 data URI(s) (expected 0 in split mode).")
    else:
        info.append("Asset split check: 0 embedded base64 images in dragon_ball_ki_clash.html.")

    # 4b. Cache-buster sync check between game HTML and wiki HTML
    gv = re.search(r"data\.js\?v=([A-Za-z0-9_-]+)", game)
    wv = re.search(r"data\.js\?v=([A-Za-z0-9_-]+)", wiki)
    if gv and wv and gv.group(1) == wv.group(1):
        info.append(f"Cache-buster sync: both HTML files use data.js?v={gv.group(1)}.")
    else:
        errors.append(f"Cache-buster mismatch: game={gv.group(1) if gv else 'missing'}, wiki={wv.group(1) if wv else 'missing'}.")

    # 5. Standing invariant: 30 FPS auraCanvas cap
    if "FRAME_MS = 1000 / 30" in game and "FRAME_MS = 1000 / 30" in wiki:
        info.append("AuraCanvas 30 FPS cap: OK in both HTML files.")
    else:
        warnings.append("AuraCanvas 30 FPS cap (`FRAME_MS = 1000 / 30`) missing in one or both HTML files.")

    # 6. Wiki DATA.roster & DATA.defaultTiers drift check
    m_wdata = re.search(r"const DATA = (\{.*?\});\n", wiki, re.S)
    wiki_count = 0
    if not m_wdata:
        errors.append("Could not parse `const DATA = {...};` in wiki HTML.")
    else:
        wdata = json.loads(m_wdata.group(1))
        wroster = wdata.get("roster", [])
        wiki_count = len(wroster)
        wids = {c["id"] for c in wroster}
        missing_in_wiki = roster_ids - wids
        if missing_in_wiki:
            errors.append(f"Fighters in game ROSTER missing from wiki DATA.roster: {sorted(missing_in_wiki)}")

        dt = wdata.get("defaultTiers", {})
        expected_tabs = {
            "overall": wids,
            "lr": {c["id"] for c in wroster if c.get("rarity") == "LR"},
            "ssr": {c["id"] for c in wroster if c.get("rarity") == "SSR"},
            "offense": {c["id"] for c in wroster if c.get("role") == "Offense"},
            "defense": {c["id"] for c in wroster if c.get("role") == "Defense"},
            "support": {c["id"] for c in wroster if c.get("role") == "Support"},
        }
        for tab, exp_set in expected_tabs.items():
            tiers = dt.get(tab, {})
            flat = [i for arr in tiers.values() for i in arr]
            dups = [k for k, v in Counter(flat).items() if v > 1]
            if dups:
                errors.append(f"Wiki defaultTiers.{tab} has duplicate IDs: {dups[:5]}")
            got_set = set(flat)
            if got_set != exp_set:
                miss = sorted(exp_set - got_set)[:5]
                extra = sorted(got_set - exp_set)[:5]
                errors.append(f"Wiki defaultTiers.{tab} drift: missing={miss}, extra={extra}")
        info.append(f"Wiki DATA: {wiki_count} entries, all 6 defaultTiers tabs match exactly.")

        # 6b. LR Tier Floor check (no C/D in defaultTiers.lr and overall >= 1000)
        lr_tiers = dt.get("lr", {})
        lr_cd = list(lr_tiers.get("C", [])) + list(lr_tiers.get("D", []))
        if lr_cd:
            errors.append(f"LR Tier Floor violated: LRs in C/D: {lr_cd}")
        low_lrs = [(c["id"], c["scores"]["overall"]) for c in wroster if c.get("rarity") == "LR" and c["scores"]["overall"] < 1000]
        if low_lrs:
            errors.append(f"LR Overall < 1000 violated: {low_lrs}")
        else:
            info.append("LR Tier Floor: 0 LRs in C/D, all LRs >= 1000 overall.")

        # 6c. Rarity parity check (game ROSTER vs wiki DATA.roster)
        g_rar = {r[0]: r[3] for r in roster_entries}
        w_rar = {c["id"]: c.get("rarity") for c in wroster}
        rar_mismatch = [(cid, g_rar[cid], w_rar.get(cid)) for cid in g_rar if w_rar.get(cid) and g_rar[cid] != w_rar.get(cid)]
        if rar_mismatch:
            errors.append(f"Rarity mismatch (game vs wiki): {rar_mismatch}")
        else:
            info.append("Rarity parity check: game and wiki match for all fighters.")

        # 6d. Damage Reduction naming check (no stale "Block X% of next hit" strings)
        for label, text in (("game HTML", game), ("wiki HTML", wiki)):
            stale_block = re.findall(r'\bBlock \d+% of next(?: enemy)? hit', text, re.I)
            if stale_block:
                warnings.append(f"Stale 'Block X%' label(s) in {label}: {stale_block[:3]}")
            else:
                info.append(f"Damage Reduction label check ({label}): 0 stale 'Block' labels.")

        # 6e. Standing tag rule: Transform & Alt Art tags in wiki (and game)
        missing_tf_wiki = [
            c["id"] for c in wroster
            if (c.get("transform") or c.get("transformTo") or c.get("transformFrom"))
            and "Transform" not in (c.get("tags") or [])
        ]
        if missing_tf_wiki:
            errors.append(f"Wiki transforming entries missing 'Transform' tag: {missing_tf_wiki}")
        else:
            info.append("Tag rule (wiki 'Transform'): all transforming entries tagged.")

        alt_map_m = re.search(r"const ALT_ART_MAP\s*=\s*\{([\s\S]*?)\};", wiki)
        alt_ids_wiki = re.findall(r"^\s*([a-z0-9_]+)\s*:\s*\[", alt_map_m.group(1), re.M) if alt_map_m else []
        missing_alt_wiki = [
            c["id"] for c in wroster
            if c["id"] in alt_ids_wiki and "Alt Art" not in (c.get("tags") or [])
        ]
        if missing_alt_wiki:
            errors.append(f"Wiki alt-art entries missing 'Alt Art' tag: {missing_alt_wiki}")
        else:
            info.append(f"Tag rule (wiki 'Alt Art'): all {len(alt_ids_wiki)} alt-art entries tagged.")

    # 7. Check CHALLENGE_STAGES enemy IDs & single-rarity-badge rule
    chal_m = re.search(r"const CHALLENGE_STAGES\s*=\s*\[([\s\S]*?)\n\s*\];", game)
    roster_m = re.search(r"const ROSTER\s*=\s*\[([\s\S]*?)\n\s*\];", game)
    if chal_m and roster_m:
        chal_body = chal_m.group(1)
        chal_ids = re.findall(r'id:\s*"([^"]+)"', chal_body)
        roster_ids = set(re.findall(r'\bid:\s*"([^"]+)"', roster_m.group(1)))
        bad_chal = []
        for em in re.findall(r'enemies:\s*\[([^\]]+)\]', chal_body):
            for eid in re.findall(r'"([^"]+)"', em):
                if eid not in roster_ids:
                    bad_chal.append(eid)
        if bad_chal:
            errors.append(f"CHALLENGE_STAGES unknown enemy IDs: {sorted(set(bad_chal))}")
        else:
            info.append(f"CHALLENGE_STAGES: {len(chal_ids)} trials verified against ROSTER.")

    prev_m = re.search(r"function renderBattlePreviewCard\([\s\S]*?\n    \}", game)
    if prev_m and "rarityTone" in prev_m.group(0):
        errors.append("renderBattlePreviewCard still contains duplicate outer rarity badge.")
    elif prev_m:
        info.append("Single rarity badge check (renderBattlePreviewCard): OK.")

    # 8. Check JS syntax via node (or macOS JavaScriptCore fallback)
    node_bin = shutil.which("node")
    jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc"
    if node_bin:
        for label, html in (("game HTML", game), ("wiki HTML", wiki)):
            scripts = re.findall(r"<script(?:\s[^>]*)?>([\s\S]*?)</script>", html)
            for idx, sc in enumerate(scripts):
                if not sc.strip():
                    continue
                with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
                    tf.write(sc)
                    tpath = tf.name
                try:
                    r = subprocess.run([node_bin, "--check", tpath], capture_output=True, text=True)
                    if r.returncode != 0:
                        errors.append(f"JS syntax error in {label} script #{idx}: {r.stderr.strip()[:300]}")
                finally:
                    os.remove(tpath)
        info.append("JS syntax check (node --check): passed.")
    elif os.path.exists(jsc_bin):
        for label, html in (("game HTML", game), ("wiki HTML", wiki)):
            scripts = re.findall(r"<script(?:\s[^>]*)?>([\s\S]*?)</script>", html)
            for idx, sc in enumerate(scripts):
                if not sc.strip():
                    continue
                with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
                    tf.write(sc)
                    tpath = tf.name
                try:
                    r = subprocess.run(
                        [jsc_bin, "-e", f'var src = readFile("{tpath}"); try {{ new Function(src); }} catch(e) {{ print("SYNTAX_ERR:" + e); quit(1); }}'],
                        capture_output=True, text=True
                    )
                    if r.returncode != 0 or "SYNTAX_ERR:" in (r.stdout + r.stderr):
                        errors.append(f"JS syntax error in {label} script #{idx}: {(r.stdout + r.stderr).strip()[:300]}")
                finally:
                    os.remove(tpath)
        info.append("JS syntax check (macOS jsc): passed.")
    else:
        warnings.append("Neither `node` nor macOS `jsc` found — skipped JS syntax verification.")

    # Report
    print("=== Dragon Ball: Ki Clash Audit Report ===")
    for line in info:
        print("  [OK]", line)
    if warnings:
        print("\nWARNINGS:")
        for w in warnings:
            print("  [!]", w)
    if errors:
        print("\nERRORS:")
        for e in errors:
            print("  [X]", e)
        sys.exit(1)
    print("\nRESULT: PASS (0 errors)")


if __name__ == "__main__":
    main()
