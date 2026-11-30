import requests
import json
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

url = "https://www.datos.gov.co/resource/p6dx-8zbt.json"

params = {
    "$where": "referencia_del_proceso like '%MQ-SAM-026-2026%' or descripci_n_del_procedimiento like '%MQ-SAM-026-2026%' or nombre_del_procedimiento like '%MQ-SAM-026-2026%'",
    "$limit": 50
}

r = requests.get(url, params=params)
print(f"Status: {r.status_code}")
items = r.json()
print(f"Encontrados por codigo exacto: {len(items)}")
if len(items) == 0:
    # Buscar por texto en Quibdó
    params2 = {
        "$where": "descripci_n_del_procedimiento like '%SALUD%PUB%' and descripci_n_del_procedimiento like '%CAPACITA%'",
        "$limit": 50
    }
    r2 = requests.get(url, params=params2)
    items = r2.json()
    print(f"Encontrados por Salud Publica + Capacitacion: {len(items)}")

for p in items:
    print("---")
    print("Ref:", p.get("referencia_del_proceso"))
    print("Entidad:", p.get("entidad"))
    print("Objeto:", p.get("descripci_n_del_procedimiento") or p.get("nombre_del_procedimiento"))
    print("UNSPSC:", p.get("codigo_principal_de_categoria"))
    print("Modalidad:", p.get("modalidad_de_contratacion"))
    print("Estado:", p.get("estado_del_procedimiento"))
    print("Fecha Pub:", p.get("fecha_de_publicacion_del"))
    print("Fecha Cierre:", p.get("fecha_de_recepcion_de"))
