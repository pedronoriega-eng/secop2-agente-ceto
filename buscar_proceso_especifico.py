import requests
import json

BASE_URL = "https://www.datos.gov.co/resource/p6dx-8zbt.json"

search_terms = ["SAMC-SVCH-SGG-399-2026", "SGG-399-2026", "399-2026"]

print("Buscando convocatoria específica SAMC-SVCH-SGG-399-2026 en SECOP II...")

found = False
for term in search_terms:
    params = {
        "$where": f"upper(referencia_del_proceso) like '%{term}%' OR upper(nombre_del_procedimiento) like '%{term}%' OR upper(descripci_n_del_procedimiento) like '%{term}%'",
        "$limit": 50
    }
    try:
        r = requests.get(BASE_URL, params=params, timeout=15)
        if r.status_code == 200:
            data = r.json()
            if data and isinstance(data, list):
                print(f"\n[+] Coincidencias para '{term}': {len(data)}")
                for item in data:
                    found = True
                    print("\n" + "="*60)
                    print(f"Código Proceso/Referencia: {item.get('referencia_del_proceso') or item.get('id_del_proceso')}")
                    print(f"Entidad Convocante: {item.get('entidad')}")
                    print(f"Modalidad: {item.get('modalidad_de_contratacion')}")
                    print(f"Justificación Modalidad: {item.get('justificaci_n_modalidad_de')}")
                    print(f"Tipo Contrato: {item.get('tipo_de_contrato')}")
                    print(f"Objeto Procedimiento: {item.get('nombre_del_procedimiento')}")
                    print(f"Descripción: {item.get('descripci_n_del_procedimiento')}")
                    print(f"Presupuesto Base: ${float(item.get('precio_base', 0)):,.2f} COP")
                    print(f"Estado del Procedimiento: {item.get('estado_del_procedimiento')}")
                    print(f"Fase: {item.get('fase')}")
                    print(f"Fecha Publicación: {item.get('fecha_de_publicacion_del')}")
                    print(f"Fecha Cierre: {item.get('fecha_de_recepcion_de')}")
                    print(f"Lugar/Municipio: {item.get('ciudad_de_la_unidad_de') or item.get('ciudad_entidad')}")
                    print(f"UNSPSC: {item.get('codigo_principal_de_categoria')}")
                    url_obj = item.get('urlproceso', {})
                    print(f"URL SECOP II: {url_obj.get('url') if isinstance(url_obj, dict) else url_obj}")
                break
    except Exception as e:
        print(f"Error buscando '{term}': {e}")

if not found:
    print("\nNo se encontró la referencia exacta 'SAMC-SVCH-SGG-399-2026' por coincidencia directa en SECOP II. Buscando por entidad o palabras clave de Menor Cuantía 2026...")
