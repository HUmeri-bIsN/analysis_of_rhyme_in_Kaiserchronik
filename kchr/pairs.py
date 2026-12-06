"""集計の対象の表を作る(どの集計もここから読む)。

load_words(labels) … 脚韻語1語 = 1行の表にラベルを付け、決まった除外をしたもの。
  除外(2026-11-23 決定): 奇数の段落の組。固有名詞(ReM の品詞 NE)は e のラベルを外す(e 以外の母音の相手としては残る)。
e_pairs(labels) … 両側が ë / è の組(1組 = 1行)。重い語尾で韻を踏む語を含む組は除く。後ろの子音の類も付ける。
other_vowel_words(labels) … ë / è の語と、e 以外の母音の相手の組(相手がラテン語の組は除く、2026-11-25 決定)。
"""
import numpy as np
import pandas as pd

import config
from kchr import labels as lab
from kchr import phonology as ph


def load_annotation():
    return pd.read_csv(config.ANNOTATION)


def load_words(labels):
    """labels: 'rem' / 'annotation'。列: 語の情報、e_origin、syll(1・2・3音節)、suffix_rhyme、stratum(組の音節の層)。"""
    words = pd.read_csv(config.WORDS)
    w = lab.apply_labels(words, load_annotation(), labels)
    odd = pd.read_csv(config.PAIRS, usecols=['odd_section'])['odd_section']
    w = w[~w['pair_index'].map(odd).astype(bool)].copy()
    for pre in ('', 'partner_'):
        ne = w[f'{pre}pos'].fillna('').astype(str).str.startswith('NE')
        w.loc[ne, f'{pre}e_origin'] = None
    for pre in ('', 'partner_'):
        w[f'{pre}syll'] = [ph.syllable_class(ph.n_after(l, n, p))
                           for l, n, p in zip(w[f'{pre}lemma'], w[f'{pre}norm'], w[f'{pre}pos'])]
        w[f'{pre}suffix_rhyme'] = w[f'{pre}lemma'].map(ph.rhymes_on_suffix)
    w['stratum'] = [ph.STRATA.get((a, b), '混合(1音節と多音節)・不明') for a, b in zip(w['syll'], w['partner_syll'])]
    return w


def e_pairs_from_words(w, keep_excluded=False):
    """両側が ë / è の組(side 1 の行)。combo(ëë / èë / èè)、type_key(レンマの組)、excluded(重い語尾)。"""
    p = w[w['side'] == 1].copy()
    p = p[p['e_origin'].isin(['ë', 'è']) & p['partner_e_origin'].isin(['ë', 'è'])]
    p['combo'] = [''.join(sorted((a, b))) for a, b in zip(p['e_origin'], p['partner_e_origin'])]
    p['type_key'] = [' : '.join(sorted((a, b))) for a, b in zip(p['lemma'], p['partner_lemma'])]
    p['excluded'] = np.where(p['suffix_rhyme'] | p['partner_suffix_rhyme'], '接尾辞で韻を踏む語を含む', '')
    return p if keep_excluded else p[p['excluded'] == ''].copy()


def add_cons_class(p):
    p['c1'] = [ph.following_class(l, n, s) for l, n, s in zip(p['lemma'], p['norm'], p['pos'])]
    p['c2'] = [ph.following_class(l, n, s) for l, n, s in zip(p['partner_lemma'], p['partner_norm'], p['partner_pos'])]
    p['cons_class'] = [ph.pair_class(a, b) for a, b in zip(p['c1'], p['c2'])]
    return p


def per_side(p, func, name):
    """func(lemma, norm, pos) を両側に当てて、列 name+'1'・name+'2' を足す。"""
    p[name + '1'] = [func(l, n, s) for l, n, s in zip(p['lemma'], p['norm'], p['pos'])]
    p[name + '2'] = [func(l, n, s) for l, n, s in zip(p['partner_lemma'], p['partner_norm'], p['partner_pos'])]
    return p


def e_pairs(labels, keep_excluded=False):
    p = e_pairs_from_words(load_words(labels), keep_excluded)
    return add_cons_class(p) if not keep_excluded else p


def drop_latin_partner(w):
    """相手がラテン語(ReM の pos_gen が FM)の組を除く(sëhen : montem など)。"""
    pg = pd.read_csv(config.PAIRS, usecols=['rhyme1_rem_pos_gen', 'rhyme2_rem_pos_gen'])
    partner_pg = [pg.at[i, 'rhyme2_rem_pos_gen' if s == 1 else 'rhyme1_rem_pos_gen']
                  for i, s in zip(w['pair_index'], w['side'])]
    latin = pd.Series(partner_pg, index=w.index).astype(str).eq('FM')
    return w[~latin].copy()


def other_vowel_words_from(w):
    w = w[w['e_origin'].isin(['ë', 'è']) & ~w['suffix_rhyme'] & ~w['partner_suffix_rhyme']]
    w = w[w['partner_norm_vowel'].notna() & (w['partner_norm_vowel'] != 'e')].copy()
    w = drop_latin_partner(w)
    w['partner_vowel'] = w['partner_norm_vowel'].map(ph.GROUP).fillna('その他')
    w['type_key'] = w['lemma'].astype(str) + ' : ' + w['partner_lemma'].astype(str)
    return w


def other_vowel_words(labels):
    """1語 = 1行(片側だけが ë / è なので1組を1回だけ数える)。stratum は 1・2・3音節韻同士、それ以外は「混合・不明」。"""
    w = other_vowel_words_from(load_words(labels))
    w['stratum'] = w['stratum'].where(w['stratum'].isin(ph.SYLL3), '混合・不明')
    return w
