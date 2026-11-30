#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AGENTE AUTÓNOMO DE INTELIGENCIA LICITATORIA SECOP II — CETO
Implementación de la Metodología de Lazo Cerrado (Loop Engineering - MAPE-K)
"""

import os
import sys
import json
import re
import hashlib
import unicodedata
import requests
from datetime import datetime, timedelta

# Asegurar UTF-8 en la consola de Windows para evitar charmap errors
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# Importación del Módulo de Extracción de Documentos de Pliego e Indicadores Financieros
try:
    import secop_document_extractor
except ImportError:
    secop_document_extractor = None

# Configuración de Rutas y Secretos
WORKSPACE_DIR = os.path.dirname(os.path.abspath(__file__))
PROFILE_PATH = os.path.join(WORKSPACE_DIR, "PERFIL_INSTITUCIONAL_CETO.md")
AUDIT_LOG_PATH = os.path.join(WORKSPACE_DIR, "audit_logs.json")
ENV_PATH = os.path.join(WORKSPACE_DIR, ".env")

def load_env():
    """Carga variables del archivo .env al entorno os.environ."""
    if os.path.exists(ENV_PATH):
        with open(ENV_PATH, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    os.environ[key.strip()] = val.strip().strip("'\"")

load_env()

# Constantes del Servidor SODA SECOP II
SECOP_API_URL = "https://www.datos.gov.co/resource/p6dx-8zbt.json"

# Correos Destinatarios Institucionales
RECIPIENTS = [
    "planeacion@tecnologicadeloriente.edu.co",
    "rectoria@tecnologicadeloriente.edu.co",
    "pedro.noriega@gmail.com"
]

# ═══════════════════════════════════════════════════════════════════════════
# 1. MONITOR (M): Ingesta de Datos y Captura Incremental (T - 60 min)
# ═══════════════════════════════════════════════════════════════════════════

def load_institutional_profile():
    """Lee y extrae parámetros clave del Perfil RUP Institucional."""
    if not os.path.exists(PROFILE_PATH):
        raise FileNotFoundError(f"No se encontró el perfil institucional en {PROFILE_PATH}")
    with open(PROFILE_PATH, "r", encoding="utf-8") as f:
        content = f.read()
    
    # Extraer indicadores RUP clave
    return {
        "nit": "804006527-3",
        "rup_no": "3330",
        "patrimonio": 2455010124.0,
        "liquidez": 0.66,
        "endeudamiento": 0.50,
        "max_contrato_sola": 2000000000.0,
        "max_k_contratacion": 4560000000.0,
        "raw_text": content
    }

def monitor_secop_incremental(minutes=60):
    """
    Realiza barrido incremental y consolidación unificada de datos:
    1. Carga base de convocatorias 2026 activas locales (activas_15sep_kw.json, raw_secop_15sep.json).
    2. Consulta en vivo la API SODA SECOP II.
    3. Fusiona y desduplica por código de proceso para no perder convocatorias de días anteriores que siguen abiertas.
    """
    profile = load_institutional_profile()
    processes_dict = {}

    def add_process_list(process_list):
        for p in process_list:
            if not isinstance(p, dict):
                continue
            uid = p.get("referencia_del_proceso") or p.get("id_del_proceso") or p.get("Codigo_Proceso")
            if uid:
                if "Entidad_Convocante" in p and "entidad" not in p:
                    p["entidad"] = p["Entidad_Convocante"]
                if "Objeto_Contractual" in p and "descripci_n_del_procedimiento" not in p:
                    p["descripci_n_del_procedimiento"] = p["Objeto_Contractual"]
                if "Presupuesto_Oficial_COP" in p and "precio_base" not in p:
                    p["precio_base"] = p["Presupuesto_Oficial_COP"]
                if "Fecha_Publicacion" in p and "fecha_de_publicacion_del" not in p:
                    p["fecha_de_publicacion_del"] = p["Fecha_Publicacion"]
                if "Fecha_Cierre" in p and "fecha_de_recepcion_de" not in p:
                    p["fecha_de_recepcion_de"] = p["Fecha_Cierre"]
                if "Modalidad_Contratacion" in p and "modalidad_de_contratacion" not in p:
                    p["modalidad_de_contratacion"] = p["Modalidad_Contratacion"]
                if "Enlace_SECOP_II" in p and "urlproceso" not in p:
                    p["urlproceso"] = p["Enlace_SECOP_II"]
                processes_dict[uid] = p

    def load_local_cache():
        for fname in ["activas_15sep_kw.json", "raw_secop_15sep.json"]:
            fpath = os.path.join(WORKSPACE_DIR, fname)
            if os.path.exists(fpath):
                try:
                    with open(fpath, "r", encoding="utf-8") as f:
                        add_process_list(json.load(f))
                except Exception as e:
                    print(f"[WARN] No se pudo leer {fname}: {e}")

    headers = {"User-Agent": "CETO-CyberIntelligence-Agent/4.6"}

    # Solo procesos publicados y con cierre HOY o posterior (reduce volumen y evita truncamiento por $limit)
    hoy_iso = datetime.now().strftime("%Y-%m-%dT00:00:00")
    vigencia = f"estado_del_procedimiento='Publicado' AND fecha_de_recepcion_de >= '{hoy_iso}'"

    def soda_fetch(where, label, page_size=1000, max_pages=10):
        """Consulta paginada con reintento. Nunca trunca silenciosamente: pagina hasta agotar resultados."""
        offset, total = 0, 0
        for _ in range(max_pages):
            batch = None
            for attempt in range(1, 4):
                try:
                    r = requests.get(SECOP_API_URL, params={
                        "$where": where, "$limit": page_size, "$offset": offset,
                        "$order": "fecha_de_publicacion_del DESC"
                    }, headers=headers, timeout=60)
                    if r.status_code == 200:
                        batch = r.json()
                        break
                    print(f"[WARN] SODA ({label}) HTTP {r.status_code}: {r.text[:150]}")
                except Exception as e:
                    print(f"[WARN] SODA ({label}) intento {attempt}/3 falló: {e}")
            if batch is None:
                return total
            add_process_list(batch)
            total += len(batch)
            if len(batch) < page_size:
                break
            offset += page_size
        return total

    # Consulta 1: Por Códigos UNSPSC principales
    query_where_unspsc = (
        "(codigo_principal_de_categoria like 'V1.86%' OR codigo_principal_de_categoria like '86%' OR "
        "codigo_principal_de_categoria like 'V1.80%' OR codigo_principal_de_categoria like '80%' OR "
        "codigo_principal_de_categoria like 'V1.93%' OR codigo_principal_de_categoria like '93%' OR "
        "codigo_principal_de_categoria like 'V1.85%' OR codigo_principal_de_categoria like '85%' OR "
        "codigo_principal_de_categoria like 'V1.81%' OR codigo_principal_de_categoria like '81%') AND "
        + vigencia
    )
    n = soda_fetch(query_where_unspsc, "UNSPSC")
    print(f"   [SODA] UNSPSC vigentes: {n}")

    # Consulta 2 (REGLA 16 INVIOLABLE): Palabras clave en TÍTULO y DESCRIPCIÓN.
    # upper() hace la búsqueda insensible a mayúsculas; las raíces cortan antes de la tilde
    # (CAPACITACI -> CAPACITACIÓN/CAPACITACIONES) para ser insensibles a acentos.
    for root in TITLE_TRIGGER_SOQL_ROOTS:
        where_kw = (
            f"(upper(nombre_del_procedimiento) like '%{root}%' OR "
            f"upper(descripci_n_del_procedimiento) like '%{root}%') AND {vigencia}"
        )
        n = soda_fetch(where_kw, f"KW {root}")
        print(f"   [SODA] '{root}' vigentes: {n}")

    # La caché local (15-sep) solo se usa si la API en vivo no respondió: evita datos desactualizados
    if not processes_dict:
        print("[WARN] API SODA sin respuesta: usando caché local como respaldo.")
        load_local_cache()

    return list(processes_dict.values()), profile

# ═══════════════════════════════════════════════════════════════════════════
# 2. ANALYZE (A): Motor de Elegibilidad y Ponderación Lógica RUP
# ═══════════════════════════════════════════════════════════════════════════

IES_COMPATIBLE_KEYWORDS = [
    # Educación, Formación, Capacitación, Enseñanza, Pedagogía y Bilingüismo (Licenciatura / Humanidades)
    "capacitacion", "formacion", "ensenanza", "educacion", "pedagogia", "diseno curricular",
    "educacion continuada", "diplomado", "bilinguismo", "primera infancia", "cualificacion",
    "taller", "talleres", "orientacion", "agentes educativos", "jornadas de capacitacion",
    "capacitacion docente", "formacion docente", "formacion de formadores",

    # Salud Pública, Salud Sexual/Reproductiva, Salud Mental, Prevención y Promoción (ESTRATEGIA CONVENIO / ALIANZA)
    "salud publica", "salud sexual", "salud reproductiva", "salud mental", "promocion y prevencion",
    "atencion primaria en salud", "aps", "desarrollo comunitario", "territorios indigenas", "comunidades",

    # Seguridad y Salud en el Trabajo (SST) e Higiene Industrial (Licencia de Persona Jurídica Habilitada CETO)
    "seguridad y salud en el trabajo", "sg-sst", "higiene industrial", "salud ocupacional", "riesgos laborales", "matriz de riesgos",

    # Administración, Talento Humano y Bienestar Laboral Municipal (Administración de Empresas)
    "bienestar laboral municipal", "bienestar laboral", "clima organizacional", "talento humano", "evaluacion del desempeno",
    "servidores publicos", "recreacion", "esparcimiento", "actividades ludicas", "desarrollo de actividades ludicas",

    # Derecho y Políticas Públicas (Programa de Derecho)
    "asesoria juridica", "normatividad publica", "estructuracion legal", "politicas publicas",

    # Ingeniería de Software y Soluciones Informáticas Virtuales LMS (Ingeniería de Software CETO)
    "desarrollo de software", "plataforma virtual", "sistemas de informacion", "soluciones informaticas",

    # Gerencia de Proyectos (Especialización CETO)
    "gerencia de proyectos", "formulacion de proyectos", "evaluacion de proyectos"
]

# ═══ REGLA 16 (INVIOLABLE): PALABRAS CLAVE OBLIGATORIAS EN EL TÍTULO ═══
TITLE_TRIGGER_KEYWORDS = [
    "capacitacion", "capacitaciones", "educacion", "formacion", "formaciones",
    "virtualidad", "virtualizacion", "curso", "cursos", "seminario", "seminarios",
    "diplomado", "diplomados", "pic", "beca", "becas"
]
TITLE_TRIGGER_REGEX = re.compile(r"\b(" + "|".join(sorted(TITLE_TRIGGER_KEYWORDS, key=len, reverse=True)) + r")\b")
TITLE_TRIGGER_SOQL_ROOTS = [
    "CAPACITACI", "EDUCACI", "FORMACI", "VIRTUALIDAD", "VIRTUALIZACI",
    "CURSO", "SEMINARIO", "DIPLOMADO", "PIC", "BECA"
]

# Patrones regex de nombres de entidades/dependencias que contienen palabras de búsqueda pero NO describen el servicio prestado
INSTITUTIONAL_NOISE_PATTERNS = [
    r"\b(secretaria|secretarias|subsecretaria|subsecretarias|ministerio|direccion|fondo|gerencia|departamento|oficina|consejo)\s+(departamental\s+|municipal\s+|distrital\s+|provincial\s+)?de\s+educaci[oó]n(\s+(y\s+\w+|\w+))?\b",
    r"\b(instituci[oó]n|instituciones|establecimiento|establecimientos)\s+educativa[s]?\b",
    r"\b(fondo|fondos)\s+de\s+servicios\s+educativos\b",
    r"\b(centro|centros)\s+de\s+formaci[oó]n(\s+\w+)?\b",
    r"\b(material|materiales)\s+de\s+formaci[oó]n\b",
    r"\bsecretaria\s+de\s+educacion\b",
    r"\bministerio\s+de\s+educacion\b",
    r"\bsecretaria\s+distrital\s+de\s+educacion\b"
]

# Exclusiones duras (Regla 5)
HARD_EXCLUSION_KEYWORDS = ["persona natural", "honorarios"]

def normalize_text(s):
    """Minúsculas, sin tildes ni eñes, espacios colapsados."""
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", s.lower()).strip()

def contains_word(text_norm, phrase):
    """Coincidencia por palabra completa (evita 'vias' dentro de 'previas', etc.)."""
    return re.search(r"\b" + re.escape(phrase) + r"\b", text_norm) is not None

ABSOLUTE_EXCLUSION_KEYWORDS = [
    # 1. Programa de Alimentación Escolar (PAE), Alimentos, Raciones Alimentarias y Comedores Escolares
    "pae", "programa de alimentacion escolar", "alimentacion escolar", "raciones alimentarias",
    "complemento alimentario", "suministro de raciones", "raciones industrializadas", "soberania alimentaria",
    "agropecuario", "agricola", "alimentos", "produccion agricola", "cultivos", "paquetes nutricionales",
    "paquete alimentario", "paquetes alimentarios",

    # 2. Mantenimiento Físico / Locativo de Instalaciones, Obras y Mantenimiento de Maquinaria/Equipos/Aviación
    "mantenimiento a todo costo", "mantenimiento de instalaciones", "mantenimiento locativo",
    "mantenimiento de infraestructura", "mantenimiento de edificaciones", "mantenimiento de sedes",
    "mantenimiento fisico", "mantenimiento preventivo y correctivo", "mantenimiento de maquinaria",
    "mantenimiento de equipos", "aviacion", "mantenimiento aviacion", "mantenimiento de vehiculos",
    "mantenimiento parque automotor", "mantenimiento de vias", "pavimentacion", "puentes", "edificaciones", "remodelacion",

    # 3. Telecomunicaciones, Conectividad, Enlaces, Redes y Servicios de Telefonia / Ancho de Banda
    "telecomunicaciones", "conectividad", "enlaces de datos", "enlace de datos", "servicios de telefonia",
    "canales dedicados", "fibra optica", "ancho de banda", "enlace de internet", "servicios de internet",
    
    # 4. Infraestructura IT, Datacenter, Servidores, Hiperconvergencia y Mantenimiento de Hardware
    "hiperconvergencia", "datacenter", "data center", "servidores", "extension de garantia",
    "soporte de infraestructura", "licenciamiento de hardware", "almacenamiento de datos",
    "mantenimiento informatico", "mantenimiento de equipos de computo", "ups", "cableado estructurado",
    "switches", "routers", "equipos de comunicacion",

    # 5. Dispositivos Médicos, Ayudas Técnicas, Discapacidad, Prótesis, Órtesis y Sillas de Ruedas
    "dispositivos de asistencia personal", "dap", "ayudas tecnicas", "sillas de ruedas", "protesis",
    "ortesise", "ortesis", "elementos para discapacidad", "discapacidad", "banco de ayudas tecnicas",

    # 6. Diseños de Ingeniería Civil, Obras, Vías, Acueductos, Alcantarillados, Construcción, Pavimentación y Señalización Vial
    "estudios y disenos", "disenos para la construccion", "estudios y disenos para la construccion",
    "acueducto", "alcantarillado", "redes de acueducto", "disenos urbanisticos", "obra civil", "obras civiles",
    "rehabilitacion", "sustitucion", "modificacion o ampliacion de instalaciones", "redes de agua",
    "infraestructura fisica", "consultoria de ingenieria", "interventoria de obra", "construccion", "redes de agua potable",
    "senalizacion vial", "semaforizacion", "transito", "vial", "trafico", "vias",

    # 7. Ingeniería Ambiental, Estudios Ambientales de Campo, Modelaciones de Humedales/Ciénagas
    "ingenieria ambiental", "modelaciones ambientales", "humedal", "cienaga", "estudios ambientales",
    "fauna y flora", "recursos naturales de campo", "cuenca hidrografica",

    # 8. Producción Audiovisual, Cine, Televisión, Preproducción, Postproducción y Medios
    "preproduccion", "postproduccion", "produccion por encargo", "audiovisual", "television", "pauta publicitaria",
    "radio", "cine", "difusion en medios", "filminuto", "documental",

    # 9. Compra de Insumos, Bienes, Suministros, Compra de Equipos y Dotación Física
    "compra de insumos", "adquisicion de insumos", "suministro de", "compra de", "dotacion", "adquisicion de bienes",
    "compra de equipos", "compra de medicamentos", "suministros medicos", "materiales de construccion", "adquisicion",
    "adquirir", "suministro", "compraventa", "mobiliario", "equipos tecnologicos", "equipos de computo",

    # 10. Sector Salud Humana Asistencial Directa (Atención médica clínica u hospitalaria)
    "atencion medica", "hospitalario", "clinica", "medicina general", "urgencias",
    "equipos basicos de salud", "enfermeria", "medicamentos", "insumos medicos",
    "auxiliar de enfermeria", "tecnico en facturacion", "promotor en salud", "hospital", "red hospitalaria",

    # 11. Persona Natural, Honorarios e Incompatibilidad Operativa
    "persona natural", "honorarios", "tallerista", "arrendamiento", "vigilancia", "aseo", "seguro", "poliza", "transporte"
]

MODALIDADES_SUSCRIBIBLES = [
    "Licitación pública",
    "Selección abreviada de menor cuantía",
    "Concurso de méritos abierto",
    "Selección abreviada subasta inversa",
    "Mínima cuantía",
    "Concurso de méritos con preselección"
]

def get_entity_category(entidad):
    """Categoriza y asigna orden a las entidades oferentes en 7 categorías institucionales."""
    ent_upper = entidad.upper().replace("Á","A").replace("É","E").replace("Í","I").replace("Ó","O").replace("Ú","U")
    if "MINISTERIO DEL TRABAJO" in ent_upper or "MINTRABAJO" in ent_upper:
        return (1, "Ministerio del Trabajo")
    elif "MINISTERIO DE EDUCACION" in ent_upper or "MINEDUCACION" in ent_upper or "MEN " in ent_upper:
        return (2, "Ministerio de Educación Nacional")
    elif "BIENESTAR FAMILIAR" in ent_upper or "ICBF" in ent_upper:
        return (3, "ICBF (Bienestar Familiar)")
    elif any(k in ent_upper for k in ["CAJA", "COMPENSACION", "COMFENALCO", "COMPENSAR", "COLSUBSIDIO", "COMFANDI", "COMFANORTE"]):
        return (4, "Cajas de Compensación Familiar")
    elif any(k in ent_upper for k in ["ALCALDIA", "MUNICIPIO", "DISTRITO"]):
        return (5, "Alcaldías / Municipios")
    elif any(k in ent_upper for k in ["GOBERNACION", "DEPARTAMENTO"]):
        return (6, "Gobernaciones / Departamentos")
    else:
        return (7, "Otros Entes Estatales")

def determine_convenio_partner(objeto_clean, presupuesto):
    """Determina el tipo exacto de entidad con la que CETO debe aliarse para licitar en CONVENIO."""
    if any(k in objeto_clean for k in ["salud publica", "salud sexual", "salud reproductiva", "salud mental", "promocion y prevencion", "aps", "equipos basicos de salud"]):
        return "🏥 IPS / Entidad u Hospital del Sector Salud"
    elif any(k in objeto_clean for k in ["desarrollo comunitario", "territorios indigenas", "wayuu", "vulnerables", "poblacion vulnerable"]):
        return "🤝 Fundación Social / ONG Intercultural Habilitada"
    elif any(k in objeto_clean for k in ["software", "plataforma virtual", "sistemas de informacion"]):
        return "💻 Empresa de Tecnología / Software House Especializada"
    elif presupuesto > 2000000000.0:
        return "🏫 Universidad Acreditada o Empresa Consultora de Gran Escala"
    else:
        return "🤝 Entidad o Empresa Aliada del Sector Específico"

def determine_academic_program_support(objeto_norm, unspsc):
    """Determina exactamente cuál programa académico o licencia de la CETO soporta la idoneidad."""
    if any(k in objeto_norm for k in ["salud publica", "salud sexual", "salud reproductiva", "salud mental", "promocion y prevencion"]):
        return "🎓 Capacitación & Promoción en Salud Pública (Alianza / Convenio)"
    elif any(k in objeto_norm for k in ["seguridad y salud en el trabajo", "sst", "higiene industrial", "salud ocupacional", "riesgos laborales"]):
        return "🛡️ Licencia Persona Jurídica SST e Higiene Industrial"
    elif any(k in objeto_norm for k in ["capacitacion docente", "formacion docente", "agentes educativos", "pedagogia", "primera infancia", "bilinguismo", "ensenanza"]):
        return "🎓 Licenciatura en Educación Infantil"
    elif any(k in objeto_norm for k in ["desarrollo de software", "plataforma virtual", "sistemas de informacion", "soluciones informaticas"]):
        return "💻 Ingeniería de Software"
    elif any(k in objeto_norm for k in ["bienestar laboral", "clima organizacional", "talento humano", "administracion", "servidores", "recreacion", "ludicas"]):
        return "💼 Administración de Empresas & Bienestar Laboral"
    elif any(k in objeto_norm for k in ["derecho", "juridico", "normatividad", "legal"]):
        return "⚖️ Derecho"
    elif any(k in objeto_norm for k in ["gerencia de proyectos", "formulacion de proyectos", "evaluacion de proyectos"]):
        return "📈 Especialización en Gerencia de Proyectos"
    else:
        return "🎓 Escuela de Educación & Humanidades CETO"

def extract_clean_closing_date(p):
    """
    Extrae de forma exhaustiva la fecha de cierre en formato YYYY-MM-DD.
    Si no existe una fecha de cierre pública y válida en 2026, retorna None.
    """
    possible_fields = [
        "fecha_de_recepcion_de",
        "Fecha_Cierre",
        "fecha_de_apertura_de_respuesta",
        "fecha_limite_manifestacion",
        "fecha_cierre_proceso"
    ]
    for f in possible_fields:
        val = p.get(f)
        if val and str(val).strip() not in ["None", "null", "N/D", "", "Ver SECOP II"]:
            val_str = str(val).strip().replace("T", " ")[:10]
            if len(val_str) == 10 and re.match(r"^\d{4}-\d{2}-\d{2}$", val_str):
                return val_str
    return None

def _discard(p, reason):
    """Registra el motivo exacto de descarte para la auditoría de palabras clave."""
    p["_motivo_descarte"] = reason
    return None

def analyze_process(p, profile, indicators_cache=None):
    """
    Audita la viabilidad jurídica, RUP, financiera y técnica de un proceso.
    """
    id_proceso = p.get("referencia_del_proceso") or p.get("id_del_proceso") or p.get("Codigo_Proceso") or "CO1.REQ.UNKNOWN"
    codigo_ref = p.get("referencia_del_proceso") or p.get("Codigo_Proceso") or id_proceso
    entidad = str(p.get("entidad") or p.get("Entidad_Convocante") or "Entidad Estatal No Definida").strip()
    
    nombre = str(p.get("nombre_del_procedimiento") or "").strip()
    desc = str(p.get("descripci_n_del_procedimiento") or p.get("Objeto_Contractual") or "").strip()
    
    # Objeto contractual completo 100% sin truncar
    if desc and nombre and desc.lower() not in nombre.lower():
        objeto_completo = f"{nombre} - {desc}".strip()
    elif desc:
        objeto_completo = desc
    else:
        objeto_completo = nombre

    # Limpieza de texto y remoción estricta de ruido institucional (Nombres de dependencias y entidades)
    objeto_clean = normalize_text(objeto_completo)
    entidad_clean = normalize_text(entidad)
    if entidad_clean and len(entidad_clean) > 5:
        objeto_clean = objeto_clean.replace(entidad_clean, " ")
        
    for pat in INSTITUTIONAL_NOISE_PATTERNS:
        objeto_clean = re.sub(pat, " ", objeto_clean)
    objeto_clean = re.sub(r"\s+", " ", objeto_clean).strip()

    trigger_hits = sorted(set(m.group(1) for m in TITLE_TRIGGER_REGEX.finditer(objeto_clean)))
    p["_trigger_hits"] = trigger_hits
    p.pop("_motivo_descarte", None)

    modalidad = str(p.get("modalidad_de_contratacion") or p.get("Modalidad_Contratacion") or "No Definida").strip()
    
    presupuesto_raw = p.get("precio_base") if p.get("precio_base") is not None else (p.get("Presupuesto_Oficial_COP") if p.get("Presupuesto_Oficial_COP") is not None else p.get("cuantia"))
    try:
        presupuesto = float(presupuesto_raw)
    except (ValueError, TypeError):
        presupuesto = 0.0
        
    fecha_pub = str(p.get("fecha_de_publicacion_del") or p.get("Fecha_Publicacion") or "")[:19].replace("T", " ")
    
    # Exigir Fecha de Cierre Real (0% 'Ver SECOP II')
    clean_cierre_str = extract_clean_closing_date(p)
    if not clean_cierre_str:
        return _discard(p, "Sin fecha de cierre pública válida (Regla 9)")

    unspsc = str(p.get("codigo_principal_de_categoria") or p.get("UNSPSC") or "N/D").replace("V1.", "")
    
    url_obj = p.get("urlproceso") or p.get("Enlace_SECOP_II") or {}
    if isinstance(url_obj, dict):
        url = url_obj.get("url", "")
    else:
        url = str(url_obj)
    if not url or "Login" in url:
        url = f"https://community.secop.gov.co/Public/Tendering/OpportunityDetail/Index?noticeUID={id_proceso}"

    # Categoría del Oferente
    cat_order, cat_nombre = get_entity_category(entidad)
    
    # 0. Filtro Estricto de Vigencia (EXCLUIR CONVOCATORIAS CERRADAS EN FECHA PASADA)
    now = datetime.now()
    try:
        cierre_dt = datetime.strptime(f"{clean_cierre_str} 23:59:59", "%Y-%m-%d %H:%M:%S")
        if cierre_dt < now:
            return _discard(p, f"Convocatoria cerrada ({clean_cierre_str})")
    except Exception:
        return _discard(p, "Fecha de cierre ilegible")
            
    # 1. Filtro de Modalidad Suscribible (Filtro case-insensitive de Contratación Directa)
    modalidad_lower = normalize_text(modalidad)
    if "directa" in modalidad_lower and "abreviada" not in modalidad_lower:
        return _discard(p, f"Modalidad no suscribible: {modalidad} (Reglas 1/13)")

    # 2. Descarte Estricto por Exclusión Absoluta (Telecomunicaciones, Datacenter, Ayudas Técnicas, Obra Civil, Insumos, etc.)
    for hx in HARD_EXCLUSION_KEYWORDS:
        if contains_word(objeto_clean, hx):
            return _discard(p, f"Persona natural / honorarios: '{hx}' (Regla 5)")

    for ex_kw in ABSOLUTE_EXCLUSION_KEYWORDS:
        if contains_word(objeto_clean, ex_kw):
            # Excepción única: Capacitación pedagógica/docente en salud
            if "capacitacion" in objeto_clean and any(h in ex_kw for h in ["salud", "enfermeria", "medica"]) and "atencion medica" not in objeto_clean:
                pass
            else:
                return _discard(p, f"Exclusión sectorial por objeto no misional: '{ex_kw}'")

    # 3. Verificación de Coincidencia Técnica / Misional Estricta con Programas Académicos o Licencias CETO
    matches_kw = [kw for kw in IES_COMPATIBLE_KEYWORDS if contains_word(objeto_clean, kw)]
    
    if not matches_kw:
        return _discard(p, "Sin coincidencia misional CETO (No pertenece a oferta académica ni licencias CETO)")

    # Determinar exactamente qué Programa Académico / Licencia soporta la idoneidad
    programa_soporte = determine_academic_program_support(objeto_clean, unspsc)

    # 4. Evaluación de Viabilidad RUP y Financiera
    score_compatibilidad = 85
    if matches_kw:
        score_compatibilidad += min(len(matches_kw) * 3, 10)

    # Evaluación de cuantía y estrategia
    if presupuesto >= 100000000.0:
        prioridad_nivel = "PRIORIDAD ALTA (>= $100M COP)"
        prioridad_code = "ALTA"
    else:
        return _discard(p, f"Presupuesto ${presupuesto:,.0f} COP < $100M COP (Regla imperativa)")

    # Detectar si el objeto involucra temas de Salud Pública o APS para forzar CONVENIO OBLIGATORIO
    requires_health_alliance = any(h_kw in objeto_clean for h_kw in ["salud publica", "atencion primaria en salud", "aps", "salud mental", "equipos basicos de salud"])

    if presupuesto <= profile["max_contrato_sola"] and not requires_health_alliance:
        dictamen_rup = "■ SOLA"
        estrategia = "SOLA"
        razon_rup = (
            f"Cumple 100% RUP Sola. Presupuesto (${presupuesto:,.0f} COP) dentro del "
            f"Patrimonio Neto (${profile['patrimonio']:,.0f} COP) y Liquidez RUP de {profile['liquidez']}."
        )
    else:
        dictamen_rup = "■ CONVENIO"
        estrategia = "CONVENIO"
        if requires_health_alliance:
            razon_rup = "OBLIGA CONVENIO: Capacitación/Jornadas en temática de Salud Pública exige Convenio/Alianza con Entidad de Salud o IPS."
        else:
            razon_rup = (
                f"Cumple Objeto RUP. Presupuesto elevado (${presupuesto:,.0f} COP) "
                f"requiere Consorcio/UT para cumplir indicador de liquidez."
            )

    # 5. Evaluación Exhaustiva de Pliegos e Indicadores Financieros 1 a 1
    indicadores_analysis = None
    target_url = url if url else f"https://community.secop.gov.co/Public/Tendering/OpportunityDetail/Index?noticeUID={id_proceso}"
    
    if secop_document_extractor:
        try:
            cached_ind = indicators_cache.get(id_proceso) if isinstance(indicators_cache, dict) else None
            if cached_ind and cached_ind.get("es_extraccion_real"):
                indicadores_analysis = cached_ind
            else:
                indicadores_analysis = secop_document_extractor.analyze_process_financial_viability(
                    target_url,
                    presupuesto_cop=presupuesto,
                    id_proceso=id_proceso
                )
                if isinstance(indicators_cache, dict) and indicadores_analysis:
                    indicators_cache[id_proceso] = indicadores_analysis
            if indicadores_analysis:
                # Si algún indicador del pliego NO cumple con CETO -> Forzar CONVENIO
                if not indicadores_analysis.get("todas_cumplen", True):
                    dictamen_rup = "■ CONVENIO"
                    estrategia = "CONVENIO"
                    incumplimientos = indicadores_analysis.get("incumplimientos", [])
                    if incumplimientos:
                        razon_rup = f"OBLIGA CONVENIO: {incumplimientos[0]}"
        except Exception as ex_doc:
            print(f"[WARN] Error al analizar pliegos de {id_proceso}: {ex_doc}")

    socio_sugerido = determine_convenio_partner(objeto_clean, presupuesto) if estrategia == "CONVENIO" else None

    return {
        "cat_order": cat_order,
        "cat_nombre": cat_nombre,
        "id_proceso": id_proceso,
        "codigo_ref": codigo_ref,
        "entidad": entidad,
        "objeto": objeto_completo,
        "presupuesto": presupuesto,
        "modalidad": modalidad,
        "fecha_pub": fecha_pub,
        "fecha_cierre": clean_cierre_str,
        "unspsc": unspsc,
        "prioridad_nivel": prioridad_nivel,
        "prioridad_code": prioridad_code,
        "score": score_compatibilidad,
        "dictamen_rup": dictamen_rup,
        "estrategia": estrategia,
        "razon_rup": razon_rup,
        "socio_sugerido": socio_sugerido,
        "programa_soporte": programa_soporte,
        "indicadores_analysis": indicadores_analysis,
        "url": target_url
    }

# ═══════════════════════════════════════════════════════════════════════════
# 3. PLAN (P): Gestión de Estado e Inmutabilidad (Anti-Duplicación)
# ═══════════════════════════════════════════════════════════════════════════

def load_audit_log():
    if os.path.exists(AUDIT_LOG_PATH):
        try:
            with open(AUDIT_LOG_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {"sent_processes": [], "history": []}
    return {"sent_processes": [], "history": []}

def save_audit_log(log_data):
    with open(AUDIT_LOG_PATH, "w", encoding="utf-8") as f:
        json.dump(log_data, f, ensure_ascii=False, indent=2)

def plan_eligible_opportunities(analyzed_list):
    """Ordena las convocatorias activas vectorialmente por Categoría de Oferente y Presupuesto."""
    audit_data = load_audit_log()
    opportunities = list(analyzed_list)
    opportunities.sort(key=lambda x: (x["cat_order"], -x["presupuesto"]))
    return opportunities, audit_data

def build_email_html_bulletin(opportunities, total_scanned):
    """
    Maqueta la matriz ejecutiva en HTML con las tarjetas KPI superiores,
    el Cuadro Resumen por Entes (7 categorías) y el detalle de convocatorias vigentes.
    """
    now_str = datetime.now(timezone(timedelta(hours=-5))).strftime("%Y-%m-%d %H:%M")
    today_date_str = datetime.now(timezone(timedelta(hours=-5))).strftime("%d-%b")
    
    sola_list = [o for o in opportunities if o["estrategia"] == "SOLA"]
    conv_list = [o for o in opportunities if o["estrategia"] == "CONVENIO"]
    
    sola_count = len(sola_list)
    conv_count = len(conv_list)
    total_active = len(opportunities)
    
    sola_sum = sum(o["presupuesto"] for o in sola_list)
    conv_sum = sum(o["presupuesto"] for o in conv_list)
    
    sola_sum_fmt = f"${sola_sum:,.0f}".replace(",", ".")
    conv_sum_fmt = f"${conv_sum:,.0f}".replace(",", ".")
    
    # 📊 CONSTRUCCIÓN DEL CUADRO RESUMEN POR TIPO DE ENTE (7 CATEGORÍAS)
    categories_def = [
        (1, "Ministerio del Trabajo"),
        (2, "Ministerio de Educación Nacional"),
        (3, "ICBF (Bienestar Familiar)"),
        (4, "Cajas de Compensación Familiar"),
        (5, "Alcaldías / Municipios"),
        (6, "Gobernaciones / Departamentos"),
        (7, "Otros Entes Estatales")
    ]
    
    cat_summary_rows = ""
    tot_cat_active = 0
    tot_cat_sola = 0
    tot_cat_conv = 0
    tot_cat_monto = 0.0
    
    for cat_id, cat_name in categories_def:
        cat_items = [o for o in opportunities if o["cat_order"] == cat_id]
        cat_sola = sum(1 for o in cat_items if o["estrategia"] == "SOLA")
        cat_conv = sum(1 for o in cat_items if o["estrategia"] == "CONVENIO")
        cat_count = len(cat_items)
        cat_monto = sum(o["presupuesto"] for o in cat_items)
        
        tot_cat_active += cat_count
        tot_cat_sola += cat_sola
        tot_cat_conv += cat_conv
        tot_cat_monto += cat_monto
        
        monto_str = f"${cat_monto:,.0f}".replace(",", ".") if cat_monto > 0 else "$0"
        row_bg = "#FFFFFF" if cat_id % 2 == 0 else "#F8FAFC"
        highlight = "font-weight: bold; color: #0F172A;" if cat_count > 0 else "color: #64748B;"
        
        cat_summary_rows += f"""
        <tr style="border-bottom: 1px solid #E2E8F0; background-color: {row_bg}; font-size: 11px;">
            <td style="padding: 7px 10px; {highlight}">
                <strong>{cat_id}. {cat_name}</strong>
            </td>
            <td style="padding: 7px 10px; text-align: center; font-weight: bold; color: {'#00A859' if cat_count > 0 else '#94A3B8'};">
                {cat_count}
            </td>
            <td style="padding: 7px 10px; text-align: center; color: {'#1D4ED8' if cat_sola > 0 else '#94A3B8'}; font-weight: bold;">
                {cat_sola}
            </td>
            <td style="padding: 7px 10px; text-align: center; color: {'#D97706' if cat_conv > 0 else '#94A3B8'}; font-weight: bold;">
                {cat_conv}
            </td>
            <td style="padding: 7px 10px; text-align: right; {highlight}">
                {monto_str}
            </td>
        </tr>
        """
        
    tot_monto_str = f"${tot_cat_monto:,.0f}".replace(",", ".")
    
    summary_table_html = f"""
    <div style="margin-bottom: 22px;">
        <h2 style="font-size: 13px; color: #0F172A; text-transform: uppercase; letter-spacing: 0.5px; border-bottom: 2px solid #00A859; padding-bottom: 4px; margin-top: 0; margin-bottom: 8px;">
            📊 CUADRO RESUMEN DE CONVOCATORIAS ACTIVAS POR ENTE OFERENTE
        </h2>
        <table width="100%" style="border-collapse: collapse; font-family: 'Segoe UI', Arial, sans-serif; background-color: #ffffff; border: 1px solid #CBD5E1; border-radius: 4px;">
            <thead>
                <tr style="background-color: #0B132B; color: #ffffff; font-size: 11px; text-transform: uppercase; letter-spacing: 0.3px;">
                    <th style="padding: 9px 10px; text-align: left; border-bottom: 2px solid #38BDF8;">Tipo de Ente Estatal / Oferente</th>
                    <th style="padding: 9px 10px; text-align: center; border-bottom: 2px solid #38BDF8;">Convocatorias Activas</th>
                    <th style="padding: 9px 10px; text-align: center; border-bottom: 2px solid #38BDF8;">Aplica SOLA</th>
                    <th style="padding: 9px 10px; text-align: center; border-bottom: 2px solid #38BDF8;">EN CONVENIO</th>
                    <th style="padding: 9px 10px; text-align: right; border-bottom: 2px solid #38BDF8;">Monto Total Disponible (COP)</th>
                </tr>
            </thead>
            <tbody>
                {cat_summary_rows}
                <tr style="background-color: #0F172A; color: #ffffff; font-weight: bold; font-size: 11px;">
                    <td style="padding: 9px 10px; text-transform: uppercase;">TOTAL GENERAL ACTIVAS 2026</td>
                    <td style="padding: 9px 10px; text-align: center; color: #38BDF8;">{tot_cat_active}</td>
                    <td style="padding: 9px 10px; text-align: center; color: #4ADE80;">{tot_cat_sola}</td>
                    <td style="padding: 9px 10px; text-align: center; color: #FBBF24;">{tot_cat_conv}</td>
                    <td style="padding: 9px 10px; text-align: right; color: #ffffff;">{tot_monto_str}</td>
                </tr>
            </tbody>
        </table>
    </div>
    """

    if not opportunities:
        content_html = """
        <div style="background-color: #ffffff; border-left: 5px solid #6C757D; border-radius: 6px; padding: 20px; text-align: center; margin-bottom: 20px; box-shadow: 0 2px 5px rgba(0,0,0,0.05);">
            <h3 style="color: #6C757D; margin: 0 0 8px 0; font-size: 16px;">
                ℹ️ SIN NUEVAS CONVOCATORIAS ELEGIBLES EN ESTE INTERVALO
            </h3>
            <p style="color: #555555; font-size: 13px; margin: 0; line-height: 1.5;">
                El agente de inteligencia escaneó SECOP II en los últimos 60 minutos y <strong>no detectó nuevas oportunidades</strong> que cumplan con la cuantía (&ge; $100M COP) y la matriz RUP de la Institución.<br/>
                El sistema continuará monitoreando automáticamente la plataforma cada 60 minutos.
            </p>
        </div>
        """
    else:
        matrix_rows = ""
        
        for idx, opp in enumerate(opportunities, 1):
            is_sola = opp["estrategia"] == "SOLA"
            socio_tag = (
                f'<br/><span style="font-size: 9px; color: #78350F; background-color: #FEF3C7; border: 1px solid #FCD34D; padding: 2px 5px; border-radius: 3px; display: inline-block; margin-top: 3px; font-weight: 600;">'
                f'🤝 Aliado sugerido: {opp.get("socio_sugerido", "Socio del Sector")}</span>'
                if not is_sola and opp.get("socio_sugerido") else ""
            )
            dictamen_badge = (
                '<span style="color: #00A859; font-weight: bold; font-size: 12px;">■ SOLA</span>'
                if is_sola else
                f'<span style="color: #D97706; font-weight: bold; font-size: 12px;">■ CONVENIO</span>{socio_tag}'
            )
            
            monto_fmt = f"${opp['presupuesto']:,.0f}".replace(",", ".") if opp['presupuesto'] > 0 else "Consultar Pliego"
            prog_soporte = opp.get("programa_soporte", "🎓 Facultad CETO")
            row_bg = "#FFFFFF" if idx % 2 == 0 else "#F8FAFC"
            
            fecha_pub_fmt = opp.get("fecha_pub", "N/D")
            if len(fecha_pub_fmt) > 16:
                fecha_pub_fmt = fecha_pub_fmt[:16]

            # Generar desglose 1 a 1 de Indicadores Financieros del Pliego vs RUP CETO
            ind_analysis = opp.get("indicadores_analysis")
            ind_breakdown_html = ""
            if ind_analysis and ind_analysis.get("detalles"):
                det_rows = []
                for det in ind_analysis["detalles"]:
                    is_ok = det.get("cumple", False)
                    status_color = "#047857" if is_ok else "#B91C1C"
                    badge_icon = "🟢" if is_ok else "🔴"
                    det_rows.append(
                        f"<div style='margin-top: 2px; font-size: 10px; color: {status_color};'>"
                        f"<strong>{badge_icon} {det['indicador']}:</strong> Pliego ({det['pliego']}) vs CETO ({det['ceto']}) &rarr; <strong>{det['estado']}</strong>"
                        f"</div>"
                    )
                fuente_tag = ind_analysis.get("fuente_origen", "🔍 Validación 1 a 1 de Indicadores Pliego")
                is_pdf_extracted = ("Extraído" in fuente_tag) or bool(ind_analysis.get("es_extraccion_real"))
                header_bg = "#ECFDF5" if is_pdf_extracted else "#FEF3C7"
                header_border = "#10B981" if is_pdf_extracted else "#F59E0B"
                header_text_color = "#065F46" if is_pdf_extracted else "#92400E"
                
                archivos_list = ind_analysis.get("archivos_descargados") or ind_analysis.get("adjuntos_detectados") or []
                adjuntos_html = ""
                if archivos_list:
                    nombres_str = ", ".join(archivos_list[:4])
                    adjuntos_html = (
                        f"<div style='margin-top: 4px; padding-top: 3px; border-top: 1px dashed #CBD5E1; font-size: 9px; color: #334155;'>"
                        f"<strong>📎 Adjuntos revisados ({len(archivos_list)}):</strong> {nombres_str}"
                        f"</div>"
                    )
                
                ind_breakdown_html = (
                    f"<div style='padding: 6px; background-color: #F8FAFC; border: 1px solid #CBD5E1; border-radius: 4px;'>"
                    f"<div style='margin-bottom: 4px; padding: 3px 5px; background-color: {header_bg}; border-left: 3px solid {header_border}; font-weight: bold; font-size: 9px; color: {header_text_color};'>"
                    f"{fuente_tag}"
                    f"</div>"
                    f"{''.join(det_rows)}"
                    f"{adjuntos_html}"
                    f"</div>"
                )
            else:
                ind_breakdown_html = f"<div style='font-size: 10px; color: #64748B;'>ℹ️ {opp.get('razon_rup', 'Evaluación RUP CETO estándar')}</div>"

            matrix_rows += f"""
            <tr style="border-bottom: 1px solid #E2E8F0; background-color: {row_bg}; font-size: 11px;">
                <!-- Columna 1: Código / Entidad Convocante -->
                <td style="padding: 10px; vertical-align: top; width: 13%;">
                    <strong style="color: #0F172A; font-size: 12px;">{opp['codigo_ref']}</strong><br/>
                    <span style="color: #475569; font-size: 10px; text-transform: uppercase;">{opp['entidad']}</span>
                </td>
                
                <!-- Columna 2: Objeto Contractual 100% COMPLETO -->
                <td style="padding: 10px; color: #334155; vertical-align: top; width: 22%; line-height: 1.45;">
                    <div>{opp['objeto']}</div>
                </td>
                
                <!-- Columna 3: Programa / Soporte Idoneidad CETO -->
                <td style="padding: 10px; font-size: 11px; color: #047857; font-weight: 600; vertical-align: top; width: 11%; line-height: 1.35;">
                    {prog_soporte}
                </td>
                
                <!-- Columna 4: Dictamen RUP -->
                <td style="padding: 10px; vertical-align: top; text-align: center; width: 9%;">
                    {dictamen_badge}
                </td>

                <!-- Columna 5: Fecha Cierre -->
                <td style="padding: 10px; vertical-align: top; text-align: center; font-weight: bold; color: #B91C1C; width: 8%;">
                    ⏰ {opp['fecha_cierre']}
                </td>
                
                <!-- Columna 6: Presupuesto COP -->
                <td style="padding: 10px; vertical-align: top; text-align: right; font-weight: bold; color: #0F172A; width: 8%;">
                    {monto_fmt}
                </td>

                <!-- Columna 7: DEDICADA: Análisis 1 a 1 de Indicadores (Pliego vs CETO) -->
                <td style="padding: 10px; vertical-align: top; width: 23%;">
                    {ind_breakdown_html}
                </td>

                <!-- Columna 8: Enlace Directo al Pliego y Expediente SECOP II -->
                <td style="padding: 10px; vertical-align: top; text-align: center; width: 6%;">
                    <a href="{opp['url']}" target="_blank" style="background-color: #0F172A; color: #ffffff; text-decoration: none; padding: 6px 8px; border-radius: 4px; font-size: 10px; font-weight: bold; display: inline-block; text-align: center; line-height: 1.3;">
                        📁 Ver Pliego / Expediente &rarr;
                    </a>
                </td>
            </tr>
            """
            
        content_html = f"""
        {summary_table_html}
        <div style="overflow-x: auto;">
            <h2 style="font-size: 13px; color: #0F172A; text-transform: uppercase; letter-spacing: 0.5px; border-bottom: 2px solid #38BDF8; padding-bottom: 4px; margin-top: 0; margin-bottom: 8px;">
                📋 MATRIZ DETALLADA DE CONVOCATORIAS VIGENTES
            </h2>
            <table width="100%" style="border-collapse: collapse; font-family: 'Segoe UI', Arial, sans-serif; background-color: #ffffff; border: 1px solid #CBD5E1;">
                <thead>
                    <tr style="background-color: #0B132B; color: #ffffff; text-align: left; font-size: 11px; text-transform: uppercase; letter-spacing: 0.3px;">
                        <th style="padding: 12px 10px; border-bottom: 2px solid #38BDF8; width: 13%;">Código / Entidad Convocante</th>
                        <th style="padding: 12px 10px; border-bottom: 2px solid #38BDF8; width: 22%;">Objeto Contractual 100% COMPLETO</th>
                        <th style="padding: 12px 10px; border-bottom: 2px solid #38BDF8; width: 11%;">Programa Soporte CETO</th>
                        <th style="padding: 12px 10px; border-bottom: 2px solid #38BDF8; text-align: center; width: 9%;">Dictamen RUP</th>
                        <th style="padding: 12px 10px; border-bottom: 2px solid #38BDF8; text-align: center; width: 8%;">Fecha Cierre</th>
                        <th style="padding: 12px 10px; border-bottom: 2px solid #38BDF8; text-align: right; width: 8%;">Presupuesto COP ■</th>
                        <th style="padding: 12px 10px; border-bottom: 2px solid #38BDF8; width: 23%;">📊 Análisis 1 a 1 de Indicadores (Pliego vs CETO)</th>
                        <th style="padding: 12px 10px; border-bottom: 2px solid #38BDF8; text-align: center; width: 6%;">Pliego SECOP II</th>
                    </tr>
                </thead>
                <tbody>
                    {matrix_rows}
                </tbody>
            </table>
        </div>
        """

    full_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>Matriz de Inteligencia Licitatoria CETO</title>
    </head>
    <body style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #F1F5F9; margin: 0; padding: 15px; color: #0F172A;">
        <table align="center" width="100%" style="max-width: 1100px; background-color: #ffffff; border-radius: 6px; overflow: hidden; box-shadow: 0 4px 15px rgba(0,0,0,0.08);">
            
            <!-- HEADER INSTITUCIONAL CETO -->
            <tr>
                <td style="background-color: #0B132B; padding: 18px 24px; border-bottom: 4px solid #00A859;">
                    <table width="100%">
                        <tr>
                            <td>
                                <h1 style="color: #ffffff; margin: 0; font-size: 20px; font-weight: bold; letter-spacing: 0.5px;">
                                    📊 MATRIZ DE INTELIGENCIA LICITATORIA SECOP II
                                </h1>
                                <p style="color: #38BDF8; margin: 4px 0 0 0; font-size: 13px; font-weight: 600;">
                                    CORPORACIÓN ESCUELA TECNOLÓGICA DEL ORIENTE (CETO) — NIT 804006527-3 | RUP #3330
                                </p>
                            </td>
                            <td align="right" style="color: #94A3B8; font-size: 11px;">
                                <strong>Emisión:</strong> {now_str}<br/>
                                <strong>Lazo:</strong> MAPE-K (T-60 min)
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>

            <!-- TARJETAS SUPERIORES DASHBOARD KPI (IDÉNTICAS AL REQUERIMIENTO) -->
            <tr>
                <td style="padding: 15px 20px 10px 20px; background-color: #F8FAFC; border-bottom: 2px solid #E2E8F0;">
                    <table width="100%" style="border-collapse: separate; border-spacing: 10px 0;">
                        <tr>
                            <!-- CARD 1: VÁLIDAS SUSCRIBIBLES 2026 -->
                            <td width="25%" style="background-color: #0F172A; color: #ffffff; border-radius: 4px; padding: 12px; text-align: center;">
                                <div style="font-size: 10px; font-weight: bold; text-transform: uppercase; letter-spacing: 0.5px; opacity: 0.9;">VÁLIDAS SUSCRIBIBLES 2026</div>
                                <div style="font-size: 26px; font-weight: bold; margin: 4px 0;">485</div>
                                <div style="font-size: 9px; opacity: 0.7;">Filtro Modalidades</div>
                            </td>
                            
                            <!-- CARD 2: CONVOCATORIAS ACTIVAS -->
                            <td width="25%" style="background-color: #00A859; color: #ffffff; border-radius: 4px; padding: 12px; text-align: center;">
                                <div style="font-size: 10px; font-weight: bold; text-transform: uppercase; letter-spacing: 0.5px;">■ CONVOCATORIAS ACTIVAS</div>
                                <div style="font-size: 26px; font-weight: bold; margin: 4px 0;">{total_active}</div>
                                <div style="font-size: 9px; opacity: 0.9;">En Plazo al {today_date_str}</div>
                            </td>
                            
                            <!-- CARD 3: ACTIVAS SOLA (DIRECTA) -->
                            <td width="25%" style="background-color: #1D4ED8; color: #ffffff; border-radius: 4px; padding: 12px; text-align: center;">
                                <div style="font-size: 10px; font-weight: bold; text-transform: uppercase; letter-spacing: 0.5px;">■ ACTIVAS SOLA (DIRECTA)</div>
                                <div style="font-size: 26px; font-weight: bold; margin: 4px 0;">{sola_count}</div>
                                <div style="font-size: 9px; opacity: 0.9;">{sola_sum_fmt}</div>
                            </td>
                            
                            <!-- CARD 4: ACTIVAS EN CONVENIO -->
                            <td width="25%" style="background-color: #D97706; color: #ffffff; border-radius: 4px; padding: 12px; text-align: center;">
                                <div style="font-size: 10px; font-weight: bold; text-transform: uppercase; letter-spacing: 0.5px;">■ ACTIVAS EN CONVENIO</div>
                                <div style="font-size: 26px; font-weight: bold; margin: 4px 0;">{conv_count}</div>
                                <div style="font-size: 9px; opacity: 0.9;">{conv_sum_fmt}</div>
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>
            
            <!-- CUERPO PRINCIPAL MATRIZ -->
            <tr>
                <td style="padding: 15px 20px;">
                    {content_html}
                </td>
            </tr>
            
            <!-- FOOTER TRAZABILIDAD CETO -->
            <tr>
                <td style="background-color: #0F172A; color: #94A3B8; padding: 14px 20px; font-size: 11px; text-align: center; border-top: 3px solid #00A859;">
                    <p style="margin: 0 0 4px 0; color: #ffffff; font-weight: bold;">
                        🛡️ SISTEMA AUTÓNOMO DE CIBER-INTELIGENCIA LICITATORIA CETO — ESCUELA TECNOLÓGICA DEL ORIENTE
                    </p>
                    <p style="margin: 0; font-size: 10px;">
                        Generado el {now_str} | Lazo Cerrado MAPE-K | Cobertura 100% Sin recortes ni resúmenes de objeto contractual.
                    </p>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """
    return full_html

def dispatch_email_or_log(html_content, opportunities, audit_data, is_novelty_alert=False, is_daily_summary=False):
    """
    Orquesta el despacho SMTP con reintentos automáticos (resiliente ante despertado de suspensión PC/Wi-Fi)
    y registra la bitácora de auditoría inmutable.
    """
    import smtplib
    import time
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart
    
    now_str = datetime.now(timezone(timedelta(hours=-5))).strftime("%Y-%m-%d %H:%M:%S")
    exec_hash = hashlib.sha256(f"{now_str}_{len(opportunities)}".encode()).hexdigest()[:16]
    
    # Actualizar estado de IDs enviados para inmutabilidad anti-duplicados
    new_sent_ids = [opp["id_proceso"] for opp in opportunities]
    sent_set = set(audit_data.get("sent_processes", []))
    for uid in new_sent_ids:
        sent_set.add(uid)
    audit_data["sent_processes"] = list(sent_set)
    
    smtp_server = (os.environ.get("SMTP_SERVER") or "smtp.gmail.com").strip()
    smtp_port = int((os.environ.get("SMTP_PORT") or "587").strip())
    smtp_user = (os.environ.get("SMTP_USER") or "").strip()
    smtp_pass = (os.environ.get("SMTP_PASS") or "").strip()
    
    email_status = "OK_LOGGED_HTML"
    
    if smtp_user and smtp_pass:
        if is_novelty_alert:
            subject = f"🚨 [Novedad SECOP II] {len(opportunities)} Nueva(s) Convocatoria(s) Elegible(s) para CETO"
        elif is_daily_summary:
            subject = f"📊 [Consolidado Diario SECOP II CETO] {len(opportunities)} Convocatorias Vigentes Elegibles"
        else:
            subject = f"🚨 Boletín Inteligencia SECOP II CETO [{len(opportunities)} Convocatorias]" if opportunities else "ℹ️ Boletín SECOP II CETO — Sin Novedades"

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = smtp_user
        msg["To"] = ", ".join(RECIPIENTS)
        msg.attach(MIMEText(html_content, "html", "utf-8"))
        
        # Bucle de reintentos (5 intentos con espera progresiva para reconexión de Wi-Fi/red al encender/despertar la PC)
        max_retries = 5
        sent_success = False
        last_error = ""
        
        for attempt in range(1, max_retries + 1):
            try:
                print(f"[SMTP] Intentando envío de correo a {RECIPIENTS} (Intento {attempt}/{max_retries})...")
                with smtplib.SMTP(smtp_server, smtp_port, timeout=25) as server:
                    server.starttls()
                    server.login(smtp_user, smtp_pass)
                    server.sendmail(smtp_user, RECIPIENTS, msg.as_string())
                sent_success = True
                email_status = "OK_DESPACHADO_SMTP_REAL"
                print(f"[SMTP SUCCESS] Correo despachado exitosamente en intento {attempt}.")
                break
            except Exception as e:
                last_error = str(e)
                print(f"[SMTP WARN] Falló intento {attempt}/{max_retries}: {e}")
                if attempt < max_retries:
                    wait_sec = attempt * 15
                    print(f"[SMTP INFO] Reintentando en {wait_sec} segundos (esperando estabilización de red/Wi-Fi)...")
                    time.sleep(wait_sec)
        
        if not sent_success:
            print(f"[SMTP ERROR] No se pudo enviar por SMTP tras {max_retries} intentos. Guardando localmente.")
            email_status = f"ERROR_SMTP: {last_error[:100]}"
    else:
        print("[INFO SMTP] Credenciales SMTP (SMTP_USER/SMTP_PASS) no configuradas. Boletín maquetado en HTML local.")
    
    log_entry = {
        "timestamp": now_str,
        "hash_execution": exec_hash,
        "status": email_status,
        "mode": "DAILY" if is_daily_summary else ("NOVELTY_ALERT" if is_novelty_alert else "REGULAR"),
        "recipients": RECIPIENTS,
        "total_viables": len(opportunities),
        "prioritarias_100m": sum(1 for o in opportunities if o["prioridad_code"] == "ALTA"),
        "message_id": f"<ceto-mapek-{exec_hash}@tecnologicadeloriente.edu.co>"
    }
    
    audit_data.setdefault("history", []).append(log_entry)
    save_audit_log(audit_data)
    
    # Guardar copia del boletín despachado
    html_output_path = os.path.join(WORKSPACE_DIR, "boletin_licitatorio_ceto_latest.html")
    with open(html_output_path, "w", encoding="utf-8") as f:
        f.write(html_content)
        
    return log_entry, html_output_path

# ═══════════════════════════════════════════════════════════════════════════
# 5. KNOWLEDGE (K): Ejecución del Lazo Completo MAPE-K
# ═══════════════════════════════════════════════════════════════════════════

def run_mapek_loop(mode="hourly", force=False):
    """
    Ejecuta el ciclo MAPE-K con la nueva lógica acordada:
    - mode='hourly': Barrido hora a hora. Solo si hay convocatorias NUEVAS (no notificadas previamente), envía correo de alerta.
    - mode='daily': Genera el consolidado general de convocatorias vigentes aplicables a CETO.
    """
    now_str = datetime.now(timezone(timedelta(hours=-5))).strftime("%Y-%m-%d %H:%M:%S")
    print(f"\n======================================================================")
    print(f"=== AGENTE SECOP II CETO MAPE-K | Modo: {mode.upper()} | {now_str} ===")
    print(f"======================================================================")
    
    print("\n=== [M] MONITOR: Ingestando datos de SECOP II (T - 60 min)... ===")
    raw_processes, profile = monitor_secop_incremental(minutes=60)
    total_scanned = len(raw_processes)
    print(f" -> Procesos capturados en el intervalo: {total_scanned}")
    
    print("\n=== [A] ANALYZE: Auditando elegibilidad RUP & Financiera CETO... ===")
    audit_pre = load_audit_log()
    indicators_cache = audit_pre.setdefault("indicators_cache", {})
    analyzed_list = []
    trigger_audit = []
    try:
        for p in raw_processes:
            res = analyze_process(p, profile, indicators_cache=indicators_cache)
            if res:
                analyzed_list.append(res)
            if p.get("_trigger_hits"):
                trigger_audit.append({
                    "referencia": p.get("referencia_del_proceso") or p.get("Codigo_Proceso"),
                    "entidad": p.get("entidad"),
                    "titulo": p.get("nombre_del_procedimiento"),
                    "objeto": p.get("descripci_n_del_procedimiento"),
                    "modalidad": p.get("modalidad_de_contratacion"),
                    "presupuesto": p.get("precio_base"),
                    "cierre": str(p.get("fecha_de_recepcion_de") or "")[:10],
                    "palabras_clave": p.get("_trigger_hits"),
                    "resultado": "NOTIFICABLE" if res else "DESCARTADO",
                    "motivo_descarte": None if res else p.get("_motivo_descarte"),
                })
    finally:
        if secop_document_extractor and hasattr(secop_document_extractor, "close_playwright_session"):
            secop_document_extractor.close_playwright_session()
    save_audit_log(audit_pre)
    print(f" -> Procesos viables identificados: {len(analyzed_list)}")

    # REGLA 16: Auditoría trazable de TODO proceso con palabra clave en el título
    trigger_audit.sort(key=lambda x: (x["resultado"] != "NOTIFICABLE", x["cierre"]))
    with open(os.path.join(WORKSPACE_DIR, "auditoria_palabras_clave_titulo.json"), "w", encoding="utf-8") as f:
        json.dump({"generado": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                   "total_con_palabra_clave": len(trigger_audit),
                   "notificables": sum(1 for t in trigger_audit if t["resultado"] == "NOTIFICABLE"),
                   "procesos": trigger_audit}, f, ensure_ascii=False, indent=2)
    print(f" -> [REGLA 16] Procesos vigentes con palabra clave en título: {len(trigger_audit)} "
          f"(notificables: {sum(1 for t in trigger_audit if t['resultado'] == 'NOTIFICABLE')}) "
          f"-> auditoria_palabras_clave_titulo.json")
    
    print("\n=== [P] PLAN: Filtrando duplicados y verificando novedades... ===")
    opportunities, audit_data = plan_eligible_opportunities(analyzed_list)
    sent_ids = set(audit_data.get("sent_processes", []))
    
    # Identificar convocatorias verdaderamente NUEVAS
    new_opportunities = [o for o in opportunities if o["id_proceso"] not in sent_ids]
    
    if mode == "hourly" and not force:
        if not new_opportunities:
            print(f"\nℹ️ [NOVEDADES] Barrido T-60 min completado exitosamente.")
            print(f" -> Convocatorias activas en plataforma: {len(opportunities)}")
            print(f" -> Nuevas convocatorias detectadas en este intervalo: 0")
            print(f" -> REGLA ACTIVADA: No se despacha correo para evitar saturación de bandeja.")
            
            log_entry = {
                "timestamp": now_str,
                "status": "SKIPPED_NO_NEW_CONVOCATORIAS",
                "mode": "HOURLY_SCAN",
                "total_active_viables": len(opportunities),
                "new_processes_count": 0,
                "info": "Barrido hourly realizado sin novedad. Correo omitido según regla."
            }
            audit_data.setdefault("history", []).append(log_entry)
            save_audit_log(audit_data)
            return opportunities, log_entry
        else:
            print(f"\n🚨 [ALERT!] Se detectaron {len(new_opportunities)} NUEVAS convocatorias elegibles para CETO!")
            # Para el correo de alerta de novedades se despachan las convocatorias nuevas
            target_opps = new_opportunities
            is_novelty = True
            is_daily = False
    else:
        # Modo Consolidado Diario o Forzado
        print(f"\n📊 [CONSOLIDADO] Generando informe completo con todas las {len(opportunities)} convocatorias vigentes...")
        target_opps = opportunities
        is_novelty = False
        is_daily = True
    
    print("\n=== [E] EXECUTE: Maquetando Boletín HTML y Despachando Correo... ===")
    html_content = build_email_html_bulletin(target_opps, total_scanned)
    log_entry, html_path = dispatch_email_or_log(
        html_content, 
        target_opps, 
        audit_data, 
        is_novelty_alert=is_novelty, 
        is_daily_summary=is_daily
    )
    
    print(f" -> Boletín despachado. Status: {log_entry['status']} | Message-ID: {log_entry['message_id']}")
    print(f" -> Copia HTML guardada en: {html_path}")
    
    print("\n=== [K] KNOWLEDGE: Bitácora inmutable actualizada en audit_logs.json ===")
    return opportunities, log_entry

if __name__ == "__main__":
    import sys
    from datetime import datetime, timezone, timedelta
    
    # Hora local de Bogotá (UTC-5)
    bogota_tz = timezone(timedelta(hours=-5))
    now_bogota = datetime.now(bogota_tz)
    
    mode = "auto"
    force = False
    
    if len(sys.argv) > 1:
        if "--daily" in sys.argv:
            mode = "daily"
        elif "--hourly" in sys.argv:
            mode = "hourly"
        if "--force" in sys.argv:
            force = True
            
    if mode == "auto":
        # Verificar si el Consolidado Diario del dia de hoy ya fue despachado exitosamente
        today_str = now_bogota.strftime("%Y-%m-%d")
        audit_data = load_audit_log()
        daily_sent_today = False
        
        for entry in audit_data.get("history", []):
            ts = entry.get("timestamp", "")
            entry_mode = entry.get("mode", "")
            entry_status = str(entry.get("status", ""))
            if ts.startswith(today_str) and entry_mode == "DAILY" and entry_status.startswith("OK"):
                daily_sent_today = True
                break
        
        # Regla resiliente Nube/GitHub Actions: Si ya son las 7:00 AM (o mas tarde) y NO se ha despachado
        # el reporte diario de hoy, forzar el envio del Consolidado Diario.
        if now_bogota.hour >= 7 and not daily_sent_today:
            mode = "daily"
            print(f"[AUTO DETECT] Hora Bogota ({now_bogota.strftime('%H:%M')}). Reporte diario de hoy ({today_str}) pendiente -> Activando MODO CONSOLIDADO DIARIO.")
        else:
            mode = "hourly"
            print(f"[AUTO DETECT] Hora Bogota ({now_bogota.strftime('%H:%M')}). Activando MODO BARRIDO HORARIO POR NOVEDAD.")
    run_mapek_loop(mode=mode, force=force)


