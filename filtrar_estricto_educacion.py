import pandas as pd
import openpyxl
import json
import re
import os

CACHE_PKL = "secop_2026_cache.pkl"
df_raw = pd.read_pickle(CACHE_PKL)

# Cargar también los procesos de la API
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
# REGLAS ESTRUCTURALES E STRICTAS DE LA TECNOLÓGICA DEL ORIENTE (BUCARAMANGA)
# ==============================================================================
# 1. PERMITIDOS (Oportunidades de Educación en todos los ámbitos y campos):
#    - Capacitación, Formación, Pedagogía, Bilingüismo, Diplomados, Cualificación docente, Formación continuada.
#    - Planes de Capacitación de personal municipal/institucional, Bienestar Laboral (componente de formación/capacitación).
#    - Asesoría pedagógica, Asistencia técnica en programas educativos, Gestión del conocimiento.
#    - Seguridad y Salud en el Trabajo (SST) e Higiene Industrial (Asesoría/Capacitación/SG-SST con Licencia Jurídica).
#
# 2. PROHIBIDOS ABSOLUTOS (NO APLICA):
#    - ❌ SECTOR SALUD / MÉDICO / ASISTENCIAL: EBS, APS, Hospitales, Enfermería, Medicina, Salud Mental clínica, Odontología, Promotores de Salud, Vacunación. (La IES NO tiene programas de Salud).
#    - ❌ ALIMENTACIÓN Y VÍVERES: PAE, Víveres, Comedores, Alimentos, Raciones, Canastas de Alimentos, Suplementos Nutricionales.
#    - ❌ INGENIERÍA CIVIL / OBRAS / INFRAESTRUCTURA: Mantenimiento vial, obras civiles, geotecnia, topografía, infraestructura.
#    - ❌ PERSONA NATURAL / HONORARIOS / TALLERISTA INDIVIDUAL: Honorarios, orden de prestación de servicios a persona natural.
#    - ❌ COMPRAVENTA DE BIENES FÍSICOS: Compra de elementos, dotación física, vehículos, mobiliario.
# ==============================================================================

EXCLUIR_MODALIDADES = r"regimen especial|solicitud de informacion|enajenacion de bienes|no definido|contratacion directa"

EXCLUSION_ABSOLUTA_KW = r"viveres|alimentos|alimentacion escolar|\bpae\b|comedores|racion|canasta|suplementos nutricionales|nutricional|equipos basicos de salud|\bebs\b|\baps\b|atencion primaria en salud|hospital|hospitalaria|enfermeria|medicina|medico|medica|odontologia|salud mental|psicoactivas|salud sexual|vacunacion|obra civil|ingenieria civil|geotecnia|topografia|pavimentacion|mantenimiento vial|infraestructura|persona natural|honorarios|compra de|suministro de|adquisicion de|dotacion|poliza|seguro|arrendamiento|vigilancia|aseo"

EDUCACION_CORE_KW = r"capacitacion|formacion|diplomado|taller|seminario|curso|bienestar laboral|formacion docente|bilinguismo|pedagogia|pedagogico|cualificacion|educacion continuada|asistencia tecnica|acompanamiento|asesoria|consultoria|fortalecimiento institucional|gestion del conocimiento|plan de capacitacion|reconversion laboral|certificacion de competencias"

SST_HIGIENE_KW = r"seguridad y salud en el trabajo|\bsst\b|higiene industrial|salud ocupacional|riesgos laborales|ergonomia|bateria de riesgo psicosocial|sistema de gestion de seguridad"

mod_lower = df_raw['Modalidad_Contratacion'].astype(str).str.lower().str.replace('á','a').str.replace('é','e').str.replace('í','i').str.replace('ó','o').str.replace('ú','u')
mask_excluir_mod = mod_lower.str.contains(EXCLUIR_MODALIDADES, regex=True, na=False)

df = df_raw[~mask_excluir_mod].copy()
df = df[~df['Codigo_Proceso'].astype(str).str.contains("399-2026|SAMC-SVCH", case=False, na=False)]
df['Objeto_Contractual'] = df['Objeto_Contractual'].astype(str).str.replace(r'\s*\.\.\.$', '', regex=True).str.strip()

# Record 399 San Vicente de Chucurí (San Vicente de Chucurí - Capacitación y Bienestar Laboral)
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

obj_series = df['Objeto_Contractual'].astype(str).str.lower().str.replace('á','a').str.replace('é','e').str.replace('í','i').str.replace('ó','o').str.replace('ú','u')

m_excl = obj_series.str.contains(EXCLUSION_ABSOLUTA_KW, regex=True, na=False)
m_edu = obj_series.str.contains(EDUCACION_CORE_KW, regex=True, na=False)
m_sst = obj_series.str.contains(SST_HIGIENE_KW, regex=True, na=False)

df['Aplica_Institucion'] = 'NO APLICA'
df['Estrategia_Recomendada'] = 'No participar'
df['Tipo_Servicio_Distincion'] = 'Servicios Institucionales Generales'

# Aplicables en Educación
df.loc[m_edu & ~m_excl, 'Aplica_Institucion'] = 'SI - PARTICIPACION SOLA (DIRECTA)'
df.loc[m_edu & ~m_excl, 'Estrategia_Recomendada'] = 'POSTULACION INDIVIDUAL (TECNOLOGICA DEL ORIENTE)'
df.loc[m_edu & ~m_excl, 'Tipo_Servicio_Distincion'] = 'Planes de Formacion y Capacitacion'
df.loc[m_edu & ~m_excl, 'Justificacion_Requisitos_IES'] = 'Objeto Educativo 100% Afín: Capacitación, formación continuada o fortalecimiento pedagógico acorde a la idoneidad académica institcional.'

# Aplicables en SST e Higiene Industrial con Licencia Jurídica (siempre que no sean de víveres ni salud asistencial ni obras)
df.loc[m_sst & ~m_excl, 'Aplica_Institucion'] = 'SI - PARTICIPACION SOLA (DIRECTA)'
df.loc[m_sst & ~m_excl, 'Estrategia_Recomendada'] = 'POSTULACION INDIVIDUAL (CON LICENCIA JURIDICA SST)'
df.loc[m_sst & ~m_excl, 'Tipo_Servicio_Distincion'] = 'SST e Higiene Industrial (Licencia Juridica)'
df.loc[m_sst & ~m_excl, 'Justificacion_Requisitos_IES'] = 'Habilitado 100% Sola: La institución cuenta con Licencia Institucional de Persona Jurídica para servicios de Higiene y Seguridad y Salud en el Trabajo (SST).'

# Grandes convenios académicos (> $3,000M COP en educación/capacitación)
m_monto_alto = df['Presupuesto_Oficial_COP'] > 3000000000.0
df.loc[(m_edu | m_sst) & ~m_excl & m_monto_alto, 'Aplica_Institucion'] = 'SI - EN CONVENIO / CONSORCIO'
df.loc[(m_edu | m_sst) & ~m_excl & m_monto_alto, 'Estrategia_Recomendada'] = 'CONSORCIO O UNION TEMPORAL (APORTAR CAPACIDAD FINANCIERA)'

# Concatenar el 399
df_399 = pd.DataFrame([REAL_399_RECORD])
df_all = pd.concat([df_399, df], ignore_index=True)

HOY = "2026-09-15"
df_all['Fecha_Cierre_Str'] = df_all['Fecha_Cierre'].astype(str).str[:10]
df_all['Estado_Vigencia'] = df_all['Fecha_Cierre_Str'].apply(lambda x: "ACTIVA (En Plazo de Postulacion)" if x >= HOY else "CERRADA (En Evaluacion)")

df_app = df_all[df_all['Aplica_Institucion'].str.startswith('SI')].copy()
activas_df = df_app[df_app['Estado_Vigencia'].str.contains('ACTIVA')]
activas_sola = activas_df[activas_df['Aplica_Institucion'].str.contains('SOLA')]
activas_convenio = activas_df[activas_df['Aplica_Institucion'].str.contains('CONVENIO')]

print(f"\n================ EVALUACIÓN ESTRICTA NETAMENTE EDUCACIÓN AL CORTE {HOY} ================")
print(f"Total Procesos Validos Suscribibles 2026: {len(df_all):,}")
print(f"Total Aplicables Institución (SOLO EDUCACIÓN / CAPACITACIÓN / SST JURÍDICO): {len(df_app):,}")
print(f"Convocatorias ACTIVAS (En Plazo a 15-Sep): {len(activas_df)}")
print(f"  - ACTIVAS SOLA (Directa): {len(activas_sola)}")
print(f"  - ACTIVAS CONVENIO (Alianza/Consorcio > $3,000M): {len(activas_convenio)}")
print(f"Monto Total Oportunidades ACTIVAS: ${activas_df['Presupuesto_Oficial_COP'].sum():,.0f} COP\n")

for idx, (_, r) in enumerate(activas_df.iterrows(), start=1):
    print(f"--- CONVOCATORIA ACTIVA #{idx} ---")
    print(f"Código: {r['Codigo_Proceso']}")
    print(f"Entidad: {r['Entidad_Convocante']}")
    print(f"Presupuesto: ${r['Presupuesto_Oficial_COP']:,.0f} COP | Cierre: {r['Fecha_Cierre']}")
    print(f"Dictamen: {r['Aplica_Institucion']}")
    print(f"Objeto Completo: {r['Objeto_Contractual']}\n")

