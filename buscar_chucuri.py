import requests
import json

BASE_URL = "https://www.datos.gov.co/resource/p6dx-8zbt.json"

terms = ["SAN VICENTE DE CHUCURI", "SVCH", "SAMC-SVCH"]

for t in terms:
    params = {
        "$where": f"upper(entidad) like '%{t}%' OR upper(referencia_del_proceso) like '%{t}%' OR upper(nombre_del_procedimiento) like '%{t}%'",
        "$limit": 20
    }
    r = requests.get(BASE_URL, params=params)
    if r.status_code == 200:
        data = r.json()
        print(f"\n[+] Coincidencias para '{t}': {len(data)}")
        if isinstance(data, list):
            for d in data:
                print("="*60)
                print("REFERENCIA:", d.get("referencia_del_proceso"))
                print("ENTIDAD:", d.get("entidad"))
                print("DEPARTAMENTO/MUNICIPIO:", d.get("departamento_entidad"), "/", d.get("ciudad_entidad"), "/", d.get("ciudad_de_la_unidad_de"))
                print("OBJETO:", d.get("nombre_del_procedimiento"))
                print("MODALIDAD:", d.get("modalidad_de_contratacion"))
                print("PRESUPUESTO:", d.get("precio_base"))
                print("ESTADO:", d.get("estado_del_procedimiento"))
                url_obj = d.get("urlproceso", {})
                print("URL:", url_obj.get("url") if isinstance(url_obj, dict) else url_obj)
