# Equipo7 · Parecerse no basta — Hackatón Global del Quipu 2026

> **Equipo:** Equipo7 · una persona (Luis) · participación remota/individual.
> **Pregunta principal:** Nivel 2 (Top 5 del género Huánuco) y Nivel 3 (¿regularidad o coincidencia?). También responde Nivel 1.
> **Licencia:** MIT · **Corpus:** no incluido (Bases §8) · **Python:** 3.10+ estándar, sin dependencias.

**Presentación y demo en vivo (sin datos del corpus):** <https://lout33.github.io/quipu-equipo7/>
**Video demo (≤ 1 min):** *(pendiente: enlace)*

## En una frase

Buscamos quipus parecidos a Huánuco 1549, atacamos nuestro propio Top 5 con tres nulos y subimos la vara a algo que **puede fallar cuerda por cuerda**: identidades aritméticas exactas. *Donde no cuadra, hay una cuerda rota.*

## Qué respondemos

| Nivel | Respuesta corta | Dónde |
|---|---|---|
| **2** · cinco que mejor representan el género | Cinco vecinos más cercanos entre 171 fichas del género residual: `QU0200`, `QU0283`, `QU0031`, `QU0247`, `QU0055` (corte #5/#6: `Δ = 0.005`). **Es una lista de trabajo, no una identificación.** | `METODOLOGIA.md §4`, `USO_DEL_CORPUS.md §5` |
| **3** · ¿regularidad o coincidencia? | Tres escalones de evidencia: orden (le gana al barajado), parecido que resiste nulos más duros, y cuentas exactas que pueden fallar. Solo el tercero nos parece una regularidad verificable. | `METODOLOGIA.md §4–§7` |
| **1** · qué quipus muestran el patrón | Con la gramática literal de Huánuco, ninguno en esta vista (no trae subsidiarias). Con parecido parcial, el Top 5. Con contabilidad demostrable, 8 fichas (otros tipos de registro). | `USO_DEL_CORPUS.md` |

## Cifras (todas salen de `engine/out/audit_results_v4.json` y `exact_sums/out/`)

- **Embudo:** 600 QU → 587 fichas KH = **279** Carril 1 (171 residual tipo Huánuco + 101 periódicas + 7 sumatorias) + **167** Carril Horizontal + **141** excluidas. Cero `NULL → 0` sobre 12,628 cuerdas sin nudos.
- **Control ciego `QU10001`:** `S = 0.876`, `z = +7.34`, `p = 0.001` (26 cuerdas) y `z = +4.89` en el núcleo de 23.
- **FDR dentro de las 171:** 14 sobreviven a `q ≤ 0.10` (11 a `q ≤ 0.05`).
- **El Top 5 frente a los nulos más duros (p crudo, 1,000 permutaciones, sin BH):** nulo *dentro del grupo*: 2 de 5 con `p < 0.05` (`QU0247` 0.001, `QU0200` 0.021). Nulo *de bloques* (orden de grupos): 0 de 5 (`QU0200` tiene solo 2 grupos y no tiene potencia). **No decimos que sean Huánuco.**
- **Carril Horizontal (posición + color, sin números):** 48 de 167 con `q ≤ 0.10` (8 sin ningún nudo). Es una prueba de orden, no de significado.
- **Cuentas exactas (la vara que sí puede fallar):**
  - `QU0168 / AS156` (Pachacamac): 6 de 6 identidades comprobables exactas. Las dos columnas que no cuadran son las dos con cuerdas rotas; lo que falta, 50 y 104, devuelve el total 2000/2000 (lectura publicada por Ascher y Ascher, 1978). En 20,000 barajados con búsqueda completa repetida, el máximo fue 1.
  - `QU0131` (Ica): 7 de 8 exactas, una discrepancia de 1.
  - 6 fichas de **Inkawasi**: la primera cuerda del grupo vale la suma del resto en 66 de 118 grupos comprobables; de 438 fichas, el detector marca 6 y las 6 son de Inkawasi (hipergeométrica `2.4e-08`). La fórmula la publicaron Urton y Chu (2015, 2019): **la recuperamos a ciegas, no la descubrimos.**

## Límites que viajan con el resultado

- No desciframos nada ni probamos que ninguna ficha sea del género Huánuco.
- Ninguna ficha cumple a la vez el parecido robusto y la identidad exacta. La primera que lo haga sería el primer pariente verificable.
- El Top 5 es sensible: `QU0247` (Leymebamba) solo aguanta el nulo dentro del grupo; el enriquecimiento de Leymebamba depende del corte (2/10, `p = 0.108`; 3/11, `p = 0.019`). Es una pista.
- `posicion_cm` vale 0 en 37,523 de 37,526 cuerdas: el motor corta grupos solo por `grupo_uid`. No usamos la separación física en cm (`grupo_inicio_cm`).
- Los detectores de cuentas exactas son estrechos (cabeceras por columna y primera cuerda del grupo); no son un censo de todos los quipus con sumas. La vista del reto no trae subsidiarias.
- Una regla trivial (cuerdas vecinas del mismo color) también le gana al barajado en 46–47 % de las fichas: ganarle al azar demuestra orden, no Huánuco.

## Reproducir

1. Coloca los dos archivos oficiales en `./data/` (no se redistribuyen):
   `data/quipus_hackathon.sqlite` y `data/huanuco-QU10001.csv`.
2. Ejecuta (≈ 2 min, semillas deterministas):

```bash
python3 run_all.py
```

Genera `engine/out/audit_results_v4.json` y `exact_sums/out/*.json`. `python3 run_all.py --html` además crea un explorador local con filas del corpus (queda ignorado por git; no se publica).

```text
.
├── README.md              # este archivo + declaración de IA (§9)
├── METODOLOGIA.md         # fórmulas, nulos, límites
├── USO_DEL_CORPUS.md      # entregable #5: qué quipus, cómo se filtraron, qué evidencias
├── run_all.py             # reproducción en un comando
├── engine/                # motor v4 (parecido a Huánuco, 3 nulos, FDR, Carril Horizontal)
├── exact_sums/            # detectores de cuentas exactas y sus nulos
├── docs/                  # presentación web (solo agregados; GitHub Pages)
└── data/README.md         # dónde poner el corpus oficial
```

## Declaración de uso de IA (Bases §9)

Herramientas de IA usadas, y en qué partes:

- **Gemini 4 Neon (Extra High)**, en Antigravity: motor `engine/analyze_quipu.py` (v1 → v4), auditoría forense de datos (`NONPOSITIVE_LENGTH`, `KH0592`), batería de tres nulos, Carril Horizontal y `engine/build_findings_html.py`.
- **GPT-6.2 Astra (Max)**, en Droid: auditoría independiente de las afirmaciones del motor v3 (nulo que conserva grupos físicos, aritmética de referencia de `QU10001`, notas sobre piezas atadas). **Su código no se incluye en este repositorio**; sus hallazgos se citan solo donde los repetimos con el motor v4.
- **Fable 5.2**, en Droid: `exact_sums/` (detector de cabeceras que suman columnas, detector de primera cuerda = suma del grupo, nulos con búsqueda completa repetida) y la propuesta narrativa.
- **Claude Sonnet 5.5 (High)**, en Antigravity: integración final del repositorio, corrección de la documentación, presentación web y verificación de que el paquete no contiene datos del corpus.

**Ningún LLM calcula nada en tiempo de ejecución:** puntuar, clasificar y rankear es Python estándar determinista. **Rol humano (Luis):** formuló el problema y el marco etnohistórico (charlas de Alejo Rojas, Martti Pärssinen y Dhavit Prem y el feedback del checkpoint), la intuición del Carril Horizontal para no tirar las 12,628 cuerdas sin nudos, cuestionó cada resultado hasta el giro hacia las cuentas exactas, y decide qué se afirma y qué no. Puede explicar cada módulo en vivo.

## Datos (Bases §8)

Este repositorio no contiene ni redistribuye el SQLite ni los CSV oficiales, ni salidas con cuerdas del corpus (`out/` y los exploradores locales están en `.gitignore`). La página en `docs/` usa solo agregados, esquemas ilustrativos y los valores de una columna de `AS156`, publicados por Ascher y Ascher en el *Databook* (1978).

## Referencias

- Alejo Rojas Leiva: modelo etnohistórico de Huánuco 1549 (`QU10001`) y charlas del evento.
- Marcia y Robert Ascher (1978): *Code of the Quipu Databook* (Cornell), `AS156`, `AS120`.
- Gary Urton y Carrie Chu (2015, 2019): *Accounting in the King's Storehouse*; *The Invention of Taxation in the Inka Empire* (*Latin American Antiquity*).
- María Contreras (2026): `arXiv:2607.00185v2` (sesgos de captura y anomalías de Dallas).
- Manuel Medrano y Ashok Khosla (2024), Khipu Field Guide, Open Khipu Repository v2.1.0.
- Martti Pärssinen y Jukka Kiviharju: *Textos Andinos*; Dhavit Prem: *Yupana Inka Tawa Pukllay*.
