# Metodología y parámetros · Equipo7 (Motor v4 + cuentas exactas)

> Detalle de cada filtro, regla de puntaje, categoría, ajuste por múltiples pruebas, control de azar y límite implementado en [`engine/analyze_quipu.py`](engine/analyze_quipu.py) y [`exact_sums/`](exact_sums/). Todo corre en Python 3.10+ estándar, sin dependencias externas (Bases §8 y §9).

---

## 1. Limpieza de datos y lectura de cada ficha `KH`

Para cada ficha `(codigo_qu, codigo_kh)` tomada de `reto_color_valor_posicion` (solo `nivel = 1`, ordenada por `posicion, cuerda_uid`):

- **Limpieza de filas vacías (`clean_empty_npl`):** descartamos una fila solo si cumple las tres condiciones juntas: tiene `"NONPOSITIVE_LENGTH"` en `incidencias_json`, no tiene color válido y no tiene valor numérico (`963` filas en todo el corpus: `562` de Dallas y `401` fuera de Dallas que formaban `274` grupos falsos de 1 cuerda). Dejamos intactas las **`815` cuerdas reales con `NONPOSITIVE_LENGTH`** que sí tienen color o valor.
- **Exclusión de anomalías de Dallas (`KNOWN_OKR_ANOMALY_KHS`):** dejamos fuera `KH0592` (`QU0577/QU004`, `50/60` filas vacías, encontrado en nuestra revisión v4) junto con `KH0593–KH0607` (Contreras 2026, `arXiv:2607.00185v2`), es decir `8` fichas con cuerdas exportadas.
- **Valores (`vals[i]`):** usamos el entero positivo solo cuando `estado_valor == 'suma_de_valores_registrados'`; en el resto queda `None`. Nunca convertimos `NULL` en `0` sobre las `12,628` cuerdas sin nudos registrados.
- **Colores (`cols[i]`):** conservamos el código Ascher tal cual (`un_codigo` o `varios_codigos`), respetando los signos `:`, `|` y `-`.
- **Grupos físicos (`group_sizes`, `gap_flags`):** se definen por cambios seguidos de `grupo_uid`. *(Límite real: el código también revisa saltos en `posicion_cm`, pero en la base oficial ese campo vale 0 en 37,523 de 37,526 cuerdas, así que casi nunca se dispara. Tampoco usamos `grupo_inicio_cm` en el puntaje.)*
- **Lectura en ambos sentidos (`L→R` y `R→L`):** tanto `S` como `H` se calculan leyendo de izquierda a derecha y de derecha a izquierda, tomando el mayor. La misma lectura doble se aplica dentro de cada barajado (OKR Issue #1 y control de sesgo de lateralidad de Dhavit Prem).

---

## 2. Carril 1 · Las 4 reglas del modelo Huánuco (`A1–A4`)

Para entrar al Carril 1 después de la limpieza exigimos: `n ≥ 12`, `n_val ≥ 10`, `val_cov ≥ 0.70`, `col_cov ≥ 0.70`, `suma ≥ 100`, `n_groups ≥ 2` y no estar en `KH0592–KH0607`. Quedan **`279` fichas**.

$$S = 0.35\,A_1 + 0.25\,A_2 + 0.25\,A_3 + 0.15\,A_4$$

*(Los pesos siguen el orden de prioridad de Alejo Rojas: primero posición y grupos, luego valores, luego patrón de color sin tintes fijos y al final alineación en los bordes. Probamos 6 variantes de pesos y filtros en `audit_results_v4.json`.)*

1. **`A1` · División en dos mitades y cola simétrica (`35%`):**
   - **Modo de 2 zonas (variante costera sin cola militar, como Canta 1549):** busca el corte entre grupos físicos donde la proporción $r = S_1 / (S_1 + S_2)$ queda más cerca de `50/50` mediante $\exp(-((r - 0.50)/0.10)^2)$, multiplicado por `1.0` si hay salto de grupo (`gap_flags`) o `0.88` si no.
   - **Modo de 3 zonas (variante serrana tipo Huánuco):** revisa si las dos últimas cuerdas forman una cola aislada (`t_share` entre `12%` y `42%`, centrada en `25%`, simetría `min/max ≥ 0.70`), sumada a cada mitad, más un bono (`+0.15`) si repite el par de colores iniciales `(c[0], c[1])`.
2. **`A2` · Proporciones internas y múltiplos redondos (`25%`):**
   - Combina pares vecinos con razón `1:1` (±5%), `2:1` (±8%) o `10:1` (±4%) (`45%`), fracción de múltiplos de `10` y de `4` (`30%`) y repeticiones cada dos cuerdas `vals[i] == vals[i+2]` (`25%`).
3. **`A3` · Patrón de color sin depender de colores fijos (`25%`):**
   - No mira si un color se llama `W`, `AB` o `KB`. Combina la racha más larga donde dos colores se alternan (`40%`, cercanía a 6 bloques y fracción del quipu cubierta `alt_frac / 0.45`), qué tan seguido dos cuerdas vecinas comparten color centrada en `0.52` (`25%`; en `H2` se centra en `0.55`), pares de color sólido junto a trenzado `X` y `X:Y` (`20%`) y cantidad de colores distintos `u ≥ 2` (`15%`).
4. **`A4` · Cambios alineados con los bordes de grupo (`15%`):**
   - Mide cuánto más cambia el color (`60%`) y cuánto salta el valor $|\log_2(v_i / v_{i-1})|$ (`40%`) al cruzar de un grupo a otro frente a lo que ocurre dentro de un mismo grupo.

---

## 3. Separación en tres tipos dentro del Carril 1

1. **`periodic_modular` (`101` fichas):** tiene `≥ 3` grupos del mismo largo (`≥ 4` cuerdas) con `≥ 2` pares muy correlacionados ($r \ge 0.78$, o similitud de color `≥ 0.80` y $r \ge 0.55$).
2. **`summatory_hierarchy` (`7` fichas):** tiene un grupo corto de 1 o 2 cuerdas (valor `≥ 15`) que coincide con margen de `±1.5%` con la suma de un grupo vecino de `≥ 4` cuerdas.
3. **`bipartite_planning` (`171` fichas, grupo base del Top 5):** el resto de fichas compatibles con división bipartita. *(La limpieza de `NONPOSITIVE_LENGTH` produjo `0` cambios de categoría.)*

---

## 4. Controles de azar y corrección por múltiples pruebas (v4)

1. **BH-FDR solo dentro de las `171` fichas compatibles (`171 × 1,000` barajados, `seed = 20261201`; control `QU10001`: `20261128`):**
   - Corremos `1,000` barajados en las **`171` fichas `bipartite_planning`** y calculamos `fdr_q_huanuco` solo sobre `m = 171`, sin mezclar los otros `108` quipus. Pasan `14` a `q ≤ 0.10`, **`11`** a `q ≤ 0.05` y `16` a `q ≤ 0.15`.
2. **Ajuste gradual por FDR (en vez de un corte brusco en `q = 0.10`):**
   $$\text{fdr\_mult}(q) = 1.0 - 0.20 \cdot \operatorname{clip}\!\left(\frac{q_{\text{huánuco}} - 0.05}{0.15},\; 0,\; 1\right)$$
   $$\text{Evidence} = \left(0.55\,S + 0.45\,\max\!\left(0,\frac{S - \mu_{\text{nulo}}}{0.35}\right)\right) \times \text{fdr\_mult}(q_{\text{huánuco}})$$
   También guardamos `evidence_score_unpenalized`, `cliff_rank` y `fdr_tier` (`Tier A: q ≤ 0.05`, `Tier B: 0.05 < q ≤ 0.15`, `Exploratory: q > 0.15`) para poder comparar sin penalización.
3. **Tres controles de azar (`1,000` barajados cada uno en `QU10001` 26c y 23c, Top 25 y casos de descarte):**
   - **Nulo 1 (barajado global):** mezcla todas las cuerdas `(valor, color)` del quipu manteniendo los mismos tamaños de grupo `group_sizes`.
   - **Nulo 2 (barajado dentro del grupo):** mezcla cuerdas solo dentro de su propio grupo físico (conserva cada grupo y su suma; prueba el orden interno: `QU0247 p = 0.001`, `QU0506 p = 0.002`, `QU0200 p = 0.021`).
   - **Nulo 3 (orden de bloques):** deja cada grupo intacto y cambia el orden de los grupos a lo largo de la cuerda principal (prueba todos los $g!$ órdenes exactos si $g \le 6$: `QU0246 p = 0.040`).
   - **Pruebas separadas de color y valor (`300` barajados cada una):** `ablation_p_color` (mezcla solo colores) y `ablation_p_value` (mezcla solo números).

---

## 5. Carril 2 · Solo color y posición (`167` fichas × `1,000` barajados, `seed = 20261203`)

Entran aquí las fichas que quedaron fuera del Carril 1 solo por tener menos de `70%` de cuerdas con nudos (incluye `8` con `0` nudos), siempre que tengan buena información de posición y color (`n ≥ 12`, `n_groups ≥ 2`, `col_cov ≥ 0.70` y fuera de Dallas): **`167` fichas**.

$$H = 0.25\,H_1 + 0.45\,H_2 + 0.30\,H_3$$

- **`H1` (`25%`):** diferencia de colores entre las dos mitades separadas por un borde de grupo, más un bono (`+0.20`) si las dos últimas cuerdas repiten los colores del inicio.
- **`H2` (`45%`):** las mismas reglas de patrón de color de `A3` (con centro de repetición vecina en `0.55`).
- **`H3` (`30%`):** $\max(\text{col\_align},\; 0.50\,\text{col\_align} + 0.50\,\text{template\_rep})$.
- **Versión rápida exacta `O(n)` (`score_horizontal_bidirectional_fast`):** coincide con la versión base con error `< 1e-11`, lo que permite correr `1,000` barajados y BH-FDR en las `167` fichas (`48` pasan `q ≤ 0.10`, `41` pasan `q ≤ 0.05`). **Control ciego (`QU10001` sin números):** `H = 0.9072`, `z = +3.47`, `p = 0.0010`.

---

## 6. Límites conocidos

1. **Dos controles en `QU10001` (`26c` y `23c`):** mostramos ambos. Con 26 cuerdas (`2,000 / 2,028`, incluyendo `+148` en las cuerdas 22–24): `S = 0.876, z = +7.34, p = 0.001`. Con las 23 centrales de Rojas (`2,000 / 1,880`): `S = 0.835, z = +4.89, p = 0.001` (`A1`, `A2` y `A3` suben; `A4` baja al quitar las 3 cuerdas intermedias `BL/GG/GG`).
2. **Diferencia entre catalogadores al anotar colores:** `AS` registra el código `KB` en solo `13.4%` del corpus (`0/41` con la tríada `{W, AB, KB}` en las 171 de Huánuco), frente a `UR` (`43.8%`) y `PE` (`51.8%`). Por eso no afirmamos que la paleta `{W, AB, KB}` se repita en todo el corpus; la dejamos como observación local en `UR018` (`92.6%`) y Leymebamba.
3. **Casos frontera documentados:** `#6 QU0280` (un solo color, leído `R→L`, con `G1 = [16,16,20] = 52` frente a grupos de `[18,16,16] = 50`), `#5 QU0055` G10 (`W:None` de `4.0, 4.0 y 1.0 cm`, posibles cabos rotos), `#1 QU0200` (solo `12` cuerdas en `2` grupos), `QU0168` (sumas reales documentadas por Ascher, pero descartado como parecido a Huánuco) y `UR001 ≠ UR006` (no atribuir el calendario de 730 días de Urton 2001 a `UR001`).
4. **Alcance de la base oficial:** `cuerdas` trae únicamente `nivel = 1` (`0` subsidiarias), y el puntaje mide parecido estructural, nunca traducción del contenido.

---

## 7. Segunda prueba: sumas exactas cuerda por cuerda (`exact_sums/`)

Ganarle a un barajado solo muestra que el quipu tiene orden: una regla tan simple como contar cuerdas vecinas del mismo color ya le gana al azar en 46–47 % de las fichas. Por eso agregamos dos pruebas que **sí pueden fallar cuerda por cuerda**.

1. **Detector A (`selfcheck_scan.py`):** busca cabeceras al principio o al final (de 1 a 3 bloques, unidades de 2 a 12 cuerdas alineadas con grupos físicos y ≥ 3 repeticiones) donde cada cabecera vale la suma de su columna. Exigimos ≥ 3 sumas exactas, ≥ 4 columnas completas y ≥ 60 % de acierto. Una columna solo entra si **todas** sus cuerdas tienen valor: nunca inventamos un `NULL`. Salen dos fichas: `QU0168` (6/6) y `QU0131` (7/8, con diferencia de 1).
2. **Detector B (`leader_sum_scan.py`):** en cada grupo de ≥ 3 cuerdas todas completas, comprueba si la primera (o la última) vale la suma del resto (cabecera ≥ 10). Sobre 438 fichas (≥ 12 cuerdas, ≥ 10 valores y sin anomalías de Dallas) marca 6 con ≥ 3 sumas exactas. Las 6 son de Inkawasi (`66` sumas exactas en `118` grupos completos). El detector no ve el origen del quipu; la probabilidad por azar de que las 6 caigan en Inkawasi es `2.4e-08`. Cambiar el mínimo de cabecera a 1, 20 o 50 da exactamente las mismas 6 fichas.
3. **Controles que repiten toda la búsqueda (`selfcheck_null.py`, `leader_sum_scan.py`, semilla `20261129`):** en cada barajado corremos el buscador completo desde cero y tomamos el mejor encaje, para no hacer trampa probando muchas estructuras. En `QU0168` (20,000 barajados), el azar llegó como máximo a 1 exacta (observadas: 6). En el Detector B, el azar llega a 2–3 (búsqueda completa) y 4–7 (repartiendo cabeceras al azar entre grupos), frente a 6–15 observadas (`p < 1/20,001`).
4. **`QU0168` cuerda por cuerda (`qu0168_verify.py`):** las únicas dos columnas que no cuadran son las dos que tienen cuerdas rotas (cabos de 2.5 a 5.5 cm entre vecinas de 27 a 48 cm). Faltan 50 y 104; sumar esos 154 devuelve 2,000 y 2,000 (4,000 sumando cabeceras y cuerpo). Que los dos cabos de 104 sean 52 + 52 viene de Ascher y Ascher (1978), no lo fija la suma por sí sola.

**Qué no podemos concluir:** no sabemos qué se estaba contando; la idea de que el número fijo de Inkawasi sea un impuesto es de Urton y Chu, no nuestra; en Inkawasi 52 de 118 grupos completos no cuadran y no los explicamos; y tener sumas exactas no convierte a ninguna de estas ocho fichas en un quipu de Huánuco. Todas estas lecturas ya estaban publicadas: nuestro aporte es recuperarlas a ciegas con reglas simples, probarlas contra un azar que repite toda la búsqueda y ver que el motor de parecido las descartaba (tres caen en la familia de 171 como ruido; `QU0168` queda en el puesto 46).

---

## 8. El Top 5 frente a los controles más duros

| Ficha | Nulo 2 (dentro del grupo) `p` | Nulo 3 (orden de bloques) `p` | Grupos |
|---|---:|---:|---:|
| `QU0200` | 0.021 | 1.000 *(solo 2 órdenes posibles: sin potencia)* | 2 |
| `QU0283` | 0.264 | 0.421 | 8 |
| `QU0031` | 0.123 | 0.258 *(exacto: 31/120)* | 5 |
| `QU0247` | **0.001** | 0.208 *(exacto: 5/24)* | 4 |
| `QU0055` | 0.185 | 0.164 | 10 |

Son valores `p` crudos, sin corrección BH sobre las 171 fichas (Nulo 2: 1,000 barajados; Nulo 3: todos los $g!$ órdenes exactos si $g \le 6$, o 1,000 barajados si $g > 6$). En resumen: dentro de cada grupo, 2 de 5 tienen un orden interno claro; al cambiar el orden de bloques completos, ninguno baja de `p < 0.05`. Vale aclarar que este tercer control tiene poca potencia cuando hay pocos bloques (incluso el propio `QU10001`, con 4 bloques, saca `p = 0.125`, es decir 3/24). Por eso el Top 5 queda como lista de trabajo para revisar con un arqueólogo. La concentración en Leymebamba también es débil y depende del corte (Top 10 suave: 2/10, `p = 0.108`; solo al cortar en Top 11 baja a `p = 0.019`).
