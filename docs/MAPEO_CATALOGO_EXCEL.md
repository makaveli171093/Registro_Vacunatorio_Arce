# Mapeo y Normalización Controlada del Catálogo Excel (Fase 03B.1 — Decisiones Actualizadas)

Este documento constituye el inventario canónico y análisis estructural formal para las **79 casillas programáticas** (rango `L:CL`) del registro diario de vacunación, incorporando las **normalizaciones formalmente aprobadas** y delimitando con precisión las **5 decisiones funcionales que permanecen abiertas**.

---

## 1. Alcance y Principios de Integridad

1. **Jerarquía Estructural:** Los encabezados del Excel se organizan en tres niveles conceptuales:
   $$\text{Grupo Poblacional} \longrightarrow \text{Intervención / Biológico} \longrightarrow \text{Dosis / Presentación}$$
2. **Confidencialidad:** Este documento se construyó exclusivamente a partir de los encabezados programáticos del Excel institucional. **No contiene registros ni datos personales de pacientes.**
3. **Separación de Niveles:**
   * **Nivel 1 (Fuente Verificada):** Encabezados textuales exactos del Excel (`columna_excel`, `grupo_original`, `intervencion_original`, `dosis_original`).
   * **Nivel 2 (Propuesta del Sistema):** Códigos técnicos normalizados, clasificación programática y estados de revisión.
4. **Carácter No Modificante:** Este análisis **no modifica la base de datos, no crea fixtures ni altera los modelos existentes**.

---

## 2. Normalizaciones Aprobadas

1. **Pentavalente (`PENTA`):**
   * Equivalencias unificadas: `PENTA VALENTE` $\rightarrow$ `PENTA`, `PENTAVA LENTE` $\rightarrow$ `PENTA`, `pv` $\rightarrow$ `PENTA`.
   * Columna `BJ` (`4 AÑOS`, original `pv`, dosis `5`) $\rightarrow$ Normalizada a `PENTA` / `5TA` con estado `CLARO`.
2. **Influenza (`INFLUENZA`):**
   * Equivalencias unificadas: `INFLUENZA` $\rightarrow$ `INFLUENZA`, `INFL` $\rightarrow$ `INFLUENZA`.
3. **Rotavirus (`ROTAVIRUS`):**
   * Equivalencia unificada: `antirotavirus` $\rightarrow$ `ROTAVIRUS`.
4. **Neumocócica (`NEUMOCOCICA`):**
   * Equivalencia unificada: `NEUMO COCICA` $\rightarrow$ `NEUMOCOCICA`.
5. **SRP (`SRP`):**
   * Equivalencias unificadas: `SRP / 1` $\rightarrow$ `SRP / 1RA`, `2daSRP / 2` $\rightarrow$ `SRP / 2DA`, `SRP / 2` $\rightarrow$ `SRP / 2DA`. `2daSRP` no es una intervención independiente.
6. **Antitetánica (`ANTI_TETANICA`):**
   * Normalización aprobada para columnas `BO:BS` (`7 A 49 AÑOS`) con dosis `1RA` a `5TA`. Se mantiene separada de `PNO DT`.

---

## 3. Matriz Canónica con Decisiones Actualizadas (79 Casillas)

> **Resumen de Estados:**
> * `CLARO` (**54 casillas**): Normalizaciones formalmente aprobadas y homologadas.
> * `PENDIENTE_VALIDACION` (**25 casillas**): Decisiones clínicas o estructurales que permanecen abiertas.

| Col | Grupo Original en Excel | Intervención Original | Dosis Original | Grupo Propuesto | Intervención Propuesta | Dosis Propuesta | Tipo | Estado | Observaciones |
| :-: | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **L** | MENORES DE 1 AÑO | BCG | unica | `MENOR_1` | `BCG` | `UNICA` | VACUNA | `CLARO` | Dosis única recién nacido contra tuberculosis. |
| **M** | MENORES DE 1 AÑO | PENTA VALENTE | 1 | `MENOR_1` | `PENTA` | `1RA` | VACUNA | `CLARO` | 1ra dosis Pentavalente (2 meses). Normalización PENTA aprobada. |
| **N** | MENORES DE 1 AÑO | PENTA VALENTE | 2 | `MENOR_1` | `PENTA` | `2DA` | VACUNA | `CLARO` | 2da dosis Pentavalente (4 meses). Normalización PENTA aprobada. |
| **O** | MENORES DE 1 AÑO | PENTA VALENTE | 3 | `MENOR_1` | `PENTA` | `3RA` | VACUNA | `CLARO` | 3ra dosis Pentavalente (6 meses). Normalización PENTA aprobada. |
| **P** | MENORES DE 1 AÑO | ANTI POLIO | 1ra IPV | `MENOR_1` | `POLIO` | `1RA_IPV` | VACUNA | `PENDIENTE_VALIDACION` | 1ra dosis IPV inyectable. Pendiente validación IPV/OPV. |
| **Q** | MENORES DE 1 AÑO | ANTI POLIO | 2 | `MENOR_1` | `POLIO` | `2DA` | VACUNA | `PENDIENTE_VALIDACION` | 2da dosis Polio. Pendiente validación IPV/OPV. |
| **R** | MENORES DE 1 AÑO | ANTI POLIO | 3ra IPV | `MENOR_1` | `POLIO` | `3RA_IPV` | VACUNA | `PENDIENTE_VALIDACION` | 3ra dosis IPV inyectable. Pendiente validación IPV/OPV. |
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
| **AH** | DE 1 AÑO (12 a 23 m) | OPV ANTI POLIO | 1ra IPV | `1_ANIO` | `POLIO` | `1RA_IPV` | VACUNA | `PENDIENTE_VALIDACION` | 1ra dosis IPV rezagados 1 año. Pendiente validación IPV/OPV. |
| **AI** | DE 1 AÑO (12 a 23 m) | OPV ANTI POLIO | 2 | `1_ANIO` | `POLIO` | `2DA` | VACUNA | `PENDIENTE_VALIDACION` | 2da dosis Polio rezagados 1 año. Pendiente validación IPV/OPV. |
| **AJ** | DE 1 AÑO (12 a 23 m) | OPV ANTI POLIO | 3ra IPV | `1_ANIO` | `POLIO` | `3RA_IPV` | VACUNA | `PENDIENTE_VALIDACION` | 3ra dosis IPV rezagados 1 año. Pendiente validación IPV/OPV. |
| **AK** | DE 1 AÑO (12 a 23 m) | OPV ANTI POLIO | 4 | `1_ANIO` | `POLIO` | `4TA` | VACUNA | `PENDIENTE_VALIDACION` | 4ta dosis Polio (1er refuerzo a 18-23 meses). Pendiente validación IPV/OPV. |
| **AL** | 2 AÑOS (24 A 35 m) | SRP | 1 | `2_ANIOS` | `SRP` | `1RA` | VACUNA | `CLARO` | 1ra dosis SRP rezagados 2 años. Normalización SRP aprobada. |
| **AM** | 2 AÑOS (24 A 35 m) | 2daSRP | 2 | `2_ANIOS` | `SRP` | `2DA` | VACUNA | `CLARO` | 2da dosis SRP rezagados 2 años (normalización 2daSRP $\rightarrow$ SRP con dosis 2DA aprobada). |
| **AN** | 2 AÑOS (24 A 35 m) | FA | unica | `2_ANIOS` | `FA` | `UNICA` | VACUNA | `CLARO` | Fiebre Amarilla dosis única rezagados 2 años. |
| **AO** | 2 AÑOS (24 A 35 m) | INFL | unica | `2_ANIOS` | `INFLUENZA` | `DOSIS_ANUAL` | VACUNA | `CLARO` | Influenza dosis anual niños 2 años. Normalización INFLUENZA aprobada. |
| **AP** | 2 AÑOS (24 A 35 m) | PENTAVA LENTE | 1 | `2_ANIOS` | `PENTA` | `1RA` | VACUNA | `CLARO` | Variante PENTAVA LENTE normalizada a PENTA (1ra dosis rezagados 2 años) aprobada. |
| **AQ** | 2 AÑOS (24 A 35 m) | PENTAVA LENTE | 2 | `2_ANIOS` | `PENTA` | `2DA` | VACUNA | `CLARO` | PENTAVA LENTE 2da dosis rezagados. Normalización PENTA aprobada. |
| **AR** | 2 AÑOS (24 A 35 m) | PENTAVA LENTE | 3 | `2_ANIOS` | `PENTA` | `3RA` | VACUNA | `CLARO` | PENTAVA LENTE 3ra dosis rezagados. Normalización PENTA aprobada. |
| **AS** | 2 AÑOS (24 A 35 m) | PENTAVA LENTE | 4 | `2_ANIOS` | `PENTA` | `4TA` | VACUNA | `CLARO` | PENTAVA LENTE 4ta dosis rezagados. Normalización PENTA aprobada. |
| **AT** | 2 AÑOS (24 A 35 m) | OPV ANTIPOLIO | 1ra IPV | `2_ANIOS` | `POLIO` | `1RA_IPV` | VACUNA | `PENDIENTE_VALIDACION` | 1ra dosis IPV rezagados 2 años. Pendiente validación IPV/OPV. |
| **AU** | 2 AÑOS (24 A 35 m) | OPV ANTIPOLIO | 2 | `2_ANIOS` | `POLIO` | `2DA` | VACUNA | `PENDIENTE_VALIDACION` | 2da dosis Polio rezagados 2 años. Pendiente validación IPV/OPV. |
| **AV** | 2 AÑOS (24 A 35 m) | OPV ANTIPOLIO | 3ra IPV | `2_ANIOS` | `POLIO` | `3RA_IPV` | VACUNA | `PENDIENTE_VALIDACION` | 3ra dosis IPV rezagados 2 años. Pendiente validación IPV/OPV. |
| **AW** | 2 AÑOS (24 A 35 m) | OPV ANTIPOLIO | 4 | `2_ANIOS` | `POLIO` | `4TA` | VACUNA | `PENDIENTE_VALIDACION` | 4ta dosis Polio rezagados 2 años. Pendiente validación IPV/OPV. |
| **AX** | 3 AÑOS (36 A 47 m) | SRP | 1 | `3_ANIOS` | `SRP` | `1RA` | VACUNA | `CLARO` | 1ra dosis SRP rezagados 3 años. Normalización SRP aprobada. |
| **AY** | 3 AÑOS (36 A 47 m) | 2daSRP | 2 | `3_ANIOS` | `SRP` | `2DA` | VACUNA | `CLARO` | 2da dosis SRP rezagados 3 años. Normalización SRP aprobada. |
| **AZ** | 3 AÑOS (36 A 47 m) | FA | unica | `3_ANIOS` | `FA` | `UNICA` | VACUNA | `CLARO` | Fiebre Amarilla rezagados 3 años. |
| **BA** | 3 AÑOS (36 A 47 m) | INFL | unica | `3_ANIOS` | `INFLUENZA` | `DOSIS_ANUAL` | VACUNA | `CLARO` | Influenza dosis anual 3 años. Normalización INFLUENZA aprobada. |
| **BB** | 3 AÑOS (36 A 47 m) | PENTAVA LENTE | 1 | `3_ANIOS` | `PENTA` | `1RA` | VACUNA | `CLARO` | PENTAVA LENTE 1ra dosis rezagados 3 años. Normalización PENTA aprobada. |
| **BC** | 3 AÑOS (36 A 47 m) | PENTAVA LENTE | 2 | `3_ANIOS` | `PENTA` | `2DA` | VACUNA | `CLARO` | PENTAVA LENTE 2da dosis rezagados 3 años. Normalización PENTA aprobada. |
| **BD** | 3 AÑOS (36 A 47 m) | PENTAVA LENTE | 3 | `3_ANIOS` | `PENTA` | `3RA` | VACUNA | `CLARO` | PENTAVA LENTE 3ra dosis rezagados 3 años. Normalización PENTA aprobada. |
| **BE** | 3 AÑOS (36 A 47 m) | PENTAVA LENTE | 4 | `3_ANIOS` | `PENTA` | `4TA` | VACUNA | `CLARO` | PENTAVA LENTE 4ta dosis rezagados 3 años. Normalización PENTA aprobada. |
| **BF** | 3 AÑOS (36 A 47 m) | OPV ANTIPOLIO | 1ra IPV | `3_ANIOS` | `POLIO` | `1RA_IPV` | VACUNA | `PENDIENTE_VALIDACION` | 1ra dosis IPV rezagados 3 años. Pendiente validación IPV/OPV. |
| **BG** | 3 AÑOS (36 A 47 m) | OPV ANTIPOLIO | 2 | `3_ANIOS` | `POLIO` | `2DA` | VACUNA | `PENDIENTE_VALIDACION` | 2da dosis Polio rezagados 3 años. Pendiente validación IPV/OPV. |
| **BH** | 3 AÑOS (36 A 47 m) | OPV ANTIPOLIO | 3ra IPV | `3_ANIOS` | `POLIO` | `3RA_IPV` | VACUNA | `PENDIENTE_VALIDACION` | 3ra dosis IPV rezagados 3 años. Pendiente validación IPV/OPV. |
| **BI** | 3 AÑOS (36 A 47 m) | OPV ANTIPOLIO | 4 | `3_ANIOS` | `POLIO` | `4TA` | VACUNA | `PENDIENTE_VALIDACION` | 4ta dosis Polio rezagados 3 años. Pendiente validación IPV/OPV. |
| **BJ** | 4 AÑOS | pv | 5 | `4_ANIOS` | `PENTA` | `5TA` | VACUNA | `CLARO` | Normalización pv $\rightarrow$ PENTA con dosis 5TA (2do refuerzo a 4 años) aprobada. |
| **BK** | 4 AÑOS | OPV | 5 | `4_ANIOS` | `POLIO` | `5TA` | VACUNA | `PENDIENTE_VALIDACION` | Dosis 5 OPV (2do refuerzo a los 4 años). Pendiente validación IPV/OPV. |
| **BL** | 4 AÑOS | SRP | 2 | `4_ANIOS` | `SRP` | `2DA` | VACUNA | `CLARO` | 2da dosis SRP rezagados 4 años. Normalización SRP aprobada. |
| **BM** | 4 AÑOS | FA | unica | `4_ANIOS` | `FA` | `UNICA` | VACUNA | `CLARO` | Fiebre Amarilla rezagados 4 años. |
| **BN** | 4 AÑOS | INFL | unica | `4_ANIOS` | `INFLUENZA` | `DOSIS_ANUAL` | VACUNA | `CLARO` | Influenza dosis anual 4 años. Normalización INFLUENZA aprobada. |
| **BO** | 7 A 49 AÑOS | ANTI TETANICA | 1 | `7_A_49_ANIOS` | `ANTI_TETANICA` | `1RA` | VACUNA | `CLARO` | 1ra dosis Antitetánica (7 a 49 años). |
| **BP** | 7 A 49 AÑOS | ANTI TETANICA | 2 | `7_A_49_ANIOS` | `ANTI_TETANICA` | `2DA` | VACUNA | `CLARO` | 2da dosis Antitetánica. |
| **BQ** | 7 A 49 AÑOS | ANTI TETANICA | 3 | `7_A_49_ANIOS` | `ANTI_TETANICA` | `3RA` | VACUNA | `CLARO` | 3ra dosis Antitetánica. |
| **BR** | 7 A 49 AÑOS | ANTI TETANICA | 4 | `7_A_49_ANIOS` | `ANTI_TETANICA` | `4TA` | VACUNA | `CLARO` | 4ta dosis Antitetánica. |
| **BS** | 7 A 49 AÑOS | ANTI TETANICA | 5 | `7_A_49_ANIOS` | `ANTI_TETANICA` | `5TA` | VACUNA | `CLARO` | 5ta dosis Antitetánica. |
| **BT** | 5 a49a | SR | unica | `5_A_49_ANIOS` | `SR` | `UNICA` | VACUNA | `CLARO` | Vacuna Doble Viral (Sarampión-Rubeola) en población 5 a 49 años. |
| **BU** | 10 a | VPH | unica | `10_ANIOS` | `VPH` | `UNICA` | VACUNA | `CLARO` | Vacuna contra VPH dosis única en cohorte escolar 10 años. |
| **BV** | TRAB. SALUD. OTROS | HEP B | 1 | `TRAB_SALUD_OTROS` | `HEP_B` | `1RA` | VACUNA | `CLARO` | 1ra dosis Hepatitis B personal de salud y esenciales. |
| **BW** | TRAB. SALUD. OTROS | HEP B | 2 | `TRAB_SALUD_OTROS` | `HEP_B` | `2DA` | VACUNA | `CLARO` | 2da dosis Hepatitis B personal de salud. |
| **BX** | TRAB. SALUD. OTROS | HEP B | 3 | `TRAB_SALUD_OTROS` | `HEP_B` | `3RA` | VACUNA | `CLARO` | 3ra dosis Hepatitis B personal de salud. |
| **BY** | > 60a | INFL | unica | `MAYOR_60` | `INFLUENZA` | `DOSIS_ANUAL` | VACUNA | `CLARO` | Influenza anual para adultos mayores (> 60 años). Normalización INFLUENZA aprobada. |
| **BZ** | POBLACION NO OBJETA | FA | unica | `POBLACION_NO_OBJETO` | `FA` | `UNICA` | VACUNA | `CLARO` | Fiebre Amarilla dosis única en población no objeto. |
| **CA** | POBLACION NO OBJETA | VPH | unica | `POBLACION_NO_OBJETO` | `VPH` | `UNICA` | VACUNA | `CLARO` | VPH dosis única en población no objeto. |
| **CB** | POBLACION NO OBJETA | vit A | 100 | `POBLACION_NO_OBJETO` | `VIT_A` | `100000_UI` | SUPLEMENTO | `CLARO` | Vitamina A 100.000 UI en población no objeto. |
| **CC** | POBLACION NO OBJETA | vit A | 200 | `POBLACION_NO_OBJETO` | `VIT_A` | `200000_UI` | SUPLEMENTO | `PENDIENTE_VALIDACION` | 1ra columna física de Vitamina A 200 en PNO. Pendiente definir diferencia funcional con columna CD. |
| **CD** | POBLACION NO OBJETA | vit A | 200 | `POBLACION_NO_OBJETO` | `VIT_A` | `200000_UI` | SUPLEMENTO | `PENDIENTE_VALIDACION` | 2da columna física de Vitamina A 200 en PNO. Pendiente definir diferencia funcional con columna CC. |
| **CE** | POBLACION NO OBJETA | PNO DT | 1 | `POBLACION_NO_OBJETO` | `PNO_DT` | `1RA` | VACUNA | `PENDIENTE_VALIDACION` | 1ra dosis PNO DT. Pendiente validar relación conceptual con ANTI TETANICA. |
| **CF** | POBLACION NO OBJETA | PNO DT | 2 | `POBLACION_NO_OBJETO` | `PNO_DT` | `2DA` | VACUNA | `PENDIENTE_VALIDACION` | 2da dosis PNO DT. Pendiente validar relación con ANTI TETANICA. |
| **CG** | POBLACION NO OBJETA | PNO DT | 3 | `POBLACION_NO_OBJETO` | `PNO_DT` | `3RA` | VACUNA | `PENDIENTE_VALIDACION` | 3ra dosis PNO DT. Pendiente validar relación con ANTI TETANICA. |
| **CH** | POBLACION NO OBJETA | PNO DT | 4 | `POBLACION_NO_OBJETO` | `PNO_DT` | `4TA` | VACUNA | `PENDIENTE_VALIDACION` | 4ta dosis PNO DT. Pendiente validar relación con ANTI TETANICA. |
| **CI** | POBLACION NO OBJETA | PNO DT | 5 | `POBLACION_NO_OBJETO` | `PNO_DT` | `5TA` | VACUNA | `PENDIENTE_VALIDACION` | 5ta dosis PNO DT. Pendiente validar relación con ANTI TETANICA. |
| **CJ** | COVID | COVID19 | unica | `COVID` | `COVID19` | `UNICA` | VACUNA | `PENDIENTE_VALIDACION` | Vacunación COVID-19. Casilla genérica en Excel; pendiente definir manejo de dosis en futuro registro. |
| **CK** | OTROS | INFL | unica | `OTROS` | `INFLUENZA` | `DOSIS_ANUAL` | VACUNA | `CLARO` | Influenza (INFL) bajo grupo OTROS. Normalización INFLUENZA aprobada. |
| **CL** | VACUNACION EXTRAORDINARIAS | | | `VACUNACION_EXTRAORDINARIA` | | | OTRO | `PENDIENTE_VALIDACION` | Columna sin subencabezado de intervención ni dosis. Pendiente definir comportamiento de negocio. |

---

## 4. Resumen de Decisiones Funcionales que Permanecen Abiertas

1. **Poliomielitis (`IPV` / `OPV`) — 16 casillas:**
   * Definir si `IPV` y `OPV` se modelan como un único biológico `POLIO` con presentaciones/vías de administración en la dosis, o como dos intervenciones clínicas independientes.
2. **Diferencia entre `CC` y `CD` de Vitamina A 200 — 2 casillas:**
   * Ambas columnas registran `POBLACION NO OBJETA / vit A / 200`. Se mantienen separadas y sin subdivisiones artificiales (`D1/D2` o `S1/S2`) hasta recibir la aclaración funcional institucional sobre su diferencia de registro.
3. **Relación entre Antitetánica y PNO DT — 5 casillas (`CE:CI`):**
   * Se mantienen como conceptos separados (`ANTI_TETANICA` para 7 a 49 años y `PNO_DT` para población no objeto) sin fusionarlos.
4. **Comportamiento del Registro COVID (`CJ`) — 1 casilla:**
   * La columna original solo contiene una casilla genérica. Pendiente definir si en el registro diario transaccional se mantendrá como dosis única o requerirá subtipos (1ra, 2da, anual).
5. **Comportamiento de Vacunación Extraordinaria (`CL`) — 1 casilla:**
   * Permanece sin intervención ni dosis artificiales, a la espera de definir su lógica de negocio (campo de texto libre, observación o selección de campaña).
