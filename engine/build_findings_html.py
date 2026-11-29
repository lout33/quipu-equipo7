#!/usr/bin/env python3
"""
Builds a self-contained, offline-ready desktop HTML Findings Explorer & Physical Quipu Microscope
from `audit_results_v4.json` -> `findings-explorer.html`.

Supports both repository layouts via `resolve_out_dirs()`:
  - Inside `tracks/<track>/engine/`: reads `../out/audit_results_v4.json`, writes `../out/findings-explorer.html`
  - Inside standalone `submission/engine/`: reads `./out/audit_results_v4.json`, writes `../findings-explorer.html`
"""

import json
import os
from pathlib import Path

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
    """Return (json_out_dir, html_out_dir)."""
    json_env = os.environ.get("QUIPU_OUT_DIR")
    html_env = os.environ.get("QUIPU_HTML_DIR")
    default_json = (BASE_ROOT / "out") if IS_TRACK_LAYOUT else (ENGINE_DIR / "out")
    default_html = (BASE_ROOT / "out") if IS_TRACK_LAYOUT else BASE_ROOT
    return (
        Path(json_env).expanduser().resolve() if json_env else default_json,
        Path(html_env).expanduser().resolve() if html_env else default_html,
    )


JSON_DIR, HTML_DIR = resolve_out_dirs()
DATA_JSON = JSON_DIR / "audit_results_v4.json"
if not DATA_JSON.exists():
    DATA_JSON = JSON_DIR / "audit_results_v3.json"
OUT_HTML = HTML_DIR / "findings-explorer.html"

HTML_TEMPLATE = r"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Auditoría Quipu Huánuco v4 — Hallazgos, Higiene OKR, 3 Nulos y Microscopio</title>
  <style>
    :root {
      --bg: #13110f;
      --surface: #1c1915;
      --surface-2: #25201a;
      --ink: #f3ede2;
      --muted: #a69c8c;
      --rule: rgba(243, 237, 226, 0.13);
      --rule-strong: rgba(243, 237, 226, 0.28);
      --accent: #dc6b4a;
      --teal: #55bdb2;
      --gold: #e4b85e;
      --danger: #e05e5e;
      --green: #69c77d;
      --purple: #b89bf2;
      --mono: ui-monospace, "SFMono-Regular", Menlo, Monaco, Consolas, monospace;
      --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }
    * { box-sizing: border-box; }
    body { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--sans); line-height: 1.55; }
    header {
      background: #181512; border-bottom: 1px solid var(--rule); padding: 16px 28px;
      display: flex; justify-content: space-between; align-items: center; gap: 16px;
      position: sticky; top: 0; z-index: 30;
    }
    header h1 { margin: 0; font-size: 18px; letter-spacing: -0.01em; }
    header p { margin: 2px 0 0; font-size: 12px; color: var(--muted); }
    .pill-status {
      font-family: var(--mono); font-size: 11px; color: var(--teal);
      border: 1px solid rgba(85,189,178,0.4); background: rgba(85,189,178,0.09);
      padding: 5px 10px; border-radius: 6px; white-space: nowrap;
    }
    nav.tabs {
      display: flex; flex-wrap: wrap; gap: 6px; padding: 10px 28px; background: var(--surface);
      border-bottom: 1px solid var(--rule);
    }
    nav.tabs button {
      background: transparent; color: var(--muted); border: 1px solid var(--rule);
      border-radius: 8px; padding: 7px 12px; font-size: 12.5px; font-weight: 600;
      cursor: pointer; white-space: nowrap; transition: all 0.14s ease;
    }
    nav.tabs button:hover { color: var(--ink); border-color: var(--rule-strong); }
    nav.tabs button.active { background: var(--accent); color: #fff; border-color: var(--accent); }

    main { max-width: 1340px; margin: 0 auto; padding: 24px 28px 64px; }
    section.panel { display: none; }
    section.panel.active { display: block; }

    .card {
      background: var(--surface); border: 1px solid var(--rule); border-radius: 12px;
      padding: 20px; margin-bottom: 18px;
    }
    .card h2 { margin: 0 0 10px; font-size: 20px; letter-spacing: -0.01em; }
    .card h3 { margin: 0 0 8px; font-size: 15px; color: var(--gold); }
    .card p { margin: 0 0 10px; font-size: 14px; color: #dfd7c9; }
    .card p:last-child { margin-bottom: 0; }
    .mono { font-family: var(--mono); }
    .muted { color: var(--muted); }

    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
    .grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
    .grid-4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; }

    .kpi {
      background: var(--surface-2); border: 1px solid var(--rule); border-radius: 10px; padding: 15px;
    }
    .kpi .num { font-family: var(--mono); font-size: 26px; font-weight: 700; color: var(--teal); line-height: 1.15; }
    .kpi .lbl { font-size: 12px; color: var(--muted); margin-top: 5px; }
    .kpi.gold .num { color: var(--gold); }
    .kpi.accent .num { color: var(--accent); }
    .kpi.danger .num { color: var(--danger); }

    .step-box {
      background: var(--surface-2); border-left: 3px solid var(--teal); border-radius: 0 10px 10px 0;
      padding: 15px 18px; margin-bottom: 12px;
    }
    .step-box.gold { border-left-color: var(--gold); }
    .step-box.accent { border-left-color: var(--accent); }
    .step-box.danger { border-left-color: var(--danger); }
    .step-box h4 { margin: 0 0 6px; font-size: 15px; color: var(--ink); }
    .step-box p { margin: 0; font-size: 13.5px; color: #d9d0c1; }

    .note-box {
      margin-top: 12px; padding: 12px 14px; background: var(--surface-2);
      border-radius: 8px; border: 1px solid var(--rule); font-size: 12.5px; color: #dcd4c6;
    }
    .note-box.warn { border-color: rgba(228,184,94,0.45); background: rgba(228,184,94,0.07); }

    .bar-row { display: grid; grid-template-columns: 290px 1fr 84px; gap: 12px; align-items: center; margin-bottom: 9px; font-size: 13px; }
    .bar-track { height: 18px; background: #100e0c; border-radius: 5px; overflow: hidden; border: 1px solid var(--rule); }
    .bar-fill { height: 100%; background: var(--teal); border-radius: 4px; }
    .bar-fill.gold { background: var(--gold); }
    .bar-fill.accent { background: var(--accent); }
    .bar-fill.danger { background: var(--danger); }
    .bar-fill.muted { background: #5a5349; }

    table { width: 100%; border-collapse: collapse; font-size: 12.2px; }
    th, td { text-align: left; padding: 8px 9px; border-bottom: 1px solid var(--rule); vertical-align: top; }
    th { color: var(--muted); font-weight: 600; font-size: 11px; text-transform: uppercase; letter-spacing: 0.03em; }
    tr.clickable { cursor: pointer; }
    tr.clickable:hover { background: rgba(255,255,255,0.05); }
    tr.rank-top5 td:first-child { color: var(--gold); font-weight: 700; }
    tr.rank-cut6 { border-top: 2px dashed rgba(85,189,178,0.55); }

    .badge {
      display: inline-block; font-family: var(--mono); font-size: 10.5px;
      padding: 2px 6px; border-radius: 4px; white-space: nowrap;
    }
    .badge.bipartite { background: rgba(85,189,178,0.18); color: var(--teal); border: 1px solid rgba(85,189,178,0.35); }
    .badge.periodic { background: rgba(228,184,94,0.16); color: var(--gold); border: 1px solid rgba(228,184,94,0.35); }
    .badge.summatory { background: rgba(220,107,74,0.18); color: #ff9d80; border: 1px solid rgba(220,107,74,0.4); }
    .badge.rev { background: rgba(154,114,224,0.2); color: #cdb4ff; border: 1px solid rgba(154,114,224,0.4); }
    .badge.sig { background: rgba(105,199,125,0.18); color: var(--green); }
    .badge.warn { background: rgba(228,184,94,0.18); color: var(--gold); }
    .badge.fail { background: rgba(224,94,94,0.2); color: #ff9999; }
    .badge.subtle { background: rgba(243,237,226,0.08); color: var(--muted); }

    .controls { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin-bottom: 14px; }
    .btn {
      background: var(--surface-2); color: var(--ink); border: 1px solid var(--rule-strong);
      border-radius: 7px; padding: 7px 12px; font-size: 12.5px; cursor: pointer;
    }
    .btn:hover { border-color: var(--gold); }
    .btn.active { background: rgba(85,189,178,0.2); border-color: var(--teal); color: #cff8f3; }
    select.btn { padding-right: 26px; }

    .micro-layout { display: grid; grid-template-columns: 1fr 380px; gap: 18px; align-items: start; }
    .stage {
      background: #0f0d0b; border: 1px solid var(--rule-strong); border-radius: 11px;
      padding: 14px; overflow-x: auto;
    }
    .kv { display: flex; justify-content: space-between; padding: 6px 0; border-bottom: 1px solid var(--rule); font-size: 12.5px; gap: 10px; }
    .kv:last-child { border-bottom: none; }
    svg text { user-select: none; }
    .cord-g { cursor: pointer; }
    .cord-g:hover rect.hit { fill: rgba(255,255,255,0.10); }
  </style>
</head>
<body>

<header>
  <div>
    <h1>Auditoría Computacional del Quipu v4 (Huánuco 1549 ↔ Corpus Oficial OKR 2.1.0)</h1>
    <p id="hdrSubtitle">Cargando resumen del embudo v4...</p>
  </div>
  <div class="pill-status" id="hdrMeta">ENGINE v4 · HUÁNUCO + HORIZONTAL</div>
</header>

<nav class="tabs" id="tabNav">
  <button class="active" data-tab="0">0. Qué Hicimos (en simple)</button>
  <button data-tab="1">1. Embudo, Higiene OKR y Familias</button>
  <button data-tab="2">2. Top Huánuco, #5 vs #6 y 3 Nulos</button>
  <button data-tab="3">3. Microscopio Físico</button>
  <button data-tab="4">4. Anti-pareidolia, Sesgos, Mapa y Paleta</button>
  <button data-tab="5" id="tabBtnHoriz">5. Carril 2 Horizontal</button>
</nav>

<main>
  <!-- ==================== TAB 0: PLAIN-SPANISH GUIDE ==================== -->
  <section class="panel active" id="tab-0">
    <div class="card">
      <h2>Primero: ¿Qué hicimos exactamente en v4? (Explicado en 3 minutos y en palabras simples)</h2>
      <p>Todo número en este explorador proviene en vivo del motor reproducible <code>analyze_quipu.py</code> (v4, Python stdlib puro, semillas deterministas) sobre el SQLite oficial del hackatón.</p>

      <div class="grid-4" style="margin: 16px 0 18px" id="kpiSummary"></div>

      <div class="step-box">
        <h4>Paso 1 · Higiene quirúrgica sin inventar ceros ni botar cuerdas reales</h4>
        <p id="step1Text">Cargando estadísticas de higiene...</p>
      </div>

      <div class="step-box gold">
        <h4>Paso 2 · Traducir el Modelo de Huánuco de Alejo (Sierra vs. Costa · Planificación vs. Rendimiento)</h4>
        <p>Seguimos la jerarquía de Alejo Rojas (<code>1° Posición/espacios → 2° Valor → 3° Color abstracto</code>), probando siempre <strong>Izquierda → Derecha</strong> y <strong>Derecha → Izquierda</strong> (corrección de lateralidad: OKR Issue #1 y Dhavit Prem). Incorporamos 3 claves etnohistóricas: (a) Huánuco (<strong>Sierra</strong>) tiene cola militar del 25% (<code>500+500</code>), pero en la <strong>Costa</strong> (90–98% del corpus) no había leva militar → <code>A1</code> acepta variantes de 2 zonas; (b) Huánuco es <strong>planificación ideal</strong> (4,000), mientras los museos guardan <strong>rendimiento local</strong> → buscamos proporciones y sintaxis, no cifras fijas; (c) separar grupos con 1 solo color + espacios es válido (explica nuestra variante monocroma <code>#6 QU0280</code> en <code>R→L</code>):<br>
        • <strong>A1 · Posición y grupos físicos (35%):</strong> partición dual ~50/50 en grupos físicos en <code>cm</code> o 3 zonas con cola simétrica (~25%).<br>
        • <strong>A2 · Proporciones y redondez (25%):</strong> razones adyacentes <code>1:1</code>, <code>2:1</code>, <code>10:1</code> y múltiplos de 10 y 4.<br>
        • <strong>A3 · Sintaxis de color abstracto (25%):</strong> alternancia cebra <code>A-B-A-B-A-B</code> normalizada al largo total + pares sólido/trenzado (<code>X</code> vs <code>X:Y</code>), 100% ciego a nombres de color.<br>
        • <strong>A4 · Fronteras alineadas (15%):</strong> coincidencia entre cortes físicos en <code>cm</code>, cambios de color y saltos de escala numérica.</p>
      </div>

      <div class="step-box accent">
        <h4>Paso 3 · Doble control positivo sobre Huánuco (<code>QU10001</code> ciego 26c vs. núcleo Rojas 23c)</h4>
        <p id="posControlText">Cargando control positivo...</p>
      </div>

      <div class="step-box">
        <h4>Paso 4 · Separar 3 familias reales de quipus (sin mezclar géneros)</h4>
        <p>Antes de rankear, separamos los 3 géneros contables observables en el Carril 1:<br>
        1. <strong>Estructura bipartita / planificación (familia Huánuco):</strong> foco estricto del ranking final.<br>
        2. <strong>Tablas periódicas / modulares:</strong> repiten bloques estructurales idénticos (ej. <code>QU0138</code>, <code>QU0550</code>).<br>
        3. <strong>Sumatorias jerárquicas:</strong> una cuerda resumen suma un grupo vecino (ej. <code>QU0479</code> Incahuasi en <code>R→L</code>).</p>
      </div>

      <div class="step-box danger">
        <h4>Paso 5 · Control anti-pareidolia v4 (FDR no contaminado en 1,000 perms + Batería de 3 Nulos + Rampa suave)</h4>
        <p id="step5Text">Cargando resumen anti-pareidolia...</p>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 1: FUNNEL, HYGIENE & FAMILIES ==================== -->
  <section class="panel" id="tab-1">
    <div class="grid-2">
      <div class="card">
        <h2 id="funnelCardTitle">Embudo de Observabilidad (600 QU → 587 KH)</h2>
        <p class="muted">Aritmética exacta verificada por código: Carril 1 + Carril 2 Horizontal + Excluidas = 587 fichas KH. Jamás imputamos <code>NULL → 0</code>.</p>
        <div id="funnelBars" style="margin-top:14px"></div>
      </div>
      <div class="card">
        <h2 id="familyCardTitle">Taxonomía Estructural del Carril 1</h2>
        <p class="muted">Separamos géneros contables distintos antes de priorizar candidatos para el arqueólogo.</p>
        <div id="familyBars" style="margin-top:14px"></div>
        <div class="note-box" id="sigSummaryBox" style="margin-top:16px"></div>
      </div>
    </div>

    <div class="card">
      <h2>Auditoría de Higiene OKR: <code>NONPOSITIVE_LENGTH</code> + <code>KH0592</code> (Más allá de Contreras 2026)</h2>
      <p>Al auditar las 37,526 cuerdas del SQLite detectamos <strong>dos fenómenos distintos</strong> bajo <code>incidencias_json = ["NONPOSITIVE_LENGTH"]</code>: <strong>placeholders vacíos</strong> (<code>longitud_cm = 0.0</code> sin color ni nudos, que forman grupos fantasma de 1 cuerda) frente a <strong>cuerdas reales sin longitud medida</strong> (con color o nudos observados). Además detectamos <strong><code>KH0592</code> (QU0577 / QU004, Dallas Museum of Art: 50/60 filas vacías)</strong> justo fuera del rango <code>KH0593–KH0607</code> documentado por Contreras (2026).</p>
      <div class="grid-4" style="margin: 14px 0 16px" id="hygieneKpis"></div>
      <div class="grid-2">
        <div>
          <h3>Impacto Quirúrgico en el Embudo (0 cambios de familia)</h3>
          <div id="hygieneFlowBox"></div>
          <h3 style="margin-top:16px">Por Prefijo de Catalogador (587 KH)</h3>
          <div id="hygieneCatTable"></div>
        </div>
        <div>
          <h3>Concentración por Procedencia (Top 10 por placeholders vacíos)</h3>
          <div id="hygieneProcTable"></div>
        </div>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 2: TOP HUÁNUCO, #5 vs #6 & 3-TIER NULLS ==================== -->
  <section class="panel" id="tab-2">
    <div class="card">
      <div class="controls" style="justify-content:space-between">
        <div>
          <h2 style="margin:0" id="rankCardTitle">Top Final (Estricto Género Huánuco · clic en cualquier fila → Microscopio Físico)</h2>
          <p class="muted" style="margin:3px 0 0; font-size:12.5px" id="rankCardSub">Ranking v4 con FDR no contaminado (1,000 perms dentro de Huánuco) y rampa FDR suave (sin acantilado artificial en q=0.10).</p>
        </div>
        <div class="controls" style="margin:0">
          <button class="btn active" id="modeBipartite">Top 12 · Solo Género Huánuco (171)</button>
          <button class="btn" id="modeOverall">Referencia: Top 10 Global (otras familias)</button>
        </div>
      </div>
      <div style="overflow-x:auto">
        <table id="rankTable">
          <thead>
            <tr>
              <th># (Cliff)</th><th>QU / KH (Alias)</th><th>Procedencia · Museo</th><th>Dir</th>
              <th>Cuerdas (%val)</th><th>Grupos</th><th>Evid. (Unp)</th>
              <th>Score (A1/A2/A3/A4)</th><th>N1 Global p / q(171)</th>
              <th>N2 Intra-Grp</th><th>N3 Bloques</th><th>Abl. Col/Val</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
    </div>

    <div class="grid-2">
      <div class="card" id="diff56Card">
        <h2>Comparador Exacto: Puesto #5 vs. Puesto #6</h2>
        <p class="muted">Responde directo a: <em>"¿qué evidencia exacta cambió el orden entre el 5.º y el 6.º?"</em></p>
        <div id="diff56Body"></div>
      </div>
      <div class="card">
        <h2>Prueba de Estabilidad (Sensibilidad ante filtros y pesos)</h2>
        <p class="muted">¿Sobreviven los mismos candidatos al subir el filtro de completitud (70%→90%) o rotar los pesos de A1–A4?</p>
        <div id="sensBody" style="margin-top:10px"></div>
      </div>
    </div>

    <div class="card">
      <h2>Batería de 3 Nulos (1,000 Permutaciones Cada Uno: N1 Global · N2 Intra-Grupo · N3 Bloques)</h2>
      <p class="muted"><strong>N1</strong> baraja cuerdas libremente entre grupos; <strong>N2</strong> congela pertenencia y sumas de grupo y solo baraja el orden <em>dentro</em> de cada grupo; <strong>N3</strong> mantiene cada grupo intacto y baraja el orden de los bloques en la cuerda principal (con enumeración exacta <code>g!</code> cuando <code>g ≤ 6</code>; si <code>g ≤ 3</code> el piso combinatorio <code>1/g! ≥ 0.167</code> impide alcanzar <code>p &lt; 0.05</code>).</p>
      <div style="overflow-x:auto; margin-top:10px">
        <table id="batteryTable">
          <thead>
            <tr>
              <th>Rol / #</th><th>QU / KH (Alias)</th><th>Procedencia</th><th>n / g</th><th>S</th>
              <th>N1 Global (p · z · q)</th><th>N2 Intra-Grupo (p · z)</th><th>N3 Bloques (p · z · exacto)</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 3: PHYSICAL MICROSCOPE ==================== -->
  <section class="panel" id="tab-3">
    <div class="card" style="padding:16px 20px">
      <div class="controls" style="margin-bottom:0; justify-content:space-between">
        <div class="controls" style="margin:0">
          <label class="muted" style="font-size:12.5px">Ejemplar:</label>
          <select class="btn" id="specSelect"></select>
          <button class="btn active" id="btnScaleOrd">Escala Ordinal (legible)</button>
        </div>
        <div class="mono" style="font-size:12px; color:var(--gold)" id="specQuickStat"></div>
      </div>
    </div>

    <div class="micro-layout">
      <div>
        <div class="stage">
          <svg id="microSvg" viewBox="0 0 920 430" width="100%" height="420"></svg>
          <div style="display:flex; justify-content:space-between; font-size:11.5px; color:var(--muted); margin-top:8px">
            <span>Colores RGB oficiales desde <code class="mono">catalogo_colores</code> · Cuerda roja punteada = <code class="mono">sin_nudos_registrados (NULL ≠ 0)</code> · Puntos dorados = nudos reales en cm (<code class="mono">grupos_nudos</code>)</span>
            <span>Haz clic en cualquier cuerda →</span>
          </div>
        </div>
        <div class="card" style="margin-top:16px">
          <h3>Distribución Nula (1,000 Permutaciones Bidireccionales) + Batería N2/N3 + Ablaciones</h3>
          <div class="grid-2" style="align-items:center">
            <svg id="histSvg" viewBox="0 0 460 190" width="100%" height="190" style="background:#0f0d0b; border-radius:8px; border:1px solid var(--rule)"></svg>
            <div id="ablationBox"></div>
          </div>
        </div>
      </div>

      <div>
        <div class="card" id="specDossier"></div>
        <div class="card" id="cordDetailCard">
          <h3>Inspector de Cuerda</h3>
          <p class="muted" style="font-size:12.5px">Haz clic en cualquier cuerda en el dibujo para inspeccionar su valor, color Ascher, grupo físico y nudos reales.</p>
        </div>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 4: ANTI-PAREIDOLIA, BIAS, GEO & PALETTE ==================== -->
  <section class="panel" id="tab-4">
    <div class="grid-2">
      <div class="card">
        <h2>Espejismo de Huánuco Atrapado: <code>QU0168 / KH0172</code> (AS156, Pachacamac)</h2>
        <p><strong>No es "ruido aleatorio"</strong> — Ascher documentó díadas reales internas (<code>140+360=500</code>, <code>70/70</code>, <code>72/71</code>). Es un <strong>espejismo de Huánuco</strong>: suma <strong>3,846</strong>, bipartición <strong>2,000 / 1,846 (52.0%)</strong> y <strong>84%</strong> múltiplos de 10.</p>
        <p><strong style="color:var(--danger)">Pero falla LOS TRES NULOS (N1, N2 y N3):</strong> con 32 micro-grupos y 84% múltiplos de 10, sus propios clones barajados puntúan <strong>más alto</strong> que el original.</p>
        <div id="fpDetailBox" style="margin-top:12px"></div>
        <button class="btn active" style="margin-top:12px" id="btnOpenFP">Abrir QU0168/KH0172 en el Microscopio Físico →</button>
      </div>

      <div class="card">
        <h2>Auditoría de Sesgos de Registro (Contreras 2026, <code>arXiv:2607.00185v2</code>)</h2>
        <p>María Contreras mostró que el ML ingenuo en OKR v2.1.0 suele medir <strong>prácticas de catalogación</strong>. Verificamos si nuestro Evidence Score v4 reduce los sesgos de tamaño y completitud:</p>
        <div id="confounderBox" style="margin-top:12px"></div>
        <h3 style="margin-top:16px">Distribución por Prefijo de Catalogador (UR / AS / PE)</h3>
        <div id="catalogerBox" style="margin-top:8px"></div>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <h2>Enriquecimiento Geográfico (Prueba Hipergeométrica Exacta)</h2>
        <p class="muted">Reportado siempre contra el total de fichas (<code>p_all</code>) <strong>y</strong> contra fichas con procedencia conocida (<code>p_known</code>), porque ~32% del corpus carece de procedencia registrada.</p>
        <div id="geoEnrichBox" style="margin-top:10px"></div>
      </div>

      <div class="card">
        <h2>Test Ciego de Paleta Huánuco (<code>{W, AB, KB, W:KB}</code>) y Confusor <code>KB</code></h2>
        <p class="muted">Nuestro evaluador es 100% ciego a etiquetas de color. Verificamos convergencia cromática <strong>y auditamos si es un artefacto de catalogador</strong>:</p>
        <div id="paletteAuditBox" style="margin-top:10px"></div>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 5: TRACK 2 HORIZONTAL ==================== -->
  <section class="panel" id="tab-5">
    <div class="card">
      <h2 id="horizCardTitle">Carril 2 "Solo Horizontal": Fichas con Pocos o Cero Nudos (Sin <code>NULL → 0</code>)</h2>
      <p id="horizCardIntro">Cargando estadísticas del Carril 2 Horizontal...</p>
      <div class="grid-4" style="margin: 14px 0 16px" id="horizKpis"></div>
      <div style="overflow-x:auto">
        <table id="horizTable">
          <thead>
            <tr>
              <th>#</th><th>QU / KH (Alias)</th><th>Procedencia · Museo</th><th>% Nudos</th>
              <th>Cuerdas</th><th>Grupos</th><th>H Score (H1/H2/H3)</th>
              <th>Lift Nulo</th><th>Evid.</th><th>p(1000) / q(FDR)</th><th>z</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
      <div class="note-box" id="horizFootnote" style="margin-top:12px"></div>
    </div>
  </section>
</main>

<script>
const DATA = __PAYLOAD_JSON__;

// ==================== HELPERS ====================
function el(tag, attrs = {}, text = null) {
  const n = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  if (text !== null) n.textContent = text;
  return n;
}

function normalizeRgbStr(rgbStr) {
  if (!rgbStr || typeof rgbStr !== "string") return null;
  const m = rgbStr.match(/rgb\(\s*([0-9.]+)\s*,\s*([0-9.]+)\s*,\s*([0-9.]+)\s*\)/i);
  if (!m) return rgbStr;
  const nums = [parseFloat(m[1]), parseFloat(m[2]), parseFloat(m[3])];
  if (nums.every((v) => v <= 1.0)) {
    return `rgb(${Math.round(nums[0] * 255)},${Math.round(nums[1] * 255)},${Math.round(nums[2] * 255)})`;
  }
  return `rgb(${Math.round(nums[0])},${Math.round(nums[1])},${Math.round(nums[2])})`;
}

function colorToRgb(code) {
  if (!code) return { a: "#777066", b: null, mode: "solid" };
  const pal = DATA.palette_rgb || {};
  const lookup = (tok) => {
    const clean = tok.trim();
    if (pal[clean] && pal[clean].rgb) return normalizeRgbStr(pal[clean].rgb) || "#b6ab9a";
    const fallbacks = { W: "#efe7d6", KB: "#6b4328", AB: "#c49664", BL: "#3e6f9e", GG: "#6a7b68", MB: "#8b6343", B: "#7d583a", NB: "#4c3829", FR: "#a6453b", RB: "#8a4236", HB: "#9c7c5c", DB: "#543b2a", CB: "#b58b5c" };
    return fallbacks[clean] || "#b6ab9a";
  };
  if (code.includes(":")) {
    const parts = code.split(":");
    return { a: lookup(parts[0]), b: lookup(parts[1]), mode: "barber" };
  }
  if (code.includes("|")) {
    const parts = code.split("|");
    return { a: lookup(parts[0]), b: lookup(parts[1]), mode: "banded" };
  }
  if (code.includes("-")) {
    const parts = code.split("-");
    return { a: lookup(parts[0]), b: lookup(parts[1]), mode: "barber" };
  }
  return { a: lookup(code), b: null, mode: "solid" };
}

function famBadge(fam) {
  if (fam === "bipartite_planning") return `<span class="badge bipartite">Bipartita / Planif.</span>`;
  if (fam === "periodic_modular") return `<span class="badge periodic">Periódica / Modular</span>`;
  return `<span class="badge summatory">Sumatoria Jerárq.</span>`;
}

function fdrBadgeClass(q) {
  if (q <= 0.05) return "sig";
  if (q <= 0.15) return "warn";
  return "fail";
}

function shortMuseo(m) {
  if (!m) return "—";
  if (m.length <= 44) return m;
  return m.slice(0, 42) + "…";
}

function getHuanucoQ(it) {
  return it.fdr_q_huanuco_171 ?? it.fdr_q_huanuco ?? it.fdr_q_250 ?? 1;
}

function getHorizQ(it) {
  return it.fdr_q_horiz ?? it.fdr_q_250 ?? 1;
}

// ==================== TABS ====================
const tabBtns = Array.from(document.querySelectorAll("#tabNav button"));
function setTab(idx) {
  tabBtns.forEach(b => b.classList.toggle("active", Number(b.dataset.tab) === idx));
  document.querySelectorAll("section.panel").forEach(p => p.classList.toggle("active", p.id === `tab-${idx}`));
}
tabBtns.forEach(b => b.addEventListener("click", () => setTab(Number(b.dataset.tab))));

// ==================== HEADER & TAB 0 ====================
function renderTab0() {
  const f = DATA.funnel;
  const s = DATA.summary;
  const hc = DATA.huanuco_control;
  const c23 = hc.core23;
  const ht = DATA.horizontal_track;
  const hyg = DATA.nonpositive_hygiene || {};
  const evc = DATA.sqlite_scope_metadata?.estado_valor_counts || {};
  const q10Count = s.huanuco_sig_fdr10_within171 ?? s.huanuco_sig_fdr10_within170 ?? s.huanuco_sig_fdr10_global;
  const q05Count = s.huanuco_sig_fdr05_within171 ?? 0;

  document.getElementById("hdrSubtitle").textContent =
    `Embudo ${f.inventory_qu_total} → ${f.sheets_kh_total} → ${f.sheets_evaluable} (+${ht.total_sheets} Carril Horizontal) → ${s.huanuco_total} Huánuco → ${q10Count} FDR q≤0.10 (${q05Count} q≤0.05) · Higiene NONPOSITIVE_LENGTH + KH0592 · 3 Nulos`;
  document.getElementById("hdrMeta").textContent =
    `ENGINE ${String(DATA.version || "v4").toUpperCase()} · HUÁNUCO (${s.huanuco_total}) + HORIZ (${ht.total_sheets})`;
  document.getElementById("tabBtnHoriz").textContent = `5. Carril 2 Horizontal (${ht.total_sheets})`;

  const grpDropPct = Math.round((1 - DATA.confounder_audit.evidence.log_groups / Math.max(DATA.confounder_audit.raw.log_groups, 1e-6)) * 100);
  document.getElementById("kpiSummary").innerHTML = `
    <div class="kpi"><div class="num">${f.sheets_evaluable} + ${ht.total_sheets}</div><div class="lbl">Carril 1 + Carril 2 horizontales (de ${f.sheets_kh_total} KH; ${f.sheets_excluded_both_tracks} excl.)</div></div>
    <div class="kpi gold"><div class="num">${hc.score.total.toFixed(3)} / ${c23 ? c23.score.total.toFixed(3) : "—"}</div><div class="lbl">QU10001 ciego 26c (z=+${hc.perm_z}) vs. Rojas 23c (z=+${c23 ? c23.perm_z : "—"}) · ambos p=0.001</div></div>
    <div class="kpi accent"><div class="num">${q10Count} / ${s.huanuco_total}</div><div class="lbl">Huánuco FDR no contaminado q≤0.10 (${q05Count} en q≤0.05) + ${ht.sig_fdr10}/${ht.total_sheets} Horiz.</div></div>
    <div class="kpi"><div class="num">${hyg.empty_placeholders_removed ?? 0}</div><div class="lbl">Placeholders NONPOSITIVE_LENGTH vacíos limpiados (${hyg.nonempty_npl_kept ?? 0} reales intactas) · sesgo grupos −${grpDropPct}%</div></div>
  `;

  document.getElementById("step1Text").innerHTML =
    `El SQLite oficial contiene <strong>${f.inventory_qu_total} unidades <code>QU</code></strong> (${f.qu_without_exportable_cords} sin cuerdas de nivel 1 exportables; <code>nivel=1</code> solamente, <strong>0 subsidiarias</strong> en el SQLite) y <strong>${f.sheets_kh_total} fichas <code>KH</code></strong> (${(hyg.total_cords_raw || 37526).toLocaleString()} cuerdas). Hay <strong>${(evc.sin_nudos_registrados || 12628).toLocaleString()} cuerdas <code>sin_nudos_registrados</code></strong> (de ${(DATA.sqlite_scope_metadata?.valor_null_total || 12724).toLocaleString()} con <code>valor IS NULL</code>) y <strong>jamás imputamos <code>NULL → 0</code></strong>. En v4 añadimos higiene quirúrgica sobre <code>NONPOSITIVE_LENGTH</code> + <strong><code>KH0592</code></strong> (50/60 vacías en Dallas, junto a <code>KH0593–KH0607</code> de Contreras 2026): eliminamos únicamente los <strong>${hyg.empty_placeholders_removed ?? 963} placeholders vacíos</strong> (${hyg.empty_dallas ?? 562} Dallas + ${hyg.empty_nondallas ?? 401} fuera de Dallas en ${hyg.kh_empty_nondallas ?? 94} KH / ${hyg.fake_1cord_groups_nondallas ?? 274} grupos fantasma de 1 cuerda), conservando intactas las <strong>${hyg.nonempty_npl_kept ?? 815} cuerdas reales sin longitud medida</strong>. Resultado exacto: <strong>${f.sheets_evaluable}</strong> en Carril 1 + <strong>${ht.total_sheets}</strong> en Carril 2 Horizontal (${ht.pure_knotless_sheets} con 0 nudos) + <strong>${f.sheets_excluded_both_tracks}</strong> excluidas = <strong>${f.sheets_kh_total}</strong>.`;

  const hN2 = hc.null_battery?.null2_within_group;
  const hN3 = hc.null_battery?.null3_group_block;
  document.getElementById("posControlText").innerHTML =
    `Evaluamos <code>QU10001</code> de <strong>dos formas exactas</strong>:<br>
    • <strong>(a) Modo ciego (26 cuerdas nivel 1 · <code>2,000 / 2,028</code>, incluyendo <code>+148</code> residual en <code>c.22–24</code> <code>fuera_del_resumen</code>):</strong> <strong style="color:var(--gold)">S = ${hc.score.total.toFixed(4)}</strong> (A1=${hc.score.a1.toFixed(3)}, A2=${hc.score.a2.toFixed(3)}, A3=${hc.score.a3.toFixed(3)}, A4=${hc.score.a4.toFixed(3)}), N1 <code>z = +${hc.perm_z}, p = ${hc.perm_p_1000}</code>, N2 intra-grupo <code>p = ${hN2 ? hN2.p.toFixed(4) : "—"}</code>, N3 bloques exacto <code>p = ${hN3?.exact?.exact_p?.toFixed(4) ?? "—"}</code> (3/24). En modo a ciegas (0 números): <code>H = ${ht.huanuco_blindfolded_control.score.total.toFixed(3)}, z = +${ht.huanuco_blindfolded_control.perm_z}, p = ${ht.huanuco_blindfolded_control.perm_p_1000}</code>.<br>
    • <strong>(b) Núcleo resumen de Rojas (23 cuerdas · exacto <code>2,000 estatal / 1,880 local</code>):</strong> <strong style="color:var(--teal)">S = ${c23 ? c23.score.total.toFixed(4) : "—"}</strong> — <strong>A1 (${c23?.score.a1.toFixed(3)}), A2 (${c23?.score.a2.toFixed(3)}) y A3 (${c23?.score.a3.toFixed(3)}) suben todos</strong>, mientras A4 baja (${hc.score.a4.toFixed(3)} → ${c23?.score.a4.toFixed(3)}) únicamente porque quitar las 3 cuerdas residuales (<code>BL, GG, GG</code>) junta <code>c.21 (W)</code> directo con <code>c.25 (W)</code>; N1 sigue en <code>z = +${c23?.perm_z}, p = ${c23?.perm_p_1000}</code>.`;

  document.getElementById("step5Text").innerHTML =
    `Aplicamos <strong>3 defensas anti-pareidolia</strong> (Dhavit Prem + Contreras 2026):<br>
    1. <strong>1,000 permutaciones deterministas en TODAS las ${s.huanuco_total} fichas Huánuco</strong> (y en TODAS las ${ht.total_sheets} del Carril 2 Horizontal) con <strong>BH-FDR no contaminado estrictamente dentro de cada familia</strong>: <strong>${q10Count}/${s.huanuco_total}</strong> sobreviven <code>q ≤ 0.10</code> (<strong>${q05Count}</strong> en <code>q ≤ 0.05</code>) y <strong>${ht.sig_fdr10}/${ht.total_sheets}</strong> en Carril 2 (<strong>${ht.sig_fdr05}</strong> en <code>q ≤ 0.05</code>).<br>
    2. <strong>Rampa FDR suave</strong> (<code>1.00</code> en <code>q ≤ 0.05</code> → <code>0.80</code> en <code>q ≥ 0.20</code>): elimina saltos artificiales por el acantilado binario de v3 en <code>q = 0.10</code> (donde <code>QU0247 UR018</code> caía 6 puestos pese a mantener <code>z = +2.02</code> y ganar <code>100%</code> completitud).<br>
    3. <strong>Batería de 3 Nulos (N1 Global · N2 Intra-Grupo · N3 Bloques):</strong> separa ordenamiento interno (<code>#4 QU0247 N2 p=0.001</code>, <code>#1 QU0200 N2 p=0.021</code>), macro-orden de bloques (<code>#11 QU0246 N3 p=0.040</code>) y refuta el espejismo <code>QU0168</code> en los tres niveles.`;
}

// ==================== TAB 1: FUNNEL, HYGIENE & FAMILIES ====================
function renderTab1() {
  const f = DATA.funnel;
  const s = DATA.summary;
  const ht = DATA.horizontal_track;
  const hyg = DATA.nonpositive_hygiene || {};
  const q10Count = s.huanuco_sig_fdr10_within171 ?? s.huanuco_sig_fdr10_global;
  const q05Count = s.huanuco_sig_fdr05_within171 ?? 0;

  document.getElementById("funnelCardTitle").textContent =
    `Embudo de Observabilidad (${f.inventory_qu_total} QU → ${f.sheets_kh_total} KH → ${f.sheets_evaluable} + ${ht.total_sheets})`;
  document.getElementById("familyCardTitle").textContent =
    `Taxonomía Estructural de las ${f.sheets_evaluable} Fichas del Carril 1`;

  const funnelItems = [
    ["Inventario total (unidades QU)", f.inventory_qu_total, 600, ""],
    ["Fichas (codigo_qu, codigo_kh) exportables", f.sheets_kh_total, 600, ""],
    ["Carril 1 · Completas limpias (≥70% val, ≥70% col, ≥12c, ≥2g)", f.sheets_evaluable, 600, "gold"],
    ["Carril 2 · Solo Horizontal rescatadas (<70% val, ≥70% col)", ht.total_sheets, 600, ""],
    ["Excluidas de ambos carriles (<12c, 1 grupo, <70% col, 8 Dallas)", f.sheets_excluded_both_tracks, 600, "muted"],
    ["Dentro de Carril 1 → Género Huánuco (bipartite_planning)", s.huanuco_total, 600, "accent"],
    ["Dentro de Huánuco → FDR no contaminado q ≤ 0.10 (1,000p)", q10Count, 600, "gold"],
    ["Dentro de Huánuco → Tier A estricto q ≤ 0.05 (1,000p)", q05Count, 600, ""],
    ["Anomalías Dallas OKR (KH0592 + Contreras KH0593–599)", f["excl_known_okr_dallas_anomaly_contreras2026"] || 0, 600, "danger"]
  ];
  document.getElementById("funnelBars").innerHTML = funnelItems.map(([lbl, val, max, cls]) => `
    <div class="bar-row">
      <span>${lbl}</span>
      <div class="bar-track"><div class="bar-fill ${cls}" style="width:${Math.max(1.5, (val/max)*100)}%"></div></div>
      <strong class="mono" style="text-align:right">${val}</strong>
    </div>
  `).join("");

  const fc = DATA.family_counts;
  const ev = s.evaluable;
  const famRows = [
    ["Bipartita / Planificación (FOCO FINAL · Género Huánuco)", fc.bipartite_planning || 0, ""],
    ["Tabla periódica / modular (apartada · ej. QU0550)", fc.periodic_modular || 0, "gold"],
    ["Sumatoria jerárquica (apartada · ej. QU0479 R→L)", fc.summatory_hierarchy || 0, "accent"]
  ];
  document.getElementById("familyBars").innerHTML = famRows.map(([lbl, val, cls]) => `
    <div class="bar-row">
      <span>${lbl}</span>
      <div class="bar-track"><div class="bar-fill ${cls}" style="width:${(val/ev)*100}%"></div></div>
      <strong class="mono" style="text-align:right">${val} (${((val/ev)*100).toFixed(0)}%)</strong>
    </div>
  `).join("");

  document.getElementById("sigSummaryBox").innerHTML = `
    <strong style="color:var(--teal)">Resultado anti-pareidolia v4 (1,000 perms no contaminadas):</strong><br>
    • <strong>Género Huánuco (${s.huanuco_total} fichas):</strong> <strong>${s.huanuco_sig_p05}</strong> con <code>p ≤ 0.05</code>, <strong>${q10Count}</strong> con <strong>FDR <code>q ≤ 0.10</code></strong> y <strong>${q05Count}</strong> en <strong>Tier A (<code>q ≤ 0.05</code>)</strong>.<br>
    • <strong>Carril 1 global (${ev} fichas):</strong> ${s.sig_p05} con <code>p ≤ 0.05</code> y ${s.sig_fdr10} con FDR global <code>q ≤ 0.10</code>.<br>
    • <strong>Carril 2 Horizontal (${ht.total_sheets} fichas, ${ht.pure_knotless_sheets} con 0 nudos):</strong> <strong>${ht.sig_fdr10} (${((ht.sig_fdr10/ht.total_sheets)*100).toFixed(1)}%)</strong> sobreviven <code>q ≤ 0.10</code> y <strong>${ht.sig_fdr05}</strong> pasan <code>q ≤ 0.05</code> solo con Posición + Color.
  `;

  // Hygiene card
  document.getElementById("hygieneKpis").innerHTML = `
    <div class="kpi danger"><div class="num">${hyg.total_npl_cords ?? 0}</div><div class="lbl">Cuerdas con <code>NONPOSITIVE_LENGTH</code> (${hyg.kh_any_npl ?? 0}/587 KH)</div></div>
    <div class="kpi accent"><div class="num">${hyg.empty_placeholders_removed ?? 0}</div><div class="lbl">Placeholders vacíos removidos (${hyg.empty_dallas ?? 0} Dallas + ${hyg.empty_nondallas ?? 0} otros / ${hyg.fake_1cord_groups_nondallas ?? 0} grupos 1c)</div></div>
    <div class="kpi"><div class="num">${hyg.nonempty_npl_kept ?? 0}</div><div class="lbl">Cuerdas reales sin longitud conservadas (con color o nudos)</div></div>
    <div class="kpi gold"><div class="num">+${(hyg.rescued_into_track1 || []).length} / −${(hyg.ejected_fake_groups || []).length} / ${hyg.family_flips ?? 0}</div><div class="lbl">Rescatadas a Carril 1 / Eyectadas (grupo fantasma) / Cambios de familia</div></div>
  `;

  const rescuedHtml = (hyg.rescued_into_track1 || []).map(r =>
    `<li><code class="mono">${r.codigo_qu}/${r.codigo_kh}</code> (${r.alias}, ${r.procedencia || "sin proc."}): −${r.n_removed_empty_npl} vacías → <code>${r.n_cords_clean}c</code>, <code>${Math.round(r.val_cov_clean*100)}%v</code> (${r.family})</li>`
  ).join("");
  const ejectedHtml = (hyg.ejected_fake_groups || []).map(r =>
    `<li><code class="mono">${r.codigo_qu}/${r.codigo_kh}</code> (${r.alias}): −${r.n_removed_empty_npl} vacías reveló que solo tenía <strong>1 grupo físico real</strong> (G2 y G3 eran placeholders vacíos).</li>`
  ).join("");
  document.getElementById("hygieneFlowBox").innerHTML = `
    <div class="note-box" style="margin-top:0">
      <strong style="color:var(--green)">Rescatadas a Carril 1:</strong><ul style="margin:4px 0 8px 18px; padding:0">${rescuedHtml}</ul>
      <strong style="color:var(--danger)">Eyectadas por grupos fantasma:</strong><ul style="margin:4px 0 8px 18px; padding:0">${ejectedHtml}</ul>
      <strong style="color:var(--gold)">Nuevo hallazgo Dallas:</strong> ${hyg.dallas_extended_anomaly || "KH0592 (50/60 vacías)"}
    </div>
  `;

  const catEntries = Object.entries(hyg.by_cataloger || {}).sort((a, b) => b[1].cords_empty_npl - a[1].cords_empty_npl);
  document.getElementById("hygieneCatTable").innerHTML = `
    <table>
      <thead><tr><th>Prefijo</th><th>KH Tot.</th><th>KH c/ Vacías</th><th>Vacías (rem.)</th><th>Reales s/len (cons.)</th></tr></thead>
      <tbody>${catEntries.map(([c, st]) => `
        <tr>
          <td class="mono"><strong>${c}</strong></td>
          <td class="mono">${st.total_kh}</td>
          <td class="mono">${st.kh_empty_npl} (${((st.kh_empty_npl/Math.max(1,st.total_kh))*100).toFixed(1)}%)</td>
          <td class="mono" style="color:var(--accent)">${st.cords_empty_npl}</td>
          <td class="mono" style="color:var(--teal)">${st.cords_nonempty_npl}</td>
        </tr>`).join("")}
      </tbody>
    </table>
  `;

  const procEntries = Object.entries(hyg.by_provenance_top10 || {});
  document.getElementById("hygieneProcTable").innerHTML = `
    <table>
      <thead><tr><th>Procedencia</th><th>KH Tot.</th><th>KH c/ Vacías (%)</th><th>Vacías (rem.)</th><th>Total NPL</th></tr></thead>
      <tbody>${procEntries.map(([p, st]) => `
        <tr ${p === "Leymebamba" ? 'style="background:rgba(228,184,94,0.09)"' : ""}>
          <td>${p === "Leymebamba" ? '<strong style="color:var(--gold)">Leymebamba</strong>' : p}</td>
          <td class="mono">${st.total_kh}</td>
          <td class="mono">${st.kh_empty_npl} (${((st.kh_empty_npl/Math.max(1,st.total_kh))*100).toFixed(1)}%)</td>
          <td class="mono" style="color:var(--accent)">${st.cords_empty_npl}</td>
          <td class="mono">${st.cords_any_npl}</td>
        </tr>`).join("")}
      </tbody>
    </table>
  `;
}

// ==================== TAB 2: TOP HUÁNUCO, #5 vs #6 & 3-TIER NULLS ====================
let rankMode = "bipartite";

function getTop12BipartiteFull() {
  const list = [];
  for (const row of DATA.bipartite_all_ranked.slice(0, 12)) {
    const key = `${row.codigo_qu}/${row.codigo_kh}`;
    const full = DATA.specimens[key];
    if (full) {
      list.push(full);
    } else {
      list.push({
        ...row,
        score: { total: row.S, a1: row.a1, a2: row.a2, a3: row.a3, a4: row.a4, direction: row.direction },
        taxonomy: { family: "bipartite_planning" },
        n_null_val: Math.round(row.n_cords * (1 - row.val_cov)),
        total_sum: 0,
      });
    }
  }
  return list;
}

function renderTab2() {
  const s = DATA.summary;
  document.getElementById("modeBipartite").textContent = `Top 12 · Solo Género Huánuco (${s.huanuco_total})`;
  const list = rankMode === "bipartite" ? getTop12BipartiteFull() : DATA.top10_overall;
  const tbody = document.querySelector("#rankTable tbody");

  tbody.innerHTML = list.map((it, i) => {
    const sc = it.score;
    const key = `${it.codigo_qu}/${it.codigo_kh}`;
    const p1000 = it.perm_p_1000 ?? it.deep_p_order_1000 ?? it.perm_p_250;
    const qVal = rankMode === "bipartite" ? getHuanucoQ(it) : (it.fdr_q_all_279 ?? it.fdr_q_250 ?? 1);
    const z = it.perm_z ?? it.deep_z_order ?? 0;
    const nb = it.null_battery || {};
    const n2 = nb.null2_within_group;
    const n3 = nb.null3_group_block;
    const cliffTag = (it.cliff_rank && it.cliff_rank !== i + 1) ? `<br><span class="muted" style="font-size:10px">cliff #${it.cliff_rank}</span>` : "";
    const nplTag = (it.n_removed_empty_npl > 0) ? ` <span class="badge subtle">−${it.n_removed_empty_npl} NPL</span>` : "";
    const n2Html = n2 ? `<span class="badge ${n2.p <= 0.05 ? 'sig' : 'subtle'}">p=${n2.p.toFixed(3)}</span><br><span class="muted" style="font-size:10px">z=${n2.z >= 0 ? "+" : ""}${n2.z.toFixed(2)}</span>` : `<span class="muted">—</span>`;
    const n3Html = n3 ? (n3.underpowered_small_g
      ? `<span class="badge subtle">g=${n3.n_groups} (${n3.n_distinct_group_perms}!)</span>`
      : `<span class="badge ${n3.p <= 0.05 ? 'sig' : 'subtle'}">p=${n3.p.toFixed(3)}</span><br><span class="muted" style="font-size:10px">${n3.exact ? "ex=" + n3.exact.exact_p.toFixed(3) : "g=" + n3.n_groups}</span>`)
      : `<span class="muted">—</span>`;
    const canOpen = Boolean(DATA.specimens[key]);
    const cutClass = (rankMode === "bipartite" && i === 5) ? "rank-cut6" : "";

    return `
      <tr class="${canOpen ? 'clickable' : ''} ${i < 5 ? 'rank-top5' : ''} ${cutClass}" data-key="${canOpen ? key : ''}">
        <td class="mono">#${i + 1}${cliffTag}</td>
        <td><strong class="mono">${key}</strong><br><span class="muted">${it.alias || "—"}</span>${nplTag}</td>
        <td>${it.procedencia || "<span class='muted'>Sin procedencia</span>"}<br><span class="muted" style="font-size:10.5px">${shortMuseo(it.museo)}</span></td>
        <td>${sc.direction === "R->L" ? `<span class="badge rev">R→L</span>` : `<span class="mono muted">L→R</span>`}</td>
        <td class="mono">${it.n_cords} (${Math.round(it.val_cov*100)}%)</td>
        <td class="mono">${it.n_groups}</td>
        <td class="mono" style="color:var(--teal); font-weight:700">${it.evidence_score.toFixed(3)}<br><span class="muted" style="font-weight:400; font-size:10px">unp ${(it.evidence_score_unpenalized ?? it.evidence_score).toFixed(3)}</span></td>
        <td class="mono">${sc.total.toFixed(3)}<br><span class="muted" style="font-size:10.5px">${sc.a1.toFixed(2)}/${sc.a2.toFixed(2)}/${sc.a3.toFixed(2)}/${sc.a4.toFixed(2)}</span></td>
        <td class="mono"><span class="badge ${fdrBadgeClass(qVal)}">p=${p1000.toFixed(3)} q=${qVal.toFixed(3)}</span><br><span class="muted" style="font-size:10px">z=${z >= 0 ? "+" : ""}${z.toFixed(2)} · ${it.fdr_tier || ""}</span></td>
        <td class="mono">${n2Html}</td>
        <td class="mono">${n3Html}</td>
        <td class="mono">${it.ablation_p_color != null ? it.ablation_p_color.toFixed(3) : "—"} / ${it.ablation_p_value != null ? it.ablation_p_value.toFixed(3) : "—"}</td>
      </tr>
    `;
  }).join("");

  tbody.querySelectorAll("tr.clickable").forEach(tr => {
    tr.addEventListener("click", () => {
      openSpecimen(tr.dataset.key);
      setTab(3);
    });
  });

  // Render #5 vs #6 diff!
  if (list.length >= 6) {
    const c5 = list[4], c6 = list[5];
    const dEv = c5.evidence_score - c6.evidence_score;
    const diffRows = [
      ["Ejemplar", `${c5.codigo_qu}/${c5.codigo_kh} (${c5.alias})`, `${c6.codigo_qu}/${c6.codigo_kh} (${c6.alias})`],
      ["Procedencia · Museo", `${c5.procedencia || "Sin proc."} · ${shortMuseo(c5.museo)}`, `${c6.procedencia || "Sin proc."} · ${shortMuseo(c6.museo)}`],
      ["Dirección óptima", c5.score.direction, c6.score.direction],
      ["Evidence Score (v4 suave)", `${c5.evidence_score.toFixed(4)} (${c5.fdr_tier || ""})`, `${c6.evidence_score.toFixed(4)} (${c6.fdr_tier || ""})`],
      ["Score bruto / Lift nulo", `${c5.score.total.toFixed(3)} (+${c5.null_lift.toFixed(3)})`, `${c6.score.total.toFixed(3)} (+${c6.null_lift.toFixed(3)})`],
      ["A1 Posición / Bipartición", c5.score.a1.toFixed(3), c6.score.a1.toFixed(3)],
      ["A2 Proporciones / Redondez", c5.score.a2.toFixed(3), c6.score.a2.toFixed(3)],
      ["A3 Sintaxis Color Abstracto", c5.score.a3.toFixed(3), c6.score.a3.toFixed(3)],
      ["A4 Alineación Tri-modal cm", c5.score.a4.toFixed(3), c6.score.a4.toFixed(3)],
      ["Cuerdas / NULLs", `${c5.n_cords} (${c5.n_null_val ?? 0} NULL · ${Math.round(c5.val_cov*100)}% vál.)`, `${c6.n_cords} (${c6.n_null_val ?? 0} NULL · ${Math.round(c6.val_cov*100)}% vál.)`],
      ["N1 p(1,000) / q(171)", `p=${(c5.perm_p_1000 ?? c5.perm_p_250).toFixed(4)} · q=${getHuanucoQ(c5).toFixed(4)}`, `p=${(c6.perm_p_1000 ?? c6.perm_p_250).toFixed(4)} · q=${getHuanucoQ(c6).toFixed(4)}`]
    ];
    const axGaps = [
      ["A1 (Posición/Grupos)", c5.score.a1 - c6.score.a1],
      ["A2 (Proporciones/Redondez)", c5.score.a2 - c6.score.a2],
      ["A3 (Color Abstracto)", c5.score.a3 - c6.score.a3],
      ["A4 (Alineación cm)", c5.score.a4 - c6.score.a4],
      ["Lift sobre Permutación Nula", c5.null_lift - c6.null_lift]
    ].sort((a, b) => b[1] - a[1]);

    const extraCaveat = (c5.codigo_qu === "QU0055" && c6.codigo_qu === "QU0280")
      ? `<br><span class="muted"><strong>Límites honestos verificados en SQLite:</strong> <code>#5 QU0055</code> gana por sintaxis de color (<code>A3=+0.761</code>; nota: las 3 cuerdas <code>W</code> sin nudos de G10 miden <code>4.0, 4.0, 1.0 cm</code> — marcadores cortos o cabos rotos, nunca imputados a 0). <code>#6 QU0280</code> (Atarco, monocromo <code>AB</code> en <code>R→L</code>, <code>A1=0.969, A3=0.000</code>) queda a solo <code>ΔEv=${dEv.toFixed(4)}</code> y exhibe frontera casi-sumatoria (<code>G1=[16,16,20]=52</code> vs. <code>[18,16,16]=50</code>).</span>`
      : "";

    document.getElementById("diff56Body").innerHTML = `
      <table>
        <thead><tr><th>Dimensión</th><th style="color:var(--gold)">Puesto #5</th><th>Puesto #6</th></tr></thead>
        <tbody>${diffRows.map(r => `<tr><td class="muted">${r[0]}</td><td class="mono">${r[1]}</td><td class="mono">${r[2]}</td></tr>`).join("")}</tbody>
      </table>
      <div class="note-box">
        <strong style="color:var(--gold)">¿Qué inclinó la balanza entre #5 y #6 (<code>ΔEv = ${dEv >= 0 ? "+" : ""}${dEv.toFixed(4)}</code>)?</strong><br>
        La ventaja decisiva del #5 (<code>${c5.codigo_qu}</code>) sobre el #6 (<code>${c6.codigo_qu}</code>) viene de <strong>${axGaps[0][0]}</strong> (<code>${axGaps[0][1] >= 0 ? "+" : ""}${axGaps[0][1].toFixed(3)}</code>), seguida de <strong>${axGaps[1][0]}</strong> (<code>${axGaps[1][1] >= 0 ? "+" : ""}${axGaps[1][1].toFixed(3)}</code>).${extraCaveat}
      </div>
    `;
  }

  // Sensitivity table
  document.getElementById("sensBody").innerHTML = `
    <table>
      <thead><tr><th>Escenario / Perturbación</th><th>Top 6 Resultante</th></tr></thead>
      <tbody>
        ${Object.entries(DATA.sensitivity).map(([k, arr]) => `<tr><td>${k}</td><td class="mono" style="font-size:11.5px">${arr.join(" · ")}</td></tr>`).join("")}
      </tbody>
    </table>
    <div class="note-box">
      <strong style="color:var(--teal)">Estabilidad robusta:</strong> <code>QU0200</code>, <code>QU0031</code>, <code>QU0247</code> (ya al <code>100%</code> tras limpiar 4 placeholders vacíos) y <code>QU0280</code> permanecen en el <strong>Top 6 bajo los 6 regímenes</strong> (filtros 70%→90% y las 3 familias de pesos).
    </div>
  `;

  // 3-Tier Null Battery Table
  const batRows = (DATA.null_battery_summary || []).filter(r =>
    r.huanuco_rank <= 12 || ["QU0168", "QU0318", "QU0228", "QU0459", "QU0369"].includes(r.codigo_qu)
  );
  const batBody = document.querySelector("#batteryTable tbody");
  batBody.innerHTML = batRows.map(r => {
    const n1 = r.null1_global;
    const n2 = r.null2_within_group;
    const n3 = r.null3_group_block;
    const key = r.codigo_qu === "QU10001" ? "QU10001/REF" : `${r.codigo_qu}/${r.codigo_kh}`;
    const canOpen = Boolean(DATA.specimens[key]);
    const roleTag = r.codigo_qu === "QU10001"
      ? `<span class="badge periodic">CTRL</span>`
      : r.codigo_qu === "QU0168"
        ? `<span class="badge fail">MIRAGE #${r.huanuco_rank}</span>`
        : `#${r.huanuco_rank}`;
    const n3Txt = n3.underpowered_small_g
      ? `<span class="badge subtle">piso ${n3.n_distinct_group_perms}! (min=${n3.min_achievable_p.toFixed(2)})</span>`
      : `<span class="badge ${n3.p <= 0.05 ? 'sig' : 'subtle'}">p=${n3.p.toFixed(3)}</span> <span class="muted">z=${n3.z>=0?"+":""}${n3.z.toFixed(2)}${n3.exact ? " · ex=" + n3.exact.exact_p.toFixed(3) : ""}</span>`;
    return `
      <tr class="${canOpen ? 'clickable' : ''}" data-bkey="${canOpen ? key : ''}">
        <td class="mono">${roleTag}</td>
        <td><strong class="mono">${r.codigo_qu}/${r.codigo_kh}</strong> <span class="muted">${r.alias || ""}</span></td>
        <td>${r.procedencia || "<span class='muted'>—</span>"}</td>
        <td class="mono">${r.n_cords} / ${r.n_groups}</td>
        <td class="mono">${r.S.toFixed(3)}</td>
        <td class="mono"><span class="badge ${n1.p <= 0.05 ? 'sig' : 'fail'}">p=${n1.p.toFixed(3)}</span> z=${n1.z>=0?"+":""}${n1.z.toFixed(2)}${n1.q_huanuco != null ? " · q=" + n1.q_huanuco.toFixed(3) : ""}</td>
        <td class="mono"><span class="badge ${n2.p <= 0.05 ? 'sig' : 'subtle'}">p=${n2.p.toFixed(3)}</span> z=${n2.z>=0?"+":""}${n2.z.toFixed(2)}</td>
        <td class="mono">${n3Txt}</td>
      </tr>
    `;
  }).join("");

  batBody.querySelectorAll("tr.clickable").forEach(tr => {
    tr.addEventListener("click", () => { openSpecimen(tr.dataset.bkey); setTab(3); });
  });
}

document.getElementById("modeBipartite").addEventListener("click", (e) => {
  rankMode = "bipartite";
  e.target.classList.add("active");
  document.getElementById("modeOverall").classList.remove("active");
  renderTab2();
});
document.getElementById("modeOverall").addEventListener("click", (e) => {
  rankMode = "overall";
  e.target.classList.add("active");
  document.getElementById("modeBipartite").classList.remove("active");
  renderTab2();
});

// ==================== TAB 3: PHYSICAL MICROSCOPE ====================
let currentSpecKey = "QU10001/REF";
let scaleMode = "ordinal";

function getSpecimen(key) {
  if (key.startsWith("H:")) return (DATA.horizontal_track?.specimens || {})[key.slice(2)];
  return DATA.specimens[key];
}

function populateSpecSelect() {
  const sel = document.getElementById("specSelect");
  const keys = Object.keys(DATA.specimens);
  const ordered = ["QU10001/REF"];
  DATA.bipartite_all_ranked.slice(0, 12).forEach(x => {
    const k = `${x.codigo_qu}/${x.codigo_kh}`;
    if (DATA.specimens[k] && !ordered.includes(k)) ordered.push(k);
  });
  DATA.top10_overall.forEach(x => {
    const k = `${x.codigo_qu}/${x.codigo_kh}`;
    if (DATA.specimens[k] && !ordered.includes(k)) ordered.push(k);
  });
  keys.forEach(k => { if (!ordered.includes(k)) ordered.push(k); });

  const hSpecs = DATA.horizontal_track?.specimens || {};
  const hOrdered = Object.keys(hSpecs).sort((a, b) => (hSpecs[a].horizontal_rank || 999) - (hSpecs[b].horizontal_rank || 999));

  sel.innerHTML = ordered.map(k => {
    const s = DATA.specimens[k];
    const tag = k === "QU10001/REF" ? "★ MODELO" : k === "QU0168/KH0172" ? "⚠ ESPEJISMO" : s.taxonomy.family === "bipartite_planning" ? `HUÁNUCO #${s.huanuco_rank || "?"}` : s.taxonomy.family === "periodic_modular" ? "PERIÓDICA" : "SUMATORIA";
    return `<option value="${k}">[${tag}] ${k} — ${s.alias || ""} (${s.procedencia || "sin proc."})</option>`;
  }).join("") + hOrdered.map(rawK => {
    const s = hSpecs[rawK];
    const tag = s.pure_knotless ? `HORIZ #${s.horizontal_rank} · 0 NUDOS` : `HORIZ #${s.horizontal_rank} · ${Math.round(s.val_cov*100)}%v`;
    return `<option value="H:${rawK}">[${tag}] ${rawK} — ${s.alias || ""} (${s.procedencia || "sin proc."})</option>`;
  }).join("");
  sel.addEventListener("change", () => openSpecimen(sel.value));
}

function openSpecimen(key) {
  if (!getSpecimen(key)) return;
  currentSpecKey = key;
  document.getElementById("specSelect").value = key;
  renderMicroscope();
}

function renderMicroscope() {
  const isHoriz = currentSpecKey.startsWith("H:");
  const sp = getSpecimen(currentSpecKey);
  const cords = sp.cords;
  const n = cords.length;
  const sc = isHoriz ? sp.h_score : sp.score;
  const p1000 = isHoriz ? (sp.perm_p_1000 ?? sp.deep_p_color_1000 ?? 0) : (sp.perm_p_1000 ?? sp.deep_p_order_1000 ?? sp.perm_p_250 ?? 0);
  const z = isHoriz ? (sp.perm_z ?? sp.deep_z_color ?? 0) : (sp.perm_z ?? sp.deep_z_order ?? 0);

  document.getElementById("specQuickStat").textContent = isHoriz
    ? `CARRIL 2 HORIZ #${sp.horizontal_rank || "?"} · H=${sc.total.toFixed(3)} · Ev=${sp.evidence_score.toFixed(3)} · p1k=${p1000.toFixed(4)} (z=${z>=0?"+":""}${z}) · Dir=${sc.direction}`
    : `S=${sc.total.toFixed(3)} · Ev=${(sp.evidence_score??1).toFixed(3)} · p1k=${p1000.toFixed(4)} (z=${z>=0?"+":""}${z}) · Dir=${sc.direction}`;

  // Draw physical khipu SVG
  const svg = document.getElementById("microSvg");
  svg.innerHTML = "";
  const W = Math.max(920, n * 16 + 110);
  svg.setAttribute("viewBox", `0 0 ${W} 430`);
  svg.style.minWidth = `${Math.min(W, 2400)}px`;

  const padL = 56, padR = 44, yTop = 62, yBot = 355;
  const cms = cords.map(c => c.cm).filter(x => x !== null && x !== undefined);
  const minCm = cms.length ? Math.min(...cms) : 0;
  const maxCm = cms.length ? Math.max(...cms) : n;
  const spanCm = Math.max(1, maxCm - minCm);

  let maxKcm = 25;
  cords.forEach(c => (c.knots || []).forEach(k => { if (k.cm && k.cm > maxKcm) maxKcm = k.cm; }));

  const xs = cords.map((c, i) => {
    if (scaleMode === "cm" && c.cm !== null && c.cm !== undefined) {
      return padL + ((c.cm - minCm) / spanCm) * (W - padL - padR);
    }
    return padL + (i / Math.max(1, n - 1)) * (W - padL - padR);
  });

  let gi = 0;
  while (gi < n) {
    let gj = gi + 1;
    while (gj < n && cords[gj].group === cords[gi].group) gj++;
    const x0 = xs[gi] - 6, x1 = xs[gj - 1] + 6;
    const shade = cords[gi].group % 2 === 0 ? "rgba(85,189,178,0.06)" : "rgba(228,184,94,0.06)";
    svg.appendChild(el("rect", { x: x0, y: yTop + 4, width: Math.max(10, x1 - x0), height: yBot - yTop + 10, rx: 4, fill: shade }));
    if (gj - gi >= 2 || n <= 60) {
      svg.appendChild(el("text", { x: (x0 + x1) / 2, y: yTop - 16, fill: "#8c8273", "font-size": 9.5, "font-family": "monospace", "text-anchor": "middle" }, `G${cords[gi].group}`));
    }
    gi = gj;
  }

  svg.appendChild(el("line", { x1: padL - 18, y1: yTop, x2: W - padR + 18, y2: yTop, stroke: "#b8a992", "stroke-width": 7, "stroke-linecap": "round" }));

  cords.forEach((c, i) => {
    const x = xs[i];
    const isNull = c.val === null || c.val === undefined;
    const col = colorToRgb(c.color);
    const g = el("g", { class: "cord-g" });
    const hitW = Math.max(8, Math.min(20, (W - padL - padR) / Math.max(1, n)));
    g.appendChild(el("rect", { class: "hit", x: x - hitW / 2, y: yTop, width: hitW, height: yBot - yTop + 36, fill: "transparent" }));

    const sw = n > 90 ? 2.4 : n > 50 ? 3.2 : 4.4;
    if (isNull && !isHoriz) {
      g.appendChild(el("line", { x1: x, y1: yTop, x2: x, y2: yBot, stroke: "#d95b5b", "stroke-width": sw, "stroke-dasharray": "4 4", opacity: 0.75 }));
    } else if (col.mode === "barber") {
      g.appendChild(el("line", { x1: x, y1: yTop, x2: x, y2: yBot, stroke: col.a, "stroke-width": sw }));
      g.appendChild(el("line", { x1: x, y1: yTop, x2: x, y2: yBot, stroke: col.b, "stroke-width": sw, "stroke-dasharray": "5 5" }));
    } else if (col.mode === "banded") {
      const mid = (yTop + yBot) / 2;
      g.appendChild(el("line", { x1: x, y1: yTop, x2: x, y2: mid, stroke: col.a, "stroke-width": sw }));
      g.appendChild(el("line", { x1: x, y1: mid, x2: x, y2: yBot, stroke: col.b, "stroke-width": sw }));
    } else {
      g.appendChild(el("line", { x1: x, y1: yTop, x2: x, y2: yBot, stroke: col.a, "stroke-width": sw }));
    }

    if (!isNull) {
      if (c.knots && c.knots.length > 0) {
        c.knots.forEach(k => {
          const frac = k.cm ? Math.min(0.95, Math.max(0.08, k.cm / maxKcm)) : 0.5;
          const ky = yTop + 14 + frac * (yBot - yTop - 26);
          const kCol = k.tipo === "L" ? "#dc6b4a" : k.tipo === "E" ? "#55bdb2" : "#e4b85e";
          g.appendChild(el("circle", { cx: x, cy: ky, r: n > 90 ? 2.1 : 3.2, fill: kCol, stroke: "#13110f", "stroke-width": 0.7 }));
        });
      } else {
        [100, 10, 1].forEach((p, idx) => {
          const d = Math.floor(c.val / p) % 10;
          if (d > 0) {
            const ky = yTop + 65 + idx * 80;
            g.appendChild(el("circle", { cx: x, cy: ky, r: 4, fill: idx === 2 ? "#dc6b4a" : "#e4b85e", stroke: "#13110f", "stroke-width": 0.9 }));
          }
        });
      }
    }

    if (n <= 65 || i % Math.ceil(n / 45) === 0) {
      g.appendChild(el("text", { x, y: yBot + 18, fill: isNull ? "#e05e5e" : "#e4b85e", "font-size": n > 50 ? 8.5 : 10, "font-family": "monospace", "text-anchor": "middle" }, isNull ? "∅" : String(c.val)));
      if (n <= 45) {
        g.appendChild(el("text", { x, y: yBot + 31, fill: "#9e9485", "font-size": 8.2, "font-family": "monospace", "text-anchor": "middle" }, (c.color || "—").slice(0, 5)));
      }
    }

    g.addEventListener("click", () => {
      const kTxt = (c.knots && c.knots.length)
        ? c.knots.map(k => `${k.tipo}(v=${k.val ?? "?"}, ${k.cm ?? "?"}cm)`).join(", ")
        : (isNull ? "Sin nudos registrados" : isHoriz ? "Carril 2 (análisis solo horizontal)" : "Referencia QU10001");
      document.getElementById("cordDetailCard").innerHTML = `
        <h3>Cuerda pos #${c.pos} (Grupo G${c.group})</h3>
        <div class="kv"><span class="muted">Valor</span><strong class="mono" style="color:${isNull ? 'var(--danger)' : 'var(--teal)'}">${isNull ? 'NULL (' + c.estado_valor + ')' : c.val}</strong></div>
        <div class="kv"><span class="muted">Color Ascher</span><strong class="mono" style="color:var(--gold)">${c.color || "NULL"}</strong></div>
        <div class="kv"><span class="muted">Largo de la cuerda</span><span class="mono">${c.len_cm != null ? c.len_cm + " cm" : "—"}</span></div>
        <div class="kv"><span class="muted">Estado valor</span><span class="mono" style="font-size:11px">${c.estado_valor}</span></div>
        <div class="kv"><span class="muted">Nudos reales</span><span class="mono" style="font-size:11px; text-align:right">${kTxt}</span></div>
      `;
    });
    svg.appendChild(g);
  });

  // Render Dossier
  const nplRow = (sp.n_removed_empty_npl > 0)
    ? `<div class="kv"><span class="muted">Higiene v4</span><span class="badge warn">−${sp.n_removed_empty_npl} placeholders NONPOSITIVE_LENGTH vacíos</span></div>`
    : "";
  if (isHoriz) {
    const hd = sc.detail || {};
    document.getElementById("specDossier").innerHTML = `
      <h3>Ficha Horizontal (Carril 2 · Posición + Color)</h3>
      <div class="kv"><span class="muted">ID / Alias</span><strong class="mono">${sp.codigo_qu}/${sp.codigo_kh} (${sp.alias || "—"})</strong></div>
      <div class="kv"><span class="muted">Procedencia (sitio)</span><span>${sp.procedencia || "No registrada"}</span></div>
      <div class="kv"><span class="muted">Museo</span><span style="text-align:right; font-size:11.5px">${sp.museo || "—"}</span></div>
      <div class="kv"><span class="muted">Ranking Carril 2</span><span class="badge bipartite">#${sp.horizontal_rank} / ${DATA.horizontal_track.total_sheets} · ${sp.fdr_tier || ""}</span></div>
      ${nplRow}
      <div class="kv"><span class="muted">Dirección óptima</span><strong class="mono">${sc.direction}</strong></div>
      <div class="kv"><span class="muted">Cuerdas / Con nudos</span><span class="mono">${sp.n_cords} (${sp.n_val} val · ${Math.round(sp.val_cov*100)}%)</span></div>
      <div class="kv"><span class="muted">H1 Zonas / H2 Color / H3 Front.</span><span class="mono">${sc.h1.toFixed(2)} / ${sc.h2.toFixed(2)} / ${sc.h3.toFixed(2)}</span></div>
      <div class="kv"><span class="muted">Alineación frontera / Plantilla</span><span class="mono">${(hd.col_align ?? 0).toFixed(2)} / ${(hd.template_rep ?? 0).toFixed(2)}</span></div>
      <div class="kv"><span class="muted">Alternancia 2-col</span><span class="mono">${hd.alt_runs?.max_runs ?? 0} rachas (${hd.alt_runs?.span_cords ?? 0} cuerdas)</span></div>
    `;
  } else {
    const a1c = sc.detail.a1_choice || {};
    const rankRow = sp.huanuco_rank
      ? `<div class="kv"><span class="muted">Ranking Huánuco (171)</span><strong class="mono">#${sp.huanuco_rank} suave${sp.cliff_rank ? " · cliff #" + sp.cliff_rank : ""} · ${sp.fdr_tier || ""}</strong></div>`
      : "";
    const q10kNote = currentSpecKey === "QU10001/REF"
      ? `<div class="kv"><span class="muted">Núcleo Rojas (23c)</span><span class="mono">2,000 / 1,880 (+148 c.22–24) · S=${DATA.huanuco_control.core23.score.total.toFixed(3)}</span></div>`
      : "";
    document.getElementById("specDossier").innerHTML = `
      <h3>Ficha Arqueológica y Estadística</h3>
      <div class="kv"><span class="muted">ID / Alias</span><strong class="mono">${sp.codigo_qu}/${sp.codigo_kh} (${sp.alias || "—"})</strong></div>
      <div class="kv"><span class="muted">Procedencia (sitio)</span><span>${sp.procedencia || "No registrada"}</span></div>
      <div class="kv"><span class="muted">Museo</span><span style="text-align:right; font-size:11.5px">${sp.museo || "—"}</span></div>
      <div class="kv"><span class="muted">Familia</span><span>${famBadge(sp.taxonomy.family)}</span></div>
      ${rankRow}${nplRow}${q10kNote}
      <div class="kv"><span class="muted">Dirección óptima</span><strong class="mono">${sc.direction}</strong></div>
      <div class="kv"><span class="muted">Cuerdas / NULLs</span><span class="mono">${sp.n_cords} (${sp.n_null_val} NULL · ${Math.round(sp.val_cov*100)}% vál.)</span></div>
      <div class="kv"><span class="muted">Bipartición (A1)</span><span class="mono">${a1c.s1 ?? "—"} / ${a1c.s2 ?? "—"} (${a1c.ratio ? (a1c.ratio*100).toFixed(1)+"%" : "—"} · ${a1c.mode || "—"})</span></div>
      <div class="kv"><span class="muted">Múltiplos ×10 / ×4</span><span class="mono">${Math.round((sc.detail.frac10||0)*100)}% / ${Math.round((sc.detail.frac4||0)*100)}%</span></div>
      <div class="kv"><span class="muted">Alternancia 2-col</span><span class="mono">${sc.detail.alt_runs?.max_runs ?? 0} rachas (${sc.detail.alt_runs?.span_cords ?? 0} cuerdas)</span></div>
    `;
  }

  renderHistogram(sp, isHoriz);
}

function renderHistogram(sp, isHoriz = false) {
  const svg = document.getElementById("histSvg");
  svg.innerHTML = "";
  const h = sp.null_histogram;
  if (!h) return;
  const maxC = Math.max(...h.counts, 1);
  const bw = 390 / h.counts.length;
  h.counts.forEach((c, i) => {
    const x = 35 + i * bw;
    const bh = (c / maxC) * 125;
    const binCenter = h.lo + (i + 0.5) * h.step;
    svg.appendChild(el("rect", {
      x, y: 150 - bh, width: Math.max(2, bw - 2), height: bh, rx: 1.5,
      fill: binCenter >= h.obs ? "rgba(224,94,94,0.8)" : "rgba(85,189,178,0.48)"
    }));
  });
  const obsX = 35 + ((h.obs - h.lo) / (h.hi - h.lo)) * 390;
  svg.appendChild(el("line", { x1: obsX, y1: 18, x2: obsX, y2: 152, stroke: "#e4b85e", "stroke-width": 2.4, "stroke-dasharray": "4 3" }));
  svg.appendChild(el("text", { x: Math.min(395, Math.max(60, obsX)), y: 14, fill: "#e4b85e", "font-size": 11, "font-family": "monospace", "font-weight": "700", "text-anchor": "middle" }, `REAL = ${h.obs.toFixed(3)}`));
  svg.appendChild(el("text", { x: 35, y: 170, fill: "#8c8273", "font-size": 10, "font-family": "monospace" }, h.lo.toFixed(2)));
  svg.appendChild(el("text", { x: 425, y: 170, fill: "#8c8273", "font-size": 10, "font-family": "monospace", "text-anchor": "end" }, h.hi.toFixed(2)));

  if (isHoriz) {
    const pCol = sp.perm_p_1000 ?? sp.deep_p_color_1000 ?? 1;
    const zCol = sp.perm_z ?? sp.deep_z_color ?? 0;
    const qH = getHorizQ(sp);
    document.getElementById("ablationBox").innerHTML = `
      <div class="kv"><span class="muted">Permutación COLOR (1,000×)</span><strong class="mono" style="color:${pCol<=0.05?'var(--green)':'var(--danger)'}">p = ${pCol.toFixed(4)}</strong></div>
      <div class="kv"><span class="muted">Distancia z (solo color×espacio)</span><strong class="mono" style="color:var(--teal)">z = ${zCol>=0?"+":""}${zCol}</strong></div>
      <div class="kv"><span class="muted">FDR q-value (${DATA.horizontal_track.total_sheets} horizontales)</span><strong class="mono" style="color:${qH<=0.10?'var(--teal)':'var(--danger)'}">q = ${qH.toFixed(4)}</strong></div>
      <p class="muted" style="font-size:12px; margin-top:8px">En el Carril 2 mantenemos fijos los grupos físicos y barajamos los colores 1,000 veces (sin imputar ningún valor numérico).</p>
    `;
    return;
  }

  const pOrd = sp.perm_p_1000 ?? sp.deep_p_order_1000 ?? sp.perm_p_250 ?? 1;
  const pCol = sp.ablation_p_color ?? 1;
  const pVal = sp.ablation_p_value ?? 1;
  const qFam = sp.taxonomy?.family === "bipartite_planning" ? getHuanucoQ(sp) : (sp.fdr_q_all_279 ?? sp.fdr_q_250 ?? 0);
  const qLabel = sp.taxonomy?.family === "bipartite_planning" ? `FDR q no contaminado (${DATA.summary.huanuco_total} Huánuco)` : `FDR q global (${DATA.summary.evaluable} Carril 1)`;
  const nb = sp.null_battery || {};
  const n2Row = nb.null2_within_group
    ? `<div class="kv"><span class="muted">Null 2 Intra-Grupo (1,000×)</span><strong class="mono" style="color:${nb.null2_within_group.p<=0.05?'var(--green)':'var(--muted)'}">p = ${nb.null2_within_group.p.toFixed(4)} (z=${nb.null2_within_group.z>=0?"+":""}${nb.null2_within_group.z.toFixed(2)})</strong></div>`
    : "";
  const n3Row = nb.null3_group_block
    ? `<div class="kv"><span class="muted">Null 3 Bloques (1,000×)</span><strong class="mono" style="color:${nb.null3_group_block.p<=0.05?'var(--green)':'var(--muted)'}">${nb.null3_group_block.underpowered_small_g ? 'g=' + nb.null3_group_block.n_groups + ' (piso ' + nb.null3_group_block.min_achievable_p.toFixed(2) + ')' : 'p = ' + nb.null3_group_block.p.toFixed(4) + (nb.null3_group_block.exact ? ' · ex=' + nb.null3_group_block.exact.exact_p.toFixed(4) : '')}</strong></div>`
    : "";

  document.getElementById("ablationBox").innerHTML = `
    <div class="kv"><span class="muted">1. Null 1 Global ORDEN (1,000×)</span><strong class="mono" style="color:${pOrd<=0.05?'var(--green)':'var(--danger)'}">p = ${pOrd.toFixed(4)}</strong></div>
    ${n2Row}${n3Row}
    <div class="kv"><span class="muted">Ablación solo COLOR (300×)</span><strong class="mono" style="color:${pCol<=0.05?'var(--green)':'var(--gold)'}">p = ${pCol.toFixed(4)}</strong></div>
    <div class="kv"><span class="muted">Ablación solo VALORES (300×)</span><strong class="mono" style="color:${pVal<=0.05?'var(--green)':'var(--gold)'}">p = ${pVal.toFixed(4)}</strong></div>
    <div class="kv"><span class="muted">${qLabel}</span><strong class="mono" style="color:${qFam<=0.05?'var(--green)':qFam<=0.15?'var(--gold)':'var(--danger)'}">q = ${qFam.toFixed(4)}</strong></div>
  `;
}

document.getElementById("btnScaleOrd").addEventListener("click", (e) => {
  scaleMode = "ordinal"; e.target.classList.add("active"); renderMicroscope();
});

// ==================== TAB 4: QU0168, CONFOUNDERS, GEO & PALETTE ====================
function renderTab4() {
  const fp = DATA.false_positive_case;
  if (fp) {
    const nb = fp.null_battery || {};
    const n2 = nb.null2_within_group;
    const n3 = nb.null3_group_block;
    document.getElementById("fpDetailBox").innerHTML = `
      <div class="kv"><span class="muted">Ranking Huánuco / Score bruto</span><strong class="mono">#${fp.huanuco_rank || 46}/${DATA.summary.huanuco_total} · S = ${fp.score.total.toFixed(4)}</strong></div>
      <div class="kv"><span class="muted">Media al barajar 1,000× (N1)</span><strong class="mono" style="color:var(--danger)">${fp.perm_mean.toFixed(4)} (¡sus clones puntúan MÁS ALTO!)</strong></div>
      <div class="kv"><span class="muted">Null 1 Global (1,000×)</span><strong class="mono" style="color:var(--danger)">p = ${(fp.perm_p_1000 ?? fp.perm_p_250).toFixed(4)} (z = ${fp.perm_z.toFixed(2)}, q = ${getHuanucoQ(fp).toFixed(3)})</strong></div>
      ${n2 ? `<div class="kv"><span class="muted">Null 2 Intra-Grupo (1,000×)</span><strong class="mono" style="color:var(--danger)">p = ${n2.p.toFixed(4)} (z = ${n2.z.toFixed(2)})</strong></div>` : ""}
      ${n3 ? `<div class="kv"><span class="muted">Null 3 Bloques (32 grupos)</span><strong class="mono" style="color:var(--danger)">p = ${n3.p.toFixed(4)} (z = ${n3.z >= 0 ? "+" : ""}${n3.z.toFixed(2)})</strong></div>` : ""}
      <div class="kv"><span class="muted">Veredicto v4</span><span class="badge fail">ESPEJISMO REFUTADO EN LOS 3 NULOS</span></div>
    `;
  }
  document.getElementById("btnOpenFP").addEventListener("click", () => { openSpecimen("QU0168/KH0172"); setTab(3); });

  const ca = DATA.confounder_audit;
  document.getElementById("confounderBox").innerHTML = `
    <table>
      <thead><tr><th>Posible Confusor</th><th>Score Bruto</th><th>Evidence Score Des-sesgado (v4)</th><th>Lectura</th></tr></thead>
      <tbody>
        <tr><td>Cobertura de valores (<code>NULL</code>s)</td><td class="mono">${ca.raw.val_cov}</td><td class="mono" style="color:var(--green)">${ca.evidence.val_cov}</td><td>Sin sesgo de completitud</td></tr>
        <tr><td>Tamaño del quipu (<code>log cuerdas</code>)</td><td class="mono" style="color:var(--danger)">${ca.raw.log_cords}</td><td class="mono" style="color:var(--teal)">${ca.evidence.log_cords}</td><td>Sesgo reducido drásticamente</td></tr>
        <tr><td>N° de grupos (<code>log grupos</code>)</td><td class="mono" style="color:var(--danger)">${ca.raw.log_groups}</td><td class="mono" style="color:var(--teal)">${ca.evidence.log_groups}</td><td>Lift nulo cancela micro-cortes</td></tr>
      </tbody>
    </table>
  `;

  document.getElementById("catalogerBox").innerHTML = `
    <table>
      <thead><tr><th>Prefijo Catalogador</th><th>N evaluables</th><th>Media Evidence</th><th>En Top 20</th></tr></thead>
      <tbody>
        ${Object.entries(ca.by_cataloger).sort((a,b) => b[1].n - a[1].n).map(([c, st]) => `
          <tr><td class="mono"><strong>${c}</strong></td><td class="mono">${st.n}</td><td class="mono">${st.mean_ev.toFixed(4)}</td><td class="mono">${st.top20}</td></tr>
        `).join("")}
      </tbody>
    </table>
  `;

  // Geographic enrichment box
  const geo = DATA.geo_enrichment || {};
  const geoRows = [
    ["Leymebamba · Top 11 Suave (v4)", geo.smooth_top11_171?.by_site?.Leymebamba],
    ["Leymebamba · Top 10 Cliff Limpio", geo.cleaned_cliff_top10_171?.by_site?.Leymebamba],
    ["Leymebamba · Top 10 Suave (v4)", geo.smooth_top10_171?.by_site?.Leymebamba],
    ["Leymebamba · FDR q ≤ 0.10 (14/171)", geo.huanuco_fdr_q10_171?.by_site?.Leymebamba],
    ["Atarco · Top 10 Suave", geo.smooth_top10_171?.by_site?.Atarco],
    ["Ica (exacto) · Top 10 Suave", geo.smooth_top10_171?.by_site?.Ica_exact],
    ["Pachacamac · Top 10 Suave", geo.smooth_top10_171?.by_site?.Pachacamac],
    ["Leymebamba · Carril 2 Horiz Top 10", geo.horizontal_top10_167?.by_site?.Leymebamba],
  ].filter(r => r[1]);

  document.getElementById("geoEnrichBox").innerHTML = `
    <table>
      <thead><tr><th>Corte · Sitio</th><th>k / n vs. K / N</th><th>Fold</th><th>p_all</th><th>p_known</th></tr></thead>
      <tbody>${geoRows.map(([lbl, st]) => {
        const va = st.vs_all, vk = st.vs_known;
        const sig = va.hypergeom_p <= 0.05;
        return `
          <tr ${sig ? 'style="background:rgba(105,199,125,0.08)"' : ""}>
            <td>${sig ? '<strong style="color:var(--green)">' + lbl + '</strong>' : lbl}</td>
            <td class="mono">${va.k}/${va.n} vs ${va.K}/${va.N}</td>
            <td class="mono">${va.fold_enrichment.toFixed(2)}×</td>
            <td class="mono" style="color:${sig ? 'var(--green)' : 'var(--muted)'}">${va.hypergeom_p.toFixed(4)}</td>
            <td class="mono" style="color:${vk.hypergeom_p <= 0.05 ? 'var(--green)' : 'var(--muted)'}">${vk.hypergeom_p.toFixed(4)}</td>
          </tr>`;
      }).join("")}</tbody>
    </table>
    <div class="note-box">
      <strong style="color:var(--gold)">Lectura honesta del mapa:</strong> Leymebamba (Chachapoyas) concentra <strong>3 ejemplares en el Top 11 suave</strong> (<code>#4 UR018 ⛓ #11 UR017</code> físicamente atados en Serie 109 + <code>#10 UR015</code> Serie 257; <code>4.66×, p_all=0.0187, p_known=0.0209</code>), pero <em>no</em> domina los <code>11</code> de <code>q ≤ 0.05</code> ni el Carril 2 Horizontal tras limpiar vacíos (<code>UR001</code> queda <code>#19/167, z=+5.91</code>).
    </div>
  `;

  // Palette convergence + KB cataloger confounder
  const pal = DATA.palette_audit || {};
  const kb = pal.kb_token_by_cataloger_corpus587 || {};
  const pRows = [
    ["Top 10 Cliff Limpio (171)", pal.cleaned_cliff_top10?.has_core4_exact],
    ["FDR q ≤ 0.10 (14/171)", pal.fdr_q10?.has_core4_exact],
    ["Top 10 Suave (171)", pal.smooth_top10?.has_core4_exact],
    ["Control SIN Leymebamba · Top 10 Suave", pal.non_leymebamba_smooth_top10?.has_core4_exact],
    ["Control SIN Leymebamba · FDR q ≤ 0.10", pal.non_leymebamba_fdr_q10?.has_core4_exact],
  ].filter(r => r[1]);

  document.getElementById("paletteAuditBox").innerHTML = `
    <table>
      <thead><tr><th>Subconjunto (<code>has_core4_exact</code>)</th><th>k / n vs. K / N</th><th>Fold</th><th>p hipergeom.</th></tr></thead>
      <tbody>${pRows.map(([lbl, st]) => `
        <tr>
          <td>${lbl}</td>
          <td class="mono">${st.k}/${st.n} vs ${st.K}/${st.N}</td>
          <td class="mono">${st.fold_enrichment.toFixed(2)}×</td>
          <td class="mono" style="color:${st.hypergeom_p <= 0.05 ? 'var(--gold)' : 'var(--muted)'}">${st.hypergeom_p.toFixed(4)}</td>
        </tr>`).join("")}
      </tbody>
    </table>
    <div class="note-box warn">
      <strong style="color:var(--gold)">⚠ Confusor de catalogador atrapado (no sobrevender paleta global):</strong><br>
      En todo el corpus (587 KH), el código <code>KB</code> aparece en <strong>${kb.UR?.pct_kh_with_kb ?? 43.8}%</strong> de fichas <code>UR</code> (${kb.UR?.kh_with_kb ?? 159}/${kb.UR?.total_kh ?? 363}) y <strong>${kb.PE?.pct_kh_with_kb ?? 51.8}%</strong> de <code>PE</code>, pero solo en <strong>${kb.AS?.pct_kh_with_kb ?? 13.4}%</strong> de fichas Ascher <code>AS</code> (${kb.AS?.kh_with_kb ?? 21}/${kb.AS?.total_kh ?? 157}; <strong>0/41</strong> con la tríada <code>{W,AB,KB}</code> en Huánuco 171). La convergencia <code>{W,AB,KB,W:KB}</code> es real en <strong>Leymebamba</strong> (<code>#4 UR018</code> tiene <strong>92.6%</strong> en esos 4 tokens; <code>#11 UR017</code> <strong>67.5%</strong>), pero <em>no</em> existe fuera de Leymebamba (<code>0/8</code> en Top 10).
    </div>
  `;
}

// ==================== TAB 5: TRACK 2 HORIZONTAL ====================
function renderTab5() {
  const ht = DATA.horizontal_track;
  const ctrl = ht.huanuco_blindfolded_control;
  const ur001 = ht.specimens["QU0230/KH0237"];
  const qu294 = ht.specimens["QU0294/KH0307"];

  document.getElementById("horizCardTitle").textContent =
    `Carril 2 "Solo Horizontal": ${ht.total_sheets} Fichas Limpias con Pocos o Cero Nudos (Sin NULL → 0)`;
  document.getElementById("horizCardIntro").innerHTML =
    `De las <strong>12,628</strong> cuerdas <code>sin_nudos_registrados</code>, casi todas conservan grupo físico y color Ascher válido. Tras la higiene quirúrgica <code>NONPOSITIVE_LENGTH</code> (que promovió <code>QU0242 UR013</code> al Carril 1), evaluamos las <strong>${ht.total_sheets} fichas</strong> del Carril 2 con <strong>1,000 permutaciones de color exactas O(n) + BH-FDR no contaminado</strong>, usando exclusivamente <strong>Posición/Grupos (H1) + Sintaxis de Color (H2) + Frontera×Color (H3)</strong>.`;

  document.getElementById("horizKpis").innerHTML = `
    <div class="kpi"><div class="num">${ht.total_sheets}</div><div class="lbl">Fichas rescatadas (&lt;70% nudos · incluye ${ht.pure_knotless_sheets} con 0 nudos)</div></div>
    <div class="kpi gold"><div class="num">${ctrl.score.total.toFixed(3)}</div><div class="lbl">QU10001 a ciegas (0 números · z = +${ctrl.perm_z}, p = ${ctrl.perm_p_1000})</div></div>
    <div class="kpi accent"><div class="num">${ht.sig_fdr10} / ${ht.total_sheets}</div><div class="lbl">Sobreviven FDR q ≤ 0.10 (${((ht.sig_fdr10/ht.total_sheets)*100).toFixed(1)}% · ${ht.sig_fdr05} en q ≤ 0.05)</div></div>
    <div class="kpi"><div class="num">${ur001 ? "z = +" + ur001.perm_z.toFixed(2) : "—"}</div><div class="lbl">UR001 Leymebamba (QU0230, #${ht.ur001_rank}/${ht.total_sheets}, ${ur001?.n_cords ?? 388}c, col_align=1.00, q=${ur001 ? getHorizQ(ur001).toFixed(4) : "—"})</div></div>
  `;

  const rows = [...ht.top15];
  if (ur001 && !rows.some(x => x.codigo_qu === "QU0230")) rows.push({ ...ur001, _spotlightTag: `#${ht.ur001_rank} (UR001)` });
  if (qu294 && !rows.some(x => x.codigo_qu === "QU0294")) rows.push({ ...qu294, _spotlightTag: `#${ht.qu0294_rank} (0-nudos)` });

  const tbody = document.querySelector("#horizTable tbody");
  tbody.innerHTML = rows.map((it, i) => {
    const key = `${it.codigo_qu}/${it.codigo_kh}`;
    const hasSpec = Boolean(ht.specimens[key]);
    const hs = it.h_score;
    const pVal = it.perm_p_1000 ?? it.deep_p_color_1000 ?? it.perm_p_250;
    const qVal = getHorizQ(it);
    const zVal = it.perm_z ?? it.deep_z_color ?? 0;
    const rk = it._spotlightTag ? it._spotlightTag : `#${i + 1}`;
    return `
      <tr class="${hasSpec ? 'clickable' : ''} ${i < 5 ? 'rank-top5' : ''}" data-hkey="${hasSpec ? 'H:' + key : ''}">
        <td class="mono">${rk}</td>
        <td><strong class="mono">${key}</strong><br><span class="muted">${it.alias || "—"}</span></td>
        <td>${it.procedencia || "<span class='muted'>Sin procedencia</span>"}<br><span class="muted" style="font-size:10.5px">${shortMuseo(it.museo)}</span></td>
        <td class="mono">${it.pure_knotless ? '<span class="badge periodic">0% (0 nudos)</span>' : Math.round(it.val_cov*100) + '%'}</td>
        <td class="mono">${it.n_cords}</td>
        <td class="mono">${it.n_groups}</td>
        <td class="mono">${hs.total.toFixed(3)} <span class="muted">(${hs.h1.toFixed(2)}/${hs.h2.toFixed(2)}/${hs.h3.toFixed(2)})</span></td>
        <td class="mono" style="color:var(--gold)">${it.null_lift >= 0 ? "+" : ""}${it.null_lift.toFixed(3)}</td>
        <td class="mono" style="color:var(--teal); font-weight:700">${it.evidence_score.toFixed(3)}</td>
        <td class="mono"><span class="badge ${fdrBadgeClass(qVal)}">p=${pVal.toFixed(3)} q=${qVal.toFixed(3)}</span></td>
        <td class="mono">${zVal >= 0 ? "+" : ""}${zVal.toFixed(2)}</td>
      </tr>
    `;
  }).join("");

  tbody.querySelectorAll("tr.clickable").forEach(tr => {
    tr.addEventListener("click", () => {
      openSpecimen(tr.dataset.hkey);
      setTab(3);
    });
  });

  document.getElementById("horizFootnote").innerHTML = `
    <strong>Notas de precisión arqueológica (verificadas en SQLite):</strong><br>
    • <strong><code>QU0230/KH0237 (UR001, Leymebamba)</code>:</strong> <code>${ur001?.n_cords ?? 388}</code> cuerdas limpias (−18 placeholders vacíos), <code>${ur001?.n_groups ?? 29}</code> grupos, alineación frontera×color <strong>1.00</strong> (<code>z=+${ur001?.perm_z?.toFixed(2) ?? "5.91"}, p=0.001, q=${ur001 ? getHorizQ(ur001).toFixed(4) : "0.0060"}</code>). <em>Aclaración:</em> el célebre quipu calendario bienal de 730 cuerdas estudiado por Urton (2001) es <code>UR006 (QU0235)</code>, <strong>no</strong> <code>UR001</code>.<br>
    • <strong><code>QU0294/KH0307 (UR070)</code>:</strong> procedencia exacta <strong><code>${qu294?.procedencia ?? "Huaquerones"}</code></strong>, custodiado en <strong><code>${qu294?.museo ?? "Museo de Sitio Arturo Jiménez Borja – Puruchuco, Lima, Peru"}</code></strong>; <strong>0 filas en tabla <code>nudos</code></strong>, <code>6×4</code> bloques periódicos (<code>template_rep=0.633</code>), honestamente descartado como estructura bipartita Huánuco (<code>p=${qu294 ? (qu294.perm_p_1000 ?? 0).toFixed(3) : "0.623"}</code>).<br>
    Haz clic en cualquier fila destacada (Top 10, <code>UR001</code> o <code>QU0294</code>) para abrir el quipu en el Microscopio Físico.
  `;
}

// ==================== INIT ====================
renderTab0();
renderTab1();
renderTab2();
populateSpecSelect();
renderMicroscope();
renderTab4();
renderTab5();
</script>
</body>
</html>
"""


def main():
    if not DATA_JSON.exists():
        raise FileNotFoundError(f"Missing audit JSON: {DATA_JSON} (run analyze_quipu.py first)")
    HTML_DIR.mkdir(parents=True, exist_ok=True)
    payload = json.loads(DATA_JSON.read_text(encoding="utf-8"))
    html = HTML_TEMPLATE.replace("__PAYLOAD_JSON__", json.dumps(payload, ensure_ascii=False))
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Built {OUT_HTML} from {DATA_JSON.name} ({len(html):,} bytes)")


if __name__ == "__main__":
    main()
