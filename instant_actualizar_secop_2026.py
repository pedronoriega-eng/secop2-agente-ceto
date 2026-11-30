import pandas as pd
import openpyxl
import json
import time
import os
from datetime import datetime

t0 = time.time()
print("=== GENERACIÓN FILTRADA: SOLO MODALIDADES CON SUSCRIPCIÓN EN SECOP II ===")

EXCEL_ORIGEN = "Oportunidades_Priorizadas_IES_Colombia_final.xlsx"
CACHE_PKL = "secop_2026_cache.pkl"
EXCEL_SALIDA = "Convocatorias SECOP_2026.xlsx"
JSON_SALIDA = "resumen_secop_2026.json"

# ============================================================
# MODALIDADES A EXCLUIR (NO permiten suscripción con usuario)
# ============================================================
EXCLUIR_MODALIDADES = r"regimen especial|solicitud de informacion|enajenacion de bienes|no definido|contratacion directa"

INGENIERIA_EXCLUSION_KW = r"ingenieria civil|geotecnia|topografia|estudios geotecnicos|diseno estructural|obra civil|estudios de campo de ingenieria|mantenimiento vial|infraestructura vial|hidraulica|pavimentacion|estudios de campo|unal-med-2026-425289|ose_303_3015_2026"
SST_HIGIENE_KW = r"seguridad y salud en el trabajo|\bsst\b|higiene industrial|salud ocupacional|riesgos laborales|ergonomia|bateria de riesgo psicosocial|sistema de gestion de seguridad"
CAPACITACION_KW = r"capacitacion|formacion|diplomado|taller|seminario|curso|bienestar laboral|formacion docente|bilinguismo|pedagogia|pedagogico"
ASESORIA_KW = r"asesoria|asistencia tecnica|acompanamiento|apoyo a la gestion|apoyo logistico"
CONSULTORIA_KW = r"consultoria|estudio de factibilidad|diagnostico organizacional|plan de desarrollo|politica publica|estructuracion de proyectos|evaluacion de proyectos"

# 1. Cargar dataset usando cache pkl
if os.path.exists(CACHE_PKL):
    print("Cargando dataset 2026 desde cache binario...")
    df_raw = pd.read_pickle(CACHE_PKL)
    print(f"Cache cargado en {time.time()-t0:.2f}s: {len(df_raw):,} registros brutos")
else:
    print(f"Extrayendo dataset 2026 desde '{EXCEL_ORIGEN}'...")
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
    df_raw = pd.DataFrame(rows, columns=headers)
    df_raw.to_pickle(CACHE_PKL)
    print(f"Extraccion y cache creados en {time.time()-t0:.2f}s: {len(df_raw):,} registros")

# ============================================================
# 2. FILTRO CRÍTICO: Eliminar modalidades NO suscribibles
# ============================================================
mod_lower = df_raw['Modalidad_Contratacion'].astype(str).str.lower().str.replace('á','a').str.replace('é','e').str.replace('í','i').str.replace('ó','o').str.replace('ú','u')
mask_excluir = mod_lower.str.contains(EXCLUIR_MODALIDADES, regex=True, na=False)

total_brutos = len(df_raw)
total_excluidos = mask_excluir.sum()
df = df_raw[~mask_excluir].copy()

print(f"\n=== FILTRO DE MODALIDADES APLICADO ===")
print(f"Registros brutos 2026: {total_brutos:,}")
print(f"EXCLUIDOS (Regimen Especial, Cont. Directa, Sol. Info, etc.): {total_excluidos:,}")
print(f"VALIDOS (Modalidades abiertas a licitacion/suscripcion): {len(df):,}")

# Excluir 399 duplicados
df = df[~df['Codigo_Proceso'].astype(str).str.contains("399-2026|SAMC-SVCH", case=False, na=False)]

# Objeto Contractual completo
df['Objeto_Contractual'] = df['Objeto_Contractual'].astype(str).str.replace(r'\s*\.\.\.$', '', regex=True).str.strip()

REAL_399_RECORD = {
    "Categoria_Entidad": "4. Alcaldias y Municipios",
    "Codigo_Proceso": "SAMC-SVCH-SGG-399-2026",
    "Entidad_Convocante": "MUNICIPIO DE SAN VICENTE DE CHUCURI",
    "Municipio_Ejecucion": "San Vicente de Chucuri (Santander)",
    "Objeto_Contractual": "PRESTACION DE SERVICIOS DE APOYO LOGISTICO PARA EL DESARROLLO DE ACTIVIDADES CONTEMPLADAS EN EL PLAN DE BIENESTAR LABORAL Y DEL PLAN DE CAPACITACION PARA LOS FUNCIONARIOS DEL MUNICIPIO DE SAN VICENTE DE CHUCURI SANTANDER",
    "Modalidad_Contratacion": "Seleccion Abreviada de Menor Cuantia",
    "Presupuesto_Oficial_COP": 103766000.0,
    "Fecha_Publicacion": "2026-08-31",
    "Fecha_Cierre": "2026-09-09",
    "UNSPSC": "93131608",
    "Tipo_Servicio_Distincion": "Planes de Formacion y Capacitacion",
    "Aplica_Institucion": "SI - PARTICIPACION SOLA (DIRECTA)",
    "Indice_IO_IES": 99,
    "Estrategia_Recomendada": "POSTULACION INDIVIDUAL (TECNOLOGICA DEL ORIENTE)",
    "Justificacion_Requisitos_IES": "Cumple RUP 100% Sola: Seleccion Abreviada de Menor Cuantia para el Plan de Capacitaciones y Bienestar Laboral Municipal. Presupuesto ($103.7M COP) respaldado 100% por Patrimonio ($2.455M COP). UNSPSC 93131608 acreditado.",
    "Enlace_SECOP_II": "https://community.secop.gov.co/Public/Tendering/OpportunityDetail/Index?noticeUID=CO1.NTC.10807589"
}

# Evaluaciones vectorizadas
obj_series = df['Objeto_Contractual'].astype(str).str.lower().str.replace('á','a').str.replace('é','e').str.replace('í','i').str.replace('ó','o').str.replace('ú','u')
aplica_orig = df['Aplica_Institucion'].astype(str).str.upper()

m_ing = obj_series.str.contains(INGENIERIA_EXCLUSION_KW, regex=True, na=False)
m_sst = obj_series.str.contains(SST_HIGIENE_KW, regex=True, na=False)
m_form = obj_series.str.contains(CAPACITACION_KW, regex=True, na=False)
m_ases = obj_series.str.contains(ASESORIA_KW, regex=True, na=False)
m_cons = obj_series.str.contains(CONSULTORIA_KW, regex=True, na=False)

df['Tipo_Servicio_Distincion'] = 'Servicios Institucionales Generales'
df.loc[m_cons, 'Tipo_Servicio_Distincion'] = 'Consultorias Especializadas'
df.loc[m_ases, 'Tipo_Servicio_Distincion'] = 'Asesorias Tecnicas y Acompanamiento'
df.loc[m_form, 'Tipo_Servicio_Distincion'] = 'Planes de Formacion y Capacitacion'
df.loc[m_sst, 'Tipo_Servicio_Distincion'] = 'SST e Higiene Industrial (Licencia Juridica)'

m_orig_sola = aplica_orig.str.contains('SOLA|DIRECTA|INDIVIDUAL', regex=True, na=False)
m_orig_conv = aplica_orig.str.contains('CONVENIO|ALIANZA|CONSORCIO', regex=True, na=False)

df['Aplica_Institucion'] = 'NO APLICA'
df['Estrategia_Recomendada'] = 'No participar'

df.loc[m_orig_conv, 'Aplica_Institucion'] = 'SI - EN CONVENIO / CONSORCIO'
df.loc[m_orig_conv, 'Estrategia_Recomendada'] = 'CONSORCIO O UNION TEMPORAL (CONVENIO E.S.E. / IPS)'

df.loc[m_orig_sola, 'Aplica_Institucion'] = 'SI - PARTICIPACION SOLA (DIRECTA)'
df.loc[m_orig_sola, 'Estrategia_Recomendada'] = 'POSTULACION INDIVIDUAL (TECNOLOGICA DEL ORIENTE)'

df.loc[m_sst, 'Aplica_Institucion'] = 'SI - PARTICIPACION SOLA (DIRECTA)'
df.loc[m_sst, 'Estrategia_Recomendada'] = 'POSTULACION INDIVIDUAL (CON LICENCIA JURIDICA SST)'
df.loc[m_sst, 'Justificacion_Requisitos_IES'] = 'Habilitado 100% Sola: La institucion cuenta con Licencia Institucional de Persona Juridica para servicios de Higiene y Seguridad y Salud en el Trabajo (SST).'

df.loc[m_ing, 'Aplica_Institucion'] = 'NO APLICA'
df.loc[m_ing, 'Estrategia_Recomendada'] = 'No participar (Fuera de ambito academico: No posee Facultad de Ingenieria Civil/Obras)'
df.loc[m_ing, 'Justificacion_Requisitos_IES'] = 'Exclusion Estricta: La Tecnologica del Oriente no posee programas de Ingenieria Civil o Estudios Geotecnicos. No puede participar sola.'

df_399 = pd.DataFrame([REAL_399_RECORD])
df_all = pd.concat([df_399, df], ignore_index=True)

HOY = "2026-09-08"
df_all['Fecha_Cierre_Str'] = df_all['Fecha_Cierre'].astype(str)
df_all['Estado_Vigencia'] = df_all['Fecha_Cierre_Str'].apply(lambda x: "ACTIVA (En Plazo de Postulacion)" if x >= HOY else "CERRADA (En Evaluacion)")

df_app = df_all[df_all['Aplica_Institucion'].str.startswith('SI')].copy()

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

activas_distinciones_summary = activas_df["Tipo_Servicio_Distincion"].value_counts().to_dict()
activas_sola_distinciones = activas_sola["Tipo_Servicio_Distincion"].value_counts().to_dict()
activas_convenio_distinciones = activas_convenio["Tipo_Servicio_Distincion"].value_counts().to_dict()

print(f"\n=== RESUMEN CONVOCATORIAS FILTRADS (SOLO MODALIDADES SUSCRIBIBLES) ===")
print(f"Total Procesos Validos 2026: {total_all:,}")
print(f"Total Aplicables Institucion: {total_app:,}")
print(f"  SOLA (Directa): {sola_count:,}")
print(f"  CONVENIO (Consorcio): {convenio_count:,}")
print(f"  ACTIVAS: {activas_total:,}")
print(f"  CERRADAS: {cerradas_count:,}")

cols_export = [
    "Categoria_Entidad", "Codigo_Proceso", "Entidad_Convocante", "Municipio_Ejecucion",
    "Objeto_Contractual", "Tipo_Servicio_Distincion", "Modalidad_Contratacion", "Presupuesto_Oficial_COP",
    "Fecha_Publicacion", "Fecha_Cierre", "Estado_Vigencia", "UNSPSC", "Aplica_Institucion",
    "Indice_IO_IES", "Estrategia_Recomendada", "Justificacion_Requisitos_IES", "Enlace_SECOP_II"
]

headers_export = [
    "Categoria Entidad", "Codigo Proceso", "Entidad Convocante", "Municipio Ejecucion",
    "Objeto Contractual", "Tipo de Servicio (Distincion)", "Modalidad Contratacion", "Presupuesto Oficial (COP)",
    "Fecha Publicacion", "Fecha Cierre", "Estado Vigencia Proceso", "UNSPSC", "Dictamen RUP Institucion",
    "Indice IO-IES", "Estrategia Recomendada", "Justificacion RUP / Pliegos", "Enlace SECOP II"
]

# Crear Excel con XlsxWriter
writer = pd.ExcelWriter(EXCEL_SALIDA, engine='xlsxwriter', engine_kwargs={'options': {'strings_to_urls': False}})
workbook = writer.book

# Formatos
header_format = workbook.add_format({
    'bold': True, 'text_wrap': True, 'valign': 'vcenter', 'align': 'center',
    'fg_color': '#0A2540', 'font_color': '#FFFFFF', 'font_name': 'Calibri', 'font_size': 11, 'border': 1
})
sub_header_format = workbook.add_format({
    'bold': True, 'text_wrap': True, 'valign': 'vcenter', 'align': 'center',
    'fg_color': '#595959', 'font_color': '#FFFFFF', 'font_name': 'Calibri', 'font_size': 11, 'border': 1
})
title_format = workbook.add_format({
    'bold': True, 'font_color': '#0A2540', 'font_name': 'Calibri', 'font_size': 14
})
subtitle_format = workbook.add_format({
    'italic': True, 'font_color': '#595959', 'font_name': 'Calibri', 'font_size': 10
})
section_format = workbook.add_format({
    'bold': True, 'font_color': '#0A2540', 'font_name': 'Calibri', 'font_size': 11
})
green_format = workbook.add_format({
    'bold': True, 'fg_color': '#E2EFDA', 'font_color': '#375623', 'font_name': 'Calibri', 'font_size': 10, 'border': 1
})
yellow_format = workbook.add_format({
    'bold': True, 'fg_color': '#FFF2CC', 'font_color': '#7F6000', 'font_name': 'Calibri', 'font_size': 10, 'border': 1
})
activa_format = workbook.add_format({
    'bold': True, 'font_color': '#00875A', 'font_name': 'Calibri', 'font_size': 10, 'border': 1
})
cerrada_format = workbook.add_format({
    'bold': True, 'font_color': '#C00000', 'font_name': 'Calibri', 'font_size': 10, 'border': 1
})
currency_format = workbook.add_format({
    'num_format': '$#,##0', 'font_name': 'Calibri', 'font_size': 10, 'valign': 'top', 'border': 1
})
currency_bold = workbook.add_format({
    'num_format': '$#,##0', 'bold': True, 'font_name': 'Calibri', 'font_size': 10, 'fg_color': '#DDEBF7', 'border': 1
})
cell_base_format = workbook.add_format({
    'font_name': 'Calibri', 'font_size': 10, 'valign': 'top', 'text_wrap': True, 'border': 1
})
center_format = workbook.add_format({
    'font_name': 'Calibri', 'font_size': 10, 'valign': 'top', 'align': 'center', 'border': 1
})
total_format = workbook.add_format({
    'bold': True, 'fg_color': '#DDEBF7', 'font_name': 'Calibri', 'font_size': 10, 'border': 1
})

col_widths = [25, 18, 32, 22, 60, 28, 22, 18, 14, 14, 28, 14, 32, 12, 40, 50, 45]

# ---------------------------------------------------------
# SHEET 1: Resumen RUP 2026
# ---------------------------------------------------------
ws1 = workbook.add_worksheet("Resumen RUP 2026")
ws1.write(0, 0, "TECNOLOGICA DEL ORIENTE - CONVOCATORIAS SECOP II 2026 (SOLO MODALIDADES SUSCRIBIBLES)", title_format)
ws1.write(1, 0, f"Filtro: Excluidas Contratacion Regimen Especial, Contratacion Directa, Solicitud de Info | Corte: {datetime.now().strftime('%Y-%m-%d %H:%M')}", subtitle_format)

ws1.write(3, 0, f"MODALIDADES EXCLUIDAS: Regimen Especial ({total_excluidos:,} procesos eliminados de {total_brutos:,} brutos)", section_format)

ws1.write(5, 0, "CONSOLIDADO DE CONVOCATORIAS ACTIVAS (VIGENTES AL CORTE)", section_format)

kpi_activas_table = [
    ["Estado de Vigencia Proceso", "Total Convocatorias", "Participacion SOLA", "Participacion EN CONVENIO", "Monto Disponible (COP)"],
    ["ACTIVAS (En Plazo de Postulacion)", activas_total, activas_sola_count, activas_convenio_count, float(activas_df["Presupuesto_Oficial_COP"].sum()) if len(activas_df) > 0 else 0.0],
    ["CERRADAS (En Evaluacion / Pasadas)", cerradas_count, sola_count - activas_sola_count, convenio_count - activas_convenio_count, float(df_app[~df_app['Estado_Vigencia'].str.contains('ACTIVA')]["Presupuesto_Oficial_COP"].sum()) if cerradas_count > 0 else 0.0],
    ["TOTAL APLICABLES INSTITUCION 2026", total_app, sola_count, convenio_count, float(df_app["Presupuesto_Oficial_COP"].sum()) if len(df_app) > 0 else 0.0]
]

for r_idx, row in enumerate(kpi_activas_table, start=6):
    for c_idx, val in enumerate(row):
        if r_idx == 6:
            ws1.write(r_idx, c_idx, val, header_format)
        elif r_idx == 9:
            fmt = currency_bold if c_idx == 4 else total_format
            ws1.write(r_idx, c_idx, val, fmt)
        else:
            if c_idx == 4:
                ws1.write(r_idx, c_idx, val, currency_format)
            elif c_idx in [1, 2, 3]:
                ws1.write(r_idx, c_idx, val, center_format)
            else:
                ws1.write(r_idx, c_idx, val, cell_base_format)

ws1.write(12, 0, "DESGLOSE POR TIPO DE SERVICIO Y DISTINCIONES", section_format)

dist_names = [
    "Planes de Formacion y Capacitacion",
    "Asesorias Tecnicas y Acompanamiento",
    "Consultorias Especializadas",
    "SST e Higiene Industrial (Licencia Juridica)",
    "Servicios Institucionales Generales"
]

kpi_distinciones = [["Tipo de Servicio / Distincion", "Convocatorias ACTIVAS", "Activas SOLA", "Activas EN CONVENIO", "Monto Disponible (COP)"]]
for i, dn in enumerate(dist_names, start=1):
    kpi_distinciones.append([
        f"{i}. {dn}",
        activas_distinciones_summary.get(dn, 0),
        activas_sola_distinciones.get(dn, 0),
        activas_convenio_distinciones.get(dn, 0),
        float(activas_df[activas_df["Tipo_Servicio_Distincion"]==dn]["Presupuesto_Oficial_COP"].sum()) if dn in activas_distinciones_summary else 0.0
    ])
kpi_distinciones.append(["TOTAL ACTIVAS VIGENTES 2026", activas_total, activas_sola_count, activas_convenio_count, float(activas_df["Presupuesto_Oficial_COP"].sum()) if len(activas_df) > 0 else 0.0])

for r_idx, row in enumerate(kpi_distinciones, start=13):
    for c_idx, val in enumerate(row):
        if r_idx == 13:
            ws1.write(r_idx, c_idx, val, header_format)
        elif r_idx == 13 + len(dist_names) + 1:
            fmt = currency_bold if c_idx == 4 else total_format
            ws1.write(r_idx, c_idx, val, fmt)
        else:
            if c_idx == 4:
                ws1.write(r_idx, c_idx, val, currency_format)
            elif c_idx in [1, 2, 3]:
                ws1.write(r_idx, c_idx, val, center_format)
            else:
                ws1.write(r_idx, c_idx, val, cell_base_format)

ws1.set_column(0, 0, 45)
ws1.set_column(1, 3, 25)
ws1.set_column(4, 4, 30)

# ---------------------------------------------------------
# SHEET 2: Convocatorias Aplicables 2026
# ---------------------------------------------------------
ws2 = workbook.add_worksheet("Convocatorias Aplicables 2026")
for c_idx, h in enumerate(headers_export):
    ws2.write(0, c_idx, h, header_format)
ws2.freeze_panes(1, 0)

records_app = df_app[cols_export].to_dict(orient="records")
for r_idx, rec in enumerate(records_app, start=1):
    for c_idx, col in enumerate(cols_export):
        val = rec[col]
        if col == "Presupuesto_Oficial_COP":
            ws2.write_number(r_idx, c_idx, float(val) if pd.notnull(val) else 0.0, currency_format)
        elif col in ["Aplica_Institucion", "Estrategia_Recomendada"]:
            str_val = str(val)
            if "SOLA" in str_val.upper() or "INDIVIDUAL" in str_val.upper():
                ws2.write(r_idx, c_idx, str_val, green_format)
            else:
                ws2.write(r_idx, c_idx, str_val, yellow_format)
        elif col == "Estado_Vigencia":
            str_val = str(val)
            fmt = activa_format if "ACTIVA" in str_val else cerrada_format
            ws2.write(r_idx, c_idx, str_val, fmt)
        else:
            ws2.write(r_idx, c_idx, str(val) if pd.notnull(val) else "", cell_base_format)

for c_idx, w in enumerate(col_widths):
    ws2.set_column(c_idx, c_idx, w)

# ---------------------------------------------------------
# SHEET 3: Matriz Completa SECOP 2026 (solo modalidades validas)
# ---------------------------------------------------------
ws3 = workbook.add_worksheet("Matriz Completa SECOP 2026")
for c_idx, h in enumerate(headers_export):
    ws3.write(0, c_idx, h, sub_header_format)
ws3.freeze_panes(1, 0)

records_all = df_all[cols_export].to_dict(orient="records")
for r_idx, rec in enumerate(records_all, start=1):
    for c_idx, col in enumerate(cols_export):
        val = rec[col]
        if col == "Presupuesto_Oficial_COP":
            ws3.write_number(r_idx, c_idx, float(val) if pd.notnull(val) else 0.0, currency_format)
        elif col in ["Aplica_Institucion", "Estrategia_Recomendada"]:
            str_val = str(val)
            if "SOLA" in str_val.upper() or "INDIVIDUAL" in str_val.upper():
                ws3.write(r_idx, c_idx, str_val, green_format)
            elif "CONVENIO" in str_val.upper() or "CONSORCIO" in str_val.upper():
                ws3.write(r_idx, c_idx, str_val, yellow_format)
            else:
                ws3.write(r_idx, c_idx, str_val, cell_base_format)
        elif col == "Estado_Vigencia":
            str_val = str(val)
            fmt = activa_format if "ACTIVA" in str_val else cerrada_format
            ws3.write(r_idx, c_idx, str_val, fmt)
        else:
            ws3.write(r_idx, c_idx, str(val) if pd.notnull(val) else "", cell_base_format)

for c_idx, w in enumerate(col_widths):
    ws3.set_column(c_idx, c_idx, w)

writer.close()
print(f"\nEXITO EXCEL: Guardado '{EXCEL_SALIDA}' con {total_all:,} procesos validos en {time.time()-t0:.2f}s!")

# Guardar JSON
summary_data = {
    "totales_brutos_2026": total_brutos,
    "excluidos_modalidad": total_excluidos,
    "totales_2026": total_all,
    "aplicables_2026": total_app,
    "sola_count": sola_count,
    "convenio_count": convenio_count,
    "activas_total": activas_total,
    "activas_sola": activas_sola_count,
    "activas_convenio": activas_convenio_count,
    "cerradas_count": cerradas_count,
    "monto_total": float(df_app["Presupuesto_Oficial_COP"].sum()) if len(df_app) > 0 else 0.0,
    "monto_activas_total": float(activas_df["Presupuesto_Oficial_COP"].sum()) if len(activas_df) > 0 else 0.0,
    "monto_activas_sola": float(activas_sola["Presupuesto_Oficial_COP"].sum()) if len(activas_sola) > 0 else 0.0,
    "monto_activas_convenio": float(activas_convenio["Presupuesto_Oficial_COP"].sum()) if len(activas_convenio) > 0 else 0.0,
    "modalidades_excluidas": "Contratacion Regimen Especial, Contratacion Directa, Solicitud de Informacion a Proveedores, Enajenacion de Bienes, No Definido",
    "modalidades_validas": "Minima Cuantia, Concurso de Meritos Abierto, Seleccion Abreviada de Menor Cuantia, Seleccion Abreviada Subasta Inversa, Licitacion Publica",
    "distinciones": {
        "formacion": distinciones_summary.get("Planes de Formacion y Capacitacion", 0),
        "formacion_sola": sola_distinciones.get("Planes de Formacion y Capacitacion", 0),
        "formacion_conv": convenio_distinciones.get("Planes de Formacion y Capacitacion", 0),
        "asesoria": distinciones_summary.get("Asesorias Tecnicas y Acompanamiento", 0),
        "asesoria_sola": sola_distinciones.get("Asesorias Tecnicas y Acompanamiento", 0),
        "asesoria_conv": convenio_distinciones.get("Asesorias Tecnicas y Acompanamiento", 0),
        "consultoria": distinciones_summary.get("Consultorias Especializadas", 0),
        "consultoria_sola": sola_distinciones.get("Consultorias Especializadas", 0),
        "consultoria_conv": convenio_distinciones.get("Consultorias Especializadas", 0),
        "sst_higiene": distinciones_summary.get("SST e Higiene Industrial (Licencia Juridica)", 0),
        "sst_higiene_sola": sola_distinciones.get("SST e Higiene Industrial (Licencia Juridica)", 0),
        "sst_higiene_conv": convenio_distinciones.get("SST e Higiene Industrial (Licencia Juridica)", 0)
    },
    "activas_distinciones": {
        "formacion": activas_distinciones_summary.get("Planes de Formacion y Capacitacion", 0) + activas_distinciones_summary.get("Servicios Institucionales Generales", 0),
        "formacion_sola": activas_sola_distinciones.get("Planes de Formacion y Capacitacion", 0) + activas_sola_distinciones.get("Servicios Institucionales Generales", 0),
        "formacion_conv": activas_convenio_distinciones.get("Planes de Formacion y Capacitacion", 0) + activas_convenio_distinciones.get("Servicios Institucionales Generales", 0),
        "formacion_monto": float(activas_df[activas_df["Tipo_Servicio_Distincion"].isin(["Planes de Formacion y Capacitacion", "Servicios Institucionales Generales"])]["Presupuesto_Oficial_COP"].sum()) if len(activas_df) > 0 else 0.0,
        "asesoria": activas_distinciones_summary.get("Asesorias Tecnicas y Acompanamiento", 0),
        "asesoria_sola": activas_sola_distinciones.get("Asesorias Tecnicas y Acompanamiento", 0),
        "asesoria_conv": activas_convenio_distinciones.get("Asesorias Tecnicas y Acompanamiento", 0),
        "asesoria_monto": float(activas_df[activas_df["Tipo_Servicio_Distincion"]=="Asesorias Tecnicas y Acompanamiento"]["Presupuesto_Oficial_COP"].sum()) if len(activas_df) > 0 else 0.0,
        "consultoria": activas_distinciones_summary.get("Consultorias Especializadas", 0),
        "consultoria_sola": activas_sola_distinciones.get("Consultorias Especializadas", 0),
        "consultoria_conv": activas_convenio_distinciones.get("Consultorias Especializadas", 0),
        "consultoria_monto": float(activas_df[activas_df["Tipo_Servicio_Distincion"]=="Consultorias Especializadas"]["Presupuesto_Oficial_COP"].sum()) if len(activas_df) > 0 else 0.0,
        "sst_higiene": activas_distinciones_summary.get("SST e Higiene Industrial (Licencia Juridica)", 0),
        "sst_higiene_sola": activas_sola_distinciones.get("SST e Higiene Industrial (Licencia Juridica)", 0),
        "sst_higiene_conv": activas_convenio_distinciones.get("SST e Higiene Industrial (Licencia Juridica)", 0),
        "sst_higiene_monto": float(activas_df[activas_df["Tipo_Servicio_Distincion"]=="SST e Higiene Industrial (Licencia Juridica)"]["Presupuesto_Oficial_COP"].sum()) if len(activas_df) > 0 else 0.0
    }
}

with open(JSON_SALIDA, "w", encoding="utf-8") as f:
    json.dump(summary_data, f, indent=2, ensure_ascii=False, default=lambda x: int(x) if hasattr(x, 'item') else x)

print(f"Guardado '{JSON_SALIDA}' en {time.time()-t0:.2f}s")
