"""写本の綴りで、強勢母音に当たる文字を取る。

norm(正規化した語形)と写本の語形(TEI の expan)を文字単位でアラインメントし、norm の強勢母音の位置に当たる写本の文字を取る。
比べるときは u/v・i/j・ſ/s を同じとみなし、æ・ę は e に近いものとして扱う。
由来は ReM のレンマから、綴りは TEI から取るので、循環にはならない。
"""
import unicodedata
from difflib import SequenceMatcher

_FORM_VOWEL = set('aeiouyæœę')


def graphemes(word):
    """結合文字を前の文字にまとめた文字の列。"""
    out = []
    for ch in word:
        if unicodedata.combining(ch) and out:
            out[-1] += ch
        else:
            out.append(ch)
    return out


def base(ch):
    c = unicodedata.normalize('NFKD', ch.lower())[0]
    return {'ſ': 's', 'v': 'u', 'j': 'i', 'æ': 'e', 'œ': 'o', 'ę': 'e', 'w': 'w'}.get(c, c)


def ms_letter(form, norm, k):
    """norm の k 文字目(強勢母音)に当たる写本の文字と、それを含む母音のまとまり。取れなければ (None, None)。"""
    g = graphemes(form)
    fb = ''.join(base(x) for x in g)
    nb = ''.join(base(x) for x in norm)
    if k is None or len(nb) != len(norm):
        return None, None
    j = None
    for tag, i1, i2, j1, j2 in SequenceMatcher(None, nb, fb, autojunk=False).get_opcodes():
        if i1 <= k < i2 and tag in ('equal', 'replace') and (i2 - i1) == (j2 - j1):
            j = j1 + (k - i1)
            break
    if j is None:
        return None, None
    lo = j
    while lo > 0 and base(g[lo - 1]) in _FORM_VOWEL and base(g[lo - 1]) not in 'u' or (lo > 0 and g[lo - 1] in 'æ'):
        lo -= 1
    hi = j + 1
    while hi < len(g) and (base(g[hi]) in _FORM_VOWEL and base(g[hi]) != 'u' or g[hi] == 'æ'):
        hi += 1
    return g[j], ''.join(g[lo:hi])


def letter_class(letter):
    """写本の文字の分類: 'e' / 'æ' / 'e+記号(…)' / ほかの母音の基底文字。"""
    if letter is None:
        return None
    if letter == 'e':
        return 'e'
    if letter.startswith('æ'):
        return 'æ'
    b = unicodedata.normalize('NFKD', letter.lower())[0]
    if b == 'e':
        return 'e+記号(' + letter + ')'
    return b
