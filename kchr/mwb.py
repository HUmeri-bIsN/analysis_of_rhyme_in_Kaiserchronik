"""MWB のレンマリスト(レジスター)と、Wörterbuchnetz の BMZ・Lexer の項目を引く。

ReM の lemma_idmwb(MWB の ID)から https://www.mhdwb-online.de/lemmaliste/<ID> を開き、MWB の見出しと
辞書(MWB / Lexer / BMZ / Findebuch)へのリンクを取る。Lexer・BMZ の本文は Wörterbuchnetz の API から取る。
取ったものは データ/_mwb_cache/ に JSON でためてあり、ONLINE = False(既定)のときはキャッシュだけを使う(ネットに出ない)。
語源の記述(ahd. / got. / lat. …)は正規表現で拾うだけで、判断は人が目で行う。

BMZ は語根ごとに項目を立てる辞書なので、前綴り付きの語の項目に語源が無いことがある(er-nern)。
そのときは項目の番号を1つずつ戻り、前綴りの無い語(ner)と語根の大見出し(大文字)の語源を取る(parent_entries())。
"""
import html
import json
import re
import time
import unicodedata
import urllib.request

import config

ONLINE = False
WBN_API = 'https://api.woerterbuchnetz.de/dictionaries/{}/articles/{}/formid'
HEADERS = {'User-Agent': 'Mozilla/5.0 (research script)'}
LANG = r'(?:ahd|gt|got|goth|as|alts|ags|ae|afries|altn|mnd|mnl|lat|mlat|frz|fz|afrz|prov|ital|kelt|slav|germ|idg|skr|lit|gr(?=\.\s*[Ͱ-Ͽἀ-῿]))'
ETYM_RE = re.compile(r'(?<![A-Za-zäöüëê])' + LANG + r'\.\s*[^;:()\[\]§]{1,40}?(?=[;,.)]|\s[a-z]+\.\s|$)')


def _get(url, retries=3):
    for i in range(retries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=30) as r:
                return r.read()
        except Exception:
            if i == retries - 1:
                raise
            time.sleep(1.5 * (i + 1))


def cache_path(key):
    return config.MWB_CACHE / (re.sub(r'[^\w.-]', '_', key) + '.json')


def cached(key, fetch=None):
    """キャッシュにあればそれ。無ければ ONLINE のときだけ fetch() して保存。オフラインで無ければ KeyError。"""
    path = cache_path(key)
    if path.exists():
        return json.loads(path.read_text(encoding='utf-8'))
    if not ONLINE or fetch is None:
        raise KeyError(key)
    val = fetch()
    config.MWB_CACHE.mkdir(exist_ok=True)
    path.write_text(json.dumps(val, ensure_ascii=False), encoding='utf-8')
    time.sleep(0.3)
    return val


def cached_or_none(key):
    try:
        return cached(key)
    except KeyError:
        return None


def register_entry(mid):
    """レンマリストの項目: {'headword', 'gram', 'links': [(辞書名, URL)]}。"""
    def fetch():
        page = _get(f'https://www.mhdwb-online.de/lemmaliste/{mid}').decode('utf-8', 'replace')
        i = page.find(f"name='{mid}'")
        if i < 0:
            return None
        j = page.find('<br/>', i)
        frag = page[i:j if j > 0 else i + 2000]
        head = re.match(r"name='\d+'>(.*?)<span class='grangabe'>(.*?)</span>", frag, re.S)
        hw = re.sub(r'<[^>]+>', '', head.group(1)).strip() if head else ''
        gram = re.sub(r'<[^>]+>', '', head.group(2)).strip() if head else ''
        links = []
        for href, label in re.findall(r"<a href=['\"]([^'\"]+)['\"][^>]*>(.*?)</a>", frag, re.S):
            label = html.unescape(re.sub(r'<[^>]+>', '', label)).replace('\xa0', ' ').strip()
            if 'konkordanz' in href:
                continue
            if href.startswith('./'):
                href = 'https://www.mhdwb-online.de/' + href[2:]
            links.append((label, href))
        return {'headword': html.unescape(hw), 'gram': html.unescape(gram), 'links': links}
    return cached(f'reg_{mid}', fetch)


def wbn_text(dict_name, lemid):
    """Wörterbuchnetz の項目の本文(dict_name: 'BMZ' / 'Lexer')。取れなければ '[取得できず: …]'。"""
    def fetch():
        data = json.loads(_get(WBN_API.format(dict_name, lemid)).decode('utf-8'))
        words = [d for d in data if d.get('wordid', -1) >= 0]
        text = html.unescape(''.join(d['word'] for d in words)).replace('\xa0', ' ')
        return re.sub(r'\s+', ' ', text).strip()
    try:
        return cached(f'{dict_name}_{lemid}', fetch)
    except Exception as e:
        return f'[取得できず: {e}]'


# ---------- 語源の記述を拾う ----------
_CONT = re.compile(r',\s*([^\s,;:()\[\]§.\d]+)(?=[\s,;.)]|$)')
_NOT_FORM = {'vgl', 'vergl', 's', 'nhd', 'mhd', 'auch', 'und', 'zwischen', 'form', 'bei', 'im', 'in', 'aus', 'von', 'mit', 'oder'}


def _continuation(text, pos):
    """「ahd. dwerh, dwerah」のようにコンマで続く異形。"""
    forms = []
    while True:
        m = _CONT.match(text, pos)
        if not m:
            return forms
        f = m.group(1)
        if not f[0].islower() or f.lower() in _NOT_FORM or re.match(LANG + r'$', f):
            return forms
        forms.append(f)
        pos = m.end()


def lang_forms(text, lang='ahd'):
    """本文から、ある言語(既定 ahd.)の形を全部(コンマ続きの異形も)取る。"""
    out = []
    for m in re.finditer(r'(?<![A-Za-zäöüëê])' + lang + r'\.\s+([^\s,;:()\[\]§.\d]+)', text):
        for f in [m.group(1)] + _continuation(text, m.end()):
            if f[0].islower() and f not in out:
                out.append(f)
    return out


def etym_snippets(text, limit=6):
    found = []
    for m in ETYM_RE.finditer(text):
        s = m.group(0).strip(' ,')
        cont = _continuation(text, m.end())
        if cont:
            s = ', '.join([s] + cont)
        if s not in found:
            found.append(s)
        if len(found) >= limit:
            break
    return ' | '.join(found)


def lookup(mid):
    """MWB の ID → {'headword', 'dicts', 'links', 'lexer_text', 'lexer_etym', 'bmz_text', 'bmz_etym'}。"""
    entry = register_entry(mid)
    if not entry:
        return None
    rec = {'mwb_id': mid, 'headword': f"{entry['headword']} {entry['gram']}".strip(),
           'dicts': ', '.join(dict.fromkeys(l for l, _ in entry['links'])),
           'links': ' ; '.join(f'{l}: {u}' for l, u in entry['links'])}
    for name, api_name, prefix in (('lexer', 'Lexer', 'L'), ('bmz', 'BMZ', 'B')):
        texts = []
        for label, url in entry['links']:
            m = re.search(r'[?&]lemid=([A-Z]+\d+)', url)
            if m and label == api_name and m.group(1).startswith(prefix):
                texts.append(wbn_text(api_name, m.group(1)[1:]))
        rec[f'{name}_text'] = ' || '.join(t[:300] for t in texts)
        rec[f'{name}_etym'] = ' || '.join(filter(None, (etym_snippets(t) for t in texts)))
    return rec


def ahd_forms(mwb_ids):
    """MWB の ID(';' 区切り)→ Lexer・BMZ の本文の ahd. の形。None = キャッシュが無い(未照合)、[] = ahd. の形が無い。"""
    if not isinstance(mwb_ids, str) or not mwb_ids:
        return None
    out, seen = [], False
    for mid in mwb_ids.split(';'):
        reg = cached_or_none(f'reg_{mid}')
        if not reg:
            continue
        seen = True
        for label, url in reg['links']:
            m = re.search(r'[?&]lemid=([A-Z]+\d+)', url)
            if m and label in ('Lexer', 'BMZ'):
                t = cached_or_none(f'{label}_{m.group(1)[1:]}')
                if isinstance(t, str):
                    out += [f for f in lang_forms(t, 'ahd') if f not in out]
    return out if seen else None


# ---------- BMZ の親の項目 ----------
MAX_BACK = 80


def _plain(s):
    s = unicodedata.normalize('NFKD', s.lower())
    return ''.join(c for c in s if not unicodedata.combining(c))


def bmz_headword(text):
    m = re.match(r'\s*([^\s,.;:()]+)', text or '')
    return m.group(1) if m else ''


def bmz_id(links):
    m = re.search(r'BMZ\?lemid=B([A-Z]\d+)', links or '')
    return m.group(1) if m else None


def parent_entries(lid, lemma):
    """(前綴りの無い語の (見出し, 番号, 語源), 語根の大見出しの (見出し, 番号, 語源))。無ければ None。"""
    own_hw = _plain(bmz_headword(wbn_text('BMZ', lid)))
    pieces = lemma.split('/')[0].replace('~', '-').split('-')
    pre = _plain(re.sub(r'\([^)]*\)', '', ''.join(pieces[:-1])))
    target = own_hw[len(pre):] if pre and own_hw.startswith(pre) and len(own_hw) > len(pre) else None
    letter, num = lid[0], int(lid[1:])
    base = root = None
    for k in range(num - 1, max(num - MAX_BACK, 0), -1):
        cid = f'{letter}{k:05d}'
        text = wbn_text('BMZ', cid)
        hw = bmz_headword(text)
        if not hw:
            continue
        if base is None and target and _plain(hw) == target:
            base = (hw, cid, etym_snippets(text))
        if hw.isupper() and len(hw) > 1:
            root = (hw, cid, etym_snippets(text))
            break
    return base, root


def fmt_parent(x):
    if not x:
        return ''
    hw, cid, et = x
    return f'{hw} ({cid}): {et}' if et else f'{hw} ({cid}): 語源の記述なし'
