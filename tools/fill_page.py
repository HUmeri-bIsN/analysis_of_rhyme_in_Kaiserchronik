"""作業用: annotation の source に書いた「辞書, s.v. 見出し」から、空の page を埋める(ネットに出る)。

書き方(source):
  BMZ, s.v. behende          → page「Bd. I, S. 631a」
  BMZ, s.v. behende (adv.)   → 同じ見出しが複数あるときは ( ) の品詞で選ぶ
  Lexer, s.v. un-gesëʒʒen    → page「Bd. II, Sp. 1867」
  DWDS, s.v. Statt           → page「https://www.dwds.de/wb/Statt」
  Köbler 2014, s.v. pflegan  → 埋めない(オンライン版で頁が無い)
  同じ文献の中で参照をたどったら「→」、別の文献へ移ったら「; 」。page も同じ順・同じ区切りで、埋められない部分は「—」。
EWA・DFD・Findebuch は URL を手で。候補が決まらないときは page に〔候補: …〕と書く。
対象はハルの記入の表(データ/stav_ms276_e_origin_annotation_manual.csv)。page が空か〔候補 の行だけ。Excel を閉じてから。
使い方: python tools/fill_page.py [write]
"""
import re
import shutil
import sys
import urllib.parse
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from kchr import bmz  # noqa: E402

SEG = re.compile(r'^\s*(?:(?P<dict>[A-Za-zÄÖÜäöü]+(?: \d{4})?),\s*)?(?:s\.v\.\s*)?(?P<head>.+?)\s*(?:\((?P<gram>[^)]*)\))?\s*$')
_cache = {}


def ref_for(dic, head, hint):
    key = (dic, head, hint)
    if key not in _cache:
        _cache[key] = (bmz.bmz_ref(head, hint) if dic == 'BMZ' else bmz.lexer_ref(head, hint) if dic == 'Lexer'
                       else 'https://www.dwds.de/wb/' + urllib.parse.quote(head) if dic == 'DWDS' else '')
    return _cache[key]


def page_for(source):
    groups, manual = [], []
    for group in source.split(';'):
        prev, parts = None, []
        for seg in group.split('→'):
            m = SEG.match(seg)
            if not m:
                parts.append('')
                continue
            dic = m.group('dict') or prev
            prev = dic
            if dic in ('EWA', 'DFD', 'Findebuch'):
                manual.append(dic)
            parts.append(ref_for(dic, m.group('head').strip(), m.group('gram')) or '' if dic else '')
        groups.append(' → '.join(p or '—' for p in parts) if any(parts) else '—')
    return ('; '.join(groups) if any(g != '—' for g in groups) else ''), manual


def main():
    path = config.ANNOTATION_MANUAL
    ann = pd.read_csv(path, dtype=str, keep_default_na=False)
    retry = ann['page'].str.contains('〔候補', regex=False)
    rows = []
    for i, r in ann[((ann['page'] == '') | retry) & (ann['source'] != '')].iterrows():
        page, manual = page_for(r['source'])
        if retry[i] and page == r['page']:
            continue
        if page or manual:
            rows.append({'row': i + 2, 'lemma': r['lemma'], 'source': r['source'], 'page_new': page,
                         'manual': '、'.join(manual) + ' は URL を手で' if manual else ''})
    d = pd.DataFrame(rows, columns=['row', 'lemma', 'source', 'page_new', 'manual'])
    print(d.to_string(index=False) if len(d) else '埋める行なし')
    if 'write' in sys.argv[1:] and len(d):
        shutil.copy(path, path.with_name(path.stem + '_backup_before_fill_page.csv'))
        for r in d.itertuples():
            if r.page_new:
                ann.at[r.row - 2, 'page'] = r.page_new
        ann.to_csv(path, index=False, encoding='utf-8-sig')
        print(f'{(d.page_new != "").sum()} 行の page を埋めた')


if __name__ == '__main__':
    main()
