"""Kaiserchronik digital(heiEDITIONS)の TEI-XML から本文を読む。

TEI の構造: sourceDoc > surface(写本の1ページ)> zone(段)> line(写本の物理行)。
フォーラウ写本は詩行を点「.」で区切って続けて書くので、物理行は詩行と一致しない。
そこで写本全体の物理行を段をまたいでつなぎ、点で切って詩行にする(global_verses())。

本文に入れないもの: 校訂注(note)、傍記の指示(metamark)、編者の章題(milestone ana="hc:Heading" の直後の文字列)。
<choice> は choice_mode で abbr(写本の省略形のまま)か expan(展開形)を選ぶ。
<g ref="#char_..."> は teiHeader の charDecl の対応表で文字に置き換える。<gap> は GAP_MARKER にする。
"""
import re

from lxml import etree

import config

NS = {'tei': 'http://www.tei-c.org/ns/1.0'}
XML_ID = '{http://www.w3.org/XML/1998/namespace}id'
# 判読不能・欠損の印。1文字の省略記号(U+2026)にする(ASCII の '...' だと点で詩行を切るときに切れてしまう)
GAP_MARKER = '[…]'
SKIP_CONTENT_TAGS = {'note', 'metamark'}
NO_TEXT_TAGS = {'milestone', 'anchor', 'pb', 'cb'}
MARK = '¶'  # 装飾頭文字(hc:Lombard)の位置の印。段落の区切りに使う


def build_glyph_map(root):
    """charDecl の <glyph> から、本文の <g ref="#char_xxx"/> を置き換える文字の表を作る。"""
    glyph_map = {}
    for glyph in root.xpath('//tei:glyph', namespaces=NS):
        mapping = glyph.xpath('tei:mapping[@ana="hc:CharacterEquivalentStandard"]/text()', namespaces=NS)
        if mapping:
            glyph_map[glyph.get(XML_ID)] = mapping[0]
    return glyph_map


def extract_text(elem, glyph_map, choice_mode='expan'):
    """要素の中の本文を、上の規則で再帰的につなぐ。"""
    primary, fallback = ('tei:abbr', 'tei:expan') if choice_mode == 'abbr' else ('tei:expan', 'tei:abbr')
    parts = [elem.text or '']
    for child in elem:
        tag = etree.QName(child).localname
        if tag == 'choice':
            target = child.find(primary, namespaces=NS)
            if target is None:
                target = child.find(fallback, namespaces=NS)
            parts.append(extract_text(target, glyph_map, choice_mode) if target is not None else '')
        elif tag in SKIP_CONTENT_TAGS or tag in NO_TEXT_TAGS:
            pass
        elif tag == 'g':
            parts.append(glyph_map.get((child.get('ref') or '').lstrip('#'), child.text or ''))
        elif tag == 'gap':
            parts.append(GAP_MARKER)
        else:  # 装飾頭文字(hei:initial)などは文字をそのまま本文に入れる
            parts.append(extract_text(child, glyph_map, choice_mode))
        if not (tag == 'milestone' and child.get('ana') == 'hc:Heading'):  # 章題の文字列(tail)は読み飛ばす
            parts.append(child.tail or '')
    return ''.join(parts)


def line_chapter_pairs(zone, current_chapter):
    """段の中の各物理行に、その時点の章番号(milestone ana="hc:Chapter" の n)を付ける。章番号は段をまたいで引き継ぐ。"""
    pairs = []
    for el in zone.iter():
        tag = etree.QName(el).localname
        if tag == 'milestone' and el.get('ana') == 'hc:Chapter':
            current_chapter = el.get('n')
        elif tag == 'line':
            pairs.append((el, current_chapter))
    return pairs, current_chapter


def global_verses(choice_mode):
    """写本全体を段をまたいでつなぎ、点で切った詩行のリスト(dict: page, zone, chapter, text)を返す。
    行末のハイフンは語の分割として解消する。装飾頭文字の位置に MARK を入れる。"""
    root = etree.parse(str(config.TEI)).getroot()
    for ini in root.xpath('//hei:initial[@ana="hc:Lombard"]', namespaces={'hei': root.nsmap.get('hei')}):
        ini.text = MARK + (ini.text or '')
    glyph_map = build_glyph_map(root)
    verses, buffer, start, chapter = [], '', None, None
    for zone in root.xpath('//tei:sourceDoc//tei:zone', namespaces=NS):
        page = zone.getparent().get('n')
        pairs, chapter = line_chapter_pairs(zone, chapter)
        for line, ch in pairs:
            text = extract_text(line, glyph_map, choice_mode).strip()
            if not text:
                continue
            if buffer.endswith('-'):
                buffer = buffer[:-1] + text
            elif buffer:
                buffer = buffer + ' ' + text
            else:
                buffer = text
            if start is None:
                start = (page, zone.get(XML_ID), ch)
            parts = buffer.split('.')
            for part in parts[:-1]:
                v = re.sub(r'\s+', ' ', part).strip()
                if v:
                    verses.append({'page': start[0], 'zone': start[1], 'chapter': start[2], 'text': v})
                start = (page, zone.get(XML_ID), ch)
            buffer = parts[-1].lstrip()
            if not buffer:
                start = None
    if buffer.strip():
        verses.append({'page': start[0], 'zone': start[1], 'chapter': start[2], 'text': buffer.strip()})
    return verses


def flat_words(verses_abbr, verses_expan):
    """global_verses() の abbr 版と expan 版を語の列にする。
    戻り値: (abbr の語, expan の語, 各語の (page, zone, chapter), 各語の頭に装飾頭文字があるか, 各語が詩行の最後の語か)。
    abbr と expan で語数が違う詩行は abbr の語を使う(語の区切りは同じはずなので、念のため)。"""
    wa_all, wm_all, where, lomb, last = [], [], [], [], []
    for va, vm in zip(verses_abbr, verses_expan):
        lomb += [w.startswith(MARK) for w in va['text'].split()]
        wa = va['text'].replace(MARK, '').split()
        wm = vm['text'].replace(MARK, '').split()
        if len(wa) != len(wm):
            wm = wa
        wa_all += wa
        wm_all += wm
        where += [(va['page'], va['zone'], va['chapter'])] * len(wa)
        last += [False] * (len(wa) - 1) + [True] if wa else []
    return wa_all, wm_all, where, lomb, last
