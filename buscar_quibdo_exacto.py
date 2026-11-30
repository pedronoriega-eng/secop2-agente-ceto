import requests
import json
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

url = "https://www.datos.gov.co/resource/p6dx-8zbt.json"

params = {
    "$where": "referencia_del_proceso like '%026-2026%' or referencia_del_proceso like '%MQ-SAM%' or (entidad like '%QUIBD%' and descripci_n_del_procedimiento like '%CAPACITA%')",
    "$limit": 50,
    "$order": "fecha_de_publicacion_del DESC"
}

r = requests.get(url, params=params)
print(f"Status: {r.status_code}")
items = r.json()
print(f"Encontrados: {len(items)}")

for p in items:
    print("---")
    print("Ref:", p.get("referencia_del_proceso"))
    print("Entidad:", p.get("entidad"))
    print("Objeto:", (p.get("descripci_n_del_procedimiento") or p.get("nombre_del_procedimiento"))[:120])
    print("UNSPSC:", p.get("codigo_principal_de_categoria"))
    print("Modalidad:", p.get("modalidad_de_contratacion"))
    print("Estado:", p.get("estado_del_procedimiento"))
    print("Fecha Pub:", p.get("fecha_de_publicacion_del"))
    print("Fecha Cierre:", p.get("fecha_de_recepcion_de"))
