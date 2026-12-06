"""脚韻語の強勢母音を決め、e の由来のラベル(ë / è / review)を付ける。

ReM のレンマの e の書き分け(Klein/Dipper 2016, S. 12–13):
  ë = 西ゲルマン語 *e(と下がった *i)の /ɛ/、è = ウムラウトの e(一次・二次を区別しない)、e = シュワー、É = 音価の不明な e。
語形の正規化形(norm)には ë / è が無いので、**語形の強勢母音は norm から、由来はレンマから**取る
(レンマと語形の母音はずれうる: gëben → gap、gast → geste)。

強勢母音の位置: レンマはハイフンで接頭辞・複合語・接尾辞の境を区切る(ge-lërnen、hûs-ge-nôz(e))。
脚韻は最後の(副)強勢音節から合わせるので、**最後のハイフン区切りの片の最初の母音**をレンマの強勢母音とする。
語形では、それより前の母音の数を数えて同じ番号の母音を見る(stress_position())。
番号だけではずれる語(過去分詞の ge-、レンマに無い接頭辞、ge-/be- の e と次の母音の続き書き)があるので、
直前の子音がレンマと同じかで確かめ、合わなければ前後を探す(stress_unit())。
"""
import re
import unicodedata

_VOWEL_CLUSTER = re.compile(r'[aeiouyäöüâêîôûæœëèéòìù]+')
E_TARGET = 'e'  # 語形の強勢母音がこれのとき、由来ラベルの対象にする


def _vowel_clusters(word):
    return _VOWEL_CLUSTER.findall(word.lower())


def plain(s):
    s = unicodedata.normalize('NFKD', s.lower())
    return ''.join(c for c in s if not unicodedata.combining(c))


def lemma_stress_info(lemma):
    """レンマから (強勢母音より前の母音の数, 強勢母音)。分離動詞・代名副詞(tuon/ûf>+)は '/' の前、'~' は複数語の単位。"""
    if not isinstance(lemma, str) or not lemma:
        return None, None
    lemma = lemma.split('/')[0].replace('~', '-')
    pieces = [p.replace('(e)', '') for p in lemma.split('-')]
    last_vowels = _vowel_clusters(pieces[-1])
    if not last_vowels:
        return None, None
    return sum(len(_vowel_clusters(p)) for p in pieces[:-1]), last_vowels[0]


def _optional_vowel_shift(lemma, norm):
    """強勢の片より前の丸括弧((e) など)が語形に書かれているかで、母音の数をいくつ補正するか
    (vor(e)-var(e) / vorevarn → +1、hèr(e)-zoge / herzoge → 0)。"""
    if not isinstance(lemma, str) or not isinstance(norm, str):
        return 0
    pieces = lemma.split('/')[0].replace('~', '-').split('-')
    prefix = ''.join(pieces[:-1])
    if '(' not in prefix:
        return 0
    counted = len(_vowel_clusters(prefix.replace('(e)', '')))
    full = prefix.replace('(', '').replace(')', '')
    none = re.sub(r'\([^)]*\)', '', prefix)
    n = plain(norm)
    if n.startswith(plain(full)):
        return len(_vowel_clusters(full)) - counted
    if n.startswith(plain(none)):
        return len(_vowel_clusters(none)) - counted
    return 0


def _has_participle_ge(lemma, norm, pos):
    """過去分詞の ge- はレンマに無い(tuon → getân)ので、語形にだけある ge- を見つける。"""
    if not (isinstance(pos, str) and pos.endswith('PP') and isinstance(norm, str)):
        return False
    lemma_plain = plain(lemma.split('/')[0]).replace('-', '').replace('(', '').replace(')', '')
    norm_plain = plain(norm)
    if not norm_plain.startswith('ge'):
        return False
    # レンマ自体が ge で始まる語(gëben → gegeben)は、語形が「ge + レンマの頭」のときだけ
    return not lemma_plain.startswith('ge') or norm_plain[2:].startswith(lemma_plain[:3])


def stress_position(lemma, norm, pos=None):
    """(語形での強勢母音より前の母音の数, レンマの強勢母音)。母音の数だけによる最初の見当。"""
    n_before, lemma_vowel = lemma_stress_info(lemma)
    if n_before is None:
        return None, None
    n_before += _optional_vowel_shift(lemma, norm)
    if _has_participle_ge(lemma, norm, pos):
        n_before += 1
    return n_before, lemma_vowel


def _norm_units(norm, split_prefix=False):
    """語形の母音のまとまり (start, end)。split_prefix なら ge-/be- の e と次の母音を分ける(geirre → e | i)。"""
    w = norm.lower()
    units = []
    for m in _VOWEL_CLUSTER.finditer(w):
        s, e = m.start(), m.end()
        if split_prefix and e - s > 1 and w[s] == 'e' and s >= 1 and w[s - 1] in 'gb':
            units += [(s, s + 1), (s + 1, e)]
        else:
            units.append((s, e))
    return units


_ONSET_EQUIV = [set('zcs'), set('vfuw'), set('kcgq'), set('tdh'), set('bp'), set('ij')]


def _similar_onset(a, b):
    if a == b:
        return True
    if not a or not b:
        return False
    return a[-1] == b[-1] or any(a[-1] in s and b[-1] in s for s in _ONSET_EQUIV)


def _lemma_onset(lemma):
    """レンマの強勢母音の直前の子音。最後の片が母音で始まるとき(en-ëben)は前の片の最後の子音。"""
    pieces = [plain(p.replace('(e)', '')) for p in lemma.split('/')[0].replace('~', '-').split('-')]
    last = pieces[-1]
    m = _VOWEL_CLUSTER.search(last)
    if not m:
        return None
    if m.start() > 0 or len(pieces) < 2:
        return last[:m.start()]
    prev = re.sub(r'\([^)]*\)', '', pieces[-2])
    tail = re.search(r'[^aeiouyäöüâêîôûæœëèéòìù]*$', prev)
    return tail.group() if tail else ''


def stress_unit(lemma, norm, pos=None):
    """語形(norm)の強勢母音: dict(lemma_vowel, start, end, vowel, n_after)。決まらなければ None。

    stress_position() の番号の母音を直前の子音で確かめ、合わなければ次の順に探して最初に合ったものを取る:
      1. 1つ後ろ(品詞が PP でない過去分詞の ge-、レンマに無い接頭辞)
      2. ge-/be- の e と後ろの母音を分けた数え方の同じ番号と1つ後ろ(geirre、geêret)
      3. 1つ前
    どれも合わなければ最初の見当のまま(縮んだ形 bîhte など。手作業の確認で直す)。n_after は強勢母音より後ろの母音の数。
    """
    n_before, lemma_vowel = stress_position(lemma, norm, pos)
    if n_before is None or not isinstance(norm, str):
        return None
    w = plain(norm)
    if len(w) != len(norm):  # 合成文字で位置がずれる語は、確かめずに最初の見当を使う
        w = None
    onset = _lemma_onset(lemma)
    coarse, fine = _norm_units(norm), _norm_units(norm, split_prefix=True)

    def onset_at(units, i):
        start = units[i - 1][1] if i > 0 else 0
        return w[start:units[i][0]]

    candidates = [(coarse, n_before), (coarse, n_before + 1), (fine, n_before), (fine, n_before + 1),
                  (coarse, n_before - 1)]
    chosen = (coarse, n_before)
    if w is not None and onset is not None:
        for units, i in candidates:
            if 0 <= i < len(units) and _similar_onset(onset, onset_at(units, i)):
                chosen = (units, i)
                break
    units, i = chosen
    if not 0 <= i < len(units):
        return None
    s, e = units[i]
    return {'lemma_vowel': lemma_vowel, 'start': s, 'end': e, 'vowel': norm.lower()[s:e],
            'n_after': len(units) - i - 1}


def classify_e_origin(lemma_vowel, norm_vowel, pos=None):
    """語形の強勢母音が e のとき、レンマの母音から由来を決める: 'ë' / 'è'(a は gast → geste の語形変化)/ 'review'。
    語形の母音が e でなければ None。
    レンマが i の過去分詞(ReM の品詞 VVPP)で語形が e のもの(sitzen → gesezzen、be-sitzen → besezzen、ligen → gelegen)は ë
    (V 類の j 現在。現在形の語根母音が i で、過去分詞は ë。Paul 2007 § M 80–81, S. 254–255; § M 85, S. 259。
    2026-12-04 ハル決定。wizzen の過去形 weste などは学説が分かれるので review のまま)。"""
    if norm_vowel != E_TARGET:
        return None
    if lemma_vowel == 'ë':
        return 'ë'
    if lemma_vowel in ('è', 'a'):
        return 'è'
    if lemma_vowel == 'i' and pos == 'VVPP':
        return 'ë'
    return 'review'  # wizzen の過去形、tuon → tete、mügen → mege、ラテン語、É など


def word_info(lemma, norm, pos=None):
    u = stress_unit(lemma, norm, pos)
    lemma_vowel = stress_position(lemma, norm, pos)[1]
    norm_vowel, n_after = (u['vowel'], u['n_after']) if u else (None, None)
    return {
        'lemma_vowel': lemma_vowel,
        'norm_vowel': norm_vowel,
        'rhyme_type': None if n_after is None else ('stumpf' if n_after == 0 else 'klingend'),
        'e_origin_auto': classify_e_origin(lemma_vowel, norm_vowel, pos),
    }


def stressed_index_in_norm(lemma, norm, pos):
    """norm の強勢母音の位置(文字の番号)。"""
    u = stress_unit(lemma, norm, pos)
    return u['start'] if u else None
