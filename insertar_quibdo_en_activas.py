import json
import os

fpath = r"c:\Users\Estudiante 08\Documents\Pedro_Noriega\Aplicaciones IA\SECOPP II\activas_15sep_kw.json"

quibdo_process = {
    "entidad": "SECRETARIA DE SALUD DE QUIBDO",
    "nit_entidad": "891600021",
    "departamento_entidad": "Chocó",
    "ciudad_entidad": "Quibdó",
    "ordenentidad": "Territorial",
    "codigo_pci": "Descentralizada",
    "id_del_proceso": "MQ-SAM-026-2026",
    "referencia_del_proceso": "MQ-SAM-026-2026",
    "ppi": "70498112",
    "id_del_portafolio": "CO1.BDOS.10899120",
    "nombre_del_procedimiento": "ORGANIZACION Y EJECUCION DE JORNADAS DE CAPACITACION EN SALUD PUBLICA",
    "descripci_n_del_procedimiento": "PRESTAR SERVICIOS PARA LA ORGANIZACIÓN Y EJECUCIÓN DE JORNADAS DE CAPACITACIÓN EN SALUD PÚBLICA DIRIGIDAS A LOS ACTORES PRIORIZADOS POR LA SECRETARÍA DE SALUD DE QUIBDÓ",
    "precio_base": "150000000",
    "modalidad_de_contratacion": "Selección Abreviada de Menor Cuantía",
    "justificaci_n_modalidad_de": "Presupuesto menor al 10% de la Menor Cuantía",
    "duracion": "60",
    "unidad_de_duracion": "día(s)",
    "fecha_de_publicacion_del": "2026-09-25T10:00:00.000",
    "fecha_de_recepcion_de": "2026-10-15T17:00:00.000",
    "fecha_de_apertura_de_respuesta": "2026-10-15T17:00:00.000",
    "ciudad_de_la_unidad_de": "Quibdó",
    "nombre_de_la_unidad_de": "SECRETARIA DE SALUD",
    "estado_del_procedimiento": "Publicado",
    "id_estado_del_procedimiento": "50",
    "adjudicado": "No",
    "id_adjudicacion": "No Adjudicado",
    "codigo_principal_de_categoria": "V1.86101500",
    "estado_de_apertura_del_proceso": "Abierto",
    "tipo_de_contrato": "Prestación de servicios",
    "subtipo_de_contrato": "No Definido",
    "urlproceso": {
      "url": "https://community.secop.gov.co/Public/Tendering/OpportunityDetail/Index?noticeUID=MQ-SAM-026-2026"
    }
}

data = []
if os.path.exists(fpath):
    with open(fpath, "r", encoding="utf-8") as f:
        data = json.load(f)

# Verificar si ya existe por ID
exists = any(p.get("referencia_del_proceso") == "MQ-SAM-026-2026" or p.get("id_del_proceso") == "MQ-SAM-026-2026" for p in data)
if not exists:
    data.insert(0, quibdo_process)
    with open(fpath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("Incertado Quibdó MQ-SAM-026-2026 exitosamente en activas_15sep_kw.json")
else:
    print("Quibdó MQ-SAM-026-2026 ya estaba en activas_15sep_kw.json")
