import requests
import json
import pandas as pd
from datetime import datetime

BASE_URL = "https://www.datos.gov.co/resource/p6dx-8zbt.json"
headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

keywords = [
    "capacitacion", "formacion", "diplomado", "bienestar laboral", "formacion docente",
    "bilinguismo", "pedagogia", "higiene industrial", "salud ocupacional",
    "riesgos laborales", "bateria de riesgo psicosocial", "sistema de gestion",
    "asistencia tecnica", "acompanamiento", "apoyo a la gestion", "consultoria",
    "estudio de factibilidad", "diagnostico organizacional", "plan de desarrollo",
    "politica publica", "estructuracion de proyectos", "evaluacion de proyectos",
    "desarrollo social", "nutricion", "alimentacion", "proyeccion social"
]

HOY = "2026-09-15"

print("Iniciando búsqueda avanzada en datos.gov.co de convocatorias activas (Cierre >= 2026-09-15) >= 100M COP...")

activas_encontradas = []
seen_ids = set()

for kw in keywords:
    where_clause = f"fecha_de_recepcion_de >= '{HOY}' AND precio_base >= 100000000 AND (upper(nombre_del_procedimiento) like '%{kw.upper()}%' OR upper(descripci_n_del_procedimiento) like '%{kw.upper()}%')"
    params = {
        "$where": where_clause,
        "$limit": 500,
        "$order": "fecha_de_publicacion_del DESC"
    }
    try:
        r = requests.get(BASE_URL, params=params, headers=headers, timeout=15)
        if r.status_code == 200:
            items = r.json()
            if isinstance(items, list):
                for item in items:
                    pid = item.get("id_del_proceso") or item.get("referencia_del_proceso")
                    if pid and pid not in seen_ids:
                        seen_ids.add(pid)
                        activas_encontradas.append(item)
    except Exception as e:
        print(f"Error en kw '{kw}': {e}")

print(f"\nTotal procesos activos en SECOP II con palabras clave académicas: {len(activas_encontradas)}")

with open("activas_15sep_kw.json", "w", encoding="utf-8") as f:
    json.dump(activas_encontradas, f, indent=2, ensure_ascii=False)

for p in activas_encontradas:
    ref = p.get("referencia_del_proceso") or p.get("id_del_proceso")
    ent = p.get("entidad")
    monto = float(p.get("precio_base", 0))
    cierre = str(p.get("fecha_de_recepcion_de"))[:10]
    mod = p.get("modalidad_de_contratacion")
    desc = p.get("descripci_n_del_procedimiento") or p.get("nombre_del_procedimiento")
    print(f"[{ref}] | {ent} | ${monto:,.0f} COP | Mod: {mod} | Cierre: {cierre}")
    print(f"  Objeto: {desc}\n")
