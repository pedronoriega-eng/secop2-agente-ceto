import openpyxl

wb = openpyxl.load_workbook('Oportunidades_Priorizadas_IES_Colombia.xlsx', read_only=True)
ws_app = wb['Convocatorias Aplicables IES']

headers = None
counts = {}
total_aplicables = 0

for i, row in enumerate(ws_app.iter_rows(values_only=True)):
    if i == 0:
        headers = list(row)
        print("Headers in Convocatorias Aplicables IES:", headers)
        aplica_idx = [idx for idx, h in enumerate(headers) if h and ('Aplica' in str(h) or 'Dictamen' in str(h))][0]
        print(f"Index for Dictamen/Aplica: {aplica_idx} ({headers[aplica_idx]})")
        continue
    
    total_aplicables += 1
    val = str(row[aplica_idx])
    counts[val] = counts.get(val, 0) + 1

print("\n--- RESULTS FOR CONVOCATORIAS APLICABLES IES ---")
print(f"Total Convocatorias Aplicables: {total_aplicables}")
for k, v in counts.items():
    print(f"  {k}: {v}")

wb.close()
