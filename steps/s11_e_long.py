"""手順11: 長い ê(4.2 の綴り、4.6 の ë–ê の後ろ。2026-12-03 ハル決定)。

A. ê の語の後続子音 × 相手(e_long_partner)
   脚韻語の強勢母音(norm)が ê の語について、後ろの子音の類(phonology.following_class)ごとに、
   相手が ê / ë / è / e(由来のラベルなし)/ e 以外の母音のどれかを数える。
   Zwierzina 1900(S. 256, 268–269)の「ê は ë とだけ組み、ë と組むのは r・l・h の前だけ」
   「閉鎖音の前の gêt・stêt は -ët と組まない」を、Kaiserchronik で見るため。
   対象: 手順4と同じ表(奇数の段落を除く、ReM のみのラベル)。ê の語が固有名詞(NE)・ラテン語(FM)の組、
         相手がラテン語の組、どちらかが重い語尾で韻を踏む語(trèhtîn など)の組は除く。
   数え方: 1組 = 1回(ê どうしの組は side 1 の側で数える)。類は ê の語の類。ê どうしの組で両側の類が違うものは
   「類が違う(ê どうし)」(zergêt : volstênt など)。
   検定はしない(閉鎖音の前の ê は数語しかない)。
B. ê の綴り(e_long_spelling)
   手順8 A と同じやり方で、本文全体の語のうち、語形の強勢母音が ê の語(NE・FM を除く)の写本の文字を取る
   (写本どおりの形 = TEI の abbr。手順8 の tokens_table と同じアラインメント)。
   本文全体 / 脚韻語、後続子音の類ごとに、写本の文字(e / e+記号(ê など) / æ / ほか)を数える。
   A の組にも両側の写本の文字を付ける(ms_e_long・ms_partner)。
出力(出力/03_e由来分析/ReMのみ/、出力/06_綴りと由来/):
  stav_ms276_e_long_partner[_pairs|_strata].csv
  stav_ms276_e_long_spelling[_tokens].csv
使い方: python steps/s11_e_long.py(手順1・2の後。乱数は使わない)
"""
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import config  # noqa: E402
from kchr import pairs, phonology as ph, rem, spelling, stress  # noqa: E402
from s08_spelling import side_letter, tei_words  # noqa: E402

LONG_E = 'ê'
PARTNER_ORDER = ['ê', 'ë', 'è', 'e(ラベルなし)']
CLASS_ORDER = ph.CONS_CLASSES + ['類が違う(ê どうし)', '不明']


def partner_cat(r):
    v = r['partner_norm_vowel']
    if not isinstance(v, str):
        return '不明'
    if v == LONG_E:
        return 'ê'
    if v == 'e':
        return r['partner_e_origin'] if r['partner_e_origin'] in ('ë', 'è') else 'e(ラベルなし)'
    return 'e 以外: ' + ph.GROUP.get(v, 'その他')


def e_long_pairs():
    w = pairs.load_words('rem')
    pg = pd.read_csv(config.PAIRS, usecols=['rhyme1_rem_pos_gen', 'rhyme2_rem_pos_gen']).astype(str)
    own_pg = [pg.at[i, f'rhyme{s}_rem_pos_gen'] for i, s in zip(w['pair_index'], w['side'])]
    partner_pg = [pg.at[i, 'rhyme2_rem_pos_gen' if s == 1 else 'rhyme1_rem_pos_gen']
                  for i, s in zip(w['pair_index'], w['side'])]
    w['pos_gen'], w['partner_pos_gen'] = own_pg, partner_pg
    x = w[w['norm_vowel'] == LONG_E].copy()
    x = x[~x['pos_gen'].isin(['NE', 'FM']) & ~x['pos'].fillna('').astype(str).str.startswith('NE')]
    x = x[x['partner_pos_gen'] != 'FM']
    x = x[~x['suffix_rhyme'] & ~x['partner_suffix_rhyme']]
    # ê どうしの組は1回だけ(side 1 の側。side 1 が除かれていれば side 2 を残す)
    both = x['partner_norm_vowel'] == LONG_E
    dup = both & (x['side'] == 2) & x['pair_index'].isin(x.loc[both & (x['side'] == 1), 'pair_index'])
    x = x[~dup].copy()
    x['cons_class'] = [ph.following_class(l, n, p) or '不明' for l, n, p in zip(x['lemma'], x['norm'], x['pos'])]
    x['coda'] = [ph.coda(l, n, p) for l, n, p in zip(x['lemma'], x['norm'], x['pos'])]
    x['partner_cons_class'] = [ph.following_class(l, n, p) or '不明'
                               for l, n, p in zip(x['partner_lemma'], x['partner_norm'], x['partner_pos'])]
    x['partner_coda'] = [ph.coda(l, n, p)
                         for l, n, p in zip(x['partner_lemma'], x['partner_norm'], x['partner_pos'])]
    x['partner_cat'] = x.apply(partner_cat, axis=1)
    x['same_class'] = x['cons_class'] == x['partner_cons_class']
    # ê どうしの組は、どちらの語の類を取るかが恣意的になるので、両側の類が違えば「類が違う」に入れる
    ee = x['partner_cat'] == 'ê'
    x.loc[ee & ~x['same_class'], 'cons_class'] = '類が違う(ê どうし)'
    x['type_key'] = [' : '.join(sorted((str(a), str(b)))) for a, b in zip(x['lemma'], x['partner_lemma'])]
    s = pd.read_csv(config.PAIRS, keep_default_na=False, dtype=str)
    x['ms_e_long'] = [side_letter(s.iloc[int(r.pair_index)], r.form, r.lemma) for r in x.itertuples()]
    x['ms_partner'] = [side_letter(s.iloc[int(r.pair_index)], r.partner_form, r.partner_lemma) for r in x.itertuples()]
    return x


def crosstab(x, unit):
    h = x if unit == 'トークン' else x.drop_duplicates('type_key')
    t = pd.crosstab(h['cons_class'], h['partner_cat'])
    cols = [c for c in PARTNER_ORDER if c in t.columns] + sorted(c for c in t.columns if c not in PARTNER_ORDER)
    t = t.reindex(index=[c for c in CLASS_ORDER if c in t.index], columns=cols, fill_value=0)
    t['計'] = t.sum(axis=1)
    t.loc['計'] = t.sum(axis=0)
    t = t.reset_index().rename(columns={'cons_class': 'ê の語の後続子音'})
    t.insert(0, 'unit', unit)
    return t


def spelling_tokens():
    """手順8 の tokens_table と同じアラインメントで、語形の強勢母音が ê の語を取る。"""
    wa, wm, where, _, last = tei_words()
    toks = rem.tokens(config.REM_Y)
    sm = SequenceMatcher(None, [rem.normalize_for_alignment(w) for w in wa],
                         [rem.normalize_for_alignment(w) for w in toks['dipl_utf']], autojunk=False)
    rows = []
    for b in sm.get_matching_blocks():
        for t in range(b.size):
            i, j = b.a + t, b.b + t
            r = toks.iloc[j]
            lemma, norm, pos = r['lemma'], r['norm'], r['pos']
            if not isinstance(lemma, str) or not isinstance(norm, str):
                continue
            if str(r['pos_gen']) in ('NE', 'FM') or str(pos).startswith('NE'):
                continue
            info = stress.word_info(lemma, norm, pos)
            if info['norm_vowel'] != LONG_E:
                continue
            form = re.sub(r'[.,:;]', '', wa[i])
            letter, cluster = spelling.ms_letter(form, norm, stress.stressed_index_in_norm(lemma, norm, pos))
            rows.append({'form': form, 'lemma': lemma, 'norm': norm, 'pos': pos, 'lemma_vowel': info['lemma_vowel'],
                         'cons_class': ph.following_class(lemma, norm, pos) or '不明',
                         'ms_letter': letter, 'ms_cluster': cluster, 'ms_class': spelling.letter_class(letter),
                         'rhyme_word': last[i], 'page': where[i][0]})
    return pd.DataFrame(rows)


def ms_group(c):
    if not isinstance(c, str):
        return None
    if c == 'e' or c == 'æ':
        return c
    return 'e+記号' if c.startswith('e+記号') else 'ほか(' + c + ')'


def spelling_summary(tok):
    out = []
    d0 = tok[tok['ms_class'].notna()].copy()
    d0['ms_group'] = d0['ms_class'].map(ms_group)
    for scope, d in (('全体', d0), ('脚韻語', d0[d0['rhyme_word']])):
        for cls, g in [('全体', d)] + [(c, d[d['cons_class'] == c]) for c in CLASS_ORDER]:
            if g.empty:
                continue
            for unit, h in (('トークン', g), ('タイプ(レンマ×写本の文字)', g.drop_duplicates(['lemma', 'ms_group']))):
                vc = h['ms_group'].value_counts()
                for k, n in vc.items():
                    ex = ' / '.join(h[h['ms_group'] == k].groupby(['lemma', 'form']).size()
                                    .sort_values(ascending=False).head(5)
                                    .reset_index().apply(lambda r: f"{r['lemma']} {r['form']}", axis=1))
                    out.append({'scope': scope, 'cons_class': cls, 'unit': unit, 'ms_group': k, 'n': int(n),
                                'share': round(n / vc.sum(), 3), 'examples': ex})
    return pd.DataFrame(out)


def main():
    out_e = config.out_dir_e('rem')
    config.OUT_SPELLING.mkdir(parents=True, exist_ok=True)
    pd.set_option('display.width', 250)
    pd.set_option('display.max_columns', 30)

    x = e_long_pairs()
    tab = pd.concat([crosstab(x, 'トークン'), crosstab(x, 'タイプ')], ignore_index=True)
    tab.to_csv(out_e / 'stav_ms276_e_long_partner.csv', index=False, encoding='utf-8-sig')
    strata = x.groupby(['stratum', 'cons_class', 'partner_cat']).size().rename('n').reset_index()
    strata.to_csv(out_e / 'stav_ms276_e_long_partner_strata.csv', index=False, encoding='utf-8-sig')
    cols = ['pair_index', 'side', 'stratum', 'cons_class', 'coda', 'partner_cat', 'partner_cons_class', 'partner_coda',
            'same_class', 'form', 'lemma', 'norm', 'ms_e_long', 'partner_form', 'partner_lemma', 'partner_norm',
            'ms_partner', 'type_key']
    x[cols].sort_values(['cons_class', 'partner_cat', 'lemma']).to_csv(
        out_e / 'stav_ms276_e_long_partner_pairs.csv', index=False, encoding='utf-8-sig')
    print('A. ê の語の組:', len(x))
    print(tab.to_string(index=False))
    e_part = x[x['partner_cat'].isin(['ë', 'è'])]
    print('相手が ë・è の組の後続子音の組み合わせ:')
    print(pd.crosstab(e_part['cons_class'], e_part['partner_cons_class']).to_string())
    print('ê–ë・è の組の写本の文字:', e_part.groupby(['ms_e_long', 'ms_partner'], dropna=False).size().to_dict())

    tok = spelling_tokens()
    tok.to_csv(config.OUT_SPELLING / 'stav_ms276_e_long_spelling_tokens.csv', index=False, encoding='utf-8-sig')
    summ = spelling_summary(tok)
    summ.to_csv(config.OUT_SPELLING / 'stav_ms276_e_long_spelling.csv', index=False, encoding='utf-8-sig')
    print('B. 本文の ê の語', len(tok), ' 写本の文字が取れた語', int(tok['ms_class'].notna().sum()))
    print(summ[(summ['unit'] == 'トークン') & (summ['cons_class'].isin(['全体', ph.STOP]))]
          .drop(columns='unit').to_string(index=False))


if __name__ == '__main__':
    main()
