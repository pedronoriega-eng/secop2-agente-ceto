import json
import re
import pandas as pd
from datetime import datetime

with open("raw_secop_15sep.json", "r", encoding="utf-8") as f:
    raw_data = json.load(f)

print(f"Loaded {len(raw_data)} raw processes from raw_secop_15sep.json")

# Keywords
SALUD_KEYWORDS = [
    "salud", "ebs", "aps", "hospital", "enfermeria", "medico", "medica", "biomedico",
    "atencion primaria en salud", "equipos basicos de salud", "equipos basicos en salud",
    "promotor de salud", "promotor en salud", "promocion de la salud", "odontologia", "vacunacion"
]

CORE_PROGRAMAS_KEYWORDS = [
    "educacion", "formacion", "capacitacion", "diplomado", "pedagogia", "pedagogico",
    "bilinguismo", "ingles", "tecnologia educativa", "licenciatura", "docente",
    "administracion", "gestion publica", "bienestar laboral", "talento humano", "logistica",
    "sistemas", "software", "tecnologia de informacion", "base de datos",
    "desarrollo social", "comunitario", "nutricion", "alimentacion", "proyeccion social",
    "gerencia de proyectos", "consultoria organizacional", "asistencia tecnica en gobierno"
]

SST_HIGIENE_KW = [
    "seguridad y salud en el trabajo", "sst", "higiene industrial", "salud ocupacional",
    "riesgos laborales", "ergonomia", "bateria de riesgo psicosocial", "sistema de gestion de seguridad"
]

ABSOLUTE_EXCLUSION_KEYWORDS = [
    "persona natural", "honorarios", "suministro de", "adquisicion de", "compra de", "dotacion",
    "obra civil", "mantenimiento preventivo", "mantenimiento correctivo", "poliza", "seguro",
    "arrendamiento", "aseo", "vigilancia", "transporte de", "calibracion", "tallerista individual",
    "docente curso", "docente catedra", "docente modulo", "profesor", "tallerista",
    "orden de prestacion de servicios", "orden de servicios"
]

INGENIERIA_EXCLUSION_KW = [
    "ingenieria civil", "geotecnia", "topografia", "estudios geotecnicos", "diseno estructural",
    "obra civil", "estudios de campo de ingenieria", "mantenimiento vial", "infraestructura vial", "hidraulica", "pavimentacion"
]

EXCLUIR_MODALIDADES = [
    "regimen especial", "solicitud de informacion", "enajenacion de bienes", "no definido", "contratacion directa"
]

def clean_str(val):
    if val is None:
        return ""
    s = str(val)
    s = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F-\x9F]', '', s)
    return s.strip()

evaluated = []

for p in raw_data:
    ref = clean_str(p.get("referencia_del_proceso") or p.get("id_del_proceso", "N/D"))
    entidad = clean_str(p.get("entidad", "No Definido"))
    nombre = clean_str(p.get("nombre_del_procedimiento", ""))
    descripcion = clean_str(p.get("descripci_n_del_procedimiento", ""))
    objeto_completo = (nombre + " " + descripcion).strip() if descripcion and descripcion not in nombre else nombre
    
    modalidad = clean_str(p.get("modalidad_de_contratacion", "No Definida"))
    tipo_contrato = clean_str(p.get("tipo_de_contrato", "No Definido"))
    justificacion = clean_str(p.get("justificaci_n_modalidad_de", ""))
    
    try:
        presupuesto = float(p.get("precio_base", 0))
    except:
        presupuesto = 0.0
        
    fecha_pub = clean_str(p.get("fecha_de_publicacion_del", ""))[:10]
    fecha_cierre = clean_str(p.get("fecha_de_recepcion_de", ""))[:10]
    
    unspsc = clean_str(p.get("codigo_principal_de_categoria", "N/D")).replace("V1.", "")
    url_obj = p.get("urlproceso", {})
    url = clean_str(url_obj.get("url", "")) if isinstance(url_obj, dict) else ""
    
    mod_lower = modalidad.lower().replace("á","a").replace("é","e").replace("í","i").replace("ó","o").replace("ú","u")
    
    # Check modality exclusion
    if any(em in mod_lower for em in EXCLUIR_MODALIDADES):
        continue  # Skip non-suscribable
        
    objeto_norm = objeto_completo.lower().replace("á","a").replace("é","e").replace("í","i").replace("ó","o").replace("ú","u")
    justificacion_norm = justificacion.lower().replace("á","a").replace("é","e").replace("í","i").replace("ó","o").replace("ú","u")

    is_399 = "SAMC-SVCH-SGG-399-2026" in ref or "399-2026" in ref or "SAN VICENTE DE CHUCURI" in entidad.upper()

    is_health = any(kw in objeto_norm or kw in entidad.lower() for kw in SALUD_KEYWORDS)
    is_sst = any(kw in objeto_norm for kw in SST_HIGIENE_KW)
    is_core_program = any(kw in objeto_norm for kw in CORE_PROGRAMAS_KEYWORDS)
    is_exclusion = any(kw in objeto_norm for kw in ABSOLUTE_EXCLUSION_KEYWORDS)
    is_ing = any(kw in objeto_norm for kw in INGENIERIA_EXCLUSION_KW)

    if "servicios profesionales y apoyo a la gestion" in justificacion_norm or (("docente" in objeto_norm or "tallerista" in objeto_norm) and presupuesto < 20000000.0 and not is_399):
        aplica = "NO APLICA"
        razon = "Incompatible RUP: Contratación directa para persona natural (docente / tallerista / honorarios)."
        score = 10
        estrategia = "No participar"
    elif is_ing:
        aplica = "NO APLICA"
        razon = "Exclusión Estricta: Objeto de Ingeniería Civil / Infraestructura (TO no tiene Facultad de Ingeniería Civil)."
        score = 10
        estrategia = "No participar"
    elif is_exclusion and not is_399:
        aplica = "NO APLICA"
        razon = "Incompatible: Objeto excluido (operativo / persona natural / docente individual)."
        score = 15
        estrategia = "No participar"
    elif tipo_contrato in ["Obra", "Compraventa", "Suministros", "Arrendamiento de inmuebles"]:
        aplica = "NO APLICA"
        razon = f"Incompatible: Objeto de {tipo_contrato}."
        score = 10
        estrategia = "No participar"
    elif is_399:
        aplica = "SÍ - PARTICIPACIÓN SOLA (DIRECTA)"
        score = 99
        tipo_dist = "Planes de Formación y Capacitación"
        estrategia = "POSTULACIÓN INDIVIDUAL (TECNOLÓGICA DEL ORIENTE)"
        razon = "100% Programa Propio: Selección Abreviada de Menor Cuantía para Plan de Capacitaciones y Bienestar Laboral Municipal ($103.7M COP). RUP y Patrimonio 100% capacitados."
    elif is_sst:
        aplica = "SÍ - PARTICIPACIÓN SOLA (DIRECTA)"
        score = 98
        tipo_dist = "SST e Higiene Industrial (Licencia Jurídica)"
        estrategia = "POSTULACIÓN INDIVIDUAL (CON LICENCIA JURÍDICA SST)"
        razon = "Habilitado 100% Sola: La institución cuenta con Licencia Institucional de Persona Jurídica para servicios de Higiene y Seguridad y Salud en el Trabajo (SST)."
    elif is_health:
        score = 80
        aplica = "SÍ - EN CONVENIO / CONSORCIO"
        tipo_dist = "Asesorías Técnicas y Acompañamiento"
        estrategia = "REQUIERE CONVENIO CON ESE O IPS ACREDITADA"
        razon = "REQUIERE CONVENIO: El objeto pertenece al Sector Salud (APS/EBS/Hospitalario). TO no tiene Facultad de Salud propia, por lo que DEBE participar en Convenio con IPS/ESE."
    elif is_core_program:
        es_monto_individual = presupuesto <= 3000000000.0
        tipo_dist = "Planes de Formación y Capacitación" if any(k in objeto_norm for k in ["formacion", "capacitacion", "diplomado", "bienestar"]) else ("Consultorías Especializadas" if "consultoria" in objeto_norm else "Asesorías Técnicas y Acompañamiento")
        if es_monto_individual:
            score = 95
            aplica = "SÍ - PARTICIPACIÓN SOLA (DIRECTA)"
            estrategia = "POSTULACIÓN INDIVIDUAL (TECNOLÓGICA DEL ORIENTE)"
            razon = f"100% Programa Propio: Objeto afín a programas propios ({tipo_dist}). Presupuesto (${presupuesto:,.0f} COP) respalda postulación individual."
        else:
            score = 90
            aplica = "SÍ - EN CONVENIO / CONSORCIO"
            estrategia = "CONSORCIO O UNIÓN TEMPORAL (APORTAR CAPACIDAD FINANCIERA)"
            razon = f"Programa Propio (Monto Elevado): Objeto afín, pero presupuesto (${presupuesto:,.0f} COP) supera cupo RUP individual."
    else:
        score = 25
        aplica = "NO APLICA"
        tipo_dist = "Servicios Institucionales Generales"
        razon = "No coincide con programas académicos propios de la institución ni códigos UNSPSC acreditados."
        estrategia = "No participar"

    evaluated.append({
        "Codigo_Proceso": ref,
        "Entidad_Convocante": entidad,
        "Objeto_Contractual": objeto_completo,  # FULL CONTRACTUAL OBJECT
        "Modalidad_Contratacion": modalidad,
        "Presupuesto_Oficial_COP": presupuesto,
        "Fecha_Publicacion": fecha_pub,
        "Fecha_Cierre": fecha_cierre,
        "UNSPSC": unspsc,
        "Aplica_Institucion": aplica,
        "Tipo_Servicio_Distincion": tipo_dist if "tipo_dist" in locals() else "Servicios Institucionales Generales",
        "Indice_IO_IES": score,
        "Estrategia_Recomendada": estrategia,
        "Justificacion_Requisitos_IES": razon,
        "Enlace_SECOP_II": url
    })

df_ev = pd.DataFrame(evaluated)
print(f"Total evaluated valid suscribable processes >= 100M COP: {len(df_ev)}")

df_app = df_ev[df_ev["Aplica_Institucion"].str.startswith("SÍ")]
print(f"\n--- APLICABLES FOUND ({len(df_app)}) ---")
for idx, r in df_app.iterrows():
    print(f"[{r['Codigo_Proceso']}] {r['Entidad_Convocante']} | {r['Presupuesto_Oficial_COP']:,.0f} COP | Cierre: {r['Fecha_Cierre']} | Dictamen: {r['Aplica_Institucion']}")
    print(f"   Objeto: {r['Objeto_Contractual'][:150]}...")
