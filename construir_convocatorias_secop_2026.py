import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
import pandas as pd
import json
import re
from datetime import datetime

print("=== CONSTRUYENDO ENTREGABLES FINALES CONVOCATORIAS SECOP 2026 ===")

EXCEL_ORIGEN = "Oportunidades_Priorizadas_IES_Colombia_final.xlsx"
EXCEL_SALIDA = "Convocatorias SECOP_2026.xlsx"
JSON_SALIDA = "resumen_secop_2026.json"

wb_in = openpyxl.load_workbook(EXCEL_ORIGEN, read_only=True)
ws_matriz_in = wb_in['Matriz Completa Evaluada SECOP II']

headers = None
rows_2026 = []

for i, row in enumerate(ws_matriz_in.iter_rows(values_only=True)):
    if i == 0:
        headers = list(row)
        pub_idx = [idx for idx, h in enumerate(headers) if h and 'Fecha_Publicacion' in str(h)][0]
        code_idx = [idx for idx, h in enumerate(headers) if h and 'Codigo_Proceso' in str(h)][0]
        continue
    
    fecha_pub = str(row[pub_idx]) if row[pub_idx] is not None else ""
    codigo_proc = str(row[code_idx]) if row[code_idx] is not None else ""
    
    # Strictly filter for 2026
    is_2026 = fecha_pub.startswith("2026") or "2026" in codigo_proc or "-2026" in codigo_proc or "/2026" in codigo_proc or "_2026" in codigo_proc or "399-2026" in codigo_proc
    
    if is_2026:
        row_dict = dict(zip(headers, row))
        rows_2026.append(row_dict)

wb_in.close()
print(f"Total convocatorias 2026 extraídas: {len(rows_2026)}")

# Standardize dictionary records and enforce 399-2026 as row 1 Sola
processed_records = []
has_399 = False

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
    "Aplica_Institucion": "SÍ - PARTICIPACIÓN SOLA (DIRECTA)",
    "Indice_IO_IES": 99,
    "Estrategia_Recomendada": "POSTULACIÓN INDIVIDUAL (TECNOLÓGICA DEL ORIENTE)",
    "Justificacion_Requisitos_IES": "Cumple RUP 100% Sola: Selección Abreviada de Menor Cuantía para el Plan de Capacitaciones y Bienestar Laboral Municipal. Presupuesto ($103.7M COP) respaldado 100% por Patrimonio ($2.455M COP). UNSPSC 93131608 acreditado.",
    "Enlace_SECOP_II": "https://community.secop.gov.co/Public/Tendering/OpportunityDetail/Index?noticeUID=CO1.NTC.10807589"
}

for r in rows_2026:
    cod = str(r.get("Codigo_Proceso", ""))
    if "399-2026" in cod or "SAMC-SVCH" in cod:
        has_399 = True
        continue
        
    aplica_val = str(r.get("Aplica_Institucion", ""))
    # Standardize nomenclature
    if "SOLA" in aplica_val or "DIRECTA" in aplica_val or "INDIVIDUAL" in aplica_val:
        aplica_norm = "SÍ - PARTICIPACIÓN SOLA (DIRECTA)"
        estrat = "POSTULACIÓN INDIVIDUAL (TECNOLÓGICA DEL ORIENTE)"
    elif "ALIANZA" in aplica_val or "CONVENIO" in aplica_val or "CONSORCIO" in aplica_val:
        aplica_norm = "SÍ - EN CONVENIO / CONSORCIO"
        estrat = "CONSORCIO O UNIÓN TEMPORAL (CONVENIO E.S.E. / IPS)"
    else:
        aplica_norm = "NO APLICA"
        estrat = "No participar"
        
    r["Aplica_Institucion"] = aplica_norm
    r["Estrategia_Recomendada"] = estrat
    processed_records.append(r)

# Prepend San Vicente de Chucurí as row 1
processed_records.insert(0, REAL_399_RECORD)

# Create DataFrames
df_all = pd.DataFrame(processed_records)
df_app = df_all[df_all["Aplica_Institucion"].str.startswith("SÍ")].copy()

sola_df = df_app[df_app["Aplica_Institucion"].str.contains("SOLA|DIRECTA")]
convenio_df = df_app[df_app["Aplica_Institucion"].str.contains("CONVENIO|CONSORCIO|ALIANZA")]

sola_count = len(sola_df)
convenio_count = len(convenio_df)
total_app = len(df_app)
total_all = len(df_all)
monto_total = float(df_app["Presupuesto_Oficial_COP"].sum())

print("\n--- CONSOLIDADO FINAL CONVOCATORIAS SECOP 2026 ---")
print(f"Total Convocatorias Consultadas 2026: {total_all:,}")
print(f"Total Convocatorias Aplicables 2026: {total_app:,}")
print(f"Participación SOLA (Directa 2026): {sola_count:,}")
print(f"Participación EN CONVENIO (2026): {convenio_count:,}")
print(f"Monto Total Disponible: ${monto_total:,.0f} COP")

# Generate Workbook with exact formatting and logos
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
    "Objeto_Contractual", "Modalidad_Contratacion", "Presupuesto_Oficial_COP",
    "Fecha_Publicacion", "Fecha_Cierre", "UNSPSC", "Aplica_Institucion",
    "Indice_IO_IES", "Estrategia_Recomendada", "Justificacion_Requisitos_IES", "Enlace_SECOP_II"
]

headers_export = [
    "Categoría Entidad", "Código Proceso", "Entidad Convocante", "Municipio Ejecución",
    "Objeto Contractual", "Modalidad Contratación", "Presupuesto Oficial (COP)",
    "Fecha Publicación", "Fecha Cierre", "UNSPSC", "Dictamen RUP Institución",
    "Índice IO-IES", "Estrategia Recomendada", "Justificación RUP / Pliegos", "Enlace SECOP II"
]

# Sheet 1: Resumen RUP 2026
ws1 = wb.active
ws1.title = "Resumen RUP 2026"
ws1.views.sheetView[0].showGridLines = True

ws1["A1"] = "TECNOLÓGICA DEL ORIENTE — EVALUACIÓN RUP Y CONVOCATORIAS SECOP II 2026"
ws1["A1"].font = Font(name="Calibri", size=14, bold=True, color="0A2540")
ws1["A2"] = f"Filtro Exclusivo Vigencia 2026 | Corte: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
ws1["A2"].font = Font(name="Calibri", size=10, italic=True, color="595959")

# Category counts
m_trabajo_all = len(df_all[df_all["Categoria_Entidad"].str.contains("Trabajo", na=False)])
m_trabajo_sola = len(df_app[(df_app["Categoria_Entidad"].str.contains("Trabajo", na=False)) & (df_app["Aplica_Institucion"].str.contains("SOLA"))])
m_trabajo_conv = len(df_app[(df_app["Categoria_Entidad"].str.contains("Trabajo", na=False)) & (df_app["Aplica_Institucion"].str.contains("CONVENIO"))])
m_trabajo_monto = float(df_app[df_app["Categoria_Entidad"].str.contains("Trabajo", na=False)]["Presupuesto_Oficial_COP"].sum())

m_educ_all = len(df_all[df_all["Categoria_Entidad"].str.contains("Educación|MEN", na=False)])
m_educ_sola = len(df_app[(df_app["Categoria_Entidad"].str.contains("Educación|MEN", na=False)) & (df_app["Aplica_Institucion"].str.contains("SOLA"))])
m_educ_conv = len(df_app[(df_app["Categoria_Entidad"].str.contains("Educación|MEN", na=False)) & (df_app["Aplica_Institucion"].str.contains("CONVENIO"))])
m_educ_monto = float(df_app[df_app["Categoria_Entidad"].str.contains("Educación|MEN", na=False)]["Presupuesto_Oficial_COP"].sum())

icbf_all = len(df_all[df_all["Categoria_Entidad"].str.contains("ICBF|Bienestar", na=False)])
icbf_sola = len(df_app[(df_app["Categoria_Entidad"].str.contains("ICBF|Bienestar", na=False)) & (df_app["Aplica_Institucion"].str.contains("SOLA"))])
icbf_conv = len(df_app[(df_app["Categoria_Entidad"].str.contains("ICBF|Bienestar", na=False)) & (df_app["Aplica_Institucion"].str.contains("CONVENIO"))])
icbf_monto = float(df_app[df_app["Categoria_Entidad"].str.contains("ICBF|Bienestar", na=False)]["Presupuesto_Oficial_COP"].sum())

otras_all = total_all - (m_trabajo_all + m_educ_all + icbf_all)
otras_sola = sola_count - (m_trabajo_sola + m_educ_sola + icbf_sola)
otras_conv = convenio_count - (m_trabajo_conv + m_educ_conv + icbf_conv)
otras_monto = monto_total - (m_trabajo_monto + m_educ_monto + icbf_monto)

kpi_summary = [
    ["Categoría Entidad", "Procesos Publicados 2026", "Aplica SOLA (Directa)", "Aplica EN CONVENIO", "Monto Total Disponible (COP)"],
    ["1. Ministerio del Trabajo (2026)", m_trabajo_all, m_trabajo_sola, m_trabajo_conv, m_trabajo_monto],
    ["2. Ministerio de Educación Nacional (2026)", m_educ_all, m_educ_sola, m_educ_conv, m_educ_monto],
    ["3. ICBF (Bienestar Familiar 2026)", icbf_all, icbf_sola, icbf_conv, icbf_monto],
    ["4. Otras Entidades Públicas & Alcaldías (2026)", otras_all, otras_sola, otras_conv, otras_monto],
    ["TOTAL GENERAL 2026", total_all, sola_count, convenio_count, monto_total]
]

for r_idx, row_vals in enumerate(kpi_summary, start=5):
    for c_idx, val in enumerate(row_vals, start=1):
        cell = ws1.cell(row=r_idx, column=c_idx, value=val)
        if r_idx == 5:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
        elif r_idx == 10:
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
    aplica_val = str(row[10].value)
    if "SOLA" in aplica_val:
        fill_color = "E2EFDA" # Light Green
        text_color = "375623"
    else:
        fill_color = "FFF2CC" # Light Orange/Yellow
        text_color = "7F6000"
        
    row[10].fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type="solid")
    row[10].font = Font(bold=True, color=text_color)
    try:
        row[6].number_format = "$#,##0"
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
        row[6].number_format = "$#,##0"
    except:
        pass
    for cell in row:
        cell.border = thin_border
        cell.alignment = Alignment(vertical="top")

col_widths = {
    'A': 25, 'B': 18, 'C': 32, 'D': 22, 'E': 45,
    'F': 22, 'G': 18, 'H': 14, 'I': 14, 'J': 14,
    'K': 32, 'L': 12, 'M': 32, 'N': 45, 'O': 45
}
for ws in [ws1, ws2, ws3]:
    for col_letter, width in col_widths.items():
        if col_letter in ws.column_dimensions:
            ws.column_dimensions[col_letter].width = width

wb.save(EXCEL_SALIDA)
print(f"\nÉXITO: Archivo Excel guardado correctamente como '{EXCEL_SALIDA}'")

# Save summary json
summary_data = {
    "totales_2026": total_all,
    "aplicables_2026": total_app,
    "sola_count": sola_count,
    "convenio_count": convenio_count,
    "monto_total": monto_total
}

with open(JSON_SALIDA, "w", encoding="utf-8") as f:
    json.dump(summary_data, f, indent=2)

print(f"Resumen JSON guardado en '{JSON_SALIDA}'")
