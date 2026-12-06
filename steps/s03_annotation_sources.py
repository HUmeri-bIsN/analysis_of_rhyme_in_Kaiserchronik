"""手順3: annotation に、辞書の照合で集めた根拠の列を足し、確認の印(to_check)と根拠の段階(evidence)を付ける(3.4.2)。

足す列(どれもプログラムが作る。ハルの列 e_origin・sub_label・source・page・note は変えない):
  a. Köbler の照合(経路1)        → 別表 stav_ms276_e_origin_koebler[_umlaut].csv
  b. mwb_id・mwb_link            … ReM の lemma_idmwb と MWB のレンマリストへのリンク
  c. mwb_headword・mwb_dicts・lexer_etym・bmz_etym … MWB のレジスターと Lexer・BMZ の本文の語源の記述
  d. bmz_base・bmz_root          … BMZ の前綴りの無い語・語根の大見出しの語源(c に語源が無い行)
  e. koebler_r1・koebler_r2・koebler_flags … Köbler の引き直し(経路1 = mhd. 形、経路2 = BMZ・Lexer の ahd. 形)と取り違えの印
  f. koebler_ref・koebler_ref_germ・koebler_ref_check … Köbler の「s.」参照をたどった語源形(出発点は g と e の候補。g の後に実行)
  g. source_auto                 … プログラムが提案する Köbler の項目(a の1位)
  evidence はハルの e_origin(確かめる対象のラベル)とプログラムの列だけで決まる。source・page・note・sub_label は効かない。
  h. to_check・evidence          … 根拠の列を全部見て付け直す。evidence: A = Köbler の語源形がラベルと整合 / B = 要確認 /
                                   C = BMZ・Lexer の同源語だけ / D = 根拠なし / 対象外。人が source に書いた根拠では上げない。
辞書の項目は データ/_mwb_cache/ のキャッシュから読む(ネットに出ない)。キャッシュに無い項目を取るときは --online。
使い方: python steps/s03_annotation_sources.py [--online]
"""
import argparse
import csv
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from kchr import koebler as kb  # noqa: E402
from kchr import mwb, rem  # noqa: E402

ANN = config.ANNOTATION
OUT = config.OUT_E


def read_ann(**kw):
    return pd.read_csv(ANN, **kw)


def write_ann(df):
    df.to_csv(ANN, index=False, encoding='utf-8-sig')


# ---------- a. Köbler の照合(経路1) ----------
def koebler_check(idx, target):
    ann = read_ann()
    t = ann[ann['e_origin'] == target].copy()
    t['piece'] = t['lemma'].map(kb.stressed_piece)
    pieces = (t.groupby('piece').agg(lemmas=('lemma', lambda s: ' / '.join(sorted(set(s)))), n_tokens=('n_tokens', 'sum'))
              .reset_index().sort_values('n_tokens', ascending=False))
    rows = []
    for p in pieces.itertuples():
        cands = []
        for key in kb.variants(p.piece):
            for e in idx.get(key, []):
                form = next(m for m in e['mhd'] if kb.plain(m) == key)
                cands.append((kb.score(e, form, target), form, e))
        seen, uniq = set(), []
        for c in sorted(cands, key=lambda c: -c[0]):
            if id(c[2]) not in seen:
                seen.add(id(c[2]))
                uniq.append(c)
        if not uniq:
            rows.append({'piece': p.piece, 'lemmas': p.lemmas, 'n_tokens': p.n_tokens, 'judgement': '項目なし'})
        for rank, (sc, form, e) in enumerate(uniq[:5]):
            gv = kb.first_vowel(e['germ'][0]) if e['germ'] else None
            rows.append({'piece': p.piece, 'lemmas': p.lemmas, 'n_tokens': p.n_tokens, 'is_best': rank == 0, 'score': sc,
                         'koebler_headword': e['headword'], 'mhd_form': form, 'germ': ' / '.join(e['germ'][:3]),
                         'germ_vowel': gv, 'judgement': kb.judge(gv, target),
                         'source': f"Köbler 2014, s.v. {e['headword']}", 'etym': e['etym'][:300]})
    name = 'stav_ms276_e_origin_koebler' + ('' if target == 'ë' else '_umlaut') + '.csv'
    pd.DataFrame(rows).to_csv(OUT / name, index=False, encoding='utf-8-sig')


# ---------- b. MWB の ID ----------
def add_mwb_ids():
    ids = rem.mwb_ids()
    with open(ANN, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    fields = [c for c in rows[0].keys() if c not in ('mwb_id', 'mwb_link')] + ['mwb_id', 'mwb_link']
    for d in rows:
        found = ids.get((d['lemma'], d['norm']), [])
        d['mwb_id'] = ';'.join(found)
        d['mwb_link'] = ' ; '.join(f'https://www.mhdwb-online.de/lemmaliste/{m}#{m}' for m in found)
    with open(ANN, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


# ---------- c. MWB のレジスターと Lexer・BMZ の語源の記述 ----------
MWB_COLS = ['mwb_headword', 'mwb_dicts', 'lexer_etym', 'bmz_etym']


def add_mwb_register():
    with open(ANN, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    fields = [c for c in rows[0].keys() if c not in MWB_COLS] + MWB_COLS
    details = {}
    for mid in dict.fromkeys(m for d in rows for m in d['mwb_id'].split(';') if m):
        try:
            details[mid] = mwb.lookup(mid)
        except KeyError:
            details[mid] = None
    for d in rows:
        recs = [details[m] for m in d['mwb_id'].split(';') if m in details and details[m]]
        d['mwb_headword'] = ' ; '.join(r['headword'] for r in recs)
        d['mwb_dicts'] = ' ; '.join(r['dicts'] for r in recs)
        d['lexer_etym'] = ' ; '.join(r['lexer_etym'] for r in recs if r['lexer_etym'])
        d['bmz_etym'] = ' ; '.join(r['bmz_etym'] for r in recs if r['bmz_etym'])
    with open(ANN, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    cols = ['mwb_id', 'headword', 'dicts', 'lexer_etym', 'bmz_etym', 'lexer_text', 'bmz_text', 'links']
    pd.DataFrame([r for r in details.values() if r], columns=cols).to_csv(
        OUT / 'stav_ms276_e_origin_mwb_register.csv', index=False, encoding='utf-8-sig')


# ---------- d. BMZ の親の項目 ----------
def add_bmz_parent():
    ann = read_ann(dtype=str, keep_default_na=False)
    rows = []
    for i, r in ann.iterrows():
        if r['bmz_etym'] or not r['mwb_id']:
            continue
        try:
            reg = mwb.register_entry(r['mwb_id'].split(';')[0]) or {}
        except KeyError:
            reg = {}
        lid = mwb.bmz_id(' '.join(u for n, u in reg.get('links', []) if n == 'BMZ'))
        if not lid:
            continue
        base, root = mwb.parent_entries(lid, r['lemma'])
        rows.append({'row': i + 2, 'lemma': r['lemma'], 'norm': r['norm'], 'e_origin': r['e_origin'], 'bmz_id': lid,
                     'own_headword': mwb.bmz_headword(mwb.wbn_text('BMZ', lid)),
                     'bmz_base': mwb.fmt_parent(base), 'bmz_root': mwb.fmt_parent(root)})
    d = pd.DataFrame(rows)
    d.to_csv(OUT / 'stav_ms276_e_origin_bmz_parent.csv', index=False, encoding='utf-8-sig')
    new = ['bmz_base', 'bmz_root']
    out = ann.drop(columns=[c for c in new if c in ann]).merge(d[['lemma', 'norm'] + new], on=['lemma', 'norm'],
                                                                how='left').fillna('')
    write_ann(out)


# ---------- e. Köbler の引き直し(経路1・経路2) ----------
def rem_pos_infl():
    """(lemma, norm) → (pos, inflClass)。いちばん多い組み合わせ。pos の 'NA'(普通名詞)が欠損にならないよう文字列で読む。"""
    p = pd.read_csv(config.PAIRS, dtype=str, keep_default_na=False)
    d = pd.concat([p[[f'rhyme{s}_rem_lemma', f'rhyme{s}_rem_norm', f'rhyme{s}_rem_pos', f'rhyme{s}_rem_inflClass']]
                   .set_axis(['lemma', 'norm', 'pos', 'inflClass'], axis=1) for s in ('1', '2')])
    top = d.groupby(['lemma', 'norm', 'pos', 'inflClass']).size().reset_index(name='n')
    top = top.sort_values('n', ascending=False).drop_duplicates(['lemma', 'norm'])
    return {(r.lemma, r.norm): (r.pos, r.inflClass) for r in top.itertuples()}


def parent_ahd_forms():
    """(lemma, norm) → 前綴りの無い語(bmz_base)の BMZ の本文の ahd. 形。"""
    d = pd.read_csv(OUT / 'stav_ms276_e_origin_bmz_parent.csv', dtype=str, keep_default_na=False)
    out = {}
    for r in d.itertuples():
        m = re.search(r'\(([A-Z]\d+)\)', r.bmz_base)
        if m:
            t = mwb.cached_or_none(f'BMZ_{m.group(1)}')
            if isinstance(t, str):
                out[(r.lemma, r.norm)] = mwb.lang_forms(t, 'ahd')
    return out


def germ0(e):
    return e['germ'][0] if e['germ'] else ''


def koebler_recheck(entries):
    by_mhd, by_head = kb.index_by_mhd(entries), kb.index_by_head(entries)
    info, parents = rem_pos_infl(), parent_ahd_forms()
    ann = read_ann(dtype={'mwb_id': str})
    out = []
    for i, r in enumerate(ann.itertuples()):
        pos, ic = info.get((r.lemma, r.norm), ('', ''))
        rc = kb.rem_class(pos, ic)
        target = r.e_origin if r.e_origin in ('ë', 'è') else r.e_origin_auto
        # 経路1。最後の片で何も当たらないときだけ、レンマ全体(ハイフンを外した形)でも引く
        c1 = {}
        whole = r.lemma.split('/')[0].replace('~', '-')
        keys = kb.variants(kb.stressed_piece(r.lemma))
        if '-' in whole and not any(by_mhd.get(k) for k in keys):
            keys = kb.variants(whole.replace('-', ''))
        for key in keys:
            for e0 in by_mhd.get(key, []):
                form = next(m for m in e0['mhd'] if kb.plain(m) == key)
                e = kb.resolve_vw(e0, by_head)
                c = {'entry': e, 'compat': kb.compat(rc, e['class']), 'score': kb.score(e, form, target)}
                if id(e) not in c1 or c1[id(e)]['score'] < c['score']:
                    c1[id(e)] = c
        c1 = sorted(c1.values(), key=lambda c: (-c['compat'], -c['score']))
        # 経路2。BMZ の前綴りの無い語の項目の ahd. 形も足す
        forms = mwb.ahd_forms(r.mwb_id)
        extra = parents.get((r.lemma, r.norm), [])
        if extra:
            forms = list(dict.fromkeys((forms or []) + extra))
        c2 = {}
        for f in forms or []:
            ks = kb.verb_keys(f, ic) if rc[0] == 'verb' else [(kb.plain(f), True)]
            ks += [(v, False) for k, _ in list(ks) if k not in by_head for v in kb.prefix_variants(k, r.lemma)]
            for key, pref in ks:
                for e0 in by_head.get(key, []):
                    e = kb.resolve_vw(e0, by_head)
                    c = {'entry': e, 'compat': kb.compat(rc, e['class']), 'score': (2 if e['germ'] else 0) + (1 if pref else 0)}
                    if id(e) not in c2 or c2[id(e)]['score'] < c['score']:
                        c2[id(e)] = c
        c2 = sorted(c2.values(), key=lambda c: (-c['compat'], -c['score']))

        src = r.source.replace('Köbler 2014, s.v. ', '').strip() if isinstance(r.source, str) and 'Köbler' in r.source else ''
        b1 = c1[0]['entry'] if c1 else None
        b2 = c2[0]['entry'] if c2 else None
        flags = []
        if src and b1 and b1['headword'] != src:
            flags.append('source と違う')
        if b1 and b2 and b1 is not b2:
            flags.append('経路が食い違う')
        if (c1 and c1[0]['compat'] == 0) or (c2 and c2[0]['compat'] == 0):
            flags.append('品詞が合わない')
        for cs in (c1, c2):
            if cs and any(c['compat'] == cs[0]['compat'] and germ0(c['entry']) and germ0(cs[0]['entry'])
                          and germ0(c['entry']) != germ0(cs[0]['entry']) for c in cs[1:]):
                flags.append('同じ品詞で語源が違う候補あり')
                break
        desc = lambda cs: ' / '.join(f"{c['entry']['headword']}[{c['compat']}]" for c in cs[:6])  # noqa: E731
        out.append({'row': i + 2, 'lemma': r.lemma, 'norm': r.norm, 'e_origin': r.e_origin, 'n_tokens': r.n_tokens,
                    'rem_pos': pos, 'rem_inflClass': ic, 'source_now': src,
                    'r1_best': b1['headword'] if b1 else '', 'r1_gram': b1['gram'] if b1 else '',
                    'r1_germ': ' / '.join(b1['germ'][:2]) if b1 else '', 'r1_candidates': desc(c1),
                    'r2_ahd_forms': '(MWB 未照合)' if forms is None else ' / '.join(forms),
                    'r2_best': b2['headword'] if b2 else '', 'r2_gram': b2['gram'] if b2 else '',
                    'r2_germ': ' / '.join(b2['germ'][:2]) if b2 else '', 'r2_candidates': desc(c2),
                    'flags': ' ; '.join(flags)})
    rc_df = pd.DataFrame(out)
    rc_df.to_csv(OUT / 'stav_ms276_e_origin_koebler_recheck.csv', index=False, encoding='utf-8-sig')

    fmt = lambda b, g: f'{b} ({g})' if b and g else b  # noqa: E731
    rc_df = rc_df.fillna('')
    rc_df['koebler_r1'] = [fmt(b, g) for b, g in zip(rc_df['r1_best'], rc_df['r1_germ'])]
    rc_df['koebler_r2'] = [fmt(b, g) for b, g in zip(rc_df['r2_best'], rc_df['r2_germ'])]
    rc_df['koebler_flags'] = rc_df['flags']
    new = ['koebler_r1', 'koebler_r2', 'koebler_flags']
    ann = read_ann(dtype=str, keep_default_na=False)
    rc_df = rc_df.drop_duplicates(['lemma', 'norm'])[['lemma', 'norm'] + new]
    write_ann(ann.drop(columns=[c for c in new if c in ann]).merge(rc_df, on=['lemma', 'norm'], how='left').fillna(''))


# ---------- f. Köbler の「s.」参照をたどる ----------
PREFIXES = {'gi', 'ga', 'ir', 'ar', 'far', 'fir', 'for', 'bi', 'int', 'ant', 'zi', 'za', 'ur', 'ab', 'aba', 'ana',
            'furi', 'fora', 'widar', 'ubar', 'umbi', 'untar', 'ūz', 'ūf', 'ūfar', 'in', 'missi', 'un', 'eban', 'after', 'fram'}
FOREIGN = re.compile(r'^(lat|mlat|gr|lat\.-gr|afrz|frz|roman|rom|hebr|got)\b', re.I)
MAX_DEPTH = 3


def skeleton(s):
    """子音の並び(sch/sk、zz/z、ph/pf、hh/ch/h、k/c をそろえる)。"""
    s = kb.plain(re.sub(r'\(.*?\)|\*|\d', '', s)).lower()
    for a, b in (('sch', 'sk'), ('sc', 'sk'), ('ph', 'pf'), ('hh', 'h'), ('ch', 'h'), ('ck', 'k'), ('c', 'k'),
                 ('zz', 'z'), ('tz', 'z'), ('ʒ', 'z'), ('v', 'f'), ('w', 'w')):
        s = s.replace(a, b)
    s = re.sub(r'(.)\1', r'\1', s)
    return re.sub(r'[aeiouyäöüâêîôûāēīōūëèæœ\W]', '', s)


def similarity(a, b):
    n = 0
    for x, y in zip(skeleton(a), skeleton(b)):
        if x != y:
            break
        n += 1
    return n


def follow(entry, target, by_head, depth=0, chain=None):
    """E.: の「s. A, B」の部品のうち、レンマの最後の片にいちばん似たもの(接頭辞は選ばない)をたどる(3段まで)。"""
    chain = (chain or []) + [entry['headword']]
    if entry['germ']:
        return chain, entry['germ'][0], ''
    m = re.match(r's\.\s*(.*)', entry['etym'])
    if not m:
        return chain, '', 'E.: に参照も語源形も無い' if not entry['etym'] else 'E.: が参照ではない: ' + entry['etym'][:40]
    parts = [p.strip() for p in m.group(1).split(';')[0].split(',') if p.strip()]
    if FOREIGN.match(parts[0]):
        return chain, '', '借用(' + parts[0].split()[0] + ')'
    if depth >= MAX_DEPTH:
        return chain, '', f'{MAX_DEPTH}段たどっても語源形なし'
    cands = [p for p in parts if kb.plain(re.sub(r'\s*\(\d+\)|\*', '', p)) not in PREFIXES] or parts
    cands.sort(key=lambda p: -similarity(p, target))
    for p in cands:
        hits = by_head.get(kb.plain(re.sub(r'\s*\(\d+\)|\*', '', p)), [])
        num = re.search(r'\((\d+)\)', p)
        if num:  # 番号付きの参照は同じ番号の見出しを優先する
            hits = sorted(hits, key=lambda e: f'({num.group(1)})' not in e['headword'])
        for h in hits:
            if h['headword'] not in chain:
                return follow(h, target, by_head, depth + 1, chain)
    return chain, '', '参照先の見出しが見つからない: ' + ', '.join(parts)


def koebler_refs(entries):
    by_head = kb.index_by_head(entries)
    by_headword = {}
    for e in entries:
        by_headword.setdefault(e['headword'], []).append(e)
    ann = read_ann(dtype=str, keep_default_na=False)
    rows = []
    for i, r in ann.iterrows():
        # 出発点はプログラムの提案(source_auto)と引き直しの候補だけ。ハルの source は見ない(2026-11-26 ハル決定)
        m = re.match(r'Köbler 2014, s\.v\. (.+)', r['source_auto'].strip())
        names = [m.group(1).strip()] if m else []
        for col in ('koebler_r1', 'koebler_r2'):
            if r.get(col):
                names.append(re.sub(r'\s*\(\*[^)]*\)\s*$', '', r[col].split(' ; ')[0]).strip())
        e = None
        for n in names:
            if n in by_headword:
                e = by_headword[n][0]
                break
            hits = by_head.get(kb.plain(re.sub(r'\s*\(\d+\)|\*', '', n)), [])
            if hits:
                e = hits[0]
                break
        if e is None or e['germ']:
            continue
        chain, germ, note = follow(e, r['lemma'].split('/')[0].split('-')[-1], by_head)
        label = r['e_origin'] or r['e_origin_auto']
        v = kb.first_vowel(germ) if germ else None
        check = '' if not v else '整合' if (label == 'ë' and v in ('e', 'i')) or (label == 'è' and v == 'a') else '要確認'
        rows.append({'row': i + 2, 'lemma': r['lemma'], 'norm': r['norm'], 'n_tokens': r['n_tokens'], 'e_origin': label,
                     'source_auto': r['source_auto'], 'start_etym': e['etym'][:80], 'chain': ' → '.join(chain), 'germ': germ,
                     'check': check, 'note': note})
    refs = pd.DataFrame(rows)
    refs.to_csv(OUT / 'stav_ms276_e_origin_koebler_refs.csv', index=False, encoding='utf-8-sig')
    refs = refs.fillna('')
    refs['koebler_ref'] = refs['chain']
    refs['koebler_ref_germ'] = [g if g else n for g, n in zip(refs['germ'], refs['note'])]
    refs['koebler_ref_check'] = refs['check']
    new = ['koebler_ref', 'koebler_ref_germ', 'koebler_ref_check']
    write_ann(ann.drop(columns=[c for c in new if c in ann]).merge(refs[['lemma', 'norm'] + new], on=['lemma', 'norm'],
                                                                    how='left').fillna(''))


# ---------- g. source_auto ----------
def add_source_auto():
    def best(name):
        k = pd.read_csv(OUT / name, dtype=str, keep_default_na=False)
        k = k[(k['is_best'] == 'True') & (k['judgement'] != '項目なし')]
        return k.drop_duplicates('piece').set_index('piece')['source'].to_dict()
    tables = {'ë': best('stav_ms276_e_origin_koebler.csv'), 'è': best('stav_ms276_e_origin_koebler_umlaut.csv')}
    ann = read_ann(dtype=str, keep_default_na=False)
    out = []
    for r in ann.itertuples():
        label = r.e_origin if r.e_origin in ('ë', 'è') else r.e_origin_auto
        if label not in tables:
            out.append('')
            continue
        piece = kb.stressed_piece(r.lemma)
        other = 'è' if label == 'ë' else 'ë'
        out.append(tables[label].get(piece) or tables[other].get(piece) or '')
    ann['source_auto'] = out
    write_ann(ann)


# ---------- h. to_check と evidence ----------
_PREFIX_MAP = {'ge': ('ga',), 'er': ('uz', 'us'), 'ver': ('far', 'fra'), 'be': ('bi',), 'zer': ('te', 'ti'),
               'ent': ('and', 'anda', 'ant'), 'un': ('un',), 'ane': ('ana',), 'ur': ('uz', 'ur')}
GERM_RE = re.compile(r'\*[^\s,;()]+')


def compat_germ(germ, label, lemma=''):
    """語源形の最初の母音とラベルの整合(ë ↔ *e・*i、è ↔ *a): True / False / None。前綴り付きの語は語源形の前綴りを外す。"""
    if not germ:
        return None
    first = kb.plain(lemma.split('/')[0].split('-')[0]) if '-' in lemma.split('/')[0] else ''
    for p in _PREFIX_MAP.get(first, ()):
        if germ.startswith('*' + p) and len(germ) > len(p) + 3:
            germ = '*' + germ[len(p) + 1:]
            break
    v = kb.first_vowel(germ)
    if v is None:
        return None
    return v in ('e', 'i') if label == 'ë' else v == 'a'


def germ_of(cell):
    """koebler_r1・r2 の「見出し (*語源形)」から語源形(最後の ( ) の中を優先)。"""
    cell = cell or ''
    inner = re.findall(r'\(([^()]*\*[^()]*)\)', cell)
    m = GERM_RE.search(inner[-1] if inner else cell)
    return m.group(0) if m else ''


def mwb_e(headword):
    w = (headword or '').split(' ')[0]
    if not w:
        return None
    m = re.search(r'[aeiouäöüâêîôûëæœ]', w.split('-')[-1])
    return {'ë': 'ë', 'e': 'e'}.get(m.group(0)) if m else None


def retag(entries):
    heads = kb.index_by_head(entries)
    by_head = {}
    for e in entries:
        by_head.setdefault(kb.plain(e['headword'].replace('*', '')).strip(), e)
    ann = read_ann(dtype=str, keep_default_na=False)
    checks, levels = [], []
    for _, r in ann.iterrows():
        label = r['e_origin']
        reasons = []
        if label not in ('ë', 'è'):
            if label == '対象外':
                levels.append('対象外')
                reasons.append('対象外: 理由を note で確かめる' if not r['note'] else '')
            else:
                levels.append('')
                reasons.append('ラベルが空')
            checks.append(' / '.join(x for x in reasons if x))
            continue
        user_src, src = r['source'], r['source_auto']
        m = re.search(r'Köbler 2014, s\.v\. (.+?)(?:\s*→.*)?$', src)
        src_head = m.group(1).strip() if m else ''
        src_entry = by_head.get(kb.plain(src_head.replace('*', '')).strip()) if src_head else None
        if src_entry is not None:
            src_entry = kb.resolve_vw(src_entry, heads)
        src_germ = src_entry['germ'][0] if src_entry and src_entry['germ'] else ''
        ref_germ = r['koebler_ref_germ'] if r['koebler_ref_germ'].startswith('*') else ''
        main_germ = src_germ or ref_germ
        r1, r2 = germ_of(r['koebler_r1']), germ_of(r['koebler_r2'])
        other_etym = any(r[c] and '語源の記述なし' not in r[c] for c in ('bmz_etym', 'lexer_etym', 'bmz_base', 'bmz_root'))

        if not user_src:
            if src or r1 or r2 or ref_germ:
                reasons.append('source が空。Köbler の候補あり(source_auto・koebler_r1・r2・ref を見て source に)')
            elif other_etym:
                reasons.append('source が空。Köbler の語源形は無く、BMZ・Lexer の記述だけ')
            else:
                reasons.append('source が空。根拠が見つからない')
        if src_head and src_entry is None:
            reasons.append(f'source_auto の見出し「{src_head}」が Köbler で引けない')
        elif src_head and not src_germ and not (user_src and user_src != src):
            reasons.append('source_auto の項目に語源形なし。s. 参照の先(koebler_ref)を source に' if ref_germ
                           else 'source_auto の項目に語源形なし')
        c = compat_germ(main_germ, label, r['lemma'])
        if c is False:
            reasons.append(f'語源形がラベルと合わない: {main_germ}')
        for name, g in (('r1', r1), ('r2', r2)):
            cg = compat_germ(g, label, r['lemma'])
            if g and main_germ and cg is not None and cg != c:
                reasons.append(f'koebler_{name} の語源形({g})はラベルと{"合う" if cg else "合わない"}'
                               f'(source の語源形 {main_germ} と判定が分かれる)')
        if r['koebler_flags'] and user_src:
            reasons.append(f'Köbler の引き直し: {r["koebler_flags"]}')
        me = mwb_e(r['mwb_headword'])
        if (me == 'ë' and label == 'è') or (me == 'e' and label == 'ë'):
            reasons.append(f'MWB の見出し({r["mwb_headword"].split(" ")[0]})の e が ラベルと違う')
        auto = r['e_origin_auto']
        if auto == 'review':
            reasons.append(f'自動ラベルは review(提案で {label})')
        elif auto in ('ë', 'è') and auto != label:
            reasons.append(f'ReM のレンマ({auto})と違うラベル')

        # ランクはプログラムの列だけで決める。引き直しの「品詞が合わない」は、ハルの source の有無にかかわらず A を止める
        blocked = any('合わない' in x or '判定が分かれる' in x for x in reasons if not x.startswith('Köbler の引き直し'))
        blocked |= '品詞が合わない' in r['koebler_flags']
        if c is True and not blocked:
            level = 'A'
        elif main_germ or r1 or r2:
            level = 'B'
        elif other_etym:
            level = 'C'
        else:
            level = 'D'  # プログラムが集めた根拠が無い(人が source に書いた根拠では上げない)
        levels.append(level)
        checks.append(' / '.join(reasons))
    ann['to_check'] = checks
    ann['evidence'] = levels
    write_ann(ann)
    return ann


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--online', action='store_true', help='キャッシュに無い辞書の項目をネットから取る')
    mwb.ONLINE = ap.parse_args().online
    entries = kb.load(config.KOEBLER_DIR)
    idx = kb.index_by_mhd(entries)
    print('a. Köbler の照合'); koebler_check(idx, 'ë'); koebler_check(idx, 'è')  # noqa: E702
    print('b. MWB の ID'); add_mwb_ids()  # noqa: E702
    print('c. MWB のレジスター'); add_mwb_register()  # noqa: E702
    print('d. BMZ の親の項目'); add_bmz_parent()  # noqa: E702
    print('e. Köbler の引き直し'); koebler_recheck(entries)  # noqa: E702
    print('g. source_auto'); add_source_auto()  # noqa: E702  f の出発点になるので先に作る
    print('f. Köbler の参照'); koebler_refs(entries)  # noqa: E702
    print('h. to_check・evidence')
    ann = retag(entries)
    # 列の順は手作業の表(ハルが Excel で使っている並び)に合わせる
    manual_cols = list(pd.read_csv(config.ANNOTATION_MANUAL, nrows=0).columns)
    ann = ann[[c for c in manual_cols if c in ann] + [c for c in ann if c not in manual_cols]]
    write_ann(ann)
    print(ann['evidence'].value_counts().to_dict(), ' to_check のある行', int((ann['to_check'] != '').sum()), '/', len(ann))


if __name__ == '__main__':
    main()
