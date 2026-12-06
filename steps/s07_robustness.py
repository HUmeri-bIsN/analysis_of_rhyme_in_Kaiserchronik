"""手順7: 頑健性(4.5 の最後、4.7)。学説で扱いの分かれる語を除いたり数え直したりして、主な結果が動くかを見る。

A. サブラベルの版(sublabel_robustness):
   基準 / Crescentia(v. 11352–12812)を除く / 借用語を除く / 早く e になった語(Kranzmayer § 3 o)を除く /
   wizzen の過去形を除く / hêrre = hërre(-ërre の相手 / ë の相手すべて)/ 全部。組の片側でもその語なら組を除く。
   見るもの: 同じ由来どうし、流音・閉鎖音とその差、e 以外の母音(ë–ê・è–a・è–i)、Wesle の r(基準と Crescentia を除く版だけ)。
B. 二次ウムラウトの候補を除く(secondary_umlaut_robustness): 狭い = ハルの判定「〇」、広い = 〇 + 「要チェック」。
出力(出力/03_e由来分析/[ReMのみ/]): stav_ms276_sublabel_robustness[_removed].csv、stav_ms276_secondary_umlaut_robustness.csv
使い方: python steps/s07_robustness.py [--labels rem|annotation]
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from kchr import pairs, phonology as ph  # noqa: E402
from kchr.phonology import LIQ, STOP, SYLL3  # noqa: E402
from kchr.stats import partner_test, stats, stratum_difference  # noqa: E402


def make_pairs(w):
    return pairs.add_cons_class(pairs.e_pairs_from_words(w))


def two_syll_other(w):
    o = pairs.other_vowel_words_from(w)
    return o[o['stratum'] == '2音節韻同士']


def main_rows(p, o, name, rng, diff_keys=('excess_a', 'excess_b')):
    """同じ由来どうし・流音・閉鎖音・その差・e 以外の母音の行。"""
    rows = []
    g = p[p['stratum'].isin(SYLL3)]
    for unit, h in (('トークン', g), ('タイプ', g.drop_duplicates('type_key'))):
        rows.append({'variant': name, '分析': '同じ由来どうし(1・2・3音節韻同士)', 'unit': unit,
                     **stats(h['e_origin'], h['partner_e_origin'], rng)})
    for cls in (LIQ, STOP):
        g = p[p['cons_class'] == cls]
        for unit, h in (('トークン', g), ('タイプ', g.drop_duplicates('type_key'))):
            rows.append({'variant': name, '分析': cls, 'unit': unit, **stats(h['e_origin'], h['partner_e_origin'], rng)})
    for unit, h in (('トークン', p), ('タイプ', p.drop_duplicates('type_key'))):
        r = stratum_difference(h, LIQ, STOP, rng, col='cons_class')
        rows.append({'variant': name, '分析': '流音 − 閉鎖音の差', 'unit': unit, diff_keys[0]: r[f'excess_{LIQ}'],
                     diff_keys[1]: r[f'excess_{STOP}'], 'alpha_a': r[f'alpha_{LIQ}'], 'alpha_b': r[f'alpha_{STOP}'],
                     'p_exact': r['p_exact(両側)']})
    return rows


def other_rows(o, name, rng, label='e 以外の母音: 分布の差'):
    rows = []
    for unit, h in (('トークン', o), ('タイプ', o.drop_duplicates('type_key'))):
        cats, test = partner_test(h, rng)
        rows.append({'variant': name, '分析': label, 'unit': unit, 'pairs': test['n'], 'p_perm': test['p_perm']})
        for c in cats:
            if c['partner_vowel'] in ('ê', 'a', 'i'):
                side = 'ë' if c['partner_vowel'] == 'ê' else 'è'
                rows.append({'variant': name, '分析': f'{side}–{c["partner_vowel"]}', 'unit': unit, 'pairs': c['n'],
                             'obs': c[f'{side}_obs'], 'exp': c[f'{side}_exp'], 'p_perm': c['p_holm']})
    return rows


def wesle_rows(p, name, rng):
    p = pairs.per_side(p.copy(), lambda l, n, s: ph.r_type(ph.coda(l, n, s)), 'r')
    r = p[p['r1'].notna() & (p['r1'] == p['r2'])].copy()
    r['stratum'] = np.where(r['stratum'] == '1音節韻同士', '1音節韻の r',
                            np.where((r['stratum'] == '2音節韻同士') & (r['r1'] == 'r + 子音'), '-erte 型', ''))
    rows = []
    for k in ('1音節韻の r', '-erte 型'):
        g = r[r['stratum'] == k]
        for unit, h in (('トークン', g), ('タイプ', g.drop_duplicates('type_key'))):
            rows.append({'variant': name, '分析': f'Wesle: {k}', 'unit': unit, **stats(h['e_origin'], h['partner_e_origin'], rng)})
    for unit, h in (('トークン', r), ('タイプ', r.drop_duplicates('type_key'))):
        d = stratum_difference(h, '1音節韻の r', '-erte 型', rng)
        rows.append({'variant': name, '分析': 'Wesle: 1音節韻の r − -erte 型の差', 'unit': unit,
                     'excess_a': d['excess_1音節韻の r'], 'excess_b': d['excess_-erte 型'],
                     'alpha_a': d['alpha_1音節韻の r'], 'alpha_b': d['alpha_-erte 型'], 'p_exact': d['p_exact(両側)']})
    return rows


# ---------- A. サブラベルの版 ----------
def sublabel_lemmas(ann, *labels):
    return set(ann.loc[ann['sub_label'].isin(labels), 'lemma'])


def drop_lemmas(w, lemmas):
    return w[~(w['lemma'].isin(lemmas) | w['partner_lemma'].isin(lemmas))]


def herre_as_e(w, only_err):
    """ë の語と組む hêrre を hërre(ë)とみなす(Zwierzina 1901a S. 19–26)。only_err なら相手の norm に 'err' がある組だけ。"""
    w = w.copy()
    cond = w['partner_lemma'].astype(str).str.endswith('hêrre') & (w['e_origin'] == 'ë')
    if only_err:
        cond &= w['norm'].astype(str).str.lower().str.contains('err')
    idx = set(w.loc[cond, 'pair_index'])
    w.loc[cond, 'partner_e_origin'] = 'ë'
    w.loc[cond, 'partner_norm_vowel'] = 'e'
    is_h = w['lemma'].astype(str).str.endswith('hêrre') & w['pair_index'].isin(idx)
    w.loc[is_h, 'e_origin'] = 'ë'
    w.loc[is_h, 'norm_vowel'] = 'e'
    return w, idx


def sublabel_robustness(labels, out):
    rng = np.random.default_rng(20261123)
    w0 = pairs.load_words(labels)
    ann = pd.read_csv(config.ANNOTATION, dtype=str, keep_default_na=False)
    loans = sublabel_lemmas(ann, '借用', '借用語')
    wizzen = sublabel_lemmas(ann, 'i/ë 二重形')
    early = {l for l in set(w0['lemma'].dropna()) | set(w0['partner_lemma'].dropna()) if ph.base(l) in ph.EARLY_E}
    s = pd.read_csv(config.PAIRS, dtype=str, keep_default_na=False, usecols=['schroeder1'])
    v = pd.to_numeric(s['schroeder1'].str.extract(r'(\d+)')[0])
    cresc = set(s.index[(v >= config.CRESCENTIA[0]) & (v <= config.CRESCENTIA[1])])

    variants = {'基準': w0, 'Crescentia を除く': w0[~w0['pair_index'].isin(cresc)]}
    for name, lem in (('借用語を除く', loans), ('早く e になった語を除く', early), ('wizzen の過去形を除く', wizzen)):
        variants[name] = drop_lemmas(w0, lem)
    variants['hêrre = hërre(-ërre の相手)'], idx1 = herre_as_e(w0, True)
    variants['hêrre = hërre(ë の相手すべて)'], idx2 = herre_as_e(w0, False)
    variants['全部(借用・早い e・wizzen を除き、hêrre は -ërre の基準)'], _ = herre_as_e(drop_lemmas(w0, loans | early | wizzen), True)

    rows, removed, n_base = [], [], None
    for name, w in variants.items():
        p = make_pairs(w)
        rows += main_rows(p, None, name, rng)
        rows += other_rows(two_syll_other(w), name, rng)
        n_base = len(p) if n_base is None else n_base
        removed.append({'variant': name, 'e どうしの組': len(p), '基準との差': len(p) - n_base})
        if name in ('基準', 'Crescentia を除く'):
            rows += wesle_rows(p, name, rng)
    removed.append({'variant': '(参考)hêrre を ë とみなした組', 'e どうしの組': len(idx1), '基準との差': len(idx2)})
    res = pd.DataFrame(rows)
    res.to_csv(out / 'stav_ms276_sublabel_robustness.csv', index=False, encoding='utf-8-sig')
    pd.DataFrame(removed).to_csv(out / 'stav_ms276_sublabel_robustness_removed.csv', index=False, encoding='utf-8-sig')
    return res, pd.DataFrame(removed)


# ---------- B. 二次ウムラウトの候補 ----------
def candidate_sets():
    c = pd.read_csv(config.SECONDARY_UMLAUT, dtype=str, keep_default_na=False)
    ann = pd.read_csv(config.ANNOTATION, dtype=str, keep_default_na=False)
    lemmas = set(ann['lemma'])
    by_norm = ann.groupby('norm')['lemma'].agg(list)
    # Excel で lemma のセルにメモが入った行は、norm から annotation のレンマを戻す(norm が一意のときだけ)
    c['lemma'] = [by_norm[n][0] if lem not in lemmas and len(by_norm.get(n, [])) == 1 else lem
                  for lem, n in zip(c['lemma'], c['norm'])]
    chk = c['check'].str.strip()
    narrow = set(zip(c.loc[chk.str.startswith('〇'), 'lemma'], c.loc[chk.str.startswith('〇'), 'norm']))
    maybe = set(zip(c.loc[chk.str.startswith('要チェック'), 'lemma'], c.loc[chk.str.startswith('要チェック'), 'norm']))
    return {'除かない': set(), '狭い(〇)': narrow, '広い(〇+要チェック)': narrow | maybe}


def secondary_umlaut_robustness(labels, out):
    rng = np.random.default_rng(20261121)
    p = pairs.e_pairs(labels)
    k1, k2 = list(zip(p['lemma'], p['norm'])), list(zip(p['partner_lemma'], p['partner_norm']))
    w = pairs.other_vowel_words(labels)
    kw = list(zip(w['lemma'], w['norm']))
    rows, removed = [], []
    for name, s in candidate_sets().items():
        hit = np.array([a in s or b in s for a, b in zip(k1, k2)])
        removed.append({'variant': name, '除いた組(e 同士)': int(hit.sum()),
                        'うち流音の前': int((hit & (p['cons_class'] == LIQ)).sum()),
                        'うち閉鎖音の前': int((hit & (p['cons_class'] == STOP)).sum())})
        rows += main_rows(p[~hit], None, name, rng, diff_keys=('excess_流音', 'excess_閉鎖音'))
        hw = np.array([a in s for a in kw])
        rows += other_rows(w[~hw & (w['stratum'] == '2音節韻同士')], name, rng, 'e 以外の母音(2音節韻同士): 分布の差')
    res = pd.DataFrame(rows)
    res.to_csv(out / 'stav_ms276_secondary_umlaut_robustness.csv', index=False, encoding='utf-8-sig')
    return res, pd.DataFrame(removed)


def main(labels):
    out = config.out_dir_e(labels)
    pd.set_option('display.width', 250)
    pd.set_option('display.max_rows', 500)
    cols = ['variant', '分析', 'unit', 'pairs', 'same_share_obs', 'same_share_exp', 'p_exact', 'obs', 'exp', 'p_perm']
    res, removed = sublabel_robustness(labels, out)
    print(removed.to_string(index=False))
    print(res[[c for c in cols if c in res]].to_string(index=False))
    res, removed = secondary_umlaut_robustness(labels, out)
    print(removed.to_string(index=False))
    print(res[[c for c in cols if c in res]].to_string(index=False))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--labels', choices=['rem', 'annotation'], default='rem')
    main(ap.parse_args().labels)
