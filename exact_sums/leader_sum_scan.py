"""Scan for groups whose first (or last) cord equals the sum of the other cords of the group.

Read-only on the official SQLite. Standard library only. Deterministic (seed 20261129).
Usage, from the repo root:  python3 exact_sums/leader_sum_scan.py [N_null]
Writes out/leader_sum_scan.json (counts and p-values only, no cord-level data).
"""
import json, math, os, random, sys
from collections import Counter

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import qlib

SEED = 20261129
MIN_SUM = 10    # the head cord must be worth at least this much
MIN_SIZE = 3    # a head plus at least two addends
MIN_EXACT = 3   # sheets reported and tested against the nulls


def identities(vals, gs, mode, min_sum=MIN_SUM):
    """Yield (head, rest) for every fully valued group that can be tested in this mode."""
    pos = 0
    for sz in gs:
        g = vals[pos:pos + sz]
        pos += sz
        if sz < MIN_SIZE or any(v is None for v in g):
            continue
        head, rest = (g[0], g[1:]) if mode == 'leader' else (g[-1], g[:-1])
        if head >= min_sum:
            yield head, rest


def stat(vals, gs, min_sum=MIN_SUM):
    """Best of both reading modes: (exact identities, testable groups, mode)."""
    best = None
    for mode in ('leader', 'trailer'):
        ids = list(identities(vals, gs, mode, min_sum))
        ex = sum(1 for h, r in ids if h == sum(r))
        if best is None or ex > best[0]:
            best = (ex, len(ids), mode)
    return best


def null_full(s, obs, n, rng):
    """Shuffle every recorded value of the sheet and repeat the whole search each time."""
    idx = [i for i, v in enumerate(s['vals']) if v is not None]
    pool = [s['vals'][i] for i in idx]
    dist = Counter()
    for _ in range(n):
        rng.shuffle(pool)
        v = list(s['vals'])
        for i, x in zip(idx, pool):
            v[i] = x
        dist[stat(v, s['gs'])[0]] += 1
    return dist, (1 + sum(c for k, c in dist.items() if k >= obs)) / (n + 1)


def null_heads(s, mode, obs, n, rng):
    """Keep every group's addends; hand the head cords out to the groups at random."""
    ids = list(identities(s['vals'], s['gs'], mode))
    heads = [h for h, _ in ids]
    sums = [sum(r) for _, r in ids]
    dist = Counter()
    for _ in range(n):
        rng.shuffle(heads)
        dist[sum(1 for h, t in zip(heads, sums) if h == t)] += 1
    return dist, (1 + sum(c for k, c in dist.items() if k >= obs)) / (n + 1)


def hyper_tail(N, K, n, k):
    return sum(math.comb(K, i) * math.comb(N - K, n - i) for i in range(k, min(K, n) + 1)) / math.comb(N, n)


def engine_view():
    path = os.path.join(qlib.ROOT, 'engine', 'out', 'audit_results_v4.json')
    if not os.path.exists(path):
        return {}
    J = json.load(open(path))
    return {f"{r['codigo_qu']}/{r['codigo_kh']}": r for r in J['bipartite_all_ranked']}


def main():
    n_null = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
    S = qlib.load()
    elig = {k: s for k, s in S.items() if not s['dallas'] and s['n'] >= 12 and s['n_val'] >= 10}
    rows = []
    for k, s in elig.items():
        ex, te, mode = stat(s['vals'], s['gs'])
        rows.append((ex, te, mode, k))
    rows.sort(key=lambda r: (-r[0], r[3]))
    flagged = [r for r in rows if r[0] >= MIN_EXACT]
    eng = engine_view()
    rng = random.Random(SEED)
    out = []
    print(f"eligible sheets: {len(elig)} | with >= {MIN_EXACT} exact identities: {len(flagged)} | with exactly 2: {sum(1 for r in rows if r[0] == 2)}")
    for ex, te, mode, k in flagged:
        s = elig[k]
        d_full, p_full = null_full(s, ex, n_null, rng)
        d_head, p_head = null_heads(s, mode, ex, n_null, rng)
        exact_groups = [(h, r) for h, r in identities(s['vals'], s['gs'], mode) if h == sum(r)]
        addends = Counter(v for _, r in exact_groups for v in r)
        fixed, fixed_n = addends.most_common(1)[0]
        e = eng.get(k)
        row = dict(sheet=k, alias=s['alias'], procedencia=s['proc'], n_cords=s['n'], n_groups=len(s['gs']),
                   exact=ex, testable=te, mode=mode, p_full_search=p_full, null_full_max=max(d_full),
                   p_head_reassign=p_head, null_head_max=max(d_head),
                   most_common_addend=fixed, exact_groups_with_it=fixed_n,
                   engine_rank_171=e['rank'] if e else None, engine_perm_p=(e.get('perm_p_1000') if e else None))
        out.append(row)
        print(f"{k:15s} {str(s['alias']):8s} {str(s['proc']):10s} exact={ex}/{te} {mode:7s} "
              f"full-search null: max {max(d_full)}, p={p_full:.6f} | head-reassign null: max {max(d_head)}, p={p_head:.6f} | "
              f"addend {fixed} in {fixed_n} of {ex} exact groups | engine: "
              + (f"#{e['rank']}/171, p={e.get('perm_p_1000')}" if e else 'not in the 171'))
    provs = Counter((s['proc'] or 'sin procedencia') for s in elig.values())
    fl_prov = Counter((elig[r[3]]['proc'] or 'sin procedencia') for r in flagged)
    top_prov, k_top = fl_prov.most_common(1)[0]
    p_h = hyper_tail(len(elig), provs[top_prov], len(flagged), k_top)
    print(f"provenance of flagged sheets: {dict(fl_prov)} | {top_prov}: {provs[top_prov]} of {len(elig)} eligible | hypergeometric p = {p_h:.3g}")
    print('near misses (exactly 2):', [(r[3], elig[r[3]]['alias'], elig[r[3]]['proc'], f"{r[0]}/{r[1]}") for r in rows if r[0] == 2])
    robust = {}
    for ms in (1, 20, 50):
        fl = [(k, stat(s['vals'], s['gs'], ms)) for k, s in elig.items()]
        fl = [(k, st) for k, st in fl if st[0] >= MIN_EXACT]
        robust[ms] = dict(Counter((elig[k]['proc'] or 'sin procedencia') for k, _ in fl))
        print(f"robustness, head >= {ms}: flagged {len(fl)} -> {robust[ms]}")
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    with open(os.path.join(HERE, 'out', 'leader_sum_scan.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(seed=SEED, n_null=n_null, min_sum=MIN_SUM, min_size=MIN_SIZE, min_exact=MIN_EXACT,
                       eligible=len(elig), flagged=out, provenance_flagged=dict(fl_prov),
                       provenance_eligible_top=top_prov, provenance_eligible_count=provs[top_prov],
                       hypergeometric_p=p_h, robustness_by_min_sum=robust), f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
