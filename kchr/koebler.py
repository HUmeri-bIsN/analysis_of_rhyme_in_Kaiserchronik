"""Köbler『Althochdeutsches Wörterbuch』(6. Aufl. 2014、オンライン版 https://www.koeblergerhard.de/ahdwbhin.html)を引く。

ページ(ahd_*.html、windows-1252)は事前にダウンロードして 素材/koebler_ahd/ に置いてある。
項目の書式(1項目 = <p class=MsoPlainText>、見出しは <b>):
  geban* 9, ahd., st. V. (5): nhd. ...; E.: germ. *geban, st. V., geben; ...; W.: mhd. gëben, st. V., ...; L.: ...
  E.: = 語源(germ. *... がゲルマン語の再建形。複合語・派生語は「s. gi, geban」と部品を参照するだけ)
  W.: = 後世の形(mhd. ... が中高ドイツ語の後継形。LEXER 式の綴りで ë も使う)
出典は「Köbler 2014, s.v. 見出し」と書く(オンライン版に頁は無い)。

引き方は2つ:
  経路1(mhd. 形)… ReM のレンマの最後の片を、W.: の mhd. 形(コンマ続きの異形も)で引く。
  経路2(ahd. 形)… BMZ・Lexer の本文の「ahd. …」の形(mwb.py)で、Köbler の見出し(異綴りも)を引く。
候補は ReM の品詞・性・強弱と Köbler の品詞・性・強弱が合うか(compat)で並べる。
"""
import html
import re
import unicodedata
from pathlib import Path

_P = re.compile(r'<p class=MsoPlainText.*?</p>', re.S)
_B = re.compile(r'<b>(.*?)</b>', re.S)
_TAG = re.compile(r'<[^>]+>')
_GERM = re.compile(r'germ\.\s+(\*[^\s,;]+)')
_VOWELS = re.compile(r'[aeiouyāēīōūæœëǣ]+', re.I)
_MHD_RUN = re.compile(r'mhd\.\s+([^;:]*)')
_GRAM_WORD = re.compile(r'^(?:Adj|Adv|Konj|Präp|Pron|Num|Interj|Part|Präf|Suff|Sb|st|sw|red|anom|unr|M|F|N|V)\b\.?')
_HEAD_GRAM = re.compile(r'^(.*?),\s*(?:ahd|as|anfrk)\.\??,\s*(.*?):')


# ---------- 読み込み ----------
def plain(s):
    s = unicodedata.normalize('NFKD', s.lower())
    return ''.join(c for c in s if not unicodedata.combining(c)).replace('ʒ', 'z')


def mhd_forms(wtext):
    """W.: の欄の mhd. の形を全部(コンマ続きの異形も)。'ende (1)' の番号は外す。"""
    out = []
    for run in _MHD_RUN.finditer(wtext):
        for part in run.group(1).split(','):
            f = re.sub(r'\s*\(\d+\)', '', part).strip()
            if not f or ' ' in f or _GRAM_WORD.match(f) or '.' in f.rstrip('.'):
                break
            out.append(f.rstrip('.'))
    return out


def head_gram(text):
    """(見出しの異綴りのリスト, 品詞・性の記述)。'dwerah 21, thwerah, ahd., Adj.:' → (['dwerah', 'thwerah'], 'Adj.')。"""
    m = _HEAD_GRAM.match(text)
    if not m:
        return [], ''
    heads = [(re.sub(r'[\d?*]+', '', h).split() or [''])[0] for h in m.group(1).split(',')]
    return [h for h in heads if h], m.group(2).strip()


def word_class(gram):
    """Köbler の品詞・性の記述 → (類, 性の集合, 強弱)。類: noun / verb / adj / adv / other。"""
    genders = set(re.findall(r'\b([MFN])\.', gram))
    if 'Prät.-Präs.' in gram:
        return 'verb', set(), 'prpr'
    if re.search(r'\bV\.', gram):
        strength = 'st' if re.search(r'\bst\.\s*V\.|red\.', gram) else 'sw' if re.search(r'\bsw\.\s*V\.', gram) else ''
        return 'verb', set(), strength
    if genders:
        return 'noun', genders, ''
    if re.search(r'\bAdj\.', gram):
        return 'adj', set(), ''
    if re.search(r'\bAdv\.', gram):
        return 'adv', set(), ''
    return 'other', set(), ''


def _text(fragment):
    return re.sub(r'\s+', ' ', html.unescape(_TAG.sub('', fragment))).strip()


def load(folder):
    """項目のリスト [{'headword', 'heads', 'gram', 'class', 'germ', 'mhd', 'etym', 'text'}]。"""
    entries = []
    for f in sorted(Path(folder).glob('ahd_*.html')):
        raw = f.read_bytes().decode('cp1252', errors='replace')
        for p in _P.findall(raw):
            b = _B.search(p)
            if not b:
                continue
            text = _text(p)
            head = _text(b.group(1)).rstrip('*').strip()
            etym = re.search(r'\bE\.:\s*(.*?)(?:;\s*[A-ZÜ][a-zA-Z]{0,3}\.:|$)', text)
            wfield = re.search(r'\bW\.:\s*(.*?)(?:;\s*L\.:|$)', text)
            etym = etym.group(1) if etym else ''
            heads, gram = head_gram(text)
            entries.append({'headword': head, 'heads': heads or [re.sub(r'\s*\(\d+\)|\*', '', head).strip()],
                            'gram': gram, 'class': word_class(gram), 'germ': _GERM.findall(etym),
                            'mhd': mhd_forms(wfield.group(1) if wfield else ''), 'etym': etym, 'text': text})
    return entries


def index_by_mhd(entries):
    idx = {}
    for e in entries:
        for m in e['mhd']:
            idx.setdefault(plain(m), []).append(e)
    return idx


def index_by_head(entries):
    idx = {}
    for e in entries:
        for h in e['heads']:
            idx.setdefault(plain(h), []).append(e)
    return idx


def first_vowel(germ_form):
    """ゲルマン語の再建形の最初の母音(ゲルマン語は語頭に強勢があるので強勢母音)。"""
    m = _VOWELS.search(germ_form.lstrip('*'))
    return m.group(0).lower() if m else None


_VW = re.compile(r'Vw\.: s\. ([^;,]+)')


def resolve_vw(e, by_head):
    """異綴りの見出し(本文が「Vw.: s. …」の参照だけ)なら参照先の項目、そうでなければ e(irgezzen → irgezzan)。"""
    if e['germ'] or 'E.:' in e['text']:
        return e
    m = _VW.search(e['text'])
    if not m or ' -' in m.group(1) or m.group(1).startswith('-'):
        return e
    hits = by_head.get(plain(m.group(1).replace('*', '')).strip(), [])
    return hits[0] if hits else e


# ---------- 経路1: mhd. 形で引く ----------
_DEVOICE = {'g': 'c', 'b': 'p', 'd': 't'}
_LONG = re.compile(r'[āēīōūâêîôûǣ]')


def stressed_piece(lemma):
    return lemma.split('/')[0].replace('~', '-').split('-')[-1]


def variants(piece):
    """Köbler の mhd. 形(語末無声化あり: bërc、wëc)に合わせた検索キー。ReM の -nt-(sènten)は -nd- も。"""
    out = []
    for t in (re.sub(r'\([^)]*\)', '', piece), piece.replace('(', '').replace(')', '')):
        t = plain(t)
        out.append(t)
        if 'nt' in t:
            out.append(t.replace('nt', 'nd'))
        if t[-1:] in _DEVOICE:
            out.append(t[:-1] + _DEVOICE[t[-1]])
        if re.search(r'([^aeiou])\1$', t):
            out.append(t[:-1])
            if t[-2:-1] in _DEVOICE:
                out.append(t[:-2] + _DEVOICE[t[-2]])
    return list(dict.fromkeys(out))


def score(entry, mhd_form, target):
    s = 2 if ('ë' in mhd_form.lower()) == (target == 'ë') else 0   # mhd. 形の ë の有無がラベルと合う
    s += 2 if entry['germ'] else 0                                   # 語源形が載っている
    s -= 3 if _LONG.search(mhd_form) else 0                          # 長母音の別語(hēr など)
    return s


def judge(germ_vowel, target):
    if germ_vowel is None:
        return '語源形なし'
    if target == 'ë':
        return {'e': '*eと整合', 'i': '要確認(germ. *i)', 'a': '要確認(germ. *a=ウムラウト?)'}.get(
            germ_vowel, f'要確認(germ. *{germ_vowel})')
    return {'a': 'ウムラウトと整合(germ. *a)', 'e': '要確認(germ. *e=ëの可能性)'}.get(
        germ_vowel, f'要確認(germ. *{germ_vowel})')


# ---------- 品詞・性・強弱のフィルター ----------
def rem_class(pos, infl_class):
    """ReM の pos・inflClass → (類, 性の集合, 強弱)。類: noun / verb / adj / adv / name / other / unknown。
    動詞の活用の類(st4、wk、prpr、irr)を持つ語は、品詞が形容詞(分詞)や名詞(名詞化した不定詞)でも動詞として扱う。"""
    pos, ic = pos or '', infl_class or ''
    if not pos or pos == '--':
        return 'unknown', set(), ''
    if pos == 'NE':
        return 'name', set(), ''
    if pos.startswith('V') or re.match(r'^(?:st\d|wk$|prpr$|irr$)', ic):
        strength = 'st' if ic.startswith('st') else 'sw' if ic.startswith('wk') else 'prpr' if ic == 'prpr' else ''
        return 'verb', set(), strength
    if pos == 'NA':
        return 'noun', {k for k, v in (('M', 'Masc'), ('F', 'Fem'), ('N', 'Neut')) if v in ic}, ''
    if pos.startswith('ADJ'):
        return 'adj', set(), ''
    if pos.startswith('AV'):
        return 'adv', set(), ''
    return 'other', set(), ''


def compat(rem, koe):
    """2 = 品詞が合い性・強弱も合う / 1 = 品詞は合うが性・強弱が違う(または ReM 側が固有名詞・不明)/ 0 = 品詞が違う。
    形容詞と副詞は同じ類とみなす。"""
    rc, rg, rs = rem
    kc_, kg, ks = koe
    if rc == 'unknown':
        return 1
    if rc == 'name':
        return 1 if kc_ in ('noun', 'adj') else 0
    if not (rc == kc_ or {rc, kc_} == {'adj', 'adv'}):
        return 0
    if rc == 'noun' and rg and kg and not (rg & kg):
        return 1
    if rc == 'verb' and rs and ks and rs != ks:
        return 1
    return 2


# ---------- 経路2: BMZ・Lexer の ahd. の形を Köbler の見出しの形に直す ----------
# BMZ は古高ドイツ語の動詞を1人称単数現在で挙げることが多い(sizzu、hîwju、êrêm)。活用の型ごとに語尾を不定詞の語尾に置き換える
# (Braune『Ahd. Grammatik』の現在の活用)。作った形は候補を増やすだけで、正しい項目は compat で選ぶ。
_PRES1_TO_INF = [('jan', ['en', 'ien', 'an']), ('jen', ['en', 'ien']), ('ju', ['en', 'ien', 'an']),
                 ('om', ['on']), ('em', ['en']), ('u', ['an', 'en'])]
_IRREGULAR = {'mac': ['magan', 'mugan'], 'tuom': ['tuon'], 'wili': ['wellen', 'wellan'], 'wile': ['wellen', 'wellan'],
              'willu': ['wellen', 'wellan']}


def _orth(f):
    """綴りの違い: ʒ → zz、ph → pf、ch → hh。"""
    f = plain(f.replace('ʒʒ', 'zz').replace('ʒ', 'zz'))
    return list(dict.fromkeys([f, f.replace('ph', 'pf'), f.replace('ch', 'hh')]))


def verb_keys(form, infl_class=''):
    """BMZ の ahd. の動詞の形から、Köbler の見出しの検索キーの候補 [(キー, 優先するか)]。
    強変化 III〜V 類(st3〜5)は現在単数の i を e に戻した形を優先する(wirdu → werdan、sihu → sehan)。"""
    base = _orth(form)
    preferred = {base[0]}
    if re.match(r'^st[345]', infl_class or ''):
        e_forms = [re.sub(r'i(?=[^aeiou]+(?:j?u|j?an)$)', 'e', f, count=1) for f in base]
        preferred = {e_forms[0]}
        base = e_forms + base
    out = {}
    for f in dict.fromkeys(base):
        keys = [f] + _IRREGULAR.get(f, [])
        for old, news in _PRES1_TO_INF:
            if f.endswith(old) and len(f) > len(old) + 1:
                stem = f[:-len(old)]
                stems = [stem]
                if old in ('jan', 'jen', 'ju') and re.search(r'[aeiou][^aeiour]$', stem):  # j の前の子音の重複
                    stems.append(stem + stem[-1])
                keys += [s + n for s in stems for n in news]
                break
        for k in keys:
            out[k] = out.get(k, False) or f in preferred
    return list(out.items())


# 古高ドイツ語の前綴りの綴りの揺れ(BMZ の gawalt → Köbler の giwalt)
_AHD_PREFIX_GROUPS = [['ir', 'ar', 'er', 'ur'], ['gi', 'ga', 'ge'], ['fir', 'far', 'fer', 'for', 'fur'], ['bi', 'be'],
                      ['zi', 'za', 'ze', 'zur'], ['int', 'ant', 'ent']]
_REM_PREFIX_GROUP = {'ge': 1, 'er': 0, 'ur': 0, 'ver': 2, 'be': 3, 'zer': 4, 'ent': 5}


def prefix_variants(f, lemma):
    """ReM のレンマが前綴り付き(ge-walt)のときだけ、その前綴りの組で入れ替えた形。"""
    first = lemma.split('/')[0].replace('~', '-').split('-')
    if len(first) < 2 or first[0].lower() not in _REM_PREFIX_GROUP:
        return []
    g = _AHD_PREFIX_GROUPS[_REM_PREFIX_GROUP[first[0].lower()]]
    out = []
    for p in g:
        if f.startswith(p) and len(f) > len(p) + 2:
            out += [q + f[len(p):] for q in g if q != p]
    return out
