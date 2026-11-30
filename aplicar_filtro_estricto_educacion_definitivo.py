import pandas as pd
import openpyxl
import json
import time
import os
import requests
from datetime import datetime

print("=== ACTUALIZACIÓN NETAMENTE EDUCACIÓN (SIN SALUD NI VÍVERES) — CORTE 15-SEP-2026 ===")

CACHE_PKL = "secop_2026_cache.pkl"
EXCEL_SALIDA = "Convocatorias SECOP_2026.xlsx"
JSON_SALIDA = "resumen_secop_2026.json"
CONTEXT_JSON = "PROJECT_CONTEXT.json"
HOY = "2026-09-15"

# 1. Cargar cache base 2026
if os.path.exists(CACHE_PKL):
    df_raw = pd.read_pickle(CACHE_PKL)
else:
    print("Error: No se encontró secop_2026_cache.pkl")
    exit(1)

# Cargar también los procesos de la API si existen
if os.path.exists("activas_15sep_kw.json"):
    with open("activas_15sep_kw.json", "r", encoding="utf-8") as f:
        kw_items = json.load(f)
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

df_raw['Presupuesto_Oficial_COP'] = pd.to_numeric(df_raw['Presupuesto_Oficial_COP'], errors='coerce').fillna(0.0)

# ==============================================================================
# FILTRO RIGUROSO Y ESTRICTO DE LA TECNOLÓGICA DEL ORIENTE
# ==============================================================================
# 1. Excluir modalidades no suscribibles
EXCLUIR_MODALIDADES = r"regimen especial|solicitud de informacion|enajenacion de bienes|no definido|contratacion directa"

# 2. Excluir TODO lo relacionado con Sector Salud / Médico / Asistencial, Víveres / Alimentación, Obras / Ingeniería Civil, Compra de bienes físicos, Logística artística/hotelería y Servicios Financieros/Fiducia/Incentivos de Empleo
EXCLUSION_ABSOLUTA_KW = r"viveres|alimentos|alimentacion escolar|\bpae\b|comedores|racion|canasta|suplementos nutricionales|nutricional|salud|talento humano en salud|equipos basicos de salud|\bebs\b|\baps\b|atencion primaria en salud|hospital|hospitalaria|enfermeria|medicina|medico|medica|odontologia|salud mental|psicoactivas|salud sexual|vacunacion|simulador|obra civil|ingenieria civil|geotecnia|topografia|pavimentacion|mantenimiento vial|infraestructura|persona natural|honorarios|compra de|suministro de|adquisicion de|dotacion|poliza|seguro|arrendamiento|vigilancia|aseo|hospedaje|refrigerios|bandas musicales|pgirs|residuos solidos|agua potable|saneamiento basico|abastecimiento de agua|construccion|acueducto|alcantarillado|fiducia|pago por resultados|incentivos a la colocacion|administracion de recursos|banca|financier"

# 3. Incluir NETAMENTE educación, pedagogía, capacitación, formación, diplomados, bienestar docente/estudiantil, educación inclusiva y SST con Licencia Jurídica
EDUCACION_CORE_KW = r"capacitacion|formacion|diplomado|taller|seminario|curso|bienestar laboral|formacion docente|bilinguismo|pedagogia|pedagogico|cualificacion|educacion continuada|educacion inclusiva|asistencia tecnica|acompanamiento|asesoria|consultoria|fortalecimiento institucional|gestion del conocimiento|plan de capacitacion|reconversion laboral|certificacion de competencias"

SST_HIGIENE_KW = r"seguridad y salud en el trabajo|\bsst\b|higiene industrial|salud ocupacional|riesgos laborales|ergonomia|bateria de riesgo psicosocial|sistema de gestion de seguridad"

mod_lower = df_raw['Modalidad_Contratacion'].astype(str).str.lower().str.replace('á','a').str.replace('é','e').str.replace('í','i').str.replace('ó','o').str.replace('ú','u').str.replace('ñ','n')
mask_excluir_mod = mod_lower.str.contains(EXCLUIR_MODALIDADES, regex=True, na=False)

total_brutos = len(df_raw)
total_excluidos = mask_excluir_mod.sum()
df = df_raw[~mask_excluir_mod].copy()

# Excluir duplicados del 399
df = df[~df['Codigo_Proceso'].astype(str).str.contains("399-2026|SAMC-SVCH", case=False, na=False)]

# OBJETO CONTRACTUAL 100% COMPLETO (Sin recortes ni '...')
df['Objeto_Contractual'] = df['Objeto_Contractual'].astype(str).str.replace(r'\s*\.\.\.$', '', regex=True).str.strip()

# RECORD REAL 399 SAN VICENTE DE CHUCURÍ EN FILA 1 CON OBJETO COMPLETO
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

# Evaluación estricta de objetos con normalización completa de caracteres y espacios
def limpiar_texto(s):
    s_clean = str(s).lower()
    import re
    s_clean = re.sub(r'[^a-z0-9\s]', ' ', s_clean)
    s_clean = re.sub(r'\s+', ' ', s_clean).strip()
    return s_clean

obj_series = df['Objeto_Contractual'].apply(limpiar_texto)
ent_series = df['Entidad_Convocante'].apply(limpiar_texto)

m_excl = obj_series.str.contains(EXCLUSION_ABSOLUTA_KW, regex=True, na=False) | ent_series.str.contains(EXCLUSION_ABSOLUTA_KW, regex=True, na=False)
m_edu = obj_series.str.contains(EDUCACION_CORE_KW, regex=True, na=False)
m_sst = obj_series.str.contains(SST_HIGIENE_KW, regex=True, na=False)

df['Aplica_Institucion'] = 'NO APLICA'
df['Estrategia_Recomendada'] = 'No participar'
df['Tipo_Servicio_Distincion'] = 'Servicios Institucionales Generales'

# Aplicables netamente en Educación / Capacitación
df.loc[m_edu & ~m_excl, 'Aplica_Institucion'] = 'SI - PARTICIPACION SOLA (DIRECTA)'
df.loc[m_edu & ~m_excl, 'Estrategia_Recomendada'] = 'POSTULACION INDIVIDUAL (TECNOLOGICA DEL ORIENTE)'
df.loc[m_edu & ~m_excl, 'Tipo_Servicio_Distincion'] = 'Planes de Formacion y Capacitacion'
df.loc[m_edu & ~m_excl, 'Justificacion_Requisitos_IES'] = 'Objeto Educativo 100% Afín: Capacitación, formación continuada o fortalecimiento pedagógico acorde a la idoneidad académica institucional.'

# Aplicables en SST e Higiene Industrial con Licencia Jurídica
df.loc[m_sst & ~m_excl, 'Aplica_Institucion'] = 'SI - PARTICIPACION SOLA (DIRECTA)'
df.loc[m_sst & ~m_excl, 'Estrategia_Recomendada'] = 'POSTULACION INDIVIDUAL (CON LICENCIA JURIDICA SST)'
df.loc[m_sst & ~m_excl, 'Tipo_Servicio_Distincion'] = 'SST e Higiene Industrial (Licencia Juridica)'
df.loc[m_sst & ~m_excl, 'Justificacion_Requisitos_IES'] = 'Habilitado 100% Sola: La institución cuenta con Licencia Institucional de Persona Jurídica para servicios de Higiene y Seguridad y Salud en el Trabajo (SST).'

# Grandes convenios educativos (> $3,000M COP)
m_monto_alto = df['Presupuesto_Oficial_COP'] > 3000000000.0
df.loc[(m_edu | m_sst) & ~m_excl & m_monto_alto, 'Aplica_Institucion'] = 'SI - EN CONVENIO / CONSORCIO'
df.loc[(m_edu | m_sst) & ~m_excl & m_monto_alto, 'Estrategia_Recomendada'] = 'CONSORCIO O UNION TEMPORAL (APORTAR CAPACIDAD FINANCIERA)'

df_399 = pd.DataFrame([REAL_399_RECORD])
df_all = pd.concat([df_399, df], ignore_index=True)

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

print("\n================ EVALUACIÓN FINAL CERO SALUD CERO VÍVERES AL CORTE 15-SEP ================")
print(f"Total Procesos Válidos Suscribibles 2026: {total_all:,}")
print(f"Total Convocatorias Aplicables Institución (SOLO EDUCACIÓN Y CAPACITACIÓN): {total_app:,}")
print(f"Convocatorias ACTIVAS NETAMENTE EDUCACIÓN (al 15-Sep): {activas_total}")
print(f"  - ACTIVAS SOLA (Directa): {activas_sola_count}")
print(f"  - ACTIVAS CONVENIO (Alianza > $3,000M): {activas_convenio_count}")
print(f"Monto Total Oportunidades ACTIVAS: ${monto_activas_total:,.0f} COP\n")

for idx, (_, r) in enumerate(activas_df.iterrows(), start=1):
    print(f"--- CONVOCATORIA ACTIVA EDUCACIÓN #{idx} ---")
    print(f"Código: {r['Codigo_Proceso']}")
    print(f"Entidad: {r['Entidad_Convocante']}")
    print(f"Presupuesto: ${r['Presupuesto_Oficial_COP']:,.0f} COP | Cierre: {r['Fecha_Cierre']}")
    print(f"Dictamen: {r['Aplica_Institucion']}")
    print(f"Objeto Completo: {r['Objeto_Contractual']}\n")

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

# Generar Excel oficial
writer = pd.ExcelWriter(EXCEL_SALIDA, engine='xlsxwriter', engine_kwargs={'options': {'strings_to_urls': False}})
workbook = writer.book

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
ws1.write(0, 0, "TECNOLÓGICA DEL ORIENTE — CONVOCATORIAS SECOP II 2026 (SOLO EDUCACIÓN Y CAPACITACIÓN)", title_format)
ws1.write(1, 0, f"Corte de Actualización: 15 de Septiembre de 2026 | Filtro Estricto: Exclusivamente Educación y Pedagogía (Sin Salud ni Víveres)", subtitle_format)

ws1.write(3, 0, f"MODALIDADES EXCLUIDAS: Régimen Especial, Contratación Directa, Solicitud de Información ({total_excluidos:,} eliminados de {total_brutos:,} brutos)", section_format)

ws1.write(5, 0, "CONSOLIDADO DE CONVOCATORIAS EDUCACIÓN AL 15 DE SEPTIEMBRE DE 2026", section_format)

kpi_activas_table = [
    ["Estado de Vigencia Proceso", "Total Convocatorias Educativas", "Participación SOLA", "Participación EN CONVENIO", "Monto Disponible (COP)"],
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
print(f"ÉXITO: Guardado '{EXCEL_SALIDA}' netamente Educación.")

# Guardar resumen JSON
summary_data = {
    "corte_fecha": HOY,
    "totales_brutos_2026": int(total_brutos),
    "excluidos_modalidad": int(total_excluidos),
    "totales_2026": int(total_all),
    "aplicables_2026": int(total_app),
    "sola_count": int(sola_count),
    "convenio_count": int(convenio_count),
    "activas_total": int(activas_total),
    "activas_sola": int(activas_sola_count),
    "activas_convenio": int(activas_convenio_count),
    "cerradas_count": int(cerradas_count),
    "monto_total": float(monto_total_app),
    "monto_activas_total": float(monto_activas_total),
    "monto_activas_sola": float(monto_activas_sola),
    "monto_activas_convenio": float(monto_activas_convenio),
    "activas_distinciones": {
        "formacion": int(len(activas_df[activas_df["Tipo_Servicio_Distincion"]=="Planes de Formacion y Capacitacion"])),
        "formacion_sola": int(len(activas_sola[activas_sola["Tipo_Servicio_Distincion"]=="Planes de Formacion y Capacitacion"])),
        "formacion_conv": int(len(activas_convenio[activas_convenio["Tipo_Servicio_Distincion"]=="Planes de Formacion y Capacitacion"])),
        "formacion_monto": float(activas_df[activas_df["Tipo_Servicio_Distincion"]=="Planes de Formacion y Capacitacion"]["Presupuesto_Oficial_COP"].sum()),
        "asesoria": int(len(activas_df[activas_df["Tipo_Servicio_Distincion"]=="Asesorias Tecnicas y Acompanamiento"])),
        "asesoria_sola": int(len(activas_sola[activas_sola["Tipo_Servicio_Distincion"]=="Asesorias Tecnicas y Acompanamiento"])),
        "asesoria_conv": int(len(activas_convenio[activas_convenio["Tipo_Servicio_Distincion"]=="Asesorias Tecnicas y Acompanamiento"])),
        "asesoria_monto": float(activas_df[activas_df["Tipo_Servicio_Distincion"]=="Asesorias Tecnicas y Acompanamiento"]["Presupuesto_Oficial_COP"].sum()),
        "consultoria": int(len(activas_df[activas_df["Tipo_Servicio_Distincion"]=="Consultorias Especializadas"])),
        "consultoria_sola": int(len(activas_sola[activas_sola["Tipo_Servicio_Distincion"]=="Consultorias Especializadas"])),
        "consultoria_conv": int(len(activas_convenio[activas_convenio["Tipo_Servicio_Distincion"]=="Consultorias Especializadas"])),
        "consultoria_monto": float(activas_df[activas_df["Tipo_Servicio_Distincion"]=="Consultorias Especializadas"]["Presupuesto_Oficial_COP"].sum()),
        "sst_higiene": int(len(activas_df[activas_df["Tipo_Servicio_Distincion"]=="SST e Higiene Industrial (Licencia Juridica)"])),
        "sst_higiene_sola": int(len(activas_sola[activas_sola["Tipo_Servicio_Distincion"]=="SST e Higiene Industrial (Licencia Juridica)"])),
        "sst_higiene_conv": int(len(activas_convenio[activas_convenio["Tipo_Servicio_Distincion"]=="SST e Higiene Industrial (Licencia Juridica)"])),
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
    ctx["version"] = "3.5.0"
    ctx["last_updated"] = f"{HOY}T16:05:00-05:00"
    ctx["deliverables_status_2026"]["validos_modalidades_suscribibles"] = int(total_all)
    ctx["deliverables_status_2026"]["aplicables_ies"] = int(total_app)
    ctx["deliverables_status_2026"]["activas_total"] = int(activas_total)
    ctx["deliverables_status_2026"]["activas_sola"] = int(activas_sola_count)
    ctx["deliverables_status_2026"]["activas_convenio"] = int(activas_convenio_count)
    ctx["deliverables_status_2026"]["monto_activas_total_cop"] = float(monto_activas_total)
    with open(CONTEXT_JSON, "w", encoding="utf-8") as f:
        json.dump(ctx, f, indent=2, ensure_ascii=False, default=lambda x: int(x) if hasattr(x, 'item') else str(x))
    print(f"Guardado '{CONTEXT_JSON}' v3.5.0.")

