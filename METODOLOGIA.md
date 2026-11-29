# Metodología Formal y Parámetros — Equipo7 (Motor v4 + cuentas exactas)

> Especificación completa, determinista y auditable de cada filtro, axioma, taxonomía, rampa FDR, batería de 3 nulos y límite epistémico implementados en [`engine/analyze_quipu.py`](engine/analyze_quipu.py) y [`exact_sums/`](exact_sums/) (Python 3.10+ estándar, cero dependencias externas; Bases §8 y §9).

---

## 1. Extracción, limpieza quirúrgica `NONPOSITIVE_LENGTH` y representación de cada `KH`

Para cada ficha `(codigo_qu, codigo_kh)` extraída de `reto_color_valor_posicion` (estrictamente `nivel = 1`, ordenada por `posicion, cuerda_uid`):
- **Filtro quirúrgico de placeholders vacíos (`clean_empty_npl`):** se descarta una fila **únicamente** si cumple simultáneamente las 3 condiciones: `"NONPOSITIVE_LENGTH" in incidencias_json`, sin código de color Ascher válido y sin valor numérico (`963` filas en todo el corpus: `562` Dallas + `401` fuera de Dallas / `274` grupos falsos de 1 cuerda). Se conservan intactas las **`815` cuerdas reales con `NONPOSITIVE_LENGTH`** que sí tienen color o valor.
- **Exclusión explícita de anomalías Dallas (`KNOWN_OKR_ANOMALY_KHS`):** `KH0592` (`QU0577/QU004`, `50/60` filas vacías, detectado en nuestra auditoría v4) + `KH0593–KH0607` (Contreras 2026, `arXiv:2607.00185v2`) = `8` fichas con cuerdas excluidas.
- **Valores (`vals[i]`):** entero positivo si `estado_valor == 'suma_de_valores_registrados'`, de lo contrario `None` (**cero coerción `NULL → 0`** sobre las `12,628` cuerdas `sin_nudos_registrados`).
- **Colores (`cols[i]`):** código Ascher (`un_codigo` o `varios_codigos`), preservando operadores (`:`, `|`, `-`).
- **Grupos físicos (`group_sizes`, `gap_flags`):** cambios contiguos de `grupo_uid`. *(Límite honesto: el código también evalúa saltos de `posicion_cm`, pero en el export oficial `posicion_cm` vale 0 en 37,523 de 37,526 cuerdas, así que ese criterio casi nunca se activa. La separación física real, `grupo_inicio_cm`, se selecciona pero **no** se usa en el puntaje.)*
- **Bidireccionalidad (`L→R ⇄ R→L`):** tanto `S` como `H` se evalúan en ambos sentidos tomando el máximo, y **exactamente la misma evaluación bidireccional corre dentro de cada permutación nula** (OKR Issue #1 + sesgo de lateralidad de Dhavit Prem).

---

## 2. Carril 1 · Los 4 Axiomas del Modelo Huánuco (`A1–A4`)

Elegibilidad tras limpieza quirúrgica: `n ≥ 12`, `n_val ≥ 10`, `val_cov ≥ 0.70`, `col_cov ≥ 0.70`, `suma ≥ 100`, `n_groups ≥ 2`, fuera de `KH0592–KH0607` (**`279` fichas**).

$$S = 0.35\,A_1 + 0.25\,A_2 + 0.25\,A_3 + 0.15\,A_4$$

*(Pesos anclados a la jerarquía de Alejo Rojas: `1° Posición/espacios → 2° Valor → 3° Color abstracto → 4° Alineación en fronteras`, verificados con 6 regímenes de sensibilidad en `audit_results_v4.json`.)*

1. **`A1` · Macro-bipartición física y cola simétrica (`35%`):**
   - **Modo 2 zonas (variante costera sin leva militar, p. ej. Canta 1549):** busca el corte entre grupos físicos cuya razón $r = S_1 / (S_1 + S_2)$ minimiza distancia a `50/50` vía $\exp(-((r - 0.50)/0.10)^2)$, ponderado por brecha física (`1.0` con `gap_flags`, `0.88` sin salto).
   - **Modo 3 zonas (variante serrana tipo Huánuco):** evalúa cola aislada de 2 cuerdas (`t_share` en `[12%, 42%]` centrada en `25%`, simetría `min/max ≥ 0.70`), sumada a ambas mitades + bono (`+0.15`) si repite el par de colores iniciales `(c[0], c[1])`.
2. **`A2` · Proporciones administrativas y granularidad (`25%`):**
   - Pares adyacentes `1:1` (±5%), `2:1` (±8%) o `10:1` (±4%) (`45%`), proporción de múltiplos de `10` y `4` (4 *waranqas* de Murra, `30%`) y repeticiones paso-2 `vals[i] == vals[i+2]` (`25%`).
3. **`A3` · Sintaxis cromática abstracta e invariante a la paleta (`25%`):**
   - Totalmente ciega a etiquetas literales (`W`, `AB`, `KB`). Combina: alternancia binaria máxima des-sesgada por tamaño (`40%`, cercanía a 6 rachas × fracción del quipu cubierta `alt_frac / 0.45`), coherencia de corridas centrada en `0.55` (`25%`), pares sólido/trenzado `X` vs `X:Y` (`20%`) y amplitud de paleta `u ≥ 2` (`15%`).
4. **`A4` · Alineación tri-modal en fronteras físicas (`15%`):**
   - Tasa de cambio cromático (`60%`) y salto $|\log_2(v_i / v_{i-1})|$ (`40%`) en fronteras entre grupos frente al interior de grupos.

---

## 3. Taxonomía estructural (3 géneros contables disjuntos en Carril 1)

1. **`periodic_modular` (`101` fichas):** `≥ 3` grupos de igual longitud (`≥ 4` cuerdas) con `≥ 2` pares correlacionados ($r \ge 0.78$, o `col_sim ≥ 0.80` y $r \ge 0.55$).
2. **`summatory_hierarchy` (`7` fichas):** grupo de 1–2 cuerdas con valor `≥ 15` que coincide dentro de `±1.5%` con la suma de un grupo vecino de `≥ 4` cuerdas.
3. **`bipartite_planning` (`171` fichas — foco exclusivo del Top 5 Huánuco):** resto de fichas compatibles con planificación bipartita. *(La limpieza quirúrgica `NONPOSITIVE_LENGTH` produjo `0` cambios de familia.)*

---

## 4. Validación anti-pareidolia v4: `1,000` permutaciones sin contaminación, Rampa FDR Suave y Batería de 3 Nulos

1. **BH-FDR estrictamente dentro de la familia Huánuco (`171` × `1,000` permutaciones, `seed = 20261128`):**
   - En v4 eliminamos tanto el piso de `N = 250` como la contaminación de los otros géneros (`108` fichas no-Huánuco): corremos `N = 1,000` permutaciones en las **`171` fichas `bipartite_planning`** y calculamos `fdr_q_huanuco` estrictamente sobre `m = 171` (`14` sobreviven `q ≤ 0.10`, **`11`** a `q ≤ 0.05`, `16` a `q ≤ 0.15`).
2. **Rampa FDR suave (reemplaza el escalón discontinuo `×0.80` en `q = 0.10`):**
   $$\text{fdr\_mult}(q) = 1.0 - 0.20 \cdot \operatorname{clip}\!\left(\frac{q_{\text{huánuco}} - 0.05}{0.15},\; 0,\; 1\right)$$
   $$\text{Evidence} = \left(0.55\,S + 0.45\,\max\!\left(0,\frac{S - \mu_{\text{nulo}}}{0.35}\right)\right) \times \text{fdr\_mult}(q_{\text{huánuco}})$$
   Además se exportan `evidence_score_unpenalized`, `cliff_rank` y `fdr_tier` (`Tier A: q ≤ 0.05`, `Tier B: 0.05 < q ≤ 0.15`, `Exploratory: q > 0.15`) para transparencia total.
3. **Batería de 3 Modelos Nulos (`N = 1,000` cada uno en `QU10001` 26c + 23c, Top 25 y descartes didácticos):**
   - **Null 1 (Baraja Global de Cuerdas):** permuta las cuerdas `(valor, color)` manteniendo fijos los tamaños de grupo físicos `group_sizes`.
   - **Null 2 (Baraja Dentro de Grupo — *Within-Group*):** permuta cuerdas estrictamente dentro de cada grupo físico (fija límites y totales de grupo; prueba el orden secuencial interno: `QU0247 p = 0.001`, `QU0506 p = 0.002`, `QU0200 p = 0.021`).
   - **Null 3 (Baraja de Bloques — *Group-Block*):** mantiene intacto cada grupo y permuta el orden de los grupos a lo largo de la cuerda principal (exacto sobre $g!$ cuando $g \le 6$; prueba macro-ordenamiento entre bloques: `QU0246 p = 0.040`).
   - **Ablaciones independientes (`300` perms cada una):** `ablation_p_color` (solo colores barajados) y `ablation_p_value` (solo valores barajados).

---

## 5. Carril 2 · Solo Horizontal `O(n)` (`167` limpias × `1,000` perms, `seed = 20261129`)

Elegibilidad: fichas fuera de Carril 1 solo por `<70%` de nudos (incluyendo `8` con `0` nudos), íntegras en `Posición + Color` (`n ≥ 12`, `n_groups ≥ 2`, `col_cov ≥ 0.70`, fuera de Dallas): **`167` fichas**.

$$H = 0.25\,H_1 + 0.45\,H_2 + 0.30\,H_3$$

- **`H1` (`25%`):** contraste de vocabulario cromático entre mitades separadas por frontera de grupo + bono (`+0.20`) por cola espejo de 2 cuerdas.
- **`H2` (`45%`):** sintaxis cromática abstracta (`A3`).
- **`H3` (`30%`):** $\max(\text{col\_align},\; 0.50\,\text{col\_align} + 0.50\,\text{template\_rep})$.
- **Implementación exacta `O(n)` (`score_horizontal_bidirectional_fast`):** verificada con paridad `< 1e-11` frente al evaluador base, permitiendo `1,000` permutaciones y BH-FDR exacto en todas las `167` fichas (`48` a `q ≤ 0.10`, `41` a `q ≤ 0.05`). **Control positivo a ciegas (`QU10001` sin números):** `H = 0.9072`, `z = +3.47`, `p = 0.0010`.

---

## 6. Límites conocidos y disciplina epistémica

1. **Controles duales en `QU10001` (`26c` vs `23c`):** reportamos ambos controles (`2,000/2,028` ciego con `+148` residuales en `c.22–24`: `S = 0.876, z = +7.34, p = 0.001`; núcleo Rojas `23c` `2,000/1,880`: `S = 0.835, z = +4.89, p = 0.001`, donde `A1/A2/A3` suben y `A4` cae solo al perder el búfer `BL/GG/GG`).
2. **Confusor de catalogador en paleta cromática:** `AS` codifica `KB` solo `13.4%` (`0/41` en Huánuco) vs `UR` `43.8%` y `PE` `51.8%`; por ello **no** se afirma enriquecimiento global de la paleta `{W, AB, KB}`, limitándolo a la observación regional en `UR018` (`92.6%`) / Leymebamba.
3. **Casos frontera documentados explícitamente:** `#6 QU0280` (monocromo `R→L`, pero con `G1 = [16,16,20] = 52` vs `[16,16,18] = 50` cuasi-sumatorio), `#5 QU0055` G10 (`W:None` de `4.0/4.0/1.0 cm`, marcadores cortos o cabos rotos), `#1 QU0200` (compacto `12c/2g`), `QU0168` (díadas reales de Ascher, espejismo solo bajo Huánuco) y `UR001 ≠ UR006` (no atribuir el calendario de 730 días de Urton 2001 a `UR001`).
4. **Alcance del corpus oficial:** `cuerdas` exporta exclusivamente `nivel = 1` (`0` subsidiarias) y las compatibilidades miden **afinidad de género administrativo**, nunca traducción semántica.


---

## 7. Segunda vara: identidades aritméticas exactas (`exact_sums/`)

Ganarle a un barajado demuestra orden, no parecido a Huánuco: una regla trivial (cuerdas vecinas del mismo color) también le gana al barajado en 46–47 % de las fichas. Por eso añadimos una prueba que **puede fallar cuerda por cuerda**.

1. **Detector A (`selfcheck_scan.py`)**: busca cabeceras (al inicio o al final, de 1 a 3 bloques, unidades repetidas de 2 a 12 cuerdas alineadas con grupos físicos, ≥ 3 repeticiones) cuyo valor es la suma de su columna en las secciones siguientes. Se exige ≥ 3 identidades exactas, ≥ 4 comprobables y ≥ 60 % de exactitud. Una identidad solo cuenta si **todos** sus valores están registrados: no se imputa ningún `NULL`. Resultado: dos fichas, `QU0168` (6/6) y `QU0131` (7/8, una discrepancia de 1).
2. **Detector B (`leader_sum_scan.py`)**: en cada grupo de ≥ 3 cuerdas con todos los valores registrados, comprueba si la primera (o la última) cuerda vale la suma del resto (cabecera ≥ 10). Sobre 438 fichas (≥ 12 cuerdas y ≥ 10 valores, sin anomalías de Dallas) marca 6 con ≥ 3 identidades; las 6 son de Inkawasi (`66` identidades en `118` grupos comprobables). Procedencia no se usa en el detector; el cálculo hipergeométrico posterior da `2.4e-08`. El resultado no cambia con cabecera mínima 1, 20 o 50.
3. **Nulos que repiten toda la búsqueda** (`selfcheck_null.py`, `leader_sum_scan.py`, semilla `20261129`): en cada permutación se vuelve a ejecutar el detector completo y se toma el mejor encaje, para descontar que probamos muchas estructuras. `QU0168`: 20,000 barajados, máximo 1 identidad (observadas 6). Detector B: máximos del azar 2–3 (búsqueda completa) y 4–7 (cabeceras repartidas al azar entre grupos) frente a 6–15 observadas. Cotas `p < 1/20,001`.
4. **`QU0168` cuerda por cuerda** (`qu0168_verify.py`): las dos columnas que no cuadran son las dos con cuerdas rotas (cabos de 2.5–5.5 cm entre vecinas de 27–48 cm). Faltan 50 y 104; restaurar esos 154 deja la cabecera en 2000 de 4000. Que sean 52 + 52 es la lectura de los Ascher (1978), no algo que fije la suma.

**Qué no permite concluir:** no sabemos qué se contaba; que la cantidad fija de Inkawasi sea un impuesto es la hipótesis de Urton y Chu, no nuestra; en Inkawasi 52 de 118 grupos comprobables no cuadran y no los explicamos; ninguna de las ocho fichas pasa a ser "Huánuco" por tener aritmética interna. Las lecturas ya estaban publicadas: lo nuestro es llegar a ellas a ciegas con reglas generales, medirlas contra un azar que repite la búsqueda y comprobar que el motor de parecido las descarta (tres caen en la familia de 170 como ruido; `QU0168` queda en el puesto 46).

## 8. El Top 5 frente a los nulos más duros (reportado tal cual)

| Ficha | Nulo 2 (dentro del grupo) `p` | Nulo 3 (orden de bloques) `p` | Grupos |
|---|---:|---:|---:|
| `QU0200` | 0.021 | 1.000 *(solo 2 órdenes posibles: sin potencia)* | 2 |
| `QU0283` | 0.264 | 0.421 | 8 |
| `QU0031` | 0.123 | 0.253 | 5 |
| `QU0247` | **0.001** | 0.194 | 4 |
| `QU0055` | 0.185 | 0.164 | 10 |

`p` crudo con 1,000 permutaciones, sin corrección BH sobre las 171 fichas. Lectura: dentro de un grupo, 2 de 5 muestran orden interno por encima del azar; ninguno aporta evidencia propia sobre el **orden de los bloques**, que es lo que Alejo Rojas señaló como más determinante. El Top 5 es una lista de trabajo para el arqueólogo. El enriquecimiento de Leymebamba es frágil (Top 10 suave: 2/10, `p = 0.108`; solo con el corte ad hoc Top 11 llega a `p = 0.019`).
