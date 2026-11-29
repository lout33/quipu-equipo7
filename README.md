# Equipo7 · Parecerse no basta (Hackatón Global del Quipu 2026)

> **Equipo:** Equipo7 · Luis (participación remota individual)
> **Preguntas:** Nivel 2 (cinco quipus más cercanos al género Huánuco) y Nivel 3 (cómo distinguir una regularidad real de una coincidencia). También respondemos el Nivel 1.
> **Licencia:** MIT · **Corpus:** no incluido (Bases §8) · **Requisitos:** Python 3.10+ estándar, sin librerías externas.

**Presentación y simulador en vivo (sin datos privados):** <https://lout33.github.io/quipu-equipo7/> (simulador directo en `#9`)
**Video demo (≤ 1 min):** *(pendiente: enlace)*
**Video narrado de la carrera de vallas (42 s):** <https://lout33.github.io/quipu-equipo7/carrera-de-vallas.mp4>

## De qué trata

Buscamos quipus parecidos al modelo de Huánuco 1549. Después pusimos a prueba nuestro propio Top 5 con controles más duros y vimos que parecerse no alcanza. Por eso pasamos a un criterio que sí puede fallar cuerda por cuerda: sumas exactas dentro del propio quipu. *Donde no cuadra, hay una cuerda rota.*

## Qué respondemos

| Nivel | Respuesta corta | Dónde ver el detalle |
|---|---|---|
| **2** · cinco que mejor representan el género | Cinco candidatos más cercanos entre 171 fichas compatibles: `QU0200`, `QU0283`, `QU0031`, `QU0247` y `QU0055` (el sexto, `QU0280`, queda a `Δ = 0.005`). **Es una lista de trabajo para revisar, no una identificación.** | `METODOLOGIA.md §4`, `USO_DEL_CORPUS.md §5` |
| **3** · ¿regularidad o coincidencia? | Separamos la evidencia en tres niveles: tener orden (ganarle al barajado), parecerse a Huánuco bajo controles más duros y tener cuentas exactas que pueden fallar. Solo el tercer nivel nos parece una regularidad verificable. | `METODOLOGIA.md §4–§7` |
| **1** · qué quipus muestran el patrón | Con la estructura exacta de Huánuco, ninguno en esta base (tampoco incluye cuerdas subsidiarias). Con parecido parcial, el Top 5. Con sumas demostrables cuerda por cuerda, 8 fichas (de otros tipos de registro). | `USO_DEL_CORPUS.md` |

## Cifras principales

Todas salen directo de `engine/out/audit_results_v4.json` y `exact_sums/out/`:

- **Embudo:** 600 carpetas QU → 587 fichas KH = **279** completas (171 compatibles con Huánuco + 101 tablas repetitivas + 7 sumas directas) + **167** evaluadas solo con color y posición + **141** excluidas. Nunca convertimos `NULL` en `0` sobre las 12,628 cuerdas sin nudos.
- **Control ciego `QU10001`:** `S = 0.876`, `z = +7.34`, `p = 0.001` (26 cuerdas) y `z = +4.89` en las 23 centrales.
- **Filtro por múltiples pruebas (FDR) en las 171:** 14 pasan `q ≤ 0.10` (11 pasan `q ≤ 0.05`).
- **El Top 5 bajo pruebas más duras (p crudo, sin corrección BH):** al barajar solo dentro de cada grupo (1,000 veces), pasan 2 de 5 (`QU0247` `0.001` y `QU0200` `0.021`). Al cambiar de orden bloques enteros (exacto si hay ≤ 6 grupos, 1,000 veces si hay más), pasan 0 de 5 (`QU0200` solo tiene 2 grupos y no da potencia; incluso el propio `QU10001` con 4 bloques saca `0.125`). **No decimos que estos cinco sean de tipo Huánuco.**
- **Solo color y posición (sin usar números):** 48 de 167 pasan `q ≤ 0.10` (incluyendo 8 quipus sin ningún nudo). Esto muestra orden visual, no significado.
- **Cuentas exactas (la prueba que sí puede fallar):**
  - `QU0168 / AS156` (Pachacamac): 6 de 6 columnas completas cuadran exacto. Las únicas dos que fallan son las dos que tienen cuerdas rotas; faltan 50 y 104, lo que devuelve 2,000 / 2,000 (la misma lectura que publicaron Ascher y Ascher en 1978). Al repetir toda la búsqueda en 20,000 barajados, el azar llegó como máximo a 1.
  - `QU0131` (Ica): 7 de 8 columnas exactas, con una diferencia de 1.
  - 6 fichas de **Inkawasi**: la primera cuerda de cada grupo vale la suma del resto en 66 de 118 grupos completos. De 438 fichas revisadas sin ver su origen, el detector marca 6 y las 6 son de Inkawasi (probabilidad por azar `2.4e-08`, 1 en 41 millones). Esta fórmula ya la publicaron Urton y Chu (2015, 2019): **llegamos a ella a ciegas, no la descubrimos.**

## Límites claros

- No desciframos qué dice ningún quipu ni probamos que alguna ficha sea del género Huánuco.
- Ninguna ficha cumple al mismo tiempo las pruebas duras de parecido y las cuentas exactas. La primera que lo haga sería el primer pariente verificable.
- El Top 5 es sensible a pequeños cambios: `QU0247` (Leymebamba) solo pasa el control dentro del grupo, y la concentración en Leymebamba depende de dónde cortes la lista (2/10, `p = 0.108`; 3/11, `p = 0.019`). Queda como pista, no como hallazgo firme.
- `posicion_cm` vale 0 en 37,523 de 37,526 cuerdas, así que separamos grupos solo con `grupo_uid`. No usamos la separación física en cm (`grupo_inicio_cm`).
- Los detectores de cuentas exactas buscan solo dos formas concretas (cabeceras por columna y primera cuerda del grupo); no revisan todos los tipos posibles de suma. Además, esta base no incluye subsidiarias.
- Una regla muy simple (dos cuerdas vecinas del mismo color) también le gana al barajado en 46–47 % de las fichas. Por eso ganarle al azar solo muestra que hay orden, no parecido con Huánuco.

## Cómo reproducir todo

1. Copia los dos archivos oficiales en `./data/` (no se suben al repo por Bases §8):
   `data/quipus_hackathon.sqlite` y `data/huanuco-QU10001.csv`.
2. Corre el comando desde la raíz del repo (toma unos 2 minutos, con semillas fijas):

```bash
python3 run_all.py
```

Esto genera `engine/out/audit_results_v4.json` y `exact_sums/out/*.json`. Si agregas `--html` (`python3 run_all.py --html`), también crea un explorador local con filas del corpus (está en `.gitignore` y no se publica).

```text
.
├── README.md              # resumen y declaración de IA (§9)
├── METODOLOGIA.md         # reglas, pruebas de azar y límites
├── USO_DEL_CORPUS.md      # entregable #5: qué quipus usamos, filtros y resultados
├── run_all.py             # corre todo en un solo comando
├── engine/                # motor v4 (parecido a Huánuco, 3 controles, FDR, solo color y posición)
├── exact_sums/            # detectores de sumas exactas y sus controles de azar
├── docs/                  # presentación web + simulador local en navegador (GitHub Pages)
└── data/README.md         # dónde colocar los datos oficiales
```

## Uso de herramientas de IA (Bases §9)

Qué herramientas usamos y en qué parte:

- **Gemini 4 Neon (Extra High)**, en Antigravity: motor `engine/analyze_quipu.py` (v1 a v4), limpieza de filas vacías (`NONPOSITIVE_LENGTH`, `KH0592`), los tres controles de azar, el carril de solo color y posición, y `engine/build_findings_html.py`.
- **GPT-6.2 Astra (Max)**, en Droid: revisión independiente del motor v3 (control que mantiene los grupos físicos, suma exacta de referencia de `QU10001` y notas sobre quipus atados). **Su código no está en este repositorio**; solo citamos lo que volvimos a correr en el motor v4.
- **Fable 5.2**, en Droid: carpeta `exact_sums/` (detector de cabeceras por columna, detector de primera cuerda = suma del grupo, controles que repiten toda la búsqueda) y el hilo narrativo.
- **Claude Sonnet 5.5 (High)**, en Antigravity: integración final del repositorio, corrección de textos, presentación web y verificación de que no haya filas del corpus en lo publicado. La imagen de portada (`docs/img/quipu-real.jpg`) fue generada con IA (no es una foto de museo).

**Ningún modelo de IA corre cuando se ejecuta el código:** todo el cálculo, puntaje y ranking es Python estándar determinista. **Trabajo humano (Luis):** definió el problema y el marco histórico a partir de las charlas de Alejo Rojas, Martti Pärssinen y Dhavit Prem y el feedback de mentoría; propuso evaluar aparte las 12,628 cuerdas sin nudos sin inventar ceros; cuestionó el Top 5 hasta girar hacia las cuentas exactas; y decidió qué afirmaciones entran y cuáles no. Puede explicar cada archivo en vivo.

## Datos (Bases §8)

Este repositorio no guarda ni redistribuye el SQLite ni los CSV oficiales, ni salidas con filas del corpus (`out/` y los exploradores locales están en `.gitignore`). La web en `docs/` usa solo resúmenes, dibujos explicativos y los valores de una columna de `AS156`, publicados por Ascher y Ascher en el *Databook* (1978).

## Referencias

- Alejo Rojas Leiva: modelo etnohistórico de Huánuco 1549 (`QU10001`) y charlas de la hackatón.
- Marcia y Robert Ascher (1978): *Code of the Quipu Databook* (Cornell), `AS156` y `AS120`.
- Gary Urton y Alejandro Chu (2015, 2019): *Accounting in the King's Storehouse*; *The Invention of Taxation in the Inka Empire* (*Latin American Antiquity*).
- María Contreras (2026): `arXiv:2607.00185v2` (sesgos de registro y anomalías de Dallas en OKR).
- Manuel Medrano y Ashok Khosla (2024): *How Can Data Science Contribute to Understanding the Khipu Code?* (*Latin American Antiquity*); Ashok Khosla: *Khipu Field Guide*.
- Open Khipu Repository v2.1.0 (`https://doi.org/10.5281/zenodo.18025748`, mediciones de los autores y contribuyentes de OKR; selección de Alejo Rojas y exportación oficial preparada por Anthony Cueva).
- Martti Pärssinen y Jukka Kiviharju: *Textos Andinos*; Dhavit Prem: *Yupana Inka Tawa Pukllay*.
