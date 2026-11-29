# Uso del Corpus · Equipo7 · Hackatón Global del Quipu 2026 (Motor v4 + cuentas exactas)

> **Entregable obligatorio #5 (Bases §11):** qué quipus del corpus oficial usamos, cómo los limpiamos y filtramos, por qué salieron los excluidos y qué resultados obtuvimos en `audit_results_v4.json` y `exact_sums/out/`.

---

## 1. Archivos usados y unidad de trabajo

- **Solo usamos los dos archivos oficiales del evento:**
  - `quipus_hackathon.sqlite` (extracto sobre *Open Khipu Repository* v2.1.0, `https://doi.org/10.5281/zenodo.18025748`, versión `2026-11-22`; selección de Alejo Rojas y exportación oficial preparada por Anthony Cueva; tablas `quipus`, `unidad_fuente`, `fuentes_quipu`, `cuerdas`, `colores`, `catalogo_colores`, `grupos_nudos`, `nudos` y vista `reto_color_valor_posicion`).
  - `huanuco-QU10001.csv` (modelo de referencia de Huánuco 1549 por Alejo Rojas Leiva, `28` filas: `26` cuerdas de `nivel = 1` y `2` subsidiarias `3.1` y `4.1`).
- **Por qué trabajamos sobre `587` fichas `KH` (según `LEEME.txt`):**
  - El inventario trae **600 carpetas `QU`**. De esas, **18 `QU`** no tienen cuerdas exportables (`cuerdas_colgantes = 0`), y **5 `QU`** agrupan dos fichas físicas distintas (`QU0073`, `QU0075`, `QU0174`, `QU0194` y `QU0229`; por ejemplo, `QU0073` junta `KH0074` y `KH0075`).
  - Nunca pegamos dos fichas `KH` en una sola. Nuestra unidad son las **587 fichas `(codigo_qu, codigo_kh)`** con **37,526 cuerdas colgantes principales** (`nivel = 1`; la base no trae subsidiarias).

---

## 2. Limpieza de datos: sin inventar ceros, filas vacías y lectura doble

1. **Cuerdas sin nudos (`valor IS NULL` = `12,724`):**
   - De las `37,526` cuerdas, **`24,802` (`66.1%`)** tienen valor numérico completo (`suma_de_valores_registrados`) y **`12,628` (`33.7%`)** no tienen nudos registrados (`sin_nudos_registrados`), más `95` con `valor_de_nudo_cero_o_no_valido` y `1` con `nudos_fuera_de_tabla_aceptada` (`12,724` sin valor).
   - **Nunca convertimos `NULL` en `0`.** Una cuerda sin nudos puede ser un marcador, un cabo roto (como las `W:None` de `4.0, 4.0 y 1.0 cm` en `QU0055` G10), un registro no numérico o una casilla vacía.
   - Como casi todas las cuerdas sin nudos sí conservan su `grupo_uid` y su color Ascher (`posicion_cm` vale 0 en casi todo el corpus y no se usa), creamos el **Carril 2 (solo color y posición)** en vez de descartarlas.
2. **Limpieza de filas vacías (`NONPOSITIVE_LENGTH` y `KH0592`):**
   - Encontramos **`1,778` filas (`4.74%`) en `186/587` fichas** marcadas con `incidencias_json = ["NONPOSITIVE_LENGTH"]`. Son dos casos muy distintos:
     - **`963` filas vacías** (`longitud_cm ≤ 0`, sin color válido y sin valor): **`562` en Dallas Museum of Art** (donde además de `KH0593–KH0607`, ya reportados por Contreras 2026, encontramos **`KH0592` / `QU0577/QU004`** con `50/60` filas vacías) y **`401` fuera de Dallas en `94` KH**, que creaban **`274` grupos falsos de 1 cuerda** (sobre todo en Leymebamba `17/22 = 77.3%` e Incahuasi `11/29 = 37.9%`).
     - **`815` cuerdas reales sin largo medido** (`786` solo con color válido y `29` con valor, `24` de ellas con ambos): **se conservan intactas** para no inflar la cobertura.
   - **Efecto de limpiar solo esas 963 filas (`0` cambios de categoría):** rescata **3 fichas reales** hacia el Carril 1 (`QU0242/UR013` de Leymebamba sube de `66.7%` a `72.7%`, `QU0487/UR266` de Incahuasi y `QU0551/PE034` de Ullujaya) y saca **1 falso multi-grupo** (`QU0438/UR215` de Berlín, cuyos grupos `G2` y `G3` eran solo 2 filas vacías).
3. **Lectura en ambos sentidos (`L→R` y `R→L`):**
   - Siguiendo *OKR Issue #1* y el aviso de sesgo de lateralidad de Dhavit Prem, cada ficha real y cada copia barajada se evalúa en los dos sentidos.

---

## 3. Embudo completo (`600 QU → 587 KH → Top 5 + Carril 2`)

| Paso del filtro | Fichas | Qué entra o sale en este paso | Ejemplo |
|---|---:|---|---|
| **0. Inventario oficial** | **600 QU** | Salen `18` `QU` sin cuerdas; se separan `5` carpetas dobles | `QU0073` → `KH0074` (9c) y `KH0075` (24c) |
| **1. Fichas limpias (`963` vacías quitadas)** | **587 KH** | Se reparten en **3 grupos sin traslape (`279 + 167 + 141 = 587`)** | Entra `QU0242/UR013`; sale `QU0438/UR215` |
| **2A. Carril 1 · completos (valor + color)** | **279 KH** | Exige `n ≥ 12`, `n_val ≥ 10`, `val_cov ≥ 70%`, `col_cov ≥ 70%`, `suma ≥ 100`, `≥ 2` grupos y fuera de Dallas (`KH0592–KH0607`, 8 fichas con cuerdas) | Evaluadas con `A1–A4` |
| **2B. Carril 2 · solo color y posición** | **167 KH** | Quedaron fuera del Carril 1 solo por tener `<70%` de nudos (incluye **8 con `0` nudos**), pero tienen `n ≥ 12`, `≥ 2` grupos y `col_cov ≥ 70%` | `QU0373` (`z=+8.24`), `UR001` (`z=+5.91`), `QU0294` (`0` nudos) |
| **2C. Excluidas de ambos carriles** | **141 KH** | Muy cortas (`<12` cuerdas), 1 solo grupo físico, `<70%` color, 7 que quedan vacías tras limpieza o 8 anomalías de Dallas (`KH0592–KH0599`) | `KH0592–KH0599`, `QU0438` |
| **3. Separación por tipo (Carril 1)** | **171 Huánuco** | Apartamos **101 tablas repetitivas** y **7 sumas directas** (`171 + 101 + 7 = 279`) | `QU0550` (repetitiva), `QU0479` (suma `R→L`) |
| **4. Filtro de azar (`1,000` barajados + BH-FDR)** | **14 pasan (`q≤0.10`)** | Calculado solo sobre las `171` (sin mezclar otros tipos): `28` pasan `p ≤ 0.05`, **`14` pasan `q ≤ 0.10`** (**`11`** a `q ≤ 0.05`, `16` a `q ≤ 0.15`) | `QU0168` falla los 3 nulos (`p=0.738/0.976/0.576`); antiguo `#5 QU0384` baja a `#8` (`q=0.161`) |
| **5. Top 5 de parecido (+ `#6`)** | **Top 5 (+ `#6`)** | Ordenados por `evidence_score` con ajuste gradual de FDR (`q = 0.05 → 0.20`) | `#5 QU0055` vs `#6 QU0280` (`Δ=0.005`) |

---

## 4. Criterios históricos usados en el modelo

- **Prioridad de variables (Alejo Rojas):** primero posición y grupos (`A1`, 35%), luego proporciones `1:1`, `2:1`, `10:1` y múltiplos de `10` y `4` (`A2`, 25%), luego patrón de color `A-B-A-B-A-B` sin depender de tintes concretos (`A3`, 25%) y al final cambios en bordes de grupo (`A4`, 15%).
- **Sierra y Costa (Huánuco vs. Canta 1549 en *Textos Andinos II*):** `A1` acepta tanto el esquema serrano de 3 zonas (con cola militar `500+500`) como la variante costera de 2 zonas sin cola, y compara proporciones internas en vez de buscar la cifra literal `4,000`.
- **Quipus de un solo color:** la opción más simple descrita por Rojas (`45:37`), separar categorías solo con espacios físicos en un color, aparece en **`#6 QU0280`** (`Atarco`, `R→L`, `100% AB`, `A1 = 0.97`, `A3 = 0.00`, `q = 0.043`).

---

## 5. Resultados (exactos de `audit_results_v4.json`)

### 5.1 Control positivo (`QU10001`, modelo Huánuco 1549)
- **Con las `26` cuerdas `nivel = 1` (`2,000 / 2,028`, incluye `+148` de `c.22–24`):** `S = 0.8761` (`A1=0.759, A2=0.973, A3=0.966, A4=0.839`), Nulo 1 **`z = +7.34`, `p = 0.0010`**, Nulo 2 `p = 0.0160`, Nulo 3 exacto `3/24 = 0.125`.
- **Con las `23` cuerdas centrales (`2,000 / 1,880`):** `S = 0.8352` (`A1=0.783, A2=0.979, A3=0.969` suben; `A4=0.494` sin las 3 cuerdas `BL/GG/GG`), Nulo 1 **`z = +4.89`, `p = 0.0010`**.
- **En el Carril 2 (ocultando todos los números):** `H = 0.9072`, media nula `0.4846`, **`z = +3.47`, `p = 0.0010`**.

### 5.2 Top 5 de parecido (+ `#6`, `#10` y `#11` de Leymebamba)

| # (Cliff) | Quipu (`QU / KH`) | Alias | Procedencia / Museo | Cuerdas (%val) | Grupos | `A1/A2/A3/A4` | `S` / Lift | `Ev` (Unpen) | `p(1k)` / `z` / `q_171` | Ablac. `p_col`/`p_val` | `N2` / `N3` |
|---:|---|---|---|---:|---:|---|---|---|---|---|---|
| **#1** (`#1`) | `QU0200/KH0206` | `AS188` | Pachacamac · Berlín (`VA43330`) | 12 (92%) | 2 | `0.78/0.14/0.82/0.90` | `0.648` / `+0.242` | **0.668** (`0.668`) | `0.001` / `+2.09` / **`0.034`** | `0.080` / `0.007` | **`0.021`** / `1.00` |
| **#2** (`#2`) | `QU0283/KH0296` | `UR059` | s/d · Lowe Miami (`91-0361`) | 133 (73%) | 8 | `0.79/0.36/0.33/0.70` | `0.555` / `+0.252` | **0.630** (`0.630`) | `0.001` / `+2.34` / **`0.034`** | **`0.003`** / **`0.023`** | `0.264` / `0.421` |
| **#3** (`#3`) | `QU0031/KH0032` | `AS030;UR043` | La Puntilla · Peabody Harvard | 22 (95%) | 5 | `0.58/0.32/0.54/0.93` | `0.556` / `+0.242` | **0.617** (`0.617`) | `0.002` / **`+4.09`** / **`0.043`** | `0.153` / **`0.003`** | `0.123` / `0.258` |
| **#4** (`#8`) | `QU0247/KH0254` | `UR018` | Leymebamba · Mallqui (*Serie 109*) | 27 (100%) | 4 | `0.61/0.26/0.80/0.97` | `0.625` / `+0.234` | **0.577** (`0.644`) | `0.012` / `+2.02` / `0.128` | `0.070` / `0.076` | **`0.001`** / `0.208` |
| **#5** (`#4`) | `QU0055/KH0056` | `AS045` | s/d · MNAAHP Lima (`17/560`) | 40 (88%) | 10 | `0.79/0.33/0.64/0.58` | `0.605` / `+0.175` | **0.558** (`0.558`) | `0.001` / `+2.15` / **`0.034`** | **`0.007`** / **`0.047`** | `0.185` / `0.164` |
| *#6* (`#5`) | `QU0280/KH0293` | `UR057` | Atarco (`R→L`) · Múnich | 21 (100%) | 4 | `0.97/0.61/0.00/0.17` | `0.517` / `+0.209` | *0.553* (`0.553`) | `0.002` / `+2.10` / **`0.043`** | `1.000` / **`0.010`** | `0.562` / `0.417` |
| *#10* (`#7`) | `QU0244/KH0251` | `UR015` | Leymebamba · Mallqui (*Serie 257*) | 62 (90%) | 8 | `0.79/0.18/0.33/0.51` | `0.480` / `+0.202` | *0.490* (`0.523`) | `0.008` / `+1.97` / **`0.098`** | `0.160` / **`0.033`** | `0.183` / `0.368` |
| *#11* (`#10`) | `QU0246/KH0253` | `UR017` | Leymebamba · Mallqui (*Serie 109*) | 84 (92%) | 15 | `0.80/0.30/0.50/0.40` | `0.538` / `+0.151` | *0.485* (`0.490`) | `0.004` / `+1.59` / **`0.057`** | `0.555` / **`0.003`** | `0.079` / **`0.040`** |

- **Pista de Leymebamba / Chachapoyas:** aparecen `3/11` en el Top 11 suave (`4.66×`, hipergeométrica `p_all = 0.0187`, `p_known = 0.0209`) y `3/10` en el Top 10 con corte duro (`5.13×`, `p_all = 0.0141`). Además `#4 UR018` (`CMA-480/LC1-109B`) y `#11 UR017` (`CMA-480/LC1-109A`) fueron hallados atados en la misma *Serie 109* (Urton 2007/2008). **Límite:** en el Top 10 suave caen a 2/10 (`p = 0.108`), así que es solo una pista sensible al corte y nunca prueba que pertenezcan al género Huánuco.
- **Diferencia mínima entre `#5` y `#6` (`ΔEv = 0.005`):** `#5 QU0055` (`40c/10g`, pasa las dos ablaciones; en G10 alterna `B:LC` con `W:None` de `4.0, 4.0 y 1.0 cm`) queda apenas arriba de `#6 QU0280` (`Atarco R→L`, un solo color, donde `G1=[16,16,20]=52` frente a tres grupos de `[18,16,16]=50`).

### 5.3 Casos descartados que sirven de ejemplo (`#8`, `#14`, `#36`, `#103` y `QU0168`)
- **`#8 QU0384/KH0400` (`UR160`, antes `#5` en v3):** al calcular FDR solo sobre las 171 baja a `q = 0.161` (`p = 0.016`, `cliff = #11`).
- **`#14 QU0318/KH0331` (`26c`, igual largo que Huánuco):** `z = +4.51`, `q = 0.034`, `N2 p = 0.036`, pero no divide en dos mitades `50/50` (`A1 = 0.00`).
- **`#36 QU0228/KH0234` (`AS214`):** `S = 0.529`, pero falla los 3 controles (`p = 0.285`, `N2 p = 0.597`, `N3 p = 0.592`).
- **`#103 QU0369/KH0385` (Acari):** buen patrón de color (`A3 = 0.88`), pero partido en `28` grupos muy pequeños (`A4 = 0.00`, `p = 0.236`).
- **`#46 QU0168/KH0172` (`AS156`, Pachacamac, Berlín `VA42535`):** no se parece a Huánuco (`S = 0.627`, `2,000 / 1,846`, falla los 3 controles: `N1 p = 0.738`, `z = −0.60`, `q = 0.960`; `N2 p = 0.976`; `N3 p = 0.576`), pero sus cuentas internas cuadran exacto (ver §6).

### 5.4 Revisión de sesgos y Carril 2 (solo color y posición, `167` fichas)
- **Sesgos de tamaño y catalogador (Contreras 2026):** la correlación `r(log_groups)` baja **`42%`** (`+0.427 → +0.247`), `r(log_cords)` baja `34%` (`+0.314 → +0.207`), `r(val_cov) = +0.073` (casi nulo) y los catalogadores quedan repartidos (`UR 13/184`, `AS 6/70`, `PE 1/25` en el Top 20). **Sesgo de color detectado:** Ascher (`AS`) anota el código `KB` en solo `13.4%` del corpus (`0/41` con la tríada `{W, AB, KB}` en Huánuco 171) frente a `UR` (`43.8%`) y `PE` (`51.8%`). Por eso no hablamos de una paleta compartida en todo el corpus, solo en `UR018` (`92.6%`) y Leymebamba.
- **Carril 2 (`167` fichas limpias, `8` sin nudos):** **`48 / 167` (`28.7%`)** pasan `q ≤ 0.10` (**`41`** a `q ≤ 0.05`). Destacan `#2 QU0373` (`UR149`, Ullujalla, `z = +8.24`, `q = 0.006`), `#3 QU0178` (`AS166`, Ica, `30%v`, `z = +6.73`), **`UR001`** (`QU0230`, Leymebamba, `388c/29g`, `col_align = 1.00`, `z = +5.91, p = 0.001, q = 0.006`, `#19/167`, distinto del calendario `UR006` de Urton 2001) y **`QU0294`** (`UR070`, `procedencia = 'Huaquerones'`, `Museo Puruchuco`, `0` nudos, `6×4` repetitivo `tmpl = 0.633`, descartado como alternancia binaria en `#97/167`, `p = 0.623`).

---

## 6. Segunda prueba: cuentas exactas (`exact_sums/`)

Qué fichas revisamos: las 587 fichas en el detector A, y 438 (≥ 12 cuerdas, ≥ 10 valores y sin anomalías de Dallas) en el detector B. Solo cuentan valores registrados; nunca imputamos un `NULL`.

| Ficha(s) | Qué cuadra | Contra el azar | Publicación independiente |
|---|---|---|---|
| `QU0168/KH0172` (`AS156`) | 6/6 columnas completas exactas; 2 columnas con cuerdas rotas (faltan 50 y 104) | 20,000 barajados repitiendo toda la búsqueda: máx. 1 | Ascher y Ascher (1978), *Databook* |
| `QU0131/KH0134` (`AS120`) | 7/8 columnas exactas, una diferencia de 1 | 20,000 barajados: máx. 1 | Notas de los Ascher (Khipu Field Guide) |
| `QU0476`, `QU0477`, `QU0488`, `QU0489`, `QU0491`, `QU0499` (Inkawasi) | 66 sumas exactas en 118 grupos completos | máx. del azar 2–3 y 4–7 frente a 6–15 observadas; hipergeométrica `2.4e-08` | Urton y Chu (2015, 2019) |

Ninguna de estas ocho fichas está a la vez entre las que resisten los controles duros de parecido a Huánuco. En el motor de parecido, `QU0168` queda `#46/171`, `QU0488` queda `#74/171` y `QU0476` queda `#90/171` (las tres salen como ruido en la familia de `171`). Reproducir: `python3 run_all.py`.
