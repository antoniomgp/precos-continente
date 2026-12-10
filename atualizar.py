"""Lê preços de páginas de produto do Continente (só stdlib). Correr: python atualizar.py"""
import json, math, os, re, sys, time, urllib.request
from datetime import datetime, timezone

UA = 'PlanoADois-precos/1.0 (uso pessoal, semanal)'
QUI = os.path.dirname(os.path.abspath(__file__))
_EMB = re.compile(r'emb\.\s*([\d.,]+)\s*(lt|l|ml|kg|gr|g|un)\b', re.I)
_LD = re.compile(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', re.S | re.I)


def embalagem(texto):
    m = _EMB.search(texto or '')
    if not m:
        return None
    try:
        n = float(m.group(1).replace(',', '.'))
    except ValueError:
        return None
    u = m.group(2).lower()
    if u in ('lt', 'l'): n, u = n * 1000, 'ml'
    elif u == 'kg': n, u = n * 1000, 'g'
    elif u == 'gr': u = 'g'
    return (int(n) if n == int(n) else n, u)


def _produtos(o):
    if isinstance(o, list):
        for x in o:
            yield from _produtos(x)
    elif isinstance(o, dict):
        t = o.get('@type')
        if t == 'Product' or (isinstance(t, list) and 'Product' in t):
            yield o
        yield from _produtos(o.get('@graph', []))


def _preco(of):
    try:
        x = float(str(of['price']).replace(',', '.'))
    except (TypeError, KeyError, ValueError):
        return None
    return x if math.isfinite(x) and x > 0 else None


def _emb_pagina(html, p):
    # primeiro onde o produto se descreve; só depois a página toda (pode ter "relacionados")
    fontes = [p.get('name'), p.get('description')] if p else []
    fontes += re.findall(r'<(?:h1|title)[^>]*>(.*?)</(?:h1|title)>', html, re.S | re.I)
    for t in fontes:
        e = embalagem(t if isinstance(t, str) else '')
        if e:
            return e
    return embalagem(html)


def ler_pagina(html):
    r = {'preco': None, 'validoAte': None, 'nome': None, 'emb': None}
    prod = None
    for b in _LD.findall(html):
        try:
            d = json.loads(b)
        except ValueError:
            continue
        for p in _produtos(d):
            of = p.get('offers')
            if isinstance(of, list): of = of[0] if of else None
            preco = _preco(of) if isinstance(of, dict) else None
            if preco is None:
                continue
            r.update(preco=preco, validoAte=of.get('priceValidUntil'), nome=p.get('name'))
            prod = p
            break
        if prod:
            break
    r['emb'] = _emb_pagina(html, prod)
    return r


def obter(url):
    try:
        rq = urllib.request.Request(url, headers={'User-Agent': UA})
        with urllib.request.urlopen(rq, timeout=30) as f:
            return f.read().decode('utf-8', 'replace')
    except Exception:
        return None


def atualizar(produtos, anteriores, obter=obter, pausa=3):
    ant = (anteriores or {}).get('produtos', {})
    out = {}
    for i, (pid, p) in enumerate(produtos.items()):
        if i and pausa:
            time.sleep(pausa)
        html = obter(p['url'])
        r = ler_pagina(html) if html else {'preco': None}
        if r['preco'] is not None:
            out[pid] = {'preco': r['preco'], 'url': p['url'], 'validoAte': r['validoAte'], 'ok': True}
        else:
            a = ant.get(pid, {})
            out[pid] = {'preco': a.get('preco'), 'url': p['url'], 'validoAte': a.get('validoAte'), 'ok': False}
    return {'atualizado': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'produtos': out}


def main():
    with open(os.path.join(QUI, 'produtos.json'), encoding='utf-8') as f:
        prods = json.load(f)
    try:
        with open(os.path.join(QUI, 'precos.json'), encoding='utf-8') as f:
            ant = json.load(f)
    except (OSError, ValueError):
        ant = {}
    novo = atualizar(prods, ant)
    dest = os.path.join(QUI, 'precos.json')
    with open(dest + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(novo, f, ensure_ascii=False, indent=1)
    os.replace(dest + '.tmp', dest)
    falhas = [k for k, v in novo['produtos'].items() if not v['ok']]
    print(f"{len(prods) - len(falhas)}/{len(prods)} ok; falhas: {falhas}")
    sys.exit(1 if len(falhas) == len(prods) else 0)


if __name__ == '__main__':
    main()
