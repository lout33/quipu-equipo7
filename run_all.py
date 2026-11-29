#!/usr/bin/env python3
"""Reproduce todo el paquete de Equipo7 con la biblioteca estándar de Python 3.10+.

    python3 run_all.py            # motor v4 + detectores de cuentas exactas (~2 min)
    python3 run_all.py --html     # además genera el explorador local (contiene filas del corpus: NO publicar)

Necesita data/quipus_hackathon.sqlite y data/huanuco-QU10001.csv (no se redistribuyen, Bases §8).
Ningún paso llama a un modelo de lenguaje: todo es Python determinista con semillas fijas.
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REQUIRED = [ROOT / "data" / "quipus_hackathon.sqlite", ROOT / "data" / "huanuco-QU10001.csv"]

STEPS = [
    ("Motor v4: higiene, embudo, Top 5, 3 nulos, FDR, Carril Horizontal", "engine/analyze_quipu.py"),
    ("Cuentas exactas A: cabeceras que suman columnas (QU0168, QU0131)", "exact_sums/selfcheck_scan.py"),
    ("Cuentas exactas A: nulos con búsqueda completa repetida", "exact_sums/selfcheck_null.py"),
    ("Cuentas exactas B: primera cuerda del grupo = suma del resto (Inkawasi)", "exact_sums/leader_sum_scan.py"),
    ("QU0168 cuerda por cuerda (tabla de la historia)", "exact_sums/qu0168_verify.py"),
    ("QU0168 contra nulos adicionales", "exact_sums/qu0168_null.py"),
]
HTML_STEP = ("Explorador local (CONTIENE filas del corpus; no se publica)", "engine/build_findings_html.py")


def main() -> int:
    missing = [p for p in REQUIRED if not p.exists()]
    if missing:
        print("Faltan archivos oficiales del corpus (no redistribuidos por Bases §8):")
        for p in missing:
            print(f"  - {p}")
        print("\nColócalos en ./data/ y vuelve a ejecutar `python3 run_all.py`.")
        return 1

    steps = list(STEPS) + ([HTML_STEP] if "--html" in sys.argv[1:] else [])
    t0 = time.time()
    for i, (label, script) in enumerate(steps, 1):
        print(f"\n==> [{i}/{len(steps)}] {label}\n    python3 {script}", flush=True)
        res = subprocess.run([sys.executable, str(ROOT / script)], cwd=str(ROOT))
        if res.returncode != 0:
            print(f"FALLÓ {script} (código {res.returncode})")
            return res.returncode

    print(f"\nListo en {time.time() - t0:.0f} s.")
    print(f"  - Resultados del motor: {ROOT / 'engine' / 'out' / 'audit_results_v4.json'}")
    print(f"  - Cuentas exactas:      {ROOT / 'exact_sums' / 'out'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
