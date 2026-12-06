"""手順6: 条件で違うか(問い2、4.4・4.5)と、考察(第5章)の材料。

対象はどれも手順4と同じ e どうしの組(重い語尾の語を除く)。検定は kchr.stats.stats() と stratum_difference()。
  A. 後続子音(by_consonant)… 強勢母音のすぐ後ろの子音の類で分ける。両側の類が同じ組だけをその類に入れる。
     全部の組と確実な段落(手順1)で数え、流音と閉鎖音の差を検定する(4.4.1)。
  B. Kadenz(kadenz)… 1音節 stumpf / 2音節 stumpf / klingend / その他。全体・流音の前・閉鎖音の前(4.4.2)。
  C. 閉鎖音の前の音節(stop_openness)… 開いた音節 / 閉じた音節 / 語末(5.2)。
  D. 流音の前の重子音(liquid_gemination)… rr・ll の語を含む組を除いても偏りが残るか(4.4.3)。
  E. 閉鎖音の前の開いた音節の頑健性(stop_open_robustness)… 早く e になった語・強変化動詞の ë を含む組を除く(5.2)。
  F. 純粋な組の内訳と Wesle の再検証(purity_wesle)… Zwierzina 1901b の基準と、r の前の1音節韻と -erte 型(4.5、5.3)。
乱数の種は分析ごとに固定(前の版と同じ値)。
出力(出力/03_e由来分析/[ReMのみ/]): stav_ms276_e_origin_{by_consonant,kadenz,stop_openness,liquid_gemination,
  stop_open_robustness,purity_wesle}[_diff|_pairs|_types].csv
使い方: python steps/s06_conditions.py [--labels rem|annotation]
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from kchr import pairs, phonology as ph  # noqa: E402
from kchr.phonology import LIQ, STOP  # noqa: E402
from kchr.stats import stats, stats_rows, stratum_difference  # noqa: E402


def save(df, out, name):
    df.to_csv(out / name, index=False, encoding='utf-8-sig')


# ---------- A. 後続子音 ----------
def by_consonant(p, out):
    rng = np.random.default_rng(20261105)
    rel = pd.read_csv(config.RELIABLE_SECTIONS)
    sec = pd.read_csv(config.PAIRS, usecols=['section'])['section']
    rel_idx = set(sec.index[sec.isin(rel.loc[rel['reliable'], 'section'])])
    c = p[p['pair_index'].isin(rel_idx)]

    def summarize(df, label):
        rows = []
        for cls in ph.CONS_CLASSES + ['類が違う', '不明']:
            rows += stats_rows(df[df['cons_class'] == cls], rng, data=label, **{'class': cls})
        return rows

    rows = summarize(p, 'A. 全部の組')
    # 前の版には「ずれの疑いを除く」の行があった(旧い組の概念。Schröder の組では全部の組と同じ)。
    # 乱数の進み方を前の版と同じにして、本文の p 値(モンテカルロの部分)を変えないために、同じ計算をもう一度して捨てる。
    summarize(p, '(捨てる)')
    rows += summarize(c, 'B. 確実な段落')
    for label, d in (('A. 全部の組', p), ('B. 確実な段落', c)):
        rows += stats_rows(d, rng, data=label, **{'class': '全体'})
    res = pd.DataFrame(rows)
    res = res[['data', 'class'] + [x for x in res.columns if x not in ('data', 'class')]]
    save(res, out, 'stav_ms276_e_origin_by_consonant.csv')

    diffs = []
    for label, d in (('A. 全部の組', p), ('(捨てる)', p), ('B. 確実な段落', c)):
        for unit, h in (('トークン', d), ('タイプ', d.drop_duplicates('type_key'))):
            r = {'data': label, 'unit': unit, **stratum_difference(h, LIQ, STOP, rng, col='cons_class')}
            if label != '(捨てる)':
                diffs.append(r)
    diff = pd.DataFrame(diffs)
    save(diff, out, 'stav_ms276_e_origin_by_consonant_diff.csv')
    cols = ['pair_index', 'cons_class', 'c1', 'c2', 'combo', 'form', 'lemma', 'norm', 'e_origin',
            'partner_form', 'partner_lemma', 'partner_norm', 'partner_e_origin']
    save(p[cols].sort_values(['cons_class', 'combo']), out, 'stav_ms276_e_origin_by_consonant_pairs.csv')
    return res, diff


# ---------- B. Kadenz ----------
KADENZ_TYPES = ['1音節 stumpf', '2音節 stumpf', 'klingend', 'その他', 'Kadenz が違う', '不明']


def kadenz(p, out):
    rng = np.random.default_rng(20261122)
    p = pairs.per_side(p.copy(), ph.kadenz, 'k')
    p['kadenz'] = [ph.pair_type(a, b, 'Kadenz が違う') for a, b in zip(p['k1'], p['k2'])]
    p['wesle'] = p['kadenz'].replace({'1音節 stumpf': 'stumpf', '2音節 stumpf': 'stumpf'})
    rows = []
    for scope, g0 in (('全体', p), ('流音の前', p[p['cons_class'] == LIQ]), ('閉鎖音の前', p[p['cons_class'] == STOP])):
        for t in KADENZ_TYPES:
            rows += stats_rows(g0[g0['kadenz'] == t], rng, 群=f'{scope} / {t}')
        rows += stats_rows(g0[g0['wesle'] == 'stumpf'], rng, 群=f'{scope} / stumpf(1音節+2音節)')
    # 流音の前を r と l に分ける(両側の強勢母音のすぐ後ろが同じ文字の組。5.3 第二、2026-12-06 ハル決定)。
    # 前からある行の p 値(モンテカルロの部分)を変えないよう、乱数は別にし、行は最後に足す。
    rng2 = np.random.default_rng(20261206)
    liq = pairs.per_side(p[p['cons_class'] == LIQ].copy(), ph.coda, 'cd')
    liq['rl'] = [(a[0] if a[0] == b[0] else 'r・l が違う') if a and b else '不明' for a, b in zip(liq['cd1'], liq['cd2'])]
    for letter in ('r', 'l'):
        g0 = liq[liq['rl'] == letter]
        for t in KADENZ_TYPES:
            rows += stats_rows(g0[g0['kadenz'] == t], rng2, 群=f'流音の前({letter}) / {t}')
    res = pd.DataFrame(rows)
    save(res, out, 'stav_ms276_e_origin_kadenz.csv')
    diffs = []
    for scope, g0 in (('全体', p), ('流音の前', p[p['cons_class'] == LIQ])):
        for col, s1, s2 in (('kadenz', '1音節 stumpf', '2音節 stumpf'), ('wesle', 'stumpf', 'klingend')):
            for unit, h in (('トークン', g0), ('タイプ', g0.drop_duplicates('type_key'))):
                diffs.append({'範囲': scope, 'unit': unit, **stratum_difference(h, s1, s2, rng, col=col)})
    kl = liq[(liq['kadenz'] == 'klingend') & liq['rl'].isin(['r', 'l'])]
    for unit, h in (('トークン', kl), ('タイプ', kl.drop_duplicates('type_key'))):
        diffs.append({'範囲': '流音の前の klingend(r と l)', 'unit': unit, **stratum_difference(h, 'r', 'l', rng2, col='rl')})
    diff = pd.DataFrame(diffs)
    save(diff, out, 'stav_ms276_e_origin_kadenz_diff.csv')
    cols = ['pair_index', 'kadenz', 'k1', 'k2', 'cons_class', 'combo', 'form', 'lemma', 'norm', 'e_origin',
            'partner_form', 'partner_lemma', 'partner_norm', 'partner_e_origin']
    save(p[cols].sort_values(['kadenz', 'cons_class', 'combo', 'lemma']), out, 'stav_ms276_e_origin_kadenz_pairs.csv')
    return res, diff


# ---------- C. 閉鎖音の前の音節 ----------
OPEN_TYPES = ['開いた音節', '閉じた音節', '語末', '型が違う', '不明']


def stop_pairs(p):
    s = pairs.per_side(p[p['cons_class'] == STOP].copy(), ph.openness, 'o')
    s['open'] = [ph.pair_type(a, b) for a, b in zip(s['o1'], s['o2'])]
    return s


def stop_openness(p, out):
    rng = np.random.default_rng(20261117)
    s = stop_pairs(p)
    rows = []
    for t in OPEN_TYPES + ['閉鎖音の前 全体']:
        rows += stats_rows(s if t == '閉鎖音の前 全体' else s[s['open'] == t], rng, 型=t)
    res = pd.DataFrame(rows)
    save(res, out, 'stav_ms276_e_origin_stop_openness.csv')
    diff = pd.DataFrame([{'unit': u, **stratum_difference(h, '開いた音節', '閉じた音節', rng, col='open')}
                         for u, h in (('トークン', s), ('タイプ', s.drop_duplicates('type_key')))])
    save(diff, out, 'stav_ms276_e_origin_stop_openness_diff.csv')
    cols = ['pair_index', 'open', 'o1', 'o2', 'combo', 'form', 'lemma', 'norm', 'e_origin',
            'partner_form', 'partner_lemma', 'partner_norm', 'partner_e_origin']
    save(s[cols].rename(columns={'open': 'stratum'}).sort_values(['stratum', 'combo', 'lemma']), out,
         'stav_ms276_e_origin_stop_openness_pairs.csv')
    return res, diff


# ---------- D. 流音の前の重子音 ----------
LIQ_TYPES = ['重子音', '流音+子音', '開いた音節', '語末', '型が違う', '不明']


def liquid_gemination(p, out):
    rng = np.random.default_rng(20261117)
    stops = p[p['cons_class'] == STOP].copy()
    q = pairs.per_side(p[p['cons_class'] == LIQ].copy(), ph.liquid_type, 't')
    q['ltype'] = [ph.pair_type(a, b) for a, b in zip(q['t1'], q['t2'])]
    q['has_gem'] = (q['t1'] == '重子音') | (q['t2'] == '重子音')
    subsets = {'流音の前 全体': q, '重子音の語を含む組を除く': q[~q['has_gem']]}
    subsets.update({t: q[q['ltype'] == t] for t in LIQ_TYPES})
    rows = []
    for name, g in subsets.items():
        rows += stats_rows(g, rng, 対象=name)
    res = pd.DataFrame(rows)
    save(res, out, 'stav_ms276_e_origin_liquid_gemination.csv')
    # 比べる相手: 閉鎖音の前の全体と、開いた音節だけ(本文 4.4.2 は開いた音節。閉じた音節の è–è を除いて条件をそろえる。2026-12-05 ハル決定)
    s = stop_pairs(p)
    targets = (('閉鎖音の前 全体', stops), ('閉鎖音の前の開いた音節', s[s['open'] == '開いた音節']))
    diff_rows = []
    for tname, st in targets:
        both = pd.concat([q[~q['has_gem']].assign(grp='流音(重子音を除く)'), st.assign(grp='閉鎖音')])
        for u, h in (('トークン', both), ('タイプ', both.drop_duplicates(['grp', 'type_key']))):
            diff_rows.append({'比べる相手': tname, 'unit': u,
                              **stratum_difference(h, '流音(重子音を除く)', '閉鎖音', rng, col='grp')})
    diff = pd.DataFrame(diff_rows)
    save(diff, out, 'stav_ms276_e_origin_liquid_gemination_diff.csv')
    cols = ['pair_index', 'ltype', 't1', 't2', 'combo', 'form', 'lemma', 'norm', 'e_origin',
            'partner_form', 'partner_lemma', 'partner_norm', 'partner_e_origin']
    save(q[cols].rename(columns={'ltype': 'stratum'}).sort_values(['stratum', 'combo', 'lemma']), out,
         'stav_ms276_e_origin_liquid_gemination_pairs.csv')
    return res, diff


# ---------- E. 閉鎖音の前の開いた音節の頑健性 ----------
def stop_open_robustness(p, out):
    rng = np.random.default_rng(20261117)
    s = stop_pairs(p)
    s = s[(s['o1'] == '開いた音節') & (s['o2'] == '開いた音節')].copy()
    for side, lem, lab, pos in (('1', 'lemma', 'e_origin', 'pos'), ('2', 'partner_lemma', 'partner_e_origin', 'partner_pos')):
        b = s[lem].map(ph.base)
        s['early' + side] = b.isin(ph.EARLY_E)
        s['strong' + side] = b.isin(ph.STRONG_E) & (s[lab] == 'ë') & s[pos].fillna('').str.startswith('V')
        s['part' + side] = s[pos].isin(ph.PARTICIPLE)
    for k in ('early', 'strong', 'part'):
        s[k] = s[k + '1'] | s[k + '2']
    subsets = {
        '閉鎖音の前の開いた音節 全体': s,
        '早く e になった語(§ 3 o)を含む組を除く': s[~s['early']],
        '強変化動詞の ë(§ 3 e 1)を含む組を除く': s[~s['strong']],
        '両方を除く': s[~s['early'] & ~s['strong']],
        '過去分詞を含む組を除く': s[~s['part']],
    }
    rows = []
    for name, g in subsets.items():
        for r in stats_rows(g, rng, 対象=name):
            h = g if r['unit'] == 'トークン' else g.drop_duplicates('type_key')
            ee = h[h['combo'] == 'èë']
            rows.append({**r, 'ëè_早いe': int(ee['early'].sum()), 'ëè_強変化': int(ee['strong'].sum()),
                         'ëè_過去分詞': int(ee['part'].sum())})
    res = pd.DataFrame(rows)
    save(res, out, 'stav_ms276_e_origin_stop_open_robustness.csv')
    cols = ['pair_index', 'combo', 'early', 'strong', 'part', 'form', 'lemma', 'norm', 'pos', 'e_origin',
            'partner_form', 'partner_lemma', 'partner_norm', 'partner_pos', 'partner_e_origin']
    save(s[cols].sort_values(['combo', 'lemma']), out, 'stav_ms276_e_origin_stop_open_robustness_pairs.csv')
    return res


# ---------- F. 純粋な組の内訳と Wesle の再検証 ----------
def r_pairs(p):
    """r の前の組(両側の r の後ろの型が同じもの)。wesle = 音節の型 / r の後ろ。"""
    q = pairs.per_side(p.copy(), ph.coda, 'coda')
    q['r1'], q['r2'] = q['coda1'].map(ph.r_type), q['coda2'].map(ph.r_type)
    r = q[q['r1'].notna() & (q['r1'] == q['r2'])].copy()
    r['wesle'] = r['stratum'].str.replace('同士', '') + ' / ' + r['r1']
    return r


def purity_wesle(p, out):
    rng = np.random.default_rng(20261121)
    rows, types = [], []

    def type_list(g, label):
        t = g.groupby(['combo', 'type_key']).size().rename('tokens').reset_index()
        t.insert(0, '群', label)
        return t.sort_values(['combo', 'tokens'], ascending=[True, False])

    # A. Zwierzina の基準: 純粋な組の数
    s = pairs.per_side(p[p['cons_class'] == STOP].copy(), ph.openness, 'o')
    s['open'] = [(a if a == b else '型が違う') for a, b in zip(s['o1'], s['o2'])]  # 片側が不明なら「型が違う」(前の版のまま)
    groups = [('A 流音の前 全体', p[p['cons_class'] == LIQ]), ('A 閉鎖音の前 全体', s)]
    groups += [(f'A 閉鎖音の前 {o}', s[s['open'] == o]) for o in ('開いた音節', '閉じた音節', '語末', '型が違う')]
    for label, g in groups:
        rows += stats_rows(g, rng, 群=label)
        types.append(type_list(g, label))
    # B. Wesle の数え方(r の前)
    r = r_pairs(p)
    for k in sorted(r['wesle'].unique()):
        g = r[r['wesle'] == k]
        rows += stats_rows(g, rng, 群=f'B r の前 {k}')
        types.append(type_list(g, f'B r の前 {k}'))
    rows += stats_rows(r[r['stratum'] == '1音節韻同士'], rng, 群='B r の前 1音節韻 全体')
    rows += stats_rows(r[r['stratum'] == '2音節韻同士'], rng, 群='B r の前 2音節韻 全体')

    r['cmp'] = np.where(r['stratum'] == '1音節韻同士', '1音節韻の r',
                        np.where(r['wesle'] == '2音節韻 / r + 子音', '2音節韻の r + 子音(-erte 型)', ''))
    r['cmp2'] = np.where(r['stratum'] == '1音節韻同士', '1音節韻の r',
                         np.where(r['stratum'] == '2音節韻同士', '2音節韻の r', ''))
    diffs = []
    for col, s2 in (('cmp', '2音節韻の r + 子音(-erte 型)'), ('cmp2', '2音節韻の r')):
        for unit, h in (('トークン', r), ('タイプ', r.drop_duplicates('type_key'))):
            diffs.append({'unit': unit, **stratum_difference(h, '1音節韻の r', s2, rng, col=col)})
    # -erte 型の ë–è の組の一覧(詩行番号つき。5.3 第三の付録用、2026-12-06 ハル決定)
    erte = r[(r['wesle'] == '2音節韻 / r + 子音') & (r['combo'] == 'èë')].copy()
    vs = pd.read_csv(config.PAIRS, usecols=['schroeder1', 'schroeder2'])
    erte['schroeder'] = [f"{vs.at[i, 'schroeder1']}–{vs.at[i, 'schroeder2']}" for i in erte['pair_index']]
    erte['è_lemma'] = np.where(erte['e_origin'] == 'è', erte['lemma'], erte['partner_lemma'])
    erte['è_norm'] = np.where(erte['e_origin'] == 'è', erte['norm'], erte['partner_norm'])
    erte['è_base'] = erte['è_lemma'].map(ph.base)
    paul, jum = 'Paul § L 30 の例外(一次ウムラウト)', 'j の一次ウムラウト(弱変化動詞)'
    group = {'herte': paul, 'herten': paul, 'verte': paul, 'heren': jum, 'weren': jum, 'neren': jum}
    erte['分類'] = erte['è_base'].map(group).fillna('その他(二次ウムラウトの候補)')
    cols = ['pair_index', 'schroeder', '分類', 'form', 'lemma', 'norm', 'e_origin',
            'partner_form', 'partner_lemma', 'partner_norm', 'partner_e_origin']
    save(erte.sort_values(['分類', 'è_lemma'])[cols], out, 'stav_ms276_e_origin_erte_mixed_pairs.csv')

    res, diff = pd.DataFrame(rows), pd.DataFrame(diffs)
    save(res, out, 'stav_ms276_e_origin_purity_wesle.csv')
    save(pd.concat(types), out, 'stav_ms276_e_origin_purity_wesle_types.csv')
    save(diff, out, 'stav_ms276_e_origin_purity_wesle_diff.csv')
    return res, diff


def main(labels):
    out = config.out_dir_e(labels)
    p = pairs.e_pairs(labels)
    pd.set_option('display.width', 250)
    show = ['pairs', 'obs_ëë', 'exp_ëë', 'obs_èè', 'exp_èè', 'obs_ëè', 'exp_ëè', 'same_share_obs', 'same_share_exp', 'p_exact']
    res, diff = by_consonant(p, out)
    print('A. 後続子音'); print(res[['data', 'class', 'unit'] + show].to_string(index=False)); print(diff.to_string(index=False))  # noqa: E702
    res, diff = kadenz(p, out)
    print('B. Kadenz'); print(res[['群', 'unit'] + show].to_string(index=False)); print(diff.to_string(index=False))  # noqa: E702
    res, diff = stop_openness(p, out)
    print('C. 閉鎖音の前の音節'); print(res[['型', 'unit'] + show].to_string(index=False)); print(diff.to_string(index=False))  # noqa: E702
    res, diff = liquid_gemination(p, out)
    print('D. 流音の前の重子音'); print(res[['対象', 'unit'] + show].to_string(index=False)); print(diff.to_string(index=False))  # noqa: E702
    res = stop_open_robustness(p, out)
    print('E. 閉鎖音の前の開いた音節の頑健性'); print(res[['対象', 'unit'] + show].to_string(index=False))  # noqa: E702
    res, diff = purity_wesle(p, out)
    print('F. 純粋な組・Wesle'); print(res[['群', 'unit'] + show].to_string(index=False)); print(diff.to_string(index=False))  # noqa: E702


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--labels', choices=['rem', 'annotation'], default='rem')
    main(ap.parse_args().labels)
