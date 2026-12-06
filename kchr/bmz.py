"""BMZ と Lexer の見出しを Wörterbuchnetz の API で引き、印刷版の巻・頁(段)を取る(tools/fill_page.py が使う。ネットに出る)。

API(https://api.woerterbuchnetz.de。サイト https://woerterbuchnetz.de/?sigle=BMZ の JavaScript が使っているもの):
  見出しの検索: /dictionaries/{BMZ|Lexer}/lemmata/lemma/{検索語}/0/json → [{value: lemid, label: 見出し, gram: 品詞}]
  項目の本文:   /dictionaries/{BMZ|Lexer}/articles/{lemid}/formid → 語ごとのリスト(book, col, line, word …)
BMZ の book は4冊(I, II/1, II/2, III)の通し番号(1〜4)。BMZ は動詞を直説法1人称単数現在で見出しにする(wellen → welle)。
"""
import html
import json
import time
import unicodedata
import urllib.parse
import urllib.request

API = 'https://api.woerterbuchnetz.de/dictionaries/{}'
BMZ_BOOKS = {'1': 'I', '2': 'II/1', '3': 'II/2', '4': 'III'}
LEXER_BOOKS = {'1': 'I', '2': 'II', '3': 'III'}


def get_json(url, retries=3, wait=1.0):
    for i in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.loads(r.read().decode('utf-8'))
        except Exception:
            if i == retries - 1:
                raise
            time.sleep(wait * (i + 1))


def plain(s):
    """アクセント記号を外した小文字(BMZ の検索語の形)。"""
    s = unicodedata.normalize('NFKD', s.lower())
    return ''.join(c for c in s if not unicodedata.combining(c)).replace('æ', 'ae').replace('œ', 'oe')


def search(dict_name, key):
    """[{'lemid', 'label', 'gram'}]。"""
    url = f'{API.format(dict_name)}/lemmata/lemma/{urllib.parse.quote(key)}/0/json'
    return [{'lemid': d['value'], 'label': html.unescape(d['label']).replace('\xa0', ' '),
             'gram': html.unescape(d.get('gram', '')).replace('\xa0', ' ')} for d in get_json(url)]


def first_position(dict_name, lemid):
    """項目の最初の語の (book, col, line)。"""
    data = get_json(f'{API.format(dict_name)}/articles/{lemid}/formid')
    return (str(data[0]['book']), data[0]['col'], data[0]['line']) if data else None


def lexer_key(s):
    """Lexer の検索語: ä・ö・ü は残し、ほかの記号(ë、â、ʒ)は外す。"""
    s = unicodedata.normalize('NFD', s.lower().replace('ʒ', 'z').replace('-', '').replace(' ', ''))
    out = []
    for c in s:
        if unicodedata.combining(c):
            if c == '̈' and out and out[-1] in 'aou':
                out[-1] = unicodedata.normalize('NFC', out[-1] + c)
            continue
        out.append(c)
    return ''.join(out)


def exact(label):
    return unicodedata.normalize('NFC', label.lower().replace('ʒ', 'z').replace('-', '').replace(' ', ''))


def gram_ok(gram, hint):
    return not hint or gram.replace(' ', '').lower().startswith(hint.replace(' ', '').lower())


def narrow(hits, head):
    """記号まで同じ見出しがあればそれだけに絞る(wërde と werde を分ける)。"""
    same = [h for h in hits if exact(h[0]) == exact(head)]
    return same or hits


def pick(refs):
    """候補が1つ(または全部同じ位置)ならそれ、無ければ None、複数なら〔候補: …〕。"""
    uniq = list(dict.fromkeys(r for r, _ in refs))
    if not uniq:
        return None
    if len(uniq) == 1:
        return uniq[0]
    return '〔候補: ' + ' / '.join(f'{r} ({g})' if g else r for r, g in dict.fromkeys(refs)) + '〕'


def bmz_ref(head, hint=None):
    """'Bd. I, S. 631a' の形。"""
    hits = [(h['label'], h['gram'], h['lemid']) for h in search('BMZ', plain(head))
            if plain(h['label']).replace(' ', '').replace('-', '') == plain(head).replace('-', '')]
    refs = []
    for _, gram, lemid in narrow([h for h in hits if gram_ok(h[1], hint)], head):
        pos = first_position('BMZ', lemid)
        if pos:
            refs.append((f'Bd. {BMZ_BOOKS.get(pos[0], pos[0])}, S. {pos[1]}', gram))
    return pick(refs)


def lexer_ref(head, hint=None):
    """'Bd. II, Sp. 1867' の形。"""
    hits = []
    for key in dict.fromkeys([lexer_key(head), plain(head).replace('-', '')]):
        hits = [(h['label'], h['gram'], h['lemid']) for h in search('Lexer', key)
                if lexer_key(h['label']) == lexer_key(head) and gram_ok(h['gram'], hint)]
        if hits:
            break
    refs = []
    for _, gram, lemid in narrow(hits, head):
        pos = first_position('Lexer', lemid)
        if pos:
            refs.append((f'Bd. {LEXER_BOOKS.get(pos[0], pos[0])}, Sp. {pos[1]}', gram))
    return pick(refs)
