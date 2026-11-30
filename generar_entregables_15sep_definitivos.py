import pandas as pd
import openpyxl
import json
import time
import os
import requests
from datetime import datetime

print("=== GENERACIÓN DEFINITIVA SECOP II — CORTE 15 DE SEPTIEMBRE DE 2026 ===")

CACHE_PKL = "secop_2026_cache.pkl"
EXCEL_SALIDA = "Convocatorias SECOP_2026.xlsx"
JSON_SALIDA = "resumen_secop_2026.json"
CONTEXT_JSON = "PROJECT_CONTEXT.json"
HOY = "2026-09-15"

# 1. Cargar cache binario base (218,760 registros brutos 2026)
if os.path.exists(CACHE_PKL):
    print("Cargando dataset base 2026 desde cache binario...")
    df_raw = pd.read_pickle(CACHE_PKL)
    print(f"Dataset base cargado: {len(df_raw):,} registros")
else:
    print("Error: No se encontró secop_2026_cache.pkl")
    exit(1)

# 2. Cargar nuevos registros capturados de la API al 15 de septiembre
if os.path.exists("activas_15sep_kw.json"):
    with open("activas_15sep_kw.json", "r", encoding="utf-8") as f:
        kw_items = json.load(f)
    print(f"Cargados {len(kw_items)} registros adicionados desde la API SODA...")
    df_kw = pd.DataFrame(kw_items)
    col_map = {
        "referencia_del_proceso": "Codigo_Proceso",
        "entidad": "Entidad_Convocante",
        "descripci_n_del_procedimiento": "Objeto_Contractual",
        "modalidad_de_contratacion": "Modalidad_Contratacion",
        "precio_base": "Presupuesto_Oficial_COP",
        "fecha_de_publicacion_del": "Fecha_Publicacion",
        "fecha_de_recepcion_de": "Fecha_Cierre",
        "codigo_principal_de_categoria": "UNSPSC"
    }
    for old_c, new_c in col_map.items():
        if old_c in df_kw.columns and new_c not in df_kw.columns:
            df_kw[new_c] = df_kw[old_c]

    df_raw = pd.concat([df_kw, df_raw], ignore_index=True)
    df_raw.drop_duplicates(subset=["Codigo_Proceso"], keep="first", inplace=True)

print(f"Dataset unificado total: {len(df_raw):,} registros")

# Convertir Presupuesto a número de forma segura
df_raw['Presupuesto_Oficial_COP'] = pd.to_numeric(df_raw['Presupuesto_Oficial_COP'], errors='coerce').fillna(0.0)

# Exclusiones de modalidades no suscribibles
EXCLUIR_MODALIDADES = r"regimen especial|solicitud de informacion|enajenacion de bienes|no definido|contratacion directa"
INGENIERIA_EXCLUSION_KW = r"ingenieria civil|geotecnia|topografia|estudios geotecnicos|diseno estructural|obra civil|estudios de campo de ingenieria|mantenimiento vial|infraestructura vial|hidraulica|pavimentacion|estudios de campo|unal-med-2026-425289|ose_303_3015_2026"
SST_HIGIENE_KW = r"seguridad y salud en el trabajo|\bsst\b|higiene industrial|salud ocupacional|riesgos laborales|ergonomia|bateria de riesgo psicosocial|sistema de gestion de seguridad"
CAPACITACION_KW = r"capacitacion|formacion|diplomado|taller|seminario|curso|bienestar laboral|formacion docente|bilinguismo|pedagogia|pedagogico"
ASESORIA_KW = r"asesoria|asistencia tecnica|acompanamiento|apoyo a la gestion|apoyo logistico"
CONSULTORIA_KW = r"consultoria|estudio de factibilidad|diagnostico organizacional|plan de desarrollo|politica publica|estructuracion de proyectos|evaluacion de proyectos"
SALUD_KW = r"salud|ebs|aps|hospital|enfermeria|medico|medica|biomedico|atencion primaria en salud|equipos basicos de salud|promotor de salud|vacunacion"
PURCHASE_SUPPLY_KW = r"adquisicion de paquetes nutricionales|compra de elementos|suministro de alimentacion|suministrar un complemento alimentario|canasta de alimentos|racion servida"

mod_lower = df_raw['Modalidad_Contratacion'].astype(str).str.lower().str.replace('á','a').str.replace('é','e').str.replace('í','i').str.replace('ó','o').str.replace('ú','u')
mask_excluir_mod = mod_lower.str.contains(EXCLUIR_MODALIDADES, regex=True, na=False)

total_brutos = len(df_raw)
total_excluidos = mask_excluir_mod.sum()
df = df_raw[~mask_excluir_mod].copy()

# Excluir duplicados del 399
df = df[~df['Codigo_Proceso'].astype(str).str.contains("399-2026|SAMC-SVCH", case=False, na=False)]

# REGLA 6: OBJETO CONTRACTUAL 100% COMPLETO (Sin recortes ni '...')
df['Objeto_Contractual'] = df['Objeto_Contractual'].astype(str).str.replace(r'\s*\.\.\.$', '', regex=True).str.strip()

# RECORD REAL DE PROCESO 399 SAN VICENTE DE CHUCURÍ CON OBJETO COMPLETO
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

# Evaluaciones
obj_series = df['Objeto_Contractual'].astype(str).str.lower().str.replace('á','a').str.replace('é','e').str.replace('í','i').str.replace('ó','o').str.replace('ú','u')
ent_series = df['Entidad_Convocante'].astype(str).str.lower().str.replace('á','a').str.replace('é','e').str.replace('í','i').str.replace('ó','o').str.replace('ú','u')
aplica_orig = df['Aplica_Institucion'].astype(str).str.upper()

m_ing = obj_series.str.contains(INGENIERIA_EXCLUSION_KW, regex=True, na=False)
m_sst = obj_series.str.contains(SST_HIGIENE_KW, regex=True, na=False)
m_form = obj_series.str.contains(CAPACITACION_KW, regex=True, na=False)
m_ases = obj_series.str.contains(ASESORIA_KW, regex=True, na=False)
m_cons = obj_series.str.contains(CONSULTORIA_KW, regex=True, na=False)
m_salud = obj_series.str.contains(SALUD_KW, regex=True, na=False) | ent_series.str.contains(SALUD_KW, regex=True, na=False)
m_supply = obj_series.str.contains(PURCHASE_SUPPLY_KW, regex=True, na=False)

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

# SST Licencia Jurídica
df.loc[m_sst & ~m_ing & ~m_supply, 'Aplica_Institucion'] = 'SI - PARTICIPACION SOLA (DIRECTA)'
df.loc[m_sst & ~m_ing & ~m_supply, 'Estrategia_Recomendada'] = 'POSTULACION INDIVIDUAL (CON LICENCIA JURIDICA SST)'
df.loc[m_sst & ~m_ing & ~m_supply, 'Justificacion_Requisitos_IES'] = 'Habilitado 100% Sola: La institucion cuenta con Licencia Institucional de Persona Juridica para servicios de Higiene y Seguridad y Salud en el Trabajo (SST).'

# Salud en Convenio
df.loc[m_salud & ~m_ing & ~m_supply, 'Aplica_Institucion'] = 'SI - EN CONVENIO / CONSORCIO'
df.loc[m_salud & ~m_ing & ~m_supply, 'Estrategia_Recomendada'] = 'CONSORCIO O UNION TEMPORAL (CONVENIO E.S.E. / IPS)'
df.loc[m_salud & ~m_ing & ~m_supply, 'Justificacion_Requisitos_IES'] = 'REQUIERE CONVENIO: Objeto del Sector Salud (APS/EBS/Hospitalario). La Tecnologica del Oriente no posee Facultad de Salud propia, requiere convenio con IPS/ESE.'

# Exclusiones estrictas (Ingeniería civil u obras o compra de insumos de víveres)
df.loc[m_ing, 'Aplica_Institucion'] = 'NO APLICA'
df.loc[m_ing, 'Estrategia_Recomendada'] = 'No participar (Fuera de ambito academico: No posee Facultad de Ingenieria Civil/Obras)'

df.loc[m_supply, 'Aplica_Institucion'] = 'NO APLICA'
df.loc[m_supply, 'Estrategia_Recomendada'] = 'No participar (Adquisicion/Suministro fisico de bienes/alimentos)'

df_399 = pd.DataFrame([REAL_399_RECORD])
df_all = pd.concat([df_399, df], ignore_index=True)

# Evaluación de vigencia a hoy 15 de septiembre de 2026
df_all['Fecha_Cierre_Str'] = df_all['Fecha_Cierre'].astype(str).str[:10]
df_all['Estado_Vigencia'] = df_all['Fecha_Cierre_Str'].apply(lambda x: "ACTIVA (En Plazo de Postulacion)" if x >= HOY else "CERRADA (En Evaluacion)")

df_app = df_all[df_all['Aplica_Institucion'].str.startswith('SI')].copy()

sola_df = df_app[df_app['Aplica_Institucion'].str.contains('SOLA')]
convenio_df = df_app[df_app['Aplica_Institucion'].str.contains('CONVENIO')]

activas_df = df_app[df_app['Estado_Vigencia'].str.contains('ACTIVA')]
activas_sola = activas_df[activas_df['Aplica_Institucion'].str.contains('SOLA')]
activas_convenio = activas_df[activas_df['Aplica_Institucion'].str.contains('CONVENIO')]

total_all = len(df_all)
total_app = len(df_app)
sola_count = len(sola_df)
convenio_count = len(convenio_df)

activas_total = len(activas_df)
activas_sola_count = len(activas_sola)
activas_convenio_count = len(activas_convenio)
cerradas_count = total_app - activas_total

monto_total_app = float(df_app["Presupuesto_Oficial_COP"].sum())
monto_activas_total = float(activas_df["Presupuesto_Oficial_COP"].sum())
monto_activas_sola = float(activas_sola["Presupuesto_Oficial_COP"].sum())
monto_activas_convenio = float(activas_convenio["Presupuesto_Oficial_COP"].sum())

print("\n================ RESULTADOS CONVOCATORIAS SECOP II AL 15 DE SEPTIEMBRE DE 2026 ================")
print(f"Total Procesos Válidos Suscribibles 2026: {total_all:,}")
print(f"Total Convocatorias Aplicables Institución: {total_app:,}")
print(f"Convocatorias ACTIVAS (En Plazo a 15-Sep): {activas_total}")
print(f"  - ACTIVAS SOLA (Directa): {activas_sola_count}")
print(f"  - ACTIVAS CONVENIO (Alianza): {activas_convenio_count}")
print(f"Monto Total Oportunidades ACTIVAS: ${monto_activas_total:,.0f} COP\n")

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

# Generar Excel con XlsxWriter
writer = pd.ExcelWriter(EXCEL_SALIDA, engine='xlsxwriter', engine_kwargs={'options': {'strings_to_urls': False}})
workbook = writer.book

# Formatos Excel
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

col_widths = [25, 22, 35, 22, 75, 30, 25, 20, 14, 14, 28, 14, 35, 12, 45, 55, 45]

# SHEET 1: Resumen RUP 2026
ws1 = workbook.add_worksheet("Resumen RUP 2026")
ws1.write(0, 0, "TECNOLÓGICA DEL ORIENTE — CONVOCATORIAS SECOP II 2026 (MODALIDADES SUSCRIBIBLES)", title_format)
ws1.write(1, 0, f"Corte de Actualización: 15 de Septiembre de 2026 | Modalidades Abiertas a Postulación Directa", subtitle_format)

ws1.write(3, 0, f"MODALIDADES EXCLUIDAS: Régimen Especial, Contratación Directa, Solicitud de Información ({total_excluidos:,} eliminados de {total_brutos:,} brutos)", section_format)

ws1.write(5, 0, "CONSOLIDADO DE CONVOCATORIAS AL 15 DE SEPTIEMBRE DE 2026", section_format)

kpi_activas_table = [
    ["Estado de Vigencia Proceso", "Total Convocatorias", "Participación SOLA", "Participación EN CONVENIO", "Monto Disponible (COP)"],
    ["ACTIVAS (En Plazo de Postulación al 15-Sep)", activas_total, activas_sola_count, activas_convenio_count, monto_activas_total],
    ["CERRADAS (En Evaluación / Pasadas)", cerradas_count, sola_count - activas_sola_count, convenio_count - activas_convenio_count, monto_total_app - monto_activas_total],
    ["TOTAL APLICABLES INSTITUCIÓN 2026", total_app, sola_count, convenio_count, monto_total_app]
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

ws1.set_column(0, 0, 48)
ws1.set_column(1, 3, 25)
ws1.set_column(4, 4, 32)

# SHEET 2: Convocatorias Aplicables 2026 (REGLA 4: 399 EN FILA 1, REGLA 6: OBJETO COMPLETO)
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

# SHEET 3: Matriz Completa SECOP 2026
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
print(f"ÉXITO: Guardado '{EXCEL_SALIDA}' al 15 de septiembre de 2026.")

# Guardar resumen JSON
summary_data = {
    "corte_fecha": HOY,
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
    "monto_total": monto_total_app,
    "monto_activas_total": monto_activas_total,
    "monto_activas_sola": monto_activas_sola,
    "monto_activas_convenio": monto_activas_convenio,
    "activas_distinciones": {
        "formacion": len(activas_df[activas_df["Tipo_Servicio_Distincion"]=="Planes de Formacion y Capacitacion"]),
        "formacion_sola": len(activas_sola[activas_sola["Tipo_Servicio_Distincion"]=="Planes de Formacion y Capacitacion"]),
        "formacion_conv": len(activas_convenio[activas_convenio["Tipo_Servicio_Distincion"]=="Planes de Formacion y Capacitacion"]),
        "formacion_monto": float(activas_df[activas_df["Tipo_Servicio_Distincion"]=="Planes de Formacion y Capacitacion"]["Presupuesto_Oficial_COP"].sum()),
        "asesoria": len(activas_df[activas_df["Tipo_Servicio_Distincion"]=="Asesorias Tecnicas y Acompanamiento"]),
        "asesoria_sola": len(activas_sola[activas_sola["Tipo_Servicio_Distincion"]=="Asesorias Tecnicas y Acompanamiento"]),
        "asesoria_conv": len(activas_convenio[activas_convenio["Tipo_Servicio_Distincion"]=="Asesorias Tecnicas y Acompanamiento"]),
        "asesoria_monto": float(activas_df[activas_df["Tipo_Servicio_Distincion"]=="Asesorias Tecnicas y Acompanamiento"]["Presupuesto_Oficial_COP"].sum()),
        "consultoria": len(activas_df[activas_df["Tipo_Servicio_Distincion"]=="Consultorias Especializadas"]),
        "consultoria_sola": len(activas_sola[activas_sola["Tipo_Servicio_Distincion"]=="Consultorias Especializadas"]),
        "consultoria_conv": len(activas_convenio[activas_convenio["Tipo_Servicio_Distincion"]=="Consultorias Especializadas"]),
        "consultoria_monto": float(activas_df[activas_df["Tipo_Servicio_Distincion"]=="Consultorias Especializadas"]["Presupuesto_Oficial_COP"].sum()),
        "sst_higiene": len(activas_df[activas_df["Tipo_Servicio_Distincion"]=="SST e Higiene Industrial (Licencia Juridica)"]),
        "sst_higiene_sola": len(activas_sola[activas_sola["Tipo_Servicio_Distincion"]=="SST e Higiene Industrial (Licencia Juridica)"]),
        "sst_higiene_conv": len(activas_convenio[activas_convenio["Tipo_Servicio_Distincion"]=="SST e Higiene Industrial (Licencia Juridica)"]),
        "sst_higiene_monto": float(activas_df[activas_df["Tipo_Servicio_Distincion"]=="SST e Higiene Industrial (Licencia Juridica)"]["Presupuesto_Oficial_COP"].sum())
    }
}

with open(JSON_SALIDA, "w", encoding="utf-8") as f:
    json.dump(summary_data, f, indent=2, ensure_ascii=False, default=lambda x: int(x) if hasattr(x, 'item') else float(x) if hasattr(x, 'real') else str(x))

print(f"Guardado '{JSON_SALIDA}'.")

# Actualizar PROJECT_CONTEXT.json
if os.path.exists(CONTEXT_JSON):
    with open(CONTEXT_JSON, "r", encoding="utf-8") as f:
        ctx = json.load(f)
    ctx["version"] = "3.3.0"
    ctx["last_updated"] = f"{HOY}T15:30:00-05:00"
    ctx["deliverables_status_2026"]["validos_modalidades_suscribibles"] = int(total_all)
    ctx["deliverables_status_2026"]["aplicables_ies"] = int(total_app)
    ctx["deliverables_status_2026"]["activas_total"] = int(activas_total)
    ctx["deliverables_status_2026"]["activas_sola"] = int(activas_sola_count)
    ctx["deliverables_status_2026"]["activas_convenio"] = int(activas_convenio_count)
    ctx["deliverables_status_2026"]["monto_activas_total_cop"] = float(monto_activas_total)
    with open(CONTEXT_JSON, "w", encoding="utf-8") as f:
        json.dump(ctx, f, indent=2, ensure_ascii=False, default=lambda x: int(x) if hasattr(x, 'item') else str(x))
    print(f"Guardado '{CONTEXT_JSON}' v3.3.0.")

