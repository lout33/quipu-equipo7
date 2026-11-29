import os, sqlite3, random, collections, json
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
con = sqlite3.connect(f'file:{ROOT}/data/quipus_hackathon.sqlite?mode=ro', uri=True)
con.row_factory = sqlite3.Row
rows = [dict(r) for r in con.execute("""SELECT posicion, grupo_ordinal, color, valor FROM reto_color_valor_posicion
  WHERE codigo_qu='QU0168' ORDER BY posicion, cuerda_uid""")]
v = [r['valor'] for r in rows]
# header cords (0-based index): sec1 header = 0..3 ; sec2 header = 4..7 ; body sec1 = 8..35 ; marker 36 ; body sec2 = 37..64
def ident(v):
    out = []
    for hdr, start in ((0, 8), (4, 37)):
        for i in range(4):
            col = [v[start + 4 * j + i] for j in range(7)]
            out.append((v[hdr + i], col))
    return out
obs = ident(v)
testable = [k for k, (h, col) in enumerate(obs) if all(x is not None for x in col)]
exact = [k for k in testable if obs[k][0] == sum(obs[k][1])]
print('testable identities', len(testable), 'exact', len(exact))
body_idx = [i for i in list(range(8, 36)) + list(range(37, 65)) if v[i] is not None]
print('recorded body values', len(body_idx), 'sum', sum(v[i] for i in body_idx))
rng = random.Random(20261129)
N = 200000
dist = collections.Counter()
vals = [v[i] for i in body_idx]
for _ in range(N):
    rng.shuffle(vals)
    w = list(v)
    for i, x in zip(body_idx, vals):
        w[i] = x
    o = ident(w)
    dist[sum(1 for k in testable if o[k][0] == sum(o[k][1]))] += 1
print('null distribution of exact identities among the 6 testable (N=%d):' % N, sorted(dist.items()))
# stricter null: shuffle only within each section's body (keeps section totals)
dist2 = collections.Counter()
s1 = [i for i in range(8, 36) if v[i] is not None]; s2 = [i for i in range(37, 65) if v[i] is not None]
for _ in range(N):
    w = list(v)
    for idx in (s1, s2):
        vv = [v[i] for i in idx]; rng.shuffle(vv)
        for i, x in zip(idx, vv): w[i] = x
    o = ident(w)
    dist2[sum(1 for k in testable if o[k][0] == sum(o[k][1]))] += 1
print('null within-section shuffle:', sorted(dist2.items()))
# strictest null: shuffle within section AND within colour-scheme rows kept (only permute which pair gets which value inside each column) is identity-preserving, so skip.
# engine view
results_path = ROOT + '/engine/out/audit_results_v4.json'
d = json.load(open(results_path)) if os.path.exists(results_path) else {}
fp = d.get('false_positive_case')
print('false_positive_case keys:', list(fp.keys()) if isinstance(fp, dict) else type(fp))
def slim(o, depth=0):
    if isinstance(o, dict):
        return {k: slim(x, depth + 1) for k, x in o.items() if k not in ('cords', 'specimen', 'rows', 'perm_scores')}
    if isinstance(o, list):
        return o if len(o) <= 12 else f'<list {len(o)}>'
    return o
print(json.dumps(slim(fp), ensure_ascii=False)[:3000])
for i, e in enumerate(d.get('bipartite_all_ranked', [])):
    if e.get('codigo_qu') == 'QU0168' or e.get('qu') == 'QU0168':
        print('rank', i + 1, json.dumps(slim(e), ensure_ascii=False)[:2500])
print('header share of recorded total: %.4f ; with 154 restored: %.4f' % (2000 / 3846, 2000 / 4000))
