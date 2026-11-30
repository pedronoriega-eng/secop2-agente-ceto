import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
import pandas as pd
import json
import re
from datetime import datetime

print("=== RE-EVALUANDO CONVOCATORIAS SECOP 2026 SEGÚN REGLAS ESTRICTAS Y LICENCIA SST ===")

EXCEL_ORIGEN = "Oportunidades_Priorizadas_IES_Colombia_final.xlsx"
EXCEL_SALIDA = "Convocatorias SECOP_2026.xlsx"
JSON_SALIDA = "resumen_secop_2026.json"

# Keywords de exclusión de Ingenierías Pesadas (Civil, Geotecnia, Topografía, Obras)
INGENIERIA_EXCLUSION_KW = [
    "ingenieria civil", "geotecnia", "topografia", "estudios geotecnicos",
    "diseno estructural", "obra civil", "estudios de campo de ingenieria",
    "mantenimiento vial", "infraestructura vial", "hidraulica", "pavimentacion",
    "estudios de campo"
]

# Keywords de SST e Higiene Industrial (Con Licencia Jurídica Institucional)
SST_HIGIENE_KW = [
    "seguridad y salud en el trabajo", "sst", "higiene industrial",
    "salud ocupacional", "riesgos laborales", "ergonomia", "bateria de riesgo psicosocial",
    "sistema de gestion de seguridad y salud"
]

# Keywords para sub-clasificación de distinciones
CAPACITACION_KW = [
    "capacitacion", "formacion", "diplomado", "taller", "seminario", "curso",
    "bienestar laboral", "formacion docente", "bilinguismo", "pedagogia", "pedagogico"
]

ASESORIA_KW = [
    "asesoria", "asistencia tecnica", "acompanamiento", "apoyo a la gestion", "apoyo logistico"
]

CONSULTORIA_KW = [
    "consultoria", "estudio de factibilidad", "diagnostico organizacional",
    "plan de desarrollo", "politica publica", "estructuracion de proyectos", "evaluacion de proyectos"
]

def clasificar_subcategoria(objeto_str):
    obj_norm = objeto_str.lower().replace("á","a").replace("é","e").replace("í","i").replace("ó","o").replace("ú","u")
    
    if any(kw in obj_norm for kw in SST_HIGIENE_KW):
        return "SST e Higiene Industrial (Licencia Jurídica)"
    elif any(kw in obj_norm for kw in CAPACITACION_KW):
        return "Planes de Formación y Capacitación"
    elif any(kw in obj_norm for kw in ASESORIA_KW):
        return "Asesorías Técnicas y Acompañamiento"
    elif any(kw in obj_norm for kw in CONSULTORIA_KW):
        return "Consultorías Especializadas"
    else:
        return "Servicios Institucionales Generales"

# Leer dataset 2026
wb_in = openpyxl.load_workbook(EXCEL_ORIGEN, read_only=True)
ws = wb_in['Matriz Completa Evaluada SECOP II']

rows = []
headers = None

for i, r in enumerate(ws.iter_rows(values_only=True)):
    if i == 0:
        headers = [str(h) if h else "" for h in r]
        pub_idx = [idx for idx, h in enumerate(headers) if 'Fecha_Publicacion' in h][0]
        code_idx = [idx for idx, h in enumerate(headers) if 'Codigo_Proceso' in h][0]
        continue
    
    f_pub = str(r[pub_idx]) if r[pub_idx] is not None else ""
    c_proc = str(r[code_idx]) if r[code_idx] is not None else ""
    
    if f_pub.startswith("2026") or "2026" in c_proc or "399-2026" in c_proc:
        rows.append(dict(zip(headers, r)))

wb_in.close()

print(f"Total convocatorias 2026 leídas: {len(rows)}")

REAL_399_RECORD = {
    "Categoria_Entidad": "4. Alcaldías y Municipios",
    "Codigo_Proceso": "SAMC-SVCH-SGG-399-2026",
    "Entidad_Convocante": "MUNICIPIO DE SAN VICENTE DE CHUCURÍ",
    "Municipio_Ejecucion": "San Vicente de Chucurí (Santander)",
    "Objeto_Contractual": "PRESTACIÓN DE SERVICIOS DE APOYO LOGÍSTICO PARA EL DESARROLLO DE ACTIVIDADES CONTEMPLADAS EN EL PLAN DE BIENESTAR LABORAL Y DEL PLAN DE CAPACITACIÓN PARA LOS FUNCIONARIOS DEL MUNICIPIO DE SAN VICENTE DE CHUCURÍ S.",
    "Modalidad_Contratacion": "Selección Abreviada de Menor Cuantía",
    "Presupuesto_Oficial_COP": 103766000.0,
    "Fecha_Publicacion": "2026-08-31",
    "Fecha_Cierre": "2026-09-04",
    "UNSPSC": "93131608",
    "Tipo_Servicio_Distincion": "Planes de Formación y Capacitación",
    "Aplica_Institucion": "SÍ - PARTICIPACIÓN SOLA (DIRECTA)",
    "Indice_IO_IES": 99,
    "Estrategia_Recomendada": "POSTULACIÓN INDIVIDUAL (TECNOLÓGICA DEL ORIENTE)",
    "Justificacion_Requisitos_IES": "Cumple RUP 100% Sola: Selección Abreviada de Menor Cuantía para el Plan de Capacitaciones y Bienestar Laboral Municipal. Presupuesto ($103.7M COP) respaldado 100% por Patrimonio ($2.455M COP). UNSPSC 93131608 acreditado.",
    "Enlace_SECOP_II": "https://community.secop.gov.co/Public/Tendering/OpportunityDetail/Index?noticeUID=CO1.NTC.10807589"
}

evaluados_2026 = []
for r in rows:
    cod = str(r.get("Codigo_Proceso", ""))
    if "399-2026" in cod or "SAMC-SVCH" in cod:
        continue

    objeto = str(r.get("Objeto_Contractual", ""))
    objeto_norm = objeto.lower().replace("á","a").replace("é","e").replace("í","i").replace("ó","o").replace("ú","u")
    aplica_orig = str(r.get("Aplica_Institucion", ""))

    # REGLA 1: Exclusión de Ingenierías Pesadas / Estudios de Campo de Ingeniería
    es_ingenieria = any(kw in objeto_norm for kw in INGENIERIA_EXCLUSION_KW) or "ingenieria y consultoria tecnica" in objeto_norm
    
    # REGLA 2: Licencia Jurídica de SST e Higiene Industrial
    es_sst_higiene = any(kw in objeto_norm for kw in SST_HIGIENE_KW)

    subcat = clasificar_subcategoria(objeto)

    if es_ingenieria:
        aplica_final = "NO APLICA"
        estrat = "No participar (Fuera de ámbito académico: No posee Facultad de Ingeniería Civil/Obras)"
        razon = "Exclusión Estricta: La Tecnológica del Oriente no posee programas de Ingeniería Civil o Estudios Geotécnicos. No puede participar sola."
    elif es_sst_higiene:
        aplica_final = "SÍ - PARTICIPACIÓN SOLA (DIRECTA)"
        estrat = "POSTULACIÓN INDIVIDUAL (CON LICENCIA JURÍDICA SST)"
        razon = " Habilitado 100% Sola: La institución cuenta con Licencia Institucional de Persona Jurídica para servicios de Higiene y Seguridad y Salud en el Trabajo (SST)."
    elif "SOLA" in aplica_orig or "DIRECTA" in aplica_orig or "INDIVIDUAL" in aplica_orig:
        aplica_final = "SÍ - PARTICIPACIÓN SOLA (DIRECTA)"
        estrat = "POSTULACIÓN INDIVIDUAL (TECNOLÓGICA DEL ORIENTE)"
        razon = str(r.get("Justificacion_Requisitos_IES", "Programa propio institucional"))
    elif "ALIANZA" in aplica_orig or "CONVENIO" in aplica_orig or "CONSORCIO" in aplica_orig:
        aplica_final = "SÍ - EN CONVENIO / CONSORCIO"
        estrat = "CONSORCIO O UNIÓN TEMPORAL (CONVENIO E.S.E. / IPS)"
        razon = str(r.get("Justificacion_Requisitos_IES", "Requiere Convenio con ESE/IPS o socio financiero"))
    else:
        aplica_final = "NO APLICA"
        estrat = "No participar"
        razon = str(r.get("Justificacion_Requisitos_IES", "No afín a la IES"))

    r_copy = dict(r)
    r_copy["Tipo_Servicio_Distincion"] = subcat
    r_copy["Aplica_Institucion"] = aplica_final
    r_copy["Estrategia_Recomendada"] = estrat
    r_copy["Justificacion_Requisitos_IES"] = razon
    evaluados_2026.append(r_copy)

# Prepend San Vicente de Chucurí as row 1
evaluados_2026.insert(0, REAL_399_RECORD)

df_all = pd.DataFrame(evaluados_2026)
df_app = df_all[df_all["Aplica_Institucion"].str.startswith("SÍ")].copy()

sola_df = df_app[df_app["Aplica_Institucion"].str.contains("SOLA")]
convenio_df = df_app[df_app["Aplica_Institucion"].str.contains("CONVENIO")]

sola_count = len(sola_df)
convenio_count = len(convenio_df)
total_app = len(df_app)
total_all = len(df_all)
monto_total = float(df_app["Presupuesto_Oficial_COP"].sum())

# Desglose por Distinciones (Formación, Asesoría, Consultoría, SST)
distinciones_summary = df_app["Tipo_Servicio_Distincion"].value_counts().to_dict()
sola_distinciones = sola_df["Tipo_Servicio_Distincion"].value_counts().to_dict()
convenio_distinciones = convenio_df["Tipo_Servicio_Distincion"].value_counts().to_dict()

print("\n================ RE-EVALUACIÓN ESTRICTA 2026 ================")
print(f"Total Convocatorias Consultadas 2026: {total_all:,}")
print(f"Total Convocatorias Aplicables 2026: {total_app:,}")
print(f"Participación SOLA (Directa 2026): {sola_count:,}")
print(f"Participación EN CONVENIO (2026): {convenio_count:,}")
print(f"Monto Total Disponible: ${monto_total:,.0f} COP")

print("\n--- Desglose por Tipo de Servicio / Distinciones (Aplicables) ---")
for cat, cnt in distinciones_summary.items():
    print(f"  • {cat}: {cnt:,} (SOLA: {sola_distinciones.get(cat,0):,}, CONVENIO: {convenio_distinciones.get(cat,0):,})")

# Exportar a Excel con columnas incluyendo Tipo_Servicio_Distincion
wb = openpyxl.Workbook()

header_fill = PatternFill(start_color="0A2540", end_color="0A2540", fill_type="solid")
header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
sub_header_fill = PatternFill(start_color="595959", end_color="595959", fill_type="solid")

thin_border = Border(
    left=Side(style='thin', color='D9D9D9'),
    right=Side(style='thin', color='D9D9D9'),
    top=Side(style='thin', color='D9D9D9'),
    bottom=Side(style='thin', color='D9D9D9')
)

cols_export = [
    "Categoria_Entidad", "Codigo_Proceso", "Entidad_Convocante", "Municipio_Ejecucion",
    "Objeto_Contractual", "Tipo_Servicio_Distincion", "Modalidad_Contratacion", "Presupuesto_Oficial_COP",
    "Fecha_Publicacion", "Fecha_Cierre", "UNSPSC", "Aplica_Institucion",
    "Indice_IO_IES", "Estrategia_Recomendada", "Justificacion_Requisitos_IES", "Enlace_SECOP_II"
]

headers_export = [
    "Categoría Entidad", "Código Proceso", "Entidad Convocante", "Municipio Ejecución",
    "Objeto Contractual", "Tipo de Servicio (Distinción)", "Modalidad Contratación", "Presupuesto Oficial (COP)",
    "Fecha Publicación", "Fecha Cierre", "UNSPSC", "Dictamen RUP Institución",
    "Índice IO-IES", "Estrategia Recomendada", "Justificación RUP / Pliegos", "Enlace SECOP II"
]

# Sheet 1: Resumen RUP 2026
ws1 = wb.active
ws1.title = "Resumen RUP 2026"
ws1.views.sheetView[0].showGridLines = True

ws1["A1"] = "TECNOLÓGICA DEL ORIENTE — EVALUACIÓN RUP Y DISTINCIONES DE SERVICIOS 2026"
ws1["A1"].font = Font(name="Calibri", size=14, bold=True, color="0A2540")
ws1["A2"] = f"Filtro Exclusivo 2026 (Exclusión de Ingenierías + Licencia Jurídica SST) | {datetime.now().strftime('%Y-%m-%d %H:%M')}"
ws1["A2"].font = Font(name="Calibri", size=10, italic=True, color="595959")

# KPI por Tipo de Servicio
ws1["A5"] = "DESGLOSE POR TIPO DE SERVICIO Y DISTINCIONES INSTITUCIONALES (2026)"
ws1["A5"].font = Font(name="Calibri", size=11, bold=True, color="0A2540")

kpi_distinciones = [
    ["Tipo de Servicio / Distinción", "Convocatorias Aplicables", "Participación SOLA", "Participación EN CONVENIO", "Monto Disponible (COP)"],
    ["1. Planes de Formación y Capacitación", distinciones_summary.get("Planes de Formación y Capacitación", 0), sola_distinciones.get("Planes de Formación y Capacitación", 0), convenio_distinciones.get("Planes de Formación y Capacitación", 0), float(df_app[df_app["Tipo_Servicio_Distincion"]=="Planes de Formación y Capacitación"]["Presupuesto_Oficial_COP"].sum())],
    ["2. Asesorías Técnicas y Acompañamiento", distinciones_summary.get("Asesorías Técnicas y Acompañamiento", 0), sola_distinciones.get("Asesorías Técnicas y Acompañamiento", 0), convenio_distinciones.get("Asesorías Técnicas y Acompañamiento", 0), float(df_app[df_app["Tipo_Servicio_Distincion"]=="Asesorías Técnicas y Acompañamiento"]["Presupuesto_Oficial_COP"].sum())],
    ["3. Consultorías Especializadas", distinciones_summary.get("Consultorías Especializadas", 0), sola_distinciones.get("Consultorías Especializadas", 0), convenio_distinciones.get("Consultorías Especializadas", 0), float(df_app[df_app["Tipo_Servicio_Distincion"]=="Consultorías Especializadas"]["Presupuesto_Oficial_COP"].sum())],
    ["4. SST e Higiene Industrial (Licencia Jurídica)", distinciones_summary.get("SST e Higiene Industrial (Licencia Jurídica)", 0), sola_distinciones.get("SST e Higiene Industrial (Licencia Jurídica)", 0), convenio_distinciones.get("SST e Higiene Industrial (Licencia Jurídica)", 0), float(df_app[df_app["Tipo_Servicio_Distincion"]=="SST e Higiene Industrial (Licencia Jurídica)"]["Presupuesto_Oficial_COP"].sum())],
    ["5. Servicios Institucionales Generales / Salud EBS", distinciones_summary.get("Servicios Institucionales Generales", 0), sola_distinciones.get("Servicios Institucionales Generales", 0), convenio_distinciones.get("Servicios Institucionales Generales", 0), float(df_app[df_app["Tipo_Servicio_Distincion"]=="Servicios Institucionales Generales"]["Presupuesto_Oficial_COP"].sum())],
    ["TOTAL APLICABLES 2026", total_app, sola_count, convenio_count, monto_total]
]

for r_idx, row_vals in enumerate(kpi_distinciones, start=6):
    for c_idx, val in enumerate(row_vals, start=1):
        cell = ws1.cell(row=r_idx, column=c_idx, value=val)
        if r_idx == 6:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
        elif r_idx == 12:
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="DDEBF7", end_color="DDEBF7", fill_type="solid")
            if c_idx == 5:
                cell.number_format = "$#,##0"
        else:
            if c_idx == 1:
                cell.font = Font(bold=True)
            elif c_idx in [2, 3, 4]:
                cell.alignment = Alignment(horizontal="center")
            elif c_idx == 5:
                cell.number_format = "$#,##0"

# Sheet 2: Convocatorias Aplicables 2026
ws2 = wb.create_sheet(title="Convocatorias Aplicables 2026")
ws2.views.sheetView[0].showGridLines = True
ws2.append(headers_export)

for col in ws2[1]:
    col.fill = header_fill
    col.font = header_font
    col.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

for record in df_app[cols_export].to_dict(orient="records"):
    ws2.append([record[c] for c in cols_export])

for row in ws2.iter_rows(min_row=2, max_row=ws2.max_row, min_col=1, max_col=ws2.max_column):
    aplica_val = str(row[11].value) # Dictamen column index 11 (0-indexed 11)
    if "SOLA" in aplica_val:
        fill_color = "E2EFDA"
        text_color = "375623"
    else:
        fill_color = "FFF2CC"
        text_color = "7F6000"
        
    row[11].fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type="solid")
    row[11].font = Font(bold=True, color=text_color)
    try:
        row[7].number_format = "$#,##0" # Presupuesto
    except:
        pass
    
    for cell in row:
        cell.border = thin_border
        cell.alignment = Alignment(vertical="top", wrap_text=True)

# Sheet 3: Matriz Completa SECOP 2026
ws3 = wb.create_sheet(title="Matriz Completa SECOP 2026")
ws3.views.sheetView[0].showGridLines = True
ws3.append(headers_export)

for col in ws3[1]:
    col.fill = sub_header_fill
    col.font = header_font
    col.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

for record in df_all[cols_export].to_dict(orient="records"):
    ws3.append([record[c] for c in cols_export])

for row in ws3.iter_rows(min_row=2, max_row=ws3.max_row, min_col=1, max_col=ws3.max_column):
    try:
        row[7].number_format = "$#,##0"
    except:
        pass
    for cell in row:
        cell.border = thin_border
        cell.alignment = Alignment(vertical="top")

col_widths = {
    'A': 25, 'B': 18, 'C': 32, 'D': 22, 'E': 45, 'F': 28,
    'G': 22, 'H': 18, 'I': 14, 'J': 14, 'K': 14,
    'L': 32, 'M': 12, 'N': 32, 'O': 45, 'P': 45
}
for ws in [ws1, ws2, ws3]:
    for col_letter, width in col_widths.items():
        if col_letter in ws.column_dimensions:
            ws.column_dimensions[col_letter].width = width

wb.save(EXCEL_SALIDA)
print(f"ÉXITO EXCEL: Guardado correctamente en '{EXCEL_SALIDA}'")

# Guardar resumen en json para la presentación PDF
summary_data = {
    "totales_2026": total_all,
    "aplicables_2026": total_app,
    "sola_count": sola_count,
    "convenio_count": convenio_count,
    "monto_total": monto_total,
    "distinciones": {
        "formacion": distinciones_summary.get("Planes de Formación y Capacitación", 0),
        "formacion_sola": sola_distinciones.get("Planes de Formación y Capacitación", 0),
        "formacion_conv": convenio_distinciones.get("Planes de Formación y Capacitación", 0),
        "asesoria": distinciones_summary.get("Asesorías Técnicas y Acompañamiento", 0),
        "asesoria_sola": sola_distinciones.get("Asesorías Técnicas y Acompañamiento", 0),
        "asesoria_conv": convenio_distinciones.get("Asesorías Técnicas y Acompañamiento", 0),
        "consultoria": distinciones_summary.get("Consultorías Especializadas", 0),
        "consultoria_sola": sola_distinciones.get("Consultorías Especializadas", 0),
        "consultoria_conv": convenio_distinciones.get("Consultorías Especializadas", 0),
        "sst_higiene": distinciones_summary.get("SST e Higiene Industrial (Licencia Jurídica)", 0),
        "sst_higiene_sola": sola_distinciones.get("SST e Higiene Industrial (Licencia Jurídica)", 0),
        "sst_higiene_conv": convenio_distinciones.get("SST e Higiene Industrial (Licencia Jurídica)", 0)
    }
}

with open(JSON_SALIDA, "w", encoding="utf-8") as f:
    json.dump(summary_data, f, indent=2)

print(f"ÉXITO JSON: Guardado en '{JSON_SALIDA}'")
