import pandas as pd
import openpyxl
import json
import time
import os
import requests
from datetime import datetime

print("=== ACTUALIZACIÓN SECOP II — CORTE 15 DE SEPTIEMBRE DE 2026 ===")

CACHE_PKL = "secop_2026_cache.pkl"
EXCEL_SALIDA = "Convocatorias SECOP_2026.xlsx"
JSON_SALIDA = "resumen_secop_2026.json"
HOY = "2026-09-15"

# 1. Cargar cache binario existente
if os.path.exists(CACHE_PKL):
    print("Cargando dataset 2026 desde cache binario...")
    df_raw = pd.read_pickle(CACHE_PKL)
    print(f"Dataset base cargado: {len(df_raw):,} registros")
else:
    print("Error: No se encontró secop_2026_cache.pkl")
    exit(1)

# 2. Consultar convocatorias recientes publicadas hasta hoy 15 de septiembre
print("\nConsultando SODA API datos.gov.co para nuevas convocatorias activas a 15 de septiembre (>= 100M COP)...")
BASE_URL = "https://www.datos.gov.co/resource/p6dx-8zbt.json"
headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

params = {
    "$where": "fecha_de_publicacion_del >= '2026-01-01T00:00:00.000' AND precio_base >= 100000000 AND estado_del_procedimiento='Publicado'",
    "$limit": 1000,
    "$order": "fecha_de_publicacion_del DESC"
}

nuevos_procesos = []
try:
    r = requests.get(BASE_URL, params=params, headers=headers, timeout=25)
    if r.status_code == 200:
        nuevos_procesos = r.json()
        print(f"Convocatorias activas >= 100M COP obtenidas de la API: {len(nuevos_procesos)}")
    else:
        print(f"Aviso: API respondió con status {r.status_code}")
except Exception as e:
    print(f"Error consultando la API: {e}")

# Exclusiones de modalidades no suscribibles
EXCLUIR_MODALIDADES = r"regimen especial|solicitud de informacion|enajenacion de bienes|no definido|contratacion directa"
INGENIERIA_EXCLUSION_KW = r"ingenieria civil|geotecnia|topografia|estudios geotecnicos|diseno estructural|obra civil|estudios de campo de ingenieria|mantenimiento vial|infraestructura vial|hidraulica|pavimentacion|estudios de campo|unal-med-2026-425289|ose_303_3015_2026"
SST_HIGIENE_KW = r"seguridad y salud en el trabajo|\bsst\b|higiene industrial|salud ocupacional|riesgos laborales|ergonomia|bateria de riesgo psicosocial|sistema de gestion de seguridad"
CAPACITACION_KW = r"capacitacion|formacion|diplomado|taller|seminario|curso|bienestar laboral|formacion docente|bilinguismo|pedagogia|pedagogico"
ASESORIA_KW = r"asesoria|asistencia tecnica|acompanamiento|apoyo a la gestion|apoyo logistico"
CONSULTORIA_KW = r"consultoria|estudio de factibilidad|diagnostico organizacional|plan de desarrollo|politica publica|estructuracion de proyectos|evaluacion de proyectos"

# Normalizar y unir nuevos procesos si los hay
if nuevos_procesos:
    df_nuevos = pd.DataFrame(nuevos_procesos)
    # Renombrar columnas si aplica para calzar con df_raw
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
        if old_c in df_nuevos.columns and new_c not in df_nuevos.columns:
            df_nuevos[new_c] = df_nuevos[old_c]

    # Concatenar asegurando unicidad por Codigo_Proceso
    df_raw = pd.concat([df_nuevos, df_raw], ignore_index=True)
    df_raw.drop_duplicates(subset=["Codigo_Proceso"], keep="first", inplace=True)

print(f"Total dataset unificado: {len(df_raw):,} registros")

# Filtrar modalidades no suscribibles
mod_lower = df_raw['Modalidad_Contratacion'].astype(str).str.lower().str.replace('á','a').str.replace('é','e').str.replace('í','i').str.replace('ó','o').str.replace('ú','u')
mask_excluir = mod_lower.str.contains(EXCLUIR_MODALIDADES, regex=True, na=False)

total_brutos = len(df_raw)
total_excluidos = mask_excluir.sum()
df = df_raw[~mask_excluir].copy()

# Excluir duplicados del 399
df = df[~df['Codigo_Proceso'].astype(str).str.contains("399-2026|SAMC-SVCH", case=False, na=False)]

# REGLA 6: OBJETO CONTRACTUAL 100% COMPLETO (Sin recortes ni '...')
df['Objeto_Contractual'] = df['Objeto_Contractual'].astype(str).str.replace(r'\s*\.\.\.$', '', regex=True).str.strip()

# REGLA 4 & 8: REAL 399 RECORD CON OBJETO COMPLETO EN FILA 1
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

# Evaluación de vigencia a fecha de hoy 15 de septiembre de 2026
df_all['Fecha_Cierre_Str'] = df_all['Fecha_Cierre'].astype(str)
df_all['Estado_Vigencia'] = df_all['Fecha_Cierre_Str'].apply(lambda x: "ACTIVA (En Plazo de Postulacion)" if x >= HOY else "CERRADA (En Evaluacion)")

df_app = df_all[df_all['Aplica_Institucion'].str.startswith('SI')].copy()

sola_df = df_app[df_app['Aplica_Institucion'].str.contains('SOLA')]
convenio_df = df_app[df_app['Aplica_Institucion'].str.contains('CONVENIO')]

activas_df = df_app[df_app['Estado_Vigencia'].str.contains('ACTIVA')]
activas_sola = sola_df[sola_df['Estado_Vigencia'].str.contains('ACTIVA')]
activas_convenio = convenio_df[convenio_df['Estado_Vigencia'].str.contains('ACTIVA')]

print("\n--- RESUMEN AL CORTE 15 DE SEPTIEMBRE DE 2026 ---")
print(f"Total Procesos Válidos Suscribibles 2026: {len(df_all):,}")
print(f"Total Aplicables Institución: {len(df_app):,}")
print(f"Convocatorias ACTIVAS (al 15-Sep): {len(activas_df)}")
print(f"  - Activas SOLA: {len(activas_sola)}")
print(f"  - Activas CONVENIO: {len(activas_convenio)}")
print(f"Monto Total Convocatorias ACTIVAS: ${activas_df['Presupuesto_Oficial_COP'].sum():,.0f} COP")

for idx, r in activas_df.iterrows():
    print(f"\n📌 ACTIVIDAD VIGENTE: [{r['Codigo_Proceso']}] {r['Entidad_Convocante']}")
    print(f"   Monto: ${r['Presupuesto_Oficial_COP']:,.0f} COP | Cierre: {r['Fecha_Cierre']} | Dictamen: {r['Aplica_Institucion']}")
    print(f"   Objeto Completo: {r['Objeto_Contractual']}")

