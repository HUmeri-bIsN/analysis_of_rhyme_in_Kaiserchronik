"""手順8: 写本の綴り(4.2 の前提、3.2.1、3.4.1)。

A. 本文全体の語で、ë と è の強勢母音が写本でどう書かれているか(tokens・summary)。
   対象は ReM(M121Y)の語とアラインメントできた語のうち、語形の強勢母音が e で由来が ë / è の語。
   脚韻語は annotation 込みのラベル、それ以外は自動ラベル。æ の割合の差はレンマ単位の並べ替え検定(画面に出す)。
B. 脚韻の e どうしの組(ReM のみ、手順4の組)で、両側の写本の文字の組み合わせ(pairs・pairs_summary)。
C. Bl. 1・8(主な写字生とは別の手で書き直された葉、Gaertner 1999)とそれ以外で A・B を比べる(hands)。
D. 脚韻語の強勢母音を norm と写本で比べる(norm_vs_ms_vowel。norm で語を選ぶことの代償の確認、3.4.1)。
A〜C の写本の文字は写本どおりの形(TEI の abbr)から取る(3.2.1)。D は脚韻語の表の語形(expan)のまま。
出力: 出力/06_綴りと由来/stav_ms276_e_spelling_{tokens,summary,pairs,pairs_summary,hands}.csv、
      出力/03_e由来分析/stav_ms276_norm_vs_ms_vowel.csv
使い方: python steps/s08_spelling.py(手順4の ReM のみの出力の後)
"""
import re
import sys
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from kchr import rem, spelling, stress, tei  # noqa: E402

OTHER_HAND = {'1r', '1v', '8r', '8v'}


def hand(page):
    return 'Bl. 1・8' if str(page) in OTHER_HAND else 'それ以外'


_WORDS = None


def tei_words():
    """tei.flat_words() の結果(abbr の語, expan の語, 場所, 装飾頭文字, 詩行末)。一度だけ作る。"""
    global _WORDS
    if _WORDS is None:
        _WORDS = tei.flat_words(tei.global_verses('abbr'), tei.global_verses('expan'))
    return _WORDS


def abbr_form(row, k, form):
    """組の表の脚韻語(expan、joined なら数語をつないだ形)に当たる abbr の形。取れなければ None。"""
    wa, wm = tei_words()[:2]
    if row[f'tei_word_index{k}'] == '':
        return None
    t = int(float(row[f'tei_word_index{k}']))
    for n in range(4):
        if ''.join(wm[t - n:t + 1]).strip('.,:;') == form:
            return re.sub(r'[.,:;]', '', ''.join(wa[t - n:t + 1]))
    return None


def side_letter(row, form, lemma):
    """組の表の行で、語形 form(とレンマ)の側の写本の文字の分類。照合は写本どおりの形(abbr)で行う。"""
    for exact in (True, False):
        for k in ('1', '2'):
            if row[f'rhyme{k}_rem_lemma'] == lemma and (not exact or str(row[f'rhyme{k}']) == form):
                norm, pos = row[f'rhyme{k}_rem_norm'], row[f'rhyme{k}_rem_pos']
                f = abbr_form(row, k, str(row[f'rhyme{k}']))
                if f is None:
                    return None
                letter, _ = spelling.ms_letter(f, norm, stress.stressed_index_in_norm(lemma, norm, pos))
                return spelling.letter_class(letter)
    return None


def tokens_table():
    """照合は写本どおりの形(abbr)で行う。expan は校訂者の解釈を含むため(2026-11-28 ハル決定)。
    省略記号の中に強勢の e が隠れている語(d͛ = der など)は文字が取れず、照合の対象から外れる。"""
    wa, wm, where, _, last = tei_words()
    toks = rem.tokens(config.REM_Y)
    sm = SequenceMatcher(None, [rem.normalize_for_alignment(w) for w in wa],
                         [rem.normalize_for_alignment(w) for w in toks['dipl_utf']], autojunk=False)
    ann = pd.read_csv(config.ANNOTATION)
    manual = ann.dropna(subset=['e_origin']).set_index(['lemma', 'norm'])['e_origin'].to_dict()
    rows = []
    for b in sm.get_matching_blocks():
        for t in range(b.size):
            i, j = b.a + t, b.b + t
            r = toks.iloc[j]
            lemma, norm, pos = r['lemma'], r['norm'], r['pos']
            if not isinstance(lemma, str) or not isinstance(norm, str):
                continue
            info = stress.word_info(lemma, norm, pos)
            label = manual.get((lemma, norm), info['e_origin_auto']) if last[i] else info['e_origin_auto']
            if label not in ('ë', 'è'):
                continue
            form = re.sub(r'[.,:;]', '', wa[i])
            letter, cluster = spelling.ms_letter(form, norm, stress.stressed_index_in_norm(lemma, norm, pos))
            rows.append({'form': form, 'lemma': lemma, 'norm': norm, 'pos': pos, 'e_origin': label,
                         'lemma_vowel': info['lemma_vowel'], 'ms_letter': letter, 'ms_cluster': cluster,
                         'ms_class': spelling.letter_class(letter), 'rhyme_word': last[i], 'page': where[i][0]})
    return pd.DataFrame(rows)


def summarize_tokens(tok):
    summ = []
    for scope, d in (('全体', tok), ('脚韻語', tok[tok['rhyme_word']])):
        d = d[d['ms_class'].notna()]
        for unit in ('トークン', 'タイプ(レンマ×写本の文字)'):
            h = d if unit == 'トークン' else d.drop_duplicates(['lemma', 'ms_class'])
            t = h.groupby(['e_origin', 'ms_class']).size().rename('n').reset_index()
            t['share'] = (t['n'] / t.groupby('e_origin')['n'].transform('sum')).round(3)
            t.insert(0, 'unit', unit)
            t.insert(0, 'scope', scope)
            summ.append(t)
    return pd.concat(summ, ignore_index=True)


def ae_test(tok, seed=20261104):
    """æ の割合が ë と è で違うか(同じレンマの語はまとめてラベルを入れ替える並べ替え検定)。"""
    rng = np.random.default_rng(seed)
    for scope, d in (('全体', tok), ('脚韻語', tok[tok['rhyme_word']])):
        d = d[d['ms_class'].notna()]
        lem = d.groupby('lemma').agg(lab=('e_origin', 'first'), ae=('ms_class', lambda s: (s == 'æ').sum()),
                                     n=('ms_class', 'size'))
        lab = lem['lab'].to_numpy() == 'è'
        ae, n = lem['ae'].to_numpy(), lem['n'].to_numpy()
        obs = ae[lab].sum() / n[lab].sum() - ae[~lab].sum() / n[~lab].sum()
        sims = np.empty(config.N_PERM)
        for k in range(config.N_PERM):
            m = rng.permutation(lab)
            sims[k] = ae[m].sum() / n[m].sum() - ae[~m].sum() / n[~m].sum()
        p = (np.sum(np.abs(sims) >= abs(obs)) + 1) / (config.N_PERM + 1)
        print(f'{scope}: æ の割合 è {ae[lab].sum()}/{n[lab].sum()}  ë {ae[~lab].sum()}/{n[~lab].sum()}  p = {p:.4f}')


def pair_spelling():
    p = pd.read_csv(config.out_dir_e('rem') / 'stav_ms276_e_origin_self_pairing_pairs.csv', keep_default_na=False)
    p = p[p['excluded'] == ''].copy()
    s = pd.read_csv(config.PAIRS, keep_default_na=False, dtype=str)
    p['ms1'] = [side_letter(s.iloc[int(r.pair_index)], r.form, r.lemma) for r in p.itertuples()]
    p['ms2'] = [side_letter(s.iloc[int(r.pair_index)], r.partner_form, r.partner_lemma) for r in p.itertuples()]
    p['origin_combo'] = p['combo']
    lab = lambda x: x if isinstance(x, str) else '?'  # noqa: E731
    p['ms_combo'] = [' : '.join(sorted([lab(a), lab(b)])) for a, b in zip(p['ms1'], p['ms2'])]
    p['hand'] = [hand(s.iloc[int(i)]['page']) for i in p['pair_index']]
    rows = []
    for unit, d in (('トークン', p), ('タイプ', p.drop_duplicates(['type_key', 'ms_combo']))):
        t = d.groupby(['origin_combo', 'ms_combo']).size().rename('n').reset_index()
        t['share'] = (t['n'] / t.groupby('origin_combo')['n'].transform('sum')).round(3)
        t.insert(0, 'unit', unit)
        rows.append(t)
    return p, pd.concat(rows, ignore_index=True)


def hands(tok, p):
    rows = []
    t = tok[tok['ms_class'].notna()].copy()
    t['hand'] = t['page'].map(hand)
    for scope, d in (('全体', t), ('脚韻語', t[t['rhyme_word']])):
        g = d.groupby(['hand', 'e_origin', 'ms_class']).size().rename('n').reset_index()
        g['share'] = (g['n'] / g.groupby(['hand', 'e_origin'])['n'].transform('sum')).round(3)
        rows.append(g.assign(part='語の綴り', scope=scope))
    g = p.groupby(['hand', 'origin_combo', 'ms_combo']).size().rename('n').reset_index()
    g['share'] = (g['n'] / g.groupby(['hand', 'origin_combo'])['n'].transform('sum')).round(3)
    rows.append(g.assign(part='組の綴り', scope='脚韻の e どうしの組'))
    out = pd.concat(rows, ignore_index=True)
    return out[['part', 'scope'] + [c for c in out.columns if c not in ('part', 'scope')]]


def norm_vs_ms():
    d = pd.read_csv(config.WORDS, dtype=str, keep_default_na=False)
    d = d[(d.norm != '') & (d.lemma != '')]
    rows = []
    for _, r in d.iterrows():
        k = stress.stressed_index_in_norm(r.lemma, r.norm, r.pos)
        letter, unit = spelling.ms_letter(r.form, r.norm, k)
        nv = r.norm[k] if k is not None and k < len(r.norm) else None
        rows.append((r.pair_index, r.side, r.form, r.lemma, r.norm, nv, letter, unit, r.partner_form, r.partner_norm))
    x = pd.DataFrame(rows, columns=['pair', 'side', 'form', 'lemma', 'norm', 'norm_v', 'ms', 'ms_unit', 'partner_form',
                                    'partner_norm'])
    first = lambda s: unicodedata.normalize('NFKD', s.lower())[0]  # noqa: E731
    x['ms_c'] = x.ms.map(lambda s: None if not isinstance(s, str) else
                         ('e' if first(s) == 'e' else 'æ' if s.startswith('æ') else first(s)))
    x['norm_c'] = x.norm_v.map(lambda s: None if not isinstance(s, str) else first(s))
    return x


def main():
    config.OUT_SPELLING.mkdir(parents=True, exist_ok=True)
    pd.set_option('display.width', 250)
    tok = tokens_table()
    tok.to_csv(config.OUT_SPELLING / 'stav_ms276_e_spelling_tokens.csv', index=False, encoding='utf-8-sig')
    summ = summarize_tokens(tok)
    summ.to_csv(config.OUT_SPELLING / 'stav_ms276_e_spelling_summary.csv', index=False, encoding='utf-8-sig')
    print('A. 本文の語', len(tok), ' 写本の文字が取れた語', int(tok['ms_class'].notna().sum()))
    print(summ[summ['unit'] == 'トークン'].pivot_table(index=['scope', 'ms_class'], columns='e_origin', values='n',
                                                     fill_value=0).to_string())
    ae_test(tok)

    p, psum = pair_spelling()
    p[['pair_index', 'stratum', 'origin_combo', 'form', 'lemma', 'e_origin', 'ms1', 'partner_form', 'partner_lemma',
       'partner_e_origin', 'ms2', 'ms_combo', 'type_key']].to_csv(
        config.OUT_SPELLING / 'stav_ms276_e_spelling_pairs.csv', index=False, encoding='utf-8-sig')
    psum.to_csv(config.OUT_SPELLING / 'stav_ms276_e_spelling_pairs_summary.csv', index=False, encoding='utf-8-sig')
    print('B. e どうしの組', len(p))
    print(psum[psum['unit'] == 'トークン'].to_string(index=False))

    h = hands(tok, p)
    h.to_csv(config.OUT_SPELLING / 'stav_ms276_e_spelling_hands.csv', index=False, encoding='utf-8-sig')
    print('C. Bl. 1・8 の組:', p[p['hand'] == 'Bl. 1・8']['ms_combo'].value_counts().to_dict())

    x = norm_vs_ms()
    x.to_csv(config.OUT_E / 'stav_ms276_norm_vs_ms_vowel.csv', index=False, encoding='utf-8-sig')
    print('D. 脚韻語', len(x), ' 写本の文字が取れた', int(x.ms_c.notna().sum()))
    print(pd.crosstab(x.norm_c.fillna('?'), x.ms_c.fillna('?')).loc[['e']].to_string())
    print('写本 e / norm 非 e:', int(((x.ms_c == 'e') & (x.norm_c != 'e')).sum()))


if __name__ == '__main__':
    main()
