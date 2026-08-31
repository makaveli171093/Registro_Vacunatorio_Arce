"""
Script auxiliar para generar apps/vacunacion/data/catalogo_mapeo.json y docs/MAPEO_CATALOGO_EXCEL.md
con el inventario y análisis exhaustivo de las 79 columnas programáticas (L:CL).
"""
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent

MAPPING_DATA = [
    # MENORES DE 1 AÑO (L:Y, 14 cols)
    {
        "columna_excel": "L",
        "grupo_original": "MENORES DE 1 AÑO",
        "intervencion_original": "BCG",
        "dosis_original": "UNICA",
        "grupo_codigo_propuesto": "MENOR_1",
        "intervencion_codigo_propuesto": "BCG",
        "dosis_codigo_propuesto": "UNICA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "Dosis única de recién nacido contra formas graves de tuberculosis."
    },
    {
        "columna_excel": "M",
        "grupo_original": "MENORES DE 1 AÑO",
        "intervencion_original": "PENTA VALENTE",
        "dosis_original": "1",
        "grupo_codigo_propuesto": "MENOR_1",
        "intervencion_codigo_propuesto": "PENTA",
        "dosis_codigo_propuesto": "1RA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "1ra dosis de Pentavalente (2 meses de edad)."
    },
    {
        "columna_excel": "N",
        "grupo_original": "MENORES DE 1 AÑO",
        "intervencion_original": "PENTA VALENTE",
        "dosis_original": "2",
        "grupo_codigo_propuesto": "MENOR_1",
        "intervencion_codigo_propuesto": "PENTA",
        "dosis_codigo_propuesto": "2DA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "2da dosis de Pentavalente (4 meses de edad)."
    },
    {
        "columna_excel": "O",
        "grupo_original": "MENORES DE 1 AÑO",
        "intervencion_original": "PENTA VALENTE",
        "dosis_original": "3",
        "grupo_codigo_propuesto": "MENOR_1",
        "intervencion_codigo_propuesto": "PENTA",
        "dosis_codigo_propuesto": "3RA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "3ra dosis de Pentavalente (6 meses de edad)."
    },
    {
        "columna_excel": "P",
        "grupo_original": "MENORES DE 1 AÑO",
        "intervencion_original": "ANTI POLIO",
        "dosis_original": "1ra IPV",
        "grupo_codigo_propuesto": "MENOR_1",
        "intervencion_codigo_propuesto": "POLIO",
        "dosis_codigo_propuesto": "1RA_IPV",
        "tipo": "VACUNA",
        "estado": "PENDIENTE_VALIDACION",
        "observaciones": "Dosis 1 IPV inyectable. Requiere validar si Polio se modela como intervención unificada con variantes IPV/OPV o como biológicos separados."
    },
    {
        "columna_excel": "Q",
        "grupo_original": "MENORES DE 1 AÑO",
        "intervencion_original": "ANTI POLIO",
        "dosis_original": "2",
        "grupo_codigo_propuesto": "MENOR_1",
        "intervencion_codigo_propuesto": "POLIO",
        "dosis_codigo_propuesto": "2DA",
        "tipo": "VACUNA",
        "estado": "PENDIENTE_VALIDACION",
        "observaciones": "2da dosis de Polio (históricamente OPV o bOPV/fIPV según normativa vigente PAI)."
    },
    {
        "columna_excel": "R",
        "grupo_original": "MENORES DE 1 AÑO",
        "intervencion_original": "ANTI POLIO",
        "dosis_original": "3ra IPV",
        "grupo_codigo_propuesto": "MENOR_1",
        "intervencion_codigo_propuesto": "POLIO",
        "dosis_codigo_propuesto": "3RA_IPV",
        "tipo": "VACUNA",
        "estado": "PENDIENTE_VALIDACION",
        "observaciones": "3ra dosis registrada con etiqueta IPV. Requiere confirmación clínica de esquema nacional."
    },
    {
        "columna_excel": "S",
        "grupo_original": "MENORES DE 1 AÑO",
        "intervencion_original": "antirotavirus",
        "dosis_original": "1",
        "grupo_codigo_propuesto": "MENOR_1",
        "intervencion_codigo_propuesto": "ROTAVIRUS",
        "dosis_codigo_propuesto": "1RA",
        "tipo": "VACUNA",
        "estado": "NORMALIZACION_PROPUESTA",
        "observaciones": "Normalización de antirotavirus a ROTAVIRUS (1ra dosis, 2 meses)."
    },
    {
        "columna_excel": "T",
        "grupo_original": "MENORES DE 1 AÑO",
        "intervencion_original": "antirotavirus",
        "dosis_original": "2",
        "grupo_codigo_propuesto": "MENOR_1",
        "intervencion_codigo_propuesto": "ROTAVIRUS",
        "dosis_codigo_propuesto": "2DA",
        "tipo": "VACUNA",
        "estado": "NORMALIZACION_PROPUESTA",
        "observaciones": "Normalización de antirotavirus a ROTAVIRUS (2da dosis, 4 meses)."
    },
    {
        "columna_excel": "U",
        "grupo_original": "MENORES DE 1 AÑO",
        "intervencion_original": "NEUMO COCICA",
        "dosis_original": "1",
        "grupo_codigo_propuesto": "MENOR_1",
        "intervencion_codigo_propuesto": "NEUMOCOCICA",
        "dosis_codigo_propuesto": "1RA",
        "tipo": "VACUNA",
        "estado": "NORMALIZACION_PROPUESTA",
        "observaciones": "Normalización de NEUMO COCICA (con espacio) a NEUMOCOCICA (1ra dosis, 2 meses)."
    },
    {
        "columna_excel": "V",
        "grupo_original": "MENORES DE 1 AÑO",
        "intervencion_original": "NEUMO COCICA",
        "dosis_original": "2",
        "grupo_codigo_propuesto": "MENOR_1",
        "intervencion_codigo_propuesto": "NEUMOCOCICA",
        "dosis_codigo_propuesto": "2DA",
        "tipo": "VACUNA",
        "estado": "NORMALIZACION_PROPUESTA",
        "observaciones": "Normalización de NEUMO COCICA a NEUMOCOCICA (2da dosis, 4 meses)."
    },
    {
        "columna_excel": "W",
        "grupo_original": "MENORES DE 1 AÑO",
        "intervencion_original": "NEUMO COCICA",
        "dosis_original": "3",
        "grupo_codigo_propuesto": "MENOR_1",
        "intervencion_codigo_propuesto": "NEUMOCOCICA",
        "dosis_codigo_propuesto": "3RA",
        "tipo": "VACUNA",
        "estado": "NORMALIZACION_PROPUESTA",
        "observaciones": "Normalización de NEUMO COCICA a NEUMOCOCICA (3ra dosis / refuerzo, 6 meses)."
    },
    {
        "columna_excel": "X",
        "grupo_original": "MENORES DE 1 AÑO",
        "intervencion_original": "INFLUENZA",
        "dosis_original": "1",
        "grupo_codigo_propuesto": "MENOR_1",
        "intervencion_codigo_propuesto": "INFLUENZA",
        "dosis_codigo_propuesto": "1RA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "1ra dosis de Influenza pediátrica (6 a 11 meses)."
    },
    {
        "columna_excel": "Y",
        "grupo_original": "MENORES DE 1 AÑO",
        "intervencion_original": "INFLUENZA",
        "dosis_original": "2",
        "grupo_codigo_propuesto": "MENOR_1",
        "intervencion_codigo_propuesto": "INFLUENZA",
        "dosis_codigo_propuesto": "2DA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "2da dosis de Influenza pediátrica (al mes de la 1ra dosis)."
    },

    # DE 1 AÑO (12 a 23 m) (Z:AK, 12 cols)
    {
        "columna_excel": "Z",
        "grupo_original": "DE 1 AÑO (12 a 23 m)",
        "intervencion_original": "SRP",
        "dosis_original": "1",
        "grupo_codigo_propuesto": "1_ANIO",
        "intervencion_codigo_propuesto": "SRP",
        "dosis_codigo_propuesto": "1RA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "1ra dosis de SRP a los 12 meses."
    },
    {
        "columna_excel": "AA",
        "grupo_original": "DE 1 AÑO (12 a 23 m)",
        "intervencion_original": "FA",
        "dosis_original": "UNICA",
        "grupo_codigo_propuesto": "1_ANIO",
        "intervencion_codigo_propuesto": "FA",
        "dosis_codigo_propuesto": "UNICA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "Dosis única de Fiebre Amarilla (12 a 23 meses)."
    },
    {
        "columna_excel": "AB",
        "grupo_original": "DE 1 AÑO (12 a 23 m)",
        "intervencion_original": "PENTAVA LENTE",
        "dosis_original": "4",
        "grupo_codigo_propuesto": "1_ANIO",
        "intervencion_codigo_propuesto": "PENTA",
        "dosis_codigo_propuesto": "4TA",
        "tipo": "VACUNA",
        "estado": "NORMALIZACION_PROPUESTA",
        "observaciones": "Variante ortográfica PENTAVA LENTE normalizada a PENTA (4ta dosis / 1er refuerzo a los 18-23 meses)."
    },
    {
        "columna_excel": "AC",
        "grupo_original": "DE 1 AÑO (12 a 23 m)",
        "intervencion_original": "OPV ANTI POLIO",
        "dosis_original": "4",
        "grupo_codigo_propuesto": "1_ANIO",
        "intervencion_codigo_propuesto": "POLIO",
        "dosis_codigo_propuesto": "4TA",
        "tipo": "VACUNA",
        "estado": "PENDIENTE_VALIDACION",
        "observaciones": "4ta dosis de Polio (1er refuerzo, 18-23 meses). Denominación OPV ANTI POLIO."
    },
    {
        "columna_excel": "AD",
        "grupo_original": "DE 1 AÑO (12 a 23 m)",
        "intervencion_original": "INFL",
        "dosis_original": "UNICA",
        "grupo_codigo_propuesto": "1_ANIO",
        "intervencion_codigo_propuesto": "INFLUENZA",
        "dosis_codigo_propuesto": "DOSIS_ANUAL",
        "tipo": "VACUNA",
        "estado": "NORMALIZACION_PROPUESTA",
        "observaciones": "Abreviatura INFL normalizada a INFLUENZA (dosis anual)."
    },
    {
        "columna_excel": "AE",
        "grupo_original": "DE 1 AÑO (12 a 23 m)",
        "intervencion_original": "HEP B",
        "dosis_original": "1",
        "grupo_codigo_propuesto": "1_ANIO",
        "intervencion_codigo_propuesto": "HEP_B",
        "dosis_codigo_propuesto": "1RA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "1ra dosis de Hepatitis B pediátrica/esquema especial."
    },
    {
        "columna_excel": "AF",
        "grupo_original": "DE 1 AÑO (12 a 23 m)",
        "intervencion_original": "HEP B",
        "dosis_original": "2",
        "grupo_codigo_propuesto": "1_ANIO",
        "intervencion_codigo_propuesto": "HEP_B",
        "dosis_codigo_propuesto": "2DA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "2da dosis de Hepatitis B."
    },
    {
        "columna_excel": "AG",
        "grupo_original": "DE 1 AÑO (12 a 23 m)",
        "intervencion_original": "HEP B",
        "dosis_original": "3",
        "grupo_codigo_propuesto": "1_ANIO",
        "intervencion_codigo_propuesto": "HEP_B",
        "dosis_codigo_propuesto": "3RA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "3ra dosis de Hepatitis B."
    },
    {
        "columna_excel": "AH",
        "grupo_original": "DE 1 AÑO (12 a 23 m)",
        "intervencion_original": "vit A",
        "dosis_original": "100",
        "grupo_codigo_propuesto": "1_ANIO",
        "intervencion_codigo_propuesto": "VIT_A",
        "dosis_codigo_propuesto": "100000_UI",
        "tipo": "SUPLEMENTO",
        "estado": "CLARO",
        "observaciones": "Suplementación con Vitamina A (100.000 UI)."
    },
    {
        "columna_excel": "AI",
        "grupo_original": "DE 1 AÑO (12 a 23 m)",
        "intervencion_original": "vit A",
        "dosis_original": "200",
        "grupo_codigo_propuesto": "1_ANIO",
        "intervencion_codigo_propuesto": "VIT_A",
        "dosis_codigo_propuesto": "200000_UI",
        "tipo": "SUPLEMENTO",
        "estado": "CLARO",
        "observaciones": "Suplementación con Vitamina A (200.000 UI)."
    },
    {
        "columna_excel": "AJ",
        "grupo_original": "DE 1 AÑO (12 a 23 m)",
        "intervencion_original": "pv",
        "dosis_original": "5",
        "grupo_codigo_propuesto": "1_ANIO",
        "intervencion_codigo_propuesto": "PENTA",
        "dosis_codigo_propuesto": "5TA",
        "tipo": "VACUNA",
        "estado": "PENDIENTE_VALIDACION",
        "observaciones": "Abreviatura pv con dosis 5 en grupo de 1 año. Requiere confirmación clínica de uso."
    },
    {
        "columna_excel": "AK",
        "grupo_original": "DE 1 AÑO (12 a 23 m)",
        "intervencion_original": "OPV",
        "dosis_original": "5",
        "grupo_codigo_propuesto": "1_ANIO",
        "intervencion_codigo_propuesto": "POLIO",
        "dosis_codigo_propuesto": "5TA",
        "tipo": "VACUNA",
        "estado": "PENDIENTE_VALIDACION",
        "observaciones": "Dosis 5 de OPV en grupo de 1 año. Requiere validación clínica."
    },

    # 2 AÑOS (24 A 35 m) (AL:AW, 12 cols)
    {
        "columna_excel": "AL",
        "grupo_original": "2 AÑOS (24 A 35 m)",
        "intervencion_original": "2daSRP",
        "dosis_original": "2",
        "grupo_codigo_propuesto": "2_ANIOS",
        "intervencion_codigo_propuesto": "SRP",
        "dosis_codigo_propuesto": "2DA",
        "tipo": "VACUNA",
        "estado": "NORMALIZACION_PROPUESTA",
        "observaciones": "Normalización de encabezado 2daSRP a SRP con dosis 2DA."
    },
    {
        "columna_excel": "AM",
        "grupo_original": "2 AÑOS (24 A 35 m)",
        "intervencion_original": "FA",
        "dosis_original": "UNICA",
        "grupo_codigo_propuesto": "2_ANIOS",
        "intervencion_codigo_propuesto": "FA",
        "dosis_codigo_propuesto": "UNICA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "Fiebre Amarilla (dosis para rezagados a los 2 años)."
    },
    {
        "columna_excel": "AN",
        "grupo_original": "2 AÑOS (24 A 35 m)",
        "intervencion_original": "pv",
        "dosis_original": "4",
        "grupo_codigo_propuesto": "2_ANIOS",
        "intervencion_codigo_propuesto": "PENTA",
        "dosis_codigo_propuesto": "4TA",
        "tipo": "VACUNA",
        "estado": "NORMALIZACION_PROPUESTA",
        "observaciones": "Abreviatura pv normalizada a PENTA (4ta dosis / 1er refuerzo para rezagados)."
    },
    {
        "columna_excel": "AO",
        "grupo_original": "2 AÑOS (24 A 35 m)",
        "intervencion_original": "OPV",
        "dosis_original": "4",
        "grupo_codigo_propuesto": "2_ANIOS",
        "intervencion_codigo_propuesto": "POLIO",
        "dosis_codigo_propuesto": "4TA",
        "tipo": "VACUNA",
        "estado": "PENDIENTE_VALIDACION",
        "observaciones": "4ta dosis OPV para rezagados de 2 años."
    },
    {
        "columna_excel": "AP",
        "grupo_original": "2 AÑOS (24 A 35 m)",
        "intervencion_original": "INFL",
        "dosis_original": "UNICA",
        "grupo_codigo_propuesto": "2_ANIOS",
        "intervencion_codigo_propuesto": "INFLUENZA",
        "dosis_codigo_propuesto": "DOSIS_ANUAL",
        "tipo": "VACUNA",
        "estado": "NORMALIZACION_PROPUESTA",
        "observaciones": "Influenza pediátrica (dosis anual)."
    },
    {
        "columna_excel": "AQ",
        "grupo_original": "2 AÑOS (24 A 35 m)",
        "intervencion_original": "HEP B",
        "dosis_original": "1",
        "grupo_codigo_propuesto": "2_ANIOS",
        "intervencion_codigo_propuesto": "HEP_B",
        "dosis_codigo_propuesto": "1RA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "1ra dosis Hepatitis B."
    },
    {
        "columna_excel": "AR",
        "grupo_original": "2 AÑOS (24 A 35 m)",
        "intervencion_original": "HEP B",
        "dosis_original": "2",
        "grupo_codigo_propuesto": "2_ANIOS",
        "intervencion_codigo_propuesto": "HEP_B",
        "dosis_codigo_propuesto": "2DA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "2da dosis Hepatitis B."
    },
    {
        "columna_excel": "AS",
        "grupo_original": "2 AÑOS (24 A 35 m)",
        "intervencion_original": "HEP B",
        "dosis_original": "3",
        "grupo_codigo_propuesto": "2_ANIOS",
        "intervencion_codigo_propuesto": "HEP_B",
        "dosis_codigo_propuesto": "3RA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "3ra dosis Hepatitis B."
    },
    {
        "columna_excel": "AT",
        "grupo_original": "2 AÑOS (24 A 35 m)",
        "intervencion_original": "vit A",
        "dosis_original": "200",
        "grupo_codigo_propuesto": "2_ANIOS",
        "intervencion_codigo_propuesto": "VIT_A",
        "dosis_codigo_propuesto": "200000_UI_S1",
        "tipo": "SUPLEMENTO",
        "estado": "PENDIENTE_VALIDACION",
        "observaciones": "Primera casilla de Vitamina A 200 en 2 años (1er Semestre). Colisiona con AT/AU si ambas usan código idéntico 200000_UI."
    },
    {
        "columna_excel": "AU",
        "grupo_original": "2 AÑOS (24 A 35 m)",
        "intervencion_original": "vit A",
        "dosis_original": "200",
        "grupo_codigo_propuesto": "2_ANIOS",
        "intervencion_codigo_propuesto": "VIT_A",
        "dosis_codigo_propuesto": "200000_UI_S2",
        "tipo": "SUPLEMENTO",
        "estado": "PENDIENTE_VALIDACION",
        "observaciones": "Segunda casilla de Vitamina A 200 en 2 años (2do Semestre). Produce colisión en constraint (grupo, dosis) en modelo actual."
    },
    {
        "columna_excel": "AV",
        "grupo_original": "2 AÑOS (24 A 35 m)",
        "intervencion_original": "pv",
        "dosis_original": "5",
        "grupo_codigo_propuesto": "2_ANIOS",
        "intervencion_codigo_propuesto": "PENTA",
        "dosis_codigo_propuesto": "5TA",
        "tipo": "VACUNA",
        "estado": "PENDIENTE_VALIDACION",
        "observaciones": "Dosis 5 pv en 2 años. Requiere confirmación clínica."
    },
    {
        "columna_excel": "AW",
        "grupo_original": "2 AÑOS (24 A 35 m)",
        "intervencion_original": "OPV",
        "dosis_original": "5",
        "grupo_codigo_propuesto": "2_ANIOS",
        "intervencion_codigo_propuesto": "POLIO",
        "dosis_codigo_propuesto": "5TA",
        "tipo": "VACUNA",
        "estado": "PENDIENTE_VALIDACION",
        "observaciones": "Dosis 5 OPV en 2 años. Requiere confirmación clínica."
    },

    # 3 AÑOS (36 A 47 m) (AX:BI, 12 cols)
    {
        "columna_excel": "AX",
        "grupo_original": "3 AÑOS (36 A 47 m)",
        "intervencion_original": "2daSRP",
        "dosis_original": "2",
        "grupo_codigo_propuesto": "3_ANIOS",
        "intervencion_codigo_propuesto": "SRP",
        "dosis_codigo_propuesto": "2DA",
        "tipo": "VACUNA",
        "estado": "NORMALIZACION_PROPUESTA",
        "observaciones": "SRP 2da dosis en rezagados de 3 años."
    },
    {
        "columna_excel": "AY",
        "grupo_original": "3 AÑOS (36 A 47 m)",
        "intervencion_original": "FA",
        "dosis_original": "UNICA",
        "grupo_codigo_propuesto": "3_ANIOS",
        "intervencion_codigo_propuesto": "FA",
        "dosis_codigo_propuesto": "UNICA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "Fiebre Amarilla dosis única rezagados 3 años."
    },
    {
        "columna_excel": "AZ",
        "grupo_original": "3 AÑOS (36 A 47 m)",
        "intervencion_original": "pv",
        "dosis_original": "4",
        "grupo_codigo_propuesto": "3_ANIOS",
        "intervencion_codigo_propuesto": "PENTA",
        "dosis_codigo_propuesto": "4TA",
        "tipo": "VACUNA",
        "estado": "NORMALIZACION_PROPUESTA",
        "observaciones": "4ta dosis pv para rezagados 3 años."
    },
    {
        "columna_excel": "BA",
        "grupo_original": "3 AÑOS (36 A 47 m)",
        "intervencion_original": "OPV",
        "dosis_original": "4",
        "grupo_codigo_propuesto": "3_ANIOS",
        "intervencion_codigo_propuesto": "POLIO",
        "dosis_codigo_propuesto": "4TA",
        "tipo": "VACUNA",
        "estado": "PENDIENTE_VALIDACION",
        "observaciones": "4ta dosis OPV rezagados 3 años."
    },
    {
        "columna_excel": "BB",
        "grupo_original": "3 AÑOS (36 A 47 m)",
        "intervencion_original": "INFL",
        "dosis_original": "UNICA",
        "grupo_codigo_propuesto": "3_ANIOS",
        "intervencion_codigo_propuesto": "INFLUENZA",
        "dosis_codigo_propuesto": "DOSIS_ANUAL",
        "tipo": "VACUNA",
        "estado": "NORMALIZACION_PROPUESTA",
        "observaciones": "Influenza pediátrica dosis anual."
    },
    {
        "columna_excel": "BC",
        "grupo_original": "3 AÑOS (36 A 47 m)",
        "intervencion_original": "HEP B",
        "dosis_original": "1",
        "grupo_codigo_propuesto": "3_ANIOS",
        "intervencion_codigo_propuesto": "HEP_B",
        "dosis_codigo_propuesto": "1RA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "1ra dosis Hepatitis B rezagados 3 años."
    },
    {
        "columna_excel": "BD",
        "grupo_original": "3 AÑOS (36 A 47 m)",
        "intervencion_original": "HEP B",
        "dosis_original": "2",
        "grupo_codigo_propuesto": "3_ANIOS",
        "intervencion_codigo_propuesto": "HEP_B",
        "dosis_codigo_propuesto": "2DA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "2da dosis Hepatitis B."
    },
    {
        "columna_excel": "BE",
        "grupo_original": "3 AÑOS (36 A 47 m)",
        "intervencion_original": "HEP B",
        "dosis_original": "3",
        "grupo_codigo_propuesto": "3_ANIOS",
        "intervencion_codigo_propuesto": "HEP_B",
        "dosis_codigo_propuesto": "3RA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "3ra dosis Hepatitis B."
    },
    {
        "columna_excel": "BF",
        "grupo_original": "3 AÑOS (36 A 47 m)",
        "intervencion_original": "vit A",
        "dosis_original": "200",
        "grupo_codigo_propuesto": "3_ANIOS",
        "intervencion_codigo_propuesto": "VIT_A",
        "dosis_codigo_propuesto": "200000_UI_S1",
        "tipo": "SUPLEMENTO",
        "estado": "PENDIENTE_VALIDACION",
        "observaciones": "Primera casilla de Vitamina A 200 en 3 años (1er Semestre)."
    },
    {
        "columna_excel": "BG",
        "grupo_original": "3 AÑOS (36 A 47 m)",
        "intervencion_original": "vit A",
        "dosis_original": "200",
        "grupo_codigo_propuesto": "3_ANIOS",
        "intervencion_codigo_propuesto": "VIT_A",
        "dosis_codigo_propuesto": "200000_UI_S2",
        "tipo": "SUPLEMENTO",
        "estado": "PENDIENTE_VALIDACION",
        "observaciones": "Segunda casilla de Vitamina A 200 en 3 años (2do Semestre). Produce colisión en constraint (grupo, dosis)."
    },
    {
        "columna_excel": "BH",
        "grupo_original": "3 AÑOS (36 A 47 m)",
        "intervencion_original": "pv",
        "dosis_original": "5",
        "grupo_codigo_propuesto": "3_ANIOS",
        "intervencion_codigo_propuesto": "PENTA",
        "dosis_codigo_propuesto": "5TA",
        "tipo": "VACUNA",
        "estado": "PENDIENTE_VALIDACION",
        "observaciones": "Dosis 5 pv en 3 años. Requiere confirmación clínica."
    },
    {
        "columna_excel": "BI",
        "grupo_original": "3 AÑOS (36 A 47 m)",
        "intervencion_original": "OPV",
        "dosis_original": "5",
        "grupo_codigo_propuesto": "3_ANIOS",
        "intervencion_codigo_propuesto": "POLIO",
        "dosis_codigo_propuesto": "5TA",
        "tipo": "VACUNA",
        "estado": "PENDIENTE_VALIDACION",
        "observaciones": "Dosis 5 OPV en 3 años. Requiere confirmación clínica."
    },

    # 4 AÑOS (BJ:BN, 5 cols)
    {
        "columna_excel": "BJ",
        "grupo_original": "4 AÑOS",
        "intervencion_original": "2daSRP",
        "dosis_original": "2",
        "grupo_codigo_propuesto": "4_ANIOS",
        "intervencion_codigo_propuesto": "SRP",
        "dosis_codigo_propuesto": "2DA",
        "tipo": "VACUNA",
        "estado": "NORMALIZACION_PROPUESTA",
        "observaciones": "SRP 2da dosis en rezagados de 4 años."
    },
    {
        "columna_excel": "BK",
        "grupo_original": "4 AÑOS",
        "intervencion_original": "FA",
        "dosis_original": "UNICA",
        "grupo_codigo_propuesto": "4_ANIOS",
        "intervencion_codigo_propuesto": "FA",
        "dosis_codigo_propuesto": "UNICA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "Fiebre Amarilla dosis única rezagados 4 años."
    },
    {
        "columna_excel": "BL",
        "grupo_original": "4 AÑOS",
        "intervencion_original": "pv",
        "dosis_original": "5",
        "grupo_codigo_propuesto": "4_ANIOS",
        "intervencion_codigo_propuesto": "PENTA",
        "dosis_codigo_propuesto": "5TA",
        "tipo": "VACUNA",
        "estado": "PENDIENTE_VALIDACION",
        "observaciones": "Dosis 5 (2do refuerzo a los 4 años, históricamente DPT o Pentavalente según stock)."
    },
    {
        "columna_excel": "BM",
        "grupo_original": "4 AÑOS",
        "intervencion_original": "OPV",
        "dosis_original": "5",
        "grupo_codigo_propuesto": "4_ANIOS",
        "intervencion_codigo_propuesto": "POLIO",
        "dosis_codigo_propuesto": "5TA",
        "tipo": "VACUNA",
        "estado": "PENDIENTE_VALIDACION",
        "observaciones": "5ta dosis OPV (2do refuerzo a los 4 años)."
    },
    {
        "columna_excel": "BN",
        "grupo_original": "4 AÑOS",
        "intervencion_original": "INFL",
        "dosis_original": "UNICA",
        "grupo_codigo_propuesto": "4_ANIOS",
        "intervencion_codigo_propuesto": "INFLUENZA",
        "dosis_codigo_propuesto": "DOSIS_ANUAL",
        "tipo": "VACUNA",
        "estado": "NORMALIZACION_PROPUESTA",
        "observaciones": "Influenza pediátrica dosis anual 4 años."
    },

    # 7 A 49 AÑOS (BO:BS, 5 cols)
    {
        "columna_excel": "BO",
        "grupo_original": "7 A 49 AÑOS",
        "intervencion_original": "FA",
        "dosis_original": "UNICA",
        "grupo_codigo_propuesto": "7_A_49_ANIOS",
        "intervencion_codigo_propuesto": "FA",
        "dosis_codigo_propuesto": "UNICA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "Fiebre Amarilla dosis única población 7 a 49 años."
    },
    {
        "columna_excel": "BP",
        "grupo_original": "7 A 49 AÑOS",
        "intervencion_original": "ANTI TETANICA",
        "dosis_original": "1",
        "grupo_codigo_propuesto": "7_A_49_ANIOS",
        "intervencion_codigo_propuesto": "ANTI_TETANICA",
        "dosis_codigo_propuesto": "1RA",
        "tipo": "VACUNA",
        "estado": "NORMALIZACION_PROPUESTA",
        "observaciones": "1ra dosis Antitetánica (Toxoide Tetánico / dT adulto)."
    },
    {
        "columna_excel": "BQ",
        "grupo_original": "7 A 49 AÑOS",
        "intervencion_original": "ANTI TETANICA",
        "dosis_original": "2",
        "grupo_codigo_propuesto": "7_A_49_ANIOS",
        "intervencion_codigo_propuesto": "ANTI_TETANICA",
        "dosis_codigo_propuesto": "2DA",
        "tipo": "VACUNA",
        "estado": "NORMALIZACION_PROPUESTA",
        "observaciones": "2da dosis Antitetánica."
    },
    {
        "columna_excel": "BR",
        "grupo_original": "7 A 49 AÑOS",
        "intervencion_original": "ANTI TETANICA",
        "dosis_original": "3",
        "grupo_codigo_propuesto": "7_A_49_ANIOS",
        "intervencion_codigo_propuesto": "ANTI_TETANICA",
        "dosis_codigo_propuesto": "3RA",
        "tipo": "VACUNA",
        "estado": "NORMALIZACION_PROPUESTA",
        "observaciones": "3ra dosis Antitetánica."
    },
    {
        "columna_excel": "BS",
        "grupo_original": "7 A 49 AÑOS",
        "intervencion_original": "ANTI TETANICA",
        "dosis_original": "4",
        "grupo_codigo_propuesto": "7_A_49_ANIOS",
        "intervencion_codigo_propuesto": "ANTI_TETANICA",
        "dosis_codigo_propuesto": "4TA",
        "tipo": "VACUNA",
        "estado": "NORMALIZACION_PROPUESTA",
        "observaciones": "4ta dosis / refuerzo Antitetánica."
    },

    # 5 A 49 AÑOS (BT, 1 col)
    {
        "columna_excel": "BT",
        "grupo_original": "5 A 49 AÑOS",
        "intervencion_original": "INFLUENZA",
        "dosis_original": "UNICA",
        "grupo_codigo_propuesto": "5_A_49_ANIOS",
        "intervencion_codigo_propuesto": "INFLUENZA",
        "dosis_codigo_propuesto": "DOSIS_ANUAL",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "Influenza estacional para grupos de riesgo entre 5 y 49 años."
    },

    # 10 AÑOS (BU, 1 col)
    {
        "columna_excel": "BU",
        "grupo_original": "10 AÑOS",
        "intervencion_original": "VPH",
        "dosis_original": "UNICA",
        "grupo_codigo_propuesto": "10_ANIOS",
        "intervencion_codigo_propuesto": "VPH",
        "dosis_codigo_propuesto": "UNICA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "Virus del Papiloma Humano para niñas/niños de 10 años (esquema nacional dosis única)."
    },

    # TRAB. SALUD. OTROS (BV:BX, 3 cols)
    {
        "columna_excel": "BV",
        "grupo_original": "TRAB. SALUD. OTROS",
        "intervencion_original": "INFLUENZA",
        "dosis_original": "UNICA",
        "grupo_codigo_propuesto": "TRAB_SALUD_OTROS",
        "intervencion_codigo_propuesto": "INFLUENZA",
        "dosis_codigo_propuesto": "DOSIS_ANUAL",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "Influenza estacional para personal de salud y trabajadores esenciales."
    },
    {
        "columna_excel": "BW",
        "grupo_original": "TRAB. SALUD. OTROS",
        "intervencion_original": "HEP B",
        "dosis_original": "1",
        "grupo_codigo_propuesto": "TRAB_SALUD_OTROS",
        "intervencion_codigo_propuesto": "HEP_B",
        "dosis_codigo_propuesto": "1RA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "1ra dosis Hepatitis B para personal de salud."
    },
    {
        "columna_excel": "BX",
        "grupo_original": "TRAB. SALUD. OTROS",
        "intervencion_original": "HEP B",
        "dosis_original": "2",
        "grupo_codigo_propuesto": "TRAB_SALUD_OTROS",
        "intervencion_codigo_propuesto": "HEP_B",
        "dosis_codigo_propuesto": "2DA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "2da dosis Hepatitis B para personal de salud."
    },

    # > 60 AÑOS (BY, 1 col)
    {
        "columna_excel": "BY",
        "grupo_original": "> 60 AÑOS",
        "intervencion_original": "INFLUENZA",
        "dosis_original": "UNICA",
        "grupo_codigo_propuesto": "MAYOR_60",
        "intervencion_codigo_propuesto": "INFLUENZA",
        "dosis_codigo_propuesto": "DOSIS_ANUAL",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "Influenza estacional para adultos mayores de 60 años."
    },

    # POBLACION NO OBJETA (BZ:CI, 10 cols)
    {
        "columna_excel": "BZ",
        "grupo_original": "POBLACION NO OBJETA",
        "intervencion_original": "BCG",
        "dosis_original": "UNICA",
        "grupo_codigo_propuesto": "POBLACION_NO_OBJETO",
        "intervencion_codigo_propuesto": "BCG",
        "dosis_codigo_propuesto": "UNICA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "BCG administrada fuera de edad objetivo o población especial."
    },
    {
        "columna_excel": "CA",
        "grupo_original": "POBLACION NO OBJETA",
        "intervencion_original": "PENTA VALENTE",
        "dosis_original": "DOSIS",
        "grupo_codigo_propuesto": "POBLACION_NO_OBJETO",
        "intervencion_codigo_propuesto": "PENTA",
        "dosis_codigo_propuesto": "APLICACION_PNO",
        "tipo": "VACUNA",
        "estado": "NORMALIZACION_PROPUESTA",
        "observaciones": "Pentavalente en población no objeto (casilla genérica de aplicación)."
    },
    {
        "columna_excel": "CB",
        "grupo_original": "POBLACION NO OBJETA",
        "intervencion_original": "OPV ANTIPOLIO",
        "dosis_original": "DOSIS",
        "grupo_codigo_propuesto": "POBLACION_NO_OBJETO",
        "intervencion_codigo_propuesto": "POLIO",
        "dosis_codigo_propuesto": "APLICACION_PNO",
        "tipo": "VACUNA",
        "estado": "PENDIENTE_VALIDACION",
        "observaciones": "OPV en población no objeto."
    },
    {
        "columna_excel": "CC",
        "grupo_original": "POBLACION NO OBJETA",
        "intervencion_original": "NEUMO COCICA",
        "dosis_original": "DOSIS",
        "grupo_codigo_propuesto": "POBLACION_NO_OBJETO",
        "intervencion_codigo_propuesto": "NEUMOCOCICA",
        "dosis_codigo_propuesto": "APLICACION_PNO",
        "tipo": "VACUNA",
        "estado": "NORMALIZACION_PROPUESTA",
        "observaciones": "Neumocócica en población no objeto."
    },
    {
        "columna_excel": "CD",
        "grupo_original": "POBLACION NO OBJETA",
        "intervencion_original": "ROTAVIRUS",
        "dosis_original": "DOSIS",
        "grupo_codigo_propuesto": "POBLACION_NO_OBJETO",
        "intervencion_codigo_propuesto": "ROTAVIRUS",
        "dosis_codigo_propuesto": "APLICACION_PNO",
        "tipo": "VACUNA",
        "estado": "NORMALIZACION_PROPUESTA",
        "observaciones": "Rotavirus en población no objeto."
    },
    {
        "columna_excel": "CE",
        "grupo_original": "POBLACION NO OBJETA",
        "intervencion_original": "SRP",
        "dosis_original": "DOSIS",
        "grupo_codigo_propuesto": "POBLACION_NO_OBJETO",
        "intervencion_codigo_propuesto": "SRP",
        "dosis_codigo_propuesto": "APLICACION_PNO",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "SRP en población no objeto."
    },
    {
        "columna_excel": "CF",
        "grupo_original": "POBLACION NO OBJETA",
        "intervencion_original": "FA",
        "dosis_original": "UNICA",
        "grupo_codigo_propuesto": "POBLACION_NO_OBJETO",
        "intervencion_codigo_propuesto": "FA",
        "dosis_codigo_propuesto": "UNICA",
        "tipo": "VACUNA",
        "estado": "CLARO",
        "observaciones": "Fiebre Amarilla en población no objeto."
    },
    {
        "columna_excel": "CG",
        "grupo_original": "POBLACION NO OBJETA",
        "intervencion_original": "PNO DT",
        "dosis_original": "DOSIS",
        "grupo_codigo_propuesto": "POBLACION_NO_OBJETO",
        "intervencion_codigo_propuesto": "DT",
        "dosis_codigo_propuesto": "APLICACION_PNO",
        "tipo": "VACUNA",
        "estado": "PENDIENTE_VALIDACION",
        "observaciones": "DT (Difteria-Tétanos) en población no objeto. Requiere definir si se unifica con ANTI TETANICA o se modela como dT pediátrico/adulto."
    },
    {
        "columna_excel": "CH",
        "grupo_original": "POBLACION NO OBJETA",
        "intervencion_original": "vit A",
        "dosis_original": "100",
        "grupo_codigo_propuesto": "POBLACION_NO_OBJETO",
        "intervencion_codigo_propuesto": "VIT_A",
        "dosis_codigo_propuesto": "100000_UI",
        "tipo": "SUPLEMENTO",
        "estado": "CLARO",
        "observaciones": "Vitamina A 100.000 UI en población no objeto."
    },
    {
        "columna_excel": "CI",
        "grupo_original": "POBLACION NO OBJETA",
        "intervencion_original": "vit A",
        "dosis_original": "200",
        "grupo_codigo_propuesto": "POBLACION_NO_OBJETO",
        "intervencion_codigo_propuesto": "VIT_A",
        "dosis_codigo_propuesto": "200000_UI",
        "tipo": "SUPLEMENTO",
        "estado": "CLARO",
        "observaciones": "Vitamina A 200.000 UI en población no objeto."
    },

    # COVID (CJ, 1 col)
    {
        "columna_excel": "CJ",
        "grupo_original": "COVID",
        "intervencion_original": "COVID19",
        "dosis_original": "DOSIS",
        "grupo_codigo_propuesto": "COVID",
        "intervencion_codigo_propuesto": "COVID19",
        "dosis_codigo_propuesto": "DOSIS_COVID",
        "tipo": "VACUNA",
        "estado": "PENDIENTE_VALIDACION",
        "observaciones": "Vacunación COVID-19. Requiere definir si la planilla registra dosis genérica o variantes de dosis (1ra, 2da, anual)."
    },

    # OTROS (CK, 1 col)
    {
        "columna_excel": "CK",
        "grupo_original": "OTROS",
        "intervencion_original": "OTROS",
        "dosis_original": "DOSIS",
        "grupo_codigo_propuesto": "OTROS",
        "intervencion_codigo_propuesto": "OTRO_BIOLOGICO",
        "dosis_codigo_propuesto": "DOSIS_OTRO",
        "tipo": "OTRO",
        "estado": "PENDIENTE_VALIDACION",
        "observaciones": "Casilla comodín para biológicos o intervenciones no contempladas en las columnas anteriores."
    },

    # VACUNACION EXTRAORDINARIAS (CL, 1 col)
    {
        "columna_excel": "CL",
        "grupo_original": "VACUNACION EXTRAORDINARIAS",
        "intervencion_original": "VACUNACION EXTRAORDINARIAS",
        "dosis_original": "N/A",
        "grupo_codigo_propuesto": "VACUNACION_EXTRAORDINARIA",
        "intervencion_codigo_propuesto": "VACUNACION_EXTRAORDINARIA",
        "dosis_codigo_propuesto": "REGISTRO_CAMPANIA",
        "tipo": "OTRO",
        "estado": "PENDIENTE_VALIDACION",
        "observaciones": "Columna especial para campañas extraordinarias o texto libre. No corresponde a un esquema fijo de biológico/dosis."
    }
]

def main():
    json_path = Path(__file__).resolve().parent / "catalogo_mapeo.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(MAPPING_DATA, f, ensure_ascii=False, indent=2)
    print(f"catalogo_mapeo.json generado con {len(MAPPING_DATA)} registros en {json_path}")


if __name__ == "__main__":
    main()
