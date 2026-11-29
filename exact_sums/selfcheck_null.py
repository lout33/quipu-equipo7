import os, sys, json, random, collections, time
sys.path.insert(0, os.path.dirname(__file__))
import qlib
import selfcheck_scan as SC
ROOT = qlib.ROOT
sheets = qlib.load()
scan = {r['key']: r for r in json.load(open(os.path.join(os.path.dirname(__file__), 'out', 'selfcheck_scan.json')))}
results_path = ROOT + '/engine/out/audit_results_v4.json'
results = json.load(open(results_path)) if os.path.exists(results_path) else {}
ranked = results.get('bipartite_all_ranked', [])

def candidate_eval(vals, rec):
    exact = testable = 0
    details = []
    u = rec['unit']
    for si, body in enumerate(rec['body']):
        units = body['units']
        for j in range(u):
            hv = vals[si*u+j]
            if hv is None: continue
            col = [vals[st+j] for st in units]
            if any(x is None for x in col): continue
            testable += 1
            ok = hv == sum(col)
            exact += int(ok)
            details.append((si+1, j+1, hv, sum(col), ok))
    return exact, testable, details

for key in ('QU0131/KH0134', 'QU0168/KH0172'):
    s = sheets[key]; rec = scan[key]
    print('\n' + qlib.layout(s, maxlen=400))
    print('scan details', json.dumps(rec['details'], ensure_ascii=False))
    ex, te, det = candidate_eval(s['vals'], rec)
    print('observed fixed layout', ex, te, det)
    for i, e in enumerate(ranked):
        if e['codigo_qu'] == s['qu']:
            print('engine rank', i+1, json.dumps(e, ensure_ascii=False))
    body_idx = sorted({st+j for b in rec['body'] for st in b['units'] for j in range(rec['unit']) if s['vals'][st+j] is not None})
    rng = random.Random(20261129)
    N = 200000
    dist = collections.Counter()
    base = list(s['vals']); vals = [base[i] for i in body_idx]
    for _ in range(N):
        rng.shuffle(vals)
        w = list(base)
        for i, x in zip(body_idx, vals): w[i] = x
        ex0, te0, _ = candidate_eval(w, rec)
        dist[ex0] += 1
    print('fixed-layout null N', N, 'body positions', len(body_idx), 'distribution', sorted(dist.items()), 'p>=obs', (sum(c for k,c in dist.items() if k >= ex)+1)/(N+1))

    # Full-search null: values may move between header and body; broken/missing positions stay missing.
    eligible = []
    pos = 0
    for z in s['gs']:
        if not (z == 1 and s['vals'][pos] is None):
            eligible.extend(range(pos, pos+z))
        pos += z
    val_pos = [i for i in eligible if base[i] is not None]
    vals2 = [base[i] for i in val_pos]
    M = 20000
    dist2 = collections.Counter(); t0 = time.time()
    for it in range(M):
        rng.shuffle(vals2)
        w = list(base)
        for i, x in zip(val_pos, vals2): w[i] = x
        b = SC.scan(dict(vals=w, gs=s['gs'], n=s['n']))
        dist2[b['exact'] if b else 0] += 1
    print('full-search null N', M, 'seconds', round(time.time()-t0,1), 'distribution', sorted(dist2.items()), 'p>=obs', (sum(c for k,c in dist2.items() if k >= ex)+1)/(M+1))
