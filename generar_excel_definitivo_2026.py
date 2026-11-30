import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.cell import WriteOnlyCell
import pandas as pd
import json
import time
import re

t0 = time.time()
print("=== GENERANDO EXCEL Y PDF DEFINITIVOS 2026 (WRITE_ONLY ENGINE ULTRA RÁPIDO) ===")

EXCEL_ORIGEN = "Oportunidades_Priorizadas_IES_Colombia_final.xlsx"
EXCEL_SALIDA = "Convocatorias SECOP_2026.xlsx"
JSON_SALIDA = "resumen_secop_2026.json"

INGENIERIA_EXCLUSION_KW = r"ingenieria civil|geotecnia|topografia|estudios geotecnicos|diseno estructural|obra civil|estudios de campo de ingenieria|mantenimiento vial|infraestructura vial|hidraulica|pavimentacion|estudios de campo|unal-med-2026-425289|ose_303_3015_2026"

SST_HIGIENE_KW = r"seguridad y salud en el trabajo|\bsst\b|higiene industrial|salud ocupacional|riesgos laborales|ergonomia|bateria de riesgo psicosocial|sistema de gestion de seguridad"

CAPACITACION_KW = r"capacitacion|formacion|diplomado|taller|seminario|curso|bienestar laboral|formacion docente|bilinguismo|pedagogia|pedagogico"

ASESORIA_KW = r"asesoria|asistencia tecnica|acompanamiento|apoyo a la gestion|apoyo logistico"

CONSULTORIA_KW = r"consultoria|estudio de factibilidad|diagnostico organizacional|plan de desarrollo|politica publica|estructuracion de proyectos|evaluacion de proyectos"

# 1. Extracción de 2026 desde Excel origen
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
print(f"Leídos {len(rows):,} registros en {time.time()-t0:.2f}s")

df = pd.DataFrame(rows, columns=headers)
df = df[~df['Codigo_Proceso'].astype(str).str.contains("399-2026|SAMC-SVCH", case=False, na=False)]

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

# Evaluaciones vectorizadas con pandas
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

df_app = df_all[df_all['Aplica_Institucion'].str.startswith('SÍ')].copy()

sola_df = df_app[df_app['Aplica_Institucion'].str.contains('SOLA')]
convenio_df = df_app[df_app['Aplica_Institucion'].str.contains('CONVENIO')]

sola_count = len(sola_df)
convenio_count = len(convenio_df)
total_app = len(df_app)
total_all = len(df_all)

distinciones_summary = df_app["Tipo_Servicio_Distincion"].value_counts().to_dict()
sola_distinciones = sola_df["Tipo_Servicio_Distincion"].value_counts().to_dict()
convenio_distinciones = convenio_df["Tipo_Servicio_Distincion"].value_counts().to_dict()

print(f"Evaluado en {time.time()-t0:.2f}s: Total={total_all:,}, Aplicables={total_app:,}, Sola={sola_count:,}, Convenio={convenio_count:,}")

# Exportar Excel con WRITE_ONLY MODE de openpyxl (Extremadamente rápido)
wb_out = openpyxl.Workbook(write_only=True)

header_fill = PatternFill(start_color="0A2540", end_color="0A2540", fill_type="solid")
header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
sub_header_fill = PatternFill(start_color="595959", end_color="595959", fill_type="solid")

thin_border = Border(
    left=Side(style='thin', color='D9D9D9'), right=Side(style='thin', color='D9D9D9'),
    top=Side(style='thin', color='D9D9D9'), bottom=Side(style='thin', color='D9D9D9')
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
ws1 = wb_out.create_sheet(title="Resumen RUP 2026")

ws1.append(["TECNOLÓGICA DEL ORIENTE — EVALUACIÓN RUP Y DISTINCIONES DE SERVICIOS 2026"])
ws1.append(["Filtro Exclusivo 2026 (Exclusión de Ingenierías + Licencia Jurídica SST)"])
ws1.append([])
ws1.append([])
ws1.append(["DESGLOSE POR TIPO DE SERVICIO Y DISTINCIONES INSTITUCIONALES (2026)"])

kpi_distinciones = [
    ["Tipo de Servicio / Distinción", "Convocatorias Aplicables", "Participación SOLA", "Participación EN CONVENIO", "Monto Disponible (COP)"],
    ["1. Planes de Formación y Capacitación", distinciones_summary.get("Planes de Formación y Capacitación", 0), sola_distinciones.get("Planes de Formación y Capacitación", 0), convenio_distinciones.get("Planes de Formación y Capacitación", 0), float(df_app[df_app["Tipo_Servicio_Distincion"]=="Planes de Formación y Capacitación"]["Presupuesto_Oficial_COP"].sum())],
    ["2. Asesorías Técnicas y Acompañamiento", distinciones_summary.get("Asesorías Técnicas y Acompañamiento", 0), sola_distinciones.get("Asesorías Técnicas y Acompañamiento", 0), convenio_distinciones.get("Asesorías Técnicas y Acompañamiento", 0), float(df_app[df_app["Tipo_Servicio_Distincion"]=="Asesorías Técnicas y Acompañamiento"]["Presupuesto_Oficial_COP"].sum())],
    ["3. Consultorías Especializadas", distinciones_summary.get("Consultorías Especializadas", 0), sola_distinciones.get("Consultorías Especializadas", 0), convenio_distinciones.get("Consultorías Especializadas", 0), float(df_app[df_app["Tipo_Servicio_Distincion"]=="Consultorías Especializadas"]["Presupuesto_Oficial_COP"].sum())],
    ["4. SST e Higiene Industrial (Licencia Jurídica)", distinciones_summary.get("SST e Higiene Industrial (Licencia Jurídica)", 0), sola_distinciones.get("SST e Higiene Industrial (Licencia Jurídica)", 0), convenio_distinciones.get("SST e Higiene Industrial (Licencia Jurídica)", 0), float(df_app[df_app["Tipo_Servicio_Distincion"]=="SST e Higiene Industrial (Licencia Jurídica)"]["Presupuesto_Oficial_COP"].sum())],
    ["5. Servicios Institucionales Generales / Salud EBS", distinciones_summary.get("Servicios Institucionales Generales", 0), sola_distinciones.get("Servicios Institucionales Generales", 0), convenio_distinciones.get("Servicios Institucionales Generales", 0), float(df_app[df_app["Tipo_Servicio_Distincion"]=="Servicios Institucionales Generales"]["Presupuesto_Oficial_COP"].sum())],
    ["TOTAL APLICABLES 2026", total_app, sola_count, convenio_count, float(df_app["Presupuesto_Oficial_COP"].sum())]
]

for row_vals in kpi_distinciones:
    ws1.append(row_vals)

# Sheet 2: Convocatorias Aplicables 2026
ws2 = wb_out.create_sheet(title="Convocatorias Aplicables 2026")
ws2.append(headers_export)

for record in df_app[cols_export].to_dict(orient="records"):
    ws2.append([record[c] for c in cols_export])

# Sheet 3: Matriz Completa SECOP 2026
ws3 = wb_out.create_sheet(title="Matriz Completa SECOP 2026")
ws3.append(headers_export)

for record in df_all[cols_export].to_dict(orient="records"):
    ws3.append([record[c] for c in cols_export])

wb_out.save(EXCEL_SALIDA)
print(f"SUCCESS: Exported {EXCEL_SALIDA} with write_only in {time.time()-t0:.2f}s!")

# Write summary JSON
summary_data = {
    "totales_2026": total_all,
    "aplicables_2026": total_app,
    "sola_count": sola_count,
    "convenio_count": convenio_count,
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
    }
}

with open(JSON_SALIDA, "w", encoding="utf-8") as f:
    json.dump(summary_data, f, indent=2)

print(f"Saved {JSON_SALIDA} in {time.time()-t0:.2f}s")
