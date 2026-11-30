import requests
import json

BASE_URL = "https://www.datos.gov.co/resource/p6dx-8zbt.json"

entities = ["MINISTERIO DEL TRABAJO", "MINISTERIO DE EDUCACION", "BIENESTAR FAMILIAR", "ICBF"]

print("=== VERIFICACIÓN EXHAUSTIVA DE SECOP II ===")

total_encontrados = 0
resumen_entidades = {}

for ent in entities:
    # 1. Buscar todos los publicados
    params = {
        "$where": f"upper(entidad) like '%{ent}%' AND estado_del_procedimiento='Publicado'",
        "$limit": 2000,
        "$order": "fecha_de_publicacion_del DESC"
    }
    r = requests.get(BASE_URL, params=params, timeout=15)
    if r.status_code == 200:
        data = r.json()
        print(f"\n[+] Entidad: '{ent}' -> Encontrados Publicados Vigentes: {len(data)}")
        total_encontrados += len(data)
        
        # Guardar algunos ejemplos
        ejemplos = []
        for d in data[:5]:
            ejemplos.append({
                "referencia": d.get("referencia_del_proceso") or d.get("id_del_proceso"),
                "entidad": d.get("entidad"),
                "objeto": d.get("nombre_del_procedimiento", "")[:100],
                "precio": d.get("precio_base"),
                "modalidad": d.get("modalidad_de_contratacion"),
                "fecha_pub": d.get("fecha_de_publicacion_del")
            })
        resumen_entidades[ent] = {
            "total_publicados": len(data),
            "ejemplos": ejemplos
        }

print("\n-----------------------------------------------------")
print(f"TOTAL PROCESOS PUBLICADOS ENCONTRADOS: {total_encontrados}")
