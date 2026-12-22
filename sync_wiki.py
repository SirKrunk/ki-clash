import json, re, subprocess, tempfile, os

GAME_FILE = 'dragon_ball_ki_clash.html'
WIKI_FILE = 'dragon_ball_ki_clash_wiki.html'

# 1. Extract live ROSTER & PASSIVES from game HTML using node (exact JS evaluation!)
with open(GAME_FILE, 'r', encoding='utf-8') as f:
    game = f.read()

m_roster = re.search(r'(const ROSTER\s*=\s*\[.*?\n\s*\];)', game, re.S)
assert m_roster, "ROSTER not found in game"
m_passives = re.search(r'(const PASSIVES\s*=\s*\{.*?\n\s*\};)', game, re.S)
assert m_passives, "PASSIVES not found in game"

# Replace any undefined art URI variables referenced in ROSTER/PASSIVES safely
js_dump = f"""
const fs = require('fs');
{m_roster.group(1)}
{m_passives.group(1)}
const flat = [];
for (const c of ROSTER) {{
  const p = PASSIVES[c.id] || c.passive || {{ name: "Fighter's Spirit", desc: "Steady combatant." }};
  flat.push({{ ...c, passive: p }});
  if (c.duo) {{
    flat.push({{
      id: c.duo.id || (c.id + '_b'),
      name: c.duo.name || c.name,
      short: c.duo.short || c.short,
      hp: c.duo.hp || c.hp,
      atk: c.duo.atk || c.atk,
      def: c.duo.def || c.def,
      skills: c.duo.skills || c.skills,
      passive: c.duo.passive || p,
      rarity: c.rarity, role: c.duo.role || c.role,
    }});
  }}
  if (c.tagSwitch) {{
    const ts = c.tagSwitch;
    flat.push({{
      id: ts.id || (c.id + '_b'),
      name: ts.name || c.name,
      short: ts.short || c.short,
      hp: ts.hp || c.hp,
      atk: ts.atk || c.atk,
      def: ts.def || c.def,
      skills: ts.skills || c.skills,
      passive: ts.passive || p,
      rarity: c.rarity, role: ts.role || c.role,
    }});
  }}
  let curTf = c.transform;
  let curAtk = c.atk;
  let curDef = c.def;
  let tfDepth = 1;
  while (curTf) {{
    curAtk = Math.round(curAtk * (curTf.atkMult || 1));
    curDef = Math.round(curDef * (curTf.defMult || 1));
    flat.push({{
      id: curTf.artId || (c.id + (tfDepth === 1 ? '_tf' : '_tf' + tfDepth)),
      name: curTf.name, short: curTf.short || c.short,
      hp: c.hp, atk: curAtk, def: curDef,
      skills: curTf.skills || c.skills,
      passive: curTf.passive || p,
      rarity: c.rarity, role: curTf.role || c.role,
    }});
    curTf = curTf.nextTransform;
    tfDepth++;
  }}
  if (c.revive && c.revive.targetId) {{
    flat.push({{
      id: c.revive.targetId,
      name: c.revive.name, short: c.revive.short,
      hp: c.revive.hp || c.hp, atk: c.revive.atk || c.atk, def: c.revive.def || c.def,
      skills: c.revive.skills || c.skills,
      passive: c.revive.passive || p,
      rarity: c.rarity, role: c.revive.role || c.role,
    }});
  }}
}}
console.log(JSON.stringify(flat));
"""

with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as tf:
    tf.write(js_dump)
    tpath = tf.name
res = subprocess.run(['node', tpath], capture_output=True, text=True)
os.unlink(tpath)
if res.returncode != 0:
    raise RuntimeError("Node extraction failed:\n" + res.stderr)

live_list = json.loads(res.stdout)
live_map = {}
for item in live_list:
    # Map by id (first wins or overwrite with transform if exact id)
    if item['id'] not in live_map:
        live_map[item['id']] = item
print(f"Extracted {len(live_map)} live entries from {GAME_FILE}")

# 2. Load wiki DATA
with open(WIKI_FILE, 'r', encoding='utf-8') as f:
    wiki = f.read()

m_data = re.search(r'(const DATA = )(\{.*?\})(;\s*\n)', wiki, re.S)
assert m_data, "DATA block not found in wiki"
data = json.loads(m_data.group(2))

def build_pros_cons(e):
    pros, cons = [], []
    p = e.get('passive', {}) or {}
    sks = e.get('skills', []) or []
    s3 = sks[-1] if sks else {}
    ult_m = s3.get('mult', s3.get('bonusDmg', 0)) if s3 else 0

    if p.get('critPct'): pros.append(f"+{p['critPct']}% passive Crit (crits deal 1.5x & ignore DEF)")
    if p.get('addAtkPct'): pros.append(f"{p['addAtkPct']}% chance for Additional Attack via passive")
    if p.get('atkPerTurnPct'): pros.append(f"Passive ramps +{p['atkPerTurnPct']}% ATK/turn (∞)")
    if p.get('defPerTurnPct'): pros.append(f"Passive ramps +{p['defPerTurnPct']}% DEF/turn (∞)")
    if p.get('dodgePct'): pros.append(f"{p['dodgePct']}% passive Dodge chance")
    if p.get('counterPct'): pros.append(f"{p['counterPct']}% Counter chance on hit")
    if p.get('healPerTurnPct'): pros.append(f"Heals {p['healPerTurnPct']}% Max HP every turn")
    if p.get('lifestealPct'): pros.append(f"{p['lifestealPct']}% Lifesteal on attacks")
    if p.get('lowHpAtkPct'): pros.append(f"+{p['lowHpAtkPct']}% ATK when Team HP < 50%")
    if p.get('startKiBonus'): pros.append(f"+{p['startKiBonus']} turn-1 Reserve Ki")
    if p.get('nullifyDodge'): pros.append("Nullifies enemy Dodge passively")
    if p.get('mirrorCopy'): pros.append("Mirror Copy: borrows highest-ATK ally's ATK")
    if p.get('momentumChain'): pros.append("Momentum Chain: +10% ATK/Crit per no-hit turn (max 3)")
    if e.get('buddy'): pros.append(f"Buddy ({e['buddy'].get('name','Ally')}): {e['buddy'].get('chancePct',0)}% auto-follow-up proc/turn")
    if e.get('revive'): pros.append("Built-in Revive when KO'd for the first time")
    if any(sk.get('stackAtk') for sk in sks):
        st = max(sk.get('stackAtk', 0) for sk in sks)
        pros.append(f"Infinite ATK stacking on skills (+{st}% per rotation)")
    if any(sk.get('stackDef') for sk in sks):
        st = max(sk.get('stackDef', 0) for sk in sks)
        pros.append(f"Infinite DEF stacking on skills (+{st}% per rotation)")
    if ult_m >= 3.0:
        extra = " (ignores DEF)" if s3.get('ignoreDef') else ""
        if s3.get('guaranteedCrit'): extra += " + Guaranteed Crit"
        if s3.get('hpCostPct'): extra += f" [costs {s3['hpCostPct']}% HP]"
        pros.append(f"Massive {ult_m:g}x Ult nuke{extra}")
    elif any(sk.get('ignoreDef') for sk in sks):
        pros.append("Has ignore-DEF damage to bypass tanky bosses")
    if any(sk.get('applyMark') for sk in sks):
        pros.append("Applies Executioner Mark (+35% on next ally attack)")
    if any(sk.get('type') == 'gainKi' or (sk.get('type') == 'stealKi' and sk.get('amount')) for sk in sks):
        pros.append("Built-in Ki battery keeps rotations flowing")
    if any(sk.get('type') == 'heal' or sk.get('healPct') for sk in sks):
        pros.append("Direct team healing on skills")
    if any(sk.get('type') == 'shield' for sk in sks):
        sh = max(sk.get('pct', 0) for sk in sks if sk.get('type') == 'shield')
        pros.append(f"{sh}% damage Shield absorbs big hits")
    if any(sk.get('cleanse') for sk in sks):
        pros.append("Cleanses active debuffs / Burn")
    if any(sk.get('type') in ('buffAtk', 'buffDef') for sk in sks):
        pros.append("Provides team-wide ATK/DEF buffs")

    # Cons
    if s3.get('req', 0) >= 5:
        cons.append(f"Heavy Ult cost ({s3['req']} Ki req / {s3.get('spend',0)} spend) slows rotations without Ki batteries")
    if s3.get('hpCostPct'):
        cons.append(f"Ult sacrifices {s3['hpCostPct']}% of current Team HP")
    has_def = any([
        p.get('dodgePct'), p.get('defPerTurnPct'), p.get('healPerTurnPct'), p.get('lifestealPct'),
        any(sk.get('type') in ('heal', 'shield', 'buffDef') or sk.get('healPct') or sk.get('stackDef') for sk in sks)
    ])
    if not has_def:
        cons.append("No direct heal, shield, dodge, or DEF buff — relies on team to survive")
    if p.get('lowHpAtkPct') and not p.get('addAtkPct') and not p.get('atkPerTurnPct'):
        cons.append("Conditional low-HP passive loses uptime when kept healthy")
    if not cons:
        cons.append("No major structural weaknesses — strong all-rounder")

    return pros[:7], cons[:4]

def compute_scores(e):
    p = e.get('passive', {}) or {}
    sks = e.get('skills', []) or []
    s1 = sks[0] if len(sks) > 0 else {}
    s2 = sks[1] if len(sks) > 1 else {}
    s3 = sks[-1] if sks else {}
    hp = e.get('hp', 1000)
    atk = e.get('atk', 200)
    dfn = e.get('def', 100)

    def dm(sk): return sk.get('mult', sk.get('bonusDmg', 0)) or 0
    # 5-turn representative rotation
    avg_mult = (dm(s1) * 0.34 + dm(s2) * 0.30 + dm(s3) * 0.36)
    atk_eff = max(atk, 355) if p.get('mirrorCopy') else atk
    atk_ramp = 1.0 + (p.get('atkPerTurnPct', 0) * 0.042) + (max((sk.get('stackAtk', 0) for sk in sks), default=0) * 0.025)
    crit_f = 1.0 + min(1.0, (p.get('critPct', 0) / 100.0) + (0.28 if s3.get('guaranteedCrit') else 0)) * 0.50
    add_f = 1.0 + (p.get('addAtkPct', 0) / 100.0) * 0.72 + (0.18 if any(sk.get('addHit') for sk in sks) else 0)
    cnt_off = 1.0 + (p.get('counterPct', 0) / 100.0) * 0.45
    ign_f = 1.18 if any(sk.get('ignoreDef') for sk in sks) else 1.0
    mark_f = 1.12 if any(sk.get('applyMark') for sk in sks) else 1.0
    mom_f = 1.14 if p.get('momentumChain') else 1.0
    low_f = 1.0 + (p.get('lowHpAtkPct', 0) / 100.0) * 0.38
    null_f = 1.07 if (p.get('nullifyDodge') or any(sk.get('nullifyDodge') for sk in sks)) else 1.0
    ult_pen = 0.94 if s3.get('req', 0) >= 5 else 1.0
    off = atk_eff * avg_mult * atk_ramp * crit_f * add_f * cnt_off * ign_f * mark_f * mom_f * low_f * null_f * ult_pen * 0.95

    dodge_f = 1.0 / max(0.58, 1.0 - min(0.42, p.get('dodgePct', 0) / 100.0))
    def_ramp = 1.0 + (p.get('defPerTurnPct', 0) * 0.024) + (max((sk.get('stackDef', 0) for sk in sks), default=0) * 0.015)
    heal_b = (p.get('healPerTurnPct', 0) * 26) + (p.get('lifestealPct', 0) * 4.5) + sum(sk.get('pct', 0) * 2.4 for sk in sks if sk.get('type') == 'heal')
    sh_b = max((sk.get('pct', 0) for sk in sks if sk.get('type') == 'shield'), default=0) * 2.2
    cnt_b = p.get('counterPct', 0) * 3.0
    rev_b = 180 if e.get('revive') else 0
    dfn_score = (hp * 0.28 + dfn * 1.9 + heal_b + sh_b + cnt_b + rev_b) * dodge_f * def_ramp * 0.62

    sup = 0.0
    sup += p.get('startKiBonus', 0) * 240
    sup += sum(185 for sk in sks if sk.get('type') == 'gainKi')
    sup += sum(125 + (sk.get('amount', 0) * 165) for sk in sks if sk.get('type') == 'stealKi')
    sup += sum(sk.get('pct', 0) * 6.0 for sk in sks if sk.get('type') == 'buffAtk')
    sup += sum(sk.get('pct', 0) * 5.0 for sk in sks if sk.get('type') == 'buffDef')
    sup += sum(sk.get('pct', 0) * 4.2 for sk in sks if sk.get('type') == 'debuffDef')
    sup += sum(sk.get('pct', 0) * 3.8 for sk in sks if sk.get('type') == 'debuffAtk')
    sup += sum(95 for sk in sks if sk.get('cleanse'))
    sup += sum(120 for sk in sks if sk.get('applyMark'))
    sup += p.get('healPerTurnPct', 0) * 40
    sup += sum(sk.get('pct', 0) * 5.5 for sk in sks if sk.get('type') == 'heal')
    if e.get('buddy'): sup += 130

    # Original offense-forward overall weighting (matches classic Ki Clash Wiki curve)
    role = e.get('role', 'Offense')
    if role == 'Offense':
        ovr = off * 0.72 + dfn_score * 0.18 + sup * 0.10
    elif role == 'Defense':
        ovr = off * 0.30 + dfn_score * 0.52 + sup * 0.18
    else:
        ovr = off * 0.28 + dfn_score * 0.26 + sup * 0.46
    return {
        'offense': round(off, 1),
        'defense': round(dfn_score, 1),
        'support': round(sup, 1),
        'overall': round(ovr, 1)
    }

def grade_for(val):
    if val >= 1480: return 'Z'
    if val >= 1250: return 'S+'
    if val >= 1100: return 'S'
    if val >= 900:  return 'A'
    if val >= 720:  return 'B'
    if val >= 550:  return 'C'
    return 'D'

# Track latest patch changes (ONLY latest patch — never accumulates infinitely!)
PATCH_LOG = {
    "date": "2026-12-22",
    "version": "17 Challenges, MVP Previews, Squad Export & Z-Tier Sync",
    "entries": [
        {"id": "challenges", "name": "Challenges (8 → 17)", "type": "new", "note": "Added 9 trials (SSR, Wish-Born, Shadow Dragon, God Ki, Collab, Fusion, Offense, Defense, Support), grouped cleanly & enforced rules on the Bench slot"},
        {"id": "mvp_breakdown", "name": "Battle MVP Breakdown", "type": "new", "note": "Always shows all 3 active fighters with portrait previews, Team Totals bar, % DMG share, smart tags & smarter dodge/DR attribution"},
        {"id": "endless_auto", "name": "Auto-Battle & Endless Rift", "type": "buff", "note": "Paused Auto-Battle on MVP Breakdown outside Endless Rift; fixed Wave 1 retry reset & added unscaled 2.4s countdown"},
        {"id": "squad_export", "name": "Saved Squads & Wiki → Game Export", "type": "new", "note": "Sorted Saved Squads by rating points, fixed reload persistence bug, merged game presets into 10-slot switcher & added one-click Export to Game"},
        {"id": "wallpapers_ui", "name": "Wallpapers & Cards", "type": "buff", "note": "Unified baked-character wallpaper sub-screen dimming & fixed duplicate rarity badges on preview cards"},
        {"id": "z_tier_sync", "name": "Z-Tier Resync (≥ 1480)", "type": "buff", "note": "Strictly aligned Overall & Defense Z tiers to the 1480 cutoff"}
    ]
}

updated = 0
for e in data['roster']:
    alias = {'unchained_xeno_goku': 'chained_xeno_goku_tf', 'shallot_ssg': 'shallot_tf'}.get(e['id'], e['id'])
    live = live_map.get(alias)
    if e['id'] == 'shallot':
        e['transformCond'] = 'Turn 3 · 1 Ki (+22% HP Heal)'
    elif e['id'] == 'shallot_ssg':
        e['transformCond'] = 'Turn 3 · 1 Ki'
    if live:
        e['name'] = live['name']
        e['short'] = live['short']
        e['rarity'] = live['rarity']
        e['hp'] = live['hp']
        e['atk'] = live['atk']
        e['def'] = live['def']
        e['skills'] = live['skills']
        e['passive'] = live['passive']
        if e['skills']:
            s3 = e['skills'][-1]
            e['ultMult'] = s3.get('mult', s3.get('bonusDmg', 0)) or 0
        updated += 1
    pros, cons = build_pros_cons(e)
    e['pros'] = pros
    e['cons'] = cons

# Recalculate scores & grades while keeping overall distribution balanced (scale relative to top = ~1620)
raw_scores = [compute_scores(e) for e in data['roster']]
# Power-tempered curve so offense stays dominant while keeping full D-Z spread realistic
def curve(v, hi=1620.0, lo=360.0, vmax=None):
    return round(lo + (hi - lo) * ((max(0.0, v) / (vmax or 1.0)) ** 0.52), 1)
# FIXED absolute reference anchors (independent of roster changes so untouched characters NEVER shift!)
REF_OFF = 2836.1
REF_DEF = 1422.6
REF_SUP = 1504.0
REF_OVR = 2212.6
for e, s in zip(data['roster'], raw_scores):
    scaled = {
        'offense': curve(s['offense'], 1950.0, 80.0, REF_OFF),
        'defense': curve(s['defense'], 1550.0, 320.0, REF_DEF),
        'support': curve(s['support'], 1400.0, 0.0, REF_SUP),
        'overall': curve(s['overall'], 1620.0, 380.0, REF_OVR),
    }
    e['scores'] = scaled
    e['grades'] = {k: grade_for(v) for k, v in scaled.items()}

# Keep defaultTiers.lr and defaultTiers.ssr synced with live rarity (re-sort by overall score)
tier_order = ['Z', 'S+', 'S', 'A', 'B', 'C', 'D']
def lr_grade(v):
    if v >= 1480: return 'Z'
    if v >= 1400: return 'S+'
    if v >= 1220: return 'S'
    if v >= 1130: return 'A'
    if v >= 1000: return 'B'
    if v >= 850: return 'C'
    return 'D'
def ssr_grade(v):
    if v >= 1480: return 'Z'
    if v >= 1250: return 'S+'
    if v >= 1100: return 'S'
    if v >= 900: return 'A'
    if v >= 720: return 'B'
    if v >= 560: return 'C'
    return 'D'
if 'defaultTiers' in data:
    lr_tiers = {k: [] for k in tier_order}
    ssr_tiers = {k: [] for k in tier_order}
    for e in sorted(data['roster'], key=lambda x: x['scores']['overall'], reverse=True):
        if e.get('rarity') == 'LR':
            lr_tiers[lr_grade(e['scores']['overall'])].append(e['id'])
        elif e.get('rarity') == 'SSR':
            ssr_tiers[ssr_grade(e['scores']['overall'])].append(e['id'])
    data['defaultTiers']['lr'] = lr_tiers
    data['defaultTiers']['ssr'] = ssr_tiers

# Attach ONLY latest patch badge (never piles up infinitely!)
data['latestPatch'] = PATCH_LOG

# Print verification for key characters
print(f"\nSynced {updated} / {len(data['roster'])} wiki entries from live game!")
for cid in ['kefla_ssj3_tf', 'vegito_blue', 'gogeta_blue_ev', 'eren_decapitated', 'beerus', 'kid_buu', 'moro', 'gohan_ssj2_youth', 'crimson_black', 'hearts', 'granolah', 'mechikabura', 'majin_vegeta', 'kirby', 'dyspo']:
    for e in data['roster']:
        if e['id'] == cid:
            print(f"  {e['name']:30s} | {e['short']:16s} | OVR {e['scores']['overall']:6.1f} ({e['grades']['overall']}) | ATK {e['atk']:3d} DEF {e['def']:3d}")

new_json = json.dumps(data, ensure_ascii=False)
wiki = wiki[:m_data.start(2)] + new_json + wiki[m_data.end(2):]

# Add Patch Notes button + modal if not already present (idempotent!)
if 'id="patchNotesBtn"' not in wiki:
    patch_btn = '<button id="patchNotesBtn" class="btn-secondary" style="border-color:#22c55e88;color:#86efac" type="button">What Changed</button>'
    if 'id="resetTabBtn"' in wiki:
        wiki = wiki.replace('<button id="resetTabBtn"', patch_btn + '<button id="resetTabBtn"', 1)

if 'id="patchNotesModal"' not in wiki:
    patch_modal = '''
<div id="patchNotesModal" style="display:none;position:fixed;inset:0;z-index:9999;background:rgba(4,2,10,0.82);backdrop-filter:blur(4px);align-items:center;justify-content:center;padding:16px">
  <div style="max-width:560px;width:100%;max-height:85vh;overflow-y:auto;background:#0f172a;border:1px solid #334155;border-radius:14px;padding:18px 20px;color:#e2e8f0;font-family:inherit">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px">
      <div>
        <div style="font-size:16px;font-weight:900;color:#fbbf24">Latest Balance Patch</div>
        <div id="patchMeta" style="font-size:11px;color:#94a3b8"></div>
      </div>
      <button id="closePatchBtn" type="button" style="background:#1e293b;border:1px solid #475569;color:#f1f5f9;border-radius:8px;padding:5px 10px;cursor:pointer;font-weight:800">Close</button>
    </div>
    <div id="patchList" style="display:flex;flex-direction:column;gap:8px"></div>
  </div>
</div>
<script>
(function(){
  const btn = document.getElementById('patchNotesBtn');
  const modal = document.getElementById('patchNotesModal');
  const close = document.getElementById('closePatchBtn');
  const meta = document.getElementById('patchMeta');
  const list = document.getElementById('patchList');
  if (!btn || !modal || typeof DATA === 'undefined' || !DATA.latestPatch) return;
  const p = DATA.latestPatch;
  meta.textContent = p.date + ' · ' + p.version + ' (only latest patch shown)';
  const icon = t => t === 'buff' ? '<span style="color:#4ade80;font-weight:900">↑ BUFF</span>' : t === 'nerf' ? '<span style="color:#f87171;font-weight:900">↓ NERF</span>' : '<span style="color:#38bdf8;font-weight:900">★ NEW</span>';
  list.innerHTML = p.entries.map(e => '<div style="background:#020617;border:1px solid #1e293b;border-radius:10px;padding:9px 12px"><div style="display:flex;justify-content:space-between;gap:8px;font-size:13px;font-weight:800"><span>' + e.name + '</span>' + icon(e.type) + '</div><div style="font-size:12px;color:#cbd5e1;margin-top:3px">' + e.note + '</div></div>').join('');
  btn.addEventListener('click', () => { modal.style.display = 'flex'; });
  close.addEventListener('click', () => { modal.style.display = 'none'; });
  modal.addEventListener('click', ev => { if (ev.target === modal) modal.style.display = 'none'; });
})();
</script>
'''
    wiki = wiki.replace('</body>', patch_modal + '\n</body>', 1)

with open(WIKI_FILE, 'w', encoding='utf-8') as f:
    f.write(wiki)

# Syntax check wiki
scripts = re.findall(r'<script(?:\s[^>]*)?>(.*?)</script>', wiki, re.S | re.I)
for i, s in enumerate(scripts):
    if not s.strip(): continue
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as tf:
        tf.write(s)
        tpath = tf.name
    import shutil
    node_bin = shutil.which('node')
    jsc_bin = '/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc'
    if node_bin:
        r = subprocess.run([node_bin, '--check', tpath], capture_output=True, text=True)
    elif os.path.exists(jsc_bin):
        r = subprocess.run([jsc_bin, tpath], capture_output=True, text=True)
    else:
        r = subprocess.CompletedProcess([], 0, '', '')
    os.unlink(tpath)
    if node_bin:
        assert r.returncode == 0, f"Wiki script #{i} error:\n{r.stderr}"
    elif os.path.exists(jsc_bin) and 'SyntaxError' in (r.stderr + r.stdout):
        assert False, f"Wiki script #{i} syntax error:\n{r.stderr or r.stdout}"
print(f"\nALL SYNTAX CHECKS PASSED FOR {WIKI_FILE}!")
