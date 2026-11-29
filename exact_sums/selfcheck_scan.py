import os, sys, json, time, math
sys.path.insert(0, os.path.dirname(__file__))
import qlib

OUT = os.path.join(os.path.dirname(__file__), 'out', 'selfcheck_scan.json')

def reverse_sheet(s):
    return dict(vals=list(reversed(s['vals'])), gs=list(reversed(s['gs'])), n=s['n'])

def prep(s):
    gs = s['gs']; starts = [0]
    for z in gs[:-1]: starts.append(starts[-1] + z)
    n = s['n']; G = len(gs)
    nxt = {}
    for u in range(2, 13):
        arr = [None] * (G + 1)
        for g in range(G):
            acc = 0; h = g
            while h < G and acc < u:
                acc += gs[h]; h += 1
            if acc == u: arr[g] = h
        nxt[u] = arr
    return starts, nxt

def scan(s, keep_best=True, max_candidates=50000):
    vals = s['vals']; n = s['n']; gs = s['gs']; G = len(gs)
    starts, nxt = prep(s)
    best = None; n_cand = 0; stopped = False

    def consider(snum, u, prefix_g, sections):
        nonlocal best, n_cand
        n_cand += 1
        if n_cand > max_candidates:
            stopped = True; return
        exact = testable = total = 0
        details = []
        for si, (body_g, units) in enumerate(sections):
            hstart = si * u
            for j in range(u):
                hv = vals[hstart + j]
                if hv is None: continue
                total += 1
                col = [vals[st + j] for st in units]
                miss = col.count(None)
                sm = sum(x for x in col if x is not None)
                if miss == 0:
                    testable += 1
                    ok = (hv == sm)
                    exact += int(ok)
                    details.append(dict(section=si + 1, col=j + 1, header=hv, sum=sm, missing=0, exact=ok))
                else:
                    details.append(dict(section=si + 1, col=j + 1, header=hv, sum=sm, missing=miss, residual=hv - sm, exact=False))
        if testable == 0: return
        metric = (exact, exact / testable, testable, total, -snum, -u)
        if best is None or metric > best['metric']:
            best = dict(metric=metric, exact=exact, testable=testable, total=total, sections=snum,
                        unit=u, prefix_cords=snum * u, details=details,
                        body=[dict(start=starts[g], k=len(units), units=units) for g, units in sections])

    def parse_sections(si, snum, u, g, sections):
        if stopped: return
        if si == snum:
            if g == G: consider(snum, u, None, sections)
            return
        units = []
        h = g
        for k in range(1, 21):
            nh = nxt[u][h] if h is not None and h < G else None
            if nh is None: break
            units.append(starts[h]); h = nh
            if k < 3: continue
            if si == snum - 1:
                if h == G:
                    consider(snum, u, None, sections + [(g, list(units))])
            else:
                # one or more empty one-cord marker groups between sections
                m = h
                while m < G and gs[m] == 1 and all(v is None for v in vals[starts[m]:starts[m] + 1]):
                    m += 1
                    parse_sections(si + 1, snum, u, m, sections + [(g, list(units))])

    for snum in (1, 2, 3):
        for u in range(2, 13):
            # header: snum consecutive blocks of u cords, all aligned to whole groups
            g = 0
            ok = True
            for _ in range(snum):
                g = nxt[u][g] if g is not None and g < G else None
                if g is None: ok = False; break
            if not ok: continue
            parse_sections(0, snum, u, g, [])
            if stopped: break
        if stopped: break
    if best is not None:
        best['candidates'] = n_cand; best['stopped'] = stopped
    return best

def main():
    sheets = qlib.load()
    out = []
    t0 = time.time()
    for key, s in sheets.items():
        if s['n'] < 12 or s['n_val'] < 10 or len(s['gs']) < 4 or s['dallas']:
            continue
        for direction in ('forward', 'reverse'):
            ss = s if direction == 'forward' else reverse_sheet(s)
            b = scan(ss)
            if b and b['exact'] >= 3 and b['testable'] >= 4 and b['exact'] / b['testable'] >= 0.60:
                rec = dict(key=key, qu=s['qu'], kh=s['kh'], alias=s['alias'], proc=s['proc'],
                           n=s['n'], n_val=s['n_val'], groups=len(s['gs']), direction=direction,
                           t1=s['t1'], t2=s['t2'], **{k: v for k, v in b.items() if k != 'metric'})
                rec['metric'] = b['metric']
                out.append(rec)
    out.sort(key=lambda r: (r['exact'], r['exact'] / r['testable'], r['testable']), reverse=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(out, open(OUT, 'w'), ensure_ascii=False, indent=2)
    print('sheets scanned', len(sheets), 'hits', len(out), 'seconds', round(time.time() - t0, 1))
    for r in out[:40]:
        print(f"{r['key']} {r['alias']} {r['proc'] or '-'} dir={r['direction']} exact={r['exact']}/{r['testable']} totalcols={r['total']} sections={r['sections']} unit={r['unit']} prefix={r['prefix_cords']} n={r['n']} groups={r['groups']} body={[(x['start'], x['k']) for x in r['body']]}")
    print('saved', OUT)

if __name__ == '__main__':
    main()
