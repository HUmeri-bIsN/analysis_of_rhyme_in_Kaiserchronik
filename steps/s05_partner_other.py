"""手順5: ë・è の語が e 以外の母音と組むとき、相手の母音の分布が違うか(副次的な問い、4.6)。

対象: 片側が ë / è、相手の強勢母音が e 以外の組(相手がラテン語の組、重い語尾の語は除く)。1組を1回数える。
検定: kchr.stats.partner_test()(χ² の並べ替え検定、母音ごとの並べ替え検定と Holm 補正)。
あわせて、相手が ê の組を除いた版(è–a・è–i の超過が ë–ê の裏返しかを見る)。
出力(出力/03_e由来分析/[ReMのみ/]):
  stav_ms276_e_origin_partner_other[_test|_pairs].csv
  stav_ms276_e_origin_partner_other_no_e_long[_test].csv
使い方: python steps/s05_partner_other.py [--labels rem|annotation]
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from kchr import pairs  # noqa: E402
from kchr.stats import partner_test  # noqa: E402

SEED = 20261104


def run(w, strata, rng):
    cat_rows, test_rows = [], []
    for s in strata:
        g = w[w['stratum'] == s]
        for unit, h in (('トークン', g), ('タイプ', g.drop_duplicates('type_key'))):
            rows, test = partner_test(h, rng)
            cat_rows += [{'stratum': s, 'unit': unit, **r} for r in rows]
            test_rows.append({'stratum': s, 'unit': unit, **test})
    return pd.DataFrame(cat_rows), pd.DataFrame(test_rows)


def main(labels):
    out = config.out_dir_e(labels)
    w = pairs.other_vowel_words(labels)
    with np.errstate(divide='ignore', invalid='ignore'):
        cats, tests = run(w, ('2音節韻同士', '1音節韻同士', '3音節以上の韻同士', '混合・不明'), np.random.default_rng(SEED))
    cats.to_csv(out / 'stav_ms276_e_origin_partner_other.csv', index=False, encoding='utf-8-sig')
    tests.to_csv(out / 'stav_ms276_e_origin_partner_other_test.csv', index=False, encoding='utf-8-sig')
    cols = ['pair_index', 'side', 'stratum', 'e_origin', 'form', 'lemma', 'partner_form',
            'partner_lemma', 'partner_norm', 'partner_vowel', 'syll', 'partner_syll']
    w[cols].sort_values(['stratum', 'partner_vowel', 'e_origin']).to_csv(
        out / 'stav_ms276_e_origin_partner_other_pairs.csv', index=False, encoding='utf-8-sig')

    cats2, tests2 = run(w[w['partner_vowel'] != 'ê'], ('2音節韻同士', '3音節以上の韻同士'), np.random.default_rng(SEED))
    cats2.to_csv(out / 'stav_ms276_e_origin_partner_other_no_e_long.csv', index=False, encoding='utf-8-sig')
    tests2.to_csv(out / 'stav_ms276_e_origin_partner_other_no_e_long_test.csv', index=False, encoding='utf-8-sig')

    pd.set_option('display.width', 300)
    two = cats[(cats['stratum'] == '2音節韻同士')]
    print(tests.to_string(index=False))
    print(two[['unit', 'partner_vowel', 'n', 'ë_obs', 'ë_exp', 'è_obs', 'è_exp', 'p_holm']].to_string(index=False))
    print('相手が ê の組を除く:')
    print(cats2[cats2['stratum'] == '2音節韻同士'][['unit', 'partner_vowel', 'n', 'ë_obs', 'ë_exp', 'è_obs', 'è_exp',
                                                    'p_holm']].to_string(index=False))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--labels', choices=['rem', 'annotation'], default='rem')
    main(ap.parse_args().labels)
