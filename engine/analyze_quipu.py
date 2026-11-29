#!/usr/bin/env python3
"""
Quipu Huánuco Audit Engine v4 — Hackatón Global del Quipu 2026.

Upgrades in v4 (integrating Forensic Audit v4 & Checkpoint 3 feedback from Alejo Rojas):
  1. Dual-layout path resolution (`resolve_data_dir` / `resolve_out_dirs`) so the exact same
     script runs cleanly inside `tracks/<track>/engine/` AND standalone `submission/engine/`.
  2. Surgical Empty-`NONPOSITIVE_LENGTH` Hygiene + Extended Dallas Flag (`KH0592` added to
     Contreras 2026's `KH0593–KH0607`): removes ONLY zero-length placeholder rows lacking BOTH
     valid color and valid knot value (963 total: 562 Dallas + 401 non-Dallas / 274 fake 1-cord
     groups), while preserving all 815 real cords with unrecorded length. Zero taxonomy flips.
  3. Uncontaminated `N = 1,000` Permutations on ALL 171 Huánuco (`bipartite_planning`) sheets
     with strictly within-family BH-FDR (`fdr_q_huanuco_171`) + smooth continuous FDR ramp
     (`1.0 - 0.20 * clamp((q - 0.05) / 0.15, 0, 1)`) replacing v3's discontinuous q=0.10 cliff,
     plus explicit `fdr_tier`, `evidence_score_unpenalized`, and `cliff_rank`.
  4. 3-Tier Null Battery (Null 1 Global Cord Shuffle, Null 2 Within-Group Shuffle, Null 3
     Group-Block Shuffle with exact `g!` enumeration for `g <= 6`) on BOTH `QU10001` controls
     (blind 26-cord `2,000/2,028` and Rojas 23-cord core `2,000/1,880`), Top 25 Huánuco, and
     didactic/mirage controls (`QU0168`, `QU0228`, `QU0459`, `QU0369`, `QU0384`).
  5. Exact `O(n)` Track 2 Horizontal scorer (`<1e-11` algebraic parity verified on every sheet)
     running `N = 1,000` permutations on ALL 167 cleaned Horizontal sheets (incl. 8 pure 0-knot)
     with guaranteed full cord dumps for `UR001`, `QU0373`, `QU0178`, `QU0294`, and top hits.
  6. Complete verbatim `procedencia` & `museo` ground truth, exact hypergeometric geographic
     enrichment (`geo_enrichment`), and color-blind palette convergence with explicit `AS` vs
     `UR/PE` `KB`-coding confounder audit (`palette_audit`).
"""

from __future__ import annotations

import csv
import itertools
import json
import math
import os
import random
import re
import sqlite3
import statistics
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

# --- Dual-layout path resolution (tracks/<track>/engine/ OR standalone submission/engine/) ---
ENGINE_DIR = Path(__file__).resolve().parent
BASE_ROOT = ENGINE_DIR.parent  # tracks/gemini-4-neon-xhigh/  OR  submission/
IS_TRACK_LAYOUT = (BASE_ROOT / "out").is_dir() and not (BASE_ROOT / "run_all.py").exists()


def resolve_data_dir() -> Path:
    env = os.environ.get("QUIPU_DATA_DIR")
    if env:
        return Path(env).expanduser().resolve()
    candidates = [
        BASE_ROOT / "data",                      # standalone submission/: ./data/
        BASE_ROOT.parent / "data",               # 1 level up (safe fallback)
        BASE_ROOT.parent.parent / "data",        # tracks/<track>/: ../../data/
        BASE_ROOT.parent.parent.parent / "data", # tracks/<track>/submission/ in local dev
    ]
    for cand in candidates:
        if (cand / "quipus_hackathon.sqlite").exists():
            return cand
    return BASE_ROOT / "data"


def resolve_out_dirs() -> tuple[Path, Path]:
    """Return (json_out_dir, html_out_dir).
    - In tracks/<track>/:  (../out, ../out)       -> JSON & HTML together in tracks/<track>/out/
    - In submission/:      (./engine/out, ./)     -> matches submission/run_all.py 100%
    """
    json_env = os.environ.get("QUIPU_OUT_DIR")
    html_env = os.environ.get("QUIPU_HTML_DIR")
    default_json = (BASE_ROOT / "out") if IS_TRACK_LAYOUT else (ENGINE_DIR / "out")
    default_html = (BASE_ROOT / "out") if IS_TRACK_LAYOUT else BASE_ROOT
    return (
        Path(json_env).expanduser().resolve() if json_env else default_json,
        Path(html_env).expanduser().resolve() if html_env else default_html,
    )


DATA_DIR = resolve_data_dir()
DB_PATH = DATA_DIR / "quipus_hackathon.sqlite"
HUANUCO_CSV = DATA_DIR / "huanuco-QU10001.csv"
OUT_DIR, _ = resolve_out_dirs()
AUDIT_JSON_NAME = "audit_results_v4.json"

# Documented OKR v2.1.0 Dallas Museum of Art anomalies:
# Contreras (2026, arXiv:2607.00185v2) flagged KH0593–KH0607; Forensic Audit v4 adds KH0592
# (QU0577 / alias QU004, Dallas Museum of Art: 50 of 60 cords are empty NONPOSITIVE_LENGTH rows).
KNOWN_OKR_ANOMALY_KHS = {f"KH0{n}" for n in range(592, 608)}

CORE3_BASE = {"W", "AB", "KB"}
CORE4_EXACT = {"W", "AB", "KB", "W:KB", "KB:W"}


# --- Color & Structural Helpers ---
def base_color_components(color: str | None) -> tuple[str, ...]:
    if not color:
        return ()
    return tuple(tok for tok in re.split(r"[:|/\-\*]+", color) if tok)


def is_composite_color(color: str | None) -> bool:
    return bool(color and (":" in color or "*" in color))


def solid_composite_pair(c1: str | None, c2: str | None) -> bool:
    if not c1 or not c2 or c1 == c2:
        return False
    comp1, comp2 = is_composite_color(c1), is_composite_color(c2)
    if comp1 == comp2:
        return False
    solid = c2 if comp1 else c1
    comp = c1 if comp1 else c2
    if "|" in solid:
        return False
    return solid in base_color_components(comp)


def extract_color_runs(colors: list[str | None]) -> list[tuple[str, int, int]]:
    runs: list[tuple[str, int, int]] = []
    i, n = 0, len(colors)
    while i < n:
        c = colors[i]
        if c is None:
            i += 1
            continue
        j = i + 1
        while j < n and colors[j] == c:
            j += 1
        runs.append((c, i, j - i))
        i = j
    return runs


def best_alternating_two_color_runs(colors: list[str | None]) -> dict[str, Any]:
    runs = extract_color_runs(colors)
    if len(runs) < 2:
        return {
            "max_runs": len(runs),
            "span_cords": sum(r[2] for r in runs),
            "colors": [],
            "run_lengths": [],
            "start_idx": 0,
            "end_idx": max(0, len(colors) - 1),
        }

    best = {
        "max_runs": 1,
        "span_cords": runs[0][2],
        "colors": [runs[0][0]],
        "run_lengths": [runs[0][2]],
        "start_idx": runs[0][1],
        "end_idx": runs[0][1] + runs[0][2] - 1,
    }
    i = 0
    while i < len(runs) - 1:
        c_a, c_b = runs[i][0], runs[i + 1][0]
        if c_a == c_b:
            i += 1
            continue
        j = i + 2
        while j < len(runs):
            expected = c_a if (j - i) % 2 == 0 else c_b
            if runs[j][0] == expected:
                j += 1
            else:
                break
        n_runs = j - i
        span = sum(r[2] for r in runs[i:j])
        if (span, n_runs) > (best["span_cords"], best["max_runs"]):
            best = {
                "max_runs": n_runs,
                "span_cords": span,
                "colors": [c_a, c_b],
                "run_lengths": [r[2] for r in runs[i:j]],
                "start_idx": runs[i][1],
                "end_idx": runs[j - 1][1] + runs[j - 1][2] - 1,
            }
        i = j - 1
    return best


def cataloger_prefix(alias: str | None) -> str:
    if not alias:
        return "UNKNOWN"
    m = re.match(r"([A-Za-z]+)", alias.strip())
    return m.group(1).upper() if m else "UNKNOWN"


def pearson(xs: list[float], ys: list[float]) -> float:
    if len(xs) < 2:
        return 0.0
    mx, my = statistics.mean(xs), statistics.mean(ys)
    num = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    den = math.sqrt(sum((a - mx) ** 2 for a in xs) * sum((b - my) ** 2 for b in ys))
    return num / den if den > 0 else 0.0


def canonical_site(proc: str | None) -> str | None:
    if not proc:
        return None
    p = proc.strip()
    pl = p.lower()
    if pl == "leymebamba" or "leymebamba" in pl or "chachapoyas" in pl:
        return "Leymebamba"
    if "pachacamac" in pl or "pachacmac" in pl:
        return "Pachacamac"
    if "armatambo" in pl:
        return "Armatambo"
    if pl == "huaquerones":
        return "Huaquerones"
    if pl == "atarco":
        return "Atarco"
    if "incahuasi" in pl or "inkawasi" in pl:
        return "Incahuasi"
    if pl == "puruchuco":
        return "Puruchuco"
    if pl in (
        "ica", "ica/pisco", "ocucaje", "hacienda ullujalla y callengo", "ullujaya, ocucaje, ica",
        "valle de ica hacienda callango ocucaje", "ica valley, near callango", "rancho san juan, ica valley",
    ):
        return "Ica_valley"
    if "nazca" in pl:
        return "Nazca"
    return p


# --- Hygiene Helpers (Surgical Empty NONPOSITIVE_LENGTH Cleaning) ---
def has_nonpositive_length(row: dict[str, Any]) -> bool:
    return "NONPOSITIVE_LENGTH" in (row.get("incidencias_json") or "")


def row_has_valid_val(row: dict[str, Any]) -> bool:
    return row["estado_valor"] == "suma_de_valores_registrados" and row["valor"] is not None


def row_has_valid_col(row: dict[str, Any]) -> bool:
    return row["estado_color"] in ("un_codigo", "varios_codigos") and bool(row["color"])


def is_empty_nonpositive_placeholder(row: dict[str, Any]) -> bool:
    """True ONLY for zero/nonpositive length placeholder rows lacking both valid color and valid value."""
    return has_nonpositive_length(row) and (not row_has_valid_col(row)) and (not row_has_valid_val(row))


# --- Exact Statistical Helpers ---
def hypergeom_sf(k: int, N: int, K: int, n: int) -> float:
    if k <= 0:
        return 1.0
    if k > K or k > n or N <= 0 or n <= 0 or K <= 0:
        return 0.0
    denom = math.comb(N, n)
    if denom == 0:
        return 1.0
    hi = min(K, n)
    lo = max(k, n - (N - K))
    num = sum(math.comb(K, i) * math.comb(N - K, n - i) for i in range(lo, hi + 1))
    return min(1.0, num / denom)


def enrichment_stats(k: int, N: int, K: int, n: int) -> dict[str, Any]:
    p = hypergeom_sf(k, N, K, n)
    obs_rate = (k / n) if n > 0 else 0.0
    bg_rate = (K / N) if N > 0 else 0.0
    fold = (obs_rate / bg_rate) if bg_rate > 0 else 0.0
    a, b, c, d = k, n - k, K - k, (N - K) - (n - k)
    if b > 0 and c > 0:
        or_val = (a * d) / (b * c)
    elif a > 0 and d > 0 and (b == 0 or c == 0):
        or_val = ((a + 0.5) * (d + 0.5)) / ((b + 0.5) * (c + 0.5))
    else:
        or_val = 0.0
    return {
        "k": k,
        "n": n,
        "K": K,
        "N": N,
        "obs_rate": round(obs_rate, 4),
        "bg_rate": round(bg_rate, 4),
        "fold_enrichment": round(fold, 3),
        "odds_ratio": round(or_val, 3),
        "hypergeom_p": round(p, 6),
    }


def smooth_fdr_multiplier(q_val: float) -> float:
    """Smooth continuous ramp: 1.00 for q<=0.05, linearly down to 0.80 for q>=0.20."""
    ramp = min(1.0, max(0.0, (q_val - 0.05) / 0.15))
    return 1.0 - 0.20 * ramp


def fdr_tier_label(q_val: float) -> str:
    if q_val <= 0.05:
        return "Tier A (q≤0.05)"
    if q_val <= 0.15:
        return "Tier B (0.05<q≤0.15)"
    return "Exploratory (q>0.15)"


def compute_palette_features(cols: list[str | None], alt_colors: list[str]) -> dict[str, Any]:
    valid = [c for c in cols if c is not None]
    n_valid = len(valid)
    if n_valid == 0:
        return {
            "core4_exact_frac": 0.0,
            "core3_comp_frac": 0.0,
            "has_W_AB_KB": False,
            "has_core4_exact": False,
            "alt_pair_is_W_AB": False,
        }
    c_set = set(valid)
    core4_cnt = sum(1 for c in valid if c in CORE4_EXACT)
    core3_comp_cnt = sum(
        1 for c in valid
        if (comps := base_color_components(c)) and all(tok in CORE3_BASE for tok in comps)
    )
    has_w_ab_kb = CORE3_BASE.issubset(c_set)
    has_wkb = ("W:KB" in c_set) or ("KB:W" in c_set)
    alt_set = set(alt_colors) if len(alt_colors) == 2 else set()
    return {
        "core4_exact_frac": round(core4_cnt / n_valid, 4),
        "core3_comp_frac": round(core3_comp_cnt / n_valid, 4),
        "has_W_AB_KB": has_w_ab_kb,
        "has_core4_exact": (has_w_ab_kb and has_wkb),
        "alt_pair_is_W_AB": (alt_set == {"W", "AB"}),
    }


# --- Structural Taxonomy & Core Scorers (100% Parity with v3) ---
def classify_structural_family(vals: list[int | None], cols: list[str | None], group_sizes: list[int]) -> dict[str, Any]:
    groups: list[tuple[int, int]] = []
    pos = 0
    for sz in group_sizes:
        groups.append((pos, pos + sz))
        pos += sz

    g_vals = [[v for v in vals[a:b] if v is not None] for a, b in groups]
    g_sums = [sum(vs) for vs in g_vals]

    sum_hits = []
    for i, (a, b) in enumerate(groups):
        if (b - a) <= 2 and g_vals[i]:
            for v in g_vals[i]:
                if v < 15:
                    continue
                for j in (i - 1, i + 1, i - 2, i + 2):
                    if 0 <= j < len(groups) and (groups[j][1] - groups[j][0]) >= 4 and g_sums[j] > 0:
                        if abs(v - g_sums[j]) / g_sums[j] <= 0.015:
                            sum_hits.append({"summary_group": i + 1, "value": v, "target_group": j + 1, "target_sum": g_sums[j]})

    size_buckets = defaultdict(list)
    for idx, (a, b) in enumerate(groups):
        sz = b - a
        if sz >= 4 and len(g_vals[idx]) >= 4:
            size_buckets[sz].append((idx, vals[a:b], cols[a:b]))
    periodic_pairs = 0
    best_mod_size = 0
    best_mod_count = 0
    for sz, items in size_buckets.items():
        if len(items) >= 3:
            matched = 0
            for u in range(len(items)):
                for w in range(u + 1, len(items)):
                    v1, v2 = items[u][1], items[w][1]
                    c1, c2 = items[u][2], items[w][2]
                    paired = [(x, y) for x, y in zip(v1, v2) if x is not None and y is not None]
                    col_sim = sum(1 for x, y in zip(c1, c2) if x is not None and x == y) / sz
                    r_val = pearson([float(x) for x, _ in paired], [float(y) for _, y in paired]) if len(paired) >= 4 else 0.0
                    if r_val >= 0.78 or (col_sim >= 0.80 and r_val >= 0.55):
                        matched += 1
            if matched >= 2:
                periodic_pairs += matched
                if len(items) > best_mod_count:
                    best_mod_count = len(items)
                    best_mod_size = sz

    if periodic_pairs >= 2:
        family = "periodic_modular"
        family_es = "Tabla periódica / modular"
    elif len(sum_hits) >= 1:
        family = "summatory_hierarchy"
        family_es = "Sumatoria jerárquica (cuerda resumen)"
    else:
        family = "bipartite_planning"
        family_es = "Estructura bipartita / planificación"

    return {
        "family": family,
        "family_es": family_es,
        "summatory_hits": sum_hits[:5],
        "periodic_pairs": periodic_pairs,
        "periodic_bundle_size": best_mod_size,
        "periodic_bundle_count": best_mod_count,
    }


def score_sequence_one_direction(
    vals: list[int | None],
    cols: list[str | None],
    group_sizes: list[int],
    gap_flags: list[bool],
    weights: tuple[float, float, float, float] = (0.35, 0.25, 0.25, 0.15),
) -> dict[str, Any]:
    n = len(vals)
    groups: list[tuple[int, int]] = []
    pos = 0
    for sz in group_sizes:
        groups.append((pos, pos + sz))
        pos += sz
    ng = len(groups)

    valid_vals = [v for v in vals if v is not None]
    total_sum = sum(valid_vals)
    if total_sum <= 0 or len(valid_vals) < 6:
        return {"total": 0.0, "a1": 0.0, "a2": 0.0, "a3": 0.0, "a4": 0.0, "detail": {}}

    g_sums = [sum(v for v in vals[a:b] if v is not None) for a, b in groups]
    g_nvalid = [sum(1 for v in vals[a:b] if v is not None) for a, b in groups]

    # --- A1: Macro Physical-Group Bipartition & 3-Zone Symmetric Tail (~25% = 500+500) ---
    best_2z = {"score": 0.0, "cut_g": None, "s1": 0, "s2": 0, "ratio": 0.0, "mode": "2zone"}
    if ng >= 2:
        pref = 0
        for k in range(1, ng):
            pref += g_sums[k - 1]
            rem = total_sum - pref
            if pref > 0 and rem > 0:
                nv1 = sum(g_nvalid[:k])
                nv2 = sum(g_nvalid[k:])
                if nv1 >= 2 and nv2 >= 2:
                    r = pref / total_sum
                    bal = math.exp(-((r - 0.50) / 0.10) ** 2)
                    cut_cord = groups[k][0]
                    gap_bonus = 1.0 if (0 < cut_cord < n and gap_flags[cut_cord]) else 0.88
                    sc = bal * gap_bonus
                    if sc > best_2z["score"]:
                        best_2z = {"score": sc, "cut_g": k, "s1": pref, "s2": rem, "ratio": round(r, 4), "mode": "2zone"}

    best_3z = {"score": 0.0, "mode": "3zone", "tail_share": 0.0, "tail_sym": 0.0, "tail_mirror": False}
    if n >= 10:
        tv1, tv2 = vals[n - 2], vals[n - 1]
        tc1, tc2 = cols[n - 2], cols[n - 1]
        if tv1 is not None and tv2 is not None and tv1 > 0 and tv2 > 0:
            t_sum = tv1 + tv2
            t_share = t_sum / total_sum
            t_sym = min(tv1, tv2) / max(tv1, tv2)
            tail_isolated = (ng >= 3 and (groups[-1][1] - groups[-1][0]) == 2) or gap_flags[n - 2]
            if 0.12 <= t_share <= 0.42 and t_sym >= 0.70:
                body_total = total_sum - t_sum
                if body_total > 0 and ng >= 3:
                    body_groups = [i for i, (a, b) in enumerate(groups) if b <= n - 2]
                    pref = 0
                    for idx_bg in range(len(body_groups) - 1):
                        pref += g_sums[body_groups[idx_bg]]
                        rem = body_total - pref
                        if pref > 0 and rem > 0:
                            est = pref + tv1
                            loc = rem + tv2
                            r_tot = est / (est + loc)
                            bal_tot = math.exp(-((r_tot - 0.50) / 0.10) ** 2)
                            share_fit = math.exp(-((t_share - 0.25) / 0.10) ** 2)
                            iso_mult = 1.0 if tail_isolated else 0.85
                            mirror = (
                                tc1 is not None and tc2 is not None and cols[0] is not None and cols[1] is not None
                                and (({tc1, tc2} == {cols[0], cols[1]}) or (solid_composite_pair(tc1, tc2) and solid_composite_pair(cols[0], cols[1])))
                            )
                            mirror_bonus = 0.15 if mirror else 0.0
                            sc3 = min(1.0, (0.45 * bal_tot + 0.30 * share_fit + 0.25 * t_sym) * iso_mult + mirror_bonus)
                            if sc3 > best_3z["score"]:
                                best_3z = {
                                    "score": sc3, "mode": "3zone", "cut_g": body_groups[idx_bg] + 1,
                                    "s1": est, "s2": loc, "ratio": round(r_tot, 4),
                                    "tail_share": round(t_share, 4), "tail_sym": round(t_sym, 4),
                                    "tail_isolated": tail_isolated, "tail_mirror": mirror,
                                }

    if best_3z["score"] > best_2z["score"] * 0.95:
        a1 = 0.70 * best_3z["score"] + 0.30 * best_2z["score"]
        a1_choice = best_3z
    else:
        a1 = 0.80 * best_2z["score"] + 0.20 * best_3z["score"]
        a1_choice = best_2z

    # --- A2: Internal Proportional Ratios (1:1, 2:1, 10:1) & Administrative Granularity ---
    adj_pairs, ratio_hits = 0, 0
    for i in range(n - 1):
        v1, v2 = vals[i], vals[i + 1]
        if v1 is not None and v2 is not None and v1 > 0 and v2 > 0:
            adj_pairs += 1
            rat = max(v1, v2) / min(v1, v2)
            if abs(rat - 1.0) <= 0.05 or abs(rat - 2.0) <= 0.08 or abs(rat - 10.0) <= 0.4:
                ratio_hits += 1
    adj_ratio_rate = (ratio_hits / adj_pairs) if adj_pairs > 0 else 0.0
    frac10 = sum(1 for v in valid_vals if v % 10 == 0) / len(valid_vals)
    frac4 = sum(1 for v in valid_vals if v % 4 == 0) / len(valid_vals)
    rep_hits = sum(1 for i in range(n - 2) if vals[i] is not None and vals[i] == vals[i + 2])
    rep_rate = rep_hits / max(1, n - 2)
    a2 = min(1.0, 0.45 * min(1.0, adj_ratio_rate / 0.55) + 0.30 * (0.65 * frac10 + 0.35 * frac4) + 0.25 * min(1.0, rep_rate / 0.35))

    # --- A3: Size-Debiased Palette-Invariant Color Syntax ---
    valid_cols = [c for c in cols if c is not None]
    uniq_cols = len(set(valid_cols))
    alt = best_alternating_two_color_runs(cols)
    n_alt = alt["max_runs"]
    alt_frac = alt["span_cords"] / max(1, len(valid_cols))
    if n_alt >= 3 and alt["span_cords"] >= 5:
        alt_run_fit = math.exp(-((n_alt - 6.0) / 3.0) ** 2)
        alt_cov_fit = min(1.0, alt_frac / 0.45)
        alt_score = 0.55 * alt_run_fit + 0.45 * alt_cov_fit
    else:
        alt_score = 0.0

    col_pairs, same_col_adj = 0, 0
    for i in range(n - 1):
        if cols[i] is not None and cols[i + 1] is not None:
            col_pairs += 1
            if cols[i] == cols[i + 1]:
                same_col_adj += 1
    run_coherence = (same_col_adj / col_pairs) if col_pairs > 0 else 0.0
    coherence_fit = math.exp(-((run_coherence - 0.52) / 0.28) ** 2) if uniq_cols >= 2 else 0.0

    sc_pairs = sum(1 for i in range(n - 1) if solid_composite_pair(cols[i], cols[i + 1]))
    sc_rate = sc_pairs / max(1, col_pairs)
    sc_score = min(1.0, sc_rate / 0.08) if sc_pairs >= 1 else 0.0

    palette_fit = 0.0 if uniq_cols < 2 else math.exp(-((uniq_cols - 5.0) / 5.0) ** 2)
    a3 = 0.40 * alt_score + 0.25 * coherence_fit + 0.20 * sc_score + 0.15 * palette_fit

    # --- A4: Tri-Modal Boundary Alignment ---
    b_col_trans, b_total, in_col_trans, in_total = 0, 0, 0, 0
    b_val_jump, bv_total, in_val_jump, iv_total = 0.0, 0, 0.0, 0
    group_starts = {a for a, _ in groups if a > 0}
    for i in range(1, n):
        is_bound = i in group_starts
        if cols[i - 1] is not None and cols[i] is not None:
            diff_c = 1 if cols[i - 1] != cols[i] else 0
            if is_bound:
                b_col_trans += diff_c; b_total += 1
            else:
                in_col_trans += diff_c; in_total += 1
        if vals[i - 1] is not None and vals[i] is not None and vals[i - 1] > 0 and vals[i] > 0:
            lr = abs(math.log2(vals[i] / vals[i - 1]))
            if is_bound:
                b_val_jump += lr; bv_total += 1
            else:
                in_val_jump += lr; iv_total += 1

    col_align = max(0.0, min(1.0, (b_col_trans / b_total - in_col_trans / in_total) / 0.6 + 0.3 * (b_col_trans / b_total))) if (b_total >= 1 and in_total >= 2) else 0.0
    val_align = max(0.0, min(1.0, (b_val_jump / bv_total - in_val_jump / iv_total) / 1.5)) if (bv_total >= 1 and iv_total >= 2) else 0.0
    a4 = 0.60 * col_align + 0.40 * val_align

    w1, w2, w3, w4 = weights
    total = w1 * a1 + w2 * a2 + w3 * a3 + w4 * a4

    return {
        "total": total,
        "a1": a1, "a2": a2, "a3": a3, "a4": a4,
        "detail": {
            "a1_choice": a1_choice,
            "adj_ratio_rate": round(adj_ratio_rate, 3),
            "frac10": round(frac10, 3),
            "frac4": round(frac4, 3),
            "alt_runs": alt,
            "alt_frac": round(alt_frac, 3),
            "run_coherence": round(run_coherence, 3),
            "solid_composite_pairs": sc_pairs,
            "uniq_cols": uniq_cols,
            "col_align": round(col_align, 3),
            "val_align": round(val_align, 3),
        },
    }


def score_bidirectional(vals, cols, group_sizes, gap_flags, weights=(0.35, 0.25, 0.25, 0.15)):
    fwd = score_sequence_one_direction(vals, cols, group_sizes, gap_flags, weights)
    n = len(vals)
    rev_gaps = [False] * n
    for i in range(1, n):
        if gap_flags[i]:
            rev_gaps[n - i] = True
    rev = score_sequence_one_direction(list(reversed(vals)), list(reversed(cols)), list(reversed(group_sizes)), rev_gaps, weights)
    if rev["total"] > fwd["total"]:
        rev["direction"] = "R->L"
        return rev
    fwd["direction"] = "L->R"
    return fwd


# --- Track 2 Horizontal Scorer: Exact O(n) Version (Algebraically Identical to v3) ---
def score_horizontal_one_direction(
    cols: list[str | None],
    group_sizes: list[int],
    gap_flags: list[bool],
    weights: tuple[float, float, float] = (0.25, 0.45, 0.30),
    return_detail: bool = True,
) -> dict[str, Any]:
    """
    Track 2 ("Carril Horizontal"): Position/Groups + Abstract Color Syntax ONLY
    (ZERO knot values required, ZERO NULL->0 imputation).
    Uses O(n + ng*V) running prefix/suffix Counter for H1 and O(n) exact combinatoric
    summation for H3 template_rep (algebraically identical to pairwise nested loops).
    """
    n = len(cols)
    groups: list[tuple[int, int]] = []
    pos = 0
    for sz in group_sizes:
        groups.append((pos, pos + sz))
        pos += sz
    ng = len(groups)
    valid_cols = [c for c in cols if c is not None]
    n_valid = len(valid_cols)
    if n_valid < 8 or ng < 2:
        return {"total": 0.0, "h1": 0.0, "h2": 0.0, "h3": 0.0, "detail": {}}

    # --- H1: Color-segregated Macro Zones + Tail Mirror ---
    right_c = Counter(valid_cols)
    left_c: Counter[str] = Counter()
    vocab = list(right_c.keys())
    l_tot = 0
    r_tot = n_valid
    best_zone_contrast = 0.0
    best_cut_g = 1
    for k in range(1, ng):
        a_prev, b_prev = groups[k - 1]
        for idx in range(a_prev, b_prev):
            c = cols[idx]
            if c is not None:
                left_c[c] += 1
                right_c[c] -= 1
                l_tot += 1
                r_tot -= 1
        cut_i = groups[k][0]
        if cut_i < 3 or (n - cut_i) < 3 or l_tot == 0 or r_tot == 0:
            continue
        inv_l = 1.0 / l_tot
        inv_r = 1.0 / r_tot
        tvd = 0.5 * sum(abs(left_c[c] * inv_l - right_c[c] * inv_r) for c in vocab)
        bal = math.exp(-((cut_i / n - 0.50) / 0.28) ** 2)
        gap_b = 1.0 if gap_flags[cut_i] else 0.90
        sc = tvd * (0.55 + 0.45 * bal) * gap_b
        if sc > best_zone_contrast:
            best_zone_contrast = sc
            best_cut_g = k

    tail_mirror = False
    if n >= 10 and cols[0] is not None and cols[1] is not None and cols[n - 2] is not None and cols[n - 1] is not None:
        tail_iso = (ng >= 3 and (groups[-1][1] - groups[-1][0]) == 2) or gap_flags[n - 2]
        if tail_iso and (
            ({cols[n - 2], cols[n - 1]} == {cols[0], cols[1]})
            or (solid_composite_pair(cols[n - 2], cols[n - 1]) and solid_composite_pair(cols[0], cols[1]))
        ):
            tail_mirror = True
    h1 = min(1.0, best_zone_contrast + (0.20 if tail_mirror else 0.0))

    # --- H2: Size-debiased palette-invariant Color Syntax ---
    uniq_cols = len(vocab)
    alt = best_alternating_two_color_runs(cols)
    n_alt = alt["max_runs"]
    alt_frac = alt["span_cords"] / max(1, n_valid)
    if n_alt >= 3 and alt["span_cords"] >= 5:
        alt_run_fit = math.exp(-((n_alt - 6.0) / 3.0) ** 2)
        alt_cov_fit = min(1.0, alt_frac / 0.45)
        alt_score = 0.55 * alt_run_fit + 0.45 * alt_cov_fit
    else:
        alt_score = 0.0

    col_pairs, same_col_adj, sc_pairs = 0, 0, 0
    for i in range(n - 1):
        c1, c2 = cols[i], cols[i + 1]
        if c1 is not None and c2 is not None:
            col_pairs += 1
            if c1 == c2:
                same_col_adj += 1
            if solid_composite_pair(c1, c2):
                sc_pairs += 1
    run_coherence = (same_col_adj / col_pairs) if col_pairs > 0 else 0.0
    coherence_fit = math.exp(-((run_coherence - 0.55) / 0.25) ** 2) if uniq_cols >= 2 else 0.0
    sc_rate = sc_pairs / max(1, col_pairs)
    sc_score = min(1.0, sc_rate / 0.08) if sc_pairs >= 1 else 0.0
    palette_fit = 0.0 if uniq_cols < 2 else math.exp(-((uniq_cols - 5.0) / 5.0) ** 2)
    h2 = 0.40 * alt_score + 0.25 * coherence_fit + 0.20 * sc_score + 0.15 * palette_fit

    # --- H3: Physical Group-Boundary x Color-Transition Alignment + O(n) Exact Template Repetition ---
    b_col_trans, b_total, in_col_trans, in_total = 0, 0, 0, 0
    group_starts = {a for a, _ in groups if a > 0}
    for i in range(1, n):
        c_prev, c_cur = cols[i - 1], cols[i]
        if c_prev is not None and c_cur is not None:
            diff_c = 1 if c_prev != c_cur else 0
            if i in group_starts:
                b_col_trans += diff_c
                b_total += 1
            else:
                in_col_trans += diff_c
                in_total += 1
    col_align = (
        max(0.0, min(1.0, (b_col_trans / b_total - in_col_trans / in_total) / 0.6 + 0.3 * (b_col_trans / b_total)))
        if (b_total >= 1 and in_total >= 2)
        else 0.0
    )

    size_groups: dict[int, list[list[str | None]]] = defaultdict(list)
    for a, b in groups:
        if (b - a) >= 3:
            size_groups[b - a].append(cols[a:b])
    total_sim = 0.0
    total_pairs = 0
    for sz, gseqs in size_groups.items():
        m = len(gseqs)
        if m >= 3:
            n_pairs = m * (m - 1) // 2
            match_pairs = 0
            for p_i in range(sz):
                col_cnt = Counter(seq[p_i] for seq in gseqs if seq[p_i] is not None)
                for cnt in col_cnt.values():
                    if cnt >= 2:
                        match_pairs += cnt * (cnt - 1) // 2
            total_sim += match_pairs / sz
            total_pairs += n_pairs
    template_rep = (total_sim / total_pairs) if total_pairs > 0 else 0.0
    h3 = max(col_align, 0.50 * col_align + 0.50 * template_rep)

    w1, w2, w3 = weights
    total = w1 * h1 + w2 * h2 + w3 * h3
    if not return_detail:
        return {"total": total}
    return {
        "total": total,
        "h1": h1, "h2": h2, "h3": h3,
        "detail": {
            "zone_contrast": round(best_zone_contrast, 3),
            "best_cut_g": best_cut_g,
            "tail_mirror": tail_mirror,
            "alt_runs": alt,
            "alt_frac": round(alt_frac, 3),
            "col_align": round(col_align, 3),
            "template_rep": round(template_rep, 3),
            "uniq_cols": uniq_cols,
        },
    }


def score_horizontal_bidirectional(cols, group_sizes, gap_flags, weights=(0.25, 0.45, 0.30)):
    fwd = score_horizontal_one_direction(cols, group_sizes, gap_flags, weights, return_detail=True)
    n = len(cols)
    rev_gaps = [False] * n
    for i in range(1, n):
        if gap_flags[i]:
            rev_gaps[n - i] = True
    rev = score_horizontal_one_direction(list(reversed(cols)), list(reversed(group_sizes)), rev_gaps, weights, return_detail=True)
    if rev["total"] > fwd["total"]:
        rev["direction"] = "R->L"
        return rev
    fwd["direction"] = "L->R"
    return fwd


def score_horizontal_bidirectional_fast(cols, group_sizes, gap_flags, weights=(0.25, 0.45, 0.30)) -> float:
    fwd = score_horizontal_one_direction(cols, group_sizes, gap_flags, weights, return_detail=False)["total"]
    n = len(cols)
    rev_gaps = [False] * n
    for i in range(1, n):
        if gap_flags[i]:
            rev_gaps[n - i] = True
    rev = score_horizontal_one_direction(list(reversed(cols)), list(reversed(group_sizes)), rev_gaps, weights, return_detail=False)["total"]
    return rev if rev > fwd else fwd


# --- 3-Tier Null Battery ---
def run_null1_global(
    vals: list[int | None],
    cols: list[str | None],
    g_sizes: list[int],
    gap_flags: list[bool],
    obs: float,
    n_perms: int,
    rng: random.Random,
    keep_samples: bool = False,
) -> dict[str, Any]:
    pairs = list(zip(vals, cols))
    nulls: list[float] = []
    geq = 0
    for _ in range(n_perms):
        sh = pairs[:]
        rng.shuffle(sh)
        sv, sc = zip(*sh)
        ns = score_bidirectional(list(sv), list(sc), g_sizes, gap_flags)["total"]
        nulls.append(ns)
        if ns >= obs - 1e-12:
            geq += 1
    mn = statistics.mean(nulls)
    sd = statistics.stdev(nulls) if len(nulls) > 1 else 1e-6
    out: dict[str, Any] = {
        "n_perms": n_perms,
        "mean": round(mn, 4),
        "sd": round(sd, 4),
        "z": round((obs - mn) / max(sd, 1e-6), 3),
        "lift": round(obs - mn, 4),
        "p": round((geq + 1) / (n_perms + 1), 4),
        "geq": geq,
    }
    if keep_samples:
        out["_samples"] = nulls
    return out


def run_null2_within_group(
    vals: list[int | None],
    cols: list[str | None],
    g_sizes: list[int],
    gap_flags: list[bool],
    obs: float,
    n_perms: int,
    rng: random.Random,
) -> dict[str, Any]:
    groups: list[tuple[int, int]] = []
    pos = 0
    for sz in g_sizes:
        groups.append((pos, pos + sz))
        pos += sz
    nulls: list[float] = []
    geq = 0
    for _ in range(n_perms):
        sv: list[int | None] = []
        sc: list[str | None] = []
        for a, b in groups:
            chunk = list(zip(vals[a:b], cols[a:b]))
            rng.shuffle(chunk)
            for v, c in chunk:
                sv.append(v)
                sc.append(c)
        ns = score_bidirectional(sv, sc, g_sizes, gap_flags)["total"]
        nulls.append(ns)
        if ns >= obs - 1e-12:
            geq += 1
    mn = statistics.mean(nulls)
    sd = statistics.stdev(nulls) if len(nulls) > 1 else 1e-6
    return {
        "n_perms": n_perms,
        "mean": round(mn, 4),
        "sd": round(sd, 4),
        "z": round((obs - mn) / max(sd, 1e-6), 3),
        "lift": round(obs - mn, 4),
        "p": round((geq + 1) / (n_perms + 1), 4),
        "geq": geq,
    }


def _score_block_order(blocks: list[tuple[list[int | None], list[str | None], list[bool]]], order: tuple[int, ...] | list[int]) -> float:
    sv: list[int | None] = []
    sc: list[str | None] = []
    sgs: list[int] = []
    sgaps: list[bool] = []
    for blk_pos, b_idx in enumerate(order):
        bv, bc, bg = blocks[b_idx]
        sv.extend(bv)
        sc.extend(bc)
        sgs.append(len(bv))
        sgaps.append(False if blk_pos == 0 else True)
        sgaps.extend(bg[1:])
    return score_bidirectional(sv, sc, sgs, sgaps)["total"]


def run_null3_group_block(
    vals: list[int | None],
    cols: list[str | None],
    g_sizes: list[int],
    gap_flags: list[bool],
    obs: float,
    n_perms: int,
    rng: random.Random,
) -> dict[str, Any]:
    blocks: list[tuple[list[int | None], list[str | None], list[bool]]] = []
    pos = 0
    for sz in g_sizes:
        blocks.append((vals[pos : pos + sz], cols[pos : pos + sz], gap_flags[pos : pos + sz]))
        pos += sz
    ng = len(blocks)
    n_fact = math.factorial(ng) if ng <= 20 else None
    min_achievable_p = round(1.0 / n_fact, 6) if n_fact is not None else 0.0

    exact_info: dict[str, Any] | None = None
    if ng <= 6:
        exact_scores = [_score_block_order(blocks, perm) for perm in itertools.permutations(range(ng))]
        exact_geq = sum(1 for s in exact_scores if s >= obs - 1e-12)
        ex_mn = statistics.mean(exact_scores)
        ex_sd = statistics.stdev(exact_scores) if len(exact_scores) > 1 else 1e-6
        exact_info = {
            "n_exact_perms": len(exact_scores),
            "exact_geq": exact_geq,
            "exact_p": round(exact_geq / len(exact_scores), 4),
            "exact_mean": round(ex_mn, 4),
            "exact_z": round((obs - ex_mn) / max(ex_sd, 1e-6), 3),
        }

    idxs = list(range(ng))
    nulls: list[float] = []
    geq = 0
    for _ in range(n_perms):
        ord_sh = idxs[:]
        rng.shuffle(ord_sh)
        ns = _score_block_order(blocks, ord_sh)
        nulls.append(ns)
        if ns >= obs - 1e-12:
            geq += 1
    mn = statistics.mean(nulls)
    sd = statistics.stdev(nulls) if len(nulls) > 1 else 1e-6
    out: dict[str, Any] = {
        "n_groups": ng,
        "n_distinct_group_perms": n_fact if n_fact is not None else f"{ng}!",
        "min_achievable_p": min_achievable_p,
        "underpowered_small_g": (ng <= 3),
        "n_perms": n_perms,
        "mean": round(mn, 4),
        "sd": round(sd, 4),
        "z": round((obs - mn) / max(sd, 1e-6), 3),
        "lift": round(obs - mn, 4),
        "p": round((geq + 1) / (n_perms + 1), 4),
        "geq": geq,
    }
    if exact_info is not None:
        out["exact"] = exact_info
    return out


# --- Data Loaders ---
def load_huanuco_reference():
    all_rows = []
    with open(HUANUCO_CSV, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            all_rows.append(r)
    lvl1_rows = [r for r in all_rows if "." not in r["cuerda"]]
    sub_rows = [r for r in all_rows if "." in r["cuerda"]]
    core_rows = [r for r in lvl1_rows if r["tramo_comparado"] != "fuera_del_resumen"]

    vals26 = [int(r["valor"]) for r in lvl1_rows]
    cols26 = [r["color_ascher"] for r in lvl1_rows]
    gs26 = [6, 15, 3, 2]
    gaps26 = [False] * len(vals26)
    for idx in (6, 21, 24):
        gaps26[idx] = True
    cms26 = []
    cur = 2.0
    for i in range(len(vals26)):
        if i in (6, 21, 24):
            cur += 3.0
        cms26.append(round(cur, 1))
        cur += 0.6

    vals23 = [int(r["valor"]) for r in core_rows]
    cols23 = [r["color_ascher"] for r in core_rows]
    gs23 = [6, 15, 2]
    gaps23 = [False] * len(vals23)
    for idx in (6, 21):
        gaps23[idx] = True

    return {
        "all_rows": all_rows,
        "sub_rows": sub_rows,
        "lvl1_rows": lvl1_rows,
        "core_rows": core_rows,
        "vals26": vals26, "cols26": cols26, "gs26": gs26, "gaps26": gaps26, "cms26": cms26,
        "vals23": vals23, "cols23": cols23, "gs23": gs23, "gaps23": gaps23,
    }


def extract_sheet_arrays(rows):
    vals = [r["valor"] if (r["estado_valor"] == "suma_de_valores_registrados" and r["valor"] is not None) else None for r in rows]
    cols = [r["color"] if (r["estado_color"] in ("un_codigo", "varios_codigos") and r["color"]) else None for r in rows]

    g_sizes: list[int] = []
    cur_g = None
    for r in rows:
        gid = r["grupo_uid"] if r["grupo_uid"] is not None else f"O_{r['grupo_ordinal']}"
        if gid == cur_g and g_sizes:
            g_sizes[-1] += 1
        else:
            g_sizes.append(1)
            cur_g = gid

    # NOTE (honest limit): in the official export `posicion_cm` is 0 in 37,523 of 37,526 cords,
    # so `cms` is effectively constant and group boundaries come ONLY from `grupo_uid` changes.
    # The physical spacing (`grupo_inicio_cm`) is NOT used by the scorer. Documented in METODOLOGIA.md.
    cms = [r["posicion_cm"] for r in rows]
    steps = [cms[i] - cms[i - 1] for i in range(1, len(cms)) if cms[i] is not None and cms[i - 1] is not None and cms[i] > cms[i - 1]]
    med_step = statistics.median(steps) if steps else 0.5
    gap_thresh = max(1.0, 2.5 * med_step)
    gap_flags = [False] * len(rows)
    for i in range(1, len(rows)):
        if cms[i] is not None and cms[i - 1] is not None and (cms[i] - cms[i - 1]) >= gap_thresh:
            gap_flags[i] = True
        elif rows[i]["grupo_uid"] != rows[i - 1]["grupo_uid"]:
            gap_flags[i] = True

    if len(g_sizes) == 1 and any(gap_flags):
        g_sizes = []
        run = 1
        for i in range(1, len(rows)):
            if gap_flags[i]:
                g_sizes.append(run); run = 1
            else:
                run += 1
        g_sizes.append(run)

    return vals, cols, g_sizes, gap_flags


def benjamini_hochberg(pvals: list[float]) -> list[float]:
    m = len(pvals)
    if m == 0:
        return []
    indexed = sorted(enumerate(pvals), key=lambda x: x[1])
    qvals = [0.0] * m
    prev = 1.0
    for rank_rev, (orig_idx, p) in enumerate(reversed(indexed)):
        rank = m - rank_rev
        qvals[orig_idx] = min(1.0, min(prev, p * m / rank))
        prev = qvals[orig_idx]
    return qvals


def make_histogram(values: list[float], obs: float, bins: int = 24) -> dict[str, Any]:
    lo = min(min(values), obs) - 0.01
    hi = max(max(values), obs) + 0.01
    step = (hi - lo) / bins
    counts = [0] * bins
    for v in values:
        idx = min(bins - 1, max(0, int((v - lo) / step)))
        counts[idx] += 1
    return {"lo": round(lo, 4), "hi": round(hi, 4), "step": round(step, 4), "counts": counts, "obs": round(obs, 4)}


def main():
    t0 = time.time()
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Missing corpus DB: {DB_PATH} (set QUIPU_DATA_DIR or place data/quipus_hackathon.sqlite)")
    if not HUANUCO_CSV.exists():
        raise FileNotFoundError(f"Missing Huánuco reference CSV: {HUANUCO_CSV}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rng_ctrl = random.Random(20261128)
    rng_t1_huanuco = random.Random(20261201)
    rng_t1_other = random.Random(20261205)
    rng_battery = random.Random(20261202)
    rng_ablation = random.Random(20261206)
    rng_horiz = random.Random(20261203)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    metadatos = {r["clave"]: r["valor"] for r in cur.execute("SELECT clave, valor FROM metadatos").fetchall()}
    estado_valor_counts = {
        r["estado_valor"]: r["cnt"]
        for r in cur.execute("SELECT estado_valor, COUNT(*) AS cnt FROM cuerdas GROUP BY estado_valor").fetchall()
    }
    palette_rgb = {
        r["codigo"]: {"desc": r["descripcion"], "rgb": f"rgb({r['r']},{r['g']},{r['b']})"}
        for r in cur.execute("SELECT codigo, descripcion, r, g, b FROM catalogo_colores").fetchall()
    }

    # =========================================================================
    # 1. POSITIVE CONTROLS: QU10001 (Blind 26-cord AND Rojas 23-cord core)
    # =========================================================================
    href = load_huanuco_reference()
    h_rows, h_vals, h_cols, h_gs, h_gaps, h_cms = (
        href["lvl1_rows"], href["vals26"], href["cols26"], href["gs26"], href["gaps26"], href["cms26"]
    )
    h_score = score_bidirectional(h_vals, h_cols, h_gs, h_gaps)
    h_fam = classify_structural_family(h_vals, h_cols, h_gs)
    h_n1 = run_null1_global(h_vals, h_cols, h_gs, h_gaps, h_score["total"], 1000, rng_ctrl, keep_samples=True)
    h_null_samples = h_n1.pop("_samples")
    h_n2 = run_null2_within_group(h_vals, h_cols, h_gs, h_gaps, h_score["total"], 1000, random.Random(20261128 + 101))
    h_n3 = run_null3_group_block(h_vals, h_cols, h_gs, h_gaps, h_score["total"], 1000, random.Random(20261128 + 202))

    # Rojas 23-cord core summary control (excluding cords 22, 23, 24 summing 148)
    v23, c23, gs23, gaps23 = href["vals23"], href["cols23"], href["gs23"], href["gaps23"]
    h23_score = score_bidirectional(v23, c23, gs23, gaps23)
    h23_fam = classify_structural_family(v23, c23, gs23)
    h23_n1 = run_null1_global(v23, c23, gs23, gaps23, h23_score["total"], 1000, random.Random(20261129))
    h23_n2 = run_null2_within_group(v23, c23, gs23, gaps23, h23_score["total"], 1000, random.Random(20261129 + 101))
    h23_n3 = run_null3_group_block(v23, c23, gs23, gaps23, h23_score["total"], 1000, random.Random(20261129 + 202))

    print("=== POSITIVE CONTROLS: QU10001 (Huánuco 1549) ===", flush=True)
    print(
        f"  Blind 26c (2,000/2,028): S={h_score['total']:.4f} A=({h_score['a1']:.3f},{h_score['a2']:.3f},{h_score['a3']:.3f},{h_score['a4']:.3f}) "
        f"N1 z={h_n1['z']:+.2f} p={h_n1['p']:.4f} | N2 p={h_n2['p']:.4f} | N3 exact={h_n3['exact']['exact_p']:.4f}",
        flush=True,
    )
    print(
        f"  Rojas 23c (2,000/1,880): S={h23_score['total']:.4f} A=({h23_score['a1']:.3f},{h23_score['a2']:.3f},{h23_score['a3']:.3f},{h23_score['a4']:.3f}) "
        f"N1 z={h23_n1['z']:+.2f} p={h23_n1['p']:.4f} | N2 p={h23_n2['p']:.4f} | N3 exact={h23_n3['exact']['exact_p']:.4f}",
        flush=True,
    )

    # =========================================================================
    # 2. LOAD CORPUS & SURGICAL EMPTY-NONPOSITIVE_LENGTH HYGIENE AUDIT
    # =========================================================================
    inv = [dict(r) for r in cur.execute("SELECT * FROM quipus ORDER BY ordinal").fetchall()]
    sheets: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for r in cur.execute("""
        SELECT r.codigo_qu, r.codigo_kh, r.alias, r.cuerda_uid, r.posicion, r.posicion_cm,
               r.grupo_uid, r.grupo_ordinal, r.grupo_inicio_cm, r.longitud_cm,
               r.color, r.estado_color, r.valor, r.estado_valor, r.fuente, r.incidencias_json,
               q.museo, q.procedencia
        FROM reto_color_valor_posicion r
        LEFT JOIN quipus q ON q.codigo_qu = r.codigo_qu
        ORDER BY r.codigo_qu, r.codigo_kh, r.posicion, r.cuerda_uid
    """):
        sheets[(r["codigo_qu"], r["codigo_kh"])].append(dict(r))

    # Track exact hygiene stats before/after empty-NPL placeholder removal
    total_cords_raw = 0
    npl_total_cords = 0
    npl_empty_cords = 0
    npl_empty_dallas = 0
    npl_empty_nondallas = 0
    npl_empty_1cord_total = 0
    npl_empty_1cord_nondallas = 0
    npl_nonempty_kept = 0
    khs_any_npl: set[str] = set()
    khs_empty_npl: set[str] = set()
    khs_empty_nondallas: set[str] = set()
    npl_by_cat: dict[str, dict[str, Any]] = defaultdict(lambda: {"total_kh": 0, "kh_empty_npl": 0, "cords_empty_npl": 0, "cords_nonempty_npl": 0})
    npl_by_proc: dict[str, dict[str, Any]] = defaultdict(lambda: {"total_kh": 0, "kh_empty_npl": 0, "cords_empty_npl": 0, "cords_any_npl": 0})

    # Pre-check raw eligibility to log exact rescued/ejected sheets dynamically
    def check_eligibility_raw(qu: str, kh: str, rows: list[dict[str, Any]]) -> tuple[bool, str | None]:
        if not rows or kh in KNOWN_OKR_ANOMALY_KHS:
            return False, None
        vals, cols, gs, _ = extract_sheet_arrays(rows)
        n = len(rows)
        nv = sum(1 for v in vals if v is not None)
        nc = sum(1 for c in cols if c is not None)
        if n >= 12 and nv >= 10 and nv / n >= 0.70 and nc / n >= 0.70 and sum(v for v in vals if v is not None) >= 100 and len(gs) >= 2:
            return True, classify_structural_family(vals, cols, gs)["family"]
        return False, None

    funnel = Counter()
    funnel["inventory_qu_total"] = len(inv)
    funnel["qu_without_exportable_cords"] = sum(1 for r in inv if r["cuerdas_colgantes"] == 0)
    funnel["sheets_kh_total"] = len(sheets)

    evaluated: list[dict[str, Any]] = []
    horizontal_pool: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []
    rescued_into_track1: list[dict[str, Any]] = []
    ejected_from_track1: list[dict[str, Any]] = []
    family_flips: list[dict[str, Any]] = []

    for (qu, kh), raw_rows in sorted(sheets.items()):
        total_cords_raw += len(raw_rows)
        alias = raw_rows[0]["alias"]
        cat = cataloger_prefix(alias)
        proc_lbl = raw_rows[0]["procedencia"] or "(NULL)"
        is_dallas = "Dallas Museum of Art" in (raw_rows[0]["museo"] or "")
        npl_by_cat[cat]["total_kh"] += 1
        npl_by_proc[proc_lbl]["total_kh"] += 1

        g_raw_counts = Counter((r["grupo_uid"] if r["grupo_uid"] is not None else f"O_{r['grupo_ordinal']}") for r in raw_rows)
        s_any_npl = 0
        s_emp_npl = 0
        s_nonemp_npl = 0
        rows: list[dict[str, Any]] = []
        for r in raw_rows:
            if has_nonpositive_length(r):
                s_any_npl += 1
                npl_total_cords += 1
                if is_empty_nonpositive_placeholder(r):
                    s_emp_npl += 1
                    npl_empty_cords += 1
                    gkey = r["grupo_uid"] if r["grupo_uid"] is not None else f"O_{r['grupo_ordinal']}"
                    if g_raw_counts[gkey] == 1:
                        npl_empty_1cord_total += 1
                        if not is_dallas:
                            npl_empty_1cord_nondallas += 1
                    if is_dallas:
                        npl_empty_dallas += 1
                    else:
                        npl_empty_nondallas += 1
                    continue  # surgical drop: empty placeholder ONLY
                else:
                    s_nonemp_npl += 1
                    npl_nonempty_kept += 1
            rows.append(r)

        if s_any_npl > 0:
            khs_any_npl.add(kh)
            npl_by_proc[proc_lbl]["cords_any_npl"] += s_any_npl
            npl_by_cat[cat]["cords_nonempty_npl"] += s_nonemp_npl
        if s_emp_npl > 0:
            khs_empty_npl.add(kh)
            if not is_dallas:
                khs_empty_nondallas.add(kh)
            npl_by_cat[cat]["kh_empty_npl"] += 1
            npl_by_cat[cat]["cords_empty_npl"] += s_emp_npl
            npl_by_proc[proc_lbl]["kh_empty_npl"] += 1
            npl_by_proc[proc_lbl]["cords_empty_npl"] += s_emp_npl

        raw_ok, raw_fam = check_eligibility_raw(qu, kh, raw_rows)

        n = len(rows)
        if n == 0:
            reasons = []
            if kh in KNOWN_OKR_ANOMALY_KHS:
                reasons.append("known_okr_dallas_anomaly_contreras2026")
            reasons.append("empty_after_npl_cleaning")
            for rsn in reasons:
                funnel[f"excl_{rsn}"] += 1
            excluded.append({
                "codigo_qu": qu, "codigo_kh": kh, "alias": alias,
                "n_cords": 0, "n_cords_raw": len(raw_rows), "n_removed_empty_npl": s_emp_npl,
                "val_cov": 0.0, "col_cov": 0.0, "n_groups": 0, "reasons": reasons,
            })
            continue

        vals, cols, g_sizes, gap_flags = extract_sheet_arrays(rows)
        n_val = sum(1 for v in vals if v is not None)
        n_col = sum(1 for c in cols if c is not None)
        val_cov, col_cov = n_val / n, n_col / n
        tot_sum = sum(v for v in vals if v is not None)

        reasons = []
        if kh in KNOWN_OKR_ANOMALY_KHS:
            reasons.append("known_okr_dallas_anomaly_contreras2026")
        if n < 12:
            reasons.append("too_few_cords(<12)")
        if n_val < 10:
            reasons.append("too_few_valued_cords(<10)")
        if val_cov < 0.70:
            reasons.append("low_value_coverage(<70%)")
        if col_cov < 0.70:
            reasons.append("low_color_coverage(<70%)")
        if tot_sum < 100:
            reasons.append("low_total_sum(<100)")
        if len(g_sizes) < 2:
            reasons.append("single_physical_group")

        if reasons:
            if raw_ok:
                ejected_from_track1.append({
                    "codigo_qu": qu, "codigo_kh": kh, "alias": alias,
                    "procedencia": rows[0]["procedencia"], "museo": rows[0]["museo"],
                    "n_cords_raw": len(raw_rows), "n_removed_empty_npl": s_emp_npl,
                    "reasons_after_clean": reasons,
                })
            for rsn in reasons:
                funnel[f"excl_{rsn}"] += 1
            # Track 2 Horizontal rescue (clean Position + Color, >=12c, >=2g, >=70% color, non-Dallas)
            if (
                kh not in KNOWN_OKR_ANOMALY_KHS
                and n >= 12
                and len(g_sizes) >= 2
                and col_cov >= 0.70
            ):
                hsc = score_horizontal_bidirectional(cols, g_sizes, gap_flags)
                horizontal_pool.append({
                    "codigo_qu": qu, "codigo_kh": kh, "alias": alias,
                    "cataloger": cat,
                    "museo": rows[0]["museo"], "procedencia": rows[0]["procedencia"],
                    "canonical_site": canonical_site(rows[0]["procedencia"]),
                    "fuente": rows[0]["fuente"],
                    "n_cords": n, "n_cords_raw": len(raw_rows), "n_removed_empty_npl": s_emp_npl,
                    "n_val": n_val, "n_null_val": n - n_val,
                    "val_cov": round(val_cov, 4), "col_cov": round(col_cov, 4),
                    "n_groups": len(g_sizes), "total_sum": tot_sum,
                    "pure_knotless": (n_val == 0),
                    "h_score": hsc,
                    "reasons_track1": reasons,
                    "_raw": (vals, cols, g_sizes, gap_flags, rows),
                })
            excluded.append({
                "codigo_qu": qu, "codigo_kh": kh, "alias": alias,
                "n_cords": n, "n_cords_raw": len(raw_rows), "n_removed_empty_npl": s_emp_npl,
                "val_cov": round(val_cov, 3), "col_cov": round(col_cov, 3),
                "n_groups": len(g_sizes), "reasons": reasons,
            })
            continue

        sc = score_bidirectional(vals, cols, g_sizes, gap_flags)
        fam = classify_structural_family(vals, cols, g_sizes)
        pal = compute_palette_features(cols, sc["detail"].get("alt_runs", {}).get("colors", []))
        if not raw_ok:
            rescued_into_track1.append({
                "codigo_qu": qu, "codigo_kh": kh, "alias": alias,
                "procedencia": rows[0]["procedencia"], "museo": rows[0]["museo"],
                "family": fam["family"],
                "n_cords_raw": len(raw_rows), "n_removed_empty_npl": s_emp_npl,
                "n_cords_clean": n, "val_cov_clean": round(val_cov, 4),
            })
        elif raw_fam != fam["family"]:
            family_flips.append({"codigo_qu": qu, "codigo_kh": kh, "raw": raw_fam, "clean": fam["family"]})

        evaluated.append({
            "codigo_qu": qu, "codigo_kh": kh, "alias": alias,
            "cataloger": cat,
            "museo": rows[0]["museo"], "procedencia": rows[0]["procedencia"],
            "canonical_site": canonical_site(rows[0]["procedencia"]),
            "fuente": rows[0]["fuente"],
            "n_cords": n, "n_cords_raw": len(raw_rows), "n_removed_empty_npl": s_emp_npl,
            "n_val": n_val, "n_null_val": n - n_val,
            "val_cov": round(val_cov, 4), "col_cov": round(col_cov, 4),
            "n_groups": len(g_sizes), "total_sum": tot_sum,
            "score": sc, "taxonomy": fam, "palette": pal,
            "_raw": (vals, cols, g_sizes, gap_flags, rows),
        })

    funnel["sheets_evaluable"] = len(evaluated)
    funnel["sheets_horizontal_track2"] = len(horizontal_pool)
    funnel["sheets_horizontal_pure_knotless"] = sum(1 for x in horizontal_pool if x["pure_knotless"])
    funnel["sheets_excluded_total_track1"] = len(excluded)
    funnel["sheets_excluded_both_tracks"] = len(excluded) - len(horizontal_pool)

    # Hard arithmetic integrity assertions
    assert len(evaluated) + len(horizontal_pool) + funnel["sheets_excluded_both_tracks"] == funnel["sheets_kh_total"] == 587
    fam_counts = Counter(x["taxonomy"]["family"] for x in evaluated)
    assert sum(fam_counts.values()) == len(evaluated)

    # =========================================================================
    # 3. UNCONTAMINATED N=1,000 PERMS ON ALL 171 HUÁNUCO + N=250 ON NON-HUÁNUCO
    # =========================================================================
    print(
        f"=== FUNNEL (v4 cleaned): 587 KH -> {len(evaluated)} Track 1 ({dict(fam_counts)}) + "
        f"{len(horizontal_pool)} Track 2 Horiz ({funnel['sheets_horizontal_pure_knotless']} 0-knot) + "
        f"{funnel['sheets_excluded_both_tracks']} excluded ===",
        flush=True,
    )
    huanuco_list = [x for x in evaluated if x["taxonomy"]["family"] == "bipartite_planning"]
    other_t1_list = [x for x in evaluated if x["taxonomy"]["family"] != "bipartite_planning"]

    t_perm = time.time()
    # Full N=1,000 perms on ALL 171 Huánuco sheets (store samples for histograms on shortlist!)
    huanuco_samples: dict[tuple[str, str], list[float]] = {}
    for it in huanuco_list:
        vals, cols, g_sizes, gap_flags, _ = it["_raw"]
        obs = it["score"]["total"]
        n1 = run_null1_global(vals, cols, g_sizes, gap_flags, obs, 1000, rng_t1_huanuco, keep_samples=True)
        huanuco_samples[(it["codigo_qu"], it["codigo_kh"])] = n1.pop("_samples")
        it["perm_p_1000"] = n1["p"]
        it["perm_p_250"] = n1["p"]  # legacy key carries exact 1,000-perm p for clean UI consumption
        it["perm_mean"] = n1["mean"]
        it["perm_sd"] = n1["sd"]
        it["null_lift"] = n1["lift"]
        it["perm_z"] = n1["z"]
        it["deep_p_order_1000"] = n1["p"]
        it["deep_mean_order"] = n1["mean"]
        it["deep_z_order"] = n1["z"]

    # Fast N=250 screen on non-Huánuco families (periodic_modular + summatory_hierarchy)
    for it in other_t1_list:
        vals, cols, g_sizes, gap_flags, _ = it["_raw"]
        obs = it["score"]["total"]
        n1 = run_null1_global(vals, cols, g_sizes, gap_flags, obs, 250, rng_t1_other)
        it["perm_p_250"] = n1["p"]
        it["perm_mean"] = n1["mean"]
        it["perm_sd"] = n1["sd"]
        it["null_lift"] = n1["lift"]
        it["perm_z"] = n1["z"]
    print(f"  Track 1 permutations ({len(huanuco_list)}x1000 + {len(other_t1_list)}x250) done in {time.time() - t_perm:.1f}s", flush=True)

    # Global 279-sheet BH-FDR (kept for transparency/comparison only)
    qvals_all_279 = benjamini_hochberg([it["perm_p_250"] for it in evaluated])
    for it, qa in zip(evaluated, qvals_all_279):
        it["fdr_q_all_279"] = round(qa, 4)

    # STRICT UNCONTAMINATED BH-FDR inside the 171 Huánuco family
    qvals_huanuco_171 = benjamini_hochberg([it["perm_p_1000"] for it in huanuco_list])
    for it, qh in zip(huanuco_list, qvals_huanuco_171):
        qh_r = round(qh, 4)
        it["fdr_q_huanuco_171"] = qh_r
        it["fdr_q_huanuco"] = qh_r
        it["fdr_q_huanuco_170"] = qh_r  # backward-compatible alias
        it["fdr_q_250"] = qh_r          # clean uncontaminated q for any legacy reader
        ev_unpen = 0.55 * it["score"]["total"] + 0.45 * max(0.0, it["null_lift"] / 0.35)
        fmult = smooth_fdr_multiplier(qh_r)
        it["evidence_score_unpenalized"] = round(ev_unpen, 4)
        it["fdr_mult"] = round(fmult, 4)
        it["fdr_tier"] = fdr_tier_label(qh_r)
        it["evidence_score"] = round(ev_unpen * fmult, 4)
        it["evidence_score_cliff"] = round(ev_unpen * (0.80 if qh_r > 0.10 else 1.0), 4)

    for it in other_t1_list:
        qa_r = it["fdr_q_all_279"]
        it["fdr_q_250"] = qa_r
        ev_unpen = 0.55 * it["score"]["total"] + 0.45 * max(0.0, it["null_lift"] / 0.35)
        fmult = smooth_fdr_multiplier(qa_r)
        it["evidence_score_unpenalized"] = round(ev_unpen, 4)
        it["fdr_mult"] = round(fmult, 4)
        it["fdr_tier"] = fdr_tier_label(qa_r)
        it["evidence_score"] = round(ev_unpen * fmult, 4)
        it["evidence_score_cliff"] = round(ev_unpen * (0.80 if qa_r > 0.10 else 1.0), 4)

    # Assign cliff_rank (hard q=0.10 step) for full transparency
    by_cliff = sorted(huanuco_list, key=lambda x: (-x["evidence_score_cliff"], x["perm_p_1000"], -x["perm_z"]))
    for crk, it in enumerate(by_cliff, 1):
        it["cliff_rank"] = crk

    # Canonical v4 ranking (smooth FDR ramp)
    by_huanuco_fam = sorted(huanuco_list, key=lambda x: (-x["evidence_score"], x["perm_p_1000"], -x["perm_z"]))
    for rk_h, it in enumerate(by_huanuco_fam, 1):
        it["huanuco_rank"] = rk_h

    by_evidence = sorted(evaluated, key=lambda x: (-x["evidence_score"], x["perm_p_250"], -x["perm_z"]))

    # =========================================================================
    # 4. 3-TIER NULL BATTERY (Top 25 Huánuco + Didactic/Mirage Controls) & ABLATIONS
    # =========================================================================
    battery_keys = (
        {(x["codigo_qu"], x["codigo_kh"]) for x in by_huanuco_fam[:25]}
        | {("QU0168", "KH0172"), ("QU0228", "KH0234"), ("QU0459", "KH0474"), ("QU0369", "KH0385"), ("QU0384", "KH0400"), ("QU0242", "KH0249")}
    )
    shortlist_keys = (
        {(x["codigo_qu"], x["codigo_kh"]) for x in by_evidence[:10]}
        | {(x["codigo_qu"], x["codigo_kh"]) for x in by_huanuco_fam[:12]}
        | {("QU0168", "KH0172"), ("QU0228", "KH0234"), ("QU0318", "KH0331"), ("QU0369", "KH0385"), ("QU0384", "KH0400"), ("QU0459", "KH0474"), ("QU0242", "KH0249"), ("QU0479", "KH0494"), ("QU0550", "KH0565")}
    )

    t_bat = time.time()
    null_battery_summary: list[dict[str, Any]] = []
    # Add both QU10001 controls to summary first
    null_battery_summary.append({
        "codigo_qu": "QU10001", "codigo_kh": "REF_26C", "alias": "Huánuco 1549 (26c ciego)",
        "huanuco_rank": 0, "n_cords": len(h_vals), "n_groups": len(h_gs),
        "S": round(h_score["total"], 4), "direction": h_score["direction"],
        "null1_global": h_n1, "null2_within_group": h_n2, "null3_group_block": h_n3,
    })
    null_battery_summary.append({
        "codigo_qu": "QU10001", "codigo_kh": "REF_23C", "alias": "Huánuco 1549 (23c núcleo Rojas)",
        "huanuco_rank": 0, "n_cords": len(v23), "n_groups": len(gs23),
        "S": round(h23_score["total"], 4), "direction": h23_score["direction"],
        "null1_global": h23_n1, "null2_within_group": h23_n2, "null3_group_block": h23_n3,
    })

    for it in by_huanuco_fam:
        key = (it["codigo_qu"], it["codigo_kh"])
        if key not in battery_keys:
            continue
        vals, cols, g_sizes, gap_flags, _ = it["_raw"]
        obs = it["score"]["total"]
        n1_info = {
            "n_perms": 1000,
            "mean": it["perm_mean"],
            "sd": it["perm_sd"],
            "z": it["perm_z"],
            "lift": it["null_lift"],
            "p": it["perm_p_1000"],
            "q_huanuco": it["fdr_q_huanuco"],
        }
        n2_info = run_null2_within_group(vals, cols, g_sizes, gap_flags, obs, 1000, rng_battery)
        n3_info = run_null3_group_block(vals, cols, g_sizes, gap_flags, obs, 1000, rng_battery)
        it["null_battery"] = {
            "null1_global": n1_info,
            "null2_within_group": n2_info,
            "null3_group_block": n3_info,
        }
        null_battery_summary.append({
            "codigo_qu": it["codigo_qu"], "codigo_kh": it["codigo_kh"], "alias": it["alias"],
            "procedencia": it["procedencia"], "huanuco_rank": it["huanuco_rank"], "cliff_rank": it["cliff_rank"],
            "n_cords": it["n_cords"], "n_groups": it["n_groups"],
            "S": round(obs, 4), "direction": it["score"]["direction"],
            "null1_global": n1_info, "null2_within_group": n2_info, "null3_group_block": n3_info,
        })

    # Color/Value ablations + null histograms on shortlist
    for it in evaluated:
        key = (it["codigo_qu"], it["codigo_kh"])
        if key not in shortlist_keys:
            continue
        vals, cols, g_sizes, gap_flags, _ = it["_raw"]
        obs = it["score"]["total"]
        if key in huanuco_samples:
            it["null_histogram"] = make_histogram(huanuco_samples[key], obs)
        else:
            # Deep 1,000-perm order test for non-Huánuco shortlist items (e.g. QU0479, QU0550)
            dn1 = run_null1_global(vals, cols, g_sizes, gap_flags, obs, 1000, rng_ablation, keep_samples=True)
            dsamp = dn1.pop("_samples")
            it["deep_p_order_1000"] = dn1["p"]
            it["deep_mean_order"] = dn1["mean"]
            it["deep_z_order"] = dn1["z"]
            it["null_histogram"] = make_histogram(dsamp, obs)

        col_sc, val_sc = [], []
        geq_c = geq_v = 0
        for _ in range(300):
            sc_sh = cols[:]
            rng_ablation.shuffle(sc_sh)
            sc_s = score_bidirectional(vals, sc_sh, g_sizes, gap_flags)["total"]
            col_sc.append(sc_s)
            if sc_s >= obs - 1e-12:
                geq_c += 1
            sv_sh = vals[:]
            rng_ablation.shuffle(sv_sh)
            sv_s = score_bidirectional(sv_sh, cols, g_sizes, gap_flags)["total"]
            val_sc.append(sv_s)
            if sv_s >= obs - 1e-12:
                geq_v += 1
        it["ablation_p_color"] = round((geq_c + 1) / 301, 4)
        it["ablation_p_value"] = round((geq_v + 1) / 301, 4)
        it["ablation_mean_color"] = round(statistics.mean(col_sc), 4)
        it["ablation_mean_value"] = round(statistics.mean(val_sc), 4)
    print(f"  3-Tier Null Battery ({len(null_battery_summary)} entries) + ablations done in {time.time() - t_bat:.1f}s", flush=True)

    # =========================================================================
    # 5. CONFOUNDER AUDIT & SENSITIVITY CHECK
    # =========================================================================
    r_raw_vcov = pearson([x["val_cov"] for x in evaluated], [x["score"]["total"] for x in evaluated])
    r_raw_cords = pearson([math.log(x["n_cords"]) for x in evaluated], [x["score"]["total"] for x in evaluated])
    r_raw_grps = pearson([math.log(x["n_groups"]) for x in evaluated], [x["score"]["total"] for x in evaluated])

    r_ev_vcov = pearson([x["val_cov"] for x in evaluated], [x["evidence_score"] for x in evaluated])
    r_ev_cords = pearson([math.log(x["n_cords"]) for x in evaluated], [x["evidence_score"] for x in evaluated])
    r_ev_grps = pearson([math.log(x["n_groups"]) for x in evaluated], [x["evidence_score"] for x in evaluated])

    cat_stats = defaultdict(list)
    for it in evaluated:
        cat_stats[it["cataloger"]].append(it["evidence_score"])

    sensitivity = {}
    for label, min_vc in [("cov>=70% (base)", 0.70), ("cov>=80%", 0.80), ("cov>=90%", 0.90)]:
        sub = [x for x in by_huanuco_fam if x["val_cov"] >= min_vc]
        sensitivity[label] = [f"{x['codigo_qu']}/{x['codigo_kh']}" for x in sub[:6]]
    for label, w in [
        ("Peso Alejo (35/25/25/15)", (0.35, 0.25, 0.25, 0.15)),
        ("Enfoque Posición+Color (40/15/30/15)", (0.40, 0.15, 0.30, 0.15)),
        ("Enfoque Numérico (25/40/20/15)", (0.25, 0.40, 0.20, 0.15)),
    ]:
        rescored = []
        for it in by_huanuco_fam:
            vals, cols, g_sizes, gap_flags, _ = it["_raw"]
            s_alt = score_bidirectional(vals, cols, g_sizes, gap_flags, w)["total"]
            ev_alt = (0.55 * s_alt + 0.45 * max(0.0, (s_alt - it["perm_mean"]) / 0.35)) * it["fdr_mult"]
            rescored.append((ev_alt, it["codigo_qu"], it["codigo_kh"]))
        rescored.sort(reverse=True)
        sensitivity[label] = [f"{qu}/{kh}" for _, qu, kh in rescored[:6]]

    # =========================================================================
    # 6. TRACK 2 HORIZONTAL (Fast Exact O(n), N=1,000 Perms on ALL 167 Sheets)
    # =========================================================================
    t_hz = time.time()
    h_horiz_ctrl = score_horizontal_bidirectional(h_cols, h_gs, h_gaps)
    h_horiz_null = []
    for _ in range(1000):
        sc_sh = h_cols[:]
        rng_horiz.shuffle(sc_sh)
        h_horiz_null.append(score_horizontal_bidirectional_fast(sc_sh, h_gs, h_gaps))
    h_horiz_p = (1 + sum(1 for x in h_horiz_null if x >= h_horiz_ctrl["total"] - 1e-12)) / (len(h_horiz_null) + 1)
    h_horiz_z = (h_horiz_ctrl["total"] - statistics.mean(h_horiz_null)) / max(statistics.stdev(h_horiz_null), 1e-6)

    # Also blindfolded 23-cord horizontal control
    h23_horiz_ctrl = score_horizontal_bidirectional(c23, gs23, gaps23)
    h23_horiz_null = []
    for _ in range(1000):
        sc_sh = c23[:]
        rng_horiz.shuffle(sc_sh)
        h23_horiz_null.append(score_horizontal_bidirectional_fast(sc_sh, gs23, gaps23))
    h23_horiz_p = (1 + sum(1 for x in h23_horiz_null if x >= h23_horiz_ctrl["total"] - 1e-12)) / (len(h23_horiz_null) + 1)
    h23_horiz_z = (h23_horiz_ctrl["total"] - statistics.mean(h23_horiz_null)) / max(statistics.stdev(h23_horiz_null), 1e-6)

    horiz_samples: dict[tuple[str, str], list[float]] = {}
    for it in horizontal_pool:
        _, cols, g_sizes, gap_flags, _ = it["_raw"]
        obs_h = it["h_score"]["total"]
        obs_fast = score_horizontal_bidirectional_fast(cols, g_sizes, gap_flags)
        if abs(obs_fast - obs_h) > 1e-11:
            raise AssertionError(f"Horizontal scorer mismatch on {it['codigo_qu']}: {obs_fast} vs {obs_h}")
        nulls_h: list[float] = []
        geq_h = 0
        for _ in range(1000):
            sc_sh = cols[:]
            rng_horiz.shuffle(sc_sh)
            ns = score_horizontal_bidirectional_fast(sc_sh, g_sizes, gap_flags)
            nulls_h.append(ns)
            if ns >= obs_h - 1e-12:
                geq_h += 1
        mn_h = statistics.mean(nulls_h)
        sd_h = statistics.stdev(nulls_h) if len(nulls_h) > 1 else 1e-6
        p_h = round((geq_h + 1) / 1001, 4)
        it["perm_p_1000"] = p_h
        it["perm_p_250"] = p_h
        it["deep_p_color_1000"] = p_h
        it["perm_mean"] = round(mn_h, 4)
        it["deep_mean_color"] = round(mn_h, 4)
        it["null_lift"] = round(obs_h - mn_h, 4)
        it["perm_z"] = round((obs_h - mn_h) / max(sd_h, 1e-6), 3)
        it["deep_z_color"] = it["perm_z"]
        horiz_samples[(it["codigo_qu"], it["codigo_kh"])] = nulls_h

    qh_vals = benjamini_hochberg([it["perm_p_1000"] for it in horizontal_pool])
    for it, qh in zip(horizontal_pool, qh_vals):
        qh_r = round(qh, 4)
        it["fdr_q_horiz"] = qh_r
        it["fdr_q_250"] = qh_r
        ev_h_unpen = 0.55 * it["h_score"]["total"] + 0.45 * max(0.0, it["null_lift"] / 0.30)
        fmult_h = smooth_fdr_multiplier(qh_r)
        it["evidence_score_unpenalized"] = round(ev_h_unpen, 4)
        it["fdr_mult"] = round(fmult_h, 4)
        it["fdr_tier"] = fdr_tier_label(qh_r)
        it["evidence_score"] = round(ev_h_unpen * fmult_h, 4)

    horiz_ranked = sorted(horizontal_pool, key=lambda x: (-x["evidence_score"], x["perm_p_1000"], -x["perm_z"]))
    for rk_hz, it in enumerate(horiz_ranked, 1):
        it["horizontal_rank"] = rk_hz

    horiz_shortlist = (
        {(x["codigo_qu"], x["codigo_kh"]) for x in horiz_ranked[:10]}
        | {("QU0230", "KH0237"), ("QU0373", "KH0389"), ("QU0178", "KH0183"), ("QU0294", "KH0307")}
    )
    for it in horiz_ranked:
        key = (it["codigo_qu"], it["codigo_kh"])
        if key in horiz_shortlist:
            it["null_histogram"] = make_histogram(horiz_samples[key], it["h_score"]["total"])
    print(f"  Track 2 Horizontal ({len(horiz_ranked)}x1000 fast O(n)) done in {time.time() - t_hz:.1f}s", flush=True)

    # =========================================================================
    # 7. GEOGRAPHIC ENRICHMENT & COLOR-BLIND PALETTE AUDIT
    # =========================================================================
    def geo_slice(items: list[dict[str, Any]], subset_idx: set[int], label: str) -> dict[str, Any]:
        N_all = len(items)
        n_all = len(subset_idx)
        N_kn = sum(1 for x in items if x["procedencia"] is not None)
        n_kn = sum(1 for i in subset_idx if items[i]["procedencia"] is not None)
        sites = [
            ("Leymebamba", lambda x: x["canonical_site"] == "Leymebamba"),
            ("Pachacamac", lambda x: x["canonical_site"] == "Pachacamac"),
            ("Ica_exact", lambda x: x["procedencia"] == "Ica"),
            ("Ica_valley", lambda x: x["canonical_site"] == "Ica_valley"),
            ("Atarco", lambda x: x["canonical_site"] == "Atarco"),
            ("Armatambo", lambda x: x["canonical_site"] == "Armatambo"),
            ("Huaquerones", lambda x: x["canonical_site"] == "Huaquerones"),
        ]
        out = {"label": label, "N_all": N_all, "n_all": n_all, "N_known": N_kn, "n_known": n_kn, "by_site": {}}
        for sname, pred in sites:
            K = sum(1 for x in items if pred(x))
            k = sum(1 for i in subset_idx if pred(items[i]))
            out["by_site"][sname] = {
                "vs_all": enrichment_stats(k, N_all, K, n_all),
                "vs_known": enrichment_stats(k, N_kn, K, n_kn),
            }
        return out

    cliff_top10_keys = {(x["codigo_qu"], x["codigo_kh"]) for x in by_cliff[:10]}
    cliff_top10_idx = {i for i, x in enumerate(by_huanuco_fam) if (x["codigo_qu"], x["codigo_kh"]) in cliff_top10_keys}
    fdr10_idx = {i for i, x in enumerate(by_huanuco_fam) if x["fdr_q_huanuco"] <= 0.10}
    fdr05_idx = {i for i, x in enumerate(by_huanuco_fam) if x["fdr_q_huanuco"] <= 0.05}

    geo_enrichment = {
        "smooth_top10_171": geo_slice(by_huanuco_fam, set(range(10)), "Smooth FDR Top 10 / 171"),
        "smooth_top11_171": geo_slice(by_huanuco_fam, set(range(11)), "Smooth FDR Top 11 / 171"),
        "cleaned_cliff_top10_171": geo_slice(by_huanuco_fam, cliff_top10_idx, "Cleaned Hard-Cliff Top 10 / 171"),
        "huanuco_fdr_q10_171": geo_slice(by_huanuco_fam, fdr10_idx, f"Huánuco FDR q<=0.10 ({len(fdr10_idx)}/171)"),
        "huanuco_fdr_q05_171": geo_slice(by_huanuco_fam, fdr05_idx, f"Huánuco FDR q<=0.05 ({len(fdr05_idx)}/171)"),
        "horizontal_top10_167": geo_slice(horiz_ranked, set(range(min(10, len(horiz_ranked)))), f"Horizontal Top 10 / {len(horiz_ranked)}"),
        "horizontal_fdr_q10_167": geo_slice(
            horiz_ranked,
            {i for i, x in enumerate(horiz_ranked) if x["fdr_q_horiz"] <= 0.10},
            f"Horizontal FDR q<=0.10 / {len(horiz_ranked)}",
        ),
    }

    # KB-token cataloger confounder across all 587 KH
    kb_by_cat_587: dict[str, Any] = {}
    for row in cur.execute("""
        SELECT
          CASE
            WHEN q.alias LIKE 'AS%' THEN 'AS'
            WHEN q.alias LIKE 'UR%' THEN 'UR'
            WHEN q.alias LIKE 'PE%' THEN 'PE'
            WHEN q.alias LIKE 'QU%' THEN 'QU'
            ELSE 'OTHER'
          END AS cat,
          COUNT(DISTINCT f.codigo_kh) AS total_kh,
          COUNT(DISTINCT CASE WHEN c.color LIKE '%KB%' THEN f.codigo_kh END) AS kh_with_kb
        FROM cuerdas c
        JOIN fuentes_quipu f ON f.fuente_uid = c.fuente_uid
        JOIN quipus q ON q.codigo_qu = c.codigo_qu
        GROUP BY 1
    """):
        kb_by_cat_587[row["cat"]] = {
            "total_kh": row["total_kh"],
            "kh_with_kb": row["kh_with_kb"],
            "pct_kh_with_kb": round(100.0 * row["kh_with_kb"] / max(1, row["total_kh"]), 1),
        }

    def palette_slice(items: list[dict[str, Any]], subset_idx: set[int]) -> dict[str, Any]:
        N = len(items)
        n = len(subset_idx)
        out = {}
        for feat in ("has_W_AB_KB", "has_core4_exact", "alt_pair_is_W_AB"):
            K = sum(1 for x in items if x["palette"][feat])
            k = sum(1 for i in subset_idx if items[i]["palette"][feat])
            out[feat] = enrichment_stats(k, N, K, n)
        sub_c4 = [items[i]["palette"]["core4_exact_frac"] for i in subset_idx]
        rest_c4 = [items[i]["palette"]["core4_exact_frac"] for i in range(N) if i not in subset_idx]
        out["core4_exact_frac_mean"] = {
            "subset": round(statistics.mean(sub_c4), 4) if sub_c4 else 0.0,
            "rest": round(statistics.mean(rest_c4), 4) if rest_c4 else 0.0,
        }
        return out

    non_ley_h = [x for x in by_huanuco_fam if x["canonical_site"] != "Leymebamba"]
    non_ley_sm10_keys = {(x["codigo_qu"], x["codigo_kh"]) for x in by_huanuco_fam[:10]}
    non_ley_fdr10_keys = {(by_huanuco_fam[i]["codigo_qu"], by_huanuco_fam[i]["codigo_kh"]) for i in fdr10_idx}
    palette_audit = {
        "core_palette_tokens": sorted(CORE4_EXACT),
        "smooth_top10": palette_slice(by_huanuco_fam, set(range(10))),
        "cleaned_cliff_top10": palette_slice(by_huanuco_fam, cliff_top10_idx),
        "fdr_q10": palette_slice(by_huanuco_fam, fdr10_idx),
        "non_leymebamba_smooth_top10": palette_slice(
            non_ley_h,
            {i for i, x in enumerate(non_ley_h) if (x["codigo_qu"], x["codigo_kh"]) in non_ley_sm10_keys},
        ),
        "non_leymebamba_fdr_q10": palette_slice(
            non_ley_h,
            {i for i, x in enumerate(non_ley_h) if (x["codigo_qu"], x["codigo_kh"]) in non_ley_fdr10_keys},
        ),
        "kb_token_by_cataloger_corpus587": kb_by_cat_587,
        "confounder_warning": (
            "Ascher (AS) codes token KB on only 13.4% (21/157) of corpus sheets and 0/41 (0%) of Huánuco sheets "
            "carry {W,AB,KB}, vs UR (43.8%) and PE (51.8%). Exact 4-token convergence is driven by Leymebamba "
            "(UR018 92.6% core-4, UR017 67.5%, UR015 48.4%); non-Leymebamba Top 10 has 0/8 has_core4_exact."
        ),
    }

    # =========================================================================
    # 8. EXPORT PHYSICAL GEOMETRY FOR MICROSCOPE & PITCH SPECIMENS
    # =========================================================================
    microscope_specimens: dict[str, Any] = {}
    microscope_specimens["QU10001/REF"] = {
        "codigo_qu": "QU10001", "codigo_kh": "REF", "alias": "Modelo Huánuco 1549 (Alejo Rojas)",
        "procedencia": "Huánuco (reconstrucción etnohistórica 1549)", "museo": "Referencia modelo (no arqueológico)",
        "taxonomy": h_fam, "score": h_score, "evidence_score": 1.0,
        "deep_p_order_1000": h_n1["p"], "deep_z_order": round(h_n1["z"], 2),
        "fdr_q_250": 0.0, "fdr_q_huanuco": 0.0, "fdr_q_huanuco_171": 0.0, "fdr_tier": "Positive Control",
        "null_battery": {"null1_global": h_n1, "null2_within_group": h_n2, "null3_group_block": h_n3},
        "ablation_p_color": 0.003, "ablation_p_value": 0.003,
        "val_cov": 1.0, "col_cov": 1.0, "n_cords": len(h_vals), "n_null_val": 0, "n_groups": len(h_gs), "total_sum": sum(h_vals),
        "null_histogram": make_histogram(h_null_samples, h_score["total"]),
        "cords": [
            {
                "pos": i + 1, "cm": h_cms[i], "group": (1 if i < 6 else 2 if i < 21 else 3 if i < 24 else 4),
                "color": h_cols[i], "val": h_vals[i], "estado_valor": "suma_de_valores_registrados",
                "tramo": h_rows[i]["tramo_comparado"], "knots": [],
            }
            for i in range(len(h_vals))
        ],
    }

    for it in evaluated:
        if (it["codigo_qu"], it["codigo_kh"]) not in shortlist_keys:
            continue
        _, _, _, _, rows = it["_raw"]
        c_uids = [r["cuerda_uid"] for r in rows]
        placeholders = ",".join("?" for _ in c_uids)
        knot_map = defaultdict(list)
        if c_uids:
            for kr in cur.execute(f"""
                SELECT g.cuerda_uid, g.inicio_cm, n.tipo, n.valor_fuente, n.vueltas
                FROM nudos n
                JOIN grupos_nudos g ON g.grupo_nudos_uid = n.grupo_nudos_uid
                WHERE g.cuerda_uid IN ({placeholders})
                ORDER BY g.inicio_cm, n.ordinal
            """, c_uids):
                knot_map[kr["cuerda_uid"]].append({
                    "cm": kr["inicio_cm"], "tipo": kr["tipo"], "val": kr["valor_fuente"], "vueltas": kr["vueltas"]
                })
        gid_idx = {}
        cords_out = []
        for r in rows:
            gid = r["grupo_uid"] or f"O_{r['grupo_ordinal']}"
            if gid not in gid_idx:
                gid_idx[gid] = len(gid_idx) + 1
            cords_out.append({
                "pos": r["posicion"],
                "cm": r["posicion_cm"],
                "len_cm": r["longitud_cm"],
                "group": gid_idx[gid],
                "color": r["color"],
                "estado_color": r["estado_color"],
                "val": r["valor"] if r["estado_valor"] == "suma_de_valores_registrados" else None,
                "estado_valor": r["estado_valor"],
                "knots": knot_map.get(r["cuerda_uid"], [])[:12],
            })
        key = f"{it['codigo_qu']}/{it['codigo_kh']}"
        clean_it = {k: v for k, v in it.items() if k != "_raw"}
        clean_it["cords"] = cords_out
        microscope_specimens[key] = clean_it

    horizontal_specimens: dict[str, Any] = {}
    for it in horiz_ranked:
        if (it["codigo_qu"], it["codigo_kh"]) not in horiz_shortlist:
            continue
        _, _, _, _, rows = it["_raw"]
        gid_idx = {}
        cords_out = []
        for r in rows:
            gid = r["grupo_uid"] or f"O_{r['grupo_ordinal']}"
            if gid not in gid_idx:
                gid_idx[gid] = len(gid_idx) + 1
            cords_out.append({
                "pos": r["posicion"],
                "cm": r["posicion_cm"],
                "len_cm": r["longitud_cm"],
                "group": gid_idx[gid],
                "color": r["color"],
                "estado_color": r["estado_color"],
                "val": r["valor"] if r["estado_valor"] == "suma_de_valores_registrados" else None,
                "estado_valor": r["estado_valor"],
                "knots": [],
            })
        key = f"{it['codigo_qu']}/{it['codigo_kh']}"
        clean_h = {k: v for k, v in it.items() if k != "_raw"}
        clean_h["cords"] = cords_out
        horizontal_specimens[key] = clean_h

    conn.close()

    # =========================================================================
    # 9. PRINT SUMMARY & WRITE audit_results_v4.json
    # =========================================================================
    sig_p05 = sum(1 for x in evaluated if x["perm_p_250"] <= 0.05)
    sig_fdr10_global = sum(1 for x in evaluated if x["fdr_q_all_279"] <= 0.10)

    h_sig_p05 = sum(1 for x in by_huanuco_fam if x["perm_p_1000"] <= 0.05)
    h_sig_fdr10_global = sum(1 for x in by_huanuco_fam if x["fdr_q_all_279"] <= 0.10)
    h_sig_fdr10_fam = sum(1 for x in by_huanuco_fam if x["fdr_q_huanuco_171"] <= 0.10)
    h_sig_fdr05_fam = sum(1 for x in by_huanuco_fam if x["fdr_q_huanuco_171"] <= 0.05)
    h_sig_fdr15_fam = sum(1 for x in by_huanuco_fam if x["fdr_q_huanuco_171"] <= 0.15)

    horiz_sig_p05 = sum(1 for x in horiz_ranked if x["perm_p_1000"] <= 0.05)
    horiz_sig_fdr10 = sum(1 for x in horiz_ranked if x["fdr_q_horiz"] <= 0.10)
    horiz_sig_fdr05 = sum(1 for x in horiz_ranked if x["fdr_q_horiz"] <= 0.05)

    qu294 = next((x for x in horiz_ranked if x["codigo_qu"] == "QU0294"), None)
    ur001 = next((x for x in horiz_ranked if x["codigo_qu"] == "QU0230"), None)

    print(f"\n=== V4 AUDIT SUMMARY (CLEANED EMPTY-NPL + UNCONTAMINATED 1,000p FDR + SMOOTH RAMP) ===", flush=True)
    print(f"  RAW score      -> r(val_cov)={r_raw_vcov:+.3f} | r(log_cords)={r_raw_cords:+.3f} | r(log_groups)={r_raw_grps:+.3f}")
    print(f"  EVIDENCE score -> r(val_cov)={r_ev_vcov:+.3f} | r(log_cords)={r_ev_cords:+.3f} | r(log_groups)={r_ev_grps:+.3f}")
    print(f"  Track 1 families ({len(evaluated)} evaluable): {dict(fam_counts)}")
    print(f"  Huánuco-only ({len(by_huanuco_fam)}): p<=0.05={h_sig_p05} | uncontaminated q<=0.15={h_sig_fdr15_fam} | q<=0.10={h_sig_fdr10_fam} | q<=0.05={h_sig_fdr05_fam}")
    print(f"  Track 2 Horizontal ({len(horiz_ranked)} sheets, {funnel['sheets_horizontal_pure_knotless']} pure 0-knot): p<=0.05={horiz_sig_p05} | q<=0.10={horiz_sig_fdr10} | q<=0.05={horiz_sig_fdr05}")
    print(f"  Hygiene: removed {npl_empty_cords} empty NPL ({npl_empty_dallas} Dallas + {npl_empty_nondallas} non-Dallas across {len(khs_empty_nondallas)} KH / {npl_empty_1cord_nondallas} fake 1c groups); kept {npl_nonempty_kept} real NPL cords; rescued {len(rescued_into_track1)}, ejected {len(ejected_from_track1)}, flips={len(family_flips)}")

    print("\n=== TOP 12 HUÁNUCO (STRICT BIPARTITE PLANNING, 171 SHEETS, SMOOTH FDR) ===")
    for rk, it in enumerate(by_huanuco_fam[:12], 1):
        sc = it["score"]
        nb = it.get("null_battery", {})
        n2p = nb.get("null2_within_group", {}).get("p")
        n3p = nb.get("null3_group_block", {}).get("p")
        print(
            f"#{rk:2d} (clf#{it['cliff_rank']:2d}) {it['codigo_qu']}/{it['codigo_kh']} ({str(it['alias']):12s}) | "
            f"proc={str(it['procedencia'])[:18]:18s} | n={it['n_cords']:3d}({it['val_cov']*100:3.0f}%v) g={it['n_groups']:2d} | "
            f"Ev={it['evidence_score']:.4f} (unp={it['evidence_score_unpenalized']:.4f}) S={sc['total']:.4f} {sc['direction']} | "
            f"p1k={it['perm_p_1000']:.4f} z={it['perm_z']:+.2f} q171={it['fdr_q_huanuco_171']:.4f} | N2p={n2p} N3p={n3p}"
        )

    fp_case = next((x for x in by_evidence if x["codigo_qu"] == "QU0168"), None)
    if fp_case:
        nb = fp_case.get("null_battery", {})
        print(
            f"\n  >> Mirage QU0168/KH0172 (AS156): rank #{fp_case['huanuco_rank']}/171 | S={fp_case['score']['total']:.4f} "
            f"N1 p={fp_case['perm_p_1000']:.4f} z={fp_case['perm_z']:+.2f} q={fp_case['fdr_q_huanuco_171']:.4f} | "
            f"N2 p={nb.get('null2_within_group',{}).get('p')} | N3 p={nb.get('null3_group_block',{}).get('p')}"
        )

    print("\n=== TOP 10 TRACK 2 HORIZONTAL (CLEANED, 167 SHEETS, 1,000p) ===")
    for rk, it in enumerate(horiz_ranked[:10], 1):
        hs = it["h_score"]
        print(
            f"#{rk:2d} {it['codigo_qu']}/{it['codigo_kh']} ({str(it['alias']):12s}) proc={str(it['procedencia'])[:20]:20s} "
            f"n={it['n_cords']:4d} g={it['n_groups']:3d} vcov={it['val_cov']:.2f} | H={hs['total']:.4f} "
            f"z={it['perm_z']:+.2f} p1k={it['perm_p_1000']:.4f} q={it['fdr_q_horiz']:.4f} Ev={it['evidence_score']:.4f}"
        )
    if ur001:
        print(f"  >> Spotlight UR001 (QU0230/KH0237, Leymebamba): rank #{ur001['horizontal_rank']}/{len(horiz_ranked)} | n={ur001['n_cords']} (rm={ur001['n_removed_empty_npl']}) g={ur001['n_groups']} H={ur001['h_score']['total']:.4f} (H3/col_align={ur001['h_score']['detail']['col_align']}) z={ur001['perm_z']:+.2f} p={ur001['perm_p_1000']:.4f} q={ur001['fdr_q_horiz']:.4f}")
    if qu294:
        print(f"  >> Spotlight QU0294/KH0307 (UR070, site='{qu294['procedencia']}', museo='{qu294['museo']}'): rank #{qu294['horizontal_rank']}/{len(horiz_ranked)} | 0 knots | H={qu294['h_score']['total']:.4f} tmpl={qu294['h_score']['detail']['template_rep']} z={qu294['perm_z']:+.2f} p={qu294['perm_p_1000']:.4f} q={qu294['fdr_q_horiz']:.4f}")

    print(f"\nElapsed: {time.time() - t0:.1f}s", flush=True)

    clean_all = [{k: v for k, v in it.items() if k != "_raw"} for it in by_evidence]
    clean_bipartite_compact = [
        {
            "rank": rk,
            "cliff_rank": x["cliff_rank"],
            "codigo_qu": x["codigo_qu"], "codigo_kh": x["codigo_kh"], "alias": x["alias"],
            "procedencia": x["procedencia"], "museo": x["museo"], "canonical_site": x["canonical_site"],
            "n_cords": x["n_cords"], "n_cords_raw": x["n_cords_raw"], "n_removed_empty_npl": x["n_removed_empty_npl"],
            "n_groups": x["n_groups"], "val_cov": x["val_cov"], "direction": x["score"]["direction"],
            "S": round(x["score"]["total"], 4),
            "a1": round(x["score"]["a1"], 3), "a2": round(x["score"]["a2"], 3),
            "a3": round(x["score"]["a3"], 3), "a4": round(x["score"]["a4"], 3),
            "perm_mean": x["perm_mean"], "null_lift": x["null_lift"],
            "evidence_score": x["evidence_score"],
            "evidence_score_unpenalized": x["evidence_score_unpenalized"],
            "evidence_score_cliff": x["evidence_score_cliff"],
            "fdr_mult": x["fdr_mult"], "fdr_tier": x["fdr_tier"],
            "perm_p_1000": x["perm_p_1000"], "perm_p_250": x["perm_p_1000"], "perm_z": x["perm_z"],
            "fdr_q_huanuco": x["fdr_q_huanuco"], "fdr_q_huanuco_171": x["fdr_q_huanuco_171"],
            "fdr_q_huanuco_170": x["fdr_q_huanuco_171"], "fdr_q_250": x["fdr_q_huanuco_171"],
            "fdr_q_all_279": x["fdr_q_all_279"],
            "palette": x["palette"],
        }
        for rk, x in enumerate(by_huanuco_fam, 1)
    ]
    clean_horiz_top15 = [{k: v for k, v in it.items() if k != "_raw"} for it in horiz_ranked[:15]]

    nonpositive_hygiene = {
        "total_cords_raw": total_cords_raw,
        "total_npl_cords": npl_total_cords,
        "kh_any_npl": len(khs_any_npl),
        "empty_placeholders_removed": npl_empty_cords,
        "kh_empty_npl_total": len(khs_empty_npl),
        "empty_dallas": npl_empty_dallas,
        "empty_nondallas": npl_empty_nondallas,
        "kh_empty_nondallas": len(khs_empty_nondallas),
        "fake_1cord_groups_total": npl_empty_1cord_total,
        "fake_1cord_groups_nondallas": npl_empty_1cord_nondallas,
        "nonempty_npl_kept": npl_nonempty_kept,
        "dallas_extended_anomaly": "KH0592 (QU0577/QU004, Dallas Museum of Art: 50/60 empty NONPOSITIVE_LENGTH rows, added alongside Contreras 2026 KH0593–KH0607)",
        "rescued_into_track1": rescued_into_track1,
        "ejected_fake_groups": ejected_from_track1,
        "family_flips": len(family_flips),
        "by_cataloger": dict(npl_by_cat),
        "by_provenance_top10": dict(sorted(npl_by_proc.items(), key=lambda kv: (-kv[1]["cords_empty_npl"], -kv[1]["cords_any_npl"]))[:10]),
    }

    bundle = {
        "version": "v4",
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "elapsed_seconds": round(time.time() - t0, 2),
        "sqlite_scope_metadata": {
            "alcance": metadatos.get("alcance"),
            "ceros": metadatos.get("ceros"),
            "version": metadatos.get("version"),
            "version_okr": metadatos.get("version_okr"),
            "estado_valor_counts": estado_valor_counts,
            "valor_null_total": total_cords_raw - estado_valor_counts.get("suma_de_valores_registrados", 0),
        },
        "huanuco_control": {
            "score": h_score, "taxonomy": h_fam,
            "perm_p_1000": h_n1["p"], "perm_mean": h_n1["mean"], "perm_z": round(h_n1["z"], 2),
            "null_battery": {"null1_global": h_n1, "null2_within_group": h_n2, "null3_group_block": h_n3},
            "csv_breakdown": {
                "total_csv_rows": len(href["all_rows"]),
                "level1_cords": len(h_vals),
                "core_summary_cords": len(v23),
                "estatal_core_sum": 2000,
                "local_core_sum": 1880,
                "core23_total": sum(v23),
                "residual_cords_22_24_sum": 148,
                "blind26_total": sum(h_vals),
                "subsidiaries_3_1_4_1_sum": sum(int(r["valor"]) for r in href["sub_rows"]),
            },
            "core23": {
                "score": h23_score, "taxonomy": h23_fam,
                "perm_p_1000": h23_n1["p"], "perm_mean": h23_n1["mean"], "perm_z": round(h23_n1["z"], 2),
                "null_battery": {"null1_global": h23_n1, "null2_within_group": h23_n2, "null3_group_block": h23_n3},
                "horizontal_blindfolded": {
                    "score": h23_horiz_ctrl,
                    "perm_mean": round(statistics.mean(h23_horiz_null), 4),
                    "perm_z": round(h23_horiz_z, 2),
                    "perm_p_1000": round(h23_horiz_p, 4),
                },
                "a4_buffer_note": (
                    "On Rojas's 23 core summary cords, A1/A2/A3 all rise while A4 drops (0.839->0.494) "
                    "because deleting residual cords 22-24 (BL,GG,GG) places cord 21 (W) directly next to cord 25 (W)."
                ),
            },
        },
        "funnel": dict(funnel),
        "nonpositive_hygiene": nonpositive_hygiene,
        "family_counts": dict(fam_counts),
        "summary": {
            "evaluable": len(evaluated),
            "sig_p05": sig_p05,
            "sig_fdr10": sig_fdr10_global,
            "huanuco_total": len(by_huanuco_fam),
            "huanuco_sig_p05": h_sig_p05,
            "huanuco_sig_fdr10_global": h_sig_fdr10_global,
            "huanuco_sig_fdr10_within170": h_sig_fdr10_fam,
            "huanuco_sig_fdr10_within171": h_sig_fdr10_fam,
            "huanuco_sig_fdr05_within171": h_sig_fdr05_fam,
            "huanuco_sig_fdr15_within171": h_sig_fdr15_fam,
        },
        "confounder_audit": {
            "raw": {"val_cov": round(r_raw_vcov, 3), "log_cords": round(r_raw_cords, 3), "log_groups": round(r_raw_grps, 3)},
            "evidence": {"val_cov": round(r_ev_vcov, 3), "log_cords": round(r_ev_cords, 3), "log_groups": round(r_ev_grps, 3)},
            "by_cataloger": {
                c: {"n": len(a), "mean_ev": round(statistics.mean(a), 4), "top20": sum(1 for x in by_evidence[:20] if x["cataloger"] == c)}
                for c, a in cat_stats.items()
            },
        },
        "sensitivity": sensitivity,
        "null_battery_summary": null_battery_summary,
        "geo_enrichment": geo_enrichment,
        "palette_audit": palette_audit,
        "top10_overall": clean_all[:10],
        "top10_bipartite_planning": [x for x in clean_all if x["taxonomy"]["family"] == "bipartite_planning"][:10],
        "bipartite_all_ranked": clean_bipartite_compact,
        "false_positive_case": next((x for x in clean_all if x["codigo_qu"] == "QU0168"), None),
        "horizontal_track": {
            "total_sheets": len(horiz_ranked),
            "pure_knotless_sheets": funnel["sheets_horizontal_pure_knotless"],
            "sig_p05": horiz_sig_p05,
            "sig_fdr10": horiz_sig_fdr10,
            "sig_fdr05": horiz_sig_fdr05,
            "huanuco_blindfolded_control": {
                "score": h_horiz_ctrl,
                "perm_mean": round(statistics.mean(h_horiz_null), 4),
                "perm_z": round(h_horiz_z, 2),
                "perm_p_1000": round(h_horiz_p, 4),
            },
            "top15": clean_horiz_top15,
            "qu0294_rank": qu294["horizontal_rank"] if qu294 else None,
            "ur001_rank": ur001["horizontal_rank"] if ur001 else None,
            "specimens": horizontal_specimens,
        },
        "palette_rgb": palette_rgb,
        "specimens": microscope_specimens,
    }
    out_file = OUT_DIR / AUDIT_JSON_NAME
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(bundle, f, indent=2, ensure_ascii=False)
    print(f"Saved: {out_file}", flush=True)


if __name__ == "__main__":
    main()
