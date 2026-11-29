import os, sqlite3, random, collections
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
con = sqlite3.connect(f'file:{ROOT}/data/quipus_hackathon.sqlite?mode=ro', uri=True)
con.row_factory = sqlite3.Row
rows = [dict(r) for r in con.execute("""SELECT posicion, grupo_ordinal, grupo_inicio_cm, color, valor, estado_valor, longitud_cm, n_nudos, incidencias_json, fuente, nivel, alias, codigo_kh
  FROM reto_color_valor_posicion WHERE codigo_qu='QU0168' ORDER BY posicion, cuerda_uid""")]
print(len(rows), 'cords', rows[0]['alias'], rows[0]['codigo_kh'], 'niveles', set(r['nivel'] for r in rows), 'fuente', set(r['fuente'] for r in rows))
q = dict(con.execute("select * from quipus where codigo_qu='QU0168'").fetchone())
print({k: q[k] for k in q if q[k] not in (None, '')})
G = collections.OrderedDict()
for r in rows:
    G.setdefault(r['grupo_ordinal'], []).append(r)
for g, rs in G.items():
    print(f"g{g:<3} @{rs[0]['grupo_inicio_cm']}cm n={len(rs)} | " + ' ; '.join(f"p{r['posicion']} {r['color']} v={r['valor']} L={r['longitud_cm']} k={r['n_nudos']} {r['estado_valor'] if r['valor'] is None else ''}" for r in rs))
gl = list(G.values())
head1, head2a, head2b = gl[0], gl[1], gl[2]
sec1 = gl[3:17]; sep = gl[17]; sec2 = gl[18:32]
print('sep', [(r['color'], r['valor'], r['longitud_cm'], r['incidencias_json']) for r in sep])
def cols(sec):
    A = sec[0::2]; B = sec[1::2]
    return A, B
def colsum(gs, i):
    vals = [g[i]['valor'] for g in gs]
    return sum(v for v in vals if v is not None), sum(v is None for v in vals), vals
for name, sec, hdr in (('sec1', sec1, [head1[0], head1[1], head1[2], head1[3]]), ('sec2', sec2, [head2a[0], head2a[1], head2b[0], head2b[1]])):
    A, B = cols(sec)
    print(name, 'schemeA colours', collections.Counter((g[0]['color'], g[1]['color']) for g in A), 'schemeB colours', collections.Counter((g[0]['color'], g[1]['color']) for g in B))
    for label, gs, i, h in (('A-first', A, 0, hdr[0]), ('A-second', A, 1, hdr[1]), ('B-first', B, 0, hdr[2]), ('B-second', B, 1, hdr[3])):
        s, miss, vals = colsum(gs, i)
        print(f"  {name} {label}: header={h['valor']} ({h['color']}) body_sum={s} missing={miss} diff={h['valor'] - s} vals={vals}")
tot = sum(r['valor'] for r in rows if r['valor'] is not None)
print('recorded total', tot, 'header total', sum(r['valor'] for g in gl[:3] for r in g), 'body total', sum(r['valor'] for g in gl[3:] for r in g if r['valor'] is not None))
