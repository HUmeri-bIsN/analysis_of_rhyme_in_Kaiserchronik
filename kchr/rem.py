"""ReM(Referenzkorpus Mittelhochdeutsch, Version 2.1)の CorA-XML を読む。

フォーラウ写本のカイザークロニクは M121Y にあり、Schröder 版の v. 277–1136、8096–8953、16376–17283 は M121V(MiGraKo)にある。
<layoutinfo><line name="..."> が Schröder 版の詩行番号なので、詩行の切れ目と番号は ReM から取る。
トークンの注釈(tok_anno): norm(正規化した語形)、lemma(見出し。ë / è を書き分ける)、pos(品詞)、inflClass(活用の類)など。

TEI の語とは、写本の綴り同士(TEI の abbr と ReM の tok_dipl)を語の並びでアラインメントして対応させる
(difflib.SequenceMatcher)。外部の番号(行番号など)は両者で体系が違うので使わない。
"""
import re
from collections import defaultdict

import pandas as pd
from lxml import etree

import config

ANNO_FIELDS = ['norm', 'lemma', 'lemma_gen', 'lemma_idmwb', 'pos', 'pos_gen', 'infl', 'inflClass', 'inflClass_gen']


def normalize_for_alignment(word):
    """アラインメント用に綴りの揺れ(ſ/s、æ/ae、大文字)を吸収する。分析には使わない。"""
    if not word:
        return ''
    return word.lower().replace('ſ', 's').replace('æ', 'ae').strip('.,:;')


def tokens(path):
    """1ファイルの語(句読点を除く)を表にする。注釈は最初の tok_anno から取る。列: dipl_utf と ANNO_FIELDS。"""
    records = []
    for tok in etree.parse(str(path)).getroot().iter('token'):
        if tok.get('type') != 'token':
            continue
        dipl, anno = tok.find('tok_dipl'), tok.find('tok_anno')
        rec = {'dipl_utf': dipl.get('utf') if dipl is not None else None}
        for f in ANNO_FIELDS:
            el = anno.find(f) if anno is not None else None
            rec[f] = el.get('tag') if el is not None else None
        records.append(rec)
    return pd.DataFrame(records)


def verse_key(name):
    m = re.fullmatch(r'(\d+)([a-z]*)', name)
    return int(m.group(1)), m.group(2)


def verses():
    """ReM の詩行(Schröder 番号)ごとに、写本の綴り(tok_dipl)の語の列と、最後の語の注釈を返す(Schröder 番号の順)。
    行末で割れた語(ha⸗ ben)は1つの token に複数の tok_dipl があるので、token 単位でつなぐ。
    脚韻語の注釈は、その token の最後の tok_anno から取る。"""
    out = []
    for path in config.REM_FILES:
        root = etree.parse(str(path)).getroot()
        toks, dipl_owner, dipl_order = [], {}, []
        for tok in root.iter('token'):
            if tok.get('type') != 'token':  # 句読点: 詩行の範囲の端になりうるので位置だけ記録する
                dipl_order += [d.get('id') for d in tok.findall('tok_dipl')]
                continue
            annos = tok.findall('tok_anno')
            anno = annos[-1] if annos else None
            info = {f: (anno.find(f).get('tag') if anno is not None and anno.find(f) is not None else None)
                    for f in ANNO_FIELDS}
            dipls = tok.findall('tok_dipl')
            utf = ''.join((d.get('utf') or '') for d in dipls).replace('⸗', '').replace('-', '')
            toks.append((utf, info))
            for d in dipls:
                dipl_owner[d.get('id')] = len(toks) - 1
                dipl_order.append(d.get('id'))
        pos = {d: i for i, d in enumerate(dipl_order)}
        for line in root.find('layoutinfo').findall('line'):
            a, _, b = line.get('range').partition('..')
            b = b or a
            if a not in pos or b not in pos:
                continue
            tix = list(dict.fromkeys(dipl_owner[d] for d in dipl_order[pos[a]:pos[b] + 1] if d in dipl_owner))
            if tix:
                out.append({'name': line.get('name'), 'source': path.stem,
                            'dipl': [toks[t][0] for t in tix], 'last': toks[tix[-1]][1]})
    out.sort(key=lambda v: verse_key(v['name']))
    return out


def mwb_ids():
    """(lemma, norm) → MWB の ID(lemma_idmwb)のリスト。1トークンが複数の tok_anno に割れる語があるので、全部の tok_anno を見る。"""
    ids = defaultdict(list)
    for path in config.REM_FILES:
        for anno in etree.parse(str(path)).getroot().iter('tok_anno'):
            vals = {k: (anno.find(k).get('tag') if anno.find(k) is not None else None)
                    for k in ('lemma', 'norm', 'lemma_idmwb')}
            mid = vals['lemma_idmwb']
            if mid and mid.strip('-') and mid not in ids[(vals['lemma'], vals['norm'])]:
                ids[(vals['lemma'], vals['norm'])].append(mid)
    return ids
