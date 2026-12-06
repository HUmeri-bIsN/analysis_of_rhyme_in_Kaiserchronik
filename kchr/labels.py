"""脚韻語1語 = 1行の表と、由来のラベルの付け方(ReM のみ / annotation 込み)、annotation の雛形。

ラベルの2つの版:
  rem        … ReM のレンマの自動ラベル(ë / è)だけ。review の語と、強勢母音の取り違えの行は外す。本文の主の集計。
  annotation … 手作業の確認表(annotation)の e_origin(review の語への提案も含む)。比較用。
"""
import pandas as pd

from kchr import stress


def build_rhyme_word_table(pairs):
    """脚韻の組の表を、脚韻語1語 = 1行の縦長の表にする。各行は相手側の情報(partner_*)を持つ。"""
    records = []
    for idx, row in pairs.iterrows():
        info = {}
        for s in ('1', '2'):
            lemma, norm, pos = row[f'rhyme{s}_rem_lemma'], row[f'rhyme{s}_rem_norm'], row[f'rhyme{s}_rem_pos']
            info[s] = {'form': row[f'rhyme{s}'], 'lemma': lemma, 'norm': norm, 'pos': pos,
                       'infl': row[f'rhyme{s}_rem_infl'], **stress.word_info(lemma, norm, pos)}
        for s, o in (('1', '2'), ('2', '1')):
            rec = {'pair_index': idx, 'side': int(s), **info[s]}
            rec.update({f'partner_{k}': v for k, v in info[o].items()})
            records.append(rec)
    return pd.DataFrame(records)


def apply_annotation(words, annotation):
    """annotation 込みのラベル: (lemma, norm) が annotation にあればその e_origin、無ければ自動ラベル。サブラベルも付ける。"""
    out = words.copy()
    manual = annotation.dropna(subset=['e_origin']).set_index(['lemma', 'norm'])['e_origin'].to_dict()
    s = annotation[annotation['sub_label'].fillna('') != '']
    sub = s.set_index(['lemma', 'norm'])['sub_label'].to_dict()
    for pre in ('', 'partner_'):
        keys = list(zip(out[f'{pre}lemma'], out[f'{pre}norm']))
        out[f'{pre}e_origin'] = [manual.get(k, a) for k, a in zip(keys, out[f'{pre}e_origin_auto'])]
        out[f'{pre}sub_label'] = [sub.get(k, '') for k in keys]
    return out


def stress_error_keys(annotation):
    """強勢母音の取り違え(プログラムの不具合)で「対象外」にした (lemma, norm)。note に「プログラムの取り違え」とある行。"""
    note = annotation['note'].fillna('').astype(str)
    m = note.str.contains('プログラムの取り違え') & (annotation['e_origin'] == '対象外')
    return set(zip(annotation.loc[m, 'lemma'], annotation.loc[m, 'norm']))


def apply_rem_labels(words, annotation):
    """ReM のみのラベル: 自動ラベルが ë / è ならそのまま、review と取り違えの行は None。サブラベルは使わない。"""
    out = words.copy()
    errors = stress_error_keys(annotation)
    for pre in ('', 'partner_'):
        keys = list(zip(out[f'{pre}lemma'], out[f'{pre}norm']))
        out[f'{pre}e_origin'] = [None if (k in errors or a not in ('ë', 'è')) else a
                                 for k, a in zip(keys, out[f'{pre}e_origin_auto'])]
        out[f'{pre}sub_label'] = ''
    return out


def apply_labels(words, annotation, labels):
    return apply_rem_labels(words, annotation) if labels == 'rem' else apply_annotation(words, annotation)


# ---------- annotation の雛形 ----------
MANUAL_COLS = ['e_origin', 'sub_label', 'source', 'page', 'note']  # ハルが記入する列


def annotation_template(words):
    """(lemma, norm) ごとの確認表の雛形。語形の強勢母音が e の語(自動ラベルが付いた語)だけ。"""
    target = words[words['e_origin_auto'].notna()]
    g = (target.groupby(['lemma', 'norm'])
         .agg(lemma_vowel=('lemma_vowel', 'first'), norm_vowel=('norm_vowel', 'first'),
              e_origin_auto=('e_origin_auto', 'first'), n_tokens=('form', 'size'),
              forms=('form', lambda s: ' / '.join(sorted(set(s.dropna().astype(str)))[:5])))
         .reset_index()
         .sort_values(['e_origin_auto', 'n_tokens'], ascending=[True, False]))
    g['e_origin'] = g['e_origin_auto'].where(g['e_origin_auto'] != 'review')
    for c in MANUAL_COLS[1:]:
        g[c] = ''
    return g


def merge_manual(template, manual):
    """雛形に、手作業の列(MANUAL_COLS)を (lemma, norm) で引き継ぐ。手作業の表に無い行は雛形の値のまま。
    行の順は手作業の表の順(ハルが Excel の行番号で作業しているため)、新しい行は後ろに足す。"""
    m = manual[['lemma', 'norm'] + MANUAL_COLS].copy()
    m['e_origin'] = m['e_origin'].replace('', None)  # 空欄は雛形の値(自動ラベル)で埋める
    out =template.drop(columns=MANUAL_COLS).merge(m, on=['lemma', 'norm'], how='left', indicator=True)
    fresh = template.set_index(['lemma', 'norm'])['e_origin']
    out['e_origin'] = out.set_index(['lemma', 'norm'])['e_origin'].fillna(fresh).values
    for c in MANUAL_COLS[1:]:
        out[c] = out[c].fillna('')
    order = {k: i for i, k in enumerate(zip(manual['lemma'], manual['norm']))}
    out['_o'] = [order.get(k, len(order) + i) for i, k in enumerate(zip(out['lemma'], out['norm']))]
    return out.sort_values('_o').drop(columns=['_o', '_merge']).reset_index(drop=True)
