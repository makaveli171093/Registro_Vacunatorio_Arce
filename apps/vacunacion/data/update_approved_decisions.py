"""
Script para actualizar catalogo_mapeo.json y MAPEO_CATALOGO_EXCEL.md
con las decisiones aprobadas en FASE 03B.1.
"""
import json
from pathlib import Path
from collections import Counter

UPDATED_CANONICAL_TABLE = [
    # Col, Grupo original, Intervención original, Dosis original, Grupo propuesto, Intervención propuesta, Dosis propuesta, Tipo propuesto, Estado normalización, Observaciones
    ("L", "MENORES DE 1 AÑO", "BCG", "unica", "MENOR_1", "BCG", "UNICA", "VACUNA", "CLARO", "Dosis única recién nacido contra tuberculosis."),
    ("M", "MENORES DE 1 AÑO", "PENTA VALENTE", "1", "MENOR_1", "PENTA", "1RA", "VACUNA", "CLARO", "1ra dosis de Pentavalente (2 meses de edad). Normalización PENTA aprobada."),
    ("N", "MENORES DE 1 AÑO", "PENTA VALENTE", "2", "MENOR_1", "PENTA", "2DA", "VACUNA", "CLARO", "2da dosis de Pentavalente (4 meses de edad). Normalización PENTA aprobada."),
    ("O", "MENORES DE 1 AÑO", "PENTA VALENTE", "3", "MENOR_1", "PENTA", "3RA", "VACUNA", "CLARO", "3ra dosis de Pentavalente (6 meses de edad). Normalización PENTA aprobada."),
    ("P", "MENORES DE 1 AÑO", "ANTI POLIO", "1ra IPV", "MENOR_1", "POLIO", "1RA_IPV", "VACUNA", "PENDIENTE_VALIDACION", "1ra dosis IPV inyectable. Pendiente definir si IPV/OPV se unifican bajo POLIO o biológicos separados."),
    ("Q", "MENORES DE 1 AÑO", "ANTI POLIO", "2", "MENOR_1", "POLIO", "2DA", "VACUNA", "PENDIENTE_VALIDACION", "2da dosis Polio (bOPV / fIPV según normativa PAI)."),
    ("R", "MENORES DE 1 AÑO", "ANTI POLIO", "3ra IPV", "MENOR_1", "POLIO", "3RA_IPV", "VACUNA", "PENDIENTE_VALIDACION", "3ra dosis registrada con etiqueta IPV. Requiere confirmación clínica."),
    ("S", "MENORES DE 1 AÑO", "antirotavirus", "1", "MENOR_1", "ROTAVIRUS", "1RA", "VACUNA", "CLARO", "Normalización antirotavirus -> ROTAVIRUS aprobada (1ra dosis, 2 meses)."),
    ("T", "MENORES DE 1 AÑO", "antirotavirus", "2", "MENOR_1", "ROTAVIRUS", "2DA", "VACUNA", "CLARO", "Normalización antirotavirus -> ROTAVIRUS aprobada (2da dosis, 4 meses)."),
    ("U", "MENORES DE 1 AÑO", "INFLUENZA", "1", "MENOR_1", "INFLUENZA", "1RA", "VACUNA", "CLARO", "1ra dosis Influenza pediátrica (6 a 11 meses). Normalización INFLUENZA aprobada."),
    ("V", "MENORES DE 1 AÑO", "INFLUENZA", "2", "MENOR_1", "INFLUENZA", "2DA", "VACUNA", "CLARO", "2da dosis Influenza pediátrica (al mes de la 1ra). Normalización INFLUENZA aprobada."),
    ("W", "MENORES DE 1 AÑO", "NEUMO COCICA", "1", "MENOR_1", "NEUMOCOCICA", "1RA", "VACUNA", "CLARO", "Normalización ortográfica NEUMO COCICA -> NEUMOCOCICA aprobada (1ra dosis, 2 meses)."),
    ("X", "MENORES DE 1 AÑO", "NEUMO COCICA", "2", "MENOR_1", "NEUMOCOCICA", "2DA", "VACUNA", "CLARO", "Normalización ortográfica NEUMO COCICA -> NEUMOCOCICA aprobada (2da dosis, 4 meses)."),
    ("Y", "MENORES DE 1 AÑO", "NEUMO COCICA", "3", "MENOR_1", "NEUMOCOCICA", "3RA", "VACUNA", "CLARO", "Normalización ortográfica NEUMO COCICA -> NEUMOCOCICA aprobada (3ra dosis / refuerzo, 6 meses)."),
    ("Z", "DE 1 AÑO (12 a 23 m)", "SRP", "1", "1_ANIO", "SRP", "1RA", "VACUNA", "CLARO", "1ra dosis SRP a los 12 meses. Normalización SRP aprobada."),
    ("AA", "DE 1 AÑO (12 a 23 m)", "2daSRP", "2", "1_ANIO", "SRP", "2DA", "VACUNA", "CLARO", "2da dosis SRP (normalización 2daSRP -> SRP con dosis 2DA aprobada)."),
    ("AB", "DE 1 AÑO (12 a 23 m)", "FA", "unica", "1_ANIO", "FA", "UNICA", "VACUNA", "CLARO", "Fiebre Amarilla dosis única (12 a 23 meses)."),
    ("AC", "DE 1 AÑO (12 a 23 m)", "INFL", "unica", "1_ANIO", "INFLUENZA", "DOSIS_ANUAL", "VACUNA", "CLARO", "Abreviatura INFL normalizada a INFLUENZA (dosis anual pediátrica) aprobada."),
    ("AD", "DE 1 AÑO (12 a 23 m)", "PENTA VALENTE", "1", "1_ANIO", "PENTA", "1RA", "VACUNA", "CLARO", "Pentavalente 1ra dosis para rezagados de 1 año. Normalización PENTA aprobada."),
    ("AE", "DE 1 AÑO (12 a 23 m)", "PENTA VALENTE", "2", "1_ANIO", "PENTA", "2DA", "VACUNA", "CLARO", "Pentavalente 2da dosis para rezagados de 1 año. Normalización PENTA aprobada."),
    ("AF", "DE 1 AÑO (12 a 23 m)", "PENTA VALENTE", "3", "1_ANIO", "PENTA", "3RA", "VACUNA", "CLARO", "Pentavalente 3ra dosis para rezagados de 1 año. Normalización PENTA aprobada."),
    ("AG", "DE 1 AÑO (12 a 23 m)", "PENTA VALENTE", "4", "1_ANIO", "PENTA", "4TA", "VACUNA", "CLARO", "Pentavalente 4ta dosis (1er refuerzo a los 18-23 meses). Normalización PENTA aprobada."),
    ("AH", "DE 1 AÑO (12 a 23 m)", "OPV ANTI POLIO", "1ra IPV", "1_ANIO", "POLIO", "1RA_IPV", "VACUNA", "PENDIENTE_VALIDACION", "1ra dosis IPV para rezagados de 1 año. Pendiente validación IPV/OPV."),
    ("AI", "DE 1 AÑO (12 a 23 m)", "OPV ANTI POLIO", "2", "1_ANIO", "POLIO", "2DA", "VACUNA", "PENDIENTE_VALIDACION", "2da dosis Polio para rezagados de 1 año. Pendiente validación IPV/OPV."),
    ("AJ", "DE 1 AÑO (12 a 23 m)", "OPV ANTI POLIO", "3ra IPV", "1_ANIO", "POLIO", "3RA_IPV", "VACUNA", "PENDIENTE_VALIDACION", "3ra dosis IPV para rezagados de 1 año. Pendiente validación IPV/OPV."),
    ("AK", "DE 1 AÑO (12 a 23 m)", "OPV ANTI POLIO", "4", "1_ANIO", "POLIO", "4TA", "VACUNA", "PENDIENTE_VALIDACION", "4ta dosis Polio (1er refuerzo a los 18-23 meses). Pendiente validación IPV/OPV."),
    ("AL", "2 AÑOS (24 A 35 m)", "SRP", "1", "2_ANIOS", "SRP", "1RA", "VACUNA", "CLARO", "1ra dosis SRP para rezagados de 2 años. Normalización SRP aprobada."),
    ("AM", "2 AÑOS (24 A 35 m)", "2daSRP", "2", "2_ANIOS", "SRP", "2DA", "VACUNA", "CLARO", "2da dosis SRP para rezagados de 2 años (normalización 2daSRP -> SRP con dosis 2DA aprobada)."),
    ("AN", "2 AÑOS (24 A 35 m)", "FA", "unica", "2_ANIOS", "FA", "UNICA", "VACUNA", "CLARO", "Fiebre Amarilla dosis única para rezagados de 2 años."),
    ("AO", "2 AÑOS (24 A 35 m)", "INFL", "unica", "2_ANIOS", "INFLUENZA", "DOSIS_ANUAL", "VACUNA", "CLARO", "Influenza dosis anual para niños de 2 años. Normalización INFLUENZA aprobada."),
    ("AP", "2 AÑOS (24 A 35 m)", "PENTAVA LENTE", "1", "2_ANIOS", "PENTA", "1RA", "VACUNA", "CLARO", "Variante ortográfica PENTAVA LENTE normalizada a PENTA (1ra dosis rezagados 2 años) aprobada."),
    ("AQ", "2 AÑOS (24 A 35 m)", "PENTAVA LENTE", "2", "2_ANIOS", "PENTA", "2DA", "VACUNA", "CLARO", "PENTAVA LENTE 2da dosis rezagados. Normalización PENTA aprobada."),
    ("AR", "2 AÑOS (24 A 35 m)", "PENTAVA LENTE", "3", "2_ANIOS", "PENTA", "3RA", "VACUNA", "CLARO", "PENTAVA LENTE 3ra dosis rezagados. Normalización PENTA aprobada."),
    ("AS", "2 AÑOS (24 A 35 m)", "PENTAVA LENTE", "4", "2_ANIOS", "PENTA", "4TA", "VACUNA", "CLARO", "PENTAVA LENTE 4ta dosis rezagados. Normalización PENTA aprobada."),
    ("AT", "2 AÑOS (24 A 35 m)", "OPV ANTIPOLIO", "1ra IPV", "2_ANIOS", "POLIO", "1RA_IPV", "VACUNA", "PENDIENTE_VALIDACION", "1ra dosis IPV rezagados 2 años. Pendiente validación IPV/OPV."),
    ("AU", "2 AÑOS (24 A 35 m)", "OPV ANTIPOLIO", "2", "2_ANIOS", "POLIO", "2DA", "VACUNA", "PENDIENTE_VALIDACION", "2da dosis Polio rezagados 2 años. Pendiente validación IPV/OPV."),
    ("AV", "2 AÑOS (24 A 35 m)", "OPV ANTIPOLIO", "3ra IPV", "2_ANIOS", "POLIO", "3RA_IPV", "VACUNA", "PENDIENTE_VALIDACION", "3ra dosis IPV rezagados 2 años. Pendiente validación IPV/OPV."),
    ("AW", "2 AÑOS (24 A 35 m)", "OPV ANTIPOLIO", "4", "2_ANIOS", "POLIO", "4TA", "VACUNA", "PENDIENTE_VALIDACION", "4ta dosis Polio rezagados 2 años. Pendiente validación IPV/OPV."),
    ("AX", "3 AÑOS (36 A 47 m)", "SRP", "1", "3_ANIOS", "SRP", "1RA", "VACUNA", "CLARO", "1ra dosis SRP rezagados 3 años. Normalización SRP aprobada."),
    ("AY", "3 AÑOS (36 A 47 m)", "2daSRP", "2", "3_ANIOS", "SRP", "2DA", "VACUNA", "CLARO", "2da dosis SRP rezagados 3 años. Normalización SRP aprobada."),
    ("AZ", "3 AÑOS (36 A 47 m)", "FA", "unica", "3_ANIOS", "FA", "UNICA", "VACUNA", "CLARO", "Fiebre Amarilla rezagados 3 años."),
    ("BA", "3 AÑOS (36 A 47 m)", "INFL", "unica", "3_ANIOS", "INFLUENZA", "DOSIS_ANUAL", "VACUNA", "CLARO", "Influenza dosis anual 3 años. Normalización INFLUENZA aprobada."),
    ("BB", "3 AÑOS (36 A 47 m)", "PENTAVA LENTE", "1", "3_ANIOS", "PENTA", "1RA", "VACUNA", "CLARO", "PENTAVA LENTE 1ra dosis rezagados 3 años. Normalización PENTA aprobada."),
    ("BC", "3 AÑOS (36 A 47 m)", "PENTAVA LENTE", "2", "3_ANIOS", "PENTA", "2DA", "VACUNA", "CLARO", "PENTAVA LENTE 2da dosis rezagados 3 años. Normalización PENTA aprobada."),
    ("BD", "3 AÑOS (36 A 47 m)", "PENTAVA LENTE", "3", "3_ANIOS", "PENTA", "3RA", "VACUNA", "CLARO", "PENTAVA LENTE 3ra dosis rezagados 3 años. Normalización PENTA aprobada."),
    ("BE", "3 AÑOS (36 A 47 m)", "PENTAVA LENTE", "4", "3_ANIOS", "PENTA", "4TA", "VACUNA", "CLARO", "PENTAVA LENTE 4ta dosis rezagados 3 años. Normalización PENTA aprobada."),
    ("BF", "3 AÑOS (36 A 47 m)", "OPV ANTIPOLIO", "1ra IPV", "3_ANIOS", "POLIO", "1RA_IPV", "VACUNA", "PENDIENTE_VALIDACION", "1ra dosis IPV rezagados 3 años. Pendiente validación IPV/OPV."),
    ("BG", "3 AÑOS (36 A 47 m)", "OPV ANTIPOLIO", "2", "3_ANIOS", "POLIO", "2DA", "VACUNA", "PENDIENTE_VALIDACION", "2da dosis Polio rezagados 3 años. Pendiente validación IPV/OPV."),
    ("BH", "3 AÑOS (36 A 47 m)", "OPV ANTIPOLIO", "3ra IPV", "3_ANIOS", "POLIO", "3RA_IPV", "VACUNA", "PENDIENTE_VALIDACION", "3ra dosis IPV rezagados 3 años. Pendiente validación IPV/OPV."),
    ("BI", "3 AÑOS (36 A 47 m)", "OPV ANTIPOLIO", "4", "3_ANIOS", "POLIO", "4TA", "VACUNA", "PENDIENTE_VALIDACION", "4ta dosis Polio rezagados 3 años. Pendiente validación IPV/OPV."),
    ("BJ", "4 AÑOS", "pv", "5", "4_ANIOS", "PENTA", "5TA", "VACUNA", "CLARO", "Normalización pv -> PENTA con dosis 5TA (2do refuerzo a los 4 años) formalmente aprobada."),
    ("BK", "4 AÑOS", "OPV", "5", "4_ANIOS", "POLIO", "5TA", "VACUNA", "PENDIENTE_VALIDACION", "Dosis 5 OPV (2do refuerzo a los 4 años). Pendiente validación IPV/OPV."),
    ("BL", "4 AÑOS", "SRP", "2", "4_ANIOS", "SRP", "2DA", "VACUNA", "CLARO", "2da dosis SRP rezagados 4 años. Normalización SRP aprobada."),
    ("BM", "4 AÑOS", "FA", "unica", "4_ANIOS", "FA", "UNICA", "VACUNA", "CLARO", "Fiebre Amarilla rezagados 4 años."),
    ("BN", "4 AÑOS", "INFL", "unica", "4_ANIOS", "INFLUENZA", "DOSIS_ANUAL", "VACUNA", "CLARO", "Influenza dosis anual 4 años. Normalización INFLUENZA aprobada."),
    ("BO", "7 A 49 AÑOS", "ANTI TETANICA", "1", "7_A_49_ANIOS", "ANTI_TETANICA", "1RA", "VACUNA", "CLARO", "1ra dosis Antitetánica (7 a 49 años)."),
    ("BP", "7 A 49 AÑOS", "ANTI TETANICA", "2", "7_A_49_ANIOS", "ANTI_TETANICA", "2DA", "VACUNA", "CLARO", "2da dosis Antitetánica."),
    ("BQ", "7 A 49 AÑOS", "ANTI TETANICA", "3", "7_A_49_ANIOS", "ANTI_TETANICA", "3RA", "VACUNA", "CLARO", "3ra dosis Antitetánica."),
    ("BR", "7 A 49 AÑOS", "ANTI TETANICA", "4", "7_A_49_ANIOS", "ANTI_TETANICA", "4TA", "VACUNA", "CLARO", "4ta dosis Antitetánica."),
    ("BS", "7 A 49 AÑOS", "ANTI TETANICA", "5", "7_A_49_ANIOS", "ANTI_TETANICA", "5TA", "VACUNA", "CLARO", "5ta dosis Antitetánica."),
    ("BT", "5 a49a", "SR", "unica", "5_A_49_ANIOS", "SR", "UNICA", "VACUNA", "CLARO", "Vacuna Doble Viral (Sarampión-Rubeola) en población 5 a 49 años."),
    ("BU", "10 a", "VPH", "unica", "10_ANIOS", "VPH", "UNICA", "VACUNA", "CLARO", "Vacuna contra VPH dosis única en cohorte escolar 10 años."),
    ("BV", "TRAB. SALUD. OTROS", "HEP B", "1", "TRAB_SALUD_OTROS", "HEP_B", "1RA", "VACUNA", "CLARO", "1ra dosis Hepatitis B para personal de salud y trabajadores esenciales."),
    ("BW", "TRAB. SALUD. OTROS", "HEP B", "2", "TRAB_SALUD_OTROS", "HEP_B", "2DA", "VACUNA", "CLARO", "2da dosis Hepatitis B para personal de salud."),
    ("BX", "TRAB. SALUD. OTROS", "HEP B", "3", "TRAB_SALUD_OTROS", "HEP_B", "3RA", "VACUNA", "CLARO", "3ra dosis Hepatitis B para personal de salud."),
    ("BY", "> 60a", "INFL", "unica", "MAYOR_60", "INFLUENZA", "DOSIS_ANUAL", "VACUNA", "CLARO", "Influenza anual para adultos mayores (> 60 años). Normalización INFLUENZA aprobada."),
    ("BZ", "POBLACION NO OBJETA", "FA", "unica", "POBLACION_NO_OBJETO", "FA", "UNICA", "VACUNA", "CLARO", "Fiebre Amarilla dosis única en población no objeto."),
    ("CA", "POBLACION NO OBJETA", "VPH", "unica", "POBLACION_NO_OBJETO", "VPH", "UNICA", "VACUNA", "CLARO", "VPH dosis única en población no objeto."),
    ("CB", "POBLACION NO OBJETA", "vit A", "100", "POBLACION_NO_OBJETO", "VIT_A", "100000_UI", "SUPLEMENTO", "CLARO", "Vitamina A 100.000 UI en población no objeto."),
    ("CC", "POBLACION NO OBJETA", "vit A", "200", "POBLACION_NO_OBJETO", "VIT_A", "200000_UI", "SUPLEMENTO", "PENDIENTE_VALIDACION", "1ra columna física de Vitamina A 200 en PNO. Pendiente definir diferencia funcional con columna CD."),
    ("CD", "POBLACION NO OBJETA", "vit A", "200", "POBLACION_NO_OBJETO", "VIT_A", "200000_UI", "SUPLEMENTO", "PENDIENTE_VALIDACION", "2da columna física de Vitamina A 200 en PNO. Pendiente definir diferencia funcional con columna CC."),
    ("CE", "POBLACION NO OBJETA", "PNO DT", "1", "POBLACION_NO_OBJETO", "PNO_DT", "1RA", "VACUNA", "PENDIENTE_VALIDACION", "1ra dosis PNO DT. Pendiente validar relación conceptual con ANTI TETANICA."),
    ("CF", "POBLACION NO OBJETA", "PNO DT", "2", "POBLACION_NO_OBJETO", "PNO_DT", "2DA", "VACUNA", "PENDIENTE_VALIDACION", "2da dosis PNO DT. Pendiente validar relación con ANTI TETANICA."),
    ("CG", "POBLACION NO OBJETA", "PNO DT", "3", "POBLACION_NO_OBJETO", "DT", "3RA", "VACUNA", "PENDIENTE_VALIDACION", "3ra dosis PNO DT. Pendiente validar relación con ANTI TETANICA."),
    ("CH", "POBLACION NO OBJETA", "PNO DT", "4", "POBLACION_NO_OBJETO", "DT", "4TA", "VACUNA", "PENDIENTE_VALIDACION", "4ta dosis PNO DT. Pendiente validar relación con ANTI TETANICA."),
    ("CI", "POBLACION NO OBJETA", "PNO DT", "5", "POBLACION_NO_OBJETO", "DT", "5TA", "VACUNA", "PENDIENTE_VALIDACION", "5ta dosis PNO DT. Pendiente validar relación con ANTI TETANICA."),
    ("CJ", "COVID", "COVID19", "unica", "COVID", "COVID19", "UNICA", "VACUNA", "PENDIENTE_VALIDACION", "Vacunación COVID-19. Casilla genérica en Excel; pendiente definir manejo de dosis en futuro registro."),
    ("CK", "OTROS", "INFL", "unica", "OTROS", "INFLUENZA", "DOSIS_ANUAL", "VACUNA", "CLARO", "Influenza (INFL) bajo grupo OTROS. Normalización INFLUENZA aprobada."),
    ("CL", "VACUNACION EXTRAORDINARIAS", "", "", "VACUNACION_EXTRAORDINARIA", "", "", "OTRO", "PENDIENTE_VALIDACION", "Columna sin subencabezado de intervención ni dosis. Pendiente definir comportamiento de negocio."),
]

def run_update():
    json_entries = []
    for row in UPDATED_CANONICAL_TABLE:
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

    total = len(json_entries)
    assert total == 79, f"Esperado 79, obtenido {total}"

    state_counts = Counter([e["estado_normalizacion"] for e in json_entries])
    claro = state_counts["CLARO"]
    pend_val = state_counts["PENDIENTE_VALIDACION"]
    norm_prop = state_counts.get("NORMALIZACION_PROPUESTA", 0)

    print(f"Total casillas: {total}")
    print(f"CLARO: {claro}")
    print(f"NORMALIZACION_PROPUESTA: {norm_prop}")
    print(f"PENDIENTE_VALIDACION: {pend_val}")
    print(f"Suma: {claro + norm_prop + pend_val} == 79 -> {claro + norm_prop + pend_val == 79}")

    json_path = Path(__file__).resolve().parent / "catalogo_mapeo.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(json_entries, f, ensure_ascii=False, indent=2)
    print(f"catalogo_mapeo.json actualizado en {json_path}")

if __name__ == "__main__":
    run_update()
