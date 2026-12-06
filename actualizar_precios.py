#!/usr/bin/env python3
"""Descarga el ultimo precio de cierre de cada valor y lo guarda en precios.json.
Primero prueba con Yahoo Finance y, si falla, con Stooq. Si ninguna responde,
conserva el precio anterior y lo marca como obsoleto. No inventa ningun precio."""
import datetime
import json
import sys
import time
import urllib.parse
import urllib.request

RUTA = 'precios.json'
UA = 'Mozilla/5.0 (compatible; panel-cartera/1.0)'

# clave del panel: (simbolo Yahoo, simbolo Stooq, moneda esperada)
VALORES = {
    'ADBE': ('ADBE', 'adbe.us', 'USD'),
    'BKNG': ('BKNG', 'bkng.us', 'USD'),
    'UBER': ('UBER', 'uber.us', 'USD'),
    'MELI': ('MELI', 'meli.us', 'USD'),
    'NFLX': ('NFLX', 'nflx.us', 'USD'),
    'MSFT': ('MSFT', 'msft.us', 'USD'),
    'GOOGL': ('GOOGL', 'googl.us', 'USD'),
    'MU': ('MU', 'mu.us', 'USD'),
    'SMCI': ('SMCI', 'smci.us', 'USD'),
    'PDD': ('PDD', 'pdd.us', 'USD'),
    'NVDA': ('NVDA', 'nvda.us', 'USD'),
    'PYPL': ('PYPL', 'pypl.us', 'USD'),
    'NVO': ('NVO', 'nvo.us', 'USD'),
    'AMP': ('AMP.MC', 'amp.es', 'EUR'),
    'OHLA': ('OHLA.MC', 'ohla.es', 'EUR'),
    'NXT': ('NXT.MC', 'nxt.es', 'EUR'),
    'DMX': ('DMX.V', None, 'CAD'),
}


def get(url, intentos=3):
    ultimo = None
    for i in range(intentos):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': '*/*'})
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.read().decode('utf-8', 'replace')
        except Exception as e:  # noqa: BLE001
            ultimo = e
            time.sleep(2 * (i + 1))
    raise ultimo


def yahoo(simbolo):
    url = ('https://query1.finance.yahoo.com/v8/finance/chart/'
           + urllib.parse.quote(simbolo) + '?range=10d&interval=1d')
    res = json.loads(get(url))['chart']['result'][0]
    meta = res['meta']
    pares = [(t, c) for t, c in zip(res['timestamp'], res['indicators']['quote'][0]['close']) if c is not None]
    t, c = pares[-1]
    fecha = datetime.datetime.fromtimestamp(t + meta.get('gmtoffset', 0), datetime.timezone.utc).date().isoformat()
    return {'p': round(float(c), 4), 'fecha': fecha, 'moneda': meta.get('currency'), 'fuente': 'Yahoo Finance'}


def stooq(simbolo, moneda):
    filas = get('https://stooq.com/q/l/?s=' + urllib.parse.quote(simbolo) + '&f=sd2c&h&e=csv').strip().splitlines()
    campos = filas[1].split(',')
    if len(campos) < 3 or campos[2] in ('N/D', ''):
        raise ValueError('sin datos')
    return {'p': round(float(campos[2]), 4), 'fecha': campos[1], 'moneda': moneda,
            'fuente': 'Stooq (la moneda es la esperada, no la confirma la fuente)'}


def main():
    try:
        previo = json.load(open(RUTA, encoding='utf-8')).get('precios', {})
    except Exception:  # noqa: BLE001
        previo = {}
    nuevo, errores = {}, []
    for k, (ys, ss, mon) in VALORES.items():
        dato, causa = None, []
        for nombre, f in (('Yahoo', lambda: yahoo(ys)), ('Stooq', lambda: stooq(ss, mon) if ss else (_ for _ in ()).throw(ValueError('sin simbolo')))):
            try:
                dato = f()
                break
            except Exception as e:  # noqa: BLE001
                causa.append(nombre + ': ' + str(e)[:80])
        if dato:
            nuevo[k] = dato
        else:
            old = dict(previo.get(k, {}))
            if old:
                old['obsoleto'] = True
                nuevo[k] = old
            errores.append(k + ' -> ' + ' | '.join(causa))
    if len(errores) == len(VALORES):
        print('No se ha podido descargar ningun precio; no se modifica ' + RUTA)
        print('\n'.join(errores))
        sys.exit(1)
    salida = {'actualizado': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC'),
              'precios': nuevo, 'errores': errores}
    with open(RUTA, 'w', encoding='utf-8') as f:
        json.dump(salida, f, ensure_ascii=False, indent=1, sort_keys=True)
    print(str(len(VALORES) - len(errores)) + ' de ' + str(len(VALORES)) + ' precios actualizados')
    for e in errores:
        print('FALLO ' + e)


if __name__ == '__main__':
    main()
