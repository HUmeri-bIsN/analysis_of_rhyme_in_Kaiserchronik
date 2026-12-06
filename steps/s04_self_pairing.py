"""手順4: ë・è が同じ由来の語と組みやすいか(問い1、4.3)。

対象: 両側の強勢母音が e で、由来が ë か è の組(重い語尾で韻を踏む語を含む組は除く)。1組を1回数える。
層: 強勢母音の後ろの母音の数による音節の型(1・2・3音節韻同士 など)と全体。単位: トークン と タイプ(レンマの組の異なり)。
検定: kchr.stats.stats()(本文の p は p_exact)。1音節韻と2音節韻で偏りの強さが違うかは stratum_difference()。
出力(出力/03_e由来分析/[ReMのみ/]):
  stav_ms276_e_origin_self_pairing.csv              … 層 × 単位
  stav_ms276_e_origin_self_pairing_by_syllable.csv  … 1音節韻と2音節韻の差
  stav_ms276_e_origin_partner_by_syllable.csv       … ë / è の語の相手の母音の分布(e 以外も)
  stav_ms276_e_origin_self_pairing_pairs.csv        … 対象にした組の一覧
使い方: python steps/s04_self_pairing.py [--labels rem|annotation]
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from kchr import pairs, phonology as ph  # noqa: E402
from kchr.stats import stats, stratum_difference  # noqa: E402

SEED = 20261104


def partner_distribution(w):
    """ë / è の語の相手の母音の分布(1音節韻同士・2音節韻同士。語単位)。"""
    d = w[w['e_origin'].isin(['ë', 'è']) & ~w['suffix_rhyme'] & ~w['partner_suffix_rhyme']
          & w['stratum'].isin(['1音節韻同士', '2音節韻同士'])].copy()
    d['partner_class'] = np.where(
        d['partner_e_origin'].isin(['ë', 'è']), 'e(' + d['partner_e_origin'].astype(str) + ')',
        np.where(d['partner_norm_vowel'] == 'e', 'e(その他)', d['partner_norm_vowel'].map(ph.GROUP).fillna('その他')))
    d = d[d['partner_norm_vowel'].notna()]
    t = (d.groupby(['stratum', 'e_origin', 'partner_class'])
         .agg(tokens=('form', 'size'), types=('lemma', lambda s: len(set(zip(s, d.loc[s.index, 'partner_lemma'])))))
         .reset_index())
    t['share'] = (t['tokens'] / t.groupby(['stratum', 'e_origin'])['tokens'].transform('sum')).round(3)
    return t


def main(labels):
    out = config.out_dir_e(labels)
    rng = np.random.default_rng(SEED)
    words = pairs.load_words(labels)
    p = pairs.e_pairs_from_words(words, keep_excluded=True)
    kept = p[p['excluded'] == '']
    rows = []
    strata = [('全体', kept), ('全体(1・2・3音節韻同士のみ)', kept[kept['stratum'].isin(ph.SYLL3)])]
    strata += [(s, kept[kept['stratum'] == s]) for s in ph.STRATUM_NAMES]
    for name, g in strata:
        for unit, h in (('トークン', g), ('タイプ', g.drop_duplicates('type_key'))):
            if len(h):
                rows.append({'stratum': name, 'unit': unit, **stats(h['e_origin'], h['partner_e_origin'], rng)})
    res = pd.DataFrame(rows)
    res.to_csv(out / 'stav_ms276_e_origin_self_pairing.csv', index=False, encoding='utf-8-sig')

    diff = pd.DataFrame([{'unit': u, **stratum_difference(h, '1音節韻同士', '2音節韻同士', rng)}
                         for u, h in (('トークン', kept), ('タイプ', kept.drop_duplicates('type_key')))])
    diff.to_csv(out / 'stav_ms276_e_origin_self_pairing_by_syllable.csv', index=False, encoding='utf-8-sig')
    partner_distribution(words).to_csv(out / 'stav_ms276_e_origin_partner_by_syllable.csv', index=False,
                                       encoding='utf-8-sig')
    cols = ['pair_index', 'stratum', 'excluded', 'combo', 'form', 'lemma', 'e_origin', 'syll',
            'partner_form', 'partner_lemma', 'partner_e_origin', 'partner_syll', 'type_key']
    p[cols].sort_values(['excluded', 'stratum', 'combo', 'type_key']).to_csv(
        out / 'stav_ms276_e_origin_self_pairing_pairs.csv', index=False, encoding='utf-8-sig')

    pd.set_option('display.width', 250)
    print(res[['stratum', 'unit', 'pairs', 'obs_ëë', 'exp_ëë', 'obs_èè', 'exp_èè', 'obs_ëè', 'exp_ëè',
               'same_share_obs', 'same_share_exp', 'p_exact']].to_string(index=False))
    print(diff.to_string(index=False))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--labels', choices=['rem', 'annotation'], default='rem')
    main(ap.parse_args().labels)
