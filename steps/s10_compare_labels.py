"""手順10: ReM のみのラベルと annotation 込みのラベルで、主な数字を横に並べる(4.7)。

先に手順4〜6を両方の --labels で実行しておく。
出力: 出力/03_e由来分析/ReMのみ/compare_rem_vs_annotation.csv(1行 = 1つの数字)
使い方: python steps/s10_compare_labels.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402

# ファイル名, 行を特定する列, 並べる数字の列
TABLES = [
    ('stav_ms276_e_origin_self_pairing.csv', ['stratum', 'unit'],
     ['pairs', 'obs_ëë', 'exp_ëë', 'obs_èè', 'exp_èè', 'obs_ëè', 'exp_ëè', 'same_share_obs', 'same_share_exp', 'p_exact']),
    ('stav_ms276_e_origin_self_pairing_by_syllable.csv', ['unit'], ['差(α)', 'p_exact(両側)']),
    ('stav_ms276_e_origin_partner_other_test.csv', ['stratum', 'unit'], ['n', 'ë', 'è', 'chi2', 'p_perm']),
    ('stav_ms276_e_origin_partner_other.csv', ['stratum', 'unit', 'partner_vowel'],
     ['n', 'ë_obs', 'ë_exp', 'è_obs', 'è_exp', 'p_perm', 'p_holm']),
    ('stav_ms276_e_origin_by_consonant.csv', ['data', 'class', 'unit'],
     ['pairs', 'same_share_obs', 'same_share_exp', 'p_exact']),
    ('stav_ms276_e_origin_by_consonant_diff.csv', ['data', 'unit'], ['差(α)', 'p_exact(両側)']),
]


def main():
    ann_dir, rem_dir = config.out_dir_e('annotation'), config.out_dir_e('rem')
    rows = []
    for name, keys, vals in TABLES:
        a, r = pd.read_csv(ann_dir / name), pd.read_csv(rem_dir / name)
        m = a[keys + vals].merge(r[keys + vals], on=keys, how='outer', suffixes=('_ann', '_rem'))
        for _, row in m.iterrows():
            for v in vals:
                rows.append({'table': name.replace('stav_ms276_e_origin_', '').replace('.csv', ''),
                             'key': ' / '.join(str(row[k]) for k in keys), 'value': v,
                             'ann': row[f'{v}_ann'], 'rem': row[f'{v}_rem']})
    out = pd.DataFrame(rows)
    out.to_csv(rem_dir / 'compare_rem_vs_annotation.csv', index=False, encoding='utf-8-sig')
    print(len(out), '行 →', rem_dir / 'compare_rem_vs_annotation.csv')


if __name__ == '__main__':
    main()
