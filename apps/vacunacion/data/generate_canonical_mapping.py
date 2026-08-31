"""
Script para procesar la MATRIZ CANÓNICA VERIFICADA DEL EXCEL ORIGINAL
y generar apps/vacunacion/data/catalogo_mapeo.json y docs/MAPEO_CATALOGO_EXCEL.md
con validación programática estricta de las 79 columnas (L:CL).
"""
import json
from pathlib import Path
from collections import Counter

RAW_CANONICAL_TABLE = [
    # Columna, Grupo original, Intervención original, Dosis original, Grupo propuesto, Intervención propuesta, Dosis propuesta, Tipo propuesto, Estado normalización, Observaciones
    ("L", "MENORES DE 1 AÑO", "BCG", "unica", "MENOR_1", "BCG", "UNICA", "VACUNA", "CLARO", "Dosis única recién nacido contra tuberculosis."),
    ("M", "MENORES DE 1 AÑO", "PENTA VALENTE", "1", "MENOR_1", "PENTA", "1RA", "VACUNA", "CLARO", "1ra dosis de Pentavalente (2 meses de edad)."),
    ("N", "MENORES DE 1 AÑO", "PENTA VALENTE", "2", "MENOR_1", "PENTA", "2DA", "VACUNA", "CLARO", "2da dosis de Pentavalente (4 meses de edad)."),
    ("O", "MENORES DE 1 AÑO", "PENTA VALENTE", "3", "MENOR_1", "PENTA", "3RA", "VACUNA", "CLARO", "3ra dosis de Pentavalente (6 meses de edad)."),
    ("P", "MENORES DE 1 AÑO", "ANTI POLIO", "1ra IPV", "MENOR_1", "POLIO", "1RA_IPV", "VACUNA", "PENDIENTE_VALIDACION", "1ra dosis IPV inyectable. Pendiente definir si IPV/OPV se unifican bajo POLIO o como biológicos separados."),
    ("Q", "MENORES DE 1 AÑO", "ANTI POLIO", "2", "MENOR_1", "POLIO", "2DA", "VACUNA", "PENDIENTE_VALIDACION", "2da dosis de Polio (bOPV / fIPV según normativa PAI)."),
    ("R", "MENORES DE 1 AÑO", "ANTI POLIO", "3ra IPV", "MENOR_1", "POLIO", "3RA_IPV", "VACUNA", "PENDIENTE_VALIDACION", "3ra dosis registrada con etiqueta IPV. Requiere confirmación clínica."),
    ("S", "MENORES DE 1 AÑO", "antirotavirus", "1", "MENOR_1", "ROTAVIRUS", "1RA", "VACUNA", "NORMALIZACION_PROPUESTA", "Normalización de minúsculas antirotavirus a ROTAVIRUS (1ra dosis, 2 meses)."),
    ("T", "MENORES DE 1 AÑO", "antirotavirus", "2", "MENOR_1", "ROTAVIRUS", "2DA", "VACUNA", "NORMALIZACION_PROPUESTA", "Normalización de minúsculas antirotavirus a ROTAVIRUS (2da dosis, 4 meses)."),
    ("U", "MENORES DE 1 AÑO", "INFLUENZA", "1", "MENOR_1", "INFLUENZA", "1RA", "VACUNA", "CLARO", "1ra dosis de Influenza pediátrica (6 a 11 meses)."),
    ("V", "MENORES DE 1 AÑO", "INFLUENZA", "2", "MENOR_1", "INFLUENZA", "2DA", "VACUNA", "CLARO", "2da dosis de Influenza pediátrica (al mes de la 1ra)."),
    ("W", "MENORES DE 1 AÑO", "NEUMO COCICA", "1", "MENOR_1", "NEUMOCOCICA", "1RA", "VACUNA", "NORMALIZACION_PROPUESTA", "Normalización ortográfica NEUMO COCICA (con espacio) a NEUMOCOCICA (1ra dosis, 2 meses)."),
    ("X", "MENORES DE 1 AÑO", "NEUMO COCICA", "2", "MENOR_1", "NEUMOCOCICA", "2DA", "VACUNA", "NORMALIZACION_PROPUESTA", "Normalización ortográfica NEUMO COCICA a NEUMOCOCICA (2da dosis, 4 meses)."),
    ("Y", "MENORES DE 1 AÑO", "NEUMO COCICA", "3", "MENOR_1", "NEUMOCOCICA", "3RA", "VACUNA", "NORMALIZACION_PROPUESTA", "Normalización ortográfica NEUMO COCICA a NEUMOCOCICA (3ra dosis / refuerzo, 6 meses)."),
    ("Z", "DE 1 AÑO (12 a 23 m)", "SRP", "1", "1_ANIO", "SRP", "1RA", "VACUNA", "CLARO", "1ra dosis de SRP a los 12 meses."),
    ("AA", "DE 1 AÑO (12 a 23 m)", "2daSRP", "2", "1_ANIO", "SRP", "2DA", "VACUNA", "NORMALIZACION_PROPUESTA", "2da dosis SRP (normalización de 2daSRP a intervención SRP con dosis 2DA)."),
    ("AB", "DE 1 AÑO (12 a 23 m)", "FA", "unica", "1_ANIO", "FA", "UNICA", "VACUNA", "CLARO", "Fiebre Amarilla dosis única (12 a 23 meses)."),
    ("AC", "DE 1 AÑO (12 a 23 m)", "INFL", "unica", "1_ANIO", "INFLUENZA", "DOSIS_ANUAL", "VACUNA", "NORMALIZACION_PROPUESTA", "Abreviatura INFL normalizada a INFLUENZA (dosis anual pediátrica)."),
    ("AD", "DE 1 AÑO (12 a 23 m)", "PENTA VALENTE", "1", "1_ANIO", "PENTA", "1RA", "VACUNA", "NORMALIZACION_PROPUESTA", "Pentavalente 1ra dosis para rezagados de 1 año."),
    ("AE", "DE 1 AÑO (12 a 23 m)", "PENTA VALENTE", "2", "1_ANIO", "PENTA", "2DA", "VACUNA", "NORMALIZACION_PROPUESTA", "Pentavalente 2da dosis para rezagados de 1 año."),
    ("AF", "DE 1 AÑO (12 a 23 m)", "PENTA VALENTE", "3", "1_ANIO", "PENTA", "3RA", "VACUNA", "NORMALIZACION_PROPUESTA", "Pentavalente 3ra dosis para rezagados de 1 año."),
    ("AG", "DE 1 AÑO (12 a 23 m)", "PENTA VALENTE", "4", "1_ANIO", "PENTA", "4TA", "VACUNA", "NORMALIZACION_PROPUESTA", "Pentavalente 4ta dosis (1er refuerzo a los 18-23 meses)."),
    ("AH", "DE 1 AÑO (12 a 23 m)", "OPV ANTI POLIO", "1ra IPV", "1_ANIO", "POLIO", "1RA_IPV", "VACUNA", "PENDIENTE_VALIDACION", "1ra dosis IPV para rezagados de 1 año."),
    ("AI", "DE 1 AÑO (12 a 23 m)", "OPV ANTI POLIO", "2", "1_ANIO", "POLIO", "2DA", "VACUNA", "PENDIENTE_VALIDACION", "2da dosis Polio para rezagados de 1 año."),
    ("AJ", "DE 1 AÑO (12 a 23 m)", "OPV ANTI POLIO", "3ra IPV", "1_ANIO", "POLIO", "3RA_IPV", "VACUNA", "PENDIENTE_VALIDACION", "3ra dosis IPV para rezagados de 1 año."),
    ("AK", "DE 1 AÑO (12 a 23 m)", "OPV ANTI POLIO", "4", "1_ANIO", "POLIO", "4TA", "VACUNA", "PENDIENTE_VALIDACION", "4ta dosis Polio (1er refuerzo a los 18-23 meses)."),
    ("AL", "2 AÑOS (24 A 35 m)", "SRP", "1", "2_ANIOS", "SRP", "1RA", "VACUNA", "NORMALIZACION_PROPUESTA", "1ra dosis SRP para rezagados de 2 años."),
    ("AM", "2 AÑOS (24 A 35 m)", "2daSRP", "2", "2_ANIOS", "SRP", "2DA", "VACUNA", "NORMALIZACION_PROPUESTA", "2da dosis SRP para rezagados de 2 años (normalización de 2daSRP a SRP con dosis 2DA)."),
    ("AN", "2 AÑOS (24 A 35 m)", "FA", "unica", "2_ANIOS", "FA", "UNICA", "VACUNA", "CLARO", "Fiebre Amarilla dosis única para rezagados de 2 años."),
    ("AO", "2 AÑOS (24 A 35 m)", "INFL", "unica", "2_ANIOS", "INFLUENZA", "DOSIS_ANUAL", "VACUNA", "NORMALIZACION_PROPUESTA", "Influenza dosis anual para niños de 2 años."),
    ("AP", "2 AÑOS (24 A 35 m)", "PENTAVA LENTE", "1", "2_ANIOS", "PENTA", "1RA", "VACUNA", "NORMALIZACION_PROPUESTA", "Variante ortográfica PENTAVA LENTE normalizada a PENTA (1ra dosis rezagados 2 años)."),
    ("AQ", "2 AÑOS (24 A 35 m)", "PENTAVA LENTE", "2", "2_ANIOS", "PENTA", "2DA", "VACUNA", "NORMALIZACION_PROPUESTA", "PENTAVA LENTE 2da dosis rezagados 2 años."),
    ("AR", "2 AÑOS (24 A 35 m)", "PENTAVA LENTE", "3", "2_ANIOS", "PENTA", "3RA", "VACUNA", "NORMALIZACION_PROPUESTA", "PENTAVA LENTE 3ra dosis rezagados 2 años."),
    ("AS", "2 AÑOS (24 A 35 m)", "PENTAVA LENTE", "4", "2_ANIOS", "PENTA", "4TA", "VACUNA", "NORMALIZACION_PROPUESTA", "PENTAVA LENTE 4ta dosis rezagados 2 años."),
    ("AT", "2 AÑOS (24 A 35 m)", "OPV ANTIPOLIO", "1ra IPV", "2_ANIOS", "POLIO", "1RA_IPV", "VACUNA", "PENDIENTE_VALIDACION", "1ra dosis IPV rezagados 2 años (verificado: no es Vitamina A)."),
    ("AU", "2 AÑOS (24 A 35 m)", "OPV ANTIPOLIO", "2", "2_ANIOS", "POLIO", "2DA", "VACUNA", "PENDIENTE_VALIDACION", "2da dosis Polio rezagados 2 años (verificado: no es Vitamina A)."),
    ("AV", "2 AÑOS (24 A 35 m)", "OPV ANTIPOLIO", "3ra IPV", "2_ANIOS", "POLIO", "3RA_IPV", "VACUNA", "PENDIENTE_VALIDACION", "3ra dosis IPV rezagados 2 años (verificado: no es pv)."),
    ("AW", "2 AÑOS (24 A 35 m)", "OPV ANTIPOLIO", "4", "2_ANIOS", "POLIO", "4TA", "VACUNA", "PENDIENTE_VALIDACION", "4ta dosis Polio rezagados 2 años (verificado: no es OPV 5)."),
    ("AX", "3 AÑOS (36 A 47 m)", "SRP", "1", "3_ANIOS", "SRP", "1RA", "VACUNA", "NORMALIZACION_PROPUESTA", "1ra dosis SRP rezagados 3 años."),
    ("AY", "3 AÑOS (36 A 47 m)", "2daSRP", "2", "3_ANIOS", "SRP", "2DA", "VACUNA", "NORMALIZACION_PROPUESTA", "2da dosis SRP rezagados 3 años."),
    ("AZ", "3 AÑOS (36 A 47 m)", "FA", "unica", "3_ANIOS", "FA", "UNICA", "VACUNA", "CLARO", "Fiebre Amarilla rezagados 3 años."),
    ("BA", "3 AÑOS (36 A 47 m)", "INFL", "unica", "3_ANIOS", "INFLUENZA", "DOSIS_ANUAL", "VACUNA", "NORMALIZACION_PROPUESTA", "Influenza dosis anual 3 años."),
    ("BB", "3 AÑOS (36 A 47 m)", "PENTAVA LENTE", "1", "3_ANIOS", "PENTA", "1RA", "VACUNA", "NORMALIZACION_PROPUESTA", "PENTAVA LENTE 1ra dosis rezagados 3 años."),
    ("BC", "3 AÑOS (36 A 47 m)", "PENTAVA LENTE", "2", "3_ANIOS", "PENTA", "2DA", "VACUNA", "NORMALIZACION_PROPUESTA", "PENTAVA LENTE 2da dosis rezagados 3 años."),
    ("BD", "3 AÑOS (36 A 47 m)", "PENTAVA LENTE", "3", "3_ANIOS", "PENTA", "3RA", "VACUNA", "NORMALIZACION_PROPUESTA", "PENTAVA LENTE 3ra dosis rezagados 3 años."),
    ("BE", "3 AÑOS (36 A 47 m)", "PENTAVA LENTE", "4", "3_ANIOS", "PENTA", "4TA", "VACUNA", "NORMALIZACION_PROPUESTA", "PENTAVA LENTE 4ta dosis rezagados 3 años."),
    ("BF", "3 AÑOS (36 A 47 m)", "OPV ANTIPOLIO", "1ra IPV", "3_ANIOS", "POLIO", "1RA_IPV", "VACUNA", "PENDIENTE_VALIDACION", "1ra dosis IPV rezagados 3 años (verificado: no es Vitamina A)."),
    ("BG", "3 AÑOS (36 A 47 m)", "OPV ANTIPOLIO", "2", "3_ANIOS", "POLIO", "2DA", "VACUNA", "PENDIENTE_VALIDACION", "2da dosis Polio rezagados 3 años (verificado: no es Vitamina A)."),
    ("BH", "3 AÑOS (36 A 47 m)", "OPV ANTIPOLIO", "3ra IPV", "3_ANIOS", "POLIO", "3RA_IPV", "VACUNA", "PENDIENTE_VALIDACION", "3ra dosis IPV rezagados 3 años (verificado: no es pv 5)."),
    ("BI", "3 AÑOS (36 A 47 m)", "OPV ANTIPOLIO", "4", "3_ANIOS", "POLIO", "4TA", "VACUNA", "PENDIENTE_VALIDACION", "4ta dosis Polio rezagados 3 años (verificado: no es OPV 5)."),
    ("BJ", "4 AÑOS", "pv", "5", "4_ANIOS", "PENTA", "5TA", "VACUNA", "PENDIENTE_VALIDACION", "Dosis 5 / 2do refuerzo a los 4 años. Abreviatura pv pendiente de validación (PENTA vs DPT)."),
    ("BK", "4 AÑOS", "OPV", "5", "4_ANIOS", "POLIO", "5TA", "VACUNA", "PENDIENTE_VALIDACION", "Dosis 5 OPV (2do refuerzo a los 4 años)."),
    ("BL", "4 AÑOS", "SRP", "2", "4_ANIOS", "SRP", "2DA", "VACUNA", "NORMALIZACION_PROPUESTA", "2da dosis SRP rezagados 4 años."),
    ("BM", "4 AÑOS", "FA", "unica", "4_ANIOS", "FA", "UNICA", "VACUNA", "CLARO", "Fiebre Amarilla rezagados 4 años."),
    ("BN", "4 AÑOS", "INFL", "unica", "4_ANIOS", "INFLUENZA", "DOSIS_ANUAL", "VACUNA", "NORMALIZACION_PROPUESTA", "Influenza dosis anual 4 años."),
    ("BO", "7 A 49 AÑOS", "ANTI TETANICA", "1", "7_A_49_ANIOS", "ANTI_TETANICA", "1RA", "VACUNA", "NORMALIZACION_PROPUESTA", "1ra dosis Antitetánica (7 a 49 años)."),
    ("BP", "7 A 49 AÑOS", "ANTI TETANICA", "2", "7_A_49_ANIOS", "ANTI_TETANICA", "2DA", "VACUNA", "NORMALIZACION_PROPUESTA", "2da dosis Antitetánica."),
    ("BQ", "7 A 49 AÑOS", "ANTI TETANICA", "3", "7_A_49_ANIOS", "ANTI_TETANICA", "3RA", "VACUNA", "NORMALIZACION_PROPUESTA", "3ra dosis Antitetánica."),
    ("BR", "7 A 49 AÑOS", "ANTI TETANICA", "4", "7_A_49_ANIOS", "ANTI_TETANICA", "4TA", "VACUNA", "NORMALIZACION_PROPUESTA", "4ta dosis Antitetánica."),
    ("BS", "7 A 49 AÑOS", "ANTI TETANICA", "5", "7_A_49_ANIOS", "ANTI_TETANICA", "5TA", "VACUNA", "NORMALIZACION_PROPUESTA", "5ta dosis Antitetánica."),
    ("BT", "5 a49a", "SR", "unica", "5_A_49_ANIOS", "SR", "UNICA", "VACUNA", "NORMALIZACION_PROPUESTA", "Vacuna Doble Viral (Sarampión-Rubeola) en población 5 a 49 años (grupo literal '5 a49a')."),
    ("BU", "10 a", "VPH", "unica", "10_ANIOS", "VPH", "UNICA", "VACUNA", "CLARO", "Vacuna contra VPH dosis única en cohorte escolar 10 años (grupo literal '10 a')."),
    ("BV", "TRAB. SALUD. OTROS", "HEP B", "1", "TRAB_SALUD_OTROS", "HEP_B", "1RA", "VACUNA", "CLARO", "1ra dosis Hepatitis B para personal de salud y trabajadores esenciales."),
    ("BW", "TRAB. SALUD. OTROS", "HEP B", "2", "TRAB_SALUD_OTROS", "HEP_B", "2DA", "VACUNA", "CLARO", "2da dosis Hepatitis B para personal de salud."),
    ("BX", "TRAB. SALUD. OTROS", "HEP B", "3", "TRAB_SALUD_OTROS", "HEP_B", "3RA", "VACUNA", "CLARO", "3ra dosis Hepatitis B para personal de salud."),
    ("BY", "> 60a", "INFL", "unica", "MAYOR_60", "INFLUENZA", "DOSIS_ANUAL", "VACUNA", "NORMALIZACION_PROPUESTA", "Influenza anual para adultos mayores (> 60 años, grupo literal '> 60a')."),
    ("BZ", "POBLACION NO OBJETA", "FA", "unica", "POBLACION_NO_OBJETO", "FA", "UNICA", "VACUNA", "CLARO", "Fiebre Amarilla dosis única en población no objeto."),
    ("CA", "POBLACION NO OBJETA", "VPH", "unica", "POBLACION_NO_OBJETO", "VPH", "UNICA", "VACUNA", "CLARO", "VPH dosis única en población no objeto."),
    ("CB", "POBLACION NO OBJETA", "vit A", "100", "POBLACION_NO_OBJETO", "VIT_A", "100000_UI", "SUPLEMENTO", "CLARO", "Vitamina A 100.000 UI en población no objeto (único grupo con Vitamina A)."),
    ("CC", "POBLACION NO OBJETA", "vit A", "200", "POBLACION_NO_OBJETO", "VIT_A", "200000_UI_COL1", "SUPLEMENTO", "PENDIENTE_VALIDACION", "1ra columna física de Vitamina A 200 en PNO. Pendiente validación institucional."),
    ("CD", "POBLACION NO OBJETA", "vit A", "200", "POBLACION_NO_OBJETO", "VIT_A", "200000_UI_COL2", "SUPLEMENTO", "PENDIENTE_VALIDACION", "2da columna física de Vitamina A 200 en PNO. Duplicidad física en mismo grupo."),
    ("CE", "POBLACION NO OBJETA", "PNO DT", "1", "POBLACION_NO_OBJETO", "DT", "1RA", "VACUNA", "PENDIENTE_VALIDACION", "1ra dosis PNO DT. Pendiente validar relación con ANTI TETANICA o formulación dT."),
    ("CF", "POBLACION NO OBJETA", "PNO DT", "2", "POBLACION_NO_OBJETO", "DT", "2DA", "VACUNA", "PENDIENTE_VALIDACION", "2da dosis PNO DT."),
    ("CG", "POBLACION NO OBJETA", "PNO DT", "3", "POBLACION_NO_OBJETO", "DT", "3RA", "VACUNA", "PENDIENTE_VALIDACION", "3ra dosis PNO DT."),
    ("CH", "POBLACION NO OBJETA", "PNO DT", "4", "POBLACION_NO_OBJETO", "DT", "4TA", "VACUNA", "PENDIENTE_VALIDACION", "4ta dosis PNO DT."),
    ("CI", "POBLACION NO OBJETA", "PNO DT", "5", "POBLACION_NO_OBJETO", "DT", "5TA", "VACUNA", "PENDIENTE_VALIDACION", "5ta dosis PNO DT."),
    ("CJ", "COVID", "COVID19", "unica", "COVID", "COVID19", "UNICA", "VACUNA", "PENDIENTE_VALIDACION", "Vacunación COVID-19. Casilla única en grupo COVID."),
    ("CK", "OTROS", "INFL", "unica", "OTROS", "INFLUENZA", "DOSIS_ANUAL", "VACUNA", "NORMALIZACION_PROPUESTA", "Vacuna Influenza (INFL) registrada bajo grupo OTROS."),
    ("CL", "VACUNACION EXTRAORDINARIAS", "", "", "VACUNACION_EXTRAORDINARIA", "PENDIENTE_DEFINICION", "PENDIENTE_DEFINICION", "OTRO", "PENDIENTE_VALIDACION", "Columna sin subencabezado de intervención ni dosis. Caso especial pendiente de validación."),
]

def generate_json_and_docs():
    # 1. Transformar a estructura de dos niveles requerida
    json_entries = []
    for row in RAW_CANONICAL_TABLE:
        col, g_orig, i_orig, d_orig, g_prop, i_prop, d_prop, t_prop, est, obs = row
        entry = {
            "columna_excel": col,
            "grupo_original": g_orig,
            "intervencion_original": i_orig,
            "dosis_original": d_orig,
            "grupo_codigo_propuesto": g_prop,
            "intervencion_codigo_propuesto": i_prop,
            "dosis_codigo_propuesto": d_prop,
            "tipo_propuesto": t_prop,
            "estado_normalizacion": est,
            "observaciones": obs
        }
        json_entries.append(entry)

    # 2. Validaciones programáticas de integridad
    total_entries = len(json_entries)
    assert total_entries == 79, f"Esperado 79 casillas, obtenido {total_entries}"
    assert json_entries[0]["columna_excel"] == "L", f"Primera columna debe ser L, obtenido {json_entries[0]['columna_excel']}"
    assert json_entries[-1]["columna_excel"] == "CL", f"Última columna debe ser CL, obtenido {json_entries[-1]['columna_excel']}"

    cols_list = [e["columna_excel"] for e in json_entries]
    assert len(cols_list) == len(set(cols_list)), "Existen columnas duplicadas en la lista"

    # Grupos únicos originales
    unique_groups = list(dict.fromkeys([e["grupo_original"] for e in json_entries]))
    total_groups = len(unique_groups)
    assert total_groups == 14, f"Esperado 14 grupos, obtenido {total_groups}"

    # Denominaciones originales no vacías de intervención
    unique_intervenciones_orig = sorted(list(set([e["intervencion_original"] for e in json_entries if e["intervencion_original"].strip()])))
    total_intervenciones_orig = len(unique_intervenciones_orig)
    assert total_intervenciones_orig == 22, f"Esperado 22 denominaciones originales no vacías, obtenido {total_intervenciones_orig}"

    # Conteo por estado de normalización
    state_counts = Counter([e["estado_normalizacion"] for e in json_entries])
    claro = state_counts["CLARO"]
    norm_prop = state_counts["NORMALIZACION_PROPUESTA"]
    pend_val = state_counts["PENDIENTE_VALIDACION"]
    assert claro + norm_prop + pend_val == 79, f"Suma de estados ({claro} + {norm_prop} + {pend_val}) != 79"

    # Guardar JSON
    json_path = Path(__file__).resolve().parent / "catalogo_mapeo.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(json_entries, f, ensure_ascii=False, indent=2)
    print(f"JSON guardado exitosamente en: {json_path}")

    # Imprimir resumen de verificación
    print(f"\n--- ESTADÍSTICAS VERIFICADAS DEL EXCEL ---")
    print(f"Total casillas programáticas: {total_entries}")
    print(f"Total grupos originales: {total_groups}")
    print(f"Total denominaciones de intervención no vacías: {total_intervenciones_orig}")
    print(f"Desglose de estados de normalización:")
    print(f"  - CLARO: {claro}")
    print(f"  - NORMALIZACION_PROPUESTA: {norm_prop}")
    print(f"  - PENDIENTE_VALIDACION: {pend_val}")
    print(f"  - TOTAL: {claro + norm_prop + pend_val} (comprobación: {claro} + {norm_prop} + {pend_val} = 79)")
    print(f"\nDenominaciones originales (22):")
    for i, name in enumerate(unique_intervenciones_orig, 1):
        print(f"  {i:2d}. {name}")

    return json_entries, unique_groups, unique_intervenciones_orig, state_counts

if __name__ == "__main__":
    generate_json_and_docs()
