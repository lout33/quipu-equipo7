"""Scratch audit helpers (not part of the project). Read-only on the corpus."""
import os, sys, sqlite3, json, statistics, math, random
from collections import defaultdict, Counter
sys.dont_write_bytecode = True
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
ENGINE_DIR = os.path.join(ROOT, 'engine')
sys.path.insert(0, ENGINE_DIR)
import analyze_quipu as E


def load():
    con = sqlite3.connect(f'file:{ROOT}/data/quipus_hackathon.sqlite?mode=ro', uri=True)
    con.row_factory = sqlite3.Row
    Q = {r['codigo_qu']: dict(r) for r in con.execute('select * from quipus')}
    sheets = defaultdict(list)
    for r in con.execute("""SELECT r.codigo_qu, r.codigo_kh, r.alias, r.cuerda_uid, r.posicion, r.posicion_cm,
           r.grupo_uid, r.grupo_ordinal, r.grupo_inicio_cm, r.longitud_cm,
           r.color, r.estado_color, r.valor, r.estado_valor, r.fuente, r.n_nudos
        FROM reto_color_valor_posicion r
        ORDER BY r.codigo_qu, r.codigo_kh, r.posicion, r.cuerda_uid"""):
        sheets[(r['codigo_qu'], r['codigo_kh'])].append(dict(r))
    out = {}
    for (qu, kh), rows in sorted(sheets.items()):
        vals, cols, gs, gf = E.extract_sheet_arrays(rows)
        n = len(rows)
        n_val = sum(v is not None for v in vals)
        n_col = sum(c is not None for c in cols)
        tot = sum(v for v in vals if v is not None)
        dallas = kh in E.KNOWN_OKR_ANOMALY_KHS
        t1 = not (dallas or n < 12 or n_val < 10 or n_val / n < 0.70 or n_col / n < 0.70 or tot < 100 or len(gs) < 2)
        t2 = (not t1) and (not dallas) and n >= 12 and len(gs) >= 2 and n_col / n >= 0.70
        gstarts, pos = [], 0
        for sz in gs:
            gstarts.append(rows[pos]['grupo_inicio_cm'])
            pos += sz
        q = Q.get(qu, {})
        out[f'{qu}/{kh}'] = dict(qu=qu, kh=kh, rows=rows, vals=vals, cols=cols, gs=gs, gf=gf, n=n, n_val=n_val,
                                 n_col=n_col, tot=tot, dallas=dallas, t1=t1, t2=t2, gstarts=gstarts,
                                 alias=rows[0]['alias'], cat=E.cataloger_prefix(rows[0]['alias']),
                                 museo=q.get('museo'), proc=q.get('procedencia'))
    return out


def groups(s):
    """Yield (index, start, size, vals, cols, start_cm) per physical group."""
    pos = 0
    for gi, sz in enumerate(s['gs']):
        yield gi, pos, sz, s['vals'][pos:pos + sz], s['cols'][pos:pos + sz], s['gstarts'][gi]
        pos += sz


def layout(s, maxlen=230):
    tot = s['tot'] or 1
    head = (f"=== {s['qu']}/{s['kh']} {s['alias']} | {s['proc'] or 'sin procedencia'} | {s['n']} cords, "
            f"{s['n_val']} valued, {len(s['gs'])} groups, total={s['tot']} | t1={int(s['t1'])} t2={int(s['t2'])}")
    out, prev = [head], None
    for gi, pos, sz, vals, cols, st in groups(s):
        gap = (st - prev) if (st is not None and prev is not None) else None
        sm = sum(v for v in vals if v is not None)
        cords = ' '.join(f"{c or '?'}:{v if v is not None else '-'}" for c, v in zip(cols, vals))
        if len(cords) > maxlen:
            cords = cords[:maxlen] + ' ...'
        gtxt = f"{gap:+6.1f}" if gap is not None else '     -'
        stxt = f"{st:6.1f}" if st is not None else '     ?'
        out.append(f"  g{gi + 1:<3d} @{stxt}cm gap={gtxt} n={sz:<3d} sum={sm:<7d} ({100 * sm / tot:5.1f}%) | {cords}")
        prev = st
    return '\n'.join(out)
