import openpyxl
import pandas as pd
import json
import re

excel_path = "Oportunidades_Priorizadas_IES_Colombia_final.xlsx"
print(f"Reading dataset to filter strictly for 2026 processes...")

wb = openpyxl.load_workbook(excel_path, read_only=True)
ws_matriz = wb['Matriz Completa Evaluada SECOP II']

headers = None
rows_2026 = []

for i, row in enumerate(ws_matriz.iter_rows(values_only=True)):
    if i == 0:
        headers = list(row)
        print("Headers:", headers)
        pub_idx = [idx for idx, h in enumerate(headers) if h and 'Fecha_Publicacion' in str(h)][0]
        code_idx = [idx for idx, h in enumerate(headers) if h and 'Codigo_Proceso' in str(h)][0]
        continue
    
    fecha_pub = str(row[pub_idx]) if row[pub_idx] is not None else ""
    codigo_proc = str(row[code_idx]) if row[code_idx] is not None else ""
    
    # Check if process is 2026
    is_2026 = fecha_pub.startswith("2026") or "2026" in codigo_proc or "-2026" in codigo_proc or "/2026" in codigo_proc or "_2026" in codigo_proc
    
    if is_2026:
        row_dict = dict(zip(headers, row))
        rows_2026.append(row_dict)

wb.close()
print(f"Total convocatorias 2026 encontradas en el dataset: {len(rows_2026)}")

# Also let's check if there are 2026 processes fetched directly from SECOP II API
print("Analyzing 2026 dataset breakdown...")
df_2026 = pd.DataFrame(rows_2026)

if not df_2026.empty:
    print("\n--- Breakdown in 2026 Convocatorias ---")
    aplica_col = [c for c in df_2026.columns if 'Aplica' in str(c) or 'Dictamen' in str(c)][0]
    print(df_2026[aplica_col].value_counts())
    
    sola_mask = df_2026[aplica_col].astype(str).str.contains("SOLA|DIRECTA|INDIVIDUAL", case=False, na=False)
    convenio_mask = df_2026[aplica_col].astype(str).str.contains("CONVENIO|CONSORCIO|ALIANZA", case=False, na=False)
    
    print("\nParticipación SOLA (2026):", sola_mask.sum())
    print("Participación EN CONVENIO (2026):", convenio_mask.sum())

with open("analysis_2026.json", "w", encoding="utf-8") as f:
    json.dump({
        "total_2026": len(df_2026),
        "sola_count": int(sola_mask.sum()) if not df_2026.empty else 0,
        "convenio_count": int(convenio_mask.sum()) if not df_2026.empty else 0
    }, f, indent=2)

print("Saved analysis_2026.json")
