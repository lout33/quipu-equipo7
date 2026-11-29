# Uso del Corpus — Equipo7 · Hackatón Global del Quipu 2026 (Motor v4 + cuentas exactas)

> **Entregable obligatorio #5 (Bases §11):** Trazabilidad exacta de qué quipus del corpus oficial fueron utilizados, cómo se limpiaron y filtraron, por qué salieron los excluidos, y qué evidencias verificables se obtuvieron en `audit_results_v4.json`.

---

## 1. Fuente exacta y unidad de análisis

- **Archivos oficiales utilizados exclusivamente:**
  - `quipus_hackathon.sqlite` (extracto curado sobre *Open Khipu Repository* v2.1.0, versión `2026-11-22`; tablas `quipus`, `unidad_fuente`, `fuentes_quipu`, `cuerdas`, `colores`, `catalogo_colores`, `grupos_nudos`, `nudos` y vista `reto_color_valor_posicion`).
  - `huanuco-QU10001.csv` (modelo etnohistórico de referencia de Huánuco 1549 por Alejo Rojas Leiva, `28` filas: `26` cuerdas `nivel = 1` + `2` subsidiarias `3.1, 4.1`).
- **Unidad técnica `codigo_kh` y alcance de `cuerdas` (según `LEEME.txt`):**
  - El inventario contiene **600 expedientes `QU`**: **18 `QU`** no tienen cuerdas exportables (`cuerdas_colgantes = 0`) y **5 `QU`** agrupan dos fichas físicas distintas (`QU0073`, `QU0075`, `QU0174`, `QU0194`, `QU0229`, p. ej. `QU0073 → KH0074` + `KH0075`).
  - Jamás concatenamos fichas `KH` distintas: la unidad estricta son las **587 fichas `(codigo_qu, codigo_kh)`** con **37,526 cuerdas colgantes principales** (`CHECK(nivel = 1)` en SQLite: **cero subsidiarias exportadas** en la base).

---

## 2. Reglas de higiene de datos (v4): cero `NULL → 0`, limpieza quirúrgica `NONPOSITIVE_LENGTH` y lectura bidireccional

1. **Cuerdas sin nudos (`valor IS NULL` = `12,724`):**
   - De las `37,526` cuerdas `nivel = 1`, **`24,802` (`66.1%`)** tienen `suma_de_valores_registrados` y **`12,628` (`33.7%`)** tienen `estado_valor = 'sin_nudos_registrados'` (más `95` `valor_de_nudo_cero_o_no_valido` y `1` `nudos_fuera_de_tabla_aceptada` = `12,724` `valor IS NULL`).
   - **Nunca imputamos `NULL → 0`** (una cuerda sin nudos puede ser marcador corto, cabo truncado como las `W:None` de `4.0 / 4.0 / 1.0 cm` en `QU0055` G10, registro no numérico o casilla abierta).
   - Al comprobar que casi todas las cuerdas sin nudos conservan `grupo_uid` y color Ascher válido (`posicion_cm` vale 0 en casi todo el corpus y no se usa), abrimos el **Carril 2 Horizontal** en vez de desecharlas.
2. **Nueva capa de higiene OKR más allá de Contreras (2026) — `NONPOSITIVE_LENGTH` + `KH0592`:**
   - Detectamos **`1,778` filas (`4.74%`) en `186/587` fichas** con `incidencias_json = ["NONPOSITIVE_LENGTH"]`, que se dividen en dos fenómenos opuestos:
     - **`963` placeholders vacíos** (`longitud_cm ≤ 0`, sin color válido y sin valor): **`562` en Dallas Museum of Art** —donde además de `KH0593–KH0607` (Contreras 2026) detectamos **`KH0592` (`QU0577/QU004`, `50/60` vacías)**— y **`401` fuera de Dallas en `94` KH**, formando **`274` grupos falsos de 1 cuerda** (concentrados en Leymebamba `17/22 = 77.3%` e Incahuasi `11/29 = 37.9%`).
     - **`815` cuerdas reales con longitud no medida** (`786` con color válido + `29` con valor): **NO se eliminan**, para evitar inflar artificialmente `val_cov`.
   - **Impacto quirúrgico (`0` cambios de familia):** rescata **3 fichas reales** hacia Carril 1 (`QU0242/UR013` Leymebamba `66.7% → 72.7%`, `QU0487/UR266` Incahuasi, `QU0551/PE034` Ullujaya) y expulsa **1 falso multi-grupo** (`QU0438/UR215` Berlín, cuyos grupos `G2` y `G3` eran 2 placeholders vacíos).
3. **Evaluación bidireccional (`L→R ⇄ R→L`):**
   - Siguiendo *OKR Issue #1* y el control de *sesgo de lateralidad* (Dhavit Prem), cada ficha real y cada clon permutado se evalúa simétricamente en ambos sentidos.

---

## 3. Embudo completo y trazable v4 (`600 QU → 587 KH → Top 5 Huánuco + Carril 2`)

| Etapa del filtro | Fichas | Qué sale en este paso y por qué | Ejemplo concreto |
|---|---:|---|---|
| **0. Inventario oficial** | **600 QU** | `−18` `QU` sin cuerdas; `+5` expedientes multi-`KH` separados | `QU0073` → `KH0074` (9c) + `KH0075` (24c) |
| **1. Fichas técnicas limpias (`963` NPL vacías filtradas)** | **587 KH** | Partición exacta en **3 conjuntos disjuntos (`279 + 167 + 141 = 587`)** | Rescata `QU0242/UR013`; expulsa `QU0438/UR215` |
| **2A. Carril 1 · 3 Variables Completas** | **279 KH** | Exige `n ≥ 12`, `n_val ≥ 10`, `val_cov ≥ 70%`, `col_cov ≥ 70%`, `suma ≥ 100`, `≥ 2` grupos y fuera de Dallas (`KH0592–KH0607`, 8 fichas con cuerdas) | Evaluadas con `A1–A4` |
| **2B. Carril 2 · Solo Horizontal (rescatadas)** | **167 KH** | Excluidas de Carril 1 solo por `<70%` nudos (incluye **8 con `0` nudos**), pero íntegras en `Posición + Color` (`n ≥ 12`, `≥ 2` grupos, `col_cov ≥ 70%`) | `QU0373` (`z=+8.24`), `UR001` (`z=+5.91`), `QU0294` (`0` nudos) |
| **2C. Excluidas de ambos carriles** | **141 KH** | Muy cortas (`<12`c), 1 solo grupo físico, `<70%` color, 7 vacías tras limpieza o 8 anomalías Dallas (`KH0592–KH0599`) | `KH0592–KH0599`, `QU0438` |
| **3. Separación de género contable (Carril 1)** | **171 Huánuco** | Apartamos **101 tablas periódicas** y **7 jerarquías sumatorias** (`171 + 101 + 7 = 279`) | `QU0550` (periódica), `QU0479` (sumatoria `R→L`) |
| **4. Filtro anti-pareidolia (`1,000` perm. + BH-FDR limpio)** | **14 validadas (`q≤0.10`)** | Sobre las `171` Huánuco (sin contaminación de otros géneros): `28` pasan `p ≤ 0.05`, **`14` pasan `q ≤ 0.10`** (**`11` a `q ≤ 0.05`**, `16` a `q ≤ 0.15`) | Espejismo `QU0168` falla los 3 nulos (`p=0.738/0.976/0.576`); antiguo `#5 QU0384` baja a `#8` (`q=0.161`) |
| **5. Top 5 final estricto Huánuco (+ `#6`)** | **Top 5 (+ `#6`)** | Ranking por `evidence_score` con **rampa FDR suave** (`q = 0.05 → 0.20`) | Top 5 + corte fotográfico `#5 QU0055` vs `#6 QU0280` (`Δ=0.005`) |

---

## 4. Coherencia etnohistórica aplicada

- **Jerarquía de Alejo Rojas:** `1° Posición/espacios físicos (A1, 35%)` → `2° Proporciones 1:1, 2:1, 10:1 y múltiplos ×10/×4 (A2, 25%)` → `3° Color abstracto A-B-A-B-A-B sin tintes fijos (A3, 25%)` → `4° Alineación en fronteras (A4, 15%)`.
- **Sierra vs. Costa (Huánuco vs. Canta 1549 en *Textos Andinos II*):** `A1` acepta tanto la arquitectura serrana de 3 zonas (con leva militar `500+500`) como la variante costera de 2 zonas sin cola militar, y evalúa proporciones internas en lugar de cifras absolutas (`4,000`).
- **Solución monocroma:** La economía de un solo color con separación espacial (Rojas `45:37`) emerge en **`#6 QU0280`** (`Atarco`, `R→L`, `100% AB`, `A1 = 0.97`, `A3 = 0.00`, `q = 0.043`).

---

## 5. Evidencias obtenidas (exactas de `audit_results_v4.json`)

### 5.1 Control positivo (`QU10001` — Modelo Huánuco 1549)
- **Cargador ciego (`26` cuerdas `nivel = 1`, `2,000 / 2,028`, incluye `+148` residuales `c.22–24`):** `S = 0.8761` (`A1=0.759, A2=0.973, A3=0.966, A4=0.839`), Null 1 **`z = +7.34`, `p = 0.0010`**, Null 2 `p = 0.0160`, Null 3 exacto `3/24 = 0.125`.
- **Núcleo Rojas (`23` cuerdas, `2,000 / 1,880`):** `S = 0.8352` (`A1=0.783, A2=0.979, A3=0.969` suben; `A4=0.494` sin búfer `BL/GG/GG`), Null 1 **`z = +4.89`, `p = 0.0010`**.
- **Carril 2 Horizontal a ciegas (ocultando todos los números):** `H = 0.9072`, media nula `0.4846`, **`z = +3.47`, `p = 0.0010`**.

### 5.2 Top 5 estricto Género Huánuco + corte fotográfico `#5 vs #6` (y clúster Leymebamba)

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

- **Enriquecimiento geográfico ciego (Leymebamba / Chachapoyas):** `3/11` del Smooth Top 11 (`4.66×`, hipergeométrica exacta `p_all = 0.0187`, `p_known = 0.0209`) y `3/10` del Cleaned Cliff Top 10 (`5.13×`, `p_all = 0.0141`). Además `#4 UR018` (`CMA-480/LC1-109B`) y `#11 UR017` (`CMA-480/LC1-109A`) fueron recuperados atados dentro de la misma *Serie 109* (Urton 2007/2008). **Límite honesto:** convergencia estructural independiente, nunca identidad semántica con Huánuco 1549; además el enriquecimiento depende del corte (Top 10 suave: 2/10, `p = 0.108`) y se presenta solo como pista.
- **Corte fotográfico `#5 vs #6` (`ΔEv = 0.005`):** `#5 QU0055` (`40c/10g`, pasa ambas ablaciones; G10 alterna `B:LC` con `W:None` de `4.0/4.0/1.0 cm`) aventaja mínimamente a `#6 QU0280` (`Atarco R→L`, variante monocroma de Alejo, con límite cuasi-sumatorio `G1=[16,16,20]=52` vs `[16,16,18]=50`).

### 5.3 Descartes didácticos (`#6`, `#8`, `#14`, `#36`, `#103`) y espejismo `QU0168`
- **`#8 QU0384/KH0400` (`UR160`, antiguo `#5` v3):** al eliminar la contaminación FDR de otros géneros cae a `q = 0.161` (`p = 0.016`, `cliff = #11`).
- **`#14 QU0318/KH0331` (`26c`, igual que Huánuco):** `z = +4.51`, `q = 0.034`, `N2 p = 0.036`, pero sin bipartición `50/50` (`A1 = 0.00`).
- **`#36 QU0228/KH0234` (`AS214`):** `S = 0.529` aparente, falla los 3 nulos (`p = 0.285`, `N2 p = 0.597`, `N3 p = 0.592`).
- **`#103 QU0369/KH0385` (Acari):** color alto (`A3 = 0.88`), pero hiperfragmentado en `28` grupos (`A4 = 0.00`, `p = 0.236`).
- **`#46 QU0168/KH0172` (`AS156`, Pachacamac, Berlín `VA42535`) — no se parece a Huánuco, pero sus cuentas cuadran (ver §6):** `S = 0.627` (`2,000 / 1,846`), pero **falla los 3 nulos** (`N1 p = 0.738`, `z = −0.60`, `q = 0.960`; `N2 p = 0.976`; `N3 p = 0.576`).

### 5.4 Auditoría de confusores y Carril 2 Horizontal (`167` limpias × `1,000` perms)
- **Confusores (Contreras 2026):** `r(log_groups)` cae **`42%`** (`+0.427 → +0.247`), `r(log_cords)` cae `34%` (`+0.314 → +0.207`), `r(val_cov) = +0.073` (neutro), catalogadores balanceados (`UR 13/184`, `AS 6/70`, `PE 1/25` en Top 20). **Confusor de paleta detectado:** Ascher (`AS`) codifica `KB` en solo `13.4%` (`0/41` en Huánuco 171) frente a `UR` `43.8%` y `PE` `51.8%` — por eso no afirmamos enriquecimiento cromático global del corpus, sino solo regional en `UR018` (`92.6%`) / Leymebamba.
- **Carril 2 Horizontal (`167` limpias, `8` con `0` nudos):** **`48 / 167` (`28.7%`)** pasan `q ≤ 0.10` (**`41`** a `q ≤ 0.05`), destacando `#2 QU0373` (`UR149`, Ullujalla, `z = +8.24`, `q = 0.006`), `#3 QU0178` (`AS166`, Ica, `30%v`, `z = +6.73`), **`UR001`** (`QU0230`, Leymebamba, `388c/29g`, `col_align = 1.00`, `z = +5.91, p = 0.001, q = 0.006`, `#19/167` — distinto de `UR006` calendario de Urton 2001) y **`QU0294`** (`UR070`, `procedencia = 'Huaquerones'`, `Museo Puruchuco`, `0` nudos, `6×4` periódico `tmpl = 0.633`, honestamente rechazado como alternancia binaria en `#97/167`, `p = 0.623`).


---

## 6. Segunda vara: cuentas exactas (`exact_sums/`)

Quipus usados: las 587 fichas para el detector A; 438 (≥ 12 cuerdas y ≥ 10 valores, sin anomalías de Dallas) para el detector B. Solo valores registrados: nunca se imputa un `NULL`. Evidencias:

| Ficha(s) | Evidencia | Contra el azar | Fuente independiente |
|---|---|---|---|
| `QU0168/KH0172` (`AS156`) | 6/6 identidades comprobables exactas; 2 columnas con cuerdas rotas (faltan 50 y 104) | 20,000 barajados con búsqueda completa: máx. 1 | Ascher y Ascher 1978, *Databook* |
| `QU0131/KH0134` (`AS120`) | 7/8 exactas, discrepancia de 1 | 20,000 barajados: máx. 1 | Notas de los Ascher (Khipu Field Guide) |
| `QU0476`, `QU0477`, `QU0488`, `QU0489`, `QU0491`, `QU0499` (Inkawasi) | 66 identidades exactas en 118 grupos comprobables | máx. del azar 2–3 y 4–7 frente a 6–15 observadas; hipergeométrica `2.4e-08` | Urton y Chu 2015, 2019 |

Ninguna de estas ocho fichas está a la vez entre las que resisten los nulos duros de parecido a Huánuco. Los motores del puesto: `QU0168` queda #46/171; tres de ellas caen como ruido en la familia de 170. Reproducir: `python3 run_all.py`.
