"""手順1: 脚韻の組を作る(3.3)。

入力: 素材の TEI と ReM、データ/stav_ms276_couplet_overrides.csv
出力: 出力/02_脚韻ペア/stav_ms276_rhyme_pairs_schroeder.csv … 1行 = 1組(3行組は3組に展開)
      出力/05_確実な対句/stav_ms276_reliable_sections_schroeder.csv … 段落ごと: 確実な段落か、外れた理由(3.3.3)
使い方: python steps/s01_couplets.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from kchr import couplets  # noqa: E402


def main():
    config.OUT_PAIRS.mkdir(parents=True, exist_ok=True)
    config.OUT_RELIABLE.mkdir(parents=True, exist_ok=True)
    df, rv, grp = couplets.build_pairs()
    df.to_csv(config.PAIRS, index=False, encoding='utf-8-sig')
    print('ReM の詩行', len(rv), ' 組', len(df), df['group_type'].value_counts().to_dict())
    singles = [rv[g[0]]['name'] for _, t, g in grp if t == 'single']
    print('段落', len(set(s for s, _, _ in grp)), ' 奇数の段落', sum(t == 'triplet_end' for _, t, _ in grp),
          ' 相手の無い詩行', singles)
    for s in ('1', '2'):
        print(f'spelling_source{s}', df[f'spelling_source{s}'].value_counts().to_dict())
    c = df[df['group_type'] == 'couplet']['rhyme_closeness'].value_counts(normalize=True).sort_index().round(3)
    print('語末の近さ(対句のみ。0 = 全く合わない、2 = 同じ)', c.to_dict())

    rel = couplets.reliable_sections(df)
    rel.to_csv(config.RELIABLE_SECTIONS, index=False, encoding='utf-8-sig')
    r = rel[rel['reliable']]
    print('確実な段落', len(r), '/', len(rel), ' 組', int(r['n_pairs'].sum()), '/', len(df))
    print(rel.loc[~rel['reliable'], 'reasons'].str.split(' / ').explode().value_counts().to_dict())


if __name__ == '__main__':
    main()
