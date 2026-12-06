"""脚韻の組を作る。

1. 詩行の切れ目と番号は ReM(= Schröder 版の詩行番号)に従う。
2. 段落は装飾頭文字(TEI の hc:Lombard)で区切る。段落の頭から2行ずつ組む。
   手で直した組み方(データ/stav_ms276_couplet_overrides.csv: orphan = 相手の無い行、triplet_prev / triplet_next = 隣と3行組)に従う。
   それでも詩行数が奇数の段落は、最後の3行を仮に3行組にし(triplet_end)、段落ごと「奇数の段落」として集計から除く。
3. 脚韻語は詩行の ReM の最後の語。写本の綴り(TEI の expan)は、写本全体の abbr の語の列と ReM の tok_dipl を
   アラインメントして当てる。当たらないとき(ハイフン無しの行またぎなど)は、前後の対応する語のあいだの TEI の語をつなぐ(joined)。
韻の近さ(closeness)は組を作る条件に使わない。組の質を確かめるためだけに使う。
"""
import bisect
import re
import unicodedata
from difflib import SequenceMatcher

import pandas as pd

import config
from kchr import rem, tei

# ---------- 韻の近さ(確かめるためだけ) ----------
_V = re.compile(r'[aeiouyæœ]+')
_WEAK = {'', 'n', 'r', 's', 't', 'm', 'nt', 'st'}


def _normalize(word):
    if not isinstance(word, str):
        return ''
    w = unicodedata.normalize('NFKD', word.lower().replace('ſ', 's'))
    w = ''.join(c for c in w if not unicodedata.combining(c))
    w = w.replace('v', 'u').replace('j', 'i').replace('ẅ', 'w')
    return re.sub(r'[^a-zæœ]', '', w)


def rhyme_part(word):
    """(韻の部分, 母音, 語末の子音)。韻の部分は最後の母音のまとまりの最後の文字から語末まで。
    最後の音節が弱い語尾(e / en / er / es / et / em / ent / est)なら、その前の母音から(sende → ende)。"""
    w = _normalize(word)
    vs = list(_V.finditer(w))
    if not vs:
        return w, '', w
    last = vs[-1]
    coda = w[last.end():]
    if last.group() == 'e' and coda in _WEAK and len(vs) >= 2:
        prev = vs[-2]
        return w[prev.end() - 1:], prev.group()[-1], w[prev.end():]
    return w[last.end() - 1:], last.group()[-1], coda


def closeness(a, b):
    """写本の綴りでの語末の近さ: 2 = 韻の部分が同じ、1 = 母音か語末の子音だけ同じ、0 = どちらも違う。"""
    pa, va, ca = rhyme_part(a)
    pb, vb, cb = rhyme_part(b)
    if not pa or not pb:
        return None
    if pa == pb:
        return 2
    return 1 if (va == vb or ca == cb) else 0


# ---------- 写本の綴りを当てる ----------
def align_spelling(rverses):
    """ReM の各詩行の最後の語に、写本の語形(expan)と場所(page, zone, chapter)を当てる。
    あわせて各詩行に 'lombard'(頭に装飾頭文字があるか)を付ける。"""
    wa, wm, where, lomb, _ = tei.flat_words(tei.global_verses('abbr'), tei.global_verses('expan'))
    flat_r, last_idx, first_idx = [], [], []
    for v in rverses:
        first_idx.append(len(flat_r))
        flat_r += v['dipl']
        last_idx.append(len(flat_r) - 1)
    sm = SequenceMatcher(None, [rem.normalize_for_alignment(w) for w in flat_r],
                         [rem.normalize_for_alignment(w) for w in wa], autojunk=False)
    r2t = {}
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            r2t[blk.a + k] = blk.b + k
    matched = sorted(r2t)
    # 詩行の頭の装飾頭文字: 前の詩行で最後に対応した TEI の語の次から、この詩行で最初に対応する語までを見る
    prev_end = -1
    for v, f, l in zip(rverses, first_idx, last_idx):
        hits = [r2t[k] for k in range(f, l + 1) if k in r2t]
        if not hits:
            v['lombard'] = False
            continue
        v['lombard'] = any(lomb[t] for t in range(prev_end + 1, hits[0] + 1))
        prev_end = hits[-1]
    out = []
    for j in last_idx:
        if j in r2t:
            t = r2t[j]
            out.append({'rhyme': wm[t].strip('.,:;'), 'where': where[t], 'spelling_source': 'aligned', 't': t})
            continue
        k = bisect.bisect_left(matched, j)
        prev_r = matched[k - 1] if k > 0 else None
        next_r = matched[k] if k < len(matched) else None
        if prev_r is not None and next_r is not None and prev_r == j - 1 and next_r == j + 1 \
                and 2 <= r2t[next_r] - r2t[prev_r] <= 4:
            span = range(r2t[prev_r] + 1, r2t[next_r])
            out.append({'rhyme': ''.join(wm[t] for t in span).strip('.,:;'), 'where': where[span[0]],
                        'spelling_source': 'joined', 't': span[-1]})
        else:
            near = r2t[prev_r] if prev_r is not None else None
            out.append({'rhyme': None, 'where': where[near] if near is not None else (None, None, None),
                        'spelling_source': 'unmatched', 't': None})
    return out


# ---------- 組み方 ----------
def load_overrides():
    """手で直した組み方 {Schröder 番号: kind}。"""
    if not config.OVERRIDES.exists():
        return {}
    df = pd.read_csv(config.OVERRIDES, dtype=str, encoding='utf-8-sig')
    return dict(zip(df['schroeder'].str.strip(), df['kind'].str.strip()))


def groups(rverses):
    """(段落番号, 組の型, 詩行の添字のリスト) のリスト。組の型: couplet / single / triplet_manual / triplet_end。"""
    ov = load_overrides()
    sections, cur = [], []
    for i, v in enumerate(rverses):
        if v['lombard'] and cur:
            sections.append(cur)
            cur = []
        cur.append(i)
    sections.append(cur)
    out = []
    for s, sec in enumerate(sections):
        extra = {i: ov[rverses[i]['name']] for i in sec if rverses[i]['name'] in ov}
        body = [i for i in sec if i not in extra]
        if len(body) == 1:
            out.append((s, 'single', body))
            body = []
        odd = len(body) % 2 == 1
        main = body[:-3] if odd else body
        grp = [main[k:k + 2] for k in range(0, len(main), 2)]
        kinds = ['couplet'] * len(grp)
        for i, kind in extra.items():
            if kind == 'orphan':
                out.append((s, 'single', [i]))
                continue
            pos = sec.index(i)
            nb = sec[pos - 1] if kind == 'triplet_prev' else sec[pos + 1]
            for g_i, g in enumerate(grp):
                if nb in g:
                    g.append(i)
                    g.sort()
                    kinds[g_i] = 'triplet_manual'
        out += [(s, k, g) for k, g in zip(kinds, grp)]
        if odd:
            out.append((s, 'triplet_end', body[-3:]))
    out.sort(key=lambda x: (x[0], min(x[2])))
    return out


def build_pairs():
    """脚韻の組の表(1行 = 1組。3行組は (a,b), (a,c), (b,c) の3組に展開)を返す。"""
    rv = rem.verses()
    sp = align_spelling(rv)
    grp = groups(rv)
    rows = []
    for sec, gtype, g in grp:
        for k, a in enumerate(g):
            for b in g[k + 1:]:
                va, vb, sa, sb = rv[a], rv[b], sp[a], sp[b]
                page, zone, chapter = sa['where']
                row = {'page': page, 'zone': zone, 'chapter': chapter, 'pair_seq': len(rows) + 1, 'section': sec,
                       'schroeder1': va['name'], 'schroeder2': vb['name'], 'group_type': gtype,
                       'verse1': ' '.join(va['dipl']), 'verse2': ' '.join(vb['dipl']),
                       'rhyme1': sa['rhyme'], 'rhyme2': sb['rhyme'],
                       'spelling_source1': sa['spelling_source'], 'spelling_source2': sb['spelling_source'],
                       'tei_word_index1': sa['t'], 'tei_word_index2': sb['t']}
                for f in rem.ANNO_FIELDS:
                    row[f'rhyme1_rem_{f}'] = va['last'][f]
                    row[f'rhyme2_rem_{f}'] = vb['last'][f]
                row['rhyme_closeness'] = closeness(sa['rhyme'], sb['rhyme']) if sa['rhyme'] and sb['rhyme'] else None
                rows.append(row)
    df = pd.DataFrame(rows)
    # 詩行数が奇数のまま残った段落: 余った行の位置が写本から決められないので、集計から段落ごと除く(2026-11-23 決定)
    odd = set(df.loc[df['group_type'] == 'triplet_end', 'section'])
    df['odd_section'] = df['section'].isin(odd)
    return df, rv, grp


def reliable_sections(pairs):
    """確実な段落: 段落の頭に装飾頭文字があり(先頭の段落0は除く)、普通の対句だけで詩行数が偶数、
    手で直した組を含まず、脚韻語に写本の綴りが対応しない詩行(unmatched)を含まない段落。韻は条件に使わない。"""
    ov = set(load_overrides())
    rows = []
    for sec, g in pairs.groupby('section'):
        vs = pd.unique(pd.concat([g['schroeder1'], g['schroeder2']]))
        reasons = []
        if sec == 0:
            reasons.append('先頭の段落')
        if (g['group_type'] != 'couplet').any() or len(vs) % 2 == 1:
            reasons.append('奇数・3行組')
        if any(v in ov for v in vs):
            reasons.append('手で直した組')
        if ((g['spelling_source1'] == 'unmatched') | (g['spelling_source2'] == 'unmatched')).any():
            reasons.append('綴りの対応なし')
        rows.append({'section': sec, 'first_verse': vs[0], 'n_verses': len(vs), 'n_pairs': len(g),
                     'reliable': not reasons, 'reasons': ' / '.join(reasons)})
    return pd.DataFrame(rows)
