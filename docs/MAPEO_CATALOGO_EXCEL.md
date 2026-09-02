# Mapeo y Normalización Controlada del Catálogo Excel (Fase 03B.1 / 03B.2 — Catálogo Normalizado)

Este documento constituye el inventario canónico y análisis estructural formal para las **79 casillas programáticas** (rango `L:CL`) del registro diario de vacunación institucional, incorporando la totalidad de las **decisiones institucionales autorizadas de negocio**, incluyendo la resolución definitiva de la duplicación de Vitamina A 200 UI.

---

## 1. Alcance y Principios de Integridad

1. **Jerarquía Estructural:** Los encabezados del Excel se organizan en tres niveles conceptuales:
   $$\text{Grupo Poblacional} \longrightarrow \text{Intervención / Biológico} \longrightarrow \text{Dosis / Presentación}$$
2. **Confidencialidad:** Este documento se construyó exclusivamente a partir de los encabezados programáticos del Excel institucional. **No contiene registros ni datos personales de pacientes.**
3. **Separación de Niveles:**
   * **Nivel 1 (Fuente Verificada):** Encabezados textuales exactos del Excel (`columna_excel`, `grupo_original`, `intervencion_original`, `dosis_original`).
   * **Nivel 2 (Propuesta del Sistema):** Códigos técnicos normalizados, clasificación programática y estados de revisión.
4. **Distinción entre Casillas Físicas y Configuraciones del Dominio:**
   * Las **79 columnas físicas** del Excel se conservan íntegras en el inventario para garantizar trazabilidad histórica 100% auditable.
   * La normalización del dominio produce **76 configuraciones operativas reales**, dado que una columna física (`CD`) corresponde a una duplicación por error humano en el Excel original.
5. **Carácter No Modificante:** Este análisis **no modifica la base de datos, no crea fixtures ni altera los modelos existentes**.

---

## 2. Decisiones Institucionales de Negocio Incorporadas

### 2.1. Poliomielitis: IPV y OPV como Intervenciones Independientes
* **Decisión Institucional:** IPV (Poliomielitis Inactivada, inyectable) y OPV (Poliomielitis Oral bivalente/atenuada) son dos intervenciones sanitarias diferentes y **NO se unifican bajo un código genérico `POLIO`**.
* **Modelado Técnico:**
  * `IPV`: `codigo = 'IPV'`, `nombre = 'Polio Inactivada (IPV)'`, `tipo = 'VACUNA'`, dosis `1RA` y `3RA`.
  * `OPV`: `codigo = 'OPV'`, `nombre = 'Polio Oral (OPV)'`, `tipo = 'VACUNA'`, dosis `2DA`, `4TA` y `5TA`.
* **Impacto en el Mapeo:** Las **16 casillas** de polio (`P`, `Q`, `R`, `AH`, `AI`, `AJ`, `AK`, `AT`, `AU`, `AV`, `AW`, `BF`, `BG`, `BH`, `BI`, `BK`) quedan formalmente resueltas en estado `CLARO` / `LISTO_PARA_CARGA`.

### 2.2. Antitetánica y dT / DT Adulto como Intervenciones Independientes
* **Decisión Institucional:** `ANTI TETANICA` (columnas `BO:BS` en grupo `7 A 49 AÑOS`) y `PNO DT` (columnas `CE:CI` en grupo `POBLACION NO OBJETA`) son dos intervenciones independientes y **NO se fusionan**.
* **Modelado Técnico:**
  * `ANTI_TETANICA`: `codigo = 'ANTI_TETANICA'`, `nombre = 'Antitetánica'`, dosis `1RA` a `5TA`.
  * `DT`: `codigo = 'DT'`, `nombre = 'dT / DT'`, dosis `1RA` a `5TA` (manteniendo `PNO DT` como denominación original del Excel).
* **Impacto en el Mapeo:** Las **5 casillas** `CE:CI` quedan resueltas en estado `CLARO` / `LISTO_PARA_CARGA`.

### 2.3. Vitamina A 200 UI: Duplicación por Error Humano en el Excel (`CC` vs `CD`)
* **Decisión Institucional Definitiva:** El personal de salud confirmó que las dos columnas `CC` y `CD` (`POBLACION NO OBJETA / vit A / 200`) **NO representan dosis, subgrupos ni momentos de aplicación diferentes**, sino un **error humano de duplicación en el formato Excel**.
* **Modelado Técnico:**
  * Se genera **una única combinación programática normalizada**: `Intervencion: VIT_A` (`tipo = 'SUPLEMENTO'`) y `DosisIntervencion: 200000_UI` (`nombre = '200.000 UI'`). No se crean sufijos artificiales (`_D1`, `_D2`, `_S1`, `_S2`).
  * **Columna `CC`:** Asignada formalmente a `VIT_A / 200000_UI` en estado `CLARO` / `LISTO_PARA_CARGA`.
  * **Columna `CD`:** Se conserva en el inventario fuente como trazabilidad del Excel pero marcada como `NO_CARGAR_DUPLICADO`, evitando colisiones o duplicidades en base de datos.

### 2.4. COVID-19: Grupo Programático y Categoría Agregada Legacy (`CJ`)
* **Decisión Institucional:** En el nuevo sistema se registrará el `tipo de vacuna COVID + dosis`. La columna `CJ` del Excel (`COVID / COVID19 / unica`) representa una categoría agregada de reporte legacy.
* **Modelado Técnico:**
  * Se define el `GrupoPoblacional` `COVID` (`codigo = 'COVID'`).
  * Las combinaciones específicas de biológicos COVID y sus dosis se administrarán dinámicamente vía `EsquemaProgramatico` desde el panel institucional sin forzar una única casilla estática `COVID19/UNICA`.
* **Impacto en el Mapeo:** La casilla `CJ` se mantiene documentada como categoría legacy agregada en estado `PENDIENTE_VALIDACION`.

### 2.5. Vacunación Extraordinaria: Grupo Poblacional Sin Límite Etario (`CL`)
* **Decisión Institucional:** `VACUNACION EXTRAORDINARIAS` representa atenciones a poblaciones no tipificadas en los grupos etarios ordinarios.
* **Modelado Técnico:**
  * Se modela como `GrupoPoblacional` (`codigo = 'VACUNACION_EXTRAORDINARIA'`) con `edad_minima_meses = NULL` y `edad_maxima_meses = NULL`.
  * NO se modela como intervención ni como dosis.
  * La columna `CL` conserva `intervencion_original = ""` y `dosis_original = ""` reflejando la estructura real del Excel. Sus esquemas se configurarán dinámicamente vía `EsquemaProgramatico`.
* **Impacto en el Mapeo:** La casilla `CL` permanece en estado `PENDIENTE_VALIDACION` (sin esquema fijo 1:1 precargado).

### 2.6. Integridad de Constraints y Versionado Temporal
Al excluir la columna duplicada `CD` de la carga de esquemas:
* La combinación `(grupo_version, dosis)` dentro de `GrupoPoblacionalVersion` es **estrictamente única para las 76 casillas homologadas**.
* La restricción de base de datos `UniqueConstraint(fields=['grupo_version', 'dosis', 'vigente_desde'], name='unique_esquema_version_dosis_inicio')` se satisface al 100% sin necesidad de campos artificiales ni excepciones de integridad.

---

## 3. Matriz Canónica de Mapeo (79 Casillas)

> **Resumen de Estados:**
> * `CLARO` / `LISTO_PARA_CARGA`: **76 casillas** (generan 76 esquemas programáticos únicos)
> * `NO_CARGAR_DUPLICADO`: **1 casilla** (`CD` — duplicación física del Excel)
> * `GRUPO_SIN_ESQUEMA_ESTATICO`: **2 casillas** (`CJ` y `CL` — grupos dinámicos sin esquema estático 1:1)
> * `PENDIENTE_VALIDACION`: **0 casillas** (todas las decisiones institucionales cerradas)
> * **Total de Casillas Físicas:** **79 casillas**

| Col | Grupo Original en Excel | Intervención Original | Dosis Original | Grupo Propuesto | Intervención Propuesta | Dosis Propuesta | Tipo | Estado | Observaciones |
| :-: | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **L** | MENORES DE 1 AÑO | BCG | unica | `MENOR_1` | `BCG` | `UNICA` | VACUNA | `CLARO` | Dosis única recién nacido contra tuberculosis. |
| **M** | MENORES DE 1 AÑO | PENTA VALENTE | 1 | `MENOR_1` | `PENTA` | `1RA` | VACUNA | `CLARO` | 1ra dosis Pentavalente (2 meses). Normalización PENTA aprobada. |
| **N** | MENORES DE 1 AÑO | PENTA VALENTE | 2 | `MENOR_1` | `PENTA` | `2DA` | VACUNA | `CLARO` | 2da dosis Pentavalente (4 meses). Normalización PENTA aprobada. |
| **O** | MENORES DE 1 AÑO | PENTA VALENTE | 3 | `MENOR_1` | `PENTA` | `3RA` | VACUNA | `CLARO` | 3ra dosis Pentavalente (6 meses). Normalización PENTA aprobada. |
| **P** | MENORES DE 1 AÑO | ANTI POLIO | 1ra IPV | `MENOR_1` | `IPV` | `1RA` | VACUNA | `CLARO` | 1ra dosis IPV inyectable (2 meses). Decisión institucional: IPV independiente. |
| **Q** | MENORES DE 1 AÑO | ANTI POLIO | 2 | `MENOR_1` | `OPV` | `2DA` | VACUNA | `CLARO` | 2da dosis Polio oral bOPV (4 meses). Decisión institucional: OPV independiente. |
| **R** | MENORES DE 1 AÑO | ANTI POLIO | 3ra IPV | `MENOR_1` | `IPV` | `3RA` | VACUNA | `CLARO` | 3ra dosis IPV inyectable (6 meses). Decisión institucional: IPV independiente. |
| **S** | MENORES DE 1 AÑO | antirotavirus | 1 | `MENOR_1` | `ROTAVIRUS` | `1RA` | VACUNA | `CLARO` | Normalización antirotavirus $\rightarrow$ ROTAVIRUS aprobada (1ra dosis, 2 meses). |
| **T** | MENORES DE 1 AÑO | antirotavirus | 2 | `MENOR_1` | `ROTAVIRUS` | `2DA` | VACUNA | `CLARO` | Normalización antirotavirus $\rightarrow$ ROTAVIRUS aprobada (2da dosis, 4 meses). |
| **U** | MENORES DE 1 AÑO | INFLUENZA | 1 | `MENOR_1` | `INFLUENZA` | `1RA` | VACUNA | `CLARO` | 1ra dosis Influenza pediátrica (6 a 11 meses). Normalización INFLUENZA aprobada. |
| **V** | MENORES DE 1 AÑO | INFLUENZA | 2 | `MENOR_1` | `INFLUENZA` | `2DA` | VACUNA | `CLARO` | 2da dosis Influenza pediátrica (al mes de la 1ra). Normalización INFLUENZA aprobada. |
| **W** | MENORES DE 1 AÑO | NEUMO COCICA | 1 | `MENOR_1` | `NEUMOCOCICA` | `1RA` | VACUNA | `CLARO` | Normalización NEUMO COCICA $\rightarrow$ NEUMOCOCICA aprobada (1ra dosis, 2 meses). |
| **X** | MENORES DE 1 AÑO | NEUMO COCICA | 2 | `MENOR_1` | `NEUMOCOCICA` | `2DA` | VACUNA | `CLARO` | Normalización NEUMO COCICA $\rightarrow$ NEUMOCOCICA aprobada (2da dosis, 4 meses). |
| **Y** | MENORES DE 1 AÑO | NEUMO COCICA | 3 | `MENOR_1` | `NEUMOCOCICA` | `3RA` | VACUNA | `CLARO` | Normalización NEUMO COCICA $\rightarrow$ NEUMOCOCICA aprobada (3ra dosis / refuerzo, 6 meses). |
| **Z** | DE 1 AÑO (12 a 23 m) | SRP | 1 | `1_ANIO` | `SRP` | `1RA` | VACUNA | `CLARO` | 1ra dosis SRP (12 meses). Normalización SRP aprobada. |
| **AA** | DE 1 AÑO (12 a 23 m) | 2daSRP | 2 | `1_ANIO` | `SRP` | `2DA` | VACUNA | `CLARO` | 2da dosis SRP (normalización 2daSRP $\rightarrow$ SRP con dosis 2DA aprobada). |
| **AB** | DE 1 AÑO (12 a 23 m) | FA | unica | `1_ANIO` | `FA` | `UNICA` | VACUNA | `CLARO` | Fiebre Amarilla dosis única (12 a 23 meses). |
| **AC** | DE 1 AÑO (12 a 23 m) | INFL | unica | `1_ANIO` | `INFLUENZA` | `DOSIS_ANUAL` | VACUNA | `CLARO` | Abreviatura INFL normalizada a INFLUENZA (dosis anual pediátrica) aprobada. |
| **AD** | DE 1 AÑO (12 a 23 m) | PENTA VALENTE | 1 | `1_ANIO` | `PENTA` | `1RA` | VACUNA | `CLARO` | Pentavalente 1ra dosis rezagados 1 año. Normalización PENTA aprobada. |
| **AE** | DE 1 AÑO (12 a 23 m) | PENTA VALENTE | 2 | `1_ANIO` | `PENTA` | `2DA` | VACUNA | `CLARO` | Pentavalente 2da dosis rezagados 1 año. Normalización PENTA aprobada. |
| **AF** | DE 1 AÑO (12 a 23 m) | PENTA VALENTE | 3 | `1_ANIO` | `PENTA` | `3RA` | VACUNA | `CLARO` | Pentavalente 3ra dosis rezagados 1 año. Normalización PENTA aprobada. |
| **AG** | DE 1 AÑO (12 a 23 m) | PENTA VALENTE | 4 | `1_ANIO` | `PENTA` | `4TA` | VACUNA | `CLARO` | Pentavalente 4ta dosis (1er refuerzo a 18-23 meses). Normalización PENTA aprobada. |
| **AH** | DE 1 AÑO (12 a 23 m) | OPV ANTI POLIO | 1ra IPV | `1_ANIO` | `IPV` | `1RA` | VACUNA | `CLARO` | 1ra dosis IPV rezagados 1 año. Decisión institucional: IPV independiente. |
| **AI** | DE 1 AÑO (12 a 23 m) | OPV ANTI POLIO | 2 | `1_ANIO` | `OPV` | `2DA` | VACUNA | `CLARO` | 2da dosis OPV rezagados 1 año. Decisión institucional: OPV independiente. |
| **AJ** | DE 1 AÑO (12 a 23 m) | OPV ANTI POLIO | 3ra IPV | `1_ANIO` | `IPV` | `3RA` | VACUNA | `CLARO` | 3ra dosis IPV rezagados 1 año. Decisión institucional: IPV independiente. |
| **AK** | DE 1 AÑO (12 a 23 m) | OPV ANTI POLIO | 4 | `1_ANIO` | `OPV` | `4TA` | VACUNA | `CLARO` | 4ta dosis OPV (1er refuerzo a 18-23 meses). Decisión institucional: OPV independiente. |
| **AL** | 2 AÑOS (24 A 35 m) | SRP | 1 | `2_ANIOS` | `SRP` | `1RA` | VACUNA | `CLARO` | 1ra dosis SRP rezagados 2 años. Normalización SRP aprobada. |
| **AM** | 2 AÑOS (24 A 35 m) | 2daSRP | 2 | `2_ANIOS` | `SRP` | `2DA` | VACUNA | `CLARO` | 2da dosis SRP rezagados 2 años (normalización 2daSRP $\rightarrow$ SRP con dosis 2DA aprobada). |
| **AN** | 2 AÑOS (24 A 35 m) | FA | unica | `2_ANIOS` | `FA` | `UNICA` | VACUNA | `CLARO` | Fiebre Amarilla dosis única rezagados 2 años. |
| **AO** | 2 AÑOS (24 A 35 m) | INFL | unica | `2_ANIOS` | `INFLUENZA` | `DOSIS_ANUAL` | VACUNA | `CLARO` | Influenza dosis anual niños 2 años. Normalización INFLUENZA aprobada. |
| **AP** | 2 AÑOS (24 A 35 m) | PENTAVA LENTE | 1 | `2_ANIOS` | `PENTA` | `1RA` | VACUNA | `CLARO` | Variante PENTAVA LENTE normalizada a PENTA (1ra dosis rezagados 2 años) aprobada. |
| **AQ** | 2 AÑOS (24 A 35 m) | PENTAVA LENTE | 2 | `2_ANIOS` | `PENTA` | `2DA` | VACUNA | `CLARO` | PENTAVA LENTE 2da dosis rezagados. Normalización PENTA aprobada. |
| **AR** | 2 AÑOS (24 A 35 m) | PENTAVA LENTE | 3 | `2_ANIOS` | `PENTA` | `3RA` | VACUNA | `CLARO` | PENTAVA LENTE 3ra dosis rezagados. Normalización PENTA aprobada. |
| **AS** | 2 AÑOS (24 A 35 m) | PENTAVA LENTE | 4 | `2_ANIOS` | `PENTA` | `4TA` | VACUNA | `CLARO` | PENTAVA LENTE 4ta dosis rezagados. Normalización PENTA aprobada. |
| **AT** | 2 AÑOS (24 A 35 m) | OPV ANTIPOLIO | 1ra IPV | `2_ANIOS` | `IPV` | `1RA` | VACUNA | `CLARO` | 1ra dosis IPV rezagados 2 años. Decisión institucional: IPV independiente. |
| **AU** | 2 AÑOS (24 A 35 m) | OPV ANTIPOLIO | 2 | `2_ANIOS` | `OPV` | `2DA` | VACUNA | `CLARO` | 2da dosis OPV rezagados 2 años. Decisión institucional: OPV independiente. |
| **AV** | 2 AÑOS (24 A 35 m) | OPV ANTIPOLIO | 3ra IPV | `2_ANIOS` | `IPV` | `3RA` | VACUNA | `CLARO` | 3ra dosis IPV rezagados 2 años. Decisión institucional: IPV independiente. |
| **AW** | 2 AÑOS (24 A 35 m) | OPV ANTIPOLIO | 4 | `2_ANIOS` | `OPV` | `4TA` | VACUNA | `CLARO` | 4ta dosis OPV rezagados 2 años. Decisión institucional: OPV independiente. |
| **AX** | 3 AÑOS (36 A 47 m) | SRP | 1 | `3_ANIOS` | `SRP` | `1RA` | VACUNA | `CLARO` | 1ra dosis SRP rezagados 3 años. Normalización SRP aprobada. |
| **AY** | 3 AÑOS (36 A 47 m) | 2daSRP | 2 | `3_ANIOS` | `SRP` | `2DA` | VACUNA | `CLARO` | 2da dosis SRP rezagados 3 años. Normalización SRP aprobada. |
| **AZ** | 3 AÑOS (36 A 47 m) | FA | unica | `3_ANIOS` | `FA` | `UNICA` | VACUNA | `CLARO` | Fiebre Amarilla rezagados 3 años. |
| **BA** | 3 AÑOS (36 A 47 m) | INFL | unica | `3_ANIOS` | `INFLUENZA` | `DOSIS_ANUAL` | VACUNA | `CLARO` | Influenza dosis anual 3 años. Normalización INFLUENZA aprobada. |
| **BB** | 3 AÑOS (36 A 47 m) | PENTAVA LENTE | 1 | `3_ANIOS` | `PENTA` | `1RA` | VACUNA | `CLARO` | PENTAVA LENTE 1ra dosis rezagados 3 años. Normalización PENTA aprobada. |
| **BC** | 3 AÑOS (36 A 47 m) | PENTAVA LENTE | 2 | `3_ANIOS` | `PENTA` | `2DA` | VACUNA | `CLARO` | PENTAVA LENTE 2da dosis rezagados 3 años. Normalización PENTA aprobada. |
| **BD** | 3 AÑOS (36 A 47 m) | PENTAVA LENTE | 3 | `3_ANIOS` | `PENTA` | `3RA` | VACUNA | `CLARO` | PENTAVA LENTE 3ra dosis rezagados 3 años. Normalización PENTA aprobada. |
| **BE** | 3 AÑOS (36 A 47 m) | PENTAVA LENTE | 4 | `3_ANIOS` | `PENTA` | `4TA` | VACUNA | `CLARO` | PENTAVA LENTE 4ta dosis rezagados 3 años. Normalización PENTA aprobada. |
| **BF** | 3 AÑOS (36 A 47 m) | OPV ANTIPOLIO | 1ra IPV | `3_ANIOS` | `IPV` | `1RA` | VACUNA | `CLARO` | 1ra dosis IPV rezagados 3 años. Decisión institucional: IPV independiente. |
| **BG** | 3 AÑOS (36 A 47 m) | OPV ANTIPOLIO | 2 | `3_ANIOS` | `OPV` | `2DA` | VACUNA | `CLARO` | 2da dosis OPV rezagados 3 años. Decisión institucional: OPV independiente. |
| **BH** | 3 AÑOS (36 A 47 m) | OPV ANTIPOLIO | 3ra IPV | `3_ANIOS` | `IPV` | `3RA` | VACUNA | `CLARO` | 3ra dosis IPV rezagados 3 años. Decisión institucional: IPV independiente. |
| **BI** | 3 AÑOS (36 A 47 m) | OPV ANTIPOLIO | 4 | `3_ANIOS` | `OPV` | `4TA` | VACUNA | `CLARO` | 4ta dosis OPV rezagados 3 años. Decisión institucional: OPV independiente. |
| **BJ** | 4 AÑOS | pv | 5 | `4_ANIOS` | `PENTA` | `5TA` | VACUNA | `CLARO` | Normalización pv $\rightarrow$ PENTA con dosis 5TA (2do refuerzo a 4 años) aprobada. |
| **BK** | 4 AÑOS | OPV | 5 | `4_ANIOS` | `OPV` | `5TA` | VACUNA | `CLARO` | 5ta dosis OPV (2do refuerzo a los 4 años). Decisión institucional: OPV independiente. |
| **BL** | 4 AÑOS | SRP | 2 | `4_ANIOS` | `SRP` | `2DA` | VACUNA | `CLARO` | 2da dosis SRP rezagados 4 años. Normalización SRP aprobada. |
| **BM** | 4 AÑOS | FA | unica | `4_ANIOS` | `FA` | `UNICA` | VACUNA | `CLARO` | Fiebre Amarilla rezagados 4 años. |
| **BN** | 4 AÑOS | INFL | unica | `4_ANIOS` | `INFLUENZA` | `DOSIS_ANUAL` | VACUNA | `CLARO` | Influenza dosis anual 4 años. Normalización INFLUENZA aprobada. |
| **BO** | 7 A 49 AÑOS | ANTI TETANICA | 1 | `7_A_49_ANIOS` | `ANTI_TETANICA` | `1RA` | VACUNA | `CLARO` | 1ra dosis Antitetánica (7 a 49 años). Decisión institucional: ANTI_TETANICA independiente de DT. |
| **BP** | 7 A 49 AÑOS | ANTI TETANICA | 2 | `7_A_49_ANIOS` | `ANTI_TETANICA` | `2DA` | VACUNA | `CLARO` | 2da dosis Antitetánica. Decisión institucional: ANTI_TETANICA independiente de DT. |
| **BQ** | 7 A 49 AÑOS | ANTI TETANICA | 3 | `7_A_49_ANIOS` | `ANTI_TETANICA` | `3RA` | VACUNA | `CLARO` | 3ra dosis Antitetánica. Decisión institucional: ANTI_TETANICA independiente de DT. |
| **BR** | 7 A 49 AÑOS | ANTI TETANICA | 4 | `7_A_49_ANIOS` | `ANTI_TETANICA` | `4TA` | VACUNA | `CLARO` | 4ta dosis Antitetánica. Decisión institucional: ANTI_TETANICA independiente de DT. |
| **BS** | 7 A 49 AÑOS | ANTI TETANICA | 5 | `7_A_49_ANIOS` | `ANTI_TETANICA` | `5TA` | VACUNA | `CLARO` | 5ta dosis Antitetánica. Decisión institucional: ANTI_TETANICA independiente de DT. |
| **BT** | 5 a49a | SR | unica | `5_A_49_ANIOS` | `SR` | `UNICA` | VACUNA | `CLARO` | Vacuna Doble Viral (Sarampión-Rubeola) en población 5 a 49 años. |
| **BU** | 10 a | VPH | unica | `10_ANIOS` | `VPH` | `UNICA` | VACUNA | `CLARO` | Vacuna contra VPH dosis única en cohorte escolar 10 años. |
| **BV** | TRAB. SALUD. OTROS | HEP B | 1 | `TRAB_SALUD_OTROS` | `HEP_B` | `1RA` | VACUNA | `CLARO` | 1ra dosis Hepatitis B personal de salud y esenciales. |
| **BW** | TRAB. SALUD. OTROS | HEP B | 2 | `TRAB_SALUD_OTROS` | `HEP_B` | `2DA` | VACUNA | `CLARO` | 2da dosis Hepatitis B personal de salud. |
| **BX** | TRAB. SALUD. OTROS | HEP B | 3 | `TRAB_SALUD_OTROS` | `HEP_B` | `3RA` | VACUNA | `CLARO` | 3ra dosis Hepatitis B personal de salud. |
| **BY** | > 60a | INFL | unica | `MAYOR_60` | `INFLUENZA` | `DOSIS_ANUAL` | VACUNA | `CLARO` | Influenza anual para adultos mayores (> 60 años). Normalización INFLUENZA aprobada. |
| **BZ** | POBLACION NO OBJETA | FA | unica | `POBLACION_NO_OBJETO` | `FA` | `UNICA` | VACUNA | `CLARO` | Fiebre Amarilla dosis única en población no objeto. |
| **CA** | POBLACION NO OBJETA | VPH | unica | `POBLACION_NO_OBJETO` | `VPH` | `UNICA` | VACUNA | `CLARO` | VPH dosis única en población no objeto. |
| **CB** | POBLACION NO OBJETA | vit A | 100 | `POBLACION_NO_OBJETO` | `VIT_A` | `100000_UI` | SUPLEMENTO | `CLARO` | Vitamina A 100.000 UI en población no objeto. |
| **CC** | POBLACION NO OBJETA | vit A | 200 | `POBLACION_NO_OBJETO` | `VIT_A` | `200000_UI` | SUPLEMENTO | `CLARO` | Vitamina A 200.000 UI en población no objeto. Casilla programática oficial aprobada. |
| **CD** | POBLACION NO OBJETA | vit A | 200 | `POBLACION_NO_OBJETO` | `VIT_A` | `200000_UI` | SUPLEMENTO | `NO_CARGAR_DUPLICADO` | Duplicación confirmada en Excel por error humano. Representa la misma casilla que CC. No genera segundo esquema. |
| **CE** | POBLACION NO OBJETA | PNO DT | 1 | `POBLACION_NO_OBJETO` | `DT` | `1RA` | VACUNA | `CLARO` | 1ra dosis dT / DT en población no objeto. Decisión institucional: DT independiente de Antitetánica. |
| **CF** | POBLACION NO OBJETA | PNO DT | 2 | `POBLACION_NO_OBJETO` | `DT` | `2DA` | VACUNA | `CLARO` | 2da dosis dT / DT en población no objeto. Decisión institucional: DT independiente. |
| **CG** | POBLACION NO OBJETA | PNO DT | 3 | `POBLACION_NO_OBJETO` | `DT` | `3RA` | VACUNA | `CLARO` | 3ra dosis dT / DT en población no objeto. Decisión institucional: DT independiente. |
| **CH** | POBLACION NO OBJETA | PNO DT | 4 | `POBLACION_NO_OBJETO` | `DT` | `4TA` | VACUNA | `CLARO` | 4ta dosis dT / DT en población no objeto. Decisión institucional: DT independiente. |
| **CI** | POBLACION NO OBJETA | PNO DT | 5 | `POBLACION_NO_OBJETO` | `DT` | `5TA` | VACUNA | `CLARO` | 5ta dosis dT / DT en población no objeto. Decisión institucional: DT independiente. |
| **CJ** | COVID | COVID19 | unica | `COVID` | | | VACUNA | `GRUPO_SIN_ESQUEMA_ESTATICO` | Categoría agregada legacy del Excel. En el nuevo sistema se registrará tipo de vacuna COVID + dosis mediante configuración dinámica en GrupoPoblacional COVID. |
| **CK** | OTROS | INFL | unica | `OTROS` | `INFLUENZA` | `DOSIS_ANUAL` | VACUNA | `CLARO` | Influenza (INFL) bajo grupo OTROS. Normalización INFLUENZA aprobada. |
| **CL** | VACUNACION EXTRAORDINARIAS | | | `VACUNACION_EXTRAORDINARIA` | | | OTRO | `GRUPO_SIN_ESQUEMA_ESTATICO` | Grupo poblacional sin límites etarios para personas fuera de grupos ordinarios. Intervenciones y dosis aplicables se configuran dinámicamente vía EsquemaProgramatico. |

---

## 4. Clasificación Definitiva para Fase 03B.2

### 4.1. Catálogo Base Listo para Carga Inicial (`LISTO_PARA_CARGA`)
* **Grupos Poblacionales Listos (14 grupos):**
  1. `MENOR_1` (Menores de 1 año, 0 a 11 meses)
  2. `1_ANIO` (De 1 año, 12 a 23 meses)
  3. `2_ANIOS` (2 años, 24 a 35 meses)
  4. `3_ANIOS` (3 años, 36 a 47 meses)
  5. `4_ANIOS` (4 años, 48 a 59 meses)
  6. `7_A_49_ANIOS` (7 a 49 años, 84 a 599 meses)
  7. `5_A_49_ANIOS` (5 a 49 años, 60 a 599 meses)
  8. `10_ANIOS` (10 años, 120 a 131 meses)
  9. `TRAB_SALUD_OTROS` (Trabajadores de salud y otros grupos)
  10. `MAYOR_60` (Mayores de 60 años, $\ge 720$ meses)
  11. `POBLACION_NO_OBJETO` (Población no objeto)
  12. `COVID` (Grupo programático para vacunas COVID-19)
  13. `OTROS` (Otros grupos)
  14. `VACUNACION_EXTRAORDINARIA` (Grupo sin rango etario obligatorio)

* **Intervenciones Listas (15 intervenciones):**
  1. `BCG` (Vacuna BCG)
  2. `PENTA` (Vacuna Pentavalente)
  3. `IPV` (Vacuna Polio Inactivada)
  4. `OPV` (Vacuna Polio Oral Bivalente)
  5. `ROTAVIRUS` (Vacuna Antirotavirus)
  6. `INFLUENZA` (Vacuna contra Influenza)
  7. `NEUMOCOCICA` (Vacuna Neumocócica Conjugada)
  8. `SRP` (Vacuna Sarampión, Rubeola, Paperas)
  9. `FA` (Vacuna contra Fiebre Amarilla)
  10. `ANTI_TETANICA` (Vacuna Antitetánica)
  11. `SR` (Vacuna Doble Viral Sarampión-Rubeola)
  12. `VPH` (Vacuna contra Virus del Papiloma Humano)
  13. `HEP_B` (Vacuna contra Hepatitis B)
  14. `VIT_A` (Suplemento de Vitamina A)
  15. `DT` (Vacuna dT / DT Adulto)

* **Esquemas Programáticos Listos para Carga Inicial:**
  * **76 combinaciones únicas de esquemas programáticos** (100% libres de colisiones).

### 4.2. Casilla Duplicada del Excel Excluida (`NO_CARGAR_DUPLICADO`)
* **`CD` (Vitamina A 200 UI):** Duplicación física en Excel de la columna `CC`. No genera registro en BD.

### 4.3. Grupos Dinámicos Sin Esquema Estático (`GRUPO_SIN_ESQUEMA_ESTATICO`)
1. **`CJ` (COVID-19):** Se crea el grupo `COVID`, pero las vacunas específicas y dosis se configurarán dinámicamente desde el panel administrativo.
2. **`CL` (Vacunación Extraordinaria):** Se crea el grupo `VACUNACION_EXTRAORDINARIA`, pero sus esquemas se configurarán dinámicamente.
