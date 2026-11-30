import requests
import json
import pandas as pd
from datetime import datetime

BASE_URL = "https://www.datos.gov.co/resource/p6dx-8zbt.json"

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

print("Querying SECOP II SODA API for active processes >= 100M COP up to Sept 15, 2026...")

params = {
    "$where": "estado_del_procedimiento='Publicado' AND precio_base >= 100000000",
    "$limit": 200,
    "$order": "fecha_de_publicacion_del DESC"
}

try:
    r = requests.get(BASE_URL, params=params, headers=headers, timeout=30)
    print("HTTP Status Code:", r.status_code)
    if r.status_code == 200:
        data = r.json()
        print(f"Total processes fetched: {len(data)}")
        with open("raw_secop_15sep.json", "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print("Saved raw_secop_15sep.json successfully!")
    else:
        print("Error response:", r.text[:300])
except Exception as e:
    print("Request exception:", e)
