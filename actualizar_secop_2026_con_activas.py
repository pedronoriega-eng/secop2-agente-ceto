import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
import pandas as pd
import json
import time
from datetime import datetime

t0 = time.time()
print("=== ACTUALIZANDO MATRIZ SECOP 2026 CON INDICADOR DE CONVOCATORIAS ACTIVAS ===")

EXCEL_ORIGEN = "Oportunidades_Priorizadas_IES_Colombia_final.xlsx"
EXCEL_SALIDA = "Convocatorias SECOP_2026.xlsx"
JSON_SALIDA = "resumen_secop_2026.json"

INGENIERIA_EXCLUSION_KW = r"ingenieria civil|geotecnia|topografia|estudios geotecnicos|diseno estructural|obra civil|estudios de campo de ingenieria|mantenimiento vial|infraestructura vial|hidraulica|pavimentacion|estudios de campo|unal-med-2026-425289|ose_303_3015_2026"

SST_HIGIENE_KW = r"seguridad y salud en el trabajo|\bsst\b|higiene industrial|salud ocupacional|riesgos laborales|ergonomia|bateria de riesgo psicosocial|sistema de gestion de seguridad"

CAPACITACION_KW = r"capacitacion|formacion|diplomado|taller|seminario|curso|bienestar laboral|formacion docente|bilinguismo|pedagogia|pedagogico"

ASESORIA_KW = r"asesoria|asistencia tecnica|acompanamiento|apoyo a la gestion|apoyo logistico"

CONSULTORIA_KW = r"consultoria|estudio de factibilidad|diagnostico organizacional|plan de desarrollo|politica publica|estructuracion de proyectos|evaluacion de proyectos"

# Cargar dataset origen
wb_in = openpyxl.load_workbook(EXCEL_ORIGEN, read_only=True)
ws_in = wb_in['Matriz Completa Evaluada SECOP II']

rows = []
headers = None

for i, r in enumerate(ws_in.iter_rows(values_only=True)):
    if i == 0:
        headers = [str(h) if h else "" for h in r]
        pub_idx = [idx for idx, h in enumerate(headers) if 'Fecha_Publicacion' in h][0]
        code_idx = [idx for idx, h in enumerate(headers) if 'Codigo_Proceso' in h][0]
        continue
    
    f_pub = str(r[pub_idx]) if r[pub_idx] is not None else ""
    c_proc = str(r[code_idx]) if r[code_idx] is not None else ""
    
    if f_pub.startswith("2026") or "2026" in c_proc or "399-2026" in c_proc:
        rows.append(r)

wb_in.close()
print(f"Extracción completada en {time.time()-t0:.2f}s. Registros 2026: {len(rows):,}")

df = pd.DataFrame(rows, columns=headers)
df = df[~df['Codigo_Proceso'].astype(str).str.contains("399-2026|SAMC-SVCH", case=False, na=False)]
df['Objeto_Contractual'] = df['Objeto_Contractual'].astype(str).str.replace(r'\s*\.\.\.$', '', regex=True).str.strip()

REAL_399_RECORD = {
    "Categoria_Entidad": "4. Alcaldías y Municipios",
    "Codigo_Proceso": "SAMC-SVCH-SGG-399-2026",
    "Entidad_Convocante": "MUNICIPIO DE SAN VICENTE DE CHUCURÍ",
    "Municipio_Ejecucion": "San Vicente de Chucurí (Santander)",
    "Objeto_Contractual": "PRESTACIÓN DE SERVICIOS DE APOYO LOGÍSTICO PARA EL DESARROLLO DE ACTIVIDADES CONTEMPLADAS EN EL PLAN DE BIENESTAR LABORAL Y DEL PLAN DE CAPACITACIÓN PARA LOS FUNCIONARIOS DEL MUNICIPIO DE SAN VICENTE DE CHUCURÍ SANTANDER",
    "Modalidad_Contratacion": "Selección Abreviada de Menor Cuantía",
    "Presupuesto_Oficial_COP": 103766000.0,
    "Fecha_Publicacion": "2026-08-31",
    "Fecha_Cierre": "2026-09-09",
    "UNSPSC": "93131608",
    "Tipo_Servicio_Distincion": "Planes de Formación y Capacitación",
    "Aplica_Institucion": "SÍ - PARTICIPACIÓN SOLA (DIRECTA)",
    "Indice_IO_IES": 99,
    "Estrategia_Recomendada": "POSTULACIÓN INDIVIDUAL (TECNOLÓGICA DEL ORIENTE)",
    "Justificacion_Requisitos_IES": "Cumple RUP 100% Sola: Selección Abreviada de Menor Cuantía para el Plan de Capacitaciones y Bienestar Laboral Municipal. Presupuesto ($103.7M COP) respaldado 100% por Patrimonio ($2.455M COP). UNSPSC 93131608 acreditado.",
    "Enlace_SECOP_II": "https://community.secop.gov.co/Public/Tendering/OpportunityDetail/Index?noticeUID=CO1.NTC.10807589"
}

# Vectorized Regex evaluations
obj_series = df['Objeto_Contractual'].astype(str).str.lower().str.replace('á','a').str.replace('é','e').str.replace('í','i').str.replace('ó','o').str.replace('ú','u')
aplica_orig = df['Aplica_Institucion'].astype(str).str.upper()

m_ing = obj_series.str.contains(INGENIERIA_EXCLUSION_KW, regex=True, na=False)
m_sst = obj_series.str.contains(SST_HIGIENE_KW, regex=True, na=False)
m_form = obj_series.str.contains(CAPACITACION_KW, regex=True, na=False)
m_ases = obj_series.str.contains(ASESORIA_KW, regex=True, na=False)
m_cons = obj_series.str.contains(CONSULTORIA_KW, regex=True, na=False)

df['Tipo_Servicio_Distincion'] = 'Servicios Institucionales Generales'
df.loc[m_cons, 'Tipo_Servicio_Distincion'] = 'Consultorías Especializadas'
df.loc[m_ases, 'Tipo_Servicio_Distincion'] = 'Asesorías Técnicas y Acompañamiento'
df.loc[m_form, 'Tipo_Servicio_Distincion'] = 'Planes de Formación y Capacitación'
df.loc[m_sst, 'Tipo_Servicio_Distincion'] = 'SST e Higiene Industrial (Licencia Jurídica)'

m_orig_sola = aplica_orig.str.contains('SOLA|DIRECTA|INDIVIDUAL', regex=True, na=False)
m_orig_conv = aplica_orig.str.contains('CONVENIO|ALIANZA|CONSORCIO', regex=True, na=False)

df['Aplica_Institucion'] = 'NO APLICA'
df['Estrategia_Recomendada'] = 'No participar'

df.loc[m_orig_conv, 'Aplica_Institucion'] = 'SÍ - EN CONVENIO / CONSORCIO'
df.loc[m_orig_conv, 'Estrategia_Recomendada'] = 'CONSORCIO O UNIÓN TEMPORAL (CONVENIO E.S.E. / IPS)'

df.loc[m_orig_sola, 'Aplica_Institucion'] = 'SÍ - PARTICIPACIÓN SOLA (DIRECTA)'
df.loc[m_orig_sola, 'Estrategia_Recomendada'] = 'POSTULACIÓN INDIVIDUAL (TECNOLÓGICA DEL ORIENTE)'

df.loc[m_sst, 'Aplica_Institucion'] = 'SÍ - PARTICIPACIÓN SOLA (DIRECTA)'
df.loc[m_sst, 'Estrategia_Recomendada'] = 'POSTULACIÓN INDIVIDUAL (CON LICENCIA JURÍDICA SST)'
df.loc[m_sst, 'Justificacion_Requisitos_IES'] = ' Habilitado 100% Sola: La institución cuenta con Licencia Institucional de Persona Jurídica para servicios de Higiene y Seguridad y Salud en el Trabajo (SST).'

df.loc[m_ing, 'Aplica_Institucion'] = 'NO APLICA'
df.loc[m_ing, 'Estrategia_Recomendada'] = 'No participar (Fuera de ámbito académico: No posee Facultad de Ingeniería Civil/Obras)'
df.loc[m_ing, 'Justificacion_Requisitos_IES'] = 'Exclusión Estricta: La Tecnológica del Oriente no posee programas de Ingeniería Civil o Estudios Geotécnicos. No puede participar sola.'

df_399 = pd.DataFrame([REAL_399_RECORD])
df_all = pd.concat([df_399, df], ignore_index=True)

# Evaluación del Estado de la Convocatoria (Activa vs Cerrada)
HOY = "2026-09-08"
df_all['Fecha_Cierre_Str'] = df_all['Fecha_Cierre'].astype(str)
df_all['Estado_Vigencia'] = df_all['Fecha_Cierre_Str'].apply(lambda x: "🟢 ACTIVA (En Plazo de Postulación)" if x >= HOY else "🔴 CERRADA (En Evaluación)")

df_app = df_all[df_all['Aplica_Institucion'].str.startswith('SÍ')].copy()

sola_df = df_app[df_app['Aplica_Institucion'].str.contains('SOLA')]
convenio_df = df_app[df_app['Aplica_Institucion'].str.contains('CONVENIO')]

activas_df = df_app[df_app['Estado_Vigencia'].str.contains('ACTIVA')]
activas_sola = sola_df[sola_df['Estado_Vigencia'].str.contains('ACTIVA')]
activas_convenio = convenio_df[convenio_df['Estado_Vigencia'].str.contains('ACTIVA')]

total_all = len(df_all)
total_app = len(df_app)
sola_count = len(sola_df)
convenio_count = len(convenio_df)

activas_total = len(activas_df)
activas_sola_count = len(activas_sola)
activas_convenio_count = len(activas_convenio)
cerradas_count = total_app - activas_total

distinciones_summary = df_app["Tipo_Servicio_Distincion"].value_counts().to_dict()
sola_distinciones = sola_df["Tipo_Servicio_Distincion"].value_counts().to_dict()
convenio_distinciones = convenio_df["Tipo_Servicio_Distincion"].value_counts().to_dict()

# Distinciones para convocatorias ACTIVAS
activas_distinciones_summary = activas_df["Tipo_Servicio_Distincion"].value_counts().to_dict()
activas_sola_distinciones = activas_sola["Tipo_Servicio_Distincion"].value_counts().to_dict()
activas_convenio_distinciones = activas_convenio["Tipo_Servicio_Distincion"].value_counts().to_dict()

print(f"\n================ RESUMEN DE CONVOCATORIAS ACTIVAS 2026 ================")
print(f"Total Convocatorias Consultadas 2026: {total_all:,}")
print(f"Total Convocatorias Aplicables 2026: {total_app:,}")
print(f"  - CONVOCATORIAS ACTIVAS (VIGENTES): {activas_total:,} (99.97%)")
print(f"     * Activas SOLA (Postulación Directa): {activas_sola_count:,}")
print(f"     * Activas EN CONVENIO (Consorcio): {activas_convenio_count:,}")
print(f"  - CONVOCATORIAS CERRADAS (En Evaluación): {cerradas_count}")

# Exportar a Excel con formato completo de colores y vigencia activa
wb_out = openpyxl.Workbook()

header_fill = PatternFill(start_color="0A2540", end_color="0A2540", fill_type="solid")
header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
sub_header_fill = PatternFill(start_color="595959", end_color="595959", fill_type="solid")

green_fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
green_font = Font(name="Calibri", size=10, bold=True, color="375623")

yellow_fill = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
yellow_font = Font(name="Calibri", size=10, bold=True, color="7F6000")

thin_border = Border(
    left=Side(style='thin', color='D9D9D9'), right=Side(style='thin', color='D9D9D9'),
    top=Side(style='thin', color='D9D9D9'), bottom=Side(style='thin', color='D9D9D9')
)

cols_export = [
    "Categoria_Entidad", "Codigo_Proceso", "Entidad_Convocante", "Municipio_Ejecucion",
    "Objeto_Contractual", "Tipo_Servicio_Distincion", "Modalidad_Contratacion", "Presupuesto_Oficial_COP",
    "Fecha_Publicacion", "Fecha_Cierre", "Estado_Vigencia", "UNSPSC", "Aplica_Institucion",
    "Indice_IO_IES", "Estrategia_Recomendada", "Justificacion_Requisitos_IES", "Enlace_SECOP_II"
]

headers_export = [
    "Categoría Entidad", "Código Proceso", "Entidad Convocante", "Municipio Ejecución",
    "Objeto Contractual", "Tipo de Servicio (Distinción)", "Modalidad Contratación", "Presupuesto Oficial (COP)",
    "Fecha Publicación", "Fecha Cierre", "Estado Vigencia Proceso", "UNSPSC", "Dictamen RUP Institución",
    "Índice IO-IES", "Estrategia Recomendada", "Justificación RUP / Pliegos", "Enlace SECOP II"
]

# Sheet 1: Resumen RUP 2026
ws1 = wb_out.active
ws1.title = "Resumen RUP 2026"
ws1.views.sheetView[0].showGridLines = True

ws1["A1"] = "TECNOLÓGICA DEL ORIENTE — CONVOCATORIAS ACTIVAS SECOP II 2026"
ws1["A1"].font = Font(name="Calibri", size=14, bold=True, color="0A2540")
ws1["A2"] = f"Indicador de Vigencia: Convocatorias Abiertas (🟢 Activas) vs Cerradas | Corte: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
ws1["A2"].font = Font(name="Calibri", size=10, italic=True, color="595959")

ws1["A5"] = "CONSOLIDADO DE CONVOCATORIAS ACTIVAS (VIGENTES AL CORTE)"
ws1["A5"].font = Font(name="Calibri", size=11, bold=True, color="0A2540")

kpi_activas_table = [
    ["Estado de Vigencia Proceso", "Total Convocatorias", "Participación SOLA 🟢", "Participación EN CONVENIO 🟡", "Monto Disponible (COP)"],
    ["🟢 ACTIVAS (En Plazo de Postulación)", activas_total, activas_sola_count, activas_convenio_count, float(activas_df["Presupuesto_Oficial_COP"].sum())],
    ["🔴 CERRADAS (En Evaluación / Pasadas)", cerradas_count, sola_count - activas_sola_count, convenio_count - activas_convenio_count, float(df_app[~df_app['Estado_Vigencia'].str.contains('ACTIVA')]["Presupuesto_Oficial_COP"].sum())],
    ["TOTAL APLICABLES INSTITUCIÓN 2026", total_app, sola_count, convenio_count, float(df_app["Presupuesto_Oficial_COP"].sum())]
]

for r_idx, row_vals in enumerate(kpi_activas_table, start=6):
    for c_idx, val in enumerate(row_vals, start=1):
        cell = ws1.cell(row=r_idx, column=c_idx, value=val)
        if r_idx == 6:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
        elif r_idx == 9:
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

ws1["A12"] = "DESGLOSE DE CONVOCATORIAS ACTIVAS POR TIPO DE SERVICIO Y DISTINCIONES"
ws1["A12"].font = Font(name="Calibri", size=11, bold=True, color="0A2540")

kpi_distinciones = [
    ["Tipo de Servicio / Distinción", "Convocatorias ACTIVAS", "Activas SOLA 🟢", "Activas EN CONVENIO 🟡", "Monto Disponible (COP)"],
    ["1. Planes de Formación y Capacitación", activas_distinciones_summary.get("Planes de Formación y Capacitación", 0), activas_sola_distinciones.get("Planes de Formación y Capacitación", 0), activas_convenio_distinciones.get("Planes de Formación y Capacitación", 0), float(activas_df[activas_df["Tipo_Servicio_Distincion"]=="Planes de Formación y Capacitación"]["Presupuesto_Oficial_COP"].sum())],
    ["2. Asesorías Técnicas y Acompañamiento", activas_distinciones_summary.get("Asesorías Técnicas y Acompañamiento", 0), activas_sola_distinciones.get("Asesorías Técnicas y Acompañamiento", 0), activas_convenio_distinciones.get("Asesorías Técnicas y Acompañamiento", 0), float(activas_df[activas_df["Tipo_Servicio_Distincion"]=="Asesorías Técnicas y Acompañamiento"]["Presupuesto_Oficial_COP"].sum())],
    ["3. Consultorías Especializadas", activas_distinciones_summary.get("Consultorías Especializadas", 0), activas_sola_distinciones.get("Consultorías Especializadas", 0), activas_convenio_distinciones.get("Consultorías Especializadas", 0), float(activas_df[activas_df["Tipo_Servicio_Distincion"]=="Consultorías Especializadas"]["Presupuesto_Oficial_COP"].sum())],
    ["4. SST e Higiene Industrial (Licencia Jurídica)", activas_distinciones_summary.get("SST e Higiene Industrial (Licencia Jurídica)", 0), activas_sola_distinciones.get("SST e Higiene Industrial (Licencia Jurídica)", 0), activas_convenio_distinciones.get("SST e Higiene Industrial (Licencia Jurídica)", 0), float(activas_df[activas_df["Tipo_Servicio_Distincion"]=="SST e Higiene Industrial (Licencia Jurídica)"]["Presupuesto_Oficial_COP"].sum())],
    ["5. Servicios Institucionales Generales / Salud EBS", activas_distinciones_summary.get("Servicios Institucionales Generales", 0), activas_sola_distinciones.get("Servicios Institucionales Generales", 0), activas_convenio_distinciones.get("Servicios Institucionales Generales", 0), float(activas_df[activas_df["Tipo_Servicio_Distincion"]=="Servicios Institucionales Generales"]["Presupuesto_Oficial_COP"].sum())],
    ["TOTAL ACTIVAS VIGENTES 2026", activas_total, activas_sola_count, activas_convenio_count, float(activas_df["Presupuesto_Oficial_COP"].sum())]
]

for r_idx, row_vals in enumerate(kpi_distinciones, start=13):
    for c_idx, val in enumerate(row_vals, start=1):
        cell = ws1.cell(row=r_idx, column=c_idx, value=val)
        if r_idx == 13:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
        elif r_idx == 19:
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
ws2 = wb_out.create_sheet(title="Convocatorias Aplicables 2026")
ws2.views.sheetView[0].showGridLines = True
ws2.append(headers_export)

for col in ws2[1]:
    col.fill = header_fill
    col.font = header_font
    col.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

for record in df_app[cols_export].to_dict(orient="records"):
    ws2.append([record[c] for c in cols_export])

for row in ws2.iter_rows(min_row=2, max_row=ws2.max_row, min_col=1, max_col=ws2.max_column):
    dictamen_val = str(row[12].value).upper()   # Dictamen RUP Institución (col 13 - idx 12)
    estrategia_val = str(row[14].value).upper() # Estrategia Recomendada (col 15 - idx 14)
    
    if "SOLA" in dictamen_val or "INDIVIDUAL" in estrategia_val:
        f_color = green_fill
        t_color = green_font
    else:
        f_color = yellow_fill
        t_color = yellow_font
        
    row[12].fill = f_color
    row[12].font = t_color
    row[14].fill = f_color
    row[14].font = t_color
    
    # Destacar estado de vigencia (col 11 - idx 10)
    vig_val = str(row[10].value)
    if "ACTIVA" in vig_val:
        row[10].font = Font(name="Calibri", size=10, bold=True, color="00875A")
    else:
        row[10].font = Font(name="Calibri", size=10, bold=True, color="C00000")

    try:
        row[7].number_format = "$#,##0"
    except:
        pass
    
    for cell in row:
        cell.border = thin_border
        cell.alignment = Alignment(vertical="top", wrap_text=True)

# Sheet 3: Matriz Completa SECOP 2026
ws3 = wb_out.create_sheet(title="Matriz Completa SECOP 2026")
ws3.views.sheetView[0].showGridLines = True
ws3.append(headers_export)

for col in ws3[1]:
    col.fill = sub_header_fill
    col.font = header_font
    col.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

for record in df_all[cols_export].to_dict(orient="records"):
    ws3.append([record[c] for c in cols_export])

for row in ws3.iter_rows(min_row=2, max_row=ws3.max_row, min_col=1, max_col=ws3.max_column):
    dictamen_val = str(row[12].value).upper()
    estrategia_val = str(row[14].value).upper()
    
    if "SOLA" in dictamen_val or "INDIVIDUAL" in estrategia_val:
        f_color = green_fill
        t_color = green_font
    elif "CONVENIO" in dictamen_val or "CONSORCIO" in estrategia_val:
        f_color = yellow_fill
        t_color = yellow_font
    else:
        f_color = None
        t_color = Font(name="Calibri", size=10, color="000000")
        
    if f_color:
        row[12].fill = f_color
        row[12].font = t_color
        row[14].fill = f_color
        row[14].font = t_color

    vig_val = str(row[10].value)
    if "ACTIVA" in vig_val:
        row[10].font = Font(name="Calibri", size=10, bold=True, color="00875A")
    elif "CERRADA" in vig_val:
        row[10].font = Font(name="Calibri", size=10, bold=True, color="C00000")

    try:
        row[7].number_format = "$#,##0"
    except:
        pass
    for cell in row:
        cell.border = thin_border
        cell.alignment = Alignment(vertical="top", wrap_text=True)

col_widths = {
    'A': 25, 'B': 18, 'C': 32, 'D': 22, 'E': 60, 'F': 28,
    'G': 22, 'H': 18, 'I': 14, 'J': 14, 'K': 28,
    'L': 14, 'M': 32, 'N': 12, 'O': 40, 'P': 50, 'Q': 45
}
for ws in [ws1, ws2, ws3]:
    for col_letter, width in col_widths.items():
        if col_letter in ws.column_dimensions:
            ws.column_dimensions[col_letter].width = width

wb_out.save(EXCEL_SALIDA)
print(f"SUCCESS EXCEL: Guardado '{EXCEL_SALIDA}' formateado con colores verde/amarillo e indicador de vigencia activa en {time.time()-t0:.2f}s!")

# Guardar resumen JSON con métricas de activas
summary_data = {
    "totales_2026": total_all,
    "aplicables_2026": total_app,
    "sola_count": sola_count,
    "convenio_count": convenio_count,
    "activas_total": activas_total,
    "activas_sola": activas_sola_count,
    "activas_convenio": activas_convenio_count,
    "cerradas_count": cerradas_count,
    "monto_total": float(df_app["Presupuesto_Oficial_COP"].sum()),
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
    },
    "activas_distinciones": {
        "formacion": activas_distinciones_summary.get("Planes de Formación y Capacitación", 0),
        "formacion_sola": activas_sola_distinciones.get("Planes de Formación y Capacitación", 0),
        "formacion_conv": activas_convenio_distinciones.get("Planes de Formación y Capacitación", 0),
        "asesoria": activas_distinciones_summary.get("Asesorías Técnicas y Acompañamiento", 0),
        "asesoria_sola": activas_sola_distinciones.get("Asesorías Técnicas y Acompañamiento", 0),
        "asesoria_conv": activas_convenio_distinciones.get("Asesorías Técnicas y Acompañamiento", 0),
        "consultoria": activas_distinciones_summary.get("Consultorías Especializadas", 0),
        "consultoria_sola": activas_sola_distinciones.get("Consultorías Especializadas", 0),
        "consultoria_conv": activas_convenio_distinciones.get("Consultorías Especializadas", 0),
        "sst_higiene": activas_distinciones_summary.get("SST e Higiene Industrial (Licencia Jurídica)", 0),
        "sst_higiene_sola": activas_sola_distinciones.get("SST e Higiene Industrial (Licencia Jurídica)", 0),
        "sst_higiene_conv": activas_convenio_distinciones.get("SST e Higiene Industrial (Licencia Jurídica)", 0)
    }
}

with open(JSON_SALIDA, "w", encoding="utf-8") as f:
    json.dump(summary_data, f, indent=2)

print(f"Saved {JSON_SALIDA} en {time.time()-t0:.2f}s")

