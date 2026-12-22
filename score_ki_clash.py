#!/usr/bin/env python3
"""
Read-only, absolute scoring engine for Dragon Ball: Ki Clash — Rift Edition.

Design guarantee:
  Every fighter's Offense, Defense, Support, and Overall ratings depend ONLY on
  that fighter's own hp, atk, def, skills, and passive. Zero roster averages,
  zero min/max normalization — editing Fighter A never shifts Fighter B's score.

Run:
  python3 /Users/sirkunk/Downloads/score_ki_clash.py
"""
import json
import re
from pathlib import Path

WIKI_PATH = Path('/Users/sirkunk/Downloads/dragon_ball_ki_clash_wiki.html')

# Standard 5-turn reference rotation weights for Skill 1 / Skill 2 / Skill 3
# (Reflects Ki flow: ~2x S1, ~1.5x S2, ~1.5x S3 across 5 turns; adjusted for high spend)
REF_ENEMY_DEF = 135.0
REF_TEAM_ATK = 340.0
REF_ENEMY_DMG = 420.0
CRIT_MULT = 0.50          # +50% bonus damage on crit


def _skill_mult(s):
    if s.get('type') == 'damage':
        return float(s.get('mult') or 0.0)
    return float(s.get('bonusDmg') or 0.0)


def _skill_usage_weights(skills):
    """Fixed per-skill turn frequency over a 5-turn window (sum = 5.0)."""
    if len(skills) < 3:
        n = max(len(skills), 1)
        return [5.0 / n] * n
    s3 = skills[2]
    spend3 = int(s3.get('spend') or 0)
    if spend3 >= 3:
        return [2.0, 1.75, 1.25]
    if spend3 == 2:
        return [1.85, 1.65, 1.50]
    return [1.60, 1.60, 1.80]


def score_fighter(c):
    """Return absolute (offense, defense, support, overall) for a single fighter."""
    hp = float(c.get('hp', 0))
    atk = float(c.get('atk', 0))
    deff = float(c.get('def', 0))
    skills = c.get('skills', [])
    p = c.get('passive') or {}

    w = _skill_usage_weights(skills)
    avg_turns = 2.5  # average turn index inside a 5-turn fight

    # Passive modifiers
    crit_pct = float(p.get('critPct', 0)) / 100.0
    dodge_pct = float(p.get('dodgePct', 0)) / 100.0
    add_atk_pct = float(p.get('addAtkPct', 0)) / 100.0
    counter_pct = float(p.get('counterPct', 0)) / 100.0
    atk_per_turn = float(p.get('atkPerTurnPct', 0)) / 100.0
    def_per_turn = float(p.get('defPerTurnPct', 0)) / 100.0
    atk_on_hit = float(p.get('atkOnHitPct', 0)) / 100.0
    low_hp_atk = float(p.get('lowHpAtkPct', 0)) / 100.0
    heal_per_turn = float(p.get('healPerTurnPct', 0)) / 100.0
    p_lifesteal = float(p.get('lifestealPct', 0)) / 100.0
    start_ki = float(p.get('startKiBonus', 0))
    collab_atk = float(p.get('fullCollabAtkTurnPct', 0)) / 100.0
    collab_crit = float(p.get('fullCollabCritPct', 0)) / 100.0

    # Skill-derived stacks (average active bonus at turn 2.5)
    stack_atk_per_turn = 0.0
    stack_def_per_turn = 0.0
    burn_val = 0.0
    shield_pct_avg = 0.0
    buff_def_val = 0.0
    buff_atk_val = 0.0
    debuff_def_val = 0.0
    debuff_atk_val = 0.0
    guaranteed_dodge_val = 0.0
    heal_skill_val = 0.0
    cleanse_val = 0.0
    stun_val = 0.0
    ki_val = 0.0
    lifesteal_skill_avg = 0.0

    raw_skill_dmg_sum = 0.0

    for i, s in enumerate(skills):
        freq = w[i] / 5.0
        stype = s.get('type', '')
        mult = _skill_mult(s)
        ignore_def = bool(s.get('ignoreDef'))
        add_hit = bool(s.get('addHit'))
        crit_bonus = float(s.get('critBonus', 0)) / 100.0
        turns = float(s.get('turns', 1) or 1)
        pct = float(s.get('pct', 0)) / 100.0
        amount = float(s.get('amount', 0))

        # Effective damage multiplier for this skill
        eff_mult = mult
        if add_hit:
            eff_mult *= 1.38
        if ignore_def:
            eff_mult *= 1.24
        eff_crit = 1.0 if s.get('guaranteedCrit') else min(1.0, 0.08 + crit_pct + crit_bonus + collab_crit * 0.5)
        eff_mult *= (1.0 + eff_crit * CRIT_MULT)
        if s.get('nullifyDodge'):
            eff_mult *= 1.12

        raw_skill_dmg_sum += freq * eff_mult

        # Infinite stacks
        stack_atk_per_turn += freq * (float(s.get('stackAtk', 0)) / 100.0)
        stack_def_per_turn += freq * (float(s.get('stackDef', 0)) / 100.0)

        # Burn object { pct, turns }
        burn = s.get('burn')
        if isinstance(burn, dict):
            bp = float(burn.get('pct', 0)) / 100.0
            bt = float(burn.get('turns', 0))
            burn_val += freq * bp * bt * 2600.0

        # Defensive / sustain skill contributions
        if stype == 'shield':
            shield_pct_avg += freq * pct
        elif stype == 'buffDef':
            buff_def_val += freq * pct * min(turns, 2.5)
        elif stype == 'buffAtk':
            buff_atk_val += freq * pct * min(turns, 2.5)
        elif stype == 'debuffDef':
            debuff_def_val += freq * pct * min(turns, 2.5)
        elif stype == 'heal':
            heal_skill_val += freq * pct

        # Secondary embedded debuffDef object (e.g. Vegito Blue S2)
        if isinstance(s.get('debuffDef'), dict):
            dp = float(s['debuffDef'].get('pct', 0)) / 100.0
            dt = float(s['debuffDef'].get('turns', 1))
            debuff_def_val += freq * dp * min(dt, 2.5)

        # Enemy ATK debuff object (e.g. Mario S2, Luigi S3, Pac-Man S2, Donkey Kong S2)
        if isinstance(s.get('debuffAtk'), dict):
            ap = float(s['debuffAtk'].get('pct', 0)) / 100.0
            at = float(s['debuffAtk'].get('turns', 1))
            debuff_atk_val += freq * ap * min(at, 2.5)
        elif stype == 'debuffAtk':
            debuff_atk_val += freq * pct * min(turns, 2.5)

        if s.get('guaranteedDodge'):
            guaranteed_dodge_val += freq * 1.0

        if s.get('healPct'):
            heal_skill_val += freq * (float(s['healPct']) / 100.0)
        if s.get('lifestealPct'):
            lifesteal_skill_avg += freq * (float(s['lifestealPct']) / 100.0)
        if s.get('cleanse'):
            cleanse_val += freq * 1.0
        if s.get('stun'):
            stun_turns = 1.0 if s['stun'] is True else float(s['stun'])
            stun_val += freq * stun_turns
        if stype == 'gainKi':
            ki_val += freq * amount
        elif stype == 'stealKi':
            ki_val += freq * amount * 1.45

    # ── OFFENSE PILLAR (absolute EDPS-style score) ──
    atk_growth = 1.0 + avg_turns * (atk_per_turn + stack_atk_per_turn + collab_atk * 0.5)
    atk_situational = 1.0 + atk_on_hit * 0.45 + low_hp_atk * 0.35
    action_mult = 1.0 + add_atk_pct * 0.55 + counter_pct * 0.45
    eff_atk = atk * atk_growth * atk_situational
    edps = eff_atk * raw_skill_dmg_sum * action_mult
    offense = edps * 1.05 + burn_val * 0.45 + debuff_def_val * 200.0 + buff_atk_val * 150.0

    # ── DEFENSE PILLAR (absolute EHP + sustain score) ──
    eff_def = deff * (1.0 + avg_turns * (def_per_turn + stack_def_per_turn))
    mitigation = 1.0 + (eff_def / 200.0)
    ehp = hp * mitigation
    g_dodge_start = 0.20 if p.get('guaranteedDodgeStart') else 0.0
    eff_dodge = min(0.95, dodge_pct + guaranteed_dodge_val * 0.55 + g_dodge_start)
    dodge_mult = 1.0 / max(0.40, 1.0 - eff_dodge * 0.80)
    shield_bonus = 1.0 + shield_pct_avg * 1.05
    sustain_hp = hp * (
        heal_per_turn * 4.5
        + heal_skill_val * 3.0
        + buff_def_val * 0.70
    ) + edps * (p_lifesteal + lifesteal_skill_avg) * 1.25
    defense = (ehp * dodge_mult * shield_bonus + sustain_hp + cleanse_val * 260.0 + stun_val * 310.0 + debuff_atk_val * 650.0) * 0.33

    # ── SUPPORT PILLAR (absolute team utility score) ──
    support = (
        buff_atk_val * 880.0
        + buff_def_val * 880.0
        + debuff_def_val * 920.0
        + debuff_atk_val * 820.0
        + heal_skill_val * 1350.0
        + heal_per_turn * 5800.0
        + cleanse_val * 600.0
        + stun_val * 680.0
        + ki_val * 600.0
        + start_ki * 220.0
        + burn_val * 0.35
        + dodge_pct * 380.0
    )

    # ── BUDDY AUTO-FOLLOW-UP & REVIVE TERMS ──
    buddy = c.get('buddy')
    if isinstance(buddy, dict):
        b_ch = float(buddy.get('chancePct', 0)) / 100.0
        if buddy.get('dmgMult'):
            b_mult = float(buddy['dmgMult']) * (1.20 if buddy.get('ignoreDef') else 1.0)
            offense += b_ch * b_mult * atk * 1.05
        if buddy.get('healPct'):
            b_hpct = float(buddy['healPct']) / 100.0
            defense += b_ch * b_hpct * hp * 2.2 * 0.33
            support += b_ch * b_hpct * 1100.0
        if buddy.get('cleanse'):
            defense += b_ch * 220.0 * 0.33
            support += b_ch * 500.0
        if buddy.get('kiGain'):
            support += b_ch * float(buddy['kiGain']) * 520.0
    if isinstance(c.get('revive'), dict):
        defense += hp * 0.25 * 0.33

    # ── OVERALL (fixed absolute blend — no roster scaling) ──
    # Primary pillar gets higher credit so specialists compete fairly, scaled to match wiki's ~450–1450 band
    top1, top2, top3 = sorted([offense, defense, support], reverse=True)
    overall = (0.48 * top1 + 0.34 * top2 + 0.18 * top3) * 1.28

    return (round(offense, 1), round(defense, 1), round(support, 1), round(overall, 1))


def overall_tier(score):
    if score >= 1480: return 'Z'
    if score >= 1250: return 'S+'
    if score >= 1100: return 'S'
    if score >= 900:  return 'A'
    if score >= 720:  return 'B'
    if score >= 560:  return 'C'
    return 'D'


def lr_tier(score):
    if score >= 1480: return 'Z'
    if score >= 1400: return 'S+'
    if score >= 1220: return 'S'
    if score >= 1130: return 'A'
    if score >= 1000: return 'B'
    if score >= 850:  return 'C'
    return 'D'


def main():
    wiki = WIKI_PATH.read_text(encoding='utf-8')
    m = re.search(r'const DATA = (\{.*?\});\s*\n', wiki, re.S)
    assert m, 'Could not locate const DATA in wiki HTML'
    data = json.loads(m.group(1))
    roster = data['roster']

    results = []
    for c in roster:
        off, deff, sup, ov = score_fighter(c)
        results.append((c, off, deff, sup, ov))

    print('=== Rarity Ranges (NEW Absolute Formula vs OLD Static) ===')
    for rar in ['LR', 'SSR', 'SR', 'R']:
        sub = [r for r in results if r[0]['rarity'] == rar]
        new_v = sorted(r[4] for r in sub)
        old_v = sorted(r[0]['scores']['overall'] for r in sub)
        print(f'  {rar:3s} ({len(sub):2d}) | NEW: {new_v[0]:6.1f} – {new_v[-1]:6.1f} (med {new_v[len(new_v)//2]:6.1f})'
              f' | OLD: {old_v[0]:6.1f} – {old_v[-1]:6.1f} (med {old_v[len(old_v)//2]:6.1f})')

    print('\n=== ALL 30 LR ENTRIES (Sorted by NEW Overall) ===')
    print(f'{"Name":24s} {"Role":8s} {"Old":>6s} {"New":>6s} {"Diff":>6s} {"Tier":>4s} | {"Off":>6s} {"Def":>6s} {"Sup":>6s}')
    print('-' * 88)
    lrs = sorted([r for r in results if r[0]['rarity'] == 'LR'], key=lambda x: x[4], reverse=True)
    under_1000 = []
    for c, off, deff, sup, ov in lrs:
        old = c['scores']['overall']
        diff = ov - old
        t = lr_tier(ov)
        if ov < 1000:
            under_1000.append((c['id'], c['name'], ov))
        print(f'{c["name"][:24]:24s} {c["role"][:8]:8s} {old:6.1f} {ov:6.1f} {diff:+6.1f} {t:>4s} | {off:6.1f} {deff:6.1f} {sup:6.1f}')

    print('\n=== LRs under 1000 (NEW formula) ===')
    if under_1000:
        for cid, name, ov in under_1000:
            print(f'  [!] {name} ({cid}): {ov:.1f}')
    else:
        print('  None! All 30 LR entries clear 1000.')


if __name__ == '__main__':
    main()
