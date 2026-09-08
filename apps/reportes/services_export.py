import csv
from io import BytesIO
from django.http import HttpResponse
from django.utils import timezone
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from apps.vacunacion.models import AplicacionIntervencion


def _sanitizar_texto_excel(valor) -> str:
    """
    Neutraliza posibles inyecciones de fórmulas (CSV / Excel Formula Injection).
    Si un texto comienza con =, +, -, @, prefija un apóstrofe para forzarlo como texto literal.
    """
    if valor is None:
        return ""
    texto = str(valor).strip()
    if texto and texto[0] in ('=', '+', '-', '@', '\t', '\r'):
        return f"'{texto}"
    return texto


def exportar_reporte_csv(data_reporte: dict) -> HttpResponse:
    """
    Genera un archivo CSV con codificación UTF-8 con BOM compatible con Microsoft Excel.
    Contiene el detalle completo de las aplicaciones filtradas en el reporte.
    """
    filtros = data_reporte['filtros']
    f_desde = filtros['fecha_desde'].strftime('%Y-%m-%d')
    f_hasta = filtros['fecha_hasta'].strftime('%Y-%m-%d')
    filename = f"reporte_vacunacion_{f_desde}_{f_hasta}.csv"

    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    # Escribir BOM UTF-8 para apertura directa en Microsoft Excel
    response.write('\ufeff'.encode('utf-8'))

    writer = csv.writer(response, lineterminator='\r\n')

    # Encabezados
    writer.writerow([
        "Fecha",
        "Hora de registro",
        "C.I.",
        "Paciente",
        "Fecha nacimiento",
        "Sexo",
        "Edad en atención",
        "Grupo",
        "Intervención",
        "Dosis",
        "Registrado por"
    ])

    detalle_qs = data_reporte['detalle_qs']

    for app in detalle_qs.iterator(chunk_size=1000):
        paciente = app.atencion.paciente
        edad_atencion = paciente.edad_en(app.atencion.fecha_atencion)
        grupo_nom = app.esquema_programatico.grupo_version.grupo_poblacional.nombre

        writer.writerow([
            app.atencion.fecha_atencion.strftime('%d/%m/%Y'),
            app.created_at.strftime('%H:%M:%S'),
            _sanitizar_texto_excel(paciente.ci or '—'),
            _sanitizar_texto_excel(paciente.nombre_completo),
            paciente.fecha_nacimiento.strftime('%d/%m/%Y'),
            paciente.get_sexo_display(),
            str(edad_atencion),
            _sanitizar_texto_excel(grupo_nom),
            _sanitizar_texto_excel(app.dosis.intervencion.nombre),
            _sanitizar_texto_excel(app.dosis.nombre),
            _sanitizar_texto_excel(app.registrado_por.username)
        ])

    return response


def exportar_reporte_excel(data_reporte: dict, usuario_generador=None) -> HttpResponse:
    """
    Genera un archivo Microsoft Excel (.xlsx) estructurado con dos hojas:
    - Hoja 'Resumen': Métricas globales, parámetros de filtrado y tablas resumen.
    - Hoja 'Detalle': Detalle granular de aplicaciones con filtros automáticos y encabezados congelados.
    """
    filtros = data_reporte['filtros']
    f_desde = filtros['fecha_desde'].strftime('%Y-%m-%d')
    f_hasta = filtros['fecha_hasta'].strftime('%Y-%m-%d')
    filename = f"reporte_vacunacion_{f_desde}_{f_hasta}.xlsx"

    wb = openpyxl.Workbook()
    # Hoja 1: Resumen
    ws_resumen = wb.active
    ws_resumen.title = "Resumen"
    ws_resumen.views.sheetView[0].showGridLines = True

    # Estilos
    font_titulo = Font(name="Calibri", size=14, bold=True, color="1F4E79")
    font_subtitulo = Font(name="Calibri", size=11, bold=True, color="333333")
    font_header = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    font_bold = Font(name="Calibri", size=10, bold=True)
    font_regular = Font(name="Calibri", size=10)
    
    fill_header_blue = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    fill_header_teal = PatternFill(start_color="20639B", end_color="20639B", fill_type="solid")
    fill_card = PatternFill(start_color="F2F4F8", end_color="F2F4F8", fill_type="solid")

    thin_border = Border(
        left=Side(style='thin', color='D9D9D9'),
        right=Side(style='thin', color='D9D9D9'),
        top=Side(style='thin', color='D9D9D9'),
        bottom=Side(style='thin', color='D9D9D9')
    )

    # 1. Encabezado institucional
    ws_resumen['A1'] = "SISTEMA DE REGISTRO DE VACUNACIÓN — REPORTE OPERATIVO"
    ws_resumen['A1'].font = font_titulo
    
    hoy_str = timezone.localtime().strftime('%d/%m/%Y %H:%M:%S')
    usuario_str = usuario_generador.username if usuario_generador else "Sistema"
    ws_resumen['A2'] = f"Generado el: {hoy_str} | Usuario: {usuario_str}"
    ws_resumen['A2'].font = font_regular

    ws_resumen['A4'] = "PARÁMETROS DEL REPORTE"
    ws_resumen['A4'].font = font_subtitulo

    ws_resumen['A5'] = "Período Desde:"
    ws_resumen['B5'] = filtros['fecha_desde'].strftime('%d/%m/%Y')
    ws_resumen['A6'] = "Período Hasta:"
    ws_resumen['B6'] = filtros['fecha_hasta'].strftime('%d/%m/%Y')
    for r in range(5, 7):
        ws_resumen[f'A{r}'].font = font_bold
        ws_resumen[f'B{r}'].font = font_regular

    # 2. Métricas Globales
    ws_resumen['A8'] = "MÉTRICAS GLOBALES"
    ws_resumen['A8'].font = font_subtitulo

    headers_metricas = ["Atenciones Realizadas", "Pacientes Únicos Atendidos", "Dosis Totales Registradas"]
    valores_metricas = [data_reporte['total_atenciones'], data_reporte['total_pacientes'], data_reporte['total_dosis']]

    for col_num, (h, val) in enumerate(zip(headers_metricas, valores_metricas), start=1):
        c_h = ws_resumen.cell(row=9, column=col_num, value=h)
        c_h.font = font_header
        c_h.fill = fill_header_blue
        c_h.alignment = Alignment(horizontal="center")

        c_v = ws_resumen.cell(row=10, column=col_num, value=val)
        c_v.font = Font(name="Calibri", size=14, bold=True, color="1F4E79")
        c_v.fill = fill_card
        c_v.alignment = Alignment(horizontal="center")
        c_v.border = thin_border

    # 3. Resumen por Intervención
    fila_actual = 12
    ws_resumen.cell(row=fila_actual, column=1, value="RESUMEN POR INTERVENCIÓN").font = font_subtitulo
    fila_actual += 1

    ws_resumen.cell(row=fila_actual, column=1, value="Intervención / Vacuna").font = font_header
    ws_resumen.cell(row=fila_actual, column=1).fill = fill_header_teal
    ws_resumen.cell(row=fila_actual, column=2, value="Dosis Registradas").font = font_header
    ws_resumen.cell(row=fila_actual, column=2).fill = fill_header_teal

    fila_actual += 1
    if not data_reporte['resumen_intervenciones']:
        ws_resumen.cell(row=fila_actual, column=1, value="Sin registros en el período").font = font_regular
        fila_actual += 1
    else:
        for item in data_reporte['resumen_intervenciones']:
            c1 = ws_resumen.cell(row=fila_actual, column=1, value=item['dosis__intervencion__nombre'])
            c2 = ws_resumen.cell(row=fila_actual, column=2, value=item['cantidad'])
            c1.font = font_regular
            c2.font = font_regular
            c1.border = thin_border
            c2.border = thin_border
            fila_actual += 1

    # 4. Resumen por Grupo Poblacional
    fila_actual += 1
    ws_resumen.cell(row=fila_actual, column=1, value="RESUMEN POR GRUPO POBLACIONAL").font = font_subtitulo
    fila_actual += 1

    ws_resumen.cell(row=fila_actual, column=1, value="Grupo Poblacional").font = font_header
    ws_resumen.cell(row=fila_actual, column=1).fill = fill_header_teal
    ws_resumen.cell(row=fila_actual, column=2, value="Dosis Registradas").font = font_header
    ws_resumen.cell(row=fila_actual, column=2).fill = fill_header_teal

    fila_actual += 1
    if not data_reporte['resumen_grupos']:
        ws_resumen.cell(row=fila_actual, column=1, value="Sin registros en el período").font = font_regular
        fila_actual += 1
    else:
        for item in data_reporte['resumen_grupos']:
            c1 = ws_resumen.cell(row=fila_actual, column=1, value=item['esquema_programatico__grupo_version__grupo_poblacional__nombre'])
            c2 = ws_resumen.cell(row=fila_actual, column=2, value=item['cantidad'])
            c1.font = font_regular
            c2.font = font_regular
            c1.border = thin_border
            c2.border = thin_border
            fila_actual += 1

    # Ajustar anchos en Resumen
    for col in ws_resumen.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = get_column_letter(col[0].column)
        ws_resumen.column_dimensions[col_letter].width = max(max_len + 3, 15)

    # --------------------------------------------------------------------------
    # Hoja 2: Detalle Granular
    # --------------------------------------------------------------------------
    ws_detalle = wb.create_sheet(title="Detalle")
    ws_detalle.views.sheetView[0].showGridLines = True

    columnas_detalle = [
        "Fecha",
        "Hora de registro",
        "C.I.",
        "Paciente",
        "Fecha nacimiento",
        "Sexo",
        "Edad en atención",
        "Grupo",
        "Intervención",
        "Dosis",
        "Registrado por"
    ]

    for col_idx, col_name in enumerate(columnas_detalle, start=1):
        cell = ws_detalle.cell(row=1, column=col_idx, value=col_name)
        cell.font = font_header
        cell.fill = fill_header_blue
        cell.alignment = Alignment(horizontal="center" if col_name in ("Fecha", "Hora de registro", "C.I.", "Sexo", "Fecha nacimiento") else "left")

    detalle_qs = data_reporte['detalle_qs']
    fila_det = 2

    for app in detalle_qs.iterator(chunk_size=1000):
        paciente = app.atencion.paciente
        edad_atencion = paciente.edad_en(app.atencion.fecha_atencion)
        grupo_nom = app.esquema_programatico.grupo_version.grupo_poblacional.nombre

        valores_fila = [
            app.atencion.fecha_atencion.strftime('%d/%m/%Y'),
            app.created_at.strftime('%H:%M:%S'),
            _sanitizar_texto_excel(paciente.ci or '—'),
            _sanitizar_texto_excel(paciente.nombre_completo),
            paciente.fecha_nacimiento.strftime('%d/%m/%Y'),
            paciente.get_sexo_display(),
            str(edad_atencion),
            _sanitizar_texto_excel(grupo_nom),
            _sanitizar_texto_excel(app.dosis.intervencion.nombre),
            _sanitizar_texto_excel(app.dosis.nombre),
            _sanitizar_texto_excel(app.registrado_por.username)
        ]

        for col_idx, val in enumerate(valores_fila, start=1):
            c = ws_detalle.cell(row=fila_det, column=col_idx, value=val)
            c.font = font_regular
            c.border = thin_border
            if col_idx in (1, 2, 3, 5, 6):
                c.alignment = Alignment(horizontal="center")

        fila_det += 1

    # Congelar fila superior y habilitar autofiltro
    ws_detalle.freeze_panes = 'A2'
    ws_detalle.auto_filter.ref = f"A1:{get_column_letter(len(columnas_detalle))}{max(fila_det - 1, 1)}"

    # Ajustar anchos en Detalle
    for col in ws_detalle.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = get_column_letter(col[0].column)
        ws_detalle.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 45)

    # Serializar libro
    output = BytesIO()
    wb.save(output)
    output.seek(0)

    response = HttpResponse(
        output.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
