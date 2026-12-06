"""強勢母音のまわりの音の条件(後ろの子音、音節の型、Kadenz)。どれも語形(norm)と stress.stress_unit() から決める。"""
import re
import unicodedata

import pandas as pd

from kchr import stress

VOWELS = set('aeiouyäöüâêîôûæœéèëáíóú')
LONG = set('âêîôûæœáíóú')

LIQ = '流音(r・l)'
STOP = '閉鎖音(b・d・g・t など)'
CONS_CLASSES = [LIQ, '鼻音(m・n)', STOP, 'h・ch', '摩擦音(s・z・f など)', '子音なし']


def _after_stress(lemma, norm, pos):
    """強勢母音の情報(stress_unit)と、その後ろの子音の並び(次の母音まで)と、語末で終わるか。決まらなければ None。"""
    if not isinstance(lemma, str) or not isinstance(norm, str):
        return None
    u = stress.stress_unit(lemma, norm, pos)
    if u is None:
        return None
    cons = ''
    for ch in norm.lower()[u['end']:]:
        if ch in VOWELS:
            return u, cons, False
        cons += ch
    return u, cons, True


def following_class(lemma, norm, pos=None):
    """強勢母音のすぐ後ろの子音の類。"""
    if not isinstance(lemma, str) or not isinstance(norm, str):
        return None
    u = stress.stress_unit(lemma, norm, pos)
    if u is None:
        return None
    rest = norm.lower()[u['end']:]
    if not rest or rest[0] in 'aeiouyäöüâêîôûæœ':
        return '子音なし'
    c = rest[0]
    if c in 'rl':
        return LIQ
    if c in 'mn':
        return '鼻音(m・n)'
    if c in 'bdgtpkcq':
        return 'h・ch' if rest.startswith('ch') else STOP
    if c == 'h':
        return 'h・ch'
    return '摩擦音(s・z・f など)'


def pair_type(a, b, differ='型が違う'):
    """組の両側の型が同じならその型、違えば differ、どちらか不明なら「不明」。"""
    if a is None or b is None:
        return '不明'
    return a if a == b else differ


def pair_class(c1, c2):
    """後ろの子音の類の組: 同じならその類、違えば「類が違う」。"""
    if c1 is None or c2 is None:
        return '不明'
    return c1 if c1 == c2 else '類が違う'


def kadenz(lemma, norm, pos=None):
    """Kadenz(Paul 2007 § E 22)。1音節 stumpf = 強勢母音の後ろに母音が無い / 2音節 stumpf = 短母音 + 子音1文字 + 母音1つ /
    klingend = 母音1つで、強勢母音が長母音・二重母音か、間の子音が2文字以上(ch・ck・tz も重い側)/ その他 = 母音2つ以上。"""
    a = _after_stress(lemma, norm, pos)
    if a is None:
        return None
    u, cons, _ = a
    if u['n_after'] == 0:
        return '1音節 stumpf'
    if u['n_after'] >= 2:
        return 'その他'
    v = u['vowel']
    if len(v) > 1 or set(v) & LONG or len(cons) >= 2:
        return 'klingend'
    if len(cons) == 1:
        return '2音節 stumpf'
    return None  # 母音の連続(子音が無い)


def openness(lemma, norm, pos=None):
    """強勢音節: 開いた音節(子音1つ + 母音)/ 閉じた音節(子音2つ以上 + 母音)/ 語末(子音で語が終わる)。"""
    a = _after_stress(lemma, norm, pos)
    if a is None:
        return None
    _, cons, final = a
    if final:
        return '語末' if cons else None
    if not cons:
        return None
    return '開いた音節' if len(cons) == 1 else '閉じた音節'


def liquid_type(lemma, norm, pos=None):
    """流音の前の型: 重子音(rr・ll)/ 流音+子音 / 開いた音節 / 語末。"""
    a = _after_stress(lemma, norm, pos)
    if a is None:
        return None
    _, cons, final = a
    if final:
        return '語末' if cons else None
    if not cons:
        return None
    if cons[:2] in ('rr', 'll'):
        return '重子音'
    return '開いた音節' if len(cons) == 1 else '流音+子音'


def coda(lemma, norm, pos=None):
    """強勢母音の後ろの子音の並び。語末なら末尾に '#'。"""
    a = _after_stress(lemma, norm, pos)
    if a is None:
        return None
    _, cons, final = a
    return cons + '#' if final else cons


def r_type(c):
    """r の前の組の分け方(Wesle 1925 § 10): r + 母音 / r + 子音(-erte 型)/ 語末の r。"""
    if not c or not c.startswith('r'):
        return None
    if c in ('r#', 'rr#') or c == 'r':
        return '語末の r' if c.endswith('#') else 'r + 母音'
    # 重子音 rr(wërre)は r + 子音の側に入れる(Kadenz では klingend。Wesle S. 110 も verre を erde・gerne と並べる。2026-12-05 ハル決定)
    return 'r + 子音'


# ---------- 音節の数の層(強勢母音の後ろの母音の数) ----------
def n_after(lemma, norm, pos):
    u = stress.stress_unit(lemma, norm, pos)
    return u['n_after'] if u else None


def syllable_class(n):
    if n is None or pd.isna(n):
        return None
    return '1音節' if n == 0 else '2音節' if n == 1 else '3音節以上'


STRATA = {('1音節', '1音節'): '1音節韻同士', ('2音節', '2音節'): '2音節韻同士',
          ('3音節以上', '3音節以上'): '3音節以上の韻同士',
          ('2音節', '3音節以上'): '2音節と3音節以上', ('3音節以上', '2音節'): '2音節と3音節以上'}
SYLL3 = ['1音節韻同士', '2音節韻同士', '3音節以上の韻同士']
STRATUM_NAMES = SYLL3 + ['2音節と3音節以上', '混合(1音節と多音節)・不明']

# ---------- 重い語尾で韻を踏む語 ----------
_FULL_V = re.compile(r'[aeiouyäöüâêîôûæœëèéòìùÉ]+', re.I)
_HEAVY_TAIL = re.compile(r'^(?:[^aeiou]*[âêîôûæœ]|èi|ei|uo|üe|ie|iu|ou|unge|inne|nisse|us|os|as|um)')


def rhymes_on_suffix(lemma):
    """重い語尾(trèhtîn、bèzzerunge、kèmenâte)で韻を踏んでいて、強勢母音(最後の片の最初の母音)で踏んでいない語か。
    レンマの最後の片にシュワーでない母音が2つ以上あり、最後のもの以降が長母音・二重母音か -unge / -inne / -nisse / -us などの場合。"""
    if not isinstance(lemma, str):
        return False
    lem = re.sub(r'\([^)]*\)', '', lemma.split('/')[0].replace('~', '-'))
    last = [x for x in lem.split('-') if x][-1:] or ['']
    vs = [m for m in _FULL_V.finditer(last[0]) if m.group().lower() != 'e']
    return len(vs) >= 2 and bool(_HEAVY_TAIL.match(last[0][vs[-1].start():].lower()))


# ---------- e 以外の母音のまとめ方 ----------
GROUP = {
    'a': 'a', 'â': 'â', 'æ': 'æ', 'ê': 'ê', 'i': 'i', 'î': 'î',
    'ie': 'ie', 'îe': 'ie', 'ei': 'ei',
    'ü': 'ü・ö系', 'ö': 'ü・ö系', 'oe': 'ü・ö系', 'œ': 'ü・ö系', 'ue': 'ü・ö系', 'üe': 'ü・ö系', 'iu': 'ü・ö系',
    'o': 'o・ô', 'ô': 'o・ô',
    'u': 'u・û・uo', 'û': 'u・û・uo', 'uo': 'u・û・uo',
    'ou': 'ou・au', 'au': 'ou・au',
}

# ---------- 学説で扱いの分かれる語(Kranzmayer 1956) ----------
# § 3 o(pp. 31–32)の早く e になった語。レンマの最後の片(アクセントを外す)で照らす
EARLY_E = {'pflegen', 'pflege', 'pfleger', 'segen', 'segene', 'segenen', 'eben', 'ledic', 'ledig', 'bredige', 'becher',
           'sehs', 'zehen', 'schef', 'swester', 'gestern', 'messe', 'steffan', 'kec', 'etwas', 'met', 'tegel',
           'techant', 'kresen'}
# § 3 e 1(p. 27)の強変化動詞(IV・V 類で語幹が ë、閉鎖音の前)
STRONG_E = {'geben', 'treten', 'wegen', 'pflegen'}
PARTICIPLE = {'VVPP', 'VAPP'}


def base(lemma):
    """レンマの最後の片(分離動詞の部品・括弧を外し、アクセントを外して小文字に)。"""
    if not isinstance(lemma, str):
        return ''
    s = lemma.split('/')[0].split('-')[-1].replace('(e)', 'e').replace('(', '').replace(')', '')
    s = ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')
    return s.lower()
